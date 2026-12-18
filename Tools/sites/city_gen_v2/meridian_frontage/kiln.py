"""The pottery kilns and desalination loft, both on a six-metre bench.

The outer fire jacket and the still head have different cross sections.
Only the rolled steel back and cast mounting line are common to both.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop
from .joinery import METALS, fit, hose
from .lofts import room, shoulders, vent


def crown(q, h, c, *, small=False):
    """Fluted ceramic flue with an open, raked and rolled return lip."""
    factor = 0.418 if small else 0.917
    span = 0.59 if small else 1.176
    scale = 1.0 if not small else 0.784
    depth = 0.239 if small else 0.352
    n = 12 if q.collision else 32
    t = np.arange(n) * 2 * pi / n

    def turn(z, r, tilt=0.0, flute=0.0, offset=0.0):
        # The sine at the high side of the turning reaches one exactly.
        a = t + offset
        R = r * (1 + flute * np.cos(8 * a))
        return point(factor * R * np.cos(a), span * R * np.sin(a), z - (1.0 - np.sin(a)) * tilt)

    body = [
        turn(-0.14, 0.872),
        turn(0.23, 0.978),
        turn(0.449, 0.913),
        turn(h * 0.596, 0.864, flute=0.041, offset=0.121),
        turn(h * 0.709, 0.703, flute=0.036, offset=0.179),
        turn(h * 0.774, 0.702),
        turn(h - 0.449 * scale, 0.892, depth * 0.736),
        turn(h - 0.24 * scale, 0.961, depth * 0.918),
        turn(h - 0.126 * scale, 0.969, depth),
        turn(h, 0.889, depth),
        turn(h - 0.019 * scale, 0.733, depth),
        turn(h - 0.227 * scale, 0.712, depth * 0.933),
        turn(h * 0.736, 0.491),
        turn(h * 0.584, 0.612),
        turn(-0.14, 0.611),
    ]
    coats = [
        c.shoe,
        c.pin,
        c.lining,
        c.body,
        c.heat,
        c.body,
        c.lining,
        c.pin,
        c.shoe,
        c.body,
        c.heat,
        c.shoe,
        "shadow",
        "shadow",
        "shadow",
    ]
    q.loft([*body, body[0]], c.shoe if q.collision else coats, bottom=False, top=False)
    q.pot(
        (0.0, 0.0, h * 0.648),
        [(0.0, 0.641 * factor, 0.641 * span), (0.147, 0.628 * factor, 0.628 * span)],
        "shadow",
        16,
    )
    if q.collision:
        return
    # Flame bezel and the ribbed guide channel form a single receding mouth.
    for j, col in ((1, c.pin), (4, c.shoe), (6, c.heat), (8, c.pin), (11, c.lamp)):
        q.tube(body[j], 0.035 if j == 11 else 0.041, col, n=7, loop=True)
    for i in range(0, n, 2):
        loft = np.array([v[i] for v in body[2:8]])
        line = loft * np.array([1.028, 1.028, 1.0])
        q.tube(
            line,
            np.array([0.033, 0.056, 0.047, 0.05, 0.045, 0.024]) * scale,
            c.pin if i % 4 else c.shoe,
            n=7,
        )
    for j, rad in enumerate((0.596, 0.491, 0.313)):
        hoop(
            q,
            (0.0, 0.0, 0.648 * h + 0.139),
            rad * factor,
            rad * span,
            0.022,
            c.lamp if j == 1 else c.lining,
            n=20,
            lathe=6,
        )


def firing(p, g, c):
    """Offset work loft between two kilns, with a high heat return."""
    landing = g.landing
    q = p.place((-0.599, 0.041, 0.0), yaw=-3.1)
    room(q, g, shoulders(4.067, 2.102, (0.623, 0.393)), landing, g.roof, hidden=(2, 6), visor=True)
    a = p.place((1.914, -0.038, landing))
    crown(a, g.height - landing, c)
    b = p.place((-2.464, 0.373, landing))
    crown(b, g.height - landing - 1.121, c, small=True)
    vent(q.place((0.412, -0.299, g.roof)), 1.297, 0.699, c)
    axis = path(
        (-2.056, 0.271, 6.463),
        (-1.55, 0.262, 7.651),
        (0.393, 0.11, 7.854),
        (1.279, 0.17, 6.432),
        n=10 if p.collision else 23,
    )
    p.oval_bar(axis, 0.279, 0.292, c.pin, n=8)
    for pos in (axis[len(axis) // 4], axis[3 * len(axis) // 4]):
        x, y, _ = pos
        p.brace((x, y, g.roof - 0.044), pos, 0.188, 0.179, c.shoe, bevel=0.0)
        if not p.collision:
            p.tile((x, y, g.roof + 0.033), (0.37, 0.349, 0.139), c.pin, 0.052, 0.011, 2)
            p.tile((x, y, g.roof + 0.109), (0.284, 0.264, 0.101), c.lining, 0.032, 0.009, 1)
    if p.collision:
        return
    for side in (-1.0, 1.0):
        offset = np.array([0.0, side * 0.168, 0.023])
        p.tube(axis + offset, 0.054, c.heat if side < 0 else c.shoe, 7)
        p.tube(axis + offset - [0.0, 0.0, 0.086], 0.031, c.shoe, 6)
    for j in range(2, len(axis) - 1, 3):
        p.place(axis[j], pitch=np.degrees(np.arctan2(*(axis[j + 1] - axis[j - 1])[[0, 2]]))).disc(
            (0.0, 0.0, 0.0), 0.231, 0.091, c.shoe, n=12
        )
    # A folded kiln shield reaches back to the opening. The bimetal
    # return curls from the front sill to the roof of the firing hall.
    for side in (-1.0, 1.0):
        arm = path(
            (-2.638, side * 1.027, 3.232),
            (-2.735, side * 1.422, 4.309),
            (-2.442, side * 1.344, 5.847),
            (-1.555, side * 0.981, 6.104),
            (-0.621, side * 0.613, 6.037),
            n=16,
        )
        p.oval_bar(arm, 0.198, 0.259, c.lining, n=10)
        p.tube(arm + [0.0, side * 0.105, 0.0], 0.047, c.pin, 7)
        p.tube(arm + [0.0, side * 0.115, 0.071], 0.027, c.lamp2, 6)
    lip = path(
        (-2.569, -1.017, 4.921),
        (-2.619, -1.306, 4.031),
        (-1.868, -1.388, 3.463),
        (0.928, -1.458, 3.542),
        (1.577, -1.292, 3.943),
        (1.613, -0.962, 4.647),
        n=20,
    )
    p.tube(lip, 0.121, c.pin, 9)
    p.tube(lip + [0.0, -0.091, 0.0], 0.042, c.shoe, 8)
    for j in (3, 8, 14, 17):
        spot = lip[j]
        p.rod(spot, spot + [0.0, 0.424, 0.097], 0.073, c.shoe, n=8)
    q.block((0.0, -1.068, landing + 0.083), (2.866, 0.179, 0.165), c.lining)


def vessel(q, c):
    q.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.107, 0.778, 1.062),
            (0.268, 0.858, 1.151),
            (0.391, 0.806, 1.096),
            (2.237, 0.759, 0.984),
            (2.517, 0.787, 0.979),
            (2.668, 0.724, 0.963),
            (3.144, 0.645, 0.876),
            (3.331, 0.489, 0.735),
            (3.439, 0.383, 0.541),
            (3.643, 0.298, 0.391),
        ],
        c.shoe
        if q.collision
        else [c.shoe, c.pin, c.body, c.pin, c.lining, c.accent, c.body, c.lining, c.shoe],
        n=12 if q.collision else 24,
    )
    if q.collision:
        return
    for j, z in enumerate((0.393, 0.539, 2.098, 2.39, 2.556, 3.01, 3.33)):
        rx, ry = (
            (0.787, 1.076)
            if j < 2
            else (0.769, 0.981)
            if j < 5
            else (0.652, 0.874)
            if j == 5
            else (0.489, 0.735)
        )
        hoop(q, (0.0, 0.0, z), rx, ry, 0.049, c.pin if j % 3 else c.shoe, n=20)
    v = np.linspace(0.0, 1.0, 57)
    for angle in (0.0, pi):
        a = 2 * pi * 1.716 * v + angle
        line = point((0.843 - 0.062 * v) * np.cos(a), (1.114 - 0.119 * v) * np.sin(a), 0.396 + 1.79 * v)
        q.tube(line, 0.061, c.heat, n=7)
        q.tube(line - [0.0, 0.0, 0.071], 0.034, c.lining, n=6)
    for j in range(8):
        alpha = (j + 0.146) * pi / 4
        hose(
            q,
            (0.829 * np.cos(alpha), 1.113 * np.sin(alpha), 0.272),
            (0.744 * np.cos(alpha), 0.943 * np.sin(alpha), 2.522),
            0.067,
            c.shoe,
            c.pin,
        )
    a = q.place((0.0, -1.058, 1.327), roll=90.0)
    a.disc((0.0, 0.0, 0.0), 0.426, 0.224, c.shoe, 24, 0.038)
    a.disc((0.0, 0.0, 0.119), 0.341, 0.098, c.accent, 24, 0.028)
    hoop(a, (0.0, 0.0, 0.166), 0.29, 0.29, 0.027, c.lamp, n=24)
    for j in range(10):
        fit(a.place(yaw=36 * j), (0.365, 0.0, 0.098), 0.035, c.pin, n=6, side=(0.0, 0.0, 1.0))


def evaporator(p, g, c):
    """Uplifted saline-air collector. The gutters fall towards the tank."""

    def sample(t, u):
        x = -2.547 + 5.324 * t + (0.186 - 0.592 * t) * u * u
        y = (0.713 + 0.577 * np.sin(t * pi * 0.717) + 0.039 * t) * u - 0.058 * np.sin(t * pi)
        z = (
            6.945
            + 0.589 * (1.0 - t) ** 2
            + (g.height - 6.945 - 0.291) * t**2
            + 0.291 * u * u
            - 0.073 * np.sin(pi * t) * u
        )
        return point(x, y, z)

    count = 11 if p.collision else 26
    n = 7 if p.collision else 13
    t = np.linspace(0.0, 1.0, count)
    v = np.linspace(-1.0, 1.0, n)[:, None]
    face = sample(t, v)
    p.ribbon(face, face - [0.0, 0.0, 0.226], c.body, c.lining, c.pin)
    for sign in (-1.0, 1.0):
        p.brace(
            (sign * 1.697, sign * 0.291, g.roof - 0.143),
            sample(0.501 + 0.248 * sign, sign * 0.432) - [0.0, 0.0, 0.081],
            0.347,
            0.328,
            c.shoe,
            bevel=0.0,
        )
    p.brace(
        (-0.39, 0.0, g.roof - 0.064), sample(0.43, 0.0) - [0.0, 0.0, 0.086], 0.536, 0.491, c.shoe, bevel=0.0
    )
    if p.collision:
        return
    for sign in (-1.0, 1.0):
        # Inset capture faces deepen to the middle and are half a metre
        # clear of the outlet lip, leaving a solid return at both tips.
        for i in range(5):
            u = np.linspace(0.069, 0.917, 6)[:, None] * sign
            t1 = np.linspace(0.106 + 0.163 * i, 0.25 + 0.163 * i, 8)
            panel = sample(t1, u)
            p.ribbon(
                panel + [0.0, 0.0, 0.046], panel - [0.0, 0.0, 0.038], "cell", c.shoe, c.pin, flip=sign < 0
            )
        edge = sample(t, sign) - [0.0, 0.0, 0.101]
        p.tube(edge, 0.097, c.accent, n=8)
        p.tube(edge + [0.0, 0.042 * sign, -0.076], 0.048, c.shoe, n=7)
        p.tube(edge + [0.0, 0.069 * sign, -0.109], 0.022, c.lamp, n=6)
        # A pair of readable inverted branches under the lifting surface.
        foot = np.array([1.562, sign * 0.821, g.roof - 0.108])
        for t0 in (0.574, 0.873):
            end = sample(t0, sign * 0.734) - [0.0, 0.0, 0.111]
            p.brace(foot, end, 0.177, 0.253, c.body, bevel=0.027)
            p.rod(foot + [0.0, sign * 0.088, 0.0], end + [0.0, sign * 0.088, 0.0], 0.051, c.pin, n=8)
    center = sample(t, 0.0) - [0.0, 0.0, 0.268]
    p.tube(center, 0.123, c.shoe, n=9)
    for tt in np.linspace(0.12, 0.914, 8):
        q = sample(tt, v[:, 0]) - [0.0, 0.0, 0.211]
        p.tube(q, 0.062, c.pin, 7)


def drying(p, g, c):
    a = p.place((0.673, 0.014, 0.0), yaw=2.985)
    ring = shoulders(3.701, 2.121, (0.421, 0.461))
    room(a, g, ring, g.landing, g.roof, hidden=(6,), visor=True)
    vessel(p.place((-1.891, -0.019, g.landing)), c)
    evaporator(p, g, c)
    vent(a.place((0.441, -0.531, g.roof)), 1.318, 0.532, c, slots=5)
    for s in (-1.0, 1.0):
        q = p.place(yaw=0 if s < 0 else 180, mirror=s > 0)
        line = path(
            (2.642, -1.168, 3.127),
            (2.788, -1.292, 4.027),
            (2.75, -1.267, 4.996),
            (2.47, -1.182, 6.148),
            (2.316, -0.741, 7.322),
            (2.067, -0.268, 8.477),
            n=9 if p.collision else 19,
        )
        q.oval_bar(line, 0.208, 0.286, c.shoe, n=8)
        if p.collision:
            continue
        q.tube(line + [0.0, -0.119, 0.0], 0.044, c.pin, n=7)
        for j in (2, 6, 10, 14):
            q.brace(line[j], line[j] + [-0.314, 0.622, 0.0], 0.072, 0.121, c.pin, bevel=0.0)
        supply = path(
            (-1.91, -0.901, 5.473),
            (-1.403, -1.674, 4.133),
            (-0.827, -1.428, 3.614),
            (0.452, -1.093, 3.731),
            n=12,
        )
        q.tube(supply, 0.107, c.heat, 9)
        q.tube(supply + [0.0, -0.093, 0.08], 0.061, c.shoe, 7)
        q.tube(supply + [0.0, -0.08, -0.071], 0.037, c.accent, 7)


def build(p, g):
    draw = {"tideglaze": firing, "saltstill": drying}
    draw[g.family](p, g, METALS[g.family])
