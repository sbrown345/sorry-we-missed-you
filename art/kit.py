"""Blender parts for the game's levels: materials, shapes, props, lights and the G-buffer render.

A level script in levels/ imports this, models its pictures and hands them to run().
blender -b --factory-startup -t 8 --python art/levels/pier.py -- out/raw [picture] [samples]

Each picture becomes <name>.npz with beauty, albedo, view-space normal, emission
and alpha at 2x size, which bake.py turns into palette-lit chunks.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(ARGS[0]).resolve()
ONLY = ARGS[1] if len(ARGS) > 1 else "all"
SAMPLES = int(ARGS[2]) if len(ARGS) > 2 else 192

PX_PER_M = 48
SUPERSAMPLE = 2
PITCH = math.radians(14)
HEIGHT_PX = 466
GROUND_PX = 348
FLOOR_NEAR, FLOOR_FAR = -1.05, 3.4

rng = random.Random(7)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


MATS = {}


def srgb(hexa):
    out = []
    for shift in (16, 8, 0):
        c = ((hexa >> shift) & 255) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


class Graph:
    def __init__(self, tree):
        self.tree = tree

    def add(self, kind, **props):
        node = self.tree.nodes.new(kind)
        for key, value in props.items():
            setattr(node, key, value)
        return node

    def link(self, a, b):
        self.tree.links.new(a, b)

    def mix(self, fac, a, b, blend="MIX"):
        node = self.add("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        sockets = [s for s in node.inputs if s.enabled]
        for socket, value in zip(sockets, (fac, a, b)):
            if hasattr(value, "links"):
                self.link(value, socket)
            else:
                socket.default_value = value
        return next(s for s in node.outputs if s.enabled)

    def math(self, op, a, b=0.0, clamp=False):
        node = self.add("ShaderNodeMath", operation=op, use_clamp=clamp)
        for socket, value in zip(node.inputs, (a, b)):
            if hasattr(value, "links"):
                self.link(value, socket)
            else:
                socket.default_value = value
        return node.outputs[0]


def material(name, color, pattern="plain", rough=0.7, wear=0.55, grime=0.5, scale=1.0, second=None):
    if name in MATS:
        return MATS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    g = Graph(mat.node_tree)
    bsdf = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    base = srgb(color)
    pos = g.add("ShaderNodeNewGeometry").outputs["Position"]

    noise = g.add("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.3 * scale
    noise.inputs["Detail"].default_value = 5
    g.link(pos, noise.inputs["Vector"])
    fine = g.add("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 9 * scale
    fine.inputs["Detail"].default_value = 3
    g.link(pos, fine.inputs["Vector"])

    height = fine.outputs[0]
    bump_strength = 0.18
    col = base
    if pattern in ("brick", "plates", "planks", "blocks"):
        # Brick textures lie in their own XY plane: walls read X and Z, planks X and Y.
        split = g.add("ShaderNodeSeparateXYZ")
        g.link(pos, split.inputs[0])
        join = g.add("ShaderNodeCombineXYZ")
        g.link(split.outputs[0], join.inputs[0])
        g.link(split.outputs[1 if pattern == "planks" else 2], join.inputs[1])
        tex = g.add("ShaderNodeTexBrick")
        g.link(join.outputs[0], tex.inputs["Vector"])
        w, h, mortar = {"brick": (0.62, 0.24, 0.022), "plates": (1.5, 1.05, 0.018),
                        "planks": (3.4, 0.34, 0.028), "blocks": (1.2, 0.6, 0.03)}[pattern]
        tex.offset = 0.0 if pattern == "plates" else 0.5
        tex.inputs["Scale"].default_value = 1.0
        tex.inputs["Brick Width"].default_value = w
        tex.inputs["Row Height"].default_value = h
        tex.inputs["Mortar Size"].default_value = mortar
        tex.inputs["Mortar Smooth"].default_value = 0.3
        tex.inputs["Color1"].default_value = base
        tex.inputs["Color2"].default_value = srgb(second) if second else tuple(c * 0.68 for c in base[:3]) + (1,)
        tex.inputs["Mortar"].default_value = tuple(c * 0.25 for c in base[:3]) + (1,)
        col = tex.outputs["Color"]
        height = g.math("SUBTRACT", g.math("MULTIPLY", fine.outputs[0], 0.3), tex.outputs[1])
        bump_strength = 0.75
    elif pattern in ("corrugated", "stripes"):
        wave = g.add("ShaderNodeTexWave")
        wave.inputs["Distortion"].default_value = 0
        g.link(pos, wave.inputs["Vector"])
        if pattern == "corrugated":
            wave.inputs["Scale"].default_value = 1.05 * scale
            height = wave.outputs[1]
            col = g.mix(g.math("MULTIPLY", wave.outputs[1], 0.35), tuple(c * 0.55 for c in base[:3]) + (1,), base)
            bump_strength = 1.0
        else:
            wave.bands_direction = "DIAGONAL"
            wave.inputs["Scale"].default_value = 0.8 * scale
            col = g.mix(g.math("GREATER_THAN", wave.outputs[1], 0.5), base, srgb(second or 0x1b1a1c))

    if grime:
        dirt = g.math("MULTIPLY", g.math("SUBTRACT", noise.outputs[0], 0.38, clamp=True), 2.6 * grime, clamp=True)
        col = g.mix(dirt, col, (0.045, 0.036, 0.03, 1))
        rust = g.math("MULTIPLY", g.math("SUBTRACT", fine.outputs[0], 0.56, clamp=True), 3.0 * grime, clamp=True)
        col = g.mix(rust, col, (0.20, 0.075, 0.03, 1))

    bump = g.add("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.05
    g.link(height, bump.inputs["Height"])
    g.link(bump.outputs[0], bsdf.inputs["Normal"])

    if wear:
        bevel = g.add("ShaderNodeBevel", samples=6)
        bevel.inputs["Radius"].default_value = 0.045
        geo = g.add("ShaderNodeNewGeometry")
        dot = g.add("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        g.link(bevel.outputs[0], dot.inputs[0])
        g.link(geo.outputs["True Normal"], dot.inputs[1])
        edge = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, dot.outputs["Value"]), 7.0 * wear, clamp=True)
        col = g.mix(edge, col, tuple(min(1, c * 1.9 + 0.10) for c in base[:3]) + (1,))
    g.link(col, bsdf.inputs["Base Color"]) if hasattr(col, "links") else None
    if not hasattr(col, "links"):
        bsdf.inputs["Base Color"].default_value = col
    MATS[name] = mat
    return mat


def glow(name, color, strength):
    if name in MATS:
        return MATS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Emission Color"].default_value = srgb(color)
    bsdf.inputs["Emission Strength"].default_value = strength
    MATS[name] = mat
    return mat


def palette():
    material("concrete", 0x8d8a86, "blocks", 0.85, 0.5, 0.45)
    material("slab", 0x9a958c, "plain", 0.8, 0.8, 0.5)
    material("brick", 0x9b5a45, "brick", 0.85, 0.35, 0.45, second=0x7a4338)
    material("wood", 0xa57a4c, "planks", 0.8, 0.5, 0.35, second=0x805a38)
    material("timber", 0x7d5a3a, "plain", 0.85, 0.6, 0.5)
    material("steel", 0x7f8a94, "plates", 0.45, 0.8, 0.45)
    material("girder", 0x5d6a74, "plain", 0.5, 0.9, 0.5)
    material("rust", 0x8c5636, "plates", 0.8, 0.5, 0.7)
    material("red", 0xb8402f, "corrugated", 0.55, 0.6, 0.45)
    material("teal", 0x2f8a86, "corrugated", 0.55, 0.6, 0.45)
    material("mustard", 0xc4912f, "corrugated", 0.55, 0.6, 0.45)
    material("cladding", 0x66757c, "corrugated", 0.6, 0.4, 0.5, scale=0.8)
    material("olive", 0x75783f, "plain", 0.7, 0.7, 0.45)
    material("sand", 0xb59a6c, "plain", 0.95, 0.5, 0.25, scale=2)
    material("copper", 0xb06a3c, "plain", 0.4, 0.7, 0.35)
    material("pipe", 0x5f8a7a, "plain", 0.4, 0.8, 0.4)
    material("dark", 0x34383e, "plain", 0.6, 0.8, 0.3)
    material("hazard", 0xd8a21e, "stripes", 0.6, 0.4, 0.3)
    material("rope", 0xa08a5c, "plain", 0.95, 0.3, 0.2, scale=4)
    glow("lamp", 0x4f9bff, 9)
    glow("window", 0x378eff, 2.2)
    glow("cyan", 0x58f0ff, 6)
    glow("led", 0x1f74ff, 6)
    glow("alarm", 0xff3524, 7)
    glow("furnace", 0xff7a1e, 7)


def mesh(name, verts, polys, mat, bevel=0.0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], polys)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    data.materials.append(MATS[mat])
    if smooth:
        for poly in data.polygons:
            poly.use_smooth = len(poly.vertices) == 4
    if bevel:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
    return obj


def box(x0, x1, y0, y1, z0, z1, mat, bevel=0.03, turn=0.0):
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    verts = [(sx * hx, sy * hy, sz * hz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    polys = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    obj = mesh("box", verts, polys, mat, min(bevel, hx * 0.8, hy * 0.8, hz * 0.8))
    obj.location = (cx, cy, cz)
    obj.rotation_euler = (0, turn, 0)
    return obj


def tube(a, b, radius, mat, radius_b=None, sides=20, bevel=0.0):
    a, b = Vector(a), Vector(b)
    radius_b = radius if radius_b is None else radius_b
    axis = b - a
    turn = axis.to_track_quat("Z", "Y")
    verts, polys = [], []
    for ring, r in ((0.0, radius), (axis.length, radius_b)):
        for i in range(sides):
            t = i / sides * math.tau
            verts.append((r * math.cos(t), r * math.sin(t), ring))
    for i in range(sides):
        j = (i + 1) % sides
        polys.append((i, j, sides + j, sides + i))
    polys.append(tuple(reversed(range(sides))))
    polys.append(tuple(range(sides, 2 * sides)))
    obj = mesh("tube", verts, polys, mat, bevel, smooth=True)
    obj.location = a
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = turn
    return obj


def ball(center, radius, mat, squash=1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=radius, location=center)
    obj = bpy.context.object
    obj.scale = (1, 1, squash)
    obj.data.materials.append(MATS[mat])
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def pipe_run(points, radius, mat, flange=1.6):
    for a, b in zip(points, points[1:]):
        tube(a, b, radius, mat)
        a, b = Vector(a), Vector(b)
        step = (b - a).normalized()
        n = max(1, int((b - a).length / flange))
        for i in range(n + 1):
            c = a + (b - a) * (i / n)
            tube(c - step * 0.045, c + step * 0.045, radius * 1.32, mat)
    for p in points[1:-1]:
        ball(p, radius * 1.15, mat)


def lattice(x0, x1, y, z0, z1, mat, bays, thick=0.05):
    """A flat truss in the XZ plane: two chords and zigzag braces."""
    tall = (z1 - z0) > (x1 - x0)
    if tall:
        box(x0 - thick, x0 + thick, y - thick, y + thick, z0, z1, mat, 0.01)
        box(x1 - thick, x1 + thick, y - thick, y + thick, z0, z1, mat, 0.01)
    else:
        box(x0, x1, y - thick, y + thick, z0 - thick, z0 + thick, mat, 0.01)
        box(x0, x1, y - thick, y + thick, z1 - thick, z1 + thick, mat, 0.01)
    for i in range(bays):
        t0, t1 = i / bays, (i + 1) / bays
        if tall:
            za, zb = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
            ends = ((x0, y, za), (x1, y, zb)) if i % 2 else ((x1, y, za), (x0, y, zb))
            tube((x0, y, zb), (x1, y, zb), thick * 0.7, mat, sides=8)
        else:
            xa, xb = x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1
            ends = ((xa, y, z0), (xb, y, z1)) if i % 2 else ((xa, y, z1), (xb, y, z0))
        tube(*ends, thick * 0.7, mat, sides=8)


def lamp_light(loc, color, watts, radius=0.12):
    data = bpy.data.lights.new("lamp", "POINT")
    data.energy = watts
    data.color = srgb(color)[:3]
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new("lamp", data)
    obj.location = loc
    bpy.context.scene.collection.objects.link(obj)


def spot(loc, target, color, watts, angle, blend=0.6):
    data = bpy.data.lights.new("spot", "SPOT")
    data.energy = watts
    data.color = srgb(color)[:3]
    data.spot_size = math.radians(angle)
    data.spot_blend = blend
    data.shadow_soft_size = 0.15
    obj = bpy.data.objects.new("spot", data)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(obj)


def container(x, y, z, length, mat):
    box(x, x + length, y, y + 2.2, z + 0.06, z + 2.35, mat, 0.04)
    for px in (x, x + length - 0.16):
        box(px, px + 0.16, y - 0.06, y + 0.12, z, z + 2.42, "girder", 0.02)
    for pz in (z, z + 2.28):
        box(x, x + length, y - 0.06, y + 0.1, pz, pz + 0.14, "girder", 0.02)
    for i in range(3):
        px = x + length * (0.3 + 0.2 * i)
        box(px - 0.05, px + 0.05, y - 0.05, y, z + 0.2, z + 2.2, "dark", 0.01)


def crate(x, y, z, s):
    box(x, x + s, y, y + s, z, z + s, "timber", 0.02)
    for a, b in ((0, 0.12), (s - 0.12, s)):
        box(x - 0.02, x + s + 0.02, y - 0.05, y + 0.02, z + a, z + b, "wood", 0.015)
        box(x + a, x + b, y - 0.05, y + 0.02, z, z + s, "wood", 0.015)
    tube((x + 0.1, y - 0.02, z + 0.1), (x + s - 0.1, y - 0.02, z + s - 0.1), 0.05, "wood", sides=6)


def sandbags(x, y, rows, across):
    for r in range(rows):
        for c in range(across - r):
            ball((x + 0.27 + c * 0.52 + r * 0.26, y + rng.uniform(-.03, .03), 0.13 + r * 0.22), 0.31, "sand", 0.5)


def lamp_post(x, y, z=0.0, height=3.6, color=0x4294ff, watts=342):
    tube((x, y, z), (x, y, z + height), 0.07, "dark", 0.05)
    tube((x, y, z), (x, y, z + 0.35), 0.16, "dark", 0.09)
    tube((x, y, z + height), (x + 0.75, y - 0.25, z + height + 0.12), 0.045, "dark")
    tube((x + 0.75, y - 0.25, z + height + 0.12), (x + 0.75, y - 0.25, z + height - 0.06), 0.1, "dark", 0.3)
    ball((x + 0.75, y - 0.25, z + height - 0.1), 0.15, "lamp", 0.7)
    lamp_light((x + 0.75, y - 0.3, z + height - 0.4), color, watts)


def barrel(x, y, z, mat="olive"):
    tube((x, y, z), (x, y, z + 0.95), 0.32, mat, bevel=0.02)
    for h in (0.05, 0.34, 0.63, 0.9):
        tube((x, y, z + h - 0.025), (x, y, z + h + 0.025), 0.345, mat)


def window(x, z, w, h, y, lit=True, frame="dark"):
    box(x - 0.08, x + w + 0.08, y - 0.12, y + 0.05, z - 0.08, z + h + 0.08, frame, 0.02)
    box(x, x + w, y - 0.14, y, z, z + h, "window" if lit else "steel", 0)
    for i in range(1, 3):
        px = x + w * i / 3
        box(px - 0.025, px + 0.025, y - 0.17, y - 0.1, z, z + h, frame, 0.005)
    box(x, x + w, y - 0.17, y - 0.1, z + h / 2 - 0.025, z + h / 2 + 0.025, frame, 0.005)
    box(x - 0.16, x + w + 0.16, y - 0.24, y, z - 0.2, z - 0.08, "slab", 0.02)
    if lit:
        lamp_light((x + w / 2, y - 0.6, z + h / 2), 0x2a86ff, 39.6, 0.3)


def tank(x, y, z, radius, height, mat, bands=4):
    tube((x, y, z), (x, y, z + height), radius, mat, sides=40, bevel=0.05)
    ball((x, y, z + height), radius * 0.99, mat, 0.32)
    for i in range(bands):
        h = z + height * (i + 0.5) / bands
        tube((x, y, h - 0.06), (x, y, h + 0.06), radius * 1.04, "girder", sides=40)
    for i in range(int(height / 0.32)):
        zz = z + 0.2 + i * 0.32
        tube((x - 0.2, y - radius - 0.12, zz), (x + 0.2, y - radius - 0.12, zz), 0.025, "dark", sides=6)
    for dx in (-0.2, 0.2):
        tube((x + dx, y - radius - 0.12, z), (x + dx, y - radius - 0.12, z + height), 0.03, "dark", sides=6)


def railing(x0, x1, y, z, height=0.95):
    n = max(1, int((x1 - x0) / 1.1))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        tube((x, y, z), (x, y, z + height), 0.03, "hazard", sides=8)
    for h in (height * 0.5, height):
        tube((x0, y, z + h), (x1, y, z + h), 0.03, "hazard", sides=8)


def sign(text, x, y, z, size=0.42, board="dark", ink="lamp", pad=0.14):
    """A board facing the player with its lower left corner at x, z. size is the letter height in metres."""
    curve = bpy.data.curves.new("sign", "FONT")
    curve.body = text
    curve.size = size * 1.35
    curve.extrude = 0.02
    curve.materials.append(MATS[ink])
    obj = bpy.data.objects.new("sign", curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    w, h = obj.dimensions.x, obj.dimensions.y
    low = min(corner[1] for corner in obj.bound_box)
    obj.rotation_euler = (math.pi / 2, 0, 0)
    obj.location = (x + pad, y - 0.06, z + pad - low)
    if board:
        box(x, x + w + 2 * pad, y - 0.03, y + 0.08, z, z + h + 2 * pad, board, 0.02)
    return w + 2 * pad, h + 2 * pad


def sandbags_at(x, y, z):
    for r in range(3):
        for c in range(4 - r):
            ball((x + c * 0.52 + r * 0.26, y, z + 0.13 + r * 0.22), 0.31, "sand", 0.5)


def ramp(x0, x1, z0, z1, mat):
    y0, y1, deep = FLOOR_NEAR, FLOOR_FAR, -4
    verts = [(x0, y0, deep), (x1, y0, deep), (x1, y1, deep), (x0, y1, deep),
             (x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)]
    mesh("ramp", verts, [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], mat, 0.03)


def quay_face(x0, x1, top):
    """The wall under the floor's near edge, where explosions light the most relief."""
    y = FLOOR_NEAR
    box(x0, x1, y - 0.1, y + 0.3, top - 0.24, top + 0.02, "hazard", 0.03)
    x = x0 + 0.4
    while x < x1 - 0.4:
        box(x, x + 0.42, y - 0.24, y + 0.1, -4, top - 0.26, "slab", 0.05)
        x += 2.4
    pipe_run([(x0, y - 0.26, top - 0.72), (x1, y - 0.26, top - 0.72)], 0.11, "copper", 1.2)
    pipe_run([(x0, y - 0.3, top - 1.12), (x1, y - 0.3, top - 1.12)], 0.17, "pipe", 1.8)
    x = x0 + 1.4
    while x < x1 - 1:
        if rng.random() < 0.55:
            box(x, x + 0.8, y - 0.16, y + 0.1, top - 2.1, top - 1.45, "dark", 0.03)
            for i in range(5):
                box(x + 0.08 + i * 0.14, x + 0.14 + i * 0.14, y - 0.2, y, top - 2.05, top - 1.5, "steel", 0.01)
        else:
            tube((x + 0.4, y - 0.2, top - 1.75), (x + 0.4, y, top - 1.75), 0.32, "rust", sides=24, bevel=0.03)
            tube((x + 0.4, y - 0.24, top - 1.75), (x + 0.4, y, top - 1.75), 0.2, "dark", sides=24)
        x += 2.4
    box(x0, x1, y - 0.2, y - 0.08, top - 0.33, top - 0.27, "led", 0.01)
    x = x0 + 1.2
    while x < x1:
        lamp_light((x, y - 0.6, top - 0.5), 0x2f86ff, 14, 0.3)
        x += 2.4


def night(moon=2.1, ambient=0.33):
    world = bpy.data.worlds.new("night")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (0.13, 0.22, 0.42, 1)
    back.inputs[1].default_value = ambient
    bpy.context.scene.world = world
    sun = bpy.data.lights.new("moon", "SUN")
    sun.energy = moon
    sun.color = (0.55, 0.72, 1.0)
    sun.angle = 0.02
    obj = bpy.data.objects.new("moon", sun)
    obj.rotation_euler = Vector((0.55, 0.62, -0.75)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(obj)


def render(name, width_px, height_px, ground_px, pitch):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "METAL"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            break
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = width_px * SUPERSAMPLE
    scene.render.resolution_y = height_px * SUPERSAMPLE
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Raw"

    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.sensor_fit = "HORIZONTAL"
    cam.ortho_scale = width_px / PX_PER_M
    cam.clip_end = 300
    obj = bpy.data.objects.new("cam", cam)
    up = Vector((0, math.sin(pitch), math.cos(pitch)))
    forward = Vector((0, math.cos(pitch), -math.sin(pitch)))
    obj.location = Vector((width_px / PX_PER_M / 2, 0, 0)) + up * ((ground_px - height_px / 2) / PX_PER_M) - forward * 60
    obj.rotation_euler = (math.pi / 2 - pitch, 0, 0)
    scene.collection.objects.link(obj)
    scene.camera = obj

    layer = scene.view_layers[0]
    layer.use_pass_normal = True
    layer.use_pass_diffuse_color = True
    layer.use_pass_emit = True
    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = "MULTI_LAYER_IMAGE"
    settings.file_format = "OPEN_EXR_MULTILAYER"
    settings.color_depth = "16"
    path = OUT / f"{name}.exr"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)

    source = oiio.ImageInput.open(str(path))
    planes = {}
    part = 0
    while source.seek_subimage(part, 0):
        spec = source.spec()
        pixels = source.read_image(part, 0, 0, spec.nchannels, "float")
        for i, channel in enumerate(spec.channelnames):
            planes[channel] = pixels[:, :, i]
        part += 1
    source.close()

    def grab(needle, axes):
        found = []
        for axis in axes:
            found.append(next(p for c, p in planes.items() if needle in c and c.endswith("." + axis)))
        return np.stack(found, axis=-1).astype(np.float32)

    normal = grab("Normal", "XYZ")
    right = np.array([1, 0, 0], np.float32)
    # Screen space: +x right, +y down, +z towards the viewer.
    view = np.stack([normal @ right, -(normal @ np.array(up, np.float32)), -(normal @ np.array(forward, np.float32))], axis=-1)
    np.savez_compressed(OUT / f"{name}.npz", beauty=grab("Combined", "RGB"), alpha=grab("Combined", "A")[..., 0],
                        albedo=grab("Diffuse Color", "RGB") if any("Diffuse Color" in c for c in planes) else grab("DiffCol", "RGB"),
                        emit=grab("Emi", "RGB"), normal=view)
    path.unlink()
    print("wrote", OUT / f"{name}.npz")


def screen_y(z, y=0.0, ground_px=GROUND_PX):
    """The level pixel row of a point z metres up and y metres behind the player's lane."""
    return round(ground_px - PX_PER_M * (z * math.cos(PITCH) + y * math.sin(PITCH)))


def run(pictures, terrain=None):
    """pictures: {name: function that models it and returns render()'s size arguments}."""
    OUT.mkdir(parents=True, exist_ok=True)
    level = Path(sys.argv[sys.argv.index("--python") + 1]).resolve()
    if terrain:
        level.with_suffix(".json").write_text(json.dumps(terrain, indent=1) + "\n")
    for name, build in pictures.items():
        if ONLY in ("all", name):
            reset()
            palette()
            size = build()
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{name}.blend"))
            render(name, **size)
