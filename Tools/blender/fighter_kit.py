"""The modelling kit for the Shrike fighter (make_fighter.py): the general-purpose half of
make_ship_v3.py, copied here so the fighter does not change when the Wyvern's script does.

Buckets and basic solids, lofts and the armour plates laid on them, the finishing pass (mirror,
bevel, weighted normals, join), the box-projected UV map, the Wear colour bake, common fittings,
flat instrument faces and flight displays, ray-cast probes and the glass check.

Ship space, in metres: F forward, R right, U up. In Blender the nose points along -Y and up is +Z:
ship (f, r, u) is Blender (-r, -f, u). Call `configure(name, eye)` before building anything.

What differs from the Wyvern's copy:
* every plate laid on a loft is remembered (PLATES), and `on_surface` by default puts a fitting on
  top of whatever plating is under it, so decals and lamps are never buried in a thick plate or
  left hanging over a thin one;
* bolts are left off a plate's cut-off corner;
* long thin plates get a (thinner) inner ring of vertices for the Wear colours too;
* `check_glass` is told where people can look from.
"""


import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

NAME = "ship"                  # set by configure()
EYE = (0.0, 0.0, 1.0)          # the pilot's eye, set by configure()


def configure(name, eye):
    """Says what the mesh is called and where the pilot's eye is (the displays are aimed at it)."""
    global NAME, EYE
    NAME, EYE = name, tuple(eye)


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


def world(p):
    """A local point as a ship-space point."""
    return Context.matrix @ Vector(p)


# ----------------------------------------------------------------------------------------------
# Buckets and the basic solids.
# ----------------------------------------------------------------------------------------------

BUCKETS = {}


def bucket(kind):
    key = (kind, Context.mirror, Context.group)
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


class PanelledAs:
    """A loft for `armor` to plate, cut into panels the way another loft with the same stations
    would be: the plates lie on `loft`, but every size that decides where a strake is cut (and so
    every draw from the random numbers) is measured on `was`. Where the two lofts are the same
    surface the plating is exactly what `was` alone would get."""

    def __init__(self, loft, was):
        self.loft, self.was = loft, was

    def __getattr__(self, name):
        return getattr(self.loft, name)

    def size(self, rect):
        return self.was.size(rect)


def grid_values(lo, hi):
    """lo, every whole number strictly between, then hi."""
    inner = [float(v) for v in range(int(math.floor(lo)) + 1, int(math.ceil(hi))) if lo + 1e-6 < v < hi - 1e-6]
    return [lo] + inner + [hi]


PLATES = {}     # every plate laid so far, by loft: (a0, a1, b0, b1, how far its top stands off the loft)


def plate_top(loft, a, b, default=0.03):
    """How far above the loft's own surface the plating at (a, b) stands: the tallest plate laid
    there so far, or `default` where there is none."""
    tops = [top for a0, a1, b0, b1, top in PLATES.get(loft, ()) if a0 <= a <= a1 and b0 <= b <= b1]
    return max(tops) if tops else default


def plate(loft, rect, slot, height=0.03, gap=0.012, sink=0.02, kind="plate", chamfer=None, lift=0.0):
    """One armour plate on a loft: the patch `rect` = (a0, a1, b0, b1), pulled in by `gap` on every
    side, standing `height` proud of the surface and sunk a little into it so nothing shows
    beneath. `chamfer` cuts corners off a single-facet plate: {corner number: metres}."""
    loft = getattr(loft, "loft", loft)             # (a PanelledAs: the plate itself lies on the real surface)
    a0, a1, b0, b1 = rect
    PLATES.setdefault(loft, []).append((min(a0, a1), max(a0, a1), min(b0, b1), max(b0, b1), height + lift))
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
          kind="plate", skip=None, vents=0.0, chamfers=0.25, bolts=0.3, vent_slot="metal_dark", seen=None, details=0.3):
    """Covers a patch of a loft with armour plates of varied size and height. `slot` is a material
    name or a function of (middle point, outward normal, rng). `skip(point)` leaves a plate out
    (where another part covers the hull); `vents` is the share of small panels that become
    grilles; `seen(point)` limits bolts to plates somebody can actually get close to."""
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
            for corner, (a, b) in enumerate(((a0 + inset_a, b0 + inset_b), (a1 - inset_a, b0 + inset_b), (a1 - inset_a, b1 - inset_b), (a0 + inset_a, b1 - inset_b))):
                if cut and corner in cut:
                    continue                       # that corner of the plate has been cut off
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
    big, narrow = [], []
    for face in bm.faces:
        area = face.calc_area()
        ratio = area / max(face.calc_perimeter(), 1e-6)
        if area > 0.03 and ratio > 0.05:
            big.append(face)
        elif area > 0.012 and ratio > 0.024:
            narrow.append(face)          # long thin plates (a fighter's nose is made of them) get a thinner rim
    bmesh.ops.inset_individual(bm, faces=big, thickness=width, depth=0.0, use_even_offset=True)
    bmesh.ops.inset_individual(bm, faces=narrow, thickness=width * 0.5, depth=0.0, use_even_offset=True)
    bm.to_mesh(mesh)
    bm.free()


def finish_buckets():
    """Turns every bucket into a mesh object: mirror, bevel, shade, weighted normals. Then joins them."""
    objects = []
    for (kind, mirror, group), bm in sorted(BUCKETS.items()):
        width, segments, angle = KINDS[kind]
        if kind == "shell":
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        else:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{kind}_{'pair' if mirror else 'single'}{'_' + group if group else ''}")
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


def on_surface(loft, a, b, lift=None, forward=None):
    """A local frame sitting on a loft at (a, b): local U points straight out of the surface.
    Unless `lift` says otherwise the frame sits on top of whatever plating has been laid there."""
    if lift is None:
        lift = plate_top(loft, a, b)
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
# Instrument faces and the flight displays.
# ----------------------------------------------------------------------------------------------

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


DISPLAY_ASPECT = 1.6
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


# ----------------------------------------------------------------------------------------------
# Ray casts against the finished mesh, and the glass check.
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


def check_glass(ship, inside=(), middle=(0.0, 0.0, 1.0)):
    """Every pane of glass must be a closed solid that faces outward (positive volume), and no glass
    that can be seen may lie on top of another surface facing the same way (closer than 3 mm), which
    would flicker. Glass tucked inside a frame or a wall does not count: nobody sees it. `inside`
    lists places in the ship somebody could look from; `middle` is the middle of the ship, which
    the outside vantage points stand round."""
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
    vantages = [to_blender(p) for p in (EYE, *inside)]      # places inside the ship a person could look from
    for i in range(-1, 2):
        for j in range(-1, 2):
            for k in range(-1, 2):
                if i or j or k:
                    vantages.append(to_blender(middle) + Vector((i, j, k)).normalized() * 40.0)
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
