"""Suspended collector lips and inlaid patterns following the canopy above."""

from __future__ import annotations
from math import atan2, pi
import numpy as np

from .casting import UP
from .foil import emit
from ..kharis_windworks.clay import frame, path, point, unit


def crown_shape(g):
    if g.family == "iris":
        return 1.237, 1.237, 3.264, 0.102, 4
    return 2.053, 1.364, 3.822, 0.232, 2


def ring(g, a):
    rx, ry, z, rip, k = crown_shape(g)
    return point(rx * np.cos(a), ry * np.sin(a), z - rip * np.cos(k * a))


def lip(p, g):
    # Turn the exposed corners through the luminous soffit and the two
    # shorter steps on the inside. The sky aperture is open to the centre.
    count = 16 if g.family == "iris" else 12
    a = np.linspace(0.0, 2 * pi, 4 * count + 1 if p.collision else 9 * count + 1)
    out = point(np.cos(a), np.sin(a), 0.0)
    origin = ring(g, a)
    if p.collision:
        profile = np.array(
            [
                [-0.115, -0.047],
                [-0.059, -0.122],
                [0.061, -0.122],
                [0.113, -0.073],
                [0.113, 0.084],
                [0.067, 0.127],
                [-0.065, 0.127],
                [-0.115, 0.062],
            ]
        )
        q = origin[:, None, :] - profile[:, 0, None] * out[:, None, :] + profile[:, 1, None] * UP
        p.skin(np.concatenate([q, q[:, :1]], axis=1), "steel", wrap=True, loop=True)
        return
    profile = np.array(
        [
            [-0.126, -0.051],
            [-0.102, -0.097],
            [-0.059, -0.123],
            [-0.032, -0.115],
            [0.017, -0.115],
            [0.043, -0.13],
            [0.093, -0.113],
            [0.12, -0.079],
            [0.12, -0.031],
            [0.099, -0.02],
            [0.098, 0.006],
            [0.121, 0.022],
            [0.116, 0.081],
            [0.083, 0.132],
            [-0.059, 0.132],
            [-0.117, 0.077],
            [-0.117, 0.047],
            [-0.096, 0.026],
            [-0.096, 0.001],
            [-0.126, -0.014],
            [-0.126, -0.051],
        ]
    )
    q = origin[:, None, :] - out[:, None, :] * profile[:, 0, None] + UP * profile[:, 1, None]
    enamel = "blue" if g.family == "iris" else "cobalt"
    slots = [
        "bronze",
        "brass",
        "steel",
        "warm",
        "steel",
        "hull",
        "hull",
        "steel",
        "shadow",
        "cyan",
        "shadow",
        enamel,
        "hull",
        "steel",
        "bronze",
        "brass",
        "shadow",
        "warm",
        "shadow",
        "steel",
    ]
    emit(p, q, slots)
    for k in range(count):
        a = 2 * pi * (k + 0.52) / count
        v = p.place(ring(g, a), yaw=np.degrees(a))
        v.tile((0.0, 0.0, -0.127), (0.167, 0.061, 0.036), "bronze", radius=0.023, bevel=0.006, n=2)
        v.disc((0.0, 0.0, -0.147), 0.016, 0.008, "steel", n=10, b=0.0)


def arm(p, g, source, target, small):
    delta = target - source
    cross = unit(np.cross(UP, delta))
    r = 1.0 if small else 1.276
    drift = delta * [1.0, 1.0, 0.0]
    start = source + UP * 0.047
    end = target - UP * 0.053
    curve = path(
        start,
        start + 0.197 * drift + UP * 0.041,
        end - 0.166 * drift - UP * 0.227,
        end,
        n=7 if p.collision else 13,
    )
    p.oval_bar(curve, 0.115 * r, 0.164 * r, "bronze", n=8 if p.collision else 14, guide=cross)
    if p.collision:
        return
    for s in (-1.0, 1.0):
        runner = path(
            start,
            start + drift * 0.312 + s * cross * 0.184 + UP * 0.103,
            end - drift * 0.174 + s * cross * 0.091 - UP * 0.053,
            end,
            n=12,
        )
        p.oval_bar(runner, 0.031, 0.059, "steel", n=8, guide=cross)
    q = p.place(curve[4], axes=frame(curve[5] - curve[3], cross))
    q.pot(
        (0.0, 0.0, 0.0),
        [(-0.031, 0.099 * r), (-0.022, 0.105 * r), (0.026, 0.105 * r), (0.034, 0.097 * r)],
        ["brass", "cobalt", "brass"],
        n=18,
    )


def build(p, g, vanes):
    if g.family not in ("iris", "aurora"):
        return
    lip(p, g)
    rx, ry, *_ = crown_shape(g)
    for f, yaw, mirror in vanes:
        t = 0.122 if f.secondary else 0.082
        end = p.place(yaw=yaw, mirror=mirror).at(f.underside(t, 0.0))
        phi = atan2(end[1] / ry, end[0] / rx)
        arm(p, g, ring(g, phi), end, f.secondary)


def inlay(p, g):
    """Cross-cut stone under each open sky view, flush with bronze seams."""
    if p.collision:
        return
    rx, ry, n, spin = {
        "manta": (0.873, 0.873, 2, 0.55),
        "tide": (0.864, 0.864, 2, -0.731),
        "iris": (1.061, 1.061, 8, 0.053),
        "gyre": (1.049, 1.049, 4, 0.689),
        "regatta": (1.557, 1.027, 4, -0.346),
        "aurora": (1.56, 1.198, 6, 0.157),
    }[g.family]
    t = np.linspace(0.0, 1.0, 23)[:, None]
    fill = np.sin(np.pi * t)
    for j in range(n):
        to = 0.982 if j % 2 == 0 or n <= 4 else 0.798
        r = 0.211 + (to - 0.211) * t
        arc = 2.0 * pi * j / n + spin * (0.33 + t) + 0.132 * fill
        # The very narrow bronze return still needs three distinct samples
        # at the configured 1/32 cm Nanite precision.
        span = np.maximum((0.023 + 0.532 * fill**0.869) / n * (1.0 - 0.226 * t), 0.009 / (r * min(rx, ry)))
        for left, right, mat in ((-1.0, -0.73, "bronze"), (-0.595, 0.564, "slate"), (0.756, 1.33, "brass")):
            a = arc + span * np.linspace(right, left, 4)
            q = point(rx * r * np.cos(a), ry * r * np.sin(a), 0.04)
            p.ribbon(q, q - 0.011 * UP, mat)
