"""Stepped residences and paired commercial cores on surveyed floor joints."""

from __future__ import annotations

from .saddle import (
    ALLOY,
    BLUE,
    BRASS,
    COPPER,
    HONEY,
    ICE,
    PEARL,
    SLATE,
    SPAR,
    WHITE,
    foil,
    tip,
)
from .transfer import chillers, ribbon, rim, transfer


def _balcony(p, width, depth, guard, ceiling):
    """Return the railing onto the next facade at either end of the recess."""
    a, b = width * 0.5 - 0.15, depth * 0.5 - 0.95
    for station in (-b, 0.0, b):
        for x in (-a, a):
            p.box(x, station, 0.63, 0.11, 0.159, 1.07, guard)
    for side in (-1.0, 1.0):
        arm = p.moved(y=b * side)
        for x in (-0.33, 0.33):
            arm.box(a * x, 0, 0.62, 0.14, 0.171, 1.0, guard)
        for z in (0.27, 0.66, 1.16):
            arm.box(0.0, 0.0, z, 2 * a + 0.16, 0.096, 0.095, guard)
            if side > 0.0:
                p.box(-a, 0.0, z, 0.096, b * 2, 0.095, guard)
        # Horizontal louvres above the bench remain open towards the skyline.
        arm.box(
            a * 0.17, 0.52 * side, 0.44, 1.2 * a, 0.55, 0.67, SPAR, cut=0.12, segments=3
        )
        arm.box(
            a * 0.17,
            0.52 * side,
            0.786,
            1.24 * a,
            0.612,
            0.11,
            COPPER,
            cut=0.14,
            segments=3,
        )
        arm.box(a * 0.83, -0.36 * side, 0.5 * ceiling, 0.184, 0.252, ceiling, guard)
        arm.box(-a * 0.79, -0.36 * side, 0.5 * ceiling, 0.184, 0.252, ceiling, guard)
    for j in range(7):
        p.box(
            (j - 3) * a * 0.274,
            0.0,
            ceiling,
            0.284,
            2 * b - 0.46,
            0.168,
            guard,
            cut=0.044,
        )
    for side in (-1.0, 1.0):
        p.box(0, (b - 0.362) * side, ceiling, 1.87 * a, 0.26, 0.26, COPPER)
        p.box(0, (b - 0.362) * side, ceiling - 0.15, 1.34 * a, 0.101, 0.087, HONEY)


def cascade(m, roof):
    """An asymmetric stack of residences with deep occupied roof terraces."""
    q, w, d = transfer(m, roof, PEARL, BRASS, HONEY)
    # One long vertical core on the uphill side. Each group of floors steps
    # back in the opposite direction. Every outdoor room lands on the floor below.
    x = 0.5 * w - 1.02
    height = 3.96
    group = {"pier": 4, "hall": 5, "cape": 4, "ridge": 3}[roof.tag]
    floors = group * 4 + 1
    run = w * 0.151
    for i in range(floors):
        span = w - 2.84 - run * (i // group)
        center = x - span * 0.5
        z = i * height
        floor = q.moved(center, 0, z)
        radius = min(0.353 * (d - 1.89), span * 0.25)
        ribbon(floor, span, d - 1.89, radius, 0.034, height - 0.56, 5 + i, BRASS)
        rim(
            floor,
            span,
            d - 1.89,
            radius,
            height,
            PEARL,
            BRASS,
            HONEY if i % 2 else ALLOY,
            reach=1.671 if (i + 1) % group == 0 else 0.654,
        )
        for side in (-1.0, 1.0):
            cheek = floor.moved(y=(0.5 * (d - 1.89) + 0.32) * side)
            stem = span * 0.5 - radius - 0.81
            cheek.box(
                stem, 0.0, 1.86, 0.48, 0.77, 3.86, PEARL, True, cut=0.143, segments=2
            )
            cheek.box(stem, 0.375 * side, 2.1, 0.169, 0.194, 2.44, BRASS)
        if i % group == group - 1:
            # Deep returns give each stack a broken vertical edge in silhouette.
            for sign in (-1.0, 1.0):
                post = floor.moved(
                    x=-span * 0.5 + radius + 1.9, y=0.5 * (d - 1.89) * sign
                )
                drop = (group - 0.086) * height
                post.taper(
                    0.0,
                    0.0,
                    height - drop,
                    0.783,
                    1.238,
                    0.281,
                    [(0.0, 0.261), (0.72, 0.0), (drop - 0.86, 0.0), (drop, 0.228)],
                    PEARL,
                    True,
                    n=3,
                )
                post.box(
                    0.0,
                    sign * 0.621,
                    height - 0.5 * drop,
                    0.19,
                    0.098,
                    drop - 1.86,
                    BRASS,
                )
        if i >= group and i % group == 0:
            terrace = q.moved(x - span - 0.5 * run, 0, z)
            _balcony(terrace, run - 0.9, d - 4.87, BRASS, 3.21)
    roofline = height * floors
    # A tall insulated stair return also shields the exchanger deck.
    core = q.moved(x + 0.18, 0.0, 0.0)
    core.taper(
        0.0,
        0.0,
        -0.04,
        2.15,
        d * 0.382,
        0.617,
        [(0.0, 0.43), (1.27, 0.0), (roofline + 0.18, 0.0), (roofline + 2.04, 0.52)],
        PEARL,
        True,
        n=4,
    )
    for side in (-1.0, 1.0):
        core.box(
            1.072, side * d * 0.10, roofline * 0.492, 0.211, 0.77, roofline - 0.48, SPAR
        )
        for j in range(floors):
            core.box(
                1.192, side * d * 0.10, j * height + 1.936, 0.07, 0.477, 2.48, BRASS
            )
        core.box(
            1.157, side * d * 0.145, roofline * 0.5, 0.103, 0.12, roofline - 0.72, WHITE
        )
    cap = q.moved(center, 0, roofline)
    chillers(cap.moved(z=0.08), span * 0.662, (d - 1.94) * 0.546)
    tip(core, 0, 0, roofline + 2.11)


def _band(p, width, depth, high, style):
    """A continuous floor band in the sheltered portion between two shafts."""
    p.box(0, 0, -0.026, width, depth, 0.57, style, True, cut=0.45, segments=3)
    p.box(0, 0, high + 0.018, width, depth, 0.47, style, True, cut=0.38, segments=3)
    ribbon(p, width - 0.23, depth - 0.62, 0.66, 0.17, high - 0.33, 8, BRASS, pitch=2.37)
    for s in (-1, 1):
        p.box(0, s * (depth * 0.5 - 0.082), high - 0.25, width - 0.51, 0.19, 0.095, ICE)
        for t in (-1, 1):
            p.beam(
                (t * 0.31 * width, s * depth * 0.45, 0.09),
                (t * 0.078 * width, s * depth * 0.45, high),
                0.285,
                ALLOY,
                0.405,
                True,
            )


def _fork(q, w, d, dim, length, gap, s, k, floor, cover):
    """Bring the lower shaft's two splayed ribs through the intake level.

    A short outer fork brackets the first structural ring. The inner branch
    rises along the rounded return towards the open air between the cores.
    Its feet stand on the old wall, even on the narrower of the two towers.
    """
    foot = (0.187 * w * s, (0.5 * d + 0.87) * k, -3.18)
    elbow = (0.187 * w * s, (0.5 * d + 0.94) * k, -0.67)
    flank = (gap * 0.5 + dim * 0.252) * s
    edge = k * (0.5 * length + 0.108)
    nodes = [
        (*foot, 1.87, 1.44),
        (*elbow, 1.863, 1.714),
        (flank, edge, 1.062 * floor, 1.166, 1.43),
        (flank, edge, 4.01 * floor, 1.072, 1.459),
        (flank + s * 0.772, edge - k * 0.51, 5.16 * floor, 0.416, 0.772),
    ]
    foil(q, nodes, cover)
    foil(
        q,
        [(x, y + k * b * 0.48, z + 0.035, a * 0.317, 0.231) for x, y, z, a, b in nodes],
        BRASS,
        False,
    )
    lug = (s * (0.5 * gap + 0.449 * dim), edge, floor * 0.934)
    q.beam(elbow, lug, 0.91, cover, 1.133, True)
    q.beam(
        (elbow[0], elbow[1] + k * 0.49, elbow[2]),
        (lug[0], lug[1] + k * 0.49, lug[2]),
        0.136,
        ICE,
        0.185,
    )
    q.box(
        lug[0],
        edge,
        floor * 0.985,
        2.16,
        1.49,
        0.791,
        cover,
        True,
        cut=0.225,
        segments=3,
    )


def twins(m, roof):
    """A double lantern with a habitable skybridge through the upper gap."""
    q, w, d = transfer(m, roof, BLUE, ALLOY, ICE)
    floor = 4.17
    # The deep shoe allows a long series of stacked bays. Alternate banks
    # face each other across the cooling court.
    n = {"pier": 25, "hall": 28, "cape": 22, "ridge": 22}[roof.tag]
    gap = 0.192 * w
    for s in (-1.0, 1.0):
        levels = n if s > 0 else n - 6
        cover = PEARL if s < 0 else BLUE
        dim = (0.5 * w - 0.5 * gap) - 0.86
        length = d * (0.96 if s > 0 else 0.858)
        shaft = q.moved(s * (gap + dim) * 0.5, 0)
        radius = min(dim * 0.345, length * 0.201)
        for i in range(levels):
            z = i * floor
            ribbon(
                shaft,
                dim,
                length,
                radius,
                z + 0.018,
                floor - 0.55,
                i,
                ALLOY,
                pitch=3.24,
            )
            rim(
                shaft,
                dim,
                length,
                radius,
                z + floor,
                SPAR,
                cover,
                WHITE if i in (2, levels - 1) else ALLOY,
                reach=1.21 if (i + 1) % 6 == 0 else 0.469,
            )
        # Weather fins return over the glass at the lower intake and crown.
        h = levels * floor
        for k in (-1.0, 1.0):
            _fork(q, w, d, dim, length, gap, s, k, floor, cover)
            rib = shaft.moved(x=0.289 * dim * s, y=k * 0.5 * length)
            offset = 0.5 * (d - length) + 0.746
            foil(
                rib,
                [
                    (-0.66 * s, k * offset, -3.177, 2.084, 1.79),
                    (-0.66 * s, k * (offset + 0.131), -0.088, 2.116, 1.944),
                    (-s * 0.39, k * 0.27, 4.01, 1.81, 1.18),
                    (-s * 0.39, k * 0.27, h - 1.32, 1.81, 1.18),
                    (0.0, 0.0, h + 2.74, 0.58, 0.63),
                ],
                cover,
            )
            rib.box(-s * 0.39, k * 0.88, h * 0.49 + 2.0, 0.355, 0.147, h - 5.335, BRASS)
            foil(
                rib,
                [
                    (-s * 0.66, k * (offset + 0.88), -3.147, 0.41, 0.264),
                    (-s * 0.66, k * (offset + 1.059), -0.088, 0.464, 0.227),
                    (-s * 0.39, k * 0.88, 4.04, 0.353, 0.144),
                ],
                BRASS,
                False,
            )
            for i in range(levels):
                rib.box(
                    0.362 * s, k * 0.715, (i + 0.42) * floor, 0.19, 0.142, 1.67, ICE
                )
        for i in range(3):
            span = (0.68 + 0.096 * i) * h
            wing = shaft.moved(s * (0.5 * dim + 0.29), (i - 1) * length * 0.213, 0)
            wing.taper(
                0.0,
                0.0,
                0.0,
                0.874,
                length * 0.136,
                0.219,
                [
                    (-3.15, 0.018),
                    (0.31, -0.125),
                    (3.23, 0.0),
                    (span - 0.59, 0.0),
                    (span, 0.21),
                ],
                cover,
                True,
                n=3,
            )
            wing.box(0.392 * s, 0.0, span * 0.51, 0.177, 0.552, span - 0.99, BRASS)
        lid = shaft.moved(z=h + 0.066)
        chillers(lid, dim * 0.72, length * 0.555)
        tip(lid, dim * 0.318 * s, length * 0.341, 0.12)
    _band(q.moved(z=0.51), gap + 1.06, d * 0.52, 3.59, SLATE)
    _band(q.moved(z=(n - 8) * floor + 0.13), gap + 1.06, d * 0.431, 3.77, PEARL)
    _band(q.moved(z=(n - 9) * floor + 0.13), gap + 1.06, d * 0.348, 3.83, SLATE)
    # The arc of the diagonal meets the ledges on both sides of the opening.
    for side in (-1.0, 1.0):
        haunch = q.moved(x=gap * 0.50 * side)
        for y in (-0.139 * d, 0.139 * d):
            haunch.beam(
                (0.48 * side, y, (n - 10) * floor),
                (-0.357 * gap * side, y, (n - 9) * floor),
                0.92,
                PEARL,
                1.39,
                True,
            )
