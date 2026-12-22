"""Level 4: up the outside of M.U.M.'s headquarters, from a wet street to the roof she signs in neon."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *  # noqa: E402,F403

WIDTH_PX, TALL_PX = 640, 2700
STREET_ROW, ROOF_ROW = 2582, 356
WIDTH_M = WIDTH_PX / PX_PER_M
# Metres behind the lane: a ledge's front edge, the building's face, the back of its rooms.
FRONT, FACE, BACK = -0.35, 1.3, 4.0

# Left and right in px, pixel row, how it is built.
LEDGES = [
    (390, 590, 2510, "van"),
    (225, 355, 2440, "canopy"),
    (60, 195, 2372, "signbox"),
    (225, 350, 2306, "vents"),
    (365, 640, 2250, "cornice"),
    (215, 355, 2110, "balcony"),
    (40, 175, 2040, "gantry"),
    (545, 640, 1970, "balcony"),
    (215, 355, 1830, "balcony"),
    (175, 355, 1690, "balcony"),
    (15, 175, 1618, "gantry"),
    (215, 380, 1546, "scaffold"),
    (410, 600, 1474, "scaffold"),
    (225, 380, 1402, "scaffold"),
    (415, 640, 1330, "scaffold"),
    (0, 385, 1258, "plinth"),
    (285, 430, 1078, "terrace"),
    (470, 610, 1005, "terrace"),
    (0, 95, 987, "terrace"),
    (285, 430, 897, "terrace"),
    (285, 430, 717, "terrace"),
    (465, 610, 648, "terrace"),
    (290, 430, 579, "gantry"),
    (115, 255, 510, "terrace"),
    (290, 430, 441, "gantry"),
]
LIFTS = [dict(x=450, y0=2222, y1=1690), dict(x=190, y0=1230, y1=717)]
SHAFT_PX = 170


def at(px):
    return px / PX_PER_M


def height(row, y=FRONT):
    """The height in metres whose point y metres behind the lane lands on this pixel row."""
    return ((STREET_ROW - row) / PX_PER_M - y * math.sin(PITCH)) / math.cos(PITCH)


ROOF = height(ROOF_ROW, 0)
OFFICE_FLOORS = [height(row) for row in (2250, 2110, 1970, 1830, 1690)]
SITE = height(1550)
SUITE_FLOORS = [height(row) for row in (1258, 1078, 897, 717, 536)]


def paints():
    material("paving", 0x5d6472, "planks", 0.28, 0.3, 0.3, second=0x4a5160)
    material("puddle", 0x4c5a78, "plain", 0.12, 0, 0, scale=0.3)
    material("stone", 0x75687c, "blocks", 0.5, 0.5, 0.35, second=0x5f5468)
    material("panel", 0x557686, "plates", 0.38, 0.6, 0.35, second=0x486675)
    material("spandrel", 0x34505f, "plates", 0.4, 0.6, 0.4)
    material("shaft", 0x4a4f63, "corrugated", 0.5, 0.4, 0.5)
    material("raw", 0x8c8580, "blocks", 0.9, 0.6, 0.45)
    material("marble", 0x2f6a5c, "plates", 0.22, 0.5, 0.2, second=0x275a50)
    material("wine", 0x6d2c40, "plain", 0.4, 0.5, 0.2)
    material("brass", 0xd0a040, "plain", 0.3, 0.7, 0.2)
    material("tread", 0xa9adaa, "plain", 0.35, 0.6, 0.3)
    material("alloy", 0xb4bcc2, "plain", 0.35, 0.7, 0.25)
    material("plaster", 0x9c9478, "plain", 0.9, 0, 0.1)
    material("mint", 0x6f9488, "plain", 0.9, 0, 0.1)
    material("carpet", 0x3b4a63, "plain", 0.95, 0, 0.1)
    material("panelling", 0x7c4a2c, "planks", 0.5, 0.3, 0.2)
    material("suit", 0x20222e, "plain", 0.8, 0, 0)
    material("overall", 0xc2571e, "plain", 0.8, 0, 0.1)
    material("skin", 0xb97a58, "plain", 0.7, 0, 0)
    material("paper", 0xcfcabb, "plain", 0.8, 0.2, 0.1)
    material("leaf", 0x3f7a3c, "plain", 0.8, 0.2, 0.1)
    material("tarp", 0x2f63a6, "plain", 0.45, 0.4, 0.25)
    material("cone", 0xe0601c, "plain", 0.6, 0.4, 0.2)
    material("enamel", 0xd2c8ae, "plain", 0.3, 0.6, 0.25)
    material("glass", 0x1d4a5c, "plain", 0.2, 0, 0, scale=0.3)
    material("wiped", 0x3f8494, "plain", 0.2, 0, 0, scale=0.3)
    material("ink", 0x0c0b10, "plain", 0.9, 0, 0)
    material("redink", 0xc01c14, "plain", 0.9, 0, 0)
    material("pail", 0x2f8fb0, "plain", 0.4, 0.4, 0.1)
    glow("pink", 0xff3a96, 1.5)
    glow("aqua", 0x2fd4ff, 1.4)
    glow("violet", 0x9a55ff, 1.7)
    glow("amber", 0xffa030, 1.4)
    glow("mintglow", 0x55ff90, 1.2)
    glow("screen", 0x6fc4e8, 0.9)
    glow("tube", 0xe6f2ff, 1.6)
    glow("blind", 0xe8b060, 0.62)
    glow("tankwater", 0x1a86a8, 0.55)
    glow("main", 0x1f9ac0, 0.42)


def orb(center, radius, mat, squash=1.0, sides=16):
    rings = sides // 2
    verts = [(0, 0, -radius * squash)]
    for r in range(1, rings):
        t = -math.pi / 2 + math.pi * r / rings
        for i in range(sides):
            a = i / sides * math.tau
            verts.append((radius * math.cos(t) * math.cos(a), radius * math.cos(t) * math.sin(a), radius * squash * math.sin(t)))
    verts.append((0, 0, radius * squash))
    top, polys = len(verts) - 1, []
    for i in range(sides):
        j = (i + 1) % sides
        polys.append((0, 1 + j, 1 + i))
        polys.append((top, top - sides + i, top - sides + j))
        for r in range(rings - 2):
            a, b = 1 + r * sides, 1 + (r + 1) * sides
            polys.append((a + i, a + j, b + j, b + i))
    obj = mesh("orb", verts, polys, mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.location = center
    return obj


def panes(rects, y, mat):
    """Many flat rectangles (x0, x1, z0, z1) facing the player, as one mesh."""
    verts, polys = [], []
    for x0, x1, z0, z1 in rects:
        n = len(verts)
        verts += [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        polys.append((n, n + 1, n + 2, n + 3))
    if polys:
        mesh("panes", verts, polys, mat)


def slab_shape(points, y0, y1, mat, bevel=0.0):
    """An outline in x and z, listed anticlockwise as the player sees it, from y0 back to y1."""
    n = len(points)
    verts = [(x, y0, z) for x, z in points] + [(x, y1, z) for x, z in points]
    polys = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    polys += [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)]
    return mesh("shape", verts, polys, mat, bevel)


def wall(x0, x1, z0, z1, holes, mat, y=FACE, deep=0.4):
    """A face with openings, built as one mesh so that its seams don't collect edge wear."""
    xs = sorted({x0, x1, *(v for h in holes for v in h[:2])})
    zs = sorted({z0, z1, *(v for h in holes for v in h[2:])})
    index, verts, polys = {}, [], []

    def vert(i, j, back):
        if (i, j, back) not in index:
            index[i, j, back] = len(verts)
            verts.append((xs[i], y + deep * back, zs[j]))
        return index[i, j, back]

    def solid(i, j):
        if not (0 <= i < len(xs) - 1 and 0 <= j < len(zs) - 1):
            return False
        cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
        return not any(a < cx < b and c < cz < d for a, b, c, d in holes)

    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            if not solid(i, j):
                continue
            corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            polys.append(tuple(vert(*c, 0) for c in corners))
            for k, (di, dj) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                if not solid(i + di, j + dj):
                    a, b = corners[k], corners[(k + 1) % 4]
                    polys.append((vert(*b, 0), vert(*a, 0), vert(*a, 1), vert(*b, 1)))
    return mesh("wall", verts, polys, mat)


def frame(x0, x1, z0, z1, mat, mullions=0, y=FACE, thick=0.05):
    for px in [x0 + (x1 - x0) * i / (mullions + 1) for i in range(mullions + 2)]:
        box(px - thick, px + thick, y - 0.06, y + 0.12, z0, z1, mat, 0.01)
    for pz in (z0, z1):
        box(x0 - thick, x1 + thick, y - 0.1, y + 0.12, pz - thick, pz + thick, mat, 0.01)


def shell(x0, x1, z0, z1, back, floor="carpet", depth=BACK):
    box(x0, x1, depth, depth + 0.1, z0, z1, back, 0)
    box(x0, x1, FACE + 0.1, depth, z0 - 0.12, z0, floor, 0)
    box(x0, x1, FACE + 0.1, depth, z1, z1 + 0.1, "plaster", 0)
    for x in (x0 - 0.1, x1):
        box(x, x + 0.1, FACE + 0.1, depth, z0, z1, back, 0)


def neon(text, cx, y, z, size, ink, watts=24, board=None, pad=0.14):
    """sign(), centred on cx, spilling its colour on what is around it."""
    have = set(bpy.context.scene.collection.objects)
    w, h = sign(text, 0, y, z, size, board, ink, pad)
    for obj in set(bpy.context.scene.collection.objects) - have:
        obj.location.x += cx - w / 2
    colour = {"pink": 0xff3a96, "aqua": 0x2fd4ff, "violet": 0x9a55ff, "amber": 0xffa030, "mintglow": 0x55ff90}.get(ink)
    if colour and watts:
        spread = max(1, round(w / 1.6))
        for i in range(spread):
            lamp_light((cx + w * ((i + 0.5) / spread - 0.5), y - 0.55, z + h / 2), colour, watts / spread, 0.25)
    return w, h


def person(x, y, z, pose="stand", suit="suit", face=1, tie="wine"):
    """An office worker about 1.65 m tall; face is 1 to look right, -1 to look left."""
    hip = 0.8
    if pose == "sit":
        hip = 0.5
        for dy in (-0.09, 0.09):
            tube((x, y + dy, z + hip), (x + 0.4 * face, y + dy, z + hip), 0.085, suit, sides=10)
            tube((x + 0.4 * face, y + dy, z + hip), (x + 0.4 * face, y + dy, z), 0.07, suit, 0.06, sides=10)
    else:
        for dx in (-0.1, 0.1):
            tube((x + dx * 0.8, y, z + hip), (x + dx * 1.3, y, z), 0.09, suit, 0.07, sides=10)
            orb((x + dx * 1.3 + 0.05 * face, y - 0.03, z + 0.05), 0.09, "dark", 0.6, 10)
    chest = (x + (0.16 if pose == "slump" else 0) * face, y, z + hip + (0.42 if pose == "slump" else 0.55))
    tube((x, y, z + hip - 0.05), chest, 0.16, suit, 0.2, sides=14, bevel=0.03)
    head = (chest[0] + (0.22 if pose == "slump" else 0.02) * face, y, chest[2] + (0.1 if pose == "slump" else 0.24))
    orb(head, 0.14, "skin", 1.15)
    orb((head[0] - 0.05 * face, y + 0.05, head[2] + 0.075), 0.13, "ink", 0.85)
    if tie:
        box(chest[0] - 0.03, chest[0] + 0.03, y - 0.2, y - 0.16, chest[2] - 0.32, chest[2] - 0.02, tie, 0.01)
    hands = {"stand": ((0.26, -0.5), (-0.26, -0.5)), "sit": ((0.42, -0.24), (0.36, -0.24)), "slump": ((0.4, -0.1), (0.5, -0.1)),
             "cheer": ((0.34, 0.5), (-0.34, 0.5)), "phone": ((0.14, 0.2), (-0.26, -0.45)), "point": ((0.55, 0.05), (-0.24, -0.4)),
             "hold": ((0.36, -0.2), (0.3, -0.24)), "putt": ((0.2, -0.45), (0.12, -0.45))}[pose]
    for side, (dx, dz) in zip((1, -1), hands):
        a = (chest[0] + 0.18 * side * (0.5 if pose in ("sit", "hold", "slump", "putt") else 1), y - 0.1, chest[2] - 0.05)
        b = (chest[0] + dx * face, y - 0.16, chest[2] + dz)
        mid = tuple((p + q) / 2 + o for p, q, o in zip(a, b, (0.05 * side, -0.04, -0.05)))
        tube(a, mid, 0.065, suit, 0.055, sides=8)
        tube(mid, b, 0.055, suit, 0.045, sides=8)
        orb(b, 0.055, "skin", 1, 8)
    return head


def desk(x, y, z, worker="sit", screen="screen", face=1):
    """A desk whose screen faces the player, with its worker's back to us."""
    box(x, x + 1.25, y + 0.1, y + 0.75, z + 0.68, z + 0.74, "enamel", 0.01)
    for px in (x + 0.04, x + 1.17):
        box(px, px + 0.05, y + 0.12, y + 0.7, z, z + 0.7, "dark", 0.01)
    box(x + 0.62, x + 1.16, y + 0.5, y + 0.55, z + 0.84, z + 1.24, "dark", 0.01)
    panes([(x + 0.66, x + 1.12, z + 0.88, z + 1.2)], y + 0.49, screen)
    lamp_light((x + 0.88, y + 0.3, z + 1.05), 0x70c8ff, 2.5, 0.15)
    box(x + 0.05, x + 0.4, y + 0.3, y + 0.62, z + 0.74, z + 0.74 + rng.uniform(0.08, 0.4), "paper", 0.01)
    if worker:
        cx = x + 0.55
        tube((cx, y - 0.1, z), (cx, y - 0.1, z + 0.45), 0.04, "dark", sides=8)
        box(cx - 0.2, cx + 0.2, y - 0.34, y - 0.28, z + 0.5, z + 1.0, "wine", 0.04)
        person(cx, y - 0.1, z, worker, face=face)


def plant(x, y, z, tall=1.0):
    tube((x, y, z), (x, y, z + 0.32), 0.14, "copper", 0.2, sides=14)
    for i in range(9):
        a = i / 9 * math.tau + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.2, 0.42) * tall
        tube((x, y, z + 0.3), (x + r * math.cos(a), y + r * 0.6 * math.sin(a), z + 0.3 + tall * rng.uniform(0.35, 0.8)), 0.02, "leaf", 0.07, sides=6)


def ceiling_light(x0, x1, z, y=2.7, color=0xd8ecff, watts=55, mat="tube"):
    box(x0, x1, y - 0.08, y + 0.08, z - 0.05, z, mat, 0)
    lamp_light(((x0 + x1) / 2, y, z - 0.3), color, watts, 0.4)


def bulkhead(x, z, y=FACE, color=0xffb060, watts=34):
    box(x - 0.13, x + 0.13, y - 0.12, y, z - 0.09, z + 0.12, "dark", 0.03)
    orb((x, y - 0.15, z - 0.02), 0.085, "lamp", 0.8, 12)
    lamp_light((x, y - 0.5, z - 0.12), color, watts, 0.1)


def aircon(x, z, y=FACE, w=0.95):
    box(x, x + w, y - 0.52, y, z, z + 0.62, "enamel", 0.05)
    tube((x + w * 0.4, y - 0.56, z + 0.31), (x + w * 0.4, y - 0.4, z + 0.31), 0.25, "dark", sides=24, bevel=0.02)
    for i in range(5):
        t = i / 5 * math.tau
        tube((x + w * 0.4, y - 0.58, z + 0.31), (x + w * 0.4 + 0.21 * math.cos(t), y - 0.57, z + 0.31 + 0.21 * math.sin(t)), 0.02, "alloy", 0.05, sides=6)
    for i in range(4):
        box(x + w * 0.74, x + w * 0.94, y - 0.55, y - 0.4, z + 0.12 + i * 0.11, z + 0.17 + i * 0.11, "dark", 0.01)
    for px in (x + 0.1, x + w - 0.16):
        box(px, px + 0.06, y - 0.45, y, z - 0.08, z, "girder", 0.01)


def cable(a, b, sag, mat="dark", radius=0.022, bulbs=None):
    a, b = Vector(a), Vector(b)
    points = [a.lerp(b, i / 12) - Vector((0, 0, sag * 4 * (i / 12) * (1 - i / 12))) for i in range(13)]
    for p, q in zip(points, points[1:]):
        tube(p, q, radius, mat, sides=6)
    if bulbs:
        for p in points[1:-1:2]:
            orb(p - Vector((0, 0, 0.09)), 0.07, "lamp", 1.2, 10)
            lamp_light(p - Vector((0, 0.15, 0.2)), bulbs, 9, 0.08)


def rail(x0, x1, y, z, mat="alloy", tall=0.85):
    n = max(1, round((x1 - x0) / 0.7))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        tube((x, y, z), (x, y, z + tall), 0.022, mat, sides=8)
    for h in (tall * 0.5, tall):
        tube((x0, y, z + h), (x1, y, z + h), 0.024, mat, sides=8)


def deck(x0, x1, z, top="tread", lip="hazard", thick=0.13, back=FACE):
    box(x0, x1, FRONT, back, z - thick, z, top, 0.02)
    box(x0 - 0.02, x1 + 0.02, FRONT - 0.03, FRONT + 0.09, z - thick - 0.05, z + 0.015, lip, 0.02)


def brackets(x0, x1, z, mat, drop=0.75):
    for x in (x0 + 0.18, x1 - 0.18):
        slab = [(FACE, z - drop), (FACE, z), (FRONT + 0.25, z), (FRONT + 0.25, z - 0.1)]
        verts = [(x + dx, y, h) for dx in (-0.05, 0.05) for y, h in slab]
        mesh("bracket", verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (3, 2, 6, 7), (1, 0, 4, 5), (2, 1, 5, 6)], mat, 0.01)


def van(x0, x1, z):
    y0, y1 = 0.1, 1.75
    top = z
    body = [(x0, 0.32), (x1 - 0.15, 0.32), (x1, 0.45), (x1, 0.78), (x1 - 0.5, 0.9), (x1 - 0.75, top), (x0, top)]
    slab_shape(body, y0, y1, "enamel", 0.06)
    box(x0 - 0.02, x1 - 0.72, y0 - 0.06, y0 + 0.08, top - 0.12, top + 0.02, "hazard", 0.02)
    slab_shape([(x1 - 1.02, 0.84), (x1 - 0.58, 0.84), (x1 - 0.82, top - 0.2), (x1 - 1.02, top - 0.2)], y0 - 0.03, y0 + 0.05, "glass", 0.01)
    box(x0, x1 - 0.1, y0 - 0.03, y0 + 0.05, 0.42, 0.52, "red", 0.01)
    for x in (x0 + 0.7, x1 - 0.7):
        tube((x, y0 - 0.06, 0.3), (x, y0 + 0.3, 0.3), 0.3, "dark", sides=28, bevel=0.04)
        tube((x, y0 - 0.09, 0.3), (x, y0, 0.3), 0.15, "alloy", sides=20, bevel=0.02)
    orb((x1 - 0.04, y0 + 0.2, 0.62), 0.09, "lamp")
    spot((x1 + 0.05, y0 + 0.2, 0.62), (x1 + 2, 0, 0), 0xffe0a0, 160, 60)
    box(x0 - 0.03, x0 + 0.05, y0 + 0.05, y0 + 0.25, 0.6, 0.85, "alarm", 0.01)
    sign("SORRY WE MISSED YOU.", x0 + 0.02, y0 - 0.01, 0.92, 0.2, None, "redink", 0.06)
    sign("WE'LL AIM BETTER.", x0 + 0.02, y0 - 0.01, 0.6, 0.2, None, "ink", 0.06)


def gargoyle(x, z, face, y=0.95):
    """A stone beast whose head is a security camera."""
    box(x - 0.24, x + 0.24, y - 0.1, FACE, z - 0.24, z, "stone", 0.04)
    orb((x - 0.06 * face, y, z + 0.27), 0.27, "stone", 1.05)
    orb((x + 0.08 * face, y - 0.05, z + 0.48), 0.2, "stone", 0.9)
    for dy in (-0.16, 0.12):
        tube((x + 0.1 * face, y + dy, z + 0.38), (x + 0.24 * face, y + dy, z + 0.03), 0.07, "stone", 0.05, sides=8)
    wing = [(x - 0.12 * face, z + 0.4), (x - 0.62 * face, z + 0.98), (x - 0.5 * face, z + 0.62), (x - 0.66 * face, z + 0.52), (x - 0.42 * face, z + 0.3)]
    slab_shape(wing if face < 0 else wing[::-1], y + 0.12, y + 0.2, "stone", 0.02)
    a, b = Vector((x - 0.02 * face, y - 0.08, z + 0.68)), Vector((x + 0.5 * face, y - 0.2, z + 0.54))
    tube(a, b, 0.13, "enamel", sides=14, bevel=0.02)
    tube(b, b + (b - a) * 0.18, 0.15, "dark", sides=14)
    orb(b + (b - a) * 0.2, 0.085, "alarm", 1, 12)
    for dy in (-0.09, 0.09):
        tube((x + 0.02 * face, y - 0.08 + dy, z + 0.76), (x - 0.12 * face, y - 0.08 + dy, z + 0.95), 0.05, "stone", 0.01, sides=8)
    lamp_light(b + (b - a) * 0.6 + Vector((0, -0.2, 0)), 0xff3020, 16, 0.08)


def street():
    box(-1, WIDTH_M + 1, FLOOR_NEAR, FLOOR_FAR, -0.3, 0, "paving", 0.02)
    for x, y, r in ((1.6, -0.35, 0.9), (4.7, 0.5, 0.8), (7.4, -0.6, 1.1), (12.3, -0.1, 0.8), (6.4, 1.5, 0.9)):
        points = [(x + r * math.cos(i / 24 * math.tau) * (1 + 0.16 * math.sin(i * 0.9 + x)),
                   max(FLOOR_NEAR + 0.2, y + 0.42 * r * math.sin(i / 24 * math.tau))) for i in range(24)]
        mesh("puddle", [(px, py, 0.004) for px, py in points], [tuple(range(24))], "puddle")
    y = FLOOR_NEAR
    box(-1, WIDTH_M + 1, y - 0.1, y + 0.3, -0.24, 0.02, "hazard", 0.03)
    box(-1, WIDTH_M + 1, y, y + 0.4, -4, -0.24, "brick", 0)
    for x in (0.0, 3.3, 6.6, 9.9, 13.1):
        box(x - 0.25, x + 0.25, y - 0.2, y + 0.1, -4, -0.26, "slab", 0.04)
    # The parcel post: a lit glass main with parcels on their way to someone else.
    box(-1, WIDTH_M + 1, y - 0.12, y, -1.42, -0.72, "main", 0)
    for z in (-1.46, -0.68):
        tube((-1, y - 0.22, z), (WIDTH_M + 1, y - 0.22, z), 0.07, "pipe", sides=12)
    for i in range(16):
        x = i * 0.9
        box(x, x + 0.08, y - 0.3, y - 0.08, -1.48, -0.66, "girder", 0.02)
        if i % 5 != 2:
            s = rng.uniform(0.3, 0.48)
            box(x + 0.25, x + 0.25 + s, y - 0.24, y - 0.14, -1.34, -1.34 + s, rng.choice(("timber", "wood", "timber", "wine")), 0.02, rng.uniform(-0.2, 0.2))
            box(x + 0.22 + s / 2, x + 0.28 + s / 2, y - 0.26, y - 0.14, -1.34, -1.34 + s, "paper", 0)
    for x in (2.0, 5.2, 8.4, 11.6):
        lamp_light((x, y - 0.7, -1.05), 0x2fd4ff, 9, 0.3)
    pipe_run([(-0.5, y - 0.3, -1.85), (WIDTH_M + 0.5, y - 0.3, -1.85)], 0.14, "copper", 1.4)
    tube((-1, y - 0.2, -2.15), (WIDTH_M + 1, y - 0.2, -2.15), 0.06, "dark", sides=8)


def lobby():
    top = OFFICE_FLOORS[0]
    face = 2.4
    holes = [(at(26), at(196), 0.0, 2.5), (at(226), at(354), 0.0, 2.95), (at(396), at(628), 0.35, 5.6), (at(60), at(190), 4.75, 6.0)]
    wall(-1, WIDTH_M + 1, 0, top + 0.3, holes, "stone", face, 0.5)
    box(-1, WIDTH_M + 1, face - 0.14, face, 0, 0.42, "dark", 0.03)
    for px in (8, 211, 374, 634):
        box(at(px) - 0.24, at(px) + 0.24, face - 0.32, face, 0, top, "stone", 0.05)
        box(at(px) - 0.31, at(px) + 0.31, face - 0.4, face, 0, 0.55, "dark", 0.04)
        for z in (3.05, 6.3):
            box(at(px) - 0.3, at(px) + 0.3, face - 0.38, face, z, z + 0.16, "brass", 0.03)
        for dx in (-0.12, 0.12):
            box(at(px) + dx - 0.02, at(px) + dx + 0.02, face - 0.35, face - 0.3, 0.6, 3.0, "brass", 0)

    box(at(26), at(196), face + 0.15, face + 0.3, 0, 2.5, "teal", 0)
    box(at(20), at(202), face - 0.1, face + 0.2, 2.42, 2.62, "girder", 0.02)
    sign("BACK IN 5\nBUSINESS YEARS", at(48), face + 0.12, 1.15, 0.22, "paper", "ink", 0.1)
    x0, x1 = at(396), at(628)
    shell(x0 - 0.3, x1 + 0.3, 0.02, 6.2, "wine", "panelling", 5.6)
    frame(x0, x1, 0.35, 5.6, "brass", 3, face, 0.045)
    box(x0, x1, face - 0.05, face + 0.1, 3.0, 3.08, "brass", 0.01)
    cx = (x0 + x1) / 2
    tube((cx, 5.5, 2.9), (cx, 5.6, 2.9), 1.05, "brass", sides=40, bevel=0.03)
    tube((cx, 5.45, 2.9), (cx, 5.6, 2.9), 0.93, "paper", sides=40)
    mum_face(cx, 5.4, 2.84, 0.76)
    for dx in (-1.65, 1.65):
        plant(cx + dx, 5.0, 0.0, 1.7)
        tube((cx + dx, 5.5, 3.6), (cx + dx, 5.5, 3.95), 0.1, "lamp", 0.16, sides=14)
        lamp_light((cx + dx, 5.0, 3.8), 0x328bff, 126, 0.3)
    lamp_light((cx, 3.6, 4.9), 0x4294ff, 234, 0.5)
    for i, px in enumerate((404, 446, 489, 531, 574)):
        person(at(px) + 0.45, 3.5, 0.55, ("stand", "phone", "slump", "stand", "stand")[i], face=-1, tie=("wine", "teal", None, "mustard", "wine")[i])
    box(x0 - 0.2, x1 + 0.2, 3.2, 4.4, 0, 0.55, "panelling", 0)
    neon("NOW SERVING: 4\nYOU ARE: 90,418", cx, face - 0.1, 4.92, 0.24, "amber", 18, "dark", 0.09)

    x0, x1 = at(226), at(354)
    shell(x0, x1, 0.02, 2.95, "wine", "panelling", 4.4)
    cx = (x0 + x1) / 2
    tube((cx, 2.9, 0), (cx, 2.9, 2.6), 0.05, "brass", sides=10)
    for dx in (-1.05, -0.5, 0.62, 1.05):
        box(cx + dx - 0.035, cx + dx + 0.035, 2.4, 3.2, 0, 2.6, "brass", 0.01)
    box(cx - 1.1, cx + 1.1, 2.35, 3.3, 2.5, 2.72, "brass", 0.02)
    lamp_light((cx, 2.9, 2.2), 0x3a8fff, 162, 0.3)
    box(cx - 1.15, cx + 1.15, FRONT + 0.6, 2.4, 0, 0.012, "wine", 0)

    x0, x1 = at(60), at(190)
    shell(x0, x1, 4.6, 6.1, "blind", "panelling", 2.95)
    frame(x0, x1, 4.75, 6.0, "dark", 2, face)
    person(x0 + 0.8, 2.75, 4.1, "phone")
    person(x0 + 1.8, 2.75, 4.1, "point", face=-1)

    lamp_post(at(212), 1.5, height=3.3, watts=120)
    tube((at(368), 0.9, 0), (at(368), 0.9, 0.62), 0.14, "red", bevel=0.03)
    orb((at(368), 0.9, 0.64), 0.15, "red")
    for dx in (-0.17, 0.17):
        tube((at(368), 0.9, 0.42), (at(368) + dx, 0.85, 0.42), 0.06, "red", sides=10)
    box(at(4), at(44), 0.9, 1.6, 0, 1.3, "red", 0.05)
    box(at(8), at(40), 0.86, 1.0, 0.92, 1.0, "dark", 0.01)
    sign("FULL", at(8), 0.88, 0.5, 0.2, "paper", "ink", 0.04)
    pipe_run([(at(633), 1.9, 0), (at(633), 1.9, 6.9)], 0.09, "copper", 1.3)


def mum_face(x, y, z, r):
    """M.U.M.'s portrait: a screen-headed mother with a bun and a patient smile."""
    orb((x, y + 0.02, z + r * 0.88), r * 0.36, "suit", 1, 20)
    tube((x, y, z), (x, y + 0.08, z), r * 0.86, "suit", sides=36)
    box(x - r * 0.62, x + r * 0.62, y - 0.1, y, z - r * 0.55, z + r * 0.5, "enamel", 0.06)
    panes([(x - r * 0.52, x + r * 0.52, z - r * 0.44, z + r * 0.4)], y - 0.11, "tankwater")
    for dx in (-0.24, 0.24):
        orb((x + dx * r, y - 0.13, z + r * 0.12), r * 0.08, "tube", 1.4, 12)
    arc = [(x + r * 0.27 * math.cos(t), y - 0.13, z - r * 0.08 + r * 0.17 * math.sin(t)) for t in [math.pi * (1 + i / 8) for i in range(9)]]
    for a, b in zip(arc, arc[1:]):
        tube(a, b, r * 0.035, "tube", sides=6)
    for dx in (-1, 1):
        orb((x + dx * r * 0.68, y - 0.03, z - r * 0.4), r * 0.09, "brass", 1, 10)


def ledge(x0, x1, row, kind):
    x0, x1, z = at(x0), at(x1), height(row)
    if kind == "van":
        van(x0, x1, height(row, 0.04))
    elif kind == "canopy":
        deck(x0, x1, z, "tread", "hazard", 0.16, 2.4)
        box(x0 + 0.03, x1 - 0.03, FRONT + 0.05, 2.3, z - 0.5, z - 0.14, "dark", 0.02)
        neon("DELIVERIES: REAR\nREAR: CLOSED", (x0 + x1) / 2, FRONT, z - 0.93, 0.2, "pink", 60, "dark", 0.08)
        for x in (x0 + 0.1, x1 - 0.1):
            tube((x, FRONT + 0.2, z), (x, 2.3, z + 1.3), 0.03, "brass", sides=8)
    elif kind == "signbox":
        deck(x0, x1, z, "tread", "hazard", 0.14, 2.4)
        box(x0 + 0.05, x1 - 0.05, FRONT + 0.06, 0.4, z - 0.85, z - 0.14, "dark", 0.04)
        neon("LOST & LOST", (x0 + x1) / 2, FRONT + 0.05, z - 0.8, 0.33, "aqua", 70)
        for x in (x0 + 0.3, x1 - 0.3):
            box(x - 0.05, x + 0.05, 0.3, 2.4, z - 0.35, z - 0.2, "girder", 0.02)
    elif kind == "vents":
        deck(x0, x1, z, "tread", "hazard", 0.13, 2.4)
        for x in (x0 + 0.08, x0 + 1.32):
            aircon(x, z - 0.86, 0.6, 1.15)
        brackets(x0, x1, z, "girder", 0.6)
        pipe_run([(x1 - 0.1, 2.1, z - 0.5), (x1 - 0.1, 2.1, z - 2.4)], 0.07, "pipe", 1.0)
    elif kind == "cornice":
        deck(x0, x1 + 1, z, "tread", "hazard", 0.2, 2.8)
        box(x0, x1 + 1, FRONT + 0.1, 2.4, z - 0.55, z - 0.2, "stone", 0.03)
        for i in range(7):
            x = x0 + 0.2 + i * 0.85
            box(x, x + 0.28, FRONT + 0.02, 2.4, z - 0.85, z - 0.5, "stone", 0.04)
        for i in range(3):
            x = x0 + 1.2 + i * 0.55
            tube((x, 1.2, z), (x, 1.2, z + 0.45), 0.13, "alloy", 0.13, sides=14)
            for k in range(4):
                tube((x, 1.2, z + 0.05 + k * 0.1), (x, 1.2, z + 0.09 + k * 0.1), 0.17, "red", sides=14)
    elif kind == "balcony":
        deck(x0, x1, z)
        brackets(x0, x1, z, "girder")
        rail(x0 + 0.05, x1 - 0.05, FACE - 0.12, z)
        bulkhead(x1 - 0.22, z + 2.42)
    elif kind == "gantry":
        deck(x0, x1, z, back=0.85)
        box(x0 + 0.06, x1 - 0.06, FRONT + 0.04, 0.8, z - 0.36, z - 0.12, "teal", 0.03)
        hook = (SITE if z < SITE else ROOF) - 0.3
        for x in (x0 + 0.06, x1 - 0.06):
            tube((x, 0.75, z), (x, 0.75, z + 1.0), 0.035, "alloy", sides=8)
            tube((x, 0.75, z + 1.0), (x, 0.75, min(z + 3.0, hook)), 0.016, "dark", sides=6)
            box(x - 0.1, x + 0.1, 0.62, 0.86, z + 0.3, z + 0.62, "cone", 0.03)
        for h in (0.5, 0.95):
            tube((x0, 0.8, z + h), (x1, 0.8, z + h), 0.024, "alloy", sides=8)
        tube((x0 + 0.55, 0.55, z), (x0 + 0.55, 0.55, z + 0.3), 0.12, "pail", 0.16, sides=14)
        tube((x0 + 0.5, 0.6, z + 0.1), (x0 + 0.85, 0.72, z + 1.15), 0.02, "wood", sides=6)
        box(x0 + 0.62, x0 + 1.08, 0.66, 0.74, z + 1.12, z + 1.2, "dark", 0.01)
        lamp_light(((x0 + x1) / 2, -0.1, min(z + 1.9, hook - 0.4)), 0xbfe4ff, 14, 0.2)
    elif kind == "scaffold":
        deck(x0, x1, z, "wood", "hazard", 0.1, 1.2)
        for x in (x0 + 0.08, x1 - 0.08):
            tube((x, 1.05, max(z - 2.9, SITE)), (x, 1.05, z + 1.5), 0.045, "alloy", sides=10)
            tube((x, 0.05, z - 0.4), (x, 0.05, z), 0.045, "alloy", sides=10)
            tube((x, 0.05, z - 0.15), (x, 1.05, z - 0.15), 0.04, "alloy", sides=8)
        tube((x0 + 0.08, 1.05, max(z - 1.5, SITE)), (x1 - 0.08, 1.05, z - 0.1), 0.03, "alloy", sides=8)
        for h in (0.5, 0.95):
            tube((x0, 1.05, z + h), (x1, 1.05, z + h), 0.03, "alloy", sides=8)
        box(x0 + 0.1, x1 - 0.1, 1.0, 1.06, z, z + 0.16, "wood", 0.01)
    elif kind == "plinth":
        deck(x0 - 1, x1, z, "tread", "brass", 0.24, 2.6)
        box(x0 - 1, x1 - 0.03, FRONT + 0.1, 2.6, z - 0.75, z - 0.24, "marble", 0.03)
        box(x0 - 1, x1, FRONT + 0.02, 2.6, z - 0.88, z - 0.72, "brass", 0.02)
    elif kind == "terrace":
        deck(x0, x1, z, "tread", "brass", 0.2)
        box(x0 + 0.12, x1 - 0.12, FRONT + 0.16, FACE, z - 0.42, z - 0.2, "marble", 0.04)
        for x in (x0 + 0.35, x1 - 0.35):
            slab_shape([(x - 0.13, z - 1.0), (x + 0.13, z - 1.0), (x + 0.2, z - 0.4), (x - 0.2, z - 0.4)], 0.55, FACE, "brass", 0.03)
        n = round((x1 - x0) / 0.36)
        for i in range(n):
            x = x0 + 0.18 + i * (x1 - x0 - 0.36) / (n - 1)
            tube((x, FACE - 0.2, z), (x, FACE - 0.2, z + 0.32), 0.07, "stone", 0.04, sides=10)
            tube((x, FACE - 0.2, z + 0.32), (x, FACE - 0.2, z + 0.6), 0.04, "stone", 0.07, sides=10)
        box(x0 + 0.05, x1 - 0.05, FACE - 0.3, FACE - 0.1, z + 0.6, z + 0.7, "stone", 0.02)


def shaft(lift, z0, z1, back):
    """Two toothed guide rails with a clear way between them."""
    left, right = at(lift["x"] - SHAFT_PX / 2), at(lift["x"] + SHAFT_PX / 2)
    for x in (left - 0.11, right + 0.11):
        box(x - 0.1, x + 0.1, 0.35, 0.45, z0, z1, "girder", 0.02)
        box(x - 0.045, x + 0.045, 0.45, FACE, z0, z1, "dark", 0.01)
        inner = 0.07 if x < (left + right) / 2 else -0.07
        for i in range(int((z1 - z0) / 0.24)):
            box(x + inner - 0.03, x + inner + 0.03, 0.28, 0.38, z0 + i * 0.24, z0 + 0.11 + i * 0.24, "alloy", 0.01)
    if back:
        box(left - 0.3, right + 0.3, 2.6, 2.8, z0 - 0.5, z1 + 0.5, "shaft", 0)
        for x in (left, right):
            box(x - 0.1, x + 0.1, FACE, 2.6, z0, z1, "spandrel", 0)
        for dx in (0.14, 0.3):
            tube((left + dx, 2.5, z0), (left + dx, 2.5, z1), 0.05, "copper", sides=10)
        for x in ((left + right) / 2 - 0.1, (left + right) / 2 + 0.1):
            tube((x, 2.2, z0), (x, 2.2, z1), 0.02, "dark", sides=6)


def offices():
    lift = LIFTS[0]
    f0, f1 = OFFICE_FLOORS[0], SITE
    wide, slim = (at(16), at(344)), (at(562), at(628))
    holes = []
    for f in OFFICE_FLOORS:
        holes.append((*wide, f + 0.12, f + 2.15))
        holes.append((*slim, f + 0.45, f + 2.0))
    left, right = at(355), at(545)
    wall(-1, left, f0 - 0.9, f1 + 0.05, [h for h in holes if h[1] < left], "panel")
    wall(right, WIDTH_M + 1, f0, f1 + 0.05, [h for h in holes if h[0] > right], "panel")
    for i, f in enumerate(OFFICE_FLOORS):
        shell(-0.6, left - 0.1, f, f + 2.6, "mint" if i % 2 else "plaster")
        frame(*wide, f + 0.12, f + 2.15, "dark", 3)
        shell(right + 0.1, WIDTH_M + 0.6, f, f + 2.6, "blind" if i % 2 else "plaster", depth=2.5 if i % 2 else BACK)
        frame(*slim, f + 0.45, f + 2.0, "dark", 1)
        for x0, x1 in ((-1, left), (right, WIDTH_M + 1)):
            box(x0, x1, FACE - 0.07, FACE + 0.02, f + 2.28, f + 2.36, "girder", 0.01)
            box(x0, x1, FACE - 0.05, FACE + 0.02, f - 0.1, f - 0.04, "dark", 0.01)
    cubicles(OFFICE_FLOORS[0])
    email_meeting(OFFICE_FLOORS[1])
    printer_fire(OFFICE_FLOORS[2])
    mandatory_fun(OFFICE_FLOORS[3])
    night_shift(OFFICE_FLOORS[4])
    for i, f in enumerate(OFFICE_FLOORS):
        cx = at(595)
        if i % 2:
            person(cx + 0.1, 2.2, f - 0.2, ("", "cheer", "", "slump")[i], face=-1)
        else:
            ceiling_light(cx - 0.5, cx + 0.5, f + 2.5, 3.0, 0x5aa2ff, 72)
            plant(cx - 0.25, 2.4, f + 0.3, 1.2)
            person(cx + 0.35, 2.7, f - 0.2, ("phone", "", "stand", "", "hold")[i], face=-1)

    shaft(lift, f0, height(1580), True)
    left, right = at(lift["x"] - SHAFT_PX / 2), at(lift["x"] + SHAFT_PX / 2)
    for i, f in enumerate(OFFICE_FLOORS):
        box(left, right, 2.45, 2.62, f - 0.2, f + 0.02, "girder", 0.02)
        neon(str(i + 8), right - 0.55, 2.6, f + 0.7, 0.7, "paper", 0)
        orb((left + 1.75, 2.45, f + 2.3), 0.1, "alarm" if i == 4 else "lamp", 1, 12)
        lamp_light((left + 1.75, 2.0, f + 2.2), 0xff5030 if i == 4 else 0x4294ff, 75.6)
    sign("MAX LOAD:\n3 PARCELS\nOR 1 HERO", left + 0.8, 2.1, OFFICE_FLOORS[0] + 0.55, 0.2, "enamel", "ink", 0.08)
    sign("DO NOT PUSH\nTHE ENVELOPE", left + 0.42, 2.1, OFFICE_FLOORS[2] + 0.75, 0.2, "paper", "redink", 0.08)
    box(left - 0.3, right + 0.3, 0.9, 2.6, height(1580), height(1580) + 0.35, "hazard", 0.03)
    tube(((left + right) / 2, 1.3, height(1580) + 0.35), ((left + right) / 2, 1.55, height(1580) + 0.35), 0.42, "rust", sides=28, bevel=0.03)

    aircon(at(20), OFFICE_FLOORS[1] - 0.78)
    aircon(at(72), OFFICE_FLOORS[1] - 0.78)
    aircon(at(20), OFFICE_FLOORS[3] - 0.78)
    aircon(at(552), OFFICE_FLOORS[4] - 0.78)
    pipe_run([(at(8), 1.1, f0 - 0.6), (at(8), 1.1, f1 - 0.6)], 0.08, "copper", 1.5)
    pipe_run([(at(633), 1.1, f0 + 0.2), (at(633), 1.1, OFFICE_FLOORS[2] - 0.4)], 0.09, "pipe", 1.4)
    cable((at(0), 1.0, OFFICE_FLOORS[2] - 0.2), (at(215), 1.0, OFFICE_FLOORS[2] - 0.35), 0.25)
    cable((at(60), 1.0, OFFICE_FLOORS[3] - 0.15), (at(355), 1.0, OFFICE_FLOORS[3] - 0.4), 0.3)
    box(at(548), at(606), 0.35, 0.65, OFFICE_FLOORS[0] + 0.55, OFFICE_FLOORS[1] + 0.25, "dark", 0.04)
    for i, letter in enumerate("OVERTIME"[::-1]):
        neon(letter, at(577), 0.33, OFFICE_FLOORS[0] + 0.52 + i * 0.32, 0.25, "violet" if i % 2 else "pink", 9, None, 0.02)
    neon("THINK INSIDE THE BOX", at(250), FACE - 0.02, OFFICE_FLOORS[2] - 0.72, 0.25, "aqua", 60)
    neon("ONE BIG FAMILY PACK", at(92), FACE - 0.02, OFFICE_FLOORS[4] - 0.72, 0.23, "pink", 50)


def cubicles(f):
    for i in range(3):
        x = 0.55 + i * 2.2
        box(x - 0.12, x - 0.06, 2.3, 3.9, f, f + 1.3, "carpet", 0.02)
        desk(x, 2.7, f, ("sit", "slump", "sit")[i], ("screen", "mintglow", "screen")[i])
    for x in (1.0, 3.4, 5.8):
        ceiling_light(x, x + 1.1, f + 2.5)
    person(6.95, 2.0, f, "hold", face=-1)
    box(6.4, 6.75, 1.75, 2.05, f + 1.0, f + 1.3, "timber", 0.02)


def email_meeting(f):
    ceiling_light(1.0, 2.4, f + 2.5, color=0x5ea4ff)
    ceiling_light(4.2, 5.6, f + 2.5, color=0x5ea4ff)
    box(0.7, 4.0, 2.4, 3.2, f + 0.66, f + 0.74, "panelling", 0.03)
    tube((2.3, 2.8, f), (2.3, 2.8, f + 0.68), 0.12, "dark", sides=14)
    for x, face, pose in ((0.75, 1, "sit"), (1.7, 1, "slump"), (3.0, -1, "sit"), (3.95, -1, "slump")):
        person(x, 3.3 if 1 < x < 3.5 else 2.7, f, pose, face=face)
    box(4.75, 6.55, 3.75, 3.85, f + 0.45, f + 1.5, "paper", 0.02)
    chart = [(4.9, 1.35), (5.2, 1.2), (5.5, 1.28), (5.9, 0.85), (6.4, 0.55)]
    for (ax, az), (bx, bz) in zip(chart, chart[1:]):
        tube((ax, 3.72, f + az), (bx, 3.72, f + bz), 0.035, "alarm", sides=6)
    person(5.0, 2.8, f, "point")


def printer_fire(f):
    ceiling_light(0.6, 1.6, f + 2.5, watts=30)
    x = 4.4
    box(x, x + 0.95, 2.4, 3.1, f, f + 0.85, "enamel", 0.05)
    box(x - 0.05, x + 1.0, 2.35, 3.15, f + 0.85, f + 1.0, "dark", 0.03)
    for i in range(7):
        a = 0.1 + i * 0.13
        tube((x + a, 2.7, f + 0.95), (x + a + rng.uniform(-0.08, 0.08), 2.7, f + 0.95 + rng.uniform(0.3, 0.75)), 0.1, "amber" if i % 2 else "furnace", 0.0, sides=8)
    lamp_light((x + 0.5, 2.0, f + 1.3), 0xff7a20, 110, 0.3)
    person(3.7, 2.5, f, "point")
    person(6.1, 2.6, f, "cheer", face=-1)
    person(6.8, 3.0, f, "phone", face=-1)
    for i in range(9):
        box(x + rng.uniform(-1, 1.6), x + rng.uniform(1.7, 1.8), 2.0, 2.2, f + 0.01, f + 0.02, "paper", 0)
    tube((1.0, 3.2, f), (1.0, 3.2, f + 0.9), 0.2, "alloy", sides=16, bevel=0.03)
    tube((1.0, 3.2, f + 0.9), (1.0, 3.2, f + 1.35), 0.19, "tankwater", 0.17, sides=16)
    person(1.7, 2.6, f, "hold", face=-1)
    person(2.5, 2.9, f, "stand", face=-1)


def mandatory_fun(f):
    ceiling_light(2.6, 4.4, f + 2.5, color=0xffb8e0, watts=60)
    for x in (1.4, 5.8):
        lamp_light((x, 1.75, f + 2.0), 0x529dff, 39.6, 0.3)
    for x, mat, z in ((0.7, "red", 1.5), (1.0, "mustard", 1.75), (1.35, "teal", 1.45), (6.3, "wine", 1.6), (6.6, "tarp", 1.8), (6.85, "mustard", 1.45)):
        orb((x, 2.6, f + z), 0.19, mat, 1.2)
        tube((x, 2.6, f + z - 0.2), (x + (0.2 if x < 3 else -0.2), 2.6, f + 0.6), 0.008, "paper", sides=5)
    x = 0.4
    for i in (0, 1, 2, 10, 11, 12):
        slab_shape([(x + i * 0.5, f + 1.95 - 0.08 * math.sin(i)), (x + 0.2 + i * 0.5, f + 1.62), (x + 0.4 + i * 0.5, f + 1.95)], 2.0, 2.02,
                   ("red", "mustard", "teal", "tarp")[i % 4])
    neon("MANDATORY FUN", 4.05, 3.9, f + 0.98, 0.26, "amber", 0, "dark", 0.09)
    person(2.0, 2.5, f, "stand", tie=None)
    slab_shape([(1.85, f + 1.72), (2.2, f + 1.72), (2.03, f + 2.05)], 2.4, 2.5, "mustard")
    person(4.6, 2.6, f, "slump", face=-1, tie="mustard")
    box(3.0, 4.0, 2.6, 3.0, f, f + 0.7, "paper", 0.02)
    tube((3.5, 2.75, f + 0.7), (3.5, 2.75, f + 0.9), 0.3, "wine", sides=24)
    person(6.0, 2.8, f, "cheer")


def night_shift(f):
    ceiling_light(0.9, 1.8, f + 2.5, watts=26)
    for i in range(6):
        x = 2.9 + i * 0.68
        box(x, x + 0.6, 3.0, 3.8, f, f + 1.7, "dark", 0.03)
        lights = [(x + 0.08 + k * 0.12, x + 0.15 + k * 0.12, f + 0.2 + j * 0.18, f + 0.25 + j * 0.18) for j in range(8) for k in range(4) if rng.random() < 0.6]
        panes(lights[::2], 2.98, "mintglow")
        panes(lights[1::2], 2.98, "aqua")
    lamp_light((4.8, 2.2, f + 1.2), 0x30c0ff, 45, 0.4)
    desk(0.8, 2.6, f, "slump", "aqua")


def site():
    """Floor 13, open to the weather and to the city behind it."""
    f, top = SITE, SUITE_FLOORS[0] - 0.85
    box(-1, WIDTH_M + 1, FACE - 0.06, BACK, f - 0.2, f + 0.05, "raw", 0.03)
    for px in (22, 206, 396, 622):
        x = at(px)
        box(x - 0.2, x + 0.2, 2.3, 2.75, f, top + 0.3, "raw", 0.04)
        for k in range(3):
            box(x - 0.23, x + 0.23, 2.27, 2.78, f + 0.8 + k * 1.9, f + 0.9 + k * 1.9, "rust", 0.01)
    mid = height(1420, 2.5)
    for z, y in ((mid, 2.6), (top, 2.3)):
        box(-1, WIDTH_M + 1, y - 0.18, y + 0.18, z + 0.24, z + 0.3, "rust", 0.01)
        box(-1, WIDTH_M + 1, y - 0.03, y + 0.03, z, z + 0.24, "rust", 0)
        box(-1, WIDTH_M + 1, y - 0.18, y + 0.18, z - 0.04, z + 0.02, "rust", 0.01)
    # Someone's desk was delivered before the floor was.
    box(-1, at(198), 2.2, 3.8, mid - 0.05, mid + 0.3, "raw", 0.03)
    desk(at(56), 2.7, mid + 0.3, "sit")
    plant(at(150), 2.7, mid + 0.3, 1.0)
    tube((at(100), 3.2, mid + 1.04), (at(118), 3.1, mid + 1.7), 0.02, "dark", sides=6)
    tube((at(118), 3.1, mid + 1.7), (at(122), 3.0, mid + 1.55), 0.05, "cone", 0.13, sides=12)
    lamp_light((at(122), 2.8, mid + 1.45), 0x4294ff, 46.8)
    x0, x1 = at(212), at(388)
    folds = [(x0 + (x1 - x0) * i / 22, 2.5 + 0.09 * math.sin(i * 1.9), 0.12 * math.sin(i * 0.5)) for i in range(23)]
    low, high = mid + 0.95, top
    mesh("tarp", [(x, y, low + s) for x, y, s in folds] + [(x, y, high) for x, y, _ in folds],
         [(i, i + 1, 24 + i, 23 + i) for i in range(22)], "tarp")
    for px in (228, 262, 300, 340):
        for k in range(2):
            tube((at(px) + k * 0.2, 2.6, f), (at(px) + k * 0.2, 2.6, f + rng.uniform(1.0, 1.6)), 0.025, "rust", sides=6)
    box(at(30), at(182), 2.5, 2.8, f, f + 1.0, "brick", 0.02)
    box(at(30), at(118), 2.5, 2.8, f + 1.0, f + 1.45, "brick", 0.02)
    sign("FLOOR 13\nIS A RUMOUR", at(48), 2.4, f + 0.35, 0.27, "enamel", "ink", 0.1)
    x = at(470)
    for dx in (-0.35, 0.35):
        tube((x + dx, 2.0, f), (x, 2.0, f + 0.75), 0.05, "girder", sides=8)
    tube((x - 0.32, 2.0, f + 0.6), (x + 0.12, 2.0, f + 1.05), 0.3, "cone", 0.36, sides=20, bevel=0.03)
    tube((x + 0.12, 2.0, f + 1.05), (x + 0.36, 2.0, f + 1.3), 0.36, "cone", 0.2, sides=20, bevel=0.02)
    for px in (416, 436, 588):
        tube((at(px), 1.7, f + 0.05), (at(px), 1.7, f + 0.6), 0.15, "cone", 0.03, sides=14)
        tube((at(px), 1.7, f + 0.26), (at(px), 1.7, f + 0.38), 0.105, "paper", 0.078, sides=14)
    tube((at(545), 1.9, f + 0.5), (at(545), 2.4, f + 0.5), 0.5, "timber", sides=28, bevel=0.03)
    tube((at(545), 1.86, f + 0.5), (at(545), 1.95, f + 0.5), 0.3, "wood", sides=24)
    x, z = at(520), mid + 0.3
    box(x - 0.3, x + 0.2, 2.5, 2.9, z, z + 0.42, "timber", 0.02)
    head = person(x, 2.5, z, "sit", "overall", tie=None)
    orb((head[0], head[1] - 0.02, head[2] + 0.07), 0.18, "mustard", 0.7)
    box(head[0] + 0.02, head[0] + 0.2, 2.34, 2.6, head[2] - 0.17, head[2] + 0.07, "dark", 0.03)
    orb((x + 0.5, 2.3, z + 1.0), 0.07, "tube")
    for i in range(9):
        a = rng.uniform(-2.6, 0.2)
        tube((x + 0.5, 2.3, z + 1.0), (x + 0.5 + 0.4 * math.cos(a), 2.25, z + 1.0 + 0.5 * math.sin(a)), 0.012, "furnace", 0.004, sides=5)
    lamp_light((x + 0.55, 1.9, z + 1.1), 0x9fdcff, 120, 0.06)
    box(x + 0.62, x + 0.74, 2.3, 2.7, z, z + 1.5, "rust", 0.02)
    cable((at(212), 1.9, top - 0.05), (at(396), 1.9, top - 0.15), 0.5, bulbs=0x3a8fff)
    cable((at(396), 1.9, top - 0.15), (at(632), 1.9, top - 0.05), 0.45, bulbs=0x3a8fff)
    cable((at(0), 1.9, top - 0.05), (at(212), 1.9, top - 0.05), 0.4, bulbs=0x3a8fff)
    neon("CLOUD STORAGE:\nKEEP LOOKING UP", at(300), 2.34, height(1346, 2.34), 0.23, "paper", 0)
    lamp_light((at(300), 1.4, top - 0.3), 0x5aa2ff, 81, 0.3)


def arched(x0, x1, z0, z1, mat, trim, mullions=1):
    """A round-headed window drawn over a rectangular opening."""
    r = (x1 - x0) / 2
    rise = min(r, 0.75)
    cx, spring = (x0 + x1) / 2, z1 - rise
    ring = [(cx + r * math.cos(t), spring + rise * math.sin(t)) for t in [i / 16 * math.pi for i in range(17)]]
    slab_shape([(x1, z1), *ring[8::-1]], FACE, FACE + 0.3, mat)
    slab_shape([(x0, z1), *ring[:7:-1]], FACE, FACE + 0.3, mat)
    for a, b in zip(ring, ring[1:]):
        tube((a[0], FACE - 0.02, a[1]), (b[0], FACE - 0.02, b[1]), 0.06, trim, sides=8)
    for x in (x0, x1):
        box(x - 0.06, x + 0.06, FACE - 0.08, FACE + 0.1, z0, spring, trim, 0.02)
    for i in range(1, mullions + 1):
        x = x0 + (x1 - x0) * i / (mullions + 1)
        box(x - 0.03, x + 0.03, FACE, FACE + 0.08, z0, z1 - 0.04, trim, 0.01)
    box(x0, x1, FACE, FACE + 0.08, spring - 0.03, spring + 0.03, trim, 0.01)
    box(x0 - 0.12, x1 + 0.12, FACE - 0.16, FACE + 0.1, z0 - 0.14, z0, "stone", 0.03)


SUITE_BAYS_PX = ((304, 444), (476, 616))


def suites():
    lift = LIFTS[1]
    top = ROOF - 0.9
    bays = [(at(a), at(b)) for a, b in SUITE_BAYS_PX]
    slim = (at(22), at(76))
    left, right = at(95), at(285)
    # The last storey closes over the lift.
    closed = SUITE_FLOORS[3] + 2.6
    holes = [(*bay, f + 0.35, f + 3.0) for f in SUITE_FLOORS for bay in bays]
    slims = [(*slim, f + 0.5, f + 2.8) for f in SUITE_FLOORS[:4]]
    lone = (at(118), at(258), SUITE_FLOORS[4] + 0.35, SUITE_FLOORS[4] + 3.0)
    wall(right, WIDTH_M + 1, SUITE_FLOORS[0] - 0.85, top, holes, "marble")
    wall(-1, left, SUITE_FLOORS[0], closed, slims, "marble")
    wall(-1, right, closed, top, [lone], "marble")
    box(left, right, FACE, 3.0, closed, closed + 0.3, "marble", 0)
    for f in SUITE_FLOORS:
        for x0, x1 in ((-1, left), (right, WIDTH_M + 1)):
            box(x0, x1, FACE - 0.1, FACE + 0.02, f + 3.3, f + 3.38, "brass", 0.02)
            box(x0, x1, FACE - 0.06, FACE + 0.02, f + 3.62, f + 3.67, "brass", 0.01)
    for px in (292, 460, 630):
        box(at(px) - 0.13, at(px) + 0.13, FACE - 0.16, FACE, SUITE_FLOORS[0], top, "wine", 0.04)
    for bay in bays:
        for f in SUITE_FLOORS:
            arched(*bay, f + 0.35, f + 3.0, "marble", "brass")
    arched(*lone, "marble", "brass")
    for i, f in enumerate(SUITE_FLOORS):
        if i < 4:
            arched(*slim, f + 0.5, f + 2.8, "marble", "brass", 0)
            shell(-0.6, left - 0.05, f, f + 3.2, "panelling" if i % 2 else "wine", "panelling")
            lamp_light((at(50), 2.4, f + 2.2), 0x328bff, 61.2, 0.3)
    person(at(56), 2.2, SUITE_FLOORS[0] + 0.3, "hold")
    plant(at(48), 2.0, SUITE_FLOORS[1] + 0.35, 1.8)
    person(at(44), 2.2, SUITE_FLOORS[2] + 0.3, "phone")
    plant(at(48), 2.0, SUITE_FLOORS[3] + 0.35, 1.7)
    rooms = [boardroom, aquarium, golf, throne, hot_tub]
    for i, f in enumerate(SUITE_FLOORS):
        shell(right + 0.15, WIDTH_M + 0.6, f, f + 3.4, ("panelling", "wine", "mint", "wine", "panelling")[i], "panelling")
        rooms[i](f)
    bathrobe(SUITE_FLOORS[4])

    shaft(lift, SUITE_FLOORS[0], closed, False)
    box(at(97), at(283), 0.3, FACE + 0.1, closed - 0.02, closed + 0.32, "brass", 0.05)
    tube((at(190), 0.12, closed + 0.15), (at(190), 0.4, closed + 0.15), 0.36, "rust", sides=28, bevel=0.03)
    tube((at(190), 0.06, closed + 0.15), (at(190), 0.2, closed + 0.15), 0.12, "brass", sides=16, bevel=0.02)
    for x0 in (left, right - 0.12):
        box(x0, x0 + 0.12, FACE, 3.2, SUITE_FLOORS[0], closed, "marble", 0)
    # Open behind: the city shows through the bracing.
    x0, x1 = at(105), at(275)
    lattice(x0, x1, 3.1, SUITE_FLOORS[0], closed, "girder", 6, 0.07)
    for i in range(1, 6):
        z = SUITE_FLOORS[0] + (closed - SUITE_FLOORS[0]) * i / 6
        orb((x0 if i % 2 else x1, 2.95, z), 0.1, "amber", 1, 12)
        lamp_light((x0 + 0.1 if i % 2 else x1 - 0.1, 2.3, z), 0x2a86ff, 72)

    for x, z, face in ((at(460), SUITE_FLOORS[1] - 0.5, 1), (at(314), SUITE_FLOORS[3] - 1.2, 1), (at(460), SUITE_FLOORS[3] - 0.55, -1),
                       (at(625), SUITE_FLOORS[2] - 0.5, -1), (at(290), SUITE_FLOORS[4] - 0.25, -1), (at(460), top - 0.95, 1), (at(24), top - 1.2, 1)):
        gargoyle(x, z, face)
    neon("THE BUCK STOPS\nONE FLOOR DOWN", at(545), FACE - 0.06, SUITE_FLOORS[1] - 0.66, 0.2, "amber", 0, "dark", 0.07)
    neon("OPEN DOOR POLICY:\nUSE THE WINDOW", at(546), FACE - 0.06, SUITE_FLOORS[4] - 0.62, 0.2, "amber", 0, "dark", 0.07)
    pipe_run([(at(634), 1.1, SUITE_FLOORS[0]), (at(634), 1.1, top)], 0.07, "brass", 1.9)


def chandelier(x, y, z):
    tube((x, y, z), (x, y, z - 0.35), 0.02, "brass", sides=6)
    for i in range(6):
        a = i / 6 * math.tau
        p = (x + 0.32 * math.cos(a), y + 0.32 * math.sin(a), z - 0.45)
        tube((x, y, z - 0.5), p, 0.02, "brass", sides=6)
        orb((p[0], p[1], p[2] + 0.07), 0.06, "lamp", 1.4, 10)
    lamp_light((x, y - 0.2, z - 0.7), 0x328bff, 171, 0.3)


def boardroom(f):
    """The board: three filing cabinets with voting rights."""
    chandelier(at(374), 2.6, f + 3.0)
    chandelier(at(546), 2.6, f + 3.0)
    box(at(306), at(612), 2.2, 3.0, f + 0.7, f + 0.82, "panelling", 0.03)
    for px, eye in ((330, "alarm"), (374, "alarm"), (420, "mintglow"), (500, "alarm")):
        x = at(px)
        box(x - 0.25, x + 0.25, 3.1, 3.5, f, f + 1.75, "steel", 0.04)
        for k in range(3):
            box(x - 0.2, x + 0.2, 3.04, 3.12, f + 0.9 + k * 0.28, f + 1.13 + k * 0.28, "girder", 0.02)
        orb((x, 3.02, f + 1.6), 0.06, eye, 1, 10)
        box(x - 0.03, x + 0.03, 3.0, 3.06, f + 1.02, f + 1.4, "red", 0.01)
    person(at(580), 2.9, f, "slump", face=-1)


def aquarium(f):
    panes([(at(286), at(460), f, f + 3.2)], 3.0, "tankwater")
    lamp_light((at(374), 2.1, f + 1.8), 0x30b0e0, 60, 0.5)
    for px, z, s, face in ((335, 1.55, 1.5, 1), (410, 0.95, 0.7, -1), (372, 2.05, 0.6, -1), (420, 1.9, 0.5, -1)):
        x, zz = at(px), f + z
        orb((x, 2.85, zz), 0.2 * s, "suit", 0.5)
        slab_shape([(x - 0.12 * s * face, zz), (x - 0.42 * s * face, zz + 0.16 * s), (x - 0.42 * s * face, zz - 0.16 * s)][::face], 2.83, 2.87, "suit")
        slab_shape([(x - 0.1 * s, zz + 0.06 * s), (x + 0.1 * s, zz + 0.06 * s), (x - 0.08 * s * face, zz + 0.24 * s)], 2.83, 2.87, "suit")
    for i in range(12):
        orb((at(rng.uniform(310, 440)), 2.9, f + rng.uniform(0.4, 2.6)), 0.03, "tube", 1, 8)
    chandelier(at(546), 2.8, f + 3.0)
    person(at(520), 2.4, f + 0.3, "point", face=-1)
    person(at(580), 2.6, f + 0.3, "hold", face=-1)


def golf(f):
    chandelier(at(374), 2.8, f + 3.0)
    box(at(290), at(640), 2.0, 3.6, f, f + 0.36, "leaf", 0)
    person(at(350), 2.4, f + 0.36, "putt")
    tube((at(350) + 0.22, 2.2, f + 1.2), (at(350) + 0.5, 2.2, f + 0.42), 0.02, "alloy", sides=6)
    orb((at(396), 2.2, f + 0.42), 0.06, "paper", 1, 10)
    tube((at(560), 2.6, f + 0.36), (at(560), 2.6, f + 1.9), 0.02, "paper", sides=6)
    slab_shape([(at(560), f + 1.9), (at(560), f + 1.5), (at(560) + 0.45, f + 1.7)], 2.58, 2.62, "red")
    ceiling_light(at(500), at(590), f + 3.1, 2.8, 0x5aa2ff, 108)
    person(at(596), 2.8, f + 0.36, "stand", face=-1)


def throne(f):
    chandelier(at(546), 2.8, f + 3.0)
    x = at(374)
    box(x - 0.6, x + 0.6, 2.9, 3.4, f + 0.3, f + 2.2, "wine", 0.12)
    box(x - 0.7, x + 0.7, 2.4, 3.4, f + 0.3, f + 0.85, "wine", 0.1)
    # The chairman is a cat.
    orb((x, 2.7, f + 1.08), 0.24, "suit", 1.1)
    orb((x, 2.62, f + 1.42), 0.17, "suit")
    for dx in (-0.1, 0.1):
        tube((x + dx, 2.62, f + 1.52), (x + dx * 1.3, 2.62, f + 1.7), 0.06, "suit", 0.0, sides=8)
        orb((x + dx * 0.65, 2.47, f + 1.45), 0.03, "mintglow", 1, 8)
    lamp_light((x, 1.9, f + 2.3), 0x328bff, 108, 0.3)
    person(at(510), 2.6, f + 0.3, "hold", face=-1)
    person(at(580), 2.6, f + 0.3, "slump", face=-1)


def hot_tub(f):
    x = at(374)
    tube((x, 2.6, f + 0.3), (x, 2.6, f + 0.95), 1.0, "panelling", sides=32, bevel=0.03)
    tube((x, 2.6, f + 0.9), (x, 2.6, f + 0.97), 0.9, "tankwater", sides=32)
    for dx, face in ((-0.45, 1), (0.42, -1)):
        orb((x + dx, 2.6, f + 1.45), 0.15, "skin", 1.1)
        orb((x + dx, 2.62, f + 1.52), 0.14, "dark", 0.9)
        tube((x + dx, 2.6, f + 0.95), (x + dx, 2.6, f + 1.3), 0.22, "skin", 0.14, sides=14)
        box(x + dx - 0.02, x + dx + 0.03, 2.36, 2.4, f + 0.95, f + 1.25, "wine", 0.01)
    lamp_light((x, 2.0, f + 2.2), 0x4294ff, 126, 0.3)
    chandelier(at(546), 2.8, f + 3.0)
    person(at(546), 2.6, f + 0.3, "cheer")


def bathrobe(f):
    shell(at(112), at(264), f, f + 3.3, "panelling", "panelling")
    lamp_light((at(190), 2.3, f + 2.5), 0x3a8fff, 144, 0.3)
    person(at(172), 2.4, f - 0.05, "phone", "paper", tie=None)
    plant(at(228), 2.4, f + 0.35, 1.5)


def rooftop():
    z = ROOF
    box(-1, WIDTH_M + 1, FLOOR_NEAR, FLOOR_FAR, z - 0.25, z, "tread", 0.02)
    y = FLOOR_NEAR
    box(-1, WIDTH_M + 1, y - 0.1, y + 0.25, z - 0.24, z + 0.02, "hazard", 0.03)
    box(-1, WIDTH_M + 1, y + 0.1, FACE + 0.3, z - 0.95, z - 0.24, "spandrel", 0.03)
    for i in range(9):
        x = i * 1.62 + 0.15
        box(x, x + 0.3, y, y + 0.3, z - 0.9, z - 0.25, "brass", 0.03)
    box(at(292), at(428), y - 0.02, y + 0.3, z - 0.92, z - 0.25, "dark", 0.02)
    for i in range(8):
        px = at(300 + i * 17)
        tube((px, y - 0.05, z - 0.9), (px, y - 0.05, z - 0.25), 0.022, "alloy", sides=6)
    box(-1, WIDTH_M + 1, y + 0.02, y + 0.1, z - 1.02, z - 0.95, "pink", 0)
    for x in (1.5, 4.5, 9.8, 12.2):
        lamp_light((x, y - 0.4, z - 1.2), 0xff3a96, 16, 0.3)
    for x, r in ((2.4, 0.9), (9.6, 1.1)):
        mesh("puddle", [(x + r * math.cos(i / 24 * math.tau), 0.2 + 0.4 * r * math.sin(i / 24 * math.tau), z + 0.005) for i in range(24)],
             [tuple(range(24))], "puddle")

    gy = 3.0
    x0, x1, z1 = at(48), at(592), height(62, gy)
    box(x0, x1, gy, gy + 0.4, z, z1, "glass", 0)
    columns, rows = 6, 4
    for i in range(columns + 1):
        x = x0 + (x1 - x0) * i / columns
        thick = 0.14 if i in (0, columns) else 0.055
        box(x - thick, x + thick, gy - 0.14, gy + 0.3, z, z1 + 0.05, "girder", 0.02)
    for j in range(rows + 1):
        h = z + (z1 - z) * j / rows
        box(x0, x1, gy - 0.1, gy + 0.3, h - 0.05, h + 0.05, "girder", 0.02)
    box(x0 - 0.25, x1 + 0.25, gy - 0.3, gy + 0.5, z1, z1 + 0.22, "alloy", 0.03)
    box(x0 - 0.2, x1 + 0.2, gy - 0.35, gy + 0.2, z, z + 0.3, "concrete", 0.03)
    # Half of it is clean.
    for cx, cz, r in ((at(150), z + 1.0, 1.35), (at(240), z + 0.9, 1.2), (at(490), z + 1.3, 1.5)):
        outer = [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in [math.pi * (0.1 + 0.8 * i / 14) for i in range(15)]]
        inner = [(cx + r * 0.62 * math.cos(t), cz + r * 0.62 * math.sin(t)) for t in [math.pi * (0.1 + 0.8 * i / 14) for i in range(15)]]
        for i in range(14):
            slab_shape([inner[i], outer[i], outer[i + 1], inner[i + 1]], gy - 0.012, gy, "wiped")
    cx = WIDTH_M / 2
    sz = height(172, gy - 0.4)
    lattice(at(110), at(530), gy - 0.35, sz - 0.1, sz + 0.12, "girder", 18, 0.04)
    neon("M.U.M.", cx, gy - 0.5, sz + 0.18, 1.5, "pink", 420, None, 0.0)
    neon("KNOWS WHERE YOU LIVE", cx, gy - 0.06, height(204, gy), 0.32, "aqua", 90, None, 0.0)
    for i in range(7):
        x = at(120) + i * at(400) / 6
        tube((x, gy - 0.3, sz), (x, gy, sz + 0.9), 0.03, "girder", sides=6)

    # The boss has been busy: safety line, spun like a web.
    for px, side in ((48, 1), (592, -1)):
        hub = Vector((at(px), gy - 0.2, z1))
        spokes = [Vector((side * math.cos(t), 0, -math.sin(t))) for t in (0.0, 0.32, 0.66, 1.0, 1.3, math.pi / 2)]
        reach = (2.7, 2.9, 2.6, 2.9, 3.2, 3.4)
        for way, far_end in zip(spokes, reach):
            tube(hub, hub + way * far_end, 0.022, "alloy", sides=6)
        for ring in (0.28, 0.48, 0.68, 0.88):
            knots = [hub + way * far_end * ring for way, far_end in zip(spokes, reach)]
            for a, b in zip(knots, knots[1:]):
                mid = a.lerp(b, 0.5) + (hub - a.lerp(b, 0.5)) * 0.1
                tube(a, mid, 0.016, "alloy", sides=5)
                tube(mid, b, 0.016, "alloy", sides=5)
        parcel = hub + spokes[2] * 1.75
        box(parcel.x - 0.17, parcel.x + 0.17, gy - 0.42, gy - 0.16, parcel.z - 0.4, parcel.z - 0.06, "timber", 0.02, 0.2 * side)
        orb((at(px), gy - 0.2, z1 + 0.34), 0.17, "alarm", 1, 14)
        lamp_light((at(px), gy - 0.9, z1 + 0.1), 0xff3020, 150, 0.2)
    sign("WET ROOF", at(98), 1.5, z + 0.06, 0.24, "enamel", "ink", 0.08)
    for px in (190, 520):
        tube((at(px), 2.0, z), (at(px), 2.0, z + 0.5), 0.16, "alloy", sides=16)
        tube((at(px), 2.0, z + 0.5), (at(px), 2.0, z + 0.62), 0.26, "alloy", 0.1, sides=16)
    x = at(22)
    lattice(x - 0.28, x + 0.28, 2.4, z, z + 6.6, "girder", 11, 0.045)
    tube((x, 2.4, z + 6.6), (x, 2.4, z + 7.2), 0.03, "alloy", sides=8)
    orb((x, 2.35, z + 6.7), 0.11, "alarm", 1, 12)
    lamp_light((x + 0.3, 2.0, z + 6.6), 0xff3020, 40)
    for h, r in ((4.6, 0.42), (3.4, 0.34)):
        tube((x + 0.2, 2.2, z + h), (x + 0.32, 1.98, z + h + 0.04), 0.08, "alloy", r, sides=24, bevel=0.02)
    x = at(616)
    for dx in (-0.34, 0.34):
        tube((x + dx, 2.3, z), (x + dx, 2.3, z + 1.7), 0.05, "girder", sides=8)
    tube((x, 2.4, z + 1.7), (x, 2.4, z + 3.3), 0.5, "timber", sides=24, bevel=0.03)
    for h in (1.9, 2.5, 3.1):
        tube((x, 2.4, z + h), (x, 2.4, z + h + 0.07), 0.53, "dark", sides=24)
    tube((x, 2.4, z + 3.3), (x, 2.4, z + 3.85), 0.58, "rust", 0.02, sides=24)
    for px in (70, 570):
        spot((at(px), 0.9, z + 0.25), (at(px) + (1.6 if px < 300 else -1.6), gy, z + 4), 0x9ad8ff, 260, 55)
        tube((at(px), 1.0, z), (at(px), 0.9, z + 0.25), 0.14, "dark", 0.18, sides=16)
        orb((at(px), 0.86, z + 0.3), 0.12, "tube", 0.6, 12)


def rain_light(moon, ambient):
    night(moon, ambient)
    # Wet surfaces would mirror every bare lamp as a white blob.
    for light in bpy.data.lights:
        light.specular_factor = 1 if light.type == "SUN" else 0.15
    back = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (0.17, 0.19, 0.42, 1)


def tower():
    paints()
    street()
    lobby()
    offices()
    site()
    suites()
    rooftop()
    for spec in LEDGES:
        ledge(*spec)
    # Raised letters would double themselves in the moonlight.
    for obj in bpy.data.objects:
        if obj.type == "FONT":
            obj.visible_shadow = False
    rain_light(1.5, 0.4)
    return dict(width_px=WIDTH_PX, height_px=TALL_PX, ground_px=STREET_ROW, pitch=PITCH)


FAR_W_PX, FAR_H_PX = 1000, 420


def city():
    material("near_block", 0x3f4f74, "plates", 0.8, 0.2, 0.1)
    material("mid_block", 0x56658a, "plain", 0.9, 0.1, 0.1)
    material("far_block", 0x6f7f9c, "plain", 0.95, 0, 0)
    glow("lit", 0x3f92ff, 1.3)
    glow("lit_cool", 0x8fd0ff, 1.0)
    glow("lit_dim", 0x9a86a8, 0.6)
    glow("hot_pink", 0xe0408c, 1.0)
    glow("hot_aqua", 0x35b8d8, 1.0)
    glow("hot_violet", 0x8450d8, 1.1)
    glow("beacon", 0xff4030, 3)
    width = FAR_W_PX / PX_PER_M

    def block(x, w, h, y, mat, density, inks):
        box(x, x + w, y, y + 0.8, -2, h, mat, 0.02)
        style = rng.randrange(4)
        if style == 0:
            box(x + w * 0.2, x + w * 0.8, y + 0.1, y + 0.7, h, h + 0.3, mat, 0.02)
            tube((x + w / 2, y + 0.4, h), (x + w / 2, y + 0.4, h + rng.uniform(0.6, 1.0)), 0.025, mat, 0.008, sides=6)
        elif style == 1:
            slab_shape([(x, h), (x + w, h), (x + w, h + w * 0.55)], y, y + 0.8, mat)
        elif style == 2:
            tube((x + w * 0.3, y + 0.4, h), (x + w * 0.3, y + 0.4, h + 0.28), 0.14, mat, sides=12)
        else:
            for k in range(3):
                box(x + w * (0.1 + 0.12 * k), x + w * (0.9 - 0.12 * k), y + 0.05, y + 0.7, h + 0.13 * k, h + 0.13 * (k + 1), mat, 0.01)
        lit = {ink: [] for ink in inks}
        pitch_x, pitch_z = rng.choice(((0.11, 0.13), (0.16, 0.12), (0.09, 0.17)))
        for i in range(int((w - 0.08) / pitch_x)):
            for j in range(int((h + 0.2) / pitch_z)):
                if rng.random() < density:
                    wx, wz = x + 0.06 + i * pitch_x, j * pitch_z - 0.1
                    lit[rng.choice(inks)].append((wx, wx + pitch_x * 0.45, wz, wz + pitch_z * 0.42))
        for ink, rects in lit.items():
            panes(rects, y - 0.012, ink)

    for y, mat, low, high, density, inks in (
            (12, "far_block", 2.6, 5.0, 0.2, ("lit_dim", "lit_dim", "lit_cool")),
            (8, "mid_block", 1.8, 3.9, 0.26, ("lit", "lit_dim", "lit_cool")),
            (4, "near_block", 0.7, 2.7, 0.3, ("lit", "lit", "lit_cool"))):
        x = -0.6
        while x < width + 0.4:
            w = rng.uniform(0.7, 1.7)
            block(x, w, rng.uniform(low, high), y, mat, density, inks)
            x += w + rng.uniform(-0.05, 0.4)
    for x, h, y, mat in ((3.1, 6.6, 12, "far_block"), (9.4, 7.5, 12, "far_block"), (15.2, 5.9, 12, "far_block"), (18.8, 6.7, 12, "far_block"),
                         (6.2, 4.9, 8, "mid_block"), (12.6, 5.2, 8, "mid_block")):
        for k, r in enumerate((0.5, 0.36, 0.22)):
            box(x - r, x + r, y - 0.2, y + 0.5, -1 if k == 0 else h * (0.45 + 0.15 * k), h * (0.6 + 0.15 * k), mat, 0.02)
            panes([(x - r + 0.05 + i * 0.12, x - r + 0.1 + i * 0.12, h * (0.42 + 0.15 * k) + j * 0.14, h * (0.42 + 0.15 * k) + 0.06 + j * 0.14)
                   for i in range(int(r * 2 / 0.12)) for j in range(6) if rng.random() < 0.4], y - 0.21, "lit_dim")
        tube((x, y, h * 0.85), (x, y, h), 0.07, mat, 0.01, sides=8)
        orb((x, y - 0.1, h), 0.05, "beacon", 1, 10)

    for x, y, z, w, h, ink in ((1.4, 3.9, 0.4, 0.2, 1.3, "hot_pink"), (5.1, 3.9, 0.9, 0.16, 1.0, "hot_aqua"), (8.3, 7.9, 1.6, 0.2, 1.5, "hot_violet"),
                               (11.7, 3.9, 0.5, 0.2, 1.2, "hot_pink"), (16.4, 7.9, 1.5, 0.18, 1.4, "hot_aqua"), (19.3, 3.9, 0.6, 0.2, 1.2, "hot_violet")):
        box(x - 0.04, x + w + 0.04, y - 0.05, y + 0.1, z - 0.04, z + h + 0.04, "dark", 0.01)
        panes([(x + 0.03, x + w - 0.03, z + 0.06 + i * 0.2, z + 0.19 + i * 0.2) for i in range(int(h / 0.2))], y - 0.07, ink)
        lamp_light((x + w / 2, y - 0.6, z + h / 2), {"hot_pink": 0xff3a96, "hot_aqua": 0x2fd4ff, "hot_violet": 0x9a55ff}[ink], 22, 0.3)
    box(13.0, 14.9, 3.6, 3.75, 1.45, 2.35, "dark", 0.02)
    for x in (13.3, 14.6):
        box(x - 0.03, x + 0.03, 3.75, 4.2, 0, 1.5, "dark", 0)
    neon("CALL YOUR\nMUM", 13.95, 3.58, 1.52, 0.24, "hot_pink", 0, None, 0.02)
    for i in range(11):
        x = i * 2.0 + 0.6
        lamp_light((x, 6.2, 0.4), (0xff4aa0, 0x40c0ff, 0x9060ff)[i % 3], 45, 0.5)
        lamp_light((x + 1, 10.2, 1.2), (0x86a4e0, 0xb58ad8)[i % 2], 40, 0.5)

    lanes = [(1.0 + i * 1.7 + rng.uniform(-0.4, 0.4), rng.uniform(3.4, 6.8), rng.choice((1, -1))) for i in range(12)]
    for x, z, face in lanes:
        y = 3.0
        box(x - 0.09, x + 0.09, y - 0.05, y + 0.05, z - 0.03, z + 0.03, "near_block", 0.01)
        box(x - 0.06, x + 0.06, y - 0.05, y + 0.05, z - 0.14, z - 0.05, "timber", 0.01)
        for dx in (-0.17, 0.17):
            box(x + dx - 0.09, x + dx + 0.09, y - 0.02, y + 0.02, z + 0.04, z + 0.055, "far_block", 0)
        orb((x + 0.13 * face, y - 0.06, z), 0.035, "lit_cool", 1, 8)
        orb((x - 0.13 * face, y - 0.06, z), 0.035, "beacon", 1, 8)


def far():
    paints()
    city()
    rain_light(0.9, 0.6)
    return dict(width_px=FAR_W_PX, height_px=FAR_H_PX, ground_px=FAR_H_PX + 6, pitch=math.radians(6))


SPOTS = [
    dict(kind="start", x=60, y=STREET_ROW),
    dict(kind="enemy", x=330, y=STREET_ROW, note="doorman"),
    dict(kind="barrel", x=625, y=STREET_ROW, note="against the van's nose"),
    dict(kind="crate", x=90, y=2372),
    dict(kind="enemy", x=540, y=2510, note="on the van's roof"),
    dict(kind="enemy", x=610, y=2250),
    dict(kind="enemy", x=290, y=2110, note="fires into the first shaft"),
    dict(kind="crate", x=70, y=2040, note="off the main route"),
    dict(kind="gag", x=140, y=2040, note="window cleaner on a tea break, facing away from the fight"),
    dict(kind="barrel", x=620, y=1970),
    dict(kind="enemy", x=580, y=1970, note="fires into the first shaft"),
    dict(kind="enemy", x=280, y=1830, note="fires into the first shaft"),
    dict(kind="gag", x=70, y=1618, note="soldier holding an umbrella over his sandwich"),
    dict(kind="barrel", x=430, y=1474),
    dict(kind="enemy", x=560, y=1474),
    dict(kind="enemy", x=560, y=1330),
    dict(kind="crate", x=440, y=1330),
    dict(kind="barrel", x=370, y=1258),
    dict(kind="enemy", x=360, y=1078, note="fires into the second shaft"),
    dict(kind="crate", x=580, y=1005, note="off the main route"),
    dict(kind="enemy", x=50, y=987, note="fires into the second shaft"),
    dict(kind="enemy", x=360, y=897, note="fires into the second shaft"),
    dict(kind="enemy", x=560, y=648),
    dict(kind="gag", x=140, y=510, note="executive in a bathrobe signing for a parcel that isn't theirs"),
    dict(kind="boss", x=320, y=170, note="STREAK FREE holds the neon letters, then climbs down the glass"),
]
AREAS = [dict(x0=0, x1=WIDTH_PX, y0=y0, y1=y1, name=name) for y0, y1, name in (
    (2250, 2700, "Street and lobby"), (1550, 2250, "Open-plan offices"), (1258, 1550, "Floor 13, under construction"),
    (368, 1258, "Executive floors"), (0, 368, "Roof"))]

run({"tower": tower, "tower_far": far},
    dict(width=WIDTH_PX, height=TALL_PX, ground_px=STREET_ROW,
         floors=[[0, WIDTH_PX, STREET_ROW, STREET_ROW], [0, WIDTH_PX, ROOF_ROW, ROOF_ROW]],
         ledges=[list(spec[:3]) for spec in LEDGES], lifts=LIFTS, spots=SPOTS, areas=AREAS))
