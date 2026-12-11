"""Predict days until FruitLife's visible-quality stage 2 from calibrated measurements."""
import argparse
import csv
import json
import math
from pathlib import Path

PHOTO = ("fruit_L", "fruit_a", "fruit_b", "area_cm2_raw")
KEYS = ("species", "storage", "elapsed_hours")
MODES = ("metadata", "current", "repeat")


def numeric(row, key):
    try:
        value = float(row[key])
    except (KeyError, ValueError, TypeError) as error:
        raise ValueError(f"{key} needs a numeric value") from error
    if not math.isfinite(value):
        raise ValueError(f"{key} must be finite")
    return value


def features(row, mode):
    species, storage = row["species"], row["storage"]
    days = numeric(row, "elapsed_hours") / 24
    if days < 0:
        raise ValueError("elapsed_hours must be at least zero")
    result = {
        f"species={species}": 1.0, f"storage={storage}": 1.0,
        f"pair={species}/{storage}": 0.5,
        "elapsed_days_feature": math.log1p(days),
    }
    if mode != "metadata":
        result.update({key: numeric(row, key) for key in PHOTO})
        if not 0 <= result["fruit_L"] <= 100 or result["area_cm2_raw"] <= 0:
            raise ValueError("fruit_L must be 0–100 and area_cm2_raw must be positive")
        result["area_cm2_raw"] = math.log(result["area_cm2_raw"])
    if mode == "repeat":
        reference = {key: numeric(row, f"reference_{key}") for key in PHOTO}
        if not 0 <= reference["fruit_L"] <= 100 or reference["area_cm2_raw"] <= 0:
            raise ValueError("Reference lightness must be 0–100 and area must be positive")
        reference["area_cm2_raw"] = math.log(reference["area_cm2_raw"])
        result.update({f"delta_{key}": result[key] - reference[key] for key in PHOTO})
    return result


def point(model, row):
    f = features(row, model["mode"])
    score = model["intercept"] + sum(f.get(key, 0.0) * value for key, value in model["coefficients"].items())
    days = float(row["elapsed_hours"]) / 24
    if model["target"] == "remaining":
        return max(0.0, score)
    transition = math.exp(min(score, 10.0)) if model["target"] == "log_transition" else score
    return max(0.0, transition - days)


def predict(model, row):
    row = dict(row)
    for key, choices in model["categories"].items():
        row[key] = str(row.get(key, "")).strip().lower()
        if row[key] not in choices:
            raise ValueError(f"{key} must be one of {', '.join(choices)}")
    combination = row["species"] + "/" + row["storage"]
    if combination not in model["max_elapsed_hours"]:
        raise ValueError(f"No training support for {combination}")
    age = numeric(row, "elapsed_hours")
    warnings = []
    if age > model["max_elapsed_hours"][combination]:
        warnings.append("elapsed_hours exceeds the training range for this species and storage")
    if model["mode"] == "repeat":
        reference_age = numeric(row, "reference_elapsed_hours")
        if not 0 <= reference_age < age:
            raise ValueError("The reference must be an earlier photo of the same specimen")
    center = point(model, row)
    radius = model["interval_radius_days"]
    return {"days": center, "lower_days": max(0.0, center - radius), "upper_days": center + radius, "warnings": warnings}


def load_model(path):
    model = json.loads(Path(path).read_text())
    if model.get("schema_version") != 1:
        raise ValueError("Unsupported FreshLens model format")
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements", type=Path, help="CSV containing the model's input columns")
    parser.add_argument("--model", type=Path, default=Path(__file__).with_name("model.json"))
    args = parser.parse_args()
    model = load_model(args.model)
    with args.measurements.open(newline="", encoding="utf-8-sig") as file:
        for line, row in enumerate(csv.DictReader(file), start=2):
            try:
                print(json.dumps({"line": line, **predict(model, row)}, allow_nan=False))
            except ValueError as error:
                parser.exit(2, f"CSV line {line}: {error}\n")


if __name__ == "__main__":
    main()
