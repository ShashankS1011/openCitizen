"""Blind rear elevation. Connect real plant back to the four roof pitches."""

from __future__ import annotations

from .metal import extrusion, panel, slot, grille, spar, hose
from .walls import cornice


def prism(q, s):
    """Paired pale shoulders on the wet-side exhaust banks."""
    panel(q, 0, 0, 6.638, 5.717, 0.106, 0.123, q.slate, 0.577)
    panel(q, 0, 0.061, 6.173, 5.288, 0.189, 0.094, q.graphite, 0.622)
    for j in range(3):
        x = (j - 1) * 1.737
        grille(q, x, 0.07, 1.449, 4.002, 0.274, s.cheek, 21)
    for j in (-1, 1):
        t = q.moved(side=j)
        extrusion(
            t,
            [(1.314, -2.546), (3.356, -1.223), (3.367, 2.776), (2.589, 2.355), (1.052, -2.258)],
            0.166,
            0.444,
            s.skin,
        )
        spar(t, (1.562, -2.078), (2.89, 1.77), 0.218, 0.44, 0.106, s.lip)
        spar(t, (1.827, -1.972), (2.933, 1.215), 0.066, 0.442, 0.069, s.signal)
    panel(q, 0, -2.606, 3.623, 0.782, 0.306, 0.313, s.cheek, 0.143, 0.059)
    slot(q, 0, -2.65, 2.435, 0.077, 0.617, s.lamp)


def quench(q, s):
    """Three copper insulated return ducts brace to a baffled condenser."""
    panel(q, 0, 1.575, 6.511, 2.819, 0.107, 0.27, s.skin, 0.318, 0.083)
    for x in (-1.465, 1.465):
        grille(q, x, 1.63, 2.733, 2.177, 0.378, s.cheek, 13)
    panel(q, 0, -1.334, 6.16, 2.804, 0.112, 0.136, q.graphite, 0.251)
    for k in range(3):
        x = 2.223 - 0.491 * k
        h = 0.036 - 0.36 * k
        hose(
            q,
            [
                (-x, -2.981),
                (-x, h - 0.462),
                (-x + 0.147, h - 0.176),
                (-x + 0.498, h),
                (x - 0.498, h),
                (x - 0.147, h - 0.176),
                (x, h - 0.462),
                (x, -2.981),
            ],
            0.447,
            0.334,
            s.cheek,
        )
    for u in (-1, 1):
        for z in (-1.538, -2.161):
            q.box(u * 1.746, z, 0.429, 2.103, 0.165, 0.451, q.slate)
            q.box(u * 1.746, z, 0.659, 1.941, 0.077, 0.063, s.lip)
    q.box(0, -1.218, 0.419, 0.412, 3.11, 0.536, s.skin)
    slot(q, 0, -1.484, 1.159, 0.107, 0.686, s.signal, True)


def tidal(q, s):
    """Layered heat shields feed the intake on the leeward side."""
    panel(q, 0, 0.074, 6.625, 5.918, 0.123, 0.14, s.skin, 0.386, 0.061)
    for k in range(5):
        h = (k - 2) * 1.064
        a = q.moved(0, h, 0.231)
        extrusion(
            a,
            [
                (-3.536, -0.829),
                (2.845, -0.269),
                (3.521, 0.469),
                (3.521, 0.819),
                (-2.911, 0.28),
                (-3.536, -0.449),
            ],
            -0.101,
            0.158,
            s.cheek if k % 2 else s.skin,
        )
        spar(a, (-2.643, -0.086), (3.14, 0.388), 0.088, 0.146, 0.075, s.lip)
    for u in (-1, 1):
        t = q.moved(2.772 * u, 0, 0.18)
        panel(t, 0, 0, 0.774, 6.243, 0.039, 0.351, q.graphite, 0.19)
        grille(t, 0, 0, 0.437, 5.623, 0.381, q.steel, 28)
    slot(q, 0, -2.295, 2.734, 0.062, 0.39, s.signal)


def plant(q, s):
    q.box(0, 7.941, 0.052, 31.979, 7.809, 0.143, q.graphite)
    cornice(q, s, 31.991, 8)
    for i in range(4):
        a = q.moved(x=8 * i - 12, side=(-1 if i >= 2 else 1))
        {"quench": quench, "prism": prism, "tidal": tidal}[s.type](a.moved(y=8.299), s)
        q1 = a.moved(y=4.305)
        panel(q1, 0, 0, 7.432, 1.872, -0.041, 0.339, s.skin, 0.287, 0.053)
        for x in (-1.567, 1.567):
            panel(q1, x, 0.04, 2.842, 1.123, 0.271, 0.117, s.cheek, 0.161)
            grille(q1, x, 0.04, 2.561, 0.854, 0.395, q.graphite, 5)
        q1.box(0, 0.877, 0.316, 6.973, 0.117, 0.593, q.steel)
        slot(q1, 0, 0.873, 5.889, 0.052, 0.603, s.lamp)
    for x in (-15.617, -8.0, 0.0, 8.0, 15.617):
        panel(q, x, 8.159, 0.716, 9.522, 0.117, 0.487, s.cheek, 0.132, 0.061)
        panel(q, x, 8.156, 0.388, 7.118, 0.589, 0.094, q.graphite, 0.123)
        slot(q, x, 8.741, 4.337, 0.057, 0.684, s.signal, True)
