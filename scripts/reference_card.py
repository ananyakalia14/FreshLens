"""Generate the printable reference and the install icons without external assets."""

import io
from pathlib import Path

import cv2
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A6
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


PUBLIC = Path(__file__).resolve().parents[1] / "apps" / "web" / "public" / "fresh"


def card():
    c = Canvas(str(PUBLIC / "reference-card.pdf"), pagesize=A6)
    c.setTitle("FreshLens A6 calibration reference")
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    marker = cv2.aruco.generateImageMarker(dictionary, 17, 640)
    pixels = io.BytesIO()
    Image.fromarray(marker).save(pixels, "PNG")
    c.setFont("Helvetica-Bold", 16)
    c.drawString(9 * mm, 133 * mm, "FreshLens")
    c.setFont("Helvetica", 8)
    c.drawString(9 * mm, 127 * mm, "REFERENCE CARD | A6 | PRINT AT 100%")
    c.drawImage(ImageReader(pixels), 12 * mm, 73 * mm, 42 * mm, 42 * mm)
    c.drawString(12 * mm, 67 * mm, "ArUco 4x4_50, marker 17")
    for index, (fill, label) in enumerate((("#767676", "18% grey*"), ("#ffffff", "White"), ("#254c33", "Green"), ("#d9a943", "Yellow"))):
        x = (63 + (index % 2) * 17) * mm
        y = (98 - (index // 2) * 22) * mm
        c.setFillColor(HexColor(fill))
        c.rect(x, y, 14 * mm, 15 * mm, fill=1)
        c.setFillColor(HexColor("#203528"))
        c.setFont("Helvetica", 6.5)
        c.drawString(x, y - 4 * mm, label)
    c.setLineWidth(1)
    c.line(12 * mm, 48 * mm, 62 * mm, 48 * mm)
    for position in range(12, 63, 10):
        c.line(position * mm, 46 * mm, position * mm, 50 * mm)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(12 * mm, 42 * mm, "5 cm")
    c.setFont("Helvetica", 8)
    c.drawString(9 * mm, 30 * mm, "Check the scale bar with a ruler after printing.")
    c.drawString(9 * mm, 24 * mm, "Keep the card and produce in the same light.")
    c.drawString(9 * mm, 18 * mm, "*Approximate print tone. Use a calibrated grey")
    c.drawString(9 * mm, 13 * mm, "reference for scientific colour measurements.")
    c.save()


def icons():
    with Image.open(PUBLIC / "logo.png") as image:
        for size in (64, 192, 512):
            name = "icon.png" if size == 64 else f"icon-{size}.png"
            image.resize((size, size), Image.Resampling.LANCZOS).save(PUBLIC / name, optimize=True)


if __name__ == "__main__":
    card()
    icons()
