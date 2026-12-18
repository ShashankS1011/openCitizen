"""Cast vestibules and sheltered crosswalks.

The jamb datum is the centre of the opening. The outside face points -Y.
All ribs are full solids and return into the heel, soffit or an adjacent rib.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_conservatory.casting import edge, sweep


def casing(p, line, w, d, coat, fillet=0.063, *, smooth=True):
    """Smooth along the arch, keep the bevels on the pressure face sharp."""
    shape = sweep(np.asarray(line), edge(w, d, fillet), guide=(0.0, 1.0, 0.0))
    if not smooth or p.collision:
        p.loft(shape, coat, smooth=False)
        return
    for j in range(shape.shape[1]):
        p.skin(shape[:, [j - 1, j]], coat)
    p.lid(shape[0], coat, flip=True)
    p.lid(shape[-1], coat)


def heel(p, col, foundry, through):
    w = 1.024 if through else 1.268
    d = 0.863 if through else 0.985
    radius = 0.106 if foundry else 0.277
    p.tile((0.0, 0.0, 0.296), (w, d, 0.561), col.structural, radius, 0.0, 1)
    if p.collision:
        return
    p.tile((0.0, 0.0, 0.156), (w + 0.076, d + 0.033, 0.274), col.casing, radius, 0.027, 2)
    p.tile((0.0, 0.0, 0.478), (w + 0.018, d + 0.029, 0.095), col.trim, radius, 0.017, 1)
    p.tile((0.0, 0.0, 0.615), (w * 0.898, d * 0.844, 0.196), col.casing, radius, 0.056, 1)
    p.block((0.0, -0.5 * d, 0.367), (w * 0.469, 0.036, 0.067), col.lamps)
    for s in (-1.0, 1.0):
        r = p.place((w * 0.313 * s, -0.5 * d + 0.038, 0.185), roll=90.0)
        r.disc((0.0, 0.0, 0.0), 0.064, 0.078, "steel", n=8)
        r.disc((0.0, 0.0, 0.039), 0.034, 0.042, col.structural, n=6)


def opening(p, g, col, through):
    w = 2.55 if through else 2.621
    k = 3.232 if through else 2.251
    crown = 4.567 if through else 4.299
    foundry = g.family == "crucible"
    if foundry:
        line = np.array(
            [
                (-w, 0.0, 0.014),
                (-w, 0.0, k),
                (-1.367, 0.0, crown - 0.371),
                (-1.114, 0.0, crown),
                (1.114, 0.0, crown),
                (1.367, 0.0, crown - 0.371),
                (w, 0.0, k),
                (w, 0.0, 0.014),
            ]
        )
    elif g.family == "orchard":
        bend = path(
            (-w, 0.0, 0.017),
            (-w * 0.912, 0.0, 1.675),
            (-w * 1.126, 0.0, 2.764 if not through else 3.277),
            (-w * 0.944, 0.0, 3.776 if not through else 4.34),
            (-1.509, 0.0, 3.654 if not through else 4.082),
            (-0.488, 0.0, 4.32 if not through else 4.417),
            (0.0, 0.0, 4.57 if not through else 4.716),
            n=10 if p.collision else 18,
        )
        line = np.concatenate((bend, bend[-2::-1] * [-1.0, 1.0, 1.0]))
    else:
        t = np.linspace(pi, 0.0, 12 if p.collision else 23)
        line = point(w * np.cos(t), 0.0, k + (crown - k) * np.sin(t))
        line = np.vstack(((-w, 0.0, 0.019), line, (w, 0.0, 0.019)))
    r = (0.605 if through else 0.668) if g.family == "orchard" else 0.762 if through else 0.939
    casing(p, line, r, 0.627, col.casing, 0.121, smooth=not foundry)
    for s in (-1.0, 1.0):
        heel(p.place((s * w, 0.0, 0.0)), col, foundry, through)
    # Keying shoe over the crown where it receives the roof deck.
    p.tile((0.0, 0.0, 0.5 * (crown + 5.341)), (1.377, 0.833, 5.37 - crown), col.structural, 0.173, 0.0, 1)
    if p.collision:
        return
    for side in (-1.0, 1.0):
        casing(p, line + [0.0, side * 0.316, 0.0], r * 0.639, 0.153, col.structural, 0.033, smooth=not foundry)
        casing(p, line + [0.0, side * 0.39, 0.0], 0.183, 0.078, col.trim, 0.013, smooth=not foundry)
        if side < 0:
            casing(p, line + [0.0, side * 0.431, 0.0], 0.063, 0.037, col.lamps, 0.007, smooth=not foundry)
        for a in (-1.0, 1.0):
            q = p.place((a * w, side * 0.367, 1.346), yaw=180.0 if side > 0 else 0.0)
            q.tile((0.0, 0.0, 0.0), (r * 0.493, 0.217, 0.876), col.lining, 0.071, 0.026, 2)
            q.block((0.0, -0.116, 0.0), (r * 0.336, 0.057, 0.714), col.structural)
            q.block((0.0, -0.147, 0.041), (0.063, 0.042, 0.483), col.lamps)
            q.block((0.0, -0.152, -0.243), (0.117, 0.067, 0.073), col.trim)
            for x in (-0.121, 0.121):
                q.block((x, -0.089, 0.012), (0.018, 0.053, 0.581), col.accent)
    for s in (-1.0, 1.0):
        # Narrow angled crossheads fill the shoulders without a false
        # façade or a text plate across the public entrance.
        start = np.array([s * 2.378, 0.0, k + 0.277])
        end = np.array([s * 1.116, 0.0, 5.271])
        if not foundry:
            start[2] = k + 0.484
        p.brace(start, end, 0.361, 0.282, col.lining, bevel=0.025)
        p.brace(start - [0.0, 0.149, 0.0], end - [0.0, 0.149, 0.0], 0.134, 0.196, col.trim, bevel=0.022)
    if foundry:
        for s in (-1.0, 1.0):
            q = p.place((w * s, -0.377, k), roll=90.0)
            q.disc((0.0, 0.0, 0.0), 0.352, 0.21, col.structural, 10, 0.033)
            q.disc((0.0, 0.0, 0.091), 0.244, 0.127, col.trim, 10, 0.016)
            q.disc((0.0, 0.0, 0.159), 0.114, 0.044, col.accent, 8, 0.009)


def sound(p, col):
    """Spray lip. Three deep folds meet the ribs behind the arch."""
    u = np.linspace(-1.0, 1.0, 15 if not p.collision else 7)[None, :]
    t = np.linspace(0.0, 1.0, 8 if not p.collision else 4)[:, None]
    top = point(
        u * (3.113 + 0.437 * t),
        (0.124 - 3.164 * t) + 0.769 * t * u * u,
        4.937 - 1.262 * u * u - 0.539 * t + 0.391 * t * t * u * u,
    )
    p.ribbon(top, top - [0.0, 0.0, 0.192], col.casing, col.structural, col.trim, flip=True)
    for s in (-1.0, 1.0):
        bow = path(
            (s * 2.66, 0.16, 1.861),
            (s * 2.62, 0.0, 2.804),
            (s * 2.798, -1.779, 3.359),
            (s * 2.897, -2.414, 3.662),
        )
        # Raises the cantilever over the arcade before reaching the walk.
        bow[:, 2] += np.sin(np.linspace(0.0, pi, len(bow))) * 0.424
        p.oval_bar(bow, 0.396, 0.37, col.casing, n=8, guide=(1.0, 0.0, 0.0))
        if p.collision:
            continue
        p.tube(bow + [0.0, 0.038, -0.17], 0.051, col.accent, 7)
        notch = path((s * 2.814, -0.057, 2.911), (s * 3.362, -0.68, 3.514), (s * 3.687, -2.0, 3.713))
        p.tube(notch, 0.117, col.trim, n=7)
        for i in range(5):
            dot = top[-1, 7 + int(s) * (i + 1)]
            end = dot + [0.0, 0.371, 5.369 - dot[2]]
            p.rod(dot, end, 0.051, "steel", 7)
            p.disc((end[0], end[1], 5.154), 0.091, 0.116, col.casing, n=8)
    if p.collision:
        return
    p.tube(top[-1] - [0.0, 0.0, 0.089], 0.126, col.casing, n=10)
    p.tube(top[-1] - [0.0, 0.069, 0.172], 0.048, col.lamps, n=8)
    for j in (1, 4, 7, 10, 13):
        p.tube(top[:, j] - [0.0, 0.0, 0.168], 0.119, col.trim if j == 7 else col.lining, 7)


def crucible(p, col):
    """Deep return jaws, a pair of dampers and pierced shield fins."""
    for s in (-1.0, 1.0):
        a = p.place(mirror=s < 0.0)
        front = np.array(
            [[0.071, -2.638, 4.344], [1.726, -3.083, 4.344], [2.624, -2.76, 3.915], [3.778, -2.266, 3.427]]
        )
        back = front * [0.94, 0.0, 0.61] + [0.0, 0.074, 2.419]
        top = np.stack((back, front))
        a.ribbon(top, top - [0.0, 0.0, 0.29], col.lining, col.structural, col.accent, flip=True)
        b = (2.737, -0.058, 2.865)
        c = (3.301, -2.09, 3.347)
        a.brace(b, c, 0.497, 0.528, col.casing, bevel=0.0)
        if p.collision:
            continue
        for i in range(3):
            end = front[i] + [0.0, 0.284, -0.14]
            a.brace(back[i] - [0.0, 0.0, 0.14], end, 0.232, 0.391, col.trim, bevel=0.021)
            a.brace(front[i], front[i + 1], 0.152, 0.123, "steel", bevel=0.018)
        for i in range(5):
            u = 0.077 + i * 0.19
            low = front[0] * (1.0 - u) + u * front[1]
            high = back[0] * (1.0 - u) + u * back[1]
            a.brace(high - [0.0, 0.0, 0.23], low - [0.0, 0.0, 0.27], 0.165, 0.162, col.casing, bevel=0.0)
            a.brace(
                low - [0.0, 0.0, 0.33],
                0.784 * low + 0.216 * high - [0.0, 0.0, 0.336],
                0.072,
                0.09,
                col.lamps,
                bevel=0.0,
            )
        for i in (-1.0, 1.0):
            o = [0.216 * i, 0.0, -0.183]
            a.rod(np.add(b, o), np.add(c, o), 0.091, "steel", 7)
        a.tile((2.127, 0.126, 3.918), (0.878, 0.507, 2.669), col.structural, 0.121, 0.026, 1)
        for j in range(5):
            z = 3.214 + 0.353 * j
            a.tile(
                (2.127, -0.161, z), (0.928, 0.622, 0.205), col.accent if j == 2 else col.lining, 0.046, 0.026, 1
            )


def orchard(p, col):
    """The portico flares into two lifted leaves on a branching trunk."""
    for s in (-1.0, 1.0):
        a = p.place(mirror=s < 0.0)
        stem = path(
            (2.851, 0.064, 0.06),
            (2.99, 0.139, 2.073),
            (2.994, 0.013, 3.547),
            (3.01, -0.781, 3.853),
            (2.173, -2.758, 4.021),
            n=12,
        )
        a.tube(stem, np.linspace(0.381, 0.192, len(stem)), col.lining, 9)
        t = np.linspace(0.0, 1.0, 10)[:, None]
        u = np.linspace(-1.0, 1.0, 9)[None, :]
        crown = 1.467 + 0.468 * np.sin(t * pi * 0.77)
        top = point(
            1.928 + crown * u,
            0.233 - t * 3.429 + 0.518 * u * u * t,
            4.834 - 0.527 * t - 0.142 * u + 0.272 * u * u - 0.266 * t * np.sin(u * pi),
        )
        a.ribbon(top, top - [0.0, 0.0, 0.162], col.casing, col.lining, col.accent, flip=True)
        if p.collision:
            continue
        a.tube(top[-1] - [0.0, 0.0, 0.071], 0.111, col.structural, n=9)
        a.tube(top[-1] - [0.0, 0.088, 0.068], 0.049, "warm", n=8)
        for j in (1, 3, 5, 7):
            a.tube(top[:, j] - [0.0, 0.0, 0.164], 0.081, col.accent if j == 3 else col.casing, 7)
            end = top[5, j] - [0.0, 0.0, 0.163]
            fork = path(stem[7], stem[8], end - [0.0, 0.0, 0.272], end, n=7)
            a.tube(fork, np.linspace(0.132, 0.074, len(fork)), col.lining, 7)
        a.tube(stem + point(-0.21, -0.141, np.linspace(0.122, 0.089, len(stem))), 0.094, col.structural, 7)
        root = path(
            (2.72, 0.064, 0.231), (3.21, 0.398, 2.637), (3.416, 0.731, 3.894), (3.691, 1.814, 5.301), n=13
        )
        a.tube(root, np.linspace(0.247, 0.194, len(root)), col.casing, n=9)
        for i in (0, 3, 7):
            dot = top[5, i]
            end = np.array([dot[0], dot[1] + 0.312, 5.217])
            a.rod(dot - [0.0, 0.0, 0.023], end, 0.067, col.trim, n=8)


def door(p, g, col):
    opening(p, g, col, False)
    dict(sound=sound, crucible=crucible, orchard=orchard)[g.family](p, col)


def concourse(p, g, col, rear):
    opening(p, g, col, True)
    for s in (-1.0, 1.0):
        a = p.place(mirror=s < 0)
        if rear:
            a.block((2.993, 0.038, 2.683), (0.747, 0.648, 5.349), col.structural)
            if not p.collision:
                a.block((3.139, -0.317, 2.636), (0.349, 0.096, 4.718), col.casing)
                a.block((3.149, -0.372, 2.641), (0.107, 0.051, 3.814), col.lamps)
        else:
            # Lift the bearing to the protected side of the outer walk.
            a.brace((2.551, 0.069, 3.487), (3.161, 2.71, 4.768), 0.521, 0.61, col.structural, bevel=0.0)
            if not p.collision:
                a.brace((2.593, 0.026, 3.291), (3.181, 2.661, 4.583), 0.197, 0.274, col.trim, bevel=0.028)
                a.rod((2.576, 0.173, 3.273), (3.181, 2.529, 4.386), 0.076, col.lamps, 7)
