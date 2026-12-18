"""Sound • tidal survey institute.

A pair of pressure ribs runs up from the landing. The longer one bends
over the observing deck. The circular instrument between the anemometer
mast and the library carries a second bearing on a different axis.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from .atelier import curve, hoop, ringwall, storey


def foil(p, height, controls, panels):
    """Tapered wing box and its individually seated photovoltaic laminates.

    Station values are X, Y, half width, chord, sweep. Positive X points
    out to sea, Y follows the chord. A butt joint closes each upper tip.
    """
    z0 = 5.31
    control = np.array(controls)

    def location(t, u, side, rise=0.0):
        t, u = np.broadcast_arrays(t, u)
        a = control.reshape((len(control),) + (1,) * t.ndim + (5,))
        while len(a) > 1:
            a = a[:-1] + t[..., None] * np.diff(a, axis=0)
        x, y, r, d, sweep = np.moveaxis(a[0], -1, 0)
        shape = 0.197 + 2.778 * u * (1.0 - u) + 0.077 * np.sin(np.pi * 2.0 * u)
        x = x + (u - 0.5) * sweep + side * (shape * r + rise)
        return point(x, y + d * (u - 0.5), z0 + t * (height - z0))

    rows = 20 if p.collision else 41
    cols = 5 if p.collision else 12
    t = np.linspace(0.0, 1.0, rows)[:, None]
    u = np.linspace(0.0, 1.0, cols)
    shape = np.concatenate([location(t, u, 1.0), location(t, u[::-1], -1.0)], axis=1)
    p.loft(shape, "hull")
    if p.collision:
        return

    t = np.linspace(0.00055, 0.998, rows)[:, None]
    for s in (-1, 1):
        # The reveal is shallow, with positive overlap on the wing box.
        for a, b, material in ((0.028, 0.163, "cobalt"), (0.198, 0.838, "shadow"), (0.862, 0.971, "steel")):
            u = np.linspace(a, b, 7 if a > 0.164 and a < 0.85 else 3)
            p.ribbon(location(t, u, s, 0.037), location(t, u, s, -0.072), material, flip=s < 0)
        for i in range(panels):
            lo = i / panels
            hi = (i + 1) / panels
            y0 = 0.231 if i % 5 else 0.246
            y1 = 0.816
            v = np.linspace(lo + 0.0023, hi - 0.0019, 5)[:, None]
            u = np.linspace(y0, y1, 8)
            c = "cell" if s > 0 or i % 5 else "blue"
            p.ribbon(location(v, u, s, 0.081), location(v, u, s, -0.036), c, "shadow", "steel", flip=s < 0)
            if i < panels - 1:
                p.tube(
                    location(hi, np.linspace(0.171, 0.852, 9), s, 0.052),
                    0.039,
                    "brass" if i % 4 == 0 else "hull",
                    6,
                )
        p.tube(location(t.ravel(), 0.091, s, 0.054), 0.041, "cyan" if s < 0 else "blue", 7)
        p.tube(location(t.ravel(), 0.18, s, 0.044), 0.052, "hull", 8)
        p.tube(location(t.ravel(), 0.854, s, 0.039), 0.063, "brass", 7)
        if s > 0:
            # Divide the collector into two bus runs. The heavier winding
            # leads up the blade from the foot. A clamped return forks
            # inboard to meet it at the narrow end.
            spine = t.ravel()

            def carrier(v):
                return 0.418 + 0.092 * np.sin(pi * v * 0.78) + 0.078 * v

            p.tube(location(spine, carrier(spine), s, 0.085), 0.068, "steel", 8)
            p.tube(location(spine, carrier(spine), s, 0.128), 0.042, "brass", 7)
            p.tube(location(spine, 0.797 - 0.137 * spine**1.67, s, 0.086), 0.035, "hull", 6)
            for i in range(2, panels - 2, 3):
                f = i / panels
                v = np.linspace(f - 0.011, f, 7)
                end = np.linspace(0, 1, 7)
                u = 0.862 + (carrier(f) - 0.862) * end
                p.tube(location(v, u, s, 0.112), 0.046, "steel", 7)
                tip = location(f, carrier(f), s, 0.117)
                h = p.place(tip, pitch=90)
                h.disc((0.0, 0.0, -0.018), 0.158, 0.208, "cobalt", 10, 0.032)
                h.disc((0.0, 0.0, 0.086), 0.092, 0.047, "cyan", 10, 0.016)


def gimbal(p):
    # Site X crosses the bearing. The observed plane is nearly vertical,
    # leaning toward the harbour to make the tilt visible from below.
    a = p.place((-3.94, -0.031, 34.74), roll=79.0)

    def lathe(frame, inner, outer, h, edge, metal):
        b = outer - inner
        k = 0.5 * h
        if frame.collision:
            ringwall(frame, (0.0, 0.0, 0.0), [(inner, -k), (outer, -k), (outer, k), (inner, k)], edge, 28)
        else:
            profile = [
                (inner + 0.102 * b, -k),
                (outer - 0.108 * b, -k),
                (outer, -0.63 * k),
                (outer, 0.63 * k),
                (outer - 0.108 * b, k),
                (inner + 0.102 * b, k),
                (inner, 0.76 * k),
                (inner, -0.76 * k),
            ]
            ringwall(
                frame, (0.0, 0.0, 0.0), profile, [edge, metal, metal, metal, edge, metal, "shadow", metal], 56
            )

    lathe(a, 3.292, 3.988, 1.325, "hull", "cobalt")
    b = a.place(pitch=-25.0)
    lathe(b, 2.432, 2.938, 0.926, "steel", "brass")
    c = b.place(roll=51.0)
    lathe(c, 1.717, 2.134, 0.562, "hull", "blue")
    for sign in (-1.0, 1.0):
        end = 4.771 if sign < 0 else 5.48
        a.rod((3.48 * sign, 0.0, 0.0), (end * sign, 0.0, 0.0), 0.46, "steel", n=14)
        b.rod((0.0, 2.63 * sign, 0.0), (0.0, 3.51 * sign, 0.0), 0.287, "bronze", n=12)
        c.rod((1.93 * sign, 0.0, 0.0), (2.58 * sign, 0.0, 0.0), 0.162, "blue")
    if p.collision:
        return
    for sign in (-1, 1):
        for q, ri, ro, hue, depth in (
            (a, 3.487, 3.779, "cyan", 0.677),
            (b, 2.558, 2.722, "warm", 0.476),
            (c, 1.832, 1.932, "cyan", 0.291),
        ):
            hoop(q, (0.0, 0.0, sign * depth), ri, ri, 0.047, hue, n=52)
            hoop(q, (0.0, 0.0, sign * depth), ro, ro, 0.043, "cobalt", n=52)
        for o, r, length in ((4.232, 0.655, 0.337), (4.659, 0.734, 0.369)):
            a.place((sign * o, 0.0, 0.0), pitch=90).disc((0.0, 0.0, 0.0), r, length, "brass", 24, 0.051)
        b.place((0.0, sign * 3.096, 0.0), roll=90).disc((0.0, 0.0, 0.0), 0.446, 0.144, "blue", 20, 0.016)
        for i in range(32):
            if i % 16 == 0:
                continue
            q = a.place(yaw=11.25 * i)
            q.block(
                (0.0, 3.831, 0.667 * sign), (0.069, 0.15 if i % 4 else 0.35, 0.134), "brass" if i % 4 else "steel"
            )
        for i in range(12):
            q = c.place(yaw=30.0 * i)
            q.block((0.0, 2.039, 0.284 * sign), (0.215, 0.114, 0.077), "cobalt")
    # Coupled pair of wire looms wound down the bearing.
    for i in (-1.0, 1.0):
        a.tube(
            path((4.55 * i, 0.22, 0.43), (4.68 * i, 0.96, 1.03), (3.82 * i, 1.61, 1.04), (3.49 * i, 1.65, 0.21)),
            0.082,
            "blue",
        )


def deck(p, g):
    # A raised diaphragm and field lens inside the roof parapet.
    x, y, z = -0.34, 0.45, g.roof
    a = p.place((x, y, z))
    if p.collision:
        a.disc((0.0, 0.0, 0.247), 2.518, 0.551, "steel", 22, 0.0)
        a.pot((0.0, 0.0, 0.41), [(0.0, 2.18), (0.781, 2.23), (1.75, 1.93), (2.103, 1.49)], "blue", 18)
    else:
        a.pot(
            (0.0, 0.0, 0.0),
            [(-0.106, 2.875), (0.129, 2.93), (0.332, 2.384), (0.391, 2.398), (0.572, 2.14)],
            ["hull", "cobalt", "white", "blue"],
            36,
        )
        a.pot(
            (0.0, 0.0, 0.0),
            [
                (0.434, 2.096),
                (0.652, 2.118),
                (0.752, 2.156),
                (1.79, 2.063),
                (1.834, 2.207),
                (2.021, 2.223),
                (2.356, 1.809),
                (2.514, 1.441),
            ],
            ["steel", "blue", "cell", "white", "steel", "cobalt", "hull"],
            36,
        )
        a.disc((0.0, 0.0, 2.511), 1.221, 0.077, "shadow", 36)
        a.pot((0.0, 0.0, 2.513), [(-0.03, 1.017), (0.146, 0.91), (0.317, 0.566), (0.391, 0.204)], "blue", 30)
        for i in range(18):
            b = a.place(yaw=20.0 * i)
            b.brace((2.171, 0.0, 0.65), (2.065, 0.0, 1.83), 0.104, 0.199, "hull", bevel=0.0)
            b.block((2.491, 0.0, 0.299), (0.261, 0.258, 0.141), "blue")
        for z0, r, coat in ((2.59, 1.101, "cyan"), (2.487, 1.62, "brass"), (0.202, 2.782, "steel")):
            hoop(a, (0.0, 0.0, z0), r, r, 0.059, coat, n=40)
    # Two upper walkouts with weather rails and split fairings.
    for s in (-1, 1):
        c = p.place((s * 4.296, 0.0, z), mirror=s < 0.0)
        c.pot(
            (0.0, 0.0, 0.0), [(-0.111, 1.668, 2.646), (0.272, 1.63, 2.598), (0.43, 1.437, 2.244)], "cobalt", n=14
        )
        if not p.collision:
            for k in (-1.0, 1.0):
                arc = point(
                    1.357 * np.cos(np.linspace(0.01, pi - 0.01, 15)),
                    k * 2.163 * np.sin(np.linspace(0.01, pi - 0.01, 15)),
                    1.61,
                )
                for q in arc[::2]:
                    c.rod(q - [0.0, 0.0, 1.23], q, 0.046, "steel", 6)
                c.tube(arc, 0.052, "steel", 6)
            for i in range(5):
                c.block((0.0, -0.652 + 0.322 * i, 0.468), (1.184, 0.244, 0.112), "cell")


def build(p, g):
    lower = [
        (-0.15, 0.24, 16.86, 10.74),
        (-0.01, -0.066, 17.12, 11.27),
        (0.146, -0.271, 17.29, 11.41),
        (0.463, -0.247, 16.97, 11.287),
        (1.04, -0.103, 15.55, 10.974),
    ]
    upper = [
        (4.781, 0.371, 8.61, 10.09),
        (4.789, 0.659, 8.38, 9.61),
        (4.753, 0.764, 8.04, 9.272),
        (4.612, 0.617, 7.99, 8.852),
        (4.373, 0.37, 7.92, 8.67),
        (4.044, 0.153, 7.87, 8.421),
    ]
    crown = [(-0.38, 0.0, 15.385, 7.764)]
    for i, (x, y, width, depth) in enumerate(lower + upper + crown):
        n = 18 if i < 5 or i == 11 else 12
        section = curve(width, depth, n, 0.742)
        storey(
            p.place((x, y, 0.0)),
            section,
            6.0 + i * g.pitch,
            g.pitch,
            g.family,
            i,
            solid=(4, 13) if n == 18 else (3,),
            lip=0.418 if i in (4, 11) else 0.276,
            cap="blue" if i in (3, 7, 10) else None,
        )
    foil(
        p.place(mirror=True),
        54.12,
        [
            (8.178, -0.752, 1.33, 9.622, -1.1),
            (10.53, -0.871, 0.95, 9.25, -0.4),
            (10.158, -0.55, 0.924, 8.29, -0.31),
            (8.39, 0.35, 0.749, 6.737, -1.064),
            (7.55, 0.29, 0.786, 6.12, -1.07),
            (7.73, 0.1, 0.711, 6.14, -1.295),
            (9.824, 0.34, 0.278, 2.135, -0.864),
        ],
        14,
    )
    foil(
        p,
        g.height,
        [
            (7.91, 0.87, 1.427, 9.32, -1.04),
            (10.21, 0.767, 1.28, 9.085, -0.561),
            (9.859, 0.136, 0.876, 8.82, 0.318),
            (9.38, -0.179, 0.936, 8.411, 0.924),
            (8.979, -0.318, 0.93, 7.289, 0.947),
            (9.157, -0.226, 0.741, 6.676, 0.732),
            (8.717, 0.63, 0.567, 4.735, 1.156),
            (0.826, 1.18, 0.175, 1.307, 0.884),
        ],
        16,
    )
    gimbal(p)
    deck(p, g)
    tidal_balcony(p)
    shoulder(p)


def tidal_balcony(p):
    """Two angled radio mirrors over the end of the lower roof."""
    a = p.place((-3.352, -0.1, 24.0))
    a.pot((0.0, 0.0, 0.0), [(-0.121, 2.86, 3.48), (0.26, 2.882, 3.508), (0.361, 2.64, 3.24)], "cobalt", 24)
    a.pot(
        (-0.813, 0.0, 0.12),
        [(0.04, 0.96), (0.46, 1.327), (0.98, 0.851), (1.144, 0.64)],
        "steel" if p.collision else ["steel", "blue", "brass"],
        22,
    )
    for sign in (-1.0, 1.0):
        a.brace((-0.813, 0.0, 1.021), (-0.752, sign * 1.593, 1.913), 0.429, 0.415, "blue", bevel=0.0)
        b = a.place((-0.752, sign * 1.593, 1.913), roll=-sign * 23, pitch=-32.0)
        b.pot(
            (0.0, 0.0, 0.0),
            [
                (-0.365, 0.43, 0.267),
                (-0.12, 1.156, 0.63),
                (0.357, 1.975, 1.163),
                (0.443, 2.03, 1.227),
                (0.481, 1.97, 1.179),
                (0.044, 1.194, 0.638),
                (-0.123, 0.411, 0.227),
            ],
            "hull" if p.collision else ["steel", "hull", "blue", "brass", "cell", "cobalt"],
            n=18 if p.collision else 32,
        )
        if not p.collision:
            hoop(b, (0.0, 0.0, 0.446), 1.988, 1.196, 0.043, "cyan", 32, 7)
            b.disc((0.0, 0.0, -0.103), 0.17, 0.097, "white")
            for d in (-1.0, 1.0):
                b.rod((0.0, 0.987 * d, 0.259), (0.0, 0.047 * d, 0.881), 0.044, "steel", 7)
            b.rod((1.64, 0.0, 0.247), (0.0, 0.0, 0.881), 0.037, "brass")
            b.disc((0.0, 0.0, 0.912), 0.157, 0.202, "brass", 14)
            b.disc((0.0, 0.0, 1.019), 0.083, 0.048, "white")
    if p.collision:
        return
    for c in (0.613, 0.983, 1.408):
        hoop(a, (0.0, 0.0, c), 2.568, 3.17, 0.054 if c > 1.0 else 0.024, "steel", 40, 7)
    for u in np.arange(20) * pi * 0.1:
        x, y = 2.568 * np.cos(u), 3.17 * np.sin(u)
        a.rod((x, y, 0.281), (x, y, 1.417), 0.044, "hull" if int(u * 5) % 2 else "cobalt", 7)
    # Leaning trusses connect the instrument platform to both keels.
    for sign in (-1, 1):
        for x0, x1, h in ((-8.894, -5.594, 21.38), (8.975, 6.08, 19.94)):
            a0 = (x0, 3.241 * sign, h)
            b0 = (x1, 3.097 * sign, 23.83)
            p.brace(a0, b0, 0.372, 0.489, "hull", bevel=0.041)
            p.brace(
                np.add(a0, [0.0, sign * 0.163, -0.111]),
                np.add(b0, [0.0, sign * 0.163, -0.111]),
                0.167,
                0.241,
                "blue",
                bevel=0.0,
            )


def shoulder(p):
    """Folded shades run across two whole levels. Their paired copper
    fins attach directly to the piers, with the broader shades to port.
    """
    if p.collision:
        return
    for rear in (False, True):
        a = p.place(yaw=180 if rear else 0)
        for i, (x0, x1, z, depth, sag) in enumerate(
            (
                (-8.13, 8.44, 9.124, 5.872, -0.348),
                (-8.63, 8.401, 16.62, 6.37, 0.679),
                (-6.78, 8.259, 23.43, 5.938, -0.751),
            )
        ):
            if rear:
                depth -= 0.327
            t = np.linspace(-1.0, 1.0, 29)
            x = 0.5 * (x0 + x1) + 0.5 * (x1 - x0) * t
            y = -depth * (1.0 - 0.472 * t**4)
            h = z + sag * (1.0 - t * t) + 0.126 * t
            rail = point(x, y, h)
            inboard = rail + point(-0.71 * t, 1.126 + 0.168 * np.abs(t), -0.187)
            # Rows run along the shade, columns from wall to street.
            grid = np.stack([inboard, rail], axis=1)
            a.ribbon(grid, grid - [0.0, 0.0, 0.148], "hull", "steel", "blue")
            a.tube(rail, 0.093, "hull", 9)
            a.tube(rail - [0.0, 0.0, 0.126], 0.057, "cyan" if i == 1 else "brass", 7)
            for j in (4, 8, 14, 20, 24):
                q = rail[j]
                anchor = q + [-0.57 * t[j], 1.311, -0.943]
                a.brace(anchor, q, 0.082, 0.136, "steel", bevel=0.0)
        for s in (-1.0, 1.0):
            line = path(
                (s * 7.536, -3.722, 5.446),
                (s * 8.722, -4.071, 11.49),
                (s * 9.471, -3.417, 15.0),
                (s * 8.637, -3.56, 20.96),
                n=18,
            )
            a.tube(line, 0.252, "hull", 10)
            a.tube(line + [0.0, -0.214, 0.0], 0.077, "blue", 7)
