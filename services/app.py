"""FreshLens application API, shared by Next.js and the offline-install launcher."""

import csv
import hashlib
import hmac
import io
import json
import os
import secrets
import uuid
import zipfile
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.datastructures import UploadFile

from app import (home as vision_home, nir_compare as vision_nir_compare,
                 nir_simulate as vision_nir_simulate, produce_guide as vision_produce_guide,
                 scan as vision_scan)
from services.domain import (CATALOGUE, DEFAULTS, STORES, ZONES, ACTIONS, baseline, coordinator,
                             counterfactual, date, days_since, environmental_summary, iso, now, simulate,
                             storage_legs, zone_at)
from services.ml.model import forecast, inspect_image
from services.ml.trained_api import router as trained_router
from services.storage import ROOT, all_of, database, get, initialize, put, reset

PUBLIC = ROOT / "apps" / "web" / "public"
REPORT = ROOT / "ml" / "reports" / "metrics.json"
ROLE_KEY = os.getenv("FRESHLENS_SESSION_SECRET", "").encode() or secrets.token_bytes(32)
ROLES = ("manager", "receiving", "admin")


@asynccontextmanager
async def lifespan(_app):
    initialize()
    yield


app = FastAPI(title="FreshLens Retail API", version="1.0", lifespan=lifespan)
app.include_router(trained_router, prefix="/api")


class RequestSize:
    """Bound chunked and fixed-length requests before the framework parses them."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH"):
            await self.app(scope, receive, send)
            return
        chunks = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunks.extend(message.get("body", b""))
            if len(chunks) > 4_000_000:
                await JSONResponse({"detail": "Request exceeds 4 MB."}, 413)(scope, receive, send)
                return
            if not message.get("more_body", False):
                break
        consumed = False

        async def replay():
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(chunks), "more_body": False}

        await self.app(scope, replay, send)


app.add_middleware(RequestSize)


@app.middleware("http")
async def headers(request, call_next):
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "Open FreshLens to make this change."}, 403)
    response = await call_next(request)
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["X-Frame-Options"] = "SAMEORIGIN" if request.url.path == "/vision" else "DENY"
    return response


def identifier(prefix):
    return prefix + "-" + uuid.uuid4().hex[:12].upper()


def sign(role):
    return role + "." + hmac.new(ROLE_KEY, role.encode(), hashlib.sha256).hexdigest()


def current_role(request):
    cookie = request.cookies.get("freshlens-role", "")
    return next((role for role in ROLES if hmac.compare_digest(sign(role), cookie)), "manager")


def admin(request):
    if current_role(request) != "admin":
        raise HTTPException(403, "Switch to the Admin demo role.")


def manager(request):
    if current_role(request) == "receiving":
        raise HTTPException(403, "Store manager or Admin role required.")


def validate_at(value, default=None, limit_future=True):
    if not value:
        return default or iso()
    try:
        from datetime import datetime
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None or (limit_future and stamp > now() + timedelta(minutes=10)) or stamp.year < 2000:
            raise ValueError
        return iso(stamp.astimezone(now().tzinfo))
    except (TypeError, ValueError, OverflowError, AttributeError) as exc:
        raise HTTPException(422, "Use a date with a timezone and no future observations.") from exc


def existing(db, kind, key):
    value = get(db, kind, key)
    if value is None:
        raise HTTPException(404, "Record not found.")
    return value


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class Registration(Input):
    produce: str
    store: str
    storage: Literal["ambient", "cold"]
    supplier: str = Field(max_length=100)
    arrivalAt: str | None = None
    harvestAt: str | None = None
    qty: float = Field(gt=0, le=100000)
    demand: float = Field(ge=0, le=100000)
    cost: float = Field(gt=0, le=100000)
    price: float = Field(gt=0, le=100000)
    simulated: bool = False


def new_batch(payload, origin="manual"):
    data = payload.model_dump()
    if data["store"] not in STORES or data["produce"] not in CATALOGUE:
        raise HTTPException(422, "Choose a catalogue item and store.")
    arrival = validate_at(data.pop("arrivalAt"))
    harvest = validate_at(data["harvestAt"]) if data["harvestAt"] else None
    if harvest and date(harvest) > date(arrival):
        raise HTTPException(422, "Harvest must precede arrival.")
    zone = data["store"] + "-" + data.pop("storage")
    batch = {**data, "id": identifier("FL"), "zone": zone, "originalZone": zone, "arrivalAt": arrival,
             "harvestAt": harvest, "initialQty": data["qty"], "events": [
                 {"id": identifier("EV"), "kind": "receipt", "at": arrival, "qty": data["qty"], "origin": origin}
             ]}
    return batch


@app.get("/api/state")
def state(request: Request):
    with database() as db:
        settings = existing(db, "setting", "config")
        batches = all_of(db, "batch")
        readings = all_of(db, "env")
        specimens, sensors = all_of(db, "specimen"), all_of(db, "sensor")
    decisions = coordinator(batches, readings, settings)
    # Private image features stay server-side. Export routes preserve only useful observations.
    for batch in batches:
        for event in batch["events"]:
            event.pop("features", None)
    return {"catalogue": CATALOGUE, "stores": STORES, "zones": ZONES, "settings": settings,
            "batches": batches, "environment": readings, "specimens": specimens, "sensors": sensors,
            "decisions": decisions, "role": current_role(request), "asOf": iso()}


@app.post("/api/session")
def session(request: Request, payload: dict):
    role = payload.get("role")
    if role not in ROLES:
        raise HTTPException(422, "Unknown demo role.")
    response = JSONResponse({"role": role})
    response.set_cookie("freshlens-role", sign(role), httponly=True, samesite="strict",
                        secure=request.url.scheme == "https", max_age=28800)
    return response


@app.post("/api/batches", status_code=201)
def register(payload: Registration, request: Request):
    if payload.simulated:
        manager(request)
    batch = new_batch(payload)
    with database() as db:
        put(db, "batch", batch)
    return batch


def simulation_samples(produce, repeat=0):
    from PIL import Image, ImageDraw
    import random
    rng = random.Random(produce)
    photo = Image.new("RGB", (720, 520), (162, 150, 120))
    draw = ImageDraw.Draw(photo)
    palette = {"tomato": (178, 52, 36), "banana": (223, 171, 59), "spinach": (50, 112, 62)}
    color = palette.get(produce, (123, 135, 47))
    for _ in range(62):
        x, y = rng.randint(0, 680), rng.randint(0, 480)
        height, width = rng.randint(25, 110), rng.randint(30, 110)
        shade = tuple(int(max(0, min(255, c + rng.randint(-24, 24)))) for c in color)
        draw.ellipse((x, y, x + width, y + height), fill=shade, outline=tuple(max(0, c-28) for c in shade), width=3)
    for _ in range(min(repeat, 5) * 20):
        x, y = rng.randint(155, 555), rng.randint(125, 415)
        draw.ellipse((x, y, x + 18, y + 14), fill=(59, 50, 27))
    raw = io.BytesIO()
    photo.save(raw, "JPEG")
    return raw.getvalue()


async def capture_form(request):
    async with request.form(max_files=1, max_fields=8) as form:
        upload = form.get("image")
        fields = {key: value for key, value in form.items() if isinstance(value, str)}
        if isinstance(upload, UploadFile):
            blob = await upload.read(1_200_001)
        else:
            blob = None
    capture_id = fields.get("id", "")
    if len(capture_id) > 90 or (capture_id and not all(c.isascii() and (c.isalnum() or c in "_-") for c in capture_id)):
        raise HTTPException(422, "Invalid observation ID.")
    return fields, blob


def handle_image(blob):
    try:
        return inspect_image(blob)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/api/batches/{batch_id}/scan")
async def scan_batch(batch_id: str, request: Request):
    fields, blob = await capture_form(request)
    capture_id = fields.get("id") or identifier("OB")
    taken_at = validate_at(fields.get("at"))
    with database() as db:
        batch = existing(db, "batch", batch_id)
        history = [event for event in batch["events"] if event["kind"] == "scan"]
        replay = next((event for event in history if event["id"] == capture_id), None)
        if replay:
            return {key: value for key, value in replay.items() if key != "features"}
        readings = all_of(db, "env")
    if date(taken_at) < date(batch["arrivalAt"]):
        raise HTTPException(422, "Observation must follow batch arrival.")
    example = fields.get("demo") == "1"
    if example and not batch["simulated"]:
        raise HTTPException(422, "Sample images are available for simulated batches only.")
    if example:
        blob = simulation_samples(batch["produce"], sum(entry.get("media") is not None for entry in history if entry["origin"] == "demo"))
    if not blob:
        raise HTTPException(422, "Choose a photo.")
    item = await run_in_threadpool(handle_image, blob)
    quality, features, clean = item
    prior = [entry for entry in history if entry.get("features") and date(entry["at"]) <= date(taken_at) and
             entry["origin"] == ("demo" if example else "manual") and entry["prediction"]["quality"]["usable"]]
    reference = min(prior, key=lambda item: item["at"])["features"] if prior else None
    capture_batch = {**batch, "zone": zone_at(storage_legs(batch), date(taken_at))}
    env = environmental_summary(capture_batch, readings, date(taken_at))
    prior_scans = [
        {
            "rsl_days": entry["prediction"].get("rsl_days", {}),
            "freshness": (entry["prediction"].get("vision") or {}).get("freshness", 85),
            "state": (entry["prediction"].get("vision") or {}).get("state", "clear"),
            "hoursAtScan": entry["prediction"].get("hoursAtScan", days_since(batch["arrivalAt"], date(entry["at"])) * 24),
            "storage": entry["prediction"].get("storage", ZONES[zone_at(storage_legs(batch), date(entry["at"]))]["storage"]),
        }
        for entry in sorted(prior, key=lambda item: item["at"])
    ]
    meta = {"produceType": batch["produce"], "hoursSinceArrival": days_since(batch["arrivalAt"], date(taken_at)) * 24,
            "storage": ZONES[capture_batch["zone"]]["storage"], "temp": env["temp"], "humidity": env["humidity"],
            "baseline": baseline(capture_batch), "referenceFeatures": reference, "priorScans": prior_scans}
    upstream = os.getenv("FRESHLENS_ML_URL")
    prediction = None
    inference = "local"
    if upstream:
        try:
            async with httpx.AsyncClient(timeout=4) as client:
                result = await client.post(upstream.rstrip("/") + "/v1/predict", data={"metadata": json.dumps(meta)},
                                           files=[("images[]", ("observation.jpg", clean, "image/jpeg"))])
                result.raise_for_status()
                prediction = result.json()
                inference = "ml-service"
        except (httpx.HTTPError, ValueError):
            inference = "local-fallback"
    prediction = prediction or await run_in_threadpool(forecast, meta, [item], reference)
    prediction["at"] = taken_at
    prediction["inference"] = inference
    media_id = identifier("IMG")
    event = {"id": capture_id, "kind": "scan", "at": taken_at, "prediction": prediction, "media": media_id,
             "origin": "demo" if example else "manual", "features": features}
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        current = existing(db, "batch", batch_id)
        previous = next((entry for entry in current["events"] if entry["id"] == capture_id), None)
        if previous and previous["kind"] != "scan":
            raise HTTPException(409, "That observation ID already belongs to a different event.")
        if previous:
            event = previous
        else:
            db.execute("INSERT INTO media VALUES (?,?,?)", (media_id, batch_id, clean))
            current["events"].append(event)
            put(db, "batch", current)
    return {key: value for key, value in event.items() if key != "features"}


class Event(Input):
    kind: Literal["sale", "movement", "spoilage", "disposal", "action", "transport"]
    action: str | None = None
    at: str | None = None
    qty: float = Field(default=0, ge=0, le=100_000)
    zone: str | None = None
    outcome: str = Field(default="", max_length=280)


def record_event(db, batch_id, data, origin, event_id=None):
    batch = existing(db, "batch", batch_id)
    if event_id and any(event["id"] == event_id for event in batch["events"]):
        return batch
    at = validate_at(data.at)
    if date(at) < date(batch["arrivalAt"]):
        raise HTTPException(422, "Event must follow batch arrival.")
    if data.kind == "action" and data.action not in ACTIONS:
        raise HTTPException(422, "Choose an intervention.")
    if data.kind in ("sale", "disposal"):
        if not 0 < data.qty <= batch["qty"]:
            raise HTTPException(422, "Enter a positive quantity within the current stock.")
        batch["qty"] = round(batch["qty"] - data.qty, 3)
    if data.kind == "movement":
        if data.zone not in ZONES:
            raise HTTPException(422, "Choose a valid destination zone.")
        batch.setdefault("originalZone", batch["zone"])
    entry = {"id": event_id or identifier("EV"), "kind": data.kind, "at": at, "qty": data.qty,
             "action": data.action, "zone": data.zone, "outcome": data.outcome, "origin": origin}
    batch["events"].append(entry)
    if data.kind == "movement":
        batch["zone"] = zone_at(storage_legs(batch), now())
        batch["store"] = ZONES[batch["zone"]]["store"]
    if data.kind == "sale":
        # Once a full day of stock has elapsed, update the simple sales-rate estimate.
        duration = days_since(batch["arrivalAt"])
        if duration >= 1:
            batch["demand"] = round(sum(e["qty"] for e in batch["events"] if e["kind"] == "sale") / duration, 2)
    put(db, "batch", batch)
    return batch


@app.post("/api/batches/{batch_id}/events")
def event(batch_id: str, payload: Event, request: Request):
    if payload.kind == "action":
        manager(request)
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        return record_event(db, batch_id, payload, "manual")


class IntegrationEvent(Input):
    eventId: str = Field(min_length=3, max_length=90, pattern=r"^[a-zA-Z0-9_-]+$")
    batchId: str
    observation: Event
    source: Literal["inventory", "camera-adapter", "simulation"]


@app.post("/api/ingest")
def ingest(payload: IntegrationEvent, request: Request):
    token = os.getenv("FRESHLENS_INGEST_TOKEN")
    if not token or not hmac.compare_digest(request.headers.get("authorization", ""), "Bearer " + token):
        raise HTTPException(403, "Integration token is required.")
    if payload.source == "camera-adapter":
        raise HTTPException(422, "Camera adapters must post a timestamped image through scan capture.")
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        if payload.source == "simulation" and not existing(db, "batch", payload.batchId)["simulated"]:
            raise HTTPException(422, "Simulated events require a simulated batch.")
        return record_event(db, payload.batchId, payload.observation, payload.source, payload.eventId)


@app.post("/api/demo/stream")
def demo_stream(request: Request):
    manager(request)
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        target = next((batch for batch in all_of(db, "batch") if batch["simulated"] and batch["qty"] >= 2), None)
        if not target:
            raise HTTPException(404, "Reset the demo to generate a simulated event.")
        return record_event(db, target["id"], Event(kind="sale", qty=2, outcome="Simulated inventory sale"), "demo")


class Scenario(Input):
    hoursReduced: float = Field(default=12, ge=0, le=168)
    cooling: float = Field(default=7, ge=0, le=25)


@app.post("/api/batches/{batch_id}/scenario")
def scenario(batch_id: str, payload: Scenario):
    with database() as db:
        return counterfactual(existing(db, "batch", batch_id), all_of(db, "env"), payload.hoursReduced, payload.cooling)


class Simulation(Input):
    days: int = Field(default=28, ge=7, le=60)
    runs: int = Field(default=100, ge=20, le=400)
    demand: float = Field(default=42, ge=1, le=2000)
    delivery: float = Field(default=138, ge=1, le=10000)
    restock: int = Field(default=3, ge=1, le=10)
    elasticity: float = Field(default=1.5, ge=0, le=5)
    seed: int = Field(default=52, ge=0, le=100000)
    unit_cost: float = Field(default=39, ge=0, le=10000)
    unit_price: float = Field(default=65, ge=1, le=10000)


@app.post("/api/simulate")
def run_simulation(payload: Simulation):
    return simulate(**payload.model_dump())


def number(row, key, low, high):
    value = float(row[key])
    if not low <= value <= high:
        raise ValueError(key)
    return value


@app.post("/api/import/{kind}")
async def import_csv(kind: Literal["environment", "sensor", "inventory"], request: Request):
    manager(request)
    async with request.form(max_files=1, max_fields=2) as form:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise HTTPException(422, "Choose a CSV file.")
        raw = await file.read(600_001)
    if len(raw) > 600_000:
        raise HTTPException(413, "CSV exceeds 600 KB.")
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error) as exc:
        raise HTTPException(422, "Use UTF-8 CSV.") from exc
    if not 1 <= len(rows) <= 2000:
        raise HTTPException(422, "CSV must contain 1–2,000 data rows.")
    added = 0
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        for index, row in enumerate(rows, start=2):
            try:
                digest = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:20]
                simulated = str(row.get("simulated", "")).strip().lower() in {"1", "true", "yes"}
                if kind == "environment":
                    zone = row["zone"].strip()
                    if zone not in ZONES:
                        raise ValueError("zone")
                    entry_kind = "env"
                    entry = {"id": "ENV-" + digest, "zone": zone, "at": validate_at(row["timestamp"]),
                             "temp": number(row, "temp_c", -40, 80), "humidity": number(row, "humidity_pct", 0, 100),
                             "simulated": simulated}
                elif kind == "sensor":
                    entry_kind = "sensor"
                    batch_id = row["batch_id"].strip()
                    existing(db, "batch", batch_id)
                    keys = [key for key in row if key and key.startswith("ch_") and len(key) <= 32]
                    if not 1 <= len(keys) <= 32:
                        raise ValueError("channels")
                    entry = {"id": "SEN-" + digest, "batchId": batch_id, "at": validate_at(row["timestamp"]), "simulated": simulated,
                             "channels": {key: number(row, key, 0, 1e9) for key in keys}}
                else:
                    entry_kind = "batch"
                    entry = new_batch(Registration(produce=row["produce"], store=row["store"], storage=row["storage"],
                                      supplier=row["supplier"], arrivalAt=row.get("arrival_at"), qty=row["qty_kg"],
                                      demand=row["demand_kg_day"], cost=row["cost_per_kg"], price=row["price_per_kg"], simulated=simulated), "inventory")
                    entry["id"] = "FL-I-" + digest[:10].upper()
                if not get(db, entry_kind, entry["id"]):
                    put(db, entry_kind, entry)
                    added += 1
            except (HTTPException, ValueError, KeyError, TypeError, AttributeError) as exc:
                raise HTTPException(422, f"CSV row {index} is invalid. Check its identifiers, columns and values.") from exc
    return {"imported": added, "duplicate": len(rows) - added}

class Specimen(Input):
    produce: str
    variety: str = Field(default="", max_length=80)
    source: str = Field(default="", max_length=100)
    batchId: str | None = None
    storage: Literal["ambient", "cold"]
    startAt: str | None = None


@app.post("/api/specimens", status_code=201)
def specimen_create(payload: Specimen):
    if payload.produce not in CATALOGUE:
        raise HTTPException(422, "Choose a catalogue item.")
    specimen = {**payload.model_dump(), "id": identifier("SP"), "startAt": validate_at(payload.startAt),
                "spoilageAt": None, "photos": [], "simulated": False}
    with database() as db:
        if payload.batchId:
            batch = existing(db, "batch", payload.batchId)
            if batch["produce"] != payload.produce:
                raise HTTPException(422, "Batch produce differs from the specimen.")
            specimen["simulated"] = batch["simulated"]
        put(db, "specimen", specimen)
    return specimen


@app.post("/api/specimens/{specimen_id}/capture")
async def specimen_capture(specimen_id: str, request: Request):
    fields, blob = await capture_form(request)
    if not blob:
        raise HTTPException(422, "Choose a photo.")
    quality, _, clean = await run_in_threadpool(handle_image, blob)
    at = validate_at(fields.get("at"))
    try:
        temp = number(fields, "temp", -40, 80) if fields.get("temp") else None
        humidity = number(fields, "humidity", 0, 100) if fields.get("humidity") else None
    except (TypeError, ValueError) as exc:
        raise HTTPException(422, "Check temperature and humidity ranges.") from exc
    from services.ml.model import _vision_estimate
    media_id = identifier("IMG")
    capture_id = fields.get("id") or identifier("OB")
    with database() as db:
        specimen = existing(db, "specimen", specimen_id)
    if date(at) < date(specimen["startAt"]):
        raise HTTPException(422, "Capture must follow the specimen start.")
    hours = days_since(specimen["startAt"], date(at)) * 24
    vision_meta = {"produceType": specimen["produce"], "hoursSinceArrival": hours,
                   "storage": "cold" if (temp is not None and temp <= 16) else "room"}
    forecast_res, screening = await run_in_threadpool(_vision_estimate, clean, vision_meta)
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        specimen = existing(db, "specimen", specimen_id)
        replay = next((photo for photo in specimen["photos"] if photo["id"] == capture_id), None)
        if replay:
            return replay
        photo = {"id": capture_id, "media": media_id, "at": at, "temp": temp, "humidity": humidity,
                 "stage": fields.get("stage") if fields.get("stage") in ("fresh", "semi-fresh", "rotten") else "",
                 "notes": fields.get("notes", "")[:280], "quality": quality,
                 "vision": screening, "rsl_days": forecast_res}
        db.execute("INSERT INTO media VALUES (?,?,?)", (media_id, specimen_id, clean))
        specimen["photos"].append(photo)
        put(db, "specimen", specimen)
    return photo


class Label(Input):
    at: str


@app.post("/api/specimens/{specimen_id}/label")
def specimen_label(specimen_id: str, payload: Label):
    stamp = validate_at(payload.at)
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        specimen = existing(db, "specimen", specimen_id)
        if date(stamp) < date(specimen["startAt"]):
            raise HTTPException(422, "Spoilage time must follow the specimen start.")
        specimen["spoilageAt"] = stamp
        put(db, "specimen", specimen)
    return specimen


def split_for(group):
    value = int(hashlib.sha256(group.encode()).hexdigest()[:8], 16) % 10
    return "train" if value < 7 else "val" if value < 9 else "test"


@app.get("/api/studio/export")
def studio_export(request: Request, include_demo: bool = False):
    manager(request)
    output = io.BytesIO()
    text = io.StringIO(newline="")
    writer = csv.writer(text)
    writer.writerow(["specimen_id", "batch_id", "produce", "storage", "timestamp", "hours_since_start",
                     "rsl_days", "stage", "temp_c", "humidity_pct", "split", "image", "simulated", "quality_usable"])
    with database() as db, zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for specimen in all_of(db, "specimen"):
            if specimen["simulated"] and not include_demo:
                continue
            group = specimen["batchId"] or specimen["id"]
            for photo in sorted(specimen["photos"], key=lambda entry: entry["at"]):
                media = db.execute("SELECT image FROM media WHERE id=?", (photo["media"],)).fetchone()
                if not media:
                    continue
                image_name = f"images/{photo['media']}.jpg"
                archive.writestr(image_name, media["image"])
                rsl = ""
                if specimen["spoilageAt"]:
                    rsl = round(max(0, (date(specimen["spoilageAt"]) - date(photo["at"])).total_seconds() / 86400), 4)
                writer.writerow([specimen["id"], specimen["batchId"], specimen["produce"], specimen["storage"],
                                 photo["at"], round(days_since(specimen["startAt"], date(photo["at"])) * 24, 2),
                                 rsl, photo["stage"], photo["temp"], photo["humidity"], split_for(group),
                                 image_name, specimen["simulated"], photo["quality"]["usable"]])
        archive.writestr("manifest.csv", text.getvalue())
    return Response(output.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": "attachment; filename=freshlens-dataset.zip"})


@app.get("/api/studio/reminder")
def reminder():
    stamp = now()
    capture = stamp + timedelta(days=1)
    fmt = "%Y%m%dT%H%M%SZ"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//FreshLens//Time-lapse Studio//EN",
             "BEGIN:VEVENT", "UID:freshlens-studio-" + stamp.strftime(fmt) + "@local",
             "DTSTAMP:" + stamp.strftime(fmt), "DTSTART:" + capture.strftime(fmt),
             "DTEND:" + (capture + timedelta(minutes=15)).strftime(fmt), "RRULE:FREQ=DAILY;COUNT=14",
             "SUMMARY:FreshLens specimen photo and visible quality check", "END:VEVENT", "END:VCALENDAR", ""]
    return Response("\r\n".join(lines), media_type="text/calendar",
                    headers={"Content-Disposition": "attachment; filename=freshlens-reminder.ics"})


@app.get("/api/media/{media_id}")
def media(media_id: str):
    with database() as db:
        row = db.execute("SELECT image FROM media WHERE id=?", (media_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Photo not found.")
    return Response(row["image"], media_type="image/jpeg")


@app.get("/api/model-report")
def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


@app.patch("/api/settings")
def settings(payload: dict, request: Request):
    manager(request)
    if not all(key in DEFAULTS for key in payload):
        raise HTTPException(422, "Unknown setting.")
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        current = {**existing(db, "setting", "config"), **payload}
        if any(type(current[key]) not in (int, float) or not 0 <= current[key] <= 1000 for key in DEFAULTS):
            raise HTTPException(422, "Settings must be finite positive numbers or zero.")
        if not 0 < current["sellNow"] < current["soon"] < current["watch"] <= 30:
            raise HTTPException(422, "Risk thresholds must be in ascending order within 30 days.")
        if current["marginFloor"] > 99 or current["markdownMax"] > 75:
            raise HTTPException(422, "Check the margin and markdown limits.")
        put(db, "setting", current)
    return current


@app.get("/api/admin/export")
def export_all(request: Request):
    admin(request)
    response = state(request)
    return JSONResponse(response, headers={"Content-Disposition": "attachment; filename=freshlens-records.json"})


@app.post("/api/admin/reset")
def admin_reset(request: Request, payload: dict):
    admin(request)
    confirm = payload.get("confirm")
    if confirm not in ("RESET", "DELETE"):
        raise HTTPException(422, "Confirm RESET or DELETE.")
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        reset(db, seed=confirm == "RESET")
    return {"ok": True}


app.mount("/fresh", StaticFiles(directory=PUBLIC / "fresh", check_dir=False), name="site-assets")
app.mount("/assets", StaticFiles(directory=ROOT / "static", check_dir=False), name="vision-assets")
app.mount("/veggies", StaticFiles(directory=ROOT / "veggies", check_dir=False), name="veggie-images")

app.add_api_route("/vision", vision_home, methods=["GET"])
app.add_api_route("/api/scan", vision_scan, methods=["POST"])
app.add_api_route("/api/nir/compare", vision_nir_compare, methods=["POST"])
app.add_api_route("/api/nir/simulate", vision_nir_simulate, methods=["POST"])
app.add_api_route("/api/produce-guide", vision_produce_guide, methods=["GET"])


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(PUBLIC / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    return FileResponse(PUBLIC / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/")
def index():
    return FileResponse(ROOT / "apps" / "web" / "shell.html")
