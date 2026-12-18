"""Botany of the lower atmosphere in metre-scale local frames.

Different growing habits are modelled explicitly. Every specimen is a
real mesh, including the backs of the folded leaves. The chart assigned
to an older frond is darker than the new growth above the rosette.
"""

from __future__ import annotations

from math import cos, pi, sin, tau
from random import Random

from .forms import (
    BARK,
    BERRY,
    CLAY,
    HONEY,
    JADE,
    SOIL,
    TILE,
    WET,
    WHITE,
    along,
    cross,
    loop,
    minus,
    norm,
    oval,
    polar,
    revolved,
    tube,
    turn,
)
from .leaves import blade, cubic, sample


def tub(p, w, d, h, shell, fill=SOIL, *, power=0.781, n=24, band=None):
    """A spun planter, specified to the outside of its rim, on a drain shoe."""

    def ring(z, f):
        return oval(0.0, 0.0, z, 0.5 * w * f, 0.5 * d * f, n, power=power)

    t = min(h * 0.203, 0.115)
    p.loft(
        [
            ring(z, f)
            for z, f in (
                (0.014, 0.788),
                (0.166 * h, 0.857),
                (0.476 * h, 0.944),
                (0.813 * h, 0.978),
                (h - 0.51 * t, 0.971),
                (h - 1.21 * t, 0.828),
            )
        ],
        shell,
    )
    if h > 0.237:
        p.loft([ring(z, f) for z, f in ((0.03, 0.806), (0.68 * h, 0.984), (h, 0.981))], -1, True)
    p.loft(
        [
            ring(z, f)
            for z, f in (
                (h - 1.09 * t, 0.962),
                (h - 0.469 * t, 1.0),
                (h, 0.982),
                (h, 0.899),
                (h - 1.14 * t, 0.881),
                (h - 1.338 * t, 0.962),
                (h - 1.09 * t, 0.962),
            )
        ],
        p.steel if band is None else band,
        caps=False,
    )
    p.loft([ring(h - 1.24 * t, 0.897), ring(h - 0.43 * t, 0.924)], fill)
    p.loft([ring(0.141 * h, 0.873), ring(0.235 * h, 0.889)], TILE)


def clump(p, height, spread, n, key):
    """Cascading ground fronds on short petioles."""
    rng = Random(key + 753)
    for i in range(n):
        q = p.moved(yaw=i * 137.508 + rng.uniform(-17.0, 17.0) + key)
        f = (i + 0.26) / n
        y = rng.uniform(-0.247, 0.228)
        u = spread * (1.0 - f * 0.736) * rng.uniform(0.626, 1.082)
        v = height * (0.47 + f * 0.607) * rng.uniform(0.793, 1.073)
        path = cubic(
            (0.068 * u, 0.0, -0.087),
            (0.213 * u, 0.0, 0.547 * v),
            (0.537 * u, y * u, 1.139 * v),
            (u, y * 0.873 * u, v * (0.42 + 0.63 * f)),
            4,
        )
        blade(
            q,
            path,
            rng.uniform(0.053, 0.111) * height,
            rng.randint(0, 3) + 4 * (i % 4) + 16 * (i * 4 // n),
            twist=y * 2.67,
            roll=0.135,
            flare=0.112,
            curl=0.244,
        )


def petal(q, coords, width, material, *, n=5, curl=0.094):
    """Closed translucent-looking petal form with a rolled edge.

    The cross-sections pivot around their midrib. A small shade change
    across a blade is visible without requiring a masked plane.
    """
    path = cubic(*coords, n)
    sections = []
    for i, at in enumerate(path):
        t = i / n
        tangent = norm(minus(path[min(n, i + 1)], path[max(0, i - 1)]))
        axis = norm(cross(tangent, (0.0, 1.0, 0.0)))
        side = cross(axis, tangent)
        r = max(0.016, width * (0.159 + 0.886 * sin(pi * t) ** 0.798))
        d = max(0.009, r * 0.234)
        sections.append(
            [
                along(along(at, side, s * r), axis, d * k + r * (curl * 0.334 * abs(s)))
                for s, k in ((-1.0, 0.0), (0.0, -1.0), (1.0, 0.0), (0.0, 1.0))
            ]
        )
    q.loft(sections, material)


def blossom(p, h, r, slot, dye, seed):
    # Open cup with a darker heart and upcurled tips.
    rng = Random(712 + seed)
    for j in range(6):
        g = p.moved(yaw=60.0 * j + seed)
        w = rng.uniform(0.793, 1.13) * r
        k = h * rng.uniform(0.82, 1.18)
        petal(
            g,
            [(0.0, 0.0, 0.0), (w * 0.42, 0.0, 0.67 * k), (0.742 * w, 0.101 * w, k), (w, 0.209 * w, 0.59 * k)],
            0.386 * r,
            slot if j % 3 else WHITE,
            n=4,
            curl=0.286,
        )
    revolved(
        p, [(-0.066 * h, 0.261 * r), (0.62 * h, 0.233 * r), (0.94 * h, 0.163 * r), (h, 0.093 * r)], dye, 8
    )


def pitcher(p, h, r, key):
    """Rain-catcher with a translucent crest and an inward returning throat."""
    rng = Random(key + 993)
    # Six arched leaf sheaths embrace an open, amber nectar cup.
    for j in range(6):
        g = p.moved(yaw=j * 60.0 + 0.173 * key)
        petal(
            g,
            [
                (0.0, 0.0, 0.0),
                (r, 0.0, 0.224 * h),
                (0.813 * r, 0.084 * r, 0.581 * h),
                (1.105 * r, 0.25 * r, h * (0.749 + 0.133 * cos(j * 1.167))),
            ],
            0.379 * r,
            WHITE if j % 3 else JADE,
            n=6,
            curl=0.337,
        )
    revolved(
        p,
        [
            (-0.032 * h, 0.126 * r),
            (0.25 * h, 0.477 * r),
            (0.615 * h, 0.535 * r),
            (0.79 * h, 0.38 * r),
            (0.899 * h, 0.416 * r),
        ],
        CLAY,
        12,
    )
    p.drum(0.0, 0.0, h * 0.881, r * 0.438, r * 0.438, h * 0.111, p.orange, 12)
    p.drum(0.0, 0.0, h * 0.932, r * 0.349, r * 0.349, h * 0.043, WET, 12)
    for j in range(4):
        q = p.moved(yaw=rng.uniform(-14.0, 14.0) + 90.0 * j + key)
        path = cubic(
            (0.0, 0.0, 0.618 * h),
            (0.261 * r, 0.0, 0.804 * h),
            (0.996 * r, 0.0, h * 0.993),
            (0.824 * r, 0.0, 1.13 * h),
            5,
        )
        tube(q, path, [0.032, 0.024, 0.021, 0.019, 0.018, 0.016], JADE, 5)
        q1 = q.moved(*path[-1])
        revolved(
            q1,
            [(-0.061, 0.019), (-0.017, 0.048), (0.033, 0.035), (0.058, 0.017)],
            HONEY if j == 0 else p.orange,
            7,
        )
    # Reinforced lip with a translucent-looking line below each cup.
    loop(p, r * 0.424, h * 0.834, 0.051 * r, 0.063 * h, WHITE, 12)


def mantle(q, h, r, key):
    """Spirals of broad winged foliage and high-folded white catch cups."""
    rng = Random(211 + key)
    top = (0.041 * r, 0.055 * r, 0.691 * h)
    stem = cubic((0.0, 0.0, -0.11), (0.145 * r, 0.039 * r, 0.298 * h), (-0.087 * r, 0.0, 0.483 * h), top, 7)
    tube(q, stem, [0.188, 0.145, 0.133, 0.123, 0.114, 0.096, 0.079, 0.066], BARK, 10)
    for i in range(17):
        v = (i + 0.5) / 17.0
        a = i * 137.5 + key
        start = sample(stem, 0.054 + 0.91 * v)
        p = q.moved(*start, yaw=a)
        reach = r * rng.uniform(0.669, 1.0) * (1.0 - 0.357 * v)
        z = h * rng.uniform(0.186, 0.39) * (0.96 - 0.415 * v)
        lift = (-0.461 + 1.238 * v) + rng.uniform(-0.187, 0.147)
        y = rng.uniform(-0.235, 0.273)
        mid = cubic(
            (0.0, 0.0, 0.0),
            (0.343 * reach, 0.0, z),
            (0.742 * reach, y * reach, 0.881 * z),
            (reach, 0.711 * y * reach, max(0.189 - start[2], lift * z)),
            9,
        )
        blade(
            p,
            mid,
            reach * (0.172 + 0.028 * sin(i * 1.13)),
            rng.randint(3, 14) + 16 * (i % 4),
            twist=0.249 + y * 1.737,
            roll=-0.06,
            curl=0.302,
            flare=0.487,
            fluted=0.116,
        )
        tube(p, mid[:6], [0.031, 0.027, 0.021, 0.016, 0.011, 0.008], q.sage, 5)
    for j in range(3):
        t = (j + 1) * 0.333 * 0.52 + 0.47
        start = sample(stem, t)
        g = q.moved(*start, yaw=j * 116.44 + key + 34.0)
        to = (r * (0.315 if j == 2 else 0.576), 0.083 * r, h * (0.536 + 0.109 * j) - start[2])
        line = cubic((0.0, 0.0, 0.0), (0.313, 0.0, 0.103), (0.927 * to[0], 0.0, 0.229), to, 6)
        tube(g, line, [0.063, 0.052, 0.045, 0.04, 0.04, 0.039, 0.038], JADE, 7)
        pitcher(turn(g, *to, -29.0 + j * 22.0), (0.188 + 0.027 * j) * h, (0.147 + 0.047 * j) * r, key + j)
    for j in range(8):
        start = sample(stem, 0.264 + 0.087 * j)
        g = q.moved(*start, yaw=key + j * 172.0)
        reach = r * rng.uniform(0.312, 0.592)
        line = cubic(
            (0.0, 0.0, 0.0),
            (0.226 * reach, 0.0, 0.171 * h),
            (0.638 * reach, 0.074 * reach, 0.229 * h),
            (reach, -0.083 * reach, 0.312 * h),
            7,
        )
        blade(g, line, 0.264 * reach, 28 + j * 4, twist=0.778, curl=0.489, fluted=0.207)
    # Return the hanging fronds to real branch sockets, without invisible stems.
    for j in range(3):
        start = sample(stem, 0.41 + j * 0.185)
        g = q.moved(*start, yaw=key + 38.0 + j * 120.0)
        x = r * (0.778 - 0.097 * j)
        line = cubic(
            (0.0, 0.0, 0.0),
            (0.51 * x, 0.0, 0.286 * h),
            (0.966 * x, 0.14 * x, 0.056 * h),
            (x, 0.17 * x, -(0.13 + 0.087 * j) * h),
            7,
        )
        frond(g, line, 0.166 * r, 9, key + j)


def bud(p, h, r, key, accent):
    """Pendant blossoms. The lower lip opens around a luminous seed pod."""
    rng = Random(key + 910)
    revolved(
        p,
        [
            (-0.947 * h, 0.219 * r),
            (-0.816 * h, 0.559 * r),
            (-0.581 * h, 0.708 * r),
            (-0.292 * h, 0.617 * r),
            (0.0, 0.181 * r),
        ],
        p.orange,
        9,
    )
    for k in range(5):
        g = p.moved(yaw=k * 72.0 + key)
        w = r * rng.uniform(0.786, 1.12)
        petal(
            g,
            [
                (0.0, 0.0, 0.0),
                (1.246 * w, 0.0, -0.328 * h),
                (0.882 * w, 0.156 * w, -0.572 * h),
                (1.287 * w, 0.23 * w, -h * rng.uniform(0.819, 1.081)),
            ],
            0.516 * w,
            accent if k % 4 else CLAY,
            n=5,
            curl=0.291,
        )
    p.drum(0.0, 0.0, -0.939 * h, 0.236 * r, 0.236 * r, 0.117 * h, HONEY if key % 5 else WHITE, 9)


def frond(q, path, width, count, key):
    """Compound hanging frond. Tangential blades fold in opposing pairs."""
    rng = Random(key + 1782)
    tube(q, path, [width * (0.111 - 0.084 * i / (len(path) - 1)) for i in range(len(path))], JADE, 5)
    for j in range(count):
        t = 0.069 + 0.887 * (j + 0.21) / count
        a = sample(path, t)
        b = sample(path, t + 0.03)
        f = norm(minus(b, a))
        u = norm(cross(f, (1.0, 0.0, 0.0)))
        scale = width * (1.0 - 0.67 * t) * rng.uniform(0.82, 1.166)
        for s in (-1.0, 1.0):
            out = along(a, u, s * scale)
            tip = along(out, f, 0.54 * scale)
            spine = cubic(a, along(a, u, 0.416 * s * scale), along(out, f, 0.159 * scale), tip, 3)
            blade(
                q,
                spine,
                0.152 * scale,
                rng.randint(4, 14) + 16 * (j % 4),
                lateral=f,
                twist=s * 0.416,
                roll=0.277 * s,
                curl=0.206,
                flare=-0.249,
            )


def sprig(p, r, h, key):
    """Small rosette used on the rim of trays and in service sockets."""
    rng = Random(701 + key)
    for j in range(9):
        a = p.moved(yaw=137.5 * j + key)
        k = j / 9.0
        d = r * (1.0 - k * 0.49) * rng.uniform(0.81, 1.175)
        y = h * (0.389 + 0.719 * k)
        line = cubic(
            (0.0, 0.0, -0.023),
            (0.261 * d, 0.0, 0.416 * y),
            (0.413 * d, 0.061 * d, 0.94 * y),
            (d, 0.211 * d, y),
            4,
        )
        blade(a, line, 0.233 * d, (j % 4 + 4) + 16 * (j % 4), twist=0.763 * k, flare=0.19, curl=0.376)


def vine(p, line, r, key, under=False):
    """Interpolated woody stem with an epiphytic thread and hanging flower pairs."""
    rng = Random(1021 + key)
    n = len(line)
    radii = [r * (1.0 - 0.413 * sin(pi * j / (n - 1.0))) for j in range(n)]
    tube(p, line, radii, BARK, 9)
    # Follow the true surface with a narrower twining stem.
    strand = []
    for j, pt in enumerate(line):
        axis = norm(minus(line[min(n - 1, j + 1)], line[max(0, j - 1)]))
        up = norm(cross(axis, (0.0, 1.0, 0.0)))
        lateral = cross(up, axis)
        angle = j * 1.168 + key
        d = 0.947 * radii[j]
        strand.append(along(along(pt, lateral, d * cos(angle)), up, d * sin(angle)))
    tube(p, strand, 0.266 * r, JADE, 6)
    for i in range(1, n - 1):
        start = line[i]
        t = i / (n - 1.0)
        phi = i * 162.48 + key
        if under and 0.19 < t < 0.78:
            # Lateral canopy with folded frets under the open crown.
            a = 81.0 * (-1) ** i + rng.uniform(-24.0, 24.0)
        else:
            a = phi if not under or t < 0.91 else 27.0
        g = p.moved(*start, yaw=a)
        length = rng.uniform(0.39, 0.747)
        lift = rng.uniform(0.213, 0.548)
        z = rng.uniform(-0.206, 0.117)
        branch = cubic(
            (0.0, 0.0, 0.0),
            (0.382 * length, 0.0, lift),
            (0.798 * length, 0.137, z + 0.42),
            (length, 0.113, z),
            5,
        )
        tube(g, branch, [0.041, 0.033, 0.029, 0.025, 0.018, 0.011], BARK, 5)
        for j in range(5):
            at = sample(branch, 0.334 + 0.086 * j)
            leaf = g.moved(*at, yaw=(-1) ** j * 61.0 + j * 13.0)
            d = rng.uniform(0.356, 0.544)
            shape = cubic((0.0, 0.0, 0.0), (0.146, 0.0, 0.24), (0.342, 0.0, 0.024), (d, 0.048, -0.15), 5)
            blade(leaf, shape, 0.104, rng.randrange(64), roll=0.147, twist=0.418, curl=0.34)
        if i % 3:
            bud(
                g.moved(*branch[-1]),
                rng.uniform(0.302, 0.502),
                rng.uniform(0.113, 0.19),
                key + i,
                BERRY if i % 4 else JADE,
            )


def display(p, size, key, accent=BERRY):
    """A basally branching nectar shrub, distinct from the larger climbing vine."""
    rng = Random(key + 272)
    clump(p, size * 0.689, size * 0.257, 19, key + 1)
    for j in range(5):
        a = p.moved(yaw=(j + 1) * 137.516 + key)
        h = size * rng.uniform(0.692, 1.053)
        r = size * rng.uniform(0.208, 0.344)
        line = cubic(
            (0.0, 0.0, -0.082),
            (0.143 * r, 0.0, h * 0.443),
            (0.423 * r, 0.0, h * 1.123),
            (r, 0.041, 0.846 * h),
            8,
        )
        tube(a, line, [0.044, 0.037, 0.032, 0.031, 0.026, 0.023, 0.019, 0.017, 0.012], JADE, 6)
        bud(a.moved(*line[-1]), 0.198 * h, 0.087 * h, j + key, accent)
        for k in (1.0, -1.0):
            spr = sample(line, 0.54 + 0.145 * k)
            d = 0.368 * h
            shape = cubic(
                spr,
                along(spr, (0.14, 0.377 * k, 0.266), d),
                along(spr, (0.516, 0.606 * k, 0.119), d),
                along(spr, (0.946, 0.616 * k, -0.211), d),
                5,
            )
            blade(a, shape, 0.173 * d, key + j * j, twist=0.407 * k, curl=0.33)


def aureole(p, r, h, key):
    """A broad parasol above a descending fringe of aerial roots."""
    rng = Random(3719 + key)
    # Fused trumpet gathers water at the raised rim. The ribs beneath
    # the membrane are continuation of the living, fibrous stem.
    rings = []
    n = 22
    for j, (rise, w) in enumerate(
        (
            (-0.218, 0.092),
            (0.032, 0.254),
            (0.274, 0.638),
            (0.548, 0.92),
            (0.877, 1.0),
            (0.94, 0.912),
            (0.629, 0.707),
            (0.494, 0.335),
        )
    ):
        ring = []
        for i in range(n):
            t = tau * i / n
            f = w * r * (1.0 + 0.112 * sin(t * 3.0 + key) + 0.059 * cos(t * 5.0 + 0.7 * key))
            z = h * (rise + 0.144 * w * sin(t * 4.0 + 1.4 * key) + 0.077 * w * cos(13.0 * t))
            ring.append((f * cos(t), f * sin(t), z))
        rings.append(ring)
    p.loft(rings, JADE if key % 2 else CLAY)
    for j in range(n // 2):
        k = j * 2
        xy = [row[k] for row in rings]
        tube(p, xy[1:5], [0.039, 0.024, 0.018, 0.016], p.orange if j % 3 else WHITE, 5)
        if j % 3 == 0:
            end = xy[4]
            stem = along(end, (0.0, 0.0, -1.0), h * rng.uniform(0.83, 1.544))
            mid = cubic(end, along(end, end, 0.146), along(stem, stem, 0.083), stem, 5)
            tube(p, mid, 0.012, p.leaf, 5)
            q = p.moved(*stem)
            revolved(q, [(-0.09, 0.023), (-0.047, 0.051), (0.0, 0.026)], HONEY if j else p.orange, 7)
        else:
            g = p.moved(*xy[4], yaw=360.0 * k / n)
            line = cubic((0.0, 0.0, 0.0), (0.11, 0.0, 0.136), (0.244, 0.073, 0.063), (0.341, 0.0, -0.108), 6)
            blade(g, line, 0.104, key + j * 11, roll=-0.15, twist=0.861, flare=0.41, fluted=0.112)
    blossom(p.moved(z=0.42 * h), 0.371 * r, 0.351 * r, BERRY, p.orange, key)


def sun_tree(p):
    """A wind-trained tree carrying broad hanging sunthread cups."""
    points = cubic((0.0, 0.0, -0.144), (0.62, -0.23, 1.363), (-0.903, 0.514, 1.793), (0.011, 0.4, 3.102), 11)
    points.extend(cubic(points[-1], (0.83, 0.51, 4.12), (-0.703, 0.76, 4.871), (-0.154, 0.697, 5.536), 8)[1:])
    radius = [0.104 + 0.267 * (1.0 - j / (len(points) - 1)) ** 1.6 for j in range(len(points))]
    tube(p, points, radius, BARK, 14)
    tube(p, points[::3], radius[::3], -1, 8, True)
    # Raised bands wind around the bole. Each band returns into a root.
    for j in range(5):
        limb = []
        for i, k in enumerate(points):
            f = radius[i] * 0.939
            limb.append(along(k, polar(f, 72.0 * j + 19.0 * i, 0.0), 1.0))
        limb[:1] = [polar(0.717, 72.0 * j - 23.0, -0.091), polar(0.512, 72.0 * j, 0.177)]
        tube(p, limb, [0.129, 0.091] + [0.212 * r for r in radius[1:]], BARK, 7)
    for j, (pos, tip, a, b, r, key) in enumerate(
        (
            (0.432, (-1.714, 0.652, 3.611), (-0.404, 0.212, 0.592), (0.631, 0.0, -0.638), 0.657, 11),
            (0.51, (1.904, 0.527, 3.377), (0.664, 0.011, 0.382), (-0.698, 0.061, -0.552), 0.617, 22),
            (0.676, (1.153, 1.117, 4.243), (0.059, 0.171, 0.641), (-0.428, -0.06, -0.363), 0.543, 36),
            (0.716, (-1.024, 1.286, 4.548), (-0.064, 0.0, 0.468), (0.296, -0.051, -0.971), 0.718, 89),
            (0.866, (-0.157, 0.75, 5.409), (0.014, 0.015, 0.192), (-0.012, 0.0, -0.129), 0.827, 213),
        )
    ):
        root = sample(points, pos)
        if j != 4:
            branch = cubic(root, along(root, a, 1.0), along(tip, b, 1.0), tip, 8)
            tube(p, branch, [0.146 - 0.083 * i / 8 for i in range(9)], BARK, 9)
        else:
            branch = points[-7:]
        cap = p.moved(*tip, yaw=key * 5.47)
        aureole(cap, r, 0.809 * r, key)
        for i in range(5):
            g = p.moved(*sample(branch, 0.147 + 0.147 * i), yaw=i * 143.71 + 35.0 * j)
            shape = cubic((0.0, 0.0, 0.0), (0.124, 0.0, 0.183), (0.39, 0.12, 0.253), (0.536, 0.0, -0.081), 6)
            blade(g, shape, 0.137, 17 * i + 3 * j, twist=0.719, roll=-0.171, curl=0.473)
        a = p.moved(*sample(branch, 0.77), yaw=j * 59.0)
        path = cubic((0.0, 0.0, 0.0), (0.157, 0.0, 0.048), (0.294, -0.113, -0.184), (0.218, 0.054, -0.429), 8)
        frond(a, path, 0.281, 10, key)
    for i in range(17):
        g = p.moved(*sample(points, 0.068 + 0.321 * i / 17), yaw=164.093 * i)
        path = cubic((0.0, 0.0, 0.0), (0.379, 0.0, 0.271), (0.77, 0.209, 0.51), (0.872, 0.011, 0.031), 7)
        blade(g, path, 0.174, i * 7, twist=0.719, flare=0.319, fluted=0.317)


def lily(p, r, hue, key):
    """Floating rolled cup with a natural radial notch in each pad."""
    start = -69.0
    # A pad with a high lip, large enough to hold a single bract.
    n = 13
    n1 = n + 1
    rows = []
    for h, rad in (
        (-0.067, 0.178),
        (-0.011, 0.838),
        (0.126, 1.0),
        (0.163, 0.945),
        (0.116, 0.862),
        (0.076, 0.218),
    ):
        ring = []
        for j in range(n1):
            a = start + 336.0 * j / n
            x = rad * (1.0 + 0.095 * sin(0.47 * j + key)) * r
            ring.append(polar(x, a, r * h + 0.075 * x * sin(j * 2.69 + key)))
        rows.append(ring)
    # Sweep the full section, even along the immersed inner rim. The
    # cut ends face away from one another into the 24-degree notch.
    for a, b in zip(rows, rows[1:] + rows[:1]):
        for j in range(n):
            p.face((a[j], a[j + 1], b[j + 1], b[j]), hue)
    for j in (0, n):
        edge = [row[j] for row in rows]
        # The folded lip turns back on itself. Triangulate each half of
        # the cut in profile so there is no disc across the notch.
        for indices in ((0, 1, 5), (1, 4, 5), (1, 2, 4), (2, 3, 4)):
            tri = tuple(edge[k] for k in indices)
            p.face(tri[::-1] if j else tri, JADE)
    p.drum(0.0, 0.0, 0.039 * r, r * 0.226, r * 0.226, r * 0.161, p.leaf, 10)
    if key % 3 == 1:
        blossom(p.moved(z=0.061 * r), 0.571 * r, 0.517 * r, WHITE, p.orange, key + 46)


def kelp(p, h, w, key):
    """Upright, fan-shaped salt ferns. Curl the tips around the seed bulbs."""
    rng = Random(1133 + key)
    for j in range(15):
        u = (j - 7) / 7.0
        t = u + rng.uniform(-0.075, 0.075)
        top = h * (1.0 - 0.543 * t * t) * rng.uniform(0.879, 1.099)
        x = w * t
        y = rng.uniform(-0.226, 0.257)
        a = cubic(
            (0.081 * x, 0.0, -0.048),
            (0.393 * x, 0.0, 0.34 * top),
            (0.84 * x, y, 0.843 * top),
            (x, y * 0.64, top),
            7,
        )
        tube(p, a, [0.044 - 0.003 * j for j in range(8)], JADE, 6)
        for sign in (-1, 1):
            root = sample(a, 0.342 + 0.107 * sign)
            tip = (x + (0.096 if j % 2 else 0.039) * sign, y + 0.167 * sign, top - 0.184)
            path = cubic(
                root,
                along(root, (0.12 * x, 0.212 * sign, 0.176 * top), 1.0),
                along(tip, (-0.114 * x, -0.143 * sign, 0.028), 1.0),
                tip,
                7,
            )
            blade(
                p,
                path,
                0.146 + 0.024 * sin(j),
                key + j * 7 + sign * 4,
                lateral=(1.0, 0.0, 0.0),
                roll=0.38 * sign,
                twist=0.169 * j,
                fluted=0.163,
                curl=0.311,
            )
        q = p.moved(*a[-1])
        revolved(
            q, [(-0.094, 0.039), (0.0, 0.085), (0.111, 0.052), (0.143, 0.019)], BERRY if j % 3 else WHITE, 7
        )
        if j % 3:
            q.drum(0.0, 0.0, 0.086, 0.066, 0.066, 0.036, HONEY, 9)
        if j % 5 == 2:
            qh = turn(q, 0.0, 0.0, 0.075, 21.0)
            blossom(qh, 0.277, 0.226, JADE, p.orange, key + j)


def ground_stars(p, w, d, n, key):
    """A border of dark young spears. Roots grow in small asymmetric knots."""
    rng = Random(7713 + key)
    for i in range(n):
        theta = tau * (i + rng.uniform(-0.267, 0.383)) / n + 0.081 * key
        rho = rng.uniform(0.643, 0.978)
        x = w * rho * cos(theta)
        y = d * rho * sin(theta)
        angle = key + i * 137.5
        g = p.moved(x, y, yaw=angle)
        height = rng.uniform(0.169, 0.36)
        for j in range(rng.randint(6, 10)):
            q = g.moved(yaw=141.0 * j + rng.uniform(-16.0, 13.0))
            reach = height * rng.uniform(0.32, 0.719)
            k = height * rng.uniform(0.42, 1.038)
            u = rng.uniform(-0.226, 0.263) * reach
            line = cubic(
                (0.0, 0.0, -0.059),
                (0.156 * reach, 0.0, 0.183 * k),
                (0.471 * reach, u, 0.764 * k),
                (reach, 0.536 * u, 0.729 * k),
                3,
            )
            blade(
                q,
                line,
                0.197 * height,
                (j % 3) + (i % 4) * 16 + 8,
                roll=0.44,
                twist=-0.517 * j,
                flare=-0.343,
                fluted=0.161,
            )
        if i % 5 == 1:
            z = height * 0.907
            tube(g, [(0.0, 0.0, -0.048), (0.081, 0.0, 0.734 * z), (0.076, 0.016, z)], 0.014, JADE, 5)
            for j in range(3):
                shoot = g.moved(0.076, 0.016, z, 120 * j)
                v = turn(shoot, 0.0, 0.0, 0.0, 18.0)
                revolved(v, [(-0.026, 0.024), (0.059, 0.029), (0.12, 0.012)], p.orange if j else WHITE, 6)
