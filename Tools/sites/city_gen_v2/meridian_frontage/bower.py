"""Tea and fruit galleries. Narrow planted terraces meet the street.

The tea canopy opens into three asymmetric, veined shade leaves. The fruit
cooperative catches warmer afternoon light through a vaulted curing loft.
Their front elevations share a width, as do their ground-floor benches.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import frame, path, point
from ..meridian_beacons.atelier import hoop, ringwall
from .espalier import box, cascade, topiary
from .joinery import METALS, fit, vane
from .lofts import room, shoulders, vent


def blade(p, g, c, j, x, cant, crest):
    """Broad rain leaf. Root toward the rear. Positive t points -Y."""
    roof = g.roof

    def at(t, v):
        width = 0.186 + 0.817 * np.sin(pi * (0.981 * t + 0.009)) ** 0.643
        y = 0.882 - 2.347 * t + 0.739 * t**3 * v**2
        main = (crest - 0.132) * (0.449 * t + 0.551 * t * t) + 0.132
        # The vein gathers the two halves high above the landing.
        z = roof + main - 0.218 * v * v * (0.281 + np.sin(t * pi * 0.67))
        return point(x + cant * t + v * width, y, z)

    t = np.linspace(0.0, 1.0, 11 if p.collision else 21)[:, None]
    v = np.linspace(-1.0, 1.0, 5 if p.collision else 11)
    grid = at(t, v)
    p.ribbon(grid, grid - [0.0, 0.0, 0.137], c.lining if j == 1 else c.body, c.counter, c.pin, flip=True)
    # Two parts of a branch converge above each structural side.
    for s in (-1.0, 1.0):
        a = (x + 0.129 * s, 0.044, roof - 0.154)
        b = at(0.647, s * 0.523) - [0.0, 0.0, 0.073]
        p.brace(a, b, 0.103, 0.17, c.shoe, bevel=0.0)
        if p.collision:
            continue
        q = at(t[:, 0], s) - [0.0, 0.0, 0.078]
        p.tube(q, 0.057, c.pin, 8)
        p.tube(q + [0.0, 0.0, -0.052], 0.031, c.lamp2 if j == 1 else c.lining, 7)
        for i in range(4):
            ts = np.linspace(0.0, 1.0, 8)
            u = ts * 0.986 * s
            y = ts * 0.094 + 0.162 + i * 0.162
            p.tube(at(y, u) - [0.0, 0.0, 0.143], 0.053, c.pin if not i else c.shoe, n=7)
        # Insulated solar inlay, inset along the spine and both edges.
        for y0, y1 in ((0.18, 0.443), (0.464, 0.698), (0.721, 0.905)):
            vv = np.linspace(0.084, 0.846, 4) * s
            a = at(np.linspace(y0, y1, 6)[:, None], vv)
            p.ribbon(a + [0.0, 0.0, 0.037], a - [0.0, 0.0, 0.064], "cell", c.shoe, c.pin, flip=s > 0)
    if p.collision:
        return
    p.tube(at(t[:, 0], 0.0) - [0.0, 0.0, 0.139], 0.094, c.shoe, 8)


def canopy(p, g, c):
    """Turned eave and branches for the rain leaves. The return folds
    down around the top room, following its substantially wider south side.
    """
    root = p.place((0.0, 0.0, g.roof))
    t = np.linspace(-1.0, 1.0, 13 if p.collision else 31)
    x = 0.097 + 3.723 * t
    z = 0.019 + 0.206 * t * t + 0.117 * np.sin(pi * t - 0.341) ** 2
    front = point(x, -1.478 + 0.307 * t * t, z)
    middle = point(0.85 * x, -0.392 + 0.146 * t, 0.009 + t * t * 0.199)
    inner = point(0.756 * x, 0.003, 0.033)
    cap = np.stack([front, middle, inner])
    root.ribbon(cap, cap - [0.0, 0.0, 0.143], c.body, c.counter, c.shoe)
    if p.collision:
        return
    root.tube(front - [0.0, 0.0, 0.068], 0.086, c.pin, n=7)
    root.tube(front - [0.0, 0.0, 0.151], 0.041, c.lamp, n=7)
    for x in (-1.883, 0.29, 2.493):
        q = root.place((x, 0.071, 0.0))
        q.pot(
            (0.0, 0.0, 0.0),
            [(-0.171, 0.204, 0.238), (0.057, 0.467, 0.396), (0.271, 0.284, 0.279), (0.352, 0.169, 0.207)],
            [c.shoe, c.pin, c.counter],
            12,
        )
        hoop(q, (0.0, 0.0, 0.223), 0.319, 0.301, 0.038, c.lining, n=14, lathe=6)
    # Greywater capture grooves lead down from the inboard edge.
    for i in (4, 9, 16, 23, 27):
        root.tube(np.array([front[i], middle[i], inner[i]]) - [0.0, 0.0, 0.018], 0.047, c.lining, n=7)


def tea(p, g, c):
    low, high, roof = g.levels
    q = p.place((-0.737, 0.186, 0.0))
    room(q, g, shoulders(5.721, 1.923, (0.536, 0.648)), low, high, visor=False)
    a = p.place((0.63, -0.136, 0.0))
    room(a, g, shoulders(5.843, 1.969, (0.561, 0.523)), high, roof, 1, visor=True)
    topiary(p.place((2.781, 0.079, 0.0)), c, low, 761, stem=1.966, width=0.923)
    topiary(p.place((-2.876, 0.082, 0.0)), c, high, 491, stem=2.359, width=0.853)
    for s in (-1.0, 1.0):
        k = low if s < 0 else high
        sides = p.place((0.0, 0.0, k), yaw=0.0 if s < 0 else 180.0)
        t = np.linspace(-1.0, 1.0, 19)
        seam = point(-0.631 + 2.788 * t, -1.209 + 0.156 * t * t, 0.113)
        box(sides, c, seam, 381 if s < 0 else 719, radius=0.188)
        for i in (1, 2, 4, 6, 14, 16, 17):
            cascade(sides, seam[i], 1.056 + 0.267 * np.sin(i * 1.373), 191 + i)
        # Water rises inside both trunks. The inboard arm meets the
        # bearing surface above the canopy of the fruit tree.
        root = p.place((0.0, 0.0, 0.0), yaw=0.0 if s < 0 else 180.0, mirror=s > 0.0)
        line = path(
            (3.605, -1.276, low - 0.853),
            (3.364, -1.178, low + 0.763),
            (2.762, -1.262, low + 1.283),
            (2.136, -1.012, high - 0.131),
            (1.354, -0.809, high + 0.024),
            n=8 if p.collision else 18,
        )
        root.oval_bar(line, 0.248, 0.294, c.shoe, n=8)
        branch = path(
            line[len(line) // 2],
            (3.032, -1.018, high - 0.841),
            (3.517, -0.476, high - 0.837),
            (3.212, -0.264, high + 0.24),
            n=8,
        )
        root.tube(branch, np.linspace(0.121, 0.094, len(branch)), c.shoe, 8)
        if p.collision:
            continue
        root.tube(line + [0.0, -0.123, 0.0], 0.053, c.pin, 7)
        root.tube(line + [0.047, -0.111, 0.0], 0.023, c.lamp, 6)
        for i in range(0, len(seam), 3):
            sides.brace(
                seam[i] + [0.0, 0.0, 0.136], seam[i] + [0.0, 0.364, -0.128], 0.038, 0.091, c.pin, bevel=0.0
            )
    for j, (x, cant, h) in enumerate(
        ((-1.879, -0.769, 1.109), (0.302, -0.079, g.height - roof), (2.492, 0.351, 1.309))
    ):
        blade(p, g, c, j, x, cant, h)
    canopy(p, g, c)
    # A sinuous spur carries the outboard corner where the upper gallery
    # retreats and exposes its own little orchard.
    line = path(
        (-3.528, 0.763, high - 0.277),
        (-3.427, 0.636, high + 1.751),
        (-2.663, 0.466, roof - 0.195),
        (-1.832, 0.421, roof + 0.208),
        n=12,
    )
    p.tube(line, 0.121, c.shoe, n=9)


def cask(p, g, c, origin, r, phase):
    """Glazed ageing drum. Longitudinal axis Y. The broad ends are
    separate pressure couplings and can be read from the back street."""
    a = p.place(origin, roll=90.0)
    jacket = [
        (-1.249, 0.739),
        (-1.142, 0.891),
        (-0.924, 0.949),
        (-0.391, 0.993),
        (0.0, 1.0),
        (0.471, 0.986),
        (0.879, 0.965),
        (1.057, 0.901),
        (1.238, 0.766),
    ]
    a.pot(
        (0.0, 0.0, 0.0),
        [(y, r * radius) for y, radius in jacket],
        c.lining
        if p.collision
        else [c.pin, c.shoe, c.counter, c.counter, c.counter, c.counter, c.shoe, c.pin],
        n=12 if p.collision else 24,
    )
    if not p.collision:
        for i in range(16):
            q = a.place(yaw=i * 22.5)
            q.tube(np.array([(k * r, 0.0, z) for z, k in jacket]), 0.037, c.pin if i % 4 == 0 else c.shoe, 6)
        for i in (1, 3, 5, 7):
            z, k = jacket[i]
            hoop(a, (0.0, 0.0, z), k * r, k * r, 0.063, c.shoe, n=24, lathe=7)
    for sign in (-1.0, 1.0):
        q = a.place((0.0, 0.0, 1.227 * sign), pitch=0 if sign > 0 else 180.0)
        q.disc((0.0, 0.0, 0.066), r * 0.763, 0.192, c.lining, n=12 if p.collision else 24, b=0.0)
        if p.collision:
            continue
        ringwall(
            q,
            (0.0, 0.0, 0.0),
            [
                (0.605 * r, 0.074),
                (0.784 * r, 0.074),
                (0.781 * r, 0.179),
                (0.705 * r, 0.231),
                (0.646 * r, 0.223),
                (0.579 * r, 0.158),
            ],
            [c.pin, c.body, c.pin, c.body, c.heat, c.shoe],
            n=24,
        )
        hoop(q, (0.0, 0.0, 0.211), 0.673 * r, 0.673 * r, 0.046, c.pin, 24)
        if phase and sign > 0:
            vane(q, (0.0, 0.0, 0.173), 0.528 * r, 13, c.pin, c.heat, c.shoe, sweep=-0.471)
        else:
            # Concentric inspection dial with a marked, interrupted sector.
            q.disc((0.0, 0.0, 0.151), 0.529 * r, 0.137, c.shoe, n=24, b=0.023)
            q.disc((0.0, 0.0, 0.223), 0.431 * r, 0.061, c.accent, n=20, b=0.014)
            v = np.linspace(-pi * 0.209, pi * 1.219, 25)
            q.tube(point(0.474 * r * np.cos(v), 0.474 * r * np.sin(v), 0.222), 0.036, c.lamp, n=7)
            for i in range(12):
                f = q.place(yaw=i * 21.0 + 43.0)
                f.block((0.0, 0.372 * r, 0.251), (0.039, 0.137 if i % 3 else 0.203, 0.049), c.pin)
            q.place(yaw=33 + 67 * phase).block((0.0, 0.156 * r, 0.272), (0.092, 0.466 * r, 0.077), c.body)
            q.disc((0.0, 0.0, 0.293), 0.123 * r, 0.074, c.pin, n=12)
        for j in range(12):
            fit(q.place(yaw=j * 30.0), (0.714 * r, 0.0, 0.198), 0.048, c.shoe, n=6, side=(0.0, 0.0, 1.0))


def attic(p, g, c):
    """A ventilated drying arch along the short axis of the block."""
    a = p.place((-1.936, 0.0, g.roof))
    h = g.height - g.roof
    theta = np.linspace(0.0, pi, 13 if p.collision else 23)
    face = point(
        1.759 * np.cos(theta), np.array([[-1.278], [1.241]]), h * np.sin(theta) - 0.071 * np.cos(theta) ** 2
    )
    liner = face * [0.909, 1.0, 0.927] - [0.0, 0.0, 0.047]
    a.ribbon(face, liner, c.body, c.lining, c.pin, flip=True)
    if p.collision:
        return
    for i in range(5):
        t = np.linspace(0.159 + i * 0.578, 0.646 + i * 0.578, 6)
        b = point(1.778 * np.cos(t), np.array([[-1.099], [1.069]]), h * np.sin(t) - 0.042 * np.cos(t) ** 2)
        # The central section is interrupted to keep the highest point
        # exactly on the axis of the arch.
        if i != 2:
            a.ribbon(b, b * [0.964, 1.0, 0.949] - [0.0, 0.0, 0.061], "cell", c.body, c.pin, flip=True)
    for s in (-1.0, 1.0):
        q = a.place(yaw=0.0 if s < 0 else 180.0)
        chord = point(
            1.683 * np.cos(theta), -1.273, (h - 0.111) * np.sin(theta) - 0.076 * np.cos(theta) ** 2
        )
        q.tube(chord, 0.092, c.pin, n=9)
        q.tube(chord + [0.0, -0.069, -0.038], 0.037, c.lamp, n=7)
        # Heat exchange slats with clear air in between.
        for z in (0.269, 0.58, 0.89, 1.2, 1.51):
            reach = 1.638 * np.sqrt(1.0 - (z / (h - 0.19)) ** 2)
            q.brace((-reach, -1.051, z), (reach, -1.051, z), 0.156, 0.131, c.lining, bevel=0.021)
        for x in (-0.627, 0.627):
            q.brace((x, -1.054, -0.081), (x, -1.054, 1.919), 0.144, 0.139, c.shoe, bevel=0.0)
    for j in range(4):
        a.tube(
            point(
                1.688 * np.cos(theta),
                -0.819 + j * 0.543,
                (h - 0.111) * np.sin(theta) - 0.088 * np.cos(theta) ** 2,
            ),
            0.087,
            c.pin,
            n=7,
        )


def press(p, g, c):
    """Two saddle beds, external climbing passages and a short heat loop."""
    for j, (x, z) in enumerate(((-2.479, g.landing), (-1.957, g.levels[1]))):
        h = 0.367 if not j else 0.329
        q = p.place((x, 0.0, z))
        q.tile(
            (0.0, 0.0, 0.5 * h), (0.944, 2.232, h + 0.027), c.shoe, 0.078, 0.0 if p.collision else 0.023, 1
        )
        if p.collision:
            continue
        for sign in (-1.0, 1.0):
            a = q.place((0.0, 1.114 * sign, 0.0), yaw=0.0 if sign < 0 else 180.0)
            a.tile((0.0, 0.0, 0.19), (1.467, 0.227, 0.262), c.pin, 0.066, 0.014, 1)
            for u in (-1.0, 1.0):
                a.brace(
                    (u * 0.864, 0.091, 0.118), (u * 0.479, 0.117, 0.711), 0.147, 0.148, c.body, bevel=0.028
                )
                fit(a, (u * 0.571, -0.106, 0.207), 0.081, c.shoe, edge=c.pin)
    q = p.place((-1.957, 0.0, g.roof))
    # The collector carries air through a pair of short, slotted heat
    # boxes. Its vanes are visible from the ventilated end.
    q.pot((0.0, 0.0, 0.0), [(-0.11, 0.88, 1.027), (0.746, 0.739, 0.927), (1.084, 0.437, 0.721)], c.shoe, 10)
    if p.collision:
        return
    for j in (-1.0, 1.0):
        base = q.place(yaw=0.0 if j < 0 else 180.0)
        vane(base.place((0.0, -0.876, 0.651), roll=90.0), (0.0, 0.0, 0.0), 0.552, 9, c.pin, c.heat, c.shoe)
        # Steam return meets the cooling bank on the next bay.
        a = p.place((0.0, 0.327 * j, g.roof))
        line = path(
            (-0.694, 0.0, 1.352),
            (-0.101, 0.0, 1.362),
            (0.801, 0.0, 1.114),
            (1.389, 0.0, 0.236),
            (1.917, 0.0, 0.035),
            n=17,
        )
        a.tube(line, 0.183, c.pin, 9)
        a.tube(line + [0.0, 0.063, -0.137], 0.092, c.shoe, 8)
        for i in (1, 6, 10, 14):
            a.place(line[i], axes=frame(line[i + 1] - line[i - 1])).disc(
                (0.0, 0.0, 0.0), 0.236, 0.131, c.lining, n=10
            )
        a.tile((0.088, 0.0, 0.554), (0.171, 0.169, 1.134), c.shoe, 0.038, 0.013, 1)
    # Shallow copper jacket on the outer longitudinal surface.
    for s in (-1.0, 1.0):
        a = p.place((0.0, 0.572 * s, 0.0))
        rail = path(
            (-3.414, 0.0, 4.75), (-3.892, 0.0, 5.46), (-3.864, 0.0, 7.139), (-2.934, 0.0, 7.342), n=17
        )
        a.tube(rail, 0.094, c.pin, 8)
        a.tube(rail + [0.0, 0.117 * s, 0.0], 0.078, c.heat, 8)
        for j in (1, 5, 10, 14):
            a.block(rail[j] + [0.0, 0.053 * s, 0.0], (0.224, 0.408, 0.088), c.shoe)
    for k in range(5):
        x = -3.768 + 0.18 * ((k - 1.0) / 4.0) ** 2
        p.rod((x, -1.241, 5.573 + k * 0.349), (x, 1.241, 5.573 + k * 0.349), 0.047, c.shoe, 8)


def curing(p, g, c):
    low, high, roof = g.levels
    for i, (x, lo, hi, w, d) in enumerate(
        ((1.204, low, high, 4.916, 2.16), (1.472, high, roof, 3.698, 2.02))
    ):
        root = p.place((x, 0.019, 0.0))
        room(root, g, shoulders(w, d, (0.498, 0.356)), lo, hi, i, hidden=(6,), visor=True)
        a = p.place((-1.822, 0.017, hi))
        a.tile((0.0, 0.0, -0.144), (3.916, 2.833, 0.288), c.shoe, 0.383, 0.0 if p.collision else 0.059, 2)
        if not p.collision:
            a.tile((0.0, 0.0, -0.202), (3.994, 2.884, 0.046), c.pin, 0.381, 0.0, 2)
    cask(p, g, c, (-2.479, 0.0, 5.161), 1.214, 0)
    cask(p, g, c, (-1.957, 0.0, 8.026), 1.196, 1)
    for s in (-1.0, 1.0):
        a = p.place((0.0, 0.909 * s, 0.0))
        for x, z in ((-2.479, low), (-1.957, high)):
            # Feet and trunnions meet the top of the cast shelf.
            a.tile((x, 0.0, z + 0.137), (1.84, 0.449, 0.31), c.pin, 0.082, 0.0 if p.collision else 0.019, 1)
            for j in (-1.0, 1.0):
                a.brace(
                    (x + 0.847 * j, 0.0, z + 0.116),
                    (x + 0.403 * j, 0.0, z + 0.571),
                    0.239,
                    0.227,
                    c.shoe,
                    bevel=0.0,
                )
        rail = path(
            (-3.58, s * 0.22, low - 0.133),
            (-3.912, s * 0.085, high + 0.025),
            (-3.517, s * 0.107, high + 0.929),
            (-3.636, s * 0.203, roof + 0.018),
            n=9 if p.collision else 14,
        )
        a.tube(rail, 0.134 if p.collision else 0.151, c.shoe, 8)
        if not p.collision:
            a.tube(rail + [0.0, 0.099 * s, 0.0], 0.067, c.heat, 7)
    attic(p, g, c)
    vent(p.place((1.603, -0.188, roof)), 2.093, 1.163, c, slots=9)
    press(p, g, c)
    # Every shaded side has its own hanging grove on a fixed bracket.
    for k in (0, 1):
        a = p.place((0.0, 0.0, high), yaw=0.0 if not k else 180.0, mirror=bool(k))
        line = point(np.linspace(0.258, 3.398, 15), -1.25, 0.087)
        box(a, c, line, 676 + k * 11, radius=0.18)
        for j in (1, 4, 5, 9, 12, 13):
            cascade(a, line[j], 1.337 if j % 2 else 0.892, 276 + j + k, berries=True)
        for j in (1, 8, 13):
            a.brace(
                line[j] + [0.0, 0.0, 0.104], line[j] + [0.0, 0.487, -0.211], 0.068, 0.112, c.pin, bevel=0.0
            )


def build(p, g):
    {"leaftea": tea, "rainfruit": curing}[g.family](p, g, METALS[g.family])
