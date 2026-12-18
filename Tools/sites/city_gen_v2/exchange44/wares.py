"""Small-scale goods and working furniture, authored at hand scale."""

from __future__ import annotations

from math import cos, pi, sin, tau
from random import Random

from .forms import (
    AWNING,
    BERRY,
    CLAY,
    HONEY,
    JADE,
    TEAL,
    TILE,
    WHITE,
    deck,
    loop,
    oval,
    panel,
    radial,
    rect,
    revolved,
    tube,
    turn,
)


def kernel():
    """A low-cost lenticular fruit in a fixed winding, tip at the pole."""
    low = oval(0.0, 0.0, -0.447, 0.893, 0.893, 5)
    high = oval(0.0, 0.0, 0.447, 0.893, 0.893, 5, pi * 0.2)
    faces = []
    for i in range(5):
        faces.extend(
            (
                ((0.0, 0.0, -1.0), low[i], low[i - 1]),
                (low[i - 1], low[i], high[i - 1]),
                (low[i], high[i], high[i - 1]),
                (high[i - 1], high[i], (0.0, 0.0, 1.0)),
            )
        )
    return faces


POD = kernel()


def seed(p, x, y, z, r, d, h, material):
    for tri in POD:
        p.face([(x + r * s, y + d * v, z + h * t) for s, v, t in tri], material)


def produce(p, kind, material, r, h, phase, row, sprig):
    """The orchard sells five crops with different shoulders, lobes and stalks."""
    broad = (0.674, 0.827, 0.439, 0.718, 0.765)[kind]
    tilt = (0.081, 0.063, 0.213, 0.078, 0.037)[kind]
    # The long-stemmed bottle plums taper towards their crown. The salted
    # red fruits have lobed shoulders and a shallow scar lying between them.
    profile = ((-0.83, 0.588), (-0.287, 1.0), (0.302, 0.982), (0.709, broad), (0.922, 0.235))
    n = 10 if row < 10 else 9
    if row == 10 and kind != 2:
        profile = ((-0.642, 0.655), (0.097, 1.0), (0.641, broad + 0.056), (0.906, 0.289))
    rings = []
    for t, w in profile:
        ring = []
        for j in range(n):
            a = tau * j / n + phase
            lobe = cos(3.0 * a - phase + t * 0.23)
            s = w * r * (1.0 + (0.067 if kind == 1 else 0.039) * lobe)
            ring.append((tilt * r * t + s * cos(a), s * sin(a) * 0.943, h * (t + 0.043 * lobe * t)))
        rings.append(ring)
    p.loft(rings, material)
    if sprig:
        q = p.moved(tilt * r, 0.0, 0.827 * h, yaw=phase * 57.29578)
        stem = p.leaf if kind != 2 else p.timber
        q.beam((0.0, 0.0, 0.0), (0.024, -0.007, 0.427 * h), 0.015, stem, 0.012)
        for j in range(2 if row == 1 else 1):
            # A folded sepal. The underside is a real return, not a card.
            b = q.moved(0.024 * 0.32, -0.007 * 0.32, yaw=59.0 * j + 29.0 * cos(phase))
            tip = (0.057 + 0.024 * cos(phase), 0.017, 0.414 * h)
            left = (0.032, 0.026, 0.324 * h)
            right = (0.037, -0.017, 0.256 * h)
            edge = (0.0, 0.0, 0.427 * h * 0.32)
            high = (0.031, 0.002, 0.432 * h)
            low = (0.027, 0.002, 0.164 * h)
            border = (edge, right, tip, left)
            for i in range(4):
                b.face((high, border[i - 1], border[i]), p.leaf)
                b.face((low, border[i], border[i - 1]), p.leaf)


def basket(p, r, kind, index, *, filled=True):
    """Compressed-pulp basket, fruit pyramids and a few tied lid bands."""
    dye = (p.orange, BERRY, p.leaf, p.blue, AWNING)[kind]
    cover = (p.timber, CLAY, p.timber, JADE, TILE)[kind]
    n = 12 if r > 0.244 else 9
    revolved(p, [(-0.014, 0.742 * r), (0.089 * r, 0.858 * r), (0.58 * r, r), (0.66 * r, 0.995 * r)], cover, n)
    for h, s in ((0.552, p.brass), (0.668, p.timber)):
        loop(p, r, h * r, 0.092 * r, 0.091 * r, s, n)
    # Two woven grips engage the lip, below the level of neighbouring stock.
    for side in (0.0, 180.0):
        q = p.moved(yaw=side + 9.0 * cos(index))
        lugs = [
            (r * u, -r * v, r * z)
            for u, v, z in (
                (-0.337, 0.863, 0.519),
                (-0.261, 1.051, 0.332),
                (0.241, 1.058, 0.316),
                (0.332, 0.867, 0.512),
            )
        ]
        tube(q, lugs, 0.054 * r, p.timber if kind else CLAY, 6)
    if not filled:
        p.drum(0, 0, 0.691 * r, 0.944 * r, 0.944 * r, 0.121 * r, AWNING, n)
        p.box(0, 0, 0.753 * r, 0.126 * r, 1.948 * r, 0.073 * r, p.timber)
        return
    # A solid bed under the loose top layer lets the filled basket move
    # without exposing an empty hollow below the produce at shallow angles.
    revolved(
        p,
        [(0.545 * r, 0.896 * r), (0.688 * r, 0.894 * r), (0.809 * r, 0.312 * r), (0.923 * r, 0.079 * r)],
        dye,
        n,
    )
    rng = Random(14921 + index * 41 + kind * 67)
    phase = rng.random() * tau
    h = (0.269, 0.201, 0.363, 0.278, 0.174)[kind]
    for size, rad, z, n in ((0.225, 0.732, 0.759, 10), (0.244, 0.352, 0.863, 5), (0.24, 0.0, 1.049, 1)):
        for i in range(n):
            a = phase + tau * i / n
            jitter = rad + rng.uniform(-0.041, 0.042)
            x = r * jitter * cos(a)
            y = r * jitter * sin(a)
            bottom = r * (z + rng.uniform(-0.042, 0.038))
            extent = r * (size + rng.uniform(-0.019, 0.024))
            f = r * h * rng.uniform(0.896, 1.113)
            fruit = dye if rng.random() > 0.075 else CLAY
            q = turn(p, x, y, bottom, 14.7 * sin(i + phase) + 1.6)
            produce(q, kind, fruit, extent, f, a + i * 0.317, n, n == 1 or rng.random() < 0.18)


def can(p, r, h, body, stamp=None):
    revolved(
        p,
        [
            (-0.012, 0.826 * r),
            (0.39 * h, r),
            (0.743 * h, 0.912 * r),
            (0.852 * h, 0.59 * r),
            (0.915 * h, 0.59 * r),
        ],
        body,
        9,
    )
    p.drum(0.0, 0.0, 0.94 * h, 0.665 * r, 0.665 * r, 0.153 * h, p.brass if stamp is None else stamp, 9)
    if stamp is not None:
        p.drum(0.0, 0.0, 0.474 * h, 1.038 * r, 1.038 * r, 0.181 * h, stamp, 9)


def flagon(p, r, h, body=JADE):
    revolved(
        p,
        [
            (-0.009, 0.865 * r),
            (0.597 * h, r),
            (0.701 * h, 0.853 * r),
            (0.819 * h, 0.382 * r),
            (0.977 * h, 0.349 * r),
        ],
        body,
        9,
    )
    p.drum(0.0, 0.0, 0.975 * h, 0.512 * r, 0.512 * r, 0.098 * h, p.brass, 9)
    loop(p, 0.96 * r, 0.46 * h, 0.127 * r, 0.224 * h, AWNING, 9)


def mug(p, r, h, body=WHITE):
    revolved(p, [(-0.008, 0.75 * r), (0.14 * h, 0.84 * r), (0.891 * h, r), (0.95 * h, 0.97 * r)], body, 10)
    p.drum(0, 0, 0.955 * h, 0.917 * r, 0.917 * r, 0.038 * h, p.timber, 10)
    loop(p, r, 0.976 * h, 0.147 * r, 0.142 * h, p.brass, 10)
    tube(
        p,
        [
            (r * 0.691, 0.0, h * 0.243),
            (r * 1.329, 0, h * 0.31),
            (r * 1.363, 0, h * 0.757),
            (r * 0.791, 0, h * 0.792),
        ],
        0.121 * r,
        body,
        5,
    )


def locker(p, width, h, slot, count=2):
    """Lipped drawer faces and side latches recessed under a counter."""
    step = h / count
    for k in range(count):
        z = (k + 0.5) * step
        panel(p, 0.0, 0.0, z, width, step - 0.032, 0.072, slot, 0.031)
        grip = min(0.282, 0.521 * width)
        panel(p, 0.0, -0.044, z + 0.022, grip + 0.038, 0.074, 0.039, p.black, 0.017)
        p.box(0.0, -0.071, z + 0.041, grip, 0.047, 0.044, p.brass, False, 0.008)
        p.box(0.0, -0.038, k * step + 0.05, width - 0.085, 0.018, 0.021, p.slate)
        if count == 1:
            p.box(0.0, -0.041, z + 0.122, width - 0.094, 0.019, 0.019, p.timber)


def table(p, w, d, h, body, cap, r=0.147):
    """Rolled front with a kick recess and a continuous metal crash rail."""
    rr = min(r, d * 0.381)
    p.box(0.0, 0.0, 0.088, w - 0.198, d - 0.167, 0.154, TILE, False, rr)
    p.loft(
        [
            rect(0.0, 0.0, z, w - t, d - t, rr, 2)
            for z, t in ((0.12, 0.207), (0.217, 0.137), (h - 0.159, 0.137), (h - 0.079, 0.086))
        ],
        body,
    )
    p.box(0.0, 0.0, h - 0.116, w - 0.024, d - 0.031, 0.064, p.brass, False, rr, 3)
    deck(p, 0.0, 0.0, h - 0.107, w, d, 0.107, cap, rr, 0.021, 3)
    p.box(0.0, 0.0, h * 0.5, w - 0.016, d - 0.014, h, -1, True, rr)


def lampwork(p, h, r=0.172, accent=HONEY):
    """Fused lens in a ribbed pressure bottle. Top is the hanging point."""
    z = -h + r * 0.659
    p.beam((0.0, 0.0, 0.024), (0.0, 0.0, z + r * 0.849), 0.036, p.black, n=5)
    q = p.moved(z=z)
    revolved(
        q,
        [
            (-0.606 * r, 0.399 * r),
            (-0.512 * r, 0.757 * r),
            (0.108 * r, r),
            (0.605 * r, 0.767 * r),
            (0.718 * r, 0.458 * r),
        ],
        accent,
        9,
    )
    q.drum(0.0, 0.0, 0.75 * r, 0.584 * r, 0.584 * r, 0.281 * r, p.slate, 9)
    q.drum(0.0, 0.0, -0.591 * r, 0.608 * r, 0.608 * r, 0.176 * r, p.brass, 9)
    loop(q, 0.972 * r, 0.058 * r, 0.131 * r, 0.172 * r, p.bronze, 12)
    for a in (0.0, 120.0, 240.0):
        g = radial(q, 0.0, 0.0, a)
        g.beam((0.0, -0.937 * r, 0.091 * r), (0.0, -0.476 * r, 0.726 * r), 0.022, p.brass)


def coil(p, r, h, n, slot):
    """A bent copper cooling coil, ending on the post directly behind."""
    samples = n * 16
    return tube(
        p,
        [(r * cos(tau * j / 16.0), r * sin(tau * j / 16.0), h * j / samples) for j in range(samples + 1)],
        0.052,
        slot,
        7,
    )


def flywheel(p, r, lit=False):
    """Stainless rim around a pocketed hand-wheel, in its own XY plane."""
    loop(p, r, 0.0, 0.143 * r, 0.216 * r, p.bronze, 20)
    loop(p, 0.937 * r, 0.08 * r, 0.113 * r, 0.091 * r, p.steel if not lit else TEAL, 20)
    p.drum(0.0, 0.0, 0.0, 0.307 * r, 0.307 * r, 0.45 * r, p.black, 10)
    p.drum(0.0, 0.0, 0.228 * r, 0.226 * r, 0.226 * r, 0.183 * r, p.brass, 9)
    for j in range(6):
        a = radial(p, 0.0, 0.0, j * 60.0)
        a.beam((-0.183 * r, -0.976 * r, 0.0), (0.0, -0.2 * r, 0.054 * r), 0.163 * r, p.slate, 0.136 * r)
    p.drum(0.0, 0.977 * r, 0.193 * r, 0.101 * r, 0.101 * r, 0.43 * r, CLAY, 8)


def gauge(p, r, slot, needle=24.0):
    """Bimetal readout along local Z, with stamped dial and counterweight."""
    p.drum(0.0, 0.0, 0.0, r, r, 0.469 * r, p.black, 18)
    p.drum(0.0, 0.0, 0.245 * r, r * 0.889, r * 0.889, 0.101 * r, WHITE, 18)
    loop(p, r * 0.905, 0.314 * r, 0.198 * r, 0.185 * r, p.brass, 18)
    for j in range(-3, 4):
        g = radial(p, 0.0, 0.0, 90.0 + j * 25.0, r * 0.689, r * 0.299)
        g.box(0.0, 0.0, 0.013 * r, 0.092 * r, 0.203 * r, 0.046 * r, BERRY if j == -3 else TILE)
    p.moved(yaw=needle).box(0.0, 0.188 * r, 0.337 * r, 0.097 * r, 0.844 * r, 0.052 * r, BERRY)
    p.drum(0.0, 0.0, 0.331 * r, 0.169 * r, 0.169 * r, 0.151 * r, p.black, 9)
    p.box(0.0, -0.407 * r, 0.318 * r, 0.452 * r, 0.121 * r, 0.076 * r, slot)
    loop(p, r * 0.883, -0.23 * r, 0.144 * r, 0.118 * r, p.steel, 14)
    p.drum(0.0, 0.0, -0.244 * r, 0.599 * r, 0.599 * r, 0.082 * r, TILE, 12)


def bunch(p, n, tone, tie, seed_num):
    """An air-drying string of bright spice pods, gathered by its stalks."""
    rng = Random(71191 + seed_num * 538)
    z = -tie
    p.beam((0.0, 0.0, 0.024), (0.0, 0.0, z - 0.019), 0.023, p.timber, n=5)
    for j in range(n):
        x = rng.uniform(-0.033, 0.033)
        y = rng.uniform(-0.033, 0.033)
        g = p.moved(x, y, z, yaw=j * 138.8)
        h = rng.uniform(0.196, 0.268)
        g.loft(
            [
                oval(0.0, b, a, r, r * 0.876, 9)
                for a, b, r in (
                    (-h, 0.119, 0.012),
                    (-h * 0.679, 0.118, 0.036),
                    (-h * 0.314, 0.081, 0.047),
                    (-0.045, 0.025, 0.036),
                )
            ],
            tone if j % 5 else CLAY,
        )
        stem = turn(g, 0.0, 0.031, -0.031, 16.0 + 9.0 * sin(j * 1.863))
        stem.box(0.0, 0.0, 0.0, 0.042, 0.092, 0.058, p.leaf, False, 0.011)
        z -= rng.uniform(0.032, 0.053)
    p.drum(0.0, 0.0, -tie - 0.129, 0.043, 0.043, 0.38, p.timber, 8)
