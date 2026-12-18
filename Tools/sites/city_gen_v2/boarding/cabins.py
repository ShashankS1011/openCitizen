"""Sleeping coves, sun shields and bed linen sewn to fit the family berths."""

from math import cos, sin, pi
from ..mounted.sewn import fold
from .craft import hand, drawer
from .plan import PITCH


def throw(p, j, trim):
    """A rumpled padded duvet with a long, gravity-shaped fall at one edge.

    A curved line across the quilt becomes a row of fabric as it travels
    from the foot end toward the pillow. The binding follows every fold.
    """
    layers = [[], []]
    n = 18
    path = [
        (-0.705, -0.267),
        (-0.691, -0.226),
        (-0.689, -0.141),
        (-0.669, -0.006),
        (-0.553, 0.069),
        (-0.471, 0.109),
        (-0.316, 0.114),
        (-0.187, 0.111),
        (-0.059, 0.097),
        (0.138, 0.13),
        (0.31, 0.104),
        (0.446, 0.118),
        (0.525, 0.061),
    ]
    for k, (y, z) in enumerate(path):
        for side in range(2):
            line = []
            for i in range(n + 1):
                v = i / n
                dx = (
                    (v - 0.5) * 1.565 + 0.025 * sin(k * 0.827 + j) + 0.051 * (0.5 - v) * sin(k * 0.527 + 1.21)
                )
                zz = 0.032 * cos(i * 1.316 + k * 0.727 + j * 0.619) + 0.019 * sin(i * 0.761 + k * 1.479)
                rr = 0.057 * sin(i * 0.829 + j * 0.914 + k * 0.467)
                if k < 4:
                    yy = y + rr * 0.617 + (0.05 if side else 0.0)
                    h = z + zz * 0.447 - 0.073 * sin(v * pi) ** 2 + 0.064 * (v - 0.48)
                else:
                    yy = y + rr * 0.193
                    h = z + zz * 0.87 + 0.062 * sin(v * pi) ** 2 - (0.119 if side else 0.0)
                line.append((dx, yy, h))
            layers[side].append(line)
    colour = (p.wine, p.fabric, p.indigo, p.hide)[j % 4]
    top, bottom = layers
    for k in range(len(path) - 1):
        for i in range(n):
            tint = p.linen if k == 1 or i == 2 else trim if k == 0 or i == 1 else colour

            def corners(a):
                return (a[k][i], a[k][i + 1], a[k + 1][i + 1], a[k + 1][i])

            p.face(corners(top), tint)
            p.face(corners(bottom)[::-1], colour)

    def border(grid):
        return (
            grid[0][:-1] + [row[-1] for row in grid[:-1]] + grid[-1][:0:-1] + [row[0] for row in grid[:0:-1]]
        )

    p.band(border(bottom), border(top), trim)
    p.cable(top[0], 0.018, p.linen, 5)
    for i in (3, n):
        p.cable([row[i] for row in top], 0.017, trim, 5)


def pillow(p, w, d, h, slot):
    """Soft piping turns around all four corners."""
    p.taper(
        0.0, 0.0, 0.0, w, d, 0.11, [(-0.02, 0.083), (0.44 * h, 0.0), (0.69 * h, 0.028), (h, 0.094)], slot, n=3
    )
    p.rim(0.0, 0.0, h * 0.401, w + 0.011, d + 0.011, 0.021, 0.11, 0.019, p.timber, 2)


def curtain(p, j, slot):
    # Variable fold depth and a tied waist against one side of the pod.
    start = -0.261 if j % 3 else -0.441
    n = 14
    edges = []
    for k in range(7):
        t = k / 6.0
        pinch = 0.68 * max(0.0, 1.0 - abs(t - 0.411) / 0.339) ** 1.42
        w = 0.412 + 0.156 * cos(j * 2.371) + 0.373 * t * t
        w = w * (1.0 - pinch)
        row = []
        for i in range(n + 1):
            u = i / n
            s = (u - 0.5) * w + (1.0 - t) * 0.036 + start * t * 0.5 + 0.125 * pinch
            z = t * 1.819 + 0.027 * sin(u * 14.0 + t * j)
            y = 0.051 * cos(u * pi * 6.56 + 0.921 * t + j) - 0.048 * sin(t * 6.0)
            row.append((s, y, z))
        edges.append(row)
    from ..harbour.metal import skin

    # Positive elevation points towards the aisle.
    f = p.elevation()
    skin(f, [[(x, z, -y) for x, y, z in row] for row in edges], 0.013, slot)
    p.cable(edges[0], 0.018, p.linen, 5)
    for i in (1, 5, 9, 13):
        x, y, z = edges[-1][i]
        p.beam((x, y, z - 0.027), (x, 0.168, 1.887), 0.036, p.bronze, n=5)
    row = edges[2]
    p.cable([(x, y - 0.007, z) for x, y, z in row], 0.037, p.bronze, 5)
    p.beam(row[-1], (0.313, 0.21, 0.64), 0.031, p.brass, n=6)


def reading(q, j):
    q.box(0.0, 0.0, 0.0, 0.517, 0.093, 0.419, q.slate, cut=0.029)
    f = q.elevation(0.0, -0.031, 0.0)
    f.plate(0.461, 0.297, 0.066, q.tire)
    f.box(-0.046, 0.038, 0.071, 0.251, 0.037, 0.023, q.jade)
    for i in range(4):
        f.drum((i - 1.5) * 0.069, -0.06, 0.057, 0.021, 0.021, 0.043, q.bronze if i else q.honey, 7)
    q.cable(
        [(-0.216, 0.0, 0.134), (-0.227, -0.034, 0.377), (-0.209, -0.214, 0.453), (-0.139, -0.297, 0.409)],
        0.029,
        q.bronze,
        6,
    )
    lamp = q.moved(-0.141, -0.293, 0.368).pitched(-17.0)
    lamp.lathe([(-0.029, 0.102), (0.019, 0.104), (0.091, 0.073), (0.119, 0.041)], q.steel, 10)
    lamp.drum(0.0, 0.0, -0.022, 0.08, 0.08, 0.048, q.warm, 10)


def library(p, j):
    # Soft trunk and a pile of paperbacks fill an open shelf.
    q = p.moved(-0.577, -0.057)
    for i in range(7):
        a = q.moved(x=(i - 3) * 0.127)
        h = 0.329 + 0.091 * sin(i * 1.618 + j)
        a.box(
            0.0,
            0.0,
            0.5 * h,
            0.111,
            0.261,
            h,
            (p.orange, p.timber, p.fabric, p.indigo, p.wine)[(i + j) % 5],
            cut=0.014,
        )
        a.box(0.0, -0.128, h * 0.313, 0.087, 0.019, 0.024, p.linen)
    f = p.moved(0.467, 0.0)
    fold(f, 0.658, 0.367, (p.wine, p.linen, p.indigo)[j % 3], p.bronze)
    fold(f.moved(-0.009, 0.033, 0.082, yaw=3.0), 0.564, 0.331, p.linen, p.timber)


def bunk(p, j, night):
    panel, joinery, tint, wick = hand(p, night)
    q = p.moved(side=1.0 if j % 2 == 0 else -1.0)
    # Beds project from a pressure shell. The mattress and duvet overhang
    # a little. Storage remains within the width of the wall frame.
    p.box(0.0, 0.506, 2.138, 2.517, 0.224, 4.321, joinery, cut=0.063)
    p.box(0.0, 0.0, 0.237, 2.457, 1.302, 0.463, p.graphite, cut=0.101)
    p.solid(0.0, 0.0, 1.542, 2.466, 1.255, 3.114)
    p.box(0.0, 0.0, 0.463, 2.491, 1.312, 0.116, p.bronze, cut=0.056)
    for i in (-1.0, 1.0):
        f = p.moved(1.154 * i)
        f.box(0.0, 0.0, 1.391, 0.171, 1.244, 2.037, panel, cut=0.046)
        f.box(0.0, -0.614, 1.472, 0.117, 0.129, 1.907, joinery, cut=0.034)
        f.box(0.0, -0.666, 2.129, 0.049, 0.051, 0.307, p.brass, cut=0.021)
        drawer(p.elevation(0.562 * i, -0.644, 0.256), 1.077, 0.277, joinery)
    p.box(0.0, 0.0, 2.412, 2.509, 1.322, 0.231, p.slate, cut=0.069)
    p.box(0.0, -0.619, 2.397, 2.386, 0.138, 0.196, p.bronze, cut=0.031)
    p.box(0.0, -0.071, 2.307, 2.081, 0.633, 0.101, p.tire, cut=0.051)
    p.box(0.0, -0.181, 2.252, 1.279, 0.127, 0.051, p.warm, cut=0.027)
    p.box(0.0, 0.37, 1.31, 2.211, 0.114, 1.297, p.indigo if night else p.hide, cut=0.039)
    for i in range(6):
        p.box((i - 2.5) * 0.327, 0.342, 1.341, 0.256, 0.079, 0.823, joinery, cut=0.037)
    f = q.moved(-0.794, 0.283, 1.274)
    reading(f, j)
    p.beam((-1.197, -0.612, 2.239), (1.196, -0.612, 2.239), 0.044, p.steel, n=7)
    p.box(0.0, -0.081, 0.574, 2.186, 1.066, 0.179, p.linen, cut=0.141, segments=3)
    q.box(0.0, -0.044, 0.679, 1.987, 0.911, 0.077, p.linen, cut=0.109)
    throw(q.moved(0.267, -0.066, 0.682), j, p.hide if j % 2 else p.timber)
    pillow(q.moved(-0.773, -0.133, 0.697, yaw=-4.0 - j), 0.594, 0.791, 0.191, p.linen)
    pillow(q.moved(-0.839, 0.015, 0.837, yaw=4.0 + j), 0.477, 0.554, 0.166, p.indigo if j % 2 else p.wine)
    curtain(q.moved(0.884, -0.804, 0.364), j, p.fabric if night else p.linen if j % 2 else p.wine)
    # Port-side folded door above and an open bookcase on the other one.
    if j % 3 != 1:
        f = p.moved(y=0.174, z=2.768)
        for side in (-1.0, 1.0):
            f.box(1.141 * side, 0.0, 0.0, 0.13, 0.529, 0.569, p.slate)
        library(f.moved(y=-0.057, z=-0.242), j)
        p.box(0.0, 0.131, 3.059, 2.394, 0.534, 0.102, joinery)
    else:
        p.box(0.0, 0.101, 2.811, 2.478, 1.011, 0.659, p.graphite, cut=0.033)
        for side in (-1.0, 1.0):
            drawer(p.elevation(0.581 * side, -0.389, 2.866), 1.111, 0.483, panel)
    # Overhead services against the rear wall, clear of the breathing zone.
    p.box(0.0, 0.174, 3.638, 2.378, 0.644, 1.133, p.graphite, cut=0.089)
    for k in range(5):
        f = p.moved(x=0.403 * (k - 2), y=-0.129, z=3.626)
        f.box(0.0, 0.0, 0.0, 0.344, 0.221, 0.851, panel, cut=0.049)
        f.box(0.0, -0.111, 0.0, 0.111, 0.063, 0.614, p.slate)
        f.box(0.0, -0.147, 0.131, 0.056, 0.047, 0.169, tint if k % 3 else p.steel)
    p.box(0.0, 0.187, 4.183, 2.438, 0.827, 0.138, joinery, cut=0.029)
    for i in (-1.0, 1.0):
        f = p.moved(i * 0.791, 0.129)
        f.drum(0.0, 0.0, 4.496, 0.073, 0.073, 0.629, p.bronze, 8)
        f.drum(0.0, 0.0, 4.334, 0.113, 0.113, 0.134, p.steel, 9)


def build(m, night):
    for sign in (-1.0, 1.0):
        q = m.moved(side=(-1.0 if night else 1.0) * sign)
        p = q.moved(-5.113, 5.68, PITCH, yaw=90.0)
        for j in range(1 if sign < 0 else 2):
            # On one side the last cove opens out into a workbench.
            index = j + int(sign < 0) * 2 + night * 3
            bunk(p.moved(x=(-1.314 + j * 2.628)), index, night)
