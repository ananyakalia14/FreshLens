"""Grounding DINO boxes for separate produce items in a photo."""

from functools import lru_cache
from threading import Lock

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

from tray import crop_region
from vision import MEAN, MODELS, STD

PROMPT_IDS = {"potato": 14557, "orange": 4589, "tomato": 20856}
SIZE = 800
LOCK = Lock()


@lru_cache
def session():
    options = ort.SessionOptions()
    options.intra_op_num_threads = 6
    path = MODELS / "produce-detector.onnx"
    if not path.is_file():
        raise FileNotFoundError(path)
    return ort.InferenceSession(str(path), sess_options=options,
                                providers=["CPUExecutionProvider"])


def proposals(photo, crop):
    rgb = np.asarray(photo.resize((SIZE, SIZE), Image.Resampling.BILINEAR), dtype=np.float32)
    pixels = np.ascontiguousarray(((rgb / 255 - MEAN) / STD).transpose(2, 0, 1)[None])
    words = np.array([[101, PROMPT_IDS[crop], 1012, 102]], dtype=np.int64)
    with LOCK:
        logits, boxes = session().run(["logits", "pred_boxes"], {
            "pixel_values": pixels,
            "pixel_mask": np.ones((1, SIZE, SIZE), dtype=np.int64),
            "input_ids": words,
            "attention_mask": np.ones_like(words),
            "token_type_ids": np.zeros_like(words),
        })
    scores = 1 / (1 + np.exp(-np.clip(logits[0, :, 1], -30, 30)))
    centers, sizes = np.split(boxes[0], 2, axis=1)
    corners = np.clip(np.concatenate((centers - sizes / 2, centers + sizes / 2), axis=1), 0, 1)
    return corners, scores


def produce_boxes(boxes, scores):
    widths, heights = (boxes[:, 2:] - boxes[:, :2]).T
    area = widths * heights
    strongest = float(scores.max())
    # A strong crop match covering the pile permits weaker individual proposals.
    pile = bool(np.any((area > .50) & (scores >= .42)))
    threshold = .10 if pile else .27
    candidates = np.flatnonzero((scores >= threshold) & (area >= .0035) &
                                (widths >= .043) & (heights >= .043))
    small = candidates[area[candidates] < .40]
    if len(small) >= 3:
        candidates = small
    elif strongest < .36 and len(candidates) < 2:
        return []
    if not len(candidates):
        return []
    rects = np.column_stack((boxes[:, :2], widths, heights))
    kept = cv2.dnn.NMSBoxes(rects[candidates].tolist(), scores[candidates].tolist(), threshold - .0001, .42)
    indices = candidates[np.asarray(kept, dtype=int).reshape(-1)]
    inside = []
    for index in indices:
        # Whole-cluster proposals sometimes survive IoU suppression because they are much larger.
        smaller = indices[area[indices] < .4 * area[index]]
        overlap = np.minimum(boxes[smaller, 2:], boxes[index, 2:]) - np.maximum(boxes[smaller, :2], boxes[index, :2])
        covered = np.prod(np.maximum(overlap, 0), axis=1) >= .82 * area[smaller]
        if np.count_nonzero(covered) < 3:
            inside.append(index)
    return [(tuple(float(value) for value in boxes[index]), float(scores[index])) for index in inside[:40]]


def detect_items(photo, crop, assess):
    boxes = produce_boxes(*proposals(photo, crop))
    items = []
    for bounds, confidence in boxes:
        sample = crop_region(photo, bounds)
        if min(sample.size) < 38:
            continue
        if min(sample.size) < 120:
            scale = 120 / min(sample.size)
            sample = sample.resize(tuple(round(length * scale) for length in sample.size), Image.Resampling.BICUBIC)
        prediction, crop_support = assess(sample, focus=crop)
        if confidence < .22 and crop_support < .33:
            continue
        items.append({
            "box": bounds,
            "darkPatch": False,
            "finding": prediction if prediction.get("crop") == crop and prediction["state"] in ("disease", "disorder") else None,
            "screen": prediction["state"] if prediction.get("crop") == crop else "uncertain",
        })
    if not items:
        return None
    return sorted(items, key=lambda item: (round((item["box"][1] + item["box"][3]) * 6), item["box"][0]))
