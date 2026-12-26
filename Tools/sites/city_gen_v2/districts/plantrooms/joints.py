"""Load paths and couplings in each service plane. X runs along the street,
Y climbs the battered wall, Z increases outwards toward the pedestrian.
"""

from __future__ import annotations

from math import dist
from ..footings.relief import rib


def sheathed(p, path, d, coat, n=10):
    """The pressure line turns back into blind flanges at both ends."""
    p.cable(path, d, coat, n)
    for a, b in ((path[0], path[1]), (path[-1], path[-2])):
        socket = p.along(a, b)
        length = min(d * 0.65, dist(a, b) * 0.7)
        socket.lathe(
            [
                (0.0, 0.91 * d),
                (0.23 * length, 0.91 * d),
                (0.38 * length, 0.67 * d),
                (0.81 * length, 0.67 * d),
                (length, 0.56 * d),
            ],
            p.graphite,
            n,
        )
        socket.drum(0.0, 0.0, length * 0.39, 0.70 * d, 0.70 * d, length * 0.15, p.brass, n)


def duct(p, a, b, r, metal):
    """Expansion joint with a bell-mouth and a pair of thrust collars."""
    q = p.along(a, b)
    h = dist(a, b)
    e = min(r * 0.62, h * 0.198)
    q.lathe(
        [
            (0.0, r * 1.14),
            (e * 0.28, r * 1.14),
            (e, r),
            (h - e, r),
            (h - e * 0.28, r * 1.14),
            (h, r * 1.14),
        ],
        metal,
        14,
    )
    for y in (e * 1.26, h - e * 1.26):
        q.drum(0.0, 0.0, y, r * 1.075, r * 1.075, e * 0.35, p.tire, 14)
        q.drum(0.0, 0.0, y, r * 1.084, r * 1.084, e * 0.17, p.brass, 14)


def channels(p, height, w, edge, depth, finish):
    """Paired steel webs, narrowed in the middle and returned into the wall."""
    for side in (-1.0, 1.0):
        q = p.moved(side * (0.5 * w - 0.5 * edge), side=side)
        rib(
            q,
            [
                (0.03, 0.0, edge, 0.35 * depth),
                (0.157 * height, 0.0, 0.95 * edge, 0.95 * depth),
                (0.262 * height, 0.08 * edge, 0.63 * edge, 0.75 * depth),
                (0.697 * height, 0.064 * edge, 0.68 * edge, 0.71 * depth),
                (0.91 * height, 0.0, edge, depth),
                (height - 0.045, 0.0, edge, 0.47 * depth),
            ],
            finish,
            solid=True,
        )
        q.beam(
            (0.08 * edge, 0.27 * height, 0.753 * depth),
            (0.064 * edge, 0.694 * height, 0.712 * depth),
            edge * 0.117,
            p.bronze,
            depth=0.033,
        )
        for y, pr in ((0.157, 0.935), (0.91, 0.976)):
            q.drum(0.0, height * y, depth * pr, edge * 0.238, edge * 0.238, 0.051, p.tire, 10)
            q.drum(0.0, height * y, depth * pr + 0.036, edge * 0.128, edge * 0.128, 0.035, p.steel, 6)


def return_leg(p):
    """A tall folded corner knee where the inclined tower turns through 45°."""
    channels(p, 10.63, 2.62, 0.63, 0.855, p.weathered)
    p.box(0.0, 5.21, 0.069, 1.73, 10.17, 0.151, p.tire, True, cut=0.292)
    rib(
        p,
        [
            (0.058, 0.0, 0.99, 0.316),
            (0.883, 0.0, 0.65, 0.462),
            (3.1, 0.0, 0.43, 0.414),
            (8.35, 0.0, 0.51, 0.414),
            (9.94, 0.0, 0.9, 0.773),
            (10.48, 0.0, 1.31, 0.48),
        ],
        p.cobalt,
        solid=True,
    )
    for side in (-1.0, 1.0):
        u = p.moved(side * 0.534, side=side)
        duct(u, (0.0, 0.9, 0.376), (0.0, 9.81, 0.376), 0.172, p.bronze)
        for y in (1.0, 2.0, 4.58, 7.16, 9.72):
            u.box(0.0, y, 0.354, 0.488, 0.163, 0.447, p.graphite, cut=0.046)
            u.box(0.0, y, 0.571, 0.374, 0.061, 0.032, p.steel)
        u.solid(0.0, 5.31, 0.319, 0.401, 8.78, 0.46, cut=0.102)
    p.box(0.0, 4.54, 0.419, 0.127, 5.37, 0.055, p.black)
    p.box(0.0, 4.74, 0.45, 0.052, 4.22, 0.008, p.amber)
    p.drum(0.0, 0.88, 0.473, 0.203, 0.203, 0.061, p.slate, 16)
    p.ring(0.0, 0.88, 0.493, 0.184, 0.184, 0.037, 0.061, p.brass, 16)
