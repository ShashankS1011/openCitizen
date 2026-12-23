"""Formal clothes made for the upper terraces, pleated over a headless dress form."""

from math import sin, cos, tau
from .details import disc, loop, sweep, tube
from .racks import back, bench, flank, lit_tray
from ..tenants50.shop import compact


def roll(q, form, skin, n=22):
    q.loft(
        [
            [(ox + w * cos(tau * j / n), oy + d * sin(tau * j / n), z) for j in range(n)]
            for z, w, d, ox, oy in form
        ],
        skin,
    )


def tunic(p, cloth, collar, edge, long=True):
    # Shoulder slope, standing collar and asymmetrical over-jacket above
    # a belt that holds separate hanging folds in the over-skirt.
    bodice = [
        (0.834, 0.183, 0.111, 0.0, 0.0),
        (0.968, 0.176, 0.128, 0.006, 0.0),
        (1.093, 0.147, 0.112, 0.013, 0.0),
        (1.188, 0.164, 0.124, 0.017, -0.009),
        (1.299, 0.184, 0.156, 0.024, -0.026),
        (1.411, 0.201, 0.121, 0.028, -0.009),
        (1.466, 0.215, 0.116, 0.031, 0.002),
        (1.509, 0.154, 0.092, 0.032, 0.001),
        (1.538, 0.101, 0.077, 0.031, 0.002),
    ]
    roll(p, bodice, cloth)
    roll(
        p,
        [
            (1.497, 0.117, 0.101, 0.032, 0.002),
            (1.607, 0.103, 0.098, 0.032, 0.0),
            (1.635, 0.114, 0.101, 0.032, 0.0),
        ],
        collar,
    )
    roll(p, [(1.607, 0.106, 0.098, 0.032, 0.0), (1.617, 0.115, 0.104, 0.032, 0.0)], edge)
    roll(p, [(1.017, 0.177, 0.138, 0.012, 0.0), (1.087, 0.168, 0.13, 0.013, 0.0)], collar)
    roll(p, [(1.03, 0.178, 0.141, 0.013, 0.0), (1.043, 0.178, 0.14, 0.013, 0.0)], edge)
    f = p.elevation(0.023, 0.0, 0.0)
    for side in (-1.0, 1.0):
        arm = p.moved(0.031, side=side)
        roll(
            arm,
            [
                (0.87, 0.061, 0.062, 0.308, -0.065),
                (0.967, 0.069, 0.062, 0.289, -0.042),
                (1.161, 0.071, 0.08, 0.244, 0.0),
                (1.331, 0.086, 0.09, 0.221, 0.013),
                (1.452, 0.083, 0.092, 0.195, 0.0),
                (1.474, 0.066, 0.079, 0.184, 0.0),
            ],
            cloth,
            15,
        )
        roll(arm, [(0.852, 0.067, 0.067, 0.309, -0.071), (0.919, 0.075, 0.072, 0.297, -0.056)], collar, 15)
        roll(arm, [(0.863, 0.069, 0.069, 0.306, -0.067), (0.878, 0.07, 0.071, 0.305, -0.063)], edge, 15)
        arm.cable(
            [
                (0.348, -0.108, 0.89),
                (0.311, -0.092, 1.027),
                (0.301, -0.054, 1.249),
                (0.237, -0.099, 1.424),
                (0.112, -0.062, 1.518),
            ],
            0.018,
            edge,
            6,
        )
        arm.cable([(0.174, -0.118, 1.267), (0.141, -0.093, 1.422), (0.106, -0.072, 1.514)], 0.041, collar, 7)
    p.cable(
        [(0.141, -0.058, 1.511), (0.054, -0.132, 1.417), (-0.091, -0.154, 1.297), (-0.117, -0.083, 1.116)],
        0.028,
        edge,
        7,
    )
    for i in range(4):
        disc(f.moved(0.059, 1.118 + i * 0.071, 0.073 + 0.014 * (3 - abs(i - 2))), 0.016, 0.077, edge, 8)
    if long:
        sections = [
            (0.147, 0.479, 0.304, 0.029, 0.051),
            (0.279, 0.397, 0.247, -0.003, 0.05),
            (0.544, 0.291, 0.187, -0.028, 0.028),
            (0.774, 0.231, 0.146, -0.019, 0.021),
            (0.923, 0.201, 0.139, 0.002, 0.006),
            (1.04, 0.165, 0.129, 0.013, 0.0),
        ]

        def ring(data, extra=0.0, dz=0.0):
            z, w, d, x, y = data
            out = []
            for i in range(48):
                t = tau * i / 48.0
                fluting = 1.0 + (0.086 if i % 2 else -0.054) * (1.24 - z)
                out.append(
                    (
                        x + (w + extra) * cos(t) * fluting,
                        y + (d + extra) * sin(t) * fluting,
                        z + dz + 0.064 * (1.04 - z) * sin(2 * t),
                    )
                )
            return out

        rows = [ring(v) for v in sections]
        p.loft(rows, cloth, False, False)
        p.loft([[*reversed(row)] for row in [ring(v, -0.007) for v in sections]], collar, False, False)
        p.band(ring(sections[0], -0.007), rows[0], edge)
        p.band(rows[-1], ring(sections[-1], -0.007), edge)
        p.loft([ring(sections[0], 0.002), ring(sections[0], 0.007, 0.057)], edge, False, False)
        for j in range(3, 48, 6):
            p.cable([v[j] for v in rows], 0.014, collar, 5)


def fit(r):
    q = lit_tray(r.case, 1.366, 0.704, r.frame, r.trim)
    q.drum(0.0, 0.0, 0.042, 0.251, 0.251, 0.089, r.trim, 20)
    q.drum(0.0, 0.0, 0.707, 0.041, 0.041, 1.33, q.graphite, 12)
    tunic(q.moved(y=-0.027, z=0.018, yaw=-12.0), q.wine, q.indigo, q.brass)
    q.solid(0.024, 0.0, 0.295, 0.834, 0.523, 0.598, cut=0.124)
    q.solid(0.0, 0.0, 1.027, 0.69, 0.348, 1.194, cut=0.066)
    # Fitting mirror surround. The open aperture exposes the sewing table.
    f = q.elevation(0.011, 0.233, 0.868)
    loop(f, 0.706, 0.037, 0.042, r.trim, 41, 1.245)
    loop(f.moved(z=0.025), 0.681, 0.014, 0.034, r.lens, 41, 1.269)
    for x in (-0.572, 0.572):
        f.box(x, -0.658, 0.037, 0.038, 0.699, 0.069, r.trim)
    p = bench(r, 0.766, 0.618, bays=2)
    for i in range(3):
        for j in range(4):
            # Folded volumes just touch vertically. Allow the selvedges
            # to slide out under the single binding strap.
            g = p.moved(
                (i - 1) * 0.619 + 0.009 * (j - 1), 0.011 * (j - 1), 0.053 + 0.108 * j, yaw=-3.0 + (i + j) % 5
            )
            g.box(
                0.0,
                0.0,
                0.0,
                0.538,
                0.401 - 0.018 * ((i + j) % 3),
                0.108,
                [p.indigo, p.wine, p.linen, p.hide][(i + j) % 4],
                cut=0.048,
                segments=3,
            )
        for sign in (-1.0, 1.0):
            p.box(
                (i - 1) * 0.619 + 0.091, 0.006 + 0.212 * sign, 0.214, 0.024, 0.019, 0.443, r.trim, cut=0.008
            )
        p.box((i - 1) * 0.619 + 0.091, 0.006, 0.433, 0.024, 0.437, 0.012, r.trim)
    # Short formal jackets hang on a freestanding rail, shoulders on a bow.
    p.box(0.0, 0.032, 1.872, 2.032, 0.057, 0.063, r.trim)
    for x in (-0.942, 0.942):
        p.box(x, 0.032, 0.928, 0.053, 0.052, 1.871, r.trim)
    for i, skin in enumerate((p.linen, p.indigo, p.hide)):
        g = p.moved((i - 1) * 0.62, z=0.442, yaw=9.0 * (i - 1))
        tunic(compact(g, 0.778), skin, r.top, r.trim, False)
        g.drum(0.027, 0.0, 1.281, 0.024, 0.024, 0.363, r.trim, 8)
        loop(g.elevation(0.022, 0.013, 1.427), 0.066, 0.016, 0.046, r.trim, 13)
    q = flank(r, False, z=1.855)
    q.plate(1.79, 2.183, 0.094, r.top, 0.161)
    for i in range(9):
        p = q.moved((i - 4) * 0.181, 0.0, 0.081)
        p.box(
            0.0,
            0.0,
            0.031,
            0.163,
            1.933 - 0.081 * (i % 4),
            0.066,
            (p.hide, p.indigo, p.linen, p.wine)[i % 4],
            cut=0.044,
        )
        p.box(0.0, 0.433, 0.064, 0.13, 0.078, 0.032, r.trim)
    f = back(r, z=2.811)
    f.box(0.0, 0.0, 0.039, 3.402, 1.238, 0.107, r.wall)
    for i in range(16):
        f.box(
            (i - 7.5) * 0.198,
            0.014,
            0.159,
            0.161,
            1.103,
            0.166,
            r.frame if i % 2 else r.top,
            cut=0.066,
            segments=2,
        )
    for i in range(5):
        q = r.inlay.moved((i - 2) * 0.323)
        for sign in (-1.0, 1.0):
            tube(q.moved(side=sign), ((0.0, -0.368), (0.158, 0.0), (0.0, 0.368)), 0.019, r.trim, 0.007)
    for i in range(3):
        t = r.bar.moved((i - 1) * 0.094)
        t.drum(0.0, 0.0, 0.058, 0.038, 0.038, 0.119, r.trim, 10)
        t.drum(0.0, 0.0, 0.061, 0.048, 0.048, 0.077, r.frame if i % 2 else t.linen, 10)
    for sign in (-1.0, 1.0):
        sweep(
            r.mark.moved(side=sign),
            ((0.0, 0.0), (0.156, 0.252), (0.179, -0.109), (0.0, 0.0)),
            0.027,
            r.tube,
            0.008,
            14,
        )
