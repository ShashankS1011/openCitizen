"""Builds the Wyvern V4 Hero Ship — a Star Citizen RSI-inspired multi-role aerospace gunship/dropship.

Redesigned from the ground up on top of `Tools/blender/ship_kit/`:
  - ZERO raised blocky bathroom-tile armor grids (`armor()` / `panelize()` completely removed!)
  - Continuous sculpted multi-chine faceted aerospace hull with precision recessed panel grooves,
    flush livery stripes, recessed cooling louver vents, and flush maintenance hatches
  - Aggressive tapered RSI chisel nose with recessed chin dual-autocannon turret & forward sensor slit
  - Flush sharply-raked multi-pane armored cockpit canopy with unobstructed pilot visibility
  - Blended LERX wing roots flowing into swept angular main wings (~18 m span), upturned winglets,
    underslung missile pylons, and integrated twin faceted mid-wing engine nacelles with raked intakes
    and sculpted hexagonal vectoring plasma thrusters
  - Sculpted twin aft tail booms with outward-canted V-tail stabilizers & auxiliary cruise thrusters
  - High-detail walkable cockpit (HOTAS + 3 live MFDs), pressure bulkhead, and cargo/troop bay
  - 100% drop-in compatibility with SpaceShip.cpp & Content/Ships/wyvern.json (all 13 moving parts,
    exact coordinate system, seat/eye/ramp/gear/displays/lights/nozzles & all 5 geometry checks!)

Usage:
  blender -b --factory-startup --python-exit-code 1 -P Tools/blender/make_wyvern_v4.py -- SourceAssets/generated/ship_v4 [--no-wear] [--no-export]
"""

import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from ship_kit import exterior, geom, interior
from ship_kit.geom import (
    DISPLAYS,
    GEAR_POINTS,
    LIGHTS,
    NOZZLES,
    SHIP_TO_BLENDER,
    SLOTS,
    Loft,
    V,
    bake_wear,
    ball,
    bar,
    box,
    box_project_uvs,
    bucket,
    chamfer_ring,
    cross_seam_line,
    cyl,
    display_uvs,
    emit,
    export_glb,
    fastener,
    finish_buckets,
    flush_access_hatch,
    flush_livery_band,
    grid_solid,
    handhold,
    hex_ring,
    hexa,
    lamp,
    lerp,
    loft_solid,
    louver_vent,
    mirrored,
    mix,
    moving,
    note_light,
    on_surface,
    part_matrices,
    pipe,
    placed,
    prism,
    recessed_seam_line,
    reset_state,
    revolve,
    ring_frame,
    slab_on,
    split_parts,
    spread,
    step_a,
    step_b,
    to_blender,
    trim_uvs,
    world,
)

# ----------------------------------------------------------------------------------------------
# Wyvern V4 Ship Contract Constants (100% compatible with SpaceShip.cpp & wyvern.json)
# ----------------------------------------------------------------------------------------------

NAME = "ship_wyvern"
GEAR = 1.50
SEAT_F = 5.10
SEAT_RISE = 0.09
EYE = (SEAT_F - 0.10, 0.0, 1.37)
RAMP_HINGE_F = -3.60
RAMP_RUN = 4.70
RAMP_HALF = 1.55
RAMP_SPLIT = 2.46
RAMP_FOLD_LIFT = 0.07
BULKHEAD_F = 3.00
DOOR_HALF = 0.52
DOOR_TOP = 2.06

# Sculpted mid-wing integrated engine nacelles & twin tail booms
NAC_R, NAC_U, NAC_F = 4.75, 1.36, -0.55
BOOM_R = 2.38

GEAR_MAIN_RISE = 0.61
GEAR_NOSE_HINGE_U = -0.20
GAME_FOV = 84.0


# ----------------------------------------------------------------------------------------------
# Continuous Multi-Chine Faceted Aerospace Fuselage Shell (ZERO blocky tiles!)
# ----------------------------------------------------------------------------------------------

# Each station is (F, 8 (R, U) points from keel centreline up starboard side to roof centreline):
#   0: keel centre, 1: keel chine, 2: lower armor chine, 3: sharp outer mid-chine (RSI blade edge!),
#   4: canopy sill / upper flank, 5: shoulder chine, 6: roof chine, 7: roof centreline.
CABIN_OUT = [
    (0.0, -0.48),
    (1.06, -0.48),
    (1.86, -0.10),
    (2.16, 0.56),   # Pronounced sharp aerospace chine flare!
    (2.00, 1.44),
    (1.66, 2.28),
    (0.92, 2.70),
    (0.0, 2.72),
]

OUTER = [
    (-3.60, CABIN_OUT),
    (-2.00, CABIN_OUT),
    (0.00, CABIN_OUT),
    (1.60, CABIN_OUT),
    (3.00, [(0.0, -0.48), (1.04, -0.48), (1.82, -0.10), (2.10, 0.54), (1.96, 1.40), (1.64, 2.26), (0.90, 2.68), (0.0, 2.70)]),
    (4.00, [(0.0, -0.46), (0.98, -0.46), (1.68, -0.10), (1.92, 0.48), (1.78, 1.13), (1.46, 2.02), (0.80, 2.38), (0.0, 2.41)]),
    (4.60, [(0.0, -0.45), (0.94, -0.45), (1.58, -0.09), (1.80, 0.46), (1.67, 1.00), (1.35, 1.81), (0.74, 2.12), (0.0, 2.15)]),
    (5.30, [(0.0, -0.43), (0.88, -0.43), (1.48, -0.08), (1.66, 0.43), (1.55, 0.89), (1.24, 1.53), (0.68, 1.775), (0.0, 1.80)]),
    (6.40, [(0.0, -0.37), (0.74, -0.37), (1.24, -0.06), (1.38, 0.38), (1.26, 0.72), (1.00, 1.05), (0.55, 1.20), (0.0, 1.22)]),
    (7.30, [(0.0, -0.30), (0.58, -0.30), (0.96, -0.04), (1.10, 0.30), (0.96, 0.54), (0.74, 0.615), (0.40, 0.667), (0.0, 0.68)]),
    # Sleek tapered RSI chisel nose extending forward to F = 11.00 m (drooping cleanly below pilot sightline!)
    (8.60, [(0.0, -0.32), (0.46, -0.32), (0.74, -0.12), (0.86, 0.12), (0.74, 0.28), (0.52, 0.345), (0.26, 0.385), (0.0, 0.395)]),
    (9.85, [(0.0, -0.30), (0.34, -0.30), (0.54, -0.16), (0.62, 0.00), (0.52, 0.13), (0.35, 0.185), (0.17, 0.215), (0.0, 0.222)]),
    (10.65, [(0.0, -0.26), (0.24, -0.26), (0.37, -0.16), (0.42, -0.05), (0.34, 0.04), (0.23, 0.085), (0.11, 0.105), (0.0, 0.112)]),
    (11.00, [(0.0, -0.22), (0.17, -0.22), (0.26, -0.15), (0.29, -0.07), (0.23, 0.00), (0.16, 0.035), (0.08, 0.050), (0.0, 0.055)]),
]

S_BULK, S_REAR, S_BOW, S_BASE = 4, 5, 6, 9
S_NOSE_MID, S_TIP = 11, len(OUTER) - 1

CABIN_IN = [
    (0.0, -0.02),
    (0.80, -0.02),
    (1.55, -0.02),
    (1.55, 0.55),
    (1.55, 1.45),
    (1.36, 2.05),
    (0.78, 2.36),
    (0.0, 2.36),
]

REAR_RAKE = 0.24
FRAME_DEPTH = 0.07
ROUND = 0.34
GLASS_LIFT, GLASS_THICK = 0.012, 0.022
QUARTER_REAR = (0.40, 0.74)
QUARTER_T = (0.03, 0.97)
CABIN_WINDOWS = {1: (0.28, 0.78, 0.26, 0.78), 2: (0.22, 0.72, 0.26, 0.78)}
COCKPIT_WALL = {4: 0.44, 5: 0.38, 6: 0.34, 7: 0.28, 8: 0.24, 9: 0.24}
INNER_BACK = 0.14


def axis_height(f):
    middles = [(station, (profile[0][1] + profile[7][1]) * 0.5) for station, profile in OUTER]
    for (f0, u0), (f1, u1) in zip(middles, middles[1:]):
        if f <= f1:
            return lerp(u0, u1, min(max((f - f0) / max(f1 - f0, 1e-6), 0.0), 1.0))
    return middles[-1][1]


def outer_ring(index):
    f, profile = OUTER[index]
    rake = REAR_RAKE if index == 0 else 0.0
    return [V(f - rake * max(u, 0.0), r, u) for r, u in profile]


def cabin_ring(f, rake=0.0):
    return [V(f - rake * max(u, 0.0), r, u) for r, u in CABIN_IN]


def cockpit_inner_ring(ring, wall, depth):
    f = ring[0][0]
    flat = [Vector((p[1], p[2])) for p in ring]
    inward = {}
    for k in (4, 5, 6):
        edge = flat[k + 1] - flat[k]
        n = Vector((edge.y, -edge.x)).normalized()
        if n.dot((flat[k] + flat[k + 1]) * 0.5 - Vector((0.0, axis_height(f)))) > 0.0:
            n = -n
        inward[k] = n
    inward[7] = Vector((-inward[6].x, inward[6].y))
    result = [None] * 8
    for k in (4, 5, 6, 7):
        n = inward[4] if k == 4 else inward[k - 1] + inward[k]
        n = n / n.dot(inward[k if k < 7 else 6])
        p = flat[k] + n * depth
        result[k] = V(f, max(p.x, 0.0) if k < 7 else 0.0, p.y)
    width = min(flat[3].x - wall, result[4].y - 0.02)
    u3 = min(0.50, result[4].z - 0.12)
    result[0] = V(f, 0.0, -0.02)
    result[1] = V(f, width * 0.5, -0.02)
    result[2] = V(f, width, -0.02)
    result[3] = V(f, width, u3)
    return result


def inner_rings():
    rings = [cabin_ring(OUTER[0][0], REAR_RAKE)] + [cabin_ring(OUTER[i][0]) for i in (1, 2, 3, 4)]
    behind, ahead = outer_ring(4), outer_ring(5)
    rings.append(cockpit_inner_ring([mix(a, b, INNER_BACK) for a, b in zip(behind, ahead)], COCKPIT_WALL[4], 0.30))
    for index in range(S_REAR, S_BASE + 1):
        rings.append(cockpit_inner_ring(outer_ring(index), COCKPIT_WALL[index], FRAME_DEPTH))
    return rings


def cockpit_half_width(f, inner):
    rings = inner.rings[5:]
    for a, b in zip(rings, rings[1:]):
        if a[2][0] <= f <= b[2][0]:
            return lerp(a[2][1], b[2][1], (f - a[2][0]) / max(b[2][0] - a[2][0], 1e-6))
    return rings[0][2][1] if f < rings[0][2][0] else rings[-1][2][1]


def patch_quad(corners, patch):
    s0, s1, t0, t1 = patch
    def at(s, t):
        return corners[0] * (1 - s) * (1 - t) + corners[1] * s * (1 - t) + corners[2] * s * t + corners[3] * (1 - s) * t
    return [at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)]


def polygon_area(points):
    total = Vector()
    for i in range(1, len(points) - 1):
        total += (points[i] - points[0]).cross(points[i + 1] - points[0])
    return total.length * 0.5


def quarter_hole(corners, part, inner_side):
    t0, t1 = QUARTER_T
    if part == 1:
        places = [(0.0, t0), (1.0, t0), (1.0, t1), (0.0, t1)]
    else:
        s0, s1 = (lerp(QUARTER_REAR[0], QUARTER_REAR[1], t) for t in (t0, t1))
        if inner_side:
            s0 = (s0 - INNER_BACK) / (1.0 - INNER_BACK)
            s1 = (s1 - INNER_BACK) / (1.0 - INNER_BACK)
        places = [(s0, t0), (1.0, t0), (1.0, t1), (s1, t1)]
    return [
        corners[0] * (1 - s) * (1 - t) + corners[1] * s * (1 - t) + corners[2] * s * t + corners[3] * (1 - s) * t
        for s, t in places
    ]


def outer_skin_slot(s, k):
    """Assigns sleek Star Citizen RSI aerospace livery directly onto the continuous outer hull shell!

    ZERO raised tile boxes: the outer hull itself carries crisp, intentional colour-blocking:
      - Belly (k=0, 1): dark thermal composite shielding (`armor_dark`)
      - Lower flank chine (k=2): sleek dark gunmetal (`hull_secondary`)
      - Cabin-to-cockpit structural collar (s=3, k=3..6): dark structural collar (`hull_secondary`)
      - Nose tip sensor fairing (s >= S_TIP - 1): sleek dark composite (`hull_secondary`)
      - Upper fuselage, faceted shoulders & roof (k=3..6): crisp satin aerospace white (`hull_primary`)
    """
    if k in (0, 1):
        return "armor_dark"
    if k == 2:
        return "hull_secondary"
    if s == 3 and k >= 3:
        return "hull_secondary"
    if s >= S_TIP - 1:
        return "hull_secondary"
    if s == S_BASE and k == 6:
        return "decal_dark"   # Anti-glare matte strip directly ahead of pilot windscreen!
    return "hull_primary"


def inner_skin_slot(si, k):
    """Clean composite interior wall panels directly on the inner skin (ZERO blocky interior tiles)."""
    if k in (0, 1):
        return "interior_dark"
    if k == 2:
        return "interior_dark"
    if si > S_BOW:
        return "interior_dark"
    return "interior_panel"


def build_shell():
    """Builds the continuous outer & inner fuselage shell with clean openings and recessed glazing."""
    bm = bucket("shell")
    cache = {}

    def vert(p):
        key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
        if key not in cache:
            cache[key] = bm.verts.new(to_blender(p))
        return cache[key]

    def face(points, towards, slot):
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
        i0 = s if s < S_BULK else s + 1
        return [inner[i0][k], inner[i0 + 1][k], inner[i0 + 1][k + 1], inner[i0][k + 1]]

    def opening(out_corners, in_corners, out_hole, in_hole, frame_slot, glass_at, glass_thick):
        middle = sum(out_hole + in_hole, Vector()) / 8
        for i in range(4):
            j = (i + 1) % 4
            face([out_corners[i], out_corners[j], out_hole[j], out_hole[i]], away_from_axis(out_corners), frame_slot)
            face([in_corners[i], in_corners[j], in_hole[j], in_hole[i]], -away_from_axis(in_corners), "interior_panel")
            rim = [out_hole[i], out_hole[j], in_hole[j], in_hole[i]]
            face(rim, middle - sum(rim, Vector()) / 4, "metal_dark")
        depth = (out_hole[0] - in_hole[0]).length
        t0 = glass_at / depth
        t1 = (glass_at + glass_thick) / depth
        grow = 1.012
        hole_mid = [sum((mix(o, i_, t) for o, i_ in zip(out_hole, in_hole)), Vector()) / 4 for t in (t0, t1)]
        pane = [hole_mid[0] + (mix(o, i_, t0) - hole_mid[0]) * grow for o, i_ in zip(out_hole, in_hole)]
        pane += [hole_mid[1] + (mix(o, i_, t1) - hole_mid[1]) * grow for o, i_ in zip(out_hole, in_hole)]
        glass_panes.append(pane)

    def quarter_opening(s):
        part = s - S_BULK
        out_corners = [outer[s][4], outer[s + 1][4], outer[s + 1][5], outer[s][5]]
        in_corners = inside_of(s, 4)
        out_hole = quarter_hole(out_corners, part, False)
        in_hole = quarter_hole(in_corners, part, True)
        middle = sum(out_hole + in_hole, Vector()) / 8
        for i in range(4):
            j = (i + 1) % 4
            face([out_corners[i], out_corners[j], out_hole[j], out_hole[i]], away_from_axis(out_corners), "hull_primary" if part == 0 and i == 3 else "metal_dark")
            face([in_corners[i], in_corners[j], in_hole[j], in_hole[i]], -away_from_axis(in_corners), "interior_dark")
            if i in ((0, 2, 3) if part == 0 else (0, 2)):
                rim = [out_hole[i], out_hole[j], in_hole[j], in_hole[i]]
                face(rim, middle - sum(rim, Vector()) / 4, "metal_dark")
        if part == 1:
            face([out_corners[1], out_hole[1], in_hole[1], in_corners[1]], V(1, 0, 0), "metal_dark")
            face([out_hole[2], out_corners[2], in_corners[2], in_hole[2]], V(1, 0, 0), "metal_dark")

    # Outer aerospace skin
    for s in range(len(outer) - 1):
        for k in range(7):
            corners = [outer[s][k], outer[s + 1][k], outer[s + 1][k + 1], outer[s][k + 1]]
            if S_BOW <= s < S_BASE and k >= 4:
                continue
            if k == 4 and s in (S_BULK, S_REAR):
                quarter_opening(s)
                continue
            if k == 3 and s in CABIN_WINDOWS:
                inside = inside_of(s, k)
                opening(
                    corners,
                    inside,
                    patch_quad(corners, CABIN_WINDOWS[s]),
                    patch_quad(inside, CABIN_WINDOWS[s]),
                    outer_skin_slot(s, k),
                    0.06,
                    0.03,
                )
                continue
            face(corners, away_from_axis(corners), outer_skin_slot(s, k))
    face(outer[-1], V(1, 0, 0), "metal_dark")

    # Inner cabin & cockpit skin
    for si in range(len(inner) - 1):
        for k in range(7):
            windscreen = si > S_BOW and k >= 4
            quarter = k == 4 and si in (S_BULK + 1, S_REAR + 1)
            window = si <= 3 and k == 3 and si in CABIN_WINDOWS
            if windscreen or quarter or window:
                continue
            corners = [inner[si][k], inner[si + 1][k], inner[si + 1][k + 1], inner[si][k + 1]]
            face(corners, -away_from_axis(corners), inner_skin_slot(si, k))
    face(inner[-1], V(-1, 0, 0), "interior_dark")

    # Windscreen aperture wall rims
    for s in range(S_BOW, S_BASE):
        face([outer[s][4], outer[s + 1][4], inner[s + 2][4], inner[s + 1][4]], V(0, -1, 1), "metal_dark")
    for k in (4, 5, 6):
        face([outer[S_BASE][k], outer[S_BASE][k + 1], inner[S_BASE + 1][k + 1], inner[S_BASE + 1][k]], V(-1, 0, 0.3), "metal_dark")
    for k in (5, 6):
        face([outer[S_BOW][k], outer[S_BOW][k + 1], inner[S_BOW + 1][k + 1], inner[S_BOW + 1][k]], V(1, 0, 0), "metal_dark")

    # Rear boarding ramp frame joining outer & inner skins
    for k in range(7):
        quad = [outer[0][k], outer[0][k + 1], inner[0][k + 1], inner[0][k]]
        face(quad, V(-1, 0, 0.2), "metal_dark")

    for pane in glass_panes:
        emit("raw", pane, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], "glass")

    centres_out = [V(ring[0][0], 0.0, axis_height(ring[0][0])) for ring in outer]
    centres_in = [V(ring[0][0], 0.0, axis_height(ring[0][0])) for ring in inner]
    return (Loft(outer, closed=False, centres=centres_out), Loft(inner, closed=False, centres=centres_in, flip=True))


# ----------------------------------------------------------------------------------------------
# Flush Multi-Pane Armored Canopy (RSI Apollo / Zeus Style)
# ----------------------------------------------------------------------------------------------

class Canopy:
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


def build_canopy(outer):
    """Flush faceted multi-pane canopy with dark weatherstrip seals & sleek structural struts."""
    canopy = Canopy(outer)
    sa = lambda a, b, m: step_a(outer, a, b, m)
    sb = lambda a, b, m: step_b(outer, a, b, m)
    frame_slot, seal_slot = "hull_secondary", "rubber"

    def pane(rows):
        upper = [[canopy.point(a, b) + canopy.normal(a, b) * GLASS_LIFT for a, b in row] for row in rows]
        lower = [[canopy.point(a, b) + canopy.normal(a, b) * (GLASS_LIFT - GLASS_THICK) for a, b in row] for row in rows]
        grid_solid(upper, lower, "glass", "raw")

    def columns(b0, b1):
        values = {4.0, 4.32, 9.68, 10.0}
        for k in (5, 6, 7, 8, 9):
            values.update(k + ROUND * i / 4 for i in range(-4, 5))
            values.add(k + 0.5 if k < 9 else k - 0.5)
        return [b0] + sorted(v for v in values if b0 + 1e-3 < v < b1 - 1e-3) + [b1]

    tuck = 0.028
    # Panoramic wrap-around windscreen pane
    stations = [sa(S_BOW, 5, -tuck)]
    for s in range(S_BOW, S_BASE):
        stations += [s, s + 0.5]
    stations += [S_BASE, sa(S_BASE, 5, tuck)]
    with mirrored(False):
        under = lambda a: 4.0 - tuck / (outer.point(a, 5) - outer.point(a, 4)).length
        pane([[(a, b) for b in columns(under(a), 14.0 - under(a))] for a in stations])

    # Raked side quarter windows
    rear = lambda b: S_BULK + lerp(QUARTER_REAR[0], QUARTER_REAR[1], b - 4.0)
    rows = []
    for u in (0.0, 0.5, 1.0, 1.5, 2.0):
        row = []
        for b in columns(4.0 - 0.03, 5.03):
            a0 = rear(b) - tuck
            a1 = sa(S_BOW, 5, -tuck) - 0.006
            row.append((lerp(a0, S_REAR, u) if u <= 1.0 else lerp(S_REAR, a1, u - 1.0), b))
        rows.append(row)
    pane(rows)

    # Flush bevelled canopy sill rails, cant rails, bow hoop & forward cowl (low-drag profile!)
    stations = [S_BULK + 0.012] + list(range(S_REAR, S_BASE + 1)) + [sa(S_BASE, 4, 0.14)]
    slab_on(outer, [[(a, 3.84), (a, 4.0), (a, sb(a, 4, 0.035))] for a in stations], frame_slot, 0.032, -0.045)
    stations = [rear(4.0) - 0.03] + list(range(S_REAR, S_BASE + 1))
    slab_on(outer, [[(a, 3.94), (a, 4.0), (a, sb(a, 4, 0.055))] for a in stations], seal_slot, 0.020, -0.095, kind="hard")

    stations = [S_BULK + 0.012, S_REAR, S_BOW]
    slab_on(outer, [[(a, sb(a, 5, -0.04)), (a, 5.0), (a, sb(a, 5, 0.055))] for a in stations], frame_slot, 0.032, -0.045)
    stations = [rear(5.0) - 0.03, S_REAR, S_BOW]
    slab_on(outer, [[(a, sb(a, 5, -0.058)), (a, 5.0), (a, sb(a, 5, 0.02))] for a in stations], seal_slot, 0.020, -0.095, kind="hard")

    # Raked rear quarter-window strut
    slab_on(outer, [[(rear(b) - 0.02, b), (rear(b) + 0.06, b)] for b in (3.98, 4.0, 5.0, 5.02)], seal_slot, 0.024, -0.10, kind="hard")

    with mirrored(False):
        # Sleek forward canopy cowl across windscreen base
        rings = (3.95, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_BASE, b, m) if m else S_BASE, b) for b in rings] for m in (-0.04, 0.0, 0.14)], "hull_secondary", 0.038, -0.045, seam=True)
        rings = (3.97, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_BASE, b, m) if m else S_BASE, b) for b in rings] for m in (-0.062, 0.0, 0.02)], seal_slot, 0.024, -0.10, kind="hard", seam=True)
        # Main structural bow hoop frame
        rings = (3.92, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_BOW, b, m) if m else S_BOW, b) for b in rings] for m in (-0.045, 0.0, 0.045)], frame_slot, 0.042, -0.045, seam=True)
        rings = (3.97, 4.0, 4.9, 5.0, 6.0, 7.0)
        back = {b: (-0.068 if b < 4.95 else -0.042) for b in rings}
        slab_on(outer, [[(sa(S_BOW, b, m if m >= 0 else back[b]) if m else S_BOW, b) for b in rings] for m in (-1, 0.0, 0.068)], seal_slot, 0.024, -0.10, kind="hard", seam=True)
    return canopy


# ----------------------------------------------------------------------------------------------
# Precision Aerospace Hull Seams, Livery Stripes & Sculpted Nose/Spine Fairings
# ----------------------------------------------------------------------------------------------

def build_aerospace_surface_details(outer, inner, variant="gunship"):
    """Applies Star Citizen RSI precision panel seams, bold livery stripes, hatches, probes & stencils."""
    is_medivac = (variant == "medivac")
    # Bold aerospace racing stripe running smoothly along the upper flank chine
    flush_livery_band(outer, [4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0], 3.52, 3.74, "hull_accent", lift=0.005, sink=0.008)
    # Matching dark structural pinstripe framing the livery band
    flush_livery_band(outer, [4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0], 3.44, 3.51, "armor_dark", lift=0.004, sink=0.008)
    # Sweeping dorsal nose accent chevron panels (ahead of windscreen)
    flush_livery_band(outer, [9.15, 10.0, 11.0, 11.6], 4.85, 5.22, "hull_accent", lift=0.005, sink=0.008)
    # Clean longitudinal recessed panel seam grooves along hull flowlines
    recessed_seam_line(outer, 0.0, 3.0, 4.50, half_w_b=0.014)
    recessed_seam_line(outer, 0.0, 3.0, 5.60, half_w_b=0.014)
    recessed_seam_line(outer, 9.2, 12.0, 5.95, half_w_b=0.016)
    # Transverse structural bulkhead seam grooves (cleanly spaced, NOT noisy grids!)
    for s_seam in (1.0, 2.0, 4.02, 10.0, 11.0):
        b_hi = 3.92 if s_seam == 4.02 else 6.85
        cross_seam_line(outer, s_seam, 1.0, b_hi, half_w_a=0.012)

    # Flush layered maintenance hatches with hinges, recessed finger-latches & bolts
    for a, b in ((0.55, 2.48), (2.55, 2.48), (5.0, 2.48), (10.35, 3.20), (1.35, 5.05), (9.65, 5.45), (0.85, 4.15), (3.40, 2.55)):
        with on_surface(outer, a, b, lift=0.002):
            flush_access_hatch(0.30, 0.52, slot="hull_trim")
    # Precision structural spar fastener rows along upper hull chine & LERX shoulders
    for a_f in (0.4, 1.2, 2.0, 2.8, 3.6, 4.8, 6.0, 7.6, 8.8, 9.8, 10.6):
        p_f, n_f = outer.point(a_f, 3.85), outer.normal(a_f, 3.85).normalized()
        fastener(p_f + n_f * 0.004, n_f, radius=0.009, slot="metal_bare")
        if a_f <= 3.0 or a_f >= 9.0:
            p_u, n_u = outer.point(a_f, 5.65), outer.normal(a_f, 5.65).normalized()
            fastener(p_u + n_u * 0.004, n_u, radius=0.009, slot="metal_bare")

    # Machined titanium pitot/static air-data sensor probes on nose cheeks (below sightline)
    with on_surface(outer, 10.25, 3.45, lift=0.002):
        exterior.pitot_sensor_probe(scale=0.92)
    with on_surface(outer, 11.45, 3.30, lift=0.002):
        exterior.pitot_sensor_probe(scale=0.72)

    # Crisp UV-mapped aerospace hull stencils & diagonal hazard chevrons (Band 9 & Band 4!)
    with on_surface(outer, 5.85, 3.16, lift=0.004):
        exterior.hull_stencil_plate("rescue", length=0.58, height=0.16, v_along_r=-1.0)
    with on_surface(outer, 2.25, 4.05, lift=0.004):
        exterior.hull_stencil_plate("rescue" if is_medivac else "wyv04", length=0.82, height=0.22, v_along_r=-1.0)
    with on_surface(outer, 10.85, 3.10, lift=0.004):
        exterior.chevron_trim_strip(length=0.62, height=0.10, rescue_red=is_medivac, v_along_r=-1.0)
    with on_surface(outer, 10.35, 6.25, lift=0.004):
        exterior.hull_stencil_plate("no_step", length=0.46, height=0.14, v_along_r=-1.0)
    with on_surface(outer, 0.45, 3.25, lift=0.004):
        exterior.chevron_trim_strip(length=0.58, height=0.11, rescue_red=is_medivac, v_along_r=-1.0)

    # Medivac bold crimson rescue cross emblem flush on upper fuselage shoulder flanks
    if is_medivac:
        with on_surface(outer, 1.55, 5.10, lift=0.005):
            box((-0.44, -0.11, -0.003), (0.44, 0.11, 0.004), "hull_accent", kind="raw")
            box((-0.11, -0.44, -0.003), (0.11, 0.44, 0.004), "hull_accent", kind="raw")

    # Recessed cabin window frames (crisp dark trim rings)
    for s, (s0, s1, t0, t1) in CABIN_WINDOWS.items():
        for b_edge in (3.0 + t0 - 0.03, 3.0 + t1 + 0.03):
            flush_livery_band(outer, [s + s0 - 0.03, s + s1 + 0.03], b_edge - 0.025, b_edge + 0.025, "metal_dark", lift=0.012, sink=0.010, kind="fine")

    # Sculpted forward nose chisel sensor slit & twin chin strake winglets
    ring = outer.rings[S_TIP]
    f = ring[0][0]
    middle = (ring[0][2] + ring[7][2]) * 0.5
    outline = list(ring) + [V(p[0], -p[1], p[2]) for p in reversed(ring[1:7])]
    shrunk = lambda w, h, dx: [V(f + dx, p[1] * w, middle + (p[2] - middle) * h) for p in outline]
    with mirrored(False):
        prism(shrunk(0.96, 0.94, -0.02), (0.042, 0.0, 0.0), "metal_dark", kind="plate")
        ring_frame(shrunk(0.90, 0.80, 0.0), shrunk(0.74, 0.46, 0.0), (0.038, 0.0, 0.0), "metal_bare", kind="fine")
        prism(shrunk(0.76, 0.48, 0.0), (0.024, 0.0, 0.0), "decal_dark", kind="raw")
        # Subtle glowing cyan forward sensor optics inside the nose chisel slit
        box((f + 0.020, -0.11, middle - 0.022), (f + 0.034, 0.11, middle + 0.022), "screen", kind="raw")

    # Sleek forward nose cheek sensor strakes (RSI Polaris/Zeus faceted nose armor ridges)
    strake_rings = [
        [V(7.45, 1.02, 0.24), V(7.45, 1.18, 0.28), V(7.45, 1.12, 0.40), V(7.45, 0.96, 0.36)],
        [V(9.10, 0.68, 0.06), V(9.10, 0.84, 0.09), V(9.10, 0.78, 0.18), V(9.10, 0.64, 0.16)],
        [V(10.55, 0.35, -0.06), V(10.55, 0.46, -0.04), V(10.55, 0.41, 0.02), V(10.55, 0.32, 0.00)],
    ]
    loft_solid(strake_rings, "hull_secondary", kind="plate")

    # Rear boarding door frame hazard markings (clean bevelled trim)
    frame = Loft([outer.rings[0], inner.rings[0]], closed=False, towards=(-1.0, 0.0, 0.25))
    for k in (2, 3, 4):
        stripes = 5 if k != 2 else 3
        for i in range(stripes):
            flush_livery_band(frame, [0.08, 0.92], k + i / stripes + 0.015, k + (i + 1) / stripes - 0.015, "hazard" if i % 2 == 0 else "armor_dark", lift=0.008, sink=0.006)


def build_dorsal_spine(variant="gunship"):
    """Low-profile sculpted faceted RSI dorsal spine with recessed greeble service trenches,
    heat louvers, docking collar, ramp hood & modular mission sensor hardpoint."""
    is_medivac = (variant == "medivac")
    roof = 2.70
    sp_prof = [(0.82, -0.04), (0.72, 0.16), (0.44, 0.30), (0.0, 0.31)]
    stations = [(3.45, 0.36, 0.22), (2.55, 0.96, 0.95), (0.20, 1.04, 1.04), (-2.40, 1.02, 1.02), (-4.25, 0.94, 0.96)]
    half = lambda f, w, h: [V(f, r * w, roof + (u * h if u > 0 else u)) for r, u in sp_prof]

    with mirrored(False):
        rings = [half(*s) + [V(p[0], -p[1], p[2]) for p in reversed(half(*s)[:-1])] for s in stations]
        loft_solid(
            rings,
            lambda st, ed: "hull_secondary" if ed in (0, 5) else "hull_primary",
            kind="plate",
        )

    top = roof + 0.31
    # Recessed armored hull greeble service trenches flanking the dorsal spine (coolant hoses, manifolds & grilles!)
    with placed((-0.65, 0.88, roof + 0.03), forward=(1, 0, 0), up=(0, 0.35, 0.94)):
        exterior.greeble_service_trench(length=2.85, width=0.22, depth=0.052)
    # Recessed side cooling louver vents along the dorsal spine cheeks
    for f0, f1 in ((1.10, 2.15), (-3.55, -2.55)):
        with placed(((f0 + f1) * 0.5, 0.72, roof + 0.08), forward=(1, 0, 0), up=(0, 0.92, 0.38)):
            louver_vent((-(f1 - f0) * 0.46, -0.075, -0.015), ((f1 - f0) * 0.46, 0.075, 0.018), axis=0, pitch=0.065)
    # Angled whip comms aerials flanking aft spine shoulder
    with placed((-2.95, 0.62, roof + 0.19), forward=(1, 0, 0), up=(0, 0.25, 0.97)):
        exterior.whip_comms_antenna(height=0.52, sweep=0.24)

    with mirrored(False):
        # Flush circular docking collar + crisp DOCK stencil plate
        with placed((0.80, 0.0, top)):
            exterior.dorsal_docking_collar()
        with placed((1.52, 0.0, top + 0.008), forward=(0, 1, 0), up=(0, 0, 1)):
            exterior.hull_stencil_plate("dock", length=0.42, height=0.14, v_along_r=1.0)
        # Recessed dorsal radiator louver bay aft of docking collar
        with placed((-0.95, 0.0, top + 0.005)):
            exterior.radiator_louver_bay(length=1.55, width=0.62, depth=0.036, slats=14)
        # Modular dorsal mission hardpoint: Gunship comms mast vs Medivac long-range SAR radar dome!
        if is_medivac:
            with placed((-2.65, 0.0, top + 0.01)):
                exterior.medivac_radar_dome(scale=1.08)
            with placed((2.15, 0.0, top + 0.01)):
                exterior.sensor_blade_mast(0.36, slot="hull_accent")
        else:
            sensor_rings = [
                hex_ring(-2.15, 0.0, top + 0.08, 0.28, 0.09, 0.72, 0.82),
                hex_ring(-2.65, 0.0, top + 0.09, 0.30, 0.10, 0.72, 0.82),
                hex_ring(-3.25, 0.0, top + 0.06, 0.20, 0.07, 0.72, 0.82),
            ]
            loft_solid(sensor_rings, "hull_secondary", kind="plate")
            with placed((2.15, 0.0, top + 0.01)):
                exterior.faceted_comms_mast(height=0.46, slot="hull_secondary")
            with placed((-3.55, 0.0, top + 0.01)):
                exterior.sensor_blade_mast(0.32, slot="hull_accent")
        # Dorsal anti-collision red strobe beacon
        cyl((-1.92, 0.0, top + 0.01), (-1.92, 0.0, top + 0.06), 0.065, "metal_dark", n=14)
        ball((-1.92, 0.0, top + 0.085), 0.052, "light_red", n=12, kind="raw")
        note_light("beacon", (-1.92, 0.0, top + 0.085))
        # Sculpted faceted hood over rear boarding ramp with triple floodlights
        prism(
            [V(-3.98, -1.52, 2.82), V(-4.88, -1.36, 2.72), V(-4.96, -1.36, 2.60), V(-4.12, -1.52, 2.42)],
            (0.0, 3.04, 0.0),
            "hull_secondary",
            kind="plate",
        )
        prism(
            [V(-4.08, -0.78, 2.85), V(-4.92, -0.68, 2.75), V(-4.98, -0.68, 2.66), V(-4.04, -0.78, 2.76)],
            (0.0, 1.56, 0.0),
            "hull_primary",
            kind="plate",
        )
        for r in (-0.90, 0.0, 0.90):
            box((-4.78, r - 0.16, 2.54), (-4.46, r + 0.16, 2.58), "metal_dark")
            lamp("ramp_flood", "light_white", (-4.75, r - 0.13, 2.532), (-4.49, r + 0.13, 2.542))

    # Dorsal EVA grab rails
    handhold((1.50, 0.56, top - 0.05), (0.20, 0.56, top - 0.05), (0.0, 0.6, 0.8))
    handhold((-0.25, 0.56, top - 0.05), (-1.55, 0.56, top - 0.05), (0.0, 0.6, 0.8))


# ----------------------------------------------------------------------------------------------
# Swept Angular Main Wings (~18 m Span), Blended LERX & Upturned Winglets
# ----------------------------------------------------------------------------------------------

def wing_airfoil(r, le, te, u, thick, camber=0.05):
    """Crisp 8-point faceted aerospace supersonic airfoil section."""
    chord = le - te
    return [
        V(le, r, u + 0.025),
        V(le - 0.22 * chord, r, u + thick * (0.52 + camber)),
        V(le - 0.62 * chord, r, u + thick * 0.48),
        V(te, r, u + 0.022),
        V(te, r, u - 0.022),
        V(le - 0.62 * chord, r, u - thick * 0.42),
        V(le - 0.22 * chord, r, u - thick * 0.44),
        V(le, r, u - 0.025),
    ]


def build_wings():
    """Blended LERX strakes + swept angular main wings (~18 m span) + upturned winglets."""
    # Blended Leading-Edge Root Extension (LERX) sweeping smoothly out from forward fuselage flanks
    lerx_stations = [
        (1.88, 4.35, -3.55, 1.05, 0.68),
        (2.55, 3.25, -3.35, 1.24, 0.56),
        (3.65, 2.10, -3.00, 1.32, 0.46),
        (4.65, 1.45, -2.75, 1.36, 0.42),   # Blends seamlessly into the sculpted engine nacelle!
        (5.65, 0.65, -2.65, 1.34, 0.34),   # Outer wing emerges crisply beyond nacelle
        (7.35, -0.95, -3.05, 1.24, 0.24),  # Aggressive aft sweep!
        (8.85, -2.45, -3.55, 1.15, 0.14),
    ]
    rings = [wing_airfoil(*s) for s in lerx_stations]
    loft_solid(
        rings,
        lambda st, ed: (
            "metal_dark"
            if ed in (3, 7)
            else "hull_secondary"
            if ed in (0, 4, 5, 6)
            else "hull_accent"
            if (st == 5 and ed == 1)
            else "hull_primary"
        ),
        kind="plate",
    )
    wing_loft = Loft(rings)

    # Crisp aerospace flap/aileron recessed seams & livery stripes on outer wing panels
    for st0, st1 in ((1.0, 2.95), (4.05, 5.95)):
        recessed_seam_line(wing_loft, st0, st1, 1.98, half_w_b=0.024)
    # Bold burnt-orange wing leading stripe outboard of nacelle
    flush_livery_band(wing_loft, [4.15, 5.0, 5.85], 0.12, 0.85, "hull_accent", lift=0.005, sink=0.006)
    # Flush dorsal wing access hatches, wing-root greeble trench, vortex generators & NO STEP stencil
    for st in (1.5, 4.65):
        with on_surface(wing_loft, st, 1.45, lift=0.002):
            flush_access_hatch(0.42, 0.65, slot="hull_trim")
    # Recessed armored greeble service channel along nacelle wing-root!
    with on_surface(wing_loft, 2.25, 1.55, lift=0.004, forward=(1, 0, 0)):
        exterior.greeble_service_trench(length=1.85, width=0.26, depth=0.048)
    # Aerodynamic vortex generators / strake fences on upper wing leading shoulder
    with on_surface(wing_loft, 4.95, 1.08, lift=0.002, forward=(1, 0, 0)):
        exterior.vortex_generator_row(count=5, span=0.88, height=0.040, chord=0.11)
    # Crisp NO STEP stencil plate on upper wing panel
    with on_surface(wing_loft, 5.15, 1.65, lift=0.004, forward=(1, 0, 0)):
        exterior.hull_stencil_plate("no_step", length=0.52, height=0.16, v_along_r=1.0)
    # Sculpted aerodynamic under-wing aileron/flap hinge fairings with exposed hydraulic actuator rods!
    for st in (1.6, 2.5, 4.45, 5.35):
        p = wing_loft.point(st, 5.0)
        with placed((p[0], p[1], p[2] - 0.02)):
            exterior.flap_hinge_fairing(length=1.08 if st < 3.0 else 0.92)

    # Aggressive canted upturned wingtip winglet + ventral fence (RSI Scorpius / Polaris flair!)
    tip_rings = [
        wing_airfoil(8.82, -2.42, -3.54, 1.15, 0.14),
        wing_airfoil(9.05, -2.72, -3.68, 1.45, 0.11),
        wing_airfoil(9.26, -3.15, -3.86, 2.02, 0.08),
    ]
    loft_solid(
        tip_rings,
        lambda st, ed: "hull_accent" if st == 1 and ed in (1, 2) else "hull_secondary" if ed in (0, 3, 7) else "hull_primary",
        kind="plate",
    )
    # Ventral wingtip sensor fence
    prism(
        [V(-2.45, 8.80, 1.10), V(-3.55, 8.80, 1.10), V(-3.72, 8.92, 0.72), V(-3.05, 8.92, 0.74)],
        (0.0, 0.065, 0.0),
        "hull_secondary",
        kind="plate",
    )
    # Wingtip RCS vernier pocket
    with placed((-2.35, 8.35, 1.28), forward=(1, 0, 0), up=(0, 0.2, 0.98)):
        exterior.rcs_vernier_pod(scale=0.72)

    # Port (red) & Starboard (green) wingtip navigation light housings + protective titanium light guards
    with mirrored(False):
        for side, slot in ((-1, "light_red"), (1, "light_green")):
            r_nav = side * 9.08
            box((-3.08, r_nav - 0.04, 1.38), (-2.62, r_nav + 0.04, 1.50), "metal_dark", kind="fine")
            lamp(
                "nav_" + ("red_port" if side < 0 else "green_starboard"),
                slot,
                (-3.02, r_nav + (side * 0.032 if side > 0 else side * 0.048), 1.41),
                (-2.68, r_nav + (side * 0.048 if side > 0 else side * 0.032), 1.47),
            )
            with placed((-2.85, r_nav + side * 0.038, 1.44), forward=(1, 0, 0), up=(0, 0, 1)):
                exterior.wingtip_light_guard(length=0.52, stand=side * 0.072)
    return wing_loft


# ----------------------------------------------------------------------------------------------
# Sculpted Twin Integrated Faceted Engine Nacelles (RSI Polaris / Apollo Style)
# ----------------------------------------------------------------------------------------------

def build_nacelles():
    """Muscular faceted hexagonal mid-wing engine pods via reusable ship_kit.exterior module."""
    with placed((NAC_F, NAC_R, NAC_U)):
        exterior.main_thruster_nacelle_pod(scale=1.0, accent_lip=True)

    # Register main nacelle nozzles for SpaceShip.cpp VFX plumes
    for side in (-1, 1):
        NOZZLES.append(
            {
                "name": "nacelle_" + ("left" if side < 0 else "right"),
                "point": [round(NAC_F - 3.81, 3), side * NAC_R, NAC_U],
                "direction": [-1.0, 0.0, 0.0],
                "radius": 0.62,
                "pivot": [NAC_F, side * NAC_R, NAC_U],
                "pivot_axis": [0.0, 1.0, 0.0],
            }
        )


# ----------------------------------------------------------------------------------------------
# Sculpted Twin Tail Booms & Outward-Canted V-Tail Stabilizers
# ----------------------------------------------------------------------------------------------

def build_booms_and_tail():
    """Twin sculpted faceted tail booms framing the rear cargo bay + outward-canted V-tail fins."""
    stations = [
        (2.45, 2.24, 1.92, 0.36, 0.40),
        (1.65, 2.34, 1.96, 0.44, 0.48),
        (0.20, BOOM_R, 1.98, 0.48, 0.52),
        (-3.60, BOOM_R, 1.98, 0.48, 0.52),
        (-6.40, BOOM_R, 2.04, 0.42, 0.46),
        (-9.10, BOOM_R, 2.16, 0.34, 0.38),
        (-10.55, BOOM_R, 2.22, 0.27, 0.32),
    ]
    rings = [hex_ring(f, r, u, w, h, 0.72, 0.68) for f, r, u, w, h in stations]
    loft_solid(
        rings,
        lambda st, ed: "hull_primary" if ed in (2, 3) else "hull_secondary" if ed in (1, 4, 5) else "armor_dark",
        kind="plate",
    )
    boom_loft = Loft(rings)

    # Flush livery stripe, structural join collars, warning stencil & formation lights along outboard boom flank
    flush_livery_band(boom_loft, [2.0, 3.0, 4.0, 5.0], 2.10, 2.42, "hull_accent", lift=0.005, sink=0.006)
    with placed((-3.60, BOOM_R, 1.98)):
        exterior.tail_boom_collar(half_w=0.48, half_h=0.52, length=0.34)
    with placed((-7.45, BOOM_R, 2.09)):
        exterior.tail_boom_collar(half_w=0.39, half_h=0.43, length=0.32)
    with on_surface(boom_loft, 5.15, 2.50, lift=0.004):
        exterior.hull_stencil_plate("warning_thrust", length=0.66, height=0.14, v_along_r=-1.0)
    for st in (2.6, 4.4):
        with on_surface(boom_loft, st, 1.5, lift=0.008):
            box((-0.44, -0.04, -0.02), (0.44, 0.04, 0.012), "metal_dark")
            lamp("formation", "light_white", (-0.40, -0.022, 0.012), (0.40, 0.022, 0.018))

    # Forward boom shoulder intake scoop (sleek faceted shroud + stator vanes)
    f, r, u, w, h = stations[0]
    with placed((f, r, u)):
        exterior.raked_nacelle_intake(width=w * 2.05, height=h * 1.95, depth=0.46, accent_lip=True)

    # Aft auxiliary cruise thruster in each boom tail + aft RCS vernier pods
    f, r, u, w, h = stations[-1]
    with placed((f, r, u)):
        exterior.round_aux_thruster(radius=0.23, depth=0.44)
    for side in (-1, 1):
        NOZZLES.append(
            {
                "name": "boom_aux_" + ("left" if side < 0 else "right"),
                "point": [round(f - 0.44, 3), side * r, u],
                "direction": [-1.0, 0.0, 0.0],
                "radius": 0.19,
            }
        )
    with on_surface(boom_loft, 5.5, 1.5, lift=0.004):
        exterior.rcs_vernier_pod(scale=0.76)
    with on_surface(boom_loft, 5.5, 3.5, lift=0.004):
        exterior.rcs_vernier_pod(scale=0.76)

    # Dramatic Outward-Canted Swept V-Tail Stabilizers (RSI gunship aesthetic, open over ramp!)
    fin_root = dict(le=-7.45, te=-10.50, r=BOOM_R, u=2.36, thick=0.22)
    fin_tip = dict(le=-10.05, te=-11.35, r=BOOM_R + 1.28, u=4.72, thick=0.10)

    def fin_sec(t):
        le = lerp(fin_root["le"], fin_tip["le"], t)
        te = lerp(fin_root["te"], fin_tip["te"], t)
        rr = lerp(fin_root["r"], fin_tip["r"], t)
        uu = lerp(fin_root["u"], fin_tip["u"], t)
        th = lerp(fin_root["thick"], fin_tip["thick"], t)
        ch = le - te
        return [
            V(le, rr + 0.025, uu),
            V(le - 0.26 * ch, rr + th * 0.5, uu),
            V(le - 0.72 * ch, rr + th * 0.5, uu),
            V(te, rr + 0.018, uu),
            V(te, rr - 0.018, uu),
            V(le - 0.72 * ch, rr - th * 0.5, uu),
            V(le - 0.26 * ch, rr - th * 0.5, uu),
            V(le, rr - 0.025, uu),
        ]

    fin_rings = [fin_sec(t) for t in (0.0, 0.25, 0.76, 1.0)]
    loft_solid(
        fin_rings,
        lambda st, ed: (
            "metal_dark"
            if ed in (3, 7)
            else "hull_accent"
            if st == 2 and ed in (1, 2, 5, 6)
            else "hull_secondary"
            if ed in (0, 4)
            else "hull_primary"
        ),
        kind="plate",
    )
    fin_loft = Loft(fin_rings)
    # Recessed rudder trim seam & formation light strip on canted fin
    recessed_seam_line(fin_loft, 0.08, 2.0, 2.0, half_w_b=0.03)
    with on_surface(fin_loft, 1.35, 1.5, lift=0.008):
        box((-0.38, -0.045, -0.02), (0.38, 0.045, 0.012), "metal_dark")
        lamp("formation", "light_white", (-0.34, -0.024, 0.012), (0.34, 0.024, 0.018))

    # Compact ventral tail skeg under each boom aft end
    prism(
        [V(-8.20, BOOM_R - 0.04, 1.80), V(-10.45, BOOM_R - 0.04, 1.94), V(-10.65, BOOM_R + 0.14, 1.32), V(-9.35, BOOM_R + 0.10, 1.36)],
        (0.0, 0.08, 0.0),
        "hull_secondary",
        kind="plate",
    )

    # White aft tail strobe light mounted on starboard fin tip
    with mirrored(False):
        box((-11.38, fin_tip["r"] - 0.05, fin_tip["u"] - 0.04), (-11.28, fin_tip["r"] + 0.05, fin_tip["u"] + 0.04), "metal_dark", kind="fine")
        lamp("nav_white_tail", "light_white", (-11.39, fin_tip["r"] - 0.035, fin_tip["u"] - 0.025), (-11.38, fin_tip["r"] + 0.035, fin_tip["u"] + 0.025))
    return boom_loft, fin_loft


# ----------------------------------------------------------------------------------------------
# Main Landing Gear Pods, Gear, Boarding Ramp & Weapons
# ----------------------------------------------------------------------------------------------

def build_gear_pods():
    """Sculpted faceted lower fuselage sponson pods housing the main landing gear."""
    stations = [
        (2.75, 1.96, 0.00, 0.12, 0.14),
        (1.65, 2.24, 0.02, 0.38, 0.44),
        (0.40, 2.34, 0.03, 0.48, 0.52),
        (-3.00, 2.34, 0.03, 0.48, 0.52),
        (-4.00, 2.24, 0.08, 0.36, 0.42),
        (-4.75, 2.08, 0.16, 0.14, 0.18),
    ]
    rings = [hex_ring(f, r, u, w, h, 0.74, 0.72) for f, r, u, w, h in stations]
    loft_solid(
        rings,
        lambda st, ed: "armor_dark" if ed == 0 else "hull_primary" if ed == 3 else "hull_secondary",
        kind="plate",
    )
    pod_loft = Loft(rings)
    # Bold burnt-orange accent stripe + recessed cooling louver on sponson flank
    flush_livery_band(pod_loft, [2.0, 2.5, 3.0], 1.18, 1.34, "hull_accent", lift=0.005, sink=0.006)
    with placed((0.85, 2.76, 0.10), forward=(1, 0, 0), up=(0, 1, 0)):
        louver_vent((-0.55, -0.14, -0.02), (0.55, 0.14, 0.025), axis=0, pitch=0.07)
    # Recessed refuelling port & hazard ring
    with on_surface(pod_loft, 2.75, 1.60, lift=0.004):
        revolve((0, 0, 0), (0, 0, 1), [(-0.015, 0.12), (0.012, 0.12), (0.012, 0.095), (-0.015, 0.095)], "hazard", n=20, loop=True)
        revolve((0, 0, 0), (0, 0, 1), [(-0.015, 0.095), (0.006, 0.095), (0.012, 0.08), (0.012, 0.0)], "metal_bare", n=20)
    # Crew boarding step
    box((-0.75, 2.76, 0.18), (-0.15, 2.94, 0.22), "metal_dark")
    for f in (-0.70, -0.20):
        bar((f, 2.72, 0.08), (f, 2.92, 0.19), 0.03, 0.03, "metal_dark")


def build_gear():
    """Articulated landing gear & bay doors matching SpaceShipParts.cpp part names & motions."""
    main_f, main_r = -2.1, 2.34
    top = GEAR - 0.49
    with placed((main_f, main_r, -GEAR)):
        exterior.landing_gear_leg(top, parts={"leg": "gear_main_{side}"})
        for side in (-1, 1):
            with moving(("door_main_in_{side}", "door_main_out_{side}")[side > 0]):
                hexa(
                    [
                        V(0.80, side * 0.36, top),
                        V(-1.15, side * 0.36, top),
                        V(-1.15, side * 0.39, top),
                        V(0.80, side * 0.39, top),
                        V(0.72, side * 0.50, top - 0.40),
                        V(-1.05, side * 0.50, top - 0.40),
                        V(-1.05, side * 0.53, top - 0.40),
                        V(0.72, side * 0.53, top - 0.40),
                    ],
                    "hull_secondary",
                    kind="plate",
                )
                for f in (0.45, -0.75):
                    bar(V(f, side * 0.20, top + 0.02), V(f, side * 0.44, top - 0.22), 0.025, 0.025, "metal_bare", kind="fine")
                    # Inner door hydraulic retraction cylinder + hinge knuckle
                    cyl(V(f + 0.12, side * 0.36, top), V(f - 0.12, side * 0.36, top), 0.022, "metal_bare", n=8, kind="raw")
                    bar(V(f, side * 0.46, top - 0.32), V(f, side * 0.38, top - 0.08), 0.020, 0.020, "metal_dark", kind="raw")
                bar(V(0.74, side * 0.515, top - 0.40), V(-1.06, side * 0.515, top - 0.40), 0.035, 0.035, "hazard", kind="fine")
        box((0.82, -0.36, top - 0.01), (-1.17, 0.36, top + 0.05), "metal_dark", kind="raw")

    top = GEAR - 0.41
    with placed((6.05, 0.0, -GEAR)), mirrored(False):
        exterior.landing_gear_leg(top, twin=True, parts={"leg": "gear_nose", "foot": "gear_nose_foot", "brace": "gear_nose_brace"})
        for side in (-1, 1):
            with moving(("door_nose_l", "door_nose_r")[side > 0]):
                hexa(
                    [
                        V(0.60, side * 0.30, top),
                        V(-1.15, side * 0.30, top),
                        V(-1.15, side * 0.33, top),
                        V(0.60, side * 0.33, top),
                        V(0.54, side * 0.44, top - 0.34),
                        V(-1.05, side * 0.44, top - 0.34),
                        V(-1.05, side * 0.47, top - 0.34),
                        V(0.54, side * 0.47, top - 0.34),
                    ],
                    "armor_dark",
                    kind="plate",
                )
        box((0.62, -0.30, top - 0.03), (-1.17, 0.30, top + 0.05), "metal_dark", kind="raw")


def ramp_frame():
    drop = GEAR - 0.03
    angle = math.atan2(drop, RAMP_RUN)
    length = math.hypot(drop, RAMP_RUN)
    return (
        placed((RAMP_HINGE_F, 0.0, 0.0), forward=(-math.cos(angle), 0.0, -math.sin(angle)), up=(-math.sin(angle), 0.0, math.cos(angle))),
        length,
        angle,
    )


def ramp_closed_deg():
    _, _, angle = ramp_frame()
    down = math.atan2(-math.sin(angle), -math.cos(angle))
    shut = math.atan2(1.0, -REAR_RAKE)
    return math.degrees(down - shut) % 360.0


def part_motions():
    """Exact SpaceShipParts.cpp motion definitions for all 13 moving parts."""
    motions = {}
    _, _, angle = ramp_frame()
    down = Vector((-math.cos(angle), 0.0, -math.sin(angle)))
    normal = Vector((-math.sin(angle), 0.0, math.cos(angle)))
    hinge = V(RAMP_HINGE_F, 0.0, 0.0)
    r_axis, f_axis, u_axis = [0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]
    point = lambda p: [round(p[0], 4), round(p[1], 4), round(p[2], 4)]

    motions["ramp_inner"] = {"drive": "ramp", "window": [0.0, 0.55], "turns": [{"pivot": point(hinge), "axis": r_axis, "deg": round(ramp_closed_deg(), 3)}]}
    fold = hinge + down * RAMP_SPLIT + normal * RAMP_FOLD_LIFT
    motions["ramp_outer"] = {"drive": "ramp", "window": [0.55, 1.0], "parent": "ramp_inner", "turns": [{"pivot": point(fold), "axis": r_axis, "deg": 180.0}]}

    main_f, main_r, main_top = -2.1, 2.34, -0.49
    for side, sign in (("r", 1.0), ("l", -1.0)):
        motions[f"gear_main_{side}"] = {"drive": "gear", "window": [0.3, 1.0], "slide": [0.0, 0.0, GEAR_MAIN_RISE]}
        for which, out in (("in", -1.0), ("out", 1.0)):
            r = sign * (main_r + out * 0.375)
            leaning = sign * out
            motions[f"door_main_{which}_{side}"] = {"drive": "gear", "window": [0.0, 0.3], "turns": [{"pivot": point(V(main_f, r, main_top)), "axis": f_axis, "deg": 15.0 * -leaning}]}

    nose = V(6.05, 0.0, GEAR_NOSE_HINGE_U)
    motions["gear_nose"] = {"drive": "gear", "window": [0.3, 1.0], "turns": [{"pivot": point(nose), "axis": u_axis, "deg": 90.0}, {"pivot": point(nose), "axis": r_axis, "deg": 90.0}]}
    motions["gear_nose_foot"] = {"drive": "gear", "window": [0.3, 1.0], "parent": "gear_nose", "level": True, "pivot": point(V(6.05, 0.0, -GEAR + 0.27))}
    hull_end, strut_end = GEAR_POINTS["gear_nose_brace"]
    motions["gear_nose_brace"] = {"drive": "gear", "window": [0.3, 1.0], "parent": "gear_nose", "aim": {"from": point(hull_end), "to": point(strut_end)}}
    nose_top = -0.41
    for side, sign, deg in (("r", 1.0, -110.0), ("l", -1.0, 112.0)):
        motions[f"door_nose_{side}"] = {"drive": "gear", "window": [0.0, 0.3], "turns": [{"pivot": point(V(6.05, sign * 0.315, nose_top - 0.04)), "axis": f_axis, "deg": deg}]}
    return motions


def build_weapons_and_fittings(outer, wing, variant="gunship"):
    """Modular hardpoint suite (Gunship ordnance vs Medivac SAR pods), nose RCS & belly keel."""
    is_medivac = (variant == "medivac")
    # Chin hardpoint: Gunship dual-autocannon turret vs Medivac dual SAR searchlight & FLIR turret
    with placed((8.35, 0.0, -0.32)), mirrored(False):
        if is_medivac:
            exterior.rescue_searchlight_turret(scale=0.98)
        else:
            exterior.chin_autocannon_turret(scale=0.95)
    # Cheek hardpoints: Gunship blaster pods vs Medivac rescue flare/LIDAR dispenser pods
    with placed((5.95, 1.56, 0.24)):
        if is_medivac:
            exterior.rescue_flare_dispenser_pod()
        else:
            exterior.cheek_blaster_pod()
    # Under-wing hardpoints: Gunship twin missile pylons vs Medivac pressurized medical evac pods
    p = wing.point(4.45, 5.4)
    with placed((p[0], p[1], p[2])):
        if is_medivac:
            exterior.medivac_evac_pod(scale=1.05)
        else:
            exterior.wing_ordnance_pylon()

    # Nose flank & aft hull RCS vernier quad pockets
    with on_surface(outer, S_BASE + 0.65, 2.55, lift=0.004):
        exterior.rcs_vernier_pod(scale=0.82)
    with on_surface(outer, 0.45, 5.50, lift=0.004):
        exterior.rcs_vernier_pod(scale=0.85)
    with on_surface(outer, 0.45, 1.45, lift=0.004):
        exterior.rcs_vernier_pod(scale=0.85)

    # Ventral stealth belly keel fairing + heat louvers + anti-collision beacon
    with mirrored(False):
        prism(
            [
                V(3.2, -0.32, -0.48),
                V(2.5, -0.46, -0.48),
                V(-2.6, -0.46, -0.48),
                V(-3.1, -0.32, -0.48),
                V(-3.1, 0.32, -0.48),
                V(-2.6, 0.46, -0.48),
                V(2.5, 0.46, -0.48),
                V(3.2, 0.32, -0.48),
            ],
            (0.0, 0.0, -0.10),
            "armor_dark",
            kind="plate",
        )
        louver_vent((1.15, -0.30, -0.585), (2.25, 0.30, -0.595), axis=0, pitch=0.07)
        louver_vent((-2.35, -0.30, -0.585), (-1.25, 0.30, -0.595), axis=0, pitch=0.07)
        cyl((0.0, 0.0, -0.58), (0.0, 0.0, -0.635), 0.068, "metal_dark", n=14)
        ball((0.0, 0.0, -0.65), 0.052, "light_red", n=12, kind="raw")
        note_light("beacon", (0.0, 0.0, -0.65))

    # Exterior crew boarding handholds leading up to cockpit sill
    for b in (2.30, 2.70, 3.10, 3.45):
        p_h, n_h = outer.point(4.42, b), outer.normal(4.42, b).normalized()
        handhold(p_h + n_h * 0.008 + Vector((0.14, 0, 0)), p_h + n_h * 0.008 + Vector((-0.14, 0, 0)), n_h, stand=0.062, slot="metal_bare")


# ----------------------------------------------------------------------------------------------
# High-Detail Walkable Interior (Cabin + Pressure Bulkhead + Cockpit)
# ----------------------------------------------------------------------------------------------

def build_interior(inner):
    """Builds the walkable deck, pressure bulkhead, cargo/troop bay & cockpit using ship_kit.interior."""
    interior.deck_trench_floor(RAMP_HINGE_F, 6.90, BULKHEAD_F, 1.55, lambda f: cockpit_half_width(f, inner))
    interior.pressure_bulkhead(BULKHEAD_F, DOOR_HALF, DOOR_TOP, cabin_half_w=1.55, ceiling_u=2.36)

    # --- Main Cabin / Cargo & Troop Bay ---
    wall = 1.55
    interior.cabin_structural_ribs(CABIN_IN[2:], (-3.30, -2.20, -1.05, 0.0, 0.95, 1.80, 2.85), wall_r=wall)
    interior.ceiling_light_trough(f0=-3.35, f1=2.85, ceiling_u=2.36)

    # Fold-down armoured troop crash seats aft (both port & starboard walls)
    for f in (-2.94, -2.46, -1.87, -1.39):
        with placed((f, wall - 0.02, 0.0), forward=(0, -1, 0)):
            interior.troop_jump_seat()

    # Mid-cabin cargo rack + lashed cases under cabin windows + armored power/coolant manifold panels
    box((-0.95, 1.00, 0.0), (0.88, 1.52, 0.06), "metal_dark")
    interior.cargo_crate((-0.90, 1.04, 0.06), (-0.30, 1.50, 0.52))
    interior.cargo_crate((-0.24, 1.10, 0.06), (0.22, 1.50, 0.44), slot="interior_panel")
    interior.cargo_crate((0.28, 1.04, 0.06), (0.84, 1.50, 0.60))
    for f in (-0.60, 0.56):
        box((f - 0.022, 1.025, 0.05), (f + 0.022, 1.51, 0.64 if f > 0 else 0.56), "rubber", kind="raw")
    # Armored power/coolant engineering manifold bay flanking the forward cargo wall (above rack)
    interior.machinery_manifold_bay(-0.92, -0.25, wall_r=wall, u0=0.68, u1=1.42)
    interior.machinery_manifold_bay(0.28, 0.92, wall_r=wall, u0=0.68, u1=1.42)

    # Forward EVA / Med / Weapon Alcoves against bulkhead + overhead bundled conduit run
    interior.wall_locker_bank(((1.82, 2.36), (2.40, 2.94)), wall_r=wall)
    # Starboard side alcove: detailed EVA helmet & rifle clamp rack; Port side alcove: trauma medkit + O2 station!
    with mirrored(False):
        with placed((1.42, wall - 0.02, 0.0)):
            interior.eva_suit_helmet_rack()
        with placed((1.42, -wall + 0.02, 1.12), forward=(-1, 0, 0), up=(0, 0, 1)):
            interior.medkit_wall_station()
        # Lower med-case supply crates tucked beneath port medkit station
        interior.cargo_crate((1.12, -wall + 0.04, 0.0), (1.72, -wall + 0.44, 0.46), slot="interior_panel")
        interior.cargo_crate((1.16, -wall + 0.06, 0.46), (1.68, -wall + 0.42, 0.92), slot="hull_secondary")
    interior.conduit_bundle_run(V(-3.30, wall - 0.14, 1.72), V(0.95, wall - 0.14, 1.72), count=3, spacing=0.048, spread_dir=(0, 0, 1), clamp_count=5)

    # Overhead emergency grab straps hanging along both cabin ceiling grab rails (at r = +-0.42, clear of walk probes!)
    for f_strap in (-2.75, -1.95, -1.15, -0.35, 0.45, 1.25, 2.05):
        with placed((f_strap, 0.42, 2.20)):
            interior.overhead_grab_strap(drop=0.19)

    # Exposed heavy hydraulic boarding-ramp actuator cylinders flanking the rear cabin doorway!
    with placed((RAMP_HINGE_F + 0.14, wall - 0.12, 0.0)):
        interior.ramp_hydraulic_actuator()

    # Wall kick-plates + warm low deck guide lights
    box((RAMP_HINGE_F + 0.05, 1.47, 0.0), (BULKHEAD_F - 0.03, 1.56, 0.10), "metal_dark")
    for f0 in (-3.4, -1.2):
        box((f0, 1.464, 0.035), (f0 + 0.50, 1.47, 0.065), "light_white", kind="raw")

    # Hazard sill line at rear ramp hinge + detailed recessed deck tie-down D-rings + ramp control panel
    with mirrored(False):
        for i in range(13):
            r0 = -1.30 + i * 0.20
            box((RAMP_HINGE_F + 0.03, r0, -0.002), (RAMP_HINGE_F + 0.15, r0 + 0.20, 0.001), "hazard" if i % 2 == 0 else "decal_dark", kind="raw")
    for f in (-2.7, -1.5, -0.3, 0.9, 2.1):
        with placed((f, 0.78, 0.0)):
            interior.deck_tie_down_ring()
    box((-3.42, 1.50, 1.20), (-3.18, 1.56, 1.52), "metal_dark")
    box((-3.39, 1.492, 1.34), (-3.21, 1.50, 1.49), "screen", kind="raw")
    box((-3.36, 1.49, 1.23), (-3.30, 1.50, 1.29), "light_red", kind="raw")
    box((-3.27, 1.49, 1.23), (-3.21, 1.50, 1.29), "light_green", kind="raw")

    # --- Cockpit ---
    rng = random.Random(51)
    with mirrored(False):
        box((SEAT_F - 0.42, -0.30, 0.0), (SEAT_F + 0.36, 0.30, SEAT_RISE), "metal_dark")
        with placed((SEAT_F, 0.0, SEAT_RISE)):
            interior.pilot_command_seat(stick=True)
    # Port & Starboard crew/gunner command stations behind pilot
    with placed((3.95, 1.0, 0.0)):
        interior.pilot_command_seat(stick=False)
    w = cockpit_half_width(3.9, inner)
    hexa(
        [
            V(4.28, w + 0.03, 0.0),
            V(4.28, 0.72, 0.0),
            V(4.28, 0.72, 0.62),
            V(4.28, w + 0.03, 0.95),
            V(4.62, w, 0.0),
            V(4.62, 0.72, 0.0),
            V(4.62, 0.72, 0.55),
            V(4.62, w, 0.92),
        ],
        "interior_dark",
    )
    with placed((4.275, (w + 0.72) * 0.5, 0.77), forward=(-1, 0, 0), up=(0, (w - 0.72), 0.33)):
        interior.mfd_panel(0.30, 0.50)

    # Side consoles + 5-facet live 3-MFD instrument binnacle + overhead switch panel
    interior.cockpit_side_console([4.70, 5.25, 5.75, 6.14], lambda f: cockpit_half_width(f, inner), rng)
    interior.cockpit_binnacle_3mfd(EYE, rng=random.Random(52))
    interior.overhead_switch_panel(rng=rng)
    # Cockpit bulkhead & canopy bow-pillar inner grab-handles (tucked cleanly clear of glass & sightlines!)
    handhold((BULKHEAD_F + 0.17, 1.25, 1.45), (BULKHEAD_F + 0.17, 1.25, 1.75), (1.0, 0.0, 0.0), slot="hazard")
    handhold((4.54, 1.38, 1.18), (4.54, 1.24, 1.52), (-0.45, -0.82, -0.35), stand=0.052, radius=0.011, slot="metal_bare")


def build_ship(variant="gunship"):
    reset_state()
    outer, inner = build_shell()
    build_canopy(outer)
    build_aerospace_surface_details(outer, inner, variant=variant)
    build_dorsal_spine(variant=variant)
    wing = build_wings()
    build_nacelles()
    build_booms_and_tail()
    build_gear_pods()
    exterior.articulated_boarding_ramp(RAMP_HINGE_F, RAMP_RUN, GEAR, RAMP_HALF, RAMP_SPLIT, RAMP_FOLD_LIFT, REAR_RAKE)
    build_gear()
    build_weapons_and_fittings(outer, wing, variant=variant)
    build_interior(inner)
    return outer, inner


# ----------------------------------------------------------------------------------------------
# Automated Geometry Verification Probes (100% parity with wyvern.json checks!)
# ----------------------------------------------------------------------------------------------

class Probe:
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
        hit = self.tree.ray_cast(to_blender(origin), to_blender(direction).normalized(), reach)
        self.hit_dash = hit[0] is not None and self.dash[hit[2]]
        if hit[0] is None:
            return None, None
        return hit[3], self.slots[hit[2]]

    def see(self, origin, direction):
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
    span = int(round(0.5 / step))
    slope = max(math.degrees(math.atan2(abs(floors[i + span][1] - floors[i][1]), 0.5)) for i in range(len(floors) - span) if floors[i][0] >= foot_f)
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
        "ramp_design_slope_deg": round(math.degrees(angle), 2),
        "steepest_slope_deg": round(slope, 2),
        "largest_step_m": round(worst_step, 3),
        "ramp_deck_width_m": round(deck, 2),
        "headroom_m": {k: (round(v, 2) if v < 90 else "open sky") for k, v in headroom.items()},
        "clear_width_m": {k: round(v, 2) for k, v in width.items()},
    }


def check_binnacle(probe, bare):
    def outside(which, azimuth, down):
        end, through = which.see(EYE, interior.eye_ray(azimuth, down))
        return end == "sky" and through

    azimuths = list(range(-60, 61, 4))
    alone, with_binnacle, top = [], [], []
    for azimuth in azimuths:
        steps = [tenth / 10.0 for tenth in range(0, 450)]
        alone.append(max((down for down in steps if outside(bare, azimuth, down)), default=None))
        with_binnacle.append(max((down for down in steps if outside(probe, azimuth, down)), default=None))
        on_it = None
        for down in steps:
            probe.cast(EYE, interior.eye_ray(azimuth, down))
            if probe.hit_dash:
                on_it = down
                break
        top.append(on_it)
    clearance = min((t - a for t, a in zip(top, alone) if t is not None and a is not None), default=0.0)
    compared = hidden = 0
    for half in range(-140, 141):
        for quarter in range(0, 180):
            azimuth, down = half / 2.0, quarter / 4.0
            if outside(bare, azimuth, down):
                compared += 1
                hidden += not outside(probe, azimuth, down)
    showing = 0
    targets = [V(f, r, u) for f in spread(6.1, 7.3, 9) for r in spread(-1.35, 1.35, 19) for u in spread(0.15, 0.9, 6)]
    for azimuth in range(-90, 91, 10):
        for down in range(-80, 81, 20):
            origin = V(6.6, 0.0, 0.6) + interior.eye_ray(azimuth, down) * 12.0
            for target in targets:
                probe.cast(origin, target - origin)
                showing += probe.hit_dash
    plain = {}
    for display in DISPLAYS:
        seen = total = 0
        for i in range(9):
            for j in range(9):
                point = display["centre"] + display["right"] * display["width"] * (i - 4) / 8.2 + display["up"] * display["height"] * (j - 4) / 8.2
                _, slot = probe.cast(EYE, point - Vector(EYE))
                seen += slot == display["slot"]
                total += 1
        plain[display["slot"]] = round(seen / total, 2)
    return {
        "note": "degrees below the horizon, from the pilot's eye, along each azimuth (degrees right of straight ahead)",
        "azimuth_deg": azimuths,
        "lowest_sky_over_hull_alone_deg": alone,
        "lowest_sky_with_binnacle_deg": with_binnacle,
        "top_of_binnacle_deg": top,
        "least_clearance_under_hull_line_deg": round(clearance, 1),
        "sight_lines_to_the_outside_compared": compared,
        "of_those_hidden_by_binnacle": hidden,
        "sight_lines_from_outside_that_find_it_poking_through_the_hull": showing,
        "share_of_each_display_in_plain_sight": plain,
    }


def check_view(probe, bare):
    sectors = {
        "forward": (-30, 30, -8, 25),
        "left": (-100, -35, -5, 30),
        "right": (35, 100, -5, 30),
        "up": (-60, 60, 30, 75),
        "down_forward": (-25, 25, -25, -10),
    }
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
    result["down_forward_note"] = "down_forward counts lines of sight that leave through the glass whether they end on the sky or on the ship's own nose."
    result["binnacle"] = check_binnacle(probe, bare)
    return result


def check_headroom(probe):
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
            ceiling, _ = probe.cast((stand[0] + df, stand[1] + dr, 1.60), (0, 0, 1), 5.0)
            if ceiling is not None:
                margin = min(margin, 1.60 + ceiling - top)
    return {"above_pilot_eye_m": round(above_eye, 2) if above_eye is not None else "open sky", "standing_capsule_margin_m": round(margin, 2)}


def check_glass(ship):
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
    vantages = [
        to_blender(p)
        for p in (EYE, (3.85, 1.0, 1.28), (3.85, -1.0, 1.28), (SEAT_F - 0.8, 0.0, 1.7), (5.6, 0.0, 0.5), (0.0, 0.0, 1.5))
    ]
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
                continue
            if distance >= 0.003:
                nearest = min(nearest, distance)
                continue
            seen_flag = False
            for eye in vantages:
                toward = eye - sample
                if toward.dot(normal) <= 0.0:
                    continue
                reach = toward.length
                toward = toward / reach
                if solid_tree.ray_cast(sample + toward * 0.006, toward, reach - 0.006)[0] is None:
                    seen_flag = True
                    break
            if not seen_flag:
                buried += 1
                continue
            touching += 1
            if len(examples) < 8:
                examples.append([names[solid.faces[index].material_index]] + ship_space(sample) + [round(distance, 4)])
    for mesh in (bm, glass, solid):
        mesh.free()
    return {
        "glass_triangles": faces,
        "panes": panes,
        "panes_inside_out": int(inside_out),
        "panes_not_closed": int(not_closed),
        "flicker_risk_samples": touching,
        "flicker_risk_note": "glass within 3 mm of another surface facing the same way, where it can be seen",
        "such_samples_hidden_inside_frames": int(buried),
        "next_nearest_parallel_surface_m": round(nearest, 4),
        "examples": examples,
    }


def check_enclosed(ship, inner):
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
    centre, right, up = display["centre"], display["right"], display["up"]
    w, h = display["width"], display["height"]
    half_width = math.tan(math.radians(GAME_FOV / 2.0))
    picture = {}
    for name, x, y in (("top_left", -1, 1), ("top_right", 1, 1), ("bottom_right", 1, -1), ("bottom_left", -1, -1)):
        d = centre + right * x * w / 2 + up * y * h / 2 - Vector(EYE)
        picture[name] = [round(0.5 + d[1] / d[0] / half_width / 2, 4), round(0.5 - d[2] / d[0] / (half_width * 9 / 16) / 2, 4)]
    return {
        "slot": display["slot"],
        "centre": [round(v, 5) + 0.0 for v in centre],
        "normal": [round(v, 5) + 0.0 for v in display["normal"]],
        "up": [round(v, 5) + 0.0 for v in up],
        "width_m": round(w, 4),
        "height_m": round(h, 4),
        "seen_from_eye": {
            "top_deg_below_horizon": round(interior.eye_angles(centre + up * h / 2, EYE)[1], 2),
            "bottom_deg_below_horizon": round(interior.eye_angles(centre - up * h / 2, EYE)[1], 2),
            "left_deg": round(interior.eye_angles(centre - right * w / 2, EYE)[0], 2),
            "right_deg": round(interior.eye_angles(centre + right * w / 2, EYE)[0], 2),
        },
        "in_game_picture": picture,
    }


# ----------------------------------------------------------------------------------------------
# Main Export Pipeline
# ----------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    variant = "gunship"
    pos_args = []
    i = 0
    while i < len(args):
        if args[i] == "--variant" and i + 1 < len(args):
            variant = args[i + 1].strip().lower()
            i += 2
        elif args[i].startswith("--"):
            i += 1
        else:
            pos_args.append(args[i])
            i += 1
    out_dir = os.path.abspath(pos_args[0]) if pos_args else os.path.abspath("SourceAssets/generated/ship_v4")
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    outer, inner = build_ship(variant=variant)
    ship = finish_buckets(NAME)
    box_project_uvs(ship.data)
    display_uvs(ship)
    trim_uvs(ship)
    wear = bake_wear(ship, rays="--no-wear" not in args)
    ship.data.calc_loop_triangles()
    triangles = len(ship.data.loop_triangles)
    print(f"BUILT {NAME} v4.5 ({variant}): {triangles} triangles, {len(ship.data.vertices)} verts in {time.time() - started:.1f}s; wear={wear}")

    walk = check_walk(Probe(ship))
    view = check_view(Probe(ship), Probe(ship, without_dash=True))
    headroom = check_headroom(Probe(ship))
    glass = check_glass(ship)
    enclosed = check_enclosed(ship, inner)
    ship.data.attributes.remove(ship.data.attributes["dash"])
    displays = [describe_display(d) for d in DISPLAYS]
    print("WALK", json.dumps(walk))
    print("VIEW", json.dumps({k: v for k, v in view.items() if k != "binnacle"}))
    print("BINNACLE_CLEARANCE", view["binnacle"]["least_clearance_under_hull_line_deg"], "hidden=", view["binnacle"]["of_those_hidden_by_binnacle"], "plain=", view["binnacle"]["share_of_each_display_in_plain_sight"])
    print("HEADROOM", json.dumps(headroom))
    print("GLASS", json.dumps(glass))
    print("ENCLOSED", json.dumps(enclosed))

    corners = [Vector(c) for c in ship.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    motions = part_motions()
    parts = split_parts(ship)

    stowed = part_matrices(motions, {"ramp": 0.0, "gear": 0.0})
    lowest = min(v.co.z for v in ship.data.vertices)
    for name, obj in parts.items():
        lowest = min([lowest] + [(stowed[name] @ (SHIP_TO_BLENDER @ v.co)).z for v in obj.data.vertices])

    for name, motion in motions.items():
        if "aim" in motion:
            start, end = Vector(motion["aim"]["from"]), Vector(motion["aim"]["to"])
            x = (end - start).normalized()
            y = Vector((0.0, 0.0, 1.0)).cross(x)
            y = y.normalized() if y.length > 1e-6 else Vector((0.0, 1.0, 0.0))
            z = x.cross(y)
            frame = Matrix(((x[0], y[0], z[0], start[0]), (x[1], y[1], z[1], start[1]), (x[2], y[2], z[2], start[2]), (0.0, 0.0, 0.0, 1.0)))
            parts[name].data.transform(SHIP_TO_BLENDER @ frame.inverted() @ SHIP_TO_BLENDER)
            motion["frame"] = {
                "origin": [round(v, 5) for v in start],
                "x": [round(v, 6) for v in x],
                "y": [round(v, 6) for v in y],
                "z": [round(v, 6) for v in z],
                "note": "this part's mesh is in this frame (x along it), not in ship space",
            }

    if "--no-export" not in args:
        export_glb(ship, os.path.join(out_dir, "ship.glb"))
        for name, obj in parts.items():
            export_glb(obj, os.path.join(out_dir, f"part_{name}.glb"))
        report = {
            "name": NAME,
            "triangles": triangles,
            "materials": [slot.name for slot in ship.material_slots],
            "comment": "Ship space, metres: f forward, r right, u up; the cabin floor is u = 0. Landed, the feet stand on u = -gear_m.",
            "gear_m": GEAR,
            "length": round(hi[1] - lo[1], 2),
            "width": round(hi[0] - lo[0], 2),
            "height": round(hi[2] - lo[2], 2),
            "bounds": {
                "f": [round(-hi[1], 2), round(-lo[1], 2)],
                "r": [round(-hi[0], 2), round(-lo[0], 2)],
                "u": [round(lo[2], 2), round(hi[2], 2)],
            },
            "seat": {"f": SEAT_F, "r": 0.0, "u": 0.0},
            "seat_note": "seat is the floor point under the pilot's seat (centreline); the seat stands on a %.2f m plinth and its cushion top is at u = %.2f" % (SEAT_RISE, SEAT_RISE + 0.49),
            "pilot_eye": {"f": EYE[0], "r": EYE[1], "u": EYE[2]},
            "stand_by_seat": {"f": SEAT_F - 0.80, "r": 0.0, "u": 0.0},
            "second_seats": [{"f": 3.95, "r": -1.0, "u": 0.0, "faces": "forward"}, {"f": 3.95, "r": 1.0, "u": 0.0, "faces": "forward"}],
            "cabin": {"f": [RAMP_HINGE_F, BULKHEAD_F - 0.03], "r": [-1.55, 1.55], "u": [0.0, 2.36]},
            "cockpit": {
                "f": [BULKHEAD_F + 0.17, 6.05],
                "r": [-1.5, 1.5],
                "u": [0.0, 2.15],
                "note": "floor narrows forward: half-width 1.5 at f = 3.2, 1.4 at f = 5.3, 1.15 at f = 6.05 (the dash)",
                "ceiling_note": "2.15 under the overhead panel back to f = 4.0; forward of the bow frame at f = 4.6 the canopy glass falls smoothly over the pilot's head",
            },
            "canopy": {
                "panes": 3,
                "frame_members_across_the_glass": 1,
                "bow_frame_f": OUTER[S_BOW][0],
                "windscreen_f": [OUTER[S_BOW][0], OUTER[S_BASE][0]],
                "quarter_window_f": [round(OUTER[S_BULK][0] + QUARTER_REAR[0], 2), OUTER[S_BOW][0]],
                "sill_u": {str(OUTER[i][0]): OUTER[i][1][4][1] for i in range(S_REAR, S_BASE + 1)},
                "roof_u": {str(OUTER[i][0]): OUTER[i][1][7][1] for i in range(S_REAR, S_BASE + 1)},
            },
            "interior": {
                "f": [RAMP_HINGE_F, 7.23],
                "r": [-1.55, 1.55],
                "u": [0.0, 2.36],
                "note": "one box round everything you can stand in: cabin, doorway and cockpit",
            },
            "door": {"f": BULKHEAD_F + 0.07, "half_width": DOOR_HALF, "top": DOOR_TOP, "note": "open doorway; the door leaf is modelled slid into the wall"},
            "ramp_foot": {"f": RAMP_HINGE_F - RAMP_RUN, "r": 0.0, "u": -GEAR},
            "ramp": {
                "hinge_f": RAMP_HINGE_F,
                "hinge_u": 0.0,
                "half_width": RAMP_HALF,
                "split_m": RAMP_SPLIT,
                "note": "modelled lowered, in two leaves (parts ramp_inner and ramp_outer); shut, the inner leaf stands in the raked door frame",
            },
            "parts": [{"name": name, "file": f"part_{name}.glb", **motions[name]} for name in parts],
            "belly_m": round(-lowest, 3),
            "belly_note": "how far the origin stands above flat ground on her belly with the gear up (her lowest point then)",
            "parts_note": "The ship's moving parts, cut out of the one mesh into meshes of their own in ship space (as built: landed, ramp down).",
            "engine_nozzles": NOZZLES,
            "lights": LIGHTS,
            "wear_layer": {"name": "Wear", "exported_as": "COLOR_0", "red": "exposed edges", "green": "crevices and underside grime", **wear},
            "uv": "box projection, 1 UV unit = 1 metre",
            "displays": displays,
            "displays_note": "The three flight displays on the instrument binnacle, each one flat rectangle with its own material slot.",
            "walk_check": walk,
            "view_check": view,
            "headroom_check": headroom,
            "glass_check": glass,
            "enclosure_check": enclosed,
        }
        with open(os.path.join(out_dir, "report.json"), "w") as handle:
            json.dump(report, handle, indent=2)
        print(f"EXPORTED ship.glb + {len(parts)} parts + report.json -> {out_dir} in {time.time() - started:.1f}s")


if __name__ == "__main__":
    main()
