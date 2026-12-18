"""Replaceable melt vessel, induction windings and bottom tap."""

from __future__ import annotations

from math import cos, sin, tau

from .flow import pool, shade, stream
from .forming import ANNEAL, CAST, DRAW, arc, bolt, point, roll, stations


def torus(q, radius, z, width, height, slot, *, around=72, cross=10):
    profile = [
        (z + height * 0.5 * sin(i * tau / cross), radius + width * 0.5 * cos(i * tau / cross))
        for i in range(cross)
    ]
    roll(q, profile, slot, around)


def race(q):
    """Stationary induction floor and the first coil housing."""
    roll(
        q,
        [
            (3.788, 2.444),
            (3.914, 2.615),
            (4.126, 2.615),
            (4.207, 2.54),
            (4.231, 2.386),
            (4.186, 2.191),
            (4.104, 2.136),
            (4.009, 0.794),
            (3.834, 0.571),
            (3.76, 0.531),
            (3.753, 2.331),
        ],
        q.graphite,
        80,
    )
    q.ring(0.0, 0.0, 4.013, 2.609, 2.609, 2.074, 0.453, -1, 40, True)
    for r in (1.081, 1.418, 1.755, 2.092):
        torus(q, r, 4.151 - 0.088 * (2.092 - r), 0.287, 0.224, q.brass, around=56)
    q.ring(0.0, 0.0, 4.118, 2.491, 2.491, 0.34, 0.347, q.trim, 80)
    torus(q, 2.373, 4.333, 0.211, 0.193, q.bronze)
    torus(q, 0.673, 4.02, 0.166, 0.164, CAST, around=48)
    q.drum(0.0, 0.0, 3.966, 0.723, 0.723, 0.094, DRAW, 48)
    for i, p in enumerate(stations(q, 15)):
        # The bolts face the machine bay doors, not the axial induction gap.
        arc(p, -6.87, 6.87, 2.468, 2.684, 3.986, 4.263, q.slate, n=4)
        arc(p, -6.63, 6.63, 2.661, 2.701, 4.012, 4.104, q.tire, n=4)
        arc(p, -5.387, 5.387, 2.686, 2.707, 4.047, 4.069, CAST, n=4)
        if i % 3:
            a = p.moved(yaw=6.91).section(2.605, 0.0, 4.094)
            a.plate(0.111, 0.426, 0.122, q.trim, 0.035, 0.012)
            a.moved(z=0.118).studs(0.056, 0.318, 0.033, q.brass)


def ribbon(q):
    """Just-drawn glass behind the outer window, cooling irregularly at each edge."""
    n = 160
    previous = None
    for j, (z, r, heat) in enumerate(
        (
            (7.021, 2.261, 0.105),
            (7.065, 2.423, 0.118),
            (7.117, 2.431, 0.294),
            (7.185, 2.439, 0.438),
            (7.251, 2.442, 0.619),
            (7.272, 2.441, 0.795),
            (7.326, 2.438, 0.501),
            (7.432, 2.429, 0.347),
            (7.526, 2.419, 0.117),
            (7.565, 2.246, 0.089),
        )
    ):
        edge = []
        for i in range(n):
            a = tau * i / n
            wave = 0.017 * sin(9 * a + 0.15 * j) + 0.011 * cos(21 * a - 0.16 * j)
            edge.append(point(r + 0.008 * cos(11 * a - 0.23 * j), 360 * i / n, z + wave))
        if previous is not None:
            for i in range(n):
                a = tau * (i - 0.5) / n
                tint = heat + 0.074 * sin(8 * a + 0.089 * j) + 0.046 * sin(19 * a - 0.174 * j)
                q.face([previous[i - 1], previous[i], edge[i], edge[i - 1]], shade(tint))
        previous = edge


def vessel(q):
    """The air gap around the cup is intentional. Heat exits through the lower plug."""
    q.lathe(
        [
            (4.588, 0.492),
            (4.677, 0.631),
            (4.821, 0.73),
            (5.04, 1.336),
            (5.216, 1.508),
            (5.707, 1.786),
            (6.283, 2.061),
            (6.772, 2.242),
            (7.263, 2.312),
            (7.656, 2.312),
            (7.717, 2.021),
        ],
        q.tire,
        84,
    )
    q.drum(0.0, 0.0, 5.254, 1.692, 1.692, 0.85, -1, 32, True)
    q.drum(0.0, 0.0, 6.141, 2.221, 2.221, 0.973, -1, 36, True)
    q.drum(0.0, 0.0, 7.285, 2.494, 2.494, 1.42, -1, 40, True)
    q.drum(0.0, 0.0, 4.542, 0.469, 0.469, 0.747, -1, 28, True)
    q.ring(0.0, 0.0, 4.729, 0.732, 0.732, 0.342, 0.169, q.bronze, 48)
    q.ring(0.0, 0.0, 4.659, 0.623, 0.623, 0.139, 0.198, q.graphite, 48)
    q.ring(0.0, 0.0, 4.565, 0.496, 0.496, 0.14, 0.099, CAST, 48)
    stream(
        q,
        [
            (0.0, 4.619, 0.271, 0.246),
            (0.017, 4.441, 0.197, 0.2),
            (0.027, 4.119, 0.183, 0.173),
            (0.024, 4.036, 0.267, 0.237),
            (0.02, 3.97, 0.426, 0.37),
        ],
        n=24,
    )
    for i, (z, r) in enumerate(
        ((5.211, 1.505), (5.437, 1.637), (5.663, 1.769), (5.889, 1.883), (6.115, 1.984), (6.341, 2.083))
    ):
        torus(q, r + 0.063, z, 0.279, 0.183, q.brass if i in (1, 4) else q.bronze)
    # Lower collar and an opening below it to see the hot carbon lining.
    roll(
        q,
        [(6.471, 2.271), (6.55, 2.373), (6.746, 2.443), (6.798, 2.427), (6.798, 2.143), (6.474, 2.002)],
        q.graphite,
        80,
    )
    q.ring(0.0, 0.0, 6.643, 2.437, 2.437, 0.201, 0.042, q.brass, 80)
    q.ring(0.0, 0.0, 6.858, 2.417, 2.417, 0.201, 0.133, ANNEAL, 80)
    q.ring(0.0, 0.0, 6.987, 2.573, 2.573, 0.367, 0.153, q.steel, 80)
    ribbon(q)
    roll(
        q,
        [
            (7.46, 2.531),
            (7.541, 2.631),
            (7.711, 2.631),
            (7.86, 2.461),
            (7.97, 2.429),
            (8.002, 2.389),
            (8.002, 2.046),
            (7.959, 1.931),
            (7.617, 1.931),
            (7.461, 2.18),
        ],
        q.slate,
        80,
    )
    q.ring(0.0, 0.0, 7.597, 2.65, 2.65, 0.089, 0.074, q.bronze, 80)
    torus(q, 2.28, 8.021, 0.146, 0.121, q.brass, around=80)
    q.ring(0.0, 0.0, 7.901, 2.047, 2.047, 0.186, 0.201, q.tire, 80)
    pool(q, 7.883, 1.949, 88)

    # Twelve slotted lugs on the crown. Four wide viewing ports alternate
    # with full-height keeper plates and dowel rods in the diagonal sectors.
    for i, p in enumerate(stations(q, 30)):
        wide = i % 3 == 0
        arc(p, -13.91, 13.91, 2.031, 2.182, 7.942, 8.074, q.trim, n=5)
        for side in (-1, 1):
            bolt(p.moved(yaw=side * 10.0, z=8.072), 2.107, 0.0, 0.046, q.steel)
        if wide:
            for side in (-1, 1):
                s = p.moved(yaw=side * 12.1)
                s.box(2.447, 0.0, 7.284, 0.179, 0.062, 0.538, q.graphite, cut=0.014)
                s.box(2.531, 0.0, 7.259, 0.046, 0.074, 0.369, q.steel, cut=0.016)
                t = p.moved(yaw=side * 17.426)
                t.box(2.547, 0.0, 7.251, 0.163, 0.104, 0.794, q.trim, cut=0.028)
                t.box(2.627, 0.0, 7.256, 0.063, 0.124, 0.332, q.graphite, cut=0.019)
                for h in (6.991, 7.529):
                    bolt(t.section(2.626, 0.0, h), r=0.048, slot=q.brass)
            continue
        arc(p, -11.8, 11.8, 2.323, 2.592, 6.814, 7.753, q.graphite, n=5)
        arc(p, -10.72, 10.72, 2.576, 2.623, 7.096, 7.414, q.slate, n=5)
        for j in (-7, -3.5, 0.0, 3.5, 7):
            d = p.moved(yaw=j)
            d.box(2.617, 0.0, 7.254, 0.079, 0.071, 0.207, q.bronze, cut=0.011)
        for side in (-1, 1):
            t = p.moved(yaw=side * 11.29)
            t.box(2.529, 0.0, 7.131, 0.211, 0.089, 0.789, q.steel, cut=0.022)
    for p in stations(q, 30, 15):
        # The clamp tapers in the same radial profile as the helical bands.
        p.beam((1.631, 0.0, 5.142), (2.358, 0.0, 6.638), 0.212, q.graphite, 0.174)
        p.beam((1.731, 0.0, 5.168), (2.424, 0.0, 6.615), 0.092, q.steel, 0.042)
        p.box(2.314, 0.0, 6.598, 0.316, 0.277, 0.311, q.trim, cut=0.044)
        bolt(p.section(2.469, 0.0, 6.583), r=0.071, slot=q.brass)


def build(q):
    race(q)
    vessel(q)
    # A much hotter, slower upper feed. The central thread comes from the
    # bottom of the metering bell and visibly enters the top of the pot.
    stream(
        q,
        [
            (0.0, 11.096, 0.552, 0.542),
            (0.003, 10.877, 0.461, 0.478),
            (0.021, 10.723, 0.412, 0.422),
            (0.012, 10.48, 0.364, 0.394),
            (-0.013, 10.072, 0.339, 0.356),
            (-0.02, 9.674, 0.307, 0.321),
            (0.001, 9.287, 0.284, 0.305),
            (0.025, 8.705, 0.273, 0.284),
            (0.031, 8.294, 0.265, 0.278),
            (0.031, 8.139, 0.285, 0.343),
            (0.03, 8.068, 0.374, 0.408),
            (0.01, 7.993, 0.506, 0.541),
            (0.001, 7.953, 0.665, 0.673),
            (0.0, 7.874, 0.833, 0.844),
        ],
        n=64,
    )
    q.drum(0.0, 0.0, 9.514, 0.301, 0.301, 3.163, -1, 24, True)
