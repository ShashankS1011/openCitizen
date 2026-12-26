"""The rear lift tower is a thermal buffer for the glazed gardens in front.

The two main service floors continue at 24.5 and 37.5 m, under the
original solar collectors. All ledges face open air. This is a wall of
mechanically tended growing bays, with no doors or habitable platforms.
"""

from __future__ import annotations

from math import cos, sin, pi
from .frame import bow, hood, rail, sash, spar, strip, vent
from .plants import bed


def terrace(p):
    """Staggered shade houses alternate with banks of adjustable louvers."""
    for i, (z, h, x) in enumerate(
        ((19.98, 8.17, -1.88), (30.92, 12.40, 1.95), (42.54, 9.47, -1.88))
    ):
        side = -1 if x > 0.0 else 1
        low = z - h * 0.5
        sash(p, x, z, 11.80, h, 0.72)
        vent(p, side * 6.07, z + 0.13 * h, 3.36, h * 0.69, shade=True)
        sash(p, side * 6.07, z - 0.365 * h, 3.36, h * 0.243)
        for offset in (-5.59, 5.59):
            rail(p, x + offset, z, 0.309, h - 0.35, p.hull, forward=0.604)
        hood(p, x, z + 0.462 * h, 12.38)
        bed(p, x, low + 0.88, 10.87, 18 + i, deep=True, height=2.97, fall=i > 0)
        bed(p, side * 6.07, low + 0.69, 3.19, 88 + i, height=1.56)
        if i == 1:
            # A narrower upper bed and a bow hung from the full-height bays.
            bed(p, x + 1.12, z + 0.128 * h, 8.28, 433, fall=True, height=1.65)
            bow(p, x, z + 0.119 * h, 11.23, 3.84, 0.272, 0.545, p.hull)
            for dx in (-2.2, 4.42):
                p.beam(
                    (x + dx, z + 0.12 * h, 0.67),
                    (x + dx, z + 0.457 * h, 0.527),
                    0.072,
                    p.bronze,
                    n=6,
                )
        else:
            for j in (-1, 1):
                a = (x + 4.20 * j, z - h * 0.36)
                b = (x + 5.61 * j, z - h * 0.126)
                spar(p, a, b, 0.272, 0.246, 0.712, p.hull, True)
                spar(p, a, b, 0.062, 0.702, 0.758, p.bronze)


def fans(p):
    """Sun-facing vertical baffles split away from a central irrigation riser."""
    for side in (-1, 1):
        q = p.moved(side=side)
        sash(q, 4.24, 31.55, 7.46, 30.91, 0.61)
        for i, (dx, start) in enumerate(((7.60, 24.0), (5.98, 29.0), (4.39, 34.0), (2.80, 39.0))):
            # Split the intake and exhaust to opposite sides of the spine.
            pts = [
                (0.27, start - 6.42),
                (0.87, start - 3.12),
                (dx - 0.54, start - 1.06),
                (dx, start),
                (dx, 45.11 + 0.24 * i),
            ]
            strip(q, pts, 0.253, 0.059, 0.72, p.hull, True)
            strip(q, pts, 0.058, 0.718, 0.757, p.brass)
            for j in range(1 + i, 5):
                y = 45.1 - (j - 1 - i) * 2.15
                # Blade gaps admit light between the low winter sun and the shelves.
                spar(q, (dx, y), (dx + 1.133, y - 0.69), 0.113, 0.218, 1.252, p.bronze, True)
        for j, (x0, y, w) in enumerate(
            ((4.36, 17.11, 6.91), (5.59, 25.67, 3.29), (4.996, 33.16, 4.66), (3.39, 39.41, 3.21))
        ):
            bed(
                q,
                x0,
                y,
                w,
                519 + side * 9 + j,
                deep=j in (0, 2, 3),
                height=2.83 if j == 0 else 2.06,
                fall=j in (1, 2),
            )
        vent(q, 2.19, 20.61, 2.28, 3.42)
        q.box(0.21, 31.65, 0.212, 0.26, 31.56, 0.45, p.graphite, True, cut=0.087)
        q.box(0.138, 32.38, 0.452, 0.055, 27.21, 0.066, p.amber)
    hood(p, 0.0, 46.94, 15.97)
    hood(p, 0.0, 16.36, 15.97)


def rill(p):
    """A pair of curved rain collectors drain into two recirculating beds."""
    for side in (-1, 1):
        q = p.moved(x=4.05 * side)
        lo = 16.29 if side > 0 else 20.13
        hi = 42.13 if side > 0 else 46.64
        mid = (lo + hi) * 0.5
        sash(q, 0.0, mid, 7.47, hi - lo, 1.25)
        v = 44.69 if side > 0 else 17.9
        vent(q, 0.0, v, 6.96, 3.46, shade=True)
        # Upright oval receivers. Wide shoulders are a structural rib,
        # the bright centreline is a copper water run, not a light source.
        points = []
        for i in range(33):
            t = i * pi / 16.0
            points.append((3.08 * cos(t), mid + (0.47 * (hi - lo)) * sin(t)))
        strip(q, points, 0.421, 0.12, 0.616, p.hull, True)
        strip(q, points, 0.179, 0.615, 0.69, p.bronze)
        strip(q, points, 0.041, 0.683, 0.717, p.brass)
        for j in (-1, 1):
            rail(q, j * 3.11, mid, 0.273, 3.21, p.slate, forward=0.761)
        for k, level in enumerate((lo + 3.92, mid - 0.99, hi - 7.45)):
            spread = 4.15 if not k else 5.84
            bed(q, 0.0, level, spread, 19 + side * 4 + k, deep=True, height=2.75, fall=k != 1)
            hood(q, 0.0, level + 3.65, spread - 0.41, 1.03)
        for r in (-1, 1):
            q.cable(
                [
                    (r * 2.9, mid, 0.74),
                    (r * 2.9, mid - 3.5, 0.747),
                    (r * 1.32, lo + 4.21, 0.743),
                    (r * 1.32, lo + 3.44, 0.647),
                ],
                0.11,
                p.steel,
            )
    rail(p, 0.0, 31.32, 0.399, 31.34, p.slate)


def lattice(p):
    """A cantilevered vine trellis under asymmetric daylight collectors."""
    for i, offset in enumerate((-3.44, 4.81)):
        w = 8.91 if not i else 6.09
        sash(p, offset, 31.57, w, 30.97, 0.38)
    vent(p, -4.39, 42.28, 6.24, 7.60, shade=True)
    vent(p, 4.96, 21.23, 4.83, 7.48)
    # Two sweeps of continuous structural members run between transfer floors.
    for sign in (-1, 1):
        pts = [
            (-7.22 * sign, 16.43),
            (-6.49 * sign, 21.33),
            (5.99 * sign, 31.14),
            (6.35 * sign, 34.26),
            (-6.22 * sign, 43.23),
            (-7.2 * sign, 46.50),
        ]
        strip(p, pts, 0.484, 0.11, 0.694, p.slate, True)
        strip(p, pts, 0.206, 0.68, 0.739, p.hull)
        strip(p, pts, 0.037, 0.73, 0.76, p.brass)
    for i, (x, z, w) in enumerate(
        (
            (-2.39, 17.38, 8.11),
            (-4.21, 23.21, 6.89),
            (3.63, 28.09, 8.35),
            (-2.98, 33.05, 7.66),
            (3.83, 39.87, 6.16),
            (4.11, 44.29, 6.51),
        )
    ):
        hood(p, x, z - 0.49, w + 0.394)
        bed(p, x, z, w, 662 + i, deep=True, height=2.57 if i != 5 else 1.8, fall=i not in (0, 4))
    for i in range(6):
        spar(
            p, (0.91 + i * 1.11, 40.27), (2.38 + i * 1.11, 45.32), 0.166, 0.29, 0.723, p.bronze, True
        )
    hood(p, 0.0, 46.69, 16.22)


DESIGNS = dict(terrace=terrace, fans=fans, rill=rill, lattice=lattice)


def returns(q, style, side):
    """Narrow opening returns face away from the two climbing glass vaults."""
    k = tuple(DESIGNS).index(style)
    rail(q, -1.53, 31.52, 0.237, 31.39, q.hull)
    rail(q, 1.53, 31.52, 0.237, 31.39, q.hull)
    lower = style in ("terrace", "fans")
    for i, (z, h) in enumerate(((19.97, 7.99), (30.90, 12.42), (42.50, 9.37))):
        if (i == 1) == lower:
            vent(q, 0.0, z, 2.72, h - 0.32, shade=True)
            continue
        sash(q, 0.0, z, 2.68, h - 0.15)
        for j in range(4 if i != 1 else 6):
            q.box(0.0, z + h * 0.334 - 1.277 * j, 0.288, 2.61, 0.086, 0.381, q.bronze, True)
        bed(q, 0.0, z - 0.40 * h, 2.47, 1210 + side + k * 13 + i, height=1.26, fall=False)


def shape(m, style):
    p = m.moved(0.0, 13.4, yaw=180.0).elevation()
    DESIGNS[style](p)
    # Service casings straddle the two deck races and turn the chamfer.
    for side in (-1, 1):
        rail(p, side * 8.45, 31.45, 0.486, 31.94, p.slate, forward=0.41)
        q = m.moved(side * 9.8, 10.90, yaw=90 * side).elevation()
        returns(q, style, side)
        for z in (24.5, 37.5):
            a = m.moved(side=side)
            course = [(8.372, 13.72, z), (9.25, 13.72, z), (10.091, 12.879, z), (10.091, 12.02, z)]
            for start, end in zip(course, course[1:]):
                a.beam(start, end, 0.268, p.slate, 0.31, True)
            a.cable([(x + 0.084, y + 0.084, z) for x, y, z in course], 0.142, p.brass, n=8)
