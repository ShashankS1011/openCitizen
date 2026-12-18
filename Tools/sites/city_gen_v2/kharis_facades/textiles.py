"""Fabric carried on existing canopies and the exposed cedar gallery."""

from math import pi

import numpy as np

from ..kharis_windworks.canopy import cloth
from ..kharis_windworks.clay import path, point
from .bench import panel, rosette


def screen(p):
    """A raised summer shade tied at one side of the blue oriel."""
    q = p.place((-0.494, 1.206, 6.693))
    for x in (-0.501, 0.501):
        q.rod((x, -0.16, 0.0), (x, 0.153, 0.0), 0.037, "timber", 8)
    q.rod((-0.532, 0.141, 0.0), (0.532, 0.141, 0.0), 0.064, "cedar", 14)

    # The right hand is lifted. Contraction of each row keeps the fabric
    # within its two pivot cords, with small creases around the lifted edge.
    def fold(x, t):
        u = 0.48 * (x - 0.064 * t * t)
        d = 0.19 + 0.046 * np.cos(3.0 * t) + 0.016 * t * np.sin(22.0 * x + 1.8 * t)
        z = -t * (0.777 - 0.222 * x + 0.089 * (1.0 - x * x)) - 0.039 * (1.0 - x * x) * np.sin(pi * t)
        return point(u, d, z)

    for a, b, c in (
        (-1.0, -0.847, "linen"),
        (-0.847, -0.761, "indigo"),
        (-0.761, -0.68, "linen"),
        (-0.68, 0.63, "indigo"),
        (0.63, 0.71, "linen"),
        (0.71, 0.862, "indigo"),
        (0.862, 1.0, "linen"),
    ):
        u, v = np.meshgrid(np.linspace(a, b, 9 if b - a > 0.4 else 4), np.linspace(0.0, 1.0, 13))
        cloth(q, fold(u, v), c, 0.011)
    q.tube(fold(np.linspace(-1.03, 1.039, 25), 1.0), 0.023, "cedar", 8)
    for x in (-1.0, 1.0):
        a = fold(x, 1.0)
        b = point(x * 0.48, -0.123, -1.141 if x < 0 else -0.682)
        q.rod(a, b, 0.013, "brass", 7)
        q.rod(b, point(x * 0.48, -0.196, b[2]), 0.024, "brass", 8)


def _edge(w, drop, count, slope):
    def f(u, t):
        # The bottom edge sits underneath the retained metal light strip.
        scallop = np.cos(count * pi * (u + 1.0))
        wave = np.sin(2.0 * count * pi * u + 0.36 * t)
        z = -t * drop * (0.842 + 0.069 * (1.0 - u * u) - 0.116 * scallop - 0.012 * wave + slope * u)
        y = 0.068 + 0.069 * np.sin(pi * t * 0.65) + (0.054 * t + 0.006) * np.sin(count * pi * u + 0.43)
        y += 0.014 * wave + 0.007 * np.sin(14.0 * pi * u + 1.6 * t)
        return point(0.5 * w * u * (1.0 - 0.016 * t * t), y, z)

    return f


def fringe(work, *, saffron=False):
    """A weighted drop at the underside of the original awning.

    The visor itself remains visible. Both end straps and the centre strap
    continue under the steel and seat in the overhead stringer.
    """
    p = work.art
    fabric = "madder" if saffron else "indigo"
    w = 3.314
    depth = 0.435 if saffron else 0.51
    n = 5 if saffron else 4
    hem = _edge(w, depth, n, -0.041 if saffron else 0.061)
    for a, b, material in (
        (0.0, 0.157, "canvas"),
        (0.157, 0.695, fabric),
        (0.695, 0.762, "linen"),
        (0.762, 0.887, fabric),
        (0.887, 1.0, "canvas"),
    ):
        u, v = np.meshgrid(np.linspace(-1.0, 1.0, n * 12 + 1), np.linspace(a, b, 7 if b - a > 0.25 else 3))
        cloth(p, hem(u, v), material, 0.012)
    p.tube(hem(np.linspace(-1.0, 1.0, n * 16 + 1), 1.0), 0.017, "linen", 7)
    p.rod((-1.799, 0.073, 0.0), (1.799, 0.073, 0.0), 0.051, "timber", 12)
    for x in (-1.691, 0.0, 1.691):
        p.tile((x, -0.146, 0.042), (0.129, 0.512, 0.106), "timber", 0.016, 0.004, 1)
        panel(p, x, 0.084, 0.012, 0.134, 0.129, 0.158, "bronze", 0.036, 0.009, 2)
        rosette(p, x, 0.146, 0.012, 0.041, "brass", 6)
    for u in np.linspace(-1.0, 1.0, n + 1):
        x, y, z = hem(u, 1.0)
        p.pot(
            (x, y, z),
            [(-0.105, 0.013), (-0.096, 0.025), (-0.041, 0.012), (-0.035, 0.026), (-0.011, 0.025), (0.013, 0.01)],
            ["brass", "brass", "bronze", "bronze", "linen"],
            8,
        )


def canopy(work, *, wind=False):
    """An individual projecting awning over a high service shutter."""
    p = work.art
    w = 3.312
    edge = 0.555 if wind else 0.757
    shade = "indigo" if wind else "madder"

    def shadepoint(u, t):
        z = -0.461 * t - 0.127 * np.sin(t * pi) + 0.063 * t * u * u + 0.032 * u * t
        z += 0.012 * np.sin(u * 8.0 * pi + 0.39) * np.sin(pi * t)
        return point(w * 0.5 * u * (1.0 + 0.041 * t), 0.071 + t * (edge + 0.035 * (1.0 - u * u)), z)

    for a, b, mat in (
        (-1.0, -0.85, shade),
        (-0.85, -0.75, "canvas"),
        (-0.75, -0.606, shade),
        (-0.606, 0.58, "canvas"),
        (0.58, 0.663, shade),
        (0.663, 0.817, "canvas"),
        (0.817, 1.0, shade),
    ):
        u, v = np.meshgrid(np.linspace(a, b, 31 if b - a > 0.4 else 5), np.linspace(0.0, 1.0, 13))
        cloth(p, shadepoint(u, v), mat)
    p.tile((0.0, 0.046, 0.0), (3.423, 0.163, 0.138), "timber", 0.034, 0.008, 1)
    p.tube(shadepoint(np.linspace(-1.0, 1.0, 43), 1.0), 0.047, "timber", 10)
    for s in (-1.0, 1.0):
        x = -1.472 * s
        p.tile((x, 0.073, -0.502), (0.153, 0.218, 1.107), "timber", 0.023, 0.007, 1)
        e = shadepoint(x / 1.71, 1.0)
        a = point(x, 0.138, -0.971)
        p.tube(path(a, [x + 0.081 * s, 0.321, -0.596], e - [0.0, 0.123, 0.031], e, n=12), 0.035, "bronze", 10)
        p.rod(e, (x, 0.138, -0.124), 0.015, "brass", 7)
        for z in (-0.981, -0.183):
            panel(p, x, 0.167, z, 0.182, 0.084, 0.126, "bronze", 0.033, 0.011, 2)
            rosette(p, x, 0.209, z, 0.039, "brass", 6)
