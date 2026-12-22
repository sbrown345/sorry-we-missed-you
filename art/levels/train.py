"""Level 2, TRACK & TRACE: nine wagons and an engine crossing the mountains at dusk."""
import sys
from pathlib import Path

import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *  # noqa: E402,F403

LENGTH_M = 85
NEAR, BACK = FLOOR_NEAR, 2.0
RAIL_Z, SOLE_Z = -2.0, -0.8

VAN, TANKERS, OPEN, STACK, CATTLE, HOUSE, DINER, SORTING, ARENA = (
    (0, 8), (9.3, 17.8), (19.2, 27.8), (29.3, 38.6), (39.9, 45.9), (47.6, 55.4), (56.8, 64), (65.4, 72.4), (73.9, 85))
VERANDA_Z, VAN_Z = 0.1, 1.3
SMALL_TANK_Z, BIG_TANK_Z = 0.4, 1.35
BULKHEAD_Z, OPEN_Z = 0.55, -0.7
STACK_Z, BRAKE_STEP_Z = -0.2, 0.4
CATTLE_Z, HOUSE_Z = 1.15, -0.5
BALCONY_Z, DINER_Z = 0.4, 1.4
SORTING_Z, ARENA_Z = -0.75, -0.3
COUPLING_Z = -0.8

# (from, to, height), all in metres.
FLOORS = [
    (0, 2.3, VERANDA_Z), (2.3, 8, VAN_Z),
    (9.4, 13.5, SMALL_TANK_Z), (13.5, 17.7, BIG_TANK_Z),
    (19.2, 20.4, BULKHEAD_Z), (20.4, 26.7, OPEN_Z), (26.7, 27.8, BULKHEAD_Z), (27.8, 29.3, COUPLING_Z),
    (29.3, 37.6, STACK_Z), (37.6, 38.6, BRAKE_STEP_Z),
    (39.9, 45.9, CATTLE_Z),
    (47.6, 55.4, HOUSE_Z),
    (56.8, 58.1, BALCONY_Z), (58.1, 64, DINER_Z), (64, 65.4, COUPLING_Z),
    (65.4, 72.4, SORTING_Z),
    (73.9, 85, ARENA_Z),
]
# (from, to, height, front edge's distance behind the lane)
GANTRY = (21.6, 25.9, 1.6, 0.5)
LOST_HEAP = (22.9, 24.7, 0.45, 0.35)
RED_BOX = (29.9, 33.3, 1.0, 0.45)
OFFICE = (33.5, 37.3, 2.15, 0.45)
TOP_BOX = (34.9, 37.2, 3.4, 0.55)
PORCH = (50.6, 52.4, 1.25, 0.2)
SORTED_STACK = (70.3, 71.5, 0.35, 0.4)
SORTING_ROOF = (65.5, 72.3, 1.5, 0)
LEDGES = [GANTRY, LOST_HEAP, RED_BOX, OFFICE, TOP_BOX, PORCH, SORTING_ROOF, SORTED_STACK]

# (kind, x, height, note)
SPOTS = [
    ("start", 1.2, VERANDA_Z, "the brake van's veranda, between the tail lamps"),
    ("enemy", 6.6, VAN_Z, "first contractor, asleep on his rifle"),
    ("barrel", 12.6, SMALL_TANK_Z, "on the tanker marked LIQUID ASSETS"),
    ("enemy", 16.3, BIG_TANK_Z, "holds the high tanker"),
    ("crate", 21.4, OPEN_Z, ""),
    ("gag", 23.8, LOST_HEAP[2], "a contractor sitting on the parcels, opening somebody else's post"),
    ("enemy", 24.9, GANTRY[2], "rocket trooper on the gantry"),
    ("barrel", 22.4, OPEN_Z, "under the gantry"),
    ("crate", 30.2, STACK_Z, ""),
    ("enemy", 34.4, OFFICE[2], "on the office roof"),
    ("crate", 36.6, TOP_BOX[2], "reward for the upper route"),
    ("enemy", 36.2, STACK_Z, "outside the office"),
    ("barrel", 41.0, CATTLE_Z, "well away from the giraffe"),
    ("gag", 44.9, CATTLE_Z, "a contractor feeding the giraffe"),
    ("barrel", 48.2, HOUSE_Z, ""),
    ("gag", 53.6, HOUSE_Z, "the householder in a dressing gown, holding a mug"),
    ("enemy", 54.6, HOUSE_Z, "behind the garden gate"),
    ("enemy", 60.2, DINER_Z, ""),
    ("gag", 62.9, DINER_Z, "a waiter with a tray, crossing the roof as if this were normal"),
    ("enemy", 67.9, SORTING_Z, "robot dog between the chutes"),
    ("barrel", 69.6, SORTING_Z, ""),
    ("crate", 66.3, SORTING_ROOF[2], "reward for the roof route"),
    ("enemy", 71.4, SORTING_ROOF[2], "shoots at whoever leaves the sorting wagon"),
    ("crate", 74.7, ARENA_Z, "ammunition before the boss"),
    ("boss", 81.5, ARENA_Z, "NEXT DAY AIR flies in from the right, in front of the engine"),
]
AREAS = [
    (0, 9.3, "brake van"), (9.3, 19.2, "tankers"), (19.2, 29.3, "lost parcels"), (29.3, 39.9, "container stack"),
    (39.9, 47.6, "livestock"), (47.6, 56.8, "detached house"), (56.8, 65.4, "quiet coach"),
    (65.4, 73.9, "sorting wagon"), (73.9, 85, "boss: the engine"),
]


def each(x0, x1, step):
    n = max(1, round((x1 - x0) / step))
    return [x0 + (x1 - x0) * (i + 0.5) / n for i in range(n)]


def settle_snow(name, amount):
    """Snow lies on whatever faces up in this material, in patches."""
    mat = MATS[name]
    g = Graph(mat.node_tree)
    bsdf = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    base = bsdf.inputs["Base Color"]
    under = base.links[0].from_socket if base.links else tuple(base.default_value)
    geo = g.add("ShaderNodeNewGeometry")
    split = g.add("ShaderNodeSeparateXYZ")
    g.link(geo.outputs["True Normal"], split.inputs[0])
    patches = g.add("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 0.8
    patches.inputs["Detail"].default_value = 2
    g.link(geo.outputs["Position"], patches.inputs["Vector"])
    up = g.math("MULTIPLY", g.math("SUBTRACT", split.outputs[2], 0.5, clamp=True), 3.0, clamp=True)
    patch = g.math("MULTIPLY", g.math("SUBTRACT", patches.outputs[0], 0.72 - amount * 0.5, clamp=True), 2.6, clamp=True)
    g.link(g.mix(g.math("MULTIPLY", up, g.math("MULTIPLY", patch, 0.75)), under, srgb(0xb9c6dc)), base)


def streaks(name, color, second):
    """Only varies across the track, so it looks the same however fast it goes by."""
    mat = material(name, color, wear=0, grime=0)
    g = Graph(mat.node_tree)
    bsdf = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    noise = next(n for n in g.tree.nodes if n.type == "TEX_NOISE")
    stretch = g.add("ShaderNodeVectorMath", operation="MULTIPLY")
    stretch.inputs[1].default_value = (0.05, 5, 5)
    g.link(g.add("ShaderNodeNewGeometry").outputs["Position"], stretch.inputs[0])
    for n in g.tree.nodes:
        if n.type == "TEX_NOISE":
            g.link(stretch.outputs[0], n.inputs["Vector"])
    fac = g.math("MULTIPLY", g.math("SUBTRACT", noise.outputs[0], 0.42, clamp=True), 5.0, clamp=True)
    g.link(g.mix(fac, srgb(color), srgb(second)), bsdf.inputs["Base Color"])


def train_palette():
    material("snow", 0xc3cfe2, "plain", 0.9, 0, 0, scale=2)
    material("ice", 0x9fc4dc, "plain", 0.25, 0, 0)
    material("maroon", 0x8a3438, "planks", 0.6, 0.6, 0.4)
    material("roofing", 0x4c5560, "plain", 0.7, 0.7, 0.4)
    material("tankgreen", 0x5f7a4c, "plain", 0.4, 0.7, 0.4)
    material("tanksteel", 0x9aa3ab, "plain", 0.32, 0.6, 0.45)
    material("grating", 0x6b7078, "plates", 0.5, 0.8, 0.4)
    material("ochre", 0xa8682f, "corrugated", 0.7, 0.6, 0.6)
    material("kraft", 0xb88a55, "plain", 0.85, 0.4, 0.15)
    material("kraft2", 0x94693f, "plain", 0.85, 0.4, 0.2)
    material("tape", 0xd9c08a, "plain", 0.5, 0, 0)
    material("cream", 0xe6dabc, "plain", 0.8, 0.2, 0.15)
    material("ink", 0x1d1e24, "plain", 0.8, 0, 0)
    material("navy", 0x33527e, "plain", 0.4, 0.5, 0.25)
    material("gold", 0xc79a45, "plain", 0.35, 0.6, 0.2)
    material("render", 0xcbb794, "plain", 0.9, 0.4, 0.3)
    material("tile", 0x7a4038, "blocks", 0.8, 0.4, 0.4)
    material("door", 0x2f7d73, "plain", 0.5, 0.6, 0.15)
    material("hedge", 0x3f6a3c, "plain", 0.95, 0.4, 0.3, scale=5)
    material("orange", 0xc8622c, "corrugated", 0.55, 0.5, 0.35)
    material("floor", 0x6d6a66, "plates", 0.6, 0.6, 0.4)
    material("wall", 0x4d5a62, "plates", 0.7, 0.4, 0.35)
    material("belt", 0x2a2c30, "plain", 0.8, 0.5, 0.2)
    material("engine", 0x3c434e, "plates", 0.4, 0.8, 0.35)
    material("boiler", 0x48525f, "plain", 0.35, 0.8, 0.35)
    material("trim", 0xa8332c, "plain", 0.45, 0.6, 0.25)
    material("tyre", 0x9aa2aa, "plain", 0.3, 0.4, 0.2)
    material("hide", 0xd8cdb8, "plain", 0.9, 0, 0.1)
    material("hide2", 0x54382c, "plain", 0.9, 0, 0.1)
    material("nose", 0xc98a80, "plain", 0.7, 0, 0)
    material("giraffe", 0xd09a4c, "plain", 0.9, 0, 0.1)
    material("scarf", 0xc23a34, "plain", 0.95, 0, 0)
    material("curtain", 0x9c3030, "corrugated", 0.9, 0, 0, scale=3)
    streaks("bed", 0x5a6478, 0xa9b6cc)
    glow("tail", 0xff2a1c, 9)
    glow("amber", 0xffa030, 7)
    glow("flood", 0x76b1ff, 9)
    glow("cosy", 0xffa84c, 1.5)
    glow("screen", 0x4fd8e8, 1.6)
    glow("pink", 0xff6f9c, 4)
    glow("scan", 0xff4058, 6)
    for name, amount in (("roofing", 0.62), ("grating", 0.45), ("wood", 0.45), ("steel", 0.5), ("girder", 0.4),
                         ("red", 0.6), ("teal", 0.6), ("mustard", 0.6), ("slab", 0.6), ("tankgreen", 0.5),
                         ("tanksteel", 0.45), ("dark", 0.45), ("engine", 0.6), ("boiler", 0.5), ("ochre", 0.6),
                         ("kraft", 0.3), ("kraft2", 0.3), ("hedge", 0.75), ("orange", 0.6), ("timber", 0.4)):
        settle_snow(name, amount)


def extrude(x0, x1, profile, mat, crease=35):
    """profile is a closed outline of (y, z) points, anticlockwise when seen from the left."""
    n = len(profile)
    verts = [(x, y, z) for x in (x0, x1) for y, z in profile]
    polys = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    polys += [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    obj = mesh("extrude", verts, polys, mat, smooth=True)
    split = obj.modifiers.new("crease", "EDGE_SPLIT")
    split.split_angle = math.radians(crease)
    return obj


def blob(center, radii, mat, turn=0.0):
    """An ellipsoid. They share one mesh a material: bpy.ops takes minutes over a train's worth of balls."""
    name = f"blob {mat}"
    data = bpy.data.meshes.get(name)
    if data is None:
        shape = bmesh.new()
        bmesh.ops.create_uvsphere(shape, u_segments=24, v_segments=14, radius=1)
        for face in shape.faces:
            face.smooth = True
        data = bpy.data.meshes.new(name)
        shape.to_mesh(data)
        shape.free()
        data.materials.append(MATS[mat])
    obj = bpy.data.objects.new("blob", data)
    obj.location = center
    obj.scale = radii
    obj.rotation_euler = (0, turn, 0)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def ball(center, radius, mat, squash=1.0):
    return blob(center, (radius, radius, radius * squash), mat)


def bumps(step):
    table = [rng.random() for _ in range(64)]

    def at(x):
        i = math.floor(x / step)
        t = x / step - i
        t = t * t * (3 - 2 * t)
        return table[i % 64] * (1 - t) + table[(i + 1) % 64] * t
    return at


def snow(x0, x1, y0, y1, z, depth=0.13, droop=0.12, icicles=True):
    """A bank of snow that lips over its near edge."""
    big, small = bumps(0.7), bumps(0.19)
    n = max(4, int((x1 - x0) / 0.09))
    ring = [(0.02, 0, 1), (-0.07, 0.15, 0.35), (-0.05, 0.75, 0), (0.12, 1.0, 0), (0.5, 0.8, 0), (1, -0.05, 0)]
    verts = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        end = min(1, 4 * i / n * (x1 - x0), 4 * (1 - i / n) * (x1 - x0)) ** 0.5
        size = end * (0.35 + 0.65 * big(x) + 0.25 * small(x))
        for v, up, hang in ring:
            y = y0 + v * (y1 - y0) if v > 0.1 else y0 + v
            verts.append((x, y, z + depth * up * size - droop * hang * size))
    k = len(ring)
    polys = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n) for j in range(k - 1)]
    mesh("snow", verts, polys, "snow", smooth=True)
    if icicles:
        x = x0 + rng.uniform(0.1, 0.5)
        while x < x1 - 0.1:
            for _ in range(rng.randint(1, 4)):
                if x < x1 - 0.1:
                    tube((x, y0 - 0.03, z), (x, y0 - 0.03, z - rng.uniform(0.14, 0.42)), 0.035, "ice", 0.004, sides=6)
                x += rng.uniform(0.07, 0.13)
            x += rng.uniform(0.4, 1.5)


def drift(x, y, z, w, h):
    blob((x, y, z), (w, 0.35, h), "snow")


def snow_slope(x0, x1, low, high, depth=0.12):
    """What is left on a pitched roof, with a ragged lower edge."""
    ragged, lump = bumps(0.55), bumps(0.25)
    n, k = int((x1 - x0) / 0.08), 6
    verts = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        start = 0.62 * ragged(x)
        for j in range(k):
            t = start + (1 - start) * j / (k - 1)
            lift = 0.0 if j == 0 else depth * (0.6 + 0.4 * lump(x + j))
            verts.append((x, low[0] + (high[0] - low[0]) * t - lift * 0.7, low[1] + (high[1] - low[1]) * t + lift * 0.7))
    polys = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n) for j in range(k - 1)]
    mesh("snow slope", verts, polys, "snow", smooth=True)


def bulkhead_lamp(x, y, z, glass="amber", color=0xffa040, watts=14):
    tube((x, y + 0.04, z), (x, y - 0.03, z), 0.1, "dark", sides=14)
    ball((x, y - 0.06, z), 0.07, glass)
    lamp_light((x, y - 0.4, z), color, watts, 0.05)


def roof_lamp(x, y, z, height=1.9, watts=150, color=0x4294ff):
    """Lower than the pier's posts, and hooked away from the lane."""
    box(x - 0.13, x + 0.13, y - 0.13, y + 0.13, z, z + 0.12, "dark", 0.02)
    tube((x, y, z), (x, y, z + height), 0.05, "dark")
    tube((x, y, z + height), (x + 0.4, y - 0.2, z + height + 0.08), 0.035, "dark")
    tube((x + 0.4, y - 0.2, z + height + 0.09), (x + 0.4, y - 0.2, z + height - 0.05), 0.07, "dark", 0.22)
    ball((x + 0.4, y - 0.2, z + height - 0.08), 0.11, "lamp", 0.7)
    blob((x + 0.4, y - 0.2, z + height + 0.05), (0.2, 0.2, 0.07), "snow")
    lamp_light((x + 0.4, y - 0.3, z + height - 0.32), color, watts)


def flood(x, y, z, target, watts=1100, angle=60, color=0x8cbcff):
    tube((x, y + 0.2, z + 0.05), (x, y - 0.08, z - 0.03), 0.16, "dark", 0.2)
    ball((x, y - 0.1, z - 0.04), 0.15, "flood")
    spot((x, y - 0.3, z - 0.1), target, color, watts, angle)


def paint(text, x, y, z, size=0.3, ink="cream", board=None, pad=0.1):
    """Lettering flush with a surface at y."""
    return sign(text, x, y + (0.045 if board is None else 0), z, size, board, ink, pad)


def paint_upside_down(text, x, y, z, size, ink="cream"):
    w, h = paint(text, x, y, z, size, ink)
    obj = bpy.context.scene.collection.objects[-1]
    where = obj.location.copy()
    obj.rotation_euler = (math.pi / 2, math.pi, 0)
    obj.location = (2 * x + w - where.x, where.y, 2 * z + h - where.z)


def parcel(x, y, z, w, h, d=None, mat=None):
    d = d or w * 0.8
    box(x, x + w, y, y + d, z, z + h, mat or rng.choice(("kraft", "kraft", "kraft2")), 0.02)
    t = x + w * rng.uniform(0.3, 0.6)
    box(t, t + 0.07, y - 0.008, y + d + 0.005, z, z + h + 0.008, "tape", 0)
    if w > 0.4:
        box(x + w * 0.08, x + w * 0.08 + 0.16, y - 0.012, y, z + h * 0.55, z + h * 0.55 + 0.11, "cream", 0)


def parcel_heap(x0, x1, y0, y1, z, height):
    """Piled in rows, highest at the back."""
    for row, y in enumerate((y1 - 0.5, (y0 + y1) / 2, y0)):
        x = x0
        top = height * (1, 0.68, 0.36)[row]
        while x < x1:
            zz, w = z, rng.uniform(0.4, 0.8)
            while zz < z + top * rng.uniform(0.7, 1.0):
                h = rng.uniform(0.24, 0.5)
                parcel(x + rng.uniform(-0.05, 0.05), y, zz, w, h, 0.45)
                zz += h
            x += w + 0.02


def wheel(x, y=-0.88, radius=0.42, z=None):
    """Rings and no spokes: a wheel at speed."""
    z = RAIL_Z + radius if z is None else z
    for r, depth, mat in ((1.12, 0.0, "tyre"), (1.0, 0.05, "tyre"), (0.8, 0.075, "dark"), (0.62, 0.06, "girder"),
                          (0.42, 0.1, "dark"), (0.24, 0.16, "tyre")):
        tube((x, y + 0.12, z), (x, y - depth, z), radius * r * (0.96 if depth else 1), mat, sides=36, bevel=0.012)


def bogie(x):
    for dx in (-0.62, 0.62):
        wheel(x + dx)
        wheel(x + dx, 1.2)
        box(x + dx - 0.13, x + dx + 0.13, -1.12, -0.95, -1.74, -1.42, "girder", 0.03)
        tube((x + dx, -1.08, -1.58), (x + dx, -1.16, -1.58), 0.09, "gold", sides=14)
    box(x - 0.95, x + 0.95, -1.1, -0.98, -1.44, -1.3, "dark", 0.03)
    box(x - 0.3, x + 0.3, -1.12, -0.94, -1.66, -1.3, "dark", 0.03)
    for dx in (-0.18, 0, 0.18):
        for i in range(4):
            tube((x + dx, -1.13, -1.64 + i * 0.08), (x + dx, -1.13, -1.6 + i * 0.08), 0.075, "rust", sides=12)
    snow(x - 0.92, x + 0.92, -1.1, -0.95, -1.3, 0.05, 0.03, icicles=False)


def buffers(x, way):
    for y in (-0.72, 1.4):
        tube((x, y, -0.98), (x + way * 0.34, y, -0.98), 0.09, "steel", sides=14)
        tube((x + way * 0.34, y, -0.98), (x + way * 0.42, y, -0.98), 0.2, "steel", 0.17, sides=22)
        tube((x, y, -0.98), (x + way * 0.12, y, -0.98), 0.15, "dark", sides=16)


def chassis(x0, x1, gear=("tank", "locker", "rod")):
    """Everything between the wagon body and the rails."""
    box(x0, x1, NEAR + 0.04, BACK, SOLE_Z - 0.3, SOLE_Z, "girder", 0.03)
    box(x0, x1, NEAR - 0.02, NEAR + 0.1, SOLE_Z - 0.06, SOLE_Z + 0.02, "dark", 0.015)
    box(x0, x1, NEAR - 0.02, NEAR + 0.1, SOLE_Z - 0.34, SOLE_Z - 0.27, "dark", 0.015)
    for x in each(x0, x1, 0.75):
        box(x - 0.03, x + 0.03, NEAR - 0.01, NEAR + 0.1, SOLE_Z - 0.3, SOLE_Z, "dark", 0.01)
    a, b = x0 + 1.35, x1 - 1.35
    bogie(a)
    bogie(b)
    if x0 > 0.5:
        buffers(x0, -1)
    if x1 < LENGTH_M:
        buffers(x1, 1)
    slots = each(a + 1.15, b - 1.15, max(1.0, (b - a - 2.3) / len(gear)))
    for x, kind in zip(slots, gear):
        if kind == "tank":
            tube((x - 0.6, -0.8, -1.42), (x + 0.6, -0.8, -1.42), 0.24, "copper", sides=20, bevel=0.05)
            for dx in (-0.4, 0.4):
                tube((x + dx - 0.04, -0.8, -1.42), (x + dx + 0.04, -0.8, -1.42), 0.26, "dark", sides=20)
        elif kind == "locker":
            box(x - 0.55, x + 0.55, -1.0, -0.4, -1.72, -1.12, "steel", 0.04)
            for dx in (-0.27, 0.27):
                box(x + dx - 0.22, x + dx + 0.22, -1.04, -0.98, -1.64, -1.2, "dark", 0.02)
            bulkhead_lamp(x, -1.03, -1.24, "cyan", 0x40d0ff, 7)
        elif kind == "rod":
            tube((x - 0.8, -0.9, -1.1), (x - 0.35, -0.9, -1.6), 0.04, "steel", sides=8)
            tube((x + 0.8, -0.9, -1.1), (x + 0.35, -0.9, -1.6), 0.04, "steel", sides=8)
            tube((x - 0.35, -0.9, -1.6), (x + 0.35, -0.9, -1.6), 0.04, "steel", sides=8)
            tube((x, -0.9, -1.6), (x, -0.9, -1.1), 0.05, "hazard", sides=8)
    for x in (x0 + 0.25, x1 - 0.25):
        bulkhead_lamp(x, NEAR - 0.02, SOLE_Z - 0.15, "amber", 0xffa040, 10)


def coupling(x0, x1, platform=False):
    tube((x0 - 0.1, 0.3, -1.05), (x1 + 0.1, 0.3, -1.05), 0.07, "steel", sides=10)
    for x in each(x0 + 0.3, x1 - 0.3, 0.16):
        tube((x - 0.06, 0.3, -1.05), (x + 0.06, 0.3, -1.05), 0.12, "dark", sides=12, bevel=0.02)
    for y in (0.0, 0.62):
        n = 10
        pts = [(x0 - 0.05 + (x1 - x0 + 0.1) * i / n, y, -0.95 - 0.45 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for a, b in zip(pts, pts[1:]):
            tube(a, b, 0.045, "dark", sides=8)
    if platform:
        mid = (x0 + x1) / 2
        for a, b in ((x0 - 0.02, mid - 0.02), (mid + 0.02, x1 + 0.02)):
            box(a, b, -0.85, 1.3, COUPLING_Z - 0.1, COUPLING_Z, "hazard", 0.02)
            box(a + 0.08, b - 0.06, -0.75, 1.2, COUPLING_Z - 0.02, COUPLING_Z + 0.01, "grating", 0.01)
        lamp_light((mid, -0.2, COUPLING_Z + 0.9), 0x3a8fff, 39.6, 0.2)


def roof_vent(x, y, z):
    tube((x, y, z), (x, y, z + 0.28), 0.12, "roofing", sides=16)
    tube((x, y, z + 0.24), (x, y, z + 0.36), 0.24, "roofing", 0.1, sides=18)
    blob((x, y, z + 0.36), (0.17, 0.17, 0.07), "snow")


def arched_roof(x0, x1, top, mat="roofing", drop=0.34, eave=0.1):
    """Level from the lane backwards, with a round shoulder towards the player."""
    near, back = NEAR - eave, BACK + eave
    shoulder = [(near + 0.55 * (1 - math.cos(t)), top - drop * (1 - math.sin(t)))
                for t in (math.pi / 2 * i / 7 for i in range(8))]
    far = [(back - y + near, z) for y, z in reversed(shoulder)]
    extrude(x0, x1, [(near, top - drop - 0.08)] + shoulder + far + [(back, top - drop - 0.08)], mat)
    for x in each(x0, x1, 1.15):
        rib = [(y, z + 0.025) for y, z in shoulder + far]
        extrude(x - 0.03, x + 0.03, [(near - 0.02, top - drop - 0.08)] + rib + [(back, top - drop - 0.08)], mat)


def brake_van():
    x0, x1 = VAN
    chassis(x0, x1, ("locker", "tank"))
    box(x0, 2.4, NEAR, BACK, SOLE_Z, VERANDA_Z - 0.08, "maroon", 0.03)
    box(x0 - 0.1, 2.35, NEAR - 0.06, BACK, VERANDA_Z - 0.1, VERANDA_Z, "wood", 0.02)
    snow(x0 - 0.2, 2.2, NEAR - 0.06, NEAR + 0.2, VERANDA_Z)
    paint("PLEASE DO\nNOT FOLLOW", 0.1, NEAR, -0.82, 0.22, "cream", pad=0.08)
    railing(0.05, 2.25, 1.7, VERANDA_Z, 0.9)
    for x in (0.3, 2.0):
        tube((x, 1.55, VERANDA_Z + 0.85), (x, 1.55, VERANDA_Z + 1.25), 0.03, "dark", sides=8)
        box(x - 0.14, x + 0.14, 1.4, 1.65, VERANDA_Z + 0.95, VERANDA_Z + 1.3, "dark", 0.03)
        ball((x, 1.38, VERANDA_Z + 1.12), 0.12, "tail")
        lamp_light((x, 0.9, VERANDA_Z + 1.1), 0xff3020, 45)
    box(2.3, x1, NEAR, BACK, SOLE_Z, VAN_Z - 0.3, "maroon", 0.03)
    box(2.25, 2.4, 0.1, 0.95, VERANDA_Z, VERANDA_Z + 1.05, "timber", 0.02)
    for z in (-0.45, 0.72):
        box(2.3, x1, NEAR - 0.04, NEAR + 0.05, z, z + 0.08, "timber", 0.015)
    for x in (2.36, 4.2, 6.1, 7.93):
        box(x - 0.07, x + 0.07, NEAR - 0.05, NEAR + 0.1, SOLE_Z, VAN_Z - 0.3, "timber", 0.02)
    for x in (2.75, 4.65, 6.5):
        window(x, -0.18, 1.0, 0.72, NEAR)
        for side in (x, x + 0.8):
            box(side, side + 0.2, NEAR - 0.155, NEAR - 0.13, -0.18, 0.54, "curtain", 0)
    blob((5.2, NEAR - 0.15, 0.06), (0.17, 0.02, 0.17), "ink")
    box(4.93, 5.47, NEAR - 0.17, NEAR - 0.13, -0.18, -0.06, "ink", 0.02)
    box(4.98, 5.34, NEAR - 0.17, NEAR - 0.13, 0.15, 0.19, "ink", 0)
    box(5.06, 5.35, NEAR - 0.17, NEAR - 0.13, 0.17, 0.29, "ink", 0.02)
    paint("GUARD: OUT", 4.24, NEAR, -0.8, 0.2, pad=0.08)
    arched_roof(2.25, x1 + 0.08, VAN_Z)
    snow(2.3, x1, NEAR - 0.1, NEAR + 0.12, VAN_Z - 0.24, 0.12, 0.1)
    snow(2.4, x1, 1.2, BACK, VAN_Z, 0.2, 0, icicles=False)
    roof_walk(2.3, x1, VAN_Z)
    box(3.5, 5.7, 1.0, 1.95, VAN_Z, VAN_Z + 1.0, "maroon", 0.03)
    for x in (3.68, 4.68):
        window(x, VAN_Z + 0.35, 0.8, 0.45, 1.0)
    box(3.35, 5.85, 0.85, 2.05, VAN_Z + 1.0, VAN_Z + 1.1, "roofing", 0.03)
    snow(3.35, 5.85, 0.85, 2.0, VAN_Z + 1.1, 0.2, 0.1)
    tube((6.35, 1.4, VAN_Z), (6.35, 1.4, VAN_Z + 1.5), 0.13, "rust", sides=16)
    tube((6.35, 1.4, VAN_Z + 1.45), (6.35, 1.4, VAN_Z + 1.62), 0.2, "dark", 0.16, sides=16)
    tube((6.35, 1.4, VAN_Z + 1.6), (6.35, 1.4, VAN_Z + 1.63), 0.11, "furnace", sides=16)
    lamp_light((6.35, 1.1, VAN_Z + 1.9), 0xff7a30, 22)
    roof_lamp(7.3, 1.35, VAN_Z)
    sign("REAR OF TRAIN.\nIT GETS WORSE.", 3.62, 0.93, VAN_Z + 1.32, 0.2, "dark", "lamp", 0.1)


def tank_wagon(x0, x1, radius, centre_z, walk_z, mat, name, ink):
    y, end = 0.42, radius * 0.42
    a, b = x0 + end + 0.03, x1 - end - 0.03
    tube((a, y, centre_z), (b, y, centre_z), radius, mat, sides=64)
    for x in (a, b):
        blob((x, y, centre_z), (end, radius, radius), mat)
    for x in (a, (2 * a + b) / 3, (a + 2 * b) / 3, b):
        tube((x - 0.045, y, centre_z), (x + 0.045, y, centre_z), radius + 0.035, "girder", sides=64)
    for x in (a + 0.12, b - 0.12):
        box(x - 0.16, x + 0.16, -0.55, 1.5, SOLE_Z - 0.05, centre_z - radius * 0.6, "dark", 0.03)
    near = -0.14
    box(x0, x1, near, 1.0, walk_z - 0.07, walk_z, "grating", 0.02)
    box(x0, x1, near - 0.05, near + 0.04, walk_z - 0.11, walk_z + 0.03, "hazard", 0.015)
    for x in (x0 + 0.05, x1 - 0.05):
        tube((x, near, walk_z - 0.05), (x + math.copysign(end, a - x), y - radius * 0.7, centre_z + radius * 0.6), 0.035, "dark", sides=8)
    railing(x0 + 0.1, x1 - 0.1, 1.0, walk_z, 0.75)
    snow(x0 + 0.1, x1 - 0.1, near - 0.04, near + 0.16, walk_z, 0.08, 0.05)
    w, h = sign(name, 0, 90, 0, 0.27, "cream", ink, 0.1)
    for part in list(bpy.context.scene.collection.objects)[-2:]:
        part.location += Vector(((a + b - w) / 2, y - radius - 0.04 - 90, centre_z - h / 2 + 0.08))


def tankers():
    x0, x1 = TANKERS
    chassis(x0, x1, ("rod", "locker", "rod"))
    box(x0, x1, NEAR + 0.05, BACK, SOLE_Z, SOLE_Z + 0.06, "grating", 0.02)
    tank_wagon(9.4, 13.4, 0.94, -0.6, SMALL_TANK_Z, "tankgreen", "LIQUID ASSETS", "ink")
    tank_wagon(13.55, 17.7, 1.36, -0.08, BIG_TANK_Z, "tanksteel", "DECAF. REMAIN\nCALM.", "trim")
    for x in (11.0, 15.1):
        z = SMALL_TANK_Z if x < 13 else BIG_TANK_Z
        tube((x, 0.85, z), (x, 0.85, z + 0.3), 0.34, "steel", sides=24, bevel=0.03)
        tube((x, 0.85, z + 0.3), (x, 0.85, z + 0.37), 0.4, "trim", sides=24, bevel=0.03)
        blob((x, 0.85, z + 0.37), (0.3, 0.3, 0.09), "snow")
        for i in range(6):
            t = i / 6 * math.tau
            ball((x + 0.36 * math.cos(t), 0.85 + 0.36 * math.sin(t), z + 0.38), 0.045, "gold")
    pipe_run([(12.3, 0.95, SMALL_TANK_Z), (12.3, 0.95, SMALL_TANK_Z + 0.65), (13.7, 0.95, SMALL_TANK_Z + 0.65),
              (13.7, 0.95, BIG_TANK_Z + 0.35), (14.6, 0.95, BIG_TANK_Z + 0.35), (14.6, 0.95, BIG_TANK_Z)], 0.09, "copper", 0.8)
    for x in (13.36, 13.62):
        tube((x, -0.22, SMALL_TANK_Z - 0.1), (x, -0.22, BIG_TANK_Z), 0.03, "hazard", sides=8)
    for z in each(SMALL_TANK_Z, BIG_TANK_Z, 0.2):
        tube((13.36, -0.22, z), (13.62, -0.22, z), 0.025, "hazard", sides=8)
    roof_lamp(9.9, 1.25, SMALL_TANK_Z, 1.7, 130, 0xc8f0d0)
    roof_lamp(16.4, 1.25, BIG_TANK_Z, 1.7, 150)
    for x in (9.5, 13.3, 13.75, 17.5):
        z = SMALL_TANK_Z if x < 13.5 else BIG_TANK_Z
        bulkhead_lamp(x, -0.2, z - 0.2, "cyan", 0x60f0e0, 16)


def open_wagon():
    x0, x1 = OPEN
    chassis(x0, x1, ("tank", "rod", "locker"))
    box(x0, x1, NEAR, BACK, SOLE_Z, OPEN_Z, "wood", 0.02)
    for a, b in ((x0, 20.4), (26.7, x1)):
        box(a, b, NEAR, BACK, SOLE_Z, BULKHEAD_Z - 0.06, "ochre", 0.03)
        box(a - 0.04, b + 0.04, NEAR - 0.05, BACK, BULKHEAD_Z - 0.1, BULKHEAD_Z, "roofing", 0.02)
        for x in (a + 0.07, b - 0.07):
            box(x - 0.07, x + 0.07, NEAR - 0.05, NEAR + 0.1, SOLE_Z, BULKHEAD_Z, "girder", 0.02)
        snow(a, b, NEAR - 0.05, NEAR + 0.2, BULKHEAD_Z)
        bulkhead_lamp((a + b) / 2, NEAR - 0.02, 0.2, "amber", 0xffa040, 16)
    box(20.4, 26.7, 1.8, BACK, OPEN_Z, 1.05, "ochre", 0.02)
    for x in each(20.4, 26.7, 1.05):
        box(x - 0.06, x + 0.06, 1.7, 1.85, OPEN_Z, 1.08, "girder", 0.02)
    box(20.4, 26.7, 1.68, 2.05, 1.03, 1.13, "girder", 0.02)
    snow(20.4, 26.7, 1.68, 2.05, 1.13, 0.12, 0.06)
    # The near side is let down on its hinges, which is what opens the wagon to view.
    box(20.45, 26.65, NEAR - 0.14, NEAR - 0.05, -1.32, OPEN_Z - 0.03, "ochre", 0.02)
    for x in each(20.4, 26.7, 1.05):
        box(x - 0.05, x + 0.05, NEAR - 0.2, NEAR - 0.1, -1.34, OPEN_Z, "girder", 0.02)
        tube((x - 0.12, NEAR - 0.06, OPEN_Z - 0.02), (x + 0.12, NEAR - 0.06, OPEN_Z - 0.02), 0.055, "steel", sides=10)
    snow(20.45, 26.65, NEAR - 0.03, NEAR + 0.14, OPEN_Z, 0.06, 0.03, icicles=False)
    sign("LOST PARCELS. WE KNOW WHERE.", 21.15, NEAR - 0.22, -1.25, 0.24, "cream", "ink", 0.09)

    parcel_heap(20.6, 22.7, 0.95, 1.7, OPEN_Z, 1.45)
    parcel_heap(24.9, 26.5, 1.25, 1.7, OPEN_Z, 0.9)
    snowman(27.3, 1.25, BULKHEAD_Z)
    a, b, top, front = LOST_HEAP
    parcel(a, front, OPEN_Z, 0.95, 0.62, 1.2, "kraft")
    parcel(a + 0.97, front + 0.02, OPEN_Z, 0.83, 0.5, 1.2, "kraft2")
    parcel(a, front, OPEN_Z + 0.62, 0.7, top - OPEN_Z - 0.62, 1.2, "kraft2")
    parcel(a + 0.72, front, OPEN_Z + 0.52, 1.08, top - OPEN_Z - 0.52, 1.2, "kraft")
    snow(a, b, front, front + 1.1, top, 0.08, 0.06, icicles=False)
    gift_wrapped_bicycle(24.95, 0.6, OPEN_Z)

    a, b, top, front = GANTRY
    box(a, b, front, 1.35, top - 0.09, top, "grating", 0.02)
    box(a, b, front - 0.05, front + 0.05, top - 0.16, top + 0.02, "hazard", 0.02)
    snow(a + 0.05, b - 0.05, front - 0.04, front + 0.2, top, 0.09, 0.06)
    railing(a, b, 1.3, top, 0.75)
    for x in (a + 0.1, b - 0.1):
        lattice(x - 0.14, x + 0.14, 1.5, 0.9, top - 0.1, "hazard", 2, 0.035)
        box(x - 0.12, x + 0.12, 1.35, 1.8, OPEN_Z, top - 0.1, "girder", 0.03)
    for x in (22.3, 25.3):
        tube((x, 0.8, top - 0.1), (x, 0.8, top - 0.22), 0.09, "dark", 0.2)
        ball((x, 0.8, top - 0.24), 0.11, "lamp", 0.6)
        spot((x, 0.7, top - 0.32), (x, 0.4, OPEN_Z), 0x4294ff, 460, 100)
    lamp_light((23.8, 0.2, 0.9), 0x3a8fff, 81, 0.3)
    roof_lamp(19.75, 1.4, BULKHEAD_Z, 1.8, 110)


def hoop(x, y, z, radius, thick, mat, n=16):
    """A ring that faces the player."""
    rim = [(x + radius * math.cos(i / n * math.tau), y, z + radius * math.sin(i / n * math.tau)) for i in range(n + 1)]
    for a, b in zip(rim, rim[1:]):
        tube(a, b, thick, mat, sides=8)
        ball(b, thick, mat)


def gift_wrapped_bicycle(x, y, z):
    back, front = (x + 0.36, y, z + 0.36), (x + 1.3, y, z + 0.36)
    for hub in (back, front):
        hoop(*hub, 0.29, 0.065, "kraft")
        for t in (0.4, 1.45, 2.5):
            dx, dz = 0.29 * math.cos(t), 0.29 * math.sin(t)
            tube((hub[0] - dx, y, hub[2] - dz), (hub[0] + dx, y, hub[2] + dz), 0.02, "tape", sides=6)
    seat, crank, neck = (x + 0.62, y, z + 0.86), (x + 0.78, y, z + 0.36), (x + 1.16, y, z + 0.82)
    for a, b in ((back, seat), (back, crank), (crank, seat), (crank, neck), (seat, neck), (neck, front)):
        tube(a, b, 0.05, "kraft", sides=10)
        ball(b, 0.055, "kraft")
    tube(seat, (seat[0] - 0.02, y, z + 0.98), 0.045, "kraft")
    blob((seat[0] - 0.04, y, z + 1.02), (0.17, 0.1, 0.055), "kraft")
    tube(neck, (neck[0] - 0.05, y, z + 1.08), 0.045, "kraft")
    tube((neck[0] - 0.05, y, z + 1.08), (neck[0] + 0.17, y - 0.1, z + 1.12), 0.045, "kraft")
    for way in (-1, 1):
        blob((x + 0.9 + way * 0.11, y - 0.08, z + 0.86), (0.13, 0.05, 0.08), "scarf", way * 0.5)
    ball((x + 0.9, y - 0.11, z + 0.85), 0.05, "scarf")


def roof_walk(x0, x1, z):
    """The planks along a wagon roof, which is where the lane runs."""
    for y in (-0.42, -0.13, 0.16):
        box(x0, x1, y, y + 0.25, z, z + 0.035, "wood", 0.012)
    for x in each(x0, x1, 1.15):
        box(x - 0.05, x + 0.05, -0.48, 0.47, z - 0.02, z + 0.02, "dark", 0.01)


def snowman(x, y, z):
    for dz, r in ((0.27, 0.32), (0.72, 0.23), (1.05, 0.165)):
        blob((x, y, z + dz), (r, r, r * 0.95), "snow")
    tube((x - 0.05, y - 0.15, z + 1.05), (x - 0.28, y - 0.24, z + 1.02), 0.04, "orange", 0.005, sides=8)
    for dx in (-0.09, 0.04):
        ball((x + dx, y - 0.155, z + 1.11), 0.026, "ink")
    for way in (-1, 1):
        tube((x + way * 0.18, y, z + 0.78), (x + way * 0.5, y - 0.05, z + 1.02), 0.022, "timber", sides=6)
    tube((x, y, z + 1.17), (x, y, z + 1.2), 0.2, "navy", sides=18)
    tube((x, y, z + 1.18), (x, y, z + 1.36), 0.14, "navy", 0.15, sides=18)
    tube((x, y, z + 0.86), (x, y, z + 0.94), 0.19, "scarf", sides=18)


def freight_box(x0, x1, y0, z0, z1, mat, text=None, size=0.24):
    box(x0, x1, y0, BACK, z0 + 0.04, z1 - 0.02, mat, 0.03)
    for x in (x0, x1 - 0.14):
        box(x, x + 0.14, y0 - 0.05, y0 + 0.1, z0, z1, "girder", 0.02)
    for z in (z0, z1 - 0.13):
        box(x0, x1, y0 - 0.05, y0 + 0.08, z, z + 0.13, "girder", 0.02)
    snow(x0, x1, y0 - 0.05, y0 + 0.25, z1, 0.12, 0.08)
    snow(x0 + 0.1, x1 - 0.1, 1.3, BACK, z1, 0.2, 0, icicles=False)
    if text:
        paint(text, x0 + 0.24, y0 - 0.02, z0 + 0.22, size)


def container_stack():
    x0, x1 = STACK
    chassis(x0, x1, ("locker", "tank", "rod"))
    box(x0, x1, NEAR, BACK, SOLE_Z, STACK_Z, "girder", 0.03)
    box(x0, x1 - 1.0, NEAR - 0.06, NEAR + 0.12, STACK_Z - 0.22, STACK_Z + 0.02, "hazard", 0.02)
    box(x0, x1 - 1.0, NEAR + 0.12, BACK, STACK_Z - 0.03, STACK_Z + 0.01, "grating", 0.01)
    snow(x0, x1 - 1.0, NEAR - 0.05, NEAR + 0.18, STACK_Z, 0.09, 0.05)
    for x in each(x0, x1 - 1, 1.6):
        tube((x, NEAR - 0.05, -0.62), (x, NEAR + 0.05, -0.62), 0.13, "steel", sides=18, bevel=0.02)
        tube((x, NEAR - 0.07, -0.62), (x, NEAR + 0.05, -0.62), 0.06, "dark", sides=12)
    box(37.6, x1, NEAR, BACK, SOLE_Z, BRAKE_STEP_Z, "steel", 0.03)
    box(37.55, x1 + 0.03, NEAR - 0.05, NEAR + 0.1, BRAKE_STEP_Z - 0.16, BRAKE_STEP_Z + 0.02, "hazard", 0.02)
    snow(37.6, x1, NEAR - 0.04, NEAR + 0.2, BRAKE_STEP_Z)
    tube((38.1, 1.2, BRAKE_STEP_Z), (38.1, 1.2, BRAKE_STEP_Z + 0.75), 0.05, "dark")
    hoop(38.1, 1.1, BRAKE_STEP_Z + 0.8, 0.27, 0.035, "trim")
    for t in (0.5, 2.6, 4.7):
        tube((38.1, 1.1, BRAKE_STEP_Z + 0.8), (38.1 + 0.27 * math.cos(t), 1.1, BRAKE_STEP_Z + 0.8 + 0.27 * math.sin(t)), 0.025, "trim", sides=8)

    a, b, top, front = RED_BOX
    freight_box(a, b, front + 0.05, STACK_Z, top, "red", "CONTENTS:\nSMALLER BOX", 0.25)
    a, b, top, front = OFFICE
    office(a, b, front + 0.05, STACK_Z, top)
    a, b, top, front = TOP_BOX
    freight_box(a, b, front + 0.05, OFFICE[2], top, "mustard")
    paint_upside_down("THIS WAY UP", a + 0.06, front + 0.03, OFFICE[2] + 0.45, 0.225)
    for x in (a + 0.3, b - 0.3):
        tube((x, front, OFFICE[2] + 1.08), (x, front, OFFICE[2] + 0.92), 0.02, "cream", sides=6)
    roof_lamp(32.2, 1.5, RED_BOX[2], 1.5, 120)
    ball((b - 0.12, front, top + 0.12), 0.09, "tail")
    lamp_light((b - 0.12, front - 0.4, top + 0.2), 0xff3020, 20)
    flood(33.95, 0.42, OFFICE[2] - 0.12, (34.9, 0.2, STACK_Z), 160, 95)


def office(x0, x1, y0, z0, z1):
    """A container with its side missing and a department still working in it."""
    box(x0, x1, BACK - 0.1, BACK, z0, z1, "wall", 0.01)
    box(x0, x1, y0, BACK, z1 - 0.16, z1, "teal", 0.03)
    box(x0, x1, y0, BACK, z0, z0 + 0.08, "floor", 0.02)
    for x in (x0, x1 - 0.14):
        box(x, x + 0.14, y0, BACK, z0, z1, "teal", 0.03)
        box(x - 0.01, x + 0.15, y0 - 0.06, y0 + 0.1, z0, z1, "girder", 0.02)
    for z in (z0, z1 - 0.16):
        box(x0, x1, y0 - 0.06, y0 + 0.1, z, z + 0.14, "girder", 0.02)
    snow(x0, x1, y0 - 0.06, y0 + 0.22, z1, 0.12, 0.08)
    z = z0 + 0.08
    box(x0 + 1.45, x0 + 2.75, 1.05, 1.65, z + 0.6, z + 0.68, "timber", 0.02)
    for x in (x0 + 1.5, x0 + 2.62):
        box(x, x + 0.08, 1.1, 1.6, z, z + 0.6, "timber", 0.01)
    box(x0 + 1.6, x0 + 2.05, 1.2, 1.28, z + 0.78, z + 1.1, "dark", 0.02)
    box(x0 + 1.63, x0 + 2.02, 1.185, 1.2, z + 0.81, z + 1.07, "screen", 0)
    for dx, h in ((2.2, 0.3), (2.32, 0.46), (2.45, 0.36), (2.57, 0.22)):
        tube((x0 + dx, 1.25, z + 0.66), (x0 + dx + 0.03, 1.25, z + 0.68 + h), 0.09, "furnace", 0.005, sides=10)
        tube((x0 + dx, 1.15, z + 0.66), (x0 + dx, 1.15, z + 0.68 + h * 0.5), 0.055, "lamp", 0.005, sides=10)
    lamp_light((x0 + 2.38, 0.8, z + 1.1), 0xff7a28, 60, 0.2)
    tube((x0 + 1.75, 0.85, z + 0.05), (x0 + 1.75, 0.85, z + 0.4), 0.035, "dark")
    box(x0 + 1.55, x0 + 1.95, 0.7, 1.0, z + 0.4, z + 0.47, "navy", 0.03)
    box(x0 + 1.55, x0 + 1.95, 0.68, 0.74, z + 0.5, z + 0.9, "navy", 0.03)
    for i in range(4):
        box(x0 + 0.95, x0 + 1.35, 1.4, 1.85, z + i * 0.32, z + 0.3 + i * 0.32, "steel", 0.015)
        box(x0 + 1.08, x0 + 1.22, 1.37, 1.4, z + 0.17 + i * 0.32, z + 0.2 + i * 0.32, "dark", 0)
    box(x0 + 3.05, x0 + 3.4, 1.35, 1.7, z, z + 0.75, "cream", 0.03)
    tube((x0 + 3.22, 1.52, z + 0.75), (x0 + 3.22, 1.52, z + 1.15), 0.15, "screen", bevel=0.03)
    lamp_light((x0 + 3.1, 0.95, z + 1.0), 0x60e0ff, 14, 0.2)
    sign("HOT DESK", x0 + 1.3, 1.88, z + 1.38, 0.24, "dark", "lamp", 0.1)
    box(x0 + 0.3, x0 + 0.8, 1.82, 1.9, z + 0.95, z + 1.6, "cream", 0.01)
    for i in range(4):
        box(x0 + 0.38, x0 + 0.38 + 0.34 * (0.35 + 0.2 * i), 1.8, 1.83, z + 1.44 - i * 0.12, z + 1.5 - i * 0.12, "trim", 0)


def cow(x, z, spots="hide2", shades=False):
    y = NEAR - 0.18
    blob((x, y, z), (0.2, 0.18, 0.27), "hide")
    blob((x + 0.08, y - 0.09, z + 0.1), (0.12, 0.1, 0.15), spots)
    blob((x, y - 0.14, z - 0.2), (0.18, 0.14, 0.13), "nose")
    for way in (-1, 1):
        blob((x + way * 0.27, y, z + 0.12), (0.13, 0.05, 0.07), "hide", way * 0.35)
        tube((x + way * 0.12, y, z + 0.22), (x + way * 0.22, y, z + 0.4), 0.04, "cream", 0.01, sides=8)
        ball((x + way * 0.07, y - 0.27, z - 0.18), 0.025, "ink")
        if not shades:
            ball((x + way * 0.1, y - 0.16, z + 0.06), 0.045, "cream")
            ball((x + way * 0.1, y - 0.2, z + 0.055), 0.028, "ink")
    if shades:
        box(x - 0.2, x + 0.2, y - 0.23, y - 0.16, z + 0.08, z + 0.12, "ink", 0)
        for way in (-1, 1):
            box(x + way * 0.1 - 0.08, x + way * 0.1 + 0.08, y - 0.24, y - 0.16, z - 0.02, z + 0.11, "ink", 0.02)


def cattle_wagon():
    x0, x1 = CATTLE
    chassis(x0, x1, ("tank",))
    box(x0, x1, NEAR + 0.12, BACK, SOLE_Z, SOLE_Z + 0.1, "timber", 0.02)
    box(x0, x1, 0.6, BACK, SOLE_Z, 0.8, "dark", 0.02)
    for z, h in ((-0.78, 0.24), (-0.5, 0.24), (0.52, 0.2)):
        box(x0, x1, NEAR, NEAR + 0.1, z, z + h, "wood", 0.02)
    for a, b in ((x0, 40.45), (42.15, 42.45), (43.95, 44.25), (45.4, x1)):
        for i in range(4):
            box(a, b, NEAR, NEAR + 0.1, -0.22 + i * 0.19, -0.07 + i * 0.19, "wood", 0.02)
    for x in (x0 + 0.08, 40.45, 42.3, 44.1, 45.4, x1 - 0.08):
        box(x - 0.08, x + 0.08, NEAR - 0.06, NEAR + 0.08, SOLE_Z, 0.85, "timber", 0.02)
    tube((40.55, NEAR - 0.02, -0.7), (42.2, NEAR - 0.02, 0.6), 0.045, "girder", sides=8)
    for x in (41.3, 43.2, 44.8):
        lamp_light((x, -0.3, 0.45), 0x328bff, 75.6, 0.2)
    cow(41.75, 0.16)
    cow(42.95, 0.2, shades=True)
    cow(43.6, 0.12, "hide")
    for i in range(9):
        blob((44.8 + 0.2 * math.cos(i * 0.7), NEAR - 0.1, 0.26 + 0.17 * math.sin(i * 0.7)), (0.12, 0.12, 0.11), "hide")
    blob((44.8, NEAR - 0.2, 0.16), (0.12, 0.13, 0.19), "ink")
    for way in (-1, 1):
        blob((44.8 + way * 0.2, NEAR - 0.2, 0.2), (0.1, 0.04, 0.05), "ink", way * 0.5)
        ball((44.8 + way * 0.05, NEAR - 0.32, 0.2), 0.03, "cream")
    sign("FREE RANGE (WITHIN REASON)", 40.75, NEAR - 0.09, -0.78, 0.23, "cream", "ink", 0.08)
    arched_roof(x0 - 0.08, x1 + 0.08, CATTLE_Z, drop=0.28)
    snow(x0, x1, NEAR - 0.1, NEAR + 0.12, CATTLE_Z - 0.2, 0.12, 0.1)
    snow(x0, 42.3, 1.2, BACK, CATTLE_Z, 0.18, 0, icicles=False)
    snow(43.9, x1, 1.2, BACK, CATTLE_Z, 0.18, 0, icicles=False)
    roof_walk(x0, x1, CATTLE_Z)
    for x in (40.4, 45.3):
        roof_vent(x, 1.1, CATTLE_Z)
    giraffe(43.1, 1.25, CATTLE_Z)
    sign("LOW\nBRIDGE", 40.62, 1.3, CATTLE_Z + 0.75, 0.25, "cream", "trim", 0.12)
    tube((41.2, 1.38, CATTLE_Z), (41.2, 1.38, CATTLE_Z + 0.8), 0.04, "dark")
    roof_lamp(44.3, 1.6, CATTLE_Z, 1.5, 120)


def giraffe(x, y, z):
    box(x - 0.5, x + 0.5, y - 0.35, y + 0.45, z, z + 0.14, "timber", 0.03)
    box(x - 0.4, x + 0.4, y - 0.3, y + 0.4, z + 0.12, z + 0.16, "ink", 0.01)
    path = [(x - 0.1 + 0.2 * t * t, y, z + 2.45 * t) for t in (i / 8 for i in range(9))]
    for i, (a, b) in enumerate(zip(path, path[1:])):
        tube(a, b, 0.29 - i * 0.015, "giraffe", 0.275 - i * 0.015)
        ball(b, 0.275 - i * 0.015, "giraffe")
    for i in range(22):
        t = 0.08 + 0.9 * i / 22
        side = rng.uniform(-1, 1)
        r = 0.29 - 0.12 * t
        blob((x - 0.1 + 0.2 * t * t + side * r * 0.72, y - r * math.sqrt(1 - 0.5 * side * side) + 0.02, z + 2.45 * t),
             (0.085, 0.05, 0.1), "hide2")
    head = Vector((x + 0.12, y, z + 2.62))
    blob(head, (0.25, 0.2, 0.22), "giraffe")
    blob(head + Vector((0.3, -0.03, -0.1)), (0.26, 0.15, 0.14), "hide", 0.25)
    ball(head + Vector((0.5, -0.13, -0.1)), 0.025, "ink")
    blob(head + Vector((0.42, -0.15, -0.2)), (0.12, 0.02, 0.015), "ink", 0.2)
    for dy in (-0.09, 0.09):
        tube(head + Vector((-0.05, dy, 0.15)), head + Vector((-0.09, dy, 0.42)), 0.035, "giraffe", sides=8)
        ball(head + Vector((-0.09, dy, 0.44)), 0.055, "hide2")
    blob(head + Vector((-0.26, -0.1, 0.12)), (0.16, 0.04, 0.07), "giraffe", 0.5)
    ball(head + Vector((0.1, -0.18, 0.05)), 0.055, "cream")
    ball(head + Vector((0.12, -0.225, 0.045)), 0.032, "ink")
    for i, dz in enumerate((1.0, 1.1, 1.2, 1.3, 1.4)):
        tube((x - 0.06, y, z + dz), (x - 0.05, y, z + dz + 0.11), 0.31, "cream" if i % 2 else "scarf", sides=24, bevel=0.03)
    for i in range(5):
        box(x - 0.36 - i * 0.13, x - 0.22 - i * 0.13, y - 0.3, y - 0.22, z + 1.05 - i * 0.02, z + 1.32 + i * 0.03,
            "scarf" if i % 2 else "cream", 0.02)
    lamp_light((x + 0.7, y - 0.9, z + 2.4), 0x529dff, 61.2, 0.3)


def picket_fence(x0, x1, y, z):
    for h in (0.2, 0.42):
        box(x0, x1, y, y + 0.05, z + h, z + h + 0.06, "cream", 0.01)
    for x in each(x0, x1, 0.2):
        box(x - 0.05, x + 0.05, y - 0.04, y + 0.01, z, z + 0.58, "cream", 0.01)
        tube((x, y - 0.015, z + 0.57), (x, y - 0.015, z + 0.65), 0.05, "cream", 0.01, sides=4)


def detached_house():
    x0, x1 = HOUSE
    z = HOUSE_Z
    chassis(x0, x1, ("rod", "tank", "rod"))
    box(x0, x1, NEAR, BACK, SOLE_Z, z - 0.05, "timber", 0.03)
    box(x0, x1, NEAR - 0.05, BACK, z - 0.1, z, "wood", 0.02)
    snow(x0, x1, NEAR - 0.05, NEAR + 0.2, z)
    for x in each(x0, x1, 1.3):
        box(x - 0.05, x + 0.05, NEAR - 0.1, NEAR + 0.02, SOLE_Z - 0.02, z - 0.06, "hazard", 0.015)

    a, b, front = 49.2, 53.8, 0.95
    eaves, ridge = z + 2.2, z + 3.45
    box(a, b, front, 2.6, z, eaves, "render", 0.02)
    box(a - 0.03, b + 0.03, front - 0.05, 2.6, z, z + 0.35, "brick", 0.02)
    slope = [(front - 0.3, eaves - 0.12), (1.75, ridge), (3.2, eaves - 0.12), (3.2, eaves - 0.24), (1.75, ridge - 0.12), (front - 0.3, eaves - 0.24)]
    extrude(a - 0.2, b + 0.2, list(reversed(slope)), "tile")
    for i in range(7):
        t = i / 6.4
        y, zz = front - 0.3 + t * 1.05, eaves - 0.1 + t * (ridge - eaves + 0.12)
        box(a - 0.22, b + 0.22, y - 0.03, y + 0.08, zz - 0.04, zz + 0.02, "tile", 0.01)
    snow(a - 0.25, b + 0.25, front - 0.33, front - 0.05, eaves - 0.1, 0.16, 0.12)
    snow(a - 0.2, b + 0.2, 1.5, 2.0, ridge - 0.12, 0.28, 0.2, icicles=False)
    snow_slope(a - 0.2, b + 0.2, (front + 0.02, eaves + 0.32), (1.75, ridge))
    gable = [(front, eaves), (1.75, ridge - 0.12), (2.5, eaves)]
    for x in (a, b - 0.06):
        extrude(x, x + 0.06, list(reversed(gable)), "render")
    box(49.65, 50.15, 1.5, 1.95, eaves + 0.6, ridge + 0.65, "brick", 0.03)
    box(49.58, 50.22, 1.43, 2.02, ridge + 0.6, ridge + 0.7, "slab", 0.02)
    tube((49.9, 1.72, ridge + 0.7), (49.9, 1.72, ridge + 0.95), 0.11, "tile", 0.09, sides=14)
    blob((49.9, 1.6, ridge + 0.7), (0.3, 0.25, 0.07), "snow")
    box(52.5, 53.3, 1.0, 1.9, eaves + 0.05, eaves + 0.75, "render", 0.02)
    box(52.6, 53.2, 0.97, 1.02, eaves + 0.15, eaves + 0.62, "cosy", 0)
    blob((52.8, 0.96, eaves + 0.42), (0.09, 0.02, 0.1), "ink")
    blob((52.8, 0.96, eaves + 0.22), (0.15, 0.02, 0.12), "ink")
    tube((52.97, 0.96, eaves + 0.2), (53.02, 0.96, eaves + 0.55), 0.022, "ink", sides=6)
    ball((53.02, 0.96, eaves + 0.55), 0.045, "ink")
    for x in (52.9, 52.58, 53.22):
        box(x - 0.02, x + 0.02, 0.94, 0.99, eaves + 0.13, eaves + 0.64, "cream", 0)
    extrude(52.38, 53.42, [(0.85, eaves + 0.72), (1.95, eaves + 0.72), (1.95, eaves + 0.82), (0.85, eaves + 0.82)], "tile")
    snow(52.36, 53.44, 0.84, 1.6, eaves + 0.82, 0.18, 0.08, icicles=False)

    for x in (49.55, 52.75):
        box(x, x + 0.8, front - 0.02, front + 0.05, z + 0.75, z + 1.5, "cosy", 0)
        for side in (x - 0.03, x + 0.65):
            box(side, side + 0.18, front - 0.035, front - 0.015, z + 0.75, z + 1.5, "curtain", 0)
        for bar in (x, x + 0.4, x + 0.8):
            box(bar - 0.03, bar + 0.03, front - 0.07, front, z + 0.72, z + 1.53, "cream", 0.01)
        for bar in (z + 0.74, z + 1.12, z + 1.5):
            box(x - 0.03, x + 0.83, front - 0.07, front, bar - 0.025, bar + 0.025, "cream", 0.01)
        box(x - 0.08, x + 0.88, front - 0.22, front, z + 0.56, z + 0.7, "timber", 0.02)
        for i in range(5):
            ball((x + 0.05 + i * 0.17, front - 0.13, z + 0.74), 0.085, "hedge" if i % 2 else "scarf")
        lamp_light((x + 0.4, front - 0.55, z + 1.1), 0xffa040, 22, 0.3)

    a, b, top, front_edge = PORCH
    box(a, b, front_edge, front, top - 0.12, top, "tile", 0.02)
    box(a - 0.04, b + 0.04, front_edge - 0.04, front_edge + 0.06, top - 0.2, top - 0.02, "cream", 0.02)
    snow(a, b, front_edge - 0.03, front - 0.1, top, 0.1, 0.05, icicles=False)
    for x in (a + 0.08, b - 0.08):
        tube((x, front_edge + 0.1, z), (x, front_edge + 0.1, top - 0.15), 0.055, "cream", sides=12)
    mid = (a + b) / 2
    box(mid - 0.42, mid + 0.42, front - 0.06, front + 0.02, z, z + 1.52, "cream", 0.02)
    box(mid - 0.34, mid + 0.34, front - 0.09, front, z + 0.03, z + 1.45, "door", 0.02)
    for dz in (0.18, 0.92):
        for dx in (-0.25, 0.05):
            box(mid + dx, mid + dx + 0.2, front - 0.115, front - 0.08, z + dz, z + dz + 0.42, "door", 0.02)
    box(mid - 0.15, mid + 0.15, front - 0.13, front - 0.08, z + 0.68, z + 0.76, "gold", 0.01)
    sign("SORRY WE\nMISSED YOU", mid - 0.78, front_edge + 0.04, top - 0.78, 0.2, "cream", "ink", 0.06)
    lamp_light((mid, -0.5, top - 0.35), 0xffd8a0, 16, 0.2)
    box(mid - 0.45, mid + 0.45, 0.35, 0.85, z, z + 0.05, "hedge", 0.01)
    bulkhead_lamp(b - 0.02, front - 0.05, z + 1.2, "lamp", 0x4294ff, 81)
    picket_fence(x0 + 0.15, 49.1, 0.7, z)
    picket_fence(53.9, x1 - 0.1, 0.7, z)
    for x in (47.95, 48.55, 54.3, 54.95):
        blob((x, 1.35, z + 0.42), (0.42, 0.4, 0.45), "hedge")
        blob((x, 1.3, z + 0.76), (0.34, 0.3, 0.13), "snow")
    # Ratchet straps: the only thing keeping it a house.
    for x in (50.4, 52.3):
        for p, q in (((0.0 + 0.45, z), (front - 0.36, eaves - 0.06)), ((front - 0.36, eaves - 0.06), (1.75, ridge + 0.06))):
            tube((x, *p), (x, *q), 0.045, "hazard", sides=8)
        box(x - 0.1, x + 0.1, 0.4, 0.55, z + 0.12, z + 0.36, "trim", 0.02)
    gnome(49.0, 0.45, z)
    tube((55.05, 0.45, z), (55.05, 0.45, z + 2.0), 0.045, "cream")
    sign("VERY\nDETACHED\nHOUSE", 54.0, 0.42, z + 1.02, 0.21, "trim", "cream", 0.1)


def gnome(x, y, z):
    blob((x, y, z + 0.18), (0.15, 0.14, 0.2), "navy")
    blob((x, y - 0.06, z + 0.36), (0.11, 0.1, 0.14), "cream")
    ball((x, y - 0.02, z + 0.45), 0.1, "nose")
    ball((x, y - 0.13, z + 0.44), 0.03, "nose")
    tube((x, y, z + 0.5), (x + 0.03, y, z + 0.82), 0.13, "scarf", 0.01, sides=14)


def diner_guest(x, z, hat=None, lean=0.0):
    y = NEAR - 0.12
    blob((x + lean, y, z + 0.38), (0.1, 0.02, 0.125), "ink")
    blob((x, y, z + 0.14), (0.2, 0.02, 0.14), "ink")
    box(x - 0.2, x + 0.2, y - 0.01, y + 0.01, z, z + 0.13, "ink", 0)
    if hat == "top":
        box(x + lean - 0.15, x + lean + 0.15, y - 0.02, y + 0.02, z + 0.46, z + 0.49, "ink", 0)
        box(x + lean - 0.09, x + lean + 0.09, y - 0.02, y + 0.02, z + 0.46, z + 0.66, "ink", 0)
    elif hat == "bun":
        blob((x + lean, y, z + 0.54), (0.06, 0.02, 0.06), "ink")


def quiet_coach():
    x0, x1 = DINER
    body = 58.1
    chassis(x0, x1, ("tank", "locker"))
    box(x0, body, NEAR, BACK, SOLE_Z, BALCONY_Z - 0.06, "navy", 0.03)
    bulkhead_lamp(57.45, NEAR - 0.02, 0.05, "lamp", 0x4294ff, 43.2)
    box(x0 - 0.04, body, NEAR - 0.05, BACK, BALCONY_Z - 0.09, BALCONY_Z, "roofing", 0.02)
    box(x0, x1, NEAR - 0.03, NEAR + 0.05, -0.78, -0.72, "gold", 0.01)
    snow(x0, body, NEAR - 0.05, NEAR + 0.2, BALCONY_Z)
    railing(x0 + 0.05, body - 0.05, 1.6, BALCONY_Z, 0.85)
    box(body, x1, NEAR, BACK, SOLE_Z, DINER_Z - 0.35, "navy", 0.04)
    box(body, x1, NEAR - 0.03, NEAR + 0.05, 0.93, 1.0, "gold", 0.01)
    arched_roof(body - 0.05, x1 + 0.08, DINER_Z, drop=0.38)
    snow(body, x1, NEAR - 0.1, NEAR + 0.1, DINER_Z - 0.28, 0.12, 0.1)
    snow(body + 0.2, x1, 1.3, BACK, DINER_Z, 0.18, 0, icicles=False)
    roof_walk(body, x1, DINER_Z)
    xs = [58.4, 59.85, 61.3, 62.75]
    for i, x in enumerate(xs):
        w, z, h = 1.12, -0.12, 0.92
        box(x - 0.09, x + w + 0.09, NEAR - 0.05, NEAR + 0.05, z - 0.09, z + h + 0.09, "gold", 0.03)
        box(x, x + w, NEAR - 0.07, NEAR, z, z + h, "cosy", 0)
        for side in (x, x + w - 0.17):
            box(side, side + 0.17, NEAR - 0.14, NEAR - 0.07, z, z + h, "curtain", 0)
        box(x, x + w, NEAR - 0.14, NEAR - 0.07, z + h - 0.13, z + h, "curtain", 0)
        box(x + 0.34, x + 0.78, NEAR - 0.13, NEAR - 0.09, z + 0.18, z + 0.22, "ink", 0)
        box(x + 0.54, x + 0.58, NEAR - 0.13, NEAR - 0.09, z, z + 0.2, "ink", 0)
        lamp_light((x + w / 2, NEAR - 0.6, z + 0.45), 0xffa040, 26, 0.3)
        if i == 0:
            diner_guest(x + 0.3, z, "top")
            diner_guest(x + 0.83, z, "bun")
        elif i == 1:
            diner_guest(x + 0.8, z, lean=-0.16)
            box(x + 0.47, x + 0.6, NEAR - 0.13, NEAR - 0.09, z + 0.2, z + 0.38, "ink", 0)
        elif i == 2:
            # The waiter, and what the waiter is carrying.
            blob((x + 0.35, NEAR - 0.12, z + 0.6), (0.1, 0.02, 0.12), "ink")
            box(x + 0.22, x + 0.48, NEAR - 0.13, NEAR - 0.1, z, z + 0.46, "ink", 0.02)
            tube((x + 0.45, NEAR - 0.12, z + 0.4), (x + 0.7, NEAR - 0.12, z + 0.55), 0.035, "ink", sides=6)
            box(x + 0.55, x + 0.93, NEAR - 0.13, NEAR - 0.1, z + 0.56, z + 0.59, "ink", 0)
            blob((x + 0.74, NEAR - 0.12, z + 0.6), (0.14, 0.02, 0.13), "ink")
        else:
            diner_guest(x + 0.28, z)
            for dy in (0.0, 0.34):
                tube((x + 0.86 - dy * 0.3, NEAR - 0.12, z), (x + 0.82 - dy * 0.3, NEAR - 0.12, z + 0.62 - dy), 0.05, "ink", sides=8)
            blob((x + 0.78, NEAR - 0.12, z + 0.64), (0.16, 0.02, 0.08), "ink", 0.3)
    paint("QUIET COACH", 59.6, NEAR - 0.02, -0.76, 0.27, "cream")
    for x in (59.0, 61.2):
        box(x, x + 1.1, 0.95, 1.6, DINER_Z, DINER_Z + 0.22, "gold", 0.03)
        box(x + 0.07, x + 1.03, 0.93, 1.5, DINER_Z + 0.05, DINER_Z + 0.235, "cosy", 0.02)
        for i in range(1, 4):
            box(x + i * 0.275 - 0.02, x + i * 0.275 + 0.02, 0.91, 1.6, DINER_Z + 0.03, DINER_Z + 0.25, "gold", 0.01)
        lamp_light((x + 0.55, 0.9, DINER_Z + 0.55), 0xffa850, 26, 0.3)
    roof_vent(60.65, 1.2, DINER_Z)
    roof_vent(63.5, 1.2, DINER_Z)
    roof_lamp(58.35, 1.5, DINER_Z, 1.6, 120)
    box(62.85, 62.95, 1.55, 1.65, DINER_Z, DINER_Z + 0.6, "dark", 0.01)
    sign("SHHH.", 62.45, 1.5, DINER_Z + 0.55, 0.28, "navy", "lamp", 0.12)


def sorting_wagon():
    x0, x1 = SORTING
    z, roof = SORTING_Z, SORTING_ROOF[2]
    chassis(x0, x1, ("locker", "tank"))
    box(x0, x1, NEAR, BACK, SOLE_Z - 0.02, z, "floor", 0.02)
    box(x0, x1, NEAR - 0.05, NEAR + 0.12, SOLE_Z - 0.12, z + 0.02, "hazard", 0.02)
    box(x0, x1, 1.9, BACK, z, roof - 0.1, "wall", 0.01)
    box(x0, x1, -0.5, BACK + 0.05, roof - 0.13, roof - 0.01, "orange", 0.03)
    box(x0 - 0.05, x1 + 0.05, -0.56, -0.42, roof - 0.2, roof + 0.02, "girder", 0.02)
    snow(x0, x1, -0.55, -0.3, roof, 0.12, 0.08)
    snow(x0, x1, 1.4, BACK, roof, 0.18, 0, icicles=False)
    for x in (x0 + 0.1, x1 - 0.1):
        box(x - 0.1, x + 0.1, 0.65, BACK, z, roof - 0.1, "orange", 0.03)
        box(x - 0.13, x + 0.13, 0.58, 0.72, z, roof - 0.1, "girder", 0.02)

    for col in range(6):
        for row in range(4):
            x, zz = x0 + 0.35 + col * 0.36, z + 0.72 + row * 0.33
            box(x, x + 0.33, 1.86, 1.91, zz, zz + 0.3, "ink", 0)
            if rng.random() < 0.72:
                parcel(x + 0.03, 1.68, zz + 0.01, rng.uniform(0.18, 0.27), rng.uniform(0.13, 0.25), 0.2)
        box(x0 + 0.31 + col * 0.36, x0 + 0.35 + col * 0.36, 1.62, 1.9, z + 0.7, z + 2.05, "steel", 0.005)
    for row in range(5):
        box(x0 + 0.31, x0 + 2.5, 1.62, 1.9, z + 0.69 + row * 0.33, z + 0.72 + row * 0.33, "steel", 0.005)

    box(x0 + 0.3, 70.1, 1.0, 1.55, z + 0.42, z + 0.5, "belt", 0.02)
    box(x0 + 0.3, 70.1, 0.94, 1.0, z + 0.34, z + 0.56, "steel", 0.02)
    for x in each(x0 + 0.3, 70.1, 0.32):
        tube((x, 0.92, z + 0.45), (x, 1.0, z + 0.45), 0.055, "tyre", sides=12)
    for x in each(x0 + 0.3, 70.1, 1.5):
        box(x - 0.05, x + 0.05, 0.98, 1.5, z, z + 0.4, "girder", 0.02)
    for x, w, h in ((65.95, 0.4, 0.3), (66.75, 0.3, 0.42), (67.3, 0.5, 0.25), (68.55, 0.36, 0.34), (69.4, 0.42, 0.28)):
        parcel(x, 1.05, z + 0.5, w, h, 0.4)

    for x in (68.05, 68.42):
        box(x - 0.04, x + 0.04, 0.9, 1.65, z + 0.3, z + 1.45, "steel", 0.02)
    box(67.95, 68.52, 0.88, 1.7, z + 1.4, z + 1.62, "steel", 0.03)
    box(68.1, 68.37, 0.86, 0.9, z + 1.46, z + 1.55, "scan", 0)
    lamp_light((68.23, 0.95, z + 1.1), 0xff4058, 32, 0.1)

    for x, text in ((68.55, "FRAGILE"), (69.8, "BROKEN"), (71.1, "JIGSAW")):
        w, h = sign(text, x, 1.7, 0, 0.2, "cream", "ink", 0.06)
        for part in list(bpy.context.scene.collection.objects)[-2:]:
            part.location.z += 0.74 - h
        lamp_light((x + w / 2, 1.1, 0.5), 0x5aa2ff, 25.2, 0.2)
        x += w / 2 - 0.3
        chute = [(x, 1.85, z + 0.95), (x + 0.6, 1.85, z + 0.95), (x + 0.55, 1.3, z + 0.5), (x + 0.05, 1.3, z + 0.5)]
        mesh("chute", chute + [(a, b, c - 0.06) for a, b, c in chute],
             [(0, 3, 2, 1), (4, 5, 6, 7), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)], "tyre", 0.01)
        box(x - 0.02, x + 0.62, 1.83, 1.9, z + 0.85, z + 1.1, "ink", 0.01)
    a, b, top, front = SORTED_STACK
    parcel(a, front, z, b - a, 0.6, 0.8, "cream")
    paint("TICKS", a + 0.12, front - 0.02, z + 0.1, 0.26, "trim")
    parcel(a, front, z + 0.6, b - a, top - z - 0.6, 0.8, "kraft")
    box(a, b, front - 0.012, front + 0.8, top - 0.03, top + 0.012, "tape", 0)
    sign("DELIVERED: 104%", 65.75, 0.55, 0.68, 0.2, "ink", "screen", 0.07)
    lamp_light((66.8, 0.1, 0.8), 0x50d8ff, 10, 0.2)
    for x in (66.9, 69.2, 71.3):
        tube((x, 0.4, roof - 0.12), (x, 0.4, roof - 0.18), 0.12, "dark", 0.16)
        ball((x, 0.4, roof - 0.18), 0.1, "flood", 0.4)
        spot((x, 0.4, roof - 0.25), (x, 0.3, z), 0xe8f0ff, 150, 115)

    x = 66.4
    for text, ink in (("SORTED.", "cyan"), ("MOSTLY.", "scan")):
        w, h = paint(text, x, 1.75, roof + 0.45, 0.42, ink)
        for px in (x + 0.2, x + w - 0.2):
            tube((px, 1.85, roof), (px, 1.85, roof + 0.95), 0.03, "dark", sides=8)
        for dz in (0.52, 0.92):
            box(x, x + w, 1.8, 1.86, roof + dz, roof + dz + 0.04, "dark", 0.005)
        lamp_light((x + w / 2, 1.2, roof + 0.6), 0x58f0ff if ink == "cyan" else 0xff4058, 34, 0.3)
        x += w + 0.25
    roof_vent(71.6, 1.3, roof)


def arena():
    x0, x1 = ARENA
    z = ARENA_Z
    chassis(x0, x1 + 3, ("locker", "tank", "rod", "locker"))
    box(x0, x1 + 1, NEAR, BACK, SOLE_Z, z - 0.04, "engine", 0.03)
    box(x0, x1 + 1, NEAR - 0.07, NEAR + 0.12, z - 0.24, z + 0.02, "hazard", 0.03)
    box(x0, x1 + 1, NEAR + 0.12, BACK, z - 0.05, z, "grating", 0.01)
    snow(x0, x1 + 1, NEAR - 0.06, NEAR + 0.16, z, 0.08, 0.04)
    for x in each(x0 + 0.3, x1, 1.8):
        ball((x, NEAR - 0.1, z - 0.36), 0.075, "tail")
        lamp_light((x, NEAR - 0.5, z - 0.45), 0xff3020, 12, 0.05)
    # The landing mark for NEXT DAY AIR, flat on the deck.
    n = 40
    ring = [(80.2 + r * 1.6 * math.cos(i / n * math.tau), 0.45 + r * 0.85 * math.sin(i / n * math.tau), z + 0.006)
            for i in range(n) for r in (1.32, 1.5)]
    mesh("ring", ring, [(2 * i, 2 * i + 1, (2 * i + 3) % (2 * n), (2 * i + 2) % (2 * n)) for i in range(n)], "cream")
    for x in (79.55, 80.67):
        box(x, x + 0.2, -0.25, 1.15, z, z + 0.012, "cream", 0)
    box(79.7, 80.7, 0.33, 0.57, z, z + 0.012, "cream", 0)
    engine()


def engine():
    """M.U.M.'s own engine, keeping pace on the next line."""
    y = 4.0
    front = y - 1.5
    box(74.3, 88, front + 0.2, y + 1.5, -1.2, -0.75, "engine", 0.04)
    for x in (75.3, 76.5):
        wheel(x, front + 0.35, 0.55, -1.0)
    drivers = (78.6, 81.0, 83.4)
    for x in drivers:
        zc = 0.05
        for r, depth, mat in ((1.12, 0, "tyre"), (1.02, 0.06, "trim"), (0.88, 0.09, "dark"), (0.42, 0.14, "trim"), (0.24, 0.2, "tyre")):
            tube((x, front + 0.45, zc), (x, front + 0.2 - depth, zc), r, mat, sides=48, bevel=0.015)
        for i in range(12):
            t = i / 12 * math.tau
            tube((x, front + 0.12, zc), (x + 0.9 * math.cos(t), front + 0.12, zc + 0.9 * math.sin(t)), 0.045, "trim", sides=8)
        ball((x + 0.4, front - 0.02, zc + 0.3), 0.13, "gold")
    box(78.6, 84.3, front - 0.1, front, 0.24, 0.46, "tyre", 0.03)
    tube((83.8, front - 0.05, 0.35), (87, front - 0.05, 0.2), 0.09, "tyre")

    box(77.0, 88, front - 0.1, y + 1.4, 1.28, 1.42, "engine", 0.03)
    box(77.0, 88, front - 0.14, front, 1.22, 1.46, "trim", 0.02)
    snow(77.1, 86, front - 0.12, front + 0.2, 1.46, 0.1, 0.06)
    tube((77.2, y, 2.75), (88, y, 2.75), 1.42, "boiler", sides=64)
    for x in each(77.2, 88, 1.35):
        tube((x - 0.06, y, 2.75), (x + 0.06, y, 2.75), 1.47, "girder", sides=64)
        for i in range(9):
            t = math.pi * (0.62 + i * 0.09)
            ball((x, y + 1.47 * math.cos(t), 2.75 + 1.47 * math.sin(t) * -1), 0.045, "gold")
    pipe_run([(77.4, front + 0.1, 1.95), (86.5, front + 0.1, 1.95)], 0.09, "copper", 1.2)

    box(74.2, 77.3, front - 0.05, y + 1.5, -0.7, 4.3, "engine", 0.05)
    box(74.2, 77.3, front - 0.12, front, -0.6, -0.42, "trim", 0.02)
    box(73.9, 77.7, front - 0.35, y + 1.6, 4.3, 4.48, "trim", 0.05)
    snow(73.9, 77.7, front - 0.35, y + 0.4, 4.48, 0.22, 0.14)
    for x in (74.6, 76.0):
        box(x - 0.08, x + 1.03, front - 0.12, front, 2.35, 3.7, "trim", 0.03)
        box(x, x + 0.95, front - 0.14, front, 2.45, 3.6, "furnace", 0)
        for i in range(1, 4):
            box(x + i * 0.24 - 0.03, x + i * 0.24 + 0.03, front - 0.19, front - 0.12, 2.43, 3.62, "dark", 0.01)
    for i in range(5):
        box(74.75, 75.95, front - 0.16, front, 1.0 + i * 0.16, 1.09 + i * 0.16, "dark", 0.01)
    box(74.62, 76.08, front - 0.1, front, 0.88, 1.9, "girder", 0.03)
    box(76.35, 77.1, front - 0.12, front, 0.1, 1.95, "trim", 0.03)
    box(76.43, 77.02, front - 0.15, front, 0.18, 1.87, "engine", 0.03)
    for x in (74.32, 77.18):
        for z in each(-0.3, 4.2, 0.3):
            ball((x, front - 0.06, z), 0.045, "tyre")
    ball((76.7, front - 0.2, 2.12), 0.09, "tail")
    lamp_light((76.7, front - 0.6, 2.1), 0xff3020, 30, 0.1)
    lamp_light((75.8, front - 0.9, 3.0), 0xff6a20, 150, 0.4)
    sign("MOTHER KNOWS\nFREIGHT", 74.25, front - 0.45, 4.72, 0.29, "trim", "gold", 0.13)
    for x in (74.5, 77.0):
        tube((x, front - 0.3, 4.45), (x, front - 0.3, 4.8), 0.03, "dark", sides=8)

    # Her face, on the boiler.
    cx, cz, fy = 80.6, 2.9, front - 0.12
    tube((cx, fy + 0.5, cz), (cx, fy, cz), 1.2, "gold", sides=56, bevel=0.05)
    tube((cx, fy + 0.4, cz), (cx, fy - 0.05, cz), 1.07, "ink", sides=56, bevel=0.04)
    for way in (-1, 1):
        n = 8
        arc = [(cx + way * 0.42 + 0.21 * math.cos(math.pi * i / n), fy - 0.09, cz + 0.2 + 0.24 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for a, b in zip(arc, arc[1:]):
            tube(a, b, 0.055, "pink", sides=8)
            ball(b, 0.055, "pink")
        blob((cx + way * 0.68, fy - 0.07, cz - 0.1), (0.14, 0.02, 0.08), "scan")
    n = 14
    arc = [(cx + 0.55 * math.cos(math.pi * (1 + i / n)), fy - 0.09, cz - 0.12 + 0.48 * math.sin(math.pi * (1 + i / n))) for i in range(n + 1)]
    for a, b in zip(arc, arc[1:]):
        tube(a, b, 0.065, "pink", sides=8)
        ball(b, 0.065, "pink")
    ball(arc[0], 0.065, "pink")
    lamp_light((cx, fy - 0.9, cz), 0xff6f9c, 110, 0.5)

    tube((79.0, y, 4.0), (79.0, y, 4.75), 0.45, "gold", 0.4, sides=28, bevel=0.03)
    ball((79.0, y, 4.75), 0.4, "gold", 0.6)
    tube((83.3, y, 3.9), (83.3, y, 5.6), 0.42, "engine", 0.56, sides=28)
    tube((83.3, y, 5.5), (83.3, y, 5.75), 0.68, "trim", 0.62, sides=28, bevel=0.03)
    tube((83.3, y, 5.74), (83.3, y, 5.77), 0.45, "furnace", sides=24)
    lamp_light((83.3, y - 0.6, 6.1), 0xff7a30, 80, 0.2)
    for x in (78.0, 82.1, 84.5):
        tube((x, y - 0.8, 3.7), (x, y - 0.8, 4.75), 0.05, "dark")
        flood(x, y - 1.1, 4.85, (x + (0.7 if x < 81 else -0.7), 0.0, ARENA_Z), 1300, 48)
    for x in (77.75, 82.7):
        ball((x, front - 0.25, 1.62), 0.11, "tail")
        lamp_light((x, front - 0.7, 1.8), 0xff3020, 40, 0.1)


def track():
    box(-1, LENGTH_M + 1, -1.7, 2.3, -2.4, -2.12, "bed", 0)
    for y in (-0.86, 1.22):
        box(-1, LENGTH_M + 1, y - 0.05, y + 0.05, -2.14, RAIL_Z, "tyre", 0.01)
        box(-1, LENGTH_M + 1, y - 0.12, y + 0.12, -2.16, -2.1, "rust", 0.01)


def sun(direction, color, watts, softness=0.03):
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = watts
    data.color = color
    data.angle = softness
    obj = bpy.data.objects.new("sun", data)
    obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(obj)


def dusk(sky=0.36, cold=1.5, afterglow=2.4):
    """Blue from the sky in front, the last orange from low behind the train."""
    world = bpy.data.worlds.new("dusk")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (0.20, 0.23, 0.46, 1)
    back.inputs[1].default_value = sky
    bpy.context.scene.world = world
    sun((0.55, 0.62, -0.75), (0.60, 0.68, 1.0), cold)
    sun((-0.75, -0.42, -0.34), (1.0, 0.42, 0.26), afterglow)


def level():
    train_palette()
    brake_van()
    tankers()
    open_wagon()
    container_stack()
    cattle_wagon()
    detached_house()
    quiet_coach()
    sorting_wagon()
    arena()
    wagons = (VAN, TANKERS, OPEN, STACK, CATTLE, HOUSE, DINER, SORTING, ARENA)
    for (_, a), (b, _) in zip(wagons, wagons[1:]):
        coupling(a, b, platform=any(f[0] == a and f[1] == b for f in FLOORS))
    track()
    dusk()
    return dict(width_px=LENGTH_M * PX_PER_M, height_px=HEIGHT_PX, ground_px=GROUND_PX, pitch=PITCH)


FAR_W_PX, FAR_H_PX, FAR_GROUND_PX = 1600, 260, 238
FAR_W = FAR_W_PX / PX_PER_M


def lattice_noise(seed):
    table = np.random.default_rng(seed).random((256, 256))

    def at(u, v, period):
        """Value noise that repeats after `period` cells of u."""
        iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - iu, v - iv
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)

        def cell(a, b):
            return table[(iu + a) % period % 256, (iv + b) % 256]
        return (cell(0, 0) * (1 - fu) + cell(1, 0) * fu) * (1 - fv) + (cell(0, 1) * (1 - fu) + cell(1, 1) * fu) * fv
    return at


def fractal(x, y, seed, cells, ridged, octaves=6):
    total, size = np.zeros(np.broadcast(x, y).shape), 1.0
    for octave in range(octaves):
        period = cells * 2 ** octave
        n = lattice_noise(seed + octave)(x / FAR_W * period, y / FAR_W * period, period)
        total += size * (1 - np.abs(2 * n - 1) if ridged else n)
        size *= 0.52
    return total / 2.04


def swell(x, *peaks):
    """Bumps of (centre, half width, height) along x that wrap round the loop."""
    total = np.zeros(np.shape(x))
    for centre, half, height in peaks:
        off = np.abs((np.asarray(x) - centre + FAR_W / 2) % FAR_W - FAR_W / 2)
        total = total + height * np.clip(1 - (off / half) ** 2, 0, 1) ** 1.5
    return total


def far_range(x, y):
    t = (y - 15) / 6
    crest = 1.45 + swell(x, (4.5, 5.5, 1.45), (12.6, 4.0, 0.75), (20.5, 5.5, 1.85), (28.8, 5.0, 1.3))
    return -0.9 + np.clip(t, 0, 1) ** 0.75 * crest * (0.1 + 1.45 * fractal(x, y, 3, 9, True) ** 1.35)


def middle_range(x, y):
    t = np.clip((y - 9) / 4, 0, 1)
    crest = 0.65 + swell(x, (0.5, 5.0, 1.25), (9.3, 3.6, 0.6), (25.4, 5.5, 1.35))
    return -0.7 + t * crest * (0.2 + 1.15 * fractal(x, y, 21, 11, True))


def valley(x, y):
    t = np.clip((y - 1) / 7, 0, 1)
    sides = 0.35 + swell(x, (5.0, 7.0, 0.8), (28.0, 7.5, 0.95))
    return -0.45 + t * sides * 1.15 + 0.22 * t * fractal(x, y, 40, 10, False)


def slope_material(name, bare, lying, hold):
    """Snow where the ground is flat enough to hold it, bare rock where it isn't."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    g = Graph(mat.node_tree)
    bsdf = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.95
    split = g.add("ShaderNodeSeparateXYZ")
    g.link(g.add("ShaderNodeNewGeometry").outputs["Normal"], split.inputs[0])
    fac = g.math("MULTIPLY", g.math("SUBTRACT", split.outputs[2], hold, clamp=True), 5.0, clamp=True)
    g.link(g.mix(fac, srgb(bare), srgb(lying)), bsdf.inputs["Base Color"])
    MATS[name] = mat


def flat_material(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = srgb(color)
    bsdf.inputs["Roughness"].default_value = 0.95
    MATS[name] = mat


def land(height, y0, y1, rows, mat):
    margin = 5.0
    columns = 1100
    x = np.linspace(-margin, FAR_W + margin, columns)
    y = np.linspace(y0, y1, rows)
    gx, gy = np.meshgrid(x, y)
    verts = np.stack([gx, gy, height(gx, gy)], -1).reshape(-1, 3).tolist()
    polys = [(j * columns + i, j * columns + i + 1, (j + 1) * columns + i + 1, (j + 1) * columns + i)
             for j in range(rows - 1) for i in range(columns - 1)]
    mesh("land", verts, polys, mat, smooth=True)


def laps(x, reach=3.0):
    """x, and x one loop away if that is close enough to an edge to show or cast a shadow."""
    return [v for v in (x - FAR_W, x, x + FAR_W) if -reach < v < FAR_W + reach]


def pine_meshes(tone):
    kinds = []
    for tiers, wide in ((3, 0.34), (4, 0.28), (3, 0.27)):
        shape = bmesh.new()
        for i in range(tiers):
            low, r = 0.12 + 0.72 * i / tiers, wide * (1 - i / (tiers + 0.6))
            for lift, scale, slot in ((0, 1, 0), (0.05, 0.8, 1)):
                rim = [shape.verts.new((r * scale * math.cos(k / 8 * math.tau), r * scale * math.sin(k / 8 * math.tau),
                                        low + lift + 0.025 * (k % 2))) for k in range(8)]
                tip = shape.verts.new((0, 0, low + lift + 0.98 / tiers))
                for k in range(8):
                    if slot == 0 or k % 3:
                        shape.faces.new((rim[k], rim[(k + 1) % 8], tip)).material_index = slot
        data = bpy.data.meshes.new("pine")
        shape.to_mesh(data)
        shape.free()
        data.materials.append(MATS[f"{tone} pine"])
        data.materials.append(MATS[f"{tone} snow"])
        kinds.append(data)
    return kinds


def forest(height, count, y0, y1, size, tone, thick, clear=()):
    """thick(x, y) is the chance that a pine grows there. clear lists (x0, x1, y) in front of which none may."""
    kinds = pine_meshes(tone)
    for _ in range(count):
        x, y = rng.uniform(0, FAR_W), rng.uniform(y0, y1)
        if rng.random() > thick(x, y) or any(a < x < b and y < front for a, b, front in clear):
            continue
        tall, turn, kind = size * rng.uniform(0.65, 1.25), rng.uniform(0, 6), rng.choice(kinds)
        for lap in laps(x):
            obj = bpy.data.objects.new("pine", kind)
            obj.location = (lap, y, float(height(np.array(lap), np.array(y))) - 0.04 * tall)
            obj.scale = (tall, tall, tall)
            obj.rotation_euler = (0, 0, turn)
            bpy.context.scene.collection.objects.link(obj)


def chalet(x, y, w, h, lit=2):
    z = float(valley(np.array(x), np.array(y))) - 0.05
    for lap in laps(x):
        box(lap, lap + w, y, y + 0.4, z, z + h, "far wall", 0)
        mid = lap + w / 2
        gable = [(lap - 0.05, z + h - 0.02), (lap + w + 0.05, z + h - 0.02), (mid, z + h + w * 0.42)]
        verts = [(a, b, c) for b in (y - 0.05, y + 0.42) for a, c in gable]
        mesh("roof", verts, [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4)], "near snow")
        mesh("gable", [(lap, y - 0.055, z + h - 0.03), (lap + w, y - 0.055, z + h - 0.03), (mid, y - 0.055, z + h + w * 0.42 - 0.07)],
             [(0, 1, 2)], "far wall")
        for i in range(lit):
            wx = lap + w * (i + 0.5) / lit - 0.03
            box(wx, wx + 0.06, y - 0.02, y, z + h * 0.42, z + h * 0.42 + 0.08, "dot", 0)
        lamp_light((mid, y - 0.18, z + h * 0.4), 0xffa850, 1.1, 0.05)


def village(x, y, church):
    for i, (dx, dy, w, h) in enumerate(((0, 0, 0.34, 0.2), (0.45, 0.25, 0.3, 0.26), (0.85, -0.2, 0.4, 0.2), (1.35, 0.1, 0.3, 0.24),
                                        (1.75, 0.45, 0.36, 0.2), (-0.5, 0.4, 0.32, 0.22), (2.2, -0.05, 0.3, 0.2), (0.3, 0.9, 0.3, 0.2),
                                        (1.1, 0.8, 0.34, 0.22))):
        chalet(x + dx, y + dy, w, h, 2 + i % 2)
    if church:
        cx, cy = x + 1.12, y + 0.5
        z = float(valley(np.array(cx), np.array(cy)))
        for lap in laps(cx):
            box(lap, lap + 0.18, cy, cy + 0.18, z - 0.05, z + 0.62, "far wall", 0)
            tube((lap + 0.09, cy + 0.09, z + 0.6), (lap + 0.09, cy + 0.09, z + 1.05), 0.15, "near snow", 0.004, sides=4)
            box(lap + 0.065, lap + 0.115, cy - 0.01, cy, z + 0.42, z + 0.52, "dot", 0)


VIADUCT = (11.2, 21.6, 3.6, 1.0)


def viaduct():
    x0, x1, y, top = VIADUCT
    bays, n = 9, 10
    w = (x1 - x0) / bays
    verts, polys = [], []
    for b in range(bays):
        a = x0 + b * w
        pier, base = 0.13, -0.9
        span = w - 2 * pier
        outline = [(a + pier, base)]
        outline += [(a + w / 2 - span / 2 * math.cos(math.pi * i / n), top - 0.2 - span / 2 + span / 2 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        outline += [(a + w - pier, base)]
        for i, (edge, pz) in enumerate(outline):
            verts += [(edge, y, pz), (edge, y, top), (edge, y + 0.45, pz), (edge, y + 0.45, top)]
            if i:
                k = len(verts) - 8
                polys += [(k, k + 4, k + 5, k + 1), (k, k + 2, k + 6, k + 4)]
        box(a - pier, a + pier, y - 0.05, y + 0.5, base, top, "far stone", 0.01)
    mesh("arches", verts, polys, "far stone")
    box(x1 - 0.13, x1 + 0.13, y - 0.05, y + 0.5, -0.9, top, "far stone", 0.01)
    box(x0 - 2.5, x1 + 2.5, y - 0.07, y + 0.52, top, top + 0.09, "far stone", 0.01)
    box(x0 - 2.5, x1 + 2.5, y - 0.08, y + 0.0, top + 0.09, top + 0.125, "near snow", 0.01)
    for x in each(x0, x1, 2 * w):
        tube((x, y + 0.02, top + 0.1), (x, y + 0.02, top + 0.36), 0.012, "far iron", sides=5)
        ball((x, y + 0.02, top + 0.37), 0.035, "dot")
        lamp_light((x, y - 0.12, top + 0.33), 0x3a8fff, 2.9, 0.04)


def cable_car():
    stops = [(23.2, 5.2, 0.95), (26.4, 7.2, 2.25), (29.6, 10.6, 3.2)]
    for x, y, z in stops:
        foot = float((valley if y < 8.8 else middle_range)(np.array(x), np.array(y))) - 0.1
        for way in (-1, 1):
            tube((x + way * 0.08 * (z - foot), y, foot), (x, y, z), 0.022, "far iron", sides=5)
        for dz in (0.35, 0.75, 1.15):
            tube((x - dz * 0.08, y, z - dz), (x + dz * 0.08, y, z - dz), 0.014, "far iron", sides=5)
        box(x - 0.16, x + 0.16, y - 0.04, y + 0.04, z - 0.02, z + 0.03, "far iron", 0)
        ball((x, y - 0.05, z + 0.07), 0.035, "beacon")
    for (ax, ay, az), (bx, by, bz) in zip(stops, stops[1:]):
        n = 12
        line = [(ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t - 0.7 * t * (1 - t)) for t in (i / n for i in range(n + 1))]
        for a, b in zip(line, line[1:]):
            tube(a, b, 0.011, "far iron", sides=5)
        x, y, z = line[5]
        tube((x, y, z), (x, y, z - 0.16), 0.012, "far iron", sides=5)
        box(x - 0.17, x + 0.17, y - 0.1, y + 0.1, z - 0.42, z - 0.16, "far red", 0.03)
        box(x - 0.13, x + 0.13, y - 0.115, y - 0.1, z - 0.31, z - 0.21, "dot", 0)
        box(x - 0.18, x + 0.18, y - 0.1, y + 0.1, z - 0.165, z - 0.13, "near snow", 0.01)


def far():
    slope_material("far slope", 0x545f80, 0xa4b4d6, 0.46)
    slope_material("middle slope", 0x364360, 0x7f92b8, 0.66)
    slope_material("near slope", 0x3d4a64, 0x7f92b6, 0.5)
    for name, color in (("middle pine", 0x35475c), ("middle snow", 0x7488a8), ("near pine", 0x25384a), ("near snow", 0x8a9dc2),
                        ("far wall", 0x57505c), ("far stone", 0x646a82), ("far iron", 0x2c3348), ("far red", 0x9a4048), ("far ice", 0x6f8fb4)):
        flat_material(name, color)
    glow("dot", 0x3f92ff, 5)
    glow("beacon", 0xff4030, 9)
    land(far_range, 14.5, 22, 190, "far slope")
    land(middle_range, 8.6, 13.4, 110, "middle slope")
    land(valley, -2.5, 8.8, 110, "near slope")
    box(-6, FAR_W + 6, -3, 2.6, -0.6, -0.42, "far ice", 0)
    open_ground = [(3.2, 7.2, 4.9), (26.2, 30.0, 4.6), (VIADUCT[0] - 1, VIADUCT[1] + 1, VIADUCT[2] + 0.6)]
    forest(middle_range, 1500, 9.3, 11.4, 0.36, "middle", lambda x, y: 0.25 + 0.75 * float(fractal(np.array(x), np.array(y), 60, 8, False)) ** 1.5)
    forest(valley, 1500, 3.0, 8.6, 0.55, "near",
           lambda x, y: min(1, 2.4 * float(fractal(np.array(x), np.array(y), 70, 10, False)) - 0.55), open_ground)
    forest(valley, 330, -0.6, 1.6, 0.62, "near", lambda x, y: float(np.clip(swell(x, (0, 9.5, 1.6), (16.4, 3.0, 0.7)), 0, 1)))
    village(3.8, 4.4, church=True)
    village(26.9, 4.1, church=False)
    viaduct()
    cable_car()
    dusk(0.36, 0.35, 0.7)
    sun((0.86, 0.34, -0.26), (1.0, 0.42, 0.24), 3.4)
    return dict(width_px=FAR_W_PX, height_px=FAR_H_PX, ground_px=FAR_GROUND_PX, pitch=math.radians(4))


def px(x):
    return round(x * PX_PER_M)


TERRAIN = dict(
    width=px(LENGTH_M), height=HEIGHT_PX,
    floors=[[px(a), px(b), screen_y(z), screen_y(z)] for a, b, z in FLOORS],
    ledges=[[px(a), px(b), screen_y(z, y)] for a, b, z, y in LEDGES],
    spots=[],
    areas=[dict(x0=px(a), x1=px(b), name=name) for a, b, name in AREAS],
)


def surface(x, z):
    """The row to stand on at x: the ledge at that height if there is one, else the floor."""
    for a, b, top, y in LEDGES:
        if a <= x <= b and top == z:
            return screen_y(top, y)
    return screen_y(next(top for a, b, top in FLOORS if a <= x <= b and top == z))


TERRAIN["spots"] = [dict(kind=kind, x=px(x), y=surface(x, z), **({"note": note} if note else {})) for kind, x, z, note in SPOTS]
run({"train": level, "train_far": far}, TERRAIN)
