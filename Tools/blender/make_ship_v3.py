"""Builds the second ship, a twin-boom VTOL dropship, from code with headless Blender.
Nothing is hand-modelled. (Third pass: a low, raked canopy in three big panes that follows the
hull's own section, a drooped nose that ends in a blunt sensor cap (no point, no probes), and a
tidier cockpit, gear and intakes.)

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_ship_v3.py -- out_dir [options]

    options:  --views front,rear      render only these previews (default: all of them; "none" for none)
              --no-export             skip ship.glb and report.json (quick look while iterating)
              --no-wear               skip the slow Wear colour bake (quick look while iterating)

Writes ship.glb, report.json and preview_*.png into out_dir.

How the ship is put together
----------------------------
* Ship space, in metres: F forward (toward the nose), R right, U up. The cabin floor is U = 0, the
  origin is the middle of the cabin floor, and the ground the landing gear stands on is U = -GEAR.
  In Blender the nose points along -Y and up is +Z: ship (f, r, u) is Blender (-r, -f, u).
* The fuselage is one real shell: an outer skin and an inner skin joined round every opening (the
  canopy, the cabin windows and the rear door), with glass filling the windows. The canopy is one
  opening: a wrap-round windscreen from the nose to a single bow frame, and a quarter window
  behind the bow on each side. Its glass follows the hull's section with the corners rounded off,
  and its frames are hull plating: bands that stand on the skin round the opening, overhang the
  edge of the glass, and carry a dark seal strip between plating and glass. Everything
  else is closed solids laid on or in that shell: armour plates that stand proud of the skin with
  dark gaps between them, engine nacelles, tail booms, landing gear, seats, consoles and so on.
* Almost everything is built for the right-hand side only and mirrored across R = 0.
* Parts are collected in "buckets" by how their edges should be finished (bevel width, how sharp
  an edge must be before it is bevelled). Each bucket is bevelled and given weighted normals in
  one go, then all buckets are joined into the one mesh that is exported.
* Material slots are named for what they are. Unreal gives each a tiling material, so the mesh
  also carries a box-projected UV map (1 UV unit = 1 metre) and a vertex colour layer "Wear"
  (red = exposed edges where paint chips, green = crevices and underside grime).
* The three flight displays on the instrument binnacle are the exception: each is one flat
  rectangle with a material slot of its own (display_left, display_centre, display_right), no
  Wear, and a UV map that runs 0 to 1 across it, so the game can draw a live picture on it.
  report.json says where each one is (see DISPLAY_SPECS and build_binnacle).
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

NAME = "ship_wyvern"
GEAR = 1.50                    # cabin floor height above the ground when landed
SEAT_F = 5.10                  # the pilot sits on the centreline, this far forward
SEAT_RISE = 0.09               # the pilot's seat stands on a low plinth
EYE = (SEAT_F - 0.10, 0.0, 1.37)
RAMP_HINGE_F = -3.60           # the back edge of the cabin floor
RAMP_RUN = 4.70                # how far aft the ramp reaches
RAMP_HALF = 1.55               # half the width of the ramp deck: the cabin floor's, so that shut it fills the doorway
BULKHEAD_F = 3.00              # wall between cabin and cockpit
DOOR_HALF = 0.52               # half the width of the doorway in that wall
DOOR_TOP = 2.06
NAC_R, NAC_U, NAC_F = 5.60, 1.82, -0.30   # where each engine nacelle pivots
BOOM_R = 2.40                  # tail booms run aft along this line

# Material slots, in the order they appear on the mesh, with the colour used in the previews.
SLOT_COLOURS = {
    "hull_primary": (0.60, 0.62, 0.62), "hull_secondary": (0.19, 0.23, 0.27), "hull_accent": (0.85, 0.30, 0.04),
    "armor_dark": (0.055, 0.06, 0.065), "metal_bare": (0.48, 0.48, 0.50), "metal_dark": (0.12, 0.12, 0.13),
    "glass": (0.10, 0.22, 0.26), "interior_panel": (0.42, 0.44, 0.45), "interior_dark": (0.10, 0.105, 0.115),
    "floor_grate": (0.16, 0.165, 0.17), "seat_fabric": (0.09, 0.10, 0.13), "screen": (0.05, 0.75, 0.85),
    "light_white": (1.0, 0.96, 0.86), "light_red": (1.0, 0.08, 0.05), "light_green": (0.1, 1.0, 0.25),
    "engine_glow": (0.35, 0.75, 1.0), "hazard": (0.92, 0.72, 0.05), "decal_dark": (0.03, 0.03, 0.035),
    "rubber": (0.025, 0.025, 0.028),
    # The three flight displays on the instrument binnacle: one slot each, so the game can draw on them.
    "display_left": (0.04, 0.42, 0.50), "display_centre": (0.04, 0.42, 0.50), "display_right": (0.04, 0.42, 0.50),
}
SLOTS = list(SLOT_COLOURS)

# How each bucket's edges are finished: bevel width in metres, bevel segments, and the angle (in
# degrees) an edge must turn through before it is bevelled and shaded as a hard edge.
KINDS = {
    "shell": (0.014, 2, 14.0),   # the fuselage shell, canopy frames included
    "plate": (0.009, 1, 14.0),   # faceted armour plates
    "curve": (0.008, 1, 32.0),   # plates and bodies that wrap round curved forms
    "hard": (0.008, 1, 24.0),    # boxes, brackets, frames
    "round": (0.005, 1, 32.0),   # turned parts: struts, nozzles, pipes
    "fine": (0.0025, 1, 30.0),   # small fittings
    "soft": (0.018, 2, 24.0),    # cushions
    "raw": (0.0, 0, 30.0),       # no bevel: glass, screens, decals, tiny fasteners, hidden cores
}


# ----------------------------------------------------------------------------------------------
# Small maths helpers. All points are in ship space (f, r, u) until the moment they become vertices.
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
    matrix = Matrix.Identity(4)   # where the part being built sits in the ship
    mirror = True                 # whether the part is copied to the left-hand side
    group = ""                    # "dash" while the instrument binnacle is built (see `grouped`)
    part = ""                     # the moving part being built, if any (see `moving`)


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


class grouped:
    """`with grouped("dash"):` marks the parts built inside it. Their faces carry the number 1 in
    the face attribute "dash" until the checks have run, so the view check can tell what the
    binnacle hides from what the hull hides anyway."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.saved = Context.group
        Context.group = self.name

    def __exit__(self, *exc):
        Context.group = self.saved


class moving:
    """`with moving("ramp_inner"):` marks the parts built inside it as one of the ship's moving parts
    (the ramp's leaves, the landing gear and its doors). They are built where they stand with the ship
    landed and the ramp down, given the hull's wear with everything else, and then cut out into a mesh
    of their own (part_<name>.glb) that the game turns and slides; how each moves is in PART_MOTIONS and
    the report. A name with "{side}" in it is a part built in pairs: each copy becomes its own part,
    "_r" on the right and "_l" on the left."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.saved = Context.part
        Context.part = self.name

    def __exit__(self, *exc):
        Context.part = self.saved


def world(p):
    """A local point as a ship-space point."""
    return Context.matrix @ Vector(p)


# ----------------------------------------------------------------------------------------------
# Buckets and the basic solids.
# ----------------------------------------------------------------------------------------------

BUCKETS = {}
PART_NAMES = {}       # moving part -> the number its faces carry in the face attribute "part"


def bucket(kind):
    key = (kind, Context.mirror, Context.group, Context.part)
    if key not in BUCKETS:
        BUCKETS[key] = bmesh.new()
    return BUCKETS[key]


def emit(kind, points, faces, slot):
    """Adds one closed solid: points (local ship space) and faces as lists of point numbers.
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
    a radius of 0 closes the end to a point. With loop=True the profile is a closed outline (a
    ring-shaped solid such as an intake lip). `slot` may be one name per profile segment."""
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


def ball(centre, radius, slot, n=20, kind="round", squash=1.0, axis=(0.0, 0.0, 1.0)):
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


# ----------------------------------------------------------------------------------------------
# Lofted surfaces and the armour plates laid on them.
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
        self.towards = Vector(towards) if towards else None   # if given, "outward" is whichever side faces this way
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


def plate(loft, rect, slot, height=0.03, gap=0.012, sink=0.02, kind="plate", chamfer=None, lift=0.0):
    """One armour plate on a loft: the patch `rect` = (a0, a1, b0, b1), pulled in by `gap` on every
    side, standing `height` proud of the surface and sunk a little into it so nothing shows
    beneath. `chamfer` cuts corners off a single-facet plate: {corner number: metres}."""
    a0, a1, b0, b1 = rect
    a_values, b_values = grid_values(a0, a1), grid_values(b0, b1)
    if kind == "curve":
        # Plates on curved forms get an extra row of vertices 5 cm in from each edge, so the Wear
        # colours can tell the rim of the plate from its middle.
        size_a, size_b = loft.size(rect)
        if size_a > 0.25:
            da = 0.05 / size_a * (a1 - a0)
            a_values = sorted(set(a_values + [a0 + da, a1 - da]))
        if size_b > 0.25:
            db = 0.05 / size_b * (b1 - b0)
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


def fastener(point, normal, radius=0.012, slot="metal_dark"):
    """A bolt head: a tiny six-sided stud."""
    revolve(point, normal, [(-0.004, radius), (0.006, radius), (0.008, radius * 0.7)], slot, n=6, kind="raw")


def slats(loft, rect, slot="metal_dark", count=6, height=0.03, along_a=True, back="armor_dark", frame=None):
    """A grille: a sunk back plate with raised slats across it (and a frame round it if asked)."""
    a0, a1, b0, b1 = rect
    plate(loft, rect, back, height=0.004, gap=0.006)
    for i in range(count):
        t0, t1 = (i + 0.2) / count, (i + 0.75) / count
        if along_a:
            plate(loft, (a0, a1, lerp(b0, b1, t0), lerp(b0, b1, t1)), slot, height=height, gap=0.02, sink=0.0, kind="hard")
        else:
            plate(loft, (lerp(a0, a1, t0), lerp(a0, a1, t1), b0, b1), slot, height=height, gap=0.02, sink=0.0, kind="hard")


def surface_detail(rng, slot, size):
    """A small fitting on an armour plate, built in a local frame whose U points out of the plate:
    an access hatch, a row of vent slots, a recessed grab handle or a stencilled label."""
    choice = rng.random()
    if choice < 0.30 and size > 0.5:
        w, h = rng.choice(((0.30, 0.20), (0.24, 0.24), (0.38, 0.16)))
        box((-w / 2, -h / 2, -0.01), (w / 2, h / 2, 0.011), slot, kind="plate")
        for f in (-w / 2 + 0.03, w / 2 - 0.03):
            for r in (-h / 2 + 0.03, h / 2 - 0.03):
                fastener((f, r, 0.011), (0, 0, 1), radius=0.008)
        box((-w / 2 + 0.07, -0.012, 0.011), (w / 2 - 0.10, 0.012, 0.0125), "decal_dark", kind="raw")
    elif choice < 0.55:
        count = rng.choice((3, 4, 5))
        for i in range(count):
            f = (i - (count - 1) / 2) * 0.045
            box((f - 0.012, -0.09, -0.01), (f + 0.012, 0.09, 0.0015), "armor_dark", kind="raw")
    elif choice < 0.72:
        box((-0.11, -0.045, -0.01), (0.11, 0.045, 0.002), "armor_dark", kind="raw")
        pipe([V(-0.08, 0, 0.0), V(-0.07, 0, 0.022), V(0.07, 0, 0.022), V(0.08, 0, 0.0)], 0.008, "metal_bare", n=6, kind="raw")
    else:
        for i, length in enumerate((0.16, 0.10, 0.13)[:rng.choice((2, 3))]):
            box((-0.08, -0.03 + i * 0.028, -0.01), (-0.08 + length, -0.03 + i * 0.028 + 0.014, 0.0012), "decal_dark", kind="raw")


def armor(loft, rect, rng, slot, max_size=1.3, min_size=0.4, heights=(0.022, 0.03, 0.03, 0.045), gap=0.012,
          kind="plate", skip=None, vents=0.0, chamfers=0.25, bolts=0.3, vent_slot="metal_dark", seen=None, details=0.3, pattern=None):
    """Covers a patch of a loft with armour plates of varied size and height. `slot` is a material
    name or a function of (middle point, outward normal, rng). `skip(point)` leaves a plate out
    (where another part covers the hull); `vents` is the share of small panels that become
    grilles; `seen(point)` limits bolts to plates somebody can actually get close to.
    `pattern` = (another loft, the patch on it): the cuts between plates are worked out on that
    loft instead and the plates then laid on this one (the two patches' edges matching up)."""
    panels = []
    if pattern:
        cut_on, cut_rect = pattern
        panelize(cut_on, cut_rect, rng, max_size, min_size, panels)
        edge_a, edge_b = dict(zip(cut_rect[:2], rect[:2])), dict(zip(cut_rect[2:], rect[2:]))
        panels = [(edge_a.get(a0, a0), edge_a.get(a1, a1), edge_b.get(b0, b0), edge_b.get(b1, b1)) for a0, a1, b0, b1 in panels]
    else:
        panelize(loft, rect, rng, max_size, min_size, panels)
    for panel in panels:
        a0, a1, b0, b1 = panel
        am, bm_ = (a0 + a1) / 2, (b0 + b1) / 2
        middle, normal = loft.point(am, bm_), loft.normal(am, bm_, panel).normalized()
        roll = [rng.random() for _ in range(9)]   # always drawn, so skipping never shifts the pattern
        if skip and skip(Context.matrix @ middle):
            continue
        size_a, size_b = loft.size(panel)
        if roll[0] < vents and max(size_a, size_b) < max_size * 0.8 and min(size_a, size_b) > 0.25:
            slats(loft, panel, slot=vent_slot, count=max(3, int(min(size_a, size_b) / 0.09)), along_a=size_a >= size_b)
            continue
        name = slot if isinstance(slot, str) else slot(Context.matrix @ middle, normal, rng)
        height = heights[int(roll[1] * len(heights))]
        cut = None
        if roll[2] < chamfers and min(size_a, size_b) > 0.3:
            cut = {int(roll[3] * 4): min(size_a, size_b) * (0.18 + 0.2 * roll[4])}
        plate(loft, panel, name, height=height, gap=gap, kind=kind, chamfer=cut)
        if roll[5] < bolts and min(size_a, size_b) > 0.3 and (seen is None or seen(Context.matrix @ middle)):
            inset_a, inset_b = 0.07 / max(size_a, 1e-3) * (a1 - a0), 0.07 / max(size_b, 1e-3) * (b1 - b0)
            for a in (a0 + inset_a, a1 - inset_a):
                for b in (b0 + inset_b, b1 - inset_b):
                    fastener(loft.point(a, b) + loft.normal(a, b, panel) * height, loft.normal(a, b, panel).normalized())
        if roll[6] < details and min(size_a, size_b) > 0.42:
            a, b = lerp(a0, a1, 0.3 + 0.4 * roll[7]), lerp(b0, b1, 0.3 + 0.4 * roll[8])
            if abs(a - round(a)) > 0.12 / max(size_a / (a1 - a0), 1e-3) and abs(b - round(b)) > 0.12 / max(size_b / (b1 - b0), 1e-3):
                along = loft.point(min(a + 0.05, loft.stations - 1.0), b) - loft.point(max(a - 0.05, 0.0), b)
                n = loft.normal(a, b, panel).normalized()
                with placed(loft.point(a, b) + loft.normal(a, b, panel) * height, forward=along - n * along.dot(n), up=n):
                    surface_detail(random.Random(int(roll[7] * 1e6)), name, min(size_a, size_b))


def chamfer_ring(f, r, u, half_w, half_h, cut):
    """A rectangle with its corners cut off, in the R-U plane at station f: 8 points."""
    c = min(cut, half_w * 0.9, half_h * 0.9)
    return [V(f, r + x, u + y) for x, y in ((half_w - c, -half_h), (half_w, -half_h + c), (half_w, half_h - c), (half_w - c, half_h),
                                            (-half_w + c, half_h), (-half_w, half_h - c), (-half_w, -half_h + c), (-half_w + c, -half_h))]


def super_ring(f, radius_r, radius_u, power, count=32, r=0.0, u=0.0):
    """A ring between a circle (power 2) and a rounded square (power 4 and up), in the R-U plane."""
    ring = []
    for i in range(count):
        a = 2.0 * math.pi * (i + 0.5) / count
        c, s = math.cos(a), math.sin(a)
        ring.append(V(f, r + radius_r * sgn(c) * abs(c) ** (2.0 / power), u + radius_u * sgn(s) * abs(s) ** (2.0 / power)))
    return ring


# ----------------------------------------------------------------------------------------------
# The fuselage shell: outer skin, inner skin, and the openings that join them.
# ----------------------------------------------------------------------------------------------

# Outer skin, tail to nose. Each station is F and eight points (R, U) from the keel up one side to
# the roof centreline: keel, keel edge, lower chine, lower side, waist (the canopy sill forward of
# the cabin), shoulder, roof edge, roof centre. Forward of the cabin the roof line falls to the nose
# in one sweep (16 to 23 degrees behind the bow frame, 27 to 30 down the windscreen, 15 along the nose),
# and the nose droops so the pilot looks over it. The nose is short and full: it tapers by a third
# over its 1.3 m and then ends in a blunt rounded cap (NOSE_CAP), not a point.
CABIN_OUT = [(0.0, -0.50), (1.05, -0.50), (1.80, -0.12), (2.00, 0.55), (2.00, 1.45), (1.70, 2.30), (0.95, 2.72), (0.0, 2.72)]
OUTER = [
    (-3.60, CABIN_OUT),
    (-2.00, CABIN_OUT),
    (0.00, CABIN_OUT),
    (1.60, CABIN_OUT),
    (3.00, [(0.0, -0.50), (1.05, -0.50), (1.78, -0.12), (1.96, 0.55), (1.96, 1.40), (1.66, 2.28), (0.92, 2.70), (0.0, 2.70)]),
    (4.00, [(0.0, -0.48), (1.00, -0.48), (1.66, -0.12), (1.82, 0.50), (1.78, 1.13), (1.46, 2.02), (0.80, 2.38), (0.0, 2.41)]),
    (4.60, [(0.0, -0.4615), (0.9538, -0.4615), (1.5677, -0.1108), (1.7185, 0.4769), (1.674, 1.00), (1.35, 1.81), (0.74, 2.12), (0.0, 2.15)]),
    (5.30, [(0.0, -0.44), (0.90, -0.44), (1.46, -0.10), (1.60, 0.45), (1.55, 0.89), (1.24, 1.53), (0.68, 1.775), (0.0, 1.80)]),
    (6.40, [(0.0, -0.38), (0.75, -0.38), (1.20, -0.08), (1.32, 0.40), (1.26, 0.72), (1.00, 1.05), (0.55, 1.20), (0.0, 1.22)]),
    (7.30, [(0.0, -0.30), (0.58, -0.30), (0.92, -0.04), (1.02, 0.34), (0.96, 0.54), (0.74, 0.615), (0.40, 0.667), (0.0, 0.68)]),
    (8.20, [(0.0, -0.32), (0.44, -0.32), (0.68, -0.11), (0.74, 0.15), (0.69, 0.33), (0.50, 0.40), (0.25, 0.435), (0.0, 0.44)]),
    (8.62, [(0.0, -0.35), (0.40, -0.35), (0.58, -0.15), (0.63, 0.08), (0.59, 0.23), (0.43, 0.295), (0.21, 0.325), (0.0, 0.33)]),
]
# The nose ends blunt: a short rounded cap (a sensor fairing) closes the last full station down to a
# flat face about half as wide as the hull is at the foot of the windscreen. Each cap ring is that
# station's section shrunk about the middle of the nose: (F, share of its width, share of its height).
NOSE_CAP = [(8.84, 0.92, 0.88), (8.97, 0.80, 0.70), (9.02, 0.68, 0.52)]
NOSE_CAP_U = -0.01             # the height the cap closes in on
OUTER += [(f, [(r * wide, NOSE_CAP_U + (u - NOSE_CAP_U) * high) for r, u in OUTER[-1][1]]) for f, wide, high in NOSE_CAP]
S_BULK, S_REAR, S_BOW, S_BASE = 4, 5, 6, 9      # stations: cockpit bulkhead, quarter window, bow frame, foot of the windscreen
S_CONE, S_TIP = 11, len(OUTER) - 1             # where the nose cap starts, and the flat face it ends in
# The plating pattern was first cut for a longer, pointed nose, and where the cuts fall depends on
# the size of the whole patch being cut. So the pattern is still cut on that old shape (these are
# its stations S_BASE + 1 and S_CONE) and then laid on the nose as it is now: every plate aft of
# the nose stays exactly where it was (see `pattern` in armor and build_fuselage_plating).
PATTERN_NOSE = [
    (8.30, [(0.0, -0.30), (0.40, -0.30), (0.62, -0.10), (0.70, 0.15), (0.64, 0.32), (0.45, 0.385), (0.22, 0.415), (0.0, 0.42)]),
    (9.10, [(0.0, -0.16), (0.21, -0.16), (0.31, -0.07), (0.35, 0.04), (0.31, 0.145), (0.21, 0.19), (0.10, 0.21), (0.0, 0.215)]),
]
# Inside of the cabin, same eight points. The floor skin sits 2 cm low; floor tiles bring it to U = 0.
CABIN_IN = [(0.0, -0.02), (0.80, -0.02), (1.55, -0.02), (1.55, 0.55), (1.55, 1.45), (1.36, 2.05), (0.78, 2.36), (0.0, 2.36)]
REAR_RAKE = 0.24               # the top of the rear door frame overhangs the bottom by this much per metre of height
FRAME_DEPTH = 0.07                        # thickness of the hull wall round the canopy
ROUND = 0.36                              # how much of each edge of the canopy's section is taken up rounding a corner
GLASS_LIFT, GLASS_THICK = 0.012, 0.022    # the canopy glass: its outer face above the skin line, and its thickness
# The quarter window behind the bow frame fills the side facet from the bow back to a raked rear
# edge: (how far along the facet S_BULK..S_REAR its rear edge is at the sill, and at the shoulder).
QUARTER_REAR = (0.40, 0.74)
QUARTER_T = (0.03, 0.97)                  # the hole stops just short of the sill and shoulder creases
CABIN_WINDOWS = {1: (0.30, 0.78, 0.26, 0.80), 2: (0.22, 0.70, 0.26, 0.80)}   # outer station: patch of the mid side facet
COCKPIT_WALL = {4: 0.40, 5: 0.30, 6: 0.2631, 7: 0.22, 8: 0.20, 9: 0.20}      # side wall thickness below the sill


INNER_BACK = 0.14              # the cockpit's first inner station sits this far along the facet S_BULK..S_REAR


def axis_height(f):
    """The height of the middle of the hull at station f (halfway from keel to roof). Which way a
    piece of skin faces is judged from this line; the nose droops well below the cabin's middle."""
    middles = [(station, (profile[0][1] + profile[7][1]) / 2) for station, profile in OUTER]
    for (f0, u0), (f1, u1) in zip(middles, middles[1:]):
        if f <= f1:
            return lerp(u0, u1, min(max((f - f0) / (f1 - f0), 0.0), 1.0))
    return middles[-1][1]


def outer_ring(index):
    f, profile = OUTER[index]
    rake = REAR_RAKE if index == 0 else 0.0
    return [V(f - rake * max(u, 0.0), r, u) for r, u in profile]


def cabin_ring(f, rake=0.0):
    return [V(f - rake * max(u, 0.0), r, u) for r, u in CABIN_IN]


def cockpit_inner_ring(ring, wall, depth):
    """The inside of the cockpit at one station: floor and side wall below the sill, and above it
    the outer skin moved straight in by `depth` (so the canopy frames have real thickness)."""
    f = ring[0][0]
    flat = [Vector((p[1], p[2])) for p in ring]
    inward = {}
    for k in (4, 5, 6):
        edge = flat[k + 1] - flat[k]
        n = Vector((edge.y, -edge.x)).normalized()
        if n.dot((flat[k] + flat[k + 1]) / 2 - Vector((0.0, axis_height(f)))) > 0.0:
            n = -n
        inward[k] = n
    inward[7] = Vector((-inward[6].x, inward[6].y))
    result = [None] * 8
    width = flat[3].x - wall
    result[0], result[1], result[2], result[3] = V(f, 0.0, -0.02), V(f, width * 0.5, -0.02), V(f, width, -0.02), V(f, width, 0.5)
    for k in (4, 5, 6, 7):
        n = inward[4] if k == 4 else inward[k - 1] + inward[k]
        n = n / n.dot(inward[k if k < 7 else 6])
        p = flat[k] + n * depth
        result[k] = V(f, max(p.x, 0.0) if k < 7 else 0.0, p.y)
    return result


def inner_rings():
    """Inner skin stations: the cabin (matching outer stations 0-4), then the cockpit (a station
    just ahead of the bulkhead, then outer stations S_REAR to S_BASE)."""
    rings = [cabin_ring(OUTER[0][0], REAR_RAKE)] + [cabin_ring(OUTER[i][0]) for i in (1, 2, 3, 4)]
    behind, ahead = outer_ring(4), outer_ring(5)
    rings.append(cockpit_inner_ring([mix(a, b, INNER_BACK) for a, b in zip(behind, ahead)], COCKPIT_WALL[4], 0.30))
    for index in range(S_REAR, S_BASE + 1):
        rings.append(cockpit_inner_ring(outer_ring(index), COCKPIT_WALL[index], FRAME_DEPTH))
    return rings


def inner_station(outer_index):
    """Which inner ring lines up with an outer station (they differ by one forward of the bulkhead)."""
    return outer_index if outer_index <= 4 else outer_index + 1


def inset_quad(corners, distance):
    """A four-sided outline moved in by `distance` on every side."""
    result = []
    for i in range(4):
        here, e1, e2 = corners[i], (corners[(i + 1) % 4] - corners[i]).normalized(), (corners[i - 1] - corners[i]).normalized()
        sine = max(e1.cross(e2).length, 0.25)
        result.append(here + (e1 + e2) * (distance / sine))
    return result


def patch_quad(corners, patch):
    """The four corners of a rectangle (s0, s1, t0, t1) inside a facet given by its corners
    (in order: start-low, end-low, end-high, start-high)."""
    s0, s1, t0, t1 = patch
    def at(s, t):
        return (corners[0] * (1 - s) * (1 - t) + corners[1] * s * (1 - t) + corners[2] * s * t + corners[3] * (1 - s) * t)
    return [at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)]


def polygon_area(points):
    total = Vector()
    for i in range(1, len(points) - 1):
        total += (points[i] - points[0]).cross(points[i + 1] - points[0])
    return total.length / 2


def quarter_hole(corners, part, inner_side):
    """The quarter window's hole in one of the two facets it crosses: part 0 is the facet with the
    raked rear edge, part 1 the facet that runs up to the bow frame."""
    t0, t1 = QUARTER_T
    if part == 1:
        places = [(0.0, t0), (1.0, t0), (1.0, t1), (0.0, t1)]
    else:
        s0, s1 = (lerp(QUARTER_REAR[0], QUARTER_REAR[1], t) for t in (t0, t1))
        if inner_side:       # the inner facet starts a little further forward than the outer one
            s0, s1 = (s0 - INNER_BACK) / (1 - INNER_BACK), (s1 - INNER_BACK) / (1 - INNER_BACK)
        places = [(s0, t0), (1.0, t0), (1.0, t1), (s1, t1)]
    return [corners[0] * (1 - s) * (1 - t) + corners[1] * s * (1 - t) + corners[2] * s * t + corners[3] * (1 - s) * t for s, t in places]


def build_shell():
    """The fuselage shell for the right-hand side (it is mirrored and welded along the centreline
    afterwards). Returns the lofts that plates and fittings are laid on."""
    bm = bucket("shell")
    cache = {}

    def vert(p):
        key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
        if key not in cache:
            cache[key] = bm.verts.new(to_blender(p))
        return cache[key]

    def face(points, towards, slot):
        """Adds a face whose front side looks along the direction `towards`. Corners that fall on
        top of each other are dropped, and so is a face squashed to nothing."""
        verts = []
        for p in points:
            v = vert(p)
            if v not in verts:
                verts.append(v)
        if len(verts) < 3 or polygon_area([v.co for v in verts]) < 1e-7:
            return
        try:
            made = bm.faces.new(verts)
        except ValueError:
            return
        made.normal_update()
        if made.normal.dot(to_blender(towards)) < 0.0:
            made.normal_flip()
        made.material_index = SLOTS.index(slot)

    def away_from_axis(points):
        middle = sum(points, Vector()) / len(points)
        return middle - Vector((middle[0], 0.0, axis_height(middle[0])))

    outer = [outer_ring(i) for i in range(len(OUTER))]
    inner = inner_rings()
    glass_panes = []

    def inside_of(s, k):
        """The inner facet behind the outer facet between stations s, s+1 and ring points k, k+1."""
        i0 = s if s < S_BULK else s + 1
        return [inner[i0][k], inner[i0 + 1][k], inner[i0 + 1][k + 1], inner[i0][k + 1]]

    def opening(out_corners, in_corners, out_hole, in_hole, frame_slot, glass_at, glass_thick):
        """A window: frame faces on both skins, the rim through the wall, and the pane of glass."""
        middle = sum(out_hole + in_hole, Vector()) / 8
        for i in range(4):
            j = (i + 1) % 4
            quad = [out_corners[i], out_corners[j], out_hole[j], out_hole[i]]
            face(quad, away_from_axis(out_corners), frame_slot)
            quad = [in_corners[i], in_corners[j], in_hole[j], in_hole[i]]
            face(quad, -away_from_axis(in_corners), "interior_dark")
            rim = [out_hole[i], out_hole[j], in_hole[j], in_hole[i]]
            face(rim, middle - sum(rim, Vector()) / 4, "metal_dark")
        depth = (out_hole[0] - in_hole[0]).length
        t0 = glass_at / depth
        t1 = (glass_at + glass_thick) / depth
        grow = 1.012   # the pane is a touch bigger than its hole, so its edge is buried in the frame
        hole_mid = [sum((mix(o, i_, t) for o, i_ in zip(out_hole, in_hole)), Vector()) / 4 for t in (t0, t1)]
        pane = [hole_mid[0] + (mix(o, i_, t0) - hole_mid[0]) * grow for o, i_ in zip(out_hole, in_hole)]
        pane += [hole_mid[1] + (mix(o, i_, t1) - hole_mid[1]) * grow for o, i_ in zip(out_hole, in_hole)]
        glass_panes.append(pane)

    def quarter_opening(s):
        """One facet's share of the quarter window: what is left of both skins round the hole, and
        the rim through the wall (not where the hole runs on into the next facet or the windscreen).
        The glass and the frames are made by build_canopy."""
        part = s - S_BULK
        out_corners = [outer[s][4], outer[s + 1][4], outer[s + 1][5], outer[s][5]]
        in_corners = inside_of(s, 4)
        out_hole, in_hole = quarter_hole(out_corners, part, False), quarter_hole(in_corners, part, True)
        middle = sum(out_hole + in_hole, Vector()) / 8
        for i in range(4):
            j = (i + 1) % 4
            face([out_corners[i], out_corners[j], out_hole[j], out_hole[i]], away_from_axis(out_corners), "metal_dark")
            face([in_corners[i], in_corners[j], in_hole[j], in_hole[i]], -away_from_axis(in_corners), "interior_dark")
            if i in ((0, 2, 3) if part == 0 else (0, 2)):
                rim = [out_hole[i], out_hole[j], in_hole[j], in_hole[i]]
                face(rim, middle - sum(rim, Vector()) / 4, "metal_dark")
        if part == 1:      # the two short ends of this facet's wall at the bow, below and above the hole
            face([out_corners[1], out_hole[1], in_hole[1], in_corners[1]], V(1, 0, 0), "metal_dark")
            face([out_hole[2], out_corners[2], in_corners[2], in_hole[2]], V(1, 0, 0), "metal_dark")

    # Outer skin.
    for s in range(len(outer) - 1):
        for k in range(7):
            corners = [outer[s][k], outer[s + 1][k], outer[s + 1][k + 1], outer[s][k + 1]]
            if S_BOW <= s < S_BASE and k >= 4:
                continue                                   # the windscreen: open from sill to sill
            if k == 4 and s in (S_BULK, S_REAR):
                quarter_opening(s)
                continue
            if k == 3 and s in CABIN_WINDOWS:
                inside = inside_of(s, k)
                opening(corners, inside, patch_quad(corners, CABIN_WINDOWS[s]), patch_quad(inside, CABIN_WINDOWS[s]),
                        "armor_dark", 0.06, 0.03)
                continue
            face(corners, away_from_axis(corners), "armor_dark")
    nose = outer[-1]
    face(nose, V(1, 0, 0), "armor_dark")

    # Inner skin (plain facets; the facets with windows were made above).
    for si in range(len(inner) - 1):
        s = si if si <= 4 else si - 1          # the outer station this inner span lines up with
        for k in range(7):
            windscreen = si > S_BOW and k >= 4
            quarter = k == 4 and si in (S_BULK + 1, S_REAR + 1)
            window = si <= 3 and k == 3 and si in CABIN_WINDOWS
            if windscreen or quarter or window:
                continue
            corners = [inner[si][k], inner[si + 1][k], inner[si + 1][k + 1], inner[si][k + 1]]
            face(corners, -away_from_axis(corners), "interior_dark")
    face(inner[-1], V(-1, 0, 0), "interior_dark")        # the wall under the windscreen, behind the dash

    # The wall's edge round the windscreen opening: along the sill, across the foot of the
    # windscreen, and across the roof at the bow frame.
    for s in range(S_BOW, S_BASE):
        face([outer[s][4], outer[s + 1][4], inner[s + 2][4], inner[s + 1][4]], V(0, -1, 1), "metal_dark")
    for k in (4, 5, 6):
        face([outer[S_BASE][k], outer[S_BASE][k + 1], inner[S_BASE + 1][k + 1], inner[S_BASE + 1][k]], V(-1, 0, 0.3), "metal_dark")
    for k in (5, 6):
        face([outer[S_BOW][k], outer[S_BOW][k + 1], inner[S_BOW + 1][k + 1], inner[S_BOW + 1][k]], V(1, 0, 0), "metal_dark")

    # The rear door frame: joins the outer skin to the inner skin round the opening.
    for k in range(7):
        quad = [outer[0][k], outer[0][k + 1], inner[0][k + 1], inner[0][k]]
        face(quad, V(-1, 0, 0.2), "metal_dark")

    for pane in glass_panes:
        emit("raw", pane, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], "glass")

    centres_out = [V(ring[0][0], 0.0, axis_height(ring[0][0])) for ring in outer]
    centres_in = [V(ring[0][0], 0.0, axis_height(ring[0][0])) for ring in inner]
    return (Loft(outer, closed=False, centres=centres_out), Loft(inner, closed=False, centres=centres_in, flip=True))


# ----------------------------------------------------------------------------------------------
# The canopy: glass that follows the hull's section, and the plating that frames it.
# ----------------------------------------------------------------------------------------------

class Canopy:
    """The surface the canopy glass lies on: the outer skin's own section from the sill (ring point
    4) over the roof, with the corners at the shoulder, the roof edge and the centreline rounded
    off. A place on it is (a, b) as on the outer loft; b from 7 to 10 is the left-hand side, and b
    below 4 (or above 10) runs straight on under the sill."""

    def __init__(self, loft):
        self.loft = loft

    def point(self, a, b):
        right = [self.loft.point(a, k) for k in (4, 5, 6, 7)]
        poly = right + [Vector((p[0], -p[1], p[2])) for p in reversed(right[:-1])]
        x = b - 4.0
        if x <= 0.0:
            return poly[0] + (poly[1] - poly[0]) * x
        if x >= 6.0:
            return poly[6] + (poly[5] - poly[6]) * (6.0 - x)
        k = int(round(x))
        if 1 <= k <= 5 and abs(x - k) < ROUND:
            t = (x - (k - ROUND)) / (2.0 * ROUND)
            start, end = mix(poly[k], poly[k - 1], ROUND), mix(poly[k], poly[k + 1], ROUND)
            return start * (1 - t) ** 2 + poly[k] * (2 * t * (1 - t)) + end * t ** 2
        i = min(int(math.floor(x)), 5)
        return mix(poly[i], poly[i + 1], x - i)

    def normal(self, a, b):
        e = 1e-3
        n = (self.point(a + e, b) - self.point(a - e, b)).cross(self.point(a, b + e) - self.point(a, b - e)).normalized()
        p = self.point(a, b)
        return n if n.dot(p - Vector((p[0], 0.0, axis_height(p[0])))) > 0.0 else -n


def grid_solid(upper, lower, slot, kind):
    """A closed slab between two grids of points (rows of equal length)."""
    rows, cols = len(upper), len(upper[0])
    points = [p for row in upper for p in row] + [p for row in lower for p in row]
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


def step_a(loft, a, b, metres):
    """The station value `metres` along the surface from the whole station a (forward if positive)."""
    other = a + (1 if metres > 0 else -1)
    return a + metres / (loft.point(other, b) - loft.point(a, b)).length


def step_b(loft, a, b, metres):
    """The ring value `metres` round the surface from the whole ring point b (upward if positive)."""
    other = b + (1 if metres > 0 else -1)
    return b + metres / (loft.point(a, other) - loft.point(a, b)).length


def slab_on(loft, grid, slot, top, bottom, kind="plate", seam=False):
    """A band of plating on a loft: `grid` is rows of places (a, b), and the band stands `top` above
    the surface and reaches `bottom` below it. Rows and columns must include the loft's creases the
    band crosses. With seam=True every row ends on the centreline (b = 7) and the band is carried
    on across to the other side as one piece (build it with mirrored(False))."""
    a_all, b_all = [a for row in grid for a, _ in row], [b for row in grid for _, b in row]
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


def build_canopy(outer):
    """The canopy glass (a wrap-round windscreen and a quarter window each side) and its frames:
    sill rails, cant rails, the cowl across the foot of the windscreen and the bow frame. The frames
    are hull plating; under each is a dark seal strip that reaches a little further over the glass
    and through the wall, where it is the trim round the opening inside."""
    canopy = Canopy(outer)
    sa = lambda a, b, metres: step_a(outer, a, b, metres)
    sb = lambda a, b, metres: step_b(outer, a, b, metres)
    hull, seal = "hull_primary", "metal_dark"

    def pane(rows):
        """A slab of glass through rows of places (a, b) on the canopy surface."""
        upper = [[canopy.point(a, b) + canopy.normal(a, b) * GLASS_LIFT for a, b in row] for row in rows]
        lower = [[canopy.point(a, b) + canopy.normal(a, b) * (GLASS_LIFT - GLASS_THICK) for a, b in row] for row in rows]
        grid_solid(upper, lower, "glass", "raw")

    def columns(b0, b1):
        """Ring values across a pane from b0 to b1: close together round the corners."""
        values = {4.0, 4.32, 9.68, 10.0}
        for k in (5, 6, 7, 8, 9):
            values.update(k + ROUND * i / 4 for i in range(-4, 5))
            values.add(k + 0.5 if k < 9 else k - 0.5)
        return [b0] + sorted(v for v in values if b0 + 1e-3 < v < b1 - 1e-3) + [b1]

    tuck = 0.028           # how far the glass runs on under its frames
    # Windscreen: one pane from sill to sill, from the bow frame to the cowl.
    stations = [sa(S_BOW, 5, -tuck)]
    for s in range(S_BOW, S_BASE):
        stations += [s, s + 0.5]
    stations += [S_BASE, sa(S_BASE, 5, tuck)]
    with mirrored(False):
        under = lambda a: 4.0 - tuck / (outer.point(a, 5) - outer.point(a, 4)).length
        pane([[(a, b) for b in columns(under(a), 14.0 - under(a))] for a in stations])
    # Quarter windows: from the raked rear edge to the bow frame, sill to shoulder.
    rear = lambda b: S_BULK + lerp(QUARTER_REAR[0], QUARTER_REAR[1], b - 4.0)
    rows = []
    for u in (0.0, 0.5, 1.0, 1.5, 2.0):
        row = []
        for b in columns(4.0 - 0.03, 5.03):
            a0, a1 = rear(b) - tuck, sa(S_BOW, 5, -tuck) - 0.006      # stops just short of the windscreen, inside the bow frame
            row.append((lerp(a0, S_REAR, u) if u <= 1.0 else lerp(S_REAR, a1, u - 1.0), b))
        rows.append(row)
    pane(rows)

    # Sill rail, from the collar behind the cockpit to just past the foot of the windscreen.
    stations = [S_BULK + 0.012] + list(range(S_REAR, S_BASE + 1)) + [sa(S_BASE, 4, 0.10)]
    slab_on(outer, [[(a, 3.80), (a, 4.0), (a, sb(a, 4, 0.035))] for a in stations], hull, 0.045, -0.05)
    stations = [rear(4.0) - 0.03] + list(range(S_REAR, S_BASE + 1))
    slab_on(outer, [[(a, 3.93), (a, 4.0), (a, sb(a, 4, 0.055))] for a in stations], seal, 0.021, -0.10, kind="hard")
    # Cant rail along the shoulder, from the collar to the bow frame, over the quarter window.
    stations = [S_BULK + 0.012, S_REAR, S_BOW]
    slab_on(outer, [[(a, sb(a, 5, -0.04)), (a, 5.0), (a, sb(a, 5, 0.06))] for a in stations], hull, 0.045, -0.05)
    stations = [rear(5.0) - 0.03, S_REAR, S_BOW]
    slab_on(outer, [[(a, sb(a, 5, -0.06)), (a, 5.0), (a, sb(a, 5, 0.02))] for a in stations], seal, 0.021, -0.10, kind="hard")
    # The panel behind the quarter window; its raked front edge is the window's rear frame.
    low, high = sb(S_BULK + 0.5, 4, 0.047), sb(S_BULK + 0.5, 5, -0.052)
    slab_on(outer, [[(S_BULK + 0.012, b), (rear(b) + 0.04, b)] for b in (low, lerp(low, high, 0.5), high)], hull, 0.04, -0.03)
    slab_on(outer, [[(rear(b) - 0.02, b), (rear(b) + 0.06, b)] for b in (3.98, 4.0, 5.0, 5.02)], seal, 0.027, -0.106, kind="hard")
    with mirrored(False):
        # Cowl across the foot of the windscreen.
        rings = (3.95, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_BASE, b, m) if m else S_BASE, b) for b in rings] for m in (-0.04, 0.0, 0.12)], "hull_secondary", 0.052, -0.05, seam=True)
        rings = (3.97, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_BASE, b, m) if m else S_BASE, b) for b in rings] for m in (-0.062, 0.0, 0.02)], seal, 0.028, -0.106, kind="hard", seam=True)
        # Bow frame: the one hoop across the canopy.
        rings = (3.92, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_BOW, b, m) if m else S_BOW, b) for b in rings] for m in (-0.05, 0.0, 0.05)], hull, 0.056, -0.05, seam=True)
        rings = (3.97, 4.0, 4.9, 5.0, 6.0, 7.0)
        back = {b: (-0.07 if b < 4.95 else -0.045) for b in rings}      # behind the bow only the quarter window needs a seal
        slab_on(outer, [[(sa(S_BOW, b, m if m >= 0 else back[b]) if m else S_BOW, b) for b in rings] for m in (-1, 0.0, 0.07)],
                seal, 0.028, -0.106, kind="hard", seam=True)
    return canopy


# ----------------------------------------------------------------------------------------------
# Finishing: buckets to one mesh, UVs, wear colours.
# ----------------------------------------------------------------------------------------------

def material(name):
    found = bpy.data.materials.get(name)
    if not found:
        found = bpy.data.materials.new(name)
        colour = SLOT_COLOURS[name]
        found.diffuse_color = (*colour, 0.28 if name == "glass" else 1.0)
        found.metallic = 0.9 if name.startswith("metal") else 0.0
        found.roughness = 0.35 if name.startswith("metal") or name == "glass" else 0.6
    return found


def apply_modifier(obj, kind, **settings):
    modifier = obj.modifiers.new(kind, kind)
    for key, value in settings.items():
        setattr(modifier, key, value)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def add_wear_loops(mesh, width=0.03):
    """Gives every big flat face an inner ring of vertices a few centimetres in from its edge.
    Without it every vertex of a bevelled part sits on an edge, and the Wear colours (which live
    on vertices) could not tell a plate's worn rim from its clean middle."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    big = []
    for face in bm.faces:
        area = face.calc_area()
        if area > 0.03 and area / max(face.calc_perimeter(), 1e-6) > 0.05:
            big.append(face)
    bmesh.ops.inset_individual(bm, faces=big, thickness=width, depth=0.0, use_even_offset=True)
    bm.to_mesh(mesh)
    bm.free()


def finish_buckets():
    """Turns every bucket into a mesh object: mirror, bevel, shade, weighted normals. Then joins them."""
    objects = []
    for (kind, mirror, group, part), bm in sorted(BUCKETS.items()):
        width, segments, angle = KINDS[kind]
        if kind == "shell":
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        else:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{kind}_{'pair' if mirror else 'single'}{'_' + group if group else ''}{'_' + part if part else ''}")
        bm.to_mesh(mesh)
        bm.free()
        for name in SLOTS:
            mesh.materials.append(material(name))
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        if mirror:
            apply_modifier(obj, "MIRROR", use_axis=(True, False, False), use_mirror_merge=(kind == "shell"), merge_threshold=1e-4)
        if width > 0.0:
            apply_modifier(obj, "BEVEL", width=width, segments=segments, limit_method="ANGLE",
                           angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False)
        if kind in ("shell", "plate", "hard"):
            add_wear_loops(obj.data)
        obj.data.shade_smooth()
        obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 40.0)))
        apply_modifier(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=60, mode="FACE_AREA")
        tag = obj.data.attributes.new("dash", "INT", "FACE")
        tag.data.foreach_set("value", [1 if group == "dash" else 0] * len(obj.data.polygons))
        # Which moving part each face belongs to (0: the hull itself); a pair's two copies are told apart
        # by which side of the centreline they are on (Blender's x is the ship's -r).
        numbers = [0] * len(obj.data.polygons)
        if part:
            for face in obj.data.polygons:
                name = part.replace("{side}", "r" if face.center.x < 0.0 else "l")
                numbers[face.index] = PART_NAMES.setdefault(name, len(PART_NAMES) + 1)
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
    ship.name = NAME
    ship.data.name = NAME
    bpy.ops.object.material_slot_remove_unused()
    return ship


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


def display_uvs(ship):
    """The picture faces of the flight displays take the picture itself, not the tiling box
    projection: U runs 0 to 1 from the left edge to the right edge as the pilot sees it and V
    from 0 at the bottom edge to 1 at the top. (The glb export turns V over, as it does for every
    mesh, so in the game the picture's top-left corner lands on the display's top-left corner.)"""
    mesh = ship.data
    layer = mesh.uv_layers[0]
    by_slot = {index: next(d for d in DISPLAYS if d["slot"] == slot.name)
               for index, slot in enumerate(ship.material_slots) if slot.name.startswith("display_")}
    for polygon in mesh.polygons:
        display = by_slot.get(polygon.material_index)
        if display is None:
            continue
        for corner in polygon.loop_indices:
            co = mesh.vertices[mesh.loops[corner].vertex_index].co
            d = Vector((-co[1], -co[0], co[2])) - display["centre"]          # back to ship space
            layer.data[corner].uv = (round(d.dot(display["right"]) / display["width"] + 0.5, 5), round(d.dot(display["up"]) / display["height"] + 0.5, 5))


def bake_wear(ship, rays=True):
    """The vertex colour layer "Wear", worked out from the mesh's own shape.
    Red (paint chips): how sharply the faces round a vertex fold outward. A vertex takes the
    sharpest convex fold among its edges plus half the sharpest fold at any neighbour closer than
    1.6 cm (so both rows of a bevel count as the one edge they are); 16 degrees or less is 0 (gently
    curved skin does not chip), a right-angle corner is 1.
    Green (dirt): the same measure for inward folds, or how hemmed-in the vertex is (five short
    rays cast outward: the more of them hit something within 12 cm, the deeper the crevice), plus
    grime on faces that look down at the ground."""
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
            near_convex[a], near_convex[b] = max(near_convex[a], convex[b]), max(near_convex[b], convex[a])
            near_concave[a], near_concave[b] = max(near_concave[a], concave[b]), max(near_concave[b], concave[a])
    low, span = math.radians(16.0), math.radians(40.0)
    red = np.clip((convex + 0.5 * near_convex - low) / span, 0.0, 1.0)
    green = np.clip((concave + 0.5 * near_concave - low) / span, 0.0, 1.0)

    normal = np.array([v.normal[:] for v in bm.verts])
    co = np.array([v.co[:] for v in bm.verts])
    glass = [i for i, slot in enumerate(ship.material_slots) if slot.name == "glass"]
    clean = glass + [i for i, slot in enumerate(ship.material_slots) if slot.name.startswith("display_")]
    on_glass = np.zeros(count, dtype=bool)        # glass and display faces neither chip nor hold grime: their vertices stay clean
    for face in bm.faces:
        if face.material_index in clean:
            for vert in face.verts:
                on_glass[vert.index] = True
    if rays:
        # Glass is left out of the ray test: a pane is not dirt-catching clutter for its own frame.
        solid = bm.copy()
        bmesh.ops.delete(solid, geom=[f for f in solid.faces if f.material_index in glass], context="FACES")
        tree = BVHTree.FromBMesh(solid)
        solid.free()
        hemisphere = [Vector(d).normalized() for d in ((0, 0, 1), (0.8, 0, 0.6), (-0.8, 0, 0.6), (0, 0.8, 0.6), (0, -0.8, 0.6))]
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
        # Capped at 0.65: a vertex buried where two parts meet would otherwise smear full dirt
        # across the whole of a big face that is mostly out in the open.
        green = np.maximum(green, np.clip((hemmed - 0.15) * 1.7, 0.0, 0.65))
        red = red * (1.0 - np.clip((hemmed - 0.15) * 2.0, 0.0, 1.0))      # a buried edge cannot be rubbed
    bm.free()
    # Underside grime: faces that look down, more the lower they are.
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
    return {"red_mean": round(float(red[corner_vert].mean()), 3), "green_mean": round(float(green[corner_vert].mean()), 3),
            "red_over_half": round(float((red[corner_vert] > 0.5).mean()), 3), "green_over_half": round(float((green[corner_vert] > 0.5).mean()), 3)}


# ----------------------------------------------------------------------------------------------
# Fittings used all over the ship.
# ----------------------------------------------------------------------------------------------

NOZZLES = []   # engine nozzles for report.json: where each is and which way it blows
LIGHTS = []    # lights for report.json


def note_light(kind, point, both_sides=None):
    """Records a light for the report (and its mirror image, for parts built in pairs)."""
    p = world(point)
    LIGHTS.append({"kind": kind, "point": [round(p[0], 3), round(p[1], 3), round(p[2], 3)]})
    if Context.mirror if both_sides is None else both_sides:
        LIGHTS.append({"kind": kind, "point": [round(p[0], 3), round(-p[1], 3), round(p[2], 3)]})


def lamp(kind, slot, lo, hi):
    """A glowing block, recorded as a light."""
    box(lo, hi, slot, kind="raw")
    note_light(kind, [(a + b) / 2 for a, b in zip(lo, hi)])


def on_surface(loft, a, b, lift=0.0, forward=None):
    """A local frame sitting on a loft at (a, b): local U points straight out of the surface."""
    p, n = loft.point(a, b), loft.normal(a, b).normalized()
    along = Vector(forward) if forward else loft.point(min(a + 0.05, loft.stations - 1.0), b) - loft.point(max(a - 0.05, 0.0), b)
    along = along - n * along.dot(n)
    return placed(p + n * lift, forward=along, up=n)


def rcs_block():
    """A reaction-control thruster cluster: four small nozzles on a pad. Local U is out of the hull."""
    prism([V(0.21, 0.10, -0.03), V(0.21, -0.10, -0.03), V(0.13, -0.15, -0.03), V(-0.13, -0.15, -0.03),
           V(-0.21, -0.10, -0.03), V(-0.21, 0.10, -0.03), V(-0.13, 0.15, -0.03), V(0.13, 0.15, -0.03)], (0, 0, 0.085), "hull_secondary")
    cone = [(0.0, 0.034), (0.085, 0.056), (0.085, 0.044), (0.012, 0.022)]
    for side in (-1, 1):
        revolve((0.10 * side, 0, 0.045), (side, 0, 0.35), cone, "metal_dark", n=10, loop=True)
        revolve((0, 0.075 * side, 0.05), (0, 0, 1), cone, "metal_dark", n=10, loop=True)
    box((-0.05, -0.02, 0.055), (0.05, 0.02, 0.07), "metal_bare", kind="fine")


def handhold(p0, p1, out, stand=0.065, radius=0.014, slot="metal_bare"):
    """A grab rail between two points, standing off the surface along `out`."""
    p0, p1, out = Vector(p0), Vector(p1), Vector(out).normalized() * stand
    along = (p1 - p0).normalized() * stand * 0.5
    pipe([p0, p0 + out * 0.7, p0 + out + along, p1 + out - along, p1 + out * 0.7, p1], radius, slot, n=8)
    for p in (p0, p1):
        revolve(p, out, [(0.0, radius * 2.0), (0.008, radius * 2.0)], "metal_dark", n=8, kind="raw")


def blade_antenna(height=0.34, slot="hull_secondary"):
    """A swept blade aerial. Local U is out of the hull, local F forward."""
    prism([V(0.14, -0.012, -0.02), V(-0.12, -0.012, -0.02), V(-0.20, -0.012, height), V(-0.08, -0.012, height)], (0, 0.024, 0), slot)
    box((-0.16, -0.04, -0.02), (0.18, 0.04, 0.012), "metal_dark")


def grille(lo, hi, axis, slot="metal_dark", pitch=0.05, back="armor_dark"):
    """A louvred vent filling the box lo..hi; `axis` (0, 1 or 2) is the direction the slats are stacked along."""
    box(lo, hi, back, kind="raw")
    span = hi[axis] - lo[axis]
    count = max(2, int(abs(span) / pitch))
    for i in range(count):
        a = [lo[k] for k in range(3)]
        b = [hi[k] for k in range(3)]
        a[axis] = lo[axis] + span * (i + 0.15) / count
        b[axis] = lo[axis] + span * (i + 0.70) / count
        grow = [0.012 if k != axis else 0.0 for k in range(3)]
        thin = min(range(3), key=lambda k: abs(hi[k] - lo[k]) if k != axis else 1e9)
        a2 = [min(a[k], b[k]) - (grow[k] if k == thin else 0.0) for k in range(3)]
        b2 = [max(a[k], b[k]) + (grow[k] if k == thin else 0.0) for k in range(3)]
        box(a2, b2, slot, kind="fine")


# ----------------------------------------------------------------------------------------------
# The ship, part by part.
# ----------------------------------------------------------------------------------------------

def cockpit_half_width(f, inner):
    """Inside half-width of the cockpit floor at station f."""
    rings = inner.rings[5:]
    for a, b in zip(rings, rings[1:]):
        if a[2][0] <= f <= b[2][0]:
            return lerp(a[2][1], b[2][1], (f - a[2][0]) / (b[2][0] - a[2][0]))
    return rings[0][2][1] if f < rings[0][2][0] else rings[-1][2][1]


def hull_paint(point, normal, rng):
    """Colour blocking for upper surfaces: the main colour, with the odd panel in the second."""
    return "hull_secondary" if rng.random() < 0.05 else "hull_primary"


def build_fuselage_plating(outer, inner):
    rng = random.Random(11)
    # The shape the plating pattern is cut on: this hull with the nose it had first (see PATTERN_NOSE).
    cut_on = Loft(outer.rings[:S_BASE + 1] + [[V(f, r, u) for r, u in profile] for f, profile in PATTERN_NOSE], closed=False)
    # Belly: dark armour in big slabs. Lower sides: the second colour.
    armor(outer, (0, S_CONE, 0, 2), rng, "armor_dark", max_size=2.2, min_size=0.6, heights=(0.03, 0.045, 0.06), vents=0.04, bolts=0.15,
          pattern=(cut_on, (0, S_CONE, 0, 2)))
    armor(outer, (0, S_CONE, 2, 3), rng, "hull_secondary", max_size=2.0, min_size=0.5, bolts=0.25, pattern=(cut_on, (0, S_CONE, 2, 3)))
    # Mid side band along the cabin: round the windows.
    for s in range(0, 3):
        if s in CABIN_WINDOWS:
            s0, s1, t0, t1 = CABIN_WINDOWS[s]
            m = 0.03
            for rect in ((s, s + s0 - m, 3, 4), (s + s1 + m, s + 1, 3, 4), (s + s0 - m, s + s1 + m, 3, 3 + t0 - m * 1.5),
                         (s + s0 - m, s + s1 + m, 3 + t1 + m * 1.5, 4)):
                plate(outer, rect, "hull_primary", height=0.04)
        else:
            armor(outer, (s, s + 1, 3, 4), rng, "hull_primary", max_size=1.6)
    # A dark collar round the hull between cabin and cockpit.
    armor(outer, (3, 4, 3, 6.2), rng, "hull_secondary", max_size=1.8, min_size=0.5)
    # Below the canopy's sill rail, forward to the nose: main colour, then an accent pinstripe.
    armor(outer, (S_BULK, S_CONE, 3, 3.60), rng, "hull_primary", max_size=1.35, min_size=0.4, pattern=(cut_on, (S_BULK, S_CONE, 3, 3.60)))
    for a in range(S_BULK, S_CONE):
        plate(outer, (a, a + 1, 3.62, 3.78), "hull_accent" if a < S_CONE - 1 else "hull_primary", height=0.034, gap=0.006)
    ahead = step_a(outer, S_BASE, 5, 0.12)               # where the cowl at the foot of the windscreen ends
    plate(outer, (step_a(outer, S_BASE, 4, 0.10), S_BASE + 1, 3.80, 4.0), "hull_primary", height=0.03, gap=0.006)
    plate(outer, (S_BASE + 1, S_CONE, 3.80, 4.0), "hull_primary", height=0.03, gap=0.006)
    # Shoulders and roof edges back to the tail (the middle of the roof is under the dorsal spine).
    armor(outer, (0, 3, 4, 5), rng, hull_paint, max_size=2.0, min_size=0.5)
    armor(outer, (0, 3, 5, 6.2), rng, hull_paint, max_size=2.0, min_size=0.5)
    # The cockpit roof from the collar to the bow frame, the nose ahead of the windscreen, and the
    # dark fairing over the nose's blunt cap.
    armor(outer, (S_BULK, step_a(outer, S_BOW, 6, -0.05), step_b(outer, S_REAR, 5, 0.06), 7), rng, "hull_primary",
          max_size=1.5, min_size=0.4, heights=(0.03, 0.03, 0.045))
    armor(outer, (ahead, S_CONE, 4, 7), rng, "hull_primary", max_size=1.0, min_size=0.3, heights=(0.022, 0.03, 0.03),
          pattern=(cut_on, (step_a(cut_on, S_BASE, 5, 0.12), S_CONE, 4, 7)))
    plate(outer, (S_CONE, S_TIP, 0, 7), "metal_dark", height=0.022, gap=0.01)

    # The rear door frame: hazard-striped jambs, dark header and sill.
    frame = Loft([outer.rings[0], inner.rings[0]], closed=False, towards=(-1.0, 0.0, 0.25))
    for k in (2, 3, 4):
        stripes = 5 if k != 2 else 3
        for i in range(stripes):
            plate(frame, (0.04, 0.96, k + i / stripes, k + (i + 1) / stripes), "hazard" if i % 2 == 0 else "armor_dark", height=0.012, gap=0.004)
    plate(frame, (0.04, 0.96, 5, 6), "metal_dark", height=0.012, gap=0.006)
    plate(frame, (0.04, 0.96, 6, 7), "metal_dark", height=0.012, gap=0.006)
    plate(frame, (0.06, 0.96, 0, 2), "metal_dark", height=0.012, gap=0.006)

    # Inside: wall and ceiling panels in the cabin, then the cockpit: its walls below the sill, the
    # roof back from the bow frame, and the wall behind each quarter window.
    rng = random.Random(12)
    inside = dict(max_size=1.15, min_size=0.35, heights=(0.012, 0.016, 0.02), gap=0.007, bolts=0.5, chamfers=0.12, details=0.0)
    for s in range(0, 4):
        if s in CABIN_WINDOWS:
            s0, s1, t0, t1 = CABIN_WINDOWS[s]
            m = 0.04
            for rect in ((s, s + s0 - m, 3, 4), (s + s1 + m, s + 1, 3, 4), (s + s0 - m, s + s1 + m, 3, 3 + t0 - m * 1.5),
                         (s + s0 - m, s + s1 + m, 3 + t1 + m * 1.5, 4)):
                plate(inner, rect, "interior_panel", height=0.02, gap=0.007)
        else:
            armor(inner, (s, s + 1, 3, 4), rng, "interior_panel", **inside)
    armor(inner, (0, 4, 2, 3), rng, "interior_dark", **inside)
    armor(inner, (0, 4, 4, 5), rng, "interior_panel", **inside)
    armor(inner, (0, 4, 5, 7), rng, "interior_panel", **inside)
    bow, base = S_BOW + 1, S_BASE + 1                    # the inner skin's stations at the bow frame and the dash
    armor(inner, (5, bow, 2, 3.9), rng, "interior_panel", **inside)
    armor(inner, (5, bow - 0.14, 5.1, 7), rng, "interior_panel", **inside)
    plate(inner, (5, 5 + (QUARTER_REAR[0] - INNER_BACK) / (1 - INNER_BACK) - 0.06, 4.08, 4.92), "interior_panel", height=0.016, gap=0.007)
    armor(inner, (bow, base, 2, 3.9), rng, "interior_dark", **inside)


SPINE = [(0.75, -0.03), (0.66, 0.16), (0.42, 0.27), (0.0, 0.27)]    # half section of the dorsal spine: (R, U above the roof)


def build_spine(outer):
    """A raised spine along the roof: it carries the docking collar, sensors and heat exchangers,
    and ends in a hood over the rear door."""
    roof = 2.70
    stations = [(3.08, 0.40, 0.25), (2.45, 1.0, 1.0), (0.0, 1.0, 1.0), (-2.6, 1.0, 1.0), (-4.2, 1.0, 1.0)]
    def half(f, wide, high):
        return [V(f, r * wide, roof + (u * high if u > 0 else u)) for r, u in SPINE]
    with mirrored(False):
        loft_solid([half(*s) + [V(p[0], -p[1], p[2]) for p in reversed(half(*s)[:-1])] for s in stations], "armor_dark")
    loft = Loft([half(*s) for s in stations], closed=False, centres=[V(s[0], 0.0, roof - 0.4) for s in stations])
    rng = random.Random(13)
    armor(loft, (0, 4, 0, 1), rng, "hull_secondary", max_size=1.6, min_size=0.45, vents=0.35, bolts=0.2, chamfers=0.0)
    armor(loft, (0, 4, 1, 2), rng, "hull_primary", max_size=1.8, min_size=0.5)
    armor(loft, (0, 1, 2, 3), rng, "hull_primary", max_size=1.2, min_size=0.4)
    top = roof + 0.27
    with mirrored(False):
        # Docking collar: a ring with a hatch in it, bolted down, grab rails either side.
        with placed((0.75, 0.0, top)):
            revolve((0, 0, 0), (0, 0, 1), [(-0.03, 0.56), (0.05, 0.56), (0.11, 0.50), (0.11, 0.40), (-0.03, 0.40)],
                    ["metal_dark", "metal_bare", "metal_bare", "metal_dark", "metal_dark"], n=40, loop=True)
            revolve((0, 0, 0), (0, 0, 1), [(-0.03, 0.40), (0.06, 0.40), (0.075, 0.36), (0.075, 0.0)], "hull_secondary", n=40)
            box((-0.30, -0.035, 0.07), (0.30, 0.035, 0.095), "metal_dark")
            cyl((0, 0, 0.07), (0, 0, 0.115), 0.085, "metal_bare", n=16)
            for i in range(12):
                a = 2 * math.pi * i / 12
                fastener((math.cos(a) * 0.53, math.sin(a) * 0.53, 0.05), (0, 0, 1), radius=0.02)
            for i in range(4):
                a = math.pi / 4 + math.pi / 2 * i
                box((math.cos(a) * 0.45 - 0.05, math.sin(a) * 0.45 - 0.05, 0.10), (math.cos(a) * 0.45 + 0.05, math.sin(a) * 0.45 + 0.05, 0.135), "hazard", kind="fine")
        # Roof plates either side of the collar, sensor dome, beacon, aerials.
        for f0, f1 in ((1.45, 2.4), (-0.9, 0.05), (-3.05, -1.75)):
            box((f0, -0.40, top - 0.02), (f1, 0.40, top + 0.03), "hull_primary", kind="plate")
        with placed((-2.2, 0.0, top + 0.03)):
            revolve((0, 0, 0), (0, 0, 1), [(-0.02, 0.36), (0.03, 0.36), (0.05, 0.32), (0.05, 0.0)], "metal_dark", n=28)
            ball((0, 0, 0.05), 0.27, "hull_secondary", n=24, squash=0.62)
        with placed((2.05, 0.0, top + 0.03)):
            blade_antenna(0.38)
        with placed((-3.45, 0.0, top + 0.03)):
            blade_antenna(0.30)
        cyl((-1.05, 0, top + 0.02), (-1.05, 0, top + 0.07), 0.07, "metal_dark", n=14)
        ball((-1.05, 0, top + 0.09), 0.055, "light_red", n=12, kind="raw")
        note_light("beacon", (-1.05, 0, top + 0.09))
        # Hood over the rear door, with flood lights underneath for the ramp.
        prism([V(-4.02, -1.42, 2.76), V(-4.80, -1.30, 2.66), V(-4.86, -1.30, 2.56), V(-4.12, -1.42, 2.40)], (0, 2.84, 0), "hull_secondary")
        prism([V(-4.10, -0.74, 2.78), V(-4.84, -0.66, 2.69), V(-4.90, -0.66, 2.60), V(-4.06, -0.74, 2.70)], (0, 1.40, 0), "hull_primary", kind="plate")
        for r in (-0.9, 0.0, 0.9):
            box((-4.72, r - 0.16, 2.52), (-4.42, r + 0.16, 2.56), "metal_dark")
            lamp("ramp_flood", "light_white", (-4.70, r - 0.13, 2.513), (-4.44, r + 0.13, 2.522))
    handhold((1.45, 0.52, top - 0.06), (0.15, 0.52, top - 0.06), (0, 0.6, 0.8))
    handhold((-0.2, 0.52, top - 0.06), (-1.4, 0.52, top - 0.06), (0, 0.6, 0.8))


def build_floor(inner):
    """Floor tiles from the rear door to the dash. Their tops are the walking surface, U = 0."""
    front = 6.9
    f = RAMP_HINGE_F
    gap = 0.004
    while f < front - 0.05:
        length = min(0.8, front - f)
        if f < BULKHEAD_F < f + length:
            length = BULKHEAD_F - f
        f1 = f + length
        w0 = 1.55 if f < BULKHEAD_F - 1e-6 else cockpit_half_width(f, inner)
        w1 = 1.55 if f1 <= BULKHEAD_F + 1e-6 else cockpit_half_width(f1, inner)
        with mirrored(False):
            box((f + gap, -0.5 + gap, -0.04), (f1 - gap, 0.5 - gap, 0.0), "floor_grate")
        if min(w0, w1) > 0.6:
            hexa([V(f + gap, 0.5 + gap, -0.04), V(f + gap, w0 + 0.02, -0.04), V(f + gap, w0 + 0.02, 0.0), V(f + gap, 0.5 + gap, 0.0),
                  V(f1 - gap, 0.5 + gap, -0.04), V(f1 - gap, w1 + 0.02, -0.04), V(f1 - gap, w1 + 0.02, 0.0), V(f1 - gap, 0.5 + gap, 0.0)],
                 "interior_dark")
        f = f1


def build_bulkhead():
    """The wall between cabin and cockpit, with its framed doorway."""
    grow = 0.06
    half = [(DOOR_HALF, -0.03), (1.55 + grow, -0.03), (1.55 + grow, 1.45), (1.36 + grow, 2.05 + grow), (0.78, 2.36 + grow), (0.0, 2.36 + grow)]
    outline = half[:-1] + [(-r, u) for r, u in reversed(half[:-1])]
    outline += [(-DOOR_HALF, DOOR_TOP - 0.12), (-DOOR_HALF + 0.12, DOOR_TOP), (DOOR_HALF - 0.12, DOOR_TOP), (DOOR_HALF, DOOR_TOP - 0.12)]
    with mirrored(False):
        prism([V(BULKHEAD_F - 0.03, r, u) for r, u in outline], (0.20, 0.0, 0.0), "interior_panel")
    # Door frame: a surround standing proud of the wall on both faces, with a light over the door.
    inside_edge = [(DOOR_HALF, 0.0), (DOOR_HALF, DOOR_TOP - 0.12), (DOOR_HALF - 0.12, DOOR_TOP), (-DOOR_HALF + 0.12, DOOR_TOP), (-DOOR_HALF, DOOR_TOP - 0.12), (-DOOR_HALF, 0.0)]
    outside_edge = [(DOOR_HALF + 0.13, 0.0), (DOOR_HALF + 0.13, DOOR_TOP - 0.07), (DOOR_HALF - 0.07, DOOR_TOP + 0.13), (-DOOR_HALF + 0.07, DOOR_TOP + 0.13), (-DOOR_HALF - 0.13, DOOR_TOP - 0.07), (-DOOR_HALF - 0.13, 0.0)]
    with mirrored(False):
        for f0, depth in ((BULKHEAD_F - 0.03, -0.045), (BULKHEAD_F + 0.17, 0.045)):
            ring_frame([V(f0, r, u) for r, u in outside_edge], [V(f0, r, u) for r, u in inside_edge], (depth, 0, 0), "metal_dark", closed=False)
            sign = -1 if depth < 0 else 1
            box((f0 + depth, -0.18, DOOR_TOP + 0.03), (f0 + depth + sign * 0.006, 0.18, DOOR_TOP + 0.09), "light_white", kind="raw")
            for side in (-1, 1):
                box((f0 + depth, side * (DOOR_HALF + 0.015), 0.0), (f0 + depth + sign * 0.004, side * (DOOR_HALF + 0.115), 0.24), "hazard", kind="raw")
        # The door itself, slid open into the wall on the right: its edge shows in the jamb.
        box((BULKHEAD_F + 0.04, DOOR_HALF - 0.03, 0.0), (BULKHEAD_F + 0.10, DOOR_HALF + 0.05, DOOR_TOP - 0.1), "metal_bare")
        # Door control on the cabin side; first-aid locker and extinguisher beside it.
        box((BULKHEAD_F - 0.055, DOOR_HALF + 0.22, 1.10), (BULKHEAD_F - 0.03, DOOR_HALF + 0.42, 1.46), "metal_dark")
        box((BULKHEAD_F - 0.06, DOOR_HALF + 0.24, 1.22), (BULKHEAD_F - 0.055, DOOR_HALF + 0.40, 1.43), "screen", kind="raw")
        box((BULKHEAD_F - 0.06, DOOR_HALF + 0.25, 1.125), (BULKHEAD_F - 0.055, DOOR_HALF + 0.31, 1.185), "light_green", kind="raw")
        box((BULKHEAD_F - 0.10, -DOOR_HALF - 0.50, 1.10), (BULKHEAD_F - 0.03, -DOOR_HALF - 0.20, 1.50), "interior_panel")
        box((BULKHEAD_F - 0.104, -DOOR_HALF - 0.40, 1.24), (BULKHEAD_F - 0.10, -DOOR_HALF - 0.30, 1.36), "light_red", kind="raw")
        cyl((BULKHEAD_F - 0.11, -DOOR_HALF - 0.36, 0.30), (BULKHEAD_F - 0.11, -DOOR_HALF - 0.36, 0.78), 0.065, "hull_accent", n=14)
        cyl((BULKHEAD_F - 0.11, -DOOR_HALF - 0.36, 0.78), (BULKHEAD_F - 0.11, -DOOR_HALF - 0.36, 0.86), 0.025, "metal_dark", n=10)
        box((BULKHEAD_F - 0.05, -DOOR_HALF - 0.44, 0.45), (BULKHEAD_F - 0.03, -DOOR_HALF - 0.28, 0.50), "metal_dark")


def boom_stations():
    return [(2.62, 2.26, 1.90, 0.40, 0.48), (1.9, 2.33, 1.93, 0.47, 0.55), (1.0, BOOM_R, 1.95, 0.50, 0.58),
            (-1.4, BOOM_R, 1.95, 0.50, 0.58), (-3.8, BOOM_R, 1.95, 0.50, 0.58), (-6.4, BOOM_R, 2.03, 0.42, 0.50),
            (-9.2, BOOM_R, 2.16, 0.34, 0.42), (-10.5, BOOM_R, 2.22, 0.27, 0.34)]


def build_booms():
    """The tail booms: each starts as a shoulder intake beside the cockpit bulkhead and runs aft to a fin."""
    stations = boom_stations()
    rings = [chamfer_ring(f, r, u, w, h, min(w, h) * 0.5) for f, r, u, w, h in stations]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    rng = random.Random(21)

    def paint(point, normal, rng):
        if normal.z < -0.3:
            return "hull_secondary"
        return "hull_secondary" if rng.random() < 0.05 else "hull_primary"
    armor(loft, (0.12, 4, 0, 8), rng, paint, max_size=2.0, min_size=0.5, vents=0.05)
    armor(loft, (4, 7, 0, 8), rng, paint, max_size=1.7, min_size=0.45, vents=0.10)
    # Shoulder intake: a cowl round the open front of the boom, splitter vanes inside.
    f, r, u, w, h = stations[0]
    lip_out = chamfer_ring(f - 0.10, r, u, w * 1.07, h * 1.06, min(w, h) * 0.5)
    lip_in = chamfer_ring(f - 0.10, r, u, w * 0.84, h * 0.86, min(w, h) * 0.42)
    ring_frame(lip_out, lip_in, (0.52, 0, 0), "metal_dark")
    front_out = chamfer_ring(f + 0.42, r, u, w * 1.075, h * 1.065, min(w, h) * 0.5)
    front_in = chamfer_ring(f + 0.42, r, u, w * 0.95, h * 0.96, min(w, h) * 0.46)
    ring_frame(front_out, front_in, (0.035, 0, 0), "hull_accent")
    for dr in (-0.13, 0.13):
        box((f - 0.02, r + dr - 0.014, u - h * 0.86), (f + 0.36, r + dr + 0.014, u + h * 0.86), "metal_bare")
    box((f - 0.04, r - w * 0.84, u - 0.012), (f + 0.30, r + w * 0.84, u + 0.012), "metal_bare")
    grille((f - 0.03, r - w * 0.8, u - h * 0.8), (f + 0.005, r + w * 0.8, u + h * 0.8), 2, pitch=0.07)
    # Auxiliary thruster in the end of each boom.
    f, r, u, w, h = stations[-1]
    with placed((f, r, u)):
        revolve((0, 0, 0), (1, 0, 0), [(0.06, 0.24), (-0.10, 0.25), (-0.42, 0.21), (-0.44, 0.17), (-0.12, 0.19), (0.06, 0.19)],
                ["metal_bare", "metal_dark", "metal_dark", "armor_dark", "armor_dark", "armor_dark"], n=20, loop=True)
        cyl((-0.02, 0, 0), (-0.14, 0, 0), 0.19, "engine_glow", n=20, kind="raw")
        revolve((0, 0, 0), (1, 0, 0), [(-0.14, 0.07), (-0.24, 0.06), (-0.36, 0.0)], "metal_dark", n=12)
    for side in (-1, 1):
        NOZZLES.append({"name": "boom_aux_" + ("left" if side < 0 else "right"), "point": [round(f - 0.44, 3), side * r, u],
                        "direction": [-1.0, 0.0, 0.0], "radius": 0.19})
    # Formation light strips along the outboard side, and thruster clusters near the tail.
    for f0 in (-0.6, -5.4):
        with on_surface(loft, 3.0 if f0 > -1 else 4.6, 1.5, lift=0.03):
            box((-0.42, -0.04, -0.03), (0.42, 0.04, 0.012), "metal_dark")
            lamp("formation", "light_white", (-0.38, -0.022, 0.012), (0.38, 0.022, 0.018))
    with on_surface(loft, 6.55, 1.5, lift=0.03):
        rcs_block()
    with on_surface(loft, 6.55, 3.5, lift=0.03):
        rcs_block()
    return loft


def build_gear_pods():
    """Low pods along the cabin's lower edge: they house the main landing gear."""
    stations = [(2.5, 1.93, 0.00, 0.08, 0.12), (1.6, 2.20, 0.02, 0.36, 0.42), (0.5, 2.32, 0.03, 0.46, 0.52),
                (-3.0, 2.32, 0.03, 0.46, 0.52), (-3.9, 2.24, 0.08, 0.36, 0.42), (-4.6, 2.08, 0.15, 0.12, 0.18)]
    rings = [chamfer_ring(f, r, u, w, h, min(w, h) * 0.45) for f, r, u, w, h in stations]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    rng = random.Random(22)
    paint = lambda p, n, rng: "armor_dark" if n.z < -0.8 else "hull_secondary"
    armor(loft, (0, 1.25, 0, 8), rng, paint, max_size=1.3, min_size=0.4, heights=(0.03, 0.045))
    armor(loft, (1.25, 1.85, 2, 9), rng, paint, max_size=1.3, min_size=0.4, heights=(0.03, 0.045))
    slats(loft, (1.27, 1.83, 1.06, 1.94), count=7, height=0.035, along_a=True)                       # heat exchanger on the pod's flank
    armor(loft, (1.85, 5, 0, 8), rng, paint, max_size=1.25, min_size=0.4, heights=(0.03, 0.045), vents=0.07, bolts=0.45, details=0.45)
    # An accent line low along the flank, and stencilled labels by the refuelling point.
    for a0, a1 in ((2.02, 2.34), (2.34, 2.66), (2.66, 2.98)):
        plate(loft, (a0, a1, 1.10, 1.20), "hull_accent", height=0.053, gap=0.006)
    with on_surface(loft, 2.69, 1.72, lift=0.047):
        for i, length in enumerate((0.20, 0.12, 0.16)):
            box((-0.10, -0.045 + i * 0.03, -0.01), (-0.10 + length, -0.045 + i * 0.03 + 0.015, 0.0015), "decal_dark", kind="raw")
    with on_surface(loft, 2.86, 1.5, lift=0.047):
        for i in range(4):
            box((-0.12 + i * 0.06, -0.10, -0.01), (-0.09 + i * 0.06, 0.10, 0.0015), "hazard" if i % 2 == 0 else "decal_dark", kind="raw")
    # Refuelling point with a hazard ring, and tie-down eyes along the lower edge.
    with on_surface(loft, 2.78, 1.5, lift=0.045):
        revolve((0, 0, 0), (0, 0, 1), [(-0.02, 0.13), (0.012, 0.13), (0.012, 0.10), (-0.02, 0.10)], "hazard", n=20, loop=True)
        revolve((0, 0, 0), (0, 0, 1), [(-0.02, 0.10), (0.006, 0.10), (0.012, 0.085), (0.012, 0.0)], "metal_bare", n=20)
        box((-0.06, -0.012, 0.012), (0.06, 0.012, 0.022), "metal_dark", kind="fine")
    for a in (2.1, 2.5, 2.9):
        with on_surface(loft, a, 0.5, lift=0.045):
            revolve((0, 0, 0.03), (1, 0, 0), [(-0.012, 0.045), (0.012, 0.045), (0.012, 0.025), (-0.012, 0.025)], "metal_bare", n=10, loop=True, kind="raw")
    # A boarding step and grab rail on the pod, below the cabin window.
    box((-0.75, 2.74, 0.20), (-0.15, 2.92, 0.24), "metal_dark")
    for f in (-0.70, -0.20):
        bar((f, 2.70, 0.10), (f, 2.90, 0.21), 0.03, 0.03, "metal_dark")


def wing_section(r, le, te, u, thick):
    chord = le - te
    return [V(le, r, u + 0.05), V(le - 0.18 * chord, r, u + thick / 2), V(le - 0.58 * chord, r, u + thick / 2), V(te, r, u + 0.035),
            V(te, r, u - 0.035), V(le - 0.58 * chord, r, u - thick * 0.4), V(le - 0.18 * chord, r, u - thick * 0.4), V(le, r, u - 0.05)]


def build_wings():
    """Stub wings from the booms out to the engine nacelles."""
    stations = [(2.55, 1.35, -3.05, 2.06, 0.50), (3.45, 1.05, -2.75, 1.98, 0.46), (4.20, 0.80, -2.50, 1.91, 0.42), (4.80, 0.60, -2.30, 1.86, 0.40)]
    rings = [wing_section(*s) for s in stations]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    rng = random.Random(23)
    armor(loft, (0.3, 2.75, 0, 1), rng, "hull_secondary", max_size=2.2, min_size=0.5, bolts=0.4)   # the nose of the wing
    armor(loft, (0.3, 2.75, 1, 2), rng, hull_paint, max_size=1.5, min_size=0.4, vents=0.10)       # top, over the spar
    for a0, a1 in ((0.32, 1.5), (1.5, 2.72)):                                                    # flaps along the trailing edge
        plate(loft, (a0, a1, 2.06, 2.97), "hull_primary", height=0.045, gap=0.02)
    armor(loft, (0.3, 2.75, 4, 7), rng, "hull_secondary", max_size=1.6, min_size=0.4)            # underside
    plate(loft, (0.3, 2.75, 7, 8), "metal_dark", height=0.02)                                    # leading edge strip
    plate(loft, (0.3, 2.75, 3, 4), "metal_dark", height=0.015)                                   # trailing edge
    # On top: a dark walkway strip beside the boom, a filler cap, and a row of vortex generators.
    for a in (0.42, 0.56):
        with on_surface(loft, a, 1.5, lift=0.047, forward=(1, 0, 0)):
            box((-0.75, -0.025, -0.02), (0.75, 0.025, 0.002), "decal_dark", kind="raw")
    with on_surface(loft, 1.9, 1.3, lift=0.045):
        revolve((0, 0, 0), (0, 0, 1), [(-0.02, 0.09), (0.008, 0.09), (0.012, 0.075), (0.012, 0.0)], "metal_bare", n=16)
        revolve((0, 0, 0), (0, 0, 1), [(-0.02, 0.115), (0.004, 0.115), (0.004, 0.09), (-0.02, 0.09)], "hazard", n=16, loop=True)
    for i in range(9):
        with on_surface(loft, 0.5 + i * 0.26, 0.45, lift=0.045, forward=(1, 0.25 if i % 2 else -0.25, 0)):
            prism([V(0.05, -0.004, -0.01), V(-0.06, -0.004, -0.01), V(-0.06, -0.004, 0.035), V(0.02, -0.004, 0.035)], (0, 0.008, 0), "metal_dark", kind="raw")
    # Flap hinges and their fairings under the wing.
    for a in (0.6, 1.25, 1.75, 2.45):
        p = loft.point(a, 5.0)
        hexa([p + Vector(o) for o in ((0.55, -0.045, 0.0), (0.55, 0.045, 0.0), (0.45, 0.045, -0.10), (0.45, -0.045, -0.10),
                                      (-0.75, -0.035, 0.03), (-0.75, 0.035, 0.03), (-0.65, 0.035, -0.06), (-0.65, -0.035, -0.06))], "metal_dark")
    # The pivot the nacelle turns on: a stout tube through the wing tip with a bolted collar.
    with placed((NAC_F, 0.0, NAC_U)):
        cyl((0, 4.35, 0), (0, NAC_R - 0.9, 0), 0.50, "metal_dark", n=28, kind="round")
        revolve((0, 4.28, 0), (0, 1, 0), [(0.0, 0.62), (0.08, 0.62), (0.12, 0.57), (0.12, 0.46), (0.0, 0.46)], "metal_bare", n=32, loop=True)
        revolve((0, 4.50, 0), (0, 1, 0), [(0.0, 0.56), (0.06, 0.56), (0.06, 0.46), (0.0, 0.46)], "hazard", n=32, loop=True)
        for i in range(14):
            a = 2 * math.pi * i / 14
            fastener((math.cos(a) * 0.59, 4.28, math.sin(a) * 0.59), (0, -1, 0), radius=0.02, slot="metal_dark")
    return loft


def build_nacelle():
    """One engine nacelle, built along its own axis round its pivot point. It is one rigid unit:
    intake lip, fan, body, nozzle petals and the glowing core."""
    with placed((NAC_F, NAC_R, NAC_U)):
        stations = [(2.55, 0.95, 0.95, 2.0), (2.0, 1.00, 1.00, 2.0), (1.2, 1.04, 1.00, 3.2), (0.2, 1.04, 1.00, 4.0),
                    (-1.2, 1.02, 0.98, 4.0), (-2.0, 0.92, 0.90, 2.8), (-2.5, 0.84, 0.84, 2.0)]
        rings = [super_ring(f, rr, ru, p) for f, rr, ru, p in stations]
        # The core is hollow at the front: its skin turns in at the intake and runs back to a floor
        # behind the fan (a flat cap across the mouth would hide the fan).
        loft_solid([super_ring(2.10, 0.80, 0.80, 2.0), super_ring(2.55, 0.80, 0.80, 2.0)] + rings, "armor_dark")
        loft = Loft(rings)
        rng = random.Random(31)
        curved = dict(kind="curve", min_size=0.45)
        armor(loft, (0, 1, 0, 32), rng, "hull_secondary", max_size=2.2, chamfers=0.0, heights=(0.03,), details=0.0, **curved)
        for b in range(0, 32, 4):
            plate(loft, (1.0, 1.2, b, b + 4), "hull_accent", height=0.04, gap=0.008, kind="curve")
        armor(loft, (1.2, 4.6, 0, 32), rng, hull_paint, max_size=1.9, vents=0.06, bolts=0.45, **curved)
        armor(loft, (4.6, 6, 0, 32), rng, "metal_dark", max_size=1.2, chamfers=0.0, details=0.0, **curved)

        # Intake: a bright lip, the duct behind it (a warning ring, then the rub strip the fan turns
        # in), the fan itself and its spinner. The fan has fourteen bright, twisted blades with dark
        # gaps between them, in front of a ring of dark guide vanes.
        axis = (1, 0, 0)
        revolve((0, 0, 0), axis, [(2.44, 1.022), (2.74, 0.985), (2.93, 0.91), (2.97, 0.85), (2.91, 0.78), (2.76, 0.761), (2.725, 0.758),
                                  (2.47, 0.742), (2.24, 0.728), (2.16, 0.728), (2.16, 0.80)],
                ["metal_bare", "metal_bare", "metal_bare", "metal_bare", "metal_dark", "hull_accent", "metal_dark", "metal_bare",
                 "metal_dark", "metal_dark", "metal_dark"], n=48, loop=True)
        cyl((2.08, 0, 0), (2.19, 0, 0), 0.76, "metal_dark", n=24, kind="raw")
        revolve((0, 0, 0), axis, [(2.19, 0.27), (2.46, 0.262), (2.60, 0.215), (2.74, 0.135), (2.83, 0.05), (2.85, 0.0)],
                ["metal_dark", "metal_dark", "metal_dark", "hull_accent", "hull_accent"], n=24)
        e1, e2 = Vector((0, 1, 0)), Vector((0, 0, 1))
        for i in range(9):
            a = 2 * math.pi * (i + 0.5) / 9
            radial = e1 * math.cos(a) + e2 * math.sin(a)
            bar(Vector((2.215, 0, 0)) + radial * 0.25, Vector((2.215, 0, 0)) + radial * 0.74, 0.02, 0.05, "armor_dark", up=(1, 0, 0), kind="raw")
        blades = 14
        for i in range(blades):
            a = 2 * math.pi * i / blades
            radial = e1 * math.cos(a) + e2 * math.sin(a)
            tangent = -e1 * math.sin(a) + e2 * math.cos(a)
            rings = []
            # (radius, pitch away from the axis in degrees, half chord, lean round the disc)
            for radius, pitch, chord, lean in ((0.235, 30.0, 0.078, 0.0), (0.48, 44.0, 0.128, 0.04), (0.715, 54.0, 0.150, 0.02)):
                c, t = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
                along, across = Vector((1, 0, 0)) * c + tangent * t, Vector((1, 0, 0)) * t - tangent * c
                centre = Vector((2.345, 0, 0)) + radial * radius + tangent * lean
                thick = 0.011 if radius < 0.6 else 0.007
                rings.append([centre + along * chord * sc + across * thick * st for sc, st in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            loft_solid(rings, "metal_bare", kind="fine")

        # Nozzle: shroud ring, sixteen petals, the liner inside them, the glowing core and its plug.
        revolve((0, 0, 0), axis, [(-2.34, 0.875), (-2.62, 0.865), (-2.70, 0.80), (-2.70, 0.70), (-2.34, 0.70)],
                ["metal_bare", "metal_bare", "metal_dark", "armor_dark", "armor_dark"], n=48, loop=True)
        petals = 16
        for i in range(petals):
            a0, a1 = 2 * math.pi * (i + 0.06) / petals, 2 * math.pi * (i + 0.94) / petals
            corners = []
            for f, radius in ((-2.60, 0.80), (-3.36, 0.635)):
                for a, rad in ((a0, radius), (a1, radius), (a1, radius - 0.035), (a0, radius - 0.035)):
                    corners.append(Vector((f, 0, 0)) + (e1 * math.cos(a) + e2 * math.sin(a)) * rad)
            hexa(corners, "metal_dark", kind="hard")
            if i % 2 == 0:
                am = (a0 + a1) / 2
                radial = e1 * math.cos(am) + e2 * math.sin(am)
                cyl(Vector((-2.56, 0, 0)) + radial * 0.895, Vector((-3.02, 0, 0)) + radial * 0.745, 0.016, "metal_bare", n=6, kind="raw")
        revolve((0, 0, 0), axis, [(-2.50, 0.765), (-3.33, 0.60), (-3.33, 0.575), (-2.50, 0.70)], "armor_dark", n=32, loop=True, kind="raw")
        cyl((-2.56, 0, 0), (-2.76, 0, 0), 0.71, "engine_glow", n=32, kind="raw")
        revolve((0, 0, 0), axis, [(-2.76, 0.30), (-2.98, 0.26), (-3.26, 0.0)], "metal_dark", n=20)
        revolve((0, 0, 0), axis, [(-2.78, 0.52), (-2.86, 0.52), (-2.86, 0.46), (-2.78, 0.46)], "metal_dark", n=32, loop=True)
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            radial = e1 * math.cos(a) + e2 * math.sin(a)
            bar(Vector((-2.84, 0, 0)) + radial * 0.26, Vector((-2.84, 0, 0)) + radial * 0.70, 0.02, 0.10, "metal_dark", up=(1, 0, 0), kind="raw")

        # A raised fairing along the top of the nacelle with a heat-exchanger grille at its tail.
        hexa([V(1.25, -0.20, 0.96), V(1.25, 0.20, 0.96), V(1.05, 0.26, 1.16), V(1.05, -0.26, 1.16),
              V(-1.75, -0.24, 0.93), V(-1.75, 0.24, 0.93), V(-1.45, 0.26, 1.16), V(-1.45, -0.26, 1.16)], "hull_secondary", kind="plate")
        grille((-1.30, -0.20, 1.155), (-0.55, 0.20, 1.175), 0, pitch=0.06)
        box((0.10, -0.18, 1.15), (0.85, 0.18, 1.18), "hull_primary", kind="plate")
        # Fins on the nacelle: a stub winglet outboard (it carries the navigation light) and a strake below.
        winglet = [wing_section(0.95, -0.35, -2.05, 0.0, 0.22), wing_section(1.45, -0.75, -2.05, 0.0, 0.16), wing_section(1.95, -1.25, -2.10, 0.0, 0.10)]
        loft_solid(winglet, "armor_dark")
        wl = Loft(winglet)
        armor(wl, (0, 2, 0, 3), rng, "hull_primary", max_size=1.4, min_size=0.4, bolts=0.0)
        armor(wl, (0, 2, 4, 7), rng, "hull_secondary", max_size=1.4, min_size=0.4, bolts=0.0)
        plate(wl, (0, 2, 7, 8), "metal_dark", height=0.015)
        prism([V(-0.3, -0.05, -0.95), V(-2.0, -0.05, -0.90), V(-2.25, -0.05, -1.42), V(-1.5, -0.05, -1.48)], (0, 0.10, 0), "hull_secondary", kind="plate")
        box((-1.38, 1.90, -0.05), (-1.86, 1.955, 0.05), "metal_dark")
        with on_surface(loft, 1.6, 31.9, lift=0.035):
            rcs_block()
        with on_surface(loft, 1.6, 24.0, lift=0.035):
            rcs_block()
    # Navigation lights on the winglet tips: red to port (left), green to starboard (right).
    with mirrored(False):
        for side, slot in ((-1, "light_red"), (1, "light_green")):
            r = side * (NAC_R + 1.955)
            lamp("nav_" + ("red_port" if side < 0 else "green_starboard"), slot, (NAC_F - 1.84, r, NAC_U - 0.04), (NAC_F - 1.40, r + side * 0.012, NAC_U + 0.04))
    for side in (-1, 1):
        NOZZLES.append({"name": "nacelle_" + ("left" if side < 0 else "right"), "point": [round(NAC_F - 3.36, 3), side * NAC_R, NAC_U],
                        "direction": [-1.0, 0.0, 0.0], "radius": 0.6,
                        "pivot": [NAC_F, side * NAC_R, NAC_U], "pivot_axis": [0.0, 1.0, 0.0]})


FIN_ROOT = dict(le=-8.25, te=-10.55, r=BOOM_R, u=2.25, thick=0.22)
FIN_TIP = dict(le=-10.0, te=-11.15, r=BOOM_R - 0.98, u=4.72, thick=0.12)


def fin_section(t):
    le, te = lerp(FIN_ROOT["le"], FIN_TIP["le"], t), lerp(FIN_ROOT["te"], FIN_TIP["te"], t)
    r, u, thick = lerp(FIN_ROOT["r"], FIN_TIP["r"], t), lerp(FIN_ROOT["u"], FIN_TIP["u"], t), lerp(FIN_ROOT["thick"], FIN_TIP["thick"], t)
    chord = le - te
    return [V(le, r + 0.03, u), V(le - 0.28 * chord, r + thick / 2, u), V(le - 0.72 * chord, r + thick / 2, u), V(te, r + 0.02, u),
            V(te, r - 0.02, u), V(le - 0.72 * chord, r - thick / 2, u), V(le - 0.28 * chord, r - thick / 2, u), V(le, r - 0.03, u)]


def build_tail():
    """Twin fins leaning in over the ramp, bridged by a tailplane: an arch you walk under."""
    rings = [fin_section(t) for t in (0.0, 0.2, 0.62, 1.0)]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    rng = random.Random(41)
    for b0, b1 in ((0, 3), (4, 7)):
        armor(loft, (0.12, 2.5, b0, b0 + 2), rng, hull_paint, max_size=1.7, min_size=0.45, bolts=0.3)
        plate(loft, (0.12, 1.0, b0 + 2, b1) if b0 == 0 else (0.12, 1.0, b0, b0 + 1), "hull_primary", height=0.04, gap=0.016)   # rudder, lower
        plate(loft, (1.0, 2.5, b0 + 2, b1) if b0 == 0 else (1.0, 2.5, b0, b0 + 1), "hull_primary", height=0.04, gap=0.016)    # rudder, upper
        armor(loft, (2.5, 3, b0, b1), rng, "hull_accent", max_size=3.0, min_size=0.8, bolts=0.0, chamfers=0.0)
    plate(loft, (0.12, 3, 7, 8), "metal_dark", height=0.015)
    plate(loft, (0.12, 3, 3, 4), "metal_dark", height=0.015)
    with on_surface(loft, 1.6, 1.5, lift=0.03):
        box((-0.40, -0.05, -0.03), (0.40, 0.05, 0.012), "metal_dark")
        lamp("formation", "light_white", (-0.36, -0.025, 0.012), (0.36, 0.025, 0.018))
    # Tailplane across the fin tips.
    tip_r, tip_u = FIN_TIP["r"], FIN_TIP["u"]
    span = [(-tip_r - 0.75, -10.55, -11.25, 0.08), (-tip_r, -9.95, -11.25, 0.14), (0.0, -9.75, -11.25, 0.16),
            (tip_r, -9.95, -11.25, 0.14), (tip_r + 0.75, -10.55, -11.25, 0.08)]
    sections = [wing_section(r, le, te, tip_u + 0.02, thick) for r, le, te, thick in span]
    with mirrored(False):
        loft_solid(sections, "armor_dark")
    half = Loft(sections[2:])
    armor(half, (0.01, 2, 0, 2), rng, hull_paint, max_size=1.6, min_size=0.4, bolts=0.0)
    plate(half, (0.01, 1.0, 2, 3), "hull_primary", height=0.035, gap=0.014)            # elevator
    plate(half, (1.0, 2, 2, 3), "hull_secondary", height=0.03)
    armor(half, (0.01, 2, 4, 7), rng, "hull_secondary", max_size=1.6, min_size=0.4, bolts=0.0)
    plate(half, (0.01, 2, 7, 8), "metal_dark", height=0.012)
    plate(half, (0.01, 2, 3, 4), "metal_dark", height=0.012)
    with mirrored(False):
        # White tail light, and a whip aerial on top.
        box((-11.31, -0.10, tip_u - 0.03), (-11.24, 0.10, tip_u + 0.07), "metal_dark")
        lamp("nav_white_tail", "light_white", (-11.318, -0.07, tip_u - 0.01), (-11.31, 0.07, tip_u + 0.05))
        cyl((-10.6, 0, tip_u + 0.09), (-10.6, 0, tip_u + 0.15), 0.035, "metal_dark", n=10)
        cyl((-10.6, 0, tip_u + 0.15), (-10.95, 0, tip_u + 1.25), 0.011, "metal_dark", n=6, kind="raw")
    return loft


def ramp_frame():
    """The ramp's own frame: local F runs down the deck from the hinge, local U is square to the deck."""
    drop = GEAR - 0.03
    angle = math.atan2(drop, RAMP_RUN)
    length = math.hypot(drop, RAMP_RUN)
    return placed((RAMP_HINGE_F, 0.0, 0.0), forward=(-math.cos(angle), 0.0, -math.sin(angle)), up=(-math.sin(angle), 0.0, math.cos(angle))), length, angle


RAMP_SPLIT = 2.46              # the ramp folds in two here: the inner leaf, hinge to here, is the rear door when shut
RAMP_FOLD_LIFT = 0.07          # the fold's hinge line stands this far above the deck (so the leaves fold deck to deck)


def ramp_closed_deg():
    """How far the ramp turns up about its hinge to stand in the rear door frame, which leans aft by REAR_RAKE."""
    _, _, angle = ramp_frame()
    down = math.atan2(-math.sin(angle), -math.cos(angle))           # aft and down, in the (f, u) plane
    shut = math.atan2(1.0, -REAR_RAKE)                              # up the raked frame
    return math.degrees(down - shut) % 360.0


def build_ramp():
    """The rear loading ramp, lowered. Its deck is the walking surface from the ground to the cabin. It
    is two leaves hinged across the middle: to close, the outer leaf folds back onto the inner one, deck to
    deck, and the pair swings up about the floor's edge into the door frame, the inner leaf's armoured
    underside outward. It is as wide as the cabin floor, so shut it seals the doorway."""
    frame, length, angle = ramp_frame()
    w = RAMP_HALF
    bottom = lambda f: lerp(-0.20, -0.03, f / length)                # the slab is a wedge, thick at the hinge
    rib = lambda f: (lerp(-0.26, -0.08, (f - 0.15) / (length * 0.8 - 0.15)), lerp(-0.19, -0.05, (f - 0.15) / (length * 0.8 - 0.15)))
    leaves = (("ramp_inner", 0.0, RAMP_SPLIT - 0.003), ("ramp_outer", RAMP_SPLIT + 0.003, length))
    for name, f0, f1 in leaves:
        with moving(name), frame, mirrored(False):
            hexa([V(f0, -w, bottom(f0)), V(f0, w, bottom(f0)), V(f0, w, -0.02), V(f0, -w, -0.02),
                  V(f1, -w, bottom(f1)), V(f1, w, bottom(f1)), V(f1, w, -0.02), V(f1, -w, -0.02)], "armor_dark")
            # Deck plates: their tops are the walking surface.
            f = f0
            while f < f1 - 0.01:
                g = min(f + 0.9, f1)
                box((f + 0.004, -w + 0.18, -0.025), (g - 0.004, w - 0.18, 0.0), "floor_grate")
                for side in (-1, 1):
                    box((f + 0.004, side * (w - 0.172), -0.025), (g - 0.004, side * w, 0.0), "hazard")
                f = g
            # Ribs and armour under the deck (the inner leaf's are the outside of the rear door when it is shut).
            a, b = max(f0 + 0.15, 0.15), min(f1 - 0.08, length * 0.8)
            if b > a + 0.2:
                for r in (-1.15, -0.45, 0.45, 1.15):
                    (a0, a1), (b0, b1) = rib(a), rib(b)
                    hexa([V(a, r - 0.05, a0), V(a, r + 0.05, a0), V(a, r + 0.05, a1), V(a, r - 0.05, a1),
                          V(b, r - 0.05, b0), V(b, r + 0.05, b0), V(b, r + 0.05, b1), V(b, r - 0.05, b1)], "metal_dark")
            # Low kerbs each side.
            for side in (-1, 1):
                box((max(f0, 0.25), side * w, -0.04), (min(f1, length - 0.1), side * (w + 0.06), 0.06), "metal_dark")
            if name == "ramp_inner":
                # Hinge knuckles at the floor's edge, and the inner half of the fold's.
                for r in (-1.25, -0.42, 0.42, 1.25):
                    cyl((0.02, r - 0.16, -0.10), (0.02, r + 0.16, -0.10), 0.075, "metal_bare", n=14)
            # The fold's hinge: knuckles on its line, outboard of the kerbs (nothing on the deck to trip on),
            # the inner leaf's next to the kerb and the outer leaf's beyond them.
            reach = (w + 0.06, w + 0.11) if name == "ramp_inner" else (w + 0.11, w + 0.16)
            for side in (-1, 1):
                cyl((RAMP_SPLIT, side * reach[0], RAMP_FOLD_LIFT), (RAMP_SPLIT, side * reach[1], RAMP_FOLD_LIFT), 0.05, "metal_bare", n=12)
                lug = (RAMP_SPLIT - 0.16, RAMP_SPLIT - 0.003) if name == "ramp_inner" else (RAMP_SPLIT + 0.003, RAMP_SPLIT + 0.16)
                box((lug[0], side * reach[0], -0.06), (lug[1], side * reach[1], RAMP_FOLD_LIFT), "metal_dark")
    # Toe plate: a thin wedge from the end of the deck down to the ground.
    foot = RAMP_HINGE_F - RAMP_RUN
    with moving("ramp_outer"), mirrored(False):
        hexa([V(foot + 0.01, -w, -GEAR), V(foot + 0.01, w, -GEAR), V(foot + 0.01, w, -GEAR + 0.031), V(foot + 0.01, -w, -GEAR + 0.031),
              V(foot - 0.14, -w, -GEAR), V(foot - 0.14, w, -GEAR), V(foot - 0.14, w, -GEAR + 0.006), V(foot - 0.14, -w, -GEAR + 0.006)], "metal_bare")
    # Grab rails on the door frame, either side of the opening.
    rake = lambda u: RAMP_HINGE_F - REAR_RAKE * u - 0.02
    handhold((rake(0.75), 1.86, 0.75), (rake(1.25), 1.86, 1.25), (-1, 0, 0.24), slot="hazard")


def gear_leg(top, twin=False, parts=None):
    """One landing gear leg, built upward from the middle of its foot on the ground. `top` is how
    far above the ground the leg disappears into the hull. `parts` names the moving part each piece
    belongs to: "foot" (pads, axle and hubs), "links" (the torque scissor), "brace" (the drag brace)
    and "leg" (the strut and everything else on it)."""
    parts = parts or {}
    part = lambda piece: moving(parts.get(piece, parts.get("leg", "")))
    # Feet: sled pads with turned-up toes and heels, rubber soles, side rails and stiffening ribs,
    # each on an ankle block.
    pads = ((-0.37, 0.37),) if not twin else ((-0.64, -0.10), (0.10, 0.64))
    foot = part("foot")
    foot.__enter__()
    for r0, r1 in pads:
        box((-0.52, r0, 0.035), (0.52, r1, 0.13), "armor_dark")
        for way, reach, lift in ((1, 0.74, 0.14), (-1, 0.70, 0.12)):        # toe, then heel
            hexa([V(way * 0.52, r0, 0.035), V(way * 0.52, r1, 0.035), V(way * 0.52, r1, 0.13), V(way * 0.52, r0, 0.13),
                  V(way * reach, r0 + 0.07, lift), V(way * reach, r1 - 0.07, lift), V(way * (reach - 0.02), r1 - 0.07, lift + 0.05),
                  V(way * (reach - 0.02), r0 + 0.07, lift + 0.05)], "armor_dark")
        box((-0.50, r0 + 0.03, 0.0), (0.50, r1 - 0.03, 0.04), "rubber", kind="raw")
        for r in (r0, r1):                                                   # rails along both edges, bolted on
            box((-0.47, r - 0.018, 0.06), (0.47, r + 0.018, 0.155), "metal_dark")
            for f in (-0.36, -0.12, 0.12, 0.36):
                fastener((f, r + 0.018 * sgn(r - (r0 + r1) / 2), 0.11), (0, sgn(r - (r0 + r1) / 2), 0), radius=0.014, slot="metal_bare")
        box((0.40, r0 + 0.03, 0.128), (0.50, r1 - 0.03, 0.136), "hazard", kind="raw")
        mid = (r0 + r1) / 2
        for r in (r0 + 0.12, r1 - 0.12):
            box((-0.38, r - 0.025, 0.13), (0.38, r + 0.025, 0.16), "metal_dark")
        hexa([V(0.34, mid - 0.13, 0.13), V(0.34, mid + 0.13, 0.13), V(-0.34, mid + 0.13, 0.13), V(-0.34, mid - 0.13, 0.13),
              V(0.13, mid - 0.10, 0.27), V(0.13, mid + 0.10, 0.27), V(-0.13, mid + 0.10, 0.27), V(-0.13, mid - 0.10, 0.27)], "metal_dark")
    span = 0.25 if not twin else 0.62
    axle = 0.27
    cyl((0, -span, axle), (0, span, axle), 0.095, "metal_bare", n=18)
    for r in (-span, span):
        cyl((0, r - 0.02 * sgn(r), axle), (0, r + 0.035 * sgn(r), axle), 0.125, "metal_dark", n=18)
    foot.__exit__()
    leg = part("leg")
    leg.__enter__()
    # Sliding piston (bright) inside the fixed strut (dark), with collars.
    sleeve = axle + (top - axle) * 0.45
    cyl((0, 0, axle), (0, 0, sleeve + 0.12), 0.088, "metal_bare", n=20)
    cyl((0, 0, sleeve), (0, 0, top + 0.25), 0.15, "metal_dark", n=20)
    for u in (sleeve - 0.01, top - 0.09):
        revolve((0, 0, u), (0, 0, 1), [(0.0, 0.185), (0.07, 0.185), (0.07, 0.13), (0.0, 0.13)], "metal_bare", n=20, loop=True)
    for i in range(8):
        a = 2 * math.pi * i / 8
        fastener((math.cos(a) * 0.16, math.sin(a) * 0.16, sleeve + 0.06), (0, 0, 1), radius=0.016, slot="metal_dark")
    # A rubber gaiter over the foot of the piston.
    boot, profile = axle + 0.085, []
    for k in range(5):
        profile += [(boot + k * 0.034, 0.100), (boot + k * 0.034 + 0.017, 0.128)]
    revolve((0, 0, 0), (0, 0, 1), [(boot - 0.01, 0.0)] + profile + [(boot + 0.17, 0.100), (boot + 0.18, 0.0)], "rubber", n=16)
    # Torque links: a scissor in front of the strut.
    elbow = V(0.46, 0, (sleeve + axle) / 2 + 0.06)
    with part("links"):
        for r in (-0.08, 0.08):
            bar(V(0.13, r, sleeve + 0.04), elbow + Vector((0, r, 0)), 0.035, 0.085, "metal_dark", up=(0, 1, 0))
            bar(elbow + Vector((0, r, 0)), V(0.09, r, axle + 0.03), 0.035, 0.085, "metal_dark", up=(0, 1, 0))
        cyl(elbow + Vector((0, -0.12, 0)), elbow + Vector((0, 0.12, 0)), 0.036, "metal_bare", n=10)
    # Drag brace: a diagonal strut back up to the hull, with its own little piston.
    foot_end, hull_end = V(-0.10, 0, sleeve + 0.14), V(-0.98, 0, top + 0.08)
    with part("brace"):
        cyl(foot_end, mix(foot_end, hull_end, 0.5), 0.04, "metal_bare", n=12)
        cyl(mix(foot_end, hull_end, 0.42), hull_end, 0.065, "metal_dark", n=14)
    ball(foot_end, 0.075, "metal_dark", n=10)
    GEAR_POINTS[parts.get("brace", "")] = (world(hull_end), world(foot_end))
    if not twin:
        side_end = V(0.0, -0.66, top + 0.06)
        cyl(V(0.0, -0.11, sleeve + 0.16), side_end, 0.045, "metal_dark", n=12)
    # Hydraulic lines down the back of the strut.
    pipe([V(-0.17, 0.06, top + 0.1), V(-0.17, 0.06, sleeve + 0.05), V(-0.12, 0.09, axle + 0.12), V(-0.06, 0.13, axle + 0.02)], 0.016, "rubber", n=6, kind="raw")
    pipe([V(-0.17, -0.06, top + 0.1), V(-0.17, -0.06, sleeve + 0.2), V(-0.14, -0.08, sleeve + 0.02)], 0.013, "metal_bare", n=6, kind="raw")
    # Landing light on the strut.
    cyl((0.13, 0, top - 0.22), (0.25, 0, top - 0.22), 0.075, "metal_dark", n=14)
    cyl((0.25, 0, top - 0.22), (0.257, 0, top - 0.22), 0.06, "light_white", n=14, kind="raw")
    note_light("landing", (0.26, 0, top - 0.22))
    leg.__exit__()


GEAR_POINTS = {}      # a gear leg's drag brace: where it meets the hull, and where the strut (see PART_MOTIONS)
GEAR_MAIN_RISE = 0.61  # the main legs draw up into their pods this far, the skids left snug between the closed doors
GEAR_NOSE_HINGE_U = -0.20  # the nose leg folds back into the chin about a line across the ship at this height


def build_gear():
    main_f, main_r = -2.1, 2.34
    top = GEAR - 0.49
    with placed((main_f, main_r, -GEAR)):
        gear_leg(top, parts={"leg": "gear_main_{side}"})
        # Bay doors hanging open either side of the leg.
        for side in (-1, 1):
            with moving(("door_main_in_{side}", "door_main_out_{side}")[side > 0]):
                hexa([V(0.80, side * 0.36, top), V(-1.15, side * 0.36, top), V(-1.15, side * 0.39, top), V(0.80, side * 0.39, top),
                      V(0.72, side * 0.50, top - 0.40), V(-1.05, side * 0.50, top - 0.40), V(-1.05, side * 0.53, top - 0.40), V(0.72, side * 0.53, top - 0.40)],
                     "hull_secondary", kind="plate")
                for f in (0.45, -0.75):
                    bar(V(f, side * 0.20, top + 0.02), V(f, side * 0.44, top - 0.22), 0.025, 0.025, "metal_bare", kind="fine")
                for f in (0.55, 0.0, -0.45, -0.95):
                    bar(V(f, side * 0.345, top - 0.02), V(f, side * 0.475, top - 0.38), 0.05, 0.03, "metal_dark", kind="fine", up=(0, side, 0))
                bar(V(0.74, side * 0.515, top - 0.40), V(-1.06, side * 0.515, top - 0.40), 0.035, 0.035, "hazard", kind="fine")
        box((0.82, -0.36, top - 0.01), (-1.17, 0.36, top + 0.05), "metal_dark", kind="raw")
    top = GEAR - 0.41
    with placed((6.05, 0.0, -GEAR)), mirrored(False):
        gear_leg(top, twin=True, parts={"leg": "gear_nose", "foot": "gear_nose_foot", "brace": "gear_nose_brace"})
        for side in (-1, 1):
            with moving(("door_nose_l", "door_nose_r")[side > 0]):
                hexa([V(0.60, side * 0.30, top), V(-1.15, side * 0.30, top), V(-1.15, side * 0.33, top), V(0.60, side * 0.33, top),
                      V(0.54, side * 0.44, top - 0.34), V(-1.05, side * 0.44, top - 0.34), V(-1.05, side * 0.47, top - 0.34), V(0.54, side * 0.47, top - 0.34)],
                     "armor_dark", kind="plate")
        box((0.62, -0.30, top - 0.03), (-1.17, 0.30, top + 0.05), "metal_dark", kind="raw")


def part_motions():
    """How each moving part moves, for the report and the game (the nose's torque scissor is part of its leg). Ship space, metres, the right-hand rule
    about each axis. A part is built where it is with the ship landed and her ramp down; `drive` is what
    moves it ("ramp", "gear"), 1 being down and 0 shut or stowed. Over the drive's span `window` (the part
    is still outside it) the part goes from stowed to as built: at drive d it is turned `turns` (each a
    pivot, an axis and an angle in degrees, applied in order) and slid `slide`, all times
    1 - smoothstep((d - lo) / (hi - lo)). A part with a `parent` moves with it as well (its pivots are where
    they are as built); a `level` part keeps the way it faces and only goes where its parent takes its
    pivot; an `aim` part (a telescopic brace) turns about its first point to keep reaching its parent's
    point, and is stretched to fit."""
    motions = {}
    _, length, angle = ramp_frame()
    down = Vector((-math.cos(angle), 0.0, -math.sin(angle)))
    normal = Vector((-math.sin(angle), 0.0, math.cos(angle)))
    hinge = V(RAMP_HINGE_F, 0.0, 0.0)
    r_axis = [0.0, 1.0, 0.0]
    f_axis = [1.0, 0.0, 0.0]
    u_axis = [0.0, 0.0, 1.0]
    point = lambda p: [round(p[0], 4), round(p[1], 4), round(p[2], 4)]
    motions["ramp_inner"] = {"drive": "ramp", "window": [0.0, 0.55], "turns": [{"pivot": point(hinge), "axis": r_axis, "deg": round(ramp_closed_deg(), 3)}]}
    fold = hinge + down * RAMP_SPLIT + normal * RAMP_FOLD_LIFT
    motions["ramp_outer"] = {"drive": "ramp", "window": [0.55, 1.0], "parent": "ramp_inner", "turns": [{"pivot": point(fold), "axis": r_axis, "deg": 180.0}]}
    # The main legs draw straight up into their pods, the doors first swinging open (lowering) or last
    # swinging in round the skid (raising): about the hinge along each door's top edge, bottom inward.
    main_f, main_r, main_top = -2.1, 2.34, -0.49
    for side, sign in (("r", 1.0), ("l", -1.0)):
        motions[f"gear_main_{side}"] = {"drive": "gear", "window": [0.3, 1.0], "slide": [0.0, 0.0, GEAR_MAIN_RISE]}
        for which, out in (("in", -1.0), ("out", 1.0)):
            r = sign * (main_r + out * 0.375)
            leaning = sign * out                                  # which way (in r) the door's foot hangs out
            motions[f"door_main_{which}_{side}"] = {"drive": "gear", "window": [0.0, 0.3],
                                                    "turns": [{"pivot": point(V(main_f, r, main_top)), "axis": f_axis, "deg": 15.0 * -leaning}]}
    # The nose leg turns a quarter about its own axis, so the scissor lies across the chin, then folds
    # back into it; the pads stay level under the axle; the drag brace telescopes; the doors close flat.
    nose = V(6.05, 0.0, GEAR_NOSE_HINGE_U)
    motions["gear_nose"] = {"drive": "gear", "window": [0.3, 1.0],
                            "turns": [{"pivot": point(nose), "axis": u_axis, "deg": 90.0}, {"pivot": point(nose), "axis": r_axis, "deg": 90.0}]}
    motions["gear_nose_foot"] = {"drive": "gear", "window": [0.3, 1.0], "parent": "gear_nose", "level": True,
                                 "pivot": point(V(6.05, 0.0, -GEAR + 0.27))}
    hull_end, strut_end = GEAR_POINTS["gear_nose_brace"]
    motions["gear_nose_brace"] = {"drive": "gear", "window": [0.3, 1.0], "parent": "gear_nose",
                                  "aim": {"from": point(hull_end), "to": point(strut_end)}}
    nose_top = -0.41
    for side, sign, deg in (("r", 1.0, -110.0), ("l", -1.0, 112.0)):
        motions[f"door_nose_{side}"] = {"drive": "gear", "window": [0.0, 0.3],
                                        "turns": [{"pivot": point(V(6.05, sign * 0.315, nose_top - 0.04)), "axis": f_axis, "deg": deg}]}
    return motions


def build_chin_turret():
    """A sensor and gun turret under the nose."""
    with placed((7.75, 0.0, -0.30)), mirrored(False):
        revolve((0, 0, 0), (0, 0, 1), [(0.06, 0.36), (-0.05, 0.36), (-0.10, 0.30), (-0.10, 0.0)], "metal_dark", n=28)
        ball((0, 0, -0.32), 0.27, "hull_secondary", n=24)
        for side in (-1, 1):
            box((-0.12, side * 0.26, -0.44), (0.12, side * 0.33, -0.08), "metal_dark")
            cyl((0.05, side * 0.36, -0.36), (0.95, side * 0.36, -0.40), 0.032, "metal_dark", n=10)
            cyl((0.80, side * 0.36, -0.393), (0.98, side * 0.36, -0.401), 0.045, "metal_bare", n=10)
            box((-0.15, side * 0.30, -0.44), (0.25, side * 0.42, -0.30), "armor_dark")
        cyl((0.19, 0, -0.34), (0.275, 0, -0.35), 0.13, "metal_dark", n=20)
        cyl((0.27, 0, -0.349), (0.28, 0, -0.35), 0.105, "glass", n=20, kind="raw")
        cyl((0.16, 0.0, -0.17), (0.25, 0.0, -0.18), 0.05, "metal_bare", n=12)


def build_nose_face(outer):
    """The flat face the nose cap ends in: a bright bezel round a dark sensor window with three
    lenses behind it. All of it stands on the face; nothing reaches further forward than 4 cm."""
    ring = outer.rings[S_TIP]
    f = ring[0][0]
    middle = (ring[0][2] + ring[7][2]) / 2
    outline = list(ring) + [V(p[0], -p[1], p[2]) for p in reversed(ring[1:7])]

    def shrunk(wide, high, ahead):
        return [V(f + ahead, p[1] * wide, middle + (p[2] - middle) * high) for p in outline]

    half_w, half_h = ring[3][1], (ring[7][2] - ring[0][2]) / 2
    with mirrored(False):
        prism(shrunk(0.95, 0.92, -0.02), (0.038, 0, 0), "metal_dark", kind="plate")
        ring_frame(shrunk(0.90, 0.84, 0.0), shrunk(0.76, 0.58, 0.0), (0.034, 0, 0), "metal_bare", kind="fine")
        prism(shrunk(0.78, 0.60, 0.0), (0.024, 0, 0), "decal_dark", kind="raw")
        for r, radius in ((0.0, half_h * 0.36), (-half_w * 0.42, half_h * 0.24), (half_w * 0.42, half_h * 0.24)):
            revolve((f + 0.02, r, middle), (1, 0, 0), [(0.0, radius), (0.014, radius), (0.014, radius * 0.72), (0.006, radius * 0.72)], "metal_dark", n=14, kind="fine", loop=True)
            cyl((f + 0.02, r, middle), (f + 0.027, r, middle), radius * 0.72, "armor_dark", n=14, kind="raw")


def build_hull_fittings(outer, boom, wing, fin):
    """Thrusters, aerials, probes, steps and markings on the outside of the fuselage."""
    # Thruster clusters on the nose and on the roof at the tail.
    with on_surface(outer, S_BASE + 0.55, 2.5, lift=0.03):
        rcs_block()
    with on_surface(outer, 0.45, 5.55, lift=0.03):
        rcs_block()
    with on_surface(outer, 0.45, 1.5, lift=0.04):
        rcs_block()
    # The sensor window on the blunt face of the nose (nothing sticks out ahead of it), and a pair
    # of blade aerials under the chin.
    build_nose_face(outer)
    with on_surface(outer, 7.5, 0.6, lift=0.03, forward=(1, 0, 0)):
        blade_antenna(0.22, slot="metal_dark")
    # Boarding rungs and a grab rail up to the cockpit sill.
    for b in (2.25, 2.65, 3.05, 3.45):
        p, n = outer.point(4.42, b), outer.normal(4.42, b).normalized()
        handhold(p + n * 0.03 + Vector((0.14, 0, 0)), p + n * 0.03 + Vector((-0.14, 0, 0)), n, stand=0.07, slot="metal_bare")
    # A conduit clipped along the lower outboard edge of each boom, and a keel fairing under the cabin.
    run = [boom.point(a, 0.5) + boom.normal(a, 0.5).normalized() * 0.075 for a in (1.3, 2.0, 3.0, 4.0, 5.0, 6.0, 6.7)]
    pipe(run, 0.028, "metal_dark", n=8)
    pipe([p + Vector((0, 0.045, 0.045)) for p in run[1:-1]], 0.014, "hull_accent", n=6, kind="raw")
    for a in (1.6, 2.5, 3.5, 4.5, 5.5, 6.4):
        with on_surface(boom, a, 0.5, lift=0.03):
            box((-0.04, -0.07, -0.02), (0.04, 0.07, 0.085), "metal_bare")
    with mirrored(False):
        prism([V(3.2, -0.30, -0.52), V(2.6, -0.42, -0.52), V(-2.6, -0.42, -0.52), V(-3.1, -0.30, -0.52),
               V(-3.1, 0.30, -0.52), V(-2.6, 0.42, -0.52), V(2.6, 0.42, -0.52), V(3.2, 0.30, -0.52)], (0, 0, -0.10), "armor_dark", kind="plate")
        grille((1.2, -0.30, -0.618), (2.3, 0.30, -0.628), 0, pitch=0.07)
        grille((-2.4, -0.30, -0.618), (-1.3, 0.30, -0.628), 0, pitch=0.07)
        cyl((0.0, 0, -0.62), (0.0, 0, -0.67), 0.07, "metal_dark", n=14)
        ball((0.0, 0, -0.685), 0.055, "light_red", n=12, kind="raw")
        note_light("beacon", (0.0, 0, -0.685))
    # Access hatches with hinges and latches on the lower hull.
    for a, b in ((0.5, 2.5), (2.55, 2.5), (4.6, 2.5)):
        with on_surface(outer, a, b, lift=0.045):
            box((-0.30, -0.17, -0.02), (0.30, 0.17, 0.012), "hull_primary", kind="plate")
            for f in (-0.2, 0.2):
                cyl((f - 0.05, 0.17, 0.008), (f + 0.05, 0.17, 0.008), 0.014, "metal_bare", n=8, kind="raw")
            box((-0.04, -0.15, 0.012), (0.04, -0.09, 0.02), "metal_dark", kind="fine")
            box((-0.26, -0.03, 0.012), (-0.10, 0.03, 0.0135), "decal_dark", kind="raw")
    # Markings: unit bars on the boom, hazard bands by the intakes, a dark anti-glare panel on the nose.
    for i in range(3):
        with on_surface(boom, 2.25 + i * 0.07, 1.5, lift=0.046):
            box((-0.05, -0.30, -0.02), (0.05, 0.30, 0.003), "decal_dark", kind="raw")
    with on_surface(boom, 5.5, 1.5, lift=0.046):
        # The hull number, 101, in seven-segment strokes (it reads the same on the mirrored side).
        for i, glyph in enumerate(("0010010", "1110111", "0010010")):
            segments = [(0.0, 0.18, 0.12, 0.02), (-0.07, 0.09, 0.02, 0.10), (0.07, 0.09, 0.02, 0.10), (0.0, 0.0, 0.12, 0.02),
                        (-0.07, -0.09, 0.02, 0.10), (0.07, -0.09, 0.02, 0.10), (0.0, -0.18, 0.12, 0.02)]
            for on, (x, y, w, h) in zip(glyph, segments):
                if on == "1":
                    box((-0.35 + i * 0.22 - x - w / 2, y - h / 2, -0.02), (-0.35 + i * 0.22 - x + w / 2, y + h / 2, 0.003), "decal_dark", kind="raw")
    plate(outer, (S_BASE + 0.15, S_BASE + 1.0, 6.0, 7.0), "decal_dark", height=0.037, gap=0.035)
    # A rescue arrow and its label on the panel behind each quarter window, pointing at the canopy.
    with on_surface(outer, S_BULK + 0.21, 4.42, lift=0.041):
        prism([V(0.10, 0.0, -0.01), V(-0.05, 0.075, -0.01), V(-0.05, -0.075, -0.01)], (0, 0, 0.0115), "hazard", kind="raw")
        for i, length in enumerate((0.15, 0.10)):
            box((-0.05, -0.14 - i * 0.03, -0.01), (-0.05 + length, -0.125 - i * 0.03, 0.0012), "decal_dark", kind="raw")


def build_weapons(wing):
    """Cheek gun pods beside the cockpit and a stores pylon under each wing."""
    stations = [(4.55, 1.80, 0.27, 0.08, 0.10), (5.15, 1.73, 0.27, 0.23, 0.21), (6.4, 1.43, 0.26, 0.23, 0.21),
                (7.15, 1.19, 0.25, 0.19, 0.17), (7.45, 1.10, 0.25, 0.14, 0.13)]
    rings = [chamfer_ring(f, r, u, w, h, min(w, h) * 0.5) for f, r, u, w, h in stations]
    loft_solid(rings, "armor_dark")
    loft = Loft(rings)
    rng = random.Random(61)
    armor(loft, (0, 4, 0, 8), rng, "hull_secondary", max_size=1.3, min_size=0.35, vents=0.12, details=0.2)
    with placed((7.45, 1.10, 0.25)):
        revolve((0, 0, 0), (1, 0, 0), [(-0.05, 0.10), (0.42, 0.085), (0.42, 0.055), (-0.05, 0.055)], "metal_dark", n=14, loop=True)
        for i in range(3):
            revolve((0.08 + i * 0.11, 0, 0), (1, 0, 0), [(0.0, 0.092), (0.05, 0.092), (0.05, 0.06), (0.0, 0.06)], "metal_bare", n=14, loop=True)
        cyl((-0.05, 0, 0), (1.10, 0, 0), 0.042, "metal_dark", n=12)
        revolve((1.02, 0, 0), (1, 0, 0), [(0.0, 0.06), (0.16, 0.06), (0.16, 0.03), (0.0, 0.03)], "metal_bare", n=12, loop=True)
    # Pylon and twin-rail launcher under the wing.
    p = wing.point(1.35, 5.6)
    with placed((p[0], p[1], p[2])):
        prism([V(0.75, -0.05, 0.06), V(-0.85, -0.05, 0.06), V(-0.65, -0.05, -0.30), V(0.45, -0.05, -0.30)], (0, 0.10, 0), "hull_secondary", kind="plate")
        box((0.60, -0.27, -0.36), (-0.80, 0.27, -0.30), "metal_dark")
        for r in (-0.19, 0.19):
            box((0.55, r - 0.04, -0.41), (-0.75, r + 0.04, -0.36), "metal_bare")
            revolve((0, r, -0.52), (1, 0, 0), [(-0.95, 0.0), (-0.93, 0.085), (0.72, 0.085), (0.95, 0.05), (1.04, 0.0)],
                    ["metal_dark", "hull_primary", "hull_accent", "metal_dark"], n=14)
            for a in range(4):
                angle = math.pi / 4 + a * math.pi / 2
                radial = Vector((0, math.cos(angle), math.sin(angle)))
                base = Vector((-0.70, r, -0.52))
                prism([base + radial * 0.07 + Vector((0.22, 0, 0)), base + radial * 0.07 + Vector((-0.2, 0, 0)), base + radial * 0.20 + Vector((-0.2, 0, 0)), base + radial * 0.20 + Vector((-0.05, 0, 0))],
                      radial.cross(Vector((1, 0, 0))) * 0.012, "hull_secondary", kind="raw")


def pilot_seat(stick=True):
    """A flight seat facing local F, standing on the floor at the local origin."""
    for r in (-0.19, 0.19):
        box((-0.36, r - 0.03, 0.0), (0.30, r + 0.03, 0.045), "metal_dark")
    box((-0.20, -0.17, 0.045), (0.14, 0.17, 0.34), "metal_dark")
    box((-0.27, -0.26, 0.34), (0.27, 0.26, 0.40), "metal_bare")
    box((-0.25, -0.24, 0.40), (0.27, 0.24, 0.49), "seat_fabric", kind="soft")
    for r in (-1, 1):
        box((-0.25, r * 0.20, 0.44), (0.25, r * 0.27, 0.54), "seat_fabric", kind="soft")
    # Back: a hard shell with a padded face, leaning back a little.
    back = [V(-0.24, 0, 0.42), V(-0.35, 0, 0.42), V(-0.52, 0, 1.20), V(-0.41, 0, 1.20)]
    prism([p + Vector((0, -0.27, 0)) for p in back], (0, 0.54, 0), "metal_dark")
    pad = [V(-0.20, 0, 0.50), V(-0.25, 0, 0.50), V(-0.42, 0, 1.16), V(-0.36, 0, 1.16)]
    prism([p + Vector((0, -0.22, 0)) for p in pad], (0, 0.44, 0), "seat_fabric", kind="soft")
    for r in (-1, 1):
        prism([p + Vector((0.02, r * 0.21 - 0.035, 0)) for p in pad], (0, 0.07, 0), "seat_fabric", kind="soft")
    box((-0.50, -0.15, 1.18), (-0.38, 0.15, 1.44), "seat_fabric", kind="soft")
    for r in (-1, 1):
        box((-0.48, r * 0.15, 1.20), (-0.30, r * 0.20, 1.42), "metal_dark")
        # Harness straps over the shoulders.
        hexa([V(-0.355, r * 0.10 - 0.025, 1.15), V(-0.355, r * 0.10 + 0.025, 1.15), V(-0.345, r * 0.10 + 0.025, 1.15), V(-0.345, r * 0.10 - 0.025, 1.15),
              V(-0.20, r * 0.07 - 0.025, 0.52), V(-0.20, r * 0.07 + 0.025, 0.52), V(-0.19, r * 0.07 + 0.025, 0.52), V(-0.19, r * 0.07 - 0.025, 0.52)], "hazard", kind="raw")
        # Armrests on posts.
        box((-0.22, r * 0.30, 0.40), (-0.14, r * 0.36, 0.66), "metal_dark")
        box((-0.30, r * 0.28, 0.66), (0.30, r * 0.38, 0.70), "metal_dark")
        box((-0.26, r * 0.285, 0.70), (0.12, r * 0.375, 0.725), "rubber", kind="soft")
    if stick:
        # Stick on the right armrest, throttle on the left.
        cyl((0.22, 0.33, 0.70), (0.22, 0.33, 0.735), 0.04, "metal_dark", n=12)
        cyl((0.22, 0.33, 0.73), (0.25, 0.33, 0.88), 0.022, "rubber", n=10)
        box((0.225, 0.31, 0.86), (0.275, 0.35, 0.90), "metal_dark", kind="fine")
        box((0.235, 0.32, 0.90), (0.255, 0.34, 0.91), "light_red", kind="raw")
        box((0.14, -0.375, 0.70), (0.29, -0.285, 0.72), "metal_bare", kind="fine")
        box((0.17, -0.35, 0.72), (0.21, -0.31, 0.83), "metal_dark", kind="fine")
        cyl((0.19, -0.37, 0.83), (0.19, -0.29, 0.83), 0.022, "rubber", n=10)


def crash_seat():
    """A wall-mounted troop seat: local origin on the floor at the wall, local F out into the cabin."""
    for r in (-0.21, 0.21):
        pipe([V(0.04, r, 0.05), V(0.04, r, 1.50), V(0.10, r, 1.56)], 0.02, "metal_bare", n=8)
        pipe([V(0.05, r, 0.20), V(0.42, r, 0.42)], 0.016, "metal_bare", n=6, kind="raw")
    box((0.05, -0.23, 0.42), (0.47, 0.23, 0.455), "metal_dark")
    box((0.07, -0.21, 0.455), (0.46, 0.21, 0.51), "seat_fabric", kind="soft")
    box((0.05, -0.21, 0.54), (0.115, 0.21, 1.16), "seat_fabric", kind="soft")
    box((0.05, -0.13, 1.20), (0.125, 0.13, 1.42), "seat_fabric", kind="soft")
    box((0.03, -0.24, 0.50), (0.06, 0.24, 1.46), "metal_dark")
    # Over-the-shoulder restraint bars, raised, with bright grips.
    for r in (-0.13, 0.13):
        pipe([V(0.08, r, 1.50), V(0.26, r, 1.62), V(0.44, r, 1.50), V(0.47, r, 1.30)], 0.020, "metal_dark", n=8)
        cyl((0.452, r, 1.42), (0.467, r, 1.32), 0.027, "hazard", n=8)
    # Lap belt halves lying on the pad.
    for r in (-1, 1):
        box((0.16, r * 0.21, 0.505), (0.22, r * 0.06, 0.52), "rubber", kind="raw")
    box((0.165, -0.035, 0.515), (0.215, 0.035, 0.53), "metal_bare", kind="fine")


def crate(lo, hi, slot="hull_secondary"):
    """A cargo case with ribbed corners, latches and a label."""
    box(lo, hi, slot)
    f0, r0, u0 = lo
    f1, r1, u1 = hi
    for f in (f0, f1):
        for r in (r0, r1):
            box((f - 0.02, r - 0.02, u0), (f + 0.02, r + 0.02, u1 + 0.01), "metal_dark")
    box((f0 - 0.01, r0 - 0.012, u1 - 0.14), (f1 + 0.01, r1 + 0.012, u1 - 0.10), "metal_dark")
    r_face = min(r0, r1) - 0.004
    box((lerp(f0, f1, 0.12), r_face, lerp(u0, u1, 0.25)), (lerp(f0, f1, 0.5), r_face + 0.004, lerp(u0, u1, 0.55)), "hazard", kind="raw")
    for t in (0.25, 0.75):
        box((lerp(f0, f1, t) - 0.03, r_face - 0.012, u1 - 0.17), (lerp(f0, f1, t) + 0.03, r_face + 0.004, u1 - 0.07), "metal_bare", kind="fine")


def build_cabin():
    """Cabin fittings. Everything stays outside the centre aisle."""
    wall = 1.55
    # Ribs: arches standing proud of the wall panels, round the walls and across the ceiling.
    profile = [Vector(p) for p in CABIN_IN[2:]]
    for f in (-3.30, -2.20, -1.05, 0.0, 0.95, 1.80, 2.85):
        outer_pts = [V(f, r + (0.01 if r > 0 else 0.0), u + 0.01) for r, u in profile]
        inner_pts = [V(f, r - 0.075 if i < 3 else r - (0.075 if i == 3 else 0.04 if i == 4 else 0.0), u - (0.0 if i < 3 else 0.03 if i == 3 else 0.07))
                     for i, (r, u) in enumerate(profile)]
        for i in range(len(profile) - 1):
            ring = [outer_pts[i], outer_pts[i + 1], inner_pts[i + 1], inner_pts[i]]
            hexa([p + Vector((-0.045, 0, 0)) for p in ring] + [p + Vector((0.045, 0, 0)) for p in ring], "metal_dark")
        for u in (0.5, 1.0, 1.5):
            fastener((f, wall - 0.075, u), (0, -1, 0), radius=0.014, slot="metal_bare")
    # Troop seats along both walls.
    for f in (-2.94, -2.46, -1.87, -1.39):
        with placed((f, wall - 0.02, 0.0), forward=(0, -1, 0)):
            crash_seat()
    # Stowage under the windows: lashed cargo cases on a low rack.
    box((-0.95, 1.00, 0.0), (0.88, 1.52, 0.06), "metal_dark")
    crate((-0.90, 1.04, 0.06), (-0.30, 1.50, 0.52))
    crate((-0.24, 1.10, 0.06), (0.22, 1.50, 0.44), slot="interior_panel")
    crate((0.28, 1.04, 0.06), (0.84, 1.50, 0.60))
    for f in (-0.60, 0.56):
        box((f - 0.022, 1.025, 0.05), (f + 0.022, 1.51, 0.64 if f > 0 else 0.56), "rubber", kind="raw")
    # Lockers forward, against the bulkhead.
    for f0, f1 in ((1.10, 1.74), (1.80, 2.36), (2.40, 2.94)):
        box((f0, 1.08, 0.0), (f1, 1.56, 2.02), "interior_dark")
        box((f0 + 0.03, 1.062, 0.08), (f1 - 0.03, 1.085, 1.96), "interior_panel")
        box((f1 - 0.10, 1.04, 0.95), (f1 - 0.07, 1.066, 1.17), "metal_bare", kind="fine")
        for u in (0.25, 1.70):
            for k in range(4):
                box((f0 + 0.10, 1.057, u + k * 0.035), (f1 - 0.16, 1.064, u + k * 0.035 + 0.018), "metal_dark", kind="raw")
        box((f0 + 0.10, 1.058, 1.40), (f0 + 0.30, 1.063, 1.48), "decal_dark", kind="raw")
    # Overhead: light strips, conduits and grab rails, all above head height and off the centreline.
    box((-3.35, 0.56, 2.325), (2.85, 0.80, 2.37), "metal_dark")
    for f0 in (-3.2, -1.65, -0.1, 1.45):
        lamp("cabin", "light_white", (f0, 0.60, 2.318), (f0 + 1.25, 0.76, 2.326))
    pipe([V(-3.5, 1.16, 2.10), V(2.9, 1.16, 2.10)], 0.035, "metal_bare", n=8)
    pipe([V(-3.5, 1.06, 2.17), V(2.9, 1.06, 2.17)], 0.022, "hull_accent", n=8)
    pipe([V(-3.5, 1.25, 2.02), V(0.4, 1.25, 2.02), V(0.55, 1.30, 1.92), V(2.9, 1.30, 1.92)], 0.018, "rubber", n=6)
    for f in (-2.75, -1.6, -0.5, 0.5, 1.4, 2.4):
        box((f - 0.03, 1.02, 2.06), (f + 0.03, 1.32, 2.22), "metal_dark")
    pipe([V(-3.2, 0.42, 2.20), V(2.6, 0.42, 2.20)], 0.017, "hazard", n=8)
    for f in (-3.2, -1.75, -0.3, 1.15, 2.6):
        pipe([V(f, 0.42, 2.20), V(f, 0.42, 2.36)], 0.014, "metal_dark", n=6, kind="raw")
    # Kick strips along the foot of each wall, with low guide lights.
    box((RAMP_HINGE_F + 0.05, 1.47, 0.0), (BULKHEAD_F - 0.03, 1.56, 0.10), "metal_dark")
    for f0 in (-3.4, -1.2):
        box((f0, 1.464, 0.035), (f0 + 0.5, 1.47, 0.065), "light_white", kind="raw")
    # Hazard line across the sill of the rear door (1 mm proud: paint, not a step), and tie-down
    # rings let into the floor beside the aisle.
    with mirrored(False):
        for i in range(13):
            r0 = -1.30 + i * 0.2
            box((RAMP_HINGE_F + 0.03, r0, -0.002), (RAMP_HINGE_F + 0.15, r0 + 0.2, 0.001), "hazard" if i % 2 == 0 else "decal_dark", kind="raw")
    for f in (-2.7, -1.1, 0.5, 2.1):
        revolve((f, 0.78, 0.0), (0, 0, 1), [(-0.004, 0.07), (0.002, 0.07), (0.002, 0.045), (-0.004, 0.045)], "metal_bare", n=12, loop=True, kind="raw")
        box((f - 0.012, 0.74, -0.002), (f + 0.012, 0.82, 0.003), "metal_dark", kind="raw")
    # Ramp control panel by the rear door.
    box((-3.42, 1.50, 1.20), (-3.18, 1.56, 1.52), "metal_dark")
    box((-3.39, 1.492, 1.34), (-3.21, 1.50, 1.49), "screen", kind="raw")
    box((-3.36, 1.49, 1.23), (-3.30, 1.50, 1.29), "light_red", kind="raw")
    box((-3.27, 1.49, 1.23), (-3.21, 1.50, 1.29), "light_green", kind="raw")


def mfd(width, height, buttons=6):
    """A multi-function display: bezel, screen and a row of keys. Local F is out of the screen, local U up it."""
    box((-0.02, -width / 2, -height / 2), (0.022, width / 2, height / 2), "metal_dark")
    box((0.022, -width / 2 + 0.025, -height / 2 + 0.045), (0.025, width / 2 - 0.025, height / 2 - 0.02), "screen", kind="raw")
    for i in range(buttons):
        r = lerp(-width / 2 + 0.04, width / 2 - 0.04, i / (buttons - 1))
        box((0.022, r - 0.012, -height / 2 + 0.012), (0.028, r + 0.012, -height / 2 + 0.032), "metal_bare", kind="raw")


def switch_bank(lo, hi, rows, cols, rng, up=2):
    """A grid of little keys and switches on the top face of the box lo..hi (`up` is the axis they stand along)."""
    axes = [k for k in range(3) if k != up]
    for i in range(rows):
        for j in range(cols):
            a = [0.0, 0.0, 0.0]
            b = [0.0, 0.0, 0.0]
            for axis, index, count in ((axes[0], i, rows), (axes[1], j, cols)):
                a[axis] = lerp(lo[axis], hi[axis], (index + 0.2) / count)
                b[axis] = lerp(lo[axis], hi[axis], (index + 0.8) / count)
            a[up] = hi[up]
            b[up] = hi[up] + (0.006 if hi[up] >= lo[up] else -0.006)
            roll = rng.random()
            slot = "light_red" if roll < 0.05 else "light_green" if roll < 0.12 else "screen" if roll < 0.2 else "metal_bare" if roll < 0.6 else "interior_panel"
            box([min(x, y) for x, y in zip(a, b)], [max(x, y) for x, y in zip(a, b)], slot, kind="raw")


# The three flight displays the game draws on. Each is one flat rectangle, 1.6 : 1, that squarely
# faces the pilot's eye: its middle lies `distance` metres from the eye along the line `azimuth`
# degrees right of straight ahead and `down` degrees below the horizon. They fill what the game's
# camera (84 degrees across a 16:9 picture, looking straight ahead) shows between the hull and the
# bottom of the picture: straight ahead the nose hides everything lower than 15.3 degrees and the
# picture ends at 26.9; off to the side the sills hide everything below 17.5 and (the picture being
# flat) its bottom edge is only 24 to 25 degrees down, which is why the side displays are smaller.
DISPLAY_ASPECT = 1.6
DISPLAY_SPECS = {   # slot: (azimuth, down, distance of the panel face from the eye, height of the picture)
    "display_left": (-16.3, 21.5, 1.9125, 0.232),
    "display_centre": (0.0, 21.45, 1.90, 0.35),
    "display_right": (16.3, 21.5, 1.9125, 0.232),
}
BEZEL_OUT = 0.006         # the bezel plates stand this far off the panel
DISPLAY_PROUD = 0.0025    # and each picture face this far off its bezel, so nothing flickers
DISPLAYS = []             # filled in as the displays are built: what report.json and the UV map need


def eye_ray(azimuth, down):
    """The direction from the pilot's eye `azimuth` degrees right of straight ahead and `down`
    degrees below the horizon."""
    a, e = math.radians(azimuth), math.radians(down)
    return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), -math.sin(e)))


def eye_angles(point):
    """Where a point is seen from the pilot's eye: (degrees right of straight ahead, degrees below the horizon)."""
    d = Vector(point) - Vector(EYE)
    return math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(-d[2], math.hypot(d[0], d[1])))


class Facet:
    """A flat face of the binnacle with its own flat coordinates: x metres to the reader's right,
    y metres up the face, and `out` metres off the face toward the reader."""

    def __init__(self, centre, normal, right):
        self.centre, self.normal = Vector(centre), Vector(normal).normalized()
        right = Vector(right)
        self.right = (right - self.normal * right.dot(self.normal)).normalized()
        self.up = self.right.cross(self.normal)

    @classmethod
    def facing_eye(cls, azimuth, down, distance):
        ray, a = eye_ray(azimuth, down), math.radians(azimuth)
        return cls(Vector(EYE) + ray * distance, -ray, (-math.sin(a), math.cos(a), 0.0))

    def at(self, x, y, out=0.0):
        return self.centre + self.right * x + self.up * y + self.normal * out

    def flat(self, point):
        d = Vector(point) - self.centre
        return d.dot(self.right), d.dot(self.up)

    def crease(self, other, y):
        """The point at height y on this face where its plane meets another face's plane."""
        base = self.centre + self.up * y
        return base + self.right * ((other.centre - base).dot(other.normal) / self.right.dot(other.normal))

    def block(self, x0, x1, y0, y1, out0, out1, slot, kind="fine"):
        emit(kind, [self.at(x, y, out) for out in (out0, out1) for x in (x0, x1) for y in (y0, y1)], BOX_FACES, slot)

    def slab(self, outline, out0, out1, slot, kind="fine"):
        prism([self.at(x, y, out0) for x, y in outline], self.normal * (out1 - out0), slot, kind=kind)

    def knob(self, x, y, out, radius=0.012, height=0.018, slot="metal_bare"):
        revolve(self.at(x, y, out - 0.002), self.normal, [(0.0, radius * 1.25), (0.004, radius * 1.25), (0.004, radius), (height, radius * 0.85)],
                [slot if slot != "metal_bare" else "metal_dark", "metal_dark", slot], n=12, kind="raw")

    def keys(self, xs, y, out, rng, size=(0.030, 0.018)):
        """A row of keys, a few of them lit."""
        for x in xs:
            roll = rng.random()
            slot = "light_green" if roll < 0.08 else "screen" if roll < 0.17 else "metal_bare" if roll < 0.62 else "interior_panel"
            self.block(x - size[0] / 2, x + size[0] / 2, y - size[1] / 2, y + size[1] / 2, out - 0.002, out + 0.004, slot, kind="raw")

    def vent(self, x0, x1, y0, y1, out, count=5):
        """A louvred vent let into the face: a dark back and slats stacked up it."""
        self.block(x0, x1, y0, y1, out - 0.002, out + 0.002, "armor_dark", kind="raw")
        for i in range(count):
            self.block(x0 - 0.008, x1 + 0.008, lerp(y0, y1, (i + 0.15) / count), lerp(y0, y1, (i + 0.70) / count), out, out + 0.010, "metal_dark")


def spread(lo, hi, count):
    return [lerp(lo, hi, i / (count - 1)) for i in range(count)]


def flight_display(face, slot, width, height):
    """One display: a thin slab whose front is the picture face `slot` (one flat quad), standing
    just proud of the bezel plate under it."""
    front = BEZEL_OUT + DISPLAY_PROUD
    face.block(-width / 2, width / 2, -height / 2, height / 2, BEZEL_OUT - 0.003, front, ["decal_dark", slot] + ["decal_dark"] * 4, kind="raw")
    DISPLAYS.append({"slot": slot, "centre": face.at(0.0, 0.0, front), "normal": face.normal.copy(), "up": face.up.copy(),
                     "right": face.right.copy(), "width": width, "height": height})


def build_binnacle(rng):
    """The instrument binnacle: a low panel that wraps round the pilot under the windscreen, in
    five flat faces. The middle three each carry a flight display and squarely face the pilot's
    eye; the two wings sweep back along the walls to the side consoles. A hood runs along the top
    edge, and behind it the glare shield falls away to the foot of the windscreen. Everything
    stays below what the nose and the sills already hide from the pilot (check_binnacle measures
    it). Built for the right-hand side and mirrored, but for the body and the picture faces."""
    faces = {slot: Facet.facing_eye(azimuth, down, distance) for slot, (azimuth, down, distance, _) in DISPLAY_SPECS.items()}
    centre, side = faces["display_centre"], faces["display_right"]
    h0, h1 = DISPLAY_SPECS["display_centre"][3], DISPLAY_SPECS["display_right"][3]
    w0, w1 = h0 * DISPLAY_ASPECT, h1 * DISPLAY_ASPECT

    # The outline of the panel. The centre face is a rectangle: the display, a strip of keys under
    # it, and a narrow bezel. Each side face runs from the crease it shares with the centre face,
    # tapering to the height its own smaller display needs. Each wing tapers on to the wall.
    top0, bottom0 = h0 / 2 + 0.006, -(h0 / 2 + 0.056)
    top1, bottom1 = h1 / 2 + 0.007, -(h1 / 2 + 0.052)
    edge1 = w1 / 2 + 0.022
    a_top, a_bottom = centre.crease(side, top0), centre.crease(side, bottom0)
    b_top, b_bottom = side.at(edge1, top1), side.at(edge1, bottom1)
    wall_top = V(6.22, 1.25, 0.70)                      # where the wing's top edge meets the sill
    normal = side.up.cross(wall_top - b_top)
    if normal.dot(Vector(EYE) - b_top) < 0.0:
        normal = -normal
    wing = Facet((b_top + b_bottom) / 2, normal, normal.cross(side.up))     # x runs from the crease out to the wall
    half = (b_top - b_bottom).length / 2
    reach, wall_y = wing.flat(wall_top)
    wing_top = lambda x: lerp(half, wall_y, x / reach)
    wing_bottom = lambda x: lerp(-half, wall_y - 0.13, x / reach)
    c_top, c_bottom = wing.at(reach + 0.03, wing_top(reach + 0.03)), wing.at(reach + 0.03, wing_bottom(reach + 0.03))    # 3 cm into the wall

    # The body: one solid through a section at each crease. Round each section: the foot of the
    # panel, its top, out to the lip of the hood, over the lip, back along the brow, down the glare
    # shield to the foot of the windscreen (or into the wall), and down the back.
    def section(bottom, top, facets, far_top, far_bottom, brow=0.08):
        n = sum((f.normal for f in facets), Vector()).normalized()
        up = sum((f.up for f in facets), Vector()).normalized()
        lip = top + n * 0.035
        return [bottom, top, lip, lip + up * 0.010, lip + up * 0.008 - n * (0.035 + brow), far_top, far_bottom]

    sections = [section(a_bottom, a_top, (centre, side), V(7.27, 0.31, 0.56), V(7.27, 0.31, 0.20)),
                section(b_bottom, b_top, (side, wing), V(7.27, 0.88, 0.46), V(7.27, 0.88, 0.20)),
                section(c_bottom, c_top, (wing,), V(6.27, 1.28, 0.675), V(6.23, 1.27, 0.56), brow=0.0)]
    other_side = lambda p: Vector((p[0], -p[1], p[2]))
    with mirrored(False):
        loft_solid([[other_side(p) for p in ring] for ring in reversed(sections)] + sections,
                   lambda station, edge: "metal_dark" if edge == 2 else "interior_dark", kind="hard")

    # The picture faces, and the centre face's bezel, keys and knobs.
    key_y0 = -(h0 / 2 + 0.030)
    with mirrored(False):
        for slot, face in faces.items():
            height = DISPLAY_SPECS[slot][3]
            flight_display(face, slot, height * DISPLAY_ASPECT, height)
        centre.block(-(w0 / 2 + 0.013), w0 / 2 + 0.013, bottom0 + 0.008, top0 + 0.002, -0.004, BEZEL_OUT, "metal_dark", kind="hard")
        centre.keys(spread(-0.215, 0.215, 8), key_y0, BEZEL_OUT, rng)
        for x in (-0.268, 0.268):
            centre.knob(x, key_y0, BEZEL_OUT)

    # Each side face: bezel and keys, a row of warning lights in the corner over the display, and
    # a selector panel in the corner under it.
    bezel_top, bezel_bottom = h1 / 2 + 0.006, -(h1 / 2 + 0.046)
    side.block(-(w1 / 2 + 0.013), w1 / 2 + 0.013, bezel_bottom, bezel_top, -0.004, BEZEL_OUT, "metal_dark", kind="hard")
    side.keys(spread(-0.14, 0.14, 6), -(h1 / 2 + 0.025), BEZEL_OUT, rng, size=(0.028, 0.016))
    (xt, yt), (xb, yb) = side.flat(a_top), side.flat(a_bottom)
    line_top = lambda x: lerp(yt, top1, (x - xt) / (edge1 - xt))
    line_bottom = lambda x: lerp(yb, bottom1, (x - xb) / (edge1 - xb))
    x0, x1 = xt + 0.016, -0.05
    side.slab([(x0, bezel_top + 0.008), (x1, bezel_top + 0.008), (x1, line_top(x1) - 0.009), (x0, line_top(x0) - 0.009)], -0.003, 0.004, "metal_dark")
    for i, slot in enumerate(("light_red", "hazard", "light_green", "screen")):
        x = x0 + 0.024 + i * 0.028
        side.block(x - 0.010, x + 0.010, bezel_top + 0.013, bezel_top + 0.023, 0.002, 0.007, slot, kind="raw")
    x0, x1 = xb + 0.016, 0.0
    side.slab([(x0, line_bottom(x0) + 0.009), (x1, line_bottom(x1) + 0.009), (x1, bezel_bottom - 0.007), (x0, bezel_bottom - 0.007)], -0.003, 0.004, "metal_dark")
    side.knob(x0 + 0.032, (line_bottom(x0 + 0.032) + 0.009 + bezel_bottom - 0.007) / 2, 0.004, radius=0.013)
    side.keys([x0 + 0.075, x0 + 0.105, x0 + 0.135], bezel_bottom - 0.018, 0.004, rng, size=(0.022, 0.012))

    # Each wing: a plate with an air vent, a standby readout with its keys, and two bolts by the wall.
    x1 = reach - 0.05
    wing.slab([(0.02, wing_bottom(0.02) + 0.014), (x1, wing_bottom(x1) + 0.014), (x1, wing_top(x1) - 0.014), (0.02, wing_top(0.02) - 0.014)], -0.004, 0.004, "metal_dark", kind="hard")
    middle = lambda x: (wing_top(x) + wing_bottom(x)) / 2
    wing.vent(0.06, 0.27, middle(0.165) - 0.065, middle(0.165) + 0.065, 0.004)
    y = middle(0.42)
    wing.block(0.325, 0.515, y - 0.048, y + 0.050, 0.0, 0.012, "metal_dark")
    wing.block(0.337, 0.503, y - 0.012, y + 0.040, 0.009, 0.012 + DISPLAY_PROUD, "screen", kind="raw")
    wing.keys(spread(0.352, 0.488, 5), y - 0.030, 0.012, rng, size=(0.022, 0.013))
    for dy in (-0.028, 0.028):
        fastener(wing.at(reach - 0.085, middle(reach - 0.085) + dy, 0.004), wing.normal, radius=0.009, slot="metal_bare")

    # Demist vents let into the glare shield, either side of the middle.
    brow, far = sections[0][4], sections[0][5]
    middle_of_shield = Vector(((brow[0] + far[0]) / 2, 0.0, (brow[2] + far[2]) / 2))
    slope = Vector((far[0] - brow[0], 0.0, far[2] - brow[2]))
    shield = Facet(middle_of_shield, (-slope[2], 0.0, slope[0]), (0.0, 1.0, 0.0))       # y runs down the shield toward the nose
    shield.vent(0.07, 0.26, -0.13, 0.10, 0.002, count=6)

    # The pedestal that carries the middle of the binnacle, with the undercarriage lever, a key
    # pad and two guarded lights on its sloping face; and the rudder pedals on arms from its foot.
    with mirrored(False):
        hexa([V(6.30, -0.17, 0.0), V(6.30, 0.17, 0.0), V(6.74, 0.13, 0.47), V(6.74, -0.13, 0.47),
              V(7.00, -0.17, 0.0), V(7.00, 0.17, 0.0), V(7.00, 0.13, 0.36), V(7.00, -0.13, 0.36)], "interior_dark")
        face = Facet((6.505, 0.0, 0.219), (-0.47, 0.0, 0.44), (0.0, 1.0, 0.0))
        face.slab([(-0.115, -0.17), (0.115, -0.17), (0.100, 0.225), (-0.100, 0.225)], -0.004, 0.005, "metal_dark", kind="hard")
        for y in (0.185, 0.150):
            face.keys(spread(-0.066, 0.066, 4), y, 0.005, rng)
        face.block(-0.012, 0.012, -0.02, 0.10, 0.004, 0.006, "decal_dark", kind="raw")
        cyl(face.at(0.0, 0.055, 0.004), face.at(0.0, 0.055, 0.075), 0.008, "metal_bare", n=8)
        cyl(face.at(-0.032, 0.055, 0.078), face.at(0.032, 0.055, 0.078), 0.015, "hazard", n=10)
        for x, slot in ((-0.055, "light_red"), (0.055, "light_green")):
            face.block(x - 0.022, x + 0.022, -0.115, -0.075, 0.003, 0.009, "metal_dark")
            face.block(x - 0.014, x + 0.014, -0.107, -0.083, 0.008, 0.012, slot, kind="raw")
    box((5.92, 0.13, 0.03), (5.96, 0.25, 0.24), "metal_bare")
    bar((5.94, 0.19, 0.04), (6.44, 0.14, 0.07), 0.03, 0.03, "metal_dark")


def build_cockpit(inner):
    """Pilot on the centreline, two crew stations behind and to either side, consoles and dash."""
    rng = random.Random(51)
    with mirrored(False):
        box((SEAT_F - 0.42, -0.30, 0.0), (SEAT_F + 0.36, 0.30, SEAT_RISE), "metal_dark")
        with placed((SEAT_F, 0.0, SEAT_RISE)):
            pilot_seat()
    with placed((3.95, 1.0, 0.0)):
        pilot_seat(stick=False)
    # Crew station consoles on the side walls, each with a slanted display and a key bank.
    w = cockpit_half_width(3.9, inner)
    hexa([V(4.28, w + 0.03, 0.0), V(4.28, 0.72, 0.0), V(4.28, 0.72, 0.62), V(4.28, w + 0.03, 0.95),
          V(4.62, w, 0.0), V(4.62, 0.72, 0.0), V(4.62, 0.72, 0.55), V(4.62, w, 0.92)], "interior_dark")
    with placed((4.275, (w + 0.72) / 2, 0.77), forward=(-1, 0, 0), up=(0, (w - 0.72), 0.33)):
        mfd(0.30, 0.50)
    # Side consoles either side of the pilot, running forward to the dash.
    def edge(f):
        return cockpit_half_width(f, inner) + 0.04
    stations = [4.70, 5.25, 5.75, 6.14]
    for index, (f0, f1) in enumerate(zip(stations, stations[1:])):
        hexa([V(f0, 0.50, 0.0), V(f0, edge(f0), 0.0), V(f0, edge(f0), 0.71), V(f0, 0.50, 0.60),
              V(f1, 0.50, 0.0), V(f1, edge(f1), 0.0), V(f1, edge(f1), 0.71), V(f1, 0.50, 0.60)], "interior_dark")
        e = min(edge(f0), edge(f1)) - 0.10
        slope = 0.11 / (edge((f0 + f1) / 2) - 0.50)
        with placed(((f0 + f1) / 2, 0.50, 0.60), up=(0, -slope, 1.0)):
            half_len, width = (f1 - f0) / 2 - 0.04, (e - 0.50)
            box((-half_len, 0.05, -0.01), (half_len, width, 0.006), "metal_dark")
            if index == 1:
                with placed((0.0, width / 2 + 0.03, 0.0), forward=(0, 0, 1), up=(1, 0, 0)):
                    mfd(min(width - 0.10, 0.30), min(2 * half_len - 0.08, 0.34), buttons=5)
            else:
                switch_bank((-half_len + 0.03, 0.08, 0.0), (half_len - 0.03, width - 0.03, 0.006), 6, 5, rng)
    # The instrument binnacle under the windscreen. (The 42 numbers skipped here are the ones the
    # key bank on the old dash drew: the overhead panel below keeps the pattern it always had.)
    for _ in range(42):
        rng.random()
    with grouped("dash"):
        build_binnacle(random.Random(52))
    with mirrored(False):
        # Overhead switch panel on the roof behind the bow frame, with a strip light.
        box((3.35, -0.36, 2.15), (3.98, 0.36, 2.40), "interior_dark")
        switch_bank((3.40, -0.32, 2.22), (3.94, 0.32, 2.15), 6, 10, rng)
        box((3.20, -0.09, 2.234), (3.345, 0.09, 2.40), "metal_dark")
        lamp("cockpit", "light_white", (3.22, -0.07, 2.226), (3.33, 0.07, 2.234))
    # Grab handles on the bulkhead beside each rear seat.
    handhold((BULKHEAD_F + 0.17, 1.25, 1.45), (BULKHEAD_F + 0.17, 1.25, 1.75), (1.0, 0.0, 0.0), slot="hazard")


def build_ship():
    outer, inner = build_shell()
    build_canopy(outer)
    build_fuselage_plating(outer, inner)
    build_spine(outer)
    build_floor(inner)
    build_bulkhead()
    boom = build_booms()
    build_gear_pods()
    wing = build_wings()
    build_nacelle()
    fin = build_tail()
    build_ramp()
    build_gear()
    build_chin_turret()
    build_hull_fittings(outer, boom, wing, fin)
    build_weapons(wing)
    build_cabin()
    build_cockpit(inner)
    return outer, inner


# ----------------------------------------------------------------------------------------------
# Checks: can somebody walk in, can the pilot see out, is the hull closed?
# ----------------------------------------------------------------------------------------------

class Probe:
    """Ray casts against the finished mesh, in ship space. `plug` is an extra outline to treat as
    solid (used to stop up the rear door when looking for holes in the hull)."""

    def __init__(self, ship, plug=None, without_dash=False):
        bm = bmesh.new()
        bm.from_mesh(ship.data)
        if without_dash:
            tag = bm.faces.layers.int["dash"]
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[tag]], context="FACES")
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        self.slots = [ship.material_slots[f.material_index].name for f in bm.faces]
        tag = bm.faces.layers.int.get("dash")
        self.dash = [bool(f[tag]) for f in bm.faces] if tag else [False] * len(bm.faces)
        if plug:
            centre = bm.verts.new(to_blender(sum((Vector(p) for p in plug), Vector()) / len(plug)))
            verts = [bm.verts.new(to_blender(p)) for p in plug]
            for i in range(len(verts)):
                bm.faces.new((centre, verts[i], verts[(i + 1) % len(verts)]))
                self.slots.append("plug")
                self.dash.append(False)
            bm.faces.ensure_lookup_table()
        self.tree = BVHTree.FromBMesh(bm)
        bm.free()

    def cast(self, origin, direction, reach=100.0):
        """Returns (distance, slot name) of the first thing hit, or (None, None)."""
        hit = self.tree.ray_cast(to_blender(origin), to_blender(direction).normalized(), reach)
        self.hit_dash = hit[0] is not None and self.dash[hit[2]]
        if hit[0] is None:
            return None, None
        return hit[3], self.slots[hit[2]]

    def see(self, origin, direction):
        """What a line of sight ends on, looking through any glass: 'sky' or a slot name, and
        whether it passed through glass on the way."""
        origin, direction = Vector(origin), Vector(direction).normalized()
        through_glass = False
        self.last_hit = None
        for _ in range(12):
            distance, slot = self.cast(origin, direction)
            if distance is None:
                return "sky", through_glass
            if slot != "glass":
                self.last_hit = origin + direction * distance
                return slot, through_glass
            through_glass = True
            origin = origin + direction * (distance + 0.002)
        return "glass", through_glass


def check_walk(probe):
    """Walks the centreline from the foot of the ramp to the spot beside the pilot's seat and
    measures the floor, the headroom and the clear width on the way."""
    frame, length, angle = ramp_frame()
    foot_f = RAMP_HINGE_F - RAMP_RUN
    stand_f = SEAT_F - 0.80
    step = 0.05
    floors = []
    worst_step = 0.0
    headroom = {"ramp": 99.0, "cabin": 99.0, "door": 99.0, "cockpit": 99.0}
    width = {"ramp": 99.0, "cabin": 99.0, "door": 99.0, "cockpit": 99.0}
    f = foot_f - 0.30
    while f <= stand_f + 1e-6:
        expected = -GEAR if f < foot_f else (lerp(-GEAR + 0.03, 0.0, (f - foot_f) / RAMP_RUN) if f < RAMP_HINGE_F else 0.0)
        heights = []
        for r in (-0.45, -0.2, 0.0, 0.2, 0.45):
            distance, _ = probe.cast((f, r, expected + 1.0), (0, 0, -1), 3.0)
            heights.append(expected + 1.0 - distance if distance is not None else -GEAR)
        floor = heights[2]
        worst_step = max(worst_step, max(heights) - min(heights))
        if floors:
            worst_step = max(worst_step, abs(floor - floors[-1][1]))
        floors.append((f, floor))
        if f >= foot_f:
            zone = "ramp" if f < RAMP_HINGE_F else "cabin" if f < BULKHEAD_F - 0.10 else "door" if f < BULKHEAD_F + 0.25 else "cockpit"
            for r in (-0.3, 0.0, 0.3):
                distance, _ = probe.cast((f, r, floor + 0.05), (0, 0, 1), 20.0)
                headroom[zone] = min(headroom[zone], distance + 0.05 if distance is not None else 99.0)
            for up in (0.12, 0.35, 0.9, 1.4, 1.75) if zone != "ramp" else (0.35, 0.9, 1.4):
                left, _ = probe.cast((f, 0.0, floor + up), (0, -1, 0), 20.0)
                right, _ = probe.cast((f, 0.0, floor + up), (0, 1, 0), 20.0)
                width[zone] = min(width[zone], 2.0 * min(left if left is not None else 20.0, right if right is not None else 20.0))
        f += step
    # Slope over half-metre stretches (so the grooves between deck plates do not count as slope).
    span = int(round(0.5 / step))
    slope = max(math.degrees(math.atan2(abs(floors[i + span][1] - floors[i][1]), 0.5)) for i in range(len(floors) - span) if floors[i][0] >= foot_f)
    # The ramp deck itself: how wide is the walking surface?
    with frame:
        middle = world((length * 0.5, 0.0, 0.0))
    deck = 0.0
    for side in (-1, 1):
        r = 0.0
        while r < 3.0:
            distance, _ = probe.cast((middle[0], side * r, middle[2] + 0.5), (0, 0, -1), 0.6)
            if distance is None:
                break
            r += 0.02
        deck += r
    return {
        "ramp_design_slope_deg": round(math.degrees(angle), 2), "steepest_slope_deg": round(slope, 2),
        "largest_step_m": round(worst_step, 3), "ramp_deck_width_m": round(deck, 2),
        "headroom_m": {k: (round(v, 2) if v < 90 else "open sky") for k, v in headroom.items()},
        "clear_width_m": {k: round(v, 2) for k, v in width.items()},
    }


def check_binnacle(probe, bare):
    """Does the instrument binnacle hide any of the outside from the pilot that the hull does not
    hide anyway? `bare` is the ship without the binnacle. Along each azimuth: the steepest look
    down that still reaches open sky through the glass over the hull alone, the same with the
    binnacle in place, and the highest line of sight that lands on the binnacle. Then every line
    of sight on a fine grid is compared: none that reaches the sky past the bare hull may be
    stopped with the binnacle in place. Last, each display is looked at on a grid of points: every
    one must be in plain sight from the eye."""
    def outside(which, azimuth, down):
        end, through = which.see(EYE, eye_ray(azimuth, down))
        return end == "sky" and through

    azimuths = list(range(-60, 61, 4))
    alone, with_binnacle, top = [], [], []
    for azimuth in azimuths:
        steps = [tenth / 10.0 for tenth in range(0, 450)]
        alone.append(max((down for down in steps if outside(bare, azimuth, down)), default=None))
        with_binnacle.append(max((down for down in steps if outside(probe, azimuth, down)), default=None))
        on_it = None
        for down in steps:
            probe.cast(EYE, eye_ray(azimuth, down))
            if probe.hit_dash:
                on_it = down
                break
        top.append(on_it)
    clearance = min(t - a for t, a in zip(top, alone) if t is not None and a is not None)
    compared = hidden = 0
    for half in range(-140, 141):
        for quarter in range(0, 180):
            azimuth, down = half / 2.0, quarter / 4.0
            if outside(bare, azimuth, down):
                compared += 1
                hidden += not outside(probe, azimuth, down)
    # From outside, ahead of the ship and all round its nose: no line of sight may land on the
    # binnacle without passing through the glass first (it would be sticking out through the hull).
    showing = 0
    targets = [V(f, r, u) for f in spread(6.1, 7.3, 9) for r in spread(-1.35, 1.35, 19) for u in spread(0.15, 0.9, 6)]
    for azimuth in range(-90, 91, 10):
        for down in range(-80, 81, 20):
            origin = V(6.6, 0.0, 0.6) + eye_ray(azimuth, down) * 12.0
            for target in targets:
                probe.cast(origin, target - origin)
                showing += probe.hit_dash
    plain = {}
    for display in DISPLAYS:
        seen = total = 0
        for i in range(9):
            for j in range(9):
                point = (display["centre"] + display["right"] * display["width"] * (i - 4) / 8.2 + display["up"] * display["height"] * (j - 4) / 8.2)
                _, slot = probe.cast(EYE, point - Vector(EYE))
                seen += slot == display["slot"]
                total += 1
        plain[display["slot"]] = round(seen / total, 2)
    return {"note": "degrees below the horizon, from the pilot's eye, along each azimuth (degrees right of straight ahead)",
            "azimuth_deg": azimuths, "lowest_sky_over_hull_alone_deg": alone, "lowest_sky_with_binnacle_deg": with_binnacle,
            "top_of_binnacle_deg": top, "least_clearance_under_hull_line_deg": round(clearance, 1),
            "sight_lines_to_the_outside_compared": compared, "of_those_hidden_by_binnacle": hidden,
            "sight_lines_from_outside_that_find_it_poking_through_the_hull": showing,
            "share_of_each_display_in_plain_sight": plain}


def check_view(probe, bare):
    """From the pilot's eye: what share of each part of the view is seen through glass?"""
    sectors = {"forward": (-30, 30, -8, 25), "left": (-100, -35, -5, 30), "right": (35, 100, -5, 30), "up": (-60, 60, 30, 75),
               "down_forward": (-25, 25, -25, -10)}
    result = {}
    for name, (az0, az1, el0, el1) in sectors.items():
        glass = total = 0
        for az in range(az0, az1 + 1, 3):
            for el in range(el0, el1 + 1, 3):
                a, e = math.radians(az), math.radians(el)
                _, through = probe.see(EYE, (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
                glass += through
                total += 1
        result[name] = round(glass / total, 2)
    # How far below the horizon the pilot sees over the nose, straight ahead and off to each side:
    # the steepest look down that still goes out through the glass and misses the hull.
    over_nose = {}
    for az in (-90, -60, -40, -20, 0, 20, 40, 60, 90):
        a, lowest = math.radians(az), 0.0
        for tenth in range(0, 450):
            e = math.radians(-tenth / 10.0)
            end, through = probe.see(EYE, (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
            if end != "sky" or not through:
                over_nose["stopped_by_" + str(az)] = (end if through else "no glass") + " at " + str([round(v, 2) for v in probe.last_hit])
                break
            lowest = tenth / 10.0
        over_nose[str(az)] = lowest
    result["down_over_nose_deg"] = over_nose
    result["down_forward_note"] = ("down_forward counts lines of sight that leave through the glass whether they end on the sky or on the "
                                   "ship's own nose. The instrument binnacle stands in front of nose only (see binnacle: no sky is lost).")
    result["binnacle"] = check_binnacle(probe, bare)
    return result


def check_headroom(probe):
    """Clear height over the seated pilot's head, and whether a standing person (a capsule 1.84 m
    tall, 0.34 m in radius) fits at the spot beside the pilot's seat: the least gap between the
    capsule's rounded top and whatever is above it."""
    above_eye, _ = probe.cast(EYE, (0, 0, 1), 5.0)
    stand, radius, tall = (SEAT_F - 0.80, 0.0), 0.34, 1.84
    margin = 99.0
    for i in range(-4, 5):
        for j in range(-4, 5):
            df, dr = i * radius / 4, j * radius / 4
            d2 = df * df + dr * dr
            if d2 > radius * radius:
                continue
            top = tall - radius + math.sqrt(radius * radius - d2)
            ceiling, _ = probe.cast((stand[0] + df, stand[1] + dr, 1.60), (0, 0, 1), 5.0)    # from above the seat backs
            if ceiling is not None:
                margin = min(margin, 1.60 + ceiling - top)
    return {"above_pilot_eye_m": round(above_eye, 2) if above_eye is not None else "open sky",
            "standing_capsule_margin_m": round(margin, 2)}


def check_glass(ship):
    """Every pane of glass must be a closed solid that faces outward (positive volume), and no glass
    that can be seen may lie on top of another surface facing the same way (closer than 3 mm), which
    would flicker. Glass tucked inside a frame or a wall does not count: nobody sees it."""
    bm = bmesh.new()
    bm.from_mesh(ship.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    glass_slot = [i for i, slot in enumerate(ship.material_slots) if slot.name == "glass"]
    names = [slot.name for slot in ship.material_slots]
    glass, solid = bm.copy(), bm.copy()
    bmesh.ops.delete(glass, geom=[f for f in glass.faces if f.material_index not in glass_slot], context="FACES")
    bmesh.ops.delete(solid, geom=[f for f in solid.faces if f.material_index in glass_slot], context="FACES")
    bmesh.ops.remove_doubles(glass, verts=glass.verts, dist=1e-6)
    glass.faces.ensure_lookup_table()
    solid.faces.ensure_lookup_table()
    glass.normal_update()
    solid_tree = BVHTree.FromBMesh(solid)
    # Panes: connected pieces of glass, each with its volume and whether it is closed.
    seen, panes, inside_out, not_closed = set(), 0, 0, 0
    for start in glass.faces:
        if start.index in seen:
            continue
        stack, volume, closed = [start], 0.0, True
        seen.add(start.index)
        while stack:
            face = stack.pop()
            a, b, c = (v.co for v in face.verts)
            volume += a.dot(b.cross(c)) / 6.0
            for edge in face.edges:
                closed = closed and len(edge.link_faces) == 2
                for other in edge.link_faces:
                    if other.index not in seen:
                        seen.add(other.index)
                        stack.append(other)
        panes += 1
        inside_out += volume < 0.0
        not_closed += not closed
    touching = buried = faces = 0
    nearest = 99.0
    examples = []
    vantages = [to_blender(p) for p in (EYE, (3.85, 1.0, 1.28), (3.85, -1.0, 1.28), (SEAT_F - 0.8, 0.0, 1.7), (5.6, 0.0, 0.5), (0.0, 0.0, 1.5),
                                         (-2.5, 0.6, 1.0), (6.0, 0.7, 1.2), (6.0, -0.7, 1.2))]
    for i in range(-1, 2):
        for j in range(-1, 2):
            for k in range(-1, 2):
                if i or j or k:
                    vantages.append(to_blender((1.0, 0.0, 1.0)) + Vector((i, j, k)).normalized() * 40.0)
    ship_space = lambda p: [round(-p[1], 3), round(-p[0], 3), round(p[2], 3)]
    for face in glass.faces:
        if face.calc_area() < 1e-6:
            continue
        faces += 1
        centre, normal = face.calc_center_median(), face.normal
        for sample in [centre] + [centre.lerp(v.co, 0.6) for v in face.verts]:
            co, other, index, distance = solid_tree.find_nearest(sample)
            if co is None or other.dot(normal) < 0.95:
                continue                    # only a surface facing the same way can flicker against the glass
            if distance >= 0.003:
                nearest = min(nearest, distance)
                continue
            # Close enough to flicker, if anybody can see it: look for a clear line from here to
            # any of the places a person or a camera could be (glass does not block the line).
            seen = False
            for eye in vantages:
                toward = eye - sample
                if toward.dot(normal) <= 0.0:
                    continue
                reach = toward.length
                toward = toward / reach
                if solid_tree.ray_cast(sample + toward * 0.006, toward, reach - 0.006)[0] is None:
                    seen = True
                    break
            if not seen:
                buried += 1
                continue
            touching += 1
            if len(examples) < 8:
                examples.append([names[solid.faces[index].material_index]] + ship_space(sample) + [round(distance, 4)])
    for mesh in (bm, glass, solid):
        mesh.free()
    return {"glass_triangles": faces, "panes": panes, "panes_inside_out": int(inside_out), "panes_not_closed": int(not_closed),
            "flicker_risk_samples": touching, "flicker_risk_note": "glass within 3 mm of another surface facing the same way, where it can be seen",
            "such_samples_hidden_inside_frames": int(buried), "next_nearest_parallel_surface_m": round(nearest, 4), "examples": examples}


def check_enclosed(ship, inner):
    """Stops up the rear door, then casts rays every way from inside the cabin and cockpit. A ray
    that reaches open sky without passing through glass has found a hole in the hull."""
    ring = inner.rings[0]
    plug = [p + Vector((0.02, 0, 0)) for p in ring] + [Vector((p[0] + 0.02, -p[1], p[2])) for p in reversed(ring[1:-1])]
    probe = Probe(ship, plug)
    holes, examples, total = 0, [], 0
    rng = random.Random(5)
    for origin in ((0.0, 0.0, 1.2), (-2.5, 0.3, 1.0), (2.0, -0.4, 1.6), (4.3, 0.0, 1.3), (5.8, 0.3, 0.6), (-3.3, -1.0, 0.3)):
        for _ in range(5000):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            end, through = probe.see(origin, d)
            total += 1
            if end == "sky" and not through:
                holes += 1
                if len(examples) < 5:
                    examples.append([round(v, 2) for v in (*origin, *d)])
    return {"rays_cast": total, "rays_escaping_through_hull": holes, "examples": examples}


def describe_display(display):
    """One display for report.json: where it is, which way it faces, and where the pilot sees it."""
    centre, right, up = display["centre"], display["right"], display["up"]
    w, h = display["width"], display["height"]
    half_width = math.tan(math.radians(GAME_FOV / 2.0))
    picture = {}
    for name, x, y in (("top_left", -1, 1), ("top_right", 1, 1), ("bottom_right", 1, -1), ("bottom_left", -1, -1)):
        d = centre + right * x * w / 2 + up * y * h / 2 - Vector(EYE)
        picture[name] = [round(0.5 + d[1] / d[0] / half_width / 2, 4), round(0.5 - d[2] / d[0] / (half_width * 9 / 16) / 2, 4)]
    return {"slot": display["slot"], "centre": [round(v, 5) + 0.0 for v in centre], "normal": [round(v, 5) + 0.0 for v in display["normal"]],
            "up": [round(v, 5) + 0.0 for v in up], "width_m": round(w, 4), "height_m": round(h, 4),
            "seen_from_eye": {"top_deg_below_horizon": round(eye_angles(centre + up * h / 2)[1], 2),
                              "bottom_deg_below_horizon": round(eye_angles(centre - up * h / 2)[1], 2),
                              "left_deg": round(eye_angles(centre - right * w / 2)[0], 2),
                              "right_deg": round(eye_angles(centre + right * w / 2)[0], 2)},
            "in_game_picture": picture}


# ----------------------------------------------------------------------------------------------
# Previews.
# ----------------------------------------------------------------------------------------------

GAME_FOV = 84.0                                                  # the game camera's horizontal field of view, degrees
GAME_LENS = 18.0 / math.tan(math.radians(GAME_FOV / 2.0))        # the same as a lens for Blender's 36 mm wide sensor


GLYPHS = {"L": "10000 10000 10000 10000 10000 10000 11111", "C": "01110 10001 10000 10000 10000 10001 01110",
          "R": "11110 10001 10001 11110 10100 10010 10001", "T": "11111 00100 00100 00100 00100 00100 00100",
          "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000"}


def test_card(material, letter):
    """Gives a display's material a test picture for the previews (they are rendered after the
    export, which never sees it): the word TOP along the top edge, an orange block in the top-left
    corner, an arrow pointing up, and the display's letter (L, C or R). If the UV map is right
    the pilot reads it the right way round and the right way up."""
    width, height = 512, 320
    card = np.zeros((height, width, 4), dtype=np.float32)          # row 0 is the top of the picture
    card[:, :] = (0.02, 0.16, 0.20, 1.0)
    card[::32, :] = card[:, ::32] = (0.04, 0.30, 0.36, 1.0)
    card[:6, :] = card[-6:, :] = card[:, :6] = card[:, -6:] = (0.2, 0.95, 1.0, 1.0)
    card[6:70, 6:70] = (1.0, 0.45, 0.05, 1.0)

    def write(text, left, top, size, colour):
        for index, character in enumerate(text):
            for row, line in enumerate(GLYPHS[character].split()):
                for column, bit in enumerate(line):
                    if bit == "1":
                        x, y = left + (index * 6 + column) * size, top + row * size
                        card[y:y + size, x:x + size] = colour

    write("TOP", 200, 20, 7, (1.0, 1.0, 1.0, 1.0))
    write(letter, 330, 96, 28, (1.0, 0.9, 0.2, 1.0))
    card[130:300, 138:162] = (0.3, 1.0, 0.4, 1.0)                    # the arrow's shaft
    for row in range(70):                                            # and its head
        card[96 + row, 150 - row:150 + row + 1] = (0.3, 1.0, 0.4, 1.0)
    image = bpy.data.images.new("test_card_" + letter, width, height)
    image.pixels.foreach_set(card[::-1].reshape(-1))                 # Blender keeps the bottom row first
    material.use_nodes = True
    nodes = material.node_tree.nodes
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    shader = next((node for node in nodes if node.type == "BSDF_PRINCIPLED"), None)
    if shader:
        material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    nodes.active = texture


def render_previews(out_dir, views, suffix=""):
    scene = bpy.context.scene
    for slot, letter in (("display_left", "L"), ("display_centre", "C"), ("display_right", "R")):
        test_card(bpy.data.materials[slot], letter)
    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=90.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -GEAR - 0.002))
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
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.view_settings.view_transform = "Standard"

    all_views = {
        # name: (camera position, look-at point, lens in mm, shadows)
        "front": ((19.0, 13.5, 6.0), (-0.3, 0.0, 1.0), 48, True),
        "rear": ((-20.5, 4.6, 2.5), (-2.0, -0.3, 1.5), 36, True),
        "rear_high": ((-19.5, 14.0, 5.6), (-2.2, 0.0, 1.2), 46, True),
        "side": ((-0.9, 42.0, 1.6), (-0.9, 0.0, 1.6), 62, True),
        "top": ((-0.9, 0.0, 44.0), (-0.9, 0.0, 0.0), 55, True),
        "front_low": ((16.5, -8.0, -0.5), (0.5, 0.0, 1.3), 38, True),
        "rear_low": ((-14.5, -3.6, 0.2), (-1.0, 0.0, 1.3), 30, True),
        "nacelle": ((5.5, 11.5, 3.3), (-0.6, 5.0, 1.5), 50, True),
        "gear": ((1.8, 7.2, -0.3), (-2.0, 2.2, -0.3), 40, True),
        "nose": ((12.0, 4.4, 1.6), (6.3, 0.0, 0.7), 42, True),
        "chin": ((9.6, 3.4, -1.15), (5.6, 0.0, -0.45), 34, True),
        "tail": ((-15.0, 5.0, 4.5), (-9.0, 0.5, 2.8), 40, True),
        "under": ((7.5, 6.5, -1.25), (0.0, 0.5, 0.3), 24, False),
        "wear": ((19.0, 13.5, 6.0), (-0.3, 0.0, 1.0), 48, False),
        "wear_nacelle": ((5.5, 11.5, 3.3), (-0.6, 5.0, 1.5), 50, False),
        "wear_close": ((9.0, 6.0, 2.6), (4.5, 1.5, 1.2), 50, False),
        "cockpit": ((3.55, 0.0, 1.72), (7.3, 0.0, 0.85), 13, False),
        # What the game's camera shows from the pilot's eye: 84 degrees across a 16:9 picture.
        "pilot_eye": (EYE, (EYE[0] + 5.0, 0.0, EYE[2]), GAME_LENS, False),
        "pilot_eye_down": (EYE, (EYE[0] + 5.0 * math.cos(math.radians(20.0)), 0.0, EYE[2] - 5.0 * math.sin(math.radians(20.0))), GAME_LENS, False),
        "dash": ((4.15, 0.0, 1.95), (6.76, 0.0, 0.70), 24, False),             # standing behind the pilot's seat
        "canopy": ((10.5, 6.5, 4.6), (5.4, 0.0, 1.2), 50, True),
        "cowl": ((8.9, 1.5, 1.35), (7.3, 0.35, 0.62), 40, False),
        "bow": ((6.3, 3.6, 2.9), (4.4, 1.0, 1.75), 45, False),
        "intake": ((7.6, 7.0, 2.5), (2.4, 5.6, 1.82), 55, True),
        "front_on": ((24.0, 0.0, 1.9), (0.0, 0.0, 1.2), 60, True),
        "cockpit_rear": ((3.40, 0.30, 1.80), (6.4, -0.1, 0.9), 14, False),
        "cabin": ((RAMP_HINGE_F - 1.3, 0.0, 1.25), (3.0, 0.0, 1.15), 16, False),
        "cabin_back": ((2.6, 0.25, 1.65), (-4.0, -0.2, 0.7), 15, False),
    }
    for name, (eye, target, lens, shadows) in all_views.items():
        if views and name not in views:
            continue
        camera.location = to_blender(eye)
        if name == "top":
            camera.rotation_euler = (0.0, 0.0, math.radians(90.0))      # straight down, nose to the left
        else:
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        camera_data.clip_start = 0.05
        camera_data.clip_end = 300.0
        shading.show_shadows = shadows
        shading.shadow_intensity = 0.4
        behind = eye[0] < -8.0
        scene.display.light_direction = (-0.45, 0.70, 0.45) if behind else (0.35, 0.45, 0.82)
        shading.color_type = "VERTEX" if name.startswith("wear") else "TEXTURE"     # (material colours, but for the displays' test cards)
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}{suffix}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ground)


# ----------------------------------------------------------------------------------------------
# Main.
# ----------------------------------------------------------------------------------------------

def smoothstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def part_matrices(motions, drives):
    """Each moving part's place for the given drive values ({"ramp": 0..1, "gear": 0..1}), as a 4x4 in
    ship space that takes the part from where it was built to where it is (see part_motions)."""
    done = {}

    def about(pivot, axis, deg):
        pivot = Vector(pivot)
        return Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-pivot)

    def place(name):
        if name in done:
            return done[name]
        motion = motions[name]
        lo, hi = motion["window"]
        amount = 1.0 - smoothstep((drives.get(motion["drive"], 1.0) - lo) / (hi - lo))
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
                    stretch[i][j] += (after.length / before.length - 1.0) * way[i] * way[j]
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


SHIP_TO_BLENDER = Matrix(((0.0, -1.0, 0.0, 0.0), (-1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))


def split_parts(ship):
    """Cuts every moving part out of the finished ship (after its wear, UVs and checks, which see it whole,
    so the parts look exactly as before) into an object of its own; returns {name: object}."""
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


def export_glb(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                              export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(arguments[0])
    views = arguments[arguments.index("--views") + 1].split(",") if "--views" in arguments else None
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    outer, inner = build_ship()
    ship = finish_buckets()
    box_project_uvs(ship.data)
    display_uvs(ship)
    wear = bake_wear(ship, rays="--no-wear" not in arguments)
    ship.data.calc_loop_triangles()
    triangles = len(ship.data.loop_triangles)
    print(f"BUILT {triangles} triangles, {len(ship.data.vertices)} vertices in {time.time() - started:.1f} s; wear per face corner {wear}")

    walk = check_walk(Probe(ship))
    view = check_view(Probe(ship), Probe(ship, without_dash=True))
    headroom = check_headroom(Probe(ship))
    glass = check_glass(ship)
    enclosed = check_enclosed(ship, inner)
    ship.data.attributes.remove(ship.data.attributes["dash"])        # only the checks needed it
    displays = [describe_display(display) for display in DISPLAYS]
    print("WALK " + json.dumps(walk))
    print("VIEW " + json.dumps(view))
    print("HEADROOM " + json.dumps(headroom))
    print("GLASS " + json.dumps(glass))
    print("ENCLOSED " + json.dumps(enclosed))
    print("DISPLAYS " + json.dumps(displays))

    corners = [Vector(c) for c in ship.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    motions = part_motions()
    parts = split_parts(ship)
    # How low she sits on her belly, gear up and ramp shut: the lowest point of her then.
    stowed = part_matrices(motions, {"ramp": 0.0, "gear": 0.0})
    lowest = min(v.co.z for v in ship.data.vertices)
    for name, obj in parts.items():
        lowest = min([lowest] + [(stowed[name] @ (SHIP_TO_BLENDER @ v.co)).z for v in obj.data.vertices])
    # A telescopic part is turned and stretched along its own length, which a game object's transform can
    # do only along one of its own axes: such a part is exported in a frame of its own, x along it.
    frames = {name: Matrix.Identity(4) for name in parts}
    for name, motion in motions.items():
        if "aim" in motion:
            start, end = Vector(motion["aim"]["from"]), Vector(motion["aim"]["to"])
            x = (end - start).normalized()
            y = Vector((0.0, 0.0, 1.0)).cross(x)
            y = y.normalized() if y.length > 1e-6 else Vector((0.0, 1.0, 0.0))
            z = x.cross(y)
            frame = Matrix(((x[0], y[0], z[0], start[0]), (x[1], y[1], z[1], start[1]), (x[2], y[2], z[2], start[2]), (0.0, 0.0, 0.0, 1.0)))
            parts[name].data.transform(SHIP_TO_BLENDER @ frame.inverted() @ SHIP_TO_BLENDER)
            motion["frame"] = {"origin": [round(v, 5) for v in start], "x": [round(v, 6) for v in x], "y": [round(v, 6) for v in y], "z": [round(v, 6) for v in z],
                               "note": "this part's mesh is in this frame (x along it), not in ship space"}
            frames[name] = frame
    if "--no-export" not in arguments:
        export_glb(ship, os.path.join(out_dir, "ship.glb"))
        for name, obj in parts.items():
            export_glb(obj, os.path.join(out_dir, f"part_{name}.glb"))
        report = {
            "name": NAME,
            "triangles": triangles,
            "materials": [slot.name for slot in ship.material_slots],
            "comment": "Ship space, metres: f forward, r right, u up; the cabin floor is u = 0. Landed, the feet stand on u = -gear_m.",
            "gear_m": GEAR,
            "length": round(hi[1] - lo[1], 2), "width": round(hi[0] - lo[0], 2), "height": round(hi[2] - lo[2], 2),
            "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]},
            "seat": {"f": SEAT_F, "r": 0.0, "u": 0.0},
            "seat_note": "seat is the floor point under the pilot's seat (centreline); the seat stands on a %.2f m plinth and its cushion top is at u = %.2f" % (SEAT_RISE, SEAT_RISE + 0.49),
            "pilot_eye": {"f": EYE[0], "r": EYE[1], "u": EYE[2]},
            "stand_by_seat": {"f": SEAT_F - 0.80, "r": 0.0, "u": 0.0},
            "second_seats": [{"f": 3.95, "r": -1.0, "u": 0.0, "faces": "forward"}, {"f": 3.95, "r": 1.0, "u": 0.0, "faces": "forward"}],
            "cabin": {"f": [RAMP_HINGE_F, BULKHEAD_F - 0.03], "r": [-1.55, 1.55], "u": [0.0, 2.36]},
            "cockpit": {"f": [BULKHEAD_F + 0.17, 6.05], "r": [-1.5, 1.5], "u": [0.0, 2.15],
                        "note": "floor narrows forward: half-width 1.5 at f = 3.2, 1.4 at f = 5.3, 1.15 at f = 6.05 (the dash)",
                        "ceiling_note": "2.15 under the overhead panel back to f = 4.0; forward of the bow frame at f = 4.6 the canopy "
                                        "glass falls from 2.1 to 1.9 over the pilot's head (f = 5.0) and 1.4 at the dash"},
            "canopy": {"panes": 3, "frame_members_across_the_glass": 1, "bow_frame_f": OUTER[S_BOW][0], "windscreen_f": [OUTER[S_BOW][0], OUTER[S_BASE][0]],
                       "quarter_window_f": [round(OUTER[S_BULK][0] + QUARTER_REAR[0], 2), OUTER[S_BOW][0]],
                       "sill_u": {str(OUTER[i][0]): OUTER[i][1][4][1] for i in range(S_REAR, S_BASE + 1)},
                       "roof_u": {str(OUTER[i][0]): OUTER[i][1][7][1] for i in range(S_REAR, S_BASE + 1)}},
            "interior": {"f": [RAMP_HINGE_F, 7.23], "r": [-1.55, 1.55], "u": [0.0, 2.36],
                         "note": "one box round everything you can stand in: cabin, doorway and cockpit"},
            "door": {"f": BULKHEAD_F + 0.07, "half_width": DOOR_HALF, "top": DOOR_TOP, "note": "open doorway; the door leaf is modelled slid into the wall"},
            "ramp_foot": {"f": RAMP_HINGE_F - RAMP_RUN, "r": 0.0, "u": -GEAR},
            "ramp": {"hinge_f": RAMP_HINGE_F, "hinge_u": 0.0, "half_width": RAMP_HALF, "split_m": RAMP_SPLIT,
                     "note": "modelled lowered, in two leaves (parts ramp_inner and ramp_outer); shut, the inner leaf stands in the raked door frame"},
            "parts": [{"name": name, "file": f"part_{name}.glb", **motions[name]} for name in parts],
            "belly_m": round(-lowest, 3),
            "belly_note": "how far the origin stands above flat ground on her belly with the gear up (her lowest point then)",
            "parts_note": "The ship's moving parts, cut out of the one mesh into meshes of their own in ship space (as built: landed, "
                          "ramp down). How each moves: see part_motions in Tools/blender/make_ship_v3.py.",
            "engine_nozzles": NOZZLES,
            "lights": LIGHTS,
            "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices and underside grime", **wear},
            "uv": "box projection, 1 UV unit = 1 metre",
            "displays": displays,
            "displays_note": "The three flight displays on the instrument binnacle, each one flat rectangle with its own material slot. "
                             "centre, normal (out of the screen, toward the reader) and up (toward the picture's top) are in ship space [f, r, u]; "
                             "the picture's right is normal x up taken in Unreal's axes (x = f, y = r, z = u). On these faces alone the UV map is not "
                             "the box projection: it runs 0 to 1 across the rectangle, and in the glb (0, 0) is the top-left corner as the pilot "
                             "sees it and (1, 1) the bottom-right. seen_from_eye is measured at the middle of each edge (negative = left of "
                             "straight ahead); in_game_picture gives the corners in a %g degree wide 16:9 picture looking straight ahead from "
                             "pilot_eye, as fractions of its width and height from the top-left." % GAME_FOV,
            "walk_check": walk, "view_check": view, "headroom_check": headroom, "glass_check": glass, "enclosure_check": enclosed,
        }
        with open(os.path.join(out_dir, "report.json"), "w") as handle:
            json.dump(report, handle, indent=2)
        print("REPORT " + json.dumps(report))
    for name, obj in parts.items():
        obj.matrix_world = SHIP_TO_BLENDER @ frames[name] @ SHIP_TO_BLENDER
    render_previews(out_dir, views)
    # The same ship with her gear up and ramp shut, and half way between, to see that every part goes where it should.
    for suffix, drives, chosen in (("_stowed", {"ramp": 0.0, "gear": 0.0}, ["rear", "rear_low", "gear", "under", "front_low", "side", "cabin", "cabin_back", "chin"]),
                                   ("_moving", {"ramp": 0.62, "gear": 0.55}, ["rear_high", "front_low", "under", "chin"])):
        places = part_matrices(motions, drives)
        for name, obj in parts.items():
            obj.matrix_world = SHIP_TO_BLENDER @ places[name] @ frames[name] @ SHIP_TO_BLENDER
            corners = [SHIP_TO_BLENDER @ (obj.matrix_world @ v.co) for v in obj.data.vertices]
            print("PART %s%s f %.2f..%.2f r %.2f..%.2f u %.2f..%.2f" % (name, suffix, *[v for i in range(3) for v in (min(c[i] for c in corners), max(c[i] for c in corners))]))
        chosen = [v for v in chosen if not views or v in views]
        if chosen:
            render_previews(out_dir, chosen, suffix)
        for name, obj in parts.items():
            obj.matrix_world = SHIP_TO_BLENDER @ frames[name] @ SHIP_TO_BLENDER
    print(f"DONE in {time.time() - started:.1f} s")


main()
