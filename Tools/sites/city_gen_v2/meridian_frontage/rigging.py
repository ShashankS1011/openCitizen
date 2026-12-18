"""The sailmaker's loft. Two bent sample rigs gather around a stepped mast.

Outer ribs, lower hem and the double-sided fabric return share UV metres.
The two drying galleries face opposite directions for an unobstructed view
through the moving rigging gaps. The structure itself is fixed.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import frame, path, point
from ..meridian_beacons.atelier import hoop, ringwall
from . import meridian
from .joinery import METALS, fit, hose
from .lofts import room, shoulders, vent

MAST = -1.954


def foil(p, c, corners, body, swell, *, short=False, invert=False):
    """Ruled edges, catenary seams and a closed cloth thickness."""
    a, b, d, e = np.asarray(corners, dtype=float)

    def at(t, u):
        t, u = np.broadcast_arrays(t, u)
        off = np.sin(t * pi)
        low = a + u[..., None] * (b - a)
        high = d + u[..., None] * (e - d)
        guide = low + t[..., None] * (high - low)
        x = 0.193 * off * (0.471 - u)
        z = 0.134 * np.sin(u * pi) * (2 * t - 1.0)
        fore = -swell * (0.39 * off + 0.61 * np.sin(u * pi)) + 0.038 * off * np.sin(10 * pi * u)
        return guide + point(x, fore, z)

    nu, nv = (6, 8) if p.collision else (15, 21)
    u = np.linspace(0.0, 1.0, nu)
    t = np.linspace(0.0, 1.0, nv)[:, None]
    face = at(t, u)
    p.ribbon(face, face + [0.0, 0.083, 0.0], body, c.body, c.pin)
    if p.collision:
        return
    for rim in (face[0], face[-1], face[:, 0], face[:, -1]):
        p.tube(rim + [0.0, 0.029, 0.0], 0.068, c.pin, n=7)
    for edge in (0.079, 0.894):
        v = np.linspace(edge, edge + 0.046, 3)
        panel = at(t, v)
        p.ribbon(
            panel - [0.0, 0.031, 0.0],
            panel + [0.0, 0.036, 0.0],
            c.accent if body != c.accent else c.body,
            c.shoe,
            c.pin,
        )
    for i, h in enumerate(np.linspace(0.128, 0.874, 5 if short else 8)):
        fold = h + 0.017 * np.sin(pi * u)
        line = at(fold, u)
        p.tube(line, 0.023, c.shoe if i % 3 == 0 else c.counter, n=6)
        if i == 2 or (not short and i == 5):
            v = at(fold - 0.039, u)
            q = np.stack([v, line])
            p.ribbon(
                q - [0.0, 0.019, 0.0],
                q + [0.0, 0.021, 0.0],
                c.heat if not invert else c.lining,
                c.shoe,
                c.pin,
            )
    for v in (0.0, 1.0):
        points = at(np.linspace(0.073, 0.913, 7), v)
        for pos in points:
            fit(p, pos - [0.0, 0.024, 0.0], 0.059, c.shoe, n=8, edge=c.pin)


def masthead(p, g, c):
    deck = g.landing
    # X, Y and Z of the four deck hardpoints.
    p.pot(
        (MAST, 0.0, 0.0),
        [
            (deck - 0.163, 0.573),
            (deck + 0.224, 0.558),
            (deck + 0.377, 0.318),
            (deck + 2.86, 0.259),
            (g.roof + 0.104, 0.236),
            (g.height - 0.644, 0.194),
            (g.height - 0.399, 0.28),
            (g.height - 0.108, 0.271),
            (g.height, 0.177),
        ],
        c.shoe if p.collision else [c.shoe, c.pin, c.lining, c.shoe, c.body, c.pin, c.lamp, c.shoe],
        n=12 if p.collision else 18,
    )
    for h in (deck + 2.827, g.roof + 0.311, g.height - 0.409):
        q = p.place((MAST, 0.0, h))
        q.rod((0.0, -1.227, 0.0), (0.0, 1.24, 0.0), 0.123, c.pin, 8)
        if not p.collision:
            q.disc((0.0, 0.0, 0.0), 0.318, 0.254, c.lining, n=12)
            for side in (-1.0, 1.0):
                q.place((0.0, 1.131 * side, 0.0), roll=90.0).disc(
                    (0.0, 0.0, 0.0), 0.159, 0.213, c.shoe, 12, 0.023
                )
    for s in (-1.0, 1.0):
        q = p.place((0.0, s * 1.082, 0.0), yaw=180 if s > 0 else 0.0, mirror=s > 0.0)
        q.brace((MAST, 0.0, deck - 0.069), (MAST, 0.0, g.height - 0.471), 0.142, 0.179, c.shoe, bevel=0.0)
        q.brace((-5.277, 0.0, deck - 0.076), (MAST, 0.0, g.height - 0.447), 0.121, 0.131, c.shoe, bevel=0.0)
        if p.collision:
            continue
        hose(q, (MAST - 0.296, 0.0, deck + 0.017), (MAST, 0.0, g.height - 0.49), 0.051, c.pin, c.lining, n=7)
        q.rod((MAST, 0.0, g.height - 0.424), (5.308, 0.107, g.roof + 0.123), 0.044, c.pin, n=7)
        q.brace(
            (-5.673, 0.0, deck - 0.132), (-5.022, 0.0, deck + 0.971), 0.184, 0.238, c.lining, bevel=0.031
        )
        for j in range(10):
            z = deck + 0.663 + 0.799 * j
            q.rod((MAST - 0.078, 0.0, z), (MAST, 0.876, z), 0.037, c.pin, n=7)


def yard(p, g, c):
    a = p.place((0.0, 0.0, g.landing))
    # The left bay remains open through both levels. A curved crib
    # and two tighteners set the lower corners of the test cloth.
    for sign in (-1.0, 1.0):
        q = a.place((0.0, 1.079 * sign, 0.0))
        q.brace((-5.556, 0.0, 0.224), (MAST, 0.0, 0.394), 0.286, 0.239, c.shoe, bevel=0.0)
        for x in (-5.38, -2.409):
            q.tile((x, 0.0, 0.183), (0.466, 0.548, 0.39), c.pin, 0.089, 0.0 if p.collision else 0.028, 1)
            if not p.collision:
                q.place((x, 0.0, 0.394), roll=90.0).disc((0.0, 0.0, 0.0), 0.179, 0.366, c.shoe, n=12)
        if not p.collision:
            for z, sep in ((0.842, 0.814), (1.221, 0.692)):
                q.rod((-5.39, 0.0, z), (-4.32, 0.0, sep + 0.423), 0.036, c.pin, n=6)
    q = p.place((0.0, 0.0, 0.0))
    foil(
        q,
        c,
        [(-5.396, -1.104, 4.432), (-2.168, -1.16, 4.53), (-2.242, -1.081, 14.136), (-1.782, -1.058, 14.21)],
        c.body,
        0.696,
    )
    # A shorter, darker reefed sample on the return walk. The entire
    # back of the specimen remains visible from the gap between the two.
    b = p.place(yaw=180.0, mirror=True)
    foil(
        b,
        c,
        [(-5.169, -1.084, 4.417), (-1.991, -1.123, 4.536), (-3.53, -1.089, 9.925), (-1.857, -1.084, 10.921)],
        c.accent,
        0.627,
        short=True,
        invert=True,
    )
    foil(
        p,
        c,
        [
            (MAST, -1.064, g.roof + 0.303),
            (5.386, -1.043, g.roof + 0.117),
            (-1.894, -1.079, 14.229),
            (4.798, -1.033, 11.136),
        ],
        c.body,
        0.629,
        short=True,
    )
    # The rear broadside carries a smaller folded shade behind its
    # primary twin, leaving daylight through the diagonal edge.
    foil(
        b,
        c,
        [
            (-1.912, -1.029, g.roof + 0.277),
            (4.993, -1.033, g.roof + 0.096),
            (-1.875, -1.091, 12.917),
            (4.913, -1.021, 11.133),
        ],
        c.lining,
        0.471,
        short=True,
    )
    for s in (-1.0, 1.0):
        b = p.place((0.0, s * 1.044, g.roof))
        b.brace((-2.166, 0.0, 0.269), (5.51, 0.0, 0.121), 0.177, 0.147, c.shoe, bevel=0.0)
        b.brace((3.773, 0.0, -0.217), (5.323, 0.0, 0.097), 0.172, 0.251, c.pin, bevel=0.0)


def sail(p, g):
    c = METALS[g.family]
    a, b, h = g.levels
    low = p.place((1.986, 0.11, 0.0), yaw=-1.83)
    room(low, g, shoulders(7.119, 3.139, (0.832, 0.631)), a, b, visor=True)
    above = p.place((1.342, -0.12, 0.0), yaw=3.68)
    room(above, g, shoulders(6.476, 2.966, (0.721, 0.863)), b, h, 1, visor=True)
    masthead(p, g, c)
    yard(p, g, c)
    vent(p.place((1.119, 0.04, h)), 2.411, 1.377, c)
    for s in (-1.0, 1.0):
        a = p.place((0.0, 0.0, 0.0), yaw=0.0 if s < 0 else 180.0, mirror=s > 0.0)
        axis = path(
            (5.63, -1.747, g.landing - 0.684),
            (5.727, -1.783, 6.831),
            (5.348, -1.872, 8.196),
            (4.943, -1.661, 10.245),
            (3.846, -0.834, 10.946),
            n=10 if p.collision else 19,
        )
        a.oval_bar(axis, 0.284, 0.329, c.shoe, n=8)
        if p.collision:
            continue
        a.tube(axis - [0.0, 0.131, 0.0], 0.069, c.pin, n=7)
        a.tube(axis - [0.053, 0.181, 0.0], 0.041, c.lamp, n=7)
        for i in (2, 8, 12, 15):
            d = axis[i + 1] - axis[i - 1]
            a.place(axis[i], axes=frame(d)).disc((0.0, 0.0, 0.0), 0.234, 0.176, c.pin, n=10, b=0.019)
            a.brace(axis[i], axis[i] + [-0.601, 0.55, 0.114], 0.16, 0.158, c.lining, bevel=0.0)
        # A roll of fibre above the loading deck. Ends are open
        # around a captured guide, tied off through two bearings.
        q = a.place((1.416, -1.77, 7.392), pitch=90.0)
        ringwall(
            q,
            (0.0, 0.0, 0.0),
            [(0.13, -2.48), (0.258, -2.48), (0.258, 2.48), (0.13, 2.48)],
            [c.pin, c.body, c.pin, c.shoe],
            n=14,
        )
        q.rod((0.0, 0.0, -2.601), (0.0, 0.0, 2.601), 0.098, c.shoe, n=9)
        for t in (-2.443, -1.773, -1.656, 0.459, 0.581, 2.391):
            hoop(q, (0.0, 0.0, t), 0.258, 0.258, 0.027, c.accent, n=16, lathe=6)
        for x in (-1.081, 3.928):
            a.brace((x, -1.289, 7.019), (x, -1.778, 7.408), 0.176, 0.234, c.shoe, bevel=0.017)


def build(p, g):
    {"chartroom": meridian.build, "loftworks": sail}[g.family](p, g)
