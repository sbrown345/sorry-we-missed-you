"""Level 1: a pier, a loading dock, a foundry and a tank yard."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import *  # noqa: E402,F403

LENGTH_M = 72
# x in metres, floor height in metres. bake.py samples the same profile.
GROUND = [(0, 0), (17, 0), (19.5, 0.75), (29.5, 0.75), (32, 0), (72, 0)]


def ground_at(x):
    for (x0, z0), (x1, z1) in zip(GROUND, GROUND[1:]):
        if x <= x1:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return GROUND[-1][1]


def pier():
    box(-1, 17, FLOOR_NEAR, FLOOR_FAR, -0.22, 0, "wood", 0.02)
    box(-1, 17, FLOOR_NEAR - 0.08, FLOOR_NEAR + 0.12, -0.42, 0.03, "timber", 0.03)
    for i in range(8):
        x = 0.6 + i * 2.3
        for y in (FLOOR_NEAR + 0.15, 2.6):
            tube((x, y, -4), (x, y, 0.0 if y > 0 else -0.2), 0.2, "timber", sides=14)
            tube((x, y, -0.95), (x, y, -0.8), 0.23, "dark", sides=14)
        tube((x, FLOOR_NEAR, -0.5), (x + 2.3, FLOOR_NEAR, -1.6), 0.07, "timber", sides=8)
        tube((x, FLOOR_NEAR, -1.6), (x + 2.3, FLOOR_NEAR, -0.5), 0.07, "timber", sides=8)
        if i % 3 == 1:
            tube((x + 1.1, FLOOR_NEAR - 0.05, -0.65), (x + 1.1, FLOOR_NEAR - 0.22, -0.65), 0.34, "dark", sides=24, bevel=0.06)
            tube((x + 1.1, FLOOR_NEAR - 0.05, -0.65), (x + 1.1, FLOOR_NEAR - 0.24, -0.65), 0.15, "rust", sides=20)

    container(2.7, 1.3, 0, 5.4, "red")
    container(3.6, 1.35, 2.42, 5.0, "teal")
    container(9.6, 1.5, 0, 5.2, "mustard")
    sign("FRAGILE-ISH", 10.4, 1.4, 1.25, 0.36, None, "slab")
    crate(8.35, 1.3, 0, 0.95)
    crate(8.5, 1.35, 0.95, 0.7)
    sandbags(0.5, 0.95, 3, 4)
    sandbags(10.8, 0.85, 3, 5)
    barrel(9.0, 0.75, 0)
    barrel(14.95, 0.95, 0, "rust")
    barrel(15.6, 1.1, 0)
    lamp_post(1.6, 1.4)
    lamp_post(9.35, 1.2, height=4.3)
    for x in (2.2, 7.1, 12.2, 16.2):
        tube((x, -0.72, 0), (x, -0.72, 0.42), 0.14, "dark", 0.1)
        tube((x, -0.72, 0.36), (x, -0.72, 0.46), 0.2, "dark")
        tube((x, -0.72, 0.1), (x, -0.72, 0.24), 0.18, "rope")
    # Dock crane: two lattice legs that leave the top of the picture.
    for x in (13.2, 15.6):
        lattice(x, x + 0.8, 2.6, 0, 8.5, "hazard", 9, 0.07)
    box(12.8, 16.8, 2.2, 3.0, 4.6, 5.1, "girder")
    window(14.3, 5.4, 1.4, 0.9, 2.3)
    box(14.0, 16.0, 2.3, 3.2, 5.1, 6.7, "mustard")


def loading_dock():
    ramp(17, 19.5, 0, 0.75, "slab")
    box(19.5, 29.5, FLOOR_NEAR, FLOOR_FAR, -4, 0.75, "slab", 0.03)
    ramp(29.5, 32, 0.75, 0, "slab")
    quay_face(17, 19.4, 0.05)
    quay_face(19.5, 29.5, 0.75)
    quay_face(29.6, 32, 0.05)
    # Brick warehouse behind.
    box(18.6, 30.6, 2.6, 5, 0, 5.4, "brick", 0.04)
    box(18.4, 30.8, 2.35, 5, 5.2, 5.55, "slab", 0.05)
    for x in (18.6, 22.5, 26.4, 30.1):
        box(x, x + 0.5, 2.3, 3, 0, 5.3, "concrete", 0.04)
    for x in (19.7, 23.6, 27.6):
        window(x, 3.35, 1.7, 1.1, 2.6, lit=x != 23.6)
    box(23.4, 26.0, 2.45, 2.8, 0.75, 3.0, "teal", 0.04)
    box(23.2, 26.2, 2.38, 2.7, 3.0, 3.2, "hazard", 0.03)
    box(20.0, 21.2, 2.45, 2.8, 0.75, 2.75, "rust", 0.04)
    box(19.8, 21.5, 1.6, 2.7, 2.85, 2.98, "steel", 0.02, 0)
    pipe_run([(27.2, 2.2, 0.75), (27.2, 2.2, 2.6), (29.6, 2.2, 2.6), (29.6, 2.2, 6.4)], 0.15, "copper", 1.0)
    for x in (20.6, 25.4):
        tube((x, 3.6, 5.5), (x, 3.6, 7.2), 0.36, "rust", 0.3, bevel=0.03)
        tube((x, 3.6, 7.1), (x, 3.6, 7.3), 0.42, "dark")
    box(27.4, 29.2, 3, 4.4, 5.5, 6.4, "steel")
    crate(21.6, 1.35, 0.75, 1.0)
    crate(22.4, 1.5, 0.75, 0.75)
    crate(21.75, 1.4, 1.75, 0.7)
    sandbags_at(26.5, 0.95, 0.75)
    lamp_post(22.9, 1.9, 0.75, 3.7)
    barrel(28.6, 1.4, 0.75, "rust")
    barrel(29.2, 1.25, 0.75, "olive")
    sign("DAYS SINCE\nLAST INCIDENT: 0", 19.75, 2.4, 2.98 + 1.95, 0.2, "slab", "alarm")
    ball((24.7, 2.3, 3.45), 0.1, "alarm")
    lamp_light((24.7, 1.9, 3.4), 0xff3020, 35)


def foundry():
    box(32, 50, FLOOR_NEAR, FLOOR_FAR, -4, 0, "steel", 0.03)
    quay_face(32, 50, 0)
    box(32, 50, 3.2, 3.6, 0, 9, "cladding", 0.0)
    box(32, 50, 3.02, 3.4, 0, 1.3, "concrete", 0.03)
    # Portals the player walks through.
    for x in (31.9, 49.4):
        box(x, x + 0.7, 2.5, 3.4, 0, 9, "concrete", 0.06)
        box(x + 0.08, x + 0.62, 2.3, 2.6, 0, 9, "girder", 0.04)
        box(x - 0.1, x + 0.8, 2.15, 2.6, 0, 0.5, "hazard", 0.04)
    for x in (36.2, 40.6, 45.0):
        box(x, x + 0.34, 2.85, 3.2, 0, 9, "girder", 0.03)
        for z in (1.6, 3.2, 4.8, 6.4):
            box(x - 0.08, x + 0.42, 2.8, 2.95, z, z + 0.28, "girder", 0.02)
    lattice(32, 50, 2.3, 5.75, 6.5, "girder", 16, 0.07)
    lattice(32, 50, 1.1, 6.6, 7.4, "girder", 16, 0.08)
    # Catwalk.
    box(33.2, 39.9, 2.2, 3.1, 3.0, 3.12, "steel", 0.02)
    railing(33.2, 39.9, 2.2, 3.1)
    box(45.8, 49.3, 2.2, 3.1, 3.4, 3.52, "steel", 0.02)
    railing(45.8, 49.3, 2.2, 3.5)
    # Furnace.
    box(41.2, 44.7, 1.9, 3.3, 0, 3.5, "brick", 0.06)
    box(41.0, 44.9, 1.75, 3.3, 3.4, 3.7, "steel", 0.04)
    tube((42.95, 2.6, 3.6), (42.95, 2.6, 9), 0.75, "rust", 0.6, bevel=0.04)
    box(42.0, 43.9, 1.72, 2.2, 0.55, 2.05, "dark", 0.05)
    box(42.2, 43.7, 1.68, 2.1, 0.72, 1.88, "furnace", 0)
    for i in range(6):
        px = 42.3 + i * 0.26
        tube((px, 1.62, 0.7), (px, 1.62, 1.9), 0.04, "dark", sides=8)
    lamp_light((42.95, 0.9, 1.3), 0xff6a18, 330, 0.5)
    # Boilers and plumbing.
    tank(34.6, 2.3, 0, 0.85, 2.3, "copper", 3)
    tank(38.5, 2.4, 0, 0.7, 2.1, "pipe", 3)
    pipe_run([(34.6, 2.2, 2.4), (34.6, 2.2, 4.6), (41.5, 2.2, 4.6), (41.5, 2.2, 3.6)], 0.16, "copper", 1.1)
    pipe_run([(38.5, 2.5, 2.2), (38.5, 2.5, 5.2), (49.4, 2.5, 5.2)], 0.13, "pipe", 1.3)
    tube((47.4, 2.95, 2.1), (47.4, 3.2, 2.1), 1.05, "dark", sides=36, bevel=0.05)
    tube((47.4, 2.85, 2.1), (47.4, 3.2, 2.1), 0.2, "steel", sides=20, bevel=0.03)
    for i in range(6):
        t = i / 6 * math.tau
        tube((47.4, 2.9, 2.1), (47.4 + 0.92 * math.cos(t), 2.92, 2.1 + 0.92 * math.sin(t)), 0.07, "steel", 0.17, sides=6)
    for x in (33.6, 37.3, 39.7, 46.3):
        tube((x, 1.2, 7.2), (x, 1.2, 5.1), 0.03, "dark", sides=6)
        tube((x, 1.2, 5.15), (x, 1.2, 4.85), 0.12, "dark", 0.42)
        ball((x, 1.2, 4.83), 0.2, "lamp", 0.5)
        spot((x, 1.1, 4.7), (x, 0.9, 0), 0x4696ff, 1100, 74)
        lamp_light((x, 1.0, 4.5), 0x4294ff, 81)
    crate(36.6, 1.6, 0, 0.9)
    barrel(45.6, 1.4, 0, "rust")
    barrel(46.3, 1.6, 0, "olive")
    box(32.0, 50, 0.3, 1.0, 7.35, 9, "cladding", 0)


def citadel():
    box(50, 73, FLOOR_NEAR, FLOOR_FAR, -4, 0, "concrete", 0.03)
    quay_face(50, 73, 0)
    for x in (51.7, 54.9):
        tank(x, 3.4, 0, 1.45, 4.2, "olive" if x < 53 else "steel", 5)
    pipe_run([(51.7, 1.6, 0.6), (57.8, 1.6, 0.6), (57.8, 1.6, 3.0), (60, 1.6, 3.0)], 0.17, "pipe", 1.2)
    pipe_run([(50.4, 1.9, 5.2), (57, 1.9, 5.2), (57, 2.4, 0)], 0.12, "copper", 1.4)
    railing(50.3, 56.6, 1.35, 0)
    lamp_post(56.7, 1.3, height=4.4)
    # Fortress wall with buttresses, gun slits and the gate the boss walks out of.
    box(58.6, 73, 2.7, 5, 0, 5.6, "concrete", 0.04)
    for x in (58.4, 62.6, 70.6):
        ramped = [(x, 1.9, 0), (x + 0.95, 1.9, 0), (x + 0.95, 3, 0), (x, 3, 0),
                  (x, 2.45, 6.1), (x + 0.95, 2.45, 6.1), (x + 0.95, 3, 6.1), (x, 3, 6.1)]
        mesh("buttress", ramped, [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], "slab", 0.05)
        ball((x + 0.47, 2.2, 4.9), 0.13, "alarm")
        lamp_light((x + 0.47, 1.7, 4.8), 0xff3020, 60)
    for i in range(12):
        x = 58.6 + i * 1.25
        box(x, x + 0.75, 2.5, 3.6, 5.6, 6.25, "concrete", 0.04)
    for x in (60.0, 61.2):
        box(x, x + 0.75, 2.55, 2.9, 3.6, 3.95, "dark", 0.03)
        lamp_light((x + 0.37, 2.2, 3.7), 0x2a86ff, 18)
    box(64.1, 70.1, 2.35, 3, 0, 4.7, "girder", 0.08)
    box(64.5, 67.05, 2.2, 2.8, 0, 4.3, "rust", 0.06)
    box(67.15, 69.7, 2.2, 2.8, 0, 4.3, "rust", 0.06)
    for x0, x1 in ((64.5, 67.05), (67.15, 69.7)):
        for z in (0.5, 1.75, 3.0):
            box(x0 + 0.2, x1 - 0.2, 2.08, 2.4, z, z + 0.85, "steel", 0.05)
        for z in (0.35, 1.5, 2.75, 4.0):
            for i in range(6):
                ball((x0 + 0.2 + i * 0.43, 2.18, z), 0.06, "steel")
    box(64.0, 70.2, 2.1, 2.7, 4.35, 4.75, "hazard", 0.04)
    sign("NO PARCELS. NO EXCEPTIONS.", 65.0, 2.0, 2.55, 0.22, "dark", "lamp")
    for x in (64.9, 69.3):
        ball((x, 2.0, 5.05), 0.16, "lamp")
        spot((x, 1.8, 5.0), (x + (1.2 if x < 67 else -1.2), 0.2, 0), 0x6eadff, 1500, 60)
    sandbags(59.4, 0.95, 3, 5)
    crate(62.0, 1.3, 0, 0.9)
    lattice(71.3, 72.1, 1.9, 0, 7.6, "girder", 9, 0.07)


def sea():
    mat = material("water", 0x16384a, "plain", 0.12, 0, 0, scale=0.8)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bump = next(n for n in mat.node_tree.nodes if n.type == "BUMP")
    bump.inputs["Strength"].default_value = 0.6
    bsdf.inputs["Roughness"].default_value = 0.18
    box(-2, 17.2, -9, 1.5, -1.95, -1.72, "water", 0)


SKYLINE_W_PX, SKYLINE_H_PX = 1600, 240


def skyline():
    material("far", 0x51637c, "plates", 0.9, 0.25, 0.2)
    material("farther", 0x43536e, "blocks", 0.9, 0.1, 0.1)
    glow("dot", 0x3f92ff, 5)
    glow("beacon", 0xff4030, 9)
    material("farwater", 0x203a52, "plain", 0.2, 0, 0, scale=0.5)
    width = SKYLINE_W_PX / PX_PER_M
    x = -1.0
    while x < width + 1:
        w = rng.uniform(0.8, 2.2)
        h = rng.uniform(1.2, 3.0)
        box(x, x + w, 7, 8, 0, h, "farther", 0.02)
        for _ in range(int(w * h * 1.2)):
            wx, wz = x + rng.uniform(0.1, w - 0.15), rng.uniform(0.3, h - 0.15)
            box(wx, wx + 0.05, 6.96, 7, wz, wz + 0.07, "dot", 0)
        x += w + rng.uniform(-0.1, 0.5)
    for x in (2.0, 9.5, 17.6, 26.4, 31.2):
        for k in range(3):
            sx, h = x + k * 0.62, 3.1 + 0.45 * k
            tube((sx, 5, 0), (sx, 5, h), 0.16, "far", 0.11)
            tube((sx, 5, h - 0.5), (sx, 5, h - 0.38), 0.17, "far")
            ball((sx, 4.85, h + 0.05), 0.05, "beacon")
        ball((x + 2.4, 5, 0.75), 0.75, "far")
        lattice(x - 0.8, x + 2.0, 4.8, 1.4, 1.75, "far", 8, 0.03)
    for x in (6.3, 13.8, 22.4):
        lattice(x, x + 0.4, 4, 0, 3.6, "far", 9, 0.03)
        lattice(x + 1.2, x + 1.6, 4, 0, 3.6, "far", 9, 0.03)
        lattice(x - 1.6, x + 3.4, 4, 3.6, 3.95, "far", 14, 0.03)
        tube((x + 2.8, 4, 3.6), (x + 2.8, 4, 2.1), 0.015, "far", sides=5)
        box(x + 2.5, x + 3.1, 3.8, 4.2, 1.75, 2.1, "far")
        ball((x + 3.4, 3.9, 4.05), 0.05, "beacon")
    for x in (15.6, 28.2):
        hull = [(x, 3, 0), (x + 4.4, 3, 0), (x + 4.9, 3, 0.75), (x - 0.3, 3, 0.65),
                (x, 3.6, 0), (x + 4.4, 3.6, 0), (x + 4.9, 3.6, 0.75), (x - 0.3, 3.6, 0.65)]
        mesh("hull", hull, [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (0, 4, 5, 1), (1, 5, 6, 2), (0, 3, 7, 4)], "far", 0.02)
        box(x + 0.4, x + 1.3, 3.1, 3.5, 0.65, 1.5, "far")
        for i in range(4):
            box(x + 0.5 + i * 0.2, x + 0.56 + i * 0.2, 3.05, 3.1, 1.2, 1.28, "dot", 0)
        for i in range(5):
            box(x + 1.6 + i * 0.6, x + 2.12 + i * 0.6, 3.1, 3.5, 0.7, 0.7 + 0.28 * rng.randint(1, 3), "farther")
    box(-2, width + 2, -4, 9, -0.6, -0.02, "farwater", 0)


def level():
    pier()
    loading_dock()
    foundry()
    citadel()
    sea()
    night()
    return dict(width_px=LENGTH_M * PX_PER_M, height_px=HEIGHT_PX, ground_px=GROUND_PX, pitch=PITCH)


def far():
    skyline()
    night(1.6, 0.5)
    return dict(width_px=SKYLINE_W_PX, height_px=SKYLINE_H_PX, ground_px=SKYLINE_H_PX - 26, pitch=math.radians(6))


FLOORS = [[round(x0 * PX_PER_M), round(x1 * PX_PER_M), screen_y(z0), screen_y(z1)] for (x0, z0), (x1, z1) in zip(GROUND, GROUND[1:])]
# Tops to stand on: from x to x, how high, and how far back their front edge is.
TOPS = [(9.6, 14.8, 2.42, 1.5), (21.6, 22.45, 1.75, 1.4), (22.45, 23.15, 1.5, 1.5), (19.8, 21.5, 2.98, 1.6), (23.2, 26.2, 3.2, 2.38),
        (36.6, 37.5, 0.9, 1.6), (33.2, 39.9, 3.12, 2.2), (41.0, 44.9, 3.7, 1.75), (45.8, 49.3, 3.52, 2.2)]
LEDGES = [[round(x0 * PX_PER_M), round(x1 * PX_PER_M), screen_y(z, y)] for x0, x1, z, y in TOPS]
run({"pier": level, "pier_far": far},
    dict(width=LENGTH_M * PX_PER_M, height=HEIGHT_PX, floors=FLOORS, ledges=LEDGES))
