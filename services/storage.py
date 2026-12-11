"""SQLite persistence for local and container demos."""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path

from services.domain import CATALOGUE, DEFAULTS, ZONES, iso, now
from services.ml.model import MODEL, risk_proxy

ROOT = Path(__file__).resolve().parents[1]


def path():
    return Path(os.getenv("FRESHLENS_DB", ROOT / "data" / "freshlens.sqlite3"))


@contextmanager
def database():
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(target, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize():
    with database() as db:
        db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS records (
          kind TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(kind,id)
        );
        CREATE TABLE IF NOT EXISTS media (
          id TEXT PRIMARY KEY, entity TEXT NOT NULL, image BLOB NOT NULL
        );
        """)
        db.execute("BEGIN IMMEDIATE")
        if not get(db, "setting", "config"):
            reset(db)


def all_of(db, kind):
    return [json.loads(row["payload"]) for row in db.execute("SELECT payload FROM records WHERE kind=? ORDER BY id", (kind,))]


def get(db, kind, key):
    row = db.execute("SELECT payload FROM records WHERE kind=? AND id=?", (kind, key)).fetchone()
    return json.loads(row["payload"]) if row else None


def put(db, kind, entry):
    db.execute("INSERT INTO records VALUES (?,?,?) ON CONFLICT(kind,id) DO UPDATE SET payload=excluded.payload",
               (kind, entry["id"], json.dumps(entry, ensure_ascii=False, allow_nan=False)))


def reset(db, seed=True):
    db.execute("DELETE FROM media")
    db.execute("DELETE FROM records")
    put(db, "setting", {"id": "config", **DEFAULTS})
    if not seed:
        return
    origin = now().replace(second=0, microsecond=0)
    key_batches = [
        ("spinach", 34, 9, .7, "Sahyadri Farms"), ("tomato", 58, 15, 1.3, "Nashik Growers"),
        ("banana", 46, 12, 1.8, "Jalgaon Produce"), ("okra", 28, 11, 2.9, "Pune Fresh Co."),
        ("mango", 32, 8, 3.7, "Konkan Orchards"), ("coriander", 15, 8, 1.9, "Sahyadri Farms")]
    for index in range(30):
        store = "andheri" if index < 16 else "powai"
        if index < len(key_batches):
            produce, qty, demand, remaining, supplier = key_batches[index]
        else:
            produce = list(CATALOGUE)[(index + 1) % len(CATALOGUE)]
            qty = 12 + ((index * 17) % 44)
            demand = qty / (2.2 + index % 4)
            remaining = 2.25 + (index * 1.17) % 5.8
            if index in (18, 19, 26):
                remaining = .8 + (index % 3) * .45
            supplier = ["Sahyadri Farms", "Pune Fresh Co.", "Nashik Growers"][index % 3]
        batch_id = f"FL-{101 + index}"
        zone = store + ("-cold" if index % 4 == 3 else "-ambient")
        arrival = origin - timedelta(days=3 + index % 3)
        price = CATALOGUE[produce][5]
        batch = {"id": batch_id, "produce": produce, "store": store, "zone": zone, "originalZone": zone,
                 "supplier": supplier, "arrivalAt": iso(arrival), "harvestAt": None,
                 "qty": qty, "initialQty": qty, "demand": round(demand, 1), "cost": round(price * .6),
                 "price": price, "simulated": True, "events": [
                     {"id": batch_id + "-received", "kind": "receipt", "at": iso(arrival), "qty": qty, "origin": "demo"}
                 ]}
        for seq, age_hours in enumerate((48, 24, 0)):
            check = origin - timedelta(hours=age_hours)
            estimate = remaining + .94 * age_hours / 24
            band = {"p10": round(max(0, estimate - .82), 1), "p50": round(estimate, 1), "p90": round(estimate + 1.05, 1)}
            batch["events"].append({"id": batch_id + f"-scan-{seq}", "kind": "scan", "at": iso(check), "origin": "demo",
                "prediction": {"at": iso(check), "rsl_days": band, "risk48h": risk_proxy(estimate),
                               "quality": {"reference_found": False, "warnings": [], "usable": True},
                               "temporal": {"compared": seq > 0, "shiftDays": .08 if seq else 0},
                               "confidence": "moderate" if seq else "limited", "model": MODEL}})
        if index in (3, 10, 17, 21):
            batch["events"].append({"id": batch_id + "-done", "kind": "action",
                "at": iso(origin - timedelta(hours=9)), "action": "prioritize", "outcome": "follow-up pending", "origin": "demo"})
        put(db, "batch", batch)
    for zone, detail in ZONES.items():
        for index in range(16):
            at = origin - timedelta(hours=(15-index) * 6)
            put(db, "env", {"id": f"{zone}-{index:02}", "zone": zone, "at": iso(at),
                            "temp": round(detail["temp"] + (index * .83 % 3.5) - 1.3, 1),
                            "humidity": 70 + index % 11, "simulated": True})
    for index, produce in enumerate(("tomato", "banana", "spinach")):
        put(db, "specimen", {"id": f"SP-DEMO-{index+1}", "produce": produce, "variety": ["Roma", "Robusta", "Palak"][index],
                             "source": "Collection demo", "batchId": None, "storage": "ambient",
                             "startAt": iso(origin - timedelta(days=index + 1)), "spoilageAt": None,
                             "photos": [], "simulated": True})
