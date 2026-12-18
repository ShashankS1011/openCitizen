"""Ocean survey hall. Fixed display models, north positive Y.

The relief is a model fjord, with a narrow, deep cut, hanging tributaries
and a shoal at its mouth. The chart is true solid relief right to its rim.
"""

from __future__ import annotations

from math import pi

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_conservatory.casting import edge
from ..meridian_conservatory.foil import emit
from .atelier import hoop, ringwall
from .fitting import roundel


def soundings(x, y):
    # Local art relief in display metres. Coordinate drift runs along
    # the channel rather than overprinting all depths with one pattern.
    u = x + 0.187 * np.sin(4.12 * y - 0.31) + 0.054 * np.cos(11.39 * y) + 0.052 * np.sin(5.42 * x + 3.12 * y)
    v = y + 0.064 * np.cos(3.26 * x)
    left = 0.44 * np.exp(-((u + 0.547) ** 2 / 0.059 + (v - 0.162) ** 2 / 0.371))
    right = 0.384 * np.exp(-((u - 0.397) ** 2 / 0.057 + (v - 0.39) ** 2 / 0.47))
    lower = 0.189 * np.exp(-((u - 0.536) ** 2 / 0.107 + (v + 0.389) ** 2 / 0.087))
    ripple = (
        0.5
        + 0.211 * np.cos(24.311 * v + 6.0 * u)
        + 0.166 * np.sin(32.116 * u - 18.221 * v)
        + 0.076 * np.sin(55.0 * u + 39.0 * v)
    )
    shelf = (left + right + lower) * (0.641 + 0.574 * ripple)
    cut = np.exp(-((u + 0.038) ** 2 / 0.024))
    return 0.994 + 0.143 * np.clip((v + 0.817) * 0.837, 0.0, 1.0) + 0.037 * ripple - 0.108 * cut + shelf


def chart(p):
    n = 16 if p.collision else 88
    u, v = np.meshgrid(*([np.linspace(-1.0, 1.0, n + 1)] * 2))
    # A bijection from the cut grid to the circular sounding table.
    x, y = 1.113 * u * np.sqrt(1.0 - 0.5 * v * v), 1.113 * v * np.sqrt(1.0 - 0.5 * u * u)
    z = soundings(x, y)
    surface = point(x, y, z)
    floor = point(x, y, 0.822)
    if p.collision:
        p.ribbon(surface, floor, "blue")
        return
    pigment = np.array(["shadow", "cobalt", "blue", "brass", "pale", "hull"])
    mean = 0.25 * (z[1:, 1:] + z[1:, :-1] + z[:-1, 1:] + z[:-1, :-1])
    emit(p, surface, pigment[np.digitize(mean, [0.988, 1.082, 1.16, 1.193, 1.323])])
    p.skin(floor, "cobalt", flip=True)
    for a, b in (
        (surface[0], floor[0]),
        (surface[:, -1], floor[:, -1]),
        (surface[-1, ::-1], floor[-1, ::-1]),
        (surface[::-1, 0], floor[::-1, 0]),
    ):
        p.skin([b, a], "brass")
    for i, (x0, y0) in enumerate(
        (
            (-0.698, 0.365),
            (0.296, 0.578),
            (-0.088, 0.25),
            (0.223, -0.288),
            (-0.653, -0.296),
            (0.679, -0.464),
            (0.37, 0.082),
        )
    ):
        low = soundings(x0, y0)
        high = low + (0.194 if i % 3 else 0.264)
        p.rod((x0, y0, low - 0.111), (x0, y0, high), 0.014, "steel", n=6)
        p.pot(
            (x0, y0, high),
            [(-0.079, 0.013), (-0.031, 0.039), (0.014, 0.04), (0.037, 0.021)],
            ["brass", "warm" if i % 2 else "cyan", "steel"],
            8,
        )
    # Fine brass grid over the deeper water only. The supports dip into
    # the physical mountains rather than changing depth with the viewer.
    for index in range(4):
        y0 = -0.616 + 0.376 * index
        reach = np.sqrt(1.121**2 - y0 * y0)
        p.rod((-reach, y0, 1.123), (reach, y0, 1.123), 0.006, "steel", n=5)


def room_map(p, col):
    roundel(p, col, 1.543, 0.482, n=36)
    p.pot(
        (0.0, 0.0, 0.0),
        [(0.437, 1.176), (0.584, 0.853), (0.732, 0.948), (0.802, 1.299), (0.855, 1.308)],
        "steel" if p.collision else ["steel", "blue", "hull", "brass"],
        n=32,
    )
    ringwall(
        p,
        (0.0, 0.0, 0.0),
        [
            (1.083, 0.83),
            (1.297, 0.814),
            (1.306, 0.904),
            (1.257, 0.955),
            (1.237, 1.032),
            (1.154, 1.056),
            (1.088, 1.043),
        ],
        "blue" if p.collision else ["shadow", "cobalt", "hull", "blue", "steel", "brass", "shadow"],
        n=24 if p.collision else 56,
    )
    chart(p)
    if p.collision:
        return
    for i in range(36):
        a = p.place(yaw=i * 10.0)
        a.brace(
            (1.159, 0.0, 1.038),
            (1.226, 0.0, 1.029),
            0.023 if i % 3 else 0.056,
            0.037,
            "cyan" if i % 9 == 0 else "cobalt",
            bevel=0.0,
        )
        if i % 6:
            continue
        a.tile((1.288, 0.0, 0.922), (0.177, 0.317, 0.157), "cobalt", 0.026, 0.009, 1)
        a.block((1.371, 0.0, 0.927), (0.041, 0.178, 0.069), "cyan")
        a.brace((1.193, 0.0, 0.376), (1.273, 0.0, 0.931), 0.131, 0.096, "steel", bevel=0.017)
    hoop(p, (0.0, 0.0, 0.878), 1.306, 1.306, 0.019, "white", 48, 6)


def glider(p):
    a = p.place((0.0, 0.073, 2.761), yaw=-34.0, pitch=25.0, roll=27.0)
    # Longitudinal stations from sonar dome to stern.
    spine = a.place(roll=-90.0)
    profile = [
        (-1.199, 0.088, 0.074),
        (-1.107, 0.233, 0.146),
        (-0.938, 0.324, 0.216),
        (-0.672, 0.397, 0.274),
        (-0.308, 0.423, 0.33),
        (0.196, 0.362, 0.294),
        (0.564, 0.238, 0.191),
        (0.798, 0.142, 0.113),
        (1.021, 0.091, 0.081),
    ]
    spine.pot(
        (0.0, 0.0, 0.0),
        profile,
        "hull" if p.collision else ["cell", "blue", "orange", "hull", "hull", "cobalt", "brass", "steel"],
        n=12 if p.collision else 32,
    )
    if not p.collision:
        # A projecting lens set into the underside of the nose.
        a.pot(
            (0.0, -0.436, -0.198),
            [(-0.284, 0.063), (-0.226, 0.174), (-0.146, 0.224), (-0.107, 0.222), (-0.069, 0.24), (0.107, 0.185)],
            ["cyan", "cell", "brass", "blue", "cobalt"],
            22,
        )
        a.pot(
            (0.0, -0.044, 0.137),
            [(0.0, 0.191, 0.496), (0.13, 0.218, 0.516), (0.191, 0.171, 0.421), (0.234, 0.098, 0.282)],
            ["cobalt", "cell", "blue"],
            24,
        )
        spine.disc((0.0, 0.0, -1.194), 0.083, 0.042, "steel", n=16)
        spine.disc((0.0, 0.0, -1.222), 0.051, 0.027, "cell", n=16)
        for sign in (-1.0, 1.0):
            spine.disc((sign * 0.078, 0.014, -1.173), 0.022, 0.043, "cyan", n=10)
        for y, r in ((-0.551, 0.39), (-0.071, 0.375), (0.319, 0.312)):
            hoop(spine, (0.0, 0.0, y), r, 0.745 * r, 0.023, "brass", n=24)
        ringwall(
            spine,
            (0.0, 0.0, 0.977),
            [(0.125, -0.146), (0.157, -0.132), (0.214, 0.13), (0.197, 0.164), (0.166, 0.159), (0.117, 0.051)],
            ["steel", "cobalt", "blue", "brass", "steel", "shadow"],
            18,
        )
        for j in range(7):
            r = spine.place((0.0, 0.0, 1.046), yaw=360.0 * j / 7.0)
            r.place((0.104, 0.0, 0.0), roll=39.0).block((0.0, 0.0, 0.0), (0.164, 0.074, 0.031), "brass")
    for mirror in (False, True):
        q = a.place(mirror=mirror)

        def wing(t, u):
            reach = 0.194 + 1.498 * t
            bow = -0.689 + 0.682 * t + 0.603 * t * t
            chord = 0.871 + 0.29 * np.sin(pi * t) - bow
            lift = 0.062 + 0.176 * t * t + 0.216 * t**7 + 0.123 * np.sin(pi * u) * (1.0 - t)
            return point(reach, bow + chord * u, lift)

        t = np.linspace(0.0, 1.0, 7 if p.collision else 18)[:, None]
        u = np.linspace(0.0, 1.0, 6 if p.collision else 10)[None, :]
        sheet = wing(t, u)
        base = sheet - point(0.0, 0.0, 0.061 + 0.133 * (1.0 - t) + 0.037 * np.sin(pi * u))
        q.ribbon(sheet, base, "hull", "blue", "cobalt", flip=True)
        if p.collision:
            continue
        for i in range(4):
            tv = np.linspace(0.156 + i * 0.174, 0.308 + i * 0.174, 5)[:, None]
            uv = np.linspace(0.167, 0.724, 8)[None, :]
            tiles = wing(tv, uv)
            q.ribbon(tiles + [0.0, 0.0, 0.021], tiles - [0.0, 0.0, 0.052], "cell", "cobalt", "steel", flip=True)
        q.tube(sheet[:, 0] - [0.0, 0.0, 0.036], np.linspace(0.049, 0.029, len(sheet)), "orange", 7)
        q.tube(sheet[:, -1] - [0.0, 0.0, 0.027], 0.027, "brass", 7)
        q.tube(sheet[-1], 0.031, "cyan", 8)
        for j in (3, 8, 12):
            b = sheet[j, -1]
            q.brace(b - [0.0, 0.1, 0.031], b + [0.016, 0.138, 0.025], 0.081, 0.052, "cobalt", bevel=0.004)
        q.rod((0.291, -0.571, 0.043), (0.59, -0.151, 0.012), 0.06, "blue", 7)
        q.rod((0.247, -0.891, -0.068), (0.312, -0.991, -0.067), 0.031, "white", 9)
        rudder = q.place((0.085, 0.711, 0.023), pitch=23.0)
        shape = point(*edge(0.047, 0.281, 0.012).T, 0.0)
        rudder.loft(
            (
                shape,
                shape * [0.826, 0.531, 1.0] + [0.0, 0.329, 0.309],
                shape * [0.53, 0.318, 1.0] + [0.017, 0.392, 0.349],
            ),
            ["blue", "orange"],
            smooth=False,
        )

    # Three points fix the angle of attack and keep all line above the
    # visitor. The ceiling anchors are in the unrotated room basis.
    for v in ((0.0, -0.543, 0.117), (0.819, 0.339, 0.116), (-0.819, 0.339, 0.116)):
        pos = np.linalg.solve(p.basis, a.at(v) - p.origin)
        cap = [pos[0] * 1.19, pos[1] * 1.119, 5.233]
        p.rod(pos, cap, 0.013 if not p.collision else 0.022, "steel", 8)
        if not p.collision:
            p.disc((cap[0], cap[1], 5.12), 0.094, 0.111, "cobalt", 12)
            p.disc((cap[0], cap[1], 5.083), 0.056, 0.09, "brass", 10)
            p.rod(pos, pos + [0.0, 0.0, 0.164], 0.029, "blue", 7)


def porthole(p, r, large=False):
    s = r
    # Outside normal +Z. The stepped dark lens is an opaque sun shield.
    profile = (
        np.array(
            [
                (-0.194, 0.797),
                (-0.029, 1.0),
                (0.081, 0.995),
                (0.142, 0.762),
                (0.164, 0.713),
                (0.139, 0.638),
                (0.282, 0.546),
                (0.367, 0.341),
                (0.411, 0.153),
            ]
        )
        * s
    )
    p.pot(
        (0.0, 0.0, 0.0),
        profile,
        "steel" if p.collision else ["steel", "cobalt", "brass", "hull", "blue", "cell", "cell", "cell"],
        n=14 if p.collision else 32,
    )
    if p.collision:
        return
    hoop(p, (0.0, 0.0, s * 0.164), 0.68 * s, 0.68 * s, 0.029 * s, "blue", 32, 7)
    if large:
        for start in (-2.722, -1.289, 0.243, 1.932):
            t = np.linspace(start, start + 0.694, 12)
            p.tube(point(0.774 * np.cos(t), 0.774 * np.sin(t), 0.141) * s, 0.009, "cyan", 7)
        # A curved viewport grille follows the pressure dome. The front
        # remains dark between these exposed structural spars.
        for sign in (-1, 1):
            t = np.linspace(-0.713, 0.713, 15)
            shell = np.sqrt(np.maximum(0.044, 0.72**2 - t * t - 0.238**2))
            line = point(sign * (0.294 - 0.082 * np.cos(2.119 * t)), t, 0.402 * shell + 0.142) * s
            p.tube(line, 0.022, "steel", 8)
        rail = path(
            (-0.719, -0.22, 0.061), (-0.535, -0.544, 0.443), (0.537, -0.544, 0.443), (0.719, -0.22, 0.061), n=18
        )
        p.tube(rail * s, 0.041, "hull", n=9)
        for sign in (-1.0, 1.0):
            q = p.place((sign * 0.286, 0.779 * s, 0.137 * s))
            q.tile((0.0, 0.0, 0.0), (0.166, 0.087, 0.146), "cobalt", 0.021, 0.007, 2)
            for x in (-0.041, 0.041):
                q.disc((x, 0.0, 0.081), 0.023, 0.044, "warm", 8)
    else:
        for sign in (-1, 1):
            p.rod(
                np.array([sign * 0.221, -0.718, 0.091]) * s,
                np.array([sign * 0.155, 0.654, 0.214]) * s,
                0.021,
                "steel",
            )

    for i in range(12 if large else 8):
        q = p.place(yaw=(30.0 if large else 45.0) * i)
        q.disc((0.862 * s, 0.0, 0.116 * s), 0.059 * s, 0.101 * s, "steel", n=8, b=0.004)
        q.disc((0.862 * s, 0.0, 0.16 * s), 0.032 * s, 0.047 * s, "cobalt", n=6, b=0.004)


def bell(p, col):
    roundel(p, col, 1.56, 0.517, n=36, pattern=True)
    a = p.place((0.0, 0.0, 1.995), yaw=-18.0)
    h = [
        (-1.18, 0.397),
        (-1.061, 0.62),
        (-0.616, 0.945),
        (-0.438, 1.01),
        (-0.369, 1.028),
        (-0.319, 1.0),
        (0.348, 0.971),
        (0.704, 0.84),
        (0.997, 0.557),
        (1.047, 0.434),
    ]
    a.pot(
        (0.0, 0.0, 0.0),
        h,
        "orange"
        if p.collision
        else ["steel", "cobalt", "steel", "brass", "hull", "orange", "orange", "hull", "cobalt"],
        n=18 if p.collision else 44,
    )
    porthole(a.place((0.0, -0.884, 0.121), roll=90.0), 0.641, True)
    hatch = a.place((0.0, 0.0, 1.02))
    hatch.pot(
        (0.0, 0.0, 0.0),
        [(-0.054, 0.439), (0.077, 0.468), (0.136, 0.415), (0.271, 0.374), (0.332, 0.271)],
        "steel" if p.collision else ["cobalt", "steel", "brass", "blue"],
        18,
    )
    for mirror in (False, True):
        q = a.place(mirror=mirror)
        porthole(q.place((0.909, -0.133, 0.188), pitch=90.0), 0.344)
        # Rigid cradle and pressure bails reach the underside of the
        # diving bell. Flat skids share the top of the display platform.
        r = q.place((0.618, 0.0, -1.406))
        r.tile((0.0, 0.0, 0.0), (0.31, 1.906, 0.189), "steel", 0.091, 0.0 if p.collision else 0.026, 2)
        for side in (-1.0, 1.0):
            r.brace((0.0, 0.73 * side, 0.0), (0.039, 0.394 * side, 0.861), 0.13, 0.148, "cobalt", bevel=0.0)
            r.brace((0.0, 0.701 * side, 0.037), (0.276, 0.417 * side, 0.461), 0.096, 0.127, "brass", bevel=0.0)
        q.pot(
            (1.057, 0.386, -0.873),
            [(0.0, 0.149), (0.107, 0.237), (1.092, 0.244), (1.26, 0.194), (1.347, 0.083)],
            "orange" if p.collision else ["cobalt", "hull", "orange", "brass"],
            16,
        )
        q.brace((0.601, 0.342, -0.642), (1.249, 0.387, -0.607), 0.27, 0.177, "steel", bevel=0.0)
        if p.collision:
            continue
        for z in (-0.611, 0.104):
            hoop(q, (1.057, 0.386, z), 0.239, 0.239, 0.049, "blue", 20, 7)
        for j in range(5):
            q.block((1.06, 0.144, -0.441 + 0.097 * j), (0.186, 0.045, 0.037), "cobalt")
        q.rod((1.057, 0.386, 0.431), (1.057, 0.386, 0.706), 0.046, "steel", n=9)
        q.tube(
            path((1.057, 0.386, 0.673), (1.055, 0.37, 1.119), (0.429, 0.316, 1.274), (0.211, 0.231, 1.139)),
            0.054,
            "blue",
            n=8,
        )
        q.tube(
            path((0.481, -0.696, 0.39), (0.573, -0.743, 0.825), (0.312, -0.288, 1.131), (0.174, -0.276, 1.154)),
            0.039,
            "steel",
            n=7,
        )
        fixture = q.place((0.647, -0.63, -0.484), roll=89.0)
        fixture.disc((0.0, 0.0, 0.069), 0.157, 0.287, "cobalt", 14, 0.031)
        fixture.disc((0.0, 0.0, 0.21), 0.13, 0.054, "brass", n=12)
        fixture.disc((0.0, 0.0, 0.228), 0.097, 0.035, "cell", n=12)
        for step in (-0.049, 0.049):
            fixture.disc((step, 0.0, 0.243), 0.033, 0.041, "white", n=10)
        q.rod((0.601, -0.117, -1.402), (0.559, -0.373, -0.661), 0.033, "orange")
        q.rod((0.624, -0.8, -1.294), (0.937, -0.393, -0.623), 0.051, "steel")
        for j in range(3):
            r.block((0.017, 0.861 - j * 0.763, 0.013), (0.329, 0.075, 0.219), "brass")
    if p.collision:
        return
    sampler(a)
    for i in range(24):
        b = a.place(yaw=i * 15.0)
        b.disc((0.993, 0.0, -0.431), 0.036, 0.114, "steel", 8)
    hoop(hatch, (0.0, 0.0, 0.344), 0.232, 0.232, 0.031, "hull", n=22)
    hatch.disc((0.0, 0.0, 0.346), 0.113, 0.069, "orange", n=12)
    for j in range(3):
        hatch.place(yaw=j * 120.0).rod((0.06, 0.0, 0.349), (0.273, 0.0, 0.349), 0.031, "steel", n=6)


def exhibit(p, col, side):
    if side < 0:
        room_map(p, col)
        glider(p)
    else:
        bell(p, col)


def sampler(a):
    """Pressure sample cassettes with a stowed handling yoke on the left."""
    q = a.place((0.084, -0.978, -1.111))
    q.tile((0.0, 0.0, 0.0), (0.988, 0.39, 0.097), "cobalt", 0.071, 0.023, 2)
    for sign in (-1.0, 1.0):
        b = q.place(mirror=sign < 0)
        b.brace((0.394, 0.094, 0.0), (0.537, 0.356, -0.275), 0.126, 0.088, "brass", bevel=0.017)
        b.tube(
            path((0.431, -0.122, 0.0), (0.437, -0.139, 0.394), (0.394, 0.151, 0.447), (0.412, 0.212, 0.528), n=8),
            0.041,
            "steel",
            7,
        )
    for i in range(4):
        b = q.place((-0.319 + 0.211 * i, 0.0, 0.041))
        b.pot(
            (0.0, 0.0, 0.0),
            [(-0.013, 0.072), (0.029, 0.092), (0.274, 0.093), (0.298, 0.083), (0.333, 0.079), (0.362, 0.053)],
            ["steel", "hull" if i != 2 else "blue", "brass", "cobalt", "steel"],
            12,
        )
        b.disc((0.0, 0.0, 0.369), 0.05, 0.033, "warm" if i == 1 else "orange", 10)
    q.rod((-0.443, -0.139, 0.198), (0.443, -0.139, 0.198), 0.034, "brass")
    for i in (-1.0, 1.0):
        pivot = a.place((0.241 * i, -0.109, 1.272), pitch=i * 11)
        pivot.pot(
            (0.0, 0.0, 0.0),
            [(0.0, 0.093), (0.099, 0.108), (0.124, 0.057), (0.312, 0.041), (0.327, 0.067), (0.374, 0.045)],
            ["blue", "brass", "steel", "cyan", "steel"],
            n=10,
        )
    a.tube(
        path((-0.547, -0.06, 0.736), (-0.558, -0.377, 1.344), (-0.467, 0.558, 1.413), (-0.546, 0.239, 0.602)),
        0.038,
        "brass",
        8,
    )
    b = a.place((-0.986, -0.427, -0.222))
    v = np.array(
        [
            [0.286, -0.062, -0.121],
            [0.028, 0.026, -0.074],
            [-0.046, 0.0, -0.451],
            [0.303, -0.41, -0.677],
            [0.471, -0.467, -0.388],
        ]
    )
    for j, (lo, hi) in enumerate(zip(v[:-1], v[1:], strict=True)):
        b.brace(lo, hi, 0.114, 0.148, "steel" if j % 2 else "orange", bevel=0.021)
    for x in v[1:]:
        r = b.place(x, roll=90.0)
        r.disc((0.0, 0.0, 0.0), 0.099, 0.191, "cobalt", n=12, b=0.021)
        r.disc((0.0, 0.0, 0.102), 0.063, 0.043, "brass", n=10)
    b.tube(v + [0.064, 0.029, -0.044], 0.029, "blue", n=6)
