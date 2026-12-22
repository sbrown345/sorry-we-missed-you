# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow"]
# ///
"""Lays out the README's screenshots.

uv run art/figures/sheets.py frame <3d.png> <step.png>...    a frame pulled apart, from DevTools' Layers tab
uv run art/figures/sheets.py models <render.png>...          the other four levels, from art/figures/angle.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parent.parent.parent / "assets"
INK, PAPER, QUIET = (13, 17, 23), (230, 237, 243), (139, 148, 158)
STEPS = [("1. Sky and skyline", "slides slower than the level"), ("2. The level, already lit", "a grid of pieces"),
         ("3. Everyone in it", "and a shadow each"), ("4. Fire, smoke, score", "75 draw calls in all")]
LEVELS = ["Track & Trace", "Temple Runtime", "Elevator Pitch", "Head in the Cloud"]


def font(size):
    return ImageFont.load_default(size)


def cover(path, w, h):
    image = Image.open(path).convert("RGB")
    k = max(w / image.width, h / image.height)
    image = image.resize((round(image.width * k), round(image.height * k)), Image.LANCZOS)
    x, y = (image.width - w) // 2, (image.height - h) // 2
    return image.crop((x, y, x + w, y + h))


def glass(path, size):
    image = Image.open(path).convert("RGB").crop((383, 535, 1265, 1417)).resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4))
    ImageDraw.Draw(mask).ellipse((8, 8, size * 4 - 8, size * 4 - 8), fill=255)
    return Image.composite(image, Image.new("RGB", (size, size), INK), mask.resize((size, size), Image.LANCZOS))


def frame(apart, *steps):
    size, foot = 300, 62
    out = Image.new("RGB", (860 + 2 * size + 60, 2 * (size + foot)), INK)
    whole = Image.open(apart).convert("RGB").crop((130, 420, 1628, 1560))
    whole = whole.resize((860, round(860 * whole.height / whole.width)), Image.LANCZOS)
    grey = whole.getpixel((2, 2))
    ImageDraw.Draw(out).rectangle((0, 0, 860, out.height), fill=grey)
    out.paste(whole, (0, (out.height - whole.height) // 2))
    draw = ImageDraw.Draw(out)
    for i, (step, (title, note)) in enumerate(zip(steps, STEPS)):
        x, y = 860 + 30 + i % 2 * (size + 30), i // 2 * (size + foot)
        out.paste(glass(step, size), (x, y))
        draw.text((x + size / 2, y + size + 6), title, PAPER, font(18), anchor="ma")
        draw.text((x + size / 2, y + size + 30), note, QUIET, font(14), anchor="ma")
    out.save(ASSETS / "frame.png", optimize=True)


def models(*renders):
    w, h, gap = 640, 320, 10
    out = Image.new("RGB", (w * 2 + gap, h * 2 + gap), INK)
    draw = ImageDraw.Draw(out)
    for i, (path, name) in enumerate(zip(renders, LEVELS)):
        x, y = i % 2 * (w + gap), i // 2 * (h + gap)
        out.paste(cover(path, w, h), (x, y))
        draw.text((x + 14, y + h - 32), name, PAPER, font(20), stroke_width=3, stroke_fill=INK)
    out.save(ASSETS / "models.jpg", quality=88)


{"frame": frame, "models": models}[sys.argv[1]](*sys.argv[2:])
