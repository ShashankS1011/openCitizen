"""Upper screens and overhanging cedar bays for the taller courts."""

from math import pi

import numpy as np

from .bench import bay, face, louvers, panel, plank, rail, rosette, spring, vent


def _weave(p, w, depth, bottom, top, coat, spacing=0.173):
    # Opposed timber splines bed in the frame. Alternating depths leave
    # small shaded diamonds through which the second layer reads.
    mid = (top + bottom) * 0.5
    h = top - bottom
    pitch = w / round(w / spacing)
    for hand in (-1.0, 1.0):
        y = depth + hand * 0.014
        for a in np.arange(-0.5 * (h + w) + pitch * 0.57, 0.5 * (h + w), pitch):
            t0 = max(-0.5 * h, -0.5 * w - a)
            t1 = min(0.5 * h, 0.5 * w - a)
            if t1 - t0 > 0.09:
                p.brace(
                    (hand * (a + t0), y, mid + t0),
                    (hand * (a + t1), y, mid + t1),
                    0.035,
                    0.032,
                    coat,
                    up=(0.0, 1.0, 0.0),
                    bevel=0.0,
                )


def _shutter(p, w, colour, strip, openwork):
    """Double face shutters. The slits are undercut in three dimensions."""
    panel(p, 0.0, 0.01, 5.625, w + 0.026, 0.082, 2.138, "timber", 0.012, 0.003, 1)
    panel(p, 0.0, 0.056, 5.557, w - 0.078, 0.027, 1.85, "coal", 0.018, 0.005, 1)
    half = w * 0.5
    for s in (-1.0, 1.0):
        panel(p, s * (half - 0.04), 0.102, 5.627, 0.089, 0.129, 2.126, "cedar", 0.008, 0.003, 1)
    panel(p, 0.0, 0.119, 6.587, w, 0.12, 0.128, strip, 0.012, 0.004, 1)
    plank(p, 0.0, 0.096, 4.671, w, 0.107, 0.13, "cedar")
    if openwork:
        vent(p, w - 0.167, 4.778, 5.958, 0.467, 0.076, 0.034, "coal")
        _weave(p, w - 0.183, 0.118, 4.735, 5.991, "cedar", 0.181)
        for k in np.linspace(0.0, pi, 11):
            p.rod((0.0, 0.101, 5.97), (0.465 * np.cos(k), 0.105, 5.97 + 0.47 * np.sin(k)), 0.017, "cedar", 6)
        rail(p, w - 0.179, 4.724, 5.98, 0.467, 0.143, 0.071, 0.075, colour, 0.012)
        plank(p, 0.0, 0.129, 5.985, w - 0.075, 0.099, 0.065, "cedar")
        rosette(p, 0.0, 0.178, 5.984, 0.106, strip)
        rosette(p, 0.0, 0.208, 5.984, 0.047, "brass", 6)
    else:
        louvers(p, w - 0.14, 0.122, 6.476, 4.747, 0.135, 29.0, "cedar")
        for s in (-1.0, 1.0):
            plank(p, s * (half - 0.104), 0.181, 5.61, 0.05, 0.047, 1.80, "timber")
        for z in (5.0, 6.219):
            panel(p, 0.0, 0.182, z, w - 0.132, 0.034, 0.075, strip, 0.012, 0.003, 1)
            for side in (-1.0, 1.0):
                rosette(p, side * (half - 0.101), 0.2, z, 0.033, "brass", 6)


def _bracket(p, u, reach, colour):
    q = p.place((u, 0.0, 0.0))
    # A thrust arc and an independent joist land on the stone console.
    path = np.array(
        [
            [0.0, 0.035, 3.089],
            [0.0, 0.116, 3.22],
            [0.0, 0.258, 3.419],
            [0.0, 0.514, 3.668],
            [0.0, 0.826, 3.824],
            [0.0, 1.087, 3.865],
        ]
    )
    path[:, 1] *= reach
    spring(
        q, path, [0.24, 0.22, 0.188, 0.17, 0.156, 0.152], 0.145, "timber", bevel=0.024, forward=(1.0, 0.0, 0.0)
    )
    panel(q, 0.0, 0.118, 3.481, 0.268, 0.31, 0.814, "cedar", 0.043, 0.018, 2)
    panel(q, 0.0, 0.177, 3.236, 0.319, 0.188, 0.138, colour, 0.018, 0.004, 1)
    q.tile((0.0, reach * 0.51, 3.892), (0.208, reach * 1.101, 0.195), "cedar", 0.024, 0.009, 1)
    q.tile((0.0, reach * 1.026, 3.89), (0.232, 0.088, 0.22), "timber", 0.018, 0.007, 1)
    rosette(q, 0.0, reach * 1.073, 3.89, 0.057, "brass", 6)


from .textiles import screen


def gallery(work, indigo=False):
    """Faceted bay with a deep projecting sill and carved joists."""
    p = work.art
    colour = "blue" if indigo else "clay"
    stripe = "brass" if indigo else "lime"
    for u in (-1.29, -0.63, 0.63, 1.29):
        _bracket(p, u, 0.889 if abs(u) > 1.0 else 1.14, colour)
    bay(
        p,
        [
            (3.922, 1.59, 0.91, 0.947, 0.254),
            (4.033, 1.711, 1.013, 1.056, 0.317),
            (4.117, 1.756, 1.045, 1.097, 0.322),
            (4.137, 1.735, 1.035, 1.073, 0.311),
        ],
        ["lime", colour, "timber"],
    )
    bay(p, [(4.115, 1.601, 0.978, 0.913, 0.282), (6.935, 1.601, 0.978, 0.913, 0.282)], "timber")
    points = [(-1.625, 0.003), (-1.625, 0.281), (-0.978, 0.933), (0.978, 0.933), (1.625, 0.281), (1.625, 0.003)]
    for j, (a, b) in enumerate(zip(points, points[1:])):
        q, w = face(p, a, b)
        plank(q, 0.0, 0.009, 4.371, w + 0.005, 0.135, 0.471, colour)
        for z in (4.189, 4.546):
            plank(q, 0.0, 0.089, z, w + 0.027, 0.097, 0.062, "cedar")
        if j in (0, 4):
            panel(q, 0.0, 0.058, 5.622, w, 0.095, 2.145, "cedar", 0.012, 0.004, 1)
        else:
            count = 2 if j == 2 else 1
            for x in (np.arange(count) + 0.5) * w / count - w * 0.5:
                cell = q.place((x, 0.0, 0.0))
                _shutter(cell, w / count, colour, stripe, j == 2)
                for u in (-0.287, 0.0, 0.287):
                    r = 0.096 if u == 0.0 else 0.054
                    rosette(cell, u, 0.078, 4.36, r, stripe, 4)
            plank(q, 0.0, 0.105, 6.733, w + 0.13, 0.22, 0.146, "timber")
    # The folded overhang has a deep shadow seam with a contrasting drip.
    bay(
        p,
        [
            (6.688, 1.77, 1.043, 1.133, 0.35),
            (6.758, 1.864, 1.101, 1.209, 0.378),
            (6.858, 1.866, 1.104, 1.212, 0.38),
            (6.882, 1.817, 1.078, 1.176, 0.37),
            (7.086, 1.659, 1.002, 1.029, 0.317),
            (7.142, 1.581, 0.991, 0.962, 0.304),
        ],
        ["timber", colour, stripe, "lime", "lime"],
    )
    for x, y in points[1:5]:
        q = p.place((x, y, 0.0))
        q.disc((0.0, 0.0, 5.348), 0.083, 2.452, "timber", 9, 0.002)
        for z in (4.216, 4.51, 6.632):
            q.disc((0.0, 0.0, z), 0.108, 0.095, colour, 10, 0.011)
            q.disc((0.0, 0.0, z + 0.033), 0.116, 0.026, "brass", 10, 0.003)
    if indigo:
        screen(p)
