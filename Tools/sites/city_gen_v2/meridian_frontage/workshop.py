"""The sailmakers' workroom.

An open roll press holds one cut panel on a lifter under the narrow end.
The second workstation is a splayed loom for reinforcing the sail edges.
Bolts of cloth, a set of drying shrouds and hung splices carry the work
all the way from the window to the rear service racks.
"""

from __future__ import annotations

from math import pi
from random import Random

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_beacons.atelier import hoop, ringwall
from . import archive
from .benches import counter, rack
from .joinery import METALS, casing, hose


def bobbin(a, length, r, c, colour, *, worn=False):
    """Spool turned about local Z. Includes the sleeve on the axle."""
    d = 0.5 * length
    a.pot(
        (0.0, 0.0, 0.0),
        [(-d, 0.631 * r), (-d + 0.042, r), (d - 0.048, r), (d, 0.631 * r)],
        [c.pin, colour, c.pin],
        n=14,
    )
    for s in (-1.0, 1.0):
        a.disc((0.0, 0.0, s * d), 1.131 * r, 0.059, c.shoe, 14, 0.012)
        a.disc((0.0, 0.0, s * (d + 0.031)), 0.545 * r, 0.043, c.pin, 10, 0.0)
        if worn:
            for j in range(3):
                hoop(
                    a,
                    (0.0, 0.0, s * (d - 0.051 - 0.081 * j)),
                    r,
                    r,
                    0.017,
                    colour if j else c.pin,
                    n=13,
                    lathe=6,
                )
        else:
            a.disc((0.0, 0.0, 0.63 * d * s), r + 0.012, 0.043, c.lining, 14, 0.0)


def panel(p, c):
    """Pleated selvedge. End view of the fabric curls over the counter lip."""
    x = np.linspace(-1.0, 1.0, 29)
    y = np.array([-0.677, -0.666, -0.641, -0.605, -0.566, -0.481, -0.238, 0.0, 0.251, 0.477])
    z = np.array([-0.201, -0.097, -0.034, 0.0, 0.025, 0.041, 0.042, 0.037, 0.038, 0.069])
    a = np.linspace(0.0, 1.0, len(y))[:, None]
    wave = 0.048 * (1.0 + np.cos(5.2 * pi * x + 0.308 + 1.72 * a)) * 0.5 + 0.061 * a * a
    xx = 0.611 * x - 0.11 * a + 0.083 * np.sin(pi * a)
    yy = y[:, None] + 0.022 * x
    zz = z[:, None] + wave
    t = point(xx, yy, zz)
    b = t - [0.0, 0.0, 0.064] + point(0.0, 0.046 * (1 - a) ** 5, 0.0)
    p.ribbon(t, b, c.accent, c.shoe, c.pin)
    for i in (3, 6, 21, 24):
        p.tube(t[:, i], 0.016, c.pin if i in (6, 21) else c.heat, n=6)
    for s in (-0.51, 0.47):
        a = p.place((s, 0.469, 0.213), pitch=90.0)
        a.disc((0.0, 0.0, 0.0), 0.058, 0.123, c.pin, n=10, b=0.007)
        a.rod((0.0, 0.0, -0.198), (0.0, 0.0, 0.198), 0.029, c.shoe, 8)
        p.brace((s, 0.514, -0.017), (s, 0.463, 0.217), 0.083, 0.103, c.shoe, bevel=0.0)
    p.place((-0.046, 0.466, 0.199), pitch=90.0).disc((0.0, 0.0, 0.0), 0.121, 1.159, c.accent, n=18, b=0.013)


def sewing(p, c):
    """A tethered work head with twin ceramic thread stands."""
    plinth = p.place((-1.183, 0.0, 0.0))
    plinth.tile((0.0, 0.0, 0.07), (0.589, 0.793, 0.17), c.shoe, 0.091, 0.023, 2)
    plinth.tile((0.0, 0.0, 0.156), (0.479, 0.611, 0.052), c.pin, 0.071, 0.011, 2)
    plinth.disc((0.0, 0.0, 0.202), 0.211, 0.167, c.shoe, 12, 0.014)
    arc = path(
        (0.0, 0.0, 0.234),
        (0.0, 0.0, 0.693),
        (0.161, 0.0, 0.759),
        (0.782, 0.0, 0.67),
        (1.144, 0.0, 0.501),
        n=15,
    )
    casing(plinth, arc, 0.182, 0.194, c.body, 0.037, smooth=True)
    for s in (-1.0, 1.0):
        plinth.tube(arc + [0.0, 0.089 * s, 0.0], 0.043, c.shoe, 7)
        plinth.tube(arc + [0.0, 0.112 * s, 0.0], 0.021, c.pin, 6)
        a = plinth.place((0.0, 0.198 * s, 0.287))
        bobbin(a, 0.263, 0.081, c, c.accent if s > 0 else c.body)
        thread = path(
            (0.0, 0.0, 0.145),
            (0.057, 0.153 * s, 0.567),
            (0.59, -0.141 * s, 0.633),
            (1.173, -0.202 * s, 0.293),
            n=15,
        )
        a.tube(thread, 0.009, c.heat, 6)
    q = p.place((-0.051, 0.0, 0.0))
    q.pot(
        (0.0, 0.0, 0.0),
        [(0.104, 0.075), (0.173, 0.132), (0.34, 0.09), (0.464, 0.145), (0.628, 0.146), (0.666, 0.091)],
        [c.pin, c.shoe, c.lamp2, c.pin, c.shoe],
        n=12,
    )
    q.rod((0.0, 0.0, 0.027), (0.0, 0.0, 0.129), 0.024, c.shoe, 8)
    q.rod((-0.082, 0.0, 0.075), (0.082, 0.0, 0.075), 0.024, c.pin, 8)
    for j, col in enumerate((c.body, c.accent, c.lining)):
        a = p.place((0.817 + j * 0.303, -0.011, 0.149 - 0.026 * (j % 2)), roll=90.0, pitch=3.6 * (j - 1))
        bobbin(a, 0.747, 0.138 - 0.019 * (j % 2), c, col)
    panel(p, c)


def folded(p, c):
    """Fabric and halyards suspended between the front beams."""
    z = 2.858
    p.rod((-2.079, 0.0, z), (2.11, 0.0, z), 0.069, c.shoe, n=8)
    p.rod((-2.037, 0.0, z - 0.137), (2.113, 0.0, z - 0.137), 0.041, c.pin, n=8)
    for i in range(7):
        x = 0.594 * (i - 3)
        a = p.place((x, 0.0, z))
        h = 0.651 + 0.45 * np.sin(0.513 * i) ** 2
        t = np.linspace(0.0, 1.0, 13)[:, None]
        u = np.linspace(-1.0, 1.0, 10)
        surface = point(
            0.228 * u + 0.144 * t,
            -0.048 - 0.044 * np.cos(2 * pi * u - 0.827 * t) - 0.06 * np.sin(t * pi),
            -h + 0.141 * u**2 * (1.0 - t) + h * t,
        )
        a.ribbon(surface, surface + [0.0, 0.054, 0.0], c.accent if i in (0, 3, 4) else c.body, c.shoe, c.pin)
        a.tube(surface[0], 0.016, c.heat if i % 3 else c.pin, n=7)
        for j in (2, 7):
            a.tube(surface[:, j], 0.013, c.pin, n=6)
            a.place((surface[-1, j, 0], 0.0, 0.0), pitch=90.0).disc(
                (0.0, 0.0, 0.0), 0.114, 0.052, c.pin, 12, 0.0
            )
    for x in (-1.528, 0.074, 1.563):
        hose(p, (x, 0.0, z - 0.141), (x, 0.0, z + 0.653), 0.05, c.pin, c.shoe, n=7)


def shrouds(p, c):
    """Sliding headpoints hold four pairs of differently gathered cords."""
    for x in (-1.821, 1.821):
        p.rod((x, 0.0, 0.59), (x, 0.0, 3.613), 0.038, c.shoe, 7)
        for h in (0.774, 2.186, 3.192):
            p.place((x, 0.0, h), roll=90.0).disc((0.0, 0.0, 0.0), 0.104, 0.166, c.pin, 12)
    p.rod((-1.971, 0.0, 3.048), (1.963, 0.0, 3.048), 0.061, c.pin, 8)
    for i in range(5):
        a = 0.627 * (i - 2)
        b = 1.641 if i >= 2 else -1.641
        u = np.linspace(0.0, 1.0, 25)
        for s in (-1.0, 1.0):
            x = a + 0.132 * s + (b - a) * u
            y = s * 0.051 + 0.013 * np.sin(u * pi * 7)
            z = 3.048 - 1.217 * np.sin(pi * u) - 0.88 * u - 0.069 * i * u * (1.0 - u)
            p.tube(point(x, y, z), 0.023, c.accent if i % 2 else c.pin, n=7)
            q = p.place((x[0], 0.0, z[0]), pitch=90.0)
            q.disc((0.0, 0.0, 0.0), 0.087, 0.081, c.shoe, 10)
            p.rod((x[-1], y[-1], z[-1]), (np.sign(b) * 1.848, 0.0, 2.186), 0.029, c.pin, n=6)


def weaving(p, c):
    """A bowed frame, with a recessed vertical warp and a free upper half."""
    base = 0.537
    p.tile((0.0, 0.0, 0.23), (2.791, 1.141, 0.444), c.shoe, 0.238, 0.0 if p.collision else 0.031, 2)
    p.tile(
        (0.0, 0.0, base - 0.076), (2.889, 1.193, 0.157), c.counter, 0.234, 0.0 if p.collision else 0.017, 2
    )
    q = p.place((0.0, 0.0, 1.635), roll=90.0)
    ringwall(
        q,
        (0.0, 0.0, 0.0),
        [(0.947, -0.136), (1.119, -0.136), (1.181, -0.074), (1.152, 0.117), (0.952, 0.141)],
        c.lining if p.collision else [c.pin, c.lining, c.body, c.pin, c.shoe],
        n=18 if p.collision else 42,
    )
    for s in (-1.0, 1.0):
        p.brace((1.233 * s, 0.0, 0.483), (1.023 * s, 0.0, 1.777), 0.16, 0.298, c.shoe, bevel=0.0)
    if p.collision:
        p.block((0.0, 0.0, 1.311), (1.578, 0.28, 1.42), c.pin)
        return
    p.tile((0.0, 0.0, 0.187), (2.849, 1.198, 0.068), c.lamp2, 0.209, 0.011, 2)
    for i in range(18):
        a = q.place(yaw=i * 20.0)
        a.block((0.0, 1.036, 0.127), (0.093, 0.178, 0.062), c.accent if i % 3 == 0 else c.lining)
        a.disc((0.0, 1.064, 0.149), 0.037, 0.044, c.pin, n=8, b=0.0)
    hoop(q, (0.0, 0.0, 0.12), 1.111, 1.111, 0.036, c.pin, n=42, lathe=7)
    hoop(q, (0.0, 0.0, 0.126), 0.998, 0.998, 0.029, c.lining, n=42, lathe=7)
    for s in (-1.0, 1.0):
        q.rod((1.085 * s, 0.0, -0.321), (1.085 * s, 0.0, 0.363), 0.081, c.pin, n=9)
        bobbin(q.place((1.085 * s, 0.0, 0.291)), 0.328, 0.208, c, c.accent, worn=True)
        for y in (-0.109, 0.109):
            p.rod((1.304 * s, y, base - 0.022), (1.112 * s, y, 1.597), 0.036, c.pin, n=7)
    # A continuous strip travels through a comb to a pair of moving rolls.
    for z in (-0.631, 0.533):
        a = q.place((0.0, z, 0.0), pitch=90.0)
        a.rod((0.0, 0.0, -0.934), (0.0, 0.0, 0.934), 0.057, c.pin, n=9)
        bobbin(a, 1.483, 0.111, c, c.lining)
    u = np.linspace(-0.724, 0.724, 23)
    v = np.linspace(-0.623, 0.074, 11)[:, None]
    chart = point(u, v + 0.043 * np.sin(pi * u * 2.0), 0.124 + 0.037 * np.cos(17.51 * u + 0.798 * v))
    q.ribbon(chart, chart - [0.0, 0.0, 0.064], c.accent, c.body, c.lining)
    for i, x in enumerate(u):
        z = 0.094 if i % 3 else 0.111
        line = path(chart[-1, i], (x**3, 0.317, z + 0.112 * np.sin(12 * x)), (x, 0.539, 0.091), n=10)
        q.tube(line, 0.016, c.body if i % 3 else c.pin, n=6)
    for v in (1, 3, 9):
        q.tube(chart[v], 0.016, c.heat if v == 3 else c.pin, n=6)
    q.rod((-0.927, 0.124, 0.112), (0.933, 0.124, 0.112), 0.046, c.shoe, n=8)


def cargo(p, c):
    """Storage rack in the rear service bay."""
    a = p.place((0.0, 1.821, 0.0))
    rand = Random(632)
    ends = (-5.437, -3.264, -1.102, 1.082, 3.279, 5.431)
    for x in ends:
        a.tile((x, -0.102, 1.243), (0.162, 0.369, 2.451), c.shoe, 0.054, 0.017, 1)
        a.block((x, -0.282, 1.825), (0.073, 0.071, 0.914), c.pin)
        a.block((x, -0.307, 1.844), (0.034, 0.058, 0.503), c.lamp)
    for i, (x, x1) in enumerate(zip(ends[:-1], ends[1:], strict=True)):
        w = x1 - x
        left = 0.5 * (x + x1)
        q = a.place((left, 0.0, 0.0))
        for j in (0, 1):
            rack(q, w, 0.328, 0.334 if j == 0 else 2.419, c, lamps=j == 1)
        if i % 2:
            for j in range(4):
                b = q.place((0.0, -0.218, 0.644 + 0.454 * j), pitch=90.0)
                b.rod((0.0, 0.0, -1.092), (0.0, 0.0, 1.092), 0.046, c.pin, 7)
                bobbin(b, 1.791, 0.163, c, (c.accent, c.lining, c.body, c.heat)[(i + j) % 4])
            continue
        for j in range(5):
            col = (c.body, c.accent, c.shoe, c.heat)[rand.randrange(4)]
            q0 = q.place((0.368 * (j - 2), -0.148, 0.0))
            ht = rand.uniform(1.226, 1.892)
            b = q0.place((0.0, 0.0, 0.372 + ht * 0.5))
            bobbin(b, ht, 0.155, c, col)
            q0.rod((0.0, 0.0, 0.212), (0.0, 0.0, 2.431), 0.038, c.shoe, n=7)
        for h in (0.692, 1.527):
            q.rod((-1.087, -0.333, h), (1.087, -0.333, h), 0.037, c.pin, n=7)


def sail(p, g):
    c = METALS[g.family]
    desk = p.place((-3.367, 0.064, 0.0))
    counter(desk, 3.413, 1.207, 1.025, c, folded=True)
    weaving(p.place((3.789, 0.056, 0.0), yaw=-19), c)
    if p.collision:
        return
    sewing(desk.place((0.0, 0.0, 1.023)), c)
    cargo(p, c)
    folded(p.place((-3.518, g.frontage, 0.0)), c)
    shrouds(p.place((3.518, g.frontage, 0.0)), c)


def build(p, g):
    {"chartroom": archive.build, "loftworks": sail}[g.family](p, g)
