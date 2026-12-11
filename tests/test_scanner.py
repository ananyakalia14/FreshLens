from io import BytesIO

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app import ROOT, app
from detector import produce_boxes
from retail import retail_result
from tray import tomato_tray

client = TestClient(app)


def attachment(name):
    return name, (ROOT / "static" / name).read_bytes(), "image/jpeg"


def test_different_produce_photos_return_different_matches():
    samples = (
        ("orange-canker.jpg", "orange", "Citrus canker", "disease"),
        ("potato-scab.jpg", "potato", "Common scab", "disease"),
        ("tomato-blossom.jpg", "tomato", "Blossom-end rot", "disorder"),
        ("tomato-bacterial-spot.jpg", "tomato", "Tomato bacterial spot", "disease"),
    )
    for filename, crop, label, state in samples:
        response = client.post("/api/scan", files={"photo": attachment(filename)})
        assert response.status_code == 200, response.text
        result = response.json()
        assert (result["crop"], result["label"], result["state"]) == (crop, label, state)
        assert 55 <= result["score"] <= 100


def test_bad_upload_and_blank_photo_have_no_prediction():
    bad = client.post("/api/scan", files={"photo": ("bad.jpg", b"invalid", "image/jpeg")})
    assert bad.status_code == 422
    blank = BytesIO()
    Image.new("RGB", (224, 224)).save(blank, "PNG")
    retake = client.post("/api/scan", files={"photo": ("blank.png", blank.getvalue(), "image/png")})
    assert retake.json()["state"] == "retake"
    assert "score" not in retake.json()


def test_spectral_routes_are_separate_from_disease_scores():
    photo = attachment("orange-canker.jpg")
    first = client.post("/api/scan", files={"photo": photo}).json()
    preview = client.post("/api/nir/simulate", files={"photo": photo})
    assert preview.headers["content-type"] == "image/png"
    assert Image.open(BytesIO(preview.content)).format == "PNG"

    # A grayscale test fixture exercises the upload contract and contrast arithmetic.
    image = Image.open(BytesIO(photo[1])).convert("L")
    grayscale = BytesIO()
    image.save(grayscale, "PNG")
    compared = client.post("/api/nir/compare", files={
        "photo": photo, "nir": ("fixture.png", grayscale.getvalue(), "image/png"),
    })
    assert compared.status_code == 200
    assert set(compared.json()) == {"contrast"}
    assert -1 <= compared.json()["contrast"] <= 1
    assert client.post("/api/scan", files={"photo": photo}).json() == first


def test_tray_localizes_dark_patch_without_inventing_a_disease():
    image = Image.new("RGB", (600, 360), "#c9ab90")
    draw = ImageDraw.Draw(image)
    draw.ellipse((40, 55, 250, 310), fill="#cd3521")
    draw.ellipse((330, 55, 540, 310), fill="#cd3521")
    draw.ellipse((407, 136, 472, 217), fill="#633a30")

    result = tomato_tray(image, lambda _crop: ({"state": "unsupported"}, .8))

    assert result["state"] == "tray"
    assert [item["darkPatch"] for item in result["items"]] == [False, True]
    assert all(item["finding"] is None for item in result["items"])
    assert tomato_tray(image, lambda _crop: ({"state": "unsupported"}, .1)) is None


def test_tray_shelf_life_uses_only_unflagged_tomatoes(monkeypatch):
    image = Image.new("RGB", (500, 300))
    items = [
        {"box": [0, 0, .5, 1], "darkPatch": True, "finding": None},
        {"box": [.5, 0, 1, 1], "darkPatch": False, "finding": None},
    ]
    observed = []

    def estimate(photo, storage, hours):
        observed.append((photo.size, storage, hours))
        return {"days": .8, "low": 0, "high": 3.2, "review": False}

    monkeypatch.setattr("retail.tomato_forecast", estimate)
    result = retail_result(image, {"state": "tray", "items": items}, "shade", 12)
    assert observed == [((250, 300), "shade", 12)]
    assert result["action"] == "sort"
    assert result["diseaseStatus"] == "inconclusive"
    assert result["items"][0]["shelfLife"] is None
    assert result["items"][1]["action"] == "sell_today"
    assert result["shelfLife"]["days"] == .8


def test_page_versions_browser_assets():
    response = client.get("/")
    assert response.headers["cache-control"] == "no-store"
    assert "/assets/scanner.js?v=" in response.text
    assert "/assets/style.css?v=" in response.text


def test_dense_detection_keeps_individual_boxes_and_suppresses_duplicates():
    boxes = np.array([
        (0, 0, 1, 1), (.06, .11, .29, .45), (.07, .12, .28, .43),
        (.36, .10, .59, .44), (.61, .07, .86, .37),
    ])
    kept = produce_boxes(boxes, np.array([.62, .23, .21, .19, .16]))
    assert [bounds for bounds, _ in kept] == [tuple(boxes[i]) for i in (1, 3, 4)]


def test_boxed_potatoes_show_storage_forecast_and_distinguish_clear_from_uncertain():
    items = [
        {"box": [0, 0, .5, 1], "darkPatch": False, "finding": None, "screen": "uncertain"},
        {"box": [.5, 0, 1, 1], "darkPatch": False, "finding": None, "screen": "clear"},
    ]
    result = retail_result(Image.new("RGB", (500, 300)), {"state": "tray", "crop": "potato", "items": items}, "room", 0)
    assert result["diseaseStatus"] == "partial_clear"
    assert result["clearCount"] == 1
    assert result["shelfLife"]["basis"] == "storage"
    assert (result["shelfLife"]["low"], result["shelfLife"]["high"]) == (7, 14)
    assert result["action"] == "inspect"
    assert [item["action"] for item in result["items"]] == ["inspect", "sell_first"]


def test_potato_storage_estimate_counts_down_and_withholds_on_a_disease_match():
    image = Image.new("RGB", (500, 300))
    clear = {"state": "clear", "crop": "potato"}
    result = retail_result(image, clear, "room", 72)
    assert result["diseaseStatus"] == "no_match"
    assert (result["shelfLife"]["low"], result["shelfLife"]["high"]) == (4, 11)
    result = retail_result(image, clear, "cool", 72)
    assert (result["shelfLife"]["low"], result["shelfLife"]["high"]) == (18, 32)
    disease = retail_result(image, {"state": "disease", "crop": "potato"}, "room", 0)
    assert disease["shelfLife"] is None
    assert disease["action"] == "hold"


def test_non_catalogue_produce_scan_succeeds_with_shelf_life(monkeypatch):
    monkeypatch.setattr("app.tomato_tray", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        "app.assess",
        lambda *args, **kwargs: ({
            "state": "clear",
            "crop": "cauliflower",
            "cropName": "Cauliflower",
            "label": "No visible disease detected",
            "score": 89,
            "freshness": 90,
            "cropConfidence": 82,
        }, 0.0),
    )
    buf = BytesIO()
    Image.new("RGB", (240, 240), (240, 240, 235)).save(buf, format="JPEG")
    res = client.post("/api/scan", files={"photo": ("cauliflower.jpg", buf.getvalue(), "image/jpeg")})
    assert res.status_code == 200
    body = res.json()
    assert body["crop"] == "cauliflower"
    assert body["diseaseStatus"] == "no_match"
    assert body["shelfLife"]["days"] > 0
    assert body["storageTip"]
    assert body["dailyTip"]
