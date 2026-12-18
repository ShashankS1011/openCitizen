"""Café seats, morning tea and a game interrupted on the upstairs table."""

from .craft import hand, drawer, cushion
from .kitchen import teapot, cup, bowl, crock
from .cabins import pillow
from .plan import PITCH, FLOOR
from .textiles import hanging


def game(p, night):
    q = p.moved(yaw=17.0 if night else -13.0)
    q.drum(0.0, 0.0, 0.008, 0.373, 0.373, 0.021, p.slate, 8)
    q.drum(0.0, 0.0, 0.023, 0.339, 0.339, 0.016, p.wood, 12)
    for i, r in enumerate((0.106, 0.196, 0.289, 0.347)):
        q.ring(0.0, 0.0, 0.034, r, r, 0.009, 0.012, p.brass if i % 2 else p.steel, 18)
    for i in range(8):
        f = q.moved(yaw=i * 45.0)
        f.box(0.191, 0.0, 0.036, 0.214, 0.008, 0.011, p.linen)
        for j in range(3):
            if (i + 3 * j) % 7 == 0:
                continue
            a = f.moved(0.096 + 0.091 * j, 0.0, 0.038)
            c = p.linen if ((i + 3 * j) % 8 < 3) else p.cobalt
            a.lathe(
                [(-0.004, 0.031), (0.013, 0.031), (0.026, 0.019), (0.057 if i == j else 0.038, 0.014)], c, 7
            )
    q.drum(0.0, 0.0, 0.061, 0.043, 0.043, 0.064, p.brass, 8)


def sitting(p, night, upper):
    panel, wood, tint, wick = hand(p, night)
    for sign in (-1.0, 1.0):
        f = p.moved(0.174 * sign, 0.0)
        f.box(0.0, 0.0, 0.356, 0.094, 0.516, 0.719, p.slate, cut=0.033)
        f.box(0.0, 0.0, 0.076, 0.144, 0.672, 0.119, p.bronze, cut=0.057)
    p.box(0.0, 0.0, 0.707, 1.107, 0.841, 0.103, wood, cut=0.129, segments=3)
    p.rim(0.0, 0.0, 0.691, 1.119, 0.857, 0.032, 0.141, 0.043, p.brass, 3)
    p.solid(0.0, 0.0, 0.368, 1.122, 0.824, 0.782, cut=0.103)
    f = p.moved(z=0.758)
    if upper:
        game(f.moved(0.018, 0.021), night)
        cup(f.moved(-0.39, -0.213, yaw=34.0), p.linen)
        f.box(0.391, 0.059, 0.021, 0.121, 0.384, 0.049, p.timber, cut=0.014)
        for j in range(4):
            f.drum(0.39, 0.197 - 0.089 * j, 0.063, 0.032, 0.032, 0.047, p.linen, 7)
    else:
        bowl(f.moved(0.19, -0.164, yaw=7.0), True, p.enamel)
        bowl(f.moved(-0.244, 0.174, yaw=171.0), True, p.cobalt)
        cup(f.moved(-0.362, -0.141, yaw=28.0), p.enamel)
        cup(f.moved(0.281, 0.238, yaw=96.0), p.blue)
        f.lathe([(-0.002, 0.068), (0.093, 0.056), (0.101, 0.038), (0.164, 0.037)], p.timber, 8)
        f.drum(0.0, 0.0, 0.166, 0.036, 0.036, 0.023, p.brass, 9)
        g = f.moved(0.412, -0.057, yaw=8.0)
        g.box(0.0, 0.0, 0.011, 0.133, 0.27, 0.027, p.linen, cut=0.011)
    # One stool is pulled into the scene at an odd angle.
    q = p.moved(-0.163, -0.678, yaw=(12.0 if upper else -14.0))
    q.drum(0.0, 0.0, 0.059, 0.291, 0.291, 0.134, p.tire, 10)
    q.drum(0.0, 0.0, 0.282, 0.049, 0.049, 0.404, p.steel, 9)
    q.box(0.0, 0.0, 0.461, 0.531, 0.497, 0.094, wood, cut=0.137, segments=2)
    cushion(q.moved(z=0.504), 0.501, 0.493, 0.117, p.wine if upper else p.fabric)
    q.solid(0.0, 0.0, 0.311, 0.542, 0.547, 0.637, cut=0.094)
    for sign in (-1.0, 1.0):
        q.beam((sign * 0.221, -0.132, 0.43), (sign * 0.237, -0.264, 0.89), 0.06, p.bronze, n=6)
    q.box(0.0, -0.229, 0.861, 0.531, 0.122, 0.134, p.hide, cut=0.044)


def bench(q, night, upper):
    # A narrow service cabinet is also a window bench. One compartment
    # has lost its door and now holds the morning tea service.
    panel, wood, tint, lamp = hand(q, night)
    span = 0.874
    q.box(0.0, -0.212, 0.192, 5.393, 0.578, 0.374, wood, cut=0.061)
    q.solid(0.0, -0.216, 0.282, 5.371, 0.631, 0.511)
    q.box(0.0, -0.236, 0.38, 5.427, 0.631, 0.081, q.bronze, cut=0.039)
    for i in range(6):
        a = q.moved((i - 2.5) * span, -0.239)
        drawer(a.elevation(y=-0.254, z=0.179), 0.819, 0.233, panel)
        if i in (2, 3):
            continue
        c = (q.hide, q.indigo, q.fabric)[(i + night * 2 + upper) % 3]
        cushion(a.moved(z=0.418), 0.867, 0.549, 0.124, c)
        a.elevation(y=0.213, z=0.724).plate(0.847, 0.412, 0.109, c, 0.114, 0.052, n=3)
        if i in (1, 5):
            pillow(
                a.moved(0.017, -0.059, 0.549, yaw=i * 3.0).pitched(42.0),
                0.564,
                0.362,
                0.177,
                q.linen if i == 1 else q.wine,
            )
    for i in (-1.0, 1.0):
        q.box(0.91 * i, -0.238, 0.536, 0.093, 0.589, 0.332, q.slate, cut=0.034)
    f = q.moved(y=-0.279, z=0.423)
    f.box(0.0, 0.0, 0.084, 1.664, 0.507, 0.183, wood, cut=0.079)
    f.box(0.0, 0.0, 0.181, 1.662, 0.52, 0.049, q.enamel, cut=0.081)
    t = f.moved(z=0.203)
    if upper:
        for i in range(4):
            b = t.moved(-0.474, -0.011, 0.066 * i, yaw=6.2 * i - 11.0)
            b.box(0.0, 0.0, 0.036, 0.435, 0.287, 0.073, (q.linen, q.cobalt, q.wine, q.timber)[i], cut=0.021)
            b.box(0.0, -0.134, 0.044, 0.351, 0.037, 0.031, q.linen)
        cup(t.moved(0.166, 0.0), q.blue)
        crock(t.moved(0.543, 0.0), 1)
    else:
        teapot(t.moved(0.433, 0.0, yaw=8.0))
        for i in range(3):
            cup(
                t.moved(-0.611 + i * 0.18, 0.017 * i - 0.024, yaw=31.0 + i * 6.0),
                (q.blue, q.wine, q.enamel)[i],
            )
    # A folded cloth draped across the inside end of the open bay.
    hanging(
        q.moved(2.529, -0.478, 0.573),
        0.217,
        0.287,
        q.linen,
        q.bronze,
        phase=1.73,
        bias=0.043,
        flutes=2,
        n=8,
        fold=0.021,
    )


def build(m, night):
    for high in (False, True):
        f = m.moved(z=PITCH if high else FLOOR, side=-1.0 if high else 1.0)
        bench(f.moved(1.863, 1.113, yaw=180.0), night, high)
        sitting(f.moved(4.572, 2.128, yaw=180.0), night, high)
