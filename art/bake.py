# /// script
# dependencies = ["numpy", "pillow", "scipy", "scikit-learn"]
# ///
"""Turns the Blender G-buffers and the generated sprite sheets into watch art.

uv run art/bake.py [set or level ...]     "source" alone rewrites the resource lists and Baked.mc

Every lit pixel is stored as one palette index. The index names an entry in a
codebook of (night colour, reflected fire colour, surface normal), so the watch
relights a whole bitmap by handing setPalette a list computed for one light
direction. ../README.md has the format.
"""
import json
import math
import sys
import os

# The clustering spins on every core it may use, which on a busy computer takes minutes instead of seconds.
os.environ.setdefault("OMP_NUM_THREADS", "4")

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from sklearn.cluster import MiniBatchKMeans

from missions import KINDS, MISSIONS, events

DEMO = Path(__file__).resolve().parent.parent
RAW = DEMO / "out" / "raw"
SHEETS = DEMO / "art" / "sheets"
WEB = DEMO / "art" / "web"
PREVIEW = RAW / "preview"
DRAWABLES = DEMO / "resources" / "drawables"
BOOKS = DEMO / "resources" / "books"
LEVELS = DEMO / "resources" / "levels"

FIRE = np.array([1.0, 0.60, 0.22])
MOON = np.array([-0.45, -0.62, 0.64])

# Palette entries carry their index in the bits RGB565 drops, so no two
# entries of a lit palette are ever the same colour.
CODE = np.array([((i & 0xE0) << 11) | ((i & 0x18) << 5) | (i & 7) for i in range(256)])
INDEX_COLOURS = np.array([((i >> 5) * 32, ((i >> 2) & 7) * 32, (i & 3) * 64) for i in range(256)], np.uint8)


def normal_set():
    out = [(0.0, 0.0, 1.0)]
    for count, tilt, phase in ((7, 32, 0.0), (12, 58, 0.26), (12, 84, 0.0)):
        for i in range(count):
            a = phase + i / count * math.tau
            t = math.radians(tilt)
            out.append((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t)))
    return np.array(out)


NORMALS = normal_set()

# Light directions the watch can pick: 0 is in front of the surface, 1 to 8 go
# clockwise from the right in steps of 45 degrees (screen y points down).
LIGHTS = [np.array([0, -0.15, 1.0])]
for step in range(8):
    angle = step * math.tau / 8
    LIGHTS.append(np.array([math.cos(angle), math.sin(angle), 0.42]))
LIGHTS = np.array([v / np.linalg.norm(v) for v in LIGHTS])


def shade_table():
    """How much of a light from each direction each normal catches, 0 to 255."""
    lit = np.clip((LIGHTS @ NORMALS.T + 0.08) / 1.08, 0, 1)
    return (255 * lit ** 1.15).round().astype(int)


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def fit_book(night, fire, normal, colours=255, normal_weight=0.34, fire_weight=0.5, seed=3):
    """night and fire are display colours 0..1, all (n, 3). Returns indices 1.. and the book."""
    features = np.concatenate([night, fire * fire_weight, normal * normal_weight], axis=1).astype(np.float32)
    rng = np.random.default_rng(seed)
    sample = features[rng.choice(len(features), min(len(features), 160_000), replace=False)]
    if len(np.unique(sample, axis=0)) <= colours // 2:
        centre, index = np.unique(features, axis=0, return_inverse=True)
        index = index.ravel()
        # Light.mc reads all 255 entries.
        centre = np.pad(centre, ((0, colours - len(centre)), (0, 0)))
    else:
        km = MiniBatchKMeans(colours, n_init=2, batch_size=8192, max_iter=60, random_state=seed).fit(sample)
        index = np.concatenate([km.predict(features[i:i + 400_000]) for i in range(0, len(features), 400_000)])
        centre = km.cluster_centers_
    book_night, book_fire = np.clip(centre[:, :3], 0, 1), np.clip(centre[:, 3:6] / fire_weight, 0, 1)
    n = centre[:, 6:9]
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    order = np.argsort(book_night @ [0.3, 0.59, 0.11])
    rank = np.argsort(order)
    return rank[index] + 1, pack_book(book_night[order], book_fire[order], n[order])


def pack_book(night, fire, normal):
    base = (night * 255).round().astype(int)
    # A fully lit entry is base + fire, which must fit in a byte per channel: the watch adds without clamping.
    room = np.array([248, 252, 248]) - (base & [0xF8, 0xFC, 0xF8])
    glow = np.minimum((fire * 255).round().astype(int), np.maximum(room, 0))
    which = np.argmax(normal @ NORMALS.T, axis=1)
    a = ((base[:, 0] & 0xF8) << 16) | ((base[:, 1] & 0xFC) << 8) | (base[:, 2] & 0xF8)
    r = (which << 24) | (glow[:, 0] << 16) | (glow[:, 1] << 8) | glow[:, 2]
    return {"night": [-1] + [int(v) for v in a], "fire": [0] + [int(v) for v in r]}


def light(book, direction, level):
    """The palette Light.mc computes, for the previews."""
    shade = shade_table()[direction]
    out = np.zeros((256, 4), np.uint8)
    for k, (a, r) in enumerate(zip(book["night"], book["fire"])):
        if k == 0:
            continue
        s = shade[r >> 24] * level >> 8
        c = a + (((r & 0xFF00FF) * s >> 8) & 0xFF00FF) + (((r & 0xFF00) * s >> 8) & 0xFF00)
        out[k] = ((c >> 16) & 0xF8, (c >> 8) & 0xFC, c & 0xF8, 255)
    return out


def save_book(name, book, rows=None):
    """rows: [sheet x, sheet y, width, height, x from the anchor, y from the anchor] for each frame."""
    if rows is not None:
        book = {**book, "rows": rows}
    (BOOKS / f"{name}.json").write_text(json.dumps(book, separators=(",", ":")))


class Sheet:
    """Packs index bitmaps onto shelves in one resource, which decodes once at load."""

    def __init__(self, name, width=1024):
        self.name, self.width, self.items = name, width, []

    def add(self, pixels, ox=0, oy=0):
        self.items.append((pixels, ox, oy))
        return len(self.items) - 1

    def save(self):
        x = y = shelf = 0
        spots = [None] * len(self.items)
        for i in sorted(range(len(self.items)), key=lambda i: -self.items[i][0].shape[0]):
            h, w = self.items[i][0].shape
            if x + w > self.width:
                x, y, shelf = 0, y + shelf, 0
            spots[i] = (x, y)
            x, shelf = x + w, max(shelf, h)
        used = max(s[0] + it[0].shape[1] for s, it in zip(spots, self.items))
        sheet = np.zeros((y + shelf, used), np.uint8)
        table = []
        for (px, py), (pixels, ox, oy) in zip(spots, self.items):
            h, w = pixels.shape
            sheet[py:py + h, px:px + w] = pixels
            table.append([px, py, w, h, ox, oy])
        Image.fromarray(INDEX_COLOURS[sheet]).save(DRAWABLES / f"{self.name}.png")
        return table, sheet


def trim(pixels):
    ys, xs = np.nonzero(pixels)
    if not len(ys):
        return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return pixels[y0:y1, x0:x1], int(x0), int(y0)


BAYER = np.array([[0]])
for _ in range(3):
    BAYER = np.block([[4 * BAYER, 4 * BAYER + 2], [4 * BAYER + 3, 4 * BAYER + 1]])
BAYER = (BAYER + 0.5) / 64


def squeeze(pixels):
    """The watch pads each row to 64 bytes, so a picture a few columns wider than that takes twice the room."""
    left = 0
    while 64 < pixels.shape[1] - left <= 69:
        thin = np.count_nonzero(pixels[:, left]) <= np.count_nonzero(pixels[:, -1])
        pixels, left = (pixels, left + 1) if thin else (pixels[:, :-1], left)
    return pixels[:, left:], left


def shrink(a):
    h, w = a.shape[0] // 2, a.shape[1] // 2
    return a[:h * 2, :w * 2].reshape(h, 2, w, 2, *a.shape[2:]).mean(axis=(1, 3))


def scenery(name, exposure, fire_gain):
    raw = np.load(RAW / f"{name}.npz")
    beauty = np.minimum(raw["beauty"] * exposure, 1.6)
    beauty = shrink(beauty)
    beauty = beauty * (1 + beauty / 2.2) / (1 + beauty)
    alpha = shrink(raw["alpha"])
    normal = shrink(raw["normal"])
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
    night = to_srgb(beauty / np.maximum(alpha, 0.35)[..., None])
    night = np.clip(night + 0.45 * (night - ndimage.gaussian_filter(night, (1.1, 1.1, 0))), 0, 1)
    albedo = to_srgb(shrink(raw["albedo"]))
    glows = shrink(raw["emit"]).max(axis=-1) > 0.4
    fire = np.clip((albedo * 0.95 + 0.05) * FIRE * fire_gain, 0, 1)
    fire[glows] = 0
    return night, fire, normal, alpha > 0.5


# The graphics pool pads each row of a buffer to 64 bytes, and a cell with its fade is 192 wide.
STUFFING_SIZE = 16
CELL_W, CELL_H = 168, 152
FADE_X, FADE_Y = 24, 16
TIER_W, NO_FLOOR = 16, 9999
SCREEN = 466


def cell_edges(size, step):
    """Cell borders along one axis. The last cell takes what is left over, up to a third of a cell."""
    count = max(1, round(size / step - 0.16))
    return [i * step for i in range(count)] + [size]


def surfaces(terrain, lead):
    """Under each 16 px column: every walkable row, highest first, and the solid ground's row."""
    columns, ground = [], []
    for column in range(-(lead // TIER_W), terrain["width"] // TIER_W + 1):
        x = column * TIER_W
        floors = [round(y0 + (y1 - y0) * (x - x0) / max(x1 - x0, 1)) for x0, x1, y0, y1 in terrain["floors"] if x0 <= x < x1 or x == x1 == terrain["width"]]
        columns.append(sorted({*floors, *(round(y) for x0, x1, y in terrain["ledges"] if x0 <= x < x1)}))
        ground.append(max(floors, default=NO_FLOOR))
    most = max(map(len, columns))
    return {"most": most, "tiers": [y for c in columns for y in c + [NO_FLOOR] * (most - len(c))], "ground": ground}


def bake_level(name):
    mission = MISSIONS[name]
    terrain = json.loads((Path(__file__).parent / "levels" / f"{name}.json").read_text())
    night, fire, normal, solid = scenery(name, mission.get("exposure", 1.45), mission.get("fire", 1.15))
    height, width = solid.shape
    xs, ys = cell_edges(width, CELL_W), cell_edges(height, CELL_H)
    columns, rows = len(xs) - 1, len(ys) - 1
    # Two codebooks cut the longer way, on a cell border with the same amount of picture on both sides.
    sideways = width >= height
    amount = np.cumsum(solid.sum(axis=0 if sideways else 1))
    borders = xs if sideways else ys
    cut = mission.get("split") or min(range(1, len(borders) - 1), key=lambda i: abs(amount[borders[i] - 1] - amount[-1] / 2))
    areas = [(0, borders[cut]), (borders[cut], borders[-1])]
    index = np.zeros((height, width), np.uint8)
    books = []
    for part, (lo, hi) in enumerate(areas):
        area = np.zeros_like(solid)
        where = (slice(None), slice(lo, hi)) if sideways else (slice(lo, hi), slice(None))
        area[where] = solid[where]
        ids, book = fit_book(night[area], fire[area], normal[area], seed=3 + part)
        index[area] = ids
        books.append((area, book))
        save_book(f"{name}{part}", book)

    cells, tables = [-1] * (columns * rows), [[], []]
    opaque = [0] * (columns * rows)
    chunks = 0
    for part, (lo, hi) in enumerate(areas):
        sheet = Sheet(f"{name.capitalize()}{part}")
        x0, x1, y0, y1 = (lo, hi, 0, height) if sideways else (0, width, lo, hi)
        for row in range(rows):
            for col in range(columns):
                if not (x0 <= xs[col] < x1 and y0 <= ys[row] < y1):
                    continue
                # Each half of the level holds indices into its own book, so the seam between them is a hard edge.
                left, top = max(xs[col] - FADE_X // 2, x0), max(ys[row] - FADE_Y // 2, y0)
                right = min(xs[col + 1] + FADE_X // 2, x1) if col + 1 < columns else width
                bottom = min(ys[row + 1] + FADE_Y // 2, y1) if row + 1 < rows else height
                pixels = index[top:bottom, left:right].copy()
                yy, xx = np.mgrid[top:bottom, left:right]
                threshold = BAYER[yy % 8, xx % 8]
                if left > x0:
                    pixels[(xx - left + 0.5) / FADE_X < threshold] = 0
                if top > y0:
                    pixels[(yy - top + 0.5) / FADE_Y < threshold] = 0
                kept = trim(pixels)
                if kept is None:
                    continue
                opaque[row * columns + col] = int(solid[ys[row]:ys[row + 1], xs[col]:xs[col + 1]].mean() > 0.999)
                pixels, dx, dy = kept
                sheet.add(pixels, left + dx, top + dy)
                cells[row * columns + col] = chunks
                chunks += 1
        tables[part], _ = sheet.save()

    preview = Image.new("RGB", (width, height * 2))
    for y, (direction, level) in enumerate(((0, 0), (5, 256))):
        rgb = np.zeros((height, width, 3), np.uint8)
        for area, book in books:
            rgb[area] = light(book, direction, level)[index][..., :3][area]
        preview.paste(Image.fromarray(rgb), (0, y * height))
    save_preview(name, preview)
    lead = mission.get("lead", 0) * CELL_W
    blank = lead // CELL_W
    chunks_at = [[*row[:4], row[4] + lead, row[5]] for row in tables[0] + tables[1]]
    cells, opaque = ([v for row in range(rows) for v in [empty] * blank + grid[row * columns:(row + 1) * columns]] for grid, empty in ((cells, -1), (opaque, 0)))
    far, horizon = bake_far(name, mission["far"], width + lead, height)
    data = {"size": [width + lead, height, columns + blank, rows, len(tables[0])], "cells": cells, "opaque": opaque, **surfaces(terrain, lead),
            "chunks": chunks_at, "start": mission.get("start", [90, terrain["floors"][0][2]]), "lead": lead, "route": mission.get("route", []),
            "far": far, "scroll": [mission["far"]["parallax"], mission["far"]["speed"], mission["far"]["loop"], mission.get("void", -1)],
            "sky": bake_sky(name, mission, horizon), "events": events(mission), "words": [mission["title"], mission["tip"], mission["boss"]],
            "lifts": [[l["x"], l["y0"], l["y1"]] for l in terrain.get("lifts", [])]}
    (LEVELS / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")))
    return {"chunks": chunks, "pixels": int(solid.sum())}


def bake_far(name, far, width, height):
    night, fire, normal, solid = scenery(f"{name}_far", far.get("exposure", 2.0), 0.55)
    rows = far.get("rows", solid.shape[0])
    night, fire, normal, solid = (a[:rows] for a in (night, fire, normal, solid))
    haze = np.linspace(0, 1, rows)[:, None, None] ** 2 * 0.55
    night = night * (1 - haze) + np.array(far.get("haze", (0.13, 0.16, 0.30))) * haze
    ids, book = fit_book(night[solid], fire[solid], normal[solid], seed=9)
    index = np.zeros(solid.shape, np.uint8)
    index[solid] = ids
    save_book(f"{name}Far", book)
    save_preview(f"{name}-far", Image.fromarray(light(book, 0, 0)[index][..., :3]))
    return cut_far(name, far, index, width, height)


def cut_far(name, far, index, width, height):
    """Cuts up what the camera can see of the layer. Returns the pieces, and the row the sky can stop at."""
    if not far["loop"]:
        index = index[:, :(width - SCREEN) * far["parallax"] // 256 + SCREEN]
    rows = index.shape[0]
    sheet = Sheet(f"{name.capitalize()}Far")
    top = far["bottom"] - rows
    for x in range(0, index.shape[1], 192):
        kept = trim(index[:, x:x + 192])
        if kept:
            pixels, dx, dy = kept
            sheet.add(pixels, x + dx, top + dy)
    table, _ = sheet.save()
    gaps = np.nonzero((index == 0).any(axis=1))[0]
    lowest = (height - SCREEN) * far["parallax"] // 256
    return table, min(SCREEN, top + int(gaps.max(initial=-1)) + 1 + lowest)


SKY_W = 560


def bake_sky(name, mission, horizon):
    """One opaque picture, as far down as the horizon. Returns its palette."""
    if name == "pier":
        sky = harbour_sky()
    else:
        art = Image.open(SHEETS / f"sky_{name}.png").convert("RGB")
        h = mission.get("sky_height", 466)
        w = round(art.width * h / art.height)
        art = art.resize((w, h), Image.LANCZOS) if w >= SKY_W else art.resize((SKY_W, round(art.height * SKY_W / art.width)), Image.LANCZOS)
        sky = art.crop(((art.width - SKY_W) // 2, art.height - h, (art.width + SKY_W) // 2, art.height))
    small = sky.quantize(255, Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    Image.fromarray(INDEX_COLOURS[np.asarray(small).astype(int)[:horizon] + 1]).save(DRAWABLES / f"{name.capitalize()}Sky.png")
    colours = np.array(small.getpalette()[:765] + [0] * 765)[:765].reshape(-1, 3)
    return [-1] + [int(((r << 16 | g << 8 | b) & 0xF8FCF8) | CODE[k + 1]) for k, (r, g, b) in enumerate(colours)]


def noise(shape, scale, seed, octaves=5):
    rng = np.random.default_rng(seed)
    out = np.zeros(shape)
    for o in range(octaves):
        cells = (max(2, int(shape[0] / scale[0] * 2 ** o)) + 3, max(2, int(shape[1] / scale[1] * 2 ** o)) + 3)
        grid = rng.random(cells)
        big = ndimage.zoom(grid, ((shape[0] + 8) / (cells[0] - 2), (shape[1] + 8) / (cells[1] - 2)), order=3)
        out += big[:shape[0], :shape[1]] * 0.55 ** o
    return (out - out.min()) / (out.max() - out.min())


def harbour_sky():
    w, h = SKY_W, 312
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    t = (yy / h)[..., None]
    stops = np.array([[5, 8, 24], [13, 20, 52], [38, 42, 88], [92, 62, 96], [150, 84, 78]]) / 255
    pos = t[..., 0] * (len(stops) - 1)
    lo = np.clip(pos.astype(int), 0, len(stops) - 2)
    f = (pos - lo)[..., None]
    sky = stops[lo] * (1 - f) + stops[lo + 1] * f
    rng = np.random.default_rng(5)
    for _ in range(170):
        x, y, b = rng.integers(w), int(rng.random() ** 1.6 * 230), rng.random()
        sky[y, x] = np.maximum(sky[y, x], np.array([0.8, 0.88, 1.0]) * (0.25 + 0.7 * b ** 3))
    mx, my, mr = 352, 92, 34
    d = np.hypot(xx - mx, yy - my)
    craters = noise((h, w), (22, 22), 21, 4)
    disc = np.clip(mr - d + 0.5, 0, 1)[..., None]
    halo = np.exp(-np.maximum(d - mr, 0) / 38)[..., None]
    sky += halo * np.array([0.20, 0.24, 0.36])
    sky = sky * (1 - disc) + disc * (np.array([0.96, 0.95, 0.86]) * (0.74 + 0.3 * craters[..., None]))
    cloud = noise((h, w), (52, 210), 12)
    density = np.clip((cloud - 0.52) * 4.2, 0, 1) * np.clip((yy - 30) / 90, 0, 1)
    edge = np.clip(density - np.roll(density, (3, -3), (0, 1)), 0, 1)
    body = np.array([0.10, 0.12, 0.25]) * (1 - t) + np.array([0.42, 0.25, 0.32]) * t
    sky = sky * (1 - 0.82 * density[..., None]) + body * 0.82 * density[..., None]
    sky += edge[..., None] * np.array([0.34, 0.36, 0.42]) * (0.35 + halo)
    sky += (BAYER[(yy % 8).astype(int), (xx % 8).astype(int)] - 0.5)[..., None] * 0.030
    return Image.fromarray((np.clip(sky, 0, 1) * 255).astype(np.uint8))


def key(name):
    """Loads a sheet and returns colour and coverage with the magenta removed."""
    rgb = np.asarray(Image.open(SHEETS / f"{name}.png").convert("RGB")).astype(float) / 255
    magenta = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
    solid = magenta < 0.30
    solid = ndimage.binary_opening(solid, iterations=1) | (magenta < 0.05)
    spill = np.clip(magenta - 0.04, 0, 1)
    rgb[..., 0] -= spill
    rgb[..., 2] -= spill
    return np.clip(rgb, 0, 1), solid


def poses(name, rows, columns):
    """Splits a sheet into poses. Each is (rgb, solid, cell centre x, baseline y), in sheet pixels."""
    rgb, solid = key(name)
    h, w = solid.shape
    out = []
    for r in range(rows):
        band = slice(h * r // rows, h * (r + 1) // rows)
        blobs, count = ndimage.label(ndimage.binary_dilation(solid[band], iterations=5))
        cell = w / columns
        boxes = ndimage.find_objects(blobs)
        owner = {i + 1: int(min(columns - 1, (b[1].start + b[1].stop) / 2 // cell)) for i, b in enumerate(boxes)}
        for c in range(columns):
            mine = np.isin(blobs, [i for i, o in owner.items() if o == c]) & solid[band]
            ys, xs = np.nonzero(mine)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            out.append(dict(rgb=rgb[band][y0:y1, x0:x1], solid=mine[y0:y1, x0:x1], x0=x0 - c * cell, y0=y0,
                            cell=cell, band=h // rows))
    return out


def inflate(mask, radius):
    d = np.minimum(ndimage.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1] / radius, 1)
    return np.sqrt(np.clip(1 - (1 - d) ** 2, 0, 1)) * radius


def scaled(rgb, solid, scale, flip=False, puff=False):
    """Area-averages a pose to its size on the watch and works out its normals on the way.

    puff rounds the outline into soft lobes, for smoke that is drawn flat.
    """
    if flip:
        rgb, solid = rgb[:, ::-1], solid[:, ::-1]
    h, w = solid.shape
    W, H = max(2, round(w * scale)), max(2, round(h * scale))
    k = 3
    size = (W * k, H * k)

    def fit(plane, to):
        return np.asarray(Image.fromarray(plane.astype(np.float32)).resize(to, Image.BOX if scale * k < 1 else Image.BILINEAR))

    cover = fit(solid, size)
    colour = np.stack([fit(rgb[..., c] * solid, size) for c in range(3)], -1) / np.maximum(cover, 1e-3)[..., None]
    mask = cover > 0.5
    luma = colour @ [0.3, 0.59, 0.11]
    ink = luma < 0.16
    if puff:
        relief = sum(s * k * 1.5 * ndimage.gaussian_filter((mask & ~ink).astype(float), s * k) for s in (1.5, 3.5, 8))
    else:
        relief = 0.75 * inflate(mask, 11 * k) + 0.9 * inflate(mask & ~ink, 3.2 * k)
        relief += 2.2 * k * (ndimage.gaussian_filter(luma, 0.8 * k) - ndimage.gaussian_filter(luma, 3 * k))
        relief = ndimage.gaussian_filter(relief, 0.45 * k)
    gy, gx = np.gradient(relief)
    normal = np.stack([-gx, -gy, np.full_like(gx, 0.75)], -1)

    def down(a):
        return a.reshape(H, k, W, k, -1).mean(axis=(1, 3))

    weight = down(mask.astype(float))[..., 0]
    small = down(colour * mask[..., None]) / np.maximum(weight, 1e-3)[..., None]
    small = np.clip(small + 0.5 * (small - ndimage.gaussian_filter(small, (0.9, 0.9, 0))), 0, 1)
    n = down(normal * mask[..., None])
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    return small, n, weight > 0.42


def body_x(solid):
    """The middle of the columns that hold the body, which leaves out a gun or a trailing leg."""
    tall = solid.sum(axis=0)
    xs = np.nonzero(tall > 0.45 * tall.max())[0]
    return float(np.average(xs, weights=tall[xs]))


def night_colours(colour, normal, ambient=(0.60, 0.63, 0.74), moon=(0.30, 0.36, 0.48)):
    lit = np.clip(normal @ (MOON / np.linalg.norm(MOON)), 0, 1)[..., None]
    return np.clip(colour * (np.array(ambient) + lit * np.array(moon)), 0, 1)


def fire_colours(colour, gain=1.15):
    return np.clip((colour * 0.9 + 0.10) * FIRE * gain, 0, 1)


def bake_figures(name, frames, colours=255, night=night_colours, fire=fire_colours, tight=True):
    """frames: (colour, normal, solid, ox, oy) at watch size, ox and oy from the anchor to the top left."""
    nights = [night(c, n) for c, n, *_ in frames]
    fires = [fire(c) for c, *_ in frames]
    solids = [f[2] for f in frames]
    ids, book = fit_book(np.concatenate([a[s] for a, s in zip(nights, solids)]),
                         np.concatenate([a[s] for a, s in zip(fires, solids)]),
                         np.concatenate([f[1][s] for f, s in zip(frames, solids)]), colours, normal_weight=0.26)
    sheet = Sheet(name.capitalize())
    at = 0
    for (_, _, solid, ox, oy) in frames:
        pixels = np.zeros(solid.shape, np.uint8)
        count = int(solid.sum())
        pixels[solid] = ids[at:at + count]
        at += count
        cut, dx, dy = trim(pixels) if tight else (pixels, 0, 0)
        if tight:
            cut, more = squeeze(cut)
            dx += more
        sheet.add(cut, round(ox) + dx, round(oy) + dy)
    table, packed = sheet.save()
    rows = [light(book, d, l)[packed] for d, l in ((0, 0), (5, 256), (1, 256), (3, 256))]
    out = Image.new("RGB", (packed.shape[1], packed.shape[0] * 4), (40, 44, 60))
    for i, rgba in enumerate(rows):
        im = Image.fromarray(rgba)
        out.paste(im, (0, i * packed.shape[0]), im)
    save_preview(name, out)
    save_book(name, book, table)
    return {"frames": len(table)}


def figure_frames(name, columns, standing, flip=False, ground=True):
    """standing is the height on the watch of the sheet's first pose."""
    out = []
    band = poses(name, 1, columns)
    scale = standing / band[0]["solid"].shape[0]
    floor = np.median([p["y0"] + p["solid"].shape[0] for p in band])
    for p in band:
        colour, normal, solid = scaled(p["rgb"], p["solid"], scale, flip)
        middle = body_x(p["solid"])
        if flip:
            middle = p["solid"].shape[1] - middle
        bottom = p["y0"] + p["solid"].shape[0]
        lift = (floor - bottom) * scale if ground else 0
        # Poses drawn within a few pixels of the baseline stand on it.
        lift = lift if lift > 6 else 0
        out.append((colour, normal, solid, -middle * scale, -solid.shape[0] - lift if ground else -solid.shape[0] / 2))
    return out


def bake_hero():
    """20 poses facing right, then the same facing left."""
    frames = []
    for flip in (False, True):
        frames += figure_frames("hero_run", 6, 82, flip) + figure_frames("hero_act", 6, 84, flip) + placed("hero_more", (88, 86, 80, 86, 82, 64), flip) + figure_frames("hero_duck", 2, 54, flip)
    return bake_figures("hero", frames)


def placed(name, heights, flip=False, centred=()):
    """A sheet of unlike items, each scaled to its own height and standing on its own feet."""
    out = []
    for i, (p, height) in enumerate(zip(poses(name, 1, len(heights)), heights)):
        colour, normal, solid = scaled(p["rgb"], p["solid"], height / p["solid"].shape[0], flip)
        out.append((colour, normal, solid, -solid.shape[1] / 2, -solid.shape[0] / (2 if i in centred else 1)))
    return out


def bake_soldier():
    return bake_figures("soldier", [f for flip in (False, True) for f in (figure_frames("soldier_run", 6, 76, flip) + figure_frames("soldier_act", 6, 77, flip))[:8 if flip else 12]])


def bake_trooper():
    return bake_figures("trooper", figure_frames("trooper", 5, 92))


def bake_shield():
    return bake_figures("shield", figure_frames("shield", 5, 82))


def bake_dog():
    return bake_figures("dog", [f for flip in (False, True) for f in figure_frames("dog", 6, 48, flip)[:5 if flip else 6]])


def bake_gunquad():
    return bake_figures("gunquad", figure_frames("gunquad", 3, 50, ground=False))


def bake_quad():
    return bake_figures("quad", figure_frames("quad", 4, 30, ground=False))


def bake_courier():
    return bake_figures("courier", figure_frames("courier", 3, 84, ground=False))


def bake_ride():
    return bake_figures("ride", figure_frames("ride", 2, 52, ground=False))


def bake_items():
    return bake_figures("items", placed("items", (54, 26, 24, 34, 26, 32, 34, 28), centred=range(8)))


def bake_gags():
    return bake_figures("gags", placed("gags_a", (72, 82, 54, 60, 82, 82)) + placed("gags_b", (62, 40, 52, 112, 112, 74, 54), centred=(7,)))


def bake_hexa():
    big = [poses(n, 1, 1)[0] for n in ("hexa", "hexa_hurt")]
    scale = 300 / big[0]["solid"].shape[1]
    frames = []
    for p in big:
        colour, normal, solid = scaled(p["rgb"], p["solid"], scale)
        h, w = solid.shape
        half = w // 2
        for x0, x1 in ((0, half), (half, w)):
            frames.append((colour[:, x0:x1], normal[:, x0:x1], solid[:, x0:x1], x0 - w / 2, -h / 2))
    for p, wide in zip(poses("hexa_parts", 1, 4), (92, 92, 90, 44)):
        colour, normal, solid = scaled(p["rgb"], p["solid"], wide / p["solid"].shape[1])
        frames.append((colour, normal, solid, -solid.shape[1] / 2, -solid.shape[0] / 2))
    return bake_figures("hexa", frames)


def bake_python():
    frames = []
    for p, tall in zip(poses("python", 1, 6), (112, 112, 112, 74, 74, 50)):
        colour, normal, solid = scaled(p["rgb"], p["solid"], tall / p["solid"].shape[0])
        frames.append((colour, normal, solid, -solid.shape[1] / 2, -solid.shape[0] / 2))
    return bake_figures("python", frames)


def bake_spider():
    """The body changes palette. The limbs turn, and drawBitmap2 refuses palettes, so they stay full colour."""
    parts = poses("spider", 1, 6)
    frames = []
    for p in parts[:2]:
        colour, normal, solid = scaled(p["rgb"], p["solid"], 132 / p["solid"].shape[0])
        frames.append((colour, normal, solid, -solid.shape[1] / 2, -solid.shape[0] / 2))
    limbs = []
    for p, tall in zip(parts[2:], (84, 84, 60, 72)):
        colour, normal, solid = scaled(p["rgb"], p["solid"], tall / p["solid"].shape[0])
        limbs.append(np.dstack([night_colours(colour, normal, (0.72, 0.72, 0.8)), solid]) * 255)
    save_strip("Limbs", [l.astype(np.uint8) for l in limbs])
    return bake_figures("spider", frames)


def bake_mum():
    heads = [poses(n, 1, 1)[0] for n in ("mum", "mum_hurt")]
    scale = 300 / heads[0]["solid"].shape[1]
    frames = []
    for p in heads:
        colour, normal, solid = scaled(p["rgb"], p["solid"], scale)
        h, w = solid.shape
        for y0, y1 in ((0, h // 2), (h // 2, h)):
            for x0, x1 in ((0, w // 2), (w // 2, w)):
                frames.append((colour[y0:y1, x0:x1], normal[y0:y1, x0:x1], solid[y0:y1, x0:x1], x0 - w / 2, y0 - h / 2))
    for p, tall in zip(poses("mum_hands", 1, 4), (112, 92, 74, 112)):
        colour, normal, solid = scaled(p["rgb"], p["solid"], tall / p["solid"].shape[0])
        frames.append((colour, normal, solid, -solid.shape[1] / 2, -solid.shape[0] / 2))
    faces = []
    for p in poses("mum_faces", 1, 6):
        colour, _, solid = scaled(p["rgb"], p["solid"], 82 / max(p["solid"].shape[0], p["solid"].shape[1] * 0.8))
        faces.append((np.dstack([np.clip(colour * 1.1, 0, 1), solid]) * 255).astype(np.uint8))
    save_strip("Faces", faces)
    return bake_figures("mum", frames)


def save_strip(name, images, anchors=None):
    """Full-colour pictures with 4-bit alpha side by side, and where each one is."""
    table, x = [], 0
    strip = np.zeros((max(i.shape[0] for i in images), sum(i.shape[1] for i in images), 4), np.uint8)
    for i, image in enumerate(images):
        h, w = image.shape[:2]
        strip[:h, x:x + w] = image
        ox, oy = anchors[i] if anchors else (-w // 2, -h // 2)
        table.append([x, 0, w, h, ox, oy])
        x += w
    Image.fromarray(strip).save(DRAWABLES / f"{name}.png")
    save_book(name.lower(), {}, table)
    save_preview(name.lower(), Image.fromarray(strip).convert("RGB"))


def bake_props():
    """Barrel, crate, grenade and rocket, then the rocket again pointing right."""
    parts = poses("props", 1, 6)
    frames = []
    for p, height, flip in zip(parts + parts[-1:], (50, 50, 46, 32, 15, 14, 14), [False] * 6 + [True]):
        colour, normal, solid = scaled(p["rgb"], p["solid"], height / p["solid"].shape[0], flip)
        small = height < 20
        frames.append((colour, normal, solid, -solid.shape[1] / 2, -solid.shape[0] / (2 if small else 1)))
    return bake_figures("props", frames)


def bake_tank():
    body = poses("boss", 1, 1)[0]
    guns = poses("boss_gun", 1, 2)
    scale = 252 / body["solid"].shape[1]
    colour, normal, solid = scaled(body["rgb"], body["solid"], scale)
    h, w = solid.shape
    # The hull's lower edge, then each leg's hip joint, left edge and right edge, as fractions of the drawing.
    hull = round(h * 0.78)
    top = solid.copy()
    top[hull:, round(w * 0.25):] = False
    frames = []
    for x0, x1 in ((0, 126), (126, w)):
        frames.append((colour[:, x0:x1], normal[:, x0:x1], top[:, x0:x1], x0 - w / 2, -h))
    yy, xx = np.mgrid[0:h, 0:w]
    for hip, a, b in ((0.359, 0.25, 0.405), (0.524, 0.425, 0.575), (0.703, 0.60, 0.75), (0.887, 0.79, 0.945)):
        leg = solid & (yy >= hull) & (xx >= w * a) & (xx < w * b)
        leg |= solid & (np.hypot(xx - w * hip, yy - h * 0.725) < w * 0.032)
        x0, x1, y0 = round(w * a), round(w * b), round(h * 0.64)
        frames.append((colour[y0:, x0:x1], normal[y0:, x0:x1], leg[y0:, x0:x1], x0 - w / 2, y0 - h))
    for g in guns:
        c, n, s = scaled(g["rgb"], g["solid"], 128 / g["solid"].shape[1])
        frames.append((c, n, s, -s.shape[1] * 0.72, -s.shape[0]))
    return bake_figures("tank", frames)


def bake_smoke():
    frames = []
    for p in poses("smoke", 1, 6):
        colour, normal, solid = scaled(p["rgb"], p["solid"], 0.33, puff=True)
        luma = colour.mean(axis=-1, keepdims=True)
        colour = np.clip(0.34 + 0.30 * luma, 0, 1) * np.array([1.0, 0.97, 0.98])
        frames.append((colour, normal, solid, -solid.shape[1] / 2, -solid.shape[0] / 2))
    return bake_figures("smoke", frames, 255, lambda c, n: night_colours(c, n, (0.34, 0.36, 0.46), (0.42, 0.48, 0.62)),
                        lambda c: np.clip(c * FIRE * 2.0, 0, 1))


def bake_boom():
    frames = []
    for scale in (0.66, 0.36):
        for p in poses("boom", 2, 5):
            colour, normal, solid = scaled(p["rgb"], p["solid"], scale)
            ox = (p["x0"] - p["cell"] / 2) * scale
            frames.append((colour, normal * 0 + [0, 0, 1], solid, ox, (p["y0"] - p["band"] / 2) * scale))
    return bake_figures("boom", frames, 255, lambda c, n: np.clip(c * 1.04, 0, 1), lambda c: c * 0)


def bake_gibs():
    """Scrap spins, and drawBitmap2 refuses palettes, so these stay full colour."""
    strip = np.zeros((26, 26 * 8, 4), np.uint8)
    for i, p in enumerate(poses("gibs", 1, 8)):
        colour, normal, solid = scaled(p["rgb"], p["solid"], 24 / max(p["solid"].shape))
        h, w = solid.shape
        y, x = (26 - h) // 2, i * 26 + (26 - w) // 2
        strip[y:y + h, x:x + w, :3] = night_colours(colour, normal, (0.8, 0.72, 0.66)) * 255
        strip[y:y + h, x:x + w, 3] = solid * 255
        strip[y:y + h, x:x + w][~solid] = 0
    Image.fromarray(strip).save(DRAWABLES / "Gibs.png")
    save_preview("gibs", Image.fromarray(strip).convert("RGB"))


def bake_stuffing():
    """Two peanuts, torn cardboard and a curl of tape, each in four turns."""
    strip = np.zeros((STUFFING_SIZE, STUFFING_SIZE * 16, 4), np.uint8)
    for i, p in enumerate(poses("stuffing", 1, 4)):
        for turn in range(4):
            rgb = np.clip(ndimage.rotate(p["rgb"], turn * 45, order=1), 0, 1)
            solid = ndimage.rotate(p["solid"].astype(float), turn * 45, order=1) > 0.5
            colour, normal, solid = scaled(rgb, solid, (STUFFING_SIZE - 3) / np.hypot(*p["solid"].shape) * 1.15)
            h, w = solid.shape
            colour, solid = colour[:STUFFING_SIZE, :STUFFING_SIZE], solid[:STUFFING_SIZE, :STUFFING_SIZE]
            normal = normal[:STUFFING_SIZE, :STUFFING_SIZE]
            h, w = solid.shape
            y, x = (STUFFING_SIZE - h) // 2, (i * 4 + turn) * STUFFING_SIZE + (STUFFING_SIZE - w) // 2
            strip[y:y + h, x:x + w, :3] = night_colours(colour, normal, (0.85, 0.82, 0.84)) * 255
            strip[y:y + h, x:x + w, 3] = solid * 255
            strip[y:y + h, x:x + w][~solid] = 0
    Image.fromarray(strip).save(DRAWABLES / "Stuffing.png")
    save_preview("stuffing", Image.fromarray(strip).convert("RGB"))


def bake_glow():
    """Additive light: opaque RGB on black, dithered because RGB565 bands badly at the dim edge."""
    def store(name, field):
        h, w = field.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        step = np.array([8, 4, 8]) / 255
        dither = (BAYER[yy % 8, xx % 8] - 0.5)[..., None] * step
        out = np.where(field > 0.004, np.clip(field + dither, 0, 1), 0)
        Image.fromarray((out * 255).astype(np.uint8)).save(DRAWABLES / f"{name}.png")

    sizes = []
    for i, (size, power, core) in enumerate(((240, 0.70, 1.7), (200, 0.56, 1.7), (160, 0.42, 1.7), (112, 0.34, 1.6), (72, 0.55, 1.5))):
        yy, xx = np.mgrid[0:size, 0:size]
        r = np.hypot(xx - size / 2 + 0.5, yy - size / 2 + 0.5) / (size / 2)
        fall = np.clip(1 - r, 0, 1) ** core
        store(f"Glow{i}", fall[..., None] * np.array([1.0, 0.56 + 0.2 * (i == 4), 0.20 + 0.15 * (i == 4)]) * power)
        sizes.append(size)

    def streak(name, w, h, colour, head):
        yy, xx = np.mgrid[0:h, 0:w].astype(float)
        across = np.exp(-((yy - h / 2 + 0.5) / (h * 0.17)) ** 2)
        along = np.clip(xx / (w * head), 0, 1) * np.clip((w - xx) / (w * (1 - head)), 0, 1)
        core = across ** 4 * along
        store(name, (across * along)[..., None] * np.array(colour) + core[..., None] * 0.9)

    streak("Tracer", 46, 13, (1.0, 0.62, 0.16), 0.86)
    streak("TracerUp", 13, 13, (1.0, 0.62, 0.16), 0.5)
    size = 22
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - 10.5, yy - 10.5) / 11
    orb = np.clip(1 - r, 0, 1)[..., None] ** 1.3 * np.array([1.0, 0.22, 0.30]) * 1.3 + (np.clip(1 - r * 2.1, 0, 1) ** 0.6)[..., None]
    store("Orb", np.clip(orb, 0, 1))
    size = 60
    yy, xx = np.mgrid[0:size, 0:size]
    dx, dy = xx - 29.5, yy - 29.5
    r, a = np.hypot(dx, dy) / 30, np.arctan2(dy, dx)
    spikes = np.abs(np.cos(a * 2.5)) ** 5 * 0.62 + 0.30
    star = np.clip(1 - r / spikes, 0, 1) ** 0.7
    store("Muzzle", np.clip(star[..., None] * np.array([1.4, 1.05, 0.55]), 0, 1))
    return {"sizes": sizes}


def bake_shadow():
    """Soft black shapes with 4-bit alpha: under a figure, cast right, cast left, under a jump, under the boss."""
    def pool(w, h, power):
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.hypot((xx - w / 2 + 0.5) / (w / 2), (yy - h / 2 + 0.5) / (h / 2))
        return np.clip((1 - r) * 2.2, 0, 1) * power

    def cast(w, h, foot):
        yy, xx = np.mgrid[0:h, 0:w].astype(float)
        along = (xx - foot) / (w - foot)
        half = np.where(along < 0, np.sqrt(np.clip(1 - (along * (w - foot) / foot) ** 2, 0, 1)), 1 - 0.35 * along) * h / 2
        across = np.clip((half - np.abs(yy - h / 2 + 0.5)) / 2.5, 0, 1)
        return across * np.clip(np.where(along < 0, 1, 1 - np.abs(along) ** 1.5), 0, 1) * 0.78

    right = cast(112, 13, 22)
    shapes = [(pool(56, 13, 0.62), -28), (right, -22), (right[:, ::-1], -90), (pool(36, 9, 0.45), -18), (pool(280, 26, 0.75), -132)]
    images = []
    for alpha, _ in shapes:
        yy, xx = np.mgrid[0:alpha.shape[0], 0:alpha.shape[1]]
        image = np.zeros((*alpha.shape, 4), np.uint8)
        image[..., 3] = np.floor(alpha * 15 + BAYER[yy % 8, xx % 8]).clip(0, 15) * 17
        images.append(image)
    save_strip("Shadow", images, [(ox, -a.shape[0] // 2 + 1) for a, ox in shapes])


def glyphs(file):
    """Hand-drawn pictures: a name line, then rows of # and dots."""
    out = {}
    for block in (Path(__file__).parent / file).read_text().strip().split("\n\n"):
        name, *lines = block.split("\n")
        out[name] = np.array([[c == "#" for c in line] for line in lines])
    return out


def scale2x(mask):
    p = np.pad(mask, 1)
    up, down, left, right, mid = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:], p[1:-1, 1:-1]
    out = np.zeros((mask.shape[0] * 2, mask.shape[1] * 2), bool)
    out[0::2, 0::2] = np.where((left == up) & (left != down) & (up != right), up, mid)
    out[0::2, 1::2] = np.where((up == right) & (up != left) & (right != down), right, mid)
    out[1::2, 0::2] = np.where((down == left) & (down != right) & (left != up), left, mid)
    out[1::2, 1::2] = np.where((right == down) & (right != up) & (down != left), down, mid)
    return out


INK = (3, 12, 34, 255)
BLUE = (0, 100, 255, 255)
LED = (96, 210, 255, 255)
PAPER = (244, 252, 255, 255)


def dispatch_label(mask, code):
    h, w = mask.shape
    label = np.full((h + 7, w + 3, 4), INK, np.uint8)
    label[2:43] = (0, 55, 168, 255)
    label[2:4] = BLUE
    label[41:43] = BLUE
    for x in range(0, w + 3, 3):
        bars = 1 + ((code >> (x // 3 % 7)) & 1)
        label[42:47, x:x + bars] = LED
    columns = np.arange(w - 1) * w // (w - 1)
    face = mask[np.arange(35) * h // 35][:, columns]
    face[11:13] = False
    label[6:41, 2:-2][face] = INK
    label[5:40, 2:-2][face] = PAPER
    sign = np.zeros((h + 7, w + 7, 4), np.uint8)
    for y, row in enumerate(label):
        x = 4 - y // 10
        sign[y, x:x + len(row)] = row
    return sign


def scanner_type(mask, colour):
    face = np.pad(mask, ((1, 2), (1, 2)))
    outline = ndimage.binary_dilation(face, np.ones((3, 3)))
    out = np.zeros(face.shape + (4,), np.uint8)
    out[np.roll(outline, (1, 1), (0, 1))] = INK
    out[outline] = INK
    if colour == LED:
        out[np.roll(face, 1, axis=0)] = BLUE
    out[face] = colour
    return out


PARCEL = """
...oooooooooo
..oLLLbbLLLdo
.oLLLbbLLLddo
oMMMbbMMMMddo
oMMMbbMMMMddo
oMMMMMMMMMddo
oMMMMMMMMMddo
oMMMMMwwwMddo
oMMMMMwwwMdo.
oMMMMMMMMMo..
ooooooooooo..
"""
PARCEL_LIVE = {"o": INK, "L": (244, 200, 136, 255), "M": (214, 146, 78, 255), "d": (142, 88, 42, 255), "b": BLUE, "w": PAPER}
PARCEL_LOST = {"o": INK, "L": (52, 74, 108, 255), "M": (30, 48, 80, 255), "d": (20, 34, 62, 255), "b": (52, 74, 108, 255), "w": (30, 48, 80, 255)}


def parcel(colours):
    rows = PARCEL.split()
    box = np.zeros((len(rows), len(rows[0]), 4))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                box[y, x] = colours[c]
    return box


CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?&.,'-:/+%*"
# Titles and initials need no more than these, and a big letter takes 3.6 KB of the graphics pool.
BIG_CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ!&"


def bake_letters():
    art = glyphs("lettering.txt")
    icons = glyphs("icons.txt")
    images = [dispatch_label(scale2x(scale2x(art[c])), ord(c)) for c in BIG_CHARACTERS]
    for colour in (LED, PAPER):
        images += [scanner_type(scale2x(art[c]), colour) for c in CHARACTERS]
    images += [parcel(colours) for colours in (PARCEL_LOST, PARCEL_LIVE)]
    for colour in (LED, PAPER):
        images += [scanner_type(scale2x(icon), colour) for icon in icons.values()]
    frames = [(i[..., :3] / 255, np.zeros(i.shape[:2] + (3,)) + [0, 0, 1], i[..., 3] > 0, 0, 0) for i in images]
    return bake_figures("letters", frames, 255, lambda c, n: c, lambda c: c * 0, tight=False)


PANELS = ["title", "story1", "story2", "story3", "story4", "ending1", "ending2", "gameover"]


def bake_panels():
    for name in PANELS:
        art = Image.open(SHEETS / f"{name}.png").convert("RGB").resize((466, 466), Image.LANCZOS)
        if name == "title":
            shade = 1 - 0.78 * np.clip((np.arange(466) - 360) / 40, 0, 1)
            art = Image.fromarray((np.asarray(art) * shade[:, None, None]).astype(np.uint8))
        art.quantize(255, Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB").save(DRAWABLES / f"{name.capitalize()}.png")


def bake_icon():
    face = Image.open(SHEETS / "title.png").convert("RGBA").crop((324, 412, 484, 572))
    mask = Image.new("L", (480, 480))
    ImageDraw.Draw(mask).ellipse((0, 0, 479, 479), fill=255)
    icon = face.resize((60, 60), Image.LANCZOS)
    icon.putalpha(mask.resize((60, 60), Image.LANCZOS))
    icon.save(DRAWABLES / "LauncherIcon.png")


def bake_web():
    """The Controls page's icons, for the buttons of the web page."""
    icons = glyphs("icons.txt")
    for name in ("GUN", "GRENADE", "SWAP", "PAUSE"):
        art = scanner_type(scale2x(icons[name]), LED)
        Image.fromarray(art).resize((art.shape[1] * 2, art.shape[0] * 2), Image.NEAREST).save(WEB / f"{name.lower()}.png")


def save_preview(name, image):
    image.save(PREVIEW / f"{name}.png")


SETS = {"glow": bake_glow, "hero": bake_hero, "soldier": bake_soldier, "trooper": bake_trooper, "shield": bake_shield,
        "dog": bake_dog, "quad": bake_quad, "gunquad": bake_gunquad, "courier": bake_courier, "ride": bake_ride, "items": bake_items,
        "gags": bake_gags, "props": bake_props, "tank": bake_tank, "hexa": bake_hexa, "python": bake_python, "spider": bake_spider,
        "mum": bake_mum, "smoke": bake_smoke, "boom": bake_boom, "gibs": bake_gibs, "stuffing": bake_stuffing, "shadow": bake_shadow, "letters": bake_letters,
        "panels": bake_panels, "icon": bake_icon, "web": bake_web}
FIGURES = ["hero", "soldier", "trooper", "shield", "dog", "quad", "gunquad", "courier", "ride", "items", "gags", "props", "tank",
           "hexa", "python", "spider", "mum", "smoke", "boom", "letters"]
OPAQUE = ["Glow0", "Glow1", "Glow2", "Glow3", "Glow4", "Tracer", "TracerUp", "Orb", "Muzzle"]
STRIPS = ["Gibs", "Stuffing", "Shadow", "Limbs", "Faces"]


def write_resources():
    colours = "".join(f"<color>{r:02x}{g:02x}{b:02x}</color>" for r, g, b in INDEX_COLOURS)
    indexed = [n.capitalize() for n in FIGURES] + [f"{n.capitalize()}{part}" for n in MISSIONS for part in ("0", "1", "Far", "Sky")]
    lines = ["<resources>", "    <drawables>"]
    lines += [f'        <bitmap id="{n}" filename="{n}.png" dithering="none"><palette disableTransparency="true">{colours}</palette></bitmap>' for n in indexed]
    lines += [f'        <bitmap id="{n}" filename="{n}.png" automaticPalette="false" dithering="none"/>' for n in OPAQUE]
    lines += [f'        <bitmap id="{n.capitalize()}" filename="{n.capitalize()}.png" automaticPalette="true" dithering="none"/>' for n in PANELS]
    lines += [f'        <bitmap id="{n}" filename="{n}.png" automaticPalette="false" packingFormat="png"/>' for n in STRIPS]
    lines += ['        <bitmap id="LauncherIcon" filename="LauncherIcon.png" automaticPalette="false"/>',
              "    </drawables>", "</resources>", ""]
    (DRAWABLES / "drawables.xml").write_text("\n".join(lines))
    names = sorted(p.stem for p in BOOKS.glob("*.json"))
    body = "\n".join(f'    <jsonData id="{n[0].upper() + n[1:]}Book" filename="{n}.json"/>' for n in names)
    (BOOKS / "books.xml").write_text(f"<resources>\n{body}\n</resources>\n")
    body = "\n".join(f'    <jsonData id="{p.stem.capitalize()}Level" filename="{p.stem}.json"/>' for p in sorted(LEVELS.glob("*.json")))
    (LEVELS / "levels.xml").write_text(f"<resources>\n{body}\n</resources>\n")


def write_source():
    out = ["// Generated by art/bake.py.", "import Toybox.Lang;", "",
           "(:roomy)", f"const CELL_W = {CELL_W};", f"const CELL_H = {CELL_H};", f"const NO_FLOOR = {NO_FLOOR};",
           "(:roomy)", f"const GIB_SIZE = 26;", "(:roomy)", f"const STUFFING_SIZE = {STUFFING_SIZE};", f"const LIGHT_DIRS = {len(LIGHTS)};", f'const CHARACTERS = "{CHARACTERS}";',
           f'const BIG_CHARACTERS = "{BIG_CHARACTERS}";', ""]
    out += [f"const {kind} = {i};" for i, kind in enumerate(KINDS)]
    icons = list(glyphs("icons.txt"))
    out += ["", *(f"const ICON_{name} = {i};" for i, name in enumerate(icons)), f"const ICONS = {len(icons)};"]
    out += ["", f"const LEVELS = {len(MISSIONS)};", "", "module Baked {"]

    def func(name, body, kind, note=""):
        out.append(note + f"    function {name}() as {kind} {{\n        return {body} as {kind};\n    }}\n")

    func("shade", "[" + ",\n        ".join(str(r) for r in shade_table().tolist()) + "]", "Array<Array<Number>>")
    out.append("    // Per level: its data, two sheets, two codebooks, the far layer's sheet and codebook, the sky.")
    func("levelArt", "[" + ",\n        ".join(
        "[" + ", ".join([f"Rez.JsonData.{n}Level", f"Rez.Drawables.{n}0", f"Rez.Drawables.{n}1", f"Rez.JsonData.{n}0Book", f"Rez.JsonData.{n}1Book",
                         f"Rez.Drawables.{n}Far", f"Rez.JsonData.{n}FarBook", f"Rez.Drawables.{n}Sky"]) + "]" for n in map(str.capitalize, MISSIONS)) + "]",
         "Array<Array<ResourceId>>", "    (:roomy)\n")
    out.append("}\n")
    (DEMO / "source" / "Baked.mc").write_text("\n".join(out))


def run(name):
    return name, bake_level(name) if name in MISSIONS else SETS[name]()


if __name__ == "__main__":
    wanted = sys.argv[1:] or [*SETS, *MISSIONS]
    for folder in (PREVIEW, WEB, DRAWABLES, BOOKS, LEVELS):
        folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        for name, result in pool.map(run, [w for w in wanted if w != "source"]):
            print(name, result or "done")
    write_resources()
    write_source()
