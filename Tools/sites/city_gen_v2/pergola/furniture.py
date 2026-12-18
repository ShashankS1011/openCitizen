"""Integrated cast plinth, floating timber deck, folded armrests and planting."""

from __future__ import annotations

from math import cos, sin, pi, hypot
import random

from ..harbour.metal import bend
from .sections import count, crown, swing, keel, ribbon, loop, points, body, anodized, signal
from .layout import HEAD


def mast(m, p, i):
    """The stem narrows, leans aft and opens again under a cast bifurcation."""
    x, y, h = crown(p, i)
    sections = [
        (0.0, -0.051, 0.26, 0.172, 0.176),
        (0.0, -0.051, 0.68, 0.154, 0.148),
        (0.0, -0.062, 0.82, 0.149, 0.144),
        (0.0, -0.094, 1.04, 0.116, 0.113),
        (-0.076 * swing(p, i), -0.128, 1.48, 0.092, 0.106),
        (0.24 * x, -0.160, 1.94, 0.101, 0.123),
        (0.63 * x, -0.169, 2.21, 0.143, 0.154),
        (x, y, h, 0.196, 0.172),
    ]
    if p.detail == "lite":
        sections = [sections[j] for j in (0, 2, 4, 5, 7)]
    n = count(p, 8, 10, 16)
    bands = [loop(a, b, z, w, d, n, 0.85) for a, b, z, w, d in sections]
    m.loft(bands, body(m, p))
    # Cast-metal dorsal web catches daylight behind the bench. The narrow
    # aiming light remains above the seated shoulders to avoid glare.
    for v in (-1.0, 1.0):
        rows = [
            [
                (a + w * s * 0.32, b + v * (d + t), z)
                for s, t in ((-1.0, -0.02), (1.0, -0.02), (1.0, 0.009), (-1.0, 0.009))
            ]
            for a, b, z, w, d in sections
        ]
        if v < 0.0:
            rows = [r[::-1] for r in rows]
        m.loft(rows, m.darkport)
    if p.detail != "lite":
        for direction in (1.0, -1.0):
            cable = [(a + direction * (w - 0.006), b, z) for a, b, z, w, d in sections[2:]]
            a, b, _ = cable[-1]
            cable[-1] = (a, b, HEAD - 0.026)
            m.cable(cable, 0.032, anodized(m, p), n=5)
        start = [0.47 * k + 0.53 * other for k, other in zip(sections[3], sections[4])]
        lamp = [
            [
                (a + dx, b + d + dy, z)
                for dx, dy in ((-0.011, 0.003), (0.011, 0.003), (0.011, 0.013), (-0.011, 0.013))
            ]
            for a, b, z, _, d in [start, *sections[4:]]
        ]
        m.loft(lamp, signal(m, p))
    m.loft(
        [
            loop(a, b, z, w + 0.014, d + 0.016, 8, 0.75)
            for a, b, z, w, d in sections[:-1:2] + [sections[-1]]
            if z <= HEAD
        ],
        -1,
        True,
    )
    m.moved(z=0.695, y=-0.062).lathe(
        [(-0.05, 0.185), (0.001, 0.197), (0.047, 0.185), (0.06, 0.168)],
        anodized(m, p),
        n=count(p, 8, 12, 16),
    )


def bench(m, p, i):
    """Two usable places, both facing the walkway. The curved riser holds the LEDs."""
    n = count(p, 10, 14, 24)
    graphite = m.darkport
    coat = body(m, p)
    trim = anodized(m, p)
    keel(
        m,
        [
            (-0.042, 0.913, 0.487, -0.05),
            (0.057, 0.913, 0.487, -0.05),
            (0.132, 0.819, 0.423, -0.04),
            (0.255, 0.872, 0.484, -0.03),
        ],
        graphite,
        n,
    )
    keel(m, [(0.072, 0.900, 0.478, -0.05), (0.095, 0.887, 0.469, -0.05)], trim, n)
    keel(
        m,
        [
            (0.172, 0.858, 0.458, -0.046),
            (0.217, 0.904, 0.49, -0.034),
            (0.309, 1.003, 0.536, -0.024),
            (0.364, 1.027, 0.552, -0.02),
        ],
        coat,
        n,
    )
    keel(m, [(-0.041, 0.929, 0.50, -0.054), (0.353, 1.021, 0.557, -0.026)], -1, 10, 0.64, True)

    def base(x):
        k = abs(x)
        return 0.165 - 0.07 * k * k, 0.716 - 0.108 * k * k - 0.034 * k**6

    def edge(x, t):
        a, b = base(x)
        return a + (b - a) * t

    def course(stations, a, b, z, w, material):
        ribbon(m, [(x, edge(x, a), edge(x, b), z, z + w) for x in stations], material)

    cuts = points(-1.057, 1.057, count(p, 4, 6, 10))
    course(cuts, 0.012, 0.936, 0.320, 0.071, graphite)
    course(cuts, 0.90, 0.96, 0.349, 0.024, signal(m, p))
    course(cuts, 0.025, 0.982, 0.386, 0.027, trim)

    # Individually cambered replaceable slats run in full flowing lengths.
    boards = count(p, 3, 5, 7)
    heights = [0.452 + 0.011 * cos((j + 0.7) * pi / boards) ** 2 for j in range(boards)]
    for j in range(boards):
        a, b = (j + 0.04) / boards, (j + 0.96) / boards
        course(cuts, a, b, 0.410, heights[j] - 0.410, m.timber if j != boards - 1 else m.wood)
    ribbon(m, [(x, edge(x, -0.04), edge(x, 0.995), 0.301, 0.463) for x in cuts[::2]], -1, True)
    # Curved back shoulder wraps towards the arms and down under the seat.
    rail = points(-1.018, 1.018, count(p, 4, 6, 12))
    band = [
        (x, 0.051 - 0.10 * x * x, 0.162 - 0.087 * x * x, 0.377, 0.69 - 0.119 * abs(x) ** 2)
        for x in rail
    ]
    ribbon(m, band, graphite)
    ribbon(m, [(x, a - 0.005, b + 0.008, z - 0.003, z + 0.033) for x, a, b, _, z in band], trim)
    ribbon(m, [(x, b - 0.001, b + 0.023, z - 0.099, z - 0.007) for x, _, b, _, z in band], m.wood)
    ribbon(m, [(x, a, b + 0.02, lo, z + 0.03) for x, a, b, lo, z in band[::2]], -1, True)
    for side in (-1.0, 1.0):
        x = 1.031 * side
        profile = [
            (0.02, 0.437),
            (0.033, 0.552),
            (0.085, 0.609),
            (0.179, 0.644),
            (0.364, 0.63),
            (0.495, 0.554),
            (0.510, 0.404),
        ]
        # The arm bends in the elevation plane while retaining its width.
        bend(m, [(x, d, z) for d, z in profile], 0.067, 0.055, trim)
        if p.detail != "lite":
            m.cable([(x, d, h + 0.025) for d, h in profile[2:5]], 0.037, m.wood, n=6)
        m.cable([(x, 0.09, 0.614), (x, 0.36, 0.617), (x, 0.501, 0.552)], 0.034, graphite, n=5)
        m.beam((x, 0.008, 0.416), (x, 0.13, 0.604), 0.084, -1, 0.10, True)
        m.beam((x, 0.109, 0.601), (x, 0.473, 0.567), 0.077, -1, 0.109, True)
        m.beam((x, 0.472, 0.568), (x, 0.527, 0.420), 0.077, -1, 0.085, True)
    if p.detail == "hero":
        for x in (-0.914, 0.914):
            for t in range(boards):
                y = edge(x, (t + 0.5) / boards)
                m.drum(x, y, heights[t] - 0.002, 0.013, 0.013, 0.012, m.steel, n=8)


def planter(m, p, i):
    n = count(p, 10, 12, 22)
    keel(
        m,
        [
            (0.25, 0.88, 0.236, -0.298),
            (0.393, 0.98, 0.303, -0.336),
            (0.598, 1.012, 0.341, -0.344),
            (0.629, 0.995, 0.339, -0.344),
        ],
        body(m, p),
        n,
    )
    keel(
        m,
        [
            (0.594, 1.014, 0.346, -0.344),
            (0.623, 1.015, 0.346, -0.344),
            (0.657, 1.001, 0.338, -0.344),
        ],
        anodized(m, p),
        n,
    )
    m.loft(
        [
            loop(0.0, -0.34, 0.651, 0.955, 0.302, n, 0.75),
            loop(0.0, -0.34, 0.663, 0.955, 0.302, n, 0.75),
        ],
        m.darkport,
    )
    keel(m, [(0.245, 0.88, 0.236, -0.298), (0.66, 1.018, 0.349, -0.344)], -1, 10, 0.68, True)
    rng = random.Random(p.seed * 9151 + i * 1589 + 229)
    # Taller young shoots stand inside the fan. Older blades spread over the
    # narrow back lip, turning from a vertical rib to a drooping tip.
    for j, x in enumerate((-0.756, -0.507, -0.246, 0.237, 0.518, 0.752)):
        y = -0.395 + (-1) ** (j + i) * 0.072
        size = rng.uniform(0.80, 1.12) * {"sail": 1.0, "prism": 0.74, "reed": 1.26}[p.family]
        fan(m, p, rng, x, y, size)


def fan(m, p, rng, x, y, scale):
    number = count(p, 5, 8, 14)
    spin = rng.uniform(0.0, 2.0 * pi)
    for j in range(number):
        age = j / (number - 1)
        a = spin + j * 2.4
        dx, dy = cos(a), sin(a)
        u = x + dx * 0.038
        v = y + dy * 0.043
        height = scale * rng.uniform(0.37, 0.71) * (1.0 - 0.65 * age)
        reach = rng.uniform(0.21, 0.33) * (0.61 + 0.88 * age)
        reach = min(reach, (1.121 - abs(u)) / max(abs(dx), 0.001))
        reach = min(reach, (0.736 + v) / max(-dy, 0.001))
        reach = min(reach, (-0.088 - v) / max(dy, 0.001))
        if u * dx < 0.0 and v + dy * reach > -0.297:
            reach = min(reach, (abs(u) - 0.088) / abs(dx))
        arc = 1.883 + 1.227 * age
        breadth = rng.uniform(0.039, 0.068) * (1.0 + 0.22 * age)

        def section(t):
            r = reach * t**1.47
            z = 0.646 + height * sin(arc * t)
            w = breadth * (0.052 + 0.729 * sin(pi * t) + 0.33 * (1.0 - t))
            # Tangent-normal folds give a green face and a shaded return
            # even on a distant silhouette. No camera-facing planes.
            dz = height * arc * cos(arc * t)
            dr = reach * 1.47 * t**0.47
            depth = 0.36 * w / hypot(dz, dr)
            return [
                (u + r * dx + w * dy, v + r * dy - w * dx, z),
                (u + r * dx - w * dy, v + r * dy + w * dx, z),
                (u + (r - depth * dz) * dx, v + (r - depth * dz) * dy, z + depth * dr),
            ]

        steps = count(p, 2, 3, 5)
        rows = [section(k / steps) for k in range(steps)]
        tip = (u + reach * dx, v + reach * dy, 0.646 + height * sin(arc))
        coat = m.leaf
        m.face(rows[0][::-1], coat)
        m.loft(rows, coat, caps=False)
        for k in range(3):
            m.face((rows[-1][k - 1], rows[-1][k], tip), coat)
    if p.detail == "hero":
        # Small seed clusters above the green edge.
        for j in range(2):
            dx, dy = rng.uniform(-0.134, 0.134), rng.uniform(-0.087, 0.087)
            z = 0.67 + scale * rng.uniform(0.22, 0.48)
            m.cable(
                [(x, y, 0.65), (x + dx * 0.4, y + dy * 0.4, z - 0.10), (x + dx, y + dy, z)],
                0.014,
                m.leaf,
                n=4,
            )
            m.drum(x + dx, y + dy, z, 0.022, 0.022, 0.052, m.brass, n=5)


def foundation(m, p, i):
    bench(m, p, i)
    if p.planted:
        planter(m, p, i)
    mast(m, p, i)
