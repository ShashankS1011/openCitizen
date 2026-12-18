"""The lower return elevations, looking out from the exhibition rooms.

The projected outer side is +Y. All sight lines through these pressure
rims, casting frames and espalier piers are physically open. The lower wall
keeps the central portals as the accessible routes.
"""

from __future__ import annotations

from math import cos, pi, sin

import numpy as np

from ..kharis_windworks.clay import path, point
from ..meridian_conservatory.casting import edge
from .graft import Graft


def lights(p, col, x, z, w):
    """Tapered downwash cove with physical end stops."""
    top = edge(w, 0.227, 0.063)
    a = p.front(x, 0.264, z)
    a.loft([point(*top.T, -0.089), point(*(top * [0.917, 0.779]).T, 0.141)], col.structural, smooth=False)
    a.block((0.0, -0.057, 0.119), (w * 0.796, 0.044, 0.077), col.lamps)
    for sign in (-1.0, 1.0):
        a.block((0.401 * w * sign, 0.0, 0.104), (0.079, 0.139, 0.106), col.trim)


def seal(q, start, aperture, col, smooth):
    """Closed frame. The pressure seam continues around both returns."""

    def ring(t, level):
        f = start + (aperture - start) * t
        return point(*f.T, level)

    if q.collision:
        grid = [ring(1.0, -0.179), ring(0.0, -0.179), ring(0.0, 0.193), ring(1.0, 0.193)]
        q.loft([*grid, grid[0]], col.casing, bottom=False, top=False, smooth=False)
        return
    grid = [
        ring(1.0, -0.157),
        ring(0.71, -0.209),
        ring(0.586, -0.191),
        ring(0.52, -0.169),
        ring(0.0, -0.148),
        ring(0.0, 0.129),
        ring(0.45, 0.163),
        ring(0.583, 0.17),
        ring(0.807, 0.247),
        ring(1.0, 0.191),
    ]
    q.loft(
        [*grid, grid[0]],
        [
            col.trim,
            col.structural,
            col.accent,
            col.casing,
            col.lining,
            col.casing,
            col.structural,
            col.trim,
            col.accent,
            col.lining,
        ],
        bottom=False,
        top=False,
        smooth=smooth,
    )


def soft_slot(p, col, w, h, canted, j):
    t = np.arange(20) * pi * 0.1 + pi * 0.25
    v = np.column_stack([np.cos(t), np.sin(t)])
    extent = np.abs(v)
    block = 0.5 * v / extent.max(1, keepdims=True) * [w, h]
    if canted:
        e = np.sign(v) * extent**0.831
        tilt = 1.0 if j % 2 else -1.0
        a = point(e[:, 0] * (1.0 - 0.167 * e[:, 1]) + 0.121 * e[:, 1] * tilt, e[:, 1], 0.0)[:, :2]
        aperture = 0.5 * a * [w - 0.598, h - 0.491]
    else:
        e = np.sign(v) * extent**0.571
        aperture = e * 0.5 * [w - 0.449, h - 0.516]
    seal(p, block, aperture, col, True)


def pressure(p, col, w, h, k, z, j):
    q = p.front(0.0, 0.0, z)
    soft_slot(q, col, w, h, False, j)
    # The pair of fine slanted ribs overlaps the opening by less than a
    # ten centimetre mullion at standing eye height.
    for x in (-0.361 * w, 0.361 * w):
        line = path(
            (x, 0.0, k + 0.018),
            (x * 0.863, 0.091, z - 0.47),
            (x * 0.943, -0.059, z + 0.41),
            (x * 0.997, 0.0, z + h * 0.48),
            n=8,
        )
        p.tube(line, 0.071, "steel", n=7)
    if p.collision:
        return
    for side in (-1.0, 1.0):
        a = p.place(yaw=180 if side < 0 else 0.0)
        v = np.linspace(-1.0, 1.0, 15)
        phase = 0.192 if j == 0 else -0.255
        y = 0.252 + 0.037 * (1.0 - v * v)
        a.tube(
            point((0.5 * w - 0.056) * v, y, 0.613 + phase * np.sin(0.939 * pi * v)), 0.088, col.structural, n=9
        )
        a.tube(
            point((0.5 * w - 0.056) * v, y + 0.052, 0.613 + phase * np.sin(0.939 * pi * v)), 0.054, col.trim, n=8
        )
        for u in (-0.42, 0.42):
            b = a.front(u * w, 0.258, 0.603)
            b.disc((0.0, 0.0, 0.025), 0.143, 0.183, col.structural, n=14, b=0.016)
            b.disc((0.0, 0.0, 0.124), 0.079, 0.084, "steel", n=10, b=0.013)
            b.disc((0.0, 0.0, 0.156), 0.045, 0.036, col.accent, n=8)
        lights(a, col, 0.0, z + 0.5 * h + 0.394, w * 0.671)
        for u in (-0.44, 0.44):
            a.block((u * w, 0.212, z + 0.5 * h + 0.466), (0.151, 0.22, 0.637), col.accent)
            for dz in (-0.161, 0.0, 0.161):
                a.block((u * w, 0.323, z + 0.5 * h + 0.466 + dz), (0.167, 0.076, 0.053), col.lining)


def foundry(p, col, w, h, k, z, j):
    q = p.front(0.0, 0.0, z)
    a, b = w * 0.5, h * 0.5
    shell = np.array(
        [
            [-a, -b],
            [-a * 0.589, -b],
            [a * 0.589, -b],
            [a, -b],
            [a, -b * 0.69],
            [a, b * 0.64],
            [a, b],
            [a * 0.661, b],
            [-a * 0.661, b],
            [-a, b],
            [-a, b * 0.64],
            [-a, -b * 0.69],
        ]
    )
    inner = np.array(
        [
            [-0.79, -0.711],
            [-0.477, -0.827],
            [0.44, -0.827],
            [0.678, -0.766],
            [0.84, -0.48],
            [0.84, 0.466],
            [0.667, 0.732],
            [0.486, 0.809],
            [-0.342, 0.809],
            [-0.626, 0.77],
            [-0.789, 0.531],
            [-0.789, -0.425],
        ]
    ) * [a, b]
    seal(q, shell, inner, col, False)
    v = p.place(mirror=j % 2 == 1)
    start = (a * 0.596, 0.0, k - 0.087)
    end = (-a * 0.614, 0.0, z + b + 0.01)
    v.brace(start, end, 0.208, 0.251, col.casing, bevel=0.0 if p.collision else 0.033)
    if p.collision:
        return
    v.rod(np.add(start, [0.0, 0.107, 0.0]), np.add(end, [0.0, 0.107, 0.0]), 0.059, "steel", n=6)
    # Three replaceable filter fins below the lintel.
    for n in range(3):
        v.place((0.0, 0.119, z + 0.631 + 0.127 * n), roll=-18).block(
            (0.0, 0.0, 0.0), (0.873 * w, 0.337, 0.073), col.trim if n == 0 else col.structural
        )
    for side in (-1.0, 1.0):
        r = p.place(yaw=180.0 if side < 0 else 0.0)
        c = r.front(0.0, 0.179, 0.61)
        c.polygon(edge(w - 0.403, 0.713, 0.149), -0.059, 0.136, col.lining)
        c.polygon(edge(w - 0.646, 0.52, 0.101), 0.088, 0.17, col.structural)
        for u in np.linspace(-0.261, 0.261, 6):
            c.place((u * w, 0.0, 0.17), yaw=-23.0).block((0.0, 0.0, 0.0), (0.077, 0.46, 0.086), col.casing)
        for u in (-0.399, 0.399):
            r.block((u * w, 0.241, z + b + 0.477), (0.181, 0.23, 0.59), col.trim)
            r.block((u * w, 0.356, z + b + 0.45), (0.073, 0.081, 0.328), col.accent)
        lights(r, col, 0.0, z + b + 0.215, w * 0.693)
        for i in range(4):
            r.block(
                ((i - 1.5) * w * 0.17, 0.196, z + b + 0.526),
                (0.129 * w, 0.238, 0.19),
                "steel" if i != j else col.accent,
            )


def trellis(p, col, w, h, k, z, j):
    q = p.front(0.0, 0.0, z)
    soft_slot(q, col, w, h, True, j)
    for side in (-1.0, 1.0):
        a = p.place(mirror=side < 0)
        line = path(
            (w * 0.336, 0.104, k - 0.047),
            (w * 0.489, 0.079, z - 0.027),
            (0.274 * w, 0.0, z + 0.989),
            (0.127 * w, 0.0, z + 0.5 * h),
            n=12,
        )
        a.tube(line, np.linspace(0.102, 0.057, len(line)), "timber", n=7)
        if p.collision:
            continue
        a.tube(line + [0.0, 0.068, 0.0], 0.033, "brass", 7)
        for s in (-1.0, 1.0):
            r = a.place(yaw=180 if s < 0 else 0.0, mirror=s < 0)
            root = path(
                (0.132 * w, 0.207, 0.129),
                (0.139 * w, 0.321, 0.568),
                (0.219 * w, 0.304, 0.918),
                (0.387 * w, 0.212, k + 0.087),
            )
            r.tube(root, 0.078, "timber", 7)
            r.tube(root - [0.09, 0.0, 0.01], 0.041, "brass", 7)
        # The vine is tied into the timber itself. Leaves run along
        # the wall for clearance to the adjacent parcel.
        vine = Graft(a, 133 + j * 11 + int(side))
        for i in (2, 3, 4, 6, 7, 9):
            u = line[i]
            vine.blade(u, pi + 0.176 * sin(i), 0.197 + 0.096 * cos(i), 0.207, 0.104, 0.119)
        vine.finish()
    if p.collision:
        return
    k0 = 0.819 if j % 2 else -0.646
    p.tile((0.166 * k0, 0.0, k + 0.059), (w * 0.581, 0.678, 0.296), "blue", 0.137, 0.037, 2)
    p.tile((0.166 * k0, 0.0, k + 0.199), (w * 0.551, 0.626, 0.124), "brass", 0.109, 0.021, 2)
    p.tile((0.166 * k0, 0.0, k + 0.276), (w * 0.498, 0.547, 0.088), "shadow", 0.11, 0.0, 2)
    herb = Graft(p, 312 + j)
    for pos in np.linspace(-0.176 * w, 0.176 * w, 3):
        herb.rosette(
            np.array([0.166 * k0 + pos, 0.0, k + 0.297]),
            j * 1.673 + pos,
            0.318 + 0.037 * cos(pos * 6.0),
            quantity=7,
        )
    herb.finish()
    for side in (-1.0, 1.0):
        a = p.place(yaw=180.0 if side < 0 else 0.0)
        lights(a, col, 0.0, z + 0.5 * h + 0.292, 0.524 * w)
        a.tube(
            path(
                (-0.5 * w, 0.187, 4.944),
                (-0.247 * w, 0.198, 4.967),
                (0.188 * w, 0.213, 4.61),
                (0.5 * w, 0.187, 4.83),
            ),
            0.071,
            col.trim,
            n=8,
        )


def screen(p, g, col, width, side):
    base = 1.247 if not side else 1.447
    head = 4.084 if not side else 3.959
    p.block(
        (0.0, 0.0, 0.5 * base), (width, 0.407, base), col.structural if g.family == "crucible" else col.casing
    )
    p.block((0.0, 0.0, 0.5 * (head + 5.359)), (width, 0.419, 5.359 - head), col.lining)
    if not p.collision:
        for y in (-1.0, 1.0):
            q = p.place(yaw=180 if y < 0 else 0.0)
            for z, m, d in (
                (0.17, col.structural, 0.219),
                (base - 0.153, col.trim, 0.078),
                (head + 0.011, col.structural, 0.136),
                (4.993, col.trim, 0.127),
            ):
                q.block((0.0, 0.216, z), (width, 0.162, d), m)
            if g.family != "crucible":
                q.block((0.0, 0.247, base - 0.022), (width, 0.146, 0.133), col.lining)
    design = {"sound": pressure, "crucible": foundry, "orchard": trellis}[g.family]
    ratios = (1.0, 1.0, 1.0) if side else (0.835, 1.33, 0.835) if g.family == "crucible" else (1.0, 1.0)
    lo = -0.5 * width
    for j, ratio in enumerate(ratios):
        stride = ratio * width / sum(ratios)
        design(
            p.place((lo + 0.5 * stride, 0.0, 0.0)),
            col,
            stride,
            head - base + 0.16,
            base,
            0.5 * (head + base),
            j + int(side),
        )
        lo += stride
