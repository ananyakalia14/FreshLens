"""Serve the trained FruitLife regression with its calibrated-input contract."""
import csv
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, FiniteFloat, Field

from .trained.predict import load_model, predict

ASSETS = Path(__file__).with_name("trained")
MODEL = load_model(ASSETS / "model.json")
EVALUATION = json.loads((ASSETS / "evaluation.json").read_text())
with (ASSETS / "example.csv").open(newline="", encoding="utf-8") as file:
    EXAMPLE = next(csv.DictReader(file))

router = APIRouter(tags=["Trained FruitLife model"])


class Measurement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    species: str = Field(min_length=1, max_length=60)
    storage: str = Field(min_length=1, max_length=20)
    elapsed_hours: FiniteFloat = Field(ge=0)
    fruit_L: FiniteFloat = Field(ge=0, le=100)
    fruit_a: FiniteFloat
    fruit_b: FiniteFloat
    area_cm2_raw: FiniteFloat = Field(gt=0)


@router.get("/trained")
def details():
    return {
        "name": "FreshLens trained one-scan model",
        "dataset_doi": MODEL["dataset_doi"],
        "mode": MODEL["mode"],
        "target": "Days to FruitLife visible-quality stage 2",
        "combinations": sorted(MODEL["max_elapsed_hours"]),
        "example": EXAMPLE,
        "validation": {
            "nested_mae_days": EVALUATION["nested_cv_specimen_mae_days"]["current"],
            "nested_specimens": len(EVALUATION["development_specimens"]),
            "reserved_mae_days": EVALUATION["reserved_point_mae_days"]["current"],
            "reserved_specimens": len(EVALUATION["calibration_specimens"]),
            "interval_coverage_verified": False,
        },
    }


@router.post("/trained")
def forecast_measurements(measurement: Measurement):
    try:
        return predict(MODEL, measurement.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
