"""CPU inference and shared feature extraction for produce surface screening."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock

import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
Image.MAX_IMAGE_PIXELS = 24_000_000
MAX_UPLOAD = 12_000_000
SIZE = 224
MEAN = np.array([.485, .456, .406], dtype=np.float32)
STD = np.array([.229, .224, .225], dtype=np.float32)
ENCODER_LOCK = Lock()
DEEP_WEIGHT = .80
MIN_SCORE = .55
MIN_MARGIN = .12

LABELS = {
    "orange:healthy": "No match to a supported orange disease",
    "orange:black_spot": "Citrus black spot",
    "orange:canker": "Citrus canker",
    "orange:greening": "Citrus greening pattern",
    "orange:scab": "Citrus scab",
    "potato:healthy": "No match to a supported potato disease",
    "potato:bruise": "Blackspot bruising",
    "potato:scurf": "Black scurf",
    "potato:scab": "Common scab",
    "potato:dry_rot": "Dry rot",
    "potato:soft_rot": "Soft rot",
    "tomato:healthy": "No match to a supported tomato condition",
    "tomato:bacterial_spot": "Tomato bacterial spot",
    "tomato:blossom_end_rot": "Blossom-end rot",
    "tomato:catface": "Catfacing",
    "tomato:pest_damage": "Visible pest damage",
    "tomato:sunburn": "Sunscald",
}
DISORDERS = {"tomato:blossom_end_rot", "tomato:catface", "tomato:pest_damage", "tomato:sunburn", "potato:bruise"}


def decode(raw):
    try:
        with Image.open(BytesIO(raw)) as source:
            if source.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Choose a JPEG, PNG, or WebP image.")
            if source.width * source.height > Image.MAX_IMAGE_PIXELS:
                raise ValueError("Choose an image under 24 megapixels.")
            image = ImageOps.exif_transpose(source).convert("RGB")
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("The image could not be read. Try a JPEG, PNG, or WebP under 24 megapixels.") from exc
    return image


@lru_cache
def encoder():
    cv2.setNumThreads(2)
    return cv2.dnn.readNetFromONNX(str(MODELS / "encoder.onnx"))


def image_views(image):
    square = ImageOps.fit(image, (SIZE, SIZE), method=Image.Resampling.BILINEAR)
    padded = ImageOps.pad(image, (SIZE, SIZE), method=Image.Resampling.BILINEAR, color=(132, 127, 122))
    return square, padded


def normalise(vector):
    return vector / np.maximum(np.linalg.norm(vector, axis=-1, keepdims=True), 1e-6)


def encode(blob):
    with ENCODER_LOCK:
        net = encoder()
        net.setInput(np.ascontiguousarray(blob))
        return net.forward().copy()


def extract(image):
    square, padded = image_views(image)
    colour = np.asarray(square)
    hsv = cv2.cvtColor(colour, cv2.COLOR_RGB2HSV)
    gray = cv2.cvtColor(colour, cv2.COLOR_RGB2GRAY)
    edges = cv2.Laplacian(gray, cv2.CV_32F)
    texture = []
    for ys, xs in ((slice(None), slice(None)), (slice(44, 180), slice(44, 180))):
        region = hsv[ys, xs]
        for channel, end in ((0, 180), (1, 256), (2, 256)):
            values = region[:, :, channel]
            hist, _ = np.histogram(values, bins=16, range=(0, end))
            texture.extend(np.sqrt(hist / values.size))
        hist, _ = np.histogram(np.clip(np.abs(edges[ys, xs]), 0, 127), bins=16, range=(0, 128))
        texture.extend(np.sqrt(hist / region[:, :, 0].size))
    tensors = [(np.asarray(view, dtype=np.float32) / 255 - MEAN) / STD for view in (square, padded)]
    features = encode(np.stack(tensors).transpose(0, 3, 1, 2))[:, :-2]
    deep = normalise(normalise(features).mean(axis=0))
    return deep, np.asarray(texture, dtype=np.float32)


@lru_cache
def weights():
    with np.load(MODELS / "disease.npz", allow_pickle=False) as source:
        return dict(source.items())


def softmax(logits):
    exp = np.exp(logits - np.max(logits, axis=-1, keepdims=True))
    return exp / np.sum(exp, axis=-1, keepdims=True)


def probabilities(deep, texture, model):
    visual = softmax((deep @ model["deep_w"].T + model["deep_b"]) / model["deep_temp"])
    surface = softmax((texture @ model["texture_w"].T + model["texture_b"]) / model["texture_temp"])
    return DEEP_WEIGHT * visual + (1 - DEEP_WEIGHT) * surface


def assess(image, focus="tomato", lock_focus=False):
    if min(image.size) < 100:
        return {"state": "retake", "reason": "Move closer and take a photo at least 100 pixels wide and tall."}, 0.
    sample = np.asarray(image_views(image)[0].convert("L"))
    if sample.mean() < 32 or sample.mean() > 240 or sample.std() < 8:
        return {"state": "retake", "reason": "Use even light and fill the frame with one item."}, 0.

    siglip = None
    if not lock_focus:
        try:
            from siglip_screener import analyze_with_siglip
            siglip = analyze_with_siglip(image)
        except Exception:
            siglip = None

    deep, texture = extract(image)
    model = weights()
    scores = probabilities(deep, texture, model)
    crop_support = float(scores[np.char.startswith(model["labels"], f"{focus}:")].sum())

    if siglip and siglip["crop"] not in ("orange", "potato", "tomato") and siglip["confidence"] >= 0.35:
        return {
            "state": siglip["state"],
            "crop": siglip["crop"],
            "cropName": siglip["name"],
            "label": siglip["label"],
            "score": siglip["score"],
            "freshness": siglip["freshness"],
            "cropConfidence": round(siglip["confidence"] * 100),
            "alternatives": siglip["alternatives"],
        }, 0.0

    # If SigLIP confidently identifies orange/potato/tomato, restrict disease.npz to that crop
    # so lookalikes (e.g. orange vs tomato vs potato) are never mislabelled.
    if siglip and siglip["crop"] in ("orange", "potato", "tomato") and siglip["confidence"] >= 0.45:
        mask = np.char.startswith(model["labels"], f"{siglip['crop']}:")
        masked = np.where(mask, scores, -1.0)
        order = np.argsort(masked)[::-1]
        first, second = int(order[0]), int(order[1])
        key = str(model["labels"][first])
        crop_support = float(scores[mask].sum())
        if scores[first] >= MIN_SCORE * 0.75 and (scores[first] - scores[second] >= MIN_MARGIN * 0.6 or masked[second] < 0):
            crop, label = key.split(":")
            kind = "clear" if label == "healthy" else "disorder" if key in DISORDERS else "disease"
            return {
                "state": kind,
                "crop": crop,
                "label": LABELS[key],
                "score": round(float(scores[first]) * 100),
                "freshness": siglip["freshness"],
                "cropConfidence": round(siglip["confidence"] * 100),
                "alternatives": siglip["alternatives"],
            }, crop_support
        return {
            "state": siglip["state"],
            "crop": siglip["crop"],
            "cropName": siglip["name"],
            "label": siglip["label"],
            "score": siglip["score"],
            "freshness": siglip["freshness"],
            "cropConfidence": round(siglip["confidence"] * 100),
            "alternatives": siglip["alternatives"],
        }, crop_support

    first, second = np.argsort(scores)[-1:-3:-1]
    key = str(model["labels"][first])
    if key == "other" or float(np.max(model["reference"] @ deep)) < float(model["similarity_floor"]):
        if siglip:
            return {
                "state": siglip["state"],
                "crop": siglip["crop"],
                "cropName": siglip["name"],
                "label": siglip["label"],
                "score": siglip["score"],
                "freshness": siglip["freshness"],
                "cropConfidence": round(siglip["confidence"] * 100),
                "alternatives": siglip["alternatives"],
            }, crop_support
        return {"state": "unsupported", "reason": "Try a close-up of one orange, potato, or tomato surface."}, crop_support
    crop, label = key.split(":")
    if scores[first] < MIN_SCORE or scores[first] - scores[second] < MIN_MARGIN:
        if siglip and siglip["confidence"] >= 0.45:
            return {
                "state": siglip["state"],
                "crop": siglip["crop"],
                "cropName": siglip["name"],
                "label": siglip["label"],
                "score": siglip["score"],
                "freshness": siglip["freshness"],
                "cropConfidence": round(siglip["confidence"] * 100),
                "alternatives": siglip["alternatives"],
            }, crop_support
        return {"state": "uncertain", "crop": crop, "reason": "Try another angle with the affected area in focus."}, crop_support
    kind = "clear" if label == "healthy" else "disorder" if key in DISORDERS else "disease"
    out = {"state": kind, "crop": crop, "label": LABELS[key], "score": round(float(scores[first]) * 100)}
    if siglip:
        out["freshness"] = siglip["freshness"]
        out["cropConfidence"] = round(siglip["confidence"] * 100)
        out["alternatives"] = siglip["alternatives"]
    return out, crop_support
