"""Two stepped gardens under a vaulted rain collector."""

from __future__ import annotations

from math import sin, cos, pi
from .hardware import pot, trough
from .plants import bush, palm, rosette, blossoms, fringe
from ...nightlane.metal import COOL, tube_sections


def arch(t, offset=0.0):
    a = pi * t
    return (-0.775 + (1.536 + offset) * cos(a), 1.836 - 0.471 * sin(a), 0.934 + (2.171 + offset) * sin(a))


def collector(q):
    # Two rolled rails and a separate misting capillary on the inner rim.
    n = 30
    for offset, diameter, slot, segment in (
        (0.0, 0.136, q.graphite, 8),
        (0.071, 0.051, q.brass, 6),
        (-0.066, 0.037, q.blue, 6),
        (-0.081, 0.026, q.arc, 5),
    ):
        q.cable([arch(i / n, offset) for i in range(n + 1)], diameter, slot, segment)
    q.loft(list(tube_sections([arch(i / 14.0) for i in range(15)], 0.164, 6)), -1, True)
    for i in range(1, 6):
        t = i / 6.0
        a = arch(t)
        b = arch(t, -0.116)
        socket = q.along(arch(t - 0.012), arch(t + 0.012))
        socket.drum(0.0, 0.0, 0.086, 0.102, 0.102, 0.151, q.brass, 10)
        socket.drum(0.0, 0.0, 0.082, 0.104, 0.104, 0.103, q.blue, 10)
        boss = q.along(a, b)
        boss.drum(0.0, 0.0, 0.133, 0.072, 0.072, 0.131, q.graphite, 9)
        boss.drum(0.0, 0.0, 0.207, 0.062, 0.062, 0.039, q.arc, 9)
    q.fixture("shade", (-0.775, 1.291, 2.821), (0.0, -0.49, -1.0), (0.162, 0.11), 736, 3.82, COOL)


def build(m):
    q = m.moved(0.0, 1.049)
    z = trough(q, 5.878, 1.782, 0.504, m.hull, cut=0.626, n=5)
    q.rim(0.0, 0.0, 0.241, 5.855, 1.747, 0.083, 0.614, 0.064, m.cobalt, 5)
    q.rim(0.0, 0.0, 0.314, 5.873, 1.76, 0.071, 0.624, 0.015, m.brass, 5)
    # Fold the second level to one side to leave a taller round bed on the end.
    r = m.moved(-0.489, 1.496, 0.402)
    h = trough(r, 4.387, 1.009, 0.681, m.cobalt, cut=0.452, n=4)
    r.rim(0.0, 0.0, 0.367, 4.337, 0.972, 0.068, 0.417, 0.065, m.blue, 4)
    g = m.moved(2.108, 1.256)
    crown = pot(g, 0.706, 1.139, m.hull, bottom=0.374, lip=m.cobalt, solid=True, n=27)
    for j in range(3):
        g.ring(
            0.0, 0.0, 0.951 + 0.119 * j, 0.733, 0.733, 0.089, 0.026, m.brass if j in (0, 2) else m.cobalt, 19
        )
    for j in range(11):
        x = (j - 5) * 0.487 + 0.094 * sin(j * 2.57)
        y = 0.55 + 0.191 * (j % 3 == 0) - 0.04 * sin(j * 1.458)
        rosette(
            m,
            x,
            y,
            z,
            0.383 + 0.061 * (j % 3 == 2),
            0.31 + 0.547 * ((j * 0.731) % 1.0),
            j * 6,
            n=13,
            broad=j % 4 == 0,
        )
        if j < 10:
            fringe(m, x + 0.246, 0.476 + 0.092 * cos(1.38 * j), z, 0.275, 0.328, 73 + 2 * j, n=11)
        if j in (0, 3, 9):
            blossoms(m, x, 0.501, z, 0.753, 7 + j, m.orange, n=3)
    for j in range(6):
        x = (j - 2.5) * 0.641 + 0.083 * sin(j * 1.314)
        rosette(
            r,
            x,
            -0.097 + 0.11 * cos(j * 3.18),
            h,
            0.579,
            0.895 - 0.115 * (j % 4),
            j * 17 + 23,
            n=14,
            broad=True,
        )
        fringe(r, x, -0.289, h, 0.433, 0.478, 39 + j, n=14)
    palm(r, -0.499, -0.17, h, 1.913, 0.816, 16)
    bush(r, -1.667, -0.098, h, 1.212, 0.669, 14)
    bush(r, 1.062, -0.144, h, 1.132, 0.615, 73)
    blossoms(r, 0.534, -0.213, h, 1.251, 33, m.orange, n=4)
    bush(g, -0.061, -0.092, crown, 1.143, 0.831, 11, stems=3)
    rosette(g, 0.037, 0.0, crown, 0.734, 0.772, 7, n=19, broad=True)
    for k in (-1.0, 0.0, 1.0):
        fringe(g, 0.264 * k, -0.358, crown, 0.478, 0.359, 32 + int(k))
    blossoms(g, 0.289, 0.113, crown, 0.72, 17, m.orange)
    collector(m)
