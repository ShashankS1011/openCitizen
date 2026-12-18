"""Hand-laid banks at the windward sides of the workyards.

A continuous tapered core is buried well below walked grade. A damaged
last course, scattered spalls and leaning repair stakes break the edge.
"""

from __future__ import annotations

from math import pi
import random

import numpy as np

from ..kharis_windworks.clay import point, path
from .forms import ashlar, connector, plate


def spall(p, rng, x, y, w, d, h, coat, *, sink=-0.575):
    """A wind-burnished chip of masonry still partly buried in the soil."""
    heading = rng.uniform(-22.0, 22.0)
    q = p.place((x, y, 0.0), yaw=heading)
    n = rng.randint(5, 8)
    a = np.arange(n) * (2.0 * pi / n)
    rough = np.asarray([rng.uniform(0.75, 1.16) for _ in a])
    # Ease only concave samples. The cap is triangulated as a fan,
    # so its complete angular profile must stay strictly convex.
    while True:
        ring = np.column_stack((np.cos(a) * rough, np.sin(a) * rough))
        edge = np.roll(ring, -1, axis=0) - ring
        after = np.roll(edge, -1, axis=0)
        if np.all(edge[:, 0] * after[:, 1] - edge[:, 1] * after[:, 0] > 0.009):
            break
        rough = 0.81 * rough + 0.19
    x = w * np.cos(a) * rough
    y = d * np.sin(a) * rough
    dx = rng.uniform(-0.34, 0.34)
    dy = rng.uniform(-0.22, 0.42)
    cut = rng.uniform(0.17, 0.51)
    top = h * (1.0 + np.sin(a + 0.17) * 0.143)
    q.loft(
        (
            point(x * 0.86, y * 0.86, sink),
            point(x, y, h * 0.23),
            point(x * 0.731 + w * dx * 0.45, y * 0.837 + d * dy * 0.23, top * 0.842),
            point(x * cut + w * dx, y * cut + d * dy, top),
        ),
        coat,
        smooth=False,
    )


def curve(x, mode):
    """The crest erodes through bands of different hardness."""
    if mode == "bank":
        return 0.682 * np.sin(x * 0.295 - 0.71) + 0.417 * np.sin(
            0.56 * x + 0.81
        ), 1.463 - 0.061 * x + 0.25 * np.sin(x * 0.72)
    if mode == "shale":
        return 0.349 * np.sin(0.575 * x), 0.698 + 0.341 * np.sin(0.93 * x + 0.73) - 0.05 * x
    return -0.81 + 0.0312 * x * x + 0.31 * np.cos(x * 0.576), 2.137 + 0.58 * np.cos(0.261 * x) - 0.13 * np.sin(
        0.86 * x
    )


def wall(m, mode):
    p, c = m.pair()
    half, thick, count, seed = {
        "bank": (7.784, 0.996, 13, 481286),
        "shale": (4.386, 0.633, 8, 236099),
        "rampart": (9.993, 1.11, 17, 367113),
    }[mode]
    rng = random.Random(seed)
    x = np.linspace(-half, half, count + 1)
    x[1:-1] += np.array([rng.uniform(-0.19, 0.191) for _ in x[1:-1]])
    y, h = curve(x, mode)
    rim = thick * (0.95 + 0.126 * np.sin(x * 1.133 + 0.593))
    h *= np.clip((half + 0.426 - np.abs(x)) / (1.12 if mode != "rampart" else 2.812), 0.156, 1.0)
    h += np.array([rng.uniform(-0.129, 0.121) for _ in x])
    h = np.maximum(0.125, h)
    # Each stone contacts the core, even at the eroded ends.
    for q, coat, solid in ((p, "adobe", False), (c, "iron", True)):
        top = np.minimum(h, np.maximum(0.07, h - 0.146)) if not solid else h + 0.027
        base = thick if solid else rim
        rings = np.stack(
            [
                point(x, y - base, -1.17),
                point(x, y + base, -1.17),
                point(x, y + base * 0.49, top),
                point(x, y - base * 0.49, top),
            ],
            axis=1,
        )
        q.loft(rings, coat, smooth=False)
    for i, (a, b) in enumerate(zip(x, x[1:])):
        low = (a + 0.013, b - 0.023)
        segment = []
        for j, u in enumerate(low):
            idx = i + j
            v = y[idx]
            span = 0.552 * rim[idx]
            h0 = h[idx] - 0.158
            top = h[idx] + rng.uniform(0.059, 0.182)
            # Missing top stones at the most heavily scoured face.
            if i in ((1, 5, 6, 10) if mode != "shale" else (1, 3, 6)):
                top = h0 + 0.092
            segment.append(
                point(
                    u,
                    v + span * np.array([-1.0, 1.0, 0.938, 0.712, -0.796, -1.0]),
                    [h0 - 0.176, h0 - 0.176, top - 0.087, top - 0.041, top, top - 0.051],
                )
            )
        p.loft(segment, "adobe" if i % 4 == 0 else "sand", smooth=False)
        # Remnants of a different underlying course caught in the plaster.
        if h[i] > 0.721 and i in (1, 2, 5, 6, 7, 12, 14, 15):
            parts = []
            for j, u in enumerate((a + rng.uniform(0.083, 0.196), b - rng.uniform(0.034, 0.157))):
                idx = i + j
                v = y[idx] + rim[idx] * 0.574
                dz = h[idx] * (0.329 + 0.061 * np.sin(i * 0.61)) + rng.uniform(-0.112, 0.077)
                parts.append(
                    point(
                        u,
                        v + np.array([-0.201, 0.248, 0.198, 0.154, -0.217]),
                        dz + np.array([-0.173, -0.141, 0.038, 0.15, 0.135]),
                    )
                )
            p.loft(parts, "ochre" if i % 2 else "adobe", smooth=False)
        for s in (-1.0, 1.0):
            for j in range(rng.randint(1, 3)):
                t = rng.uniform(0.07, 0.93)
                dx = (1.0 - t) * x[i] + t * x[i + 1]
                dy = (1.0 - t) * y[i] + t * y[i + 1] + s * (thick * rng.uniform(0.73, 1.49))
                spall(
                    p,
                    rng,
                    dx,
                    dy,
                    rng.uniform(0.12, 0.484),
                    rng.uniform(0.094, 0.347),
                    rng.uniform(0.075, 0.295),
                    rng.choice(("ochre", "adobe", "sand", "chalk")),
                )
    # Local falls of rubble. Avoid an even, continuous border of rock.
    for where in (-0.423, 0.718) if mode == "rampart" else (0.347, -0.883):
        station = where * half
        v, level = curve(station, mode)
        for j in range(16):
            amount = rng.uniform(0.103, 0.316)
            ox = rng.uniform(-1.236, 1.276)
            side = np.sign(where)
            spall(
                p,
                rng,
                station + ox,
                v + side * (0.84 * thick + rng.uniform(-0.212, 0.559)),
                amount * 1.36,
                amount,
                amount * 1.407,
                rng.choice(("sand", "ochre", "adobe")),
            )
    if mode == "rampart":
        for u in (-6.721, 1.714, 6.317):
            v, top = curve(u, mode)
            end = top + 0.436
            q = p.place((u, v, 0.0), yaw=float(u) * 2.0)
            r = c.place((u, v, 0.0), yaw=float(u) * 2.0)
            ashlar(
                q,
                [
                    (-1.187, 0.724, 1.71, 0.257),
                    (0.541, 0.656, 1.281, 0.196),
                    (end - 0.417, 0.458, 0.863, 0.152),
                    (end - 0.259, 0.541, 0.971, 0.159),
                    (end - 0.16, 0.549, 0.967, 0.156),
                    (end, 0.416, 0.835, 0.126),
                ],
                ["adobe", "sand", "adobe", "bronze", "sand"],
                hand=0.052,
                hard=True,
            )
            ashlar(
                r,
                [(-1.171, 0.722, 1.69, 0.238), (0.497, 0.616, 1.34, 0.191), (end, 0.464, 0.921, 0.176)],
                "iron",
                hard=True,
            )
            q.disc((0.0, 0.0, end), 0.298, 0.18, "bronze", n=9, b=0.05)
        # A remaining screened drain on the windward face, set into
        # an older stone hood where the body of the wall rises clear.
        u = -1.539
        v, _ = curve(u, mode)
        q = p.place((u, v + 0.65, 1.12), yaw=-2.0)
        q.tile((0.0, 0.0, 0.0), (2.253, 1.143, 2.27), "adobe", 0.321, 0.116, 3, rim="sand")
        plate(q, (0.0, 0.611, 0.113), 0.836, 0.476, "bronze", "brass", n=9)
        q.tile((0.0, 0.321, 1.105), (2.317, 1.163, 0.211), "ochre", 0.153, 0.083, 3, rim="adobe")
        c.tile((u, v + 0.734, 1.0), (2.231, 1.22, 2.369), "iron", 0.0, 0.0)
    elif mode == "shale":
        # Collapsed wooden shutter with several battens snapped short.
        for i, x0 in enumerate(np.linspace(-0.8, 1.416, 6)):
            q = p.place((x0, -0.374, 0.317), roll=31.0 + 7.0 * np.sin(i))
            q.tile((0.0, 0.0, -0.094), (0.321, 0.149, 1.441 - 0.134 * i), "timber", 0.027, 0.011, 1)
            q.disc((0.0, 0.0, 0.624 - 0.067 * i), 0.118, 0.048, "bronze", n=8, b=0.012)
        p.brace((-1.171, -0.597, 0.534), (1.632, -0.617, 0.683), 0.118, 0.129, "timber", bevel=0.026)
    else:
        # Spliced timber, and a remaining piece of the old span wire.
        lead = (-5.462, 0.729)
        pegs = []
        for i, u in enumerate(lead):
            v, top = curve(u, mode)
            a = np.array([u, v, -1.16])
            b = np.array([u + 0.214 * (-1.0) ** i, v + 0.222, top + 1.276])
            p.brace(a, b, 0.317, 0.294, "timber", bevel=0.031)
            c.brace(a, b, 0.302, 0.287, "iron", bevel=0.0)
            connector(p, b - 0.051 * (b - a), b + 0.036 * (b - a), 0.204, "bronze", "iron", n=8)
            pegs.append(b - 0.091 * (b - a))
        line = path(pegs[0], 0.5 * (pegs[0] + pegs[1]) - [0.0, 0.614, 0.815], pegs[1], n=14)
        p.tube(line, 0.044, "iron", n=7)
        p.tube(line - [0.0, 0.0, 0.089], 0.033, "bronze", n=6)
