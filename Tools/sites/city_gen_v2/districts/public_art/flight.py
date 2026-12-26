"""The pilot guild's ascending wing and rolled brass string instruments."""

from __future__ import annotations


from ...nightlane.metal import BULB, COOL, Fit, cubic
from .machinery import lathe_base


def _vane(m):
    """Forged lifting body with a folded keel, vents and a through-cut delta."""

    # Cross sections run from the hot bell towards the nose.
    def spine(z, w, r):
        return [
            (w * a, r * b, z)
            for a, b in (
                (1.0, 0.0),
                (0.552, 0.742),
                (0.0, 1.0),
                (-0.552, 0.742),
                (-1.0, 0.0),
                (-0.714, -0.492),
                (0.0, -0.744),
                (0.714, -0.492),
            )
        ]

    m.loft(
        [
            spine(*p)
            for p in (
                (-0.543, 0.122, 0.061),
                (-0.316, 0.197, 0.105),
                (-0.017, 0.151, 0.118),
                (0.298, 0.091, 0.085),
                (0.533, 0.042, 0.041),
                (0.639, 0.012, 0.009),
            )
        ],
        m.brass,
    )
    m.loft(
        [
            [(x, 0.058 + y, z) for x, y, z in spine(*p)]
            for p in (
                (-0.18, 0.074, 0.059),
                (0.042, 0.102, 0.089),
                (0.268, 0.064, 0.054),
                (0.423, 0.017, 0.005),
            )
        ],
        m.indigo,
    )
    m.beam((0.0, -0.052, 0.318), (0.0, -0.086, -0.389), 0.018, m.honey, n=6)
    for s in (-1, 1):
        p = m.moved(side=s)
        # Leading edges in polished brass. A second skin returns underneath
        # the swept tips. The gap between the two skins remains open.
        ribs = []
        for x, y, trailing, leading, d in (
            (0.064, 0.0, -0.41, 0.35, 0.054),
            (0.214, -0.006, -0.307, 0.098, 0.044),
            (0.516, 0.029, -0.37, -0.206, 0.031),
            (0.681, 0.116, -0.535, -0.282, 0.019),
            (0.712, 0.202, -0.545, -0.443, 0.006),
        ):
            ribs.append(
                [
                    (x, y - d, trailing),
                    (x, y + d, trailing),
                    (x, y + d, leading),
                    (x, y - d, leading),
                ]
            )
        p.loft(ribs, m.bronze)
        p.cable([r[-1] for r in ribs], 0.027, m.brass, 7)
        p.cable([r[0] for r in ribs], 0.014, m.jade, 6)
        p.beam((0.16, 0.004, -0.285), (0.553, 0.035, -0.527), 0.054, m.brass, n=6)
        p.beam((0.553, 0.035, -0.527), (0.69, 0.146, -0.456), 0.043, m.bronze, n=6)
        for k in range(4):
            p.box(
                0.217 + 0.048 * k,
                0.035,
                -0.176 - 0.036 * k,
                0.019,
                0.011,
                0.127 - 0.017 * k,
                m.brass,
            )
        p.drum(0.069, 0, -0.554, 0.041, 0.041, 0.09, m.graphite, 10)
        p.ring(0.069, 0, -0.598, 0.045, 0.045, 0.022, 0.017, m.honey, 10)
    m.solid(0, 0, -0.147, 0.34, 0.232, 0.861, cut=0.041)
    m.solid(0, 0, -0.308, 1.301, 0.133, 0.196, cut=0.042)


def gliders(m):
    """A fan of original brass skimmers on individual curved contrails."""
    lathe_base(m, m.bronze, r=1.506)
    m.lathe(
        [
            (0.399, 1.069),
            (0.523, 0.977),
            (0.611, 0.936),
            (0.862, 0.393),
            (1.089, 0.252),
        ],
        m.graphite,
        32,
    )
    m.ring(0, 0, 0.576, 0.982, 0.982, 0.083, 0.046, m.brass, 36)
    m.ring(0, 0, 0.608, 0.961, 0.961, 0.053, 0.02, m.jade, 36)
    m.drum(0, 0, 0.718, 0.692, 0.692, 0.611, -1, 16, True)
    # The first two braces are deliberately visible where they climb from
    # the same cast socket. Their finishes separate in the sky.
    for j, (azimuth, height, spread, bend, yaw) in enumerate(
        (
            (41, 5.278, 0.761, 33, 28),
            (164, 3.84, 1.069, 51, 64),
            (281, 2.794, 1.107, 65, 121),
        )
    ):
        q = m.moved(yaw=azimuth)
        end = (spread, 0.0, height)
        near = (0.023 * j, 0.0, 0.758)
        last = (spread - 0.522, 0.01, height - 1.273)
        line = cubic(
            near, (0.366, 0.061, 1.247), (0.058, 0.103, height - 2.129), last, 13
        )
        carrier = q.moved(*end).pitched(bend).moved(yaw=yaw)
        # Locate both bell sockets after banking. A cantilever passes
        # through the tail, never through a gap between the wings.
        body = Fit().moved(*end).pitched(bend).moved(yaw=yaw)
        socket = body.pt(0.0, 0.0, -0.449)
        line += cubic(
            last,
            (spread - 0.296, 0.007, height - 0.923),
            body.pt(0.0, 0.0, -0.756),
            socket,
            9,
        )[1:]
        q.cable(line, lambda t: 0.163 * (1.0 - t) + 0.042, m.bronze, 10)
        q.cable([(x - 0.02, y - 0.042, z) for x, y, z in line[:14]], 0.026, m.jade, 7)
        q.beam(line[0], line[9], 0.164, -1, solid=True, n=6)
        q.beam(line[9], line[-1], 0.109, -1, solid=True, n=6)
        _vane(carrier)
    for i in range(3):
        p = m.moved(yaw=i * 120.0)
        p.box(0.985, 0, 0.694, 0.168, 0.238, 0.216, m.graphite, cut=0.051)
        p.drum(0.985, 0, 0.813, 0.066, 0.066, 0.037, m.jade, 12)
    m.fixture(
        "shade", (0.0, 0.0, 1.273), (0.0, 0.0, -1.0), (0.161, 0.161), 983, 4.1, COOL
    )


def chimes(m):
    """A double harp rising out of a stone seat. Each tube has a visible mouth."""
    lathe_base(m, m.brass, r=1.698, seats=True)
    m.box(0, 0, 0.559, 2.131, 0.53, 0.257, m.graphite, cut=0.105)
    m.solid(0, 0, 0.549, 2.11, 0.52, 0.236, cut=0.1)
    for i, side in enumerate((-1, 1)):
        q = m.moved(-0.068 * side, 0.374 * side, yaw=180 * i)
        q.box(0, 0, 0.58, 1.966, 0.44, 0.28, m.slate, cut=0.085)
        q.box(0, 0, 0.732, 1.877, 0.338, 0.052, m.brass, cut=0.048)
        q.solid(0, 0, 0.617, 1.967, 0.441, 0.356, cut=0.082)
        # A continuous bent member, tapering in two directions at the tip.
        tip = 5.673 - i * 1.336
        backbone = cubic(
            (-0.706, 0.0, 0.646),
            (-1.702, 0, 0.789),
            (-1.859, 0.0, tip + 0.091),
            (1.419, 0.0, tip),
            28,
        )
        sections = []
        for j, (x, y, z) in enumerate(backbone):
            a = backbone[max(0, j - 1)]
            b = backbone[min(len(backbone) - 1, j + 1)]
            u, v = b[2] - a[2], a[0] - b[0]
            h = (u * u + v * v) ** 0.5
            width = 0.226 - 0.171 * j / 28
            sections.append(
                [
                    (x + u * d * width / h, y + s * 0.112, z + v * d * width / h)
                    for d, s in (
                        (-0.88, -1.0),
                        (0.88, -1.0),
                        (1.0, -0.69),
                        (1.0, 0.69),
                        (0.88, 1.0),
                        (-0.88, 1.0),
                        (-1.0, 0.69),
                        (-1.0, -0.69),
                    )
                ]
            )
        q.loft(sections, m.slate)
        for k in (0, 1):
            q.cable([s[k] for s in sections], 0.028, m.brass, 8)
        q.cable([(x, -0.119, z) for x, y, z in backbone], 0.016, m.warm, 6)
        # Pipes suspended from actual points on the arch.
        for j, index in enumerate((14, 16, 18, 20, 22, 24, 26, 28)):
            x, y, z = backbone[index]
            end = 1.279 + 0.159 * j + 0.347 * i
            top = z - 0.284
            r = min(0.082, 0.053 + 0.007 * j)
            q.drum(x, 0, top + 0.127, 0.019, 0.019, 0.396, m.bronze, 8)
            q.drum(x, 0, top + 0.023, r * 1.12, r * 1.12, 0.09, m.steel, 14)
            q.ring(x, 0, 0.5 * (top + end), r, r, 0.012, top - end, m.brass, 16)
            q.ring(x, 0, end + 0.147, r + 0.004, r + 0.004, 0.017, 0.039, m.warm, 16)
            q.ring(x, 0, end + 0.046, r + 0.006, r + 0.006, 0.011, 0.018, m.bronze, 16)
            q.drum(x, 0, end + 0.205, r - 0.007, r - 0.007, 0.01, m.graphite, 14)
        for j in range(0, 28, 4):
            q.beam(backbone[j], backbone[j + 4], 0.268, -1, 0.225, True)
        q.solid(0.257, 0.0, (tip + 1.453) * 0.5, 2.493, 0.137, tip - 1.801)
        for x in (-0.586, 0.575):
            q.drum(x, 0.0, 0.763, 0.124, 0.124, 0.062, m.graphite, 12)
            q.drum(x, 0.0, 0.797, 0.091, 0.091, 0.023, m.warm, 12)
    m.fixture(
        "shade", (0.0, 0.0, 3.273), (0.0, 0.0, -1.0), (0.69, 0.082), 1441, 4.9, BULB
    )
