"""A paired tide clock for the short allotments.

The large dial can be read from either walk. Its outer arc shelters the
pendulum in the gap next to a narrow keeper's loft. The same castings,
in a smaller size, sit on a rest in the open repair shop below.
"""

from __future__ import annotations

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop, ringwall
from .afterdeck import grate
from .benches import counter, rack
from .joinery import METALS, bead, casing, fit
from .lofts import room, shoulders, vent


def dial(p, c, r, phase, *, large=False):
    """An open escapement, face towards +Z in this frame."""
    a = p.place(axes=np.eye(3) * r)
    ringwall(
        a,
        (0.0, 0.0, 0.0),
        [(0.743, -0.056), (0.934, -0.056), (0.989, -0.006), (0.963, 0.074), (0.861, 0.112), (0.752, 0.057)],
        c.body if p.collision else [c.shoe, c.pin, c.lining, c.pin, c.body, c.shoe],
        n=(24 if large else 12) if p.collision else (54 if large else 24),
    )
    if p.collision:
        a.rod((0.0, 0.0, 0.0), (0.822, 0.0, 0.0), 0.062, c.shoe, n=6)
        return
    a.pot(
        (0.0, 0.0, 0.0),
        [(-0.117, 0.178), (-0.061, 0.212), (0.133, 0.21), (0.167, 0.154), (0.201, 0.109), (0.218, 0.101)],
        [c.pin, c.shoe, c.body, c.lamp2, c.pin],
        n=14,
    )
    hoop(a, (0.0, 0.0, 0.069), 0.756, 0.756, 0.031, c.shoe, 36 if large else 21, 6)
    hoop(a, (0.0, 0.0, 0.096), 0.903, 0.903, 0.021, c.lamp if large else c.heat, 36 if large else 23, 6)
    # Index wedges and the finer marks are separate elevations. The
    # narrow gap between the inner rim and each hour hand remains open.
    for j in range(12):
        b = a.place(yaw=30 * j)
        b.brace((0.0, 0.685, 0.052), (0.0, 0.937, 0.111), 0.077, 0.057, c.body, bevel=0.009)
        if large:
            b.block((0.0, 0.832, 0.117), (0.032, 0.157, 0.031), c.lamp2)
            b.disc((0.0, 0.731, 0.081), 0.043, 0.039, c.pin, n=7, b=0.0)
            for tick in (6, 12, 18, 24):
                b.place(yaw=tick).block((0.0, 0.839, 0.105), (0.023, 0.086, 0.033), c.shoe)
        if j % 2 == 0:
            brace = path(
                (-0.064, 0.122, -0.007),
                (0.267, 0.199, -0.038),
                (0.209, 0.599, -0.063),
                (0.0, 0.825, -0.017),
                n=10,
            )
            casing(b, brace, 0.094, 0.074, c.body, cut=0.014, smooth=True, guide=(0.0, 0.0, 1.0))
            if large:
                b.tube(brace + [0.0, 0.0, 0.03], 0.023, c.shoe, n=7)
                b.tube(brace + [0.0, 0.0, 0.053], 0.012, c.pin, n=6)
    for v, h, k, width in ((0.727, 0.102, phase, 0.047), (0.51, 0.161, phase + 96, 0.098)):
        b = a.place(yaw=k)
        spread = width * 0.87
        xy = np.array(
            [[-spread * 0.38, -0.361], [spread * 0.38, -0.361], [spread, 0.274], [0.0, v], [-spread, 0.274]]
        )
        b.loft([point(*xy.T, h - 0.033), point(*xy.T, h + 0.032)], c.lining, smooth=False)
        b.block((0.0, v * 0.49, h + 0.031), (0.039, v * 0.584, 0.023), c.lamp)
        b.disc((0.0, -0.303, h), 0.079, 0.072, c.body, n=10, b=0.007)
        b.disc((0.0, -0.303, h + 0.038), 0.053, 0.02, c.pin, n=10, b=0.0)
    if large:
        q = a.place(yaw=phase - 122.0)
        hoop(q, (0.0, 0.0, 0.017), 0.529, 0.529, 0.026, c.pin, n=29, lathe=7)
        for j in range(18):
            q.place(yaw=20 * j).block((0.0, 0.537, 0.021), (0.068, 0.117, 0.062), c.heat)
        q.rod((0.0, 0.0, 0.061), (0.0, 0.561, 0.061), 0.032, c.pin, 7)
        bead(q, (0.0, 0.531, 0.066), 0.211, 0.169, c.lamp2, n=14)


def spool(p, c):
    """A short return under the wheel, with a concentric working surface."""
    p.pot(
        (0.0, 0.0, 0.0),
        [(0.0, 0.183), (0.091, 0.307), (0.271, 0.31), (0.377, 0.186), (0.408, 0.119)],
        c.shoe if p.collision else [c.shoe, c.body, c.pin, c.heat],
        12,
    )
    if p.collision:
        return
    for j in range(9):
        a = p.place(yaw=j * 40.0)
        a.block((0.0, 0.296, 0.171), (0.052, 0.058, 0.152), c.lining)


def roof(p, g, c):
    a, b = g.levels
    q = p.place((1.059, 0.011, 0.0))
    room(q, g, shoulders(3.219, 2.071, (0.662, 0.451)), a, b, visor=False)
    vent(q.place((0.86, 0.0, b)), 0.753, 1.433, c)
    cx, cz = -0.843, 6.918
    sx, sz = 1.794, 7.129
    # The large weight runs in a protected bay between the two faces.
    pit = p.place((-1.841, 0.0, a))
    pit.tile((0.0, 0.0, 0.179), (1.697, 1.689, 0.389), c.body, 0.272, 0.0 if p.collision else 0.049, 2)
    pit.tile((0.0, 0.0, 0.336), (1.531, 1.55, 0.181), c.shoe, 0.229, 0.0 if p.collision else 0.027, 2)
    pit.pot(
        (0.0, 0.0, 0.0),
        [
            (0.52, 0.119),
            (0.574, 0.327),
            (0.832, 0.446),
            (1.103, 0.291),
            (1.337, 0.121),
            (1.461, 0.197),
            (1.629, 0.132),
        ],
        c.shoe if p.collision else [c.pin, c.body, c.lining, c.body, c.lamp, c.pin],
        18,
    )
    p.rod((-1.841, 0.0, a + 1.181), (-1.841, 0.0, 6.126), 0.069, c.shoe, 8)
    p.brace((-1.841, 0.0, 6.118), (cx, 0.0, cz), 0.193, 0.214, c.body, bevel=0.0)
    for x, z, d, length in ((cx, cz, 0.184, 1.274), (sx, sz, 0.114, 0.816)):
        p.rod((x, -length, z), (x, length, z), d, c.body, n=12)
    if not p.collision:
        hoop(pit, (0.0, 0.0, 0.851), 0.416, 0.416, 0.038, c.lamp2, n=28, lathe=8)
        hoop(pit, (0.0, 0.0, 0.466), 0.56, 0.56, 0.052, c.pin, n=22, lathe=7)
        for x in (-0.547, 0.547):
            pit.rod((x, 0.0, 0.364), (x, 0.0, 0.714), 0.053, c.body, 7)
        for j in range(3):
            z = 5.264 + 0.361 * j
            p.disc((-1.841, 0.0, z), 0.123, 0.144, c.pin, 12, 0.017)
    for s in (-1.0, 1.0):
        q = p.place((0.0, 0.0, 0.0), yaw=180 if s > 0 else 0.0, mirror=s > 0)
        mount = q.place((0.0, -1.108, 0.0))
        dial(mount.place((cx, 0.0, cz), roll=90.0), c, 1.746, -37.0 if s < 0 else 87.0, large=True)
        dial(q.place((sx, -0.729, sz), roll=90.0), c, 0.823, 41.0 if s < 0 else -26.0)
        # Swept buttress, hinge at the centre and return over the roof.
        post = path(
            (-2.512, -0.671, a - 0.067),
            (-2.771, -0.84, 5.907),
            (-2.699, -0.849, 6.58),
            (-1.922, -0.764, 7.113),
            (cx, -0.556, cz),
            n=8 if p.collision else 20,
        )
        casing(q, post, 0.194, 0.226, c.lining, cut=0.041, smooth=True)
        q.brace((cx, -0.642, cz), (0.193, -0.767, b - 0.063), 0.188, 0.169, c.shoe, bevel=0.0)
        for side in (-1.0, 1.0):
            q.brace(
                (sx + 0.564 * side, -0.663, b - 0.176), (sx, -0.636, sz), 0.126, 0.138, c.lining, bevel=0.0
            )
        spool(mount.place((cx, 0.0, g.height - 0.408)), c)
        if p.collision:
            continue
        q.tube(post - [0.0, 0.099, 0.0], 0.051, c.body, n=8)
        for i in (2, 6, 10, 14):
            v = post[i]
            q.rod([v[0], 0.036, v[2]], v - [0.0, 0.071, 0.0], 0.056, c.pin, n=8)
            fit(q, v - [0.0, 0.112, 0.0], 0.093, c.pin, n=10, edge=c.body)
        q.tube(post + [0.0, 0.081, 0.0], 0.041, c.lamp, n=7)
        # Low profile transmission between the two suspended bearings.
        link = path((cx, -0.444, cz), (0.426, -0.476, 8.115), (1.12, -0.526, 7.946), (sx, -0.526, sz), n=16)
        q.tube(link, 0.101, c.shoe, n=8)
        q.tube(link - [0.0, 0.096, 0.0], 0.027, c.lamp2, n=6)
        for x, z in ((cx, cz), (sx, sz)):
            a0 = q.place((x, -0.476, z), roll=90.0)
            a0.disc((0.0, 0.0, 0.0), 0.246, 0.271, c.pin, 14, 0.014)
            hoop(a0, (0.0, 0.0, 0.048), 0.249, 0.249, 0.036, c.lining, n=17, lathe=6)
        for x, upper in ((-0.014, link[5]), (1.433, link[11])):
            q.brace((x, -0.726, b - 0.084), upper, 0.107, 0.137, c.body, bevel=0.0)
            fit(q, (x, -0.731, b + 0.021), 0.112, c.pin, edge=c.shoe)
    p.rod((cx, -1.109, 8.698), (cx, 1.109, 8.698), 0.083, c.body, n=8)
    if not p.collision:
        for x, y, z, w in ((cx, -1.107, 8.698, 0.29), (sx, 0.719, sz, 0.24)):
            p.place((x, y, z), roll=90).disc((0.0, 0.0, 0.083), 0.158, w, c.shoe, n=14, b=0.016)


def instrument(p, c, r, phase):
    """A clock movement on its own turning shoe."""
    p.disc((0.0, 0.0, 0.0), r * 0.805, 0.396 * r, c.pin, 14, 0.027 * r)
    p.pot(
        (0.0, 0.0, 0.0), [(0.111 * r, 0.616 * r), (0.34 * r, 0.506 * r), (0.913 * r, 0.123 * r)], c.shoe, 12
    )
    a = p.place((0.0, 0.0, r * 1.276), roll=73.0)
    dial(a, c, r, phase)
    for s in (-1.0, 1.0):
        p.brace(
            (0.291 * r * s, 0.0, 0.123 * r),
            (0.816 * r * s, -0.113 * r, 1.202 * r),
            0.169 * r,
            0.142 * r,
            c.pin,
            bevel=0.0,
        )


def lobby(p, g, c):
    desk = p.place((1.746, 0.463, 0.0), yaw=-6.0)
    counter(desk, 1.517, 0.839, 1.059, c)
    base = p.place((-1.894, 0.091, 0.0), yaw=31.0)
    base.pot(
        (0.0, 0.0, 0.0),
        [(0.027, 0.507), (0.116, 0.551), (0.196, 0.472), (0.604, 0.418), (0.718, 0.528), (0.793, 0.559)],
        c.shoe if p.collision else [c.shoe, c.pin, c.lining, c.body, c.counter],
        16,
    )
    if p.collision:
        base.tile((0.0, 0.047, 0.972), (0.457, 0.391, 0.463), c.shoe, 0.067, 0.0, 1)
        base.place((0.0, 0.0, 1.496), roll=73.0).disc((0.0, 0.0, 0.0), 0.563, 0.174, c.body, 12)
        return
    instrument(base.place((0.0, 0.0, 0.783)), c, 0.56, -47.0)
    for j in range(12):
        base.place(yaw=30 * j).block((0.0, 0.446, 0.393), (0.043, 0.071, 0.427), c.body)
    # An overhauling jig on a work mat, two wheels and a low inspection lens.
    q = desk.place((0.0, -0.041, 1.059))
    q.tile((0.0, 0.0, 0.021), (1.263, 0.687, 0.063), c.body, 0.088, 0.014, 2)
    a = q.place((-0.212, 0.014, 0.06), yaw=-24.0)
    a.disc((0.0, 0.0, 0.0), 0.269, 0.092, c.shoe, 22)
    for x, y, r in ((0.072, 0.065, 0.143), (-0.1, -0.08, 0.092)):
        b = a.place((x, y, 0.055))
        b.disc((0.0, 0.0, 0.0), r, 0.062, c.pin, 18, 0.011)
        b.disc((0.0, 0.0, 0.031), r * 0.421, 0.038, c.body, 12, 0.0)
        for i in range(12):
            b.place(yaw=i * 30.0).block((0.0, r, 0.0), (0.035, 0.037, 0.037), c.lining)
    guide = path(
        (-0.561, 0.166, 0.038), (-0.604, 0.177, 0.489), (-0.491, 0.0, 0.564), (-0.193, 0.066, 0.437), n=16
    )
    q.tube(guide, 0.037, c.shoe, 7)
    ringwall(
        q,
        (-0.213, 0.0, 0.434),
        [(0.117, -0.22), (0.151, -0.22), (0.179, -0.074), (0.151, 0.029), (0.117, 0.021)],
        [c.lamp, c.shoe, c.pin, c.body, c.shoe],
        n=19,
    )
    instrument(q.place((0.364, 0.014, 0.041), yaw=-23.0), c, 0.216, 54.0)
    case = p.place((0.0, 1.225, 0.0))
    for j in range(-3, 4):
        x = 0.662 * j
        h = 1.543 + 0.118 * np.cos(j * 1.825)
        radius = 0.307 if j == 0 else 0.245
        rail = case.place((x, 0.0, h))
        a = rail.place((0.0, -0.042, 0.0), roll=90.0)
        a.disc((0.0, 0.0, -0.044), radius * 1.016, 0.062, c.lining, 20)
        dial(a, c, radius, 72 + j * 16.0)
        step = 0.037 * abs(j) + 0.211
        for u in (-0.109, 0.109):
            rail.rod((u, -0.067, 0.0), (u, -0.067, step - h + 0.188), 0.014, c.pin, n=6)
            rail.pot(
                (u, -0.067, step - h),
                [(0.0, 0.032), (0.04, 0.064), (0.143, 0.064), (0.173, 0.043), (0.233, 0.032)],
                [c.shoe, c.body, c.heat, c.pin],
                10,
            )
        rail.front(0.0, 0.013, 0.251).tile((0.0, 0.0, 0.0), (0.306, 0.198, 0.098), c.body, 0.074, 0.012, 2)
    rack(case, 4.761, 0.19, 0.214, c)
    for i in range(5):
        a = p.place((1.893 + (i - 2) * 0.231, g.frontage, 0.0))
        z = 1.915 - 0.329 * np.cos(i * 1.33)
        a.rod((0.0, 0.0, z), (0.0, 0.0, 2.96), 0.016, c.pin, 6)
        a.pot(
            (0.0, 0.0, z),
            [(-0.13, 0.067), (-0.041, 0.103), (0.054, 0.064), (0.193, 0.053), (0.247, 0.077)],
            [c.body, c.heat, c.pin, c.body],
            10,
        )
        a.disc((0.0, 0.0, z + 0.241), 0.084, 0.049, c.lamp2, n=10)
    # The front right aperture has four cast easing rollers on its rail.
    for j in range(4):
        q = p.place((1.889 + 0.273 * (j - 1.5), g.frontage, 0.882), pitch=90.0)
        q.disc((0.0, 0.0, 0.0), 0.072, 0.222, c.body, 12)
        q.rod((0.0, 0.0, -0.165), (0.0, 0.0, 0.165), 0.037, c.shoe, n=6)


def back(p, g, c):
    """A cutaway drive train over a narrow service alley."""
    for j in (-1, 0, 1):
        x = 1.165 * j
        z = 1.061 + 0.171 * j
        r = 0.677 if j == 0 else 0.462
        q = p.place((x, -0.116, z), roll=90.0)
        q.disc((0.0, 0.0, 0.0), 0.921 * r, 0.116, c.lining, 24, 0.011)
        hoop(q, (0.0, 0.0, 0.058), 0.769 * r, 0.769 * r, 0.046, c.pin, 26, 7)
        for i in range(16):
            a = q.place(yaw=22.5 * i + 9.8 * j)
            a.block((0.0, r * 0.937, 0.032), (0.168, 0.149, 0.109), c.body)
            if i % 4 == 0:
                a.rod((0.0, 0.0, 0.048), (0.0, 0.844 * r, 0.048), 0.043, c.body, 7)
        q.disc((0.0, 0.0, 0.091), 0.124, 0.081, c.pin, 12, 0.014)
        q.disc((0.0, 0.0, 0.119), 0.079, 0.043, c.lamp2, 12)
    for s in (-1.0, 1.0):
        grate(p, 2.073 * s, 1.087, 0.523, 1.273, c, warm=True)


def build(p, g):
    c = METALS[g.family]
    roof(p, g, c)
    lobby(p, g, c)
