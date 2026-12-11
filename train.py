"""Fit and export both RGB classifiers from the three raw AgML parquet files."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageOps
import pyarrow as pa
import pyarrow.parquet as pq
from scipy.optimize import minimize_scalar
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

from vision import LABELS, MIN_MARGIN, MIN_SCORE, MODELS, ROOT, decode, extract, probabilities, softmax

ORANGE = {0: "black_spot", 1: "canker", 2: "greening", 3: "healthy", 5: "scab"}
POTATO = {0: "scurf", 2: "bruise", 4: "scab", 5: "dry_rot", 6: "healthy", 9: "soft_rot"}
TOMATO = {5: "blossom_end_rot", 11: "healthy", 20: "sunburn"}
TOMATICA = ("bacterial_spot", "blossom_end_rot", "catface", "healthy", "pest_damage")
TOMATICA_MANIFEST = (
    "https://huggingface.co/datasets/tomatica/tomato-fruit-disease/"
    "resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet"
)


def load_tomato_supplement(directory):
    prepared = directory / "tomatica_sample.parquet"
    if prepared.exists():
        return pq.read_table(prepared).to_pylist()
    with urlopen(TOMATICA_MANIFEST, timeout=20) as response:
        dataset = pq.read_table(BytesIO(response.read())).to_pylist()
    rng = np.random.default_rng(88)
    chosen = []
    for label, count in enumerate((85, 60, 55, 80, 60)):
        rows = [row for row in dataset if row["label"] == label]
        chosen.extend(rows[i] for i in rng.permutation(len(rows))[:count])

    def fetch(row):
        repo, path = row["image"]["path"].removeprefix("hf://datasets/").split("@", 1)
        revision, filename = path.split("/", 1)
        url = f"https://huggingface.co/datasets/{repo}/resolve/{revision}/{filename}?download=true"
        for attempt in range(2):
            try:
                with urlopen(url, timeout=20) as response:
                    raw = response.read()
                with Image.open(BytesIO(raw)) as source:
                    image = ImageOps.exif_transpose(source).convert("RGB")
                    image.thumbnail((600, 600))
                    output = BytesIO()
                    image.save(output, format="JPEG", quality=92)
                return {"path": filename, "label": row["label"], "image": output.getvalue()}
            except OSError:
                if attempt:
                    raise

    with ThreadPoolExecutor(max_workers=12) as pool:
        rows = list(pool.map(fetch, chosen))
    pq.write_table(pa.Table.from_pylist(rows), prepared)
    return rows


def collect(directory):
    rng = np.random.default_rng(42)
    for crop in ("orange", "potato", "tomato"):
        columns = ["image", "label"]
        if crop != "potato":
            columns.append("crop_type" if crop == "tomato" else "plant_part")
        grouped = {}
        for batch in pq.ParquetFile(directory / f"{crop}.parquet").iter_batches(batch_size=256, columns=columns):
            for row in batch.to_pylist():
                label = row["label"]
                if crop == "tomato" and row["crop_type"].lower() != "tomato":
                    continue
                mapping = {"orange": ORANGE, "potato": POTATO, "tomato": TOMATO}[crop]
                if (crop == "orange" and row["plant_part"] == 1) or (crop == "tomato" and label == 12) or (
                    crop == "potato" and label not in mapping
                ):
                    key = "other"
                elif label in mapping:
                    key = f"{crop}:{mapping[label]}"
                else:
                    continue
                grouped.setdefault(key, []).append(row["image"]["bytes"])
        for key, items in sorted(grouped.items()):
            cap = 130 if key == "other" else 320
            for index in rng.permutation(len(items))[:cap]:
                yield crop, key, items[index], None
    for row in load_tomato_supplement(directory):
        filename = Path(row["path"])
        prefix, number = filename.stem.rsplit("_", 1)
        group = prefix, (int(number) - 1) // 6
        yield "tomato", f"tomato:{TOMATICA[row['label']]}", row["image"], group


def fingerprint(image):
    pixels = np.asarray(image.convert("L").resize((9, 8), Image.Resampling.LANCZOS))
    return int.from_bytes(np.packbits(pixels[:, 1:] > pixels[:, :-1]).tobytes(), "big")


def duplicate_groups(hashes, crops, sequences):
    groups = np.arange(len(hashes))
    for index, (key, crop) in enumerate(zip(hashes, crops, strict=True)):
        for other in range(index):
            same_sequence = sequences[index] is not None and sequences[index] == sequences[other]
            similar_image = crop == crops[other] and (key ^ hashes[other]).bit_count() <= 4
            if not (same_sequence or similar_image):
                continue
            root = other
            while groups[root] != root:
                root = groups[root]
            current = index
            while groups[current] != current:
                current = groups[current]
            groups[current] = root
    for index in range(len(groups)):
        while groups[index] != groups[groups[index]]:
            groups[index] = groups[groups[index]]
    return groups


def fit_head(features, labels, train, calibration, name):
    scaler = StandardScaler().fit(features[train])
    head = LogisticRegression(C=.025 if name == "deep" else .045, max_iter=600, class_weight="balanced")
    head.fit(scaler.transform(features[train]), labels[train])
    weights = head.coef_ / scaler.scale_
    bias = head.intercept_ - weights @ scaler.mean_
    logits = features[calibration] @ weights.T + bias
    target = labels[calibration]

    def loss(temp):
        selected = softmax(logits / temp)[np.arange(len(target)), target]
        return -np.log(np.clip(selected, 1e-8, 1)).mean()

    temperature = minimize_scalar(loss, bounds=(.35, 4.), method="bounded").x
    return {f"{name}_w": weights.astype(np.float32), f"{name}_b": bias.astype(np.float32),
            f"{name}_temp": np.float32(temperature)}


def train(directory):
    deep, texture, labels, hashes, crops, images, sequences = [], [], [], [], [], [], []
    seen = set()
    for crop, label, raw, sequence in collect(directory):
        try:
            with Image.open(BytesIO(raw)) as source:
                source.thumbnail((512, 512))
                output = BytesIO()
                source.convert("RGB").save(output, format="JPEG", quality=89)
            raw = output.getvalue()
            image = decode(raw)
        except (ValueError, OSError):
            continue
        if raw in seen:
            continue
        seen.add(raw)
        embedding, features = extract(image)
        deep.append(embedding)
        texture.append(features)
        labels.append(label)
        crops.append(crop)
        hashes.append(fingerprint(image))
        images.append(raw)
        sequences.append(sequence)
        if len(labels) % 200 == 0:
            print(f"Encoded {len(labels)} images", flush=True)
    deep, texture = np.stack(deep), np.stack(texture)
    classes, target = np.unique(labels, return_inverse=True)
    assert set(classes) == {*LABELS, "other"}, Counter(labels)
    groups = duplicate_groups(hashes, crops, sequences)
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=29)
    _, test = next(splitter.split(deep, target, groups))
    remaining = np.setdiff1d(np.arange(len(labels)), test)
    splitter = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=42)
    fit, dev = next(splitter.split(deep[remaining], target[remaining], groups[remaining]))
    fit, dev = remaining[fit], remaining[dev]
    for indices in (fit, dev, test):
        if len(set(target[indices])) != len(classes):
            raise RuntimeError("A split lost at least one class. Check the duplicate groups.")

    model = {
        "labels": classes,
        **fit_head(deep, target, fit, dev, "deep"),
        **fit_head(texture, target, fit, dev, "texture"),
    }
    reference = deep[fit[target[fit] != list(classes).index("other")]]
    supported_dev = dev[target[dev] != list(classes).index("other")]
    model["reference"] = reference.astype(np.float16)
    model["similarity_floor"] = np.float32(np.quantile((deep[supported_dev] @ reference.T).max(axis=1), .04))
    np.savez_compressed(MODELS / "disease.npz", **model)
    scores = probabilities(deep[test], texture[test], model)
    best = scores.argmax(axis=1)
    top = np.sort(scores, axis=1)[:, -2:]
    accepted = (top[:, -1] >= MIN_SCORE) & (np.diff(top).ravel() >= MIN_MARGIN)
    accepted &= (classes[best] != "other") & ((deep[test] @ reference.T).max(axis=1) >= model["similarity_floor"])
    report = {
        "images": len(labels), "fit": len(fit), "calibration": len(dev), "holdout": len(test),
        "label_counts": dict(Counter(labels)), "holdout_accuracy": float(accuracy_score(target[test], best)),
        "holdout_balanced_accuracy": float(balanced_accuracy_score(target[test], best)),
        "accepted_holdout": int(accepted.sum()),
        "accepted_accuracy": float(accuracy_score(target[test][accepted], best[accepted])),
        "notes": "Split grouped by approximate image similarity and neighbouring capture filenames in the West Java dataset. Independent retail performance is unknown.",
    }
    (MODELS / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    samples = (("orange:canker", "orange-canker"), ("potato:scab", "potato-scab"),
               ("tomato:blossom_end_rot", "tomato-blossom"), ("tomato:bacterial_spot", "tomato-bacterial-spot"))
    for key, name in samples:
        column = list(classes).index(key)
        matches = np.flatnonzero(accepted & (best == column) & (target[test] == column))
        if len(matches):
            index = matches[np.argmax(scores[matches, column])]
            (ROOT / "static" / f"{name}.jpg").write_bytes(images[test[index]])
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory with orange.parquet, potato.parquet, tomato.parquet.")
    train(parser.parse_args().directory)
