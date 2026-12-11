"""Standalone inference contract. Demo forecasts are explicit and deterministic."""

import json
import math

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from .model import MODEL, forecast, inspect_image
from .trained_api import router as trained_router

app = FastAPI(title="FreshLens Inference", version="1.0")
app.include_router(trained_router, prefix="/v1")


def metadata(value):
    try:
        meta = json.loads(value)
        if not isinstance(meta, dict) or not isinstance(meta["produceType"], str) or not 1 <= len(meta["produceType"]) <= 60:
            raise ValueError
        baseline = meta.get("baseline", 5)
        values = {"baseline": (baseline, .1, 120), "hoursSinceArrival": (meta["hoursSinceArrival"], 0, 87600),
                  "temp": (meta.get("temp"), -40, 80), "humidity": (meta.get("humidity"), 0, 100)}
        for key, (number, lower, upper) in values.items():
            if number is None and key in {"temp", "humidity"}:
                continue
            if isinstance(number, bool) or not isinstance(number, (int, float)) or not lower <= number <= upper:
                raise ValueError
            meta[key] = number
        if meta.get("storage", "ambient") not in ("ambient", "cold"):
            raise ValueError
        reference = meta.get("referenceFeatures")
        if reference is not None and (not isinstance(reference, list) or len(reference) != 6 or
                                      any(not isinstance(n, (int, float)) or not math.isfinite(n) or abs(n) > 100 for n in reference)):
            raise ValueError
        return meta
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        raise HTTPException(422, "Invalid prediction metadata.") from exc


@app.get("/v1/health")
def health():
    return {"status": "ok", "model": MODEL}


@app.get("/v1/model-card")
def model_card():
    return {"model": MODEL, "target": "days until first visible spoilage",
            "interval": "Illustrative, uncalibrated", "internal_quality": "not measured"}


@app.post("/v1/explain")
def explain():
    return {"available": False, "reason": "Grad-CAM requires a fitted image backbone.", "model": MODEL}


@app.post("/v1/predict")
async def predict(request: Request):
    async with request.form(max_files=3, max_fields=4) as form:
        images = form.getlist("images[]") or form.getlist("images")
        if not 1 <= len(images) <= 3 or any(not isinstance(image, UploadFile) for image in images):
            raise HTTPException(422, "Send one to three images in images[].")
        meta = metadata(form.get("metadata", ""))
        try:
            observations = [await run_in_threadpool(inspect_image, await image.read(1_200_001)) for image in images]
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    return forecast(meta, observations, meta.get("referenceFeatures"))
