"""Level 3: a jungle clearing, a temple that is a data centre, a gorge, a treasury of graphics cards and an idol."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *  # noqa: E402,F403
from mathutils import noise  # noqa: E402

LENGTH_M = 67
HEIGHT_PX_TEMPLE = 760
ROW_ZERO = 470
CRYPT = -4.4
ROOF = 5.0

# Lowest solid ground, x and z in metres. The gorge between the two runs is deadly.
WEST = [(0, 0), (9, 0), (14.5, CRYPT), (26, CRYPT), (31.5, 0), (32.6, 0)]
EAST = [(43.2, 0), (45, 0), (50.5, CRYPT), (LENGTH_M, CRYPT)]

# name: (x0, x1, top, y of the front edge)
LEDGES = {
    "drone": (4.1, 6.3, 1.35, 0.55),
    "branch_low": (6.7, 8.9, 2.6, 0.2),
    "branch_mid": (4.5, 6.6, 3.8, 0.2),
    "treehouse": (6.9, 9.5, ROOF, 0.2),
    "vine_bridge": (9.6, 11.9, ROOF, 0.2),
    "gate_path": (11.1, 20.4, 0, FLOOR_NEAR),
    "gate_top": (11.9, 20.4, 4.8, 0.9),
    "hall_floor": (21.9, 29.4, 0, FLOOR_NEAR),
    "crypt_rack": (22.3, 23.9, -2.95, -0.1),
    "crypt_bracket": (20.5, 21.8, -1.5, -0.1),
    "fallen_column": (21.4, 23.4, 1.3, 0.1),
    "switch_tray": (24.2, 26.0, 2.55, 0.1),
    "cable_drum": (22.95, 24.15, 3.8, 0.1),
    "roof_west": (20.4, 22.9, ROOF, FLOOR_NEAR),
    "roof_mid": (24.5, 28.2, ROOF, FLOOR_NEAR),
    "roof_east": (29.6, 32.2, 4.4, FLOOR_NEAR),
    "bridge_west": (33.4, 37.3, 3.6, 0.0),
    "bridge_east": (38.8, 42.2, 3.6, 0.0),
    "stone_west": (34.1, 35.7, -0.6, -0.75),
    "stone_mid": (37.3, 38.9, 0.3, -0.75),
    "stone_east": (40.4, 41.8, -0.5, -0.75),
    "balcony": (43.0, 46.3, 3.6, 0.3),
    "chandelier": (47.6, 49.3, 2.0, 0.0),
    "gallery": (46.7, 50.6, 0, 0.0),
    "relic_shelf": (51.4, 52.9, -1.3, 0.0),
    "arena_step": (55.0, 56.4, -2.7, 0.0),
}


def spline(points, detail=6):
    pts = [Vector(p) for p in points]
    if len(pts) < 3:
        return pts
    pts = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    out = []
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
        for i in range(detail):
            t = i / detail
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [*out, pts[-2]]


def sweep(points, r0, r1, mat, sides=8, detail=6):
    path = spline(points, detail)
    side = Vector((0.31, 0.83, 0.47))
    verts, polys = [], []
    for i, p in enumerate(path):
        ahead = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        side = (side - ahead * side.dot(ahead)).normalized()
        other = ahead.cross(side)
        r = r0 + (r1 - r0) * i / (len(path) - 1)
        for k in range(sides):
            t = k / sides * math.tau
            verts.append(p + (side * math.cos(t) + other * math.sin(t)) * r)
        if i:
            a, b = (i - 1) * sides, i * sides
            polys += [(a + k, a + (k + 1) % sides, b + (k + 1) % sides, b + k) for k in range(sides)]
    polys += [tuple(reversed(range(sides))), tuple(range(len(verts) - sides, len(verts)))]
    return mesh("sweep", verts, polys, mat, smooth=True)


def ring(x, y, z, radius, thick, mat, start=0.0, end=math.tau, n=20):
    turns = [start + (end - start) * i / n for i in range(n + 1)]
    return sweep([(x + radius * math.cos(t), y, z + radius * math.sin(t)) for t in turns], thick, thick, mat, 8, 2)


SPHERES = {}


def ball(center, radius, mat, squash=1.0):
    """kit.ball calls an operator, which gets slower with every object in the scene. This shares one mesh a material."""
    if mat not in SPHERES:
        across, down = 28, 14
        verts = [(math.sin(math.pi * j / down) * math.cos(math.tau * i / across),
                  math.sin(math.pi * j / down) * math.sin(math.tau * i / across), math.cos(math.pi * j / down))
                 for j in range(1, down) for i in range(across)]
        polys = [((j + 1) * across + i, (j + 1) * across + (i + 1) % across, j * across + (i + 1) % across, j * across + i)
                 for j in range(down - 2) for i in range(across)]
        top, low = len(verts), len(verts) + 1
        verts += [(0, 0, 1), (0, 0, -1)]
        last = (down - 2) * across
        polys += [(top, i, (i + 1) % across) for i in range(across)]
        polys += [(low, last + (i + 1) % across, last + i) for i in range(across)]
        obj = mesh("ball", verts, polys, mat)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        SPHERES[mat] = obj.data
    else:
        obj = bpy.data.objects.new("ball", SPHERES[mat])
        bpy.context.scene.collection.objects.link(obj)
    obj.location, obj.scale = center, (radius, radius, radius * squash)
    return obj


def fuse(parts):
    """One object from many, without their modifiers."""
    verts, polys, slots, mats = [], [], [], []
    for obj in parts:
        place, n = obj.matrix_basis, len(verts)
        verts += [place @ v.co for v in obj.data.vertices]
        mat = obj.data.materials[0].name
        if mat not in mats:
            mats.append(mat)
        polys += [tuple(n + i for i in poly.vertices) for poly in obj.data.polygons]
        slots += [mats.index(mat)] * len(obj.data.polygons)
        bpy.data.objects.remove(obj)
    whole = mesh("fused", verts, polys, mats[0])
    for mat in mats[1:]:
        whole.data.materials.append(MATS[mat])
    whole.data.polygons.foreach_set("material_index", slots)
    return whole


def blob(x, y, z, rx, ry, rz, mat="stone"):
    obj = ball((x, y, z), 1, mat)
    obj.scale = (rx, ry, rz)
    return obj


def carve(parts, mat, voxel=0.06, soften=3, bores=()):
    """Fuse overlapping parts into one worn sculpture. bores: (x, z, radius) holes along y."""
    obj = fuse(parts)
    obj.data.materials.clear()
    obj.data.materials.append(MATS[mat])
    melt = obj.modifiers.new("melt", "REMESH")
    melt.mode, melt.voxel_size, melt.use_smooth_shade = "VOXEL", voxel, True
    worn = obj.modifiers.new("worn", "SMOOTH")
    worn.iterations = soften
    for x, z, radius in bores:
        cutter = tube((x, -20, z), (x, 40, z), radius, mat, sides=64)
        cutter.hide_render = True
        cut = obj.modifiers.new("bore", "BOOLEAN")
        cut.operation, cut.object, cut.solver = "DIFFERENCE", cutter, "FLOAT"
    return obj


class Leaves:
    """Many folded leaves in one mesh."""

    def __init__(self):
        self.verts, self.polys = [], []

    def add(self, base, along, length, width):
        base, along = Vector(base), Vector(along).normalized()
        across = along.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))).normalized()
        fold = along.cross(across) * width * 0.35
        n = len(self.verts)
        mid = base + along * length * 0.45
        self.verts += [base, mid + across * width / 2 + fold, base + along * length, mid - across * width / 2 + fold]
        self.polys += [(n, n + 1, n + 2), (n, n + 2, n + 3)]

    def build(self, mat):
        return mesh("leaves", self.verts, self.polys, mat)


def stamp(source, loc, scale=1.0, turn=0.0, mat=None, tilt=0.0, roll=0.0):
    obj = bpy.data.objects.new(source.name, source.data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location, obj.scale = loc, (scale,) * 3 if isinstance(scale, (int, float)) else scale
    obj.rotation_euler = (tilt, roll, turn)
    if mat:
        obj.material_slots[0].link = "OBJECT"
        obj.material_slots[0].material = MATS[mat]
    return obj


LIBRARY = {}


def library(name, make, variants=3):
    """Models built once, far out of the picture, and stamped from there."""
    if name not in LIBRARY:
        LIBRARY[name] = [make() for _ in range(variants)]
        for obj in LIBRARY[name]:
            obj.hide_render = True
    return rng.choice(LIBRARY[name])


def fern_model():
    leaves = Leaves()
    for i in range(11):
        turn = i / 11 * math.tau + rng.uniform(-.2, .2)
        out = Vector((math.cos(turn), math.sin(turn), 0))
        rise, reach = rng.uniform(0.7, 1.15), rng.uniform(0.7, 1.0)
        spine = [out * (reach * t) + Vector((0, 0, rise * math.sin(t * 2.3) * 0.85)) for t in (k / 11 for k in range(12))]
        side = out.cross(Vector((0, 0, 1)))
        for k in range(1, 12):
            ahead = spine[k] - spine[k - 1]
            size = 0.3 * math.sin(math.pi * (0.12 + 0.84 * k / 12))
            for s in (-1, 1):
                leaves.add(spine[k - 1], side * s + ahead.normalized() * 0.7, size, 0.1)
    return leaves.build("leaf")


def broadleaf_model():
    verts, polys = [], []
    for i in range(7):
        turn = i / 7 * math.tau + rng.uniform(-.3, .3)
        out = Vector((math.cos(turn), math.sin(turn), 0))
        side = out.cross(Vector((0, 0, 1)))
        rise, reach = rng.uniform(0.9, 1.6), rng.uniform(0.7, 1.2)
        base = len(verts)
        for k in range(9):
            t = k / 8
            p = out * reach * t ** 1.2 + Vector((0, 0, rise * math.sin(t * 2.2)))
            w = 0.26 * math.sin(math.pi * min(1, max(0, t * 1.02 - 0.05)) ** 0.8) + 0.015
            verts += [p + side * w + Vector((0, 0, w * 0.4)), p, p - side * w + Vector((0, 0, w * 0.4))]
            if k:
                a = base + (k - 1) * 3
                polys += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    return mesh("broadleaf", verts, polys, "leaf")


def far_clump_model():
    return clump_model(1100, 0.55)


def clump_model(n=420, size=1.0):
    leaves = Leaves()
    for _ in range(n):
        out = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0.15, 0.8))).normalized()
        shell = rng.uniform(0.62, 1.0)
        droop = out + Vector((rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(-.9, .2)))
        leaves.add(out * shell, droop, size * rng.uniform(0.24, 0.42), size * rng.uniform(0.13, 0.2))
    return leaves.build("leaf")


GREENS = ("leaf", "leaf_blue", "leaf_lime", "leaf_dark")


def fern(x, y, z, scale=1.0, mat=None):
    stamp(library("fern", fern_model), (x, y, z), scale, rng.uniform(0, 6), mat or rng.choice(GREENS))


def broadleaf(x, y, z, scale=1.0, mat=None):
    stamp(library("broadleaf", broadleaf_model), (x, y, z), scale, rng.uniform(0, 6), mat or rng.choice(GREENS[:2]))


def canopy(x, y, z, width, height, n, mats=("leaf_dark", "leaf", "leaf_blue")):
    for _ in range(n):
        t, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
        dx, dz = math.cos(t) * r, math.sin(t) * r
        s = rng.uniform(0.65, 1.15)
        mat = mats[0] if dz < -0.2 else rng.choice(mats[1:])
        stamp(library("clump", clump_model, 4), (x + dx * width, y + rng.uniform(-.7, .7), z + dz * height),
              (s, s, s * 0.72), rng.uniform(0, 6), mat)


def ivy(x0, x1, z0, z1, y, density=26, mat="leaf", cover=0.05):
    leaves = Leaves()
    for _ in range(int((x1 - x0) * (z1 - z0) * density)):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        hang = (z - z0) / (z1 - z0)
        if noise.noise(Vector((x * 0.9, y, z * 0.55))) + hang * 0.5 - 0.3 > cover:
            leaves.add((x, y - rng.uniform(0, .12), z), (rng.uniform(-.6, .6), -0.5, -1), rng.uniform(.13, .22), rng.uniform(.1, .16))
    if leaves.verts:
        leaves.build(mat)


def vine(x, y, top, bottom, mat="leaf", lean=0.0, thick=0.035):
    n = max(3, int((top - bottom) / 0.6))
    points = [(x + lean * i / n + rng.uniform(-.07, .07), y + rng.uniform(-.05, .05), top + (bottom - top) * i / n) for i in range(n + 1)]
    sweep(points, thick, thick * 0.6, "vine", 6, 4)
    leaves = Leaves()
    for p in spline(points, 5):
        for _ in range(2):
            leaves.add(p, (rng.uniform(-1, 1), rng.uniform(-1, .3), rng.uniform(-1, .1)), rng.uniform(.13, .24), .12)
    leaves.build(mat)


def cable(x, y, top, bottom, mat, lean=0.0, thick=0.045, plug=True):
    """A network cable that hangs like a vine and ends in a plug with a link light."""
    n = max(3, int((top - bottom) / 0.7))
    points = [(x + lean * i / n + rng.uniform(-.08, .08), y + rng.uniform(-.05, .05), top + (bottom - top) * i / n) for i in range(n + 1)]
    sweep(points, thick, thick, mat, 8, 5)
    if plug:
        px, py, pz = points[-1]
        box(px - 0.08, px + 0.08, py - 0.07, py + 0.07, pz - 0.24, pz, "coping", 0.015)
        box(px - 0.05, px + 0.05, py - 0.085, py - 0.06, pz - 0.2, pz - 0.1, "dark", 0)
        box(px - 0.05, px - 0.005, py - 0.09, py - 0.06, pz - 0.075, pz - 0.03, "led_green", 0)


def root(points, r0, r1=0.03, mat="bark"):
    points = [Vector(p) + Vector((rng.uniform(-.06, .06), rng.uniform(-.04, .04), rng.uniform(-.06, .06))) for p in points]
    sweep(points, r0, r1, mat, 9, 5)


def moss_over(mat, amount, color=0x6f8a36):
    g = Graph(mat.node_tree)
    bsdf = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    base = bsdf.inputs["Base Color"].links[0].from_socket
    geo = g.add("ShaderNodeNewGeometry")
    split = g.add("ShaderNodeSeparateXYZ")
    g.link(geo.outputs["True Normal"], split.inputs[0])
    patch = g.add("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 1.1
    patch.inputs["Detail"].default_value = 8
    g.link(geo.outputs["Position"], patch.inputs["Vector"])
    level = g.math("ADD", g.math("MULTIPLY", split.outputs[2], 0.16), patch.outputs[0])
    cover = g.math("MULTIPLY", g.math("SUBTRACT", level, 0.72 - amount, clamp=True), 9, clamp=True)
    g.link(g.mix(cover, base, srgb(color)), bsdf.inputs["Base Color"])


def waterfall_material():
    mat = material("fall", 0x7fb8c8, "plain", 0.35, 0, 0)
    g = Graph(mat.node_tree)
    bsdf = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    geo = g.add("ShaderNodeNewGeometry")
    stretch = g.add("ShaderNodeVectorMath", operation="MULTIPLY")
    stretch.inputs[1].default_value = (5.5, 1.0, 0.45)
    g.link(geo.outputs["Position"], stretch.inputs[0])
    streak = g.add("ShaderNodeTexNoise")
    streak.inputs["Scale"].default_value = 1.0
    streak.inputs["Detail"].default_value = 6
    g.link(stretch.outputs[0], streak.inputs["Vector"])
    fac = g.math("MULTIPLY", g.math("SUBTRACT", streak.outputs[0], 0.36, clamp=True), 3.6, clamp=True)
    g.link(g.mix(fac, srgb(0x1d5a70), srgb(0xb4dfe6)), bsdf.inputs["Base Color"])


def strata_material():
    """Earth and rock in wavy layers."""
    mat = material("bedrock", 0x6a5238, "plain", 0.9, 0.5, 0.25)
    g = Graph(mat.node_tree)
    bsdf = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    base = bsdf.inputs["Base Color"].links[0].from_socket
    geo = g.add("ShaderNodeNewGeometry")
    stretch = g.add("ShaderNodeVectorMath", operation="MULTIPLY")
    stretch.inputs[1].default_value = (0.22, 0.2, 2.1)
    g.link(geo.outputs["Position"], stretch.inputs[0])
    layer = g.add("ShaderNodeTexNoise")
    layer.inputs["Scale"].default_value = 1.0
    layer.inputs["Detail"].default_value = 3
    g.link(stretch.outputs[0], layer.inputs["Vector"])
    pale = g.math("MULTIPLY", g.math("SUBTRACT", layer.outputs[0], 0.52, clamp=True), 7, clamp=True)
    deep = g.math("MULTIPLY", g.math("SUBTRACT", 0.44, layer.outputs[0], clamp=True), 7, clamp=True)
    g.link(g.mix(deep, g.mix(pale, base, srgb(0x927049)), srgb(0x44403f)), bsdf.inputs["Base Color"])
    moss_over(mat, 0.05)


def water_material():
    mat = material("water", 0x12383c, "plain", 0.1, 0, 0, scale=1.1)
    bump = next(n for n in mat.node_tree.nodes if n.type == "BUMP")
    bump.inputs["Strength"].default_value = 0.45


def materials():
    LIBRARY.clear()
    SPHERES.clear()
    for name, color, pattern, amount, second in (
            ("stone", 0x8c876f, "plain", 0.10, None), ("blockwork", 0x878069, "blocks", 0.09, 0x6f6c58),
            ("backwall", 0x5f6257, "blocks", 0.06, 0x4c5049), ("paving", 0x837c66, "plain", 0.05, None),
            ("carving", 0xa39a7c, "plain", 0.02, None), ("tread", 0x5d5a4b, "blocks", 0.05, 0x514f42), ("sculpture", 0x8f9079, "plain", 0.12, None),
            ("idol", 0x6f7d68, "plain", 0.11, None)):
        moss_over(material(name, color, pattern, 0.9, 0.55, 0.35, second=second), amount)
    strata_material()
    material("coping", 0xc6b98f, "plain", 0.85, 0.7, 0.22)
    material("soil", 0x5a4a2c, "plain", 0.95, 0.3, 0.3, scale=2)
    material("bark", 0x6b4e36, "plain", 0.95, 0.3, 0.4, scale=2)
    material("vine", 0x59702f, "plain", 0.9, 0, 0.2)
    material("leaf", 0x4f8a34, "plain", 0.65, 0, 0.12, scale=2)
    material("leaf_blue", 0x2f7a5c, "plain", 0.65, 0, 0.12, scale=2)
    material("grass", 0xb4d050, "plain", 0.7, 0, 0.05, scale=2)
    material("leaf_lime", 0x8aa83a, "plain", 0.65, 0, 0.12, scale=2)
    material("leaf_dark", 0x2c5a34, "plain", 0.7, 0, 0.2, scale=2)
    material("cable_blue", 0x2f6fc4, "plain", 0.45, 0, 0.1)
    material("cable_orange", 0xd8742a, "plain", 0.45, 0, 0.1)
    material("cable_green", 0x5f8a3a, "plain", 0.45, 0, 0.1)
    material("cable_grey", 0x8c9298, "plain", 0.45, 0, 0.1)
    material("rack", 0x2b3440, "plain", 0.5, 0.9, 0.15)
    material("unit", 0x485666, "plain", 0.45, 0.8, 0.2)
    material("jade", 0x3fa07c, "plain", 0.3, 0.7, 0.15)
    material("gold", 0xe0aa38, "plain", 0.32, 0.6, 0.12)
    material("board", 0x1f6b46, "plain", 0.5, 0.6, 0.1)
    material("canvas", 0xb8743a, "plain", 0.9, 0.3, 0.3)
    material("white", 0xcfd2cc, "plain", 0.5, 0.6, 0.35)
    material("bone", 0xc9bd9c, "plain", 0.8, 0.4, 0.3)
    material("glass", 0x142030, "plain", 0.08, 0, 0)
    material("void", 0x15130f, "plain", 1.0, 0, 0)
    material("banana", 0xd8b83a, "plain", 0.6, 0.3, 0.1)
    water_material()
    waterfall_material()
    glow("flame", 0xff9a30, 8)
    glow("ember", 0xff5a1a, 5)
    glow("led_green", 0x5cff7a, 5)
    glow("led_amber", 0xffb030, 5)
    glow("led_red", 0xff4030, 6)
    glow("screen", 0x7fe8ff, 2.5)
    glow("relic", 0xfff0a8, 4)


def paving(x0, x1, top, y0, y1):
    y = y0
    while y < y1 - 0.05:
        deep = min(rng.uniform(0.7, 1.05), y1 - y)
        x = x0
        while x < x1 - 0.02:
            w = min(rng.uniform(0.8, 1.7), x1 - x)
            w = x1 - x if x1 - x - w < 0.35 else w
            box(x + 0.012, x + w - 0.012, y + 0.012, y + deep - 0.012, top - 0.14, top - rng.uniform(0, 0.025), "paving", 0.03)
            x += w
        y += deep


def edge(x0, x1, top, front):
    """The pale coping that marks every stone the player can stand on."""
    x = x0
    while x < x1 - 0.02:
        w = min(rng.uniform(0.6, 1.2), x1 - x)
        w = x1 - x if x1 - x - w < 0.3 else w
        box(x + 0.012, x + w - 0.012, front - rng.uniform(0, 0.03), front + 0.42, top - 0.2, top + 0.01, "coping", 0.045)
        x += w


def tufts(x0, x1, top, front, chance=0.55):
    leaves = Leaves()
    x = x0 + rng.uniform(0, .5)
    while x < x1:
        if rng.random() < chance:
            for _ in range(rng.randint(8, 22)):
                leaves.add((x + rng.gauss(0, .14), front - .03, top - rng.uniform(.06, .22)), (rng.uniform(-.5, .5), -.35, -1), rng.uniform(.12, .28), .09)
        x += rng.uniform(.4, 1.3)
    if leaves.verts:
        leaves.build(rng.choice(("leaf", "leaf_lime")))


def walkway(x0, x1, top, front=FLOOR_NEAR, back=FLOOR_FAR, thick=0.5):
    box(x0, x1, front + 0.08, back, top - thick, top - 0.12, "stone", 0.03)
    paving(x0, x1, top, front + 0.42, back)
    edge(x0, x1, top, front)
    x = x0 + 0.12
    while x < x1 - 0.2:
        box(x, x + 0.2, front - 0.01, front + 0.2, top - 0.42, top - 0.22, "carving", 0.03)
        x += 0.42
    tufts(x0, x1, top, front)


def turf(x0, x1, top):
    """Trodden jungle floor with a bright lip of grass and old paving showing through."""
    y = FLOOR_NEAR
    box(x0, x1, y + 0.05, FLOOR_FAR, -0.5, top - 0.02, "soil", 0.05)
    x = x0
    while x < x1:
        w = min(rng.uniform(.5, 1.4), x1 - x)
        box(x, x + w, y - .02, y + rng.uniform(.3, .55), top - .1, top + .012, "grass", .03)
        x += w
    for _ in range(int((x1 - x0) * 1.5)):
        x, yy = rng.uniform(x0 + .2, x1 - 1), rng.uniform(-0.5, 2.6)
        box(x, x + rng.uniform(.5, .95), yy, yy + rng.uniform(.4, .7), top - .1, top + .015, "paving", .04)
    for mat, n, reach in (("grass", 110, .2), ("leaf", 55, .36)):
        leaves = Leaves()
        for _ in range(int((x1 - x0) * n)):
            x = rng.uniform(x0, x1)
            if rng.random() < .6:
                leaves.add((x, y + rng.uniform(-.02, .12), top - .02), (rng.uniform(-.5, .5), -.7, -rng.uniform(.4, 1.6)), rng.uniform(.6, 1.3) * reach, .07)
            else:
                leaves.add((x, y + rng.uniform(0, .4), top - .02), (rng.uniform(-.6, .6), -.2, 1), rng.uniform(.4, .8) * reach, .06)
        leaves.build(mat)


def named_walkway(name, back=FLOOR_FAR, thick=0.5):
    x0, x1, top, front = LEDGES[name]
    walkway(x0, x1, top, front, back, thick)


def stairs(x0, x1, z0, z1, deep=-8):
    n = max(2, round(abs(z1 - z0) / 0.31))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        z = z0 + (z1 - z0) * (i + 0.5) / n
        box(a, b, FLOOR_NEAR + 0.06, FLOOR_FAR, deep, z - 0.04, "tread", 0.02)
        box(a - 0.03, b + 0.03, FLOOR_NEAR, FLOOR_NEAR + 0.62, z - 0.17, z, "coping", 0.035)
    undercroft(x0, x1, z0, z1)


def undercroft(x0, x1, z0, z1):
    """What shows in the wall under a staircase: vents with machines behind them, glyphs and conduits."""
    y, drop = FLOOR_NEAR, z1 - z0
    for i, mat in enumerate(("cable_orange", "cable_grey", "cable_blue")):
        gap = 0.62 + i * 0.13
        sweep([(x0 + (x1 - x0) * t, y - 0.02, z0 + drop * t - gap) for t in (k / 8 for k in range(9))], 0.05, 0.05, mat, 8, 2)
    for k in range(1, 8, 2):
        x, z = x0 + (x1 - x0) * k / 8, z0 + drop * k / 8
        box(x - 0.06, x + 0.06, y - 0.1, y + 0.1, z - 1.0, z - 0.5, "girder", 0.02)
    z = -5.0
    while z < max(z0, z1) - 1.6:
        x = x0 + 0.25
        while x < x1 - 0.8:
            if min(z0 + drop * (x - x0) / (x1 - x0), z0 + drop * (x + 0.7 - x0) / (x1 - x0)) > z + 1.75:
                kind = rng.random()
                if kind < 0.34:
                    vent(x, z, 0.68, 0.6)
                elif kind < 0.72:
                    glyph(x + 0.04, y - 0.05, z, 0.6)
            x += 0.98
        z += 0.95


def vent(x, z, w, h):
    y = FLOOR_NEAR
    box(x, x + w, y - 0.08, y + 0.1, z, z + h, "stone", 0.04)
    box(x + 0.08, x + w - 0.08, y - 0.1, y, z + 0.08, z + h - 0.08, "void", 0)
    for i in range(3):
        for k in range(4):
            if rng.random() < 0.6:
                lx, lz = x + 0.13 + k * 0.13, z + 0.14 + i * 0.13
                box(lx, lx + 0.05, y - 0.115, y, lz, lz + 0.045, rng.choice(("led_green", "led_amber", "cyan")), 0)
    for i in range(4):
        lx = x + 0.1 + i * (w - 0.2) / 3
        tube((lx, y - 0.14, z + 0.06), (lx, y - 0.14, z + h - 0.06), 0.022, "dark", sides=6)
    lamp_light((x + w / 2, y - 0.4, z + h / 2), 0x50ffc0, 5, 0.1)


def arch_wall(x0, x1, y, deep, z0, z1, cx, half, spring, mat, trim="stone"):
    """A wall with one round-topped opening, framed by wedge stones."""
    box(x0, cx - half, y, y + deep, z0, z1, mat, 0.02)
    box(cx + half, x1, y, y + deep, z0, z1, mat, 0.02)
    n = 16
    verts, polys = [], []
    for i in range(n + 1):
        t = math.pi * (1 - i / n)
        x, z = cx + half * math.cos(t), spring + half * math.sin(t)
        verts += [(x, y, z), (x, y, z1), (x, y + deep, z), (x, y + deep, z1)]
        if i:
            a = (i - 1) * 4
            polys += [(a, a + 4, a + 5, a + 1), (a, a + 2, a + 6, a + 4), (a + 1, a + 5, a + 7, a + 3)]
    mesh("arch", verts, polys, mat)
    for i in range(9):
        t = math.pi * (i + 0.5) / 9
        r = half + 0.13
        cxx, czz = cx + r * math.cos(t), spring + r * math.sin(t)
        w = math.pi * r / 9 / 2 - 0.012
        box(cxx - w, cxx + w, y - 0.1, y + 0.2, czz - 0.16, czz + 0.16, trim, 0.03, math.pi / 2 - t)
    for side in (-1, 1):
        x = cx + side * (half + 0.12)
        box(x - 0.16, x + 0.16, y - 0.12, y + 0.2, spring - 0.16, spring + 0.02, trim, 0.03)


def glyph(x, y, z, s, mat="carving"):
    """A carved square whose old gods look a lot like interface icons."""
    box(x, x + s, y, y + 0.2, z, z + s, "stone", 0.04)
    cx, cz, f = x + s / 2, z + s / 2, y - 0.02
    kind = rng.randrange(6)
    if kind == 0:
        ring(cx, f, cz, s * 0.28, s * 0.055, mat, math.radians(125), math.radians(415))
        box(cx - s * 0.05, cx + s * 0.05, f - 0.04, f + 0.05, cz + s * 0.02, cz + s * 0.38, mat, 0.01)
    elif kind == 1:
        for r in (0.14, 0.26, 0.38):
            ring(cx, f, cz - s * 0.24, s * r, s * 0.045, mat, math.radians(40), math.radians(140), 10)
        ball((cx, f, cz - s * 0.24), s * 0.07, mat)
    elif kind == 2:
        for dx in (-0.2, 0.2):
            ring(cx + s * dx, f, cz + s * 0.13, s * 0.11, s * 0.045, mat, n=12)
        box(cx - s * 0.28, cx + s * 0.28, f - 0.03, f + 0.05, cz - s * 0.27, cz - s * 0.12, mat, 0.015)
    elif kind == 3:
        for r in (0.38, 0.24, 0.1):
            box(cx - s * r, cx + s * r, f - 0.07 * (0.5 - r), f + 0.05, cz - s * r, cz + s * r, mat if r != 0.24 else "stone", 0.02)
    elif kind == 4:
        box(cx - s * 0.05, cx + s * 0.05, f - 0.03, f + 0.05, cz - s * 0.36, cz + s * 0.3, mat, 0.01)
        for side, h in ((-1, 0.02), (1, -0.1)):
            sweep([(cx, f, cz + s * (h - 0.12)), (cx + side * s * 0.24, f, cz + s * h), (cx + side * s * 0.24, f, cz + s * (h + 0.16))], s * .045, s * .045, mat, 6, 3)
        ball((cx, f, cz + s * 0.34), s * 0.09, mat)
    else:
        points = [(cx + math.cos(t) * t * s * .032, f, cz + math.sin(t) * t * s * .032) for t in (i * 0.5 for i in range(24))]
        sweep(points, s * .05, s * .04, mat, 6, 2)


def frieze(x0, x1, y, z, s, gap=0.08):
    n = int((x1 - x0) / (s + gap))
    left = x0 + ((x1 - x0) - n * (s + gap) + gap) / 2
    for i in range(n):
        glyph(left + i * (s + gap), y, z, s)


def column(x, y, z0, z1, r, broken=False):
    box(x - r * 1.45, x + r * 1.45, y - r * 1.45, y + r * 1.45, z0, z0 + 0.28, "stone", 0.05)
    n = max(2, round((z1 - z0) / 0.75))
    for i in range(n):
        a, b = z0 + 0.28 + (z1 - z0 - 0.28) * i / n, z0 + 0.28 + (z1 - z0 - 0.28) * (i + 1) / n
        dx = rng.uniform(-.025, .025)
        tube((x + dx, y, a), (x + dx, y, b - 0.02), r * (1 if i % 2 else 1.06), "sculpture" if i % 2 else "stone", sides=14, bevel=0.035)
    if not broken:
        tube((x, y, z1 - 0.42), (x, y, z1 - 0.2), r * 1.1, "carving", r * 1.5, sides=14)
        box(x - r * 1.6, x + r * 1.6, y - r * 1.6, y + r * 1.6, z1 - 0.2, z1, "carving", 0.04)


def rack(x, z, y, w=0.95, h=2.1, dead=0.25):
    box(x, x + w, y, y + 0.8, z, z + h, "rack", 0.03)
    n = int((h - 0.2) / 0.235)
    for i in range(n):
        zz = z + 0.1 + i * 0.235
        box(x + 0.07, x + w - 0.07, y - 0.05, y + 0.1, zz + 0.02, zz + 0.215, "unit", 0.015)
        for k in range(4):
            box(x + 0.14 + k * 0.07, x + 0.17 + k * 0.07, y - 0.06, y, zz + 0.06, zz + 0.18, "rack", 0)
        if rng.random() > dead:
            for k in range(rng.randint(1, 4)):
                lx = x + w - 0.16 - k * 0.09
                box(lx, lx + 0.045, y - 0.08, y, zz + 0.09, zz + 0.145, rng.choice(("led_green", "led_green", "cyan", "led_amber")), 0)
    lamp_light((x + w / 2, y - 0.5, z + h * 0.6), 0x50ffc0, 16, 0.3)


def torch(x, y, z, watts=130, size=1.0):
    tube((x, y + 0.2, z - 0.35 * size), (x, y - 0.1, z), 0.05 * size, "dark", 0.07 * size, sides=8)
    tube((x, y - 0.12, z - 0.05), (x, y - 0.12, z + 0.14 * size), 0.08 * size, "dark", 0.17 * size, sides=12)
    blob(x, y - 0.12, z + 0.26 * size, 0.12 * size, 0.1 * size, 0.2 * size, "ember")
    blob(x + 0.02, y - 0.18, z + 0.34 * size, 0.075 * size, 0.08 * size, 0.24 * size, "flame")
    lamp_light((x, y - 0.55, z + 0.4 * size), 0xff8a35, watts, 0.18)


def crag(x0, x1, z0, z1, y, bulge, mat, step=0.16, seed=0.0, ragged=0.0):
    """A rough sheet of rock facing the player."""
    nx, nz = max(2, int((x1 - x0) / step)), max(2, int((z1 - z0) / step))
    verts, polys = [], []
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz
        left = x0 + ragged * noise.fractal(Vector((seed, 1.5, z * 0.7)), 0.7, 2.2, 5)
        right = x1 + ragged * noise.fractal(Vector((seed, 9.5, z * 0.7)), 0.7, 2.2, 5)
        for i in range(nx + 1):
            x = left + (right - left) * i / nx
            p = Vector((x * 0.75, seed, z * 1.0))
            cells = noise.voronoi(p)[0]
            out = (cells[1] - cells[0]) * 0.75 + 0.35 * noise.fractal(p * 1.7, 1.0, 2.0, 4) + 0.12 * math.sin(z * 7 + 2 * noise.noise(p))
            verts.append((x, y - bulge * min(1.0, max(-0.2, out)), z))
            if i and j:
                a = (j - 1) * (nx + 1) + i - 1
                polys.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh("crag", verts, polys, mat, smooth=True)


def lens_eye(x, y, z, r, light="led_red"):
    tube((x, y + 0.4, z), (x, y - r * 0.35, z), r, "dark", sides=32, bevel=0.03)
    tube((x, y, z), (x, y - r * 0.55, z), r * 0.84, "girder", sides=32, bevel=0.02)
    tube((x, y, z), (x, y - r * 0.62, z), r * 0.66, "dark", sides=32, bevel=0.02)
    blob(x, y - r * 0.5, z, r * 0.52, r * 0.34, r * 0.52, "glass")
    ball((x, y - r * 0.86, z), r * 0.17, light)
    blob(x - r * 0.2, y - r * 0.8, z + r * 0.22, r * 0.09, 0.02, r * 0.07, "screen")


def great_head(cx, y, z, s, turn=0.0):
    """A colossal stone head with camera lenses for eyes. s scales a head 1.64 wide and 2.05 tall."""
    def b(dx, dy, dz, rx, ry, rz):
        return blob(cx + dx * s, y + dy * s, z + dz * s, rx * s, ry * s, rz * s)

    def k(x0, x1, y0, y1, z0, z1, tilt=0.0):
        return box(cx + x0 * s, cx + x1 * s, y + y0 * s, y + y1 * s, z + z0 * s, z + z1 * s, "stone", 0, tilt)

    parts = [b(0, 0, 1.0, .78, .68, 1.0), b(0, -.08, .48, .7, .6, .48), b(0, .05, 1.55, .84, .74, .52),
             k(-.84, .84, -.72, .5, 1.34, 1.56), k(-.2, .2, -.78, 0, 1.4, 1.86),
             b(0, -.72, .84, .19, .22, .32), b(-.15, -.7, .68, .13, .15, .11), b(.15, -.7, .68, .13, .15, .11),
             b(0, -.66, .42, .38, .17, .085), b(0, -.63, .27, .34, .17, .095),
             b(-.44, -.45, .6, .26, .25, .28), b(.44, -.45, .6, .26, .25, .28),
             k(-.6, -.08, -.74, -.2, 1.2, 1.33, .16), k(.08, .6, -.74, -.2, 1.2, 1.33, -.16),
             k(-.96, -.74, -.25, .2, .55, 1.35), k(.74, .96, -.25, .2, .55, 1.35)]
    carve(parts, "sculpture", 0.035 * s, 3)
    for side in (-1, 1):
        lens_eye(cx + side * .34 * s, y - .56 * s, z + 1.0 * s, .21 * s)
        tube((cx + side * .86 * s, y - .34 * s, z + .62 * s), (cx + side * .86 * s, y, z + .62 * s), .13 * s, "jade", sides=20, bevel=.03)
    lamp_light((cx, y - 1.3 * s, z + 1.0 * s), 0xff4030, 26, 0.1)


def notice(text, x, y, z, size, board="timber", ink="coping", post=0.0):
    w, h = sign(text, x, y, z, size, board, ink)
    for px in (x + 0.12, x + w - 0.12):
        if post:
            tube((px, y + 0.12, z - post), (px, y + 0.12, z + h), 0.05, "timber", sides=8)
    return w, h


def tree(x, y, z, height, r, lean=0.0):
    top = (x + lean, y, z + height)
    sweep([(x, y, z - 0.2), (x + lean * 0.1 - 0.12, y, z + height * 0.3), (x + lean * 0.6 + 0.1, y, z + height * 0.65), top], r, r * 0.6, "bark", 14)
    for i in range(6):
        t = math.pi + (i + 0.5) / 6 * math.pi
        dx, dy = math.cos(t), math.sin(t) * 0.6
        root([(x + dx * r * .4, y + dy * r * .4, z + r * 2.8), (x + dx * r * 1.4, y + dy * r, z + r * .9), (x + dx * r * 3.2, y + dy * 1.6 * r, z + .02)], r * .42, .07)
    return top


def branch_ledge(name, trunk_x, y=1.6):
    """A bough sawn flat on top, planked like a delivery ramp."""
    x0, x1, top, front = LEDGES[name]
    root([(trunk_x, y + 0.5, top - 0.8), ((trunk_x + (x0 + x1) / 2) / 2, y, top - 0.4), (x0 if trunk_x > (x0 + x1) / 2 else x1, y - 0.4, top - 0.2)], 0.3, 0.13)
    planks(x0, x1, top, front)


def planks(x0, x1, top, front, back=None, mat="wood"):
    back = front + 1.1 if back is None else back
    x = x0
    while x < x1 - 0.05:
        w = min(rng.uniform(0.24, 0.34), x1 - x)
        dy = rng.uniform(-.05, .05)
        box(x + 0.012, x + w - 0.012, front + max(0, dy), back + dy, top - 0.1, top, mat, 0.02)
        x += w
    box(x0, x1, front - 0.02, front + 0.08, top - 0.16, top + 0.005, "coping", 0.02)
    tube((x0, front + 0.15, top - 0.18), (x1, front + 0.15, top - 0.18), 0.07, "timber", sides=8)
    tube((x0, back - 0.15, top - 0.18), (x1, back - 0.15, top - 0.18), 0.07, "timber", sides=8)


def rope_bridge(name, sag_ends=(True, True)):
    x0, x1, top, front = LEDGES[name]
    back = front + 1.0
    planks(x0, x1, top, front, back)
    n = max(3, int((x1 - x0) / 0.8))
    rail = [(x0 + (x1 - x0) * i / n, back, top + 1.0 - 0.42 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    sweep(rail, 0.035, 0.035, "rope", 6, 3)
    for x, y, z in rail:
        tube((x, y, top - 0.05), (x, y, z), 0.022, "rope", sides=5)
    under = [(x0 + (x1 - x0) * i / 6, front + 0.05, top - 0.2 - 0.3 * math.sin(math.pi * i / 6)) for i in range(7)]
    sweep(under, 0.04, 0.04, "rope", 6, 3)


def parcel(x, y, z, s, turn=0.0):
    box(x, x + s * 1.3, y, y + s, z, z + s, "wood", 0.02, turn)
    box(x + s * 0.55, x + s * 0.75, y - 0.015, y + s + 0.015, z - 0.01, z + s + 0.015, "coping", 0.01, turn)


def undergrowth(x0, x1, z, y0=1.9, y1=3.3, density=1.4):
    for _ in range(int((x1 - x0) * density)):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if rng.random() < 0.7:
            fern(x, y, z - 0.05, rng.uniform(0.55, 1.0))
        else:
            broadleaf(x, y, z - 0.05, rng.uniform(0.6, 0.95))


def crashed_drone():
    x0, x1, top, front = LEDGES["drone"]
    y0, y1 = front, front + 1.5
    box(x0, x1, y0, y1, 0.42, top - 0.1, "white", 0.14)
    box(x0 + 0.05, x1 - 0.05, y0 + 0.02, y1, top - 0.14, top, "coping", 0.05)
    box(x0 + 0.02, x1 - 0.02, y0 - 0.02, y0 + 0.2, 0.52, 0.66, "hazard", 0.02)
    box(x0 + 0.35, x1 - 0.35, y0 + 0.1, y1 - 0.1, 0.1, 0.5, "dark", 0.05)
    lens_eye(x0 + 0.4, y0 - 0.02, 1.0, 0.17, "led_red")
    sign("M.U.M.", x0 + 0.66, y0 + 0.05, 0.86, 0.24, None, "dark", 0.02)
    for i in range(3):
        box(x1 - 0.38 + i * 0.09, x1 - 0.34 + i * 0.09, y0 - 0.03, y0 + 0.1, 0.86, 1.14, "dark", 0)
    for ax, az, bx, bz in ((x0 + 0.2, 0.9, x0 - 1.0, 0.45), (x1 - 0.2, 1.0, x1 + 0.8, 1.75), (x0 + 0.5, 1.1, x0 - 0.35, 2.2)):
        deep = y1 + 0.35
        tube((ax, y1 - 0.2, az), (bx, deep, bz), 0.075, "girder", sides=10)
        tube((bx, deep, bz - 0.14), (bx, deep, bz + 0.16), 0.17, "dark", sides=16, bevel=0.03)
        ring_path = [(bx + 0.62 * math.cos(t), deep + 0.62 * math.sin(t), bz + 0.1 * math.cos(t)) for t in (i / 18 * math.tau for i in range(19))]
        sweep(ring_path, 0.045, 0.045, "hazard", 7, 2)
        for t in (0.4, 0.4 + math.pi):
            box(bx + 0.28 * math.cos(t) - 0.26, bx + 0.28 * math.cos(t) + 0.26, deep - 0.05, deep + 0.05, bz + 0.17, bz + 0.2, "girder", 0.01)
    parcel(x1 - 0.3, 2.35, 0, 0.7)
    parcel(x0 + 0.3, 2.5, 0, 0.5)
    lamp_light((x0 + 0.4, y0 - 0.5, 1.05), 0xff3020, 14)
    for i in range(5):
        cable(x1 - 0.2 + i * 0.06, y0 + 0.5, 0.7, 0.08, ("cable_orange", "cable_blue", "cable_green")[i % 3], 0.3 + 0.12 * i, 0.03, False)


def tent():
    x0, x1, y0, y1, h = 0.35, 2.75, 1.5, 3.2, 1.75
    mid = (x0 + x1) / 2
    verts = [(x0, y0, 0), (x1, y0, 0), (mid, y0, h), (x0, y1, 0), (x1, y1, 0), (mid, y1, h)]
    mesh("tent", verts, [(0, 2, 5, 3), (1, 4, 5, 2), (3, 5, 4)], "canvas")
    mesh("flap", [(x0, y0, 0), (mid - 0.28, y0 - 0.1, 0), (mid, y0, h)], [(0, 1, 2)], "canvas")
    mesh("flap", [(x1, y0, 0), (mid + 0.34, y0 - 0.16, 0), (mid, y0, h)], [(0, 2, 1)], "canvas")
    for a, b in (((x0, y0 - 0.02, 0), (mid, y0 - 0.02, h)), ((x1, y0 - 0.02, 0), (mid, y0 - 0.02, h))):
        tube(a, b, 0.035, "coping", sides=7)
    tube((mid, y0, h), (mid, y1, h), 0.04, "coping", sides=7)
    lamp_light((mid, 2.4, 0.7), 0x328bff, 90, 0.2)
    ball((mid, 1.9, 0.95), 0.1, "lamp")
    for i in range(7):
        t = i / 7 * math.tau
        ball((3.35 + 0.27 * math.cos(t), 1.35 + 0.27 * math.sin(t), 0.06), 0.1, "stone")
        tube((3.35 + 0.2 * math.cos(t), 1.35 + 0.2 * math.sin(t), 0.03), (3.35, 1.35, 0.32), 0.04, "bark", sides=6)
    blob(3.35, 1.3, 0.3, 0.13, 0.12, 0.2, "ember")
    blob(3.37, 1.24, 0.38, 0.075, 0.07, 0.22, "flame")
    lamp_light((3.35, 0.7, 0.65), 0xff8a35, 90, 0.2)


def earth(x0, x1, top, seed, low=-7):
    """The cut through the ground: layered soil with stones in it."""
    y = FLOOR_NEAR
    box(x0, x1, y + 0.55, FLOOR_FAR, low, top - 0.3, "bedrock", 0)
    crag(x0, x1, low, top - 0.12, y, 0.5, "bedrock", 0.1, seed)
    for _ in range(int((x1 - x0) * 5)):
        s = rng.uniform(.06, .24)
        blob(rng.uniform(x0 + .1, x1 - .1), y - .12, rng.uniform(low + .1, top - .7), s * rng.uniform(1, 1.6), s, s * .8, rng.choice(("stone", "bedrock", "backwall")))


def buried(x0, x1, top):
    """The cut through the ground under the clearing, with what the archaeologists missed."""
    y = FLOOR_NEAR
    earth(x0, x1, top, 3.0, -3.65)
    # A fibre trunk nobody marked on the map, leaking light where the diggers found it.
    sweep([(x0 + i * 1.02, y - .3, -1.05 + .12 * math.sin(i * 1.7)) for i in range(10)], .1, .1, "cable_orange", 10, 5)
    for x in (1.45, 4.35, 7.9):
        z = -1.05 + .12 * math.sin((x - x0) / 1.02 * 1.7)
        tube((x - .2, y - .3, z), (x + .2, y - .3, z), .135, "dark", sides=10, bevel=.02)
        for i in range(5):
            tip = (x + rng.uniform(-.22, .22), y - .55, z - rng.uniform(.2, .42))
            sweep([(x, y - .38, z - .08), (x + (tip[0] - x) * .4, y - .52, z - .1), tip], .014, .014, "cable_blue", 5, 3)
            ball(tip, .032, "cyan")
        lamp_light((x, y - .8, z - .3), 0x40d8ff, 16, .1)
    # Glowing mushrooms on the wet layer.
    for x, z in ((.8, -2.5), (4.5, -3.3), (5.1, -3.2), (8.35, -2.3)):
        for i in range(3):
            mx, mz = x + i * .17, z + .07 * (i % 2)
            tube((mx, y - .35, mz), (mx, y - .4, mz + .17), .03, "bone", sides=8)
            blob(mx, y - .4, mz + .19, .1, .1, .06, "screen")
        lamp_light((x + .17, y - .75, z + .3), 0x60e8ff, 14, .15)


def clearing():
    turf(0, 9, 0)
    buried(0, 9.1, 0)
    y = FLOOR_NEAR - 0.3
    for i in range(9):
        x = 0.4 + i * 1.02
        root([(x, y - .05, -.35), (x + rng.uniform(-.3, .3), y - .12, -1.0), (x + rng.uniform(-.6, .6), y, -1.7 - rng.random())], .075, .02)
    # A fallen head, buried up to its headphones.
    great_head(2.9, y + 0.5, -3.3, 0.95)
    for i in range(4):
        cx, cz = 4.55 + i * 0.62, -2.15 - 0.33 * (i % 2)
        box(cx, cx + 0.52, y - 0.22, y + 0.1, cz, cz + 0.52, "teal" if i % 2 else "dark", 0.03, rng.uniform(-.3, .3))
        box(cx + 0.14, cx + 0.38, y - 0.25, y, cz + 0.3, cz + 0.5, "steel", 0.01)
        box(cx + 0.1, cx + 0.42, y - 0.25, y, cz + 0.04, cz + 0.23, "bone", 0.01)
    # A courier who never found a safe place.
    ball((6.7, y - 0.12, -2.3), 0.2, "bone")
    for dx in (-0.075, 0.075):
        ball((6.7 + dx, y - 0.29, -2.3), 0.055, "void")
    for i in range(5):
        ring(7.15 + i * 0.13, y - 0.05, -2.5 - i * 0.05, 0.17 - i * 0.008, 0.025, "bone", 0.4, 5.6, 10)
    for i in range(3):
        sweep([(6.95, y - .1, -2.62), (7.0 + i * .25, y - .15, -3.0), (7.5 + i * .3, y - .1, -2.95 - .1 * i)], .035, .03, "bone", 6, 3)
    parcel(7.75, y - 0.3, -3.1, 0.42, 0.2)

    tent()
    crashed_drone()
    tree(8.0, 2.6, 0, 7.6, 0.52, 0.3)
    branch_ledge("branch_low", 8.0)
    branch_ledge("branch_mid", 8.1)
    x0, x1, top, front = LEDGES["treehouse"]
    planks(x0, x1, top, front, 2.0)
    root([(8.1, 2.4, top - 1.4), (7.3, 1.4, top - .3)], .16, .1)
    root([(8.1, 2.4, top - 1.4), (9.1, 1.4, top - .3)], .16, .1)
    # The treehouse is a pigeonhole depot.
    box(7.15, 9.2, 2.1, 3.0, top, top + 1.35, "wood", 0.03)
    for i in range(4):
        for j in range(2):
            box(7.27 + i * .48, 7.65 + i * .48, 2.05, 2.2, top + .14 + j * .6, top + .62 + j * .6, "void", 0.01)
            if (i + j) % 3:
                parcel(7.32 + i * .48, 1.98, top + .15 + j * .6, .2)
    box(6.95, 9.4, 1.8, 3.2, top + 1.35, top + 1.47, "timber", 0.03, 0.05)
    lamp_light((8.1, 0.9, top + 1.1), 0x328bff, 108)
    ball((9.35, 1.8, top + 1.15), 0.1, "lamp")
    canopy(7.6, 3.0, 8.3, 3.6, 1.1, 24)
    canopy(1.2, 3.4, 7.2, 1.6, 1.0, 9)
    tree(0.4, 3.6, 0, 7.2, 0.38, 0.4)
    vine(0.55, 3.15, 6.2, 1.2, "leaf_blue", .25)
    for x in (5.0, 5.9, 9.9, 10.6):
        vine(x, 2.7, 7.9, rng.uniform(5.4, 6.8))
    rope_bridge("vine_bridge")
    notice("DELIVERED TO\nA SAFE PLACE", 9.35, 2.2, 1.0, 0.2, post=1.0)
    undergrowth(0.2, 9.0, 0, 2.6, 3.4, 1.7)
    fern(6.7, 2.2, 0, 0.8)
    crate(2.95, 2.4, 0, 0.7)
    lamp_post(6.65, 2.6, 0, 1.9, watts=70)


def gate():
    x0, x1, top, front = LEDGES["gate_top"]
    named_walkway("gate_path")
    door = 15.45
    arch_wall(x0, x1, 2.3, 0.9, 0, top - 0.3, door, 0.95, 2.0, "blockwork", "carving")
    walkway(x0, x1, top, front, 3.6, 0.45)
    x1 = 19.0
    frieze(x0 + 0.1, x1 - 0.1, front + 0.5, top - 1.02, 0.5)
    box(x0 - 0.1, x1 + 0.1, front + 0.7, 2.5, top - 1.12, top - 0.45, "stone", 0.04)
    # Inside the doorway: a red carpet of cables and a rack where the altar was.
    box(13.6, 17.3, 5.6, 6, 0, 4, "backwall", 0)
    rack(14.85, 0.35, 4.6, 1.2, 2.2, 0.0)
    for i in range(3):
        box(14.3 + i * 0.12, 16.6 - i * 0.12, 3.3 + i * 0.3, 4.8, i * 0.12, 0.12 + i * 0.12, "coping", 0.02)
    lamp_light((door, 3.6, 1.7), 0x40ffd0, 90, 0.3)
    for cx in (13.35, 17.55):
        box(cx - 1.45, cx + 1.45, 0.95, 2.6, 0, 0.42, "stone", 0.06)
        great_head(cx, 1.95, 0.38, 1.72)
    for x in (11.75, 18.85):
        column(x + 0.1, 1.7, 0, top - 0.45, 0.3)
    notice("BY ENTERING YOU\nACCEPT COOKIES", 13.95, front + 0.2, 3.6, 0.23, "dark", "lamp")
    torch(14.62, 1.55, 1.95, 120)
    torch(16.35, 1.55, 1.95, 120)
    # Stepped crest with an uplink.
    for i, (a, b, h) in enumerate(((12.6, 18.3, .7), (13.4, 17.5, 1.35), (14.2, 16.7, 1.95))):
        box(a, b, 2.4 + i * .25, 3.8, top + (0 if not i else (.7, 1.35)[i - 1]), top + h, "blockwork", 0.05)
    frieze(13.0, 17.9, 2.25, top + 0.08, 0.5)
    glyph(15.05, 2.7, top + 1.4, 0.5, "gold")
    dish(17.0, 2.9, top + 1.35, 0.75)
    antenna(13.8, 3.0, top + 1.35, 1.9)
    ivy(12, 14.2, top - 1.2, top - 0.3, front + 0.45, 40, "leaf")
    ivy(16.8, 19, top - 1.5, top - 0.3, front + 0.45, 40, "leaf_blue")
    for x in (12.7, 18.2):
        vine(x, 2.2, top + 0.7, top - 0.1)
    undergrowth(11.9, 12.8, top, 2.6, 3.3, 2)
    undergrowth(17.9, 18.9, top, 2.6, 3.3, 2)


def antenna(x, y, z, h):
    lattice(x, x + 0.26, y, z, z + h, "girder", 5, 0.025)
    tube((x + 0.13, y, z + h), (x + 0.13, y, z + h + 0.7), 0.025, "girder", sides=6)
    for i in range(3):
        tube((x - 0.25 + i * .08, y, z + h * .55 + i * .28), (x + 0.5 - i * .08, y, z + h * .55 + i * .28), 0.02, "girder", sides=5)
    ball((x + 0.13, y - 0.05, z + h + 0.72), 0.075, "led_red")
    lamp_light((x + 0.13, y - 0.4, z + h + 0.7), 0xff3020, 12)


def dish(x, y, z, r):
    tube((x, y, z), (x, y, z + r), 0.06, "girder", sides=8)
    bowl = blob(x, y, z + r * 1.5, r, r * 0.28, r, "white")
    bowl.rotation_euler = (0.35, 0, -0.5)
    tube((x, y, z + r * 1.5), (x - 0.3, y - 0.8, z + r * 1.9), 0.03, "girder", sides=6)
    ball((x - 0.3, y - 0.82, z + r * 1.92), 0.06, "cyan")


def crypt():
    """The flooded machine room under the gate and the hall."""
    stairs(9, 14.5, 0, CRYPT)
    walkway(14.5, 26, CRYPT, back=0.95, thick=2.4)
    stairs(26, 31.5, CRYPT, 0)
    walkway(31.5, 32.6, 0, thick=0.7)
    box(14.3, 31.6, 0.9, 5.1, -5.4, CRYPT - 0.16, "water", 0)
    box(9.1, 32.0, -7, FLOOR_NEAR, -5.6, -5.12, "water", 0)
    box(11, 31.5, 5.0, 5.3, -5.5, -0.4, "backwall", 0)
    # Side wall above the stairs, stepped down with them.
    for i in range(4):
        x = 9.4 + i * 1.25
        glyph(x + 1.2, 3.2, -1.15 - i * 0.9, 0.62)
    box(9.6, 14.4, 3.42, 3.7, -6, -0.05, "backwall", 0)
    bays = [(14.4, 17.1), (17.1, 19.8), (19.8, 22.5), (22.5, 25.2), (25.2, 27.9)]
    for i, (a, b) in enumerate(bays):
        mid = (a + b) / 2
        arch_wall(a, b, 3.0, 0.55, CRYPT - 0.5, -0.45, mid, 0.98, -2.5, "blockwork")
        column(a, 2.75, CRYPT - 0.4, -0.5, 0.27)
        if i in (0, 2, 3):
            rack(mid - 0.97, CRYPT - 0.1, 4.0, 0.92, 2.6)
            rack(mid + 0.05, CRYPT - 0.1, 4.0, 0.92, 2.6)
            lamp_light((mid, 3.2, -2.4), 0x38ffc8, 60, 0.4)
        elif i == 1:
            sarcophagus(mid, 3.9)
        else:
            rack(mid - 0.5, CRYPT + 0.4, 4.0, 0.92, 2.6)
    for x in (17.1, 22.5):
        torch(x, 2.4, -2.45, 170)
    torch(26.6, 2.6, -1.5, 90)
    lamp_light((24, -2.6, -3.6), 0x30c0ff, 30, 0.3)
    lamp_light((16, -2.6, -3.6), 0x30ffc0, 24, 0.3)
    # Cables and roots come through the ceiling together.
    for x in (15.2, 16.4, 18.9, 21.5, 24.4, 25.0):
        cable(x, rng.uniform(2.0, 2.6), -0.5, rng.uniform(-1.6, -2.4), rng.choice(("cable_blue", "cable_orange", "cable_green")))
    for x in (14.9, 17.6, 19.4, 20.2, 24.0, 25.7):
        vine(x, rng.uniform(1.9, 2.7), -0.5, rng.uniform(-1.3, -2.2), rng.choice(("leaf", "leaf_dark")))
    x0, x1, top, front = LEDGES["crypt_rack"]
    box(x0 + 0.06, x1 - 0.06, front + 0.02, 0.85, CRYPT, top - 0.12, "rack", 0.04)
    for i in range(6):
        zz = CRYPT + 0.1 + i * 0.205
        box(x0 + 0.16, x1 - 0.16, front - 0.02, 0.1, zz, zz + 0.17, "unit", 0.015)
        for k in range(rng.randint(1, 4)):
            box(x1 - 0.34 - k * .1, x1 - 0.29 - k * .1, front - .04, 0, zz + .06, zz + .11, rng.choice(("led_green", "led_amber")), 0)
    edge(x0, x1, top, front)
    box(x0, x1, front + .1, .9, top - .16, top, "stone", .03)
    x0, x1, top, front = LEDGES["crypt_bracket"]
    walkway(x0, x1, top, front, 3.0, 0.4)
    lamp_light(((x0 + x1) / 2, -1.0, top + .9), 0x4a99ff, 81, .2)
    for x in (x0 + .3, x1 - .3):
        mesh("bracket", [(x - .12, front + .2, top - .4), (x - .12, 3, top - .4), (x - .12, 3, top - 1.3),
                         (x + .12, front + .2, top - .4), (x + .12, 3, top - .4), (x + .12, 3, top - 1.3)],
             [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (0, 3, 4, 1)], "stone", .03)
    notice("WET FLOOR\nSINCE 412 BC", 22.95, 2.0, -2.45, 0.23, "dark", "led_amber")
    for i, x in enumerate((14.9, 19.0, 25.4)):
        fern(x, 1.3, CRYPT - 0.2, 0.5, "leaf_dark")
        tube((x + 0.7, 1.6, CRYPT - .4), (x + 0.7, 1.6, CRYPT - .1 + .1 * i), .3, "stone", sides=12, bevel=.04)


def sarcophagus(cx, y):
    box(cx - 0.62, cx + 0.62, y - 0.1, y + 0.8, CRYPT - 0.4, CRYPT + 0.55, "stone", 0.05)
    box(cx - 0.5, cx + 0.5, y - 0.05, y + 0.4, CRYPT + 0.55, CRYPT + 2.55, "gold", 0.08)
    blob(cx, y - 0.12, CRYPT + 2.05, 0.3, 0.2, 0.36, "gold")
    box(cx - 0.24, cx + 0.24, y - 0.36, y - 0.2, CRYPT + 1.92, CRYPT + 2.24, "screen", 0.03)
    for dx in (-0.1, 0.1):
        box(cx + dx - .03, cx + dx + .03, y - .39, y - .3, CRYPT + 2.06, CRYPT + 2.16, "dark", 0)
    for i in range(5):
        box(cx - 0.4, cx + 0.4, y - 0.12, y, CRYPT + 0.7 + i * 0.2, CRYPT + 0.79 + i * 0.2, "jade" if i % 2 else "cable_blue", 0.02)
    notice("LEGACY SYSTEM\nDO NOT WAKE", cx - 1.0, 2.5, CRYPT - .02, 0.185, "backwall", "coping")
    lamp_light((cx, y - 0.9, CRYPT + 2.0), 0x70e0ff, 45, 0.2)


def hall():
    """Vines and network cables hang side by side; only some of them have plugs."""
    top, wall = ROOF - 0.5, 4.3
    named_walkway("hall_floor")
    for name in ("roof_west", "roof_mid", "roof_east"):
        named_walkway(name)
    for a, b in ((19.4, 22.75), (25.55, 28.55), (31.35, 32.3)):
        box(a, b, wall + 0.7, wall + 1, -0.3, 3.9, "backwall", 0)
    # The thick pylon that ends the outside.
    box(18.95, 19.75, 1.5, 4.9, 0, 4.4, "blockwork", 0.06)
    frieze(18.95, 19.75, 1.3, 1.1, 0.62)
    frieze(18.95, 19.75, 1.3, 2.4, 0.62)
    box(18.85, 19.85, 1.35, 4.9, 0, 0.45, "stone", 0.05)
    xs = (19.8, 22.7, 25.6, 28.5, 31.4)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        mid = (a + b) / 2
        arch_wall(a, b, wall, 0.7, -0.05, 4.0, mid, 0.85, 1.75, "backwall")
        if i % 2 == 0:
            rack(mid - 0.72, 0.1, wall + 0.05, 0.7, 2.1)
            rack(mid + 0.02, 0.1, wall + 0.05, 0.7, 2.1)
            lamp_light((mid, 3.7, 1.8), 0x38ffc8, 45, 0.4)
        else:
            idol_statue(mid, wall + 0.1, 0.1)
    for x in xs[1:]:
        column(x, 3.0, 0, top, 0.34)
        turns = [(x + .42 * math.cos(t), 3.0 + .42 * math.sin(t), .2 + t * .19) for t in (k * .7 for k in range(30))]
        sweep(turns, .06, .035, rng.choice(("vine", "cable_blue", "cable_orange")), 7, 3)
    for x in (22.7, 28.5):
        torch(x, 2.45, 2.5, 150)
    x = 20.1
    while x < 32:
        if any(a - .1 < x < b + .1 for a, b in ((22.9, 24.5), (28.2, 29.6))):
            x += 0.3
            continue
        y = rng.uniform(1.5, 3.4)
        bottom = rng.uniform(2.3, 3.4)
        if rng.random() < 0.5:
            vine(x, y, top, bottom, rng.choice(("leaf", "leaf_lime", "leaf_dark")), rng.uniform(-.2, .2))
        else:
            cable(x, y, top, bottom, rng.choice(("cable_green", "cable_green", "cable_blue", "cable_orange")), rng.uniform(-.2, .2))
        x += rng.uniform(0.2, 0.42)
    # Swags of both between the columns.
    for i in range(9):
        a = rng.uniform(20, 28)
        b = a + rng.uniform(2, 3.6)
        y, z = rng.uniform(2.2, 3.3), rng.uniform(3.7, 4.4)
        sweep([(a, y, z), ((a + b) / 2, y - .1, z - rng.uniform(.5, 1.1)), (b, y, z)], .045, .045, ("vine", "cable_green", "cable_blue", "cable_orange")[i % 4], 7, 6)
    x0, x1, lift, front = LEDGES["fallen_column"]
    for i in range(4):
        a = x0 + (x1 - x0) * i / 4
        tube((a, 0.75, lift - 0.62), (a + (x1 - x0) / 4 - 0.02, 0.75, lift - 0.62), 0.6 if i % 2 else 0.57, "sculpture", sides=18, bevel=0.04)
    box(x0 + .02, x1 - .02, front + .1, 1.3, lift - .2, lift, "paving", .05)
    edge(x0, x1, lift, front)
    for x in (x0 + 0.35, x1 - 0.55):
        box(x, x + 0.5, 0.35, 1.3, 0, lift - 1.0, "stone", 0.06)
    x0, x1, lift, front = LEDGES["switch_tray"]
    box(x0, x1, front, 1.4, lift - 0.34, lift - 0.03, "rack", 0.03)
    edge(x0, x1, lift, front)
    for i in range(12):
        px = x0 + 0.14 + i * 0.133
        box(px, px + 0.09, front - .03, front + .05, lift - .31, lift - .22, "dark", 0)
        if i % 3:
            box(px, px + 0.04, front - .04, front + .02, lift - .36, lift - .33, "led_green", 0)
    for x in (x0 + 0.08, x1 - 0.08):
        for y in (0.35, 1.3):
            tube((x, y, lift), (x, y, top), 0.03, "cable_blue", sides=6)
    for i in range(6):
        cable(x0 + 0.25 + i * 0.27, 1.45, lift - 0.2, lift - rng.uniform(.8, 1.3), ("cable_blue", "cable_orange", "cable_green")[i % 3])
    cable_drum()
    notice("DO NOT WATER\nTHE CABLES", 26.35, 1.25, 2.3, 0.21, "dark", "led_green")
    spot((23.7, -1.5, 8.6), (23.7, 1.2, 0), 0xa8d0ff, 900, 26, 0.5)
    spot((28.9, -1.5, 8.6), (28.9, 1.2, 0), 0xa8d0ff, 900, 26, 0.5)
    for x in (27.2, 30.6, 24.7):
        fern(x, 2.5, 0, 0.7)
    roof_garden()


def cable_drum():
    x0, x1, top, front = LEDGES["cable_drum"]
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    y = front + r
    tube((cx, y, top - .1), (cx, y, top), r, "coping", sides=28, bevel=.02)
    tube((cx, y, top - .85), (cx, y, top - .1), r * .5, "wood", sides=18)
    tube((cx, y, top - .95), (cx, y, top - .85), r * .92, "wood", sides=28, bevel=.02)
    for i in range(7):
        sweep([(cx + r * .62 * math.cos(t), y + r * .62 * math.sin(t), top - .78 + i * .1 + t * .006) for t in (k * .5 for k in range(14))], .055, .055, "cable_orange", 7, 2)
    for dx in (-1, 1):
        tube((cx + dx * r * .9, y + .2, top), (cx + dx * (r + .2), y + 1.4, ROOF - .3), .03, "rope", sides=6)


def idol_statue(cx, y, z):
    """A squat god holding a router like an offering."""
    parts = [blob(cx, y, z + .55, .5, .35, .55), blob(cx, y - .05, z + 1.35, .4, .33, .38), box(cx - .5, cx + .5, y - .2, y + .2, z + 1.6, z + 1.82, "stone", 0),
             blob(cx - .42, y - .2, z + .8, .16, .3, .16), blob(cx + .42, y - .2, z + .8, .16, .3, .16), blob(cx, y - .38, z + 1.27, .09, .1, .12)]
    carve(parts, "sculpture", 0.045, 2)
    box(cx - 0.34, cx + 0.34, y - 0.62, y - 0.3, z + 0.78, z + 0.9, "white", 0.02)
    for dx in (-0.25, 0.25):
        tube((cx + dx, y - 0.4, z + 0.9), (cx + dx * 1.3, y - 0.4, z + 1.3), 0.02, "dark", sides=6)
    for i in range(3):
        box(cx - .2 + i * .12, cx - .15 + i * .12, y - .645, y - .6, z + .82, z + .86, "led_green", 0)
    for dx in (-0.15, 0.15):
        ball((cx + dx, y - 0.34, z + 1.42), 0.05, "led_amber")


def roof_garden():
    for x, h in ((20.9, 1.7), (22.3, 0.8), (31.6, 1.2)):
        column(x, 2.6, 4.4 if x > 29 else ROOF, (4.4 if x > 29 else ROOF) + h, 0.3, True)
    # A strangler fig that has the hall in its fist.
    tree(26.6, 2.7, ROOF, 3.4, 0.55, -0.4)
    canopy(26.3, 2.8, 8.9, 3.0, 0.75, 18)
    for dx, z in ((-0.7, 0.05), (0.5, 0.05), (1.1, 1.4)):
        root([(26.6 + dx * .6, 3.3, ROOF - .5), (26.6 + dx * 1.2, 3.35, 3.2), (26.6 + dx * .8, 3.5, 1.6), (26.6 + dx * 1.5, 3.6, z)], .2, .07)
    for x in (25.2, 27.9, 24.6):
        vine(x, 2.4, 8.6, rng.uniform(6.6, 7.4))
    antenna(24.75, 3.0, ROOF, 1.6)
    box(27.7, 28.15, 2.2, 2.9, ROOF, ROOF + 0.75, "rack", 0.03)
    box(27.76, 28.09, 2.15, 2.3, ROOF + .45, ROOF + .62, "screen", 0)
    undergrowth(20.4, 23, ROOF, 2.4, 3.3, 2)
    undergrowth(24.6, 28, ROOF, 2.6, 3.3, 2)
    undergrowth(29.7, 32.2, 4.4, 2.9, 3.4, 2)
    notice("NO SIGNAL\nPAST THIS POINT", 30.0, 1.9, 5.35, 0.2, post=0.95)
    lamp_post(29.75, 2.5, 4.4, 2.3, watts=90)


def stepping_stone(name, seed):
    x0, x1, top, front = LEDGES[name]
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    y = front + r
    tube((cx, y, top - 0.22), (cx, y, top), r, "coping", sides=28, bevel=0.05)
    z, i = top - 0.22, seed
    while z > -7.5:
        h = 0.55 if i % 2 else 0.8
        tube((cx, y, z - h), (cx, y, z - 0.02), r * (0.84 if i % 2 else 0.76), "sculpture" if i % 2 else "stone", sides=20, bevel=0.05)
        if not i % 2 and z > -6:
            glyph(cx - 0.27, y - r * 0.8, z - 0.68, 0.54)
        z -= h
        i += 1
    tufts(x0 + 0.1, x1 - 0.1, top, front + 0.1, 0.8)


def water_sheet(x0, x1, y, z0, z1, bow):
    nx, nz = int((x1 - x0) / 0.07), 40
    verts, polys = [], []
    for j in range(nz + 1):
        t = j / nz
        z = z1 + (z0 - z1) * t
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            wave = noise.noise(Vector((x * 3.4, y, z * 0.22))) * 0.28 + noise.noise(Vector((x * 9, y, z * 0.5))) * 0.1
            verts.append((x + noise.noise(Vector((x * .4, 3, z * .5))) * .2, y - bow * math.sqrt(t) - wave * min(1, t * 6), z))
            if i and j:
                a = (j - 1) * (nx + 1) + i - 1
                polys.append((a, a + nx + 1, a + nx + 2, a + 1))
    mesh("fall", verts, polys, "fall", smooth=True)


def foam(x0, x1, y, z, n):
    for _ in range(n):
        r = rng.uniform(0.09, 0.26)
        blob(rng.uniform(x0, x1), y - rng.uniform(0, .35), z + rng.uniform(-.1, .12), r, r, r * .7, "white")


def gorge():
    """No floor: carved pillars over the drop, a rope bridge above, the waterfall behind."""
    earth(31.5, 32.65, -0.4, 7.0, -4.8)
    crag(34.6, 36.9, -4.9, 5.6, 6.0, 1.5, "bedrock", 0.18, 11.0, 0.9)
    crag(40.0, 41.9, -4.9, 5.1, 6.0, 1.5, "bedrock", 0.18, 17.0, 0.9)
    crag(36.2, 40.6, -7.5, 5.6, 6.6, 0.8, "bedrock", 0.2, 13.0)
    water_sheet(36.5, 40.2, 5.9, -8, 5.7, 0.9)
    water_sheet(37.4, 39.0, 5.4, -8, 5.4, 0.8)
    for x0, x1, z in ((36.4, 37.3, 2.1), (39.3, 40.3, 0.6), (36.4, 37.6, -2.6), (39.0, 40.3, -3.4)):
        blob((x0 + x1) / 2, 4.9, z - 0.25, (x1 - x0) / 2, 0.5, 0.3, "bedrock")
        foam(x0, x1, 4.6, z, 9)
    lamp_light((38.3, 2.6, 4.6), 0x80d8ff, 150, 0.5)
    lamp_light((38.3, 2.4, -3.6), 0x40b0d0, 180, 0.6)
    for x, z, s in ((36.4, 5.6, .55), (37.2, 5.85, .4), (38.1, 5.75, .3), (39.1, 5.9, .42), (39.9, 5.7, .5), (40.5, 5.5, .45)):
        blob(x, 5.3, z, s * 1.2, .5, s * .75, "bedrock")
        if s > .4:
            fern(x, 5.0, z + s * .4, .7, "leaf_blue")
    canopy(38.4, 7.0, 6.2, 2.6, 0.25, 6, ("leaf_dark", "leaf_dark", "leaf_blue"))
    canopy(34.4, 5.0, 5.9, 1.5, 0.5, 7)
    canopy(41.8, 5.0, 5.4, 1.4, 0.45, 7)
    for x in (34.0, 35.2, 40.9, 42.2):
        fern(x, 4.4, rng.uniform(-2, 1.5), 0.9)
        vine(x + 0.3, 4.3, 5.2, rng.uniform(1.6, 3.2), "leaf_blue")
    for seed, name in enumerate(("stone_west", "stone_mid", "stone_east")):
        stepping_stone(name, seed)
    rope_bridge("bridge_west")
    rope_bridge("bridge_east")
    for x, z in ((33.3, 3.6), (42.3, 3.6)):
        for y in (0.0, 1.05):
            tube((x, y, z - 0.6), (x, y, z + 1.25), 0.1, "timber", sides=10)
            tube((x, y, z + 1.0), (x, y, z + 1.12), 0.14, "rope", sides=10)
    # The west bridge hangs from a spur of the hall.
    box(32.25, 33.5, 0.2, 2.4, 2.9, 3.48, "stone", 0.06)
    edge(32.25, 33.4, 3.6, -0.02)
    box(32.2, 32.7, 0.6, 3.4, 0, 4.3, "blockwork", 0.05)
    notice("BRIDGE IN BETA", 35.1, 1.25, 4.75, 0.2)
    for x in (35.3, 37.1):
        tube((x, 1.35, 3.6), (x, 1.35, 5.1), 0.045, "timber", sides=6)
    notice("WATERFALL METHOD:\nNO GOING BACK", 43.3, 0.9, 2.2, 0.21, "dark", "lamp")


def gpu_model():
    """A graphics card, fans towards the player, joined into one mesh."""
    parts = [box(-0.42, 0.42, -0.09, 0.05, -0.19, 0.19, "gold", 0.03), box(-0.44, 0.4, 0.05, 0.09, -0.23, 0.17, "board", 0.01),
             box(-0.49, -0.45, -0.08, 0.08, -0.24, 0.2, "steel", 0.01), box(-0.2, 0.2, 0.05, 0.08, -0.28, -0.22, "coping", 0)]
    for x in (-0.21, 0.21):
        parts.append(tube((x, -0.1, 0), (x, 0, 0), 0.165, "dark", sides=18))
        for i in range(5):
            t = i / 5 * math.tau
            parts.append(tube((x, -0.105, 0), (x + .145 * math.cos(t), -.105, .145 * math.sin(t)), .015, "steel", .035, sides=5))
        parts.append(tube((x, -0.13, 0), (x, 0, 0), 0.045, "gold", sides=10))
    return fuse(parts)


def card(x, y, z, scale=1.0, turn=0.0, tilt=0.0, roll=0.0):
    stamp(library("gpu", gpu_model, 1), (x, y, z), scale, turn, None, tilt, roll)


def hoard(cx, y, z, width, height, n):
    """A heap of treasure. The treasure is graphics cards."""
    blob(cx, y + 0.7, z, width * 0.93, 0.9, height * 0.93, "gold")
    for i in range(n):
        t = math.sqrt(rng.random()) * rng.choice((-1, 1))
        lift = rng.random() * math.sqrt(1 - t * t)
        card(cx + t * width, y + 0.55 - 0.65 * math.sqrt(max(0, 1 - lift * lift)) + rng.uniform(-.1, .1), z + lift * height + 0.05,
             rng.uniform(0.75, 1.05), rng.uniform(-.7, .7), rng.uniform(-.9, .35), rng.uniform(-1.4, 1.4))
    for _ in range(n):
        x = cx + rng.uniform(-1.15, 1.15) * width
        tube((x, y - rng.uniform(.1, .5), z), (x + .02, y - rng.uniform(.1, .5), z + .05), .09, "gold", sides=10)


def treasury():
    walkway(43.2, 45, 0, thick=0.7)
    earth(43.15, 45.05, -0.4, 21.0)
    for i in range(4):
        root([(43.4 + i * .45, FLOOR_NEAR - .3, -.6), (43.5 + i * .4, FLOOR_NEAR - .42, -1.6), (43.3 + i * .5, FLOOR_NEAR - .3, -2.6 - .4 * (i % 2))], .07, .02)
    stairs(45, 50.5, 0, CRYPT)
    walkway(50.5, 56.2, CRYPT, thick=2.4)
    wall = 4.6
    # A ruin open to the sky: the back wall steps down where the roof fell in.
    for a, b, z in ((45.2, 48.4, 2.3), (48.4, 51.4, 1.4), (51.4, 54.4, 0.7), (54.4, 56.4, 0.1)):
        if not 48.4 <= a < 54.4:
            box(a, b, wall + 0.6, wall + 0.9, -5, z, "backwall", 0)
        x = a
        while x < b - 0.2:
            w = rng.uniform(.4, .7)
            box(x, min(b, x + w), wall + .3, wall + .95, z - .1, z + rng.uniform(.05, .4), "stone", .05)
            x += w + .03
    for a, b, z1 in ((45.6, 48.4, 2.3), (48.4, 51.4, 1.3), (51.4, 54.4, 0.6)):
        mid = (a + b) / 2
        arch_wall(a, b, wall, 0.5, CRYPT, z1, mid, 0.95, -1.7, "backwall", "carving")
    for x in (48.4, 51.4, 54.4):
        column(x, 3.4, CRYPT, (1.9, 1.2, 0.2)[(48.4, 51.4, 54.4).index(x)], 0.36, x > 50)
        if x < 54:
            torch(x, 2.85, -1.0 if x > 50 else 1.0, 170)
    treasury_ledges()
    hoard(52.0, 2.6, CRYPT, 1.1, 1.0, 46)
    hoard(55.2, 2.7, CRYPT, 1.0, 1.3, 46)
    hoard(49.9, 3.2, CRYPT + .5, .8, 1.0, 24)
    # The holy relic: the one card that is in stock.
    box(53.55, 54.35, 2.3, 3.1, CRYPT, CRYPT + 0.95, "carving", 0.05)
    box(53.43, 54.47, 2.2, 3.2, CRYPT + 0.95, CRYPT + 1.1, "coping", 0.04)
    card(53.95, 2.5, CRYPT + 1.75, 1.55)
    ring(53.95, 2.85, CRYPT + 1.75, 0.95, 0.035, "relic", n=28)
    for i in range(12):
        t = i / 12 * math.tau
        tube((53.95 + 1.03 * math.cos(t), 2.85, CRYPT + 1.75 + 1.03 * math.sin(t)), (53.95 + 1.25 * math.cos(t), 2.85, CRYPT + 1.75 + 1.25 * math.sin(t)), 0.03, "gold", 0.01, sides=6)
    lamp_light((53.95, 1.3, CRYPT + 1.9), 0xffe080, 120, 0.2)
    lamp_light((52.0, 1.2, CRYPT + 1.6), 0xffb040, 90, 0.3)
    lamp_light((48.6, 2.6, -1.6), 0xffa040, 80, 0.3)
    lamp_light((55.2, 1.2, CRYPT + 1.9), 0xffb040, 90, 0.3)
    notice("ONE PER CUSTOMER", 52.55, 2.5, -0.95, 0.21, "dark", "gold")
    ivy(45.6, 48.4, -0.5, 2.9, wall - 0.05, 30, "leaf")
    ivy(48.6, 54.2, -1.4, 1.0, wall - 0.05, 26, "leaf_blue")
    for x in (45.9, 47.2, 50.6, 53.1):
        vine(x, 4.3, rng.uniform(.8, 1.4) if x > 48 else 2.8, rng.uniform(-1.2, -.4))
    # Coin chutes along the front.
    y = FLOOR_NEAR
    for i in range(4):
        x = 50.8 + i * 1.35
        glyph(x, y - 0.1, CRYPT - 1.25, 0.72, "gold")


def treasury_ledges():
    x0, x1, top, front = LEDGES["balcony"]
    walkway(x0, x1, top, front, 3.2, 0.45)
    for x in (x0 + 0.5, x1 - 0.5):
        column(x, 2.4, 0 if x < 45 else -1.0, top - 0.45, 0.3)
    undergrowth(x0, x1, top, 2.2, 3.0, 1.6)
    box(44.0, 45.5, 2.7, 3.3, top, top + 0.8, "blockwork", 0.05)
    frieze(44.0, 45.5, 2.55, top + .1, .6)
    canopy(45.3, 3.4, top + 2.2, 1.2, .5, 5)
    tree(45.6, 3.2, top, 2.0, .2, -.3)
    x0, x1, top, front = LEDGES["chandelier"]
    cx = (x0 + x1) / 2
    box(x0, x1, front + .02, front + 1.0, top - .14, top - .01, "gold", 0.04)
    edge(x0, x1, top, front)
    for i in range(5):
        x = x0 + .2 + i * (x1 - x0 - .4) / 4
        card(x, front + .3, top - .42, .55, 0, 0, math.pi / 2)
        ball((x, front - .05, top - .78), .055, "lamp")
    lamp_light((cx, -.4, top - 1.0), 0x3a8fff, 162, .3)
    for x in (x0 + .1, x1 - .1):
        tube((x, .9, top), (cx, 3.3, top + 2.6), .03, "dark", sides=6)
    box(cx - .2, cx + .2, 3.1, 4.8, top + 2.4, top + 2.75, "timber", .04)
    box(cx - .2, cx + .2, 4.5, 5.1, CRYPT, top + 2.75, "timber", .04)
    x0, x1, top, front = LEDGES["gallery"]
    walkway(x0, x1, top, front, 4.2, 0.45)
    frieze(x0 + .1, x1 - .1, front + .35, top - .98, .5)
    box(x0, x1, front + .5, 4.2, top - 1.05, top - .45, "stone", .04)
    column(x1 - .5, 2.6, CRYPT, top - 1.0, .3)
    for name in ("relic_shelf", "arena_step"):
        x0, x1, top, front = LEDGES[name]
        walkway(x0, x1, top, front, 1.3, .4)
        for x in (x0 + .25, x1 - .25):
            tube((x, .7, top - .4), (x, .7, CRYPT), .13, "gold" if name == "relic_shelf" else "stone", sides=12)
            tube((x, .7, CRYPT), (x, .7, CRYPT + .2), .24, "stone", sides=12)


IDOL_X = LENGTH_M - 330 / PX_PER_M
MOUTH_R = 75 / PX_PER_M
IDOL_FACE_Y = 3.5


def mouth_z():
    """The height that puts the mouth's centre 190 px above the arena's walk line."""
    rows_up = 190 - PX_PER_M * IDOL_FACE_Y * math.sin(PITCH)
    return CRYPT + rows_up / (PX_PER_M * math.cos(PITCH))


def arena():
    walkway(56.2, LENGTH_M + 0.5, CRYPT, thick=2.4)
    cx, mz, y = IDOL_X, mouth_z(), IDOL_FACE_Y
    # Rings in the floor and a low curved wall make the pit round.
    for r in (1.5, 2.9, 4.3):
        path = [(61.6 + r * 1.12 * math.cos(t), 1.15 + r * 0.46 * math.sin(t), CRYPT) for t in (i / 40 * math.tau for i in range(41))]
        sweep(path, .06, .06, "jade" if r == 2.9 else "carving", 6, 1)
    n = 22
    for i in range(n):
        t = math.pi * (i + .5) / n
        x, yy = 61.7 + 5.5 * math.cos(t), 0.95 + 2.35 * math.sin(t)
        h = 0.72 + (0.14 if i % 2 else 0)
        stone = box(x - .42, x + .42, yy - .16, yy + .16, CRYPT, CRYPT + h, "stone", .05)
        stone.rotation_euler = (0, 0, math.atan2(2.35 * math.cos(t), -5.5 * math.sin(t)))

    parts = [blob(cx, y + 1.4, mz + .3, 3.1, 1.75, 2.9), blob(cx, y + 1.5, mz + 2.6, 3.25, 1.7, 2.0),
             box(cx - 3.1, cx + 3.1, y + .3, y + 2.6, CRYPT - .3, mz + 1.0, "stone", 0),
             box(cx - 3.3, cx + 3.3, y - .25, y + 2.4, mz + 4.05, mz + 4.7, "stone", 0),
             blob(cx, y - .25, mz + 2.15, .55, .55, .62), blob(cx - .48, y - .1, mz + 1.92, .4, .42, .3), blob(cx + .48, y - .1, mz + 1.92, .4, .42, .3),
             box(cx - 2.7, cx - .35, y - .42, y + 1.5, mz + 3.62, mz + 3.98, "stone", 0, .16), box(cx + .35, cx + 2.7, y - .42, y + 1.5, mz + 3.62, mz + 3.98, "stone", 0, -.16),
             blob(cx - 2.2, y + .3, mz + 1.4, .85, .65, .95), blob(cx + 2.2, y + .3, mz + 1.4, .85, .65, .95)]
    lips = [ring(cx, y + .02, mz, MOUTH_R + .3, .34, "stone", n=40)]
    carve(parts + lips, "idol", 0.075, 4, [(cx, mz, MOUTH_R)])
    gullet(cx, y, mz)
    for i in range(14):
        t = (i + .5) / 14 * math.tau
        a, b = MOUTH_R + .12, MOUTH_R - .16
        tube((cx + a * math.cos(t), y - .26, mz + a * math.sin(t)), (cx + b * math.cos(t), y - .42, mz + b * math.sin(t)), .13, "bone", .02, sides=8)
    for side in (-1, 1):
        ex, ez = cx + side * 1.55, mz + 2.95
        lens_eye(ex, y - .12, ez, .62)
        lamp_light((ex, y - 1.5, ez), 0xff3a28, 90, .2)
        for i in range(8):
            t = i / 8 * math.tau
            ball((ex + .74 * math.cos(t), y - .3, ez + .74 * math.sin(t)), .05, "led_amber" if i % 2 else "steel")
        tube((cx + side * 3.25, y - .5, mz + 1.6), (cx + side * 3.25, y + .8, mz + 1.6), .62, "jade", sides=30, bevel=.06)
        tube((cx + side * 3.25, y - .6, mz + 1.6), (cx + side * 3.25, y, mz + 1.6), .3, "gold", sides=24, bevel=.04)
    headdress(cx, y, mz + 4.7)
    hands(cx, y)
    side_wall()
    notice("DO NOT FEED.\nIT SCALES.", 63.92, 2.7, -2.05, 0.21, "dark", "lamp")
    for x in (57.0, 63.55):
        brazier(x, 2.7)
    lamp_light((cx, 0.4, CRYPT + 1.2), 0xff8a40, 150, .4)
    spot((cx - 4, -7, 5), (cx, y, mz + 2.4), 0x9ad0ff, 2600, 44, .7)
    y = FLOOR_NEAR
    sweep([(56.4 + i * .42, y - .16, CRYPT - .98 + .3 * math.sin(i * 1.05)) for i in range(27)], .2, .15, "jade", 12, 4)
    blob(56.45, y - .22, CRYPT - .95, .34, .24, .24, "jade")
    ball((56.36, y - .42, CRYPT - .86), .06, "led_red")


def gullet(cx, y, mz):
    """The dark throat behind the mouth."""
    n, rings = 48, 9
    verts, polys = [], []
    for j in range(rings):
        r = (MOUTH_R + .02) * (1 - .035 * j)
        for i in range(n):
            t = i / n * math.tau
            verts.append((cx + r * math.cos(t), y + .1 + j * .45, mz + r * math.sin(t)))
            if j:
                a, b = (j - 1) * n, j * n
                polys.append((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i))
    polys.append(tuple(range((rings - 1) * n, rings * n)))
    mesh("gullet", verts, polys, "void", smooth=True)
    for j in range(3):
        ring(cx, y + 1.0 + j * .9, mz, MOUTH_R - .08 - .09 * j, .07, "rack", n=36)


def headdress(cx, y, z):
    for i, (half, h) in enumerate(((3.5, .55), (2.9, .5), (2.2, .5))):
        box(cx - half, cx + half, y - .1 + i * .3, y + 2, z + sum((.55, .5)[:i]), z + sum((.55, .5)[:i]) + h, "blockwork", .06)
    frieze(cx - 3.4, cx + 3.4, y - .25, z + .04, .48)
    for i in range(9):
        t = (i - 4) / 4
        x = cx + t * 2.7
        h = 2.3 - 1.0 * abs(t)
        lean = t * .5
        base = z + 1.0
        sweep([(x, y + 1.0, base), (x + lean * .5, y + 1.0, base + h * .55), (x + lean, y + .8, base + h)], .1, .06, "gold", 8)
        blade = box(x + lean * .5 - .2, x + lean * .5 + .2, y + .85, y + .97, base + .3, base + h, "board" if i % 2 else "jade", .06, lean * .35)
        blade.name = "feather"
        for k in range(3):
            px, pz = x + lean * (.25 + .25 * k), base + .5 + k * h * .24
            box(px - .09, px + .09, y + .78, y + .9, pz, pz + .16, "dark", .01)
        ball((x + lean, y + .75, base + h), .1, "led_green" if i % 2 else "led_amber")
    glyph(cx - .42, y + .35, z + .6, .84, "gold")


def hands(cx, y):
    """Two stone hands rest on the rim of the pit."""
    for side in (-1, 1):
        hx = cx + side * 2.75
        parts = [blob(hx, y - .35, CRYPT + 1.0, .62, .5, .32)]
        for i in range(4):
            fx = hx + (i - 1.5) * .31
            parts += [blob(fx, y - .8, CRYPT + .92, .15, .36, .17), blob(fx, y - 1.06, CRYPT + .66, .14, .15, .3)]
        parts.append(sweep([(hx, y - .2, CRYPT + 1.05), (hx + side * .5, y + .3, CRYPT + 1.7), (hx + side * .55, y + .7, CRYPT + 2.8)], .45, .55, "stone", 12))
        carve(parts, "idol", .05, 3)


def side_wall():
    """Right of the idol: a serpent pillar and a wall of old racks."""
    x0, x1 = 63.6, LENGTH_M + .5
    box(x0, x1, 5.0, 5.6, CRYPT, 1.6, "backwall", 0)
    arch_wall(x0 + .2, x1, 4.4, .6, CRYPT, 1.2, 65.0, .95, -2.2, "blockwork", "carving")
    rack(64.1, CRYPT, 4.7, .86, 2.6)
    rack(65.02, CRYPT, 4.7, .86, 2.6)
    lamp_light((65, 3.9, -2.6), 0x38ffc8, 50, .4)
    frieze(x0 + .2, x1, 4.2, .35, .62)
    x = x0
    while x < x1:
        w = rng.uniform(.4, .8)
        box(x, x + w, 4.35, 5.5, 1.2, 1.35 + rng.uniform(0, .6), "stone", .05)
        x += w + .03
    column(66.35, 3.3, CRYPT, 2.6, .34)
    coil = [(66.35 + .52 * math.cos(t), 3.3 + .52 * math.sin(t), CRYPT + .3 + t * .2) for t in (i * .6 for i in range(47))]
    sweep(coil, .17, .2, "jade", 10, 3)
    blob(66.1, 2.75, 1.45, .4, .34, .24, "jade")
    for dx in (-.16, .16):
        ball((66.08 + dx, 2.46, 1.55), .06, "led_red")
    ivy(x0, x1, -.6, 1.4, 4.25, 30, "leaf")
    for x in (64.0, 65.9):
        vine(x, 4.1, 1.3, rng.uniform(-1.4, -.6))
    canopy(65.6, 4.6, 2.1, 1.3, .35, 5)


def brazier(x, y):
    tube((x, y, CRYPT), (x, y, CRYPT + 1.2), .12, "stone", .16, sides=12)
    tube((x, y, CRYPT + 1.2), (x, y, CRYPT + 1.5), .2, "gold", .45, sides=20)
    blob(x, y - .1, CRYPT + 1.68, .28, .22, .3, "ember")
    blob(x + .04, y - .22, CRYPT + 1.82, .16, .14, .38, "flame")
    lamp_light((x, y - .9, CRYPT + 2.0), 0xff8a35, 200, .25)


def temple():
    materials()
    clearing()
    crypt()
    gate()
    hall()
    gorge()
    treasury()
    arena()
    night(2.0, 0.36)
    return dict(width_px=LENGTH_M * PX_PER_M, height_px=HEIGHT_PX_TEMPLE, ground_px=ROW_ZERO, pitch=PITCH)


FAR_W_PX, FAR_H_PX = 1600, 300


def misty(name, color, mist, floor, rise, pattern="plain"):
    """A material that fades into mist below floor + rise metres."""
    mat = material(name, color, pattern, 0.95, 0.15, 0.1)
    g = Graph(mat.node_tree)
    bsdf = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    base = bsdf.inputs["Base Color"].links[0].from_socket
    geo = g.add("ShaderNodeNewGeometry")
    split = g.add("ShaderNodeSeparateXYZ")
    g.link(geo.outputs["Position"], split.inputs[0])
    drift = g.add("ShaderNodeTexNoise")
    drift.inputs["Scale"].default_value = 0.5
    g.link(geo.outputs["Position"], drift.inputs["Vector"])
    height = g.math("ADD", split.outputs[2], g.math("MULTIPLY", g.math("SUBTRACT", drift.outputs[0], 0.5), 1.6))
    fade = g.math("SUBTRACT", 1.0, g.math("DIVIDE", g.math("SUBTRACT", height, floor), rise), clamp=True)
    g.link(g.mix(g.math("MULTIPLY", fade, 0.8), base, srgb(mist)), bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = srgb(0x6f9fc0)
    g.link(g.math("MULTIPLY", fade, 0.16), bsdf.inputs["Emission Strength"])


def pyramid(cx, y, base, tiers, half, rise, mat, trim):
    """A stepped pyramid that got planning permission for antennas."""
    for i in range(tiers):
        w = half * (1 - i / (tiers + 0.7))
        z = base + i * rise
        box(cx - w, cx + w, y + i * .12, y + 3, z, z + rise, mat, .03)
        box(cx - w - .05, cx + w + .05, y + i * .12 - .05, y + 3, z + rise - .09, z + rise, trim, .02)
        for k in range(int(w * 5)):
            wx = cx + rng.uniform(-w + .1, w - .15)
            if abs(wx - cx) > .32 and rng.random() < .6:
                box(wx, wx + .055, y + i * .12 - .02, y + i * .12, z + rise * .35, z + rise * .35 + .055, rng.choice(("led_green", "led_amber", "led_amber", "cyan")), 0)
    top = base + tiers * rise
    n = tiers * 5
    for k in range(n):
        box(cx - .24, cx + .24, y - .3 + k * .12 * tiers / n, y + 1, base + (top - base) * k / n, base + (top - base) * (k + 1) / n, trim, .01)
    w = half * .27
    box(cx - w, cx + w, y + .7, y + 2, top, top + .55, mat, .03)
    box(cx - w - .1, cx + w + .1, y + .6, y + 2, top + .5, top + .64, trim, .02)
    box(cx - .13, cx + .13, y + .66, y + .75, top, top + .36, "led_amber", 0)
    top += .64
    for dx, h in ((-w * .7, .7), (w * .55, 1.0), (w * .1, .45)):
        tube((cx + dx, y + .9, top), (cx + dx, y + .9, top + h), .035, trim, .018, sides=6)
        for k in range(3):
            tube((cx + dx - .16 + k * .04, y + .9, top + h * (.45 + .17 * k)), (cx + dx + .16 - k * .04, y + .9, top + h * (.45 + .17 * k)), .014, trim, sides=5)
        ball((cx + dx, y + .85, top + h), .055, "led_red")


def jungle(y, base, height, step, scale, mats):
    x = -1.5
    while x < FAR_W_PX / PX_PER_M + 1.5:
        lift = height * (.55 + .45 * noise.noise(Vector((x * .33, y, 1.7))) + .25 * noise.noise(Vector((x * 1.3, y, 5.1))))
        for z in (base + lift, base + lift * .45, base):
            s = scale * rng.uniform(.75, 1.25)
            stamp(library("far_clump", far_clump_model, 4), (x + rng.uniform(-.2, .2), y + rng.uniform(-.3, .3), z), (s, s, s * .62), rng.uniform(0, 6), rng.choice(mats))
        x += step * rng.uniform(.7, 1.3)


def giant_tree(x, y, base, h, spread, bark, mats):
    sweep([(x, y, base - 1), (x + .08, y, base + h * .5), (x - .05, y, base + h)], .13, .07, bark, 8)
    for side in (-1, 1):
        sweep([(x, y, base + h * .62), (x + side * spread * .3, y, base + h * .85), (x + side * spread * .65, y, base + h)], .06, .03, bark, 6)
    for i in range(9):
        t = (i / 8 - .5) * 2
        s = .5 * (1.15 - .5 * abs(t))
        stamp(library("far_clump", far_clump_model, 4), (x + t * spread, y + rng.uniform(-.3, .3), base + h + .28 * (1 - t * t)), (s * 1.3, s, s * .55), rng.uniform(0, 6), rng.choice(mats))


def temple_far():
    materials()
    mist = 0x9fc4c8
    misty("ridge", 0x4f7583, mist, -.5, 4.2)
    misty("ruin", 0x5f7778, mist, .1, 2.8, "blocks")
    misty("ruin_trim", 0x8ba09a, mist, .1, 2.8)
    misty("ruin_near", 0x546660, mist, -.4, 2.0, "blocks")
    misty("bark_far", 0x3f5654, mist, .0, 2.4)
    misty("far_leaf", 0x4a7c7c, mist, .1, 3.0)
    misty("far_leaf_blue", 0x3f6c78, mist, .1, 3.0)
    misty("mid_leaf", 0x35665a, mist, -.5, 2.4)
    misty("mid_leaf_lime", 0x4c7a58, mist, -.5, 2.4)
    misty("near_leaf", 0x24483f, mist, -1.0, 1.5)
    misty("near_leaf_blue", 0x1f4046, mist, -1.0, 1.5)
    hills = [(-1.5, 2.3), (3, 3.0), (6, 2.5), (10, 2.0), (13, 2.5), (17, 2.3), (20, 3.3), (26, 3.4), (28.5, 2.4), (32, 2.9), (35, 2.4)]
    for (x0, z0), (x1, z1) in zip(hills, hills[1:]):
        mesh("hill", [(x0, 12.6, -1), (x1, 12.6, -1), (x1, 12.6, z1 - .2), (x0, 12.6, z0 - .2)], [(0, 1, 2, 3)], "ridge")
        for i in range(8):
            t, s = i / 8, rng.uniform(.4, .62)
            stamp(library("far_clump", far_clump_model, 4), (x0 + (x1 - x0) * t, 12.4, z0 + (z1 - z0) * t - .1), (s, s, s * .6), rng.uniform(0, 6), rng.choice(("far_leaf", "far_leaf_blue")))
    crag(19.8, 26.3, -1, 3.35, 12, .9, "ridge", .12, 37.0, .7)
    water_sheet(21.9, 23.3, 10.9, -1, 3.45, .4)
    water_sheet(24.3, 24.8, 10.9, -1, 3.2, .3)
    lamp_light((22.8, 8.0, 2.2), 0x90e0ff, 150, .5)
    for x in (20.3, 21.2, 25.4):
        giant_tree(x, 11.6, 3.2, .75, .45, "bark_far", ("far_leaf", "far_leaf_blue"))
    pyramid(7.2, 8.0, .3, 6, 3.6, .4, "ruin", "ruin_trim")
    pyramid(29.4, 8.4, .3, 5, 2.9, .4, "ruin", "ruin_trim")
    pyramid(15.2, 9.4, .5, 4, 1.9, .38, "ruin", "ruin_trim")
    for x, h in ((1.4, 3.5), (11.6, 3.0), (18.2, 3.3), (26.0, 2.7), (32.7, 3.6)):
        giant_tree(x, 6.6, 0, h, .95, "bark_far", ("far_leaf", "mid_leaf"))
    jungle(6.4, .2, .8, .5, .55, ("mid_leaf", "mid_leaf_lime", "mid_leaf"))
    for x in (12.9, 26.9):
        lattice(x, x + .3, 5.6, .2, 3.6, "ruin_near", 10, .025)
        ball((x + .15, 5.5, 3.68), .06, "led_red")
        for z in (2.3, 2.9):
            bowl = blob(x + .15 + (.3 if z < 2.5 else -.3), 5.4, z, .3, .1, .3, "ruin_trim")
            bowl.rotation_euler = (.3, 0, -.5 if z < 2.5 else .5)
    box(-1, FAR_W_PX / PX_PER_M + 1, 4.6, 5.0, -1, .2, "near_leaf", 0)
    jungle(4.0, -.45, .65, .46, .55, ("near_leaf", "near_leaf_blue", "mid_leaf"))
    for _ in range(26):
        ball((rng.uniform(0, 33), 3.2, rng.uniform(.3, 1.3)), .022, rng.choice(("led_green", "led_amber")))
    night(1.7, 0.55)
    return dict(width_px=FAR_W_PX, height_px=FAR_H_PX, ground_px=FAR_H_PX - 16, pitch=math.radians(6))


# kind, x in metres, the ledge it stands on (None for the solid ground), note
SPOTS = [
    ("start", 1.4, None, "beside the tent"),
    ("gag", 3.4, None, "a contractor toasting a marshmallow at the camp fire"),
    ("enemy", 5.5, "branch_mid", "looks down on the crashed drone"),
    ("crate", 7.3, "treehouse", "undelivered mail"),
    ("gag", 10.7, "vine_bridge", "a monkey running off with a parcel"),
    ("barrel", 12.6, "gate_path", ""),
    ("gag", 15.5, "gate_path", "a tourist contractor taking a selfie between the heads"),
    ("enemy", 13.2, "gate_top", "covers the bridge"),
    ("barrel", 18.0, "gate_top", ""),
    ("crate", 16.0, None, "crypt"),
    ("enemy", 19.2, None, "crypt, by the sarcophagus"),
    ("barrel", 21.0, None, "crypt, next to the climbing rack"),
    ("gag", 24.9, None, "a contractor mopping the flooded crypt"),
    ("enemy", 21.2, "roof_west", ""),
    ("barrel", 24.5, "hall_floor", ""),
    ("gag", 26.8, "hall_floor", "a gardener watering a network cable, sparks"),
    ("enemy", 25.4, "switch_tray", ""),
    ("crate", 27.8, "roof_mid", ""),
    ("enemy", 30.6, "roof_east", "covers the rope bridge"),
    ("enemy", 41.3, "bridge_east", ""),
    ("barrel", 43.9, None, "far bank"),
    ("crate", 45.6, "balcony", ""),
    ("enemy", 48.5, "chandelier", ""),
    ("barrel", 47.3, "gallery", ""),
    ("enemy", 50.0, "gallery", ""),
    ("gag", 54.0, None, "a contractor stuffing graphics cards down their trousers"),
    ("barrel", 51.2, None, "treasury floor"),
    ("crate", 57.1, None, "arena, left edge"),
    ("boss", IDOL_X, None, "the python comes out of the idol's mouth, 190 px above this row"),
]
AREAS = [(0, 9, "jungle clearing"), (9, 19.4, "temple gate"), (19.4, 32.6, "hall of cables"), (32.6, 43.2, "waterfall gorge"),
         (43.2, 56.2, "treasury"), (56.2, LENGTH_M, "snake pit")]


def px(x):
    return round(x * PX_PER_M)


def ledge_row(name):
    _, _, top, front = LEDGES[name]
    return screen_y(top, max(0, front), ROW_ZERO)


def ground_row(x):
    for run_ in (WEST, EAST):
        for (x0, z0), (x1, z1) in zip(run_, run_[1:]):
            if x0 <= x <= x1:
                return screen_y(z0 + (z1 - z0) * (x - x0) / (x1 - x0), 0, ROW_ZERO)
    raise ValueError(f"nothing to stand on at {x} m")


def terrain():
    floors = [[px(x0), px(x1), screen_y(z0, 0, ROW_ZERO), screen_y(z1, 0, ROW_ZERO)]
              for run_ in (WEST, EAST) for (x0, z0), (x1, z1) in zip(run_, run_[1:])]
    ledges = sorted([px(ledge[0]), px(ledge[1]), ledge_row(name)] for name, ledge in LEDGES.items())
    spots = [dict(kind=kind, x=px(x), y=ledge_row(ledge) if ledge else ground_row(x), note=note) for kind, x, ledge, note in SPOTS]
    return dict(width=px(LENGTH_M), height=HEIGHT_PX_TEMPLE, ground_px=ROW_ZERO, floors=floors, ledges=ledges, spots=spots,
                areas=[dict(x0=px(x0), x1=px(x1), name=name) for x0, x1, name in AREAS])


run({"temple": temple, "temple_far": temple_far}, terrain())
