"""Sun-faded tenting, knotted drapes and reed baskets."""

from math import cos, sin, pi
from ..harbour.metal import skin


def hanging(p, w, h, slot, edge, phase=0.0, bias=0.04, flutes=4, n=11, fold=0.047, fringe=False):
    """Gravity from a rail at local zero. Surface thickness follows the fold."""
    q = p.elevation()
    points = []
    for j in range(5):
        v = (1.0, 0.928, 0.726, 0.395, 0.0)[j]
        line = []
        for i in range(n + 1):
            u = i / n
            ripple = sin(phase + 2.0 * pi * u * flutes + 0.383 * v) + 0.284 * cos(
                phase + u * 11.276 - 1.932 * v
            )
            z = -v * h + 0.014 * sin(phase + 0.434 * i) + 0.033 * v * v * cos(phase + 0.691 * i)
            x = (u - 0.5) * w * (0.96 + 0.069 * v) + v * v * bias + 0.024 * sin(phase + v * 4.1)
            y = fold * ((0.694 + 0.394 * v) * ripple + 0.651 * cos(v * 5.71 - phase))
            line.append((x, z, y))
        points.append(line)
    skin(q, points, 0.012, slot)
    q.cable([(x, y, z - 0.003) for x, y, z in points[1]], 0.021, edge, 5)
    if fringe:
        for j in range(0, n, 2):
            x, y, z = points[0][j]
            q.beam(
                (x, y + 0.013, z - 0.006),
                (x + 0.016 * sin(j), y - 0.064 - 0.017 * cos(j), z + 0.019),
                0.012,
                edge,
                n=5,
            )
    for j in (1, n // 2, n - 1):
        x, z, hp = points[-1][j]
        p.beam((x, 0.0, 0.039), (x, -hp, z - 0.052), 0.031, p.bronze, n=5)


def canopy(p, width, depth, fall, slot, edge, night):
    """A shallow, sewn overhang attached to a pair of cantilevered rails."""

    # Cut parallel cloth strips with a shared billowing cut line.
    def at(u, v):
        x = width * (u - 0.5) * (1.0 - 0.022 * v)
        y = -depth * (1.0 - v)
        scallop = 0.061 * sin(5.0 * pi * u) ** 2
        if night:
            scallop += 0.121 * cos(pi * u) ** 2
        z = -fall * (1.0 - v) - (0.17 + 0.35 * scallop) * sin(v * pi) - scallop
        return (x, y, z)

    for i in range(5):
        grid = [[at((i + 0.25 * j) / 5.0, k * 0.25) for j in range(5)] for k in range(5)]
        skin(p, grid, 0.034, edge if (i in (1, 4) and night) or (i == 2 and not night) else slot)
    for k in range(6):
        pts = [at(k * 0.2, j * 0.25) for j in range(5)]
        p.cable([(x, y, z - 0.033) for x, y, z in pts], 0.047, p.bronze, 6)
    for i in (0, 1):
        p.beam(at(0.0, i), at(1.0, i), 0.089, p.slate, n=8)
    p.cable([at(j / 20.0, 0.0) for j in range(21)], 0.061, p.brass, 6)
    for side in (-1.0, 1.0):
        p.beam(
            (side * 0.478 * width, -0.997 * depth, -fall),
            (0.472 * width * side, 0.052, -fall - 0.555),
            0.07,
            p.bronze,
            n=6,
        )
        p.box(0.473 * width * side, 0.0, -0.391, 0.181, 0.211, 0.934, p.slate, cut=0.041)
        p.box(0.473 * width * side, -0.107, -0.354, 0.068, 0.043, 0.536, p.brass, cut=0.016)
    if not night:
        for i in range(10):
            x, y, z = at((i + 0.5) * 0.1, 0.0)
            f = p.moved(x, y, z - 0.084)
            f.box(0.0, 0.0, 0.0, 0.083, 0.052, 0.227, p.bronze, cut=0.016)
            f.drum(0.0, 0.0, -0.081, 0.051, 0.051, 0.056, p.honey if i % 3 == 1 else p.steel, 7)


def herb(q, k, scale=1.0):
    """Folded fleshy vanes growing from a ceramic nutrient cup."""
    p = q
    r = 0.112 * scale
    p.lathe(
        [(-0.009, r * 0.788), (0.064 * scale, r), (0.151 * scale, r * 0.919), (0.181 * scale, r * 1.113)],
        (p.enamel, p.orange, p.timber, p.blue)[k % 4],
        8,
    )
    p.drum(0.0, 0.0, 0.161 * scale, r * 1.086, r * 1.086, 0.043, p.bronze, 8)
    p.drum(0.0, 0.0, 0.183 * scale, 0.866 * r, 0.866 * r, 0.02, p.tire, 8)
    for i in range(7):
        f = p.moved(yaw=143.21 * i + k * 19.0)
        length = scale * (0.154 + 0.071 * cos(i * 0.971 + k))
        width = scale * (0.037 + 0.019 * sin(i * 0.936 + 0.68))
        h = scale * (0.233 + 0.114 * sin(i * 2.67 + k * 0.812))
        rows = []
        for t in (0.0, 0.417, 0.801, 1.0):
            w = width * (0.163 + sin(t * pi))
            y = length * (t * 0.64 + t * t * 0.53)
            z = 0.166 * scale + h * (1.115 * sin(t * 1.812) - 0.264 * t * t * t)
            rows.append(
                [(side * w, y + 0.011 * side * t, z - 0.013 * abs(side)) for side in (-1.0, 0.0, 1.0)]
            )
        skin(f, rows, 0.011, f.fabric if (i + 3 * k) % 3 else f.blue)
    return p
