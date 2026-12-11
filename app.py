"""Serve the standalone scanner and run inference on the local machine."""

import logging
from typing import Annotated, Literal

import cv2
from onnxruntime.capi.onnxruntime_pybind11_state import Fail, RuntimeException
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from detector import detect_items
from retail import retail_result
from siglip_screener import PRODUCE_PROFILES
from spectral import compare, simulate
from tray import tomato_tray
from vision import MAX_UPLOAD, ROOT, assess, decode

app = FastAPI(title="FreshLens Vision", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/assets", StaticFiles(directory=ROOT / "static"), name="assets")
LOGGER = logging.getLogger(__name__)


@app.exception_handler(ValueError)
async def invalid_image(_request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=422)


async def image_bytes(upload):
    try:
        data = await upload.read(MAX_UPLOAD + 1)
    finally:
        await upload.close()
    if not data or len(data) > MAX_UPLOAD:
        raise ValueError("Choose a photo under 12 MB.")
    return data


def inspect(data, storage="room", hours=0):
    photo = decode(data)
    try:
        prediction = tomato_tray(photo, assess)
        if prediction is None:
            prediction = assess(photo)[0]
            if prediction["state"] != "retake":
                crop = prediction.get("crop") or "potato"
                items = None
                if crop in ("orange", "potato", "tomato"):
                    try:
                        items = detect_items(photo, crop, lambda img, focus=crop: assess(img, focus=focus, lock_focus=True))
                    except (FileNotFoundError, Fail, RuntimeException):
                        LOGGER.exception("Produce boxes unavailable")
                        items = None
                multiple_supported = items and (len(items) >= 3 or (
                    len(items) == 2 and any(item["screen"] in ("clear", "disease", "disorder") for item in items)
                ))
                if items and (multiple_supported or prediction["state"] in ("unsupported", "uncertain")):
                    prediction = {"state": "tray", "crop": crop, "items": items}
                elif items:
                    prediction["box"] = max((item["box"] for item in items),
                                            key=lambda box: (box[2] - box[0]) * (box[3] - box[1]))
        return retail_result(photo, prediction, storage, hours)
    except (OSError, cv2.error, RuntimeError, KeyError) as exc:
        LOGGER.exception("Could not load or run the disease model")
        raise RuntimeError("Could not run the disease model.") from exc


@app.exception_handler(RuntimeError)
async def model_error(_request, _exc):
    return JSONResponse({"detail": "The scan could not run. Restart FreshLens and try again."}, status_code=503)


@app.get("/")
def home():
    static = ROOT / "static"
    html = (static / "index.html").read_text(encoding="utf-8")
    for name in ("style.css", "scanner.js"):
        revision = (static / name).stat().st_mtime_ns
        html = html.replace(f"/assets/{name}", f"/assets/{name}?v={revision}")
    return Response(html, media_type="text/html", headers={"Cache-Control": "no-store"})


@app.post("/api/scan")
async def scan(
    photo: UploadFile = File(...),
    storage: Annotated[Literal["room", "shade", "sun", "cold", "cool"], Form()] = "room",
    hours: Annotated[float, Form(ge=0, le=2160, allow_inf_nan=False)] = 0,
):
    return await run_in_threadpool(inspect, await image_bytes(photo), storage, hours)


def compare_uploads(colour, infrared):
    return compare(decode(colour), decode(infrared))


@app.post("/api/nir/compare")
async def nir_compare(photo: UploadFile = File(...), nir: UploadFile = File(...)):
    return await run_in_threadpool(compare_uploads, await image_bytes(photo), await image_bytes(nir))


def preview(data):
    return simulate(decode(data))


@app.post("/api/nir/simulate")
async def nir_simulate(photo: UploadFile = File(...)):
    data = await run_in_threadpool(preview, await image_bytes(photo))
    return Response(data, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.get("/api/produce-guide")
def produce_guide():
    return {
        "items": [
            {
                "id": pid, "name": p[0], "category": p[1],
                "roomDays": p[2], "coldDays": p[3], "storageTip": p[4],
            }
            for pid, p in PRODUCE_PROFILES.items()
        ]
    }
