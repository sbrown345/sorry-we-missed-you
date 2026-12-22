# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "pillow", "scipy", "scikit-learn"]
# ///
"""The README's pictures of how the lighting works, made from the art the game loads.

uv run art/figures/relight.py        needs out/raw/pier.npz, which art/levels/pier.py renders
"""
import colorsys
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bake

ASSETS = bake.DEMO / "assets"
SLICE = (slice(120, 296), slice(1180, 1356))
INK, PAPER, QUIET = (13, 17, 23), (230, 237, 243), (139, 148, 158)


def font(size):
    return ImageFont.load_default(size)


def drawn_pier():
    """The pier as the watch holds it: a number for each pixel, and which of the two books it belongs to."""
    level = json.loads((bake.LEVELS / "pier.json").read_text())
    width, height, _, _, first = level["size"]
    numbers, part = np.zeros((height, width), np.uint8), np.zeros((height, width), np.uint8)
    sheets = [np.array(Image.open(bake.DRAWABLES / f"Pier{i}.png").convert("RGB")).astype(int) for i in range(2)]
    sheets = [(s[..., 0] // 32 << 5) | (s[..., 1] // 32 << 2) | (s[..., 2] // 64) for s in sheets]
    for i, (sx, sy, w, h, x, y) in enumerate(level["chunks"]):
        which = int(i >= first)
        piece = sheets[which][sy:sy + h, sx:sx + w]
        spot = np.s_[y:y + h, x:x + w]
        numbers[spot] = np.where(piece > 0, piece, numbers[spot])
        part[spot] = np.where(piece > 0, which, part[spot])
    return numbers, part, level["lead"]


def book(name):
    return json.loads((bake.BOOKS / f"{name}.json").read_text())


def tile(pixels, scale):
    return Image.fromarray(pixels.astype(np.uint8)).resize((pixels.shape[1] * scale, pixels.shape[0] * scale), Image.NEAREST)


def strip(pictures, captions, gap=16, foot=58):
    w, h = pictures[0].size
    out = Image.new("RGB", (len(pictures) * (w + gap) - gap, h + foot), INK)
    draw = ImageDraw.Draw(out)
    for i, (picture, (title, note)) in enumerate(zip(pictures, captions)):
        x = i * (w + gap)
        out.paste(picture, (x, 0))
        draw.text((x + 4, h + 8), title, PAPER, font(20))
        draw.text((x + 4, h + 34), note, QUIET, font(15))
    return out


def layers():
    raw = np.load(bake.RAW / "pier.npz")
    normal = bake.shrink(raw["normal"])
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
    albedo = np.clip(bake.to_srgb(bake.shrink(raw["albedo"])), 0, 1)
    night, _, _, solid = bake.scenery("pier", 1.45, 1.15)
    numbers, part, lead = drawn_pier()
    rows, columns = SLICE
    here = (rows, slice(columns.start + lead, columns.stop + lead))
    which = int(np.median(part[here]))
    b = book(f"pier{which}")
    pictures = [
        albedo[SLICE] * 255,
        night[SLICE] * solid[SLICE][..., None] * 255,
        (normal[SLICE] * [0.5, -0.5, 0.5] + 0.5) * 255 * solid[SLICE][..., None],
        bake.light(b, 0, 0)[numbers[here]][..., :3],
        bake.light(b, 5, 256)[numbers[here]][..., :3],
    ]
    captions = [("Its own colours", "what firelight bounces off"), ("The night render", "moon, neon, soft shadows"),
                ("Which way it faces", "the normal map"), ("On the watch", "255 materials, at night"), ("Lit from the left", "same pixels, new palette")]
    strip([tile(p, 2) for p in pictures], captions).save(ASSETS / "materials.png", optimize=True)


def number_colours():
    """A bright colour for each number, as mj's DevTools shows them."""
    out = np.zeros((256, 3))
    for i in range(1, 256):
        out[i] = colorsys.hls_to_rgb(i * 137.508 % 360 / 360, 0.42 + i % 3 * 0.13, 0.75)
    return out * 255


def lamp(draw, w, h, direction):
    """A sun on the edge of the picture the light comes from."""
    if direction == 0:
        return
    a = (direction - 1) * math.tau / 8
    x, y = w / 2 + math.cos(a) * (w / 2 - 22), h / 2 + math.sin(a) * (h / 2 - 22)
    for r, colour in ((16, (255, 120, 20)), (11, (255, 200, 60)), (6, (255, 255, 230))):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=colour)


def swatches(palette, size):
    out = Image.new("RGB", (size, size), INK)
    draw = ImageDraw.Draw(out)
    step = size / 16
    for i in range(256):
        x, y = i % 16 * step, i // 16 * step
        draw.rectangle((x + 1, y + 1, x + step - 2, y + step - 2), fill=tuple(int(v) for v in palette[i, :3]))
    return out


def relit():
    numbers, part, lead = drawn_pier()
    here = np.s_[132:302, 1030 + lead:1270 + lead]
    assert len(np.unique(part[here][numbers[here] > 0])) == 1
    b = book(f"pier{int(part[here].max())}")
    stored = tile(number_colours()[numbers[here]], 2)
    w, h = stored.size
    gap, foot = 16, 62
    frames, times = [], []
    for direction in (0, 5, 6, 7, 8, 1, 2, 3, 4):
        palette = bake.light(b, direction, 256 if direction else 0)
        out = Image.new("RGB", (w * 2 + h + gap * 2, h + foot), INK)
        draw = ImageDraw.Draw(out)
        picture = tile(palette[numbers[here]][..., :3], 2)
        lamp(ImageDraw.Draw(picture), w, h, direction)
        for x, image, title, note in ((0, stored, "The bitmap", "a number for each pixel. It never changes"),
                                      (w + gap, swatches(palette, h), "The palette", "255 colours, swapped by setPalette"),
                                      (w + h + gap * 2, picture, "The wall", "what you see")):
            out.paste(image, (x, 0))
            draw.text((x + 4, h + 8), title, PAPER, font(22))
            draw.text((x + 4, h + 36), note, QUIET, font(16))
        frames.append(out)
        times.append(900 if direction == 0 else 380)
    frames[0].save(ASSETS / "relight.webp", save_all=True, append_images=frames[1:], duration=times, loop=0, lossless=True, quality=100, method=6)
    frames[1].save(bake.DEMO / "out" / "fig" / "relight.png")


layers()
relit()
