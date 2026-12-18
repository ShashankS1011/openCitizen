"""Real forms outside the recessed loft glazing, on both sides of the lane."""

from __future__ import annotations

from math import cos, sin, tau
from random import Random

from . import nursery, plant
from .metal import cubic


def rack(m, w, d, metal):
    """Bottom of a folding shelf on a vertical reveal. Centre is on the back edge."""
    m.box(0.0, -0.5 * d, -0.021, w, d, 0.044, metal, cut=0.017)
    for s in (-1.0, 1.0):
        x = s * (0.5 * w - 0.068)
        m.box(x, 0.012, -0.091, 0.056, 0.059, 0.24, m.graphite, cut=0.019)
        m.beam((x, 0.027, -0.19), (x, -d + 0.031, -0.024), 0.033, m.steel)
        m.box(x, -d + 0.032, 0.033, 0.026, 0.031, 0.137, m.graphite)
    m.beam((-0.5 * w + 0.064, -d + 0.036, 0.091), (0.5 * w - 0.064, -d + 0.036, 0.091), 0.024, m.bronze, n=6)


def galley(m):
    """Drying the cook's painted crocks, folded cups and a hooked dipper."""
    q = m.moved(-0.431, -0.561, 1.219)
    rack(q, 2.192, 0.229, m.bronze)
    for i in range(4):
        x = 0.214 * i - 0.839
        p = q.moved(x, -0.104)
        h = (0.173, 0.298, 0.189, 0.236)[i]
        p.lathe(
            ((-0.004, 0.063), (0.021, 0.081), (0.064, 0.076), (h - 0.029, 0.085), (h, 0.069)),
            m.hull if i % 3 else m.cobalt,
            10,
        )
        p.ring(0.0, 0.0, h - 0.044, 0.09, 0.09, 0.018, 0.027, m.bronze, 10)
        p.drum(0.0, 0.0, h, 0.074, 0.074, 0.023, m.graphite, 10)
        p.drum(0.0, 0.0, h + 0.019, 0.027, 0.027, 0.031, m.steel, 10)
    for j in range(3):
        u = q.moved(0.118 + 0.196 * j, -0.117)
        for i in range(3 if j == 0 else 1):
            u.moved(z=i * 0.041).lathe(
                ((-0.005, 0.043), (0.024, 0.073), (0.093, 0.089), (0.109, 0.081), (0.127, 0.068)), m.hull, 12
            )
    p = q.moved(0.801, -0.1)
    p.lathe(((-0.003, 0.069), (0.047, 0.093), (0.222, 0.08), (0.274, 0.099)), m.steel, 12)
    for j in range(6):
        p.beam(
            (0.0, 0.0, 0.211),
            (0.124 * cos(j * tau / 6), 0.044 * sin(j * tau / 6), 0.431 + 0.034 * (j % 3)),
            0.017,
            m.bronze,
            n=5,
        )
    # Copper dish rack on an actual return line, visible in side silhouette.
    q = m.moved(-0.624, -0.719, 2.519)
    q.beam((-1.024, 0.0, 0.0), (1.044, 0.0, 0.0), 0.032, m.steel, n=7)
    for i in (0, 1):
        x = -0.664 + 0.323 * i
        q.cable([(x, 0.0, 0.012), (x, -0.011, -0.109), (x, -0.031, -0.197)], 0.014, m.bronze, n=6)
        p = q.elevation(x, -0.022, -0.273)
        p.drum(0.0, 0.0, 0.0, 0.111, 0.111, 0.054, m.graphite, 14)
        p.ring(0.0, 0.0, 0.028, 0.107, 0.107, 0.017, 0.017, m.bronze, 14)


def silk(m):
    """A narrow drying loft with individual clamps, a fabric roller and a bobbin shelf."""
    q = m.moved(0.482, -0.101, 1.014)
    rack(q, 2.346, 0.307, m.graphite)
    for i in range(6):
        g = q.moved(0.261 * i - 0.949, -0.149)
        slot = (m.wine, m.linen, m.indigo, m.red, m.wine, m.linen)[i]
        h = (0.193, 0.404, 0.314, 0.269, 0.371, 0.255)[i]
        g.drum(0.0, 0.0, h * 0.453, 0.106, 0.106, h * 0.84, slot, 10)
        for z in (0.014, h * 0.865):
            g.drum(0.0, 0.0, z, 0.116, 0.116, 0.031, m.graphite, 10)
        g.drum(0.0, 0.0, 0.5 * h, 0.051, 0.051, h, m.steel, 9)
    for j in range(3):
        p = q.moved(0.749, -0.139, 0.061 * j, yaw=11.0 - 6.0 * j)
        p.box(0.0, 0.0, 0.034, 0.433, 0.229, 0.077, (m.linen, m.wine, m.indigo)[j], cut=0.036)
        p.box(0.0, -0.097, 0.028, 0.344, 0.051, 0.019, m.graphite)
    for i in range(4):
        x = -0.963 + i * 0.51
        q = m.moved(x + 0.478, -0.339, 2.811, yaw=7.0)
        q.box(0.0, 0.0, 0.004, 0.032, 0.034, 0.108, m.bronze)
        q.box(0.016, -0.023, 0.037, 0.031, 0.026, 0.059, m.steel)
    # Pulley cover with a loose tail falling into a small catcher.
    g = m.elevation(-1.289, -0.212, 1.666)
    g.drum(0.0, 0.0, 0.0, 0.341, 0.341, 0.083, m.graphite, 18)
    g.ring(0.0, 0.0, 0.071, 0.338, 0.338, 0.047, 0.114, m.bronze, 22)
    g.drum(0.0, 0.0, 0.041, 0.161, 0.161, 0.177, m.steel, 12)
    for j in range(6):
        p = g.moved(yaw=j * 60.0)
        p.beam((0.119, 0.011, 0.082), (0.311, 0.065, 0.079), 0.037, m.steel)
    g.ring(0.0, 0.0, 0.121, 0.142, 0.142, 0.025, 0.045, m.rose, 16)
    g.cable(
        cubic(
            (0.296, -0.011, 0.063), (0.283, -0.719, 0.06), (-0.053, -0.686, 0.043), (-0.219, -0.734, -0.076)
        ),
        0.022,
        m.bronze,
    )


def arcade(m, lip):
    """A fluted brass sun at the centre of an open, three-arch winter garden."""
    q = m.elevation(0.0, lip, 2.627)
    q.ring(0.0, 0.0, 0.0, 0.29, 0.29, 0.038, 0.079, m.bronze, 24)
    q.ring(0.0, 0.0, 0.008, 0.083, 0.083, 0.021, 0.086, m.jade, 16)
    for k in range(12):
        p = q.moved(yaw=30.0 * k)
        p.beam((0.064, 0.0, 0.0), (0.151, 0.061, 0.0), 0.029, m.steel)
        p.beam((0.151, 0.061, 0.0), (0.281, 0.0, 0.0), 0.031, m.bronze)
    for s in (-1.0, 1.0):
        q.cable(
            cubic(
                (s * 0.248, 0.077, 0.0),
                (s * 0.389, 0.264, 0.0),
                (s * 0.41, 0.248, 0.0),
                (s * 0.586, 0.166, 0.0),
            ),
            0.036,
            m.steel,
        )
    q.box(0.0, 0.31, 0.0, 0.048, 0.242, 0.047, m.graphite)
    for i in (-1.0, 1.0):
        # Leave the entire gallery behind the grilles clear at knee height.
        q = m.moved(i * 1.876, -0.116, 0.889)
        rack(q, 1.469, 0.172, m.bronze)
        for s in (-1.0, 1.0):
            q.box(s * 0.746, 0.048, -0.127, 0.213, 0.111, 0.118, m.bronze, cut=0.021)
        for j in range(4):
            g = q.moved((j - 1.5) * 0.283, -0.086)
            nursery.planter(g, 0.079, 0.173, m.steel)
            nursery.spray(
                g.moved(z=0.158), 0.139, 0.26 + 0.06 * ((i + j) % 3), 331 + j * 7 + i, count=8, blooms=False
            )


def locker(m):
    """Oil-sight glass in a heat jacket. Rings couple the drum to a return port."""
    g = m.elevation(-0.387, -0.811, 1.481)
    g.drum(0.0, 0.0, -0.051, 0.296, 0.296, 0.145, m.graphite, 18)
    plant.pressure(g.moved(z=0.008), 0.259, m.bronze)
    for side in (-1.0, 1.0):
        x = 0.176 * side
        p = g.moved(x, -0.491, -0.009)
        p.plate(0.168, 0.354, 0.042, m.tire, 0.065)
        for i in range(6):
            p.box(
                0.0,
                -0.116 + i * 0.046,
                0.043,
                0.081,
                0.025,
                0.024,
                m.honey if i < (2 if side < 0 else 4) else m.steel,
            )
    for i in range(2):
        q = m.moved(0.231 + i * 0.253, -0.242, 1.02)
        q.cable(
            cubic((-0.117, 0.0, -0.438), (0.0, -0.54, -0.252), (0.133, -0.436, 0.547), (-0.253, 0.0, 0.668)),
            0.084,
            m.bronze,
        )
        for x, z in ((-0.117, -0.438), (-0.253, 0.668)):
            q.beam((x, 0.0, z), (x, 0.336, z), 0.113, m.steel, n=8)
            q.elevation(x, 0.0, z).ring(0.0, 0.0, 0.0, 0.094, 0.094, 0.044, 0.051, m.graphite, 10)
    for i in range(4):
        q = m.moved(-1.023, -0.171, 0.854 + i * 0.234)
        q.beam((-0.489, 0.0, 0.0), (0.24, 0.0, 0.0), 0.062, m.steel, n=7)
        q.box(-0.117, 0.0, 0.0, 0.054, 0.234, 0.123, m.bronze, cut=0.014)


def balcony(m):
    """Book spines, lamp, window box and a brake wheel on an outside blind."""
    q = m.moved(-0.418, -0.097, 1.421)
    rack(q, 1.938, 0.194, m.steel)
    rng = Random(637)
    u = -0.81
    for i in range(12):
        w = rng.uniform(0.044, 0.113)
        h = rng.uniform(0.188, 0.302)
        p = q.moved(x=u, y=-0.077)
        p.box(0.0, 0.0, 0.5 * h, w, 0.146, h, (m.cobalt, m.graphite, m.steel, m.bronze)[i % 4], cut=0.009)
        p.box(0.0, -0.069, h * 0.78, w * 0.76, 0.024, 0.019, m.hull)
        u += w + 0.008
    p = q.moved(0.483, -0.107)
    p.drum(0.0, 0.0, 0.013, 0.085, 0.085, 0.034, m.graphite, 10)
    p.drum(0.0, 0.0, 0.206, 0.016, 0.016, 0.41, m.bronze, 7)
    p.lathe(((0.317, 0.122), (0.361, 0.128), (0.494, 0.079)), m.warm, 14)
    p.drum(0.0, 0.0, 0.489, 0.087, 0.087, 0.027, m.steel, 14)
    g = m.elevation(2.227, -0.064, 1.873)
    g.ring(0.0, 0.0, 0.141, 0.524, 0.524, 0.046, 0.091, m.graphite, 24)
    g.ring(0.0, 0.0, 0.166, 0.511, 0.511, 0.038, 0.076, m.steel, 24)
    g.drum(0.0, 0.0, 0.088, 0.166, 0.166, 0.336, m.bronze, 16)
    for j in range(8):
        p = g.moved(yaw=j * 45.0)
        p.beam((0.057, 0.0, 0.162), (0.51, 0.0, 0.135), 0.044, m.graphite)
    g.box(0.46, 0.0, 0.179, 0.061, 0.064, 0.179, m.bronze, cut=0.011)


def rear(q, width, seed):
    """Different shutters on the service side, with ledges and spool guides."""
    for i in (-1.0, 1.0):
        p = q.moved(i * (width * 0.5 - 0.117), 0.179, 0.072)
        p.drum(0.0, 0.0, 0.066, 0.048, 0.048, 0.169, q.steel, 10)
        p.ring(0.0, 0.0, 0.132, 0.113, 0.113, 0.019, 0.036, q.bronze, 14)
        for j in range(5):
            p.moved(yaw=j * 72.0).box(0.068, 0.0, 0.126, 0.092, 0.018, 0.023, q.graphite)
    x = 0.331 * width * (1.0 if seed % 2 else -1.0)
    q.cable(
        cubic((x, 0.151, 0.148), (x - 0.186, 0.047, 0.216), (x + 0.139, -0.198, 0.094), (x, -0.767, 0.039)),
        0.024,
        q.graphite,
    )
    q.box(0.0, -0.372, 0.086, width - 0.228, 0.173, 0.182, q.graphite, cut=0.017)
    for j in range(4):
        p = q.moved((j - 1.5) * 0.206, -0.269, 0.119)
        p.box(0.0, 0.0, 0.0, 0.197, 0.094, 0.108, q.steel, cut=0.017)
        p.box(0.0, 0.007, 0.04, 0.141, 0.033, 0.037, q.lit)


def _roll(q, y, length, slot):
    """A horizontal cloth roll constrained by two saddle plates."""
    q.beam((-0.55 * length, y, 0.156), (0.55 * length, y, 0.156), 0.074, q.steel, n=8)
    q.beam((-0.5 * length, y, 0.156), (0.5 * length, y, 0.156), 0.225, slot, n=12)
    for s in (-1.0, 1.0):
        x = s * length * 0.519
        q.box(x, y, 0.093, 0.061, 0.293, 0.243, q.graphite, cut=0.024)
        q.beam((x, y, 0.16), (x, y, 0.239), 0.093, q.bronze, n=7)
    for sign in (-1.0, 1.0):
        x = 0.367 * length * sign
        q.beam((x - 0.037, y, 0.156), (x + 0.037, y, 0.156), 0.234, q.steel, n=12)


def return_air(q, width, seed, finish):
    """Separate rear equipment sized for the trade it serves.

    The rear fascia sits 328 mm inside the limit. These returns keep a
    maintenance gap behind the rear edge of the gutter even at the impeller.
    """
    if seed == 0:
        # Kitchen heat exchanger, with a copper manifold low on the casing.
        q.plate(width - 0.099, 2.254, 0.074, q.graphite, 0.109)
        q.moved(z=0.071).banding(width - 0.143, 2.196, 0.044, 0.028, finish, 0.097)
        plant.wheel(q.moved(y=0.397, z=0.071), 0.574, q.steel, blades=9, tell=q.warm)
        plant.ribs(q.moved(y=-0.646, z=0.071), width - 0.344, 0.676, q.graphite, steps=8, offset=0.081)
        for j in (-1.0, 1.0):
            x = j * (width * 0.5 - 0.238)
            q.cable(
                cubic(
                    (x, -1.35, 0.091), (x, -0.071, 0.233), (x, -0.092, 0.221), (x - 0.246 * j, -0.263, 0.07)
                ),
                0.071,
                q.bronze,
                n=8,
            )
            q.box(x, -1.046, 0.114, 0.121, 0.153, 0.158, q.steel, cut=0.019)
    elif seed == 1:
        # Fabric workshop. Spare bolts are fed into the heat rack on the return.
        plant.cooler(q.moved(y=0.577), width - 0.127, 0.974, finish, tell=q.rose)
        q.moved(y=-0.534).plate(width - 0.164, 1.143, 0.049, q.graphite)
        for j, slot in enumerate((q.wine, q.linen, q.indigo)):
            _roll(q, -0.879 + j * 0.349, width - 0.42, slot)
    elif seed == 2:
        # The winter garden has a concentric return and a planter rack.
        plant.cooler(q.moved(y=0.639), width - 0.13, 0.859, finish, pair=True, tell=q.jade)
        p = q.moved(y=-0.456)
        plant.ribs(p, width - 0.126, 1.138, q.graphite, steps=9, offset=0.086)
        p.box(0.0, -0.396, 0.149, width - 0.146, 0.277, 0.25, finish, cut=0.051)
        p.box(0.0, -0.277, 0.158, width - 0.184, 0.083, 0.258, q.graphite, cut=0.019)
        p.box(0.0, -0.389, 0.272, width - 0.268, 0.024, 0.027, q.steel)
        for j in range(6):
            # Pivot of the leaf generator is vertical, on the actual soil.
            pot = p.moved((j - 2.5) * 0.249, -0.249, 0.138).pitched(-90.0)
            nursery.spray(pot, 0.088, 0.276 + 0.049 * ((2 * j) % 5), 383 + j, count=7, blooms=False)
        for sign in (-1.0, 1.0):
            x = sign * (0.5 * width - 0.168)
            p.beam((x, -0.513, 0.039), (x, -0.368, 0.221), 0.052, q.graphite)
    elif seed == 3:
        # Pressure plant. The tell is mounted on the common feed.
        q.plate(width - 0.104, 2.261, 0.066, q.graphite, 0.138)
        g = q.moved(y=0.39, z=0.063)
        g.banding(width - 0.247, 1.389, 0.064, 0.048, finish, 0.161)
        plant.wheel(g, 0.627, finish, blades=11, tell=q.honey)
        for j in (-1.0, 1.0):
            x = 0.383 * j
            plant.downspout(q.moved(x, -1.309, 0.062), 0.983, 0.167, q.bronze, kick=0.106 * j)
        q.box(0.0, -0.674, 0.138, width - 0.261, 0.127, 0.237, q.steel, cut=0.036)
        plant.pressure(q.moved(y=-0.674, z=0.167), 0.261, q.hull)
    else:
        # Rear of the walk-up has a maintenance grille and a loose hose.
        plant.cooler(q.moved(y=0.633), width - 0.127, 0.828, finish, pair=True)
        plant.ribs(q.moved(y=-0.481), width - 0.13, 1.217, q.graphite, steps=11, offset=0.105)
        q.cable(
            cubic(
                (-0.543, 0.363, 0.055), (-0.44, -1.434, 0.327), (0.689, -1.013, 0.235), (0.549, 0.094, 0.039)
            ),
            0.062,
            q.bronze,
            n=8,
        )
        q.cable(
            cubic(
                (-0.418, 0.223, 0.059), (-0.296, -0.927, 0.267), (0.549, -1.047, 0.174), (0.562, 0.081, 0.047)
            ),
            0.043,
            q.graphite,
            n=7,
        )
