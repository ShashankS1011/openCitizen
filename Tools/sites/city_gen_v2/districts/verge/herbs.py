"""Three-metre end bay with a staggered carousel of kitchen herbs."""

from __future__ import annotations
from math import radians, cos, sin
from .hardware import trough, pot, light
from .plants import bush, rosette, blossoms, fringe, trail
from ...nightlane.metal import cubic


def arm(q, height, angle, length, radius, index):
    f = q.moved(yaw=angle)
    f.drum(0.0, 0.0, height, 0.181, 0.181, 0.163, q.graphite, 13)
    f.ring(0.0, 0.0, height + 0.054, 0.189, 0.189, 0.059, 0.031, q.brass, 14)
    f.beam((0.041, 0.0, height - 0.014), (length, 0.0, height - 0.014), 0.125, q.graphite, 0.074)
    f.beam((0.047, 0.0, height - 0.21), (length - 0.072, 0.0, height - 0.031), 0.067, q.brass, n=5)
    f.beam((0.027, 0.0, height - 0.036), (length, 0.0, height - 0.036), 0.108, -1, solid=True)
    g = f.moved(length, 0.0, height)
    g.drum(0.0, 0.0, -0.014, 0.188, 0.188, 0.091, q.brass, 11)
    top = pot(g, radius, 0.266, q.blue if index != 2 else q.hull, lip=q.brass, n=16, solid=True)
    f.cable(
        cubic(
            (0.126, -0.021, height + 0.041),
            (0.232, -0.145, height + 0.206),
            (length - 0.191, -0.132, height + 0.229),
            (length - 0.054, -0.039, height + 0.127),
            9,
        ),
        0.038,
        q.brass,
        6,
    )
    # A ceramic drip guard sits just outboard of each bowl.
    for side in (-1.0, 1.0):
        h = g.moved(yaw=side * 43.0)
        h.box(0.944 * radius, 0.0, 0.153, 0.056, 0.093, 0.143, q.graphite, cut=0.021)
        h.box(radius + 0.021, 0.0, 0.153, 0.031, 0.053, 0.081, q.arc, cut=0.012)
    rosette(g, 0.0, 0.0, top, 0.384, 0.339 + 0.027 * index, 58 + index, n=19, broad=True)
    if index in (0, 2):
        blossoms(g, 0.0, 0.014, top, 0.596, 21 + index, q.orange)
    else:
        bush(g, 0.0, 0.0, top, 0.389, 0.357, 138 + index, stems=2, levels=4)
    if index == 0:
        # The vine turns over the edge of the forward bowl.
        g.cable(
            cubic(
                (0.0, 0.0, top - 0.044),
                (0.224, 0.019, top + 0.218),
                (0.392, 0.012, top + 0.041),
                (0.377, 0.0, top - 0.051),
                9,
            ),
            0.028,
            q.sage,
            5,
        )
        trail(g, 0.377, 0.0, top - 0.042, 0.437, 9, n=8)


def build(m):
    g = m.moved(0.0, 0.822)
    z = trough(g, 2.829, 1.305, 0.454, m.hull, cut=0.59, n=5)
    g.rim(0.0, 0.0, 0.264, 2.794, 1.274, 0.083, 0.58, 0.084, m.blue, 5)
    # The fill coupling is reachable from one side. A capillary return
    # under the lip runs back into the cladding on the other side.
    h = g.elevation(0.593, -0.637, 0.269)
    h.drum(0.0, 0.0, 0.008, 0.131, 0.131, 0.046, m.graphite, 16)
    h.ring(0.0, 0.0, 0.036, 0.106, 0.106, 0.023, 0.027, m.brass, 16)
    h.ring(0.0, 0.0, 0.037, 0.079, 0.079, 0.019, 0.014, m.arc, 14)
    h.drum(0.0, 0.0, 0.044, 0.032, 0.032, 0.032, m.tire, 6)
    for height, slot in ((0.274, m.graphite), (0.216, m.brass)):
        g.cable(
            [
                (-0.86, -0.599, height),
                (-0.724, -0.657, height),
                (-0.104, -0.666, height),
                (0.023, -0.666, height + 0.053),
                (0.559, -0.647, height + 0.053),
            ],
            0.048,
            slot,
            7,
        )
    for x in (-0.61, -0.168, 0.242):
        g.box(x, -0.652, 0.269, 0.047, 0.099, 0.183, m.graphite, cut=0.017)
    g.cable(
        cubic(
            (-0.746, -0.387, z - 0.018),
            (-0.632, -0.604, z + 0.213),
            (-0.448, -0.638, z + 0.123),
            (-0.443, -0.677, z - 0.067),
            11,
        ),
        0.024,
        m.sage,
        6,
    )
    trail(g, -0.443, -0.672, z - 0.051, 0.213, 12, n=7)
    for i in range(5):
        x = (i - 2) * 0.484
        rosette(g, x, -0.18 + 0.068 * (i % 2), z, 0.337, 0.351 + 0.313 * (i == 0), 21 + i, n=14)
        fringe(g, x, -0.329 if abs(x) < 0.81 else -0.256, z, 0.298, 0.267, 52 + i)
    for i in (-1.0, 1.0):
        bush(g, 0.912 * i, 0.164, z, 0.852, 0.436, 28 + int(i), stems=2)
    q = m.moved(-0.023, 0.782)
    q.lathe([(0.329, 0.254), (0.487, 0.232), (0.592, 0.124), (1.81, 0.099), (1.923, 0.128)], m.graphite, 14)
    q.drum(0.0, 0.0, 1.139, 0.119, 0.119, 1.576, -1, 7, True)
    q.drum(0.0, 0.0, 1.923, 0.162, 0.162, 0.091, m.brass, 13)
    q.drum(0.0, 0.0, 1.981, 0.087, 0.087, 0.057, m.arc, 11)
    for i, (h, a, r, w) in enumerate(
        (
            (0.627, -159.0, 0.761, 0.334),
            (0.839, -23.0, 0.791, 0.318),
            (1.107, 157.0, 0.669, 0.323),
            (1.402, 24.0, 0.757, 0.313),
        )
    ):
        arm(q, h, a, r, w, i)
    for k in range(3):
        a = radians(54.0 + k * 23.0)
        u, v = 0.201 * cos(a), 0.201 * sin(a)
        q.cable([(0.0, 0.0, 0.368), (u, v, 0.49), (u, v, 1.77), (0.0, 0.0, 1.932)], 0.038, m.brass, 6)
    q.cable(
        cubic((0.0, 0.0, 1.91), (-0.073, -0.148, 2.237), (-0.012, -0.496, 2.142), (-0.02, -0.476, 1.939), 11),
        0.066,
        m.blue,
        7,
    )
    light(q.moved(-0.02, -0.476, 1.926), 0.127, cool=True)
