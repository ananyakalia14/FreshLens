"""FruitLife visual-quality forecast and inspection-first retail priorities."""

from functools import lru_cache
import json
import math

import numpy as np

from shelf_input import frame
from siglip_screener import PRODUCE_PROFILES
from tray import crop_region
from vision import MODELS, encode, normalise

SELL_TODAY_DAYS = 1
POTATO_WINDOWS = {"room": (7, 14), "cool": (21, 35)}


@lru_cache
def shelf_head():
    return json.loads((MODELS / "shelf-life.json").read_text(encoding="utf-8"))


def tomato_forecast(photo, storage, hours):
    if storage not in ("room", "shade", "sun"):
        return None
    head = shelf_head()
    encoding = encode(frame(photo)[None])[0]
    inputs = {"species=tomato": 1., f"storage={storage}": 1., f"pair=tomato:{storage}": .5,
              "age": math.log1p(hours / 24)}
    features = np.array([*[inputs.get(key, 0.) for key in head["features"]], *normalise(encoding[:-2]) * 5,
                         (encoding[-1] - encoding[-2]) / 10])
    target = head["intercept"] + np.dot(head["coefficients"], features)
    days = max(0., float(np.expm1(np.clip(target, -5, 5)) if head.get("target_transform", "log") == "log" else target))
    radius = head["range_half_width_days"]
    stage = head["stage_intercept"] + np.dot(head["stage_coefficients"], features)
    return {"days": round(days, 2), "low": round(max(0, days - radius), 2),
            "high": round(days + radius, 2), "review": bool(stage >= math.log(3))}


def potato_forecast(storage, hours):
    if storage not in POTATO_WINDOWS:
        return None
    start, end = POTATO_WINDOWS[storage]
    age = hours / 24
    low = max(0., start - age)
    high = max(0., end - age)
    return {"days": round((low + high) / 2, 2), "low": round(low, 2), "high": round(high, 2),
            "review": high <= 0, "basis": "storage"}


def general_produce_forecast(crop, storage, hours, state, freshness=None):
    profile = PRODUCE_PROFILES.get(crop)
    if not profile:
        return None
    _, _, room_days, cold_days, _ = profile
    storage_mult = {"room": 1.0, "shade": 0.9, "sun": 0.55, "cold": cold_days / max(0.1, room_days),
                    "cool": cold_days / max(0.1, room_days)}.get(storage, 1.0)
    if state == "clear":
        cond_mult = 0.9 + ((freshness or 85) - 70) * 0.005
        cond_mult = max(0.85, min(1.05, cond_mult))
    elif state in ("disorder", "uncertain"):
        cond_mult = 0.45
    elif state == "disease":
        cond_mult = 0.20
    else:
        return None
    age = hours / 24
    days = max(0.0, room_days * storage_mult * cond_mult - age)
    span = max(0.4, round(days * 0.25, 2))
    return {
        "days": round(days, 2),
        "low": round(max(0.0, days - span), 2),
        "high": round(days + span, 2),
        "review": state in ("disease", "disorder") or days <= 0,
        "basis": "vision",
    }


def _daily_guidance(crop, state, forecast):
    profile = PRODUCE_PROFILES.get(crop)
    storage_tip = profile[4] if profile else "Store in a cool, dry, ventilated place."
    room_days = profile[2] if profile else None
    cold_days = profile[3] if profile else None
    if state == "clear":
        if forecast and forecast["days"] <= 1.5:
            daily_tip = "Looks healthy with no visible disease — best used within 1–2 days."
        else:
            daily_tip = "Fresh & no visible disease detected — safe to eat or cook normally."
    elif state == "disorder":
        daily_tip = "Minor surface damage or bruising visible — trim affected area and use soon."
    elif state == "disease":
        daily_tip = "Possible disease or rot visible — inspect closely and discard moldy or soft parts."
    else:
        daily_tip = "Inspect the other side in good light before storing or cooking."
    return {"storageTip": storage_tip, "dailyTip": daily_tip, "roomDays": room_days, "coldDays": cold_days}


def sale_priority(forecast):
    if not forecast:
        return "inspect"
    if forecast["review"] or forecast["days"] <= 0:
        return "hold"
    return "sell_today" if forecast["days"] <= SELL_TODAY_DAYS else "sell_first"


def retail_result(photo, result, storage, hours):
    context = {"storage": storage, "hoursSinceArrival": hours}
    if result["state"] == "tray":
        crop = result.get("crop", "tomato")
        for item in result["items"]:
            flagged = item["darkPatch"] or item["finding"]
            candidate = None
            if not flagged:
                if crop == "tomato":
                    candidate = tomato_forecast(crop_region(photo, item["box"]), storage, hours)
                elif crop == "potato":
                    candidate = potato_forecast(storage, hours)
            priority = "hold" if flagged else sale_priority(candidate)
            if crop == "potato" and priority != "hold" and item.get("screen") != "clear":
                priority = "inspect"
            item["action"] = priority
            item["shelfLife"] = None if priority == "hold" and crop == "tomato" else candidate
        held = sum(item["action"] == "hold" for item in result["items"])
        forecasts = [item["shelfLife"] for item in result["items"] if item["shelfLife"]]
        shortest = min(forecasts, key=lambda forecast: forecast["days"], default=None)
        matches = any(item["finding"] and item["finding"]["state"] == "disease" for item in result["items"])
        clear_count = sum(not item["darkPatch"] and not item["finding"] and item.get("screen") == "clear"
                          for item in result["items"])
        screen = ("suspected" if matches else "no_match" if clear_count == len(result["items"]) else
                  "partial_clear" if clear_count else "inconclusive")
        action = "sort" if held else "inspect" if crop == "potato" and screen != "no_match" else sale_priority(shortest)
        guide = _daily_guidance(crop, "disease" if matches else "clear" if clear_count == len(result["items"]) else "uncertain", shortest)
        return {**result, "held": held, "clearCount": clear_count, "action": action,
                "shelfLife": shortest, "diseaseStatus": screen, **guide, **context}

    state = result["state"]
    crop = result.get("crop")
    freshness = result.get("freshness")
    forecast = None
    if state in ("clear", "uncertain"):
        if crop == "tomato":
            ml_forecast = tomato_forecast(photo, storage, hours)
            ref = general_produce_forecast("tomato", storage, hours, state, freshness)
            if ml_forecast and ref:
                days = round(max(0.0, min(ref["high"] * 1.15, max(ref["low"] * 0.85, (ml_forecast["days"] + ref["days"]) / 2))), 2)
                span = max(0.5, round(days * 0.22, 2))
                forecast = {"days": days, "low": round(max(0.0, days - span), 2), "high": round(days + span, 2),
                            "review": ml_forecast["review"] or days <= 0, "basis": "validated"}
            else:
                forecast = ml_forecast or ref
        elif crop == "potato":
            forecast = potato_forecast(storage, hours)
    if forecast is None and crop in PRODUCE_PROFILES:
        forecast = general_produce_forecast(crop, storage, hours, state if state in ("clear", "uncertain", "disorder", "disease") else "uncertain", freshness)
    disease = "suspected" if state == "disease" else "no_match" if state == "clear" else "inconclusive"
    action = "hold" if state in ("disease", "disorder") else "inspect" if state != "clear" else sale_priority(forecast)
    if forecast and sale_priority(forecast) == "hold":
        action = "hold"
    guide = _daily_guidance(crop, state, forecast)
    return {**result, "action": action, "shelfLife": forecast, "diseaseStatus": disease, **guide, **context}
