"""Integrated cast plinth, floating timber deck, folded armrests and planting."""

from __future__ import annotations

from math import acos, atan, cos, sin, pi, hypot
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
    # A repeated shelter seed can occur on several banks. Distinguish
    # those planters without touching the structural or lamp random streams.
    a, b = p.rail.origin
    seed = p.seed * 9151 + i * 1589 + 229 + round(a * 100) * 617 + round(b * 100) * 397
    rng = random.Random(seed)
    heads = {rng.randrange(3), rng.randrange(3, 6)}
    young = min(heads) if seed % 2 else max(heads)
    if p.detail == "hero":
        heads.update((1, 4))
    for j, x in enumerate((-0.756, -0.507, -0.246, 0.237, 0.518, 0.752)):
        y = -0.395 + (-1) ** (j + i) * 0.072
        scale = rng.uniform(0.80, 1.12) * {"sail": 1.0, "prism": 0.74, "reed": 1.26}[p.family]
        fan(m, p, rng, x, y, scale)
        if j in heads:
            spray(m, p, rng, x, y, scale, j == young)
        else:
            # Low shoots around the unflowered fans spill toward the
            # outer lip. A separate seed keeps the tall swords unchanged.
            bud = random.Random(seed + 163 * (j + 1))
            angle = bud.uniform(-2.86, -0.27)
            blade(
                m,
                (x, y),
                angle,
                scale * bud.uniform(0.087, 0.144),
                bud.uniform(0.136, 0.232),
                bud.uniform(0.019, 0.037),
                bud.uniform(-0.83, 0.83),
                5 if p.detail == "hero" else 3,
            )


def blade(m, root, angle, height, reach, width, twist, spans):
    """A swept, closed section with a shallow keel on the inside of the arc."""
    x, y = root
    dx, dy = cos(angle), sin(angle)
    # Leave room for the full rotating section, including on the return
    # behind the mast. The root is 17 mm down in the dark bedding.
    if abs(dx) > 1.0e-6:
        reach = min(reach, ((1.066 if dx > 0 else -1.066) - x) / dx)
    if dy < 0:
        reach = min(reach, (0.709 + y) / -dy)
    elif dy > 0:
        near = min(abs(x), abs(x + dx * reach)) < 0.266 or x * (x + dx * reach) < 0
        reach = min(reach, ((-0.283 if near else -0.13) - y) / dy)

    # Fit an arc to this blade's actual available depth. Cutting short a
    # long blade beside the mast must also reduce its terminal bend, or
    # the last two facets will be pulled into a sharp horizontal elbow.
    ratio = reach / height
    arch = 2.0 * atan(ratio) if ratio < 1.0 else acos(max(-0.936, 1.0 - ratio))
    radius = reach / (1.0 - cos(arch))

    def section(t):
        # Travel equal angles around the crest, rolling the lamina
        # about its own tangent.
        dr, dz = sin(arch * t), cos(arch * t)
        r = radius * (1.0 - dz)
        c, s = cos(twist * t), sin(twist * t)
        half = width * (0.46 * (1.0 - t) + 0.78 * sin(pi * t) ** 0.74)

        def point(u, v):
            side = half * (u * c - v * s)
            fold = half * (u * s + v * c)
            along = r - fold * dz
            return (x + along * dx - side * dy, y + along * dy + side * dx, 0.646 + (radius + fold) * dr)

        return [point(-1.0, 0.0), point(1.0, 0.0), point(0.0, 0.295)]

    rings = [section(j / spans) for j in range(spans)]
    tip = (x + reach * dx, y + reach * dy, 0.646 + radius * sin(arch))
    m.face(rings[0][::-1], m.leaf)
    m.loft(rings, m.leaf, caps=False)
    rim = rings[-1]
    for i, edge in enumerate(rim):
        m.face((rim[i - 1], edge, tip), m.leaf)


def fan(m, p, rng, x, y, scale):
    # Upright new swords are shorter in plan. Outer leaves lean and roll
    # farther before their tips curl back down over the lip.
    # Spend the extra spans on the largest changes in angle. Keep
    # the planted, one-bay standard shelter below 10,000 triangles.
    steps = count(p, (3, 3, 4, 5, 5), (3, 4, 4, 5, 6), (6, 7, 7, 8, 9, 10, 10, 11))
    spin = rng.uniform(0.0, 2.0 * pi)
    for j, spans in enumerate(steps):
        age = j / (len(steps) - 1)
        a = spin + j * 2.39996 + rng.uniform(-0.27, 0.27)
        if abs(x) < 0.3 and x * cos(a) < 0.0 and sin(a) > 0.0:
            a = -a
        root = (x + 0.024 * cos(a), y + 0.022 * sin(a))
        height = scale * rng.uniform(0.47, 0.67) * (1.0 - 0.755 * age)
        reach = rng.uniform(0.216, 0.337) * (0.63 + age)
        width = rng.uniform(0.022, 0.039) * (1.0 + 0.22 * age)
        blade(m, root, a, height, reach, width, rng.uniform(-1.25, 1.25), spans)


def spray(m, p, rng, x, y, scale, young):
    """An arching culm, alternating short branchlets and warm ripe seed heads."""
    height = rng.uniform(0.48, 0.634) * scale
    lean = rng.uniform(0.042, 0.162) * (1.0 if x > 0.0 else -1.0)
    drift = rng.uniform(-0.109, 0.034)
    stems = [
        (x + lean * r, y + drift * r, 0.646 + height * h)
        for r, h in ((0.0, 0.0), (0.34, 0.61), (0.64, 0.839), (1.0, 1.0))
    ]
    hero = p.detail == "hero"
    m.cable(stems, lambda t: 0.011 - 0.005 * t, m.leaf, n=6 if hero else 4)
    for j, (u, v, z) in enumerate(stems[1:]):
        side = (1 if j == 0 else -1) * (1 if x > 0.0 else -1)
        dx = side * rng.uniform(0.037, 0.088) if j < 2 else 0.0
        dy = rng.uniform(-0.066, 0.021) if j < 2 else 0.0
        end = (u + dx, v + dy, z + rng.uniform(0.044, 0.111) * scale) if j < 2 else (u, v, z)
        # The young stem lacks its lowest branch. Draw the same random
        # offsets first so that a change of age does not disturb the fan.
        if young and j == 0:
            continue
        if j < 2:
            m.cable([(u, v, z), end], lambda t: 0.0072 - 0.0026 * t, m.leaf, n=5 if hero else 3)
        tip = (end[0] + 0.38 * dx + 0.087 * lean, end[1] + 0.42 * dy, end[2] + rng.uniform(0.037, 0.079))
        # Keep the lower shoulder inside the supporting twig. The tip
        # narrows after the swollen middle of the grain.
        sections = [(-0.06, 0.0036), (0.24, 0.0105), (0.61, 0.009), (1.0, 0.0026)]
        if hero:
            sections = [(-0.06, 0.004), (0.19, 0.009), (0.42, 0.011), (0.74, 0.009), (1.0, 0.0028)]
        length = hypot(*(b - a for a, b in zip(end, tip)))
        m.along(end, tip).lathe(
            [(h * length, r) for h, r in sections], m.brass if hero else m.timber, n=6 if hero else 4
        )


def foundation(m, p, i):
    bench(m, p, i)
    if p.planted:
        planter(m, p, i)
    mast(m, p, i)
