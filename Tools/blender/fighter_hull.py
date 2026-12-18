"""The Shrike's fuselage: the shell (outer skin, cockpit tub, the canopy opening that joins them),
the canopy glass and its frames, and the armour plating laid on the skin."""

import math
import random

from mathutils import Vector

from fighter_kit import (V, Loft, PanelledAs, armor, bucket, fastener, grid_solid, hexa, lerp, mirrored, mix, plate,
                         polygon_area, slab_on, step_a, step_b, to_blender, SLOTS)
from fighter_plan import (COCKPIT_WALL, DECK_U, FRAME_DEPTH, GLASS_LIFT, GLASS_THICK, OUTER, OUTER_WAS, ROUND, S_AFT, S_BASE, S_CONE,
                          S_HOOP, S_TIP, axis_height, in_nacelle)


def outer_ring(index):
    f, profile = OUTER[index]
    return [V(f, r, u) for r, u in profile]


def cockpit_inner_ring(ring, wall, depth, deck=None):
    """The inside of the cockpit at one station: floor and side wall below the sill, and above it
    the outer skin moved straight in by `depth` (so the canopy frames have real thickness). With
    `deck` the floor is the shelf behind the seat instead, at that height."""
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
    for k in (4, 5, 6, 7):
        n = inward[4] if k == 4 else inward[k - 1] + inward[k]
        n = n / n.dot(inward[k if k < 7 else 6])
        p = flat[k] + n * depth
        result[k] = V(f, max(p.x, 0.0) if k < 7 else 0.0, p.y)
    if deck is None:
        width = flat[3].x - wall
        result[0], result[1], result[2], result[3] = V(f, 0.0, -0.02), V(f, width * 0.5, -0.02), V(f, width, -0.02), V(f, width, 0.5)
    else:
        width = result[4][1]
        result[0], result[1], result[2], result[3] = V(f, 0.0, deck), V(f, width * 0.5, deck), V(f, width, deck), V(f, width, deck + 0.04)
    return result


def inner_rings():
    """Inner skin stations: the shelf behind the seat (at the aft arch and at the hoop), then the
    tub itself from the hoop to the foot of the windscreen. The second and third share a station:
    the wall between them is the bulkhead behind the seat."""
    rings = [cockpit_inner_ring(outer_ring(index), 0.0, FRAME_DEPTH, deck=DECK_U) for index in (S_AFT, S_HOOP)]
    for index in range(S_HOOP, S_BASE + 1):
        rings.append(cockpit_inner_ring(outer_ring(index), COCKPIT_WALL[index], FRAME_DEPTH))
    return rings


def inner_index(outer_index):
    """Which inner ring lines up with an outer station of the canopy opening."""
    return 0 if outer_index == S_AFT else outer_index - S_HOOP + 2


def build_shell():
    """The fuselage shell for the right-hand side (it is mirrored and welded along the centreline
    afterwards). Returns the lofts that plates and fittings are laid on: the outer skin and the
    cockpit tub."""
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

    def middle_of(points):
        return sum(points, Vector()) / len(points)

    def away_from_axis(points):
        middle = middle_of(points)
        return middle - Vector((middle[0], 0.0, axis_height(middle[0])))

    outer = [outer_ring(i) for i in range(len(OUTER))]
    inner = inner_rings()

    # Outer skin: everything but the canopy opening, closed at the tail and at the tip of the nose.
    for s in range(len(outer) - 1):
        for k in range(7):
            if S_AFT <= s < S_BASE and k >= 4:
                continue
            corners = [outer[s][k], outer[s + 1][k], outer[s + 1][k + 1], outer[s][k + 1]]
            face(corners, away_from_axis(corners), "armor_dark")
    face(outer[-1], V(1, 0, 0), "armor_dark")
    face(outer[0], V(-1, 0, 0), "armor_dark")

    # Inner skin below the sill: the shelf, the bulkhead behind the seat, the tub's floor and walls.
    for si in range(len(inner) - 1):
        for k in range(4):
            corners = [inner[si][k], inner[si + 1][k], inner[si + 1][k + 1], inner[si][k + 1]]
            if si == 1:
                towards = V(1, 0, 0)                                    # the bulkhead looks forward
            else:
                towards = V(middle_of(corners)[0], 0.0, 1.25 if si == 0 else 0.9) - middle_of(corners)
            face(corners, towards, "interior_dark")
    face(inner[0], V(1, 0, 0), "interior_dark")           # the wall under the aft arch
    face(inner[-1], V(-1, 0, 0), "interior_dark")         # the wall under the windscreen, behind the dash

    # The wall's edge round the canopy opening: along the sill, across the foot of the windscreen
    # and across the aft arch.
    for s in range(S_AFT, S_BASE):
        a, b = inner[inner_index(s) if s != S_HOOP else 2], inner[inner_index(s + 1) if s + 1 != S_HOOP else 1]
        face([outer[s][4], outer[s + 1][4], b[4], a[4]], V(0, -1, 1), "metal_dark")
    for k in (4, 5, 6):
        face([outer[S_BASE][k], outer[S_BASE][k + 1], inner[-1][k + 1], inner[-1][k]], V(-1, 0, 0.3), "metal_dark")
        face([outer[S_AFT][k], outer[S_AFT][k + 1], inner[0][k + 1], inner[0][k]], V(1, 0, 0.3), "metal_dark")

    centres_out = [V(ring[0][0], 0.0, axis_height(ring[0][0])) for ring in outer]
    tub = inner[2:]
    centres_in = [V(ring[0][0], 0.0, 0.6) for ring in tub]
    return Loft(outer, closed=False, centres=centres_out), Loft(tub, closed=False, centres=centres_in, flip=True)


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

    def section(self, a):
        """The four corners of the right-hand half of the section at station a. Between the aft
        arch and the foot of the windscreen they follow a smooth curve through the stations (a
        Catmull-Rom spline), so the glass is a teardrop and not a string of flat panels."""
        if not S_AFT < a < S_BASE:
            return [self.loft.point(a, k) for k in (4, 5, 6, 7)]
        i = min(int(math.floor(a)), S_BASE - 1)
        t = a - i
        rings = [self.loft.rings[min(max(j, S_AFT), S_BASE)] for j in (i - 1, i, i + 1, i + 2)]
        # The stations are not evenly spaced: slopes at each are taken over the real distances.
        f = [OUTER[min(max(j, S_AFT), S_BASE)][0] for j in (i - 1, i, i + 1, i + 2)]
        span = f[2] - f[1]
        result = []
        for k in (4, 5, 6, 7):
            p0, p1, p2, p3 = (ring[k] for ring in rings)
            m1 = (p2 - p0) * (span / (f[2] - f[0])) if f[2] > f[0] else p2 - p1
            m2 = (p3 - p1) * (span / (f[3] - f[1])) if f[3] > f[1] else p2 - p1
            if i == S_AFT:
                m1 = p2 - p1
            if i == S_BASE - 1:
                m2 = p2 - p1
            h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
            smooth = p1 * h00 + m1 * h10 + p2 * h01 + m2 * h11
            # The sill itself stays on the straight run between stations, where its rail is.
            result.append(mix(p1, p2, t) if k == 4 else smooth)
        return result

    def point(self, a, b):
        right = self.section(a)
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
    """The canopy glass and its frames. Two panes: the main one from the hoop behind the pilot's
    head forward to the cowl, with nothing across it, and a rear pane from the hoop back to the aft
    arch. The frames are hull plating: sill rails, the cowl across the foot of the windscreen, the
    hoop and the aft arch. Under each is a dark seal strip that reaches a little further over the
    glass and through the wall, where it is the trim round the opening inside."""
    canopy = Canopy(outer)
    sa = lambda a, b, metres: step_a(outer, a, b, metres)
    sb = lambda a, b, metres: step_b(outer, a, b, metres)
    hull, seal = "hull_primary", "metal_dark"

    def pane(rows):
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
    under = lambda a: 4.0 - tuck / (outer.point(a, 5) - outer.point(a, 4)).length
    split = sa(S_HOOP, 5, -0.010)          # the two panes meet under the hoop
    with mirrored(False):
        stations = [split]
        for s in range(S_HOOP, S_BASE):
            stations += [s, s + 0.25, s + 0.5, s + 0.75]
        stations += [S_BASE, sa(S_BASE, 5, tuck)]
        pane([[(a, b) for b in columns(under(a), 14.0 - under(a))] for a in stations])
        stations = [sa(S_AFT, 5, -tuck), S_AFT, S_AFT + 0.25, S_AFT + 0.5, S_AFT + 0.75, split - 0.008]
        pane([[(a, b) for b in columns(under(a), 14.0 - under(a))] for a in stations])

    # Sill rail, from behind the aft arch to just past the foot of the windscreen.
    # (Rows at the half stations too: the skin twists between stations, and shorter faces twist less.
    # The rail's face runs straight from its lower edge to its upper edge, with no row along the
    # sill's own crease: that crease sharpens toward both ends of the canopy, and an edge that is
    # bevelled along only part of its length tears the face beside it.)
    halves = [S_AFT + i / 2 for i in range(2 * (S_BASE - S_AFT) + 1)]
    stations = [sa(S_AFT, 4, -0.16)] + halves + [sa(S_BASE, 4, 0.10)]
    slab_on(outer, [[(a, 3.80), (a, sb(a, 4, 0.035))] for a in stations], hull, 0.045, -0.05)
    slab_on(outer, [[(a, 3.93), (a, 4.0), (a, sb(a, 4, 0.055))] for a in halves], seal, 0.021, -0.10, kind="hard")
    with mirrored(False):
        # Cowl across the foot of the windscreen.
        rings = (3.78, 4.0, 5.0, 6.0, 7.0)             # (it wraps down over the ends of the sill rails)
        slab_on(outer, [[(sa(S_BASE, b, m) if m else S_BASE, b) for b in rings] for m in (-0.04, 0.0, 0.125)], "hull_secondary", 0.054, -0.05, seam=True)
        rings = (3.97, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_BASE, b, m) if m else S_BASE, b) for b in rings] for m in (-0.062, 0.0, 0.02)], seal, 0.028, -0.106, kind="hard", seam=True)
        # The hoop behind the pilot's head: the one frame across the glass.
        rings = (3.92, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_HOOP, b, m) if m else S_HOOP, b) for b in rings] for m in (-0.05, 0.0, 0.05)], hull, 0.056, -0.05, seam=True)
        rings = (3.97, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_HOOP, b, m) if m else S_HOOP, b) for b in rings] for m in (-0.07, 0.0, 0.07)], seal, 0.028, -0.106, kind="hard", seam=True)
        # The aft arch, where the glass ends and the spine begins.
        rings = (3.92, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_AFT, b, m) if m else S_AFT, b) for b in rings] for m in (-0.13, 0.0, 0.045)], hull, 0.056, -0.05, seam=True)
        rings = (3.97, 4.0, 5.0, 6.0, 7.0)
        slab_on(outer, [[(sa(S_AFT, b, m) if m else S_AFT, b) for b in rings] for m in (-0.02, 0.0, 0.065)], seal, 0.028, -0.106, kind="hard", seam=True)
    return canopy


# ----------------------------------------------------------------------------------------------
# Plating.
# ----------------------------------------------------------------------------------------------

def hull_paint(point, normal, rng):
    """Colour blocking for upper surfaces: the main colour, with the odd panel in the second."""
    return "hull_secondary" if rng.random() < 0.06 else "hull_primary"


def build_plating(outer, tub):
    sa = lambda a, b, metres: step_a(outer, a, b, metres)
    hidden = lambda p: in_nacelle(p, grow=-0.03)
    rng = random.Random(11)
    # The strakes are cut into panels as they were on the hull with the needle nose (station for
    # station), so nothing aft of the windscreen has moved; on the nose the same panels lie on the
    # new, shorter form.
    was = Loft([[V(f, r, u) for r, u in profile] for f, profile in OUTER_WAS], closed=False)
    assert S_CONE == len(OUTER_WAS) - 2
    skin = PanelledAs(outer, was)
    # Belly: dark armour in slabs. Lower sides: the second colour.
    armor(skin, (0.06, S_CONE, 0, 2), rng, "armor_dark", max_size=1.5, min_size=0.45, heights=(0.025, 0.035, 0.045), vents=0.05, bolts=0.2, skip=hidden)
    armor(skin, (0.06, S_CONE, 2, 3), rng, "hull_secondary", max_size=1.4, min_size=0.4, bolts=0.3, skip=hidden)
    # Along the cockpit and the nose, below the sill rail: main colour, then an accent pinstripe.
    armor(skin, (S_HOOP, S_CONE, 3, 3.60), rng, "hull_primary", max_size=1.1, min_size=0.35, skip=hidden)
    for a in range(S_HOOP, S_CONE):
        plate(outer, (a, a + 1, 3.62, 3.78), "hull_accent" if a < S_CONE - 2 else "hull_primary", height=0.034, gap=0.006)
    plate(outer, (sa(S_BASE, 4, 0.10), S_BASE + 1, 3.80, 4.0), "hull_primary", height=0.03, gap=0.006)
    for a in range(S_BASE + 1, S_CONE):
        plate(outer, (a, a + 1, 3.80, 4.0), "hull_primary", height=0.03, gap=0.006)
    # Behind the canopy: the sides that show above the nacelles, and the spine.
    for a in range(0, S_AFT):
        plate(outer, (max(a, 0.06), a + 1, 3.80, 4.0), "hull_secondary", height=0.03, gap=0.008)
    armor(skin, (0.06, sa(S_AFT, 5, -0.13), 4, 5), rng, hull_paint, max_size=1.3, min_size=0.4, vents=0.10)
    armor(skin, (0.06, sa(S_AFT, 6, -0.13), 5, 7), rng, hull_paint, max_size=1.3, min_size=0.4)
    # The nose ahead of the windscreen, and the dark sensor fairing that caps it (its flat front face
    # is dressed in fighter_parts.build_fittings).
    ahead = step_a(was, S_BASE, 5, 0.12)
    armor(skin, (ahead, S_CONE, 4, 7), rng, "hull_primary", max_size=1.0, min_size=0.3, heights=(0.022, 0.03, 0.03))
    plate(outer, (S_CONE, S_TIP, 0, 7), "metal_dark", height=0.02, gap=0.008)
    # Inside the tub: wall panels.
    rng = random.Random(12)
    inside = dict(max_size=0.9, min_size=0.3, heights=(0.012, 0.016, 0.02), gap=0.007, bolts=0.5, chamfers=0.12, details=0.0)
    armor(tub, (0, 3, 2, 3.9), rng, "interior_panel", **inside)
    armor(tub, (3, 5, 2, 3.9), rng, "interior_dark", **inside)


def build_floor(tub):
    """Floor plates from the bulkhead to the foot of the windscreen. Their tops are U = 0."""
    for index in range(tub.stations - 1):
        a, b = tub.rings[index], tub.rings[index + 1]
        f0, f1 = a[2][0] + 0.012, b[2][0] - 0.012
        w0, w1 = a[2][1] - 0.012, b[2][1] - 0.012
        hexa([V(f0, 0.008, -0.03), V(f0, w0, -0.03), V(f0, w0, 0.0), V(f0, 0.008, 0.0),
              V(f1, 0.008, -0.03), V(f1, w1, -0.03), V(f1, w1, 0.0), V(f1, 0.008, 0.0)], "floor_grate", kind="plate")
        for f in (lerp(f0, f1, 0.25), lerp(f0, f1, 0.75)):
            fastener((f, min(w0, w1) - 0.05, 0.0), (0, 0, 1), radius=0.009, slot="metal_bare")
