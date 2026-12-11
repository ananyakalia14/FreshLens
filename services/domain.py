"""Reproducible retail decisions and paired store simulation."""

import random
from datetime import datetime, timedelta, timezone
from statistics import mean

from services.ml.model import clamp, condition, risk_proxy

CATALOGUE = {
    "tomato": ["Tomato", "टमाटर", "🍅", 6, 10, 54],
    "banana": ["Banana", "केला", "🍌", 5, 6, 66],
    "potato": ["Potato", "आलू", "🥔", 15, 22, 38],
    "onion": ["Onion", "प्याज़", "🧅", 18, 26, 45],
    "okra": ["Okra", "भिंडी", "🫛", 4, 7, 78],
    "spinach": ["Spinach", "पालक", "🥬", 2.8, 6, 52],
    "coriander": ["Coriander", "धनिया", "🌿", 3, 6, 78],
    "green-chilli": ["Green chilli", "हरी मिर्च", "🌶️", 6, 12, 100],
    "mango": ["Mango", "आम", "🥭", 6, 12, 110],
    "guava": ["Guava", "अमरूद", "🍐", 6, 10, 76],
    "papaya": ["Papaya", "पपीता", "🍈", 5, 9, 80],
    "lemon": ["Lemon", "नींबू", "🍋", 10, 18, 84],
}
STORES = {"andheri": {"name": "Andheri West", "hi": "अंधेरी पश्चिम", "code": "MUM-01", "transferDemand": 1.45},
          "powai": {"name": "Powai", "hi": "पवई", "code": "MUM-02", "transferDemand": 1.2}}
ZONES = {store + "-" + storage: {"store": store, "storage": storage, "temp": temp, "capacity": capacity}
         for store in STORES for storage, temp, capacity in (("ambient", 26, 900), ("cold", 14, 180))}
DEFAULTS = {"sellNow": 1, "soon": 2, "watch": 4, "marginFloor": 12, "markdownMax": 30,
            "coldFreeKg": 60, "transferFee": 4, "restockDays": 2}
ACTIONS = {"verify", "prioritize", "markdown", "cold", "transfer", "redirect", "hold", "compost", "reduce"}


def now():
    return datetime.now(timezone.utc)


def iso(date=None):
    return (date or now()).isoformat(timespec="seconds")


def date(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def days_since(when, at=None):
    return max(0, ((at or now()) - date(when)).total_seconds() / 86400)


def observation(prediction, at=None):
    elapsed = days_since(prediction["at"], at)
    return {key: round(max(0, prediction["rsl_days"][key] - elapsed), 1) for key in ("p10", "p50", "p90")}


def current_readings(batch, readings, at=None):
    at = at or now()
    start = max(date(batch["arrivalAt"]), at - timedelta(days=7))
    legs = storage_legs(batch)
    selected = []
    for entry in readings:
        if entry.get("simulated") and not batch.get("simulated"):
            continue
        stamp = date(entry["at"])
        if start <= stamp <= at and entry["zone"] == zone_at(legs, stamp):
            selected.append(entry)
    return selected


def storage_legs(batch):
    prior_zone = batch.get("originalZone", batch["zone"])
    moves = [(date(event["at"]), event["zone"]) for event in batch["events"] if event["kind"] == "movement"]
    return [(date(batch["arrivalAt"]), prior_zone), *sorted(moves, key=lambda move: move[0])]


def zone_at(legs, stamp):
    return next((zone for changed, zone in reversed(legs) if changed <= stamp), legs[0][1])


def environmental_summary(batch, readings, at=None):
    applicable = current_readings(batch, readings, at)
    return {"temp": round(mean(row["temp"] for row in applicable), 2) if applicable else None,
            "humidity": round(mean(row["humidity"] for row in applicable), 2) if applicable else None,
            "count": len(applicable)}


def baseline(batch):
    return CATALOGUE[batch["produce"]][4 if ZONES[batch["zone"]]["storage"] == "cold" else 3]


def projection(batch, readings=(), at=None):
    at = at or now()
    env = environmental_summary(batch, readings, at)
    scans = [entry for entry in batch["events"] if entry["kind"] == "scan" and date(entry["at"]) <= at]
    if scans:
        latest = max(scans, key=lambda entry: date(entry["at"]))
        bounds = observation(latest["prediction"], at)
        newer = [entry for entry in current_readings(batch, readings, at) if date(entry["at"]) > date(latest["at"])]
        if newer:
            shift = clamp((mean(entry["temp"] for entry in newer) - ZONES[batch["zone"]]["temp"]) * .025 * days_since(latest["at"], at), -.8, .8)
            bounds = {key: round(max(0, value - shift), 1) for key, value in bounds.items()}
        source, confidence = "observation", latest["prediction"]["confidence"]
        vision_info = latest["prediction"].get("vision")
    else:
        bounds = condition(days_since(batch["arrivalAt"], at) * 24, baseline(batch),
                           temp=env["temp"], humidity=env["humidity"],
                           cold=ZONES[batch["zone"]]["storage"] == "cold", width_extra=1)
        source, confidence = "context", "low"
        vision_info = None
    if any(entry["kind"] == "spoilage" for entry in batch["events"]):
        bounds = dict.fromkeys(("p10", "p50", "p90"), 0)
        source, confidence = "recorded", "observed"
    return {"rsl_days": bounds, "risk48h": risk_proxy(bounds["p50"]), "confidence": confidence,
            "source": source, "environment": env, "vision": vision_info}


def rank_batch(batch, readings=(), settings=DEFAULTS, at=None):
    prediction = projection(batch, readings, at)
    bounds = prediction["rsl_days"]
    p10, p50 = bounds["p10"], bounds["p50"]
    quantity, demand = batch["qty"], batch["demand"]
    cost, price = batch["cost"], batch["price"]
    days_to_sell = quantity / demand if demand else None
    gap = round(days_to_sell - p50, 1) if days_to_sell is not None else None
    at_risk = max(0, quantity - demand * p50)
    vision_state = (prediction.get("vision") or {}).get("state")
    urgency = "sell-now" if (p50 < settings["sellNow"] or vision_state == "disease") else "soon" if p50 <= settings["soon"] or p10 < .4 else "watch" if (p50 <= settings["watch"] or vision_state == "disorder") else "healthy"
    pending = p10 < 1.2 or at_risk > quantity * .18 or vision_state in ("disease", "disorder")
    monitor = "verify" if prediction["confidence"] == "low" else "inspect" if (urgency == "sell-now" or vision_state == "disease") else "observe" if (urgency in ("soon", "watch") or vision_state == "disorder") else "routine"
    (name, _, _, ambient_days, cold_days, _) = CATALOGUE[batch["produce"]]
    transfer_store = next(store for store in STORES if store != batch["store"])
    floor = settings["marginFloor"] / 100
    price_floor = cost / max(.01, 1 - floor)
    max_discount = min(settings["markdownMax"], max(0, (1 - price_floor / price) * 100)) if price else 0
    is_ambient = ZONES[batch["zone"]]["storage"] == "ambient"
    cold_gain = min(2, (cold_days - ambient_days) * .32)
    window = max(.15, p50)
    actual_spoilage = prediction["source"] == "recorded"
    options = []

    def option(kind, rate, life, unit_price, fee=0, eligible=True, reason="", discount=None):
        sold = min(quantity, max(0, rate * life))
        value = (unit_price - fee) * sold - quantity * cost
        options.append({"kind": kind, "soldKg": round(sold, 1), "leftKg": round(quantity - sold, 1),
                        "value": round(value), "eligible": bool(eligible), "reason": reason,
                        "discount": discount})

    option("hold", demand, p50, price)
    option("prioritize", demand * 1.25, p50, price, eligible=pending and not actual_spoilage)
    for discount in (10, 20, 30):
        option("markdown", demand * (1 + discount / 45), p50, price * (1 - discount / 100),
               eligible=pending and discount <= max_discount and not actual_spoilage,
               reason="margin_floor" if discount > max_discount else "", discount=discount)
    option("cold", demand, window + cold_gain, price, .75,
           pending and is_ambient and quantity <= settings["coldFreeKg"] and cold_gain > 0 and not actual_spoilage,
           "storage_capacity" if quantity > settings["coldFreeKg"] or not is_ambient else "")
    option("transfer", demand * STORES[transfer_store]["transferDemand"], max(0, p50 - .35), price,
           settings["transferFee"], pending and p10 >= .35 and not actual_spoilage)
    preferred = max((option for option in options if option["eligible"]), key=lambda item: item["value"])
    if actual_spoilage:
        action = "compost"
    elif p50 < .35 and quantity > 0:
        action = "verify"
    elif prediction["confidence"] == "low" and (pending or p50 < 2):
        action = "verify"
    else:
        action = preferred["kind"]
    recorded_disposal = sum(event["qty"] for event in batch["events"] if event["kind"] == "disposal")
    return {"id": batch["id"], "produce": batch["produce"], "name": name, "prediction": prediction,
            "qty": quantity, "demandDays": round(days_to_sell, 1) if days_to_sell is not None else None,
            "gap": gap, "atRiskKg": round(at_risk, 1), "exposure": round(at_risk * cost),
            "bucket": urgency, "monitor": monitor, "action": action,
            "options": options, "preferred": preferred, "destination": transfer_store,
            "replenishmentReview": pending and (gap is None or gap > settings["restockDays"]),
            "completed": sum(entry["kind"] == "action" for entry in batch["events"]),
            "disposedKg": round(recorded_disposal, 1)}


def coordinator(batches, readings, settings, store=None):
    scoped = [batch for batch in batches if not store or batch["store"] == store]
    rows = [rank_batch(batch, readings, settings) for batch in scoped]
    rows.sort(key=lambda row: (row["qty"] <= 0, row["prediction"]["rsl_days"]["p50"], -row["exposure"], row["id"]))
    return {"rows": rows, "trace": ["load_batch_history", "estimate_remaining_quality",
            "calculate_sellability_gap", "compare_interventions", "rank_fefo"],
            "engine": "deterministic-coordinator-v1"}


def counterfactual(batch, readings, reduction, cooling):
    recorded = projection(batch, readings)
    mean_temp = recorded["environment"]["temp"]
    hours = days_since(batch["arrivalAt"]) * 24
    reduced_hours = min(reduction, hours)
    current_temp = mean_temp if mean_temp is not None else ZONES[batch["zone"]]["temp"]
    cooler_temp = current_temp - cooling
    initial = condition(hours, baseline(batch), temp=current_temp, humidity=recorded["environment"]["humidity"],
                        cold=ZONES[batch["zone"]]["storage"] == "cold")["p50"]
    alternative = condition(hours - reduced_hours, baseline(batch), temp=cooler_temp,
                            humidity=recorded["environment"]["humidity"],
                            cold=ZONES[batch["zone"]]["storage"] == "cold")["p50"]
    difference = round(max(0, alternative - initial), 1)
    actual = recorded["rsl_days"]["p50"]
    return {"actual": actual, "alternative": round(actual + difference, 1), "difference": difference,
            "startingTemp": current_temp, "alternativeTemp": cooler_temp, "hoursReduced": round(reduced_hours, 1),
            "environmentSource": "logger" if mean_temp is not None else "zone_assumption",
            "confidence": "uncalibrated", "simulation": True}


def simulate(days, runs, demand, delivery, restock, elasticity, seed, unit_cost=39, unit_price=65):
    """Use identical stochastic inventory, spoilage times and demand for both policies."""
    rng = random.Random(seed)
    samples = {"fifo": [], "fefo": []}
    for _ in range(runs):
        scenario = []
        for day in range(days):
            lots = []
            if day % restock == 0:
                for _ in range(2):
                    quantity = max(1, rng.gauss(delivery / 2, delivery * .08))
                    life = max(1, rng.gauss(3.8, 1.15))
                    lots.append((quantity, life, rng.gauss(0, .58)))
            scenario.append((lots, max(0, rng.gauss(demand, demand * .25))))
        for policy in samples:
            stock, waste, revenue, acquired = [], 0.0, 0.0, 0.0
            daily = []
            for day, (lots, base_demand) in enumerate(scenario):
                for qty, life, error in lots:
                    stock.append({"qty": qty, "expiry": day + life, "signal": day + max(0, life + error), "arrival": day})
                    acquired += qty
                waste += sum(lot["qty"] for lot in stock if lot["expiry"] <= day)
                stock = [lot for lot in stock if lot["expiry"] > day and lot["qty"] > 0]
                order = sorted(stock, key=lambda lot: lot["signal"] if policy == "fefo" else lot["arrival"])
                discount = .15 if policy == "fefo" and order and order[0]["signal"] - day <= 1.3 else 0
                remaining = base_demand * (1 + elasticity * discount)
                for lot in order:
                    sale = min(lot["qty"], remaining)
                    lot["qty"] -= sale
                    remaining -= sale
                    revenue += sale * unit_price * (1 - discount if lot["signal"] - day <= 1.3 else 1)
                daily.append(waste)
            remaining_stock = sum(lot["qty"] for lot in stock)
            samples[policy].append((waste, revenue - (acquired - remaining_stock) * unit_cost, daily, remaining_stock))
    result = {}
    for policy, scores in samples.items():
        spread = sorted(item[0] for item in scores)
        result[policy] = {"waste": round(mean(spread), 1), "wasteCost": round(mean(spread) * unit_cost),
                          "margin": round(mean(item[1] for item in scores)),
                          "endingInventory": round(mean(item[3] for item in scores), 1),
                          "band": [round(spread[int((runs - 1) * q)], 1) for q in (.1, .9)],
                          "series": [round(mean(item[2][day] for item in scores), 1) for day in range(days)]}
    paired = sorted(fifo[0] - fefo[0] for fifo, fefo in zip(samples["fifo"], samples["fefo"], strict=True))
    result["difference"] = {"kg": round(mean(paired), 1), "cost": round(mean(paired) * unit_cost),
                            "band": [round(paired[int((runs - 1) * q)], 1) for q in (.1, .9)]}
    return {**result, "simulation": True}
