"""Low navigation lanterns for corners, cargo streets and garden overlooks."""

from __future__ import annotations

from math import cos, sin, tau

import numpy as np

from ....nightlane.metal import cubic
from .hardware import shoe, shell, pin, service_patch


def base(m, f):
    shoe(m, f, 0.0, wide=True)
    m.lathe(
        [(0.048, 0.101), (0.101, 0.143), (0.154, 0.149), (0.223, 0.117), (0.31, 0.1), (0.412, 0.093)],
        f.center,
        20,
    )
    for z, r in ((0.154, 0.153), (0.178, 0.142), (0.354, 0.108)):
        m.ring(0, 0, z, r, r, 0.016, 0.018, f.trim, 20)
    for i in range(8):
        m.moved(yaw=i * 45.0).beam((0.125, 0, 0.214), (0.101, 0, 0.319), 0.024, f.shell, 0.042)
    m.ring(0, 0, 0.384, 0.103, 0.103, 0.015, 0.021, f.light, 20)
    m.drum(0, 0, 0.224, 0.135, 0.135, 0.356, -1, 10, True)


def pearl(m, f):
    # Sweeping porcelain spines cup a pendant. One stops at the equator.
    for side, z in ((-1.0, 2.021), (1.0, 1.636)):
        path = cubic(
            (0.032 * side, 0, 0.389),
            (0.012 * side, 0, 0.794),
            (0.458 * side, 0, 1.543),
            (0.083 * side, 0, z),
            17,
        )
        shell(m, f, path, 0.138, 0.076 + 0.06 * np.sin(np.linspace(0, np.pi, 18)))
        m.beam((0.05 * side, 0, 0.379), (0.221 * side, 0, 1.506), 0.113, -1, 0.108, True)
    p = m.moved(-0.071, 0, 2.011)
    p.box(0.038, 0, 0.0, 0.173, 0.151, 0.075, f.trim, cut=0.036)
    m.beam((0, 0, 2.0), (0, 0, 1.796), 0.047, f.trim, n=8)
    m.lathe([(1.547, 0.013), (1.618, 0.073), (1.731, 0.085), (1.805, 0.032)], m.lit, 16)
    m.lathe([(1.745, 0.097), (1.809, 0.067), (1.873, 0.033)], f.trim, 16)
    m.ring(0, 0, 1.73, 0.099, 0.099, 0.021, 0.025, f.center, 16)
    for i in range(5):
        t = i * tau / 5.0
        m.beam(
            (0.079 * cos(t), 0.079 * sin(t), 1.753),
            (0.013 * cos(t), 0.013 * sin(t), 1.539),
            0.012,
            f.trim,
            n=6,
        )
    # Rounded collision envelope follows the luminous crown.
    m.solid(-0.04, 0, 1.754, 0.392, 0.132, 0.551, cut=0.043)


def wharf(m, f):
    # A cage protects the upper sodium lens. A replaced cover and feeder
    # cable are visible below the scratched yoke.
    m.lathe(
        [
            (0.389, 0.116),
            (0.52, 0.136),
            (0.582, 0.105),
            (1.038, 0.105),
            (1.114, 0.179),
            (1.238, 0.184),
            (1.276, 0.154),
        ],
        f.shell,
        16,
    )
    for i in range(8):
        p = m.moved(yaw=i * 45.0)
        p.box(0.108, 0, 0.831, 0.042, 0.057, 0.44, f.center, cut=0.009)
        p.box(0.132, 0, 0.813, 0.011, 0.025, 0.302, m.oxide)
    m.lathe([(1.263, 0.131), (1.296, 0.155), (1.522, 0.147), (1.579, 0.109)], f.light, 20)
    for z, r in (
        (0.483, 0.141),
        (0.532, 0.137),
        (1.061, 0.142),
        (1.169, 0.199),
        (1.261, 0.207),
        (1.343, 0.192),
        (1.449, 0.192),
        (1.542, 0.202),
    ):
        m.ring(0, 0, z, r, r, 0.034, 0.024, f.center if z > 1.2 else f.trim, 20)
    for i in range(8):
        p = m.moved(yaw=i * 45.0)
        p.beam((0.177, 0, 1.203), (0.182, 0, 1.581), 0.021, m.graphite, n=6)
        p.drum(0.179, 0, 1.617, 0.014, 0.014, 0.018, f.trim, 6)
    m.lathe([(1.532, 0.195), (1.578, 0.211), (1.609, 0.197), (1.64, 0.122), (1.661, 0.058)], f.shell, 20)
    m.ring(0, 0, 1.581, 0.214, 0.214, 0.022, 0.011, m.steel, 20)
    m.beam((-0.107, 0.014, 0.554), (-0.204, 0.014, 0.554), 0.069, m.steel, n=10)
    m.beam((-0.107, 0.014, 1.086), (-0.204, 0.014, 1.086), 0.069, m.steel, n=10)
    m.cable(
        cubic(
            (-0.188, 0.014, 0.554), (-0.314, -0.053, 0.59), (-0.267, -0.053, 1.04), (-0.188, 0.014, 1.086), 11
        ),
        0.036,
        m.black,
        8,
    )
    service_patch(m.elevation(0, -0.173, 1.192), f, 0.231)
    m.drum(0, 0, 0.752, 0.133, 0.133, 0.761, -1, 10, True)
    m.drum(0, 0, 1.359, 0.202, 0.202, 0.58, -1, 12, True)


def dusk(m, f):
    # Offset brushed-metal orbits on a curved load return. Each orbit
    # reaches the spine, a yoke, or the central clearance drum.
    path = cubic((-0.011, 0, 0.336), (-0.047, 0, 0.692), (-0.387, 0, 0.921), (-0.314, 0, 1.589), 14)
    shell(m, f, path, 0.145, np.linspace(0.119, 0.075, 15))
    m.beam((-0.016, 0, 0.381), (-0.284, 0, 1.203), 0.125, -1, 0.13, True)
    m.solid(0.064, 0, 1.476, 0.74, 0.171, 1.064, cut=0.082)
    fwd = m.elevation(0.066, 0, 1.489)
    for i in range(3):
        x, y = 0.419 - i * 0.108, 0.547 - i * 0.126
        q = fwd.moved(x=0.021 * i, y=0.016 * i, yaw=17.0 - 19.0 * i)
        q.ring(0, 0, 0, x, y, 0.045, 0.117, f.center if i != 1 else f.trim, 34)
        for side in (-1.0, 1.0):
            q.ring(0, 0, 0.059 * side, x - 0.012, y - 0.012, 0.015, 0.012, f.light if i != 1 else m.arc, 34)
    for a in (0.63, 2.778, 4.772):
        fwd.beam(
            (0.072 * cos(a), 0.07 * sin(a), 0), (0.417 * cos(a), 0.535 * sin(a), 0), 0.029, f.trim, 0.072
        )
    for yaw in (0.0, 180.0):
        p = m.moved(0.066, 0, 1.489, yaw).elevation()
        p.drum(0, 0, 0.031, 0.128, 0.128, 0.083, m.graphite, 20)
        p.ring(0, 0, 0.069, 0.128, 0.128, 0.018, 0.029, f.trim, 20)
        p.drum(0, 0, 0.081, 0.087, 0.087, 0.027, m.arc, 20)
        pin(p.moved(z=0.086), f, 0.056)


def garden(m, f):
    # Two fruit lamps sheltered by upturned leaf-like standing seams.
    for side, z in ((-1, 1.696), (1, 1.332)):
        x = 0.253 * side
        path = cubic(
            (0.021 * side, 0, 0.37),
            (0.026 * side, 0.01, 0.789),
            (x * 1.17, 0, z - 0.55),
            (x, 0, z - 0.26),
            10,
        )
        shell(m, f, path, 0.084, np.linspace(0.083, 0.051, 11), light=False)
        m.beam((0, 0, 0.359), (x, 0, z - 0.21), 0.116, -1, 0.096, True)
        p = m.moved(x, 0, z)
        p.lathe(
            [(-0.293, 0.024), (-0.216, 0.095), (-0.106, 0.125), (0.063, 0.097), (0.218, 0.011)], m.honey, 20
        )
        p.lathe([(-0.319, 0.054), (-0.261, 0.095), (-0.188, 0.127), (-0.147, 0.132)], f.center, 20)
        p.ring(0, 0, -0.155, 0.138, 0.138, 0.016, 0.026, f.trim, 20)
        for i in range(5):
            q = p.moved(yaw=i * 72.0)
            path = cubic((0.094, 0, -0.244), (0.19, 0, -0.059), (0.177, 0, 0.109), (0.024, 0, 0.191), 9)
            shell(q, f, path, 0.038, 0.032 + 0.022 * np.sin(np.linspace(0, np.pi, 10)), light=(i % 2 == 0))
        p.drum(0, 0, -0.043, 0.151, 0.151, 0.452, -1, 10, True)


def beacon(m, f):
    base(m, f)
    {"pearl": pearl, "garden": garden, "wharf": wharf, "dusk": dusk}[f.kind](m, f)
