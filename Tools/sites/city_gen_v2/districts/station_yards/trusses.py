"""Open clerestories, suspended observation gallery and furnace truss.

All spans run along local Y. The access towers stand off the live roads.
Ribs, box girders and roofs above the deck carry their own collision.
"""

from __future__ import annotations

from itertools import pairwise
from math import cos, pi, radians, sin

from ...nightlane.metal import BULB, COOL
from .outer import CHANNEL, KILN, LOFT


def panel(m, field, x0, x1, y0, y1, thick, coat):
    # Keep the top and underside continuous across the varying camber.
    corners = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    m.loft([[(x, y, field(x, y) + dz) for x, y in corners] for dz in (-thick, 0.0)], coat, True)


def strut(m, a, b, width, coat):
    m.beam(a, b, width, coat, depth=width * 1.19, solid=True)
    # The inner strip picks up the warm landing lights after sunset.
    m.beam(
        (a[0], a[1], a[2] - 0.58 * width),
        (b[0], b[1], b[2] - 0.58 * width),
        0.41 * width,
        m.brass,
        depth=0.14 * width,
    )


def landing(m):
    """Rain hood on two bronze arms over the short River North flight."""
    p = m.moved(x=0.04, y=0.28, z=0.095, yaw=90.0)

    def roof(x, y):
        return 2.935 + 0.123 * (1.0 - (x / 1.23) ** 2) - 0.34 * (y / 3.04) ** 2

    for sign in (-1.0, 1.0):
        x = 0.993 * sign
        p.taper(
            x,
            -0.21,
            0.0,
            0.226,
            0.276,
            0.065,
            [(-0.15, 0.03), (0.118, 0.0), (0.369, 0.05), (2.59, 0.064)],
            m.bronze,
            True,
        )
        p.box(x - sign * 0.072, -0.21, 1.47, 0.033, 0.084, 2.105, m.warm)
        strut(p, (x, -0.21, 1.869), (x, -1.168, roof(x, -1.168) - 0.133), 0.133, m.steel)
        p.box(x, -0.21, 2.555, 0.204, 0.334, 0.116, m.brass, True, cut=0.045)
        p.beam((x, -0.21, 2.527), (x, 0.253, 2.826), 0.113, m.slate, solid=True)
    for j in range(5):
        a, b = -3.03 + 0.658 * j, -2.388 + 0.658 * j
        for i in range(6):
            x = -1.23 + 0.41 * i
            panel(p, roof, x, x + 0.41, a, b, 0.105, m.hull if j != 3 else m.cobalt)
        for i in (-1.0, 1.0):
            x = 1.017 * i
            strut(p, (x, a, roof(x, a) - 0.113), (x, b + 0.023, roof(x, b) - 0.113), 0.145, m.slate)
            p.beam(
                (x, a, roof(x, a) - 0.215),
                (x, b - 0.046, roof(x, b) - 0.215),
                0.053,
                m.warm,
                depth=0.027,
            )
    for i in (-1.0, 1.0):
        x = 1.226 * i
        p.cable(
            [(x, y, roof(x, y) - 0.056) for y in (-3.018, -2.37, -1.71, -1.04, -0.37, 0.227)],
            0.09,
            m.bronze,
        )


def ribbon(m, L, w, span):
    """Service channels run in the deck edge, clear of the passenger path."""
    for side in (-1, 1):
        x = side * (w - 0.219)
        m.box(x, 0.0, 0.003, 0.128, 2 * L, 0.006, m.slate)
        m.box(x - 0.049 * side, 0.0, 0.007, 0.017, 2 * L, 0.004, m.brass)
        for i in range(-8, 8):
            y = L * (i + 0.5) / 8.0
            m.box(x, y, 0.008, 0.073, 1.33, 0.004, m.graphite)
            m.box(
                x,
                y,
                0.011,
                0.019,
                0.73 if i % 2 else 0.43,
                0.004,
                m.cyan if span is CHANNEL else m.warm,
            )
        # Lower chords and the exposed load path below each footway.
        m.box(side * w, 0.0, -0.285, 0.182, 2 * L, 0.22, m.graphite, True)
        m.box(side * (w + 0.093), 0.0, -0.254, 0.02, 2 * L, 0.063, m.bronze)
    for i in range(-4, 5):
        y = i * L * 0.239
        m.box(0.0, y, -0.386, 2 * w + 0.24, 0.192, 0.129, m.slate, True)
        for sign in (-1, 1):
            m.box(sign * (w + 0.078), y, -0.352, 0.154, 0.235, 0.116, m.brass, cut=0.021)


def wing(m, span):
    """The gallery folds out around the seats or brass optical table."""
    if not span.bay:
        return
    # A half turn puts either cheek on the right. The roof slopes down
    # towards the edge and the two street-side rainwater collectors.
    p = m.moved(yaw=180.0 if span.bay < 0 else 0.0)
    skin = m.hull if span is LOFT else m.cobalt

    def roof(x, y):
        return 3.064 + 0.26 * cos(0.517 * y) - 0.126 * (x - 0.94)

    for y in (-1.66, 1.66):
        x = 3.04
        p.box(x, y, 1.369, 0.181, 0.233, 2.763, p.slate, True, cut=0.036)
        p.box(x - 0.098, y, 1.562, 0.023, 0.115, 1.85, p.warm)
        strut(p, (x, y, 1.962), (2.25, y, roof(2.25, y) - 0.146), 0.141, p.bronze)
        p.beam((0.931, y, -0.352), (2.963, y, -0.325), 0.193, p.graphite, depth=0.166, solid=True)
    for k in range(8):
        a, b = -2.24 + 0.56 * k, -2.24 + 0.56 * (k + 1)
        panel(p, roof, 0.88, 3.312, a, b - 0.022, 0.119, skin)
        strut(
            p,
            (0.988, a, roof(0.988, a) - 0.126),
            (3.288, a, roof(3.288, a) - 0.126),
            0.063,
            p.steel,
        )
    p.cable(
        [(3.316, 0.28 * i, roof(3.316, 0.28 * i) - 0.071) for i in range(-8, 9)], 0.054, p.brass
    )
    p.box(1.96, 0.0, 2.874, 0.22, 1.46, 0.094, p.graphite, True, cut=0.04)
    p.box(1.96, 0.0, 2.815, 0.141, 1.33, 0.024, p.warm if span is LOFT else p.cyan)
    p.fixture(
        "bench",
        (1.96, 0.0, 2.781),
        (0.0, 0.0, -1.0),
        (0.114, 1.25),
        510,
        3.85,
        BULB if span is LOFT else COOL,
    )


def arcades(m, L, w):
    """Tapered white shells make an interrupted lantern over Uptown."""

    def roof(x, y):
        return 3.128 + 0.551 * cos(y * pi / (2.0 * L)) - 0.266 * (x / 1.236) ** 2

    frames = [L * i / 4.0 for i in range(-4, 5)]
    for x in (-w, w):
        for j, (a, b) in enumerate(pairwise(frames)):
            # The two upper chords span the opening into the waiting bay.
            strut(m, (x, a, roof(x, a) - 0.18), (x, b, roof(x, b) - 0.18), 0.181, m.slate)
            m.beam(
                (x, a, roof(x, a) - 0.316), (x, b, roof(x, b) - 0.316), 0.078, m.warm, depth=0.024
            )
            gap = 0.113 + 0.06 * (j % 3)
            e, f = sorted((gap if x > 0 else -gap, 1.239 if x > 0 else -1.239))
            for r in range(3):
                y0 = a + (b - a) * r / 3 + 0.012
                y1 = a + (b - a) * (r + 1) / 3 - 0.012
                panel(m, roof, e, f, y0, y1, 0.119, m.hull)
            m.beam(
                (e if x > 0 else f, a, roof(e if x > 0 else f, a) - 0.062),
                (e if x > 0 else f, b, roof(e if x > 0 else f, b) - 0.062),
                0.04,
                m.brass,
            )
        for i, y in enumerate(frames):
            if x > 0 and abs(y) < 3.2:
                continue
            h = roof(x, y)
            m.box(x, y, (h - 0.11) * 0.5, 0.183, 0.254, h + 0.135, m.hull, True, cut=0.045)
            m.box(x * 0.903, y, 1.76, 0.029, 0.104, 1.354, m.bronze)
            m.box(x * 0.884, y, 1.635, 0.014, 0.039, 0.756, m.warm)
            for sign in (-1.0, 1.0):
                if abs(y + sign * 0.81) > L:
                    continue
                strut(m, (x, y, h - 1.023), (x, y + sign * 0.826, h - 0.16), 0.099, m.steel)
    for i, y in enumerate(frames):
        m.box(0.0, y, roof(0.0, y) - 0.236, w * 2 + 0.347, 0.147, 0.145, m.bronze, True, cut=0.027)
        # Inset roof baffles and the curved fins framing each clerestory.
        for sign in (-1.0, 1.0):
            if abs(y) > L - 0.3:
                continue
            fins = []
            for n in range(11):
                t = n / 10.0
                x = sign * (0.09 + 1.28 * t)
                z = roof(x, y) + 0.118 + 0.108 * sin(t * pi) - 0.223 * t**6
                fins.append((x, y, z))
            m.cable(fins, 0.131, m.steel, 8)
            m.cable([(x, y - 0.067, z) for x, y, z in fins], 0.036, m.brass, 6)
            m.box(0.29 * sign, y, roof(0.0, y) - 0.334, 0.306, 0.178, 0.066, m.graphite, cut=0.041)
            m.box(0.29 * sign, y, roof(0.0, y) - 0.374, 0.246, 0.108, 0.024, m.warm, cut=0.025)
            m.beam(
                (0.158 * sign, y, roof(0.0, y) - 0.231),
                (0.171 * sign, y, roof(0.0, y) + 0.139),
                0.087,
                m.steel,
            )
            m.box(1.131 * sign, y, roof(w, y) - 0.082, 0.157, 0.244, 0.282, m.hull, True, cut=0.042)
    # A tapered side fairing at the level of the seat edge folds under
    # the floor. Gaps between panels keep the deck from reading as a tube.
    for x in (-w, w):
        for a, b in pairwise(frames):
            if x > 0 and min(abs(a), abs(b)) < 3.32:
                continue
            p = m.moved(x=x * 1.041, y=(a + b) * 0.5, yaw=-90.0 if x < 0 else 90.0)
            p.box(0.0, 0.0, 0.434, b - a - 0.41, 0.113, 0.573, m.hull, True, cut=0.049)
            p.box(-0.27, 0.067, 0.555, b - a - 1.186, 0.044, 0.117, m.slate, cut=0.021)
            p.box(-0.41, 0.094, 0.56, b - a - 1.67, 0.015, 0.043, m.cyan)
            p.box(0.861, 0.065, 0.389, 0.163, 0.026, 0.314, m.bronze, cut=0.022)


def stays(m, L, w):
    """Counterweighted stays through two open towers on the channel."""
    for side in (-1.0, 1.0):
        x = side * (w + 0.033)
        for end in (-1.0, 1.0):
            y = end * (L - 0.122)
            tip = (x * 1.273, y - 0.49 * end, 4.426)
            strut(m, (x, y, -0.248), tip, 0.247, m.hull)
            strut(m, (x, y - 1.66 * end, 0.263), tip, 0.129, m.steel)
            m.drum(*tip, 0.216, 0.216, 0.241, m.cobalt, 12, True)
            m.drum(tip[0], tip[1], 4.563, 0.161, 0.161, 0.052, m.cyan, 12)

        def sag(t):
            mid = 3.617 if side < 0 else 1.503
            return (x * 1.273, t * (L - 0.612), mid + (4.426 - mid) * t * t)

        m.cable([sag(i / 24.0) for i in range(-24, 25)], 0.116, m.slate, 10)
        for i in range(-6, 7):
            if side < 0 and abs(i) < 2:
                continue
            v = sag(i / 7.0)
            a = (x, v[1], 0.981)
            m.beam(a, v, 0.051, m.steel, solid=True, n=6)
            m.drum(v[0], v[1], v[2] - 0.057, 0.102, 0.102, 0.217, m.brass, 8)
            m.drum(a[0], a[1], 1.102, 0.073, 0.073, 0.046, m.cyan, 8)
    for sign in (-1.0, 1.0):
        y = sign * (L - 0.612)
        m.box(0.0, y, 4.236, 2.542 * (w + 0.033), 0.236, 0.234, m.slate, True)
        m.box(0.0, y, 4.107, 1.427, 0.147, 0.021, m.cyan)
        for x in (-w, w):
            for k in range(4):
                m.box(
                    x * 1.205,
                    y + 0.018,
                    3.974 - 0.088 * k,
                    0.317,
                    0.294,
                    0.038,
                    m.cobalt,
                    cut=0.057,
                )
            m.box(x * 1.198, y, 3.786, 0.136, 0.206, 0.511, m.steel)
            # Cable anchors and alternating splash panels on the river side.
            for i in (2, 4, 6):
                edge = i * (L - 0.612) / 7.0
                p = m.moved(x=x * 1.032, y=edge * sign, z=0.465)
                p.box(0.0, 0.0, 0.0, 0.097, 1.171, 0.529, m.cobalt, True, cut=0.03)
                for f in (-1, 1):
                    p.box(f * 0.054, 0.0, 0.098, 0.019, 1.09, 0.068, m.steel)
                p.box(0.0, 0.0, -0.24, 0.11, 1.187, 0.048, m.cyan)


def furnace(m, L, w):
    """Open diagonal frames and a louvred smoke hood above the mill."""
    nodes = [L * i / 4.0 for i in range(-4, 5)]
    for x in (-w, w):
        m.box(x, 0.0, 2.915, 0.213, L * 2 + 0.229, 0.312, m.graphite, True)
        m.box(x, 0.0, 2.739, 0.093, L * 2, 0.046, m.orange)
        for i, (a, b) in enumerate(pairwise(nodes)):
            high, low = (a, b) if i % 2 else (b, a)
            strut(m, (x, low, 0.03), (x, high, 2.911), 0.168, m.slate)
        for y in nodes[1::2]:
            m.box(x, y, 1.399, 0.166, 0.21, 2.81, m.steel, True)
            for k in range(3):
                m.box(x, y, 2.476 + k * 0.137, 0.233, 0.43, 0.069, m.orange)
        for y in nodes[::2]:
            m.box(x, y, 0.39, 0.221, 0.34, 0.683, m.bronze, True, cut=0.036)
            m.box(x, y, 1.17, 0.127, 0.185, 1.822, m.graphite, True)
            m.box(x, y, 1.413, 0.168, 0.214, 0.102, m.orange)
        for y in (-L, L):
            m.box(x, y, 2.36, 0.175, 0.202, 1.13, m.orange, True)
            # The conduits fold back at the valve bodies before the flights.
            m.box(1.208 * x, y, 1.49, 0.381, 0.251, 0.55, m.graphite, True, cut=0.089)
            for z in (1.37, 1.61):
                m.beam((1.02 * x, y, z), (1.38 * x, y, z), 0.188, m.orange, n=10)
        for z in (1.37, 1.61):
            x0 = 1.247 * x
            m.beam((x0, -L, z), (x0, L, z), 0.127, m.bronze, n=8)
            for y in nodes:
                m.beam((x, y, z), (x0, y, z), 0.201, m.graphite, n=8)
    for y in nodes:
        m.box(0.0, y, 2.991, 2 * w + 0.285, 0.291, 0.168, m.slate, True)
        m.box(0.0, y, 2.879, 1.1, 0.114, 0.072, m.warm)
    for sign in (-1.0, 1.0):
        for i in range(14):
            y = sign * (L - 0.184 - i * 0.434)
            m.moved(y=y, z=3.241).pitched(sign * 14.0).box(
                0.0, 0.0, 0.0, 2 * w + 0.408, 0.287, 0.122, m.slate, True, cut=0.044
            )
        for x in (-w, w):
            m.box(x, sign * (L - 2.91), 3.125, 0.172, 6.147, 0.161, m.orange, True)


def build(m, span):
    p = m.moved(*span.centre, span.top, span.yaw)
    L = span.length * 0.5 - 0.37
    w = span.breadth * 0.5 * cos(radians(span.yaw))
    ribbon(p, L, w, span)
    wing(p, span)
    if span is LOFT:
        arcades(p, L, w)
    elif span is CHANNEL:
        stays(p, L, w)
    elif span is KILN:
        furnace(p, L, w)
