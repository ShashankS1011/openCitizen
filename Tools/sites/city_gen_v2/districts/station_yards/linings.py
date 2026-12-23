"""Exposed stringer bays, service channels and bearings under the cantilevers."""

from .datum import DOCK, LOGGIA, QUAY


def cheeks(m, site):
    if site is DOCK:
        return
    stair = site.stair
    p = m.moved(stair.x, stair.y, 0.0, stair.yaw)
    for i, (x, z, landing) in enumerate(stair.flights()):
        base = 7.5 if site is LOGGIA and i == 0 else stair.foot
        # Raised flutes inset between the continuous lower and diagonal
        # bands. On the quay the return side abuts the station itself.
        for side in ((1.0,) if site is QUAY else (-1.0, 1.0)):
            y = side * (stair.width * 0.5 + 0.016)
            n = stair.rise_count - 1
            low = z - stair.rise_count * stair.rise
            q = p.moved(y=y)
            end = x + stair.span
            q.beam((x, 0.0, z - 0.256), (end, 0.0, low - 0.256), 0.044, m.bronze, 0.081)
            run = stair.span + landing - (0.075 if landing else 0.539)
            q.box(x + run * 0.5, 0.0, base + 0.097, run, 0.047, 0.106, m.graphite)
            for k in range(n):
                t = x + stair.going * (k + 0.5)
                h = z - (k + 1) * stair.rise - base - 0.482
                if h <= 0.22:
                    continue
                q.box(t, 0.0, base + 0.154 + h * 0.5, 0.22, 0.055, h, m.slate, cut=0.016)
                q.box(t, side * 0.032, base + 0.154 + h * 0.5, 0.038, 0.017, h - 0.08, m.brass)
                if k % 3 == 0:
                    q.box(t, side * 0.047, base + h, 0.121, 0.035, 0.041, m.warm)
            if landing and low - base > 0.59:
                q.box(end + landing * 0.5, 0.0, low - 0.124, landing, 0.059, 0.141, m.bronze)
                for j in range(4):
                    q.box(
                        end + landing * (0.125 + 0.25 * j),
                        0.0,
                        0.5 * (base + low),
                        0.144,
                        0.078,
                        low - base - 0.259,
                        m.slate,
                    )
    if site is QUAY:
        # Oblique return along the solid face of the existing upper apron.
        for t, h, d in stair.flights():
            end = t + stair.span
            low = h - stair.rise_count * stair.rise
            for dh, coat, w in ((0.364, m.bronze, 0.093), (0.437, m.steel, 0.036), (1.368, m.slate, 0.173)):
                start = max(t, 2.62 * dh)
                if end <= start:
                    continue
                first = h + (low - h) * (start - t) / stair.span + dh
                p.beam((start, -1.119, first), (end, -1.119, low + dh), 0.052, coat, w)
                if d:
                    p.box(end + d * 0.5, -1.119, low + dh, d, 0.052, w, coat)


def quay(m):
    for x in (-18.21, -13.88):
        m.box(x, -1.513, -0.263, 0.137, 5.331, 0.128, m.graphite, True)
        for y in (-3.71, 0.62):
            sign = 1.0 if x < -16 else -1.0
            m.beam((x, y, -1.115), (x + sign * 1.309, y, -0.278), 0.154, m.slate, solid=True)
            m.beam((x, y, -0.894), (x + sign * 0.925, y, -0.278), 0.091, m.brass)
    for y in (-3.71, 0.62):
        m.box(-16.006, y, -0.256, 5.265, 0.171, 0.14, m.graphite, True)
    # Planks beneath the seating, interrupted by drainage channels.
    m.box(-17.08, 0.739, -0.008, 3.774, 2.881, 0.004, m.bronze, cut=0.198)
    for i in range(14):
        y = -0.529 + 0.199 * i
        m.box(-17.08, y, -0.005, 3.569, 0.178, 0.005, m.timber, cut=0.04)
    for x in (-18.492, -15.668):
        for i in range(7):
            m.drum(x, -0.529 + 0.398 * i, -0.001, 0.018, 0.018, 0.004, m.brass, 8)
    for r in (0.598, 0.712):
        m.ring(-17.084, -3.713, -0.007, r, r, 0.034, 0.005, m.brass, 44)
    for i in range(4):
        for y in (-0.977, -2.887):
            m.box(-14.11 + i * 0.2, y, -0.008, 0.08, 0.233, 0.004, m.steel, cut=0.02)


def dock(m):
    for x in (13.67, 15.95):
        m.box(x, -4.55, -0.251, 0.183, 5.861, 0.167, m.graphite, True)
        for y, t in ((-7.0, 1.0), (-2.17, -1.0)):
            m.beam((x, y, -0.861), (x, y + 0.92 * t, -0.285), 0.134, m.slate, solid=True)
    for y in (-7.0, -2.17):
        m.box(14.81, y, -0.249, 2.71, 0.148, 0.149, m.slate, True)
    # Wear strips at the real retrieval slots, amber nosings at the turn.
    for y in (-4.936, -3.924):
        m.box(14.991, y, -0.007, 0.665, 0.793, 0.005, m.graphite, cut=0.087)
        for i in range(6):
            m.box(14.991, y + (i - 2.5) * 0.103, -0.003, 0.523, 0.029, 0.004, m.steel)
    for i in range(9):
        m.box(14.876, i * 0.55 - 0.089, -0.008, 0.071, 0.433, 0.004, m.orange)
        m.box(13.312, i * 0.55 - 0.089, -0.008, 0.033, 0.537, 0.004, m.steel)
    for j in range(2):
        for i in range(7):
            p = m.moved(14.443 + j * 0.144, 5.76 + i * 0.297, -0.006, yaw=18.0)
            p.box(0.0, 0.0, 0.0, 0.071, 0.22, 0.006, m.orange)
