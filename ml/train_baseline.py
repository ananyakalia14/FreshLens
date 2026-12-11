"""Evaluate the CPU baseline on a human-labelled FreshLens Studio export."""

import argparse
import csv
import hashlib
import io
import json
import math
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, precision_score, recall_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from services.ml.model import inspect_image

VARIANTS = ("Single RGB image", "Temporal RGB", "Temporal RGB + cold chain")


def read_rows(path):
    with zipfile.ZipFile(path) as archive:
        source = io.StringIO(archive.read("manifest.csv").decode("utf-8-sig"))
        labelled = [row for row in csv.DictReader(source) if row["simulated"].lower() == "false"
                    and row["quality_usable"].lower() == "true" and row["rsl_days"]]
        hashes = {}
        rows = []
        for row in labelled:
            group = row["batch_id"] or row["specimen_id"]
            photo_info = archive.getinfo(row["image"])
            if photo_info.file_size > 1_200_000:
                raise ValueError("Image exceeds the Studio export image size limit.")
            raw = archive.read(photo_info)
            digest = hashlib.sha256(raw).hexdigest()
            if digest in hashes and hashes[digest] != group:
                raise ValueError("An identical image appears under different groups. Review labels first.")
            hashes[digest] = group
            target = float(row["rsl_days"])
            timestamp = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
            if not math.isfinite(target) or target < 0 or row["split"] not in {"train", "val", "test"}:
                raise ValueError("An observed label or split is invalid.")
            quality, image_features, _ = inspect_image(raw)
            if quality["usable"]:
                rows.append({**row, "group": group, "target": target, "at": timestamp.timestamp(),
                             "pixels": image_features})
    return sorted(rows, key=lambda row: (row["at"], row["specimen_id"]))


def design(rows, variant):
    first = {}
    result = []
    for row in rows:
        previous = first.get(row["specimen_id"])
        first.setdefault(row["specimen_id"], row)
        feature = {f"image_{index}": value for index, value in enumerate(row["pixels"])}
        feature["produce"] = row["produce"]
        if variant >= 1:
            feature["has_reference"] = float(bool(previous))
            if previous:
                feature["hours_after_reference"] = min(168, (row["at"] - previous["at"]) / 3600)
                for index, (current, initial) in enumerate(zip(row["pixels"], previous["pixels"], strict=True)):
                    feature[f"delta_{index}"] = current - initial
        if variant >= 2:
            feature["storage"] = row["storage"]
            feature["hours"] = min(336, float(row["hours_since_start"]))
            for column in ("temp_c", "humidity_pct"):
                value = float(row[column]) if row[column] else None
                feature[f"has_{column}"] = float(value is not None)
                if value is not None and math.isfinite(value):
                    feature[column] = value
        result.append(feature)
    return result


def model():
    return make_pipeline(DictVectorizer(sparse=False), StandardScaler(), Ridge(alpha=4.0))


def value(number):
    return round(float(number), 4)


def audit_splits(rows):
    group_split, specimen_group = {}, {}
    for entry in rows:
        group = entry["group"]
        if group_split.setdefault(group, entry["split"]) != entry["split"]:
            raise ValueError("A batch or specimen crosses the supplied split boundaries.")
        if specimen_group.setdefault(entry["specimen_id"], group) != group:
            raise ValueError("A specimen is assigned to more than one group.")
    counts = {split: sum(current == split for current in group_split.values()) for split in ("train", "val", "test")}
    if any(counts[split] < minimum for split, minimum in {"train": 6, "val": 4, "test": 3}.items()):
        raise ValueError(f"Need at least 6 train, 4 calibration and 3 independent test groups. Have {counts}.")
    return counts


def score(rows, features, labels, train, val, test):
    groups = np.array([row["group"] for row in rows])
    cv_errors = []
    for fit, valid in GroupKFold(n_splits=3).split(train, groups=groups[train]):
        fitting, validating = train[fit], train[valid]
        pipeline = model().fit(features[fitting].tolist(), labels[fitting])
        cv_errors.append(mean_absolute_error(labels[validating], np.maximum(0, pipeline.predict(features[validating].tolist()))))
    pipeline = model().fit(features[train].tolist(), labels[train])
    estimated_val = np.maximum(0, pipeline.predict(features[val].tolist()))
    absolute_error = np.abs(labels[val]-estimated_val)
    group_errors = [float(max(absolute_error[groups[val] == group])) for group in sorted(set(groups[val]))]
    # Conformal scores use independent calibration groups. Each score covers the worst photo in its group.
    level = min(len(group_errors) - 1, math.ceil((len(group_errors) + 1) * .8) - 1)
    radius = sorted(group_errors)[level]
    predicted = np.maximum(0, pipeline.predict(features[test].tolist()))
    actual = labels[test]
    covered = np.abs(predicted-actual) <= radius
    hits = predicted <= 2
    positive = actual <= 2
    lead = defaultdict(list)
    produce = defaultdict(list)
    for index, prediction, label in zip(test, predicted, actual, strict=True):
        row = rows[index]
        produce[row["produce"]].append(abs(prediction-label))
        if prediction <= 2 and label > 0:
            lead[row["group"]].append(label)
    metrics = {"maeDays": value(mean_absolute_error(actual, predicted)),
               "leadTimeDays": value(np.mean([max(values) for values in lead.values()])) if lead else None,
               "riskPrecision": value(precision_score(positive,hits,zero_division=0)) if hits.any() else None,
               "riskRecall": value(recall_score(positive,hits,zero_division=0)) if positive.any() else None,
               "intervalCoverage": value(np.mean(covered)),
               "groupIntervalCoverage": value(np.mean([all(covered[groups[test] == group]) for group in sorted(set(groups[test]))])),
               "nominalIntervalCoverage": .8, "intervalRadiusDays": value(radius),
               "groupsWithEarlyFlag": len(lead), "testGroups": len(set(groups[test])),
               "trainGroupKFoldMAE": [value(error) for error in cv_errors],
               "produceMAE": {key: {"mae": value(np.mean(entries)), "n": len(entries)} for key, entries in produce.items()}}
    return metrics


def evaluate(path):
    rows = read_rows(path)
    counts = audit_splits(rows)
    labels = np.array([row["target"] for row in rows])
    sets = [np.array([i for i, row in enumerate(rows) if row["split"] == item]) for item in ("train", "val", "test")]
    ablations = []
    for index, variant in enumerate(VARIANTS):
        features = np.array(design(rows,index),dtype=object)
        metrics = score(rows,features,labels,*sets)
        ablations.append({"name":variant,"status":"evaluated","metrics":metrics})
    return {"id":"studio-validation","reportType":"offline-baseline","trained":True,"validationStatus":"evaluated_offline",
            "model":"CPU ridge visible-quality baseline","target":"days to first recorded visible spoilage",
            "datasetSHA256":hashlib.sha256(path.read_bytes()).hexdigest(),"sampleCount":len(rows),
            "groupCount":sum(counts.values()),"splitGroups":counts,"metrics":ablations[-1]["metrics"],"ablations":ablations,
            "internalQuality":{"status":"not_run","measurements":[]},
            "limits":"Offline validation only. Photos are evaluated against recorded visual outcomes. Lead time is conditional on a recorded early flag. The model is not installed in the inference service."}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dataset",type=Path,help="FreshLens Studio ZIP containing reviewed labelled specimens")
    cli.add_argument("--report",type=Path,default=Path("ml/reports/studio-validation.json"))
    args = cli.parse_args()
    try:
        report = evaluate(args.dataset)
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
        cli.exit(2, f"Evaluation stopped: {exc}\n")
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(args.report)


if __name__ == "__main__":
    main()
