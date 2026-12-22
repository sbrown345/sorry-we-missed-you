"""Level 5: M.U.M.'s flying data centre, from its prow to her throne room, and the sea of clouds it floats in."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import kit  # noqa: E402
from kit import *  # noqa: E402,F403

LENGTH_M = 70
HULL_X, OFFICE_X, NAVE_X, ARENA_X = 14.6, 27.5, 38.5, 50.4
OFFICE_Z = 0.95
SHAFT = (42.6, 44.3)
# (x0, z0, x1, z1) in metres.
GROUND = [
    (1.2, 0, 6.0, 0), (7.5, 1.05, 10.2, 1.05), (11.6, 0.4, 13.2, 0.4),
    (HULL_X, 0, 25.3, 0), (25.3, 0, OFFICE_X, OFFICE_Z), (OFFICE_X, OFFICE_Z, 36.5, OFFICE_Z), (36.5, OFFICE_Z, NAVE_X, 0),
    (NAVE_X, 0, SHAFT[0], 0), (SHAFT[1], 0, LENGTH_M, 0),
]
# name: (x0, x1, height, y of the front edge) in metres.
LEDGES = {
    "gantry": (8.6, 12.5, 2.65, -0.25),
    "belt": (17.2, 21.0, 1.5, -0.25),
    "scanner": (21.7, 27.1, 3.0, -0.25),
    "pod": (28.2, 31.0, 3.0, -0.25),
    "mezzanine": (32.9, 36.2, 2.5, -0.25),
    "racks": (39.5, 41.8, 1.5, -0.25),
    "chandelier": (42.6, 45.0, 2.95, -0.25),
    "loft": (45.7, 48.5, 1.6, -0.25),
    "arena left": (51.6, 54.6, 1.876, -0.2),
    "arena right": (66.8, 69.7, 1.876, -0.2),
}
SOCKET_X = LENGTH_M - 330 / PX_PER_M
SOCKET_R = 165 / PX_PER_M
SOCKET_Y = 1.7
SOCKET_Z = (230 / PX_PER_M - SOCKET_Y * math.sin(PITCH)) / math.cos(PITCH)

FAR_W_PX, FAR_H_PX = 1600, 260
FAR_W = FAR_W_PX / PX_PER_M

dice = random.Random(5)
SPHERES = {}


def cloud_palette():
    material("hull", 0x7d86a0, "plates", 0.5, 0.8, 0.35)
    material("hull dark", 0x434b63, "plates", 0.55, 0.8, 0.35)
    material("brass", 0xb98a3e, "plain", 0.35, 0.8, 0.25)
    material("stone", 0x5f6390, "blocks", 0.8, 0.6, 0.25)
    material("rib", 0x7a7fae, "plain", 0.7, 0.8, 0.25)
    material("rack", 0x2a3048, "plain", 0.45, 0.9, 0.15)
    material("socket", 0x101218, "plain", 0.6, 0.6, 0.2)
    material("belt", 0x2b2e33, "plain", 0.8, 0.5, 0.3)
    material("mint", 0x5f9d90, "plain", 0.8, 0.3, 0.12)
    material("coral", 0xc85a45, "plain", 0.6, 0.4, 0.1)
    material("lemon", 0xd0a835, "plain", 0.6, 0.4, 0.1)
    material("sky", 0x3b7fc0, "plain", 0.6, 0.4, 0.1)
    material("grape", 0x7b4d9c, "plain", 0.6, 0.4, 0.1)
    material("lime", 0x6f9c3a, "plain", 0.6, 0.4, 0.1)
    material("paper", 0xb9b3a4, "plain", 0.9, 0.3, 0.2)
    material("card", 0xa8794a, "plain", 0.9, 0.5, 0.25)
    material("card dark", 0x7f5834, "plain", 0.9, 0.5, 0.25)
    material("velvet", 0x7a1c34, "corrugated", 0.95, 0.2, 0.1, scale=2.2)
    material("teal tile", 0x3f6a70, "blocks", 0.6, 0.4, 0.35)
    material("fur", 0xc07a35, "plain", 0.95, 0, 0)
    for name, color, strength in (
            ("led blue", 0x2f62ff, 1.1), ("led violet", 0x8a3cff, 1.0), ("led pink", 0xff3f9a, 0.9),
            ("led amber", 0xffa22e, 1.1), ("led green", 0x35e08a, 0.8), ("led cyan", 0x3fd8ff, 1.0),
            ("led white", 0xe6ecff, 0.9), ("led red", 0xff2a20, 1.4), ("led night", 0x16205c, 0.8),
            ("screen", 0x0d4a5c, 0.8), ("plume", 0x4fb8ff, 2.4), ("plume core", 0xd8f4ff, 4.0),
            ("neon", 0xff5fa8, 2.2)):
        glow(name, color, strength)


def soft(name, color):
    """A material with no texture in world space, so clouds match across the loop."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = srgb(color)
    bsdf.inputs["Roughness"].default_value = 1.0
    MATS[name] = mat


def fast_ball(center, radius, mat, squash=1.0):
    if mat not in SPHERES:
        SPHERES[mat] = new_ball((0, 0, -500), 1.0, mat).data
    obj = bpy.data.objects.new("ball", SPHERES[mat])
    obj.location = center
    obj.scale = (radius, radius, radius * squash)
    bpy.context.scene.collection.objects.link(obj)


# The kit makes each ball with an operator, which re-evaluates the whole scene:
# minutes for a level with this many. Its pipes and lamps share these copies too.
new_ball = kit.ball
ball = kit.ball = fast_ball


def ball_heap(balls, mat):
    """Many (x, y, z, radius) balls as one smooth mesh."""
    for large in (True, False):
        chosen = np.array([b for b in balls if (b[3] > 0.22) == large], np.float32)
        if not len(chosen):
            continue
        around, down = (26, 13) if large else (10, 6)
        lat, lon = np.meshgrid(np.linspace(0, np.pi, down + 1), np.arange(around) * math.tau / around, indexing="ij")
        unit = np.stack([np.sin(lat) * np.cos(lon), np.sin(lat) * np.sin(lon), np.cos(lat)], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(down), np.arange(around), indexing="ij")
        k = (j + 1) % around
        quads = np.stack([i * around + j, (i + 1) * around + j, (i + 1) * around + k, i * around + k], -1).reshape(-1, 4)
        verts = (chosen[:, None, :3] + unit[None] * chosen[:, None, 3:]).reshape(-1, 3).astype(np.float32)
        loops = (quads[None] + (np.arange(len(chosen)) * len(unit))[:, None, None]).reshape(-1).astype(np.int32)
        data = bpy.data.meshes.new("heap")
        data.vertices.add(len(verts))
        data.vertices.foreach_set("co", verts.ravel())
        data.loops.add(len(loops))
        data.loops.foreach_set("vertex_index", loops)
        data.polygons.add(len(loops) // 4)
        data.polygons.foreach_set("loop_start", np.arange(0, len(loops), 4, dtype=np.int32))
        data.update(calc_edges=True)
        data.shade_smooth()
        data.materials.append(MATS[mat])
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("heap", data))


def cumulus(x, y, z, width, height, mat, detail=3, shifts=(0,)):
    """A heap of balls: big ones under a dome, smaller ones budding from the side that shows."""
    balls = []
    big = min(width * 0.24, height * 0.5)
    count = max(2, round(width / big / 0.75))
    lean = dice.uniform(-0.25, 0.25)
    for i in range(count):
        t = (i + 0.5) / count * 2 - 1
        dome = max(0.0, 1 - abs(t - lean) ** 2.0 / (1 + abs(lean)) ** 2) * dice.uniform(0.7, 1.05)
        centre_z = max(big * 0.5, height * dome) - big * 0.8
        while True:
            r = big * dice.uniform(0.75, 1.1) * (0.65 + 0.35 * dome)
            spin = dice.uniform(0, math.tau)
            c = Vector((x + t * width / 2 + dice.uniform(-.1, .1) * big, y + dice.uniform(-0.4, 0.4) * big, z + centre_z))
            balls.append((*c, r))
            buds = detail * 9
            for k in range(buds):
                # A spiral spreads the buds evenly.
                up = 1 - 1.35 * (k + 0.5) / buds
                a = k * 2.39996 + spin
                flat = math.sqrt(max(0, 1 - up * up))
                way = Vector((math.cos(a) * flat, -abs(math.sin(a)) * flat, up))
                bud = r * dice.uniform(0.26, 0.46)
                at = c + way * r * dice.uniform(0.64, 0.82)
                balls.append((*at, bud))
                for _ in range(2 if detail > 2 else 0):
                    tilt = Vector((dice.uniform(-1, 1), dice.uniform(-1, 0), dice.uniform(-0.2, 1))).normalized()
                    balls.append((*(at + (way + tilt).normalized() * bud * 0.7), bud * dice.uniform(0.35, 0.55)))
            centre_z -= big * 1.1
            if centre_z < -big * 0.3:
                break
    ball_heap([(bx + shift, by, bz, r) for shift in shifts for bx, by, bz, r in balls if -4 < bx + shift < LENGTH_M], mat)


def wisp(x, y, z, width, height):
    cumulus(x, y, z, width, height, "cloud", detail=2)


def outline(points, y0, y1, mat, bevel=0.03):
    """A solid cut out of the XZ plane; points run anticlockwise as the player sees them."""
    n = len(points)
    verts = [(x, y0, z) for x, z in points] + [(x, y1, z) for x, z in points]
    polys = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    polys += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    return mesh("outline", verts, polys, mat, bevel)


def annulus(x, z, r0, r1, y0, y1, mat, start=0.0, turn=math.tau, sides=72, bevel=0.02):
    """A ring facing the player, stretched so the pitched camera sees it round."""
    full = turn >= math.tau
    n = max(3, round(sides * turn / math.tau))
    verts, polys = [], []
    for i in range(n + (not full)):
        a = start + turn * i / n
        for r, y in ((r0, y0), (r1, y0), (r1, y1), (r0, y1)):
            verts.append((x + r * math.cos(a), y, z + r * math.sin(a) / math.cos(PITCH)))
    total = len(verts)
    for i in range(n):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            polys.append(tuple(v % total for v in (a, a + 4, b + 4, b)))
    if not full:
        polys += [(0, 1, 2, 3), (total - 1, total - 2, total - 3, total - 4)]
    return mesh("ring", verts, polys, mat, bevel)


def lathe(x, y, profile, mat, sides=36):
    """profile: (radius, z) from the bottom up, spun about a vertical axis."""
    verts, polys = [], []
    for r, z in profile:
        for i in range(sides):
            a = i / sides * math.tau
            verts.append((x + r * math.cos(a), y + r * math.sin(a), z))
    for k in range(len(profile) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            polys.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
    polys += [tuple(reversed(range(sides))), tuple(range((len(profile) - 1) * sides, len(profile) * sides))]
    return mesh("lathe", verts, polys, mat, smooth=True)


def hose(points, radius, mat):
    curve = bpy.data.curves.new("hose", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    curve.materials.append(MATS[mat])
    line = curve.splines.new("NURBS")
    line.points.add(len(points) - 1)
    for point, at in zip(line.points, points):
        point.co = (*at, 1)
    line.use_endpoint_u = True
    line.order_u = 4
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("hose", curve))


def panes(rects, y, mat):
    """Flat rectangles (x0, x1, z0, z1) facing the player, as one mesh."""
    verts, polys = [], []
    for x0, x1, z0, z1 in rects:
        k = len(verts)
        verts += [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        polys.append((k, k + 1, k + 2, k + 3))
    if polys:
        mesh("panes", verts, polys, mat)


def pixels(art, x, z, size, y, inks, gap=0.12):
    """Pixel art, first row on top. inks maps a character to a material."""
    cells = {}
    for row, line in enumerate(art):
        for col, char in enumerate(line):
            if char in inks:
                cx, cz = x + col * size, z + (len(art) - 1 - row) * size
                cells.setdefault(inks[char], []).append((cx, cx + size * (1 - gap), cz, cz + size * (1 - gap)))
    for mat, rects in cells.items():
        panes(rects, y, mat)


def wall(x0, x1, z0, z1, y, mat, holes=(), thick=0.5):
    """A back wall whose holes (x0, x1, z0, z1) let the far layer through."""
    cuts = sorted({x0, x1, *(v for h in holes for v in h[:2])})
    for a, b in zip(cuts, cuts[1:]):
        low = z0
        for h in sorted((h for h in holes if h[0] <= a and h[1] >= b), key=lambda h: h[2]):
            box(a, b, y, y + thick, low, h[2], mat, 0)
            low = h[3]
        box(a, b, y, y + thick, low, z1, mat, 0)


def window_frame(x0, x1, z0, z1, y, mat, across, down=2):
    for x in (x0 - 0.1, x1):
        box(x, x + 0.1, y - 0.12, y + 0.4, z0 - 0.1, z1 + 0.1, mat, 0.02)
    for z in (z0 - 0.1, z1):
        box(x0 - 0.1, x1 + 0.1, y - 0.16, y + 0.4, z, z + 0.1, mat, 0.02)
    for i in range(1, across):
        x = x0 + (x1 - x0) * i / across
        box(x - 0.03, x + 0.03, y - 0.05, y + 0.1, z0, z1, mat, 0.01)
    for i in range(1, down):
        z = z0 + (z1 - z0) * i / down
        box(x0, x1, y - 0.05, y + 0.1, z - 0.03, z + 0.03, mat, 0.01)


def area_light(loc, target, color, watts, across, tall):
    data = bpy.data.lights.new("area", "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = across, tall
    data.energy = watts
    data.color = srgb(color)[:3]
    obj = bpy.data.objects.new("area", data)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    obj.visible_camera = False
    bpy.context.scene.collection.objects.link(obj)


def roof(x0, x1):
    """Keeps the moon out of the halls. The camera doesn't see it."""
    obj = box(x0, x1, -14, 6, 8.3, 8.5, "dark", 0)
    obj.visible_camera = False
    obj.visible_diffuse = False
    obj.visible_glossy = False


def ledge(name, mat="steel", lip="hazard", back=1.3, thick=0.16, light=0x5aa2ff, watts=16.2):
    x0, x1, z, y = LEDGES[name]
    box(x0, x1, y, back, z - thick, z, mat, 0.02)
    box(x0 - 0.02, x1 + 0.02, y - 0.05, y + 0.1, z - thick - 0.05, z + 0.015, lip, 0.02)
    for i in range(max(1, round((x1 - x0) / 1.6))):
        x = x0 + 0.8 + i * 1.6
        if x < x1:
            lamp_light((x, y + 0.2, z + 1.1), light, watts, 0.4)
    return x0, x1, z, y


def hang_lamp(x, z, color=0x4696ff, watts=756, y=1.0):
    tube((x, y, 9), (x, y, z + 0.3), 0.03, "dark", sides=6)
    tube((x, y, z + 0.3), (x, y, z), 0.12, "dark", 0.42)
    ball((x, y, z - 0.02), 0.2, "lamp", 0.5)
    spot((x, y - 0.1, z - 0.15), (x, y - 0.2, 0), color, watts, 76)
    lamp_light((x, y - 0.1, z - 0.3), color, 30)


def beacon(x, y, z, watts=30, mat="alarm", radius=0.09, color=0xff3020):
    ball((x, y, z), radius, mat)
    lamp_light((x, y - 0.35, z), color, watts, 0.08)


def parcel(x, y, z, w, h, mat=None, tape="paper"):
    mat = mat or dice.choice(("card", "card", "card dark"))
    box(x, x + w, y, y + 0.6, z, z + h, mat, 0.02)
    box(x + w * 0.42, x + w * 0.58, y - 0.012, y + 0.61, z, z + h + 0.012, tape, 0)
    if w > 0.45:
        box(x + w * 0.64, x + w * 0.92, y - 0.014, y, z + h * 0.5, z + h * 0.82, "paper", 0)


def smile(x, z, r, y, mat, thick=0.09, mood=1):
    """M.U.M.'s logo: two eyes and a smile. mood -1 turns it over."""
    start = math.pi * 1.12 if mood > 0 else math.pi * 0.12
    annulus(x, z + (0 if mood > 0 else -r * 1.1), r - thick, r, y - 0.05, y, mat, start, math.pi * 0.76, 48, 0)
    for side in (-1, 1):
        annulus(x + side * r * 0.42, z + r * 0.35, 0.001, thick * 1.25, y - 0.05, y, mat, 0, math.tau, 20, 0)


def dish(x, y, z, r):
    tube((x, y, z), (x + 0.0, y, z + r), 0.05, "dark", sides=8)
    tube((x - r * 0.15, y - 0.12, z + r * 1.1), (x - r * 0.55, y - 0.35, z + r * 1.35), r * 0.25, "hull dark", r, 28)
    tube((x - r * 0.5, y - 0.33, z + r * 1.32), (x - r * 1.1, y - 0.75, z + r * 1.72), 0.025, "dark", sides=6)
    ball((x - r * 1.1, y - 0.75, z + r * 1.72), 0.07, "alarm")


def engine(x0, x1, z):
    """A lift engine with a deck bolted on top."""
    x, r = (x0 + x1) / 2, (x1 - x0) / 2
    box(x0, x1, FLOOR_NEAR, 1.9, z - 0.16, z, "steel", 0.03)
    box(x0 - 0.03, x1 + 0.03, FLOOR_NEAR - 0.06, FLOOR_NEAR + 0.14, z - 0.26, z + 0.02, "hazard", 0.03)
    for k in range(3):
        cx = x - r * 0.6 + k * r * 0.6
        outline([(cx - 0.1, z), (cx + 0.1, z), (cx + 0.1, z + 0.03), (cx - 0.1, z + 0.03)], 0.5, 1.5, "hull dark", 0.01)
    for bx in (x0 + 0.12, x1 - 0.12):
        for y in (0.0, 0.8, 1.6):
            ball((bx, y, z), 0.05, "brass", 0.6)
    b = r * 0.86
    lathe(x, 0.2, [(b * 0.5, z - 2.5), (b * 0.62, z - 2.2), (b * 0.66, z - 1.95), (b * 0.9, z - 1.8), (b, z - 1.3),
                   (b, z - 0.8), (b * 0.92, z - 0.45), (b * 0.97, z - 0.2)], "hull")
    for dz, k in ((-0.55, 0.99), (-1.05, 1.03), (-1.55, 1.0)):
        tube((x, 0.2, z + dz - 0.05), (x, 0.2, z + dz + 0.05), b * k, "brass", sides=36)
    for i in range(7):
        a = math.pi * (1.08 + i * 0.14)
        px, py = x + b * 1.0 * math.cos(a), 0.2 + b * 1.0 * math.sin(a)
        box(px - 0.05, px + 0.05, py - 0.06, py + 0.1, z - 0.98, z - 0.62, "dark", 0.01)
    tube((x, 0.2, z - 2.45), (x, 0.2, z - 3.3), b * 0.5, "plume", b * 0.12)
    tube((x, -0.35, z - 2.4), (x, -0.35, z - 3.2), b * 0.24, "plume core", 0.02)
    lamp_light((x, -b - 0.7, z - 2.5), 0x58c0ff, 60, 0.3)
    beacon(x0 + 0.1, FLOOR_NEAR - 0.1, z - 0.14, 8, "cyan", 0.06, 0x40d0ff)
    beacon(x1 - 0.1, FLOOR_NEAR - 0.1, z - 0.14, 8, "cyan", 0.06, 0x40d0ff)


def cursor_hand(x, z, s, y):
    """The figurehead: a gilded pointing hand, the kind that hovers over a button."""
    box(x + 5 * s, x + 12 * s, y, y + 0.5, z - 3 * s, z + 3.2 * s, "brass", 0.08)
    tube((x, y + 0.2, z + 2.3 * s), (x + 7 * s, y + 0.2, z + 2.3 * s), 0.95 * s, "brass", sides=16)
    ball((x, y + 0.2, z + 2.3 * s), 0.95 * s, "brass")
    for i, dz in enumerate((0.5, -1.1, -2.6)):
        tube((x + 4 * s, y - 0.06, z + dz * s), (x + 7 * s, y - 0.06, z + dz * s), 0.82 * s, "brass", sides=14)
        ball((x + 4 * s, y - 0.06, z + dz * s), 0.82 * s, "brass")
    tube((x + 9 * s, y + 0.1, z + 3 * s), (x + 6.6 * s, y + 0.1, z + 5.4 * s), 0.85 * s, "brass", sides=14)
    ball((x + 6.6 * s, y + 0.1, z + 5.4 * s), 0.85 * s, "brass")
    box(x + 12 * s, x + 14 * s, y - 0.12, y + 0.62, z - 3.6 * s, z + 3.8 * s, "hull dark", 0.05)


def prow():
    box(1.2, 6.0, FLOOR_NEAR, 2.6, -0.2, 0, "steel", 0.03)
    box(1.17, 6.03, FLOOR_NEAR - 0.06, FLOOR_NEAR + 0.14, -0.3, 0.02, "hazard", 0.03)
    outline([(1.25, -0.2), (1.5, -0.75), (2.2, -1.35), (3.4, -1.95), (4.6, -2.35), (5.6, -2.5), (5.9, -2.2), (5.95, -0.2)],
            FLOOR_NEAR + 0.12, 2.4, "hull", 0.05)
    outline([(1.4, -0.42), (1.5, -0.62), (5.96, -0.62), (5.96, -0.42)], FLOOR_NEAR + 0.02, 0, "brass", 0.02)
    cursor_hand(0.1, -0.75, 0.1, FLOOR_NEAR + 0.3)
    for i in range(4):
        x = 2.75 + i * 0.8
        tube((x, FLOOR_NEAR + 0.02, -1.0), (x, 0, -1.0), 0.2, "brass", sides=20)
        tube((x, FLOOR_NEAR, -1.0), (x, 0, -1.0), 0.13, "window", sides=20)
        lamp_light((x, FLOOR_NEAR - 0.35, -1.0), 0x2a86ff, 9)
    tube((5.45, -1.25, -0.5), (5.45, -1.25, -0.95), 0.035, "dark", sides=8)
    annulus(5.45, -1.02, 0.07, 0.13, -1.3, -1.2, "rust", sides=20)
    tube((5.45, -1.25, -1.12), (5.45, -1.25, -1.95), 0.07, "rust", sides=8)
    tube((5.2, -1.25, -1.3), (5.7, -1.25, -1.3), 0.05, "rust", sides=8)
    annulus(5.45, -1.5, 0.34, 0.48, -1.33, -1.17, "rust", math.pi * 1.08, math.pi * 0.84, 32)
    # Landing pad paint: a parcel-shaped target.
    for x0, x1, y0, y1 in ((2.2, 5.0, 0.1, 0.24), (2.2, 5.0, 1.9, 2.04), (2.2, 2.34, 0.1, 2.0), (4.86, 5.0, 0.1, 2.0), (3.5, 3.7, 0.1, 2.0)):
        box(x0, x1, y0, y1, 0, 0.012, "lemon", 0)
    for x in (1.45, 2.9, 4.3, 5.75):
        beacon(x, 2.35, 0.1, 9, "cyan", 0.07, 0x40d0ff)
    lattice(1.7, 2.2, 2.4, 0, 6.2, "girder", 11, 0.045)
    beacon(1.95, 2.4, 6.35, 25)
    dish(1.95, 2.3, 3.0, 0.62)
    for z, half in ((4.9, 0.9), (5.5, 0.6)):
        tube((1.95 - half, 2.35, z), (1.95 + half, 2.35, z), 0.03, "dark", sides=6)
    lamp_post(5.0, 2.2, 0, 3.5)
    tube((3.75, 2.3, 0), (3.75, 2.3, 3.7), 0.04, "dark", sides=8)
    for i in range(5):
        tube((3.75 + i * 0.22, 2.3, 3.6 - i * 0.05), (3.97 + i * 0.22, 2.3, 3.55 - i * 0.05), 0.2 - i * 0.02, "coral" if i % 2 == 0 else "paper", 0.18 - i * 0.02)
    sign("MIND THE GAP\n(9 KM)", 2.35, 2.2, 1.1, 0.21, "dark", "led amber", 0.12)
    for x in (2.6, 3.7):
        tube((x, 2.25, 0), (x, 2.25, 1.15), 0.04, "dark", sides=8)
    wisp(2.3, -0.2, -2.6, 2.6, 0.95)
    wisp(4.9, 0.8, -3.2, 3.0, 0.9)


def engines():
    lattice(5.6, HULL_X, 2.6, -0.75, -0.1, "girder", 11, 0.06)
    lattice(9.9, HULL_X, 2.9, 1.0, 1.5, "girder", 6, 0.05)
    engine(7.5, 10.2, 1.05)
    engine(11.6, 13.2, 0.4)
    x0, x1, z, y = ledge("gantry", back=1.6)
    for x in (9.1, 12.0):
        lattice(x - 0.18, x + 0.18, 1.8, 0.2, 5.4, "girder", 11, 0.035)
        beacon(x, 1.8, 5.5, 18)
    railing(x0 + 0.1, x1 - 0.1, 1.5, z, 0.75)
    dish(12.0, 1.7, 3.95, 0.5)
    for a, b in (((9.1, 1.8, 5.3), (6.0, 2.4, 0)), ((12.0, 1.8, 5.3), (HULL_X, 2.4, 6.5)), ((9.1, 1.8, 5.2), (12.0, 1.8, 5.2))):
        hose([a, tuple((p + q) / 2 - (0.35 if i == 2 else 0) for i, (p, q) in enumerate(zip(a, b))), b], 0.018, "dark")
    sign("LIFT ENGINE 2 OF 1", 9.25, 1.42, z + 0.95, 0.2, "hull dark", "led amber", 0.1)
    wisp(7.0, 1.6, -2.9, 2.6, 0.9)
    wisp(10.9, 1.0, -2.7, 2.2, 1.3)
    wisp(13.7, 1.4, -2.7, 2.4, 1.6)
    wisp(12.9, 2.4, 0.2, 1.3, 0.55)


def under_floor(x0, x1, top, lip, slab, back):
    """The cut edge of a deck with a recess below it. ramps pass top as a (z0, z1) pair."""
    z0, z1 = top if isinstance(top, tuple) else (top, top)
    outline([(x0, z0 - 0.42), (x1, z1 - 0.42), (x1, z1), (x0, z0)], FLOOR_NEAR, FLOOR_FAR, slab, 0.02)
    outline([(x0, z0 - 0.22), (x1, z1 - 0.22), (x1, z1 + 0.02), (x0, z0 + 0.02)], FLOOR_NEAR - 0.08, FLOOR_NEAR + 0.14, lip, 0.02)
    outline([(x0, -4.5), (x1, -4.5), (x1, z1 - 0.3), (x0, z0 - 0.3)], 0.1, 0.5, back, 0)


def pillars(x0, x1, step, top, mat, wide=0.36):
    x = x0
    while x < x1 - wide / 2:
        box(x, x + wide, FLOOR_NEAR - 0.06, 0.2, -4.5, top - 0.3, mat, 0.04)
        x += step


def customs():
    end = OFFICE_X
    under_floor(HULL_X, 25.3, 0, "hazard", "steel", "hull dark")
    under_floor(25.3, end, (0, OFFICE_Z), "hazard", "steel", "hull dark")
    # The sorting belt below the floor.
    box(HULL_X, end, -0.95, 0.1, -1.95, -1.75, "belt", 0.03)
    box(HULL_X, end, -1.0, -0.9, -2.02, -1.7, "steel", 0.02)
    x = HULL_X + 0.4
    while x < end - 1:
        w = dice.uniform(0.4, 0.95)
        parcel(x, -0.75, -1.75, w, dice.uniform(0.35, 0.85))
        x += w + dice.uniform(0.1, 0.7)
    x = HULL_X + 0.15
    while x < end:
        tube((x, -1.05, -1.86), (x, -0.9, -1.86), 0.07, "dark", sides=12)
        x += 0.42
    pillars(HULL_X, end, 3.2, 0, "hull")
    for i in range(4):
        x = HULL_X + 1.9 + i * 3.2
        beacon(x, -0.75, -0.55, 16, "lamp", 0.08, 0x3a8fff)

    holes = [(16.7, 19.7, 3.5, 5.6), (22.6, 24.4, 4.35, 5.9)]
    wall(HULL_X, end, -0.4, 8, 3.2, "teal tile", holes)
    window_frame(*holes[0], 3.2, "girder", 4)
    window_frame(*holes[1], 3.2, "girder", 2)
    wisp(18.9, 3.3, 3.45, 1.5, 0.75)
    box(HULL_X, end, 3.02, 3.4, 0, 0.5, "dark", 0.03)
    box(HULL_X - 0.05, HULL_X + 0.85, 2.0, 3.8, -4.5, 8, "hull", 0.08)
    box(HULL_X + 0.1, HULL_X + 0.7, 1.86, 2.2, 0, 8, "hull dark", 0.05)
    box(HULL_X - 0.15, HULL_X + 0.95, 1.8, 2.4, 0, 0.5, "hazard", 0.04)
    for z in (1.4, 2.6, 3.8, 5.0):
        beacon(HULL_X + 0.4, 1.8, z, 12, "cyan" if z < 3 else "alarm", 0.08, 0x40d0ff if z < 3 else 0xff3020)
    for row in range(2):
        for col in range(6):
            x, z = 15.75 + col * 0.92, 0.55 + row * 0.95
            box(x, x + 0.92, 2.75, 3.2, z - 0.05, z + 0.03, "wood", 0.01)
            box(x - 0.03, x + 0.03, 2.75, 3.2, z, z + 0.92, "wood", 0.01)
            if dice.random() < 0.8:
                parcel(x + 0.12, 2.85, z + 0.03, dice.uniform(0.35, 0.65), dice.uniform(0.3, 0.7))
    box(15.72, 21.3, 2.7, 3.2, 2.42, 2.54, "wood", 0.02)

    # The conveyor you can stand on.
    x0, x1, z, y = ledge("belt", "belt", back=1.6, thick=0.2)
    for i in range(int((x1 - x0) / 0.3)):
        tube((x0 + 0.15 + i * 0.3, y - 0.09, z - 0.13), (x0 + 0.15 + i * 0.3, y, z - 0.13), 0.075, "steel", sides=12)
    for x in (x0 + 0.3, (x0 + x1) / 2, x1 - 0.3):
        box(x - 0.07, x + 0.07, 1.2, 1.4, 0, z - 0.2, "girder", 0.02)
    for x, w, h in ((17.35, 0.7, 0.5), (18.3, 0.5, 0.75), (19.15, 0.9, 0.42), (20.25, 0.6, 0.6)):
        parcel(x, 0.95, z, w, h)

    # The X-ray scanner, whose lid is part of the upper conveyor.
    x0, x1, z, y = ledge("scanner", "belt", back=1.5, thick=0.2)
    box(21.8, 24.6, 0.55, 2.4, 0, z - 0.2, "hull", 0.08)
    box(21.7, 24.7, 0.45, 2.45, 0, 0.35, "hazard", 0.03)
    box(22.0, 24.4, 0.46, 0.7, 0.95, 2.6, "dark", 0.05)
    box(22.12, 24.28, 0.44, 0.6, 1.07, 2.48, "screen", 0)
    duck = ["...........www..", "..........wwkww.", "..........wwwwoo", "..w.......wwww..", "..www....wwww...", "..wwwwwwwwwwww..",
            "...wwwbbbbwwww..", "...wwwwbbwwwww..", "....wwwwwwwww...", "......wwwww....."]
    pixels(duck, 22.42, 1.28, 0.1, 0.43, {"w": "led cyan", "b": "led blue", "o": "led amber"}, 0.05)
    panes([(22.22, 22.3, 1.17, 2.38), (24.1, 24.18, 1.17, 2.38), (22.22, 24.18, 1.17, 1.21), (22.22, 24.18, 2.34, 2.38)], 0.43, "led blue")
    lamp_light((23.2, -0.2, 1.8), 0x40c8ff, 40, 0.5)
    sign("CONTENTS: CLASSIFIED", 21.95, 0.44, 0.5, 0.2, None, "led amber", 0.05)
    for i in range(int((x1 - x0) / 0.3)):
        tube((x0 + 0.15 + i * 0.3, y - 0.09, z - 0.13), (x0 + 0.15 + i * 0.3, y, z - 0.13), 0.075, "steel", sides=12)
    tube((24.72, 1.2, z), (24.72, 1.2, 9), 0.04, "dark", sides=8)
    box(26.6, 26.85, 1.2, 3.2, z - 0.4, z - 0.15, "girder", 0.02)
    for x, w, h in ((22.3, 0.8, 0.55), (24.0, 0.55, 0.8), (25.8, 0.75, 0.6)):
        parcel(x, 0.85, z, w, h)
    outline([(20.35, 4.7), (21.05, 4.7), (21.35, 8.5), (20.05, 8.5)], 1.7, 2.5, "hull", 0.05)
    box(20.3, 21.1, 1.65, 2.55, 4.55, 4.75, "hazard", 0.03)

    sign("NOW SERVING: 4\nYOU ARE: 9,212,881", 24.75, 3.1, 4.15, 0.21, "dark", "led red", 0.14)
    sign("ANYTHING TO DECLARE?\nTOO LATE.", 16.4, 3.05, 2.72, 0.2, "hull dark", "led white", 0.1)
    for x in (24.9, 26.1, 27.1):
        base = max(0, (x - 25.3) * 0.432)
        tube((x, 1.8, base), (x, 1.8, base + 0.95), 0.045, "brass", sides=10)
        tube((x, 1.8, base), (x, 1.8, base + 0.05), 0.18, "brass", sides=16)
        ball((x, 1.8, base + 0.98), 0.08, "brass")
    hose([(24.9, 1.8, 0.9), (25.5, 1.8, 0.62), (26.1, 1.8, 1.25)], 0.05, "velvet")
    hose([(26.1, 1.8, 1.25), (26.6, 1.8, 1.05), (27.1, 1.8, 1.7)], 0.05, "velvet")
    for x in (16.5, 21.3, 24.5):
        hang_lamp(x, 4.55 if x < 24 else 5.0, 0x529dff, 1008)
    pipe_run([(15.4, 2.7, 6.05), (27.4, 2.7, 6.05)], 0.17, "pipe", 1.5)
    pipe_run([(21.9, 2.9, 6.5), (21.9, 2.9, 3.2)], 0.1, "copper", 1.1)
    area_light((21, -5, 6), (21, 2, 1.5), 0x8fd0d8, 330, 11, 2)


def poster(x, z, picture, words, ink="socket", paper="paper"):
    box(x, x + 1.5, 2.98, 3.2, z, z + 1.95, "dark", 0.03)
    box(x + 0.07, x + 1.43, 2.95, 3.1, z + 0.07, z + 1.88, paper, 0)
    picture(x + 0.15, z + 0.75)
    sign(words, x + 0.06, 2.97, z + 0.06, 0.2, None, ink, 0.07)


def sunrise(x, z):
    box(x, x + 1.2, 2.93, 2.96, z, z + 1.05, "sky", 0)
    annulus(x + 0.6, z + 0.22, 0.001, 0.36, 2.9, 2.93, "lemon", 0, math.pi, 40, 0)
    outline([(x, z), (x + 1.2, z), (x + 1.2, z + 0.2), (x + 0.7, z + 0.34), (x, z + 0.14)], 2.87, 2.91, "lime", 0)


def branch(x, z, cat=True, mood="sky"):
    box(x, x + 1.2, 2.93, 2.96, z, z + 1.05, mood, 0)
    tube((x, 2.88, z + 0.8), (x + 1.2, 2.88, z + 0.9), 0.05, "timber", sides=8)
    tube((x + 0.75, 2.88, z + 0.86), (x + 1.05, 2.88, z + 1.03), 0.025, "timber", sides=6)
    if cat:
        ball((x + 0.55, 2.86, z + 0.55), 0.17, "fur")
        ball((x + 0.55, 2.86, z + 0.25), 0.13, "fur", 1.6)
        hose([(x + 0.6, 2.86, z + 0.1), (x + 0.8, 2.86, z + 0.04), (x + 0.82, 2.86, z + 0.3), (x + 0.95, 2.86, z + 0.36)], 0.03, "fur")
        for side in (-1, 1):
            tube((x + 0.55 + side * 0.08, 2.84, z + 0.35), (x + 0.55 + side * 0.17, 2.84, z + 0.88), 0.045, "fur", sides=8)
            outline([(x + 0.55 + side * 0.1 - 0.08, z + 0.64), (x + 0.55 + side * 0.1 + 0.08, z + 0.64), (x + 0.55 + side * 0.15, z + 0.84)], 2.76, 2.9, "fur", 0)
            ball((x + 0.55 + side * 0.07, 2.69, z + 0.57), 0.03, "socket")


def eye(x, z):
    box(x, x + 1.2, 2.93, 2.96, z, z + 1.05, "socket", 0)
    annulus(x + 0.6, z + 0.52, 0.001, 0.4, 2.88, 2.93, "velvet", 0, math.tau, 40, 0)
    annulus(x + 0.6, z + 0.52, 0.12, 0.24, 2.86, 2.9, "led red", 0, math.tau, 32, 0)
    annulus(x + 0.6, z + 0.52, 0.001, 0.05, 2.86, 2.9, "led white", 0, math.tau, 16, 0)
    lamp_light((x + 0.6, 2.3, z + 0.5), 0xff3020, 22, 0.1)


TOYS = ("coral", "lemon", "sky", "grape", "lime", "mint")


def beanbag(x, y, z, r, mat, lean=14):
    shape = [(0.72, 0), (0.94, 0.14), (1.0, 0.34), (0.95, 0.56), (0.78, 0.82), (0.55, 1.08), (0.3, 1.28), (0.12, 1.4), (0.1, 1.46), (0.17, 1.56)]
    bag = lathe(0, 0, [(a * r, b * r) for a, b in shape], mat)
    bag.location = (x, y, z)
    bag.rotation_euler = (math.radians(-10), math.radians(lean), 0)


def office():
    x0, x1, z = OFFICE_X, 36.5, OFFICE_Z
    under_floor(x0, x1, z, "coral", "paper", "rack")
    under_floor(x1, NAVE_X, (z, 0), "brass", "stone", "rack")
    row = 0
    level_z = -2.75
    while level_z < z - 0.5:
        x = x0 + 0.5 + (row % 2) * 0.16
        while x < x1 - 0.2:
            fast_ball((x, -0.72 + dice.uniform(-.08, .08), level_z + dice.uniform(-.03, .03)), 0.175, dice.choice(TOYS))
            x += 0.33
        level_z += 0.28
        row += 1
    pillars(x0, x1 + 0.3, 2.25, z, "paper", 0.3)
    for zz in (-1.95, -0.6):
        box(x0, x1, FLOOR_NEAR - 0.02, FLOOR_NEAR + 0.08, zz, zz + 0.09, "paper", 0.02)
    for i in range(4):
        lamp_light((x0 + 1.3 + i * 2.25, -2.0, -0.4), 0x72afff, 46.8, 0.4)
    pillars(x1 + 0.3, NAVE_X, 1.0, 0.4, "stone")

    holes = [(28.3, 30.9, 4.25, 5.9)]
    wall(x0, 34.6, -0.4, 8, 3.2, "mint", holes)
    wall(34.6, NAVE_X, -0.4, 8, 3.2, "velvet")
    window_frame(*holes[0], 3.2, "paper", 3, 1)
    box(x0 - 0.1, x0 + 0.5, 2.1, 3.4, z, 8, "paper", 0.06)
    box(x0, x0 + 0.4, 2.0, 2.3, z, 8, "coral", 0.04)
    for k, mat in enumerate(("coral", "lemon", "sky")):
        box(x0 + 0.5, 34.6, 3.14, 3.2, z + 1.35 + k * 0.17, z + 1.52 + k * 0.17, mat, 0)
    box(x0 + 0.5, NAVE_X, 3.0, 3.3, z - 0.4, z + 0.16, "dark", 0.02)
    px0, px1 = 28.35, 32.55
    box(px0, px1, 1.0, 1.2, z, z + 0.62, "sky", 0.05)
    tube((px0, 1.05, z + 0.64), (px1, 1.05, z + 0.64), 0.1, "lemon", sides=14)
    for x in (px0, px1):
        tube((x, 1.05, z + 0.64), (x, 2.95, z + 0.64), 0.1, "lemon", sides=14)
    for r in range(8):
        for c in range(16):
            fast_ball((px0 + 0.2 + c * 0.265 + (r % 2) * 0.1, 1.28 + r * 0.22, z + 0.56 + dice.uniform(0, 0.16) + r * 0.03), 0.16, dice.choice(TOYS))
    cx, cy, turns = 31.75, 2.3, 26
    helix = [(cx + 0.55 * math.cos(i * 0.5 + 2.9), cy + 0.5 * math.sin(i * 0.5 + 2.9), z + 1.0 + i * 0.235) for i in range(turns)]
    for i, (a, b) in enumerate(zip(helix, helix[1:])):
        tube(a, b, 0.31, "coral" if i // 3 % 2 else "lemon", sides=18)
        fast_ball(b, 0.31, "coral" if i // 3 % 2 else "lemon")
    tube((cx, cy, z), (cx, cy, 8), 0.09, "paper")
    sign("MANDATORY FUN\n9:00 TO 9:05", 28.45, 0.98, z + 0.03, 0.2, None, "led white", 0.04)

    ax0, ax1, az, ay = ledge("pod", "steel", "sky", back=1.3, watts=1.5)
    for x in (ax0 + 0.15, ax1 - 0.15):
        tube((x, 1.2, az), (x, 1.2, 9), 0.035, "paper", sides=8)
    box(ax0 + 0.6, ax1 - 0.7, 0.95, 1.3, az + 0.62, az + 0.7, "wood", 0.02)
    for x in (ax0 + 0.75, ax1 - 0.85):
        tube((x, 1.1, az), (x, 1.1, az + 0.62), 0.04, "dark", sides=8)
    box(ax0 + 0.95, ax0 + 1.5, 1.1, 1.15, az + 0.78, az + 1.14, "dark", 0.02)
    panes([(ax0 + 1.0, ax0 + 1.45, az + 0.83, az + 1.09)], 1.08, "screen")

    bx0, bx1, bz, by = ledge("mezzanine", "steel", "lemon", back=0.9, watts=1.5)
    for x in (bx0 + 0.2, bx1 - 0.2):
        tube((x, 0.8, z), (x, 0.8, bz - 0.1), 0.07, "paper", sides=12)
    beanbag(33.45, 1.5, z, 0.5, "grape")
    beanbag(34.55, 1.7, z, 0.45, "lime", -12)
    beanbag(35.6, 1.5, z, 0.52, "coral", -16)
    poster(32.75, 3.0, sunrise, "DREAM\nBIG")
    poster(34.45, 3.0, branch, "HANG IN\nTHERE")
    poster(36.15, 2.85, lambda x, zz: branch(x, zz, False, "hull dark"), "THERE IS\nNO CAT")
    tube((36.85, 1.9, 0.75), (36.85, 1.9, 1.2), 0.17, "paper", 0.24)
    for dx, up in ((-0.42, 0.35), (-0.2, 0.75), (0.12, 0.9), (0.4, 0.5)):
        hose([(36.85, 1.9, 1.15), (36.85 + dx * 0.4, 1.9, 1.3 + up), (36.85 + dx, 1.85, 1.35 + up), (36.85 + dx * 1.6, 1.8, 1.0 + up * 0.5)], 0.035, "olive")
    # The logo turns over on the red side.
    smile(37.2, 2.1, 0.42, 3.05, "led red", 0.08, -1)
    lamp_light((37.2, 2.4, 1.9), 0xff3020, 25)
    for x in (29.6, 34.3):
        hang_lamp(x, 5.35, 0x6aabff, 594)
    spot((36.9, 0.8, 6.8), (36.9, 2.6, 3.6), 0xff5a40, 500, 40)
    area_light((31.5, -5, 6), (31.5, 2, 2), 0xe4eeff, 260, 7, 2)


FLOPPY = ["kkkkkkkkkkk", "kbbwwwwbbbk", "kbbwwkwbbbk", "kbbwwkwbbbk", "kbbwwwwbbbk", "kbbbbbbbbbk", "kbyyyyyyybk", "kbywwwwwybk", "kbyyyyyyybk", "kbywwwwwybk", "kkkkkkkkkkk"]
LETTER = ["...........", "kkkkkkkkkkk", "kwyyyyyyywk", "kywyyyyywyk", "kyywyyywyyk", "kyyywywyyyk", "kyyyywyyyyk", "kyyyyyyyyyk", "kkkkkkkkkkk", "...........", "..........."]
PADLOCK = ["...ppppp...", "..pp...pp..", "..p.....p..", "..p.....p..", ".aaaaaaaaa.", ".aaaakaaaa.", ".aaakkkaaa.", ".aaaakaaaa.", ".aaaakaaaa.", ".aaaaaaaaa.", "..........."]
GLASS = {"b": "led blue", "w": "led white", "y": "led amber", "a": "led amber", "p": "led pink", "k": "led night"}


def lancet(x, z, icon, rows=19, cell=0.17):
    """A server rack in the shape of a church window. Its status lights make the picture."""
    cols = 11
    wide = cols * cell
    mid = x + wide / 2
    art = []
    for row in range(rows):
        up = rows - 1 - row
        t = max(0, (up - (rows - 7)) / 7)
        half = cols / 2 * math.sqrt(max(0, 1 - t ** 1.7))
        line = ""
        for col in range(cols):
            inside = abs(col - cols / 2 + 0.5) < half
            from_halo = math.hypot(col - 5, row - 11)
            pick = "v" if (int(from_halo * 1.2) + (col + row) % 2) % 3 else "c" if from_halo > 7.5 else "g"
            char = icon[row - 6][col] if 6 <= row < 17 and icon[row - 6][col] != "." else pick
            line += char if inside else " "
        art.append(line)
    box(x - 0.16, x + wide + 0.16, 2.9, 3.3, z - 0.22, z + (rows - 6) * cell, "rack", 0.04)
    box(x - 0.28, x + wide + 0.28, 2.7, 3.3, z - 0.34, z - 0.16, "rib", 0.04)
    spring = z + (rows - 7) * cell
    points = [(mid + (wide / 2 + 0.12) * math.cos(a), spring + 1.32 * math.sin(a) ** 0.9) for a in [i * math.pi / 16 for i in range(17)]]
    outline(points, 2.95, 3.3, "rack", 0.02)
    for a, b in zip(points, points[1:]):
        tube((a[0], 2.88, a[1]), (b[0], 2.88, b[1]), 0.08, "rib", sides=10)
    for side in (x - 0.12, x + wide + 0.12):
        tube((side, 2.88, z - 0.2), (side, 2.88, spring), 0.08, "rib", sides=10)
    pixels(art, x, z, cell, 2.87, {**GLASS, "v": "led violet", "c": "led cyan", "g": "led night"}, 0.2)
    spot((mid, 2.3, z + 2.2), (mid - 0.3, -0.6, 0), 0x7a6cff, 260, 62)


def column(x):
    box(x - 0.42, x + 0.42, 2.3, 3.3, 0, 0.45, "rib", 0.05)
    for dx, y, r in ((-0.22, 2.75, 0.15), (0.22, 2.75, 0.15), (0, 2.6, 0.2)):
        tube((x + dx, y, 0.4), (x + dx, y, 5.0), r, "rib", sides=18)
    for z in (0.5, 2.7, 4.95):
        tube((x, 2.72, z), (x, 2.72, z + 0.14), 0.44, "brass", sides=24)
    for side in (-1, 1):
        points = [(x + side * (0.1 + 1.35 * (1 - math.cos(a))), 5.0 + 2.0 * math.sin(a)) for a in [i * 0.16 for i in range(10)]]
        for a, b in zip(points, points[1:]):
            tube((a[0], 2.65, a[1]), (b[0], 2.65, b[1]), 0.13, "rib", sides=12)


def low_rack(x, y, z, wide, tall):
    box(x, x + wide, y, y + 0.7, z, z + tall, "rack", 0.03)
    lights = {}
    for row in range(int((tall - 0.1) / 0.17)):
        zz = z + 0.1 + row * 0.17
        box(x + 0.05, x + wide - 0.05, y - 0.02, y + 0.1, zz, zz + 0.12, "hull dark", 0.01)
        for k in range(3):
            if dice.random() < 0.6:
                px = x + 0.12 + k * 0.1
                lights.setdefault(dice.choice(("led green", "led green", "led cyan", "led amber")), []).append((px, px + 0.05, zz + 0.035, zz + 0.085))
    for mat, rects in lights.items():
        panes(rects, y - 0.03, mat)


def old_pc(x, z):
    box(x, x + 0.75, -0.75, -0.2, z, z + 0.24, "paper", 0.03)
    box(x + 0.08, x + 0.67, -0.72, -0.25, z + 0.27, z + 0.8, "paper", 0.05)
    box(x + 0.15, x + 0.6, -0.75, -0.6, z + 0.35, z + 0.73, "screen", 0)
    pixels(["w.w", "...", "www", "w.w"], x + 0.27, z + 0.42, 0.07, -0.76, {"w": "led green"}, 0.05)
    lamp_light((x + 0.37, -1.2, z + 0.5), 0x40e0a0, 5, 0.1)


def nave():
    for x0, x1 in ((NAVE_X, SHAFT[0]), (SHAFT[1], ARENA_X)):
        under_floor(x0, x1, 0, "brass", "stone", "rack")
        n = round((x1 - x0) / 1.9)
        step = (x1 - x0) / n
        for i in range(n + 1):
            px = min(max(x0 + i * step - 0.18, x0), x1 - 0.36)
            box(px, px + 0.36, FLOOR_NEAR - 0.04, 0.2, -4.5, -0.3, "stone", 0.05)
        for i in range(n):
            mid = x0 + (i + 0.5) * step
            r = step / 2 - 0.18
            for k in range(8):
                a0, a1 = math.pi * k / 8, math.pi * (k + 1) / 8
                tube((mid + r * math.cos(a0), FLOOR_NEAR, -1.15 + 0.62 * math.sin(a0)), (mid + r * math.cos(a1), FLOOR_NEAR, -1.15 + 0.62 * math.sin(a1)), 0.09, "rib", sides=10)
            box(mid - r, mid + r, -0.8, 0.1, -2.35, -2.15, "stone", 0.03)
            old_pc(mid - 0.38, -2.15)
    sign("R.I.P. V1.0", 45.05, FLOOR_NEAR - 0.05, -0.66, 0.2, "stone", "led green", 0.07)
    # Torn deck around the coolant shaft.
    for side, x in ((1, SHAFT[0]), (-1, SHAFT[1])):
        for k in range(5):
            z, y = -0.12 - 0.07 * k, -0.9 + 0.75 * k
            hose([(x, y, z), (x + side * 0.2, y, z - 0.02), (x + side * dice.uniform(0.25, 0.4), y, z - dice.uniform(0.1, 0.4))], 0.03, "rust")
        hose([(x, -0.8, -0.35), (x + side * 0.28, -0.85, -0.5), (x + side * 0.22, -0.9, -1.3)], 0.055, "dark")
        beacon(x + side * 0.22, -0.9, -1.35, 14, "led amber", 0.06, 0x2986ff)
        beacon(x - side * 0.25, 2.2, 0.12, 10, "led amber", 0.08, 0x2986ff)
    wisp(43.4, 2.2, -2.9, 2.1, 0.95)

    wall(NAVE_X, ARENA_X, -0.4, 8, 3.3, "stone")
    for x in (38.75, 41.75, 44.95, 49.0):
        column(x)
    lancet(39.3, 2.25, FLOPPY)
    lancet(42.4, 2.25, PADLOCK)
    for x in (39.35, 40.1, 40.85):
        low_rack(x, 1.5, 0, 0.7, 1.35)
    x0, x1, z, y = ledge("racks", "rack", "brass", back=2.2, light=0xb0b8ff, watts=22)
    for x in (42.15, 44.75):
        low_rack(x - 0.35, 2.45, 0, 0.7, 1.3)

    # A chandelier made of a server rack.
    x0, x1, z, y = ledge("chandelier", "rack", "brass", back=1.0, light=0x5aa2ff)
    for x in (x0 + 0.15, x1 - 0.15):
        hose([(x, 0.4, z), ((x0 + x1) / 2 + (x - (x0 + x1) / 2) * 0.5, 0.4, z + 1.6), ((x0 + x1) / 2, 0.4, z + 3.2)], 0.035, "brass")
    tube(((x0 + x1) / 2, 0.4, z + 3.0), ((x0 + x1) / 2, 0.4, 9), 0.05, "brass", sides=8)
    for i in range(5):
        x = x0 + 0.24 + i * (x1 - x0 - 0.48) / 4
        tube((x, y + 0.1, z - 0.2), (x, y + 0.1, z - 0.42), 0.05, "brass", 0.1, sides=12)
        ball((x, y + 0.1, z - 0.46), 0.08, "lamp")
        lamp_light((x, y - 0.1, z - 0.6), 0x4294ff, 28.8, 0.08)

    # The organ, plumbed for coolant.
    count = 15
    for i in range(count):
        x = 45.55 + i * 0.225
        tall = 5.0 - 1.45 * math.sin(math.pi * i / (count - 1)) + 0.1 * (i % 2)
        r = 0.095 if i % 2 else 0.115
        mat = "brass" if i % 2 == 0 else "copper"
        tube((x, 2.45, 2.0), (x, 2.45, 2.35), 0.03, mat, r, sides=16)
        tube((x, 2.45, 2.35), (x, 2.45, tall), r, mat, sides=18)
        tube((x, 2.45, tall - 0.06), (x, 2.45, tall), r * 1.25, mat, sides=18)
        box(x - r * 0.6, x + r * 0.6, 2.3, 2.42, 2.5, 2.62, "socket", 0.01)
    box(45.4, 48.85, 2.15, 3.2, 1.6, 2.02, "wood", 0.05)
    box(45.4, 48.85, 2.3, 3.2, 0, 1.6, "timber", 0.04)
    for i in range(5):
        box(45.6 + i * 0.65, 46.1 + i * 0.65, 2.22, 2.4, 0.3, 1.3, "wood", 0.05)
    area_light((47.1, 1.4, 1.9), (47.1, 2.45, 3.6), 0x50d0ff, 26, 3, 0.2)
    pipe_run([(45.35, 2.6, 5.45), (48.95, 2.6, 5.45)], 0.12, "copper", 0.9)
    x0, x1, z, y = ledge("loft", "wood", "brass", back=2.0, light=0x5aa2ff)
    for x in (x0 + 0.15, x1 - 0.15):
        tube((x, 1.3, 0), (x, 1.3, z - 0.1), 0.08, "brass", sides=12)
    box(46.35, 47.85, 1.45, 1.95, z, z + 0.62, "timber", 0.03)
    panes([(46.45 + i * 0.09, 46.52 + i * 0.09, z + 0.42, z + 0.52) for i in range(15)], 1.43, "led white")
    panes([(46.45 + i * 0.09, 46.52 + i * 0.09, z + 0.28, z + 0.38) for i in range(15) if i % 5 != 2], 1.43, "led pink")
    sign("NOW PLAYING:\nFAN NOISE\nIN D MINOR", 46.23, 2.2, 4.36, 0.2, "timber", "led amber", 0.1)

    box(49.0, 50.35, 1.7, 3.2, 0, 2.98, "timber", 0.05)
    outline([(48.9, 2.95), (50.45, 2.95), (49.68, 3.7)], 1.6, 3.2, "wood", 0.04)
    box(49.15, 50.2, 1.6, 1.8, 0.15, 1.8, "velvet", 0.02)
    tube((49.1, 1.58, 1.83), (50.25, 1.58, 1.83), 0.04, "brass", sides=8)
    sign("CONFESS\nYOUR\nCOOKIES", 49.08, 1.62, 1.92, 0.2, None, "led amber", 0.06)
    lamp_light((49.7, 1.1, 2.3), 0x2a86ff, 39.6)
    for x in (41.0, 48.2):
        spot((x - 2.2, -2.0, 8), (x, 0.4, 0), 0x9fb8ff, 1100, 17, 0.4)
    area_light((44.5, -5, 6), (44.5, 2, 2), 0x6f78ff, 460, 10, 2)


def monitor(x, z, w, kind, y):
    h = w * 0.75
    box(x - w / 2 - 0.06, x + w / 2 + 0.06, y, y + 0.35, z - h / 2 - 0.06, z + h / 2 + 0.06, "dark", 0.03)
    panes([(x - w / 2, x + w / 2, z - h / 2, z + h / 2)], y - 0.01, "screen")
    art = {
        "smile": ["..w...w..", "..w...w..", ".........", ".w.....w.", "..wwwww.."],
        "eye": ["...www...", ".ww.w.ww.", "w..www..w", ".ww.w.ww.", "...www..."],
        "graph": ["........w", "......ww.", "..w..w...", ".w.ww....", "w........"],
        "alert": ["....w....", "....w....", "....w....", ".........", "....w...."],
        "bars": ["w........", "w.w......", "w.w.w....", "w.w.w.w..", "w.w.w.w.w"],
    }[kind]
    ink = {"smile": "led cyan", "eye": "led red", "graph": "led green", "alert": "led red", "bars": "led amber"}[kind]
    s = w / 11
    pixels(art, x - 4.5 * s, z - 2.5 * s, s, y - 0.02, {"w": ink}, 0.05)


def arena():
    box(ARENA_X, LENGTH_M + 1, FLOOR_NEAR, FLOOR_FAR, -4.5, 0, "steel", 0.03)
    quay_face(ARENA_X, LENGTH_M + 1, 0)
    for i in range(3):
        zz = -1.95 - i * 0.17
        hose([(ARENA_X + k * 2.5, FLOOR_NEAR - 0.35, zz + (0.1 if k % 2 else -0.08)) for k in range(9)], 0.07, ("dark", "coral", "dark")[i])
    wall(ARENA_X, LENGTH_M + 1, -0.4, 8, 3.4, "hull dark")
    box(ARENA_X, ARENA_X + 0.9, 2.0, 3.5, 0, 8, "hull", 0.08)
    box(ARENA_X + 0.15, ARENA_X + 0.75, 1.85, 2.2, 0, 8, "girder", 0.05)
    box(ARENA_X - 0.1, ARENA_X + 1.0, 1.75, 2.3, 0, 0.5, "hazard", 0.04)
    for z in (1.6, 3.2, 4.8):
        beacon(ARENA_X + 0.45, 1.8, z, 45, radius=0.12)

    sign("EMPLOYEE OF THE MONTH", 51.65, 3.1, 4.45, 0.24, "dark", "lamp", 0.12)
    for i in range(6):
        x, z = 51.75 + (i % 3) * 1.25, 3.35 - (i // 3) * 1.12 + 0.12
        box(x, x + 1.0, 3.15, 3.4, z - 0.05, z + 0.85, "brass", 0.03)
        box(x + 0.09, x + 0.91, 3.1, 3.3, z + 0.04, z + 0.76, "socket", 0)
        smile(x + 0.5, z + 0.42, 0.24, 3.09, "led cyan" if i < 5 else "led red", 0.055)
    lamp_light((53.4, 1.8, 3.6), 0x5aa2ff, 99, 0.3)
    pipe_run([(51.4, 2.9, 5.5), (57.3, 2.9, 5.5)], 0.18, "pipe", 1.4)
    for x in (56.2, 56.75):
        pipe_run([(x, 2.9, 5.5), (x, 2.9, 0)], 0.13, "copper", 1.3)

    cx, cz = SOCKET_X, SOCKET_Z
    y = SOCKET_Y
    r = SOCKET_R
    annulus(cx, cz, 0.001, r + 0.2, 3.35, 3.4, "socket", bevel=0)
    for k, rr in enumerate((r * 0.35, r * 0.62, r * 0.86)):
        annulus(cx, cz, rr - 0.09, rr, 3.0 - k * 0.3, 3.38, "socket")
    for k in range(12):
        a = k * math.tau / 12
        tube((cx + 0.5 * math.cos(a), 3.2, cz + 0.5 * math.sin(a)), (cx + r * math.cos(a), 2.7, cz + r * math.sin(a) / math.cos(PITCH)), 0.07, "socket", sides=8)
    annulus(cx, cz, 0.001, 0.5, 2.85, 3.38, "socket")
    annulus(cx, cz, r, r + 0.3, y, 3.4, "girder", bevel=0.05)
    annulus(cx, cz, r + 0.3, r + 0.62, y + 0.25, 3.4, "hazard", bevel=0.02)
    annulus(cx, cz, r + 0.62, r + 1.55, y + 0.5, 3.4, "hull", bevel=0.05)
    annulus(cx, cz, r + 1.55, r + 1.75, y + 0.2, 3.4, "brass", bevel=0.04)
    annulus(cx, cz, r + 1.75, r + 2.35, y + 0.75, 3.4, "steel", bevel=0.05)
    for k in range(24):
        a = (k + 0.5) * math.tau / 24
        ca, sa = math.cos(a), math.sin(a) / math.cos(PITCH)
        ball((cx + (r + 0.15) * ca, y, cz + (r + 0.15) * sa), 0.07, "steel")
        for rr in (r + 0.76, r + 1.42):
            ball((cx + rr * ca, y + 0.5, cz + rr * sa), 0.06, "brass")
        tube((cx + (r + 1.6) * ca, y + 0.7, cz + (r + 1.6) * sa), (cx + (r + 2.45) * ca, y + 0.7, cz + (r + 2.45) * sa), 0.16, "girder", sides=8)
    for k in range(8):
        a = (k + 0.5) * math.tau / 8
        ca, sa = math.cos(a), math.sin(a) / math.cos(PITCH)
        beacon(cx + (r + 0.46) * ca, y + 0.1, cz + (r + 0.46) * sa, 34, radius=0.13)
    for a, left, right in ((0.3, "graph", "eye"), (-0.05, "eye", "bars"), (-0.42, "smile", "alert"), (-0.78, "bars", "graph")):
        for side, kind in ((-1, left), (1, right)):
            monitor(cx + side * (r + 1.08) * math.cos(a), cz + (r + 1.08) * math.sin(a) / math.cos(PITCH), 0.74, kind, y + 0.1)
    # Cables that feed the socket.
    for k, (a, out, mat) in enumerate(((2.67, (57.0, 6.6), "dark"), (3.01, (56.9, 5.0), "coral"), (3.37, (56.9, 2.2), "dark"), (3.74, (57.1, 0.25), "teal"),
                                       (4.09, (57.8, 0.12), "dark"), (0.47, (69.6, 6.9), "dark"), (0.13, (70.4, 5.6), "teal"), (6.05, (70.4, 3.4), "coral"),
                                       (5.68, (69.6, 0.2), "dark"), (5.33, (67.2, 0.12), "coral"))):
        ca, sa = math.cos(a), math.sin(a) / math.cos(PITCH)
        start = (cx + (r + 0.2) * ca, cz + (r + 0.2) * sa)
        mid = (cx + (r + 1.5) * ca, cz + (r + 1.5) * sa)
        hose([(start[0], y + 0.4, start[1]), (start[0] + 0.3 * ca, y - 0.35, start[1] + 0.3 * sa), (mid[0], y - 0.45, mid[1] - 0.35),
              ((mid[0] + out[0]) / 2, y - 0.1, (mid[1] + out[1]) / 2 - 0.4), (out[0], y + 0.2, out[1]), (out[0], y + 1.9, out[1])],
             (0.1, 0.07, 0.12)[k % 3], mat)

    for name in ("arena left", "arena right"):
        x0, x1, z, yy = ledge(name, back=1.4)
        for x in (x0 + 0.25, x1 - 0.25):
            box(x - 0.1, x + 0.1, 1.0, 1.25, 0, z - 0.1, "girder", 0.02)
        lattice(x0 + 0.25, x1 - 0.25, 1.15, 0.25, z - 0.4, "girder", 5, 0.035)
    for x in (56.6, 60.0, 66.2, 69.3):
        spot((x, -1.5, 8), (x + (0.8 if x < cx else -0.8), 0.6, 0), 0x6eadff, 1500, 42)
    area_light((53.5, -5, 6), (54, 2, 2), 0x9ab0e8, 260, 6, 2)
    area_light((cx - 4, -6, 7.5), (cx, 2, 3.5), 0xa8c0ff, 700, 7, 2)
    area_light((cx, 0.5, 0.15), (cx, 2.5, 3), 0xff5030, 60, 6, 0.3)


def level():
    SPHERES.clear()
    dice.seed(5)
    rng.seed(7)
    cloud_palette()
    soft("cloud", 0xa9b6d6)
    prow()
    engines()
    customs()
    office()
    nave()
    arena()
    roof(HULL_X, LENGTH_M + 12)
    night()
    return dict(width_px=LENGTH_M * PX_PER_M, height_px=HEIGHT_PX, ground_px=GROUND_PX, pitch=PITCH)


def whale(x, y, z, s):
    """A cargo airship. Somebody in design had seen a whale."""
    n, sides = 18, 28
    verts, polys = [], []
    for i in range(n + 1):
        t = i / n
        r = s * (0.62 * math.sin(math.pi * min(1, t * 1.05) ** 0.62) ** 0.8 * (1 - 0.35 * t) + 0.05)
        lift = s * 0.55 * max(0, t - 0.55) ** 1.6 * 2
        for k in range(sides):
            a = k / sides * math.tau
            dz = math.sin(a)
            verts.append((x + t * 4.4 * s, y + r * math.cos(a), z + lift + r * (dz if dz > 0 else dz * 0.85)))
    for i in range(n):
        for k in range(sides):
            j = (k + 1) % sides
            polys.append((i * sides + k, i * sides + j, (i + 1) * sides + j, (i + 1) * sides + k))
    polys += [tuple(range(sides)), tuple(reversed(range(n * sides, (n + 1) * sides)))]
    mesh("whale", verts, polys, "whale", smooth=True)
    tail_z = z + s * 0.55 * 0.45 ** 1.6 * 2
    tx = x + 4.3 * s
    for up in (1, -1):
        outline([(tx, tail_z - 0.06 * s), (tx + 0.5 * s, tail_z + up * 0.3 * s), (tx + 1.0 * s, tail_z + up * 0.85 * s), (tx + 0.75 * s, tail_z + up * 0.2 * s), (tx + 0.45 * s, tail_z)][::up],
                y - 0.08, y + 0.08, "whale", 0.02)
    outline([(x + 1.25 * s, z - 0.25 * s), (x + 2.2 * s, z - 0.85 * s), (x + 1.95 * s, z - 0.3 * s)], y - 0.62 * s, y - 0.5 * s, "whale", 0.02)
    for k in range(4):
        hose([(x + (0.15 + t * 1.5) * s, y - 0.6 * s * math.sin(0.6 + t * 1.2) - 0.02, z - (0.12 + 0.085 * k + 0.12 * t) * s) for t in (0, 0.33, 0.66, 1)], 0.014, "haze dark")
    ball((x + 0.62 * s, y - 0.6 * s, z + 0.04 * s), 0.055 * s, "far lamp")
    panes([(x + (1.5 + i * 0.22) * s, x + (1.58 + i * 0.22) * s, z + 0.1 * s, z + 0.16 * s) for i in range(9)], y - 0.66 * s, "dot")
    for i in range(4):
        bx = x + (1.25 + i * 0.5) * s
        box(bx, bx + 0.44 * s, y - 0.25, y + 0.25, z - 0.98 * s, z - 0.72 * s, ("haze coral", "haze", "haze teal", "haze")[i], 0.01)
        tube((bx + 0.22 * s, y, z - 0.75 * s), (bx + 0.22 * s, y, z - 0.4 * s), 0.02, "haze dark", sides=6)
    ball((tx + 1.0 * s, y - 0.1, tail_z + 0.86 * s), 0.05, "beacon")


def spire(x, y, base, top, kind):
    mat = "haze"
    if kind == "deco":
        for w, k in ((0.62, 0.45), (0.46, 0.62), (0.3, 0.76)):
            box(x - w, x + w, y - w, y + w, -4, base + (top - base) * k, mat, 0.02)
        tube((x, y, base + (top - base) * 0.74), (x, y, top), 0.16, mat, 0.01, 12)
        panes([(x - 0.5 + c * 0.2, x - 0.43 + c * 0.2, base + r * 0.2, base + 0.1 + r * 0.2) for r in range(8) for c in range(6) if dice.random() < 0.45 and base + r * 0.2 < base + (top - base) * 0.4], y - 0.63, "dot")
    elif kind == "clock":
        box(x - 0.36, x + 0.36, y - 0.36, y + 0.36, -4, top - 0.8, mat, 0.02)
        box(x - 0.44, x + 0.44, y - 0.44, y + 0.44, top - 0.9, top - 0.78, mat, 0.02)
        tube((x, y, top - 0.8), (x, y, top), 0.5, mat, 0.01, 4)
        tube((x, y - 0.4, top - 1.25), (x, y - 0.3, top - 1.25), 0.25, "far lamp", sides=24)
        tube((x, y - 0.42, top - 1.25), (x, y - 0.42, top - 1.07), 0.02, "haze dark", sides=5)
        tube((x, y - 0.42, top - 1.25), (x + 0.11, y - 0.42, top - 1.3), 0.02, "haze dark", sides=5)
    elif kind == "mast":
        box(x - 0.55, x + 0.55, y - 0.4, y + 0.4, -4, base + 0.5, mat, 0.02)
        lattice(x - 0.13, x + 0.13, y, base + 0.5, top - 0.5, mat, 8, 0.025)
        tube((x, y, top - 0.5), (x, y, top), 0.025, mat, sides=6)
        panes([(x - 0.45 + c * 0.24, x - 0.37 + c * 0.24, base + 0.12, base + 0.22) for c in range(4)], y - 0.42, "dot")
    elif kind == "tank":
        for dx in (-0.25, 0.25):
            tube((x + dx, y, 0), (x + dx * 0.8, y, base + 0.6), 0.035, mat, sides=6)
        tube((x, y, base + 0.55), (x, y, top - 0.35), 0.38, mat, sides=20)
        tube((x, y, top - 0.35), (x, y, top), 0.44, mat, 0.02, 20)
    if kind != "tank":
        ball((x, y - 0.05, top), 0.05, "beacon")


def far():
    SPHERES.clear()
    dice.seed(11)
    for name, color in (("far 3", 0x5a6a90), ("far 2", 0x7484ac), ("far 1", 0x93a2c6), ("far 0", 0xa6b2d0),
                        ("haze", 0x4d5c86), ("haze dark", 0x2b3558), ("whale", 0x5d74a0), ("haze coral", 0x7d5a70), ("haze teal", 0x3f7488), ("balloon", 0xa9a6b8)):
        soft(name, color)
    glow("dot", 0x3f92ff, 3)
    glow("far lamp", 0x4f9bff, 0.9)
    glow("beacon", 0xff4030, 6)

    # Rows from the horizon forward: (y, floor, heaps, width range, height range, material)
    for y, floor, count, widths, heights, mat in (
            (22, -0.4, 13, (3.0, 5.5), (0.9, 2.1), "far 3"),
            (15, -0.7, 11, (3.0, 5.5), (0.9, 2.3), "far 2"),
            (9, -1.1, 10, (3.2, 5.5), (0.9, 2.0), "far 1"),
            (3.5, -1.7, 9, (3.6, 5.6), (0.9, 1.9), "far 0")):
        for i in range(count):
            w = dice.uniform(*widths)
            h = heights[0] + (heights[1] - heights[0]) * dice.random() ** 1.5
            cumulus((i + dice.uniform(0.2, 0.8)) * FAR_W / count, y + dice.uniform(-1, 1), floor, w, h, mat, shifts=(-FAR_W, 0, FAR_W))
        for shift in (-1, 0, 1):
            box(shift * FAR_W, (shift + 1) * FAR_W, y + 1.5, y + 2, -4, floor - 0.25, mat, 0)

    for x, y, base, top, kind in ((2.6, 11.5, 0.6, 2.9, "deco"), (4.4, 18, 0.4, 1.9, "mast"), (8.4, 6.5, 0.2, 1.75, "tank"),
                                  (11.2, 12, 0.5, 2.6, "clock"), (12.6, 18, 0.4, 2.4, "deco"), (18.7, 11.8, 0.7, 3.0, "mast"),
                                  (20.4, 18, 0.5, 2.0, "clock"), (24.6, 12, 0.7, 3.3, "deco"), (26.1, 17.5, 0.5, 2.2, "mast"), (30.3, 12, 0.5, 2.3, "clock")):
        spire(x, y, base, top, kind)
    for x, y, w, h in ((29.9, 7.5, 4.2, 1.5), (16.0, 7.5, 3.6, 1.3)):
        cumulus(x, y, -1.1, w, h, "far 1", shifts=(-FAR_W, 0, FAR_W))
    whale(13.4, 7, 3.05, 1.0)
    lamp_light((15.4, 5.2, 2.5), 0x529dff, 81, 0.3)
    # The weather balloon, with a label nobody followed up.
    bx, bz = 28.6, 3.5
    fast_ball((bx, 6, bz), 0.52, "balloon", 1.08)
    tube((bx, 6, bz - 0.72), (bx, 6, bz - 0.5), 0.1, "balloon", 0.04, 12)
    hose([(bx, 6, bz - 0.7), (bx + 0.08, 6, bz - 1.0), (bx - 0.04, 6, bz - 1.3)], 0.014, "haze dark")
    box(bx - 0.2, bx + 0.14, 5.85, 6.1, bz - 1.56, bz - 1.3, "haze coral", 0.02)
    ball((bx - 0.03, 5.8, bz - 1.6), 0.045, "beacon")

    for x, y, z, color, watts in ((2.2, 8, 0.4, 0xff9a60, 60), (11.0, 9, 0.4, 0xff9a60, 70), (24.4, 9.5, 0.5, 0xff9a60, 80),
                                  (17.5, 12.5, 0.6, 0x9a70ff, 160), (30.8, 6.2, 0.2, 0x9a70ff, 90), (6.6, 12.5, 0.6, 0x60c0ff, 90)):
        for shift in (-FAR_W, 0, FAR_W):
            lamp_light((x + shift, y, z), color, watts, 0.5)
    night(3.6, 0.3)
    bpy.data.objects["moon"].rotation_euler = Vector((0.85, 0.2, -0.6)).to_track_quat("-Z", "Y").to_euler()
    return dict(width_px=FAR_W_PX, height_px=FAR_H_PX, ground_px=FAR_H_PX - 26, pitch=math.radians(6))


def px(x):
    return round(x * PX_PER_M)


def spots():
    rows = {name: (px(x0), px(x1), screen_y(z, y)) for name, (x0, x1, z, y) in LEDGES.items()}

    def on_ground(x):
        x0, z0, x1, z1 = next(g for g in GROUND if g[0] <= x <= g[2])
        return screen_y(z0 + (z1 - z0) * (x - x0) / (x1 - x0))

    out = [{"kind": kind, "x": px(x), "y": on_ground(x), "note": note} for kind, x, note in (
        ("start", 3.2, "he drops off the drone onto the painted parcel"),
        ("barrel", 9.6, "on the big engine"),
        ("gag", 12.4, "a penguin with a suitcase, waiting for a flight"),
        ("crate", 16.3, "just inside the hull"),
        ("gag", 19.2, "a customs officer asleep on a rubber stamp, under the belt"),
        ("barrel", 21.4, "beside the scanner"),
        ("enemy", 24.0, "guards the scanner"),
        ("barrel", 28.0, "at the edge of the ball pit"),
        ("gag", 33.4, "a contractor in a beanbag who can't get up"),
        ("crate", 36.0, "below the last poster"),
        ("enemy", 40.6, "in front of the racks"),
        ("barrel", 42.0, "at the lip of the shaft"),
        ("gag", 47.1, "a robot monk dusting a rack"),
        ("crate", 49.4, "outside the confessional"),
        ("barrel", 56.4, "between the left ledge and the boss"),
        ("boss", SOCKET_X, "M.U.M.'s face, centred 230 px above the floor in the socket"))]
    for kind, name, note in (("enemy", "gantry", "a sniper over the engines"), ("crate", "belt", "rides among the parcels"),
                             ("enemy", "scanner", "fires along the upper belt"), ("gag", "pod", "a meeting that could have been an email"),
                             ("enemy", "mezzanine", "under the posters"), ("enemy", "chandelier", "swings over the shaft"),
                             ("gag", "loft", "the organist, a robot dog")):
        x0, x1, y = rows[name]
        out.append({"kind": kind, "x": (x0 + x1) // 2, "y": y, "note": note})
    return sorted(out, key=lambda s: s["x"])


TERRAIN = dict(
    width=px(LENGTH_M), height=HEIGHT_PX,
    floors=[[px(x0), px(x1), screen_y(z0), screen_y(z1)] for x0, z0, x1, z1 in GROUND],
    ledges=[[px(x0), px(x1), screen_y(z, y)] for x0, x1, z, y in LEDGES.values()],
    spots=spots(),
    areas=[{"x0": px(a), "x1": px(b), "name": name} for a, b, name in (
        (0, HULL_X, "PROW"), (HULL_X, OFFICE_X, "CUSTOMS"), (OFFICE_X, NAVE_X, "CULTURE"), (NAVE_X, ARENA_X, "SERVER CATHEDRAL"), (ARENA_X, LENGTH_M, "M.U.M."))])

run({"cloud": level, "cloud_far": far}, TERRAIN)
