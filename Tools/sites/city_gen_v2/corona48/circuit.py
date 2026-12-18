"""Cantilevered inspection ring with tangent guard returns at the four bridges."""

from __future__ import annotations

from math import atan2, cos, degrees, radians

from ..harbour.metal import bend
from .catalogue import CHORD, DECK, GUARD, HALF, INNER, OUTER, RAIL
from .forming import FROST, arc, bolt, haunch, point, revolve, stations

GAP = degrees(atan2(HALF, CHORD))
CURVE = (90 - GAP * 2) / 8
LIP = 5.417
CORNICE = OUTER - 0.115


def radius(angle):
    local = (angle + 45) % 90 - 45
    return CHORD / cos(radians(local)) if abs(local) < GAP else OUTER


def angles(a, b, count):
    return [a + (b - a) * i / count for i in range(count + 1)]


def deck(q):
    """Continuous welded floor and matching flat, seam-free collision.

    Individual nonslip plates end at walking height. Joints and coloured
    lane borders are recessed into the visual surface, never raised kerbs.
    """
    bearings = []
    for turn in range(4):
        start = turn * 90 - GAP
        for width, count in ((GAP / 2, 4), (CURVE, 8)):
            for _ in range(count):
                end = start + width
                bearings.extend(angles(start, end, 3)[:-1])
                panel(q, start, end, len(bearings) // 3)
                start = end

    def section(a, visual):
        low = 4.798
        outer = radius(a)
        if visual:
            # Keep full-depth ends on the mating plane, recess the fascia
            # between them so its rolled outer moulding stays in the envelope.
            moulding = max(0.0, min(1.0, (abs((a + 45) % 90 - 45) - GAP) * 0.947))
            edge = outer - 0.041 * moulding
            return [
                (low, outer - 0.094),
                (low, INNER + 0.097),
                (4.923, INNER + 0.018),
                (5.187, INNER + 0.018),
                (5.187, edge),
                (4.955, edge),
            ]
        return [
            (low, outer - 0.094),
            (low, INNER + 0.097),
            (4.923, INNER),
            (DECK, INNER),
            (DECK, outer),
            (4.955, outer),
        ]

    for visual in (True, False):
        loops = [[point(r, a, z) for z, r in section(a, visual)] for a in bearings]
        q.loft([*loops, loops[0]], q.graphite if visual else -1, not visual, False)
    q.ring(0, 0, 5.075, 5.352, 5.352, 0.047, 0.085, q.bronze, 144)
    q.ring(0, 0, 4.821, 5.715, 5.715, 0.239, 0.136, q.slate, 112)
    q.ring(0, 0, 4.793, 8.011, 8.011, 0.311, 0.174, q.tire, 144)
    q.ring(0, 0, 4.711, 7.979, 7.979, 0.032, 0.046, q.brass, 144)


def panel(q, a, b, k):
    t = 0.5 * (a + b)
    wide = (b - a) > 7.0
    for inside, outside, slot in (
        (INNER + 0.006, 5.785, q.slate),
        (5.94, 7.761, q.deck if k % 7 not in (2, 3) else q.slate),
        (7.916, None, q.slate if wide else q.trim),
    ):
        sections = []
        for u in angles(a + 0.051, b - 0.051, 3):
            r = radius(u) - 0.009 if outside is None else outside
            profile = [
                (5.177, r),
                (5.177, inside),
                (5.226, inside),
                (DECK, inside + 0.012),
                (DECK, r - 0.012),
                (5.226, r),
            ]
            sections.append((u, 0.0, profile))
        revolve(q, sections, slot)
    # Drainage strips and fine copper route markings pressed into the rebates.
    for r in (5.797, 7.902):
        arc(q, a + 0.124, b - 0.124, r - 0.013, r + 0.013, 5.181, 5.235, q.brass, n=4)
    s = q.moved(yaw=t)
    # Replaceable anti-slip slats sit in two recessed drains. At the four
    # approach thresholds the polished diagonal strips turn toward the pot.
    for radius_m in (5.876, 7.825):
        arc(q, a + 0.063, b - 0.063, radius_m - 0.069, radius_m + 0.069, 5.178, 5.203, q.tire, n=4)
        slots = 8 if radius_m < 6.0 else 10
        for j in range(slots):
            part = q.moved(yaw=a + (b - a) * (j + 0.5) / slots)
            turn = 0.0 if wide else 17.0 if k % 12 in (1, 2) else -17.0
            rib = part.moved(x=radius_m, yaw=turn)
            rib.box(
                0,
                0,
                5.216,
                0.119,
                0.036 if wide else 0.053,
                0.044,
                q.trim if wide else q.brass,
                cut=0.007,
            )
    # Place the service fixings just below the surface in the edge joints.
    joint = q.moved(yaw=b)
    for r in (5.62, 6.14, 7.63, 8.066):
        joint.box(r, 0, 5.206, 0.086, 0.016, 0.048, q.black)
    # Bolted replaceable panels on the heel of the rail are legible from
    # the other bridges and also from the apron underneath the cantilever.
    if wide:
        arc(
            q,
            a + 0.124,
            b - 0.124,
            OUTER - 0.056,
            OUTER - 0.024,
            4.991,
            5.112,
            q.brass if (k - 1) % 12 in (5, 6) else q.slate,
            n=4,
        )
        for u in (a + 1.062, b - 1.062):
            joint = q.moved(yaw=u).section(OUTER - 0.025, 0.0, 5.049)
            bolt(joint, r=0.034, slot=q.graphite)
        arc(q, a + 0.414, b - 0.414, OUTER - 0.108, OUTER - 0.017, 4.931, 4.971, q.trim, n=5)
    if not wide:
        # Raised ribs on the underside of the bridge expansion bearings.
        s.box(6.717, 0.0, 4.786, 2.47, 0.066, 0.093, q.slate, cut=0.012)


def saddle(q):
    """Heavy triangular seat at the four diagonal pylons.

    Two rolled rails share a cap plate. The transverse hold-down pins
    support the circular stringers. Nothing touches the apron below them.
    """
    haunch(
        q,
        [
            (4.03, 0, 4.657, 1.22, 0.614, 0.061),
            (5.09, 0, 4.657, 1.31, 0.614, 0.079),
            (5.41, 0, 4.654, 1.218, 0.597, 0.065),
            (7.87, 0, 4.749, 0.856, 0.219, 0.053),
        ],
        q.slate,
    )
    haunch(
        q,
        [
            (4.03, 0, 4.657, 1.24, 0.614, 0.061),
            (5.37, 0, 4.657, 1.318, 0.614, 0.069),
            (7.87, 0, 4.731, 0.928, 0.32, 0.053),
        ],
        -1,
        True,
    )
    q.box(4.899, 0, 4.672, 0.242, 1.494, 0.62, q.graphite, cut=0.055)
    for s in (-1, 1):
        haunch(
            q,
            [
                (4.21, 0.546 * s, 4.463, 0.212, 0.221, 0.041),
                (5.322, 0.546 * s, 4.463, 0.212, 0.221, 0.041),
                (7.944, 0.376 * s, 4.697, 0.173, 0.159, 0.038),
            ],
            q.bronze,
        )
        haunch(
            q,
            [
                (5.04, 0.551 * s, 4.624, 0.187, 0.216, 0.031),
                (6.91, 1.73 * s, 4.746, 0.192, 0.185, 0.036),
                (7.46, 2.573 * s, 4.746, 0.203, 0.172, 0.041),
            ],
            q.graphite,
        )
        q.beam((5.016, 0.672 * s, 4.694), (7.239, 2.278 * s, 4.764), 0.084, q.brass, n=8)
        q.box(5.108, s * 0.586, 4.649, 0.322, 0.326, 0.556, q.trim, cut=0.043)
        q.drum(5.108, s * 0.586, 4.374, 0.104, 0.104, 0.044, q.tire, 10)
        q.drum(5.108, s * 0.586, 4.364, 0.063, 0.063, 0.028, q.brass, 6)
    q.box(5.449, 0.0, 4.424, 0.314, 0.873, 0.096, q.tire, cut=0.029)
    for y in (-0.207, 0.0, 0.207):
        q.box(5.408, y, 4.391, 0.089, 0.124, 0.049, q.steel, cut=0.008)


def diffuser(q):
    """Downlight at the base of each gallery approach."""
    p = q.moved(6.86, 0, 4.804).pitched(180).moved(yaw=90)
    p.plate(2.121, 0.419, 0.132, q.graphite, 0.081, n=2)
    p.moved(z=0.128).plate(2.008, 0.328, 0.036, q.steel, 0.049)
    p.box(0, 0, 0.178, 1.793, 0.222, 0.06, q.black, cut=0.042)
    p.box(0, 0, 0.198, 1.739, 0.189, 0.033, FROST, cut=0.032)
    for side in (-1, 1):
        p.box(side * 0.948, 0, 0.178, 0.091, 0.298, 0.057, q.bronze, cut=0.012)
        p.moved(side * 0.949, 0.0, 0.206).studs(0.053, 0.174, 0.019)


def post(q, inside=False):
    """Tapered Y-foot stanchion with a replaceable top bearing."""
    d = 1.0 if inside else -1.0
    q.box(0.018 * d, 0.0, 5.243, 0.184, 0.276, 0.063, q.graphite, cut=0.031)
    q.box(0.009 * d, 0.0, 5.301, 0.151, 0.163, 0.103, q.slate, cut=0.027)
    q.beam((0.037 * d, 0.0, 5.283), (-0.047 * d, 0.0, 5.808), 0.083, q.steel, 0.069)
    q.beam((-0.047 * d, 0.0, 5.8), (0.0, 0.0, 6.332), 0.083, q.steel, 0.069)
    q.box(-0.04 * d, 0.0, 5.826, 0.112, 0.116, 0.109, q.tire, cut=0.027)
    q.box(0.0, 0.0, 6.292, 0.103, 0.158, 0.085, q.graphite, cut=0.02)
    if inside:
        q.box(-0.033, 0.0, 5.81, 0.121, 0.082, 0.052, q.brass, cut=0.013)
    for y in (-0.106, 0.106):
        bolt(q.moved(z=5.272), 0.037 * d, y, 0.018, q.brass)


def rib(q, radii, ring=False, bronze=False):
    """Walkable guard includes a heel board and two independent small rails."""
    ztop = DECK + GUARD
    for base, top, w, shift, slot, cut in (
        (DECK + 0.019, DECK + 0.156, 0.077, 0.0, q.graphite, 0.009),
        (DECK + 0.132, DECK + 0.159, 0.088, 0.0, q.brass if bronze else q.steel, 0.006),
        (DECK + 0.334, DECK + 0.361, 0.028, 0.023, q.slate, 0.006),
        (DECK + 0.573, DECK + 0.621, 0.051, 0.036, q.trim, 0.014),
        (DECK + 0.817, DECK + 0.841, 0.024, 0.018, q.steel, 0.006),
        (ztop - 0.098, ztop - 0.042, 0.085, 0.0, q.tire, 0.012),
        (ztop - 0.058, ztop, 0.10, 0.0, q.brass if bronze else q.steel, 0.021),
        (DECK, ztop, 0.1, 0.0, -1, 0.0),
    ):
        height = top - base
        points = []
        for angle, r in radii:
            bias = 1.0 if ring else min(1.0, max(0.0, (min(angle, 90 - angle) - 14) * 0.5))
            points.append(point(r + bias * shift * (-1 if bronze else 1), angle, (base + top) * 0.5))
        if ring:
            # Use analytic sections on the closed inside arc to keep a single
            # normal on the first and last station and match the collision.
            from ..waterfront_mesh import rect

            contour = rect((top + base) * 0.5, radii[0][1] - shift, 0.0, height, w, cut)
            rows = [[point(radius, a, z) for z, radius, _ in contour] for a, _ in radii]
            q.loft([*rows, rows[0]], slot, slot == -1, False)
        else:
            # End sections are truly normal to X/Y on the bridge chord.
            bend(q, points, height, w, slot, along=(0, 0, 1), cut=cut, solid=(slot == -1))


def guard(q):
    rib(q, [(i * 2.5, LIP) for i in range(144)], ring=True, bronze=True)
    for i in range(28):
        post(q.moved(yaw=i * 360 / 28).moved(x=LIP), True)

    for quarter in stations(q):
        radii = [
            (degrees(atan2(y, x)), (x * x + y * y) ** 0.5)
            for x, y in (
                (CHORD, RAIL),
                (8.226, RAIL),
                (8.151, 1.905),
                (8.104, 1.977),
                (8.092, 2.078),
                (8.089, 2.202),
            )
        ]
        arc0 = 16.10
        sweep = angles(arc0, 90 - arc0, 32)
        path = radii + [(a, CORNICE) for a in sweep] + [(90 - a, r) for a, r in reversed(radii)]
        rib(quarter, path)
        for angle in sweep[::4]:
            post(quarter.moved(yaw=angle).moved(x=CORNICE))
        # A flanged post at each hand-off, with a matching 100 mm rail end.
        for end in (quarter.moved(8.195, RAIL), quarter.moved(RAIL, 8.195, yaw=90)):
            end.box(0, 0, 5.788, 0.119, 0.098, 1.128, q.slate, cut=0.018)
            end.box(0, 0, 5.633, 0.128, 0.124, 0.193, q.graphite, cut=0.022)
            end.box(0, 0, 6.161, 0.125, 0.119, 0.062, q.brass, cut=0.016)
            end.box(0, 0, 6.215, 0.117, 0.114, 0.064, FROST, cut=0.016)
        # Tension straps and the replaceable anti-splash plates at the
        # deepest section of each span. These follow the rail curvature.
        for k, (a, b) in enumerate(zip(sweep[::4], sweep[4::4])):
            if k in (2, 5):
                arc(
                    quarter,
                    a + 0.16,
                    b - 0.16,
                    CORNICE - 0.026,
                    CORNICE + 0.002,
                    5.462,
                    6.182,
                    q.slate,
                    5,
                )
                arc(
                    quarter, a + 0.18, b - 0.18, CORNICE - 0.033, CORNICE + 0.01, 5.483, 5.526, q.brass, 5
                )
                mid = quarter.moved(yaw=0.5 * (a + b)).moved(x=CORNICE, yaw=180).section()
                mid.box(0.0, 5.992, 0.028, 0.677, 0.227, 0.021, q.graphite, cut=0.009)
                for j in range(11):
                    mid.box((j - 5) * 0.052, 5.992, 0.043, 0.017, 0.147, 0.018, q.steel)
            else:
                quarter.beam(
                    point(CORNICE, a if k % 2 else b, 5.423),
                    point(CORNICE, b if k % 2 else a, 6.271),
                    0.041,
                    q.slate,
                    0.027,
                )


def build(q):
    deck(q)
    guard(q)
    for p in stations(q):
        saddle(p.moved(yaw=45))
        diffuser(p)
