"""Refit the existing stepped pilot landing. Local zero is its old walking floor.

The four faces of the slab, the last riser and the chamfer at the quay
are measured separately. Only a thin wearing surface covers the old floor.
The base stair, tread collision, jetty and its approach remain in place.
"""

from __future__ import annotations

import math
import numpy as np

from .layout import jetty
from . import tackle
from .metal import bend, shell, flank, plate, pin, CONCRETE, GRATE, PILE

DECK = 1.0


def dims():
    q = jetty()
    drop = q.mid[2] - DECK
    run = 6.5 * math.hypot(*q.q["inward_n"])
    steps = math.ceil(drop / 0.18)
    if steps != 16:
        raise ValueError("Pilot stair changed")
    return run, float(drop), steps


def treads(m):
    """Drainable metal nosings with the two existing tactile inserts left visible."""
    run, drop, n = dims()
    step = run / n
    for j in range(n):
        # Tread k in the old spline was built bottom to top, so place
        # the new lip on its lower edge (toward the waiting launch).
        height = drop * (j + 0.5) / n
        y = -run + step * j
        m.box(0.0, y + 0.065, height + 0.002, 4.368, 0.113, 0.018, m.graphite, cut=0.034)
        m.box(0.0, y + 0.132, height + 0.004, 4.366, 0.029, 0.016, m.brass)
        m.box(0.0, y - 0.005, height - 0.017, 4.358, 0.019, 0.038, m.steel)
        if j not in (0, n - 1):
            m.box(0.0, y + step * 0.683, height + 0.004, 4.35, 0.235, 0.012, GRATE)
        for sign in (-1.0, 1.0):
            m.box(sign * 2.077, y + 0.065, height + 0.012, 0.189, 0.054, 0.006, m.lit, cut=0.015)


def inner_cheek(m):
    """One of two folded stair cheeks at the clear width of the original stair."""
    run, drop, n = dims()

    def h(d):
        return drop * (1.0 - d / run)

    d0, d1 = 0.305, 6.276
    side = m.section()

    def rail(a, b, h0, h1, x0, x1, mat, solid=False):
        pts = [(-b, h(b) + h0), (-a, h(a) + h0), (-a, h(a) + h1), (-b, h(b) + h1)]
        plate(side, pts, x0, x1, mat, solid)

    rail(0.23, 6.44, -0.383, 0.057, 2.158, 2.567, m.slate)
    rail(0.251, 6.285, -0.331, 0.127, 2.205, 2.562, -1, True)
    rail(0.236, 6.220, -0.271, -0.095, 2.511, 2.601, m.hull)
    rail(0.289, 6.165, -0.111, -0.073, 2.564, 2.624, m.bronze)
    # The heel of the folded stringer is below the inspection side.
    rail(0.317, 6.431, -0.608, -0.267, 1.966, 2.344, m.graphite)
    plate(side, [(-5.810, -0.222), (-4.785, -0.251), (-0.281, 1.725), (-0.309, 2.249)], 1.988, 2.181, m.bronze)
    for k in range(5):
        d = d0 + (d1 - d0) * k * 0.25
        q = m.moved(2.372, -d, h(d))
        q.box(0, 0, 0.441, 0.209, 0.138, 0.91, m.graphite, cut=0.023)
        q.box(0.105, 0.0, 0.378, 0.046, 0.113, 0.636, m.hull)
        q.box(0, 0, 0.874, 0.238, 0.187, 0.097, m.bronze, cut=0.022)
        q.box(0, 0, 0.146, 0.255, 0.226, 0.207, m.steel, cut=0.034)
        if k in (0, 4):
            q.box(0.121, 0.0, 0.613, 0.095, 0.205, 0.232, m.graphite, cut=0.015)
            q.box(0.172, 0.0, 0.624, 0.022, 0.136, 0.149, m.lit)
        else:
            pin(q.section(), 0, -0.162, 0.202, 0.077)
    start = [(2.372, -d, h(d) + 0.91) for d in (d0 - 0.063, d1 + 0.107)]
    bend(m, start, 0.165, 0.117, m.brass, cut=0.029, solid=True)
    rail(0.295, 6.305, 0.438, 0.519, 2.314, 2.437, m.steel)
    rail(0.30, 6.28, 0.142, 0.904, 2.279, 2.453, -1, True)
    # Socket joins the foot of the stair to the return on the jetty.
    m.box(2.443, -6.062, -0.37, 0.757, 0.515, 0.923, m.slate, cut=0.078)
    m.box(2.491, -5.841, -0.386, 0.61, 0.157, 0.671, m.graphite, cut=0.042)
    m.box(2.453, -5.745, -0.451, 0.527, 0.098, 0.154, m.bronze, cut=0.028)


def planks(m):
    """Plank heads and two bronze scuppers follow the edge of the old apron."""
    for sign in (-1.0, 1.0):
        m.box(sign * 3.182, -10.477, 0.0005, 0.388, 7.728, 0.027, m.graphite)
        m.box(sign * 2.907, -10.463, 0.0005, 0.129, 7.729, 0.022, GRATE)
        m.box(sign * 2.786, -10.46, 0.001, 0.043, 7.83, 0.027, m.brass)
        m.box(sign * 1.215, -10.49, 0.0, 0.062, 7.66, 0.024, m.steel)
    for i in range(23):
        y = -6.701 - i * 0.34
        for x, length in ((0.0, 2.308), (-2.016, 1.466), (2.016, 1.466)):
            m.box(x, y, 0.0005, length, 0.319, 0.021, m.timber)
    # Rounded cap of the launch end and the two toe paths.
    m.box(0, -14.437, 0.001, 6.742, 0.103, 0.029, m.bronze, cut=0.038)
    for x in (-2.18, 2.18):
        m.box(x, -14.437, 0.017, 0.351, 0.079, 0.007, m.lit)


def rubrail(m):
    """Steel hull, horizontal release beam and the lower storm cells."""
    # Shell overlaps the existing slab in depth. No added walking height.
    shell(
        m,
        [
            (0, -10.351, -10.36, 5.576, 6.636, 0.492),
            (0, -10.351, -3.92, 6.362, 7.426, 0.539),
            (0, -10.351, -2.066, 6.916, 8.43, 0.469),
            (0, -10.351, -0.706, 7.112, 8.767, 0.294),
            (0, -10.351, -0.312, 7.36, 8.702, 0.207),
            (0, -10.351, -0.115, 7.262, 8.567, 0.158),
        ],
        CONCRETE,
        True,
    )
    for layer, x, y, z, h, slot in [
        (0.117, 7.269, 8.644, -0.143, 0.238, m.steel),
        (0.173, 7.458, 8.812, -0.287, 0.211, m.graphite),
        (0.202, 7.503, 8.862, -0.322, 0.066, m.brass),
        (0.245, 7.341, 8.827, -0.477, 0.117, m.slate),
        (0.351, 7.249, 8.748, -0.771, 0.127, m.graphite),
    ]:
        m.box(0, -10.351, z, x, y, h, slot, cut=layer)
    # Low crossbite at the jetty nose.
    m.box(0.0, -14.727, -0.91, 5.955, 0.42, 0.835, m.graphite, cut=0.193)
    m.box(0.0, -14.957, -0.863, 5.583, 0.145, 0.38, m.tire, cut=0.068)
    for x in (-2.515, -1.656, 1.656, 2.515):
        m.box(x, -14.882, -0.888, 0.125, 0.346, 0.684, m.bronze, cut=0.035)


def buoy(m, x, y, height):
    """Guide pile and elastomer sleeve. All pile feet extend below the surveyed lower bed."""
    p = m.moved(x, y)
    p.drum(0.0, 0.0, -5.487, 0.307, 0.307, 11.029, PILE, n=12, solid=True)
    p.drum(0.0, 0.0, height * 0.5 - 0.013, 0.321, 0.321, height + 0.078, m.graphite, n=12)
    for z in (-0.583, -1.116, -1.649):
        p.drum(0.0, 0.0, z, 0.379, 0.379, 0.417, m.tire, n=12)
        p.drum(0.0, 0.0, z + 0.218, 0.34, 0.34, 0.086, m.steel, n=12)
    p.drum(0.0, 0.0, 0.078, 0.359, 0.359, 0.184, m.steel, n=12)
    p.drum(0.0, 0.0, height, 0.35, 0.35, 0.131, m.bronze, n=12)
    p.drum(0.0, 0.0, height + 0.12, 0.176, 0.176, 0.141, m.lit, n=12)
    p.drum(0.0, 0.0, height + 0.209, 0.261, 0.261, 0.072, m.graphite, n=12)


def kedge(m):
    """Contact face of the launch, including rope slot, capstan and raised chock."""
    for y in (-6.788, -13.917):
        block = m.moved(4.343, y)
        shell(
            block,
            [
                (0, 0, -3.419, 0.955, 1.376, 0.175),
                (0, 0, -1.267, 1.46, 1.491, 0.212),
                (0, 0, -0.407, 1.842, 1.612, 0.242),
                (0, 0, 0.162, 1.819, 1.586, 0.233),
            ],
            m.slate,
        )
        block.box(0.14, 0.0, -1.214, 0.885, 1.314, 2.625, -1, True)
        block.box(0.26, 0.0, 0.039, 1.477, 1.647, 0.177, m.bronze, cut=0.183)
        block.box(0.391, 0.0, -0.399, 1.268, 1.173, 0.238, m.steel, cut=0.137)
        for j in (-1.0, 1.0):
            p = block.moved(0.851, j * 0.467)
            p.box(0.0, 0.0, -0.733, 0.341, 0.272, 1.782, m.tire, cut=0.081)
            p.box(0.162, 0.0, -0.754, 0.062, 0.183, 1.481, m.graphite)
            for h in (-0.433, -1.061):
                pin(p.section(), 0, h, 0.206, 0.068)
    for y in (-8.323, -12.412):
        p = m.moved(3.992, y)
        p.box(0, 0, -0.318, 1.182, 1.142, 0.757, m.graphite, cut=0.171)
        p.drum(0, 0, 0.075, 0.357, 0.357, 0.206, m.steel, n=12)
        p.drum(0, 0, 0.324, 0.201, 0.201, 0.337, m.tire, n=12)
        p.drum(0, 0, 0.53, 0.31, 0.31, 0.12, m.bronze, n=12)
        p.box(0.057, 0, 0.455, 0.41, 1.016, 0.158, m.graphite, cut=0.054)
        p.drum(0, 0, 0.559, 0.192, 0.192, 0.082, m.brass, n=12)
        p.box(0.0, 0, 0.279, 0.608, 0.72, 0.665, -1, True)
    for y, h in [(-7.059, 0.93), (-14.275, 0.658)]:
        buoy(m, 5.468, y, h)
    for y in np.linspace(-9.0, -11.8, 6):
        m.box(3.73, y, -1.0, 0.484, 0.413, 1.697, m.tire, cut=0.072)
        m.box(3.669, y, -0.111, 0.367, 0.478, 0.138, m.steel, cut=0.066)


def build(m):
    planks(m)
    treads(m)
    rubrail(m)
    for s in flank(m):
        inner_cheek(s)
        kedge(s)
    tackle.dress(m)
