"""Shared crop and ImageNet normalization for training and photo inference."""
import cv2
import numpy as np
from PIL import Image, ImageOps

MEAN = np.array([.485, .456, .406], dtype=np.float32)
STD = np.array([.229, .224, .225], dtype=np.float32)


def frame(image):
    rgb = ImageOps.exif_transpose(image).convert("RGB")
    center = ImageOps.fit(rgb, (256, 256), method=Image.Resampling.BILINEAR)
    pixels = np.asarray(center)
    hsv = cv2.cvtColor(pixels, cv2.COLOR_RGB2HSV)
    mask = np.uint8((hsv[:, :, 1] >= 54) | (hsv[:, :, 2] <= 100))
    # Ignore framing edges and choose the nearest sizeable continuous subject.
    mask[:12] = mask[-12:] = 0
    mask[:, :12] = mask[:, -12:] = 0
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), dtype=np.uint8))
    _, _, stats, centers = cv2.connectedComponentsWithStats(mask)
    eligible = [(area / (1 + (abs(cx - 128) + abs(cy - 128)) / 35), (x, y, w, h))
                for (x, y, w, h, area), (cx, cy) in zip(stats[1:], centers[1:]) if area >= 650]
    if eligible:
        x, y, width, height = max(eligible)[1]
        margin = round(max(width, height) * .12)
        center = center.crop((max(0, x-margin), max(0, y-margin), min(256, x+width+margin), min(256, y+height+margin)))
    resized = np.asarray(ImageOps.pad(center, (224, 224), color=(156, 151, 145)), dtype=np.float32) / 255
    return np.ascontiguousarray(((resized - MEAN) / STD).transpose(2, 0, 1))
