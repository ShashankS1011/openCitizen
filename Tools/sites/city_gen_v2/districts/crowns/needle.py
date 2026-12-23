"""A tapered hotel with gilded mechanical vanes and a stepped beacon."""

from __future__ import annotations

from math import cos, pi, sin

from .saddle import ALLOY, BLUE, BRASS, HONEY, PEARL, SLATE, SPAR, WHITE, foil, tip
from .transfer import chillers, ribbon, rim, transfer


def _plan(w, d, t):
    # Long low shoulders, then pull the leeward quarter out of the
    # wind at the top. The lift still has a continuous vertical run.
    edge = 0.968 - 0.327 * t - 0.247 * t * t
    width = w * edge
    depth = d * (0.956 - 0.296 * t - 0.292 * t * t)
    x = 0.164 * w * t * t
    radius = 0.272 * min(width, depth)
    return x, width, depth, radius


def _vanes(p, w, d, h, n):
    """Carry the two gilded ribs from the shaft around the observatory."""
    for side in (-1.0, 1.0):
        for s in (-1.0, 1.0):
            blade = []
            accent = []
            cap = h + (8.7 if side > 0 else 4.97)
            for i in range(n + 1):
                t = i / n
                x, width, depth, _ = _plan(w, d, t)
                u = x + side * width * (0.157 + 0.106 * sin(t * pi))
                v = s * (0.5 * depth + 0.285)
                across = 1.23 + 0.84 * cos(t * pi * 0.89)
                # The foot crosses the mechanical return above the glazed limit.
                z = t * h if i else -3.14
                blade.append((u, v, z, across, 2.024 - (0.48 if i == n else 0.0)))
                accent.append(
                    (u + side * across * 0.235, v + s * 0.983, z + 0.026, 0.283, 0.323)
                )
            blade.append((u - 0.833 * side, v - 0.75 * s, cap, 0.38, 0.444))
            accent.append((u - 0.78 * side, v - 0.58 * s, cap - 0.031, 0.101, 0.105))
            foil(p, blade, PEARL)
            foil(p, accent, BRASS, False)
            for i in range(1, n, 2):
                x1, y1, z1, *_ = blade[i]
                x2, y2, z2, *_ = blade[i + 1]
                p.beam(
                    (x1, y1 + 1.003 * s, z1 + 0.235),
                    (x2, y2 + 1.003 * s, z2 - 0.345),
                    0.089,
                    WHITE,
                    0.114,
                )
            tip(p, blade[-1][0], blade[-1][1], cap, 0.107)


def _signal(p, width, depth):
    """Observatory atop a recessed machinery floor and a sleeved beacon shaft."""
    q = p.moved(y=depth * 0.132)
    q.taper(
        0,
        0,
        -0.12,
        width * 0.498,
        depth * 0.46,
        1.845,
        [(0.0, 0.51), (0.42, 0.0), (2.37, 0.0), (2.86, 0.83)],
        SLATE,
        True,
        n=4,
    )
    chillers(q.moved(z=2.83), width * 0.308, depth * 0.301)
    for s in (-1, 1):
        mast = q.moved(x=width * 0.186 * s)
        height = 18.5 if s > 0 else 11.7
        mast.taper(
            0,
            0,
            0.0,
            1.952,
            2.148,
            0.63,
            [
                (0.0, 0.0),
                (3.0, 0.15),
                (5.33, 0.21),
                (height - 1.0, 0.713),
                (height, 0.74),
            ],
            SPAR,
            True,
            n=3,
        )
        for i in range(4):
            z = height * (0.35 + i * 0.17)
            radius = 0.526 + (3 - i) * 0.122
            mast.drum(0, 0, z, radius, radius, 0.252, BRASS, 12)
            mast.drum(0, 0, z + 0.138, radius * 0.907, radius * 0.907, 0.12, HONEY, 12)
        mast.drum(0, 0, height + 0.92, 0.106, 0.106, 2.0, ALLOY, 12, True)
        tip(mast, 0, 0, height + 1.91)
        p.box(
            width * 0.316 * s,
            -0.12 * depth,
            0.85,
            width * 0.177,
            depth * 0.308,
            1.48,
            BLUE,
            True,
            cut=0.64,
            segments=3,
        )
        for i in range(6):
            p.box(
                0.316 * width * s,
                depth * (-0.23 + 0.044 * i),
                1.606,
                width * 0.139,
                0.18,
                0.155,
                BRASS,
            )


def needle(m, roof):
    p, w, d = transfer(m, roof, BLUE, BRASS, HONEY)
    count = {"pier": 26, "hall": 34, "cape": 24, "ridge": 25}[roof.tag]
    floor = 4.21
    for i in range(count):
        t = i / count
        x, width, depth, radius = _plan(w, d, t)
        q = p.moved(x, 0.0, i * floor)
        ribbon(q, width, depth, radius, 0.021, floor - 0.525, i, ALLOY, pitch=3.54)
        art = i in (count - 1, count - 2, 3, 4)
        # The narrower rims trace a continuous outline between the four
        # rising blades. Every eighth level has an access catwalk.
        rim(
            q,
            width,
            depth,
            radius,
            floor,
            BLUE if art else SPAR,
            BRASS if art or i % 8 == 3 else ALLOY,
            HONEY if art else BLUE,
            reach=1.274 if art else 0.618,
        )
        # Twin recesses along the return elevations follow the true taper.
        for s in (-1.0, 1.0):
            casing = q.moved(s * (width * 0.5 + 0.14))
            casing.box(
                0.0, 0.0, 1.967, 0.672, depth * 0.198, 4.232, PEARL, True, cut=0.188
            )
            casing.box(s * 0.314, 0.0, 2.17, 0.173, depth * 0.151, 3.329, SLATE)
            for j in (-1.0, 0.0, 1.0):
                casing.box(
                    s * 0.415, depth * 0.047 * j, 2.19, 0.206, 0.09, 3.063, BRASS
                )
    _vanes(p, w, d, count * floor, count)
    _signal(q.moved(z=floor + 0.081), width, depth)
