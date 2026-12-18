"""Counter and return furniture. Brass wash cups, carrier cases, tide
baskets and a trainee's grafting stand share a covered public lane."""

from __future__ import annotations

from math import sin, cos
from random import Random
from ..nightlane.metal import cubic, radial
from .tenter import carton
from .kitchen import cup, kettle, oil, rollcloth, pickling_jar, supper, TRAYS
from .nursery import bunch, wicker, frond
from .spanners import ticket


def jug(p, h, body):
    r = 0.263 * h
    p.lathe(
        [
            (-0.006, 0.717 * r),
            (0.066 * h, 0.835 * r),
            (0.387 * h, 0.986 * r),
            (0.542 * h, r),
            (0.708 * h, 0.856 * r),
            (0.815 * h, 0.542 * r),
            (0.934 * h, 0.551 * r),
            (0.971 * h, 0.643 * r),
        ],
        body,
        14,
    )
    p.ring(0.0, 0.0, 0.347 * h, r * 1.028, r * 1.028, r * 0.267, h * 0.073, p.brass, 15)
    p.ring(0.0, 0.0, 0.829 * h, r * 0.647, r * 0.647, r * 0.169, h * 0.066, p.brass, 15)
    p.drum(0.0, 0.0, 0.957 * h, 0.707 * r, 0.707 * r, 0.053 * h, p.brass, 15)
    p.drum(0.0, 0.0, 0.981 * h, 0.439 * r, 0.439 * r, 0.082 * h, p.timber, 11)
    p.cable(
        cubic(
            (r * 0.911, 0.0, h * 0.436),
            (r * 1.578, 0.0, h * 0.498),
            (r * 1.61, 0.0, h * 0.951),
            (r * 0.58, 0.0, h * 0.812),
            8,
        ),
        0.028,
        p.brass,
        7,
    )
    p.beam((-r * 0.846, 0.0, 0.294 * h), (-r * 0.436, 0.0, 0.826 * h), 0.028, p.linen, n=6)


def taps(m):
    """Washing cups and bottle sling under the refill head."""
    for i, x in enumerate((-0.531, 0.513)):
        p = m.moved(x, 0.271, 0.711)
        if i == 0:
            p.box(0.0, 0.0, 0.022, 0.321, 0.317, 0.051, m.woodgrain, cut=0.019)
            for j in range(4):
                q = p.moved(-0.063 + 0.135 * (j % 2), -0.084 + 0.147 * (j // 2), 0.046, yaw=j * 19.0)
                cup(q, 0.059, 0.111, m.indigo if j == 3 else m.enamel)
            p.box(-0.003, 0.0, 0.187, 0.019, 0.051, 0.296, m.brass, cut=0.006)
            p.box(0.0, 0.0, 0.293, 0.031, 0.232, 0.046, m.woodgrain, cut=0.014)
        else:
            jug(p.moved(yaw=-139.0), 0.414, m.indigo)
    p = m.moved(-1.332, -0.049, 0.437)
    for x in (-0.122, 0.122):
        p.beam((x, 0.194, -0.191), (x, -0.121, 0.009), 0.021, m.brass, n=6)
    p.box(0.0, 0.0, 0.012, 0.448, 0.399, 0.037, m.woodgrain, cut=0.018)
    jug(p.moved(z=0.029, yaw=-13.0), 0.552, m.enamel)
    # A hollow ring of heavy straps on the closed left return.
    q = m.elevation(-1.381, 0.321, 2.177)
    q.beam((0.0, 0.0, 0.0), (-0.178, 0.0, 0.0), 0.026, m.woodgrain, n=6)
    q.beam((-0.168, 0.0, -0.657), (-0.171, 0.0, 0.046), 0.039, m.woodgrain, n=6)
    for j in range(3):
        v = q.moved(-0.127 + 0.014 * j, -0.316, 0.017 * j, yaw=j * 4 - 8.0)
        v.cable(radial(43.0, 403.0, 0.091, 22, ry=0.312), 0.023, m.brass if j == 1 else m.indigo, 6, False)
    q.box(-0.136, 0.0, 0.033, 0.086, 0.104, 0.091, m.timber, cut=0.017)


def brothware(m):
    """Night order. The second setting is deliberately cleared."""
    for i, (x, yaw) in enumerate(TRAYS):
        p = m.moved(x, 0.981, 1.077, yaw=yaw)
        a = p.moved(-0.058, 0.0, 0.02)
        a.ring(0.0, 0.0, 0.066, 0.137, 0.137, 0.016, 0.011, m.wine, 16)
        if i != 1:
            supper(a.moved(z=0.10085), 9 - i)
        b = p.moved(0.151, 0.047, 0.02)
        b.drum(0.0, 0.0, 0.079, 0.047, 0.047, 0.008, m.woodgrain, 11)
        b.ring(0.0, 0.0, 0.083, 0.051, 0.051, 0.007, 0.007, m.brass, 14)
    p = m.moved(1.479, 0.96, 1.075, yaw=7.0)
    kettle(p, 0.118)
    cup(m.moved(1.266, 1.093, 1.075), 0.064, 0.099, m.indigo)
    for i, x in enumerate((1.346, 1.62)):
        pickling_jar(
            m.moved(x, 1.41, 1.074, yaw=-13 + i * 23.0),
            0.124,
            0.248 + 0.053 * i,
            m.wine if i else m.indigo,
            m.linen,
        )
    q = m.moved(0.279, 0.985, 1.074, yaw=-8.0)
    q.box(0.0, 0.0, 0.011, 0.364, 0.263, 0.031, m.timber, cut=0.021)
    oil(q.moved(-0.099, 0.019, 0.024), 0.062, 0.201, m.wine, m.linen)
    oil(q.moved(0.027, 0.044, 0.024), 0.064, 0.241, m.indigo, m.linen)
    oil(q.moved(0.094, -0.061, 0.024), 0.048, 0.166, m.wine, m.linen)
    # Order tickets clipped to a real stainless pendant rail.
    p = m.elevation(1.355, 0.24, 2.61)
    for x in (-0.431, 0.426):
        p.beam((x, 0.512, -0.13), (x, 0.0, 0.0), 0.019, m.steel, n=6)
    p.box(0.0, 0.0, 0.0, 1.113, 0.047, 0.031, m.woodgrain, cut=0.014)
    for i, x in enumerate((-0.47, -0.128, 0.076, 0.243)):
        a = p.moved(x, -0.119, 0.026, yaw=(-8, 4, -5, 8)[i])
        a.box(0.0, 0.0, 0.0, 0.13, 0.224, 0.011, m.linen, cut=0.004)
        a.box(0.0, 0.097, 0.0, 0.042, 0.061, 0.038, m.brass, cut=0.009)
        a.box(-0.017, 0.056, 0.006, 0.071, 0.013, 0.004, m.wine)
        for j in range(i % 3 + 2):
            a.box(-0.016 + 0.023 * j, 0.0, 0.006, 0.008, 0.052, 0.005, m.woodgrain)


def flour(q, rng):
    for i in range(7):
        p = q.moved(
            (0.136 if i < 4 else 0.061) * cos(i * 1.6),
            (0.089 if i < 4 else 0.041) * sin(i * 1.6),
            0.014 if i < 4 else 0.036,
        )
        p.lathe([(-0.054, 0.031), (-0.011, 0.063), (0.034, 0.054), (0.058, 0.033)], p.orange, 8)


def seafood(m):
    """Catch unloaded, iced and weighed. This is a cold counter."""
    for i in (0, 2, 3, 4):
        p = m.moved(-2.092 + i * 1.022, 0.817, 1.851)
        if i in (0, 4):
            flour(p, Random(i))
        elif i == 2:
            for x in (-0.131, 0.111):
                pickling_jar(p.moved(x, 0.0, 0.0, yaw=27 * x), 0.103, 0.218, m.wine, m.linen)
        else:
            q = p.moved(yaw=2.0)
            carton(q, 0.411, 0.291, 0.142, q.hide)
    q = m.elevation(-2.232, 0.039, 2.428)
    q.box(0.0, 0.0, -0.044, 0.669, 0.074, 0.129, q.graphite, cut=0.024)
    for j in range(3):
        p = q.moved(-0.198 + 0.191 * j, 0.0, 0.011)
        sag = (0.641, 0.878, 0.516)[j]
        p.beam((0.0, 0.0, 0.0), (0.0, -sag, 0.0), 0.016, p.woodgrain, n=6)
        for i in range(4):
            h = -0.026 - 0.119 * i - 0.034 * j
            b = p.moved(0.0, h, 0.0)
            b.drum(0.0, 0.0, 0.0, 0.045, 0.052, 0.067, p.linen if j == 1 else p.orange, 10)
            b.ring(0.0, 0.0, 0.038, 0.039, 0.041, 0.013, 0.016, p.red, 9)
        a = p.moved(0.0, -sag, 0.0, yaw=7.0 - j * 12)
        a.ring(0.0, 0.0, 0.011, 0.081, 0.075, 0.016, 0.023, m.brass, 14)
        a.beam((0.0, 0.117, 0.0), (0.0, -0.064, 0.0), 0.02, m.brass, n=6)
    # Tangled spools of line and an open tally sheet on the outboard shelf.
    p = m.moved(2.085, -0.014, 0.694)
    p.box(0.0, 0.0, 0.0, 1.033, 0.359, 0.052, p.woodgrain, cut=0.027)
    for x in (-0.402, 0.41):
        p.beam((x, 0.19, -0.271), (x, -0.112, 0.0), 0.039, p.graphite, n=6)
    for j in range(3):
        a = p.moved(-0.358 + 0.162 * j, 0.0, 0.029)
        h = 0.119 + 0.029 * j
        a.drum(0.0, 0.0, 0.5 * h, 0.059, 0.059, h + 0.012, m.linen, 12)
        for z in (0.0, h):
            a.drum(0.0, 0.0, z, 0.076, 0.076, 0.014, m.orange, 12)
            a.drum(0.0, 0.0, z, 0.039, 0.039, 0.031, m.graphite, 9)
    ticket(p.moved(0.277, -0.024, 0.026, yaw=-14.0), p.red)


def harvest(m):
    """Along-market propagation stand: a trellis, shade fruit, small
    sale plants and nursery stock waiting to be collected."""
    rng = Random(740)
    box = m.moved(1.65, -0.047, 0.416)
    box.box(0.0, 0.153, 0.0, 1.991, 0.44, 0.051, m.woodgrain, cut=0.023)
    for x in (-0.783, 0.0, 0.737):
        box.beam((x, 0.332, -0.246), (x, -0.02, 0.0), 0.044, m.timber, n=6)
    for j, x in enumerate((-0.768, -0.413, 0.217, 0.621)):
        p = box.moved(x, 0.088, 0.023, yaw=-19.0 + j * 17.0)
        wicker(p, 0.133, 0.173)
        bunch(p.moved(z=0.157), 0.153 + 0.048 * (j % 2), rng, 10, flowering=j == 1)
    p = box.moved(-0.087, 0.029, 0.02, yaw=-4.0)
    p.box(0.0, 0.0, 0.046, 0.229, 0.166, 0.108, p.timber, cut=0.011)
    rollcloth(p.moved(z=0.097), 0.197, 0.131, p.indigo)
    # A stepped lattice strung between anchors in the soil bed.
    for x, z in ((0.839, 1.343), (2.49, 1.511)):
        m.beam((x, 0.323, 0.626), (x, 0.338, z), 0.021, m.timber, n=7)
        m.drum(x, 0.338, z, 0.03, 0.03, 0.061, m.brass, 8)
    for j in range(2):
        left = 1.302 - 0.319 * j
        v = 1.475 - 0.309 * j
        p = cubic(
            (0.839, 0.342, left), (1.417, 0.381, left - 0.12), (1.773, 0.34, v - 0.09), (2.49, 0.331, v), 17
        )
        m.cable(p, 0.017, m.woodgrain, 6)
        for i in range(1, 17):
            if (i + j) % 5 == 3:
                continue
            q = m.moved(*p[i], yaw=i * 113 + j * 19.0)
            frond(q, 0.139, 0.068, 0.123, 0.031, m.leaf if i % 3 else m.sage, 0.056)
            if i % 4 == 1:
                q.beam((0.0, 0.0, 0.0), (0.027, -0.027, -0.068), 0.009, m.leaf, n=5)
                q.moved(0.027, -0.027, -0.065).lathe(
                    [(-0.075, 0.018), (-0.046, 0.049), (-0.016, 0.046), (0.0, 0.013)], m.orange, 9
                )
    p = m.moved(-2.18, 0.318, 0.607)
    p.box(0.0, -0.023, 0.0, 0.768, 0.344, 0.052, m.timber, cut=0.02)
    for x in (-0.218, 0.243):
        p.beam((x, 0.123, -0.266), (x, -0.089, 0.0), 0.022, p.brass, n=6)
    for i in range(3):
        q = p.moved(-0.221 + i * 0.222, -0.042, 0.024, yaw=21.0 - 17.0 * i)
        pickling_jar(q, 0.091, 0.197 + i * 0.021, m.indigo, m.linen)


def courier(m):
    """Dispatch left to collect. Keeps mailbox faces and scale visible."""
    p = m.moved(-0.947, -0.046, 0.233)
    p.box(0.0, 0.111, 0.0, 1.172, 0.529, 0.067, m.woodgrain, cut=0.022)
    for x in (-0.437, 0.449):
        p.beam((x, 0.227, -0.146), (x, -0.076, 0.021), 0.041, m.graphite, n=6)
    for i, (x, w, h, shade) in enumerate(
        ((-0.312, 0.514, 0.27, m.hide), (0.108, 0.226, 0.416, m.woodgrain), (0.404, 0.31, 0.221, m.timber))
    ):
        a = p.moved(x, 0.037, 0.033, yaw=-7.0 + i * 6.0)
        carton(a, w, 0.27, h, shade)
        if i == 2:
            carton(a.moved(z=h - 0.004, yaw=18.0), w * 0.75, 0.24, 0.123, m.linen)
    ticket(m.moved(0.011, 0.066, 1.065, yaw=18.0), m.red)
    # The courier's soft bag is hitched onto a visible side hook.
    q = m.elevation(1.44, -0.056, 1.183)
    q.beam((0.0, 0.0, -0.317), (0.0, 0.0, 0.063), 0.033, m.graphite, n=6)
    q.drum(0.0, 0.0, 0.071, 0.036, 0.036, 0.044, m.timber, 9)
    a = q.moved(-0.061, -0.558, 0.026, yaw=-11.0)
    a.plate(0.414, 0.416, 0.093, m.hide, 0.074)
    a.moved(y=0.103, z=0.078).plate(0.451, 0.242, 0.031, m.timber, 0.033)
    a.box(0.0, -0.032, 0.111, 0.047, 0.139, 0.024, m.graphite, cut=0.009)
    for x in (-0.143, 0.143):
        a.beam((x, 0.174, 0.041), (0.0, 0.568, 0.026), 0.018, m.woodgrain, n=6)
    q.beam((0.0, 0.0, 0.055), (0.044, 0.011, 0.055), 0.021, m.woodgrain, n=6)
