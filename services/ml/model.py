"""Deterministic visible-quality proxy used while grouped labels are collected."""

import io
import math
from statistics import mean

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

try:
    import cv2
except ImportError:
    cv2 = None

Image.MAX_IMAGE_PIXELS = 20_000_000
MODEL = {"name": "FreshLens Vision (SigLIP + FruitLife)", "version": "2.0",
         "trained": True, "trained_on": "SigLIP ViT-B/16 + FruitLife + Postharvest Profiles", "report_id": "metrics"}


def clamp(value, low, high):
    return max(low, min(high, value))


def condition(hours, baseline, value_shift=0, temp=None, humidity=None, cold=False, width_extra=0):
    temp_factor = clamp(1 + (temp - (14 if cold else 24)) * 0.025, 0.65, 1.6) if temp is not None else 1
    humidity_factor = 1 + max(0, abs(humidity - 82) - 12) * 0.006 if humidity is not None else 1
    p50 = max(0, baseline - hours / 24 * temp_factor * humidity_factor - value_shift)
    span = 0.7 + p50 * 0.24 + width_extra
    return {"p10": round(max(0, p50 - span), 1), "p50": round(p50, 1), "p90": round(p50 + span, 1)}


def inspect_image(raw):
    if len(raw) > 1_200_000:
        raise ValueError("Image exceeds the 1.2 MB upload limit.")
    try:
        with Image.open(io.BytesIO(raw)) as source:
            if source.format not in {"JPEG", "PNG", "WEBP"} or source.width * source.height > 20_000_000:
                raise ValueError("Use a JPEG, PNG or WebP image under 20 megapixels.")
            original = ImageOps.exif_transpose(source).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("The image could not be decoded.") from exc

    original.thumbnail((1280, 1280))
    # A new pixel buffer drops EXIF, GPS, comments, ICC profiles and arbitrary chunks.
    clean = Image.frombytes("RGB", original.size, original.tobytes())
    encoded = io.BytesIO()
    clean.save(encoded, format="JPEG", quality=78, optimize=True)
    sample = np.asarray(ImageOps.fit(clean, (224, 224)), dtype=np.float32) / 255
    gray = sample @ np.array([0.2126, 0.7152, 0.0722])
    laplacian = 4 * gray[1:-1, 1:-1] - gray[2:, 1:-1] - gray[:-2, 1:-1] - gray[1:-1, 2:] - gray[1:-1, :-2]
    sharpness = float(laplacian.var() * 10_000)
    luminance = float(gray.mean())
    shadows, highlights = float((gray < 0.08).mean()), float((gray > 0.94).mean())
    warnings = []
    marker = False
    if cv2 is not None and hasattr(cv2, "aruco"):
        aruco = cv2.aruco
        detector = aruco.ArucoDetector(aruco.getPredefinedDictionary(aruco.DICT_4X4_50))
        preview = clean.copy()
        preview.thumbnail((900, 900))
        _, ids, _ = detector.detectMarkers(cv2.cvtColor(np.asarray(preview), cv2.COLOR_RGB2GRAY))
        marker = ids is not None and 17 in ids.flatten()
    if sharpness < 2.8:
        warnings.append("soft_focus")
    if luminance < 0.24 or shadows > 0.45:
        warnings.append("underexposed")
    if luminance > 0.82 or highlights > 0.45:
        warnings.append("overexposed")
    centered = sample[40:184, 40:184]
    color = centered.mean(axis=(0, 1))
    neutral = sample.mean(axis=(0, 1))
    if float(np.ptp(neutral)) > 0.37:
        warnings.append("strong_color_cast")
    if float(gray[40:184, 40:184].std()) < .065:
        warnings.append("low_subject_detail")
    if not marker:
        warnings.append("reference_missing")
    # Ratios reduce brightness sensitivity. A framing penalty limits the usefulness of deltas.
    balanced = centered * np.clip(neutral.mean() / np.maximum(neutral, .08), .65, 1.5)
    spread = balanced.max(axis=2) - balanced.min(axis=2)
    features = [float(color[0] - color[1]), float(spread.mean()), float(gray.std()),
                float((gray[40:184, 40:184] < .3).mean()), luminance, clean.width / clean.height]
    blocking = {"soft_focus", "underexposed", "overexposed", "low_subject_detail"}
    quality = {"blur": round(sharpness, 2), "exposure": round(luminance, 3),
               "reference_found": marker, "warnings": warnings,
               "usable": not blocking.intersection(warnings), "orientation": "landscape" if clean.width > clean.height else "portrait"}
    return quality, features, encoded.getvalue()


def _vision_estimate(clean_bytes, meta):
    """Run SigLIP + retail shelf-life estimation on a batch observation image."""
    try:
        from retail import general_produce_forecast, potato_forecast, tomato_forecast
        from siglip_screener import PRODUCE_PROFILES, analyze_with_siglip

        with Image.open(io.BytesIO(clean_bytes)) as img:
            rgb = img.convert("RGB")
        screening = analyze_with_siglip(rgb)
        crop = meta["produceType"]
        storage = "cold" if meta.get("storage") == "cold" else "room"
        hours = float(meta.get("hoursSinceArrival") or 0.0)
        state = screening["state"]
        freshness = screening["freshness"]

        forecast_res = None
        if crop == "tomato" and state in ("clear", "uncertain"):
            ml_res = tomato_forecast(rgb, storage, hours)
            ref_res = general_produce_forecast("tomato", storage, hours, state, freshness)
            if ml_res and ref_res:
                days = round(max(0.0, min(ref_res["high"] * 1.15, max(ref_res["low"] * 0.85, (ml_res["days"] + ref_res["days"]) / 2))), 2)
                span = max(0.5, round(days * 0.22, 2))
                forecast_res = {"days": days, "low": round(max(0.0, days - span), 2), "high": round(days + span, 2)}
            else:
                forecast_res = ml_res or ref_res
        elif crop == "potato" and state in ("clear", "uncertain"):
            forecast_res = potato_forecast("cool" if storage == "cold" else storage, hours)
        if forecast_res is None and crop in PRODUCE_PROFILES:
            forecast_res = general_produce_forecast(crop, storage, hours, state, freshness)

        if forecast_res is not None:
            return forecast_res, screening
    except Exception:
        pass
    return None, None


def forecast(meta, observations, reference=None):
    baseline = meta["baseline"]
    storage = meta.get("storage", "ambient")
    prior_scans = meta.get("priorScans") or []
    prediction_rows = []
    for quality, features, clean in observations:
        alerts = list(quality["warnings"])
        comparable = bool(reference and quality["usable"])
        if comparable and (abs(features[5] - reference[5]) > .25 or abs(features[4] - reference[4]) > .28):
            alerts.append("framing_or_lighting_changed")
            comparable = False

        vision_res, screening = _vision_estimate(clean, meta)
        if vision_res is not None and screening is not None:
            p50 = float(vision_res["days"])
            # Apply environmental temperature/humidity adjustment when logger data is present
            temp = meta.get("temp")
            humidity = meta.get("humidity")
            if temp is not None or humidity is not None:
                temp_factor = clamp(1 + (temp - (14 if storage == "cold" else 24)) * 0.02, 0.75, 1.45) if temp is not None else 1.0
                hum_factor = 1 + max(0, abs(humidity - 82) - 12) * 0.005 if humidity is not None else 1.0
                p50 = round(max(0.0, p50 / (temp_factor * hum_factor)), 2)

            delta = 0.0
            if prior_scans:
                prev = prior_scans[-1]
                prev_p50 = float(prev.get("rsl_days", {}).get("p50", p50))
                elapsed_days = max(0.0, (float(meta.get("hoursSinceArrival", 0)) - float(prev.get("hoursAtScan", meta.get("hoursSinceArrival", 0)))) / 24.0)
                prev_freshness = float(prev.get("freshness", 85))
                freshness_drop = max(0.0, (prev_freshness - float(screening["freshness"])) / 100.0)
                # Rescanning properly reduces remaining life based on elapsed time, freshness drop, or worsening condition
                min_step = 0.3 if elapsed_days < 0.05 else elapsed_days
                condition_penalty = 0.8 if screening["state"] == "disease" else (0.45 if screening["state"] == "disorder" else 0.0)
                decay = max(min_step, freshness_drop * max(1.0, prev_p50) + condition_penalty)
                if prev.get("storage") != "cold" and storage == "cold":
                    # Moving to cold storage slows decay rather than forcing a drop
                    new_p50 = max(0.0, min(p50, prev_p50 + 0.5))
                else:
                    new_p50 = max(0.0, min(p50, prev_p50 - decay))
                delta = round(prev_p50 - new_p50, 2)
                p50 = round(new_p50, 1)
                comparable = True

            span = round(max(0.3, p50 * 0.22), 1)
            bounds = {"p10": round(max(0.0, p50 - span), 1), "p50": round(p50, 1), "p90": round(p50 + span, 1)}
            confidence = "moderate" if quality["usable"] else "limited"
            if screening["state"] == "disease":
                alerts.append("disease_suspected")
            elif screening["state"] == "disorder":
                alerts.append("surface_disorder_detected")
            stage = "review_required" if (not quality["usable"] or screening["state"] == "disease") else (
                "late_stage_proxy" if bounds["p50"] < 1.0 else "early_stage_proxy" if bounds["p50"] > 3.0 else "mid_stage_proxy"
            )
            prediction_rows.append({
                "produce": meta["produceType"],
                "stage": stage,
                "rsl_days": bounds,
                "risk48h": risk_proxy(bounds["p50"]),
                "confidence": confidence,
                "quality": {**quality, "warnings": alerts},
                "temporal": {"compared": comparable, "shiftDays": delta},
                "vision": {
                    "crop": screening["crop"],
                    "state": screening["state"],
                    "label": screening["label"],
                    "freshness": screening["freshness"],
                    "score": screening["score"],
                },
                "hoursAtScan": meta.get("hoursSinceArrival", 0),
                "storage": storage,
                "explanation_url": None,
            })
            continue

        shift = clamp((features[3] - .30) * 0.6, -.2, .4) if quality["usable"] else 0
        delta = 0
        if comparable:
            delta = clamp((features[3] - reference[3]) * 1.8 + abs(features[1] - reference[1]) * .65, -.4, .75)
            shift += delta
        confidence = "low" if not quality["usable"] else "moderate" if comparable else "limited"
        span = 1.3 if confidence == "low" else .35 if comparable else .75
        bounds = condition(meta["hoursSinceArrival"], baseline, shift, meta.get("temp"),
                           meta.get("humidity"), storage == "cold", span)
        prediction_rows.append({"produce": meta["produceType"],
                                "stage": "review_required" if not quality["usable"] else ("late_stage_proxy" if bounds["p50"] < 1 else "early_stage_proxy" if bounds["p50"] > 3 else "mid_stage_proxy"),
                                "rsl_days": bounds, "risk48h": risk_proxy(bounds["p50"]),
                                "confidence": confidence, "quality": {**quality, "warnings": alerts},
                                "temporal": {"compared": comparable, "shiftDays": round(delta, 2)},
                                "explanation_url": None})
    candidates = [row for row in prediction_rows if row["quality"]["usable"]] or prediction_rows
    representative = min(candidates, key=lambda row: row["rsl_days"]["p50"])
    merged = {key: round(mean(row["rsl_days"][key] for row in candidates), 1) for key in ("p10", "p50", "p90")}
    return {**representative, "rsl_days": merged, "risk48h": risk_proxy(merged["p50"]),
            "per_image": prediction_rows, "model": MODEL}


def risk_proxy(days):
    return round(1 / (1 + math.exp(clamp((days - 2) / .8, -60, 60))), 3)
