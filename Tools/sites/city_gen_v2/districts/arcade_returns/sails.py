"""A weather course of folded vanes and collector fins, above the public cases."""

from math import cos, sin, pi

from ...nightlane.metal import cubic
from .metal import adjuster, rib, shutter


def bracket(p, w, h, coat, source):
    """Pressure rail tying the projecting blades back to the stone at each end."""
    for j, y in enumerate((0.176, h - 0.176)):
        # Full load-bearing sill and head, with a narrow copper break.
        q = p.moved(0.0, y)
        q.box(0.0, 0.0, 0.068, w - 0.067, 0.199, 0.154, p.graphite, True, cut=0.036)
        q.box(0.0, -0.008, 0.136, w - 0.033, 0.109, 0.093, coat, cut=0.045)
        q.box(0.0, -0.024, 0.185, w - 0.309, 0.017, 0.018, source, cut=0.007)
        for sign in (-1.0, 1.0):
            x = sign * (w * 0.5 - 0.17)
            q.box(x, 0.0, 0.157, 0.169, 0.245, 0.11, p.graphite, cut=0.039)
            adjuster(q, x, 0.0, 0.216, 0.029, coat, p.darkport)
        if j == 1:
            # The projecting top hood sheds water outside the lower rib field.
            p.box(0.0, h - 0.056, 0.126, w - 0.04, 0.078, 0.264, coat, cut=0.032)


def comb(p, w, h, d):
    """Openwork cast palm, with leaves returning under the head flashing."""
    bracket(p, w, h, p.bronze, p.warm)
    r = w * 0.5 - 0.145
    p.box(0.0, 0.5 * h, 0.038, 0.481, h - 0.17, 0.094, p.graphite, True, cut=0.075, segments=2)
    for side in (-1.0, 1.0):
        f = p.moved(side=side)
        for i in range(5):
            t = (i + 0.5) / 5.0
            x = 0.041 * t + 0.231 * i * r / 1.19 + 0.064
            x0 = x * 0.277
            out = d * (0.447 + 0.173 * sin(t * pi))
            curve = cubic(
                (x0, 0.179, 0.147),
                (x0, 1.64 + 0.26 * t, out),
                (x, 1.89 + 0.482 * t, out + 0.052),
                (x, h - 0.181, 0.135),
                n=10,
            )
            rib(f, curve, 0.062, 0.159, p.bronze if i % 2 == 0 else p.wood)
            rib(f, [(u, v, z + 0.073) for u, v, z in curve], 0.046, 0.036, p.brass)
        rib(
            f,
            cubic(
                (r * 0.091, 0.196, 0.049),
                (r * 0.309, 0.381, 0.238),
                (r * 0.934, 0.511, 0.259),
                (r * 0.975, h - 0.177, 0.104),
                n=13,
            ),
            0.085,
            0.151,
            p.graphite,
        )
    p.solid(0.0, h * 0.5, 0.213, w - 0.205, h - 0.215, 0.263, cut=0.099)


def baffle(p, w, h, d):
    """Draining pressure baffles. The different pitches keep the tips open to the sky."""
    bracket(p, w, h, p.slate, p.arc)
    half = w * 0.5 - 0.185
    for sign in (-1.0, 1.0):
        p.box(
            sign * half,
            h * 0.5,
            0.095,
            0.179,
            h - 0.229,
            0.196,
            p.graphite,
            True,
            cut=0.06,
            segments=2,
        )
        p.box(sign * half, h * 0.5, 0.181, 0.084, h - 0.451, 0.096, p.cobalt, cut=0.041, segments=2)
    p.box(0.0, h * 0.5, 0.024, 1.953 * half, h - 0.391, 0.055, p.darkport, True, cut=0.085)
    for i in range(9):
        y = 0.391 + (h - 0.824) * i / 8.0
        arm = d * (0.298 + 0.14 * cos(0.716 * i))
        q = p.moved(y=y)
        for side in (-1.0, 1.0):
            f = q.moved(x=side * half)
            f.box(0.0, 0.0, 0.193, 0.149, 0.152, 0.119, p.slate, cut=0.024)
            adjuster(f, 0.0, 0.0, 0.255, 0.032, p.cobalt, p.darkport)
        points = [
            (-half, 0.0, 0.156),
            (-0.78 * half, -0.052, 0.217),
            (-0.358 * half, -0.058, 0.25 + arm * 0.62),
            (0.21 * half, 0.017, 0.246 + arm * 0.46),
            (0.69 * half, 0.044, 0.201),
            (0.984 * half, 0.0, 0.144),
        ]
        rib(q, points, 0.128, 0.149, p.slate)
        rib(q, [(x, y - 0.041, z + 0.066) for x, y, z in points], 0.048, 0.043, p.cobalt)
    p.solid(0.0, h * 0.5, 0.202, 2.0 * half, h - 0.407, 0.311, cut=0.127)


def fin(p, w, h, d):
    """Ventilated split stone screen with swept ceramic blades on a teak rail."""
    bracket(p, w, h, p.wood, p.warm)
    half = w * 0.5 - 0.153
    p.box(0.0, h * 0.5, 0.017, 1.893 * half, h - 0.408, 0.052, p.graphite, True, cut=0.116)
    n = 9 if w > 2.8 else 7
    for i in range(n):
        u = (i / (n - 1) - 0.5) * 1.816
        x = half * u
        length = d * (0.349 + 0.116 * sin(u * 4.8))
        pts = cubic(
            (x, 0.123, 0.095),
            (x - 0.488 * (1 - u * u), 0.419, 0.205 + length * 0.61),
            (x + 0.434 * (1 - u * u), h - 0.437, 0.265 + length * 0.39),
            (x, h - 0.121, 0.085),
            9,
        )
        rib(p, pts, 0.154, 0.205, p.wall if i % 3 else p.timber)
        line = [(u - 0.036, y, z + 0.098) for u, y, z in pts]
        rib(p, line, 0.034, 0.024, p.bronze)
    p.solid(0.0, h * 0.5, 0.197, 2.0 * half, h - 0.316, 0.371, cut=0.138)


def slot(p, w, h, brand):
    """A short removable collector cassette above the old control and light boxes."""
    warm = brand == "fold"
    accent = p.bronze if warm else p.slate
    signal = p.warm if warm else p.arc
    p.box(0.0, h * 0.5, 0.036, w - 0.074, h - 0.122, 0.091, p.darkport, cut=0.149, segments=3)
    p.solid(0.0, h * 0.5, 0.074, w - 0.084, h - 0.13, 0.171, cut=0.142)
    for side in (-1.0, 1.0):
        x = side * (0.5 * w - 0.169)
        p.box(x, h * 0.5, 0.085, 0.185, h - 0.21, 0.119, accent, cut=0.079, segments=3)
        p.box(x, h * 0.5, 0.149, 0.061, h - 0.451, 0.033, p.graphite, cut=0.023)
        p.box(x, h * 0.431, 0.171, 0.017, h - 0.704, 0.02, signal, cut=0.007)
        for y in (0.219, h - 0.219):
            adjuster(p, x, y, 0.148, 0.032, p.steel, p.darkport)
    if warm:
        for i in range(12):
            x = (i - 5.5) * 0.137
            rib(
                p,
                cubic(
                    (x, 0.161, 0.076),
                    (x - 0.218, 0.442, 0.164),
                    (x + 0.173, 0.866, 0.14),
                    (x, 1.113, 0.063),
                    n=5,
                ),
                0.069,
                0.076,
                accent if i % 3 else p.wood,
            )
    else:
        for side in (-1.0, 1.0):
            shutter(p.moved(z=0.033), side * 0.474, 0.63, 0.892, 0.899, p.slate, 8)
    p.box(0.0, h - 0.09, 0.087, w - 0.349, 0.101, 0.183, accent, cut=0.047, segments=2)


AWNINGS = {"comb": comb, "baffle": baffle, "fin": fin}


def upper(p, name, width, height, reach):
    if name in AWNINGS:
        AWNINGS[name](p, width, height, reach)
    else:
        slot(p, width, height, name)
