import asyncio
import csv
import io
import json
import zipfile
from datetime import timedelta

import httpx
import pytest
from PIL import Image, ImageDraw

from services.app import app, simulation_samples
from services.domain import iso, now, simulate
from services.ml.main import app as inference_app
from services.ml.model import inspect_image
from services.storage import initialize
from tests.inprocess import loop_factory


def run(work):
    with asyncio.Runner(loop_factory=loop_factory) as runner:
        return runner.run(work)


def client(service=app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=service), base_url="http://test")


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESHLENS_DB", str(tmp_path / "test.sqlite3"))
    monkeypatch.delenv("FRESHLENS_ML_URL", raising=False)
    initialize()


def payload(store="andheri"):
    return {"produce": "tomato", "store": store, "storage": "ambient", "supplier": "Prototype farm",
            "arrivalAt": iso(now()-timedelta(days=2)), "qty": 30, "demand": 4, "cost": 42, "price": 70}


def test_complete_batch_workflow(db):
    async def work():
        async with client() as web:
            initial = (await web.get("/api/state")).json()
            assert len(initial["batches"]) == 30
            assert len(initial["catalogue"]) == 12
            registration = await web.post("/api/batches", json=payload())
            assert registration.status_code == 201, registration.text
            batch = registration.json()
            base = f'/api/batches/{batch["id"]}'
            example = ("tomatoes.jpg", simulation_samples("tomato"), "image/jpeg")
            first = await web.post(base+"/scan", data={"id": "capture-one"}, files={"image": example})
            assert first.status_code == 200, first.text
            assert first.json()["prediction"]["temporal"]["compared"] is False
            second = await web.post(base+"/scan", data={"id": "capture-two"}, files={"image": example})
            assert second.status_code == 200, second.text
            assert second.json()["prediction"]["temporal"]["compared"] is True
            replay = await web.post(base+"/scan", data={"id": "capture-two"}, files={"image": example})
            assert replay.json()["media"] == second.json()["media"]
            row = next(row for row in (await web.get("/api/state")).json()["decisions"]["rows"] if row["id"] == batch["id"])
            assert row["prediction"]["environment"]["count"] == 0
            assert row["demandDays"] == 7.5
            assert row["gap"] > 0 and row["exposure"] > 0
            estimate = row["prediction"]["rsl_days"]
            assert estimate["p10"] <= estimate["p50"] <= estimate["p90"]
            assert row["preferred"]["eligible"]
            assert (await web.post(base+"/events", json={"kind": "action", "action": "prioritize", "outcome": "Done"})).status_code == 200
            assert (await web.post(base+"/events", json={"kind": "sale", "qty": 8})).json()["qty"] == 22
            assert (await web.post(base+"/events", json={"kind": "sale", "qty": 24})).status_code == 422
            scenario = (await web.post(base+"/scenario", json={"hoursReduced": 12, "cooling": 6})).json()
            assert scenario["simulation"] and scenario["alternative"] >= scenario["actual"]
            await web.post(base+"/events", json={"kind": "spoilage"})
            adverse = next(row for row in (await web.get("/api/state")).json()["decisions"]["rows"] if row["id"] == batch["id"])
            assert adverse["prediction"]["rsl_days"]["p50"] == 0 and adverse["action"] == "compost"
    run(work())


def test_import_atomic_and_deduplicated(db):
    async def work():
        async with client() as web:
            header = "zone,timestamp,temp_c,humidity_pct\n"
            valid = f"andheri-ambient,{iso(now()-timedelta(hours=1))},25,79\n"
            invalid = f"bad-zone,{iso()},24,75\n"
            before = len((await web.get("/api/state")).json()["environment"])
            route = "/api/import/environment"
            response = await web.post(route, files={"file": ("test.csv", header+valid+invalid)})
            assert response.status_code == 422
            assert len((await web.get("/api/state")).json()["environment"]) == before
            assert (await web.post(route, files={"file": ("test.csv", header+valid)})).json()["imported"] == 1
            assert (await web.post(route, files={"file": ("test.csv", header+valid)})).json()["duplicate"] == 1
    run(work())


def test_studio_export_group_and_labels(db):
    async def work():
        async with client() as web:
            start = iso(now()-timedelta(days=3))
            batch = (await web.post("/api/batches", json=payload())).json()
            specimen_ids = []
            for index in range(2):
                response = await web.post("/api/specimens",json={"produce":"tomato","variety":str(index),"source":"Test farm",
                               "storage":"ambient","startAt":start,"batchId":batch["id"]})
                assert response.status_code == 201, response.text
                specimen = response.json()["id"]
                specimen_ids.append(specimen)
                photo = await web.post(f"/api/specimens/{specimen}/capture", data={"at":iso(now()-timedelta(days=2)),
                       "id":"photo-1","temp":"26","humidity":"70","stage":"fresh"},
                       files={"image":("photo.jpg",simulation_samples("tomato"))})
                assert photo.status_code == 200, photo.text
                assert (await web.post(f"/api/specimens/{specimen}/label",
                                      json={"at":iso(now()-timedelta(days=1))})).status_code==200
            exported = await web.get("/api/studio/export")
            with zipfile.ZipFile(io.BytesIO(exported.content)) as archive:
                rows = list(csv.DictReader(io.StringIO(archive.read("manifest.csv").decode())))
                assert set(row["specimen_id"] for row in rows)==set(specimen_ids)
                assert len(set(row["split"] for row in rows)) == 1
                assert [float(row["rsl_days"]) for row in rows] == [1,1]
                assert all(row["image"] in archive.namelist() for row in rows)
    run(work())


def test_role_guard_and_demo_reset(db, monkeypatch):
    async def work():
        async with client() as web:
            assert (await web.get("/api/admin/export")).status_code == 403
            await web.post("/api/session", json={"role":"receiving"})
            assert (await web.patch("/api/settings",json={"marginFloor":14})).status_code==403
            assert (await web.post("/api/session",json={"role":"admin"},headers={"sec-fetch-site":"cross-site"})).status_code==403
            await web.post("/api/session", json={"role":"admin"})
            assert (await web.get("/api/admin/export")).status_code == 200
            assert (await web.post("/api/admin/reset",json={"confirm":"DELETE"})).status_code == 200
            assert (await web.get("/api/state")).json()["batches"] == []
            assert (await web.post("/api/admin/reset",json={"confirm":"RESET"})).status_code == 200
            assert len((await web.get("/api/state")).json()["batches"]) == 30
    run(work())


def test_image_privacy_quality_and_contract():
    photo = Image.new("RGB",(320,240),(7,7,7))
    ImageDraw.Draw(photo).rectangle((120,120,200,200),fill=(12,12,12))
    meta = Image.Exif()
    meta[271] = "Private camera tag"
    photo_bytes = io.BytesIO()
    photo.save(photo_bytes,"JPEG",exif=meta)
    blob = photo_bytes.getvalue()
    quality, _, cleaned = inspect_image(blob)
    assert "underexposed" in quality["warnings"] and not quality["usable"]
    with Image.open(io.BytesIO(cleaned)) as sanitized:
        assert not sanitized.getexif()

    async def work():
        async with client(inference_app) as api:
            assert (await api.get("/v1/health")).json()["model"]["trained"] is False
            response = await api.post("/v1/predict",data={"metadata":json.dumps({"produceType":"tomato","hoursSinceArrival":36})},
                                      files=[("images[]",("test.jpg",blob,"image/jpeg"))])
            assert response.status_code==200, response.text
            result = response.json()
            assert not result["quality"]["usable"] and result["confidence"]=="low"
            assert len(result["per_image"]) == 1 and result["explanation_url"] is None
            assert (await api.post("/v1/explain")).json()["available"] is False
            assert (await api.post("/v1/predict",data={"metadata":"{}"},files={"images[]":("bad.jpg",b"broken")})).status_code==422
    run(work())


def test_reproducible_paired_policy_and_margin():
    args = dict(days=28,runs=40,demand=42,delivery=138,restock=3,elasticity=1.5,seed=52)
    result = simulate(**args)
    assert result == simulate(**args)
    assert len(result["fifo"]["series"]) == 28
    assert result["fifo"]["band"][0] <= result["fifo"]["band"][1]
    assert result["fefo"]["margin"] != result["fifo"]["margin"]
    assert result["simulation"] is True


def test_observation_ingestion_uses_token_and_event_id(db, monkeypatch):
    monkeypatch.setenv("FRESHLENS_INGEST_TOKEN","owned-test-token")
    async def work():
        async with client() as web:
            original = (await web.get("/api/state")).json()["batches"][0]
            body = {"eventId":"inventory-sale-001","batchId":original["id"],"source":"inventory",
                    "observation":{"kind":"sale","qty":2}}
            assert (await web.post("/api/ingest",json=body)).status_code==403
            auth = {"authorization":"Bearer owned-test-token"}
            assert (await web.post("/api/ingest",json=body,headers=auth)).json()["qty"] == original["qty"]-2
            assert (await web.post("/api/ingest",json=body,headers=auth)).json()["qty"] == original["qty"]-2
    run(work())


def test_pwa_entrypoints(db):
    async def work():
        async with client() as web:
            assert (await web.get('/')).status_code == 200
            manifest = (await web.get('/manifest.webmanifest')).json()
            assert manifest['start_url'] == '/'
            for icon in manifest['icons']:
                assert (await web.get(icon['src'])).headers['content-type'] == 'image/png'
            offline = await web.get('/fresh/offline.html')
            assert '/fresh/ui.js' in offline.text
            service_worker = await web.get('/sw.js')
            assert '/fresh/offline.html' in service_worker.text
            assert (await web.get('/fresh/reference-card.pdf')).content.startswith(b'%PDF')
    run(work())


def test_group_audit_rejects_leakage_and_missing_labels():
    from ml.train_baseline import audit_splits

    fixture = [{'group': f'group-{split}-{i}', 'specimen_id': f'{split}-{i}', 'split': split}
               for split, count in [('train', 6), ('val', 4), ('test', 3)] for i in range(count)]
    assert audit_splits(fixture) == {'train': 6, 'val': 4, 'test': 3}
    with pytest.raises(ValueError, match='crosses'):
        audit_splits([*fixture, {**fixture[0], 'split': 'test'}])
    with pytest.raises(ValueError, match='Need at least'):
        audit_splits([])
