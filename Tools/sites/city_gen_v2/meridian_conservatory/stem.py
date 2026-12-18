"""Split, hollow-looking frames from planted footings into suspended saddles."""

from __future__ import annotations
import numpy as np
from ..kharis_windworks.clay import frame, path, unit, turn
from .landing import bowl
from .casting import UP, along, oval, sweep
from .foil import emit


def spindle(p, a, g, root):
    scale = 1.0 + 0.134 * (a.count - 3)
    h = scale * 0.23
    v = p.place(root)
    r = 0.389 * scale
    if p.collision:
        v.pot((0.0, 0.0, 0.0), [(-0.064, r), (h, r * 0.84), (h + 0.104, r * 0.72)], "shadow", n=14)
        return
    finish = "cobalt" if g.warm else "bronze"
    v.pot(
        (0.0, 0.0, 0.0),
        [
            (-0.067, r),
            (0.032, r),
            (0.063, r * 0.96),
            (0.069, r * 0.914),
            (0.085, r * 0.92),
            (0.098, r * 0.97),
            (h - 0.048, r * 0.889),
            (h - 0.02, r * 0.855),
            (h, r * 0.841),
            (h + 0.069, r * 0.727),
            (h + 0.082, r * 0.711),
        ],
        ["shadow", "steel", finish, "warm", "steel", "hull", finish, "brass", finish, "steel"],
        n=36,
    )
    for i in range(9):
        s = v.place(yaw=40.0 * i)
        s.rod((r * 0.94, 0.0, 0.093), (r * 0.83, 0.0, h + 0.019), 0.031 * scale, finish, n=8)


def articulated(p, q, diameter, coat, accent, glow, radial):
    """Two porcelain flanks around an exposed metal core and a trace of light."""
    x = along(q)
    flank = unit(np.cross(UP, radial))
    d = unit(np.cross(x, flank))
    y = np.cross(d, x)
    if p.collision:
        a = oval(0.92 * diameter, diameter, n=8)
        p.loft(q[:, None, :] + a[..., 0, None] * y[:, None, :] + a[..., 1, None] * d[:, None, :], "shadow")
        return
    # Mirrored shallow channels break the flanks and emerge from the outer
    # lip. The contact pads and rib turn together around the elbow.
    h = np.array(
        [
            [0.486, 0.0],
            [0.444, 0.068],
            [0.438, 0.102],
            [0.458, 0.128],
            [0.416, 0.277],
            [0.305, 0.418],
            [0.167, 0.522],
            [0.094, 0.548],
            [0.066, 0.55],
            [0.046, 0.502],
            [0.0, 0.5],
        ]
    )
    section = np.concatenate([h, -h[-2::-1] * [1.0, -1.0], -h[1:], h[-2::-1] * [1.0, -1.0]])
    profile = q[:, None, :] + diameter[:, None, None] * (
        section[:, 0, None] * y[:, None, :] + section[:, 1, None] * d[:, None, :]
    )
    slots = [accent, "steel", accent, coat, coat, coat, coat, accent, "steel", glow]
    slots = slots + slots[::-1]
    emit(p, profile, slots * 2)
    # The light wells make the return slightly re-entrant. Fan around the
    # true centre to avoid triangles crossing a groove at the join.
    n = len(section) - 1
    i = np.arange(n)
    caps = np.stack([i * 0 + n, i, (i + 1) % n], axis=1)
    for j in (0, -1):
        verts = np.vstack([profile[j, :-1], q[j]])
        uv = np.vstack([section[:-1], [0.0, 0.0]]) * diameter[j]
        p._emit(verts, np.broadcast_to(x[j], verts.shape), uv, caps, "steel", flip=j == 0)


def arm(p, g, foot, start, target, scale, variant):
    """Crown shoulders above pedestrian height before crossing a path."""
    run = (target - foot) * [1.0, 1.0, 0.0]
    if np.linalg.norm(run) < 0.092:
        run = np.array([0.5, -0.5, 0.0])
    u = unit(run)
    side = np.cross(UP, u)
    dist = float(np.linalg.norm(run))
    off = start - foot
    high = target[2]
    # Bring the branch up to the hub only after curling under the
    # collector rim. A straight link to a low collector pierces the cells.
    inset = g.family == "tide" or (variant == 2 and g.family in {"iris", "aurora", "regatta"})
    if inset:
        level = {"tide": 3.023, "iris": 3.089, "aurora": 3.465, "regatta": 3.144}[g.family]
        stop = level - 0.481
    else:
        stop = min(3.18, high - 0.849)
    bow = (-0.142 if variant == 0 else 0.173 if variant == 1 else 0.109) * scale
    knee = foot * [1.0, 1.0, 0.0] + UP * stop + u * min(0.347 * scale, 0.32 * dist) + 0.585 * off
    bend = 0.168 * u + UP * 0.358
    q = path(
        start, start + UP * 0.489 + 0.713 * off, knee - bend * 1.27 + bow * side, knee, n=6 if p.collision else 13
    )
    end = target - UP * 0.048
    bend = bend * 1.26 - bow * side
    if inset:

        def level_at(t):
            return ((1.0 - t) * knee + t * end) * [1.0, 1.0, 0.0] + UP * level

        t = path(
            knee,
            knee + bend,
            level_at(0.46) + UP * 0.02,
            level_at(0.76) - UP * 0.08,
            level_at(0.946),
            level_at(0.99) + UP * 0.061,
            end - UP * 0.234,
            end,
            n=9 if p.collision else 17,
        )
    else:
        t = path(
            knee,
            knee + bend,
            knee + UP * 0.921 + run * 0.124 + side * bow,
            end - UP * 0.206 - run * 0.32,
            end - UP * 0.154 - run * 0.079,
            end,
            n=7 if p.collision else 15,
        )
    if dist < 1.33:
        q = path(
            start,
            start + UP * 0.856 + off * 1.45,
            end - UP * 0.85 - u * 0.174 + side * bow,
            end,
            n=10 if p.collision else 23,
        )
    else:
        q = np.concatenate([q, t[1:]])
    frac = np.linspace(0.0, 1.0, len(q))
    diameter = (
        np.interp(frac, [0.0, 0.13, 0.42, 0.62, 0.83, 1.0], [0.254, 0.185, 0.229, 0.261, 0.181, 0.103]) * scale
    )
    primary = "bronze" if g.warm and variant != 2 else "hull"
    accent = "steel" if g.warm else "cobalt"
    glow = "warm" if g.warm else "cyan"
    articulated(p, q, diameter, primary, accent, glow, u)
    if not p.collision:
        # Split saddle with a short damper at each end of the branch.
        for k, span in ((2, 0.137), (-3, 0.164)):
            axis = unit(q[k + 1] - q[k - 1])
            bracket = p.place(q[k], frame(axis, side))
            r = diameter[k] * 0.561
            bracket.pot(
                (0.0, 0.0, 0.0),
                [
                    (-span * 0.53, r),
                    (-span * 0.39, r * 1.11),
                    (-0.02, r * 1.1),
                    (-0.012, r * 1.13),
                    (0.022, r * 1.13),
                    (0.027, r * 1.1),
                    (span * 0.4, r * 1.1),
                    (span * 0.5, r),
                ],
                ["steel", accent, "brass", accent, "brass", accent, "steel"],
                n=14,
            )


def keel(p, f):
    t = np.linspace(0.055, 0.945, f.bays * (1 if p.collision else 3) + 1)
    line = f.underside(t, 0.0) - UP * 0.021
    d = f.gauge * (0.671 + 0.342 * np.sin(np.pi * t))
    shape = sweep(line, oval(d * 0.222, d * 0.148, n=8 if p.collision else 16))
    p.loft(shape, "bronze" if f.warm else "cobalt")
    if p.collision:
        return
    wire = line - UP * (0.071 * d[:, None])
    p.tube(wire, 0.014 * f.gauge, "warm" if f.warm else "cyan", n=7)
    for j in range(1, f.bays):
        k = j * 3
        s = p.place(line[k], frame(line[k + 1] - line[k - 1]))
        r = d[k]
        s.pot((0.0, 0.0, 0.0), [(-0.038, 0.127 * r, 0.101 * r), (0.038, 0.127 * r, 0.101 * r)], "steel", n=14)


def brackets(g):
    # Each entry associates a footing with one or more hanging nodes in
    # collector index and fractional station along the main girder.
    if g.family == "manta":
        return [((i, 0.118), (i, 0.64)) for i in (0, 1)]
    if g.family == "tide":
        return [((i, 0.18), (i, 0.686)) for i in (1, 0)]
    if g.family == "iris":
        return [((i, 0.231), (i, 0.827), (i + 1, 0.593)) for i in range(0, 8, 2)]
    if g.family == "gyre":
        return [((i, 0.217), (i, 0.799)) for i in range(4)]
    if g.family == "regatta":
        return [
            ((0, 0.649), (0, 0.927), (1, 0.24)),
            ((0, 0.124), (0, 0.43), (1, 0.786)),
            ((2, 0.649), (2, 0.927), (3, 0.24)),
            ((2, 0.124), (2, 0.43), (3, 0.786)),
        ]
    if g.family == "aurora":
        return [
            ((0, 0.197), (0, 0.814), (1, 0.636)),
            ((2, 0.197), (2, 0.814), (4, 0.337)),
            ((3, 0.197), (3, 0.814), (4, 0.636)),
            ((5, 0.197), (5, 0.814), (1, 0.337)),
        ]
    raise KeyError(g.family)


def support(p, g, vanes):
    for a, targets in zip(g.arbors, brackets(g), strict=True):
        rx, ry, y, soil, _ = bowl(a)
        centre = np.array([a.x, a.y, soil]) + turn(a.yaw) @ np.array([0.0, y, 0.0])
        spindle(p, a, g, centre)
        scale = 1.0 + 0.134 * (a.count - 3)
        for i, (j, t) in enumerate(targets):
            f, yaw, mirror = vanes[j]
            target = p.place(yaw=yaw, mirror=mirror).at(f.underside(t, 0.0))
            delta = (target - centre) * [1.0, 1.0, 0.0]
            start = centre + unit(delta) * (0.12 * scale) + UP * (0.245 * scale)
            arm(p, g, centre, start, target, scale, i)
