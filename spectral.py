"""BioVision's RGB/NIR contrast and a separate illustration from visible light."""

from io import BytesIO

import numpy as np
from PIL import Image, ImageOps


def compare(rgb, nir):
    if abs((rgb.width / rgb.height) / (nir.width / nir.height) - 1) > .12:
        raise ValueError("Use a paired NIR capture with the same orientation and framing as the colour photo.")
    red = np.asarray(rgb.resize((224, 224)).getchannel("R"), dtype=np.float32) / 255
    infrared = np.asarray(nir.resize((224, 224)).convert("L"), dtype=np.float32) / 255
    if infrared.std() < .015:
        raise ValueError("The NIR upload has too little detail for a comparison.")
    red_mean = float(red.mean())
    nir_mean = float(infrared.mean())
    return {"contrast": round((nir_mean - red_mean) / (nir_mean + red_mean + 1e-6), 3)}


def simulate(rgb):
    thumbnail = rgb.copy()
    thumbnail.thumbnail((512, 512))
    luminance = Image.blend(thumbnail.convert("L"), thumbnail.getchannel("R"), .55)
    preview = ImageOps.colorize(ImageOps.autocontrast(luminance), "#18282b", "#d5f8ce")
    output = BytesIO()
    preview.save(output, format="PNG")
    return output.getvalue()
