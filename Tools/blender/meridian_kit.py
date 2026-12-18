"""The toolkit make_meridian.py builds with: the outpost's toolkit (outpost_kit.py), copied here so the
two can change independently, with the surfaces a rich city needs (tower glass, white cladding,
polished stone, cyan light) and cheap ways to cover a lot of ground (paving with drawn joints,
terraces, ramps and stairs).

* Meridian space, metres: F forward (north), R right (east), U up; the ground is the plane U = 0.
  In Blender forward is -Y and up is +Z: (f, r, u) is Blender (-r, -f, u), as for the ship.
* Parts are closed solids collected in "buckets" by how their edges are finished. Each bucket is
  bevelled and given weighted normals in one go, then all buckets are joined into the one mesh.
  Nearly everything far from where people walk goes in the "raw" bucket (no bevel): a city is big.
* Material slots are named for what they are (SURFACES below); the mesh carries a box-projected UV
  map (1 UV unit = 1 metre) and a vertex colour layer "Wear" (red = exposed edges, green = crevices).
* Alongside the visible solids the builders record COLLIDERS: the simple closed boxes and prisms
  that become meridian_collision.glb.
"""

import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# slot: (preview colour, base colour (linear), metallic, roughness, glow in nits or None, paint 0..1, new for the outpost?)
# The ship's slots carry the ship's values (SHIP_SURFACES in Tools/unreal/build_content.py).
SURFACES = {
    "hull_primary": ((0.60, 0.62, 0.62), (0.25, 0.265, 0.28), 0.35, 0.46, None, 1.0, False),
    "hull_secondary": ((0.19, 0.23, 0.27), (0.075, 0.085, 0.10), 0.40, 0.48, None, 1.0, False),
    "hull_accent": ((0.85, 0.30, 0.04), (0.72, 0.22, 0.015), 0.10, 0.42, None, 1.0, False),
    "armor_dark": ((0.055, 0.06, 0.065), (0.035, 0.04, 0.045), 0.55, 0.50, None, 1.0, False),
    "metal_bare": ((0.48, 0.48, 0.50), (0.56, 0.57, 0.59), 1.00, 0.30, None, 0.0, False),
    "metal_dark": ((0.12, 0.12, 0.13), (0.07, 0.075, 0.08), 1.00, 0.38, None, 0.0, False),
    "glass": ((0.10, 0.22, 0.26), (0.02, 0.05, 0.06), 0.0, 0.05, None, 0.0, False),
    "interior_panel": ((0.42, 0.44, 0.45), (0.26, 0.27, 0.28), 0.00, 0.58, None, 0.6, False),
    "interior_dark": ((0.10, 0.105, 0.115), (0.05, 0.052, 0.058), 0.20, 0.55, None, 0.6, False),
    "floor_grate": ((0.16, 0.165, 0.17), (0.035, 0.036, 0.04), 0.70, 0.55, None, 1.0, False),
    "seat_fabric": ((0.09, 0.10, 0.13), (0.028, 0.032, 0.045), 0.00, 0.88, None, 0.0, False),
    "hazard": ((0.92, 0.72, 0.05), (0.80, 0.56, 0.02), 0.00, 0.50, None, 1.0, False),
    "decal_dark": ((0.03, 0.03, 0.035), (0.02, 0.02, 0.022), 0.00, 0.50, None, 1.0, False),
    "rubber": ((0.025, 0.025, 0.028), (0.012, 0.012, 0.012), 0.00, 0.85, None, 0.0, False),
    "screen": ((0.05, 0.75, 0.85), (0.0, 0.0, 0.0), 0.0, 0.2, (150.0, 2200.0, 2600.0), 0.0, False),
    "light_white": ((1.0, 0.96, 0.86), (0.9, 0.9, 0.9), 0.0, 0.5, (30000.0, 27000.0, 22000.0), 0.0, False),
    "light_red": ((1.0, 0.08, 0.05), (0.4, 0.0, 0.0), 0.0, 0.5, (60000.0, 900.0, 300.0), 0.0, False),
    "light_green": ((0.1, 1.0, 0.25), (0.0, 0.4, 0.0), 0.0, 0.5, (500.0, 60000.0, 2500.0), 0.0, False),
    # The outpost's own (the importer makes these from the report's table).
    "concrete": ((0.50, 0.49, 0.46), (0.28, 0.27, 0.25), 0.00, 0.86, None, 0.0, True),
    "concrete_light": ((0.63, 0.62, 0.58), (0.40, 0.39, 0.36), 0.00, 0.84, None, 0.0, True),
    "concrete_dark": ((0.21, 0.21, 0.20), (0.085, 0.085, 0.08), 0.00, 0.92, None, 0.0, True),
    "tarmac_paint": ((0.88, 0.87, 0.82), (0.68, 0.67, 0.62), 0.00, 0.62, None, 0.0, True),
    "tarmac_yellow": ((0.90, 0.68, 0.06), (0.74, 0.50, 0.02), 0.00, 0.62, None, 0.0, True),
    "wood": ((0.52, 0.35, 0.19), (0.30, 0.17, 0.08), 0.00, 0.76, None, 0.0, True),
    "wood_dark": ((0.30, 0.19, 0.11), (0.13, 0.07, 0.035), 0.00, 0.72, None, 0.0, True),
    "canvas_awning": ((0.74, 0.31, 0.12), (0.50, 0.16, 0.05), 0.00, 0.92, None, 0.0, True),
    "canvas_light": ((0.80, 0.74, 0.60), (0.58, 0.52, 0.38), 0.00, 0.92, None, 0.0, True),
    "corrugated": ((0.56, 0.58, 0.58), (0.42, 0.44, 0.45), 0.85, 0.46, None, 0.0, True),
    "rust": ((0.42, 0.21, 0.11), (0.22, 0.085, 0.035), 0.30, 0.80, None, 0.0, True),
    "cargo_teal": ((0.07, 0.36, 0.38), (0.03, 0.17, 0.19), 0.10, 0.50, None, 1.0, True),
    "cargo_rust": ((0.45, 0.14, 0.07), (0.30, 0.075, 0.03), 0.10, 0.55, None, 1.0, True),
    "solar_cell": ((0.04, 0.08, 0.30), (0.008, 0.016, 0.07), 0.60, 0.22, None, 0.0, True),
    "plant_green": ((0.14, 0.44, 0.10), (0.05, 0.17, 0.03), 0.00, 0.70, None, 0.0, True),
    "plant_dark": ((0.06, 0.27, 0.09), (0.02, 0.09, 0.025), 0.00, 0.75, None, 0.0, True),
    "produce": ((0.78, 0.16, 0.08), (0.55, 0.07, 0.03), 0.00, 0.55, None, 0.0, True),
    "soil": ((0.21, 0.14, 0.09), (0.07, 0.04, 0.022), 0.00, 0.95, None, 0.0, True),
    "sign_glow": ((1.0, 0.62, 0.12), (0.0, 0.0, 0.0), 0.0, 0.4, (5200.0, 2600.0, 350.0), 0.0, True),
    "window_lit": ((1.0, 0.82, 0.50), (0.8, 0.7, 0.5), 0.0, 0.4, (6000.0, 4400.0, 2100.0), 0.0, True),
    "light_warm": ((1.0, 0.78, 0.40), (0.8, 0.6, 0.3), 0.0, 0.5, (16000.0, 10500.0, 3600.0), 0.0, True),
    "light_amber": ((1.0, 0.55, 0.05), (0.4, 0.2, 0.0), 0.0, 0.5, (48000.0, 19000.0, 600.0), 0.0, True),
    "light_blue": ((0.15, 0.40, 1.0), (0.0, 0.1, 0.4), 0.0, 0.5, (1500.0, 9000.0, 60000.0), 0.0, True),
    # New for Meridian (listed in the report under "new_slots").
    "glass_tower": ((0.12, 0.25, 0.34), (0.015, 0.035, 0.05), 0.85, 0.12, None, 0.0, True),
    "glass_tower_pale": ((0.30, 0.47, 0.54), (0.07, 0.15, 0.18), 0.80, 0.14, None, 0.0, True),
    "facade_white": ((0.86, 0.87, 0.86), (0.62, 0.63, 0.62), 0.00, 0.42, None, 0.15, True),
    "facade_grey": ((0.52, 0.55, 0.58), (0.27, 0.29, 0.31), 0.10, 0.48, None, 0.2, True),
    "facade_dark": ((0.13, 0.15, 0.18), (0.05, 0.055, 0.065), 0.50, 0.40, None, 0.2, True),
    "brass": ((0.78, 0.60, 0.28), (0.72, 0.52, 0.22), 1.00, 0.30, None, 0.0, True),
    "paving_light": ((0.72, 0.71, 0.68), (0.46, 0.45, 0.42), 0.00, 0.62, None, 0.0, True),
    "paving_dark": ((0.27, 0.28, 0.30), (0.10, 0.105, 0.115), 0.00, 0.55, None, 0.0, True),
    "asphalt": ((0.15, 0.155, 0.16), (0.05, 0.052, 0.055), 0.00, 0.88, None, 0.0, True),
    "floor_polished": ((0.22, 0.23, 0.26), (0.075, 0.08, 0.09), 0.10, 0.16, None, 0.0, True),
    "floor_inlay": ((0.70, 0.70, 0.68), (0.48, 0.48, 0.46), 0.00, 0.20, None, 0.0, True),
    "fabric_teal": ((0.08, 0.40, 0.42), (0.04, 0.22, 0.24), 0.00, 0.90, None, 0.0, True),
    "water": ((0.10, 0.36, 0.46), (0.01, 0.06, 0.08), 0.00, 0.03, None, 0.0, True),
    "bloom": ((0.86, 0.70, 0.88), (0.62, 0.40, 0.66), 0.00, 0.70, None, 0.0, True),
    "light_cyan": ((0.30, 0.95, 1.0), (0.0, 0.3, 0.4), 0.0, 0.5, (2500.0, 30000.0, 36000.0), 0.0, True),
    "strip_cyan": ((0.36, 0.86, 0.94), (0.0, 0.2, 0.25), 0.0, 0.4, (300.0, 3600.0, 4400.0), 0.0, True),
    "window_cool": ((0.78, 0.90, 1.0), (0.6, 0.7, 0.8), 0.0, 0.4, (3300.0, 4500.0, 5600.0), 0.0, True),
}
MERIDIAN_NEW = ("glass_tower", "glass_tower_pale", "facade_white", "facade_grey", "facade_dark", "brass", "paving_light", "paving_dark", "asphalt",
                "floor_polished", "floor_inlay", "fabric_teal", "water", "bloom", "light_cyan", "strip_cyan", "window_cool")
SLOTS = list(SURFACES)

# How each bucket's edges are finished: bevel width (m), bevel segments, the angle (degrees) an edge
# must turn through before it is bevelled and shaded hard, and the width of the wear loop set into
# its big faces (0 = none).
KINDS = {
    "big": (0.03, 1, 24.0, 0.08),     # barriers, tanks, container frames: chunky
    "plate": (0.010, 1, 20.0, 0.05),  # wall cladding a person walks beside
    "hard": (0.008, 1, 24.0, 0.03),   # boxes, frames, furniture
    "floor": (0.003, 1, 24.0, 0.04),  # slab panels, floor boards
    "trim": (0.006, 1, 24.0, 0.0),    # smaller boxes, no wear loop
    "round": (0.005, 1, 32.0, 0.0),   # turned parts
    "fine": (0.0025, 1, 30.0, 0.0),   # small fittings
    "soft": (0.02, 2, 24.0, 0.0),     # cushions, sacks
    "raw": (0.0, 0, 30.0, 0.0),       # no bevel: slab bodies, glass, lamps, paint, lettering, far things
    "smooth": (0.0, 0, 80.0, 0.0),    # no bevel, shaded round: foliage, sacks
}


def V(f, r, u):
    return Vector((f, r, u))


def to_blender(p):
    return Vector((-p[1], -p[0], p[2]))


def from_blender(p):
    return Vector((-p[1], -p[0], p[2]))


def lerp(a, b, t):
    return a + (b - a) * t


def mix(a, b, t):
    return Vector(a) * (1.0 - t) + Vector(b) * t


def polar(azimuth_deg, radius, u=0.0):
    """A point round a vertical axis: azimuth 0 is forward, 90 is right."""
    a = math.radians(azimuth_deg)
    return Vector((radius * math.cos(a), radius * math.sin(a), u))


def perpendiculars(axis):
    axis = Vector(axis).normalized()
    helper = Vector((0.0, 0.0, 1.0)) if abs(axis.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    e1 = axis.cross(helper).normalized()
    e2 = axis.cross(e1).normalized()
    return e1, e2


class Context:
    matrix = Matrix.Identity(4)   # where the part being built sits in the outpost
    mirror = False                # whether the part is copied to the left-hand side (R -> -R)
    section = "misc"              # for the tally of faces per part of the outpost
    mute = False                  # while set, emit() draws nothing (see muted)


class placed:
    """`with placed(origin, forward, up):` builds parts in a local frame: local F runs along
    `forward`, local U along `up`, local R = U x F."""

    def __init__(self, origin=(0.0, 0.0, 0.0), forward=(1.0, 0.0, 0.0), up=(0.0, 0.0, 1.0)):
        f = Vector(forward).normalized()
        u = Vector(up)
        u = (u - f * u.dot(f)).normalized()
        r = u.cross(f)
        m = Matrix.Identity(4)
        for row in range(3):
            m[row][0], m[row][1], m[row][2], m[row][3] = f[row], r[row], u[row], origin[row]
        self.local = m

    def __enter__(self):
        self.saved = Context.matrix
        Context.matrix = self.saved @ self.local
        return self

    def __exit__(self, *exc):
        Context.matrix = self.saved


class mirrored:
    def __init__(self, on=True):
        self.on = on

    def __enter__(self):
        self.saved = Context.mirror
        Context.mirror = self.on

    def __exit__(self, *exc):
        Context.mirror = self.saved


class section:
    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.saved = Context.section
        Context.section = self.name

    def __exit__(self, *exc):
        Context.section = self.saved


class muted:
    """`with muted():` runs builders without drawing anything. For when a part must still take its random
    numbers in the old order (so everything built after it comes out exactly as before) but is drawn another way."""

    def __enter__(self):
        self.saved = Context.mute
        Context.mute = True

    def __exit__(self, *exc):
        Context.mute = self.saved


def on_wall(point, facing):
    """A frame for something mounted on a wall: local R is `facing` (out of the wall, horizontal),
    local U is up, local F runs along the wall to the right as seen by someone looking at it."""
    return placed(point, forward=(facing[1], -facing[0], 0.0), up=(0.0, 0.0, 1.0))


def world(p):
    return Context.matrix @ Vector(p)


def world_dir(d):
    return (Context.matrix.to_3x3() @ Vector(d)).normalized()


# ----------------------------------------------------------------------------------------------
# Buckets and the basic solids.
# ----------------------------------------------------------------------------------------------

BUCKETS = {}
TALLY = {}
TRI_FACTOR = {"big": 7.7, "plate": 7.7, "hard": 7.7, "floor": 7.7, "trim": 5.5, "round": 4.0, "fine": 3.7, "soft": 7.0, "raw": 2.0, "smooth": 2.0}


def bucket(kind):
    key = (kind, Context.mirror)
    if key not in BUCKETS:
        BUCKETS[key] = bmesh.new()
    return BUCKETS[key]


def emit(kind, points, faces, slot):
    """Adds one closed solid: points (local space) and faces as lists of point numbers. `slot` is
    one material name or one name per face. Winding does not matter: every bucket has its normals
    put right at the end."""
    if Context.mute:
        return
    bm = bucket(kind)
    matrix = Context.matrix
    verts = [bm.verts.new(to_blender(matrix @ Vector(p))) for p in points]
    single = SLOTS.index(slot) if isinstance(slot, str) else None
    made_count = 0
    for number, face in enumerate(faces):
        if len(set(face)) < 3:
            continue
        try:
            made = bm.faces.new([verts[i] for i in face])
        except ValueError:
            continue
        made.material_index = single if single is not None else SLOTS.index(slot[number])
        made_count += 1
    TALLY[Context.section] = TALLY.get(Context.section, 0.0) + made_count * TRI_FACTOR[kind] * (2 if Context.mirror else 1)


BOX_FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
BOX_FACE_NAMES = ["-f", "+f", "-r", "+r", "-u", "+u"]


def box(lo, hi, slot, kind="hard", faces=None):
    """A block between two opposite corners. `faces` may name other slots for single faces:
    {"+u": "floor_tile"}."""
    a = [min(lo[i], hi[i]) for i in range(3)]
    b = [max(lo[i], hi[i]) for i in range(3)]
    points = [(f, r, u) for f in (a[0], b[0]) for r in (a[1], b[1]) for u in (a[2], b[2])]
    emit(kind, points, BOX_FACES, slot if not faces else [faces.get(name, slot) for name in BOX_FACE_NAMES])


def hexa(points, slot, kind="hard"):
    """A six-sided solid from 8 corners: four round one end, then the matching four round the other."""
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    emit(kind, points, faces, slot)


def prism(outline, offset, slot, kind="hard", cap_slot=None):
    """A flat outline pushed along an offset vector."""
    n = len(outline)
    offset = Vector(offset)
    points = [Vector(p) for p in outline] + [Vector(p) + offset for p in outline]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    slots = slot if cap_slot is None else [cap_slot, cap_slot] + [slot] * n
    emit(kind, points, faces, slots)


def ring_frame(outer, inner, offset, slot, kind="hard", closed=True):
    """A frame: the band between an outer and an inner outline (same number of points), pushed
    along an offset vector. With closed=False the outlines are open runs (a U-shaped surround)."""
    n = len(outer)
    offset = Vector(offset)
    points = ([Vector(p) for p in outer] + [Vector(p) for p in inner] +
              [Vector(p) + offset for p in outer] + [Vector(p) + offset for p in inner])
    faces = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        faces += [(i, j, n + j, n + i), (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i),
                  (i, j, 2 * n + j, 2 * n + i), (n + i, n + j, 3 * n + j, 3 * n + i)]
    if not closed:
        faces += [(0, n, 3 * n, 2 * n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]
    emit(kind, points, faces, slot)


def bar(p0, p1, width, height, slot, kind="hard", up=(0.0, 0.0, 1.0)):
    """A rectangular bar from p0 to p1; `height` is measured along `up` (as near as it can be)."""
    p0, p1 = Vector(p0), Vector(p1)
    axis = (p1 - p0).normalized()
    upv = Vector(up)
    upv = upv - axis * upv.dot(axis)
    upv = upv.normalized() if upv.length > 1e-6 else perpendiculars(axis)[0]
    side = axis.cross(upv)
    ring = [side * (-width / 2) - upv * (height / 2), side * (width / 2) - upv * (height / 2),
            side * (width / 2) + upv * (height / 2), side * (-width / 2) + upv * (height / 2)]
    hexa([p0 + o for o in ring] + [p1 + o for o in ring], slot, kind)


def revolve(origin, axis, profile, slot, n=24, kind="round", loop=False, start=0.0):
    """Spins a profile round an axis. The profile is a list of (distance along the axis, radius);
    a radius of 0 closes the end to a point. With loop=True the profile is a closed outline."""
    origin, axis = Vector(origin), Vector(axis).normalized()
    e1, e2 = perpendiculars(axis)
    points, rings = [], []
    for along, radius in profile:
        if radius < 1e-6:
            rings.append([len(points)])
            points.append(origin + axis * along)
        else:
            rings.append(list(range(len(points), len(points) + n)))
            for i in range(n):
                a = start + 2.0 * math.pi * i / n
                points.append(origin + axis * along + (e1 * math.cos(a) + e2 * math.sin(a)) * radius)
    faces, slots = [], []
    count = len(profile)
    spans = count if loop else count - 1
    for s in range(spans):
        a, b = rings[s], rings[(s + 1) % count]
        name = slot if isinstance(slot, str) else slot[s]
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                faces.append((a[0], b[j], b[i]))
            elif len(b) == 1:
                faces.append((a[i], a[j], b[0]))
            else:
                faces.append((a[i], a[j], b[j], b[i]))
            slots.append(name)
    if not loop:
        for ring, name in ((rings[0], slot if isinstance(slot, str) else slot[0]),
                           (rings[-1], slot if isinstance(slot, str) else slot[-1])):
            if len(ring) > 1:
                faces.append(list(ring))
                slots.append(name)
    emit(kind, points, faces, slots)


def cyl(p0, p1, radius, slot, n=16, kind="round", radius1=None):
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    revolve(p0, p1 - p0, [(0.0, radius), (length, radius if radius1 is None else radius1)], slot, n=n, kind=kind)


def ball(centre, radius, slot, n=16, kind="round", squash=1.0, axis=(0.0, 0.0, 1.0)):
    steps = n // 2
    profile = [(-math.cos(math.pi * i / steps) * radius * squash, math.sin(math.pi * i / steps) * radius) for i in range(steps + 1)]
    profile[0] = (profile[0][0], 0.0)
    profile[-1] = (profile[-1][0], 0.0)
    revolve(centre, axis, profile, slot, n=n, kind=kind)


def pipe(path, radius, slot, n=8, kind="round"):
    """A tube that follows a line of points, with mitred corners."""
    path = [Vector(p) for p in path]
    tangents = []
    for i in range(len(path)):
        before = (path[i] - path[i - 1]).normalized() if i > 0 else None
        after = (path[i + 1] - path[i]).normalized() if i < len(path) - 1 else None
        tangents.append(((before or after) + (after or before)).normalized())
    e1, _ = perpendiculars(tangents[0])
    points = []
    for i, (p, tangent) in enumerate(zip(path, tangents)):
        e1 = (e1 - tangent * e1.dot(tangent)).normalized()
        e2 = tangent.cross(e1)
        stretch = 1.0
        if 0 < i < len(path) - 1:
            stretch = 1.0 / max(0.5, tangent.dot((path[i + 1] - p).normalized()))
        for k in range(n):
            a = 2.0 * math.pi * k / n
            points.append(p + (e1 * math.cos(a) + e2 * math.sin(a)) * radius * stretch)
    faces = [list(range(n)), list(range(len(points) - 1, len(points) - n - 1, -1))]
    for i in range(len(path) - 1):
        for k in range(n):
            j = (k + 1) % n
            faces.append((i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k))
    emit(kind, points, faces, slot)


def loft_solid(rings, slot, kind="raw"):
    """A closed solid through a run of closed rings (each the same number of points), capped at
    both ends. `slot` is one name or a function of (station, ring point)."""
    n = len(rings[0])
    points = [Vector(p) for ring in rings for p in ring]
    faces, slots = [], []
    for s in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((s * n + i, s * n + j, (s + 1) * n + j, (s + 1) * n + i))
            slots.append(slot if isinstance(slot, str) else slot(s, i))
    for s in (0, len(rings) - 1):
        faces.append([s * n + i for i in range(n)])
        slots.append(slot if isinstance(slot, str) else slot(min(s, len(rings) - 2), 0))
    emit(kind, points, faces, slots)


def ngon(radius, u, n=16, phase=None, centre=(0.0, 0.0)):
    """A flat ring of n points round a vertical axis; by default a flat facet faces forward."""
    phase = math.pi / n if phase is None else phase
    return [Vector((centre[0] + radius * math.cos(phase + 2 * math.pi * i / n),
                    centre[1] + radius * math.sin(phase + 2 * math.pi * i / n), u)) for i in range(n)]


# ----------------------------------------------------------------------------------------------
# Plating: thin plates laid on flat faces, with dark gaps between them.
# ----------------------------------------------------------------------------------------------

def split_rect(rect, width, height, rng, max_size, min_size, out):
    """Cuts (s0, s1, t0, t1) of a patch `width` by `height` metres into panels no bigger than max_size."""
    s0, s1, t0, t1 = rect
    w, h = (s1 - s0) * width, (t1 - t0) * height
    if w <= max_size and h <= max_size and (max(w, h) < 2.0 * min_size or rng.random() < 0.55):
        out.append(rect)
        return
    if w >= h:
        cut = lerp(s0, s1, rng.choice((0.5, 0.5, 0.4, 0.6, 1.0 / 3.0, 2.0 / 3.0)))
        split_rect((s0, cut, t0, t1), width, height, rng, max_size, min_size, out)
        split_rect((cut, s1, t0, t1), width, height, rng, max_size, min_size, out)
    else:
        cut = lerp(t0, t1, rng.choice((0.5, 0.5, 0.4, 0.6, 1.0 / 3.0, 2.0 / 3.0)))
        split_rect((s0, s1, t0, cut), width, height, rng, max_size, min_size, out)
        split_rect((s0, s1, cut, t1), width, height, rng, max_size, min_size, out)


def clad(corners, out, rng, slot="hull_primary", alt=(("hull_secondary", 0.10),), max_size=6.0, min_size=2.0,
         height=0.08, gap=0.06, sink=0.05, kind="raw", vary=0.4, detail=None, grid=None):
    """Plates over a flat four-cornered face. corners: (s0 t0), (s1 t0), (s1 t1), (s0 t1); `out` is
    roughly the way the face looks (plates stand that way). `grid` = (columns, rows) gives a regular
    layout instead of a random one. `detail(rng, P, n, rect, w, h)` may add fittings on a plate."""
    c = [Vector(p) for p in corners]

    def P(s, t):
        return c[0] * (1 - s) * (1 - t) + c[1] * s * (1 - t) + c[2] * s * t + c[3] * (1 - s) * t

    n = (c[2] - c[0]).cross(c[3] - c[1])
    if n.length < 1e-9:
        return
    n.normalize()
    if n.dot(Vector(out)) < 0.0:
        n = -n
    width = ((c[1] - c[0]).length + (c[2] - c[3]).length) / 2
    tall = ((c[3] - c[0]).length + (c[2] - c[1]).length) / 2
    if width < 0.05 or tall < 0.05:
        return
    rects = []
    if grid:
        for i in range(grid[0]):
            for j in range(grid[1]):
                rects.append((i / grid[0], (i + 1) / grid[0], j / grid[1], (j + 1) / grid[1]))
    else:
        split_rect((0.0, 1.0, 0.0, 1.0), width, tall, rng, max_size, min_size, rects)
    gs, gt = gap / 2 / width, gap / 2 / tall
    for s0, s1, t0, t1 in rects:
        name = slot
        roll = rng.random()
        for other, chance in alt:
            if roll < chance:
                name = other
                break
            roll -= chance
        rise = height * (1.0 + vary * rng.choice((0.0, 0.0, 0.5, 1.0)))
        base = [P(s0 + gs, t0 + gt), P(s1 - gs, t0 + gt), P(s1 - gs, t1 - gt), P(s0 + gs, t1 - gt)]
        hexa([p - n * sink for p in base] + [p + n * rise for p in base], name, kind)
        if detail:
            detail(rng, P, n, (s0, s1, t0, t1), (s1 - s0) * width, (t1 - t0) * tall, rise)


def grille(lo, hi, axis, slot="metal_dark", pitch=0.05, back="armor_dark"):
    """A louvred vent filling the box lo..hi; `axis` is the direction the slats are stacked along."""
    box(lo, hi, back, kind="raw")
    span = hi[axis] - lo[axis]
    count = max(2, int(abs(span) / pitch))
    thin = min(range(3), key=lambda k: abs(hi[k] - lo[k]) if k != axis else 1e9)
    for i in range(count):
        a = [lo[k] for k in range(3)]
        b = [hi[k] for k in range(3)]
        a[axis] = lo[axis] + span * (i + 0.15) / count
        b[axis] = lo[axis] + span * (i + 0.70) / count
        grow = pitch * 0.25
        a2 = [min(a[k], b[k]) - (grow if k == thin else 0.0) for k in range(3)]
        b2 = [max(a[k], b[k]) + (grow if k == thin else 0.0) for k in range(3)]
        box(a2, b2, slot, kind="raw")


def clip_polygon(points, axis, limit, keep_below):
    """Sutherland-Hodgman: keeps the part of a flat polygon with point[axis] <= limit (or >=)."""
    out = []
    for i, p in enumerate(points):
        q = points[(i + 1) % len(points)]
        inside_p = (p[axis] <= limit) if keep_below else (p[axis] >= limit)
        inside_q = (q[axis] <= limit) if keep_below else (q[axis] >= limit)
        if inside_p:
            out.append(p)
        if inside_p != inside_q:
            t = (limit - p[axis]) / (q[axis] - p[axis])
            out.append(Vector(p).lerp(Vector(q), t))
    return out


def stripes(length, width, thick=0.003, pitch=0.5, slots=("hazard", "decal_dark"), sink=0.02, kind="raw"):
    """A band of slanted warning stripes lying in the local F-R plane: it runs from F = 0 to
    `length`, R = 0 to `width`, and stands `thick` proud of U = 0."""
    count = int(math.ceil((length + width) / pitch)) + 1
    for i in range(-int(math.ceil(width / pitch)) - 1, count):
        x = i * pitch
        quad = [Vector((x, 0.0, 0.0)), Vector((x + pitch, 0.0, 0.0)), Vector((x + pitch + width, width, 0.0)), Vector((x + width, width, 0.0))]
        quad = clip_polygon(quad, 0, 0.0, False)
        quad = clip_polygon(quad, 0, length, True) if len(quad) >= 3 else quad
        if len(quad) < 3:
            continue
        prism([Vector((p[0], p[1], -sink)) for p in quad], (0, 0, sink + thick), slots[i % len(slots)], kind=kind)


if (__package__ or "").startswith("Tools."):
    from Tools.site_letters import outline as _sign_outline, relief as _sign_relief
else:
    from pathlib import Path as _Path
    import sys as _sys
    _tools = str(_Path(__file__).resolve().parents[1])
    if _tools not in _sys.path:
        _sys.path.insert(0, _tools)
    from site_letters import outline as _sign_outline, relief as _sign_relief


def text_width(string, pixel):
    # Existing surfaces and placement offsets are authored in this envelope.
    return (len(string) * 6 - 1) * pixel


def text(string, origin, right, up, pixel, slot, depth=0.02, sink=0.02, kind="raw", centred=True):
    """Cast lettering. Origin is the bottom centre or bottom left as before."""
    if not string.strip():
        return
    right, up = Vector(right).normalized(), Vector(up).normalized()
    width, height = text_width(string, pixel), 7 * pixel
    offset = 0. if centred else width * .5
    points, faces = _sign_outline(string, width, height)
    cast, shell = _sign_relief(points, faces, -sink, depth)
    # In the local frame +Y is the direction of projection. Swapping Y and Z
    # reverses handedness, so reverse face winding before emitting solids.
    with placed(Vector(origin), forward=right, up=up):
        emit(kind, [(x + offset, d, y + height * .5) for x, y, d in cast],
             [face[::-1] for face in shell], slot)


def sign(string, centre, facing, pixel, slot, depth=0.02, sink=0.02, kind="raw"):
    """Lettering on a wall: `centre` is the middle of its bottom edge, `facing` the horizontal
    direction the wall looks (toward the reader)."""
    text(string, centre, (facing[1], -facing[0], 0.0), (0.0, 0.0, 1.0), pixel, slot, depth, sink, kind)


def floor_text(string, centre, top, pixel, slot, depth=0.003, sink=0.01, kind="raw"):
    """Lettering painted on a floor: `top` is the horizontal direction of the top of the letters."""
    text(string, (centre[0], centre[1], centre[2] if len(centre) > 2 else 0.0), (-top[1], top[0], 0.0), (top[0], top[1], 0.0), pixel, slot, depth, sink, kind)


NPC_SPOTS = []


def note_spot(role, point, facing, pose="stand", note=""):
    length = math.hypot(facing[0], facing[1]) or 1.0
    NPC_SPOTS.append({"role": role, "point": [round(point[0], 3), round(point[1], 3), round(point[2], 3)],
                      "facing": [round(facing[0] / length, 3), round(facing[1] / length, 3), 0.0], "pose": pose, "note": note})


# ----------------------------------------------------------------------------------------------
# Colliders: the simple solids of outpost_collision.glb, and lights / spots for the report.
# ----------------------------------------------------------------------------------------------

COLLIDERS = []   # (points in outpost space, faces, tag)
LIGHTS = []      # {kind, point, colour, lumens_suggested, radius_m}


def _collide(points, faces, tag):
    matrix = Context.matrix
    pts = [matrix @ Vector(p) for p in points]
    COLLIDERS.append((pts, faces, tag))
    if Context.mirror:
        COLLIDERS.append(([Vector((p[0], -p[1], p[2])) for p in pts], faces, tag))


def cbox(lo, hi, tag="solid"):
    a = [min(lo[i], hi[i]) for i in range(3)]
    b = [max(lo[i], hi[i]) for i in range(3)]
    _collide([(f, r, u) for f in (a[0], b[0]) for r in (a[1], b[1]) for u in (a[2], b[2])], BOX_FACES, tag)


def chexa(points, tag="solid"):
    _collide(points, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], tag)


def cprism(outline, offset, tag="solid"):
    n = len(outline)
    offset = Vector(offset)
    points = [Vector(p) for p in outline] + [Vector(p) + offset for p in outline]
    _collide(points, [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], tag)


def cloft(rings, tag="solid"):
    n = len(rings[0])
    points = [Vector(p) for ring in rings for p in ring]
    faces = [(s * n + i, s * n + (i + 1) % n, (s + 1) * n + (i + 1) % n, (s + 1) * n + i) for s in range(len(rings) - 1) for i in range(n)]
    faces += [[i for i in range(n)], [(len(rings) - 1) * n + i for i in range(n)]]
    _collide(points, faces, tag)


def note_light(kind, point, colour=(1.0, 0.95, 0.85), lumens=20000, radius=20.0):
    p = world(point)
    entries = [p] + ([Vector((p[0], -p[1], p[2]))] if Context.mirror else [])
    for q in entries:
        LIGHTS.append({"kind": kind, "point": [round(q[0], 3), round(q[1], 3), round(q[2], 3)],
                       "colour": [round(c, 3) for c in colour], "lumens_suggested": lumens, "radius_m": radius})


def build_collision_object(name="meridian_collision", skip_tags=()):
    bm = bmesh.new()
    for points, faces, tag in COLLIDERS:
        if tag in skip_tags:
            continue
        verts = [bm.verts.new(to_blender(p)) for p in points]
        for face in faces:
            if len(set(face)) >= 3:
                try:
                    bm.faces.new([verts[i] for i in face])
                except ValueError:
                    pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    found = bpy.data.materials.get("collision") or bpy.data.materials.new("collision")
    found.diffuse_color = (0.3, 0.7, 0.4, 1.0)
    mesh.materials.append(found)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ----------------------------------------------------------------------------------------------
# Finishing: buckets to one mesh, UVs, wear colours.
# ----------------------------------------------------------------------------------------------

def material(name):
    found = bpy.data.materials.get(name)
    if not found:
        found = bpy.data.materials.new(name)
        colour = SURFACES[name][0]
        found.diffuse_color = (*colour, 0.28 if name == "glass" else 1.0)
        shiny = name.startswith("metal") or name in ("corrugated", "brass")
        found.metallic = 0.9 if shiny else (0.6 if name.startswith("glass_tower") else 0.0)
        found.roughness = 0.35 if shiny or name in ("glass", "solar_cell", "water", "floor_polished") else (0.22 if name.startswith("glass_tower") else 0.6)
    return found


def apply_modifier(obj, kind, **settings):
    modifier = obj.modifiers.new(kind, kind)
    for key, value in settings.items():
        setattr(modifier, key, value)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def add_wear_loops(mesh, width):
    """Gives every big flat face an inner ring of vertices a little way in from its edge, so the
    Wear colours (which live on vertices) can tell a plate's worn rim from its clean middle."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    big = []
    for face in bm.faces:
        area = face.calc_area()
        if area > width * 1.2 and area / max(face.calc_perimeter(), 1e-6) > width * 1.7:
            big.append(face)
    bmesh.ops.inset_individual(bm, faces=big, thickness=width, depth=0.0, use_even_offset=True)
    bm.to_mesh(mesh)
    bm.free()


def finish_buckets(name):
    """Turns every bucket into a mesh object: mirror, bevel, shade, weighted normals. Then joins them."""
    objects = []
    counts = {}
    for (kind, mirror), bm in sorted(BUCKETS.items()):
        width, segments, angle, loop = KINDS[kind]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{kind}_{'pair' if mirror else 'single'}")
        bm.to_mesh(mesh)
        bm.free()
        for slot in SLOTS:
            mesh.materials.append(material(slot))
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        if mirror:
            apply_modifier(obj, "MIRROR", use_axis=(True, False, False), use_mirror_merge=False)
        if width > 0.0:
            apply_modifier(obj, "BEVEL", width=width, segments=segments, limit_method="ANGLE",
                           angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False)
        if loop > 0.0:
            add_wear_loops(obj.data, loop)
        obj.data.shade_smooth()
        obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 40.0)))
        apply_modifier(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=60, mode="FACE_AREA")
        obj.data.calc_loop_triangles()
        counts[mesh.name] = len(obj.data.loop_triangles)
        # Remember which vertices belong to finely finished parts (see bake_wear).
        fine = obj.data.attributes.new("wear_fine", "FLOAT", "POINT")
        fine.data.foreach_set("value", np.full(len(obj.data.vertices), 1.0 if width > 0.0 else 0.0, dtype=np.float32))
        objects.append(obj)
    BUCKETS.clear()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    whole = bpy.context.view_layer.objects.active
    whole.name = name
    whole.data.name = name
    bpy.ops.object.material_slot_remove_unused()
    return whole, counts


def box_project_uvs(mesh):
    """A UV map by box projection: every face is flattened along whichever axis it faces most,
    at 1 UV unit = 1 metre."""
    loops = len(mesh.loops)
    corner_vert = np.empty(loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corner_vert)
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    positions = positions.reshape(-1, 3)[corner_vert]
    normals = np.empty(len(mesh.polygons) * 3, dtype=np.float32)
    mesh.polygons.foreach_get("normal", normals)
    normals = normals.reshape(-1, 3)
    totals = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", totals)
    normals = np.repeat(normals, totals, axis=0)
    axis = np.argmax(np.abs(normals), axis=1)
    sign = np.sign(normals[np.arange(loops), axis])
    sign[sign == 0.0] = 1.0
    uv = np.empty((loops, 2), dtype=np.float32)
    x, y, z = positions[:, 0], positions[:, 1], positions[:, 2]
    uv[:, 0] = np.where(axis == 0, -y * sign, np.where(axis == 1, x * sign, x * sign))
    uv[:, 1] = np.where(axis == 2, y, z)
    layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers[0]
    layer.data.foreach_set("uv", uv.reshape(-1))


def bake_wear(obj, rays=True, ray_limit_u=None, strength=1.0):
    """The vertex colour layer "Wear", worked out from the mesh's own shape (as on the ship).
    Red (paint chips): how sharply the faces round a vertex fold outward; 16 degrees or less is 0,
    a right-angle corner is 1. Green (dirt): the same for inward folds, or how hemmed-in the vertex
    is (five short rays), plus a little grime on faces that look down.
    The far plating and the big bodies have no wear loops (their faces are metres across), so
    there every vertex is a corner: those vertices get a low, patchy red (0.32 at most) instead of
    a full one, which reads as uneven weathering across the plate rather than a plate chipped bare."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    count = len(bm.verts)
    convex = np.zeros(count)
    concave = np.zeros(count)
    shortest = np.full(count, 99.0)
    for edge in bm.edges:
        length = edge.calc_length()
        a, b = edge.verts[0].index, edge.verts[1].index
        if length < shortest[a]:
            shortest[a] = length
        if length < shortest[b]:
            shortest[b] = length
        if len(edge.link_faces) != 2:
            continue
        angle = edge.calc_face_angle_signed(0.0)
        for index in (a, b):
            if angle > convex[index]:
                convex[index] = angle
            elif -angle > concave[index]:
                concave[index] = -angle
    near_convex = np.zeros(count)
    near_concave = np.zeros(count)
    for edge in bm.edges:
        if edge.calc_length() < 0.016:
            a, b = edge.verts[0].index, edge.verts[1].index
            near_convex[a], near_convex[b] = max(near_convex[a], convex[b]), max(near_convex[b], convex[a])
            near_concave[a], near_concave[b] = max(near_concave[a], concave[b]), max(near_concave[b], concave[a])
    low, span = math.radians(16.0), math.radians(40.0)
    red = np.clip((convex + 0.5 * near_convex - low) / span, 0.0, 1.0)
    green = np.clip((concave + 0.5 * near_concave - low) / span, 0.0, 1.0)

    normal = np.array([v.normal[:] for v in bm.verts])
    co = np.array([v.co[:] for v in bm.verts])
    clean_slots = [i for i, slot in enumerate(obj.material_slots)
                   if slot.name in ("glass", "glass_tower", "glass_tower_pale", "water") or SURFACES[slot.name][4] is not None]
    glass = [i for i, slot in enumerate(obj.material_slots) if slot.name == "glass"]
    clean = np.zeros(count, dtype=bool)          # glass and lamps neither chip nor hold grime
    for face in bm.faces:
        if face.material_index in clean_slots:
            for vert in face.verts:
                clean[vert.index] = True
    if rays:
        # Glass and paint are left out of the ray test: a pane is not dirt-catching clutter for its
        # own frame, and a painted line does not make a crevice of the plate it lies on.
        skip = glass + [i for i, slot in enumerate(obj.material_slots) if slot.name in ("tarmac_paint", "tarmac_yellow", "hazard", "decal_dark")]
        solid = bm.copy()
        bmesh.ops.delete(solid, geom=[f for f in solid.faces if f.material_index in skip], context="FACES")
        tree = BVHTree.FromBMesh(solid)
        solid.free()
        hemisphere = [Vector(d).normalized() for d in ((0, 0, 1), (0.8, 0, 0.6), (-0.8, 0, 0.6), (0, 0.8, 0.6), (0, -0.8, 0.6))]
        reach = 0.12
        hemmed = np.zeros(count)
        for vert in bm.verts:
            if shortest[vert.index] > 0.3:
                continue                      # big plain faces out in the open: not worth the rays
            n = vert.normal
            e1, e2 = perpendiculars(n)
            start = vert.co + n * 0.004
            hits = 0.0
            for d in hemisphere:
                hit = tree.ray_cast(start, e1 * d.x + e2 * d.y + n * d.z, reach)
                if hit[0] is not None:
                    hits += 1.0 - hit[3] / reach
            hemmed[vert.index] = hits / len(hemisphere)
        green = np.maximum(green, np.clip((hemmed - 0.15) * 1.7, 0.0, 0.65))
        red = red * (1.0 - np.clip((hemmed - 0.15) * 2.0, 0.0, 1.0))
    bm.free()
    # Plates with no wear loop: patchy weathering instead of a fully chipped plate.
    fine = np.ones(count, dtype=np.float32)
    if "wear_fine" in mesh.attributes:
        mesh.attributes["wear_fine"].data.foreach_get("value", fine)
        mesh.attributes.remove(mesh.attributes["wear_fine"])
    far = fine < 0.5
    noise = np.random.default_rng(7).random(count)
    red = np.where(far, red * 0.32 * (0.1 + 0.9 * noise * noise), red)
    green = np.where(far, np.minimum(green, 0.6) * (0.3 + 0.7 * noise[::-1]), green)
    green = np.clip(green + np.clip(-normal[:, 2], 0.0, 1.0) * 0.18, 0.0, 1.0)
    # Splash and dust where walls and legs meet the ground: upright faces, most in the lowest half metre.
    upright = 1.0 - np.abs(normal[:, 2])
    splash = np.clip((0.75 - co[:, 2]) / 0.75, 0.0, 1.0) * (co[:, 2] > 0.075)
    green = np.clip(green + upright * splash * (0.22 + 0.25 * noise), 0.0, 1.0)
    red[clean], green[clean] = 0.0, 0.0
    red, green = red * strength, green * strength             # a place that is kept clean wears less

    colours = np.zeros((count, 4), dtype=np.float32)
    colours[:, 0], colours[:, 1], colours[:, 3] = red, green, 1.0
    layer = mesh.color_attributes.new("Wear", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", colours.reshape(-1))
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find("Wear")
    corner_vert = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corner_vert)
    return {"red_mean": round(float(red[corner_vert].mean()), 3), "green_mean": round(float(green[corner_vert].mean()), 3),
            "red_over_half": round(float((red[corner_vert] > 0.5).mean()), 3), "green_over_half": round(float((green[corner_vert] > 0.5).mean()), 3)}


class Probe:
    """Ray casts against a finished mesh, in Meridian space."""

    def __init__(self, obj, skip_slots=()):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        if skip_slots:
            skip = [i for i, slot in enumerate(obj.material_slots) if slot.name in skip_slots]
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in skip], context="FACES")
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        names = [slot.name for slot in obj.material_slots]
        self.slots = [names[f.material_index] if names else "collision" for f in bm.faces]
        self.tree = BVHTree.FromBMesh(bm)
        bm.free()

    def cast(self, origin, direction, reach=100.0):
        """Returns (distance, slot name) of the first thing hit, or (None, None)."""
        hit = self.tree.ray_cast(to_blender(origin), to_blender(direction).normalized(), reach)
        if hit[0] is None:
            return None, None
        return hit[3], self.slots[hit[2]]

    def floor(self, f, r, u, above=1.0, below=1.5):
        """The height of the first surface under (f, r, u + above), or None within `below` under u."""
        distance, slot = self.cast((f, r, u + above), (0, 0, -1), above + below)
        if distance is None:
            return None
        return u + above - distance

    def nearest(self, point, reach=1.0):
        co, normal, index, distance = self.tree.find_nearest(to_blender(point), reach)
        return distance


# ----------------------------------------------------------------------------------------------
# Things a place on the ground needs: hoses and cables, slabs, paint on the ground.
# ----------------------------------------------------------------------------------------------

TOP = 0.06        # the top of every paved slab
CHAMFER = 0.43    # how far a slab's chamfered edge runs out (it falls from TOP to 2 cm under the ground)
SLABS = []        # {name, f, r, top}: every paved rectangle, for the report and the checks


def smooth_path(points, steps=4):
    """A Catmull-Rom curve through the points."""
    pts = [Vector(p) for p in points]
    if len(pts) < 3:
        return pts
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for k in range(steps):
            t = k / steps
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


def hose(points, radius, slot="rubber", n=6, steps=4, kind="raw"):
    pipe(smooth_path(points, steps), radius, slot, n=n, kind=kind)


def catenary(p0, p1, sag, count=10):
    """Points along a hanging line from p0 to p1 that dips `sag` in the middle."""
    p0, p1 = Vector(p0), Vector(p1)
    return [p0.lerp(p1, i / count) - Vector((0.0, 0.0, sag * 4.0 * (i / count) * (1.0 - i / count))) for i in range(count + 1)]


def slab(name, f0, f1, r0, r1, chamfer="nsew", panel=4.0, slot="concrete", joint="concrete_dark", top=TOP,
         panels=True, patch=0.0, rng=None, collide=True, record=True):
    """A paved slab: its top at `top`, its foundation down to -0.6. Sides named in `chamfer`
    (n = +F, s = -F, e = +R, w = -R) fall away at about 10 degrees so nothing meets a step; the
    others are cut square, for where another slab or a building's floor carries on."""
    cs = {side: (CHAMFER if side in chamfer else 0.0) for side in "nsew"}

    def ring(u, grow):
        return [(f0 - cs["s"] * grow, r0 - cs["w"] * grow, u), (f1 + cs["n"] * grow, r0 - cs["w"] * grow, u),
                (f1 + cs["n"] * grow, r1 + cs["e"] * grow, u), (f0 - cs["s"] * grow, r1 + cs["e"] * grow, u)]

    if panels:
        # The body's top sits 4 mm under the panels (it shows as the joints between them); a rim
        # brings its edge back up so the chamfer starts at the very top, as the collision's does.
        points = ring(top - 0.004, 0.0) + ring(top, 0.0) + ring(-0.02, 1.0) + ring(-0.6, 1.0)
        faces = [(0, 1, 2, 3)] + [(k * 4 + i, k * 4 + (i + 1) % 4, k * 4 + 4 + (i + 1) % 4, k * 4 + 4 + i) for k in range(3) for i in range(4)] + [(15, 14, 13, 12)]
        emit("raw", points, faces, [joint] * 5 + [slot] * 4 + [joint] * 5)
    else:
        points = ring(top, 0.0) + ring(-0.02, 1.0) + ring(-0.6, 1.0)
        faces = [(0, 1, 2, 3)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + \
                [(4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i) for i in range(4)] + [(11, 10, 9, 8)]
        emit("raw", points, faces, [slot] * 5 + [joint] * 5)
    if panels:
        nf, nr = max(1, int(round((f1 - f0) / panel))), max(1, int(round((r1 - r0) / panel)))
        gap = 0.012
        for i in range(nf):
            for j in range(nr):
                fa, fb = lerp(f0, f1, i / nf), lerp(f0, f1, (i + 1) / nf)
                ra, rb = lerp(r0, r1, j / nr), lerp(r0, r1, (j + 1) / nr)
                name_ = slot
                if rng is not None and patch > 0.0 and rng.random() < patch:
                    name_ = rng.choice(("concrete_light",) * 5 + ("concrete_dark",))
                box((fa + (gap if i else 0.0), ra + (gap if j else 0.0), top - 0.035),
                    (fb - (gap if i < nf - 1 else 0.0), rb - (gap if j < nr - 1 else 0.0), top), name_, kind="floor")
    if collide:
        cloft([ring(top, 0.0), ring(-0.02, 1.0), ring(-0.6, 1.0)], tag="slab")
    if record:
        SLABS.append({"name": name, "f": [f0, f1], "r": [r0, r1], "top": top})


def paint_box(f0, f1, r0, r1, slot="tarmac_paint", top=TOP, thick=0.003):
    box((f0, r0, top - 0.012), (f1, r1, top + thick), slot, kind="raw")


def paint_line(p0, p1, width, slot="tarmac_paint", top=TOP, thick=0.003):
    """A painted line between two ground points (f, r)."""
    a, b = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    along = (b - a).normalized()
    side = Vector((-along[1], along[0], 0.0)) * (width / 2)
    low, high = Vector((0, 0, top - 0.012)), Vector((0, 0, top + thick))
    hexa([a - side + low, a + side + low, a + side + high, a - side + high,
          b - side + low, b + side + low, b + side + high, b - side + high], slot, kind="raw")


def paint_ring(centre, radius, width, slot="tarmac_paint", n=48, top=TOP, start=0.0, end=360.0, thick=0.003):
    """A painted circle (or an arc of one, in degrees: 0 is forward, 90 is right)."""
    count = max(2, int(round(n * (end - start) / 360.0)))
    for i in range(count):
        a0, a1 = math.radians(lerp(start, end, i / count)), math.radians(lerp(start, end, (i + 1) / count))
        pts = []
        for u in (top - 0.012, top + thick):
            for rad, ang in ((radius - width / 2, a0), (radius + width / 2, a0), (radius + width / 2, a1), (radius - width / 2, a1)):
                pts.append((centre[0] + rad * math.cos(ang), centre[1] + rad * math.sin(ang), u))
        hexa(pts, slot, kind="raw")


def stain(centre, radius, rng, slot="concrete_dark", top=TOP):
    """A dark patch on a slab: spilt oil, a scorch."""
    pts = []
    for i in range(9):
        a = 2 * math.pi * i / 9
        rad = radius * rng.uniform(0.6, 1.0)
        pts.append((centre[0] + math.cos(a) * rad, centre[1] + math.sin(a) * rad, top - 0.01))
    prism(pts, (0, 0, 0.0115), slot, kind="raw")


def ground_plate(f0, f1, r0, r1, slot="metal_dark", top=TOP, studs=True, grate=False):
    """A cover set into a slab: a utility plate with bolts, or a drain grating."""
    box((f0, r0, top - 0.03), (f1, r1, top + 0.004), "floor_grate" if grate else slot, kind="raw")
    if grate:
        long_f = (f1 - f0) > (r1 - r0)
        count = int(((f1 - f0) if long_f else (r1 - r0)) / 0.09)
        for i in range(count):
            t = (i + 0.5) / count
            if long_f:
                box((lerp(f0, f1, t) - 0.015, r0 + 0.03, top - 0.02), (lerp(f0, f1, t) + 0.015, r1 - 0.03, top + 0.0045), "decal_dark", kind="raw")
            else:
                box((f0 + 0.03, lerp(r0, r1, t) - 0.015, top - 0.02), (f1 - 0.03, lerp(r0, r1, t) + 0.015, top + 0.0045), "decal_dark", kind="raw")
    elif studs:
        for f in (f0 + 0.06, f1 - 0.06):
            for r in (r0 + 0.06, r1 - 0.06):
                revolve((f, r, top + 0.002), (0, 0, 1), [(0.0, 0.018), (0.0035, 0.018)], "metal_bare", n=6, kind="raw")


# ----------------------------------------------------------------------------------------------
# Things a city needs: a lot of paving cheaply, terraces, ramps, stairs, balustrades.
# ----------------------------------------------------------------------------------------------

def pave(name, f0, f1, r0, r1, chamfer="nsew", slot="paving_light", joint="paving_dark", pitch=4.0, top=TOP, base=-0.6,
         collide=True, record=True, phase=(0.0, 0.0), joint_width=0.035):
    """A paved slab like slab(), but one face with its joints drawn on it as thin dark strips, so a
    plaza sixty metres across costs a few hundred triangles. `pitch` is the joint spacing (one
    number, or (along f, along r)); 0 leaves it plain."""
    cs = {side: (CHAMFER if side in chamfer else 0.0) for side in "nsew"}

    def ring(u, grow):
        return [(f0 - cs["s"] * grow, r0 - cs["w"] * grow, u), (f1 + cs["n"] * grow, r0 - cs["w"] * grow, u),
                (f1 + cs["n"] * grow, r1 + cs["e"] * grow, u), (f0 - cs["s"] * grow, r1 + cs["e"] * grow, u)]

    low = min(-0.02, top - 0.08)
    points = ring(top, 0.0) + ring(low, 1.0) + ring(base, 1.0)
    faces = [(0, 1, 2, 3)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + \
            [(4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i) for i in range(4)] + [(11, 10, 9, 8)]
    emit("raw", points, faces, [slot] * 5 + [joint] * 5)
    pf, pr = (pitch, pitch) if not isinstance(pitch, tuple) else pitch
    if pf > 0.0:
        f = f0 + (phase[0] % pf or pf)
        while f < f1 - 0.2:
            box((f - joint_width / 2, r0 + 0.02, top - 0.012), (f + joint_width / 2, r1 - 0.02, top + 0.004), joint, kind="raw")
            f += pf
    if pr > 0.0:
        r = r0 + (phase[1] % pr or pr)
        while r < r1 - 0.2:
            box((f0 + 0.02, r - joint_width / 2, top - 0.012), (f1 - 0.02, r + joint_width / 2, top + 0.004), joint, kind="raw")
            r += pr
    if collide:
        cloft([ring(top, 0.0), ring(low, 1.0)], tag="slab")       # (the ground itself is under it)
    if record:
        SLABS.append({"name": name, "f": [f0, f1], "r": [r0, r1], "top": top})


def band(f0, f1, r0, r1, slot, top=TOP, thick=0.004):
    """A flat inlay or painted band on a floor."""
    box((f0, r0, top - 0.012), (f1, r1, top + thick), slot, kind="raw")


def ramp(top_mid, direction, width, rise, length, slot="concrete", base=-0.3, strips="concrete_dark", collide=True):
    """A straight ramp: `top_mid` is the middle of its top edge (f, r, u); it falls `rise` over
    `length` along `direction` (f, r). Collides as itself."""
    with placed(top_mid, forward=(direction[0], direction[1], 0.0)):
        h = width / 2
        low = base - top_mid[2]
        points = [(0, -h, 0), (0, h, 0), (0, h, low), (0, -h, low), (length, -h, -rise), (length, h, -rise), (length, h, low), (length, -h, low)]
        hexa(points, slot, kind="raw")
        if strips:
            count = int(length / 1.5)
            for i in range(1, count):
                a = length * i / count
                z = -rise * a / length
                dz = -rise * 0.06 / length
                hexa([(a, -h + 0.15, z - 0.012), (a, h - 0.15, z - 0.012), (a, h - 0.15, z + 0.004), (a, -h + 0.15, z + 0.004),
                      (a + 0.06, -h + 0.15, z + dz - 0.012), (a + 0.06, h - 0.15, z + dz - 0.012), (a + 0.06, h - 0.15, z + dz + 0.004), (a + 0.06, -h + 0.15, z + dz + 0.004)],
                     strips, kind="raw")
        if collide:
            chexa(points, tag="ramp")


def stairs(top_mid, direction, width, rise, tread=0.32, slot="concrete_light", nosing="concrete_dark", base=-0.3, collide=True):
    """A straight flight coming down from `top_mid` (the middle of the top edge) along `direction`:
    risers of 0.16 m at most. It collides as a ramp laid over the nosings. Returns the run."""
    count = max(2, int(math.ceil(rise / 0.16 - 1e-6)))
    riser = rise / count
    run = (count - 1) * tread
    with placed(top_mid, forward=(direction[0], direction[1], 0.0)):
        h = width / 2
        low = base - top_mid[2]
        for i in range(count - 1):
            box((i * tread, -h, low), ((i + 1) * tread, h, -(i + 1) * riser), slot, kind="raw")
            box(((i + 1) * tread - 0.05, -h + 0.02, -(i + 1) * riser - 0.01), ((i + 1) * tread - 0.005, h - 0.02, -(i + 1) * riser + 0.004), nosing, kind="raw")
        if collide:
            chexa([(0, -h, 0), (0, h, 0), (0, h, low), (0, -h, low), (run, -h, -rise), (run, h, -rise), (run, h, low), (run, -h, low)], tag="stairs")
    return run


def balustrade(p0, p1, height=1.1, glass=True, pitch=2.0, rail="metal_bare", post="metal_dark", collide=True, ends=True):
    """A glass balustrade (or a rail on posts) from p0 to p1 (f, r, u at its foot; it may slope)."""
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    if length < 0.05:
        return
    count = max(1, int(round(length / pitch)))
    up = Vector((0.0, 0.0, 1.0))
    for i in range(count + 1):
        if not ends and i in (0, count):
            continue
        q = p0.lerp(p1, i / count)
        bar(q, q + up * height, 0.05, 0.05, post, kind="raw", up=(p1 - p0))
    bar(p0 + up * height, p1 + up * height, 0.07, 0.045, rail, kind="raw")
    if glass:
        a, b = p0 + up * 0.08, p1 + up * 0.08
        side = (p1 - p0).normalized().cross(up) * 0.008
        top = up * (height - 0.16)
        hexa([a - side, a + side, a + side + top, a - side + top, b - side, b + side, b + side + top, b - side + top], "glass", kind="raw")
    else:
        bar(p0 + up * (height * 0.5), p1 + up * (height * 0.5), 0.035, 0.035, rail, kind="raw")
    if collide:
        side = (p1 - p0).normalized().cross(up) * 0.04
        top = up * height
        chexa([p0 - side, p0 + side, p0 + side + top, p0 - side + top, p1 - side, p1 + side, p1 + side + top, p1 - side + top], tag="rail")


def cpost(f, r, u0, u1, radius=0.14, tag="post"):
    """The cheapest collider for a pole: a three-sided spike (four triangles)."""
    pts = [(f + radius * math.cos(a), r + radius * math.sin(a), u0) for a in (0.0, 2.094, 4.189)] + [(f, r, u1)]
    _collide(pts, [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], tag)


def panel(corners, out, slot, proud=0.03, sink=0.02, kind="raw"):
    """A thin plate over four corners of a flat face, standing `proud` of it along `out`."""
    n = Vector(out)
    hexa([Vector(c) - n * sink for c in corners] + [Vector(c) + n * proud for c in corners], slot, kind)


def disc(centre, radius, thick, slot, n=24, kind="raw"):
    """A flat disc lying on the ground with its top at centre's u."""
    revolve((centre[0], centre[1], centre[2] - thick), (0, 0, 1), [(0.0, radius), (thick, radius)], slot, n=n, kind=kind)
