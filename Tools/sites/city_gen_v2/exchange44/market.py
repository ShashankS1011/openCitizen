"""The fruit stall with its press and bale doors. Shared hardware for the awnings."""

from __future__ import annotations

from math import cos, pi, sin

from .ferment import height
from .forms import (
    AWNING,
    BERRY,
    CLAY,
    HONEY,
    JADE,
    TEAL,
    TILE,
    WHITE,
    bend,
    deck,
    loop,
    oval,
    panel,
    prolong,
    radial,
    revolved,
    skin,
    tube,
)
from .wares import (
    basket,
    bunch,
    can,
    flagon,
    flywheel,
    gauge,
    lampwork,
    locker,
    mug,
    table,
)


def shade(p, i, x1, x2):
    """A reefed canvas shade strung under the leeward edge of the roof."""
    n = 9 if not i else 7
    y = 1.966

    def station(t, v):
        x = x1 + (x2 - x1) * t
        a = sin(pi * t)
        return x, y + 1.399 * v + 0.106 * a, 3.331 - 0.146 * a + 0.74 * v * v + 0.147 * (1.0 - t)

    for v in (0.0, 1.0):
        path = [station(j / n, v) for j in range(n + 1)]
        tube(p, path, 0.054, p.slate, 7)
        for j in (0.0, 0.52, 1.0):
            x, b, z = station(j, v)
            p.beam((x, b, z), (x, b, height(i, x, b) - 0.106), 0.051, p.brass, n=6)
    for j in range(n):
        row = [j / n, (j + 0.5) / n, (j + 1) / n]
        f = (AWNING, BERRY, CLAY, BERRY)[j % 4] if i == 0 else (p.blue, JADE, WHITE)[j % 3]
        cloth = [[station(t, v) for t in row] for v in (0.0, 0.182, 0.402, 0.685, 1.0)]
        skin(p, cloth, 0.033, f)
        # A dipped valance with its own rolled lower edge.
        trim = []
        for k in range(5):
            u, v, z = station((j + 0.25 * k) / n, 0.0)
            trim.append((u, v - 0.03, z - 0.154 - 0.144 * sin(pi * k * 0.25)))
        valance = [trim, [station((j + 0.25 * k) / n, 0.0) for k in range(5)]]
        skin(p.elevation(), [[(x, z, -y) for x, y, z in row] for row in valance], 0.021, f)
        tube(p, trim, 0.022, p.brass, 5)
        if j:
            tube(p, [station(row[0], v) for v in (0.0, 0.182, 0.402, 0.685, 1.0)], 0.031, p.timber, 6)


def rose(p, i, x, y):
    """A pressed ring fitted to the soffit takes the load from a pendant."""
    q = p.moved(x, y)
    z = height(i, x, y)
    cover = [(u, v, height(i, x + u, y + v) - 0.061) for u, v, _ in oval(0.0, 0.0, 0.0, 0.131, 0.131, 10)]
    q.loft(
        [oval(0.0, 0.0, z - 0.239, 0.067, 0.067, 10), oval(0.0, 0.0, z - 0.199, 0.128, 0.128, 10), cover],
        p.bronze,
    )
    loop(q, 0.071, z - 0.233, 0.031, 0.041, p.brass, 10)


def shopfront(p, x1, x2, slot, bar, bronze):
    """A hand-built horseshoe shutter half open on the public face."""
    x = 0.5 * (x1 + x2)
    w = x2 - x1
    y = 6.458
    q = p.moved(x, y)
    crown = [(w * 0.5 * cos(pi * j / 14.0), 0.0, 2.616 + 1.035 * sin(pi * j / 14.0)) for j in range(15)]
    bend(q, crown, 0.278, 0.243, p.timber, along=(0.0, 1.0, 0.0))
    for s in (-1.0, 1.0):
        tube(q, prolong([(x, y + 0.144 * s, z) for x, y, z in crown], 0.048), 0.041, p.brass, 6)
    q.box(0.0, 0.0, 2.578, w, 0.205, 0.162, p.black)
    # The crown lights from either side, with a rain opening between vanes.
    for j in range(-4, 5):
        u = j / 5.18
        so = sin(pi * 0.5 * u)
        z = 2.62 + 1.029 * cos(pi * 0.5 * u)
        q.beam((u * 0.211 * w, 0.0, 2.592), (so * 0.5 * w, 0.0, z), 0.059, bronze, 0.072)
    g = q.elevation(z=2.615)
    g.drum(0.0, 0.0, 0.0, 0.227, 0.227, 0.238, bronze, 16)
    g.drum(0.0, 0.0, 0.0, 0.129, 0.129, 0.277, HONEY, 16)
    q.box(0.0, 0.0, 0.59, w + 0.062, 0.223, 1.136, bar, True, 0.05)
    q.box(0.0, 0.0, 1.118, w + 0.035, 0.554, 0.114, p.timber, True, 0.037)
    for j in range(3):
        a = q.moved((j - 1) * w * 0.267, 0.0, 0.574, yaw=180.0)
        panel(a, 0.0, -0.117, 0.0, w * 0.241, 0.765, 0.086, p.timber, 0.054)
        panel(a, 0.0, -0.15, 0.0, w * 0.214, 0.637, 0.065, slot, 0.078)
        # The middle pull has a lock. Outer bins have pickup handles
        # low enough to operate with a basket balanced against one hip.
        if j == 1:
            g = a.elevation(y=-0.18, z=0.061)
            g.drum(0.0, 0.0, 0.0, 0.168, 0.168, 0.073, p.bronze, 14)
            loop(g, 0.13, 0.044, 0.026, 0.031, p.brass, 14)
            g.drum(0.0, 0.0, 0.057, 0.091, 0.091, 0.046, p.slate, 12)
            g.box(0.0, 0.0, 0.079, 0.039, 0.12, 0.029, p.brass, False, 0.013)
        else:
            panel(a, 0.0, -0.161, 0.049, 0.446, 0.204, 0.073, p.slate, 0.069)
            profile = [
                (-0.17, -0.18, 0.059),
                (-0.134, -0.252, 0.064),
                (-0.081, -0.283, 0.058),
                (0.094, -0.283, 0.058),
                (0.152, -0.252, 0.064),
                (0.183, -0.184, 0.059),
            ]
            tube(a, profile, 0.025, p.brass, 8)
        for side in (-1.0, 1.0):
            a.box(side * w * 0.074, -0.187, -0.263, 0.121, 0.054, 0.081, p.brass, False, 0.017)
            a.box(side * w * 0.074, -0.194, -0.296, 0.094, 0.067, 0.041, p.slate)
    q.box(0.0, 0.105, 0.161, w - 0.14, 0.098, 0.158, p.slate)
    for x0 in (-1.0, 1.0):
        a = q.moved(0.5 * w * x0, side=x0)
        for j in range(3):
            u = -0.178 - 0.143 * j
            a.box(u, 0.0, 1.845, 0.11, 0.176, 1.386, p.bronze)
            a.box(u, 0.0, 1.576, 0.116, 0.193, 0.041, p.brass)


def crusher(p):
    """A hand press and its transverse shaft, seen in the side street."""
    p.drum(0.0, 0.0, 0.142, 0.762, 0.762, 0.245, p.timber, 12, True)
    revolved(p, [(0.224, 0.659), (0.475, 0.496), (0.829, 0.478), (0.97, 0.612)], p.blue, 16, True)
    p.drum(0.0, 0.0, 0.948, 0.722, 0.722, 0.097, p.brass, 20)
    revolved(p, [(0.974, 0.514), (1.318, 0.594), (1.527, 0.537)], p.timber, 16, True)
    for r, z in ((0.531, 1.057), (0.587, 1.358), (0.547, 1.524)):
        loop(p, r, z, 0.075, 0.083, p.steel, 16)
    for j in range(12):
        q = radial(p, 0, 0, 30.0 * j)
        q.beam((0.0, -0.544, 1.03), (0.0, -0.567, 1.502), 0.031, p.brass)
    for x in (-1.0, 1.0):
        p.box(x * 0.643, 0.0, 1.584, 0.108, 0.169, 1.306, p.bronze, True, 0.036)
    p.box(0.0, 0.0, 2.227, 1.512, 0.235, 0.208, p.slate, True, 0.041)
    p.drum(0, 0, 1.581, 0.422, 0.422, 0.162, p.timber, 16)
    p.drum(0, 0, 2.119, 0.113, 0.113, 1.034, p.steel, 14)
    for j in range(8):
        p.drum(0.0, 0.0, 1.715 + 0.055 * j, 0.139, 0.139, 0.031, p.brass, 9)
    flywheel(p.moved(z=2.525), 0.461)
    tube(
        p,
        [(0.0, -0.64, 0.948), (0.0, -0.771, 0.938), (0.0, -0.805, 0.873), (0.0, -0.805, 0.78)],
        0.044,
        p.brass,
    )
    tray = p.moved(y=-0.711, z=0.142)
    tray.drum(0.0, 0.0, 0.014, 0.19, 0.19, 0.276, p.timber, 12)
    can(tray.moved(z=0.148), 0.145, 0.34, WHITE)


def frame(p):
    """The shutters meet a common carved stile under a scalloped rain hood."""
    y = 6.458
    for x, w, colour in ((3.296, 0.223, BERRY), (7.0, 0.381, p.bronze), (10.352, 0.223, p.blue)):
        q = p.moved(x, y)
        deck(q, 0.0, 0.0, 0.017, w + 0.132, 0.438, 0.334, TILE, 0.086)
        q.box(0.0, 0.0, 1.783, w, 0.264, 3.509, p.timber, True, 0.041)
        q.box(0.0, 0.115, 1.423, 0.514 * w, 0.091, 2.274, colour, False, 0.025)
        q.box(0.0, 0.0, 2.602, w + 0.045, 0.357, 0.221, p.bronze, False, 0.032)
        q.box(0.0, 0.0, 3.418, w + 0.087, 0.369, 0.199, p.brass, False, 0.038)
        h = height(0, x, y) - 0.211
        tube(q, [(0.0, 0.0, 3.471), (0.0, 0.019, 0.5 * (3.486 + h)), (0.0, 0.0, h)], 0.341 * w, p.slate, 9)
        loop(q, 0.377 * w, h - 0.196, 0.078, 0.142, p.brass, 10)
        for z in (0.391, 1.118, 2.714):
            q.box(0.0, 0.0, z, w + 0.077, 0.372, 0.089, p.slate, False, 0.044)
        p.beam((x, 6.492, 3.469), (x, y + 0.357, 3.881 + 0.081 * (x - 3.29)), 0.076, p.brass, n=7)
    # The front lip is hemmed to accept a small bronze rod. Keep the
    # rain on the street side of the shelves without reaching the route.
    for index, (a, b) in enumerate(((3.294, 7.0), (7.0, 10.352))):

        def at(f, u):
            x = a + f * (b - a)
            base = 3.857 + 0.081 * (x - 3.29)
            return x, y + 0.376 * u, base + 0.172 * sin(pi * f) + 0.148 * (1.0 - u) + 0.066 * sin(pi * u)

        for i in range(10):
            fld = AWNING if i in (0, 3, 6, 9) else BERRY if index else CLAY
            rows = [[at((i + j * 0.5) * 0.1, k * 0.5) for j in range(3)] for k in range(3)]
            skin(p, rows, 0.028, fld)
        bow = [at(j / 20.0, 1.0) for j in range(21)]
        tube(p, bow, 0.052, p.brass, 9)
        tube(p, [at(j / 20.0, 0.0) for j in range(21)], 0.064, p.timber, 10)
        for t in (0.5, 1.0) if index else (0.0, 0.5, 1.0):
            x, y0, z = at(t, 0.0)
            p.beam((x, y0, z - 0.051), (x, y0, height(0, x, y0) - 0.236), 0.061, p.steel, n=6)
        for f in (0.1, 0.3, 0.5, 0.7, 0.9):
            x, y0, z = at(f, 1.0)
            q = p.moved(x, y0, z - 0.039)
            q.drum(0.0, 0.0, -0.061, 0.034, 0.034, 0.134, p.bronze, 7)
            q.drum(0.0, 0.0, -0.112, 0.053, 0.053, 0.081, HONEY if f == 0.5 else p.brass, 8)


def counter(p):
    """The small drum scale is within arm's reach on the street side."""
    x, y, z = 7.055, 2.219, 0.862
    q = p.moved(x, y)
    table(q, 2.46, 0.736, z, CLAY, p.timber, 0.22)
    for u in (-0.694, 0.0, 0.694):
        locker(q.moved(u, -0.284, 0.233), 0.638, 0.476, p.blue, 2 if u else 1)
    for j, (k, u) in enumerate(((2, -0.91), (1, -0.372), (0, 0.171))):
        basket(q.moved(u, -0.019, z), 0.251, k, j)
    g = q.moved(0.816, 0.0, z)
    deck(g, 0.0, 0.04, 0.0, 0.541, 0.542, 0.123, TILE, 0.118)
    g.drum(0.0, 0.0, 0.16, 0.133, 0.133, 0.134, p.brass, 12)
    revolved(g, [(0.201, 0.142), (0.241, 0.257), (0.287, 0.265)], p.steel, 14)
    g.beam((0.0, 0.238, 0.066), (0.0, 0.238, 0.573), 0.051, p.slate, n=6)
    gauge(g.elevation(y=0.197, z=0.592), 0.184, TEAL, -39.0)


def orchard(p, r):
    shade(p, 0, 3.364, 10.655)
    counter(p)
    crusher(p.moved(2.839, 4.615, yaw=-90.0))
    x, y, z = 6.086, 5.139, 0.819
    q = p.moved(x, y)
    table(q, 4.499, 1.258, z, p.timber, TILE)
    for k in range(5):
        g = q.moved((k - 2) * 0.788, -0.531, 0.259)
        locker(g, 0.732, 0.449, CLAY if k % 2 else p.timber, 1)
    # A raked display of fresh and salted fruit.
    q.box(0.0, 0.296, z + 0.103, 4.317, 0.589, 0.257, p.timber, False, 0.091)
    for i, k in enumerate((2, 1, 0, 0, 1, 2)):
        if i == 2:
            continue
        basket(q.moved((i - 2.56) * 0.687, 0.302, z + 0.228), 0.301 + 0.019 * sin(i * 2.119), k, 31 + i)
    can(q.moved(-0.379, 0.313, z + 0.228), 0.199, 0.567, p.timber, WHITE)
    flagon(q.moved(-0.139, 0.085, z + 0.228), 0.109, 0.321, JADE)
    for i, k in enumerate((1, 1, 0, 2, 3)):
        basket(q.moved((i - 2.72) * 0.658, -0.303, z), 0.294, k, 9 + i)
    for i in range(3):
        can(
            q.moved(1.272 + 0.211 * i, -0.294 + 0.093 * sin(i * 2.149), z),
            0.096,
            0.259 + 0.084 * sin(i),
            JADE if i % 2 else WHITE,
            p.brass,
        )
    mug(q.moved(1.963, -0.319, z, 27.0), 0.092, 0.103)
    frame(p)
    shopfront(p, 3.296, 6.846, BERRY, CLAY, p.brass)
    shopfront(p, 7.154, 10.352, p.blue, CLAY, p.brass)
    # Sliding shelves behind the display leave the upper arch open.
    for j in range(4):
        x = 7.822 + j * 0.353
        bunch(
            p.moved(x, 6.371, 2.545),
            7 + j % 2,
            BERRY if j != 1 else p.orange,
            0.174 + 0.174 * sin(j * 0.723),
            j,
        )
    # One tilted rack, marked by the stagger and hue of the wares.
    for i, h in enumerate((1.454, 1.991)):
        deck(p, 5.021, 6.289, h, 3.706, 0.383, 0.083, p.slate, 0.053)
        for j in range(7):
            x = 3.972 + 0.337 * j + 0.119 * i + 0.063 * cos(3.17 * j + i)
            if i == 0:
                flagon(
                    p.moved(x, 6.235, h + 0.082), 0.091, 0.362 + 0.063 * cos(j), JADE if j < 3 else p.timber
                )
            elif j not in (1, 4):
                can(
                    p.moved(x, 6.236, h + 0.082),
                    0.107,
                    0.342 - 0.062 * sin(j),
                    WHITE if j < 5 else CLAY,
                    p.brass,
                )
    for j in range(3):
        basket(p.moved(8.184 + 0.496 * j, 6.474, 1.173), 0.237, (0, 2, 1)[j], 81 + j)
    # Recessed cold storage and ties for the inbound crates.
    g = p.moved(9.557, 5.401, yaw=-1.8)
    table(g, 2.238, 1.397, 0.718, TILE, p.timber, 0.263)
    for i in range(3):
        basket(g.moved((i - 1) * 0.719, -0.309, 0.718), 0.335, i, 41 + i, filled=False)
    t = g.moved(0.173, 0.371, 0.72)
    deck(t, 0.0, 0.0, 0.0, 1.192, 0.483, 0.635, CLAY, 0.086)
    for s in (-1, 1):
        t.box(s * 0.414, 0.0, 0.325, 0.066, 0.516, 0.673, p.timber)
    for j in range(4):
        x = 4.302 + j * 1.886
        z0 = height(0, x, 4.979) - 0.15
        rose(p, 0, x, 4.979)
        lampwork(
            p.moved(x, 4.979, z0),
            z0 - 2.286 - 0.25 * cos(j * 1.7),
            0.227 if j == 2 else 0.158,
            TEAL if j in (0, 3) else HONEY,
        )
