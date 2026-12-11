"""Find separate red produce surfaces and flag dark patches for visual review."""

import cv2
import numpy as np
from PIL import Image


def crop_region(photo, bounds):
    return photo.crop(tuple(round(value * length) for value, length in zip(bounds, photo.size * 2)))


def dark_patch(mask, brightness, saturation):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(mask, contours, -1, 1, cv2.FILLED)
    width = round(min(mask.shape) * .22) | 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width, width))
    interior = cv2.erode(mask, kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0).astype(bool)
    area = np.count_nonzero(interior)
    if not area:
        return False
    dark = interior & (brightness < .82 * np.median(brightness[interior]))
    dark &= saturation < .93 * np.median(saturation[interior])
    _, _, stats, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8))
    return bool(max(stats[1:, cv2.CC_STAT_AREA], default=0) >= max(30, .014 * area))


def tomato_tray(photo, assess):
    preview = photo.copy()
    preview.thumbnail((768, 768), Image.Resampling.LANCZOS)
    width, height = preview.size
    if min(width, height) < 220:
        return None
    hue, saturation, brightness = cv2.split(cv2.cvtColor(np.asarray(preview), cv2.COLOR_RGB2HSV))
    red = ((hue < 15) | (hue > 170)) & (saturation > 135)
    if np.count_nonzero(red) < width * height * .10:
        return None
    mask = (red & (brightness > max(100, .73 * np.median(brightness[red])))).astype(np.uint8)
    size = max(3, round(min(width, height) * .025) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    _, labels, stats, centers = cv2.connectedComponentsWithStats(mask)
    regions = [(label, x, y, w, h) for label, (x, y, w, h, area) in enumerate(stats[1:], start=1)
               if area >= width * height * .012 and .46 <= w / h <= 2.2 and area / (w * h) > .48]
    if not 2 <= len(regions) <= 16:
        return None

    median_height = np.median([region[4] for region in regions])
    rows = []
    for region in sorted(regions, key=lambda item: centers[item[0], 1]):
        if not rows or centers[region[0], 1] - centers[rows[-1][0][0], 1] > median_height * .5:
            rows.append([])
        rows[-1].append(region)

    items = []
    for row in rows:
        for label, x, y, w, h in sorted(row, key=lambda item: centers[item[0], 0]):
            bounds = (x / width, y / height, (x + w) / width, (y + h) / height)
            crop = crop_region(photo, bounds)
            if min(crop.size) < 100:
                continue
            prediction, tomato_support = assess(crop)
            if tomato_support < .60:
                continue
            region = np.s_[y:y+h, x:x+w]
            patch = dark_patch((labels[region] == label).astype(np.uint8), brightness[region], saturation[region])
            items.append({
                "box": [round(value, 4) for value in bounds],
                "darkPatch": patch,
                "screen": prediction["state"] if prediction.get("crop") == "tomato" else "uncertain",
                "finding": prediction if prediction.get("crop") == "tomato" and prediction["state"] in ("disease", "disorder") else None,
            })
    if len(items) < max(2, len(regions) * .7):
        return None
    return {"state": "tray", "crop": "tomato", "items": items}
