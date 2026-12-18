"""Core ship-space geometry engine, context managers, bevel/wear/UV/GLB pipeline & aerospace primitives.

Coordinate convention (100% compatible with SpaceShip.cpp & wyvern.json):
  - Ship space (metres): F forward (nose), R right (starboard), U up.
  - Cabin floor is U = 0; ground plane when landed is U = -GEAR.
  - Blender space: (-R, -F, U), so ship forward (+F) points along Blender -Y and up is +Z.
"""

import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# Canonical ship material slots (exact wyvern.json slot ordering + optional hull_trim & machinery).
SLOT_COLOURS = {
    "hull_primary": (0.76, 0.78, 0.80),
    "hull_secondary": (0.14, 0.16, 0.20),
    "hull_accent": (0.85, 0.24, 0.04),
    "armor_dark": (0.045, 0.05, 0.056),
    "metal_bare": (0.62, 0.64, 0.67),
    "metal_dark": (0.13, 0.14, 0.16),
    "glass": (0.14, 0.22, 0.26),
    "interior_panel": (0.48, 0.50, 0.52),
    "interior_dark": (0.11, 0.12, 0.135),
    "floor_grate": (0.16, 0.17, 0.18),
    "seat_fabric": (0.08, 0.09, 0.12),
    "screen": (0.06, 0.80, 0.92),
    "light_white": (1.0, 0.96, 0.88),
    "light_red": (1.0, 0.10, 0.06),
    "light_green": (0.12, 1.0, 0.28),
    "engine_glow": (0.20, 0.76, 1.0),
    "hazard": (0.94, 0.72, 0.05),
    "decal_dark": (0.028, 0.030, 0.036),
    "rubber": (0.022, 0.022, 0.026),
    "display_left": (0.04, 0.46, 0.56),
    "display_centre": (0.04, 0.46, 0.56),
    "display_right": (0.04, 0.46, 0.56),
    "hull_trim": (0.24, 0.26, 0.30),
    "hull_trim_sheet": (0.30, 0.32, 0.36),
    "machinery": (0.28, 0.30, 0.33),
}
SLOTS = list(SLOT_COLOURS)

# Safe Blender V-ranges for each band of SourceAssets/generated/ship_textures/ship_hull_trim_*.png
TRIM_BANDS_V = {
    "chamfered_rib": (0.9059, 0.9940),
    "intake_louvers": (0.8058, 0.8939),
    "maintenance_hatch": (0.7062, 0.7938),
    "greeble_trench": (0.6061, 0.6942),
    "caution_chevrons": (0.5060, 0.5941),
    "livery_stripe": (0.4059, 0.4941),
    "titanium_thruster_ring": (0.3058, 0.3939),
    "canopy_seal": (0.2062, 0.2938),
    "emissive_nav_strip": (0.1061, 0.1942),
    "aerospace_stencils": (0.0060, 0.0941),
}

# U-ranges inside Band 9 (aerospace_stencils) of ship_hull_trim
STENCIL_U = {
    "wyv04": (0.012, 0.195),
    "no_step": (0.205, 0.370),
    "rescue": (0.378, 0.578),
    "dock": (0.574, 0.690),
    "warning_thrust": (0.700, 0.990),
}

# Edge finish buckets: (bevel_width_m, segments, angle_limit_deg).
KINDS = {
    "shell": (0.012, 2, 16.0),   # main faceted fuselage & aerodynamic skins
    "plate": (0.008, 1, 16.0),   # sleek flush hull fairings & cowlings
    "curve": (0.007, 1, 30.0),   # curved surfaces & swept fins
    "hard": (0.007, 1, 24.0),    # structural frames, bulkheads, consoles
    "round": (0.004, 1, 32.0),   # turned parts: barrels, pistons, nozzles, pipes
    "fine": (0.0022, 1, 30.0),   # small hardware fittings & bezels
    "soft": (0.016, 2, 24.0),    # seat cushions & bolsters
    "raw": (0.0, 0, 30.0),       # no bevel: glass, displays, thin decals, emissive strips
}

SHIP_TO_BLENDER = Matrix((
    (0.0, -1.0, 0.0, 0.0),
    (-1.0, 0.0, 0.0, 0.0),
    (0.0, 0.0, 1.0, 0.0),
    (0.0, 0.0, 0.0, 1.0),
))


# ----------------------------------------------------------------------------------------------
# Small math & coordinate helpers
# ----------------------------------------------------------------------------------------------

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


def sgn(x):
    return -1.0 if x < 0.0 else 1.0


def spread(lo, hi, count):
    if count <= 1:
        return [0.5 * (lo + hi)]
    return [lerp(lo, hi, i / (count - 1)) for i in range(count)]


def smoothstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def perpendiculars(axis):
    axis = Vector(axis).normalized()
    helper = Vector((0.0, 0.0, 1.0)) if abs(axis.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    e1 = axis.cross(helper).normalized()
    e2 = axis.cross(e1).normalized()
    return e1, e2


# ----------------------------------------------------------------------------------------------
# Global build state & context managers
# ----------------------------------------------------------------------------------------------

class Context:
    matrix = Matrix.Identity(4)
    mirror = True
    group = ""
    part = ""
    trim_id = 0


BUCKETS = {}
PART_NAMES = {}
NOZZLES = []
LIGHTS = []
DISPLAYS = []
GEAR_POINTS = {}
TRIM_SPECS = []


def reset_state():
    """Clears all accumulated geometry buckets and report registries for a fresh ship build."""
    for bm in BUCKETS.values():
        bm.free()
    BUCKETS.clear()
    PART_NAMES.clear()
    NOZZLES.clear()
    LIGHTS.clear()
    DISPLAYS.clear()
    GEAR_POINTS.clear()
    TRIM_SPECS.clear()
    Context.matrix = Matrix.Identity(4)
    Context.mirror = True
    Context.group = ""
    Context.part = ""
    Context.trim_id = 0


class placed:
    """Local ship-space transform context: local F -> forward, local U -> up."""

    def __init__(self, origin=(0.0, 0.0, 0.0), forward=(1.0, 0.0, 0.0), up=(0.0, 0.0, 1.0), scale=1.0):
        f = Vector(forward).normalized()
        u = Vector(up)
        u = (u - f * u.dot(f)).normalized()
        r = u.cross(f)
        m = Matrix.Identity(4)
        for row in range(3):
            m[row][0] = f[row] * scale
            m[row][1] = r[row] * scale
            m[row][2] = u[row] * scale
            m[row][3] = origin[row]
        self.local = m

    def __enter__(self):
        self.saved = Context.matrix
        Context.matrix = self.saved @ self.local
        return self

    def __exit__(self, *exc):
        Context.matrix = self.saved


class mirrored:
    """Toggle symmetry across R = 0."""

    def __init__(self, on):
        self.on = on

    def __enter__(self):
        self.saved = Context.mirror
        Context.mirror = self.on
        return self

    def __exit__(self, *exc):
        Context.mirror = self.saved


class grouped:
    """Tag faces in a named group (e.g. 'dash' for pilot sight-line checks)."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.saved = Context.group
        Context.group = self.name
        return self

    def __exit__(self, *exc):
        Context.group = self.saved


class moving:
    """Tag faces as a moving part ('ramp_inner', 'gear_main_{side}', etc.)."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.saved = Context.part
        Context.part = self.name
        return self

    def __exit__(self, *exc):
        Context.part = self.saved


def world(p):
    return Context.matrix @ Vector(p)


def bucket(kind):
    key = (kind, Context.mirror, Context.group, Context.part)
    if key not in BUCKETS:
        BUCKETS[key] = bmesh.new()
    return BUCKETS[key]


def note_light(kind, point, both_sides=None):
    p = world(point)
    LIGHTS.append({"kind": kind, "point": [round(p[0], 3), round(p[1], 3), round(p[2], 3)]})
    if Context.mirror if both_sides is None else both_sides:
        LIGHTS.append({"kind": kind, "point": [round(p[0], 3), round(-p[1], 3), round(p[2], 3)]})


def lamp(kind, slot, lo, hi):
    box(lo, hi, slot, kind="raw")
    note_light(kind, [(a + b) / 2.0 for a, b in zip(lo, hi)])


# ----------------------------------------------------------------------------------------------
# Solid geometry primitives
# ----------------------------------------------------------------------------------------------

BOX_FACES = [
    (0, 1, 3, 2),
    (4, 6, 7, 5),
    (0, 4, 5, 1),
    (2, 3, 7, 6),
    (0, 2, 6, 4),
    (1, 5, 7, 3),
]


def emit(kind, points, faces, slot):
    """Adds one closed solid in local ship space."""
    bm = bucket(kind)
    matrix = Context.matrix
    verts = [bm.verts.new(to_blender(matrix @ Vector(p))) for p in points]
    single = SLOTS.index(slot) if isinstance(slot, str) else None
    trim_layer = None
    if Context.trim_id:
        trim_layer = bm.faces.layers.int.get("trim_id") or bm.faces.layers.int.new("trim_id")
    for number, face in enumerate(faces):
        if len(set(face)) < 3:
            continue
        try:
            made = bm.faces.new([verts[i] for i in face])
        except ValueError:
            continue
        made.material_index = single if single is not None else SLOTS.index(slot[number])
        if trim_layer is not None:
            made[trim_layer] = Context.trim_id


def box(lo, hi, slot, kind="hard"):
    points = [(f, r, u) for f in (lo[0], hi[0]) for r in (lo[1], hi[1]) for u in (lo[2], hi[2])]
    emit(kind, points, BOX_FACES, slot)


def hexa(points, slot, kind="hard"):
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    emit(kind, points, faces, slot)


def prism(outline, offset, slot, kind="hard", cap_slot=None):
    n = len(outline)
    offset = Vector(offset)
    points = [Vector(p) for p in outline] + [Vector(p) + offset for p in outline]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [
        (i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)
    ]
    slots = slot if cap_slot is None else [cap_slot, cap_slot] + [slot] * n
    emit(kind, points, faces, slots)


def ring_frame(outer, inner, offset, slot, kind="hard", closed=True):
    n = len(outer)
    offset = Vector(offset)
    points = (
        [Vector(p) for p in outer]
        + [Vector(p) for p in inner]
        + [Vector(p) + offset for p in outer]
        + [Vector(p) + offset for p in inner]
    )
    faces = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        faces += [
            (i, j, n + j, n + i),
            (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i),
            (i, j, 2 * n + j, 2 * n + i),
            (n + i, n + j, 3 * n + j, 3 * n + i),
        ]
    if not closed:
        faces += [(0, n, 3 * n, 2 * n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]
    emit(kind, points, faces, slot)


def bar(p0, p1, width, height, slot, kind="hard", up=(0.0, 0.0, 1.0)):
    p0, p1 = Vector(p0), Vector(p1)
    axis = (p1 - p0).normalized()
    upv = Vector(up)
    upv = upv - axis * upv.dot(axis)
    upv = upv.normalized() if upv.length > 1e-6 else perpendiculars(axis)[0]
    side = axis.cross(upv)
    ring = [
        side * (-width / 2) - upv * (height / 2),
        side * (width / 2) - upv * (height / 2),
        side * (width / 2) + upv * (height / 2),
        side * (-width / 2) + upv * (height / 2),
    ]
    hexa([p0 + o for o in ring] + [p1 + o for o in ring], slot, kind)


def revolve(origin, axis, profile, slot, n=24, kind="round", loop=False, start=0.0):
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
        for ring, name in (
            (rings[0], slot if isinstance(slot, str) else slot[0]),
            (rings[-1], slot if isinstance(slot, str) else slot[-1]),
        ):
            if len(ring) > 1:
                faces.append(list(ring))
                slots.append(name)
    emit(kind, points, faces, slots)


def cyl(p0, p1, radius, slot, n=16, kind="round", radius1=None):
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    if length < 1e-6:
        return
    revolve(p0, p1 - p0, [(0.0, radius), (length, radius if radius1 is None else radius1)], slot, n=n, kind=kind)


def ball(centre, radius, slot, n=20, kind="round", squash=1.0, axis=(0.0, 0.0, 1.0)):
    steps = max(4, n // 2)
    profile = [
        (-math.cos(math.pi * i / steps) * radius * squash, math.sin(math.pi * i / steps) * radius)
        for i in range(steps + 1)
    ]
    profile[0] = (profile[0][0], 0.0)
    profile[-1] = (profile[-1][0], 0.0)
    revolve(centre, axis, profile, slot, n=n, kind=kind)


def pipe(path, radius, slot, n=8, kind="round"):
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


def loft_solid(rings, slot, kind="plate", cap_slots=None):
    """Closed solid through closed rings; `slot` may be a string or callable(station, edge)."""
    n = len(rings[0])
    points = [Vector(p) for ring in rings for p in ring]
    faces, slots = [], []
    for s in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((s * n + i, s * n + j, (s + 1) * n + j, (s + 1) * n + i))
            slots.append(slot if isinstance(slot, str) else slot(s, i))
    for idx, s in enumerate((0, len(rings) - 1)):
        faces.append([s * n + i for i in range(n)])
        if cap_slots is not None:
            slots.append(cap_slots[idx])
        else:
            slots.append(slot if isinstance(slot, str) else slot(min(s, len(rings) - 2), 0))
    emit(kind, points, faces, slots)


def grid_solid(upper, lower, slot, kind="plate"):
    rows, cols = len(upper), len(upper[0])
    points = [p for row in upper for p in row] + [p for row in lower for p in row]
    half = rows * cols
    faces = []
    for i in range(rows - 1):
        for j in range(cols - 1):
            quad = (i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j)
            faces.append(quad)
            faces.append(tuple(half + q for q in reversed(quad)))
    edge = (
        [(0, j) for j in range(cols)]
        + [(i, cols - 1) for i in range(1, rows)]
        + [(rows - 1, j) for j in range(cols - 2, -1, -1)]
        + [(i, 0) for i in range(rows - 2, 0, -1)]
    )
    for k in range(len(edge)):
        (i0, j0), (i1, j1) = edge[k], edge[(k + 1) % len(edge)]
        faces.append((i0 * cols + j0, i1 * cols + j1, half + i1 * cols + j1, half + i0 * cols + j0))
    emit(kind, points, faces, slot)


def chamfer_ring(f, r, u, half_w, half_h, cut):
    c = min(cut, half_w * 0.9, half_h * 0.9)
    return [
        V(f, r + x, u + y)
        for x, y in (
            (half_w - c, -half_h),
            (half_w, -half_h + c),
            (half_w, half_h - c),
            (half_w - c, half_h),
            (-half_w + c, half_h),
            (-half_w, half_h - c),
            (-half_w, -half_h + c),
            (-half_w + c, -half_h),
        )
    ]


def hex_ring(f, r, u, half_w, half_h, top_taper=0.72, bot_taper=0.72):
    """Sleek RSI-style 6-point hexagonal aerospace pod section in the R-U plane."""
    return [
        V(f, r - half_w * bot_taper, u - half_h),
        V(f, r + half_w * bot_taper, u - half_h),
        V(f, r + half_w, u),
        V(f, r + half_w * top_taper, u + half_h),
        V(f, r - half_w * top_taper, u + half_h),
        V(f, r - half_w, u),
    ]


def super_ring(f, radius_r, radius_u, power, count=24, r=0.0, u=0.0):
    ring = []
    for i in range(count):
        a = 2.0 * math.pi * (i + 0.5) / count
        c, s = math.cos(a), math.sin(a)
        ring.append(
            V(
                f,
                r + radius_r * sgn(c) * abs(c) ** (2.0 / power),
                u + radius_u * sgn(s) * abs(s) ** (2.0 / power),
            )
        )
    return ring


# ----------------------------------------------------------------------------------------------
# Parametric Loft & Star Citizen Aerospace Surface Detailing (NO blocky armor tiles!)
# ----------------------------------------------------------------------------------------------

class Loft:
    def __init__(self, rings, closed=True, centres=None, flip=False, towards=None):
        self.rings = [[Vector(p) for p in ring] for ring in rings]
        self.closed = closed
        self.stations = len(rings)
        self.count = len(rings[0])
        self.b_max = self.count if closed else self.count - 1
        self.centres = [Vector(c) for c in centres] if centres else [sum(ring, Vector()) / len(ring) for ring in self.rings]
        self.flip = flip
        self.towards = Vector(towards) if towards else None
        self.normals = {}

    def corner(self, i, j):
        return self.rings[i][j % self.count if self.closed else j]

    def point(self, a, b):
        i = min(max(int(math.floor(a)), 0), self.stations - 2)
        j = min(max(int(math.floor(b)), 0), self.b_max - 1)
        s, t = a - i, b - j
        return (
            self.corner(i, j) * (1 - s) * (1 - t)
            + self.corner(i + 1, j) * s * (1 - t)
            + self.corner(i, j + 1) * (1 - s) * t
            + self.corner(i + 1, j + 1) * s * t
        )

    def quad_normal(self, i, j):
        if (i, j) not in self.normals:
            p00, p10, p01, p11 = (
                self.corner(i, j),
                self.corner(i + 1, j),
                self.corner(i, j + 1),
                self.corner(i + 1, j + 1),
            )
            normal = (p11 - p00).cross(p01 - p10)
            if normal.length < 1e-9:
                normal = (p10 - p00).cross(p01 - p00) + (p11 - p10).cross(p11 - p01)
            normal = normal.normalized() if normal.length > 1e-12 else Vector((0.0, 0.0, 1.0))
            outward = self.towards or (p00 + p10 + p01 + p11) / 4 - (self.centres[i] + self.centres[i + 1]) / 2
            if (normal.dot(outward) < 0.0) != self.flip:
                normal = -normal
            self.normals[(i, j)] = normal
        return self.normals[(i, j)]

    def normal(self, a, b, bounds=None):
        a0, a1, b0, b1 = bounds or (0.0, self.stations - 1.0, 0.0, float(self.b_max))
        eps = 1e-4
        total, seen = Vector(), []
        for da in (-eps, eps):
            for db in (-eps, eps):
                aa = min(max(a + da, a0 + eps), a1 - eps)
                bb = min(max(b + db, b0 + eps), b1 - eps)
                i = min(max(int(math.floor(aa)), 0), self.stations - 2)
                j = int(math.floor(bb))
                j = j % self.count if self.closed else min(max(j, 0), self.b_max - 1)
                if (i, j) not in seen:
                    seen.append((i, j))
                    total += self.quad_normal(i, j)
        total /= len(seen)
        return total / max(total.dot(total), 0.45)


def grid_values(lo, hi):
    inner = [float(v) for v in range(int(math.floor(lo)) + 1, int(math.ceil(hi))) if lo + 1e-6 < v < hi - 1e-6]
    return [lo] + inner + [hi]


def step_a(loft, a, b, metres):
    other = a + (1 if metres > 0 else -1)
    return a + metres / max((loft.point(other, b) - loft.point(a, b)).length, 1e-5)


def step_b(loft, a, b, metres):
    other = b + (1 if metres > 0 else -1)
    return b + metres / max((loft.point(a, other) - loft.point(a, b)).length, 1e-5)


def slab_on(loft, grid, slot, top, bottom, kind="plate", seam=False):
    """A continuous aerodynamic fairing or frame band hugging a loft surface."""
    a_all = [a for row in grid for a, _ in row]
    b_all = [b for row in grid for _, b in row]
    bounds = (min(a_all), max(a_all), min(b_all), max(b_all))
    layers = []
    for height in (top, bottom):
        layer = []
        for row in grid:
            line = [loft.point(a, b) + loft.normal(a, b, bounds) * height for a, b in row]
            if seam:
                line[-1] = Vector((line[-1][0], 0.0, line[-1][2]))
                line += [Vector((p[0], -p[1], p[2])) for p in reversed(line[:-1])]
            layer.append(line)
        layers.append(layer)
    grid_solid(layers[0], layers[1], slot, kind)


def flush_livery_band(loft, a_vals, b0, b1, slot, lift=0.0045, sink=0.006, kind="raw"):
    """Ultra-thin flush livery stripe or recessed dark panel-seam strip following hull flowlines.

    Unlike blocky raised tiles, `lift=4.5 mm` reads as crisp painted livery or an aerodynamic
    panel groove without creating bulky stepped blocks!
    """
    b_vals = grid_values(b0, b1)
    grid = [[(a, b) for b in b_vals] for a in a_vals]
    slab_on(loft, grid, slot, top=lift, bottom=-sink, kind=kind)


def recessed_seam_line(loft, a0, a1, b_mid, half_w_b=0.014, slot="armor_dark"):
    """A razor-crisp dark panel seam groove running longitudinally along a loft flowline."""
    a_vals = grid_values(a0, a1)
    flush_livery_band(loft, a_vals, b_mid - half_w_b, b_mid + half_w_b, slot, lift=0.0035, sink=0.006, kind="raw")


def cross_seam_line(loft, a_mid, b0, b1, half_w_a=0.012, slot="armor_dark"):
    """A razor-crisp transverse structural bulkhead seam line wrapping across hull facets."""
    b_vals = grid_values(b0, b1)
    a_vals = [a_mid - half_w_a, a_mid + half_w_a]
    grid = [[(a, b) for b in b_vals] for a in a_vals]
    slab_on(loft, grid, slot, top=0.0035, bottom=-0.006, kind="raw")


def on_surface(loft, a, b, lift=0.0, forward=None):
    p, n = loft.point(a, b), loft.normal(a, b).normalized()
    if forward is not None:
        along = Vector(forward)
    else:
        along = loft.point(min(a + 0.05, loft.stations - 1.0), b) - loft.point(max(a - 0.05, 0.0), b)
    along = along - n * along.dot(n)
    if along.length < 1e-6:
        along = perpendiculars(n)[0]
    return placed(p + n * lift, forward=along, up=n)


def fastener(point, normal, radius=0.011, slot="metal_dark"):
    revolve(point, normal, [(-0.004, radius), (0.005, radius), (0.007, radius * 0.7)], slot, n=6, kind="raw")


def handhold(p0, p1, out, stand=0.06, radius=0.013, slot="metal_bare"):
    p0, p1, out = Vector(p0), Vector(p1), Vector(out).normalized() * stand
    along = (p1 - p0).normalized() * stand * 0.45
    pipe([p0, p0 + out * 0.7, p0 + out + along, p1 + out - along, p1 + out * 0.7, p1], radius, slot, n=8)
    for p in (p0, p1):
        revolve(p, out, [(0.0, radius * 1.9), (0.007, radius * 1.9)], "metal_dark", n=8, kind="raw")


def louver_vent(lo, hi, axis=0, slot="metal_dark", pitch=0.055, back="armor_dark"):
    """A crisp recessed cooling louver vent with angled slats."""
    box(lo, hi, back, kind="raw")
    span = hi[axis] - lo[axis]
    count = max(2, int(abs(span) / pitch))
    thin = min(range(3), key=lambda k: abs(hi[k] - lo[k]) if k != axis else 1e9)
    for i in range(count):
        a = [lo[k] for k in range(3)]
        b = [hi[k] for k in range(3)]
        a[axis] = lo[axis] + span * (i + 0.16) / count
        b[axis] = lo[axis] + span * (i + 0.68) / count
        a2 = [min(a[k], b[k]) - (0.009 if k == thin else 0.0) for k in range(3)]
        b2 = [max(a[k], b[k]) + (0.009 if k == thin else 0.0) for k in range(3)]
        box(a2, b2, slot, kind="fine")


def flush_access_hatch(width, length, slot="hull_secondary", border_slot="armor_dark", latch=True, hinges=True):
    """Low-profile flush aerospace service hatch with hinges, recessed finger-latch & corner bolts.

    Built in local surface frame (F along length, R across width, U out of hull).
    """
    hl, hw = length * 0.5, width * 0.5
    # Dark beveled recess channel
    box((-hl - 0.016, -hw - 0.016, -0.012), (hl + 0.016, hw + 0.016, 0.0028), border_slot, kind="raw")
    # Chamfered hexagonal-corner flush hatch cover plate
    ch = min(hl, hw) * 0.16
    outline = [
        V(-hl + ch, -hw, -0.010), V(hl - ch, -hw, -0.010),
        V(hl, -hw + ch, -0.010), V(hl, hw - ch, -0.010),
        V(hl - ch, hw, -0.010), V(-hl + ch, hw, -0.010),
        V(-hl, hw - ch, -0.010), V(-hl, -hw + ch, -0.010),
    ]
    prism(outline, (0.0, 0.0, 0.018), slot, kind="fine")
    # Countersunk perimeter fasteners
    for fx in (-hl * 0.72, 0.0, hl * 0.72):
        for ry in (-hw * 0.70, hw * 0.70):
            if fx == 0.0 and ry < 0.0 and latch:
                continue
            fastener((fx, ry, 0.0085), (0, 0, 1), radius=0.0065, slot="metal_bare")
    # Twin machined hinge knuckles along +R edge
    if hinges:
        for fx in (-hl * 0.48, hl * 0.48):
            cyl((fx - 0.026, hw - 0.004, 0.010), (fx + 0.026, hw - 0.004, 0.010), 0.0085, "metal_bare", n=8, kind="raw")
            box((fx - 0.032, hw - 0.016, 0.004), (fx + 0.032, hw + 0.010, 0.012), "metal_dark", kind="raw")
    # Recessed finger-latch pocket & titanium pull bar along -R edge
    if latch:
        box((-0.055, -hw * 0.80, 0.005), (0.055, -hw * 0.44, 0.0095), "armor_dark", kind="raw")
        box((-0.042, -hw * 0.72, 0.009), (0.042, -hw * 0.56, 0.0135), "metal_bare", kind="fine")


def trim_plate(length, height, u0, u1, band="aerospace_stencils", lift=0.0038, v_along_r=-1.0, keep_readable=True):
    """Emits an ultra-thin flush UV-mapped decal/stencil/chevron plate mapped to `ship_hull_trim`.

    Local frame: +F along length (text U direction), v_along_r * R along height (text V up), +U outward.
    When placed via `on_surface()` on the starboard flank, local -R points upward, so `v_along_r=-1.0`
    renders text upright and forward-reading on BOTH port and starboard sides!
    """
    v0, v1 = TRIM_BANDS_V[band]
    hl, hh = length * 0.5, height * 0.5
    o_w = world((0.0, 0.0, lift))
    u_w = (world((1.0, 0.0, lift)) - o_w).normalized()
    v_w = (world((0.0, v_along_r, lift)) - o_w).normalized()
    TRIM_SPECS.append(
        {
            "mode": "planar",
            "origin": o_w,
            "u_axis": u_w,
            "v_axis": v_w,
            "half_u": hl * (world((1.0, 0.0, 0.0)) - world((0.0, 0.0, 0.0))).length,
            "half_v": hh * (world((0.0, 1.0, 0.0)) - world((0.0, 0.0, 0.0))).length,
            "u0": u0,
            "u1": u1,
            "v0": v0,
            "v1": v1,
            "mirrored": Context.mirror,
            "keep_readable": keep_readable,
        }
    )
    prev = Context.trim_id
    Context.trim_id = len(TRIM_SPECS)
    try:
        box((-hl, -hh, lift - 0.0030), (hl, hh, lift), "hull_trim_sheet", kind="raw")
    finally:
        Context.trim_id = prev


def trim_collar_revolve(origin, axis, profile, band="titanium_thruster_ring", n=24, loop=True, u_repeat=1.0):
    """Revolved collar mapped cleanly onto a horizontal band of `ship_hull_trim` (e.g. heat-blued nozzle ring)."""
    v0, v1 = TRIM_BANDS_V[band]
    o_w = world(origin)
    a_w = (world(Vector(origin) + Vector(axis)) - o_w).normalized()
    e1, e2 = perpendiculars(a_w)
    alongs = [p[0] for p in profile]
    scale = (world(Vector(origin) + Vector(axis).normalized()) - o_w).length
    TRIM_SPECS.append(
        {
            "mode": "cyl",
            "origin": o_w,
            "axis": a_w,
            "e1": e1,
            "e2": e2,
            "t0": min(alongs) * scale,
            "t1": max(alongs) * scale,
            "v0": v0,
            "v1": v1,
            "u_repeat": u_repeat,
            "mirrored": Context.mirror,
        }
    )
    prev = Context.trim_id
    Context.trim_id = len(TRIM_SPECS)
    try:
        revolve(origin, axis, profile, "hull_trim_sheet", n=n, kind="round", loop=loop)
    finally:
        Context.trim_id = prev


# ----------------------------------------------------------------------------------------------
# Finishing pipeline: buckets -> mesh -> UVs -> Wear bake -> split moving parts -> GLB export
# ----------------------------------------------------------------------------------------------

def _material(name):
    found = bpy.data.materials.get(name)
    if not found:
        found = bpy.data.materials.new(name)
        colour = SLOT_COLOURS[name]
        found.diffuse_color = (*colour, 0.26 if name == "glass" else 1.0)
        found.metallic = 0.9 if name.startswith("metal") else 0.25 if name.startswith("hull") else 0.0
        found.roughness = 0.28 if name.startswith("metal") or name == "glass" else 0.46
    return found


def _apply_modifier(obj, kind, **settings):
    mod = obj.modifiers.new(kind, kind)
    for key, value in settings.items():
        setattr(mod, key, value)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def _add_wear_loops(mesh, width=0.028):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    big = []
    for face in bm.faces:
        area = face.calc_area()
        if area > 0.04 and area / max(face.calc_perimeter(), 1e-6) > 0.06:
            big.append(face)
    if big:
        bmesh.ops.inset_individual(bm, faces=big, thickness=width, depth=0.0, use_even_offset=True)
    bm.to_mesh(mesh)
    bm.free()


def finish_buckets(ship_name="ship_wyvern"):
    """Converts every bucket into a beveled, weighted-normal mesh and joins into one ship object."""
    objects = []
    for (kind, mirror, group, part), bm in sorted(BUCKETS.items()):
        if len(bm.faces) == 0:
            bm.free()
            continue
        width, segments, angle = KINDS[kind]
        if kind == "shell":
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        else:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(
            f"{kind}_{'pair' if mirror else 'single'}{'_' + group if group else ''}{'_' + part if part else ''}"
        )
        bm.to_mesh(mesh)
        bm.free()
        for name in SLOTS:
            mesh.materials.append(_material(name))
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        if mirror:
            _apply_modifier(obj, "MIRROR", use_axis=(True, False, False), use_mirror_merge=(kind == "shell"), merge_threshold=1e-4)
        if width > 0.0:
            _apply_modifier(
                obj,
                "BEVEL",
                width=width,
                segments=segments,
                limit_method="ANGLE",
                angle_limit=math.radians(angle),
                use_clamp_overlap=True,
                harden_normals=False,
            )
        if kind in ("shell", "plate", "hard"):
            _add_wear_loops(obj.data)
        obj.data.shade_smooth()
        obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 38.0)))
        _apply_modifier(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=60, mode="FACE_AREA")
        tag = obj.data.attributes.new("dash", "INT", "FACE")
        tag.data.foreach_set("value", [1 if group == "dash" else 0] * len(obj.data.polygons))
        numbers = [0] * len(obj.data.polygons)
        if part:
            for face in obj.data.polygons:
                pname = part.replace("{side}", "r" if face.center.x < 0.0 else "l")
                numbers[face.index] = PART_NAMES.setdefault(pname, len(PART_NAMES) + 1)
        moved = obj.data.attributes.new("part", "INT", "FACE")
        moved.data.foreach_set("value", numbers)
        objects.append(obj)
    BUCKETS.clear()

    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    ship = bpy.context.view_layer.objects.active
    ship.name = ship_name
    ship.data.name = ship_name
    bpy.ops.object.material_slot_remove_unused()
    return ship


def box_project_uvs(mesh):
    """Box-projected UV map at 1 UV unit = 1 metre."""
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


def display_uvs(ship):
    """Maps live flight display quads 0..1 upright facing the pilot."""
    mesh = ship.data
    layer = mesh.uv_layers[0]
    by_slot = {
        index: next(d for d in DISPLAYS if d["slot"] == slot.name)
        for index, slot in enumerate(ship.material_slots)
        if slot.name.startswith("display_")
    }
    for polygon in mesh.polygons:
        display = by_slot.get(polygon.material_index)
        if display is None:
            continue
        for corner in polygon.loop_indices:
            co = mesh.vertices[mesh.loops[corner].vertex_index].co
            d = Vector((-co[1], -co[0], co[2])) - display["centre"]
            layer.data[corner].uv = (
                round(d.dot(display["right"]) / display["width"] + 0.5, 5),
                round(d.dot(display["up"]) / display["height"] + 0.5, 5),
            )


def trim_uvs(ship):
    """Applies exact UV coordinates to all `trim_plate` and `trim_collar_revolve` faces."""
    mesh = ship.data
    attr = mesh.attributes.get("trim_id")
    if attr is None or not TRIM_SPECS:
        return
    layer = mesh.uv_layers[0]
    tids = np.empty(len(mesh.polygons), dtype=np.int32)
    attr.data.foreach_get("value", tids)

    def flip_r(v):
        return Vector((v.x, -v.y, v.z))

    for poly in mesh.polygons:
        tid = int(tids[poly.index])
        if tid <= 0 or tid > len(TRIM_SPECS):
            continue
        spec = TRIM_SPECS[tid - 1]
        pc = from_blender(poly.center)
        is_mirror = bool(spec["mirrored"] and abs(spec["origin"].y) > 1e-4 and (pc.y * spec["origin"].y < 0.0))

        if spec["mode"] == "planar":
            o = flip_r(spec["origin"]) if is_mirror else spec["origin"]
            u_ax = (-flip_r(spec["u_axis"]) if spec["keep_readable"] else flip_r(spec["u_axis"])) if is_mirror else spec["u_axis"]
            v_ax = flip_r(spec["v_axis"]) if is_mirror else spec["v_axis"]
            inv_u = 1.0 / max(2.0 * spec["half_u"], 1e-5)
            inv_v = 1.0 / max(2.0 * spec["half_v"], 1e-5)
            u0, u1, v0, v1 = spec["u0"], spec["u1"], spec["v0"], spec["v1"]
            for corner in poly.loop_indices:
                p = from_blender(mesh.vertices[mesh.loops[corner].vertex_index].co)
                d = p - o
                tu = min(max(d.dot(u_ax) * inv_u + 0.5, 0.0), 1.0)
                tv = min(max(d.dot(v_ax) * inv_v + 0.5, 0.0), 1.0)
                layer.data[corner].uv = (lerp(u0, u1, tu), lerp(v0, v1, tv))
        else:
            o = flip_r(spec["origin"]) if is_mirror else spec["origin"]
            ax = flip_r(spec["axis"]) if is_mirror else spec["axis"]
            e1 = flip_r(spec["e1"]) if is_mirror else spec["e1"]
            e2 = flip_r(spec["e2"]) if is_mirror else spec["e2"]
            t0, t1 = spec["t0"], spec["t1"]
            inv_t = 1.0 / max(t1 - t0, 1e-5)
            v0, v1, u_rep = spec["v0"], spec["v1"], spec["u_repeat"]
            for corner in poly.loop_indices:
                p = from_blender(mesh.vertices[mesh.loops[corner].vertex_index].co)
                d = p - o
                along = d.dot(ax)
                tv = min(max((along - t0) * inv_t, 0.0), 1.0)
                ang = abs(math.atan2(d.dot(e2), d.dot(e1))) / math.pi
                layer.data[corner].uv = (ang * u_rep, lerp(v0, v1, tv))
    mesh.attributes.remove(attr)


def bake_wear(ship, rays=True):
    """Bakes vertex color layer 'Wear' (R = exposed edge paint wear, G = crevice/underside grime)."""
    mesh = ship.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    count = len(bm.verts)
    convex = np.zeros(count)
    concave = np.zeros(count)
    for edge in bm.edges:
        if len(edge.link_faces) != 2:
            continue
        angle = edge.calc_face_angle_signed(0.0)
        for vert in edge.verts:
            if angle > convex[vert.index]:
                convex[vert.index] = angle
            elif -angle > concave[vert.index]:
                concave[vert.index] = -angle
    near_convex = np.zeros(count)
    near_concave = np.zeros(count)
    for edge in bm.edges:
        if edge.calc_length() < 0.016:
            a, b = edge.verts[0].index, edge.verts[1].index
            near_convex[a] = max(near_convex[a], convex[b])
            near_convex[b] = max(near_convex[b], convex[a])
            near_concave[a] = max(near_concave[a], concave[b])
            near_concave[b] = max(near_concave[b], concave[a])
    low, span = math.radians(18.0), math.radians(42.0)
    red = np.clip((convex + 0.5 * near_convex - low) / span, 0.0, 1.0)
    green = np.clip((concave + 0.5 * near_concave - low) / span, 0.0, 1.0)

    normal = np.array([v.normal[:] for v in bm.verts])
    co = np.array([v.co[:] for v in bm.verts])
    glass = [i for i, slot in enumerate(ship.material_slots) if slot.name == "glass"]
    clean = glass + [i for i, slot in enumerate(ship.material_slots) if slot.name.startswith("display_")]
    on_glass = np.zeros(count, dtype=bool)
    for face in bm.faces:
        if face.material_index in clean:
            for vert in face.verts:
                on_glass[vert.index] = True

    if rays:
        solid = bm.copy()
        bmesh.ops.delete(solid, geom=[f for f in solid.faces if f.material_index in glass], context="FACES")
        tree = BVHTree.FromBMesh(solid)
        solid.free()
        hemisphere = [
            Vector(d).normalized()
            for d in ((0, 0, 1), (0.8, 0, 0.6), (-0.8, 0, 0.6), (0, 0.8, 0.6), (0, -0.8, 0.6))
        ]
        reach = 0.12
        hemmed = np.zeros(count)
        for vert in bm.verts:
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

    lowness = np.clip((0.9 - co[:, 2]) / 2.2, 0.0, 1.0)
    green = np.clip(green + np.clip(-normal[:, 2], 0.0, 1.0) * (0.2 + 0.3 * lowness), 0.0, 1.0)
    red[on_glass], green[on_glass] = 0.0, 0.0

    colours = np.zeros((count, 4), dtype=np.float32)
    colours[:, 0], colours[:, 1], colours[:, 3] = red, green, 1.0
    layer = mesh.color_attributes.new("Wear", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", colours.reshape(-1))
    mesh.color_attributes.active_color = layer
    mesh.color_attributes.render_color_index = mesh.color_attributes.find("Wear")

    corner_vert = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corner_vert)
    return {
        "red_mean": round(float(red[corner_vert].mean()), 3),
        "green_mean": round(float(green[corner_vert].mean()), 3),
        "red_over_half": round(float((red[corner_vert] > 0.5).mean()), 3),
        "green_over_half": round(float((green[corner_vert] > 0.5).mean()), 3),
    }


def split_parts(ship):
    """Cuts moving parts out of the joined ship mesh into separate objects."""
    parts = {}
    for name, number in sorted(PART_NAMES.items(), key=lambda item: item[1]):
        obj = ship.copy()
        obj.data = ship.data.copy()
        obj.name = obj.data.name = f"part_{name}"
        bpy.context.scene.collection.objects.link(obj)
        parts[name] = obj
    for obj, keep in [(ship, 0)] + [(parts[name], PART_NAMES[name]) for name in parts]:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        layer = bm.faces.layers.int["part"]
        bmesh.ops.delete(bm, geom=[face for face in bm.faces if face[layer] != keep], context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.attributes.remove(obj.data.attributes["part"])
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.material_slot_remove_unused()
    return parts


def part_matrices(motions, drives):
    done = {}

    def about(pivot, axis, deg):
        pivot = Vector(pivot)
        return Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-pivot)

    def place(name):
        if name in done:
            return done[name]
        motion = motions[name]
        lo, hi = motion["window"]
        amount = 1.0 - smoothstep((drives.get(motion["drive"], 1.0) - lo) / max(hi - lo, 1e-6))
        parent = place(motion["parent"]) if motion.get("parent") else Matrix.Identity(4)
        if "aim" in motion:
            start, end = Vector(motion["aim"]["from"]), Vector(motion["aim"]["to"])
            moved = parent @ end
            before, after = end - start, moved - start
            turn = before.normalized().rotation_difference(after.normalized()).to_matrix().to_4x4()
            stretch = Matrix.Identity(4)
            way = before.normalized()
            for i in range(3):
                for j in range(3):
                    stretch[i][j] += (after.length / max(before.length, 1e-5) - 1.0) * way[i] * way[j]
            matrix = Matrix.Translation(start) @ turn @ stretch @ Matrix.Translation(-start)
        elif motion.get("level"):
            pivot = Vector(motion["pivot"])
            matrix = Matrix.Translation(parent @ pivot - pivot)
        else:
            matrix = Matrix.Identity(4)
            for turn in motion.get("turns", []):
                matrix = about(turn["pivot"], turn["axis"], turn["deg"] * amount) @ matrix
            matrix = Matrix.Translation(Vector(motion.get("slide", (0.0, 0.0, 0.0))) * amount) @ matrix
            matrix = parent @ matrix
        done[name] = matrix
        return matrix

    return {name: place(name) for name in motions}


def export_glb(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_image_format="NONE",
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
        export_active_vertex_color_when_no_material=True,
    )
