"""Common foundry sections for the waterfront shops.

A positive (counterclockwise) curb presents a -Y face to each frame.
Radial profiles use metres. The lamination helper preserves an unbroken
steel return even across sharp breaks in a wooden or ceramic upper skin.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import pi

import numpy as np

from ..kharis_windworks.clay import frame, point
from ..meridian_beacons.atelier import hoop, ringwall
from ..meridian_conservatory.casting import edge, sweep


@dataclass(frozen=True)
class Finish:
    shoe: str
    body: str
    lining: str
    pin: str
    accent: str
    counter: str
    heat: str
    lamp: str
    floor: str
    lamp2: str = "warm"


METALS = {
    "tideglaze": Finish(
        "cobalt", "pale", "blue", "brass", "wine", "timber", "orange", "warm", "pale", "cyan"
    ),
    "saltstill": Finish(
        "shadow", "hull", "cobalt", "steel", "blue", "steel", "brass", "cyan", "pave", "white"
    ),
    "leaftea": Finish(
        "timber", "pale", "blue", "brass", "cobalt", "timber", "bronze", "warm", "pale", "white"
    ),
    "rainfruit": Finish(
        "shadow", "timber", "wine", "bronze", "blue", "timber", "orange", "warm", "pave", "white"
    ),
    "chartroom": Finish(
        "cobalt", "pale", "bronze", "brass", "blue", "timber", "steel", "white", "pale", "cyan"
    ),
    "clockwork": Finish(
        "shadow", "brass", "cobalt", "steel", "timber", "timber", "bronze", "white", "pale", "warm"
    ),
    "ropeyard": Finish(
        "cobalt", "timber", "pale", "bronze", "wine", "timber", "orange", "warm", "pave", "cyan"
    ),
    "seedbank": Finish(
        "blue", "hull", "shadow", "steel", "brass", "steel", "orange", "white", "pale", "cyan"
    ),
    "soundings": Finish(
        "cobalt", "steel", "pale", "brass", "orange", "steel", "blue", "cyan", "pave", "white"
    ),
    "loftworks": Finish(
        "shadow", "hull", "timber", "brass", "wine", "timber", "orange", "warm", "pave", "white"
    ),
}


def casing(p, line, w, d, coat, cut=0.023, *, smooth=False, guide=(0.0, 1.0, 0.0)):
    """A bent extrusion. The profile has width in the drawing plane."""
    if p.collision:
        profile = np.array([[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]]) * [w, d]
    else:
        profile = edge(w, d, min(cut, 0.327 * min(w, d)))
    p.loft(sweep(line, profile, guide=guide), coat, smooth=smooth)


def fold(p, section, lower, upper, a, b, coat, back=None, rim=None):
    """Laminated front elevation. Lower and upper can vary at each X."""
    x = np.asarray(section)
    front = np.stack([point(x, a, lower), point(x, a, upper)])
    rear = np.stack([point(x, b, lower), point(x, b, upper)])
    p.ribbon(front, rear, coat, back, rim)


def fit(p, pos, r, metal, *, n=8, side=(0.0, -1.0, 0.0), edge=None):
    """A seated polygonal ferrule. Position is on the existing surface."""
    w = p.place(pos, axes=frame(side))
    w.disc((0.0, 0.0, 0.134 * r), r, 0.681 * r, metal, n, 0.0)
    if edge is not None:
        w.disc((0.0, 0.0, 0.48 * r), r * 0.664, 0.378 * r, edge, n, 0.0)


def hose(p, a, b, d, coat, rim, n=8):
    """A sleeved straight riser between the two supplied mounting centres."""
    p.rod(a, b, d, coat, n)
    a, b = np.asarray(a), np.asarray(b)
    size = np.linalg.norm(b - a)
    for t in (0.037, 0.963):
        q = p.place(a + (b - a) * t, axes=frame(b - a))
        q.disc((0.0, 0.0, 0.0), d * 1.461, min(size * 0.109, d * 1.64), rim, n, 0.023 * d)


def portal_curve(g, u):
    """Cut of the main soffit expressed in normalized span."""
    t = np.abs(u)
    if g.family == "tideglaze":
        return (1.0 - t**2) ** 0.605
    if g.family == "saltstill":
        return np.interp(t, [0.0, 0.411, 0.761, 1.0], [0.917, 1.0, 0.831, 0.0])
    if g.family == "leaftea":
        return 0.28 * (1.0 - t**4) ** 0.637 + 0.72 * (1.0 - t) ** 1.69
    if g.family == "rainfruit":
        return (1.0 - t * t) ** 0.571 * (0.618 + 0.473 * np.sin(pi * t) ** 2)
    if g.family == "clockwork":
        return np.interp(
            t, [0.0, 0.29, 0.412, 0.532, 0.827, 0.927, 1.0], [1.0, 0.936, 0.819, 0.553, 0.475, 0.224, 0.0]
        )
    if g.family == "ropeyard":
        return (0.94 - 0.206 * u) * np.cos(0.5 * pi * u) ** 0.693
    if g.family == "seedbank":
        return 0.49 * (1.0 - t * t) ** 0.51 + 0.471 * np.cos(1.59 * pi * t) ** 2 * (1.0 - t**3)
    if g.family == "soundings":
        return np.interp(t, [0.0, 0.514, 0.728, 0.951, 1.0], [1.0, 0.933, 0.666, 0.436, 0.0])
    if g.family == "chartroom":
        return (1.0 - t * t) ** 0.817
    return np.interp(u, [-1.0, -0.612, 0.328, 0.778, 1.0], [0.0, 0.707, 1.0, 0.811, 0.0])


def head(p, g, x0, x1, z, top, base, *, surround=False, reverse=False):
    """Layered arch and a channel for a single strip of light.

    The wall origin is on the post centre line. Feed an exact jamb
    width here even when two mirrored frames share the post.
    """
    c = METALS[g.family]
    y = 0.093 if not surround else 0.119
    count = 13 if p.collision else 25
    t = np.linspace(-1.0, 1.0, count)
    if g.family == "loftworks":
        t = np.array([-1.0, -0.612, 0.328, 0.778, 1.0])
    if g.family == "saltstill":
        t = np.array([-1.0, -0.761, -0.411, 0.0, 0.411, 0.761, 1.0])
    if g.family == "clockwork":
        t = np.array(
            [-1.0, -0.927, -0.827, -0.532, -0.412, -0.29, 0.0, 0.29, 0.412, 0.532, 0.827, 0.927, 1.0]
        )
    if g.family == "soundings":
        t = np.array([-1.0, -0.951, -0.728, -0.514, 0.0, 0.514, 0.728, 0.951, 1.0])
    x = 0.5 * ((1.0 - t) * x0 + (1.0 + t) * x1)
    if reverse:
        t = -t
    z0 = z + (top - z) * portal_curve(g, t)
    if not surround:
        z0 = z + 0.81 * (z0 - z)
    if p.collision:
        fold(p, x, z0, base, -y, y, c.body)
        return
    fold(p, x, z0 + 0.118, base, -0.742 * y, 0.77 * y, c.body, c.lining, c.pin)
    fold(p, x, z0, z0 + 0.154, -y, y, c.shoe, c.shoe, c.pin)
    fold(p, x, z0 + 0.018, z0 + 0.117, -y - 0.052, -y + 0.029, c.pin)
    if surround:
        fold(p, x, z0 + 0.059, z0 + 0.091, -y - 0.069, -y - 0.045, c.lamp)
        fold(p, x, z0 + 0.158, z0 + 0.223, -y - 0.014, -y + 0.047, c.lining)
    else:
        for off in (-1.0, 1.0):
            line = point(x, y * off, z0 + 0.197)
            p.tube(line, 0.041, c.shoe, n=7)
        if g.width > 6:
            fold(p, x, z0 + 0.035, z0 + 0.064, -y - 0.061, -y - 0.036, c.lamp2)
    fold(p, x, z0 + 0.034, z0 + 0.099, 0.881 * y, y + 0.033, c.pin)


def vane(p, center, radius, count, coat, trim, wall, *, ellipse=1.0, sweep=0.31):
    """A recessed louvred rosette in the XY plane. Depth along Z."""
    a = p.place(center, axes=np.diag([1.0, ellipse, 1.0]))
    r = radius
    a.disc((0.0, 0.0, -0.077 * r), r, 0.231 * r, wall, n=18, b=0.038 * r)
    if p.collision:
        return
    ringwall(
        a,
        (0.0, 0.0, 0.0),
        [
            (r * 0.824, -0.018 * r),
            (r, -0.018 * r),
            (r, 0.078 * r),
            (0.963 * r, 0.122 * r),
            (0.851 * r, 0.121 * r),
            (0.824 * r, 0.074 * r),
        ],
        [wall, coat, trim, coat, trim, wall],
        n=24,
    )
    a.disc((0.0, 0.0, 0.068 * r), 0.263 * r, r * 0.203, trim, 14, r * 0.016)
    a.disc((0.0, 0.0, 0.157 * r), 0.168 * r, r * 0.078, coat, 14, r * 0.016)
    t = np.linspace(0.0, 1.0, 5)
    v = np.linspace(-1.0, 1.0, 3)[:, None]
    for k in range(count):
        theta = 2 * pi * k / count + sweep * t**2 + v * (0.684 + 0.141 * t) * pi / count
        r0 = r * (0.22 + t * 0.624)
        h = r * (0.084 + 0.023 * t - 0.034 * v - 0.037 * v * v)
        cap = point(r0 * np.cos(theta), r0 * np.sin(theta), h)
        a.ribbon(cap, cap - [0.0, 0.0, 0.068 * r], coat, wall, trim)
    hoop(a, (0.0, 0.0, 0.123 * r), 0.882 * r, 0.882 * r, 0.025 * r, trim, n=24, lathe=6)


def bead(p, xyz, w, h, coat, *, n=10):
    """Small forged or glazed terminal, beveled at both poles."""
    prof = [
        (-0.5 * h, 0.108 * w),
        (-0.339 * h, 0.398 * w),
        (-0.032 * h, 0.5 * w),
        (0.289 * h, 0.423 * w),
        (0.5 * h, 0.135 * w),
    ]
    p.pot(xyz, prof, coat, n=n)


def lamp_colour(rgb):
    return "warm" if rgb[0] > 0.95 else "cyan" if rgb[0] < 0.77 else "white"
