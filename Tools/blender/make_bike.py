"""Builds the hover bike that rides in the dropship's cabin, from code with headless Blender.
Nothing is hand-modelled. It is put together the same way as the ship (make_ship_v3.py) and
uses the ship's material slots, so the game can give it the ship's materials unchanged.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_bike.py -- out_dir [options]

    options:  --views front,rear      render only these previews (default: all of them; "none" for none)
              --no-export             skip bike.glb and report.json (quick look while iterating)
              --no-wear               skip the slow part of the Wear colour bake (quick look while iterating)

Writes bike.glb, report.json and preview_*.png into out_dir.

How the bike is put together
----------------------------
* Bike space, in metres: F forward (toward the prow), R right, U up. The origin is on the ground
  under the middle of the saddle: parked on its skids, the lowest point of the bike is U = 0.
  In Blender the prow points along -Y and up is +Z: bike (f, r, u) is Blender (-r, -f, u), the
  same mapping and the same glb export as the ship.
* The design: a short, full prow that ends in a blunt sensor cap (no point, no probe) ahead of
  a headlight "face", flanked low down by two forward-swept outrigger blades with steering vanes
  at their tips (a trident seen from above);
  a cowl with cheek intakes that shield the rider's legs; a wasp waist where the rider sits; and
  twin finned engines under the seat that run back into two plated thruster pods either side of
  an arched tail spine with a cargo rack.
* A dark core (the spine) carries armour plates that stand proud of it with dark gaps between,
  as on the ship. Everything else is closed solids laid on or into it.
* Almost everything is built for the right-hand side only and mirrored across R = 0.
* Parts are collected in "buckets" by how their edges should be finished (bevel width, how sharp
  an edge must be before it is bevelled). Each bucket is bevelled and given weighted normals in
  one go, then all buckets are joined into the one mesh that is exported.
* The mesh carries a box-projected UV map (1 UV unit = 1 metre) and a vertex colour layer "Wear"
  (red = exposed edges where paint chips, green = crevices and underside grime), as the ship does.
* The rider (a 1.84 m armoured figure) is posed from a handful of numbers below: where the hips,
  hands and feet go. A stand-in built from those numbers appears in the "rider" previews and is
  used to check that no part of the bike passes through the rider.
"""

import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"))
import strip_block_letters                                      # noqa: E402

NAME = "bike_kite"

# Where the rider goes. Everything else about the pose follows from these.
SEAT_U = 0.82                         # top of the saddle under the rider's pelvis
HIP = Vector((0.0, 0.10, SEAT_U + 0.10))   # right hip joint
LEAN = 20.0                           # the torso leans forward this many degrees
GRIP = Vector((0.62, 0.29, 1.03))     # centre of the right handlebar grip
PEG = Vector((0.38, 0.27, 0.268))     # where the right sole rests (top of the footboard)
TORSO, UPPER_ARM, FOREARM, THIGH, CALF, ANKLE = 0.53, 0.29, 0.27, 0.44, 0.44, 0.11
ENGINE_R, ENGINE_U = 0.20, 0.50       # the axis each engine and its thruster pod lie along
NOZZLE_F, NOZZLE_RADIUS = -1.14, 0.092
HOVER = 0.60                          # suggested height of the origin above the ground when flying

# Material slots (the ship's names), with the colour used in the previews.
SLOT_COLOURS = {
    "hull_primary": (0.60, 0.62, 0.62), "hull_secondary": (0.19, 0.23, 0.27), "hull_accent": (0.85, 0.30, 0.04),
    "armor_dark": (0.055, 0.06, 0.065), "metal_bare": (0.48, 0.48, 0.50), "metal_dark": (0.12, 0.12, 0.13),
    "glass": (0.10, 0.22, 0.26), "seat_fabric": (0.09, 0.10, 0.13), "screen": (0.05, 0.75, 0.85),
    "light_white": (1.0, 0.96, 0.86), "light_red": (1.0, 0.08, 0.05),
    "engine_glow": (0.35, 0.75, 1.0), "hazard": (0.92, 0.72, 0.05), "decal_dark": (0.03, 0.03, 0.035),
    "rubber": (0.025, 0.025, 0.028),
    "rider_standin": (0.42, 0.50, 0.62),      # previews only; never on the bike
}
SLOTS = list(SLOT_COLOURS)

# How each bucket's edges are finished: bevel width in metres, bevel segments, and the angle (in
# degrees) an edge must turn through before it is bevelled and shaded as a hard edge.
KINDS = {
    "plate": (0.0035, 1, 14.0),  # faceted armour plates
    "curve": (0.003, 1, 32.0),   # plates and bodies that wrap round curved forms
    "hard": (0.0035, 1, 24.0),   # boxes, brackets, frames
    "round": (0.002, 1, 32.0),   # turned parts: struts, nozzles, pipes
    "fine": (0.0012, 1, 30.0),   # small fittings
    "soft": (0.012, 2, 24.0),    # cushions
    "raw": (0.0, 0, 30.0),       # no bevel: glass, screens, decals, tiny fasteners, hidden cores
}


# ----------------------------------------------------------------------------------------------
# Small maths helpers. All points are in bike space (f, r, u) until the moment they become vertices.
# ----------------------------------------------------------------------------------------------

def V(f, r, u):
    return Vector((f, r, u))


def to_blender(p):
    return Vector((-p[1], -p[0], p[2]))


def lerp(a, b, t):
    return a + (b - a) * t


def mix(a, b, t):
    return Vector(a) * (1.0 - t) + Vector(b) * t


def sgn(x):
    return -1.0 if x < 0.0 else 1.0


def perpendiculars(axis):
    """Two unit vectors at right angles to the axis and to each other."""
    axis = Vector(axis).normalized()
    helper = Vector((0.0, 0.0, 1.0)) if abs(axis.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    e1 = axis.cross(helper).normalized()
    e2 = axis.cross(e1).normalized()
    return e1, e2


class Context:
    matrix = Matrix.Identity(4)   # where the part being built sits in the bike
    mirror = True                 # whether the part is copied to the left-hand side


class placed:
    """`with placed(origin, forward, up):` builds parts in a local frame: local F runs along
    `forward`, local U along `up`."""

    def __init__(self, origin=(0.0, 0.0, 0.0), forward=(1.0, 0.0, 0.0), up=(0.0, 0.0, 1.0), scale=1.0):
        f = Vector(forward).normalized()
        u = Vector(up)
        u = (u - f * u.dot(f)).normalized()
        r = u.cross(f)
        m = Matrix.Identity(4)
        for row in range(3):
            m[row][0], m[row][1], m[row][2], m[row][3] = f[row] * scale, r[row] * scale, u[row] * scale, origin[row]
        self.local = m

    def __enter__(self):
        self.saved = Context.matrix
        Context.matrix = self.saved @ self.local
        return self

    def __exit__(self, *exc):
        Context.matrix = self.saved


class mirrored:
    """`with mirrored(False):` builds parts once only (things on the centreline, one-off details)."""

    def __init__(self, on):
        self.on = on

    def __enter__(self):
        self.saved = Context.mirror
        Context.mirror = self.on

    def __exit__(self, *exc):
        Context.mirror = self.saved


def world(p):
    """A local point as a bike-space point."""
    return Context.matrix @ Vector(p)


# ----------------------------------------------------------------------------------------------
# Buckets and the basic solids.
# ----------------------------------------------------------------------------------------------

BUCKETS = {}


def bucket(kind):
    key = (kind, Context.mirror)
    if key not in BUCKETS:
        BUCKETS[key] = bmesh.new()
    return BUCKETS[key]


def emit(kind, points, faces, slot):
    """Adds one closed solid: points (local bike space) and faces as lists of point numbers.
    `slot` is one material name or one name per face. Which way the faces wind does not matter;
    every bucket of closed solids has its normals put right at the end."""
    bm = bucket(kind)
    matrix = Context.matrix
    verts = [bm.verts.new(to_blender(matrix @ Vector(p))) for p in points]
    single = SLOTS.index(slot) if isinstance(slot, str) else None
    for number, face in enumerate(faces):
        if len(set(face)) < 3:
            continue
        try:
            made = bm.faces.new([verts[i] for i in face])
        except ValueError:
            continue
        made.material_index = single if single is not None else SLOTS.index(slot[number])


BOX_FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box(lo, hi, slot, kind="hard"):
    """A block between two opposite corners."""
    lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
    points = [(f, r, u) for f in (lo[0], hi[0]) for r in (lo[1], hi[1]) for u in (lo[2], hi[2])]
    emit(kind, points, BOX_FACES, slot)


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
    along an offset vector."""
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
    a radius of 0 closes the end to a point. With loop=True the profile is a closed outline (a
    ring-shaped solid such as a nozzle shroud). `slot` may be one name per profile segment."""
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
    """A cylinder (or cone, with radius1) between two points."""
    p0, p1 = Vector(p0), Vector(p1)
    length = (p1 - p0).length
    revolve(p0, p1 - p0, [(0.0, radius), (length, radius if radius1 is None else radius1)], slot, n=n, kind=kind)


def ball(centre, radius, slot, n=12, kind="round", squash=1.0, axis=(0.0, 0.0, 1.0)):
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


def smooth_path(points, steps=4):
    """A run of points with its corners rounded off (Catmull-Rom through the points)."""
    pts = [Vector(p) for p in points]
    padded = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        for s in range(steps):
            t = s / steps
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


def hose(points, radius, slot="rubber", n=6, steps=4):
    """A cable or hose through the given points, bends rounded."""
    pipe(smooth_path(points, steps), radius, slot, n=n, kind="raw")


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


# ----------------------------------------------------------------------------------------------
# Lofted surfaces and the armour plates laid on them (the ship's plating, at bike scale).
# ----------------------------------------------------------------------------------------------

class Loft:
    """A surface through a run of rings. A place on it is (a, b): a counts stations, b counts ring
    points; whole numbers are the creases between facets."""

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
        return (self.corner(i, j) * (1 - s) * (1 - t) + self.corner(i + 1, j) * s * (1 - t) +
                self.corner(i, j + 1) * (1 - s) * t + self.corner(i + 1, j + 1) * s * t)

    def quad_normal(self, i, j):
        """The outward normal of the facet between stations i, i+1 and ring points j, j+1."""
        if (i, j) not in self.normals:
            p00, p10, p01, p11 = self.corner(i, j), self.corner(i + 1, j), self.corner(i, j + 1), self.corner(i + 1, j + 1)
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
        """The outward direction at (a, b): on a crease, the mean of the facets that meet there
        (only those inside `bounds`), scaled so a plate keeps its thickness round the crease."""
        a0, a1, b0, b1 = bounds or (0.0, self.stations - 1.0, 0.0, float(self.b_max))
        eps = 1e-4
        total, seen = Vector(), []
        for da in (-eps, eps):
            for db in (-eps, eps):
                aa, bb = min(max(a + da, a0 + eps), a1 - eps), min(max(b + db, b0 + eps), b1 - eps)
                i = min(max(int(math.floor(aa)), 0), self.stations - 2)
                j = int(math.floor(bb))
                j = j % self.count if self.closed else min(max(j, 0), self.b_max - 1)
                if (i, j) not in seen:
                    seen.append((i, j))
                    total += self.quad_normal(i, j)
        total /= len(seen)
        return total / max(total.dot(total), 0.45)

    def size(self, rect):
        """Roughly how long a patch is along a and along b, in metres."""
        a0, a1, b0, b1 = rect
        along = [sum((self.point(x1, b) - self.point(x0, b)).length for x0, x1 in zip(grid_values(a0, a1), grid_values(a0, a1)[1:]))
                 for b in (b0, (b0 + b1) / 2, b1)]
        across = [sum((self.point(a, x1) - self.point(a, x0)).length for x0, x1 in zip(grid_values(b0, b1), grid_values(b0, b1)[1:]))
                  for a in (a0, (a0 + a1) / 2, a1)]
        return sum(along) / 3, sum(across) / 3


def grid_values(lo, hi):
    """lo, every whole number strictly between, then hi."""
    inner = [float(v) for v in range(int(math.floor(lo)) + 1, int(math.ceil(hi))) if lo + 1e-6 < v < hi - 1e-6]
    return [lo] + inner + [hi]


def plate(loft, rect, slot, height=0.010, gap=0.004, sink=0.008, kind="plate", chamfer=None, lift=0.0):
    """One armour plate on a loft: the patch `rect` = (a0, a1, b0, b1), pulled in by `gap` on every
    side, standing `height` proud of the surface and sunk a little into it so nothing shows
    beneath. `chamfer` cuts corners off a single-facet plate: {corner number: metres}."""
    a0, a1, b0, b1 = rect
    a_values, b_values = grid_values(a0, a1), grid_values(b0, b1)
    if kind == "curve":
        # Plates on curved forms get an extra row of vertices in from each edge, so the Wear
        # colours can tell the rim of the plate from its middle.
        size_a, size_b = loft.size(rect)
        if size_a > 0.10:
            da = 0.018 / size_a * (a1 - a0)
            a_values = sorted(set(a_values + [a0 + da, a1 - da]))
        if size_b > 0.10:
            db = 0.018 / size_b * (b1 - b0)
            b_values = sorted(set(b_values + [b0 + db, b1 - db]))
    rows, cols = len(a_values), len(b_values)
    base = [[loft.point(a, b) for b in b_values] for a in a_values]
    normal = [[loft.normal(a, b, rect) for b in b_values] for a in a_values]
    moved = [[Vector(p) for p in row] for row in base]
    for i in range(rows):
        for j in range(cols):
            if i == 0:
                moved[i][j] += (base[1][j] - base[0][j]).normalized() * gap
            if i == rows - 1:
                moved[i][j] += (base[-2][j] - base[-1][j]).normalized() * gap
            if j == 0:
                moved[i][j] += (base[i][1] - base[i][0]).normalized() * gap
            if j == cols - 1:
                moved[i][j] += (base[i][-2] - base[i][-1]).normalized() * gap
    if chamfer and rows == 2 and cols == 2:
        corners = [(moved[0][0], normal[0][0]), (moved[1][0], normal[1][0]), (moved[1][1], normal[1][1]), (moved[0][1], normal[0][1])]
        outline = []
        for index, (p, n) in enumerate(corners):
            cut = chamfer.get(index, 0.0)
            before, after = corners[index - 1][0], corners[(index + 1) % 4][0]
            if cut > 0.0 and (before - p).length > 2.2 * cut and (after - p).length > 2.2 * cut:
                outline.append((p + (before - p).normalized() * cut, n))
                outline.append((p + (after - p).normalized() * cut, n))
            else:
                outline.append((p, n))
        count = len(outline)
        points = [p + n * (height + lift) for p, n in outline] + [p - n * (sink - lift) for p, n in outline]
        faces = [list(range(count)), list(range(2 * count - 1, count - 1, -1))]
        faces += [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
        emit(kind, points, faces, slot)
        return
    points = [moved[i][j] + normal[i][j] * (height + lift) for i in range(rows) for j in range(cols)]
    points += [moved[i][j] - normal[i][j] * (sink - lift) for i in range(rows) for j in range(cols)]
    half = rows * cols
    faces = []
    for i in range(rows - 1):
        for j in range(cols - 1):
            quad = (i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j)
            faces.append(quad)
            faces.append(tuple(half + q for q in reversed(quad)))
    edge = ([(0, j) for j in range(cols)] + [(i, cols - 1) for i in range(1, rows)] +
            [(rows - 1, j) for j in range(cols - 2, -1, -1)] + [(i, 0) for i in range(rows - 2, 0, -1)])
    for k in range(len(edge)):
        (i0, j0), (i1, j1) = edge[k], edge[(k + 1) % len(edge)]
        faces.append((i0 * cols + j0, i1 * cols + j1, half + i1 * cols + j1, half + i0 * cols + j0))
    emit(kind, points, faces, slot)


def panelize(loft, rect, rng, max_size, min_size, out):
    """Cuts a patch into panels no bigger than max_size and no smaller than min_size (metres),
    preferring to cut along the loft's creases and otherwise at thirds and halves."""
    a0, a1, b0, b1 = rect
    size_a, size_b = loft.size(rect)
    can_a, can_b = size_a >= 2 * min_size, size_b >= 2 * min_size
    if not (can_a or can_b) or (max(size_a, size_b) <= max_size and rng.random() < 0.6):
        out.append(rect)
        return
    along_a = can_a and (not can_b or size_a > size_b * rng.uniform(0.75, 1.3))
    lo, hi, size = (a0, a1, size_a) if along_a else (b0, b1, size_b)
    creases = [float(v) for v in range(int(math.ceil(lo + 1e-6)), int(math.floor(hi - 1e-6)) + 1)
               if (v - lo) / (hi - lo) * size >= min_size and (hi - v) / (hi - lo) * size >= min_size]
    if creases and rng.random() < 0.85:
        cut = min(creases, key=lambda v: abs(v - (lo + hi) / 2) + rng.random() * 0.3)
    else:
        fractions = [t for t in (1 / 3, 0.5, 0.5, 2 / 3) if t * size >= min_size and (1 - t) * size >= min_size] or [0.5]
        cut = lerp(lo, hi, rng.choice(fractions))
    first, second = ((a0, cut, b0, b1), (cut, a1, b0, b1)) if along_a else ((a0, a1, b0, cut), (a0, a1, cut, b1))
    panelize(loft, first, rng, max_size, min_size, out)
    panelize(loft, second, rng, max_size, min_size, out)


def fastener(point, normal, radius=0.005, slot="metal_dark"):
    """A bolt head: a tiny six-sided stud."""
    revolve(point, normal, [(-0.002, radius), (0.0028, radius), (0.0036, radius * 0.7)], slot, n=6, kind="raw")


def slats(loft, rect, slot="metal_dark", count=6, height=0.012, along_a=True, back="armor_dark"):
    """A grille: a sunk back plate with raised slats across it."""
    a0, a1, b0, b1 = rect
    plate(loft, rect, back, height=0.005, gap=0.003)
    for i in range(count):
        t0, t1 = (i + 0.2) / count, (i + 0.75) / count
        if along_a:
            plate(loft, (a0, a1, lerp(b0, b1, t0), lerp(b0, b1, t1)), slot, height=height, gap=0.008, sink=0.0, kind="hard")
        else:
            plate(loft, (lerp(a0, a1, t0), lerp(a0, a1, t1), b0, b1), slot, height=height, gap=0.008, sink=0.0, kind="hard")


def surface_detail(rng, slot, size):
    """A small fitting on an armour plate, built in a local frame whose U points out of the plate:
    an access hatch, a row of vent slots, a recessed pull handle or a stencilled label."""
    choice = rng.random()
    if choice < 0.30 and size > 0.10:
        w, h = rng.choice(((0.075, 0.05), (0.06, 0.06), (0.09, 0.04)))
        box((-w / 2, -h / 2, -0.004), (w / 2, h / 2, 0.004), slot, kind="fine")
        for f in (-w / 2 + 0.008, w / 2 - 0.008):
            for r in (-h / 2 + 0.008, h / 2 - 0.008):
                fastener((f, r, 0.004), (0, 0, 1), radius=0.003)
        box((-w / 2 + 0.018, -0.004, 0.004), (w / 2 - 0.026, 0.004, 0.0052), "decal_dark", kind="raw")
    elif choice < 0.55:
        count = rng.choice((3, 4, 5))
        for i in range(count):
            f = (i - (count - 1) / 2) * 0.014
            box((f - 0.004, -0.028, -0.004), (f + 0.004, 0.028, 0.0012), "armor_dark", kind="raw")
    elif choice < 0.72:
        box((-0.035, -0.014, -0.004), (0.035, 0.014, 0.0012), "armor_dark", kind="raw")
        pipe([V(-0.026, 0, 0.0), V(-0.022, 0, 0.008), V(0.022, 0, 0.008), V(0.026, 0, 0.0)], 0.003, "metal_bare", n=6, kind="raw")
    else:
        for i, length in enumerate((0.05, 0.03, 0.04)[:rng.choice((2, 3))]):
            box((-0.025, -0.01 + i * 0.009, -0.004), (-0.025 + length, -0.01 + i * 0.009 + 0.0045, 0.0012), "decal_dark", kind="raw")


def armor(loft, rect, rng, slot, max_size=0.42, min_size=0.10, heights=(0.008, 0.010, 0.010, 0.014), gap=0.004,
          kind="plate", skip=None, vents=0.0, chamfers=0.25, bolts=0.4, vent_slot="metal_dark", details=0.35):
    """Covers a patch of a loft with armour plates of varied size and height. `slot` is a material
    name or a function of (middle point, outward normal, rng). `skip(point)` leaves a plate out
    (where another part covers the body); `vents` is the share of small panels that become grilles."""
    panels = []
    panelize(loft, rect, rng, max_size, min_size, panels)
    for panel in panels:
        a0, a1, b0, b1 = panel
        am, bm_ = (a0 + a1) / 2, (b0 + b1) / 2
        middle, normal = loft.point(am, bm_), loft.normal(am, bm_, panel).normalized()
        roll = [rng.random() for _ in range(9)]   # always drawn, so skipping never shifts the pattern
        if skip and skip(Context.matrix @ middle):
            continue
        size_a, size_b = loft.size(panel)
        if roll[0] < vents and max(size_a, size_b) < max_size * 0.8 and min(size_a, size_b) > 0.06:
            slats(loft, panel, slot=vent_slot, count=max(3, int(min(size_a, size_b) / 0.022)), along_a=size_a >= size_b)
            continue
        name = slot if isinstance(slot, str) else slot(Context.matrix @ middle, normal, rng)
        height = heights[int(roll[1] * len(heights))]
        cut = None
        if roll[2] < chamfers and min(size_a, size_b) > 0.07:
            cut = {int(roll[3] * 4): min(size_a, size_b) * (0.18 + 0.2 * roll[4])}
        plate(loft, panel, name, height=height, gap=gap, kind=kind, chamfer=cut)
        if roll[5] < bolts and min(size_a, size_b) > 0.07:
            inset_a, inset_b = 0.022 / max(size_a, 1e-3) * (a1 - a0), 0.022 / max(size_b, 1e-3) * (b1 - b0)
            for a in (a0 + inset_a, a1 - inset_a):
                for b in (b0 + inset_b, b1 - inset_b):
                    fastener(loft.point(a, b) + loft.normal(a, b, panel) * height, loft.normal(a, b, panel).normalized())
        if roll[6] < details and min(size_a, size_b) > 0.085:
            a, b = lerp(a0, a1, 0.3 + 0.4 * roll[7]), lerp(b0, b1, 0.3 + 0.4 * roll[8])
            if abs(a - round(a)) > 0.045 / max(size_a / (a1 - a0), 1e-3) and abs(b - round(b)) > 0.045 / max(size_b / (b1 - b0), 1e-3):
                along = loft.point(min(a + 0.05, loft.stations - 1.0), b) - loft.point(max(a - 0.05, 0.0), b)
                n = loft.normal(a, b, panel).normalized()
                with placed(loft.point(a, b) + loft.normal(a, b, panel) * height, forward=along - n * along.dot(n), up=n):
                    surface_detail(random.Random(int(roll[7] * 1e6)), name, min(size_a, size_b))


def chamfer_ring(f, r, u, half_w, half_h, cut):
    """A rectangle with its corners cut off, in the R-U plane at station f: 8 points."""
    c = min(cut, half_w * 0.9, half_h * 0.9)
    return [V(f, r + x, u + y) for x, y in ((half_w - c, -half_h), (half_w, -half_h + c), (half_w, half_h - c), (half_w - c, half_h),
                                            (-half_w + c, half_h), (-half_w, half_h - c), (-half_w, -half_h + c), (-half_w + c, -half_h))]


def super_ring(f, radius_r, radius_u, power, count=20, r=0.0, u=0.0):
    """A ring between a circle (power 2) and a rounded square (power 4 and up), in the R-U plane."""
    ring = []
    for i in range(count):
        a = 2.0 * math.pi * (i + 0.5) / count
        c, s = math.cos(a), math.sin(a)
        ring.append(V(f, r + radius_r * sgn(c) * abs(c) ** (2.0 / power), u + radius_u * sgn(s) * abs(s) ** (2.0 / power)))
    return ring


def blade_section(r, le, te, u, thick):
    """An aerofoil-ish section in the F-U plane at span position r: 8 points from the top of the
    leading edge back over the top and forward again underneath."""
    chord = le - te
    edge = thick * 0.16
    return [V(le, r, u + edge), V(le - 0.18 * chord, r, u + thick / 2), V(le - 0.60 * chord, r, u + thick / 2), V(te, r, u + edge * 0.7),
            V(te, r, u - edge * 0.7), V(le - 0.60 * chord, r, u - thick * 0.4), V(le - 0.18 * chord, r, u - thick * 0.4), V(le, r, u - edge)]


def on_surface(loft, a, b, lift=0.0, forward=None):
    """A local frame sitting on a loft at (a, b): local U points straight out of the surface."""
    p, n = loft.point(a, b), loft.normal(a, b).normalized()
    along = Vector(forward) if forward else loft.point(min(a + 0.05, loft.stations - 1.0), b) - loft.point(max(a - 0.05, 0.0), b)
    along = along - n * along.dot(n)
    return placed(p + n * lift, forward=along, up=n)


def strut(p0, p1, radius=0.014, split=0.55, n=12):
    """A hydraulic strut: a dark sleeve, a bright rod sliding out of it, and an eye at each end."""
    p0, p1 = Vector(p0), Vector(p1)
    cyl(p0, mix(p0, p1, split), radius, "metal_dark", n=n)
    cyl(mix(p0, p1, split - 0.04), p1, radius * 0.55, "metal_bare", n=n)
    axis = (p1 - p0).normalized()
    revolve(mix(p0, p1, split), axis, [(-0.012, radius * 1.25), (0.0, radius * 1.25), (0.004, radius * 0.8), (0.004, radius * 0.5), (-0.012, radius * 0.5)],
            "metal_bare", n=n, loop=True)
    for p in (p0, p1):
        ball(p, radius * 1.35, "metal_dark", n=8)


# ----------------------------------------------------------------------------------------------
# Finishing: buckets to one mesh, UVs, wear colours.
# ----------------------------------------------------------------------------------------------

def material(name):
    found = bpy.data.materials.get(name)
    if not found:
        found = bpy.data.materials.new(name)
        colour = SLOT_COLOURS[name]
        found.diffuse_color = (*colour, 0.30 if name == "glass" else 1.0)
        found.metallic = 0.9 if name.startswith("metal") else 0.0
        found.roughness = 0.35 if name.startswith("metal") or name == "glass" else 0.6
    return found


def apply_modifier(obj, kind, **settings):
    modifier = obj.modifiers.new(kind, kind)
    for key, value in settings.items():
        setattr(modifier, key, value)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def add_wear_loops(mesh):
    """Gives every flat face of any size an inner ring of vertices a little way in from its edge
    (a centimetre on big faces, less on small ones). Without it every vertex of a bevelled part
    sits on an edge, and the Wear colours (which live on vertices) could not tell a plate's worn
    rim from its clean middle."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for least, most, width in ((0.016, 1e9, 0.010), (0.0055, 0.016, 0.004)):
        chosen = []
        for face in bm.faces:
            fat = face.calc_area() / max(face.calc_perimeter(), 1e-6)     # a quarter of the side of a square face
            if least < fat <= most:
                chosen.append(face)
        bmesh.ops.inset_individual(bm, faces=chosen, thickness=width, depth=0.0, use_even_offset=True)
    bm.to_mesh(mesh)
    bm.free()


def finish_buckets(name):
    """Turns every bucket into a mesh object: mirror, bevel, shade, weighted normals. Then joins them."""
    objects = []
    for (kind, mirror), bm in sorted(BUCKETS.items()):
        width, segments, angle = KINDS[kind]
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
        if kind in ("plate", "hard", "fine"):
            add_wear_loops(obj.data)
        obj.data.shade_smooth()
        obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 40.0)))
        apply_modifier(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=60, mode="FACE_AREA")
        objects.append(obj)
    BUCKETS.clear()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    bpy.ops.object.material_slot_remove_unused()
    return joined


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


def bake_wear(bike, rays=True):
    """The vertex colour layer "Wear", worked out from the mesh's own shape, as on the ship.
    Red (paint chips): how sharply the faces round a vertex fold outward. A vertex takes the
    sharpest convex fold among its edges plus half the sharpest fold at any neighbour closer than
    8 mm (so both rows of a bevel count as the one edge they are); 16 degrees or less is 0 (gently
    curved skin does not chip), a right-angle corner is 1.
    Green (dirt): the same measure for inward folds, or how hemmed-in the vertex is (five short
    rays cast outward: the more of them hit something within 6 cm, the deeper the crevice), plus
    grime on faces that look down at the ground. (The distances are the ship's, scaled to a
    machine a sixth of its size.)"""
    mesh = bike.data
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
        if edge.calc_length() < 0.008:
            a, b = edge.verts[0].index, edge.verts[1].index
            near_convex[a], near_convex[b] = max(near_convex[a], convex[b]), max(near_convex[b], convex[a])
            near_concave[a], near_concave[b] = max(near_concave[a], concave[b]), max(near_concave[b], concave[a])
    low, span = math.radians(16.0), math.radians(40.0)
    red = np.clip((convex + 0.5 * near_convex - low) / span, 0.0, 1.0)
    green = np.clip((concave + 0.5 * near_concave - low) / span, 0.0, 1.0)

    normal = np.array([v.normal[:] for v in bm.verts])
    co = np.array([v.co[:] for v in bm.verts])
    # Glass, lamps and screens neither chip nor hold grime: their vertices stay clean.
    clean_slots = [i for i, slot in enumerate(bike.material_slots)
                   if slot.name in ("glass", "screen", "light_white", "light_red", "engine_glow")]
    glass = [i for i, slot in enumerate(bike.material_slots) if slot.name == "glass"]
    clean = np.zeros(count, dtype=bool)
    for face in bm.faces:
        if face.material_index in clean_slots:
            for vert in face.verts:
                clean[vert.index] = True
    if rays:
        solid = bm.copy()
        bmesh.ops.delete(solid, geom=[f for f in solid.faces if f.material_index in glass], context="FACES")
        tree = BVHTree.FromBMesh(solid)
        solid.free()
        hemisphere = [Vector(d).normalized() for d in ((0, 0, 1), (0.8, 0, 0.6), (-0.8, 0, 0.6), (0, 0.8, 0.6), (0, -0.8, 0.6))]
        reach = 0.06
        hemmed = np.zeros(count)
        for vert in bm.verts:
            n = vert.normal
            e1, e2 = perpendiculars(n)
            start = vert.co + n * 0.002
            hits = 0.0
            for d in hemisphere:
                hit = tree.ray_cast(start, e1 * d.x + e2 * d.y + n * d.z, reach)
                if hit[0] is not None:
                    hits += 1.0 - hit[3] / reach
            hemmed[vert.index] = hits / len(hemisphere)
        green = np.maximum(green, np.clip((hemmed - 0.15) * 1.7, 0.0, 0.65))
        red = red * (1.0 - np.clip((hemmed - 0.15) * 2.0, 0.0, 1.0))      # a buried edge cannot be rubbed
    bm.free()
    # Underside grime: faces that look down, more the lower they are.
    lowness = np.clip((0.6 - co[:, 2]) / 0.6, 0.0, 1.0)
    green = np.clip(green + np.clip(-normal[:, 2], 0.0, 1.0) * (0.2 + 0.3 * lowness), 0.0, 1.0)
    red[clean], green[clean] = 0.0, 0.0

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


# ----------------------------------------------------------------------------------------------
# The rider's pose, worked out from where the hips, hands and feet go.
# ----------------------------------------------------------------------------------------------

def two_bone(root, target, first, second, pole):
    """The middle joint of a two-bone limb from root to target (bone lengths first and second),
    bent toward `pole`. Returns the joint and the angle at it in degrees."""
    root, target = Vector(root), Vector(target)
    reach = target - root
    distance = min(reach.length, first + second - 1e-4)
    axis = reach.normalized()
    along = (first * first - second * second + distance * distance) / (2.0 * distance)
    out = math.sqrt(max(first * first - along * along, 0.0))
    pole = Vector(pole)
    pole = (pole - axis * pole.dot(axis)).normalized()
    angle = math.degrees(math.acos(max(-1.0, min(1.0, (first * first + second * second - distance * distance) / (2.0 * first * second)))))
    return root + axis * along + pole * out, angle


def rider_pose():
    """Joint positions of the right-hand side of the rider (the left is the mirror image)."""
    lean = math.radians(LEAN)
    spine = Vector((math.sin(lean), 0.0, math.cos(lean)))
    pelvis = Vector((HIP[0], 0.0, HIP[2]))
    chest = pelvis + spine * TORSO
    shoulder = chest + Vector((0.0, 0.20, 0.0))
    neck = chest + spine * 0.07
    head = neck + Vector((0.045, 0.0, 0.135))
    eye = head + Vector((0.10, 0.0, 0.02))
    wrist = GRIP + Vector((-0.07, 0.0, 0.03))
    elbow, elbow_angle = two_bone(shoulder, wrist, UPPER_ARM, FOREARM, (-0.2, 0.55, -1.0))
    ankle = PEG + Vector((-0.04, 0.0, ANKLE))
    knee, knee_angle = two_bone(HIP, ankle, THIGH, CALF, (1.0, 0.55, 0.6))
    return {"pelvis": pelvis, "chest": chest, "shoulder": shoulder, "neck": neck, "head": head, "eye": eye,
            "elbow": elbow, "wrist": wrist, "grip": Vector(GRIP), "hip": Vector(HIP), "knee": knee, "ankle": ankle,
            "peg": Vector(PEG), "elbow_angle": elbow_angle, "knee_angle": knee_angle}


def rider_capsules(pose):
    """The rider as capsules: (name, start, end, radius), right side and centre only. Radii are
    those of the armoured figure."""
    p = pose
    return [
        ("pelvis", p["pelvis"] + Vector((-0.02, -0.07, 0.0)), p["pelvis"] + Vector((-0.02, 0.07, 0.0)), 0.125),
        ("torso", p["pelvis"] + Vector((0.0, 0.0, 0.10)), p["chest"] + Vector((0.0, 0.0, -0.08)), 0.155),
        ("chest", p["chest"] + Vector((0.01, -0.10, -0.06)), p["chest"] + Vector((0.01, 0.10, -0.06)), 0.14),
        ("head", p["head"], p["head"] + Vector((0.01, 0.0, 0.03)), 0.135),
        ("upper_arm", p["shoulder"], p["elbow"], 0.062),
        ("forearm", p["elbow"], p["wrist"], 0.052),
        ("hand", p["wrist"], p["grip"] + Vector((0.0, 0.0, 0.01)), 0.045),
        ("thigh", p["hip"], p["knee"], 0.088),
        ("calf", p["knee"], p["ankle"], 0.068),
        ("foot", p["ankle"] + Vector((-0.045, 0.0, -0.062)), p["ankle"] + Vector((0.185, 0.0, -0.062)), 0.045),
    ]


def build_rider(pose):
    """The stand-in for the previews: the capsules, both sides."""
    with mirrored(True):
        for name, start, end, radius in rider_capsules(pose):
            length = (end - start).length
            profile = [(-radius, 0.0), (-radius * 0.7, radius * 0.72), (0.0, radius), (length, radius), (length + radius * 0.7, radius * 0.72), (length + radius, 0.0)]
            if abs(start[1] + end[1]) < 1e-6 or name in ("pelvis", "chest"):
                with mirrored(False):
                    revolve(start, end - start if length > 1e-6 else (0, 0, 1), profile, "rider_standin", n=14, kind="raw")
            else:
                revolve(start, end - start, profile, "rider_standin", n=14, kind="raw")


def check_rider(bike, pose):
    """How close the bike comes to each part of the rider (metres; negative means it passes through).
    The places where the rider touches the bike on purpose are left out: the seat under the pelvis
    and thighs, the grips in the hands and the footboards under the soles."""
    bm = bmesh.new()
    bm.from_mesh(bike.data)
    contact = [i for i, slot in enumerate(bike.material_slots) if slot.name in ("seat_fabric", "rubber")]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in contact], context="FACES")
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    spans = {"torso": (0.0, 1.0), "chest": (0.0, 1.0), "head": (0.0, 1.0), "upper_arm": (0.0, 1.0), "forearm": (0.0, 0.8),
             "thigh": (0.25, 1.0), "calf": (0.0, 0.85), "foot": (0.0, 1.0)}
    result = {}
    for name, start, end, radius in rider_capsules(pose):
        if name not in spans:
            continue
        t0, t1 = spans[name]
        closest = 9.0
        for side in (1.0, -1.0):
            for i in range(25):
                p = mix(start, end, lerp(t0, t1, i / 24))
                hit = tree.find_nearest(to_blender((p[0], p[1] * side, p[2])))
                if hit[0] is not None:
                    closest = min(closest, hit[3] - radius)
        result[name] = round(closest, 3)
    return result


# ----------------------------------------------------------------------------------------------
# The bike, part by part.
# ----------------------------------------------------------------------------------------------

NOZZLES = []     # thruster nozzles for report.json
PADS = []        # hover pads for report.json
LIGHTS = []      # lamps for report.json

# The spine, tail to prow. Each station is F and seven points (R, U) up the right-hand side from
# the keel to the top centreline: keel, keel edge, chine, waist, shoulder, top edge, top centre.
# It arches over the thruster pods at the tail, is at its narrowest between the rider's knees,
# swells into the cowl, drops down a steep "face" (the headlight), and runs out forward as a
# short, full prow that ends in a blunt rounded cap (not a point).
SPINE = [
    (-1.08, [(0, 0.705), (0.030, 0.705), (0.055, 0.720), (0.065, 0.750), (0.055, 0.785), (0.030, 0.800), (0, 0.800)]),
    (-0.94, [(0, 0.630), (0.055, 0.630), (0.100, 0.660), (0.120, 0.730), (0.110, 0.800), (0.065, 0.835), (0, 0.840)]),
    (-0.42, [(0, 0.360), (0.070, 0.360), (0.120, 0.400), (0.140, 0.600), (0.135, 0.770), (0.085, 0.835), (0, 0.840)]),
    (-0.10, [(0, 0.235), (0.085, 0.235), (0.125, 0.275), (0.135, 0.500), (0.125, 0.700), (0.080, 0.760), (0, 0.765)]),
    (0.30, [(0, 0.285), (0.080, 0.285), (0.120, 0.320), (0.130, 0.530), (0.115, 0.760), (0.070, 0.835), (0, 0.845)]),
    (0.58, [(0, 0.265), (0.095, 0.265), (0.140, 0.305), (0.155, 0.560), (0.140, 0.830), (0.085, 0.925), (0, 0.940)]),
    (0.80, [(0, 0.250), (0.115, 0.250), (0.180, 0.310), (0.205, 0.600), (0.180, 0.900), (0.105, 1.020), (0, 1.035)]),
    (1.00, [(0, 0.285), (0.110, 0.285), (0.165, 0.340), (0.185, 0.570), (0.160, 0.800), (0.092, 0.915), (0, 0.930)]),
    (1.24, [(0, 0.330), (0.080, 0.330), (0.118, 0.368), (0.128, 0.500), (0.105, 0.615), (0.058, 0.665), (0, 0.675)]),
    (1.55, [(0, 0.350), (0.072, 0.350), (0.104, 0.382), (0.114, 0.485), (0.096, 0.572), (0.054, 0.607), (0, 0.614)]),
    (1.98, [(0, 0.368), (0.062, 0.368), (0.090, 0.394), (0.098, 0.462), (0.084, 0.520), (0.048, 0.544), (0, 0.549)]),
]
# The prow ends blunt, as the ship's nose does: a short rounded cap (a sensor fairing) closes the
# last full station down to a flat face about half as wide as the prow is at the foot of the face.
# Each cap ring is that station's section shrunk about the middle of the prow:
# (F, share of its width, share of its height).
PROW_CAP = [(2.035, 0.91, 0.88), (2.068, 0.78, 0.71), (2.082, 0.64, 0.53)]
PROW_CAP_U = 0.458             # the height the cap closes in on
SPINE += [(f, [(r * wide, PROW_CAP_U + (u - PROW_CAP_U) * high) for r, u in SPINE[-1][1]]) for f, wide, high in PROW_CAP]
S_TAIL, S_SEAT_BACK, S_SEAT, S_TANK, S_DASH, S_COWL, S_BROW, S_FACE, S_BEAK = 1, 2, 3, 4, 5, 6, 7, 8, 9
S_CONE, S_TIP = 10, len(SPINE) - 1     # where the prow's cap starts, and the flat face it ends in


def spine_at(f, index):
    """Point `index` of the spine's section (R, U) at station f."""
    for (f0, p0), (f1, p1) in zip(SPINE, SPINE[1:]):
        if f <= f1:
            t = min(max((f - f0) / (f1 - f0), 0.0), 1.0)
            return lerp(p0[index][0], p1[index][0], t), lerp(p0[index][1], p1[index][1], t)
    return SPINE[-1][1][index]


def spine_top(f):
    """The height of the top of the spine at station f."""
    return spine_at(f, 6)[1]


def spine_keel(f):
    """The height of the keel at station f."""
    return spine_at(f, 0)[1]


def build_prow_face(half):
    """The flat face the prow's cap ends in: a bright bezel round a dark sensor window with a lens
    behind it. All of it stands on the face; nothing reaches further forward than 1.5 cm."""
    ring = half.rings[S_TIP]
    f = ring[0][0]
    middle = (ring[0][2] + ring[6][2]) / 2
    outline = list(ring) + [V(p[0], -p[1], p[2]) for p in reversed(ring[1:6])]

    def shrunk(wide, high, ahead):
        return [V(f + ahead, p[1] * wide, middle + (p[2] - middle) * high) for p in outline]

    half_h = (ring[6][2] - ring[0][2]) / 2
    prism(shrunk(0.95, 0.93, -0.008), (0.016, 0, 0), "metal_dark", kind="plate")
    ring_frame(shrunk(0.88, 0.84, 0.0), shrunk(0.70, 0.62, 0.0), (0.014, 0, 0), "metal_bare", kind="fine")
    prism(shrunk(0.72, 0.64, 0.0), (0.010, 0, 0), "decal_dark", kind="raw")
    radius = half_h * 0.34
    revolve((f + 0.008, 0.0, middle), (1, 0, 0), [(0.0, radius), (0.006, radius), (0.006, radius * 0.7), (0.002, radius * 0.7)], "metal_dark", n=12, loop=True)
    cyl((f + 0.008, 0.0, middle), (f + 0.011, 0.0, middle), radius * 0.7, "armor_dark", n=12, kind="raw")


def build_spine():
    """The dark core and the armour plates on it. Returns the loft of the right-hand half."""
    with mirrored(False):
        loft_solid([[V(f, r, u) for r, u in half] + [V(f, -r, u) for r, u in half[-2:0:-1]] for f, half in SPINE], "armor_dark")
    half = Loft([[V(f, r, u) for r, u in profile] for f, profile in SPINE], closed=False,
                centres=[V(f, 0.0, (profile[0][1] + profile[6][1]) / 2) for f, profile in SPINE])
    rng = random.Random(7)

    def under_pods(p):          # the cheek intakes and the thruster pods cover these
        cheek = 0.66 < p[0] < 1.06 and 0.35 < p[2] < 0.66 and abs(p[1]) > 0.12
        thruster = -0.95 < p[0] < -0.36 and 0.40 < p[2] < 0.62
        return cheek or thruster

    # Tail: main colour above, second colour below.
    armor(half, (0.05, 2, 3, 6), rng, "hull_primary", max_size=0.36, skip=under_pods)
    armor(half, (0.05, 2, 0, 3), rng, "hull_secondary", max_size=0.36, skip=under_pods, bolts=0.2)
    # Under the saddle and between the knees: sides only (the saddle covers the top), with a
    # rubber knee pad where the rider grips the tank.
    armor(half, (2, 4.08, 3, 4), rng, "hull_primary", max_size=0.30, skip=under_pods)
    plate(half, (4.10, 4.96, 3.05, 3.46), "hull_primary")
    plate(half, (4.10, 4.26, 3.48, 3.97), "hull_primary")
    plate(half, (4.28, 4.84, 3.48, 3.97), "rubber", height=0.013, chamfer={0: 0.025, 3: 0.025})
    plate(half, (4.86, 4.96, 3.48, 3.97), "hull_primary")
    armor(half, (4.14, 5, 4, 6), rng, "hull_primary", max_size=0.30, details=0.0)
    # Belly pan and lower sides, all the way forward to the foot of the prow.
    armor(half, (2, S_FACE, 0, 2), rng, "hull_secondary", max_size=0.40, heights=(0.010, 0.012, 0.014), skip=under_pods, bolts=0.3)
    armor(half, (2, 4, 2, 3), rng, "hull_secondary", max_size=0.36, skip=under_pods, vents=0.2)
    slats(half, (4.12, 4.92, 2.12, 2.9), count=7, along_a=True)
    armor(half, (5, S_FACE, 2, 3), rng, "hull_secondary", max_size=0.30, skip=under_pods)
    # Cowl and face: main colour, with the accent pinstripe sweeping up from the prow over the
    # cheek pods to the dash. The headlamp pod stands out of the middle of the face.
    armor(half, (5, S_BROW, 3, 3.36), rng, "hull_primary", max_size=0.30, skip=under_pods)
    armor(half, (5, S_BROW, 3.62, 4), rng, "hull_primary", max_size=0.30, skip=under_pods, details=0.0)
    armor(half, (5, S_BROW, 4, 6), rng, "hull_primary", max_size=0.26, details=0.15)
    plate(half, (S_BROW, S_FACE, 3, 3.36), "hull_primary", height=0.012)
    plate(half, (S_BROW, S_FACE, 3.62, 4), "hull_primary", height=0.012)
    plate(half, (S_BROW, S_FACE, 4, 5), "hull_primary", chamfer={2: 0.035})
    plate(half, (S_BROW, S_FACE, 5, 6), "hull_primary", height=0.012)
    for a0, a1 in ((5.30, 6), (6, 7), (7, 8)):
        plate(half, (a0, a1, 3.38, 3.60), "hull_accent", height=0.014, gap=0.003)
    # The prow: main colour above the waist with the pinstripe along it, second colour below, and
    # a dark cap over its blunt end (as on the ship's nose).
    armor(half, (S_FACE, S_CONE, 3, 3.36), rng, "hull_primary", max_size=0.34, min_size=0.12, details=0.0, bolts=0.0)
    for a0, a1 in ((8, 9), (9, 9.62)):
        plate(half, (a0, a1, 3.38, 3.60), "hull_accent", height=0.014, gap=0.003)
    plate(half, (9.62, S_CONE, 3.38, 3.60), "hull_primary", height=0.010, gap=0.002)
    armor(half, (S_FACE, S_CONE, 3.62, 4), rng, "hull_primary", max_size=0.34, min_size=0.12, details=0.0, bolts=0.0)
    armor(half, (S_FACE, S_CONE, 4, 6), rng, "hull_primary", max_size=0.30, min_size=0.10, details=0.2)
    armor(half, (S_FACE, S_CONE, 0, 3), rng, "hull_secondary", max_size=0.34, min_size=0.10, details=0.2)
    plate(half, (S_CONE, S_TIP, 0, 6), "metal_dark", height=0.008, gap=0.004)

    with mirrored(False):
        # Headlamp pod: an eight-sided housing with a hooded brow and twin lenses, aimed a little down.
        aim = Vector((0.985, 0.0, -0.174))
        with placed((1.070, 0.0, 0.790), forward=aim):
            prism(chamfer_ring(0.0, 0.0, 0.0, 0.094, 0.046, 0.020), (0.108, 0, 0), "hull_primary")
            box((0.030, -0.098, 0.040), (0.128, 0.098, 0.052), "hull_secondary", kind="plate")
            ring_frame(chamfer_ring(0.108, 0.0, 0.0, 0.094, 0.046, 0.020), chamfer_ring(0.108, 0.0, 0.0, 0.082, 0.034, 0.014), (0.007, 0, 0), "metal_bare", kind="fine")
            box((0.106, -0.082, -0.034), (0.109, 0.082, 0.034), "armor_dark", kind="raw")
            for r in (-0.041, 0.041):
                prism(chamfer_ring(0.109, r, 0.0, 0.034, 0.028, 0.010), (0.004, 0, 0), "light_white", kind="raw")
            box((0.109, -0.004, -0.034), (0.115, 0.004, 0.034), "metal_dark", kind="raw")
            for r in (-0.088, 0.088):
                for f in (0.045, 0.090):
                    fastener((f, r + sgn(r) * 0.006, 0.0), (0, sgn(r), 0), radius=0.005)
            lamp = world((0.116, 0.0, 0.0))
        LIGHTS.append({"kind": "headlight", "point": [round(lamp[0], 3), 0.0, round(lamp[2], 3)], "direction": [round(c, 3) for c in aim],
                       "lenses": [[round(lamp[0], 3), -0.041, round(lamp[2], 3)], [round(lamp[0], 3), 0.041, round(lamp[2], 3)]]})
        # Filler cap on the tank, ringed in hazard yellow (as on the ship's wing).
        slope = Vector((0.58 - 0.30, 0.0, spine_top(0.58) - spine_top(0.30))).normalized()
        with placed((0.470, 0.0, spine_top(0.470) + 0.012), forward=slope):
            revolve((0, 0, 0), (0, 0, 1), [(-0.010, 0.030), (0.006, 0.030), (0.009, 0.024), (0.009, 0.0)], "metal_bare", n=16)
            revolve((0, 0, 0), (0, 0, 1), [(-0.010, 0.040), (0.002, 0.040), (0.002, 0.030), (-0.010, 0.030)], "hazard", n=16, loop=True)
            box((-0.020, -0.004, 0.009), (0.020, 0.004, 0.014), "metal_dark", kind="fine")
        build_prow_face(half)
    return half


def build_saddle():
    """The saddle: a cushion that wraps over the spine, rising to a stop behind the rider, on a
    hard pan; and a hump of plating behind it."""
    # (station f, top, half-width, bottom)
    stations = [(-0.455, 0.905, 0.110, 0.800), (-0.40, 0.945, 0.150, 0.775), (-0.33, 0.925, 0.165, 0.750), (-0.24, 0.850, 0.168, 0.735),
                (-0.10, 0.820, 0.160, 0.720), (0.08, 0.820, 0.125, 0.740), (0.22, 0.838, 0.098, 0.775), (0.31, 0.858, 0.075, 0.805)]
    rings, pan = [], []
    for f, top, w, bottom in stations:
        c = 0.035
        rings.append([V(f, w - 0.012, bottom), V(f, w, bottom + 0.014), V(f, w, top - c), V(f, w - c, top),
                      V(f, -(w - c), top), V(f, -w, top - c), V(f, -w, bottom + 0.014), V(f, -(w - 0.012), bottom)])
        pan.append(chamfer_ring(f, 0.0, bottom - 0.004, w + 0.008, 0.016, 0.010))
    with mirrored(False):
        loft_solid(rings, "seat_fabric", kind="soft")
        loft_solid(pan, "metal_dark", kind="fine")
        # A grippy insert where the rider sits, and the maker's tab on the back of the stop.
        insert = []
        for f, top, w, bottom in stations[3:7]:
            insert.append(chamfer_ring(f, 0.0, top - 0.006, w - 0.042, 0.011, 0.007))
        insert[0] = [p + Vector((0.035, 0, -0.012)) for p in insert[0]]
        insert[-1] = [p + Vector((-0.03, 0, 0.0)) for p in insert[-1]]
        loft_solid(insert, "rubber", kind="fine")
        box((-0.462, -0.03, 0.83), (-0.452, 0.03, 0.86), "hull_accent", kind="raw")
    # Pan bolts along the side.
    for f, top, w, bottom in stations[2:6]:
        fastener((f, w + 0.008, bottom - 0.004), (0, 1, 0), radius=0.006, slot="metal_bare")


def build_dash():
    """Windscreen, instrument screen, handlebars with grips, levers and hand guards."""
    with mirrored(False):
        # Windscreen: three flat panes that wrap round the brow, standing on a dark sill.
        def pane(r, sweep, foot):
            lean = 0.165 + sweep * 0.3
            return [V(1.005 - sweep, r, foot), V(0.995 - sweep, r, foot), V(1.000 - sweep - lean, r * 0.70, 1.215), V(1.010 - sweep - lean, r * 0.70, 1.215)]
        loft_solid([pane(-0.150, 0.060, 0.845), pane(-0.085, 0.0, 0.915), pane(0.085, 0.0, 0.915), pane(0.150, 0.060, 0.845)], "glass", kind="raw")
        for (r0, s0, u0), (r1, s1, u1) in (((-0.155, 0.062, 0.835), (-0.085, 0.0, 0.905)), ((-0.085, 0.0, 0.905), (0.085, 0.0, 0.905)), ((0.085, 0.0, 0.905), (0.155, 0.062, 0.835))):
            hexa([V(1.020 - s0, r0, u0 - 0.03), V(0.975 - s0, r0, u0 - 0.03), V(0.975 - s0, r0, u0 + 0.022), V(1.012 - s0, r0, u0 + 0.022),
                  V(1.020 - s1, r1, u1 - 0.03), V(0.975 - s1, r1, u1 - 0.03), V(0.975 - s1, r1, u1 + 0.022), V(1.012 - s1, r1, u1 + 0.022)], "metal_dark", kind="fine")
        # Two stays behind the glass.
        for r in (-0.060, 0.060):
            bar(V(0.905, r, 1.035), V(0.868, r * 0.85, 1.150), 0.012, 0.008, "metal_dark", kind="fine", up=(1, 0, 0.7))
        # Instrument binnacle: a hooded screen tilted to face the rider, keys below it.
        with placed((0.835, 0.0, 1.064), forward=(-0.62, 0.0, 0.78)):
            box((-0.030, -0.100, -0.058), (0.010, 0.100, 0.058), "metal_dark")
            box((0.010, -0.084, -0.030), (0.0125, 0.084, 0.046), "screen", kind="raw")
            # What the screen shows, as dark marks on the glow: speed in big figures, a row of
            # ticks under it, and a bar graph to the right of a divider.
            def mark(r0, u0, r1, u1):         # r as the rider reads it, left to right (the frame's own R runs the other way)
                box((0.0125, -r0, u0), (0.0138, -r1, u1), "decal_dark", kind="raw")
            mark(-0.084, 0.034, 0.084, 0.0352)
            mark(0.0300, -0.030, 0.0312, 0.034)
            segments = {"a": (0.0, 0.026, 0.016, 0.030), "g": (0.0, 0.013, 0.016, 0.017), "d": (0.0, 0.0, 0.016, 0.004),
                        "f": (0.0, 0.013, 0.004, 0.030), "b": (0.012, 0.013, 0.016, 0.030), "e": (0.0, 0.0, 0.004, 0.017), "c": (0.012, 0.0, 0.016, 0.017)}
            for i, digit in enumerate(("bc", "abged", "abcdefg")):
                for name in digit:
                    r0, u0, r1, u1 = segments[name]
                    mark(-0.066 + i * 0.024 + r0, -0.008 + u0, -0.066 + i * 0.024 + r1, -0.008 + u1)
            for i in range(12):
                mark(-0.074 + i * 0.008, -0.024, -0.0725 + i * 0.008, -0.016 if i % 4 else -0.012)
            for i, height in enumerate((0.014, 0.024, 0.036, 0.028, 0.044)):
                mark(0.038 + i * 0.009, -0.024, 0.044 + i * 0.009, -0.024 + height)
            for i in range(6):
                r = lerp(-0.07, 0.07, i / 5)
                box((0.010, r - 0.009, -0.050), (0.014, r + 0.009, -0.038), "light_red" if i == 0 else "metal_bare", kind="raw")
            prism([V(0.010, -0.108, 0.050), V(0.045, -0.100, 0.062), V(0.045, 0.100, 0.062), V(0.010, 0.108, 0.050)], (-0.045, 0, 0.012), "hull_primary", kind="fine")
            for side in (-1, 1):
                box((-0.030, side * 0.100, -0.058), (0.030, side * 0.108, 0.058), "hull_primary", kind="fine")
                for u in (-0.048, 0.050):
                    fastener((0.010, side * 0.092, u), (1, 0, 0), radius=0.004, slot="metal_bare")
            # A row of tell-tales above the screen.
            for i, slot in enumerate(("light_red", "hazard", "light_white")):
                box((0.010, 0.050 + i * 0.012, 0.049), (0.012, 0.059 + i * 0.012, 0.054), slot, kind="raw")
        # Steering head: a clamp block on a short column, with the bar through it.
        cyl((0.775, 0, 0.96), (0.722, 0, 1.045), 0.030, "metal_dark", n=14)
        box((0.696, -0.044, 0.990), (0.746, 0.044, 1.044), "metal_dark")
        for r in (-0.030, 0.030):
            box((0.700, r - 0.013, 1.040), (0.742, r + 0.013, 1.071), "metal_dark", kind="fine")
        box((0.704, -0.016, 1.044), (0.738, 0.016, 1.050), "hull_accent", kind="fine")
        # Start key on the dash.
        revolve((0.790, 0.062, spine_top(0.790) - 0.012), (-0.3, 0, 1), [(0.0, 0.016), (0.016, 0.016), (0.019, 0.012), (0.019, 0.0)], "metal_bare", n=12)
        revolve((0.790, 0.062, spine_top(0.790) - 0.012), (-0.3, 0, 1), [(0.0, 0.021), (0.008, 0.021), (0.008, 0.016), (0.0, 0.016)], "hull_accent", n=12, loop=True)
        cyl((0.721, -0.085, 1.052), (0.721, 0.085, 1.052), 0.0125, "metal_bare", n=12)
    for r in (-0.030, 0.030):
        for f in (0.707, 0.735):
            with mirrored(False):
                fastener((f, r, 1.071), (0, 0, 1), radius=0.005, slot="metal_bare")
    # Each bar sweeps out, back and a little down to its grip.
    grip_axis = Vector((-0.24, 1.0, -0.10)).normalized()
    inner, outer = GRIP - grip_axis * 0.062, GRIP + grip_axis * 0.062
    pipe([V(0.721, 0.070, 1.052), V(0.715, 0.130, 1.058), V(0.690, 0.185, 1.052), inner - grip_axis * 0.03, inner], 0.0115, "metal_dark", n=10)
    ribs = []
    for i in range(9):
        ribs += [(i * 0.0138, 0.0185), (i * 0.0138 + 0.009, 0.0185), (i * 0.0138 + 0.010, 0.0165), (i * 0.0138 + 0.0128, 0.0165)]
    revolve(inner, grip_axis, [(0.0, 0.021)] + ribs + [(0.124, 0.021)], "rubber", n=12, kind="raw")
    revolve(outer, grip_axis, [(0.0, 0.019), (0.016, 0.019), (0.022, 0.013)], "metal_bare", n=12)
    with placed(inner - grip_axis * 0.024, forward=(1, 0.24, 0), up=(0, 0, 1)):
        # Switch pod, lever and its pivot, in front of the grip.
        box((-0.022, -0.016, -0.020), (0.026, 0.016, 0.022), "metal_dark", kind="fine")
        box((-0.012, -0.010, 0.022), (0.002, 0.000, 0.026), "hull_accent", kind="raw")
        box((0.006, -0.010, 0.022), (0.016, 0.010, 0.025), "metal_bare", kind="raw")
        cyl((0.036, 0.0, -0.014), (0.036, 0.0, 0.014), 0.007, "metal_bare", n=8)
        pipe([V(0.036, 0.0, 0.0), V(0.052, 0.030, 0.0), V(0.050, 0.130, -0.004)], 0.0055, "metal_bare", n=6)
    # Hand guard: a folded plate ahead of the knuckles on a bare-metal stay, with an accent flash.
    def guard_ring(r, f, u0, u1, proud=0.0):
        return [V(f + 0.010 + proud, r, u0), V(f + (0.0085 if proud else 0.0), r, u0), V(f + (0.0085 if proud else 0.0), r, u1), V(f + 0.010 + proud, r, u1)]
    loft_solid([guard_ring(0.205, 0.735, 0.996, 1.060), guard_ring(0.300, 0.722, 0.986, 1.076), guard_ring(0.372, 0.690, 0.996, 1.066)], "hull_secondary", kind="fine")
    loft_solid([guard_ring(0.218, lerp(0.735, 0.722, 0.14), 1.022, 1.036, 0.0015), guard_ring(0.290, lerp(0.735, 0.722, 0.90), 1.022, 1.036, 0.0015)], "hull_accent", kind="raw")
    pipe([V(0.712, 0.150, 1.056), V(0.728, 0.205, 1.030), V(0.726, 0.280, 1.028)], 0.006, "metal_bare", n=6)
    for r in (0.225, 0.275):
        fastener((lerp(0.735, 0.722, (r - 0.205) / 0.095) + 0.010, r, 1.028), (1, 0.1, 0), radius=0.0045, slot="metal_bare")
    # Cables from the switch pods down into the cowl.
    hose([inner + Vector((0.02, -0.03, -0.01)), V(0.735, 0.165, 0.985), V(0.800, 0.120, 0.975), V(0.830, 0.090, 1.01)], 0.005)
    hose([inner + Vector((0.03, -0.035, 0.0)), V(0.760, 0.150, 1.02), V(0.800, 0.085, 1.03), V(0.800, 0.060, 1.04)], 0.004)


def sheared(ring, u0, rake):
    """A ring leant over: each point moved along F in proportion to its height above u0."""
    return [Vector((p[0] + rake * (p[2] - u0), p[1], p[2])) for p in ring]


def build_cheeks():
    """A pod on each side of the cowl: an eight-sided intake facing forward with its top lip
    leading (framed in the accent colour, as the ship's are), louvres on its flank, and its bulk
    between the wind and the rider's shins."""
    # (station f, centre r, centre u, half-width, half-height, corner cut, rake)
    stations = [(0.610, 0.250, 0.515, 0.040, 0.160, 0.025, 0.0), (0.710, 0.260, 0.515, 0.080, 0.205, 0.045, 0.0),
                (0.920, 0.258, 0.500, 0.084, 0.180, 0.046, 0.12), (1.085, 0.248, 0.470, 0.074, 0.135, 0.040, 0.26)]
    rings = [sheared(chamfer_ring(*s[:6]), s[2], s[6]) for s in stations]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    rng = random.Random(19)
    armor(loft, (0.08, 1, 0, 4), rng, "hull_primary", max_size=0.26, bolts=0.0, details=0.0)
    plate(loft, (1, 2, 0, 1), "hull_secondary")
    plate(loft, (1, 1.40, 1, 2), "hull_primary", height=0.012)
    slats(loft, (1.44, 2.0, 1.08, 1.92), count=6, along_a=False)
    plate(loft, (1, 2, 2, 3), "hull_primary", height=0.012)
    plate(loft, (1, 2, 3, 4), "hull_primary")
    plate(loft, (2, 3, 0, 1), "hull_secondary")
    plate(loft, (2, 2.9, 1, 1.30), "hull_primary", height=0.012)
    plate(loft, (2, 2.9, 1.32, 1.50), "hull_accent", height=0.014, gap=0.003)
    plate(loft, (2, 2.9, 1.52, 2), "hull_primary", height=0.012)
    plate(loft, (2, 2.9, 2, 3), "hull_primary")
    plate(loft, (2, 2.9, 3, 4), "hull_primary", height=0.012)
    armor(loft, (0.08, 3, 7, 8), rng, "hull_secondary", max_size=0.3, bolts=0.0, details=0.0)
    for a, b in ((1.12, 1.12), (1.12, 1.88), (2.8, 1.62), (2.8, 1.90)):
        fastener(loft.point(a, b) + loft.normal(a, b).normalized() * 0.012, loft.normal(a, b).normalized())
    # The intake: accent frame standing forward of the mouth, bare lip inside it, slats in the dark.
    f, r, u, w, h, c, rake = stations[-1]
    lean = Vector((1.0, 0.0, -rake)).normalized()       # straight out of the raked mouth
    ring_frame(sheared(chamfer_ring(f - 0.03, r, u, w + 0.004, h + 0.004, c), u, rake),
               sheared(chamfer_ring(f - 0.03, r, u, w - 0.014, h - 0.014, c - 0.006), u, rake), lean * 0.062, "hull_accent", kind="hard")
    ring_frame(sheared(chamfer_ring(f - 0.02, r, u, w - 0.014, h - 0.014, c - 0.006), u, rake),
               sheared(chamfer_ring(f - 0.02, r, u, w - 0.022, h - 0.022, c - 0.010), u, rake), lean * 0.040, "metal_bare", kind="fine")
    for i in range(5):
        uu = u + (i - 2) * 0.042
        ff = f + rake * (uu - u)
        hexa([V(ff + 0.000, r - w + 0.02, uu - 0.004), V(ff + 0.000, r + w - 0.02, uu - 0.004), V(ff + 0.000, r + w - 0.02, uu + 0.004), V(ff + 0.000, r - w + 0.02, uu + 0.004),
              V(ff + 0.018, r - w + 0.02, uu + 0.006), V(ff + 0.018, r + w - 0.02, uu + 0.006), V(ff + 0.018, r + w - 0.02, uu + 0.012), V(ff + 0.018, r - w + 0.02, uu + 0.012)],
             "metal_dark", kind="raw")
    # Feed pipes from the back of the pod down the flank of the spine to the engine.
    pipe(smooth_path([V(0.640, 0.200, 0.410), V(0.560, 0.170, 0.372), V(0.420, 0.154, 0.365), V(0.280, 0.154, 0.375), V(0.215, 0.180, 0.445)], 3), 0.012, "metal_bare", n=8)
    for f in (0.50, 0.33):
        revolve((f, 0.156, 0.368), (1, 0, 0), [(-0.008, 0.017), (0.008, 0.017)], "metal_dark", n=8, kind="raw")
    return loft


def build_engines():
    """Under the saddle on each side: a finned engine with a bolted end cap, running back into a
    plated thruster pod with a petal nozzle. Above it a coolant bottle and its lines."""
    with placed((0.0, ENGINE_R, ENGINE_U)):
        axis = (1, 0, 0)
        # End cap, facing forward behind the rider's calf.
        revolve((0, 0, 0), axis, [(0.115, 0.060), (0.170, 0.060), (0.200, 0.046), (0.212, 0.024), (0.214, 0.0)],
                ["metal_bare", "metal_bare", "metal_bare", "metal_dark"], n=20)
        revolve((0, 0, 0), axis, [(0.128, 0.060), (0.128, 0.066), (0.150, 0.066), (0.150, 0.060)], "hull_accent", n=20, loop=True)
        for i in range(8):
            a = 2 * math.pi * i / 8
            fastener((0.1865, math.cos(a) * 0.050, math.sin(a) * 0.050), (0.5, math.cos(a) * 0.6, math.sin(a) * 0.6), radius=0.006, slot="metal_dark")
        # Cooling fins on a dark barrel.
        profile = [(-0.290, 0.050)]
        for i in range(15):
            x = -0.268 + i * 0.0255
            profile += [(x, 0.050), (x + 0.002, 0.072), (x + 0.012, 0.072), (x + 0.014, 0.050)]
        profile += [(0.120, 0.050)]
        revolve((0, 0, 0), axis, profile, "metal_dark", n=20, kind="raw")
        # Tie rods through the fins.
        for i in range(4):
            a = math.pi / 4 + math.pi * i / 2
            cyl((-0.285, math.cos(a) * 0.066, math.sin(a) * 0.066), (0.120, math.cos(a) * 0.066, math.sin(a) * 0.066), 0.0045, "metal_bare", n=6, kind="raw")

        # Thruster pod: collar cone, plated body with the accent band, dark tail.
        stations = [(-0.262, 0.074, 2.0), (-0.350, 0.128, 2.2), (-0.450, 0.139, 2.5), (-0.660, 0.141, 2.6), (-0.860, 0.134, 2.4), (-0.990, 0.118, 2.0)]
        rings = [super_ring(f, radius, radius, power) for f, radius, power in stations]
        loft_solid(rings, "armor_dark")
        loft = Loft(rings)
        rng = random.Random(31)

        def buried(p):         # the side of the pod that lies inside the tail spine
            return p[1] < 0.115 and p[2] > 0.50

        curved = dict(kind="curve", min_size=0.09, skip=buried)
        armor(loft, (0, 1, 0, 20), rng, "metal_dark", max_size=0.5, chamfers=0.0, details=0.0, bolts=0.0, heights=(0.008,), **curved)
        armor(loft, (1, 1.62, 0, 20), rng, "hull_secondary", max_size=0.30, chamfers=0.0, details=0.0, heights=(0.010,), **curved)
        for b in range(0, 20, 4):
            plate(loft, (1.64, 1.98, b, b + 4), "hull_accent", height=0.013, gap=0.003, kind="curve")
        armor(loft, (2, 4, 0, 20), rng, "hull_primary", max_size=0.26, vents=0.08, bolts=0.5, details=0.4, **curved)
        armor(loft, (4, 5, 0, 20), rng, "metal_dark", max_size=0.30, chamfers=0.0, details=0.0, heights=(0.008,), **curved)

        # Nozzle: bright shroud ring, twelve petals with their actuators, liner, glowing core, plug.
        revolve((0, 0, 0), axis, [(-0.965, 0.130), (-1.030, 0.128), (-1.046, 0.117), (-1.046, 0.105), (-0.965, 0.105)],
                ["metal_bare", "metal_bare", "metal_dark", "armor_dark", "armor_dark"], n=28, loop=True)
        e1, e2 = Vector((0, 1, 0)), Vector((0, 0, 1))
        petals = 12
        for i in range(petals):
            a0, a1 = 2 * math.pi * (i + 0.07) / petals, 2 * math.pi * (i + 0.93) / petals
            corners = []
            for f, radius in ((-1.030, 0.118), (NOZZLE_F, 0.100)):
                for a, rad in ((a0, radius), (a1, radius), (a1, radius - 0.007), (a0, radius - 0.007)):
                    corners.append(Vector((f, 0, 0)) + (e1 * math.cos(a) + e2 * math.sin(a)) * rad)
            hexa(corners, "metal_dark", kind="fine")
            if i % 2 == 0:
                am = (a0 + a1) / 2
                radial = e1 * math.cos(am) + e2 * math.sin(am)
                cyl(Vector((-1.020, 0, 0)) + radial * 0.134, Vector((-1.092, 0, 0)) + radial * 0.114, 0.0045, "metal_bare", n=6, kind="raw")
        revolve((0, 0, 0), axis, [(-1.000, 0.110), (NOZZLE_F + 0.004, 0.092), (NOZZLE_F + 0.004, 0.087), (-1.000, 0.100)], "armor_dark", n=24, loop=True, kind="raw")
        cyl((-0.985, 0, 0), (-1.040, 0, 0), 0.101, "engine_glow", n=24, kind="raw")
        revolve((0, 0, 0), axis, [(-1.040, 0.030), (-1.075, 0.026), (-1.120, 0.0)], "metal_dark", n=14)
        for i in range(6):
            a = 2 * math.pi * (i + 0.5) / 6
            radial = e1 * math.cos(a) + e2 * math.sin(a)
            bar(Vector((-1.045, 0, 0)) + radial * 0.026, Vector((-1.045, 0, 0)) + radial * 0.099, 0.004, 0.010, "metal_dark", up=(1, 0, 0), kind="raw")

    # A stabiliser fin on each pod, canted outward, with an accent tip (the ship's tail fins in small).
    cant = math.radians(32.0)
    with placed((0.0, ENGINE_R, ENGINE_U), forward=(1, 0, 0), up=(0.0, math.sin(cant), math.cos(cant))):
        prism([V(-0.50, -0.008, 0.115), V(-0.93, -0.008, 0.115), V(-1.055, -0.008, 0.290), V(-0.885, -0.008, 0.290)], (0, 0.016, 0), "hull_primary", kind="plate")
        prism([V(-0.885, -0.009, 0.293), V(-1.055, -0.009, 0.293), V(-1.080, -0.009, 0.330), V(-0.915, -0.009, 0.330)], (0, 0.018, 0), "hull_accent", kind="plate")
        box((-0.92, -0.016, 0.105), (-0.52, 0.016, 0.150), "hull_secondary", kind="plate")
        for f in (-0.86, -0.72, -0.58):
            for r in (-1, 1):
                fastener((f, r * 0.016, 0.128), (0, r, 0), radius=0.005)
        box((-0.80, -0.0095, 0.19), (-0.72, 0.0095, 0.20), "decal_dark", kind="raw")
        box((-0.82, -0.0095, 0.215), (-0.76, 0.0095, 0.222), "decal_dark", kind="raw")

    # Coolant bottle above the engine, clamped to the spine, with its lines.
    cyl((-0.215, 0.168, 0.640), (0.055, 0.168, 0.640), 0.027, "metal_bare", n=14)
    for f0, f1 in ((-0.235, -0.215), (0.055, 0.075)):
        revolve((0, 0.168, 0.640), (1, 0, 0), [(f0, 0.022 if f0 < -0.2 else 0.029), (lerp(f0, f1, 0.5), 0.029), (f1, 0.029 if f1 < 0 else 0.022)], "hull_accent", n=14)
    for f in (-0.15, -0.01):
        revolve((f, 0.168, 0.640), (1, 0, 0), [(-0.008, 0.030), (0.008, 0.030)], "metal_dark", n=14, kind="raw")
        box((f - 0.008, 0.125, 0.625), (f + 0.008, 0.160, 0.655), "metal_dark", kind="fine")
    hose([V(-0.235, 0.168, 0.640), V(-0.275, 0.175, 0.625), V(-0.300, 0.190, 0.590), V(-0.305, 0.200, 0.560)], 0.007)
    hose([V(0.075, 0.168, 0.640), V(0.110, 0.172, 0.625), V(0.135, 0.185, 0.590), V(0.140, 0.198, 0.566)], 0.006)
    hose([V(0.280, 0.140, 0.640), V(0.150, 0.146, 0.690), V(-0.100, 0.143, 0.700), V(-0.330, 0.150, 0.690), V(-0.400, 0.150, 0.640)], 0.0055)
    hose([V(0.260, 0.140, 0.600), V(0.150, 0.148, 0.672), V(-0.100, 0.145, 0.682), V(-0.300, 0.152, 0.670), V(-0.380, 0.150, 0.610)], 0.004, slot="metal_bare")
    for f in (0.12, -0.05, -0.28):
        box((f - 0.007, 0.134, 0.664), (f + 0.007, 0.156, 0.708), "metal_dark", kind="fine")

    for side in (-1, 1):
        NOZZLES.append({"name": "thruster_" + ("left" if side < 0 else "right"), "point": [NOZZLE_F, side * ENGINE_R, ENGINE_U],
                        "direction": [-1.0, 0.0, 0.0], "radius": NOZZLE_RADIUS})


def hover_pad(lo, hi, strips, name, both=True):
    """A repulsor pad looking down: a dark shoe with a bright rim and glowing strips let into its sole."""
    f0, r0, u0 = lo
    f1, r1, u1 = hi
    c = 0.025
    outline = [V(f0 + c, r0, u0), V(f1 - c, r0, u0), V(f1, r0 + c, u0), V(f1, r1 - c, u0), V(f1 - c, r1, u0), V(f0 + c, r1, u0), V(f0, r1 - c, u0), V(f0, r0 + c, u0)]
    prism(outline, (0, 0, u1 - u0), "metal_dark", kind="hard")
    inner = [V(f0 + c + 0.012, r0 + 0.012, u0 - 0.004), V(f1 - c - 0.012, r0 + 0.012, u0 - 0.004), V(f1 - 0.012, r0 + c + 0.012, u0 - 0.004),
             V(f1 - 0.012, r1 - c - 0.012, u0 - 0.004), V(f1 - c - 0.012, r1 - 0.012, u0 - 0.004), V(f0 + c + 0.012, r1 - 0.012, u0 - 0.004),
             V(f0 + 0.012, r1 - c - 0.012, u0 - 0.004), V(f0 + 0.012, r0 + c + 0.012, u0 - 0.004)]
    outer = [p + Vector((0, 0, 0.0)) for p in outline]
    ring_frame([Vector((p[0], p[1], u0 - 0.004)) for p in outer], inner, (0, 0, 0.008), "metal_bare", kind="fine")
    width = (r1 - r0 - 0.06) / strips
    for i in range(strips):
        ra = r0 + 0.03 + i * width + width * 0.2
        box((f0 + 0.045, ra, u0 - 0.0025), (f1 - 0.045, ra + width * 0.6, u0 + 0.004), "engine_glow", kind="raw")
    centre = world(((f0 + f1) / 2, (r0 + r1) / 2, u0))
    PADS.append({"name": name + ("_right" if both else ""), "point": [round(centre[0], 3), round(centre[1], 3), round(centre[2], 3)],
                 "size": [round(f1 - f0, 3), round(r1 - r0, 3)]})
    if both:
        PADS.append({"name": name + "_left", "point": [round(centre[0], 3), round(-centre[1], 3), round(centre[2], 3)], "size": [round(f1 - f0, 3), round(r1 - r0, 3)]})


def build_front_end():
    """Under the prow: the forward repulsor pod, and from its sides the two forward-swept
    outrigger blades. Each blade tip turns up into a steering vane, canted inward and swept back
    like the ship's tail fins, and is worked by a strut from the neck."""
    # (station f, half-width, half-height, squareness, centre u)
    stations = [(1.070, 0.060, 0.040, 2.4, 0.318), (1.16, 0.128, 0.074, 3.0, 0.300), (1.39, 0.150, 0.085, 3.4, 0.294),
                (1.60, 0.128, 0.074, 3.0, 0.300), (1.74, 0.050, 0.034, 2.4, 0.338)]
    rings = [super_ring(f, rr, ru, power, u=u) for f, rr, ru, power, u in stations]
    rng = random.Random(41)
    with mirrored(False):
        loft_solid(rings, "armor_dark")
        loft = Loft(rings)
        armor(loft, (0, 4, 0, 20), rng, "hull_secondary", max_size=0.26, min_size=0.08, kind="curve", chamfers=0.0, details=0.0, bolts=0.35,
              skip=lambda p: abs(p[1]) < 0.10 and (p[2] > 0.335 or (p[2] < 0.25 and 1.17 < p[0] < 1.61)))   # under the prow's keel, and where the pad sits
        hover_pad((1.185, -0.095, 0.190), (1.595, 0.095, 0.230), 4, "front", both=False)
        # A keel fin from the pod forward under the prow.
        prism([V(1.66, -0.007, 0.360), V(1.96, -0.007, spine_keel(1.96) + 0.006), V(1.84, -0.007, 0.300), V(1.70, -0.007, 0.290)], (0, 0.014, 0), "hull_secondary", kind="plate")

    # Outrigger blade.
    tip_r, tip_le, tip_te, tip_u = 0.488, 2.030, 1.790, 0.272
    sections = [blade_section(0.105, 1.600, 1.210, 0.302, 0.050), blade_section(0.300, 1.830, 1.500, 0.287, 0.040),
                blade_section(tip_r, tip_le, tip_te, tip_u, 0.028)]
    loft_solid(sections, "armor_dark")
    blade = Loft(sections)
    armor(blade, (0.28, 1.97, 1, 2), rng, "hull_primary", max_size=0.30, min_size=0.09, details=0.25)
    plate(blade, (0.28, 1.40, 2.05, 2.95), "hull_primary", height=0.012)
    plate(blade, (1.42, 1.64, 2.05, 2.95), "hull_accent", height=0.012)
    plate(blade, (1.66, 1.97, 2.05, 2.95), "hull_primary", height=0.012)
    plate(blade, (0.28, 1.97, 0, 1), "hull_secondary")
    armor(blade, (0.28, 1.97, 4, 7), rng, "hull_secondary", max_size=0.34, min_size=0.10, details=0.0, bolts=0.2)
    plate(blade, (0.28, 1.97, 7, 8), "metal_bare", height=0.006, gap=0.002)
    plate(blade, (0.28, 1.97, 3, 4), "metal_dark", height=0.005, gap=0.002)
    # Root pivot: a bolted trunnion where the blade meets the pod.
    cyl((1.40, 0.160, 0.248), (1.40, 0.160, 0.350), 0.040, "metal_dark", n=18)
    revolve((1.40, 0.160, 0.350), (0, 0, 1), [(0.0, 0.046), (0.006, 0.046), (0.009, 0.036), (0.009, 0.0)], "metal_bare", n=18)
    for i in range(6):
        a = 2 * math.pi * i / 6
        fastener((1.40 + math.cos(a) * 0.034, 0.160 + math.sin(a) * 0.034, 0.359), (0, 0, 1), radius=0.005)
    # Steering vane.
    cant = math.radians(12.0)
    with placed((0.0, tip_r + 0.002, tip_u), forward=(1, 0, 0), up=(0.0, -math.sin(cant), math.cos(cant))):
        t = 0.011
        prism([V(tip_le + 0.010, -t, -0.012), V(tip_te - 0.010, -t, -0.012), V(tip_te - 0.105, -t, 0.200), V(tip_te + 0.005, -t, 0.200)], (0, 2 * t, 0), "hull_primary", kind="plate")
        prism([V(tip_te + 0.004, -t - 0.001, 0.203), V(tip_te - 0.106, -t - 0.001, 0.203), V(tip_te - 0.122, -t - 0.001, 0.236), V(tip_te - 0.016, -t - 0.001, 0.236)],
              (0, 2 * t + 0.002, 0), "hull_accent", kind="plate")
        prism([V(tip_le - 0.040, -t, 0.0), V(tip_te + 0.030, -t, 0.0), V(tip_te + 0.005, -t, -0.085), V(tip_te + 0.090, -t, -0.085)], (0, 2 * t, 0), "hull_secondary", kind="plate")
        box((tip_te + 0.02, -t - 0.004, -0.016), (tip_le - 0.05, t + 0.004, 0.022), "metal_dark", kind="plate")
        for f in (tip_te + 0.05, (tip_te + tip_le) / 2 - 0.015, tip_le - 0.08):
            for side in (-1, 1):
                fastener((f, side * (t + 0.004), 0.003), (0, side, 0), radius=0.0045, slot="metal_bare")
        for side in (-1, 1):
            box((tip_te - 0.02, side * t, 0.085), (tip_te + 0.06, side * (t + 0.0012), 0.094), "decal_dark", kind="raw")
            box((tip_te - 0.03, side * t, 0.105), (tip_te + 0.03, side * (t + 0.0012), 0.112), "decal_dark", kind="raw")
        box((tip_le - 0.012, -0.009, -0.010), (tip_le + 0.016, 0.009, 0.008), "light_white", kind="raw")
    # Steering strut from the neck to the blade, and its brackets.
    neck_r = spine_at(1.20, 3)[0]
    box((1.170, neck_r - 0.03, 0.455), (1.225, neck_r + 0.014, 0.500), "metal_dark")
    strut(V(1.20, neck_r + 0.012, 0.472), V(1.60, 0.300, 0.322), radius=0.013)
    box((1.58, 0.285, 0.302), (1.62, 0.315, 0.322), "metal_dark", kind="fine")
    hose([V(1.19, neck_r, 0.50), V(1.24, neck_r + 0.02, 0.53), V(1.32, 0.105, 0.50), V(1.35, 0.085, 0.46)], 0.005)
    return loft


def build_rear_pads():
    """A repulsor pad under each thruster pod, on a pair of stub pylons."""
    hover_pad((-0.83, 0.105, 0.318), (-0.43, 0.295, 0.345), 3, "rear")
    for f in (-0.74, -0.52):
        box((f - 0.025, 0.150, 0.340), (f + 0.025, 0.250, 0.385), "metal_dark")


def build_footboards():
    """Where the soles rest: a ribbed board on two stays, with a heel plate and a toe stop."""
    f0, f1, r0, r1, top = 0.245, 0.600, 0.195, 0.340, PEG[2]
    box((f0, r0, top - 0.020), (f1, r1, top - 0.004), "metal_dark")
    for i in range(7):
        f = lerp(f0 + 0.03, f1 - 0.03, i / 6)
        box((f - 0.008, r0 + 0.012, top - 0.005), (f + 0.008, r1 - 0.012, top), "rubber", kind="fine")
    hexa([V(f1, r0, top - 0.020), V(f1, r1, top - 0.020), V(f1, r1, top - 0.004), V(f1, r0, top - 0.004),
          V(f1 + 0.030, r0 + 0.01, top + 0.016), V(f1 + 0.030, r1 - 0.01, top + 0.016), V(f1 + 0.024, r1 - 0.01, top + 0.030), V(f1 + 0.024, r0 + 0.01, top + 0.030)], "metal_dark")
    box((f0 + 0.02, r1, top - 0.020), (f1 - 0.02, r1 + 0.004, top - 0.006), "hazard", kind="raw")
    for f in (0.31, 0.53):
        bar(V(f, 0.112, 0.318), V(f, r0 + 0.012, top - 0.013), 0.026, 0.018, "metal_bare")
        fastener((f, 0.225, top - 0.004), (0, 0, 1), radius=0.006, slot="metal_bare")
    # Heel plate between the boot and the engine's end cap.
    prism([V(0.219, 0.190, top - 0.016), V(0.243, 0.190, top - 0.016), V(0.243, 0.190, top + 0.105), V(0.219, 0.190, top + 0.075)], (0, 0.145, 0), "metal_bare", kind="fine")


def build_skids():
    """Two fold-down landing skids, modelled down: a sled shoe each side (the ship's gear feet in
    small) on two trailing legs, with an actuator to fold it. The bike rests on their soles at U = 0."""
    r, half = 0.250, 0.036
    f0, f1 = -0.360, 0.560
    box((f0, r - half, 0.018), (f1, r + half, 0.036), "metal_dark")
    for way, end, reach, lift in ((1, f1, 0.085, 0.060), (-1, f0, 0.070, 0.048)):          # toe, then heel
        hexa([V(end, r - half, 0.018), V(end, r + half, 0.018), V(end, r + half, 0.036), V(end, r - half, 0.036),
              V(end + way * reach, r - half + 0.008, 0.018 + lift), V(end + way * reach, r + half - 0.008, 0.018 + lift),
              V(end + way * (reach - 0.008), r + half - 0.008, 0.034 + lift), V(end + way * (reach - 0.008), r - half + 0.008, 0.034 + lift)], "metal_dark")
    box((f0 + 0.015, r - half + 0.006, 0.0), (f1 - 0.015, r + half - 0.006, 0.020), "rubber", kind="fine")
    box((f0 + 0.05, r - 0.008, 0.036), (f1 - 0.05, r + 0.008, 0.050), "metal_dark", kind="fine")
    box((f1 - 0.085, r - half + 0.004, 0.036), (f1 - 0.010, r + half - 0.004, 0.0372), "hazard", kind="raw")
    box((f0 + 0.010, r - half + 0.004, 0.036), (f0 + 0.070, r + half - 0.004, 0.0372), "hazard", kind="raw")
    for f in (f0 + 0.12, -0.05, 0.25, f1 - 0.14):
        fastener((f, r + half, 0.027), (0, 1, 0), radius=0.005, slot="metal_bare")
    for f in (0.47, -0.25):
        top = spine_keel(f) + 0.012
        hinge, foot = V(f, 0.100, top - 0.028), V(f, r - 0.012, 0.058)
        # Hinge lug on the belly, the leg, the clevis on the shoe, and the actuator that folds the leg.
        box((f - 0.034, 0.074, top - 0.052), (f + 0.034, 0.126, top + 0.03), "metal_dark")
        cyl((f - 0.042, 0.100, top - 0.028), (f + 0.042, 0.100, top - 0.028), 0.012, "metal_bare", n=10)
        bar(hinge, foot, 0.044, 0.020, "hull_secondary", up=(1, 0, 0))
        box((f - 0.030, r - 0.030, 0.036), (f + 0.030, r + 0.006, 0.074), "metal_dark")
        cyl((f - 0.036, r - 0.012, 0.058), (f + 0.036, r - 0.012, 0.058), 0.010, "metal_bare", n=10)
        strut(V(f - 0.115, 0.092, top - 0.020), mix(hinge, foot, 0.62) + Vector((-0.014, 0, 0.012)), radius=0.009, split=0.6, n=10)
        box((f - 0.140, 0.072, top - 0.040), (f - 0.092, 0.112, top + 0.03), "metal_dark", kind="fine")


def build_tail():
    """Behind the saddle: a cargo rack on the tail spine with a strapped case on it, and the tail lamp."""
    # Rack: a tube frame on four posts, slats across it.
    u = 0.878
    pipe([V(-0.500, 0.0, u), V(-0.500, 0.120, u), V(-0.530, 0.150, u), V(-1.000, 0.150, u), V(-1.030, 0.120, u), V(-1.030, 0.0, u)], 0.009, "metal_bare", n=8)
    for f in (-0.56, -0.92):
        cyl((f, 0.085, spine_top(f) - 0.03), (f, 0.148, u), 0.007, "metal_bare", n=8)
        ball((f, 0.148, u), 0.012, "metal_dark", n=8)
    with mirrored(False):
        for f in (-0.60, -0.72, -0.84, -0.96):
            box((f - 0.014, -0.150, u - 0.004), (f + 0.014, 0.150, u + 0.005), "metal_dark", kind="fine")
        # The case: eight-sided, lid seam, latches, two straps, a hazard label.
        case = chamfer_ring(-0.585, 0.0, 0.960, 0.130, 0.075, 0.026)
        prism(case, (-0.36, 0, 0), "hull_secondary")
        ring_frame(chamfer_ring(-0.583, 0.0, 0.960, 0.132, 0.077, 0.027), chamfer_ring(-0.583, 0.0, 0.960, 0.120, 0.065, 0.021), (-0.012, 0, 0), "metal_dark", kind="fine")
        ring_frame(chamfer_ring(-0.935, 0.0, 0.960, 0.132, 0.077, 0.027), chamfer_ring(-0.935, 0.0, 0.960, 0.120, 0.065, 0.021), (-0.012, 0, 0), "metal_dark", kind="fine")
        for f in (-0.67, -0.86):
            ring_frame(chamfer_ring(f, 0.0, 0.958, 0.1335, 0.0805, 0.028), chamfer_ring(f, 0.0, 0.958, 0.125, 0.07, 0.022), (-0.032, 0, 0), "rubber", kind="fine")
            box((f - 0.040, -0.022, 1.036), (f + 0.008, 0.022, 1.046), "metal_bare", kind="fine")
        box((-0.800, -0.060, 1.035), (-0.730, 0.060, 1.0362), "hazard", kind="raw")
        box((-0.790, -0.040, 1.0362), (-0.740, 0.040, 1.0376), "decal_dark", kind="raw")
        for r in (-1, 1):
            box((-0.790, r * 0.130, 0.975), (-0.740, r * 0.138, 1.000), "metal_bare", kind="fine")
        pipe([V(-0.957, -0.045, 0.972), V(-0.975, -0.038, 0.972), V(-0.975, 0.038, 0.972), V(-0.957, 0.045, 0.972)], 0.0045, "metal_bare", n=6)
        box((-0.9475, -0.050, 0.918), (-0.945, 0.050, 0.946), "hazard", kind="raw")
        for i, length in enumerate((0.07, 0.045)):
            box((-0.949, -0.040, 0.923 + i * 0.010), (-0.9475, -0.040 + length, 0.929 + i * 0.010), "decal_dark", kind="raw")
        # Tail lamp in a dark housing at the very end of the spine.
        box((-1.100, -0.060, 0.725), (-1.060, 0.060, 0.790), "metal_dark")
        box((-1.104, -0.050, 0.740), (-1.100, 0.050, 0.775), "light_red", kind="raw")
        # A whip aerial on the left of the tail (the ship carries one on its fin).
        base = V(-1.000, -0.085, spine_at(-1.0, 4)[1] + 0.005)
        cyl(base + Vector((0, 0, -0.02)), base + Vector((-0.004, 0, 0.030)), 0.011, "metal_dark", n=10)
        revolve(base + Vector((-0.004, 0, 0.030)), (-0.12, 0, 1), [(0.0, 0.007), (0.020, 0.005), (0.024, 0.0035)], "metal_bare", n=8)
        pipe([base + Vector((-0.006, 0, 0.050)), base + Vector((-0.030, 0, 0.250)), base + Vector((-0.062, 0, 0.405))], 0.0028, "metal_dark", n=5, kind="raw")
    LIGHTS.append({"kind": "tail", "point": [-1.104, 0.0, 0.757], "direction": [-1.0, 0.0, 0.0]})
    for side in (-1, 1):
        LIGHTS.append({"kind": "marker", "point": [2.046, side * 0.49, 0.272], "direction": [1.0, 0.0, 0.0]})


def build_bike():
    build_spine()
    build_saddle()
    build_dash()
    build_cheeks()
    build_engines()
    build_front_end()
    build_rear_pads()
    build_footboards()
    build_skids()
    build_tail()


# ----------------------------------------------------------------------------------------------
# Previews.
# ----------------------------------------------------------------------------------------------

def render_previews(out_dir, views, rider, pose):
    scene = bpy.context.scene
    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -0.002))
    bm.to_mesh(ground_mesh)
    bm.free()
    ground_material = bpy.data.materials.new("preview_ground")
    ground_material.diffuse_color = (0.36, 0.37, 0.39, 1.0)
    ground_mesh.materials.append(ground_material)
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)

    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.55, 0.62, 0.72)
    scene.world = world_data
    camera_data = bpy.data.cameras.new("Camera")
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.cavity_ridge_factor = 1.2
    shading.cavity_valley_factor = 1.4
    shading.curvature_ridge_factor = 1.2
    shading.curvature_valley_factor = 1.2
    shading.show_specular_highlight = True
    shading.show_object_outline = False
    scene.display.light_direction = (0.35, 0.45, 0.82)
    scene.display.shadow_focus = 0.6
    scene.display.render_aa = "8"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.view_settings.view_transform = "Standard"

    eye = tuple(pose["eye"])
    all_views = {
        # name: (camera position, look-at point, lens in mm, shadows)
        "front": ((4.3, 2.7, 1.55), (0.45, 0.0, 0.52), 50, True),
        "rear": ((-3.9, 2.5, 1.45), (0.30, 0.0, 0.52), 50, True),
        "side": ((0.50, 9.0, 0.62), (0.50, 0.0, 0.62), 85, True),
        "top": ((0.50, 0.0, 9.0), (0.50, 0.0, 0.0), 85, True),
        "front_on": ((7.0, 0.0, 0.75), (0.0, 0.0, 0.62), 110, True),
        "rear_on": ((-7.0, 0.0, 0.85), (0.0, 0.0, 0.62), 110, True),
        "front_low": ((3.6, -1.9, 0.45), (0.6, 0.0, 0.55), 40, True),
        "rider_eye": (eye, (eye[0] + 1.0, 0.0, eye[2] - 0.72), 16, False),
        "dash": ((0.05, 0.42, 1.52), (0.80, 0.0, 1.00), 35, False),
        "engine": ((-1.55, 1.45, 0.95), (-0.45, 0.10, 0.50), 50, True),
        "engine_side": ((-0.25, 1.9, 0.62), (-0.25, 0.0, 0.52), 50, True),
        "prow": ((2.75, 1.25, 0.95), (1.35, 0.0, 0.42), 50, True),
        "under": ((1.7, 1.5, -0.75), (0.25, 0.0, 0.32), 35, False),
        "wear": ((4.3, 2.7, 1.55), (0.45, 0.0, 0.52), 50, False),
        "rider": ((4.3, 2.9, 1.75), (0.35, 0.0, 0.80), 45, True),
        "rider_side": ((0.50, 9.0, 0.85), (0.50, 0.0, 0.85), 85, True),
        "rider_rear": ((-3.9, 2.6, 1.7), (0.25, 0.0, 0.80), 45, True),
        "rider_front": ((7.0, 0.0, 0.95), (0.0, 0.0, 0.85), 100, True),
        "rider_top": ((0.50, 0.0, 9.0), (0.50, 0.0, 0.0), 85, True),
    }
    for name, (position, target, lens, shadows) in all_views.items():
        if views is not None and name not in views:
            continue
        camera.location = to_blender(position)
        if name.endswith("top"):
            camera.rotation_euler = (0.0, 0.0, math.radians(90.0))      # straight down, prow to the left
        else:
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        camera_data.clip_start = 0.02
        camera_data.clip_end = 200.0
        shading.show_shadows = shadows
        shading.shadow_intensity = 0.4
        behind = position[0] < -1.0
        scene.display.light_direction = (-0.45, 0.70, 0.45) if behind else (0.35, 0.45, 0.82)
        shading.color_type = "VERTEX" if name.startswith("wear") else "MATERIAL"
        rider.hide_render = not (name.startswith("rider") and name != "rider_eye")
        ground.hide_render = name == "under"
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ground)


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

def point(p):
    return {"f": round(p[0], 3), "r": round(p[1], 3), "u": round(p[2], 3)}


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    views = None
    if "--views" in arguments:
        chosen = arguments[arguments.index("--views") + 1]
        views = [] if chosen == "none" else chosen.split(",")
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pose = rider_pose()
    build_bike()
    bike = finish_buckets(NAME)
    # Parked, the bike stands on its skids: put the lowest point exactly on U = 0.
    lowest = min(v.co.z for v in bike.data.vertices)
    if abs(lowest) > 1e-6:
        if abs(lowest) > 0.002:
            raise RuntimeError(f"the skids should reach U = 0 but the lowest point is at {lowest:.4f}")
        for v in bike.data.vertices:
            v.co.z -= lowest
    box_project_uvs(bike.data)
    wear = bake_wear(bike, rays="--no-wear" not in arguments)
    bike.data.calc_loop_triangles()
    triangles = len(bike.data.loop_triangles)
    materials = [slot.name for slot in bike.material_slots]
    if "rider_standin" in materials:
        raise RuntimeError("the rider stand-in's material has got onto the bike")
    print(f"BUILT {triangles} triangles, {len(bike.data.vertices)} vertices in {time.time() - started:.1f} s; wear per face corner {wear}")

    clearance = check_rider(bike, pose)
    print("RIDER " + json.dumps({"knee_deg": round(pose["knee_angle"], 1), "elbow_deg": round(pose["elbow_angle"], 1), "clearance_m": clearance}))

    corners = [Vector(c) for c in bike.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    print(f"SIZE length {hi[1] - lo[1]:.3f}, width {hi[0] - lo[0]:.3f}, height {hi[2] - lo[2]:.3f}")
    if "--no-export" not in arguments:
        bpy.ops.object.select_all(action="DESELECT")
        bike.select_set(True)
        bpy.context.view_layer.objects.active = bike
        bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, "bike.glb"), export_format="GLB", use_selection=True,
                                  export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                                  export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                                  export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
        strip_block_letters.finish(os.path.join(out_dir, "bike.glb"))
        mirror = lambda p: Vector((p[0], -p[1], p[2]))
        HEADLIGHT = next(light for light in LIGHTS if light["kind"] == "headlight")
        report = {
            "name": NAME,
            "triangles": triangles,
            "vertices": len(bike.data.vertices),
            "materials": materials,
            "comment": "Bike space, metres: f forward, r right, u up. The origin is on the ground under the middle of the saddle; "
                       "parked on its skids the lowest point is u = 0. Exported exactly as the ship is (Blender (-r, -f, u), glb, Y up), "
                       "so the ship's importer turns it the same way.",
            "length": round(hi[1] - lo[1], 3), "width": round(hi[0] - lo[0], 3), "height": round(hi[2] - lo[2], 3),
            "bounds": {"f": [round(-hi[1], 3), round(-lo[1], 3)], "r": [round(-hi[0], 3), round(-lo[0], 3)], "u": [round(lo[2], 3), round(hi[2], 3)]},
            "seat": point((HIP[0], 0.0, SEAT_U)),
            "seat_note": "top of the saddle under the rider's pelvis; the hip joints sit %.2f above it" % (HIP[2] - SEAT_U),
            "grip_right": point(GRIP), "grip_left": point(mirror(GRIP)),
            "grip_axis_right": [round(c, 3) for c in Vector((-0.24, 1.0, -0.10)).normalized()],
            "grip_note": "centres of the rubber grips (12 cm long, 2 cm radius); each grip's axis runs outward, a little back and down",
            "peg_right": point(PEG), "peg_left": point(mirror(PEG)),
            "peg_note": "top of each footboard under the arch of the boot; the boards run f 0.245 to 0.600, r 0.195 to 0.340",
            "rider_eye": point(pose["eye"]),
            "rider_lean_deg": LEAN,
            "rider_pose": {"hip_right": point(pose["hip"]), "knee_right": point(pose["knee"]), "ankle_right": point(pose["ankle"]),
                           "shoulder_right": point(pose["shoulder"]), "elbow_right": point(pose["elbow"]), "wrist_right": point(pose["wrist"]),
                           "chest": point(pose["chest"]), "head": point(pose["head"]),
                           "knee_angle_deg": round(pose["knee_angle"], 1), "elbow_angle_deg": round(pose["elbow_angle"], 1),
                           "note": "the stand-in used for the previews and the clearance check; left side is the mirror image (r negated)"},
            "rider_clearance_m": clearance,
            "headlight": {"point": point(HEADLIGHT["point"]), "direction": HEADLIGHT["direction"], "lenses": HEADLIGHT["lenses"],
                          "note": "twin lenses in the lamp pod on the face under the windscreen; aim a spotlight from this point"},
            "lights": LIGHTS,
            "thrusters": NOZZLES,
            "hover_pads": PADS,
            "hover_pads_note": "each pad looks straight down; point is the middle of its sole; glowing strips use the engine_glow slot",
            "skid_height": 0.0,
            "skid_note": "the two landing skids are part of the one mesh, modelled down; rubber soles on u = 0, f -0.345..0.545, centred on r = +/-0.25",
            "hover_height_suggested": HOVER,
            "hover_note": "height of the origin above the ground in flight; the belly is then %.2f up and the saddle %.2f" % (HOVER + 0.205, HOVER + SEAT_U),
            "mount_side": {"side": "left", "stand": point((0.05, -0.70, 0.0)), "faces": [0.0, 1.0, 0.0],
                           "note": "the rider stands here facing the bike and swings the right leg over the saddle"},
            "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices and underside grime", **wear},
            "uv": "box projection, 1 UV unit = 1 metre",
            "integration": [
                "Every material slot is one of the ship's (SHIP_SURFACES in build_content.py), so the ship's materials can be assigned by slot name.",
                "glass is the small windscreen: thin, closed, meant for the ship's two-sided translucent glass material.",
                "engine_glow is used for the two thruster cores and for thin strips in the three hover pads.",
                "The bike is one rigid mesh: handlebars, outrigger blades, steering vanes and skids do not move.",
                "For simple collision use the bounds given above.",
            ],
        }
        with open(os.path.join(out_dir, "report.json"), "w") as handle:
            json.dump(report, handle, indent=2)
        print("REPORT " + json.dumps(report))

    build_rider(pose)
    rider = finish_buckets("rider_standin")
    if views is None or views:
        render_previews(out_dir, views, rider, pose)
    bpy.data.objects.remove(rider)
    print(f"DONE in {time.time() - started:.1f} s")


main()
