"""Construction along the existing 4 m slab edges. Never close a side alley or pad route."""

from __future__ import annotations

from itertools import groupby
import numpy as np

from .stock import BOTH, bolt, box, lip


def placements(site):
    """Pair consecutive edge anchors. Skip alley mouths and the graded lander access."""
    backs = {
        (x, y)
        for v in site.d["enterable"].values()
        for x in np.arange(*v["f"], 4.0) + 2
        for y in (v["r"][0], v["r"][1])
        if abs(y) > 12.0
    }
    runs = []
    for f, r, u, a in site.rows("slab_edge"):
        # +Y after the original block yaw always points off the slab.
        horizontal = a in (0.0, 180.0)
        if abs(r) < 15.9 or f < 4.0:
            continue
        if not horizontal and (f < 90.0 or abs(r) < 14.0):
            continue
        if horizontal and f < 83.0 and ((f, r) not in backs):
            continue
        runs.append((a, r if horizontal else f, f if horizontal else r, u))
    for (a, edge), points in groupby(sorted(runs), key=lambda q: q[:2]):
        run = list(points)
        j = 0
        while j + 1 < len(run):
            t, u = run[j][2:]
            if run[j + 1][2] != t + 4:
                j += 1
                continue
            f, r = (t + 2, edge) if a in (0.0, 180.0) else (edge, t + 2)
            yield f, r, u, a
            j += 2


def foundation(p, c, kind):
    """An apron's buried keyed foundation. The real ground shows between eroded keys."""
    rain = kind == "estuary"
    lunar = kind == "sinter"
    earth = "ash" if rain or lunar else "snow"
    cap = "brass" if lunar else ("lagoon" if rain else "orange")
    h = 0.275 if not lunar else 0.37
    reach = 1.43 if rain else 1.9
    # Steel edge channel and transverse slots. The sloped shoes fan out from the joint.
    lip(p, (0.0, 0.331, h * 0.31), (7.93, 0.44, h * 1.52), "gun", "ridge", 0.046)
    for x in (-3.0, -1.0, 1.0, 3.0):
        lip(p, (x, 0.305, h + 0.036), (1.846, 0.457, 0.11), earth, "ridge", 0.03)
        box(p, (x, 0.415, h + 0.1), (1.38, 0.061, 0.019), "gun")
    for i in range(5):
        x = -3.14 + 1.57 * i
        k = p.place((x, 0.0, 0.0))
        w = (0.685, 0.45, 0.61, 0.71, 0.5)[i]
        d = reach * (1.0, 0.79, 0.91, 0.76, 0.93)[i]
        rings = [
            [
                [-w, 0.45, -0.38],
                [w, 0.45, -0.38],
                [w * 0.782, d + 0.39, -0.38],
                [-w * 0.751, d + 0.39, -0.38],
            ],
            [[-w, 0.45, h], [w, 0.45, h], [w * 0.782, d + 0.39, -0.189], [-w * 0.751, d + 0.39, -0.189]],
        ]
        # A shallow ramp whose very tip disappears into the terrain.
        k.loft(rings, earth, smooth=False)
        if i % 2 == 0:
            k.brace((0.094, 0.473, h + 0.036), (0.094, d + 0.34, -0.15), 0.218, 0.111, "ridge", bevel=0.018)
            k.tile((0.094, 0.642, h + 0.027), (0.413, 0.34, 0.123), cap, 0.04, 0.019)
            bolt(k, (0.094, 0.614, h + 0.091), 0.056, "gun")
            if not rain:
                for j in range(3):
                    d0 = 0.666 + 0.206 * j
                    z = h - 0.11 * j
                    k.brace(
                        (-0.341, d0, z - 0.013),
                        (-0.341, d0 + 0.12, z - 0.051),
                        0.371,
                        0.083,
                        earth,
                        bevel=0.019,
                    )
        else:
            k.brace((0.0, 0.468, h - 0.002), (0.0, d + 0.28, -0.16), 0.46, 0.062, "rubber", bevel=0.012)
            for j in range(5):
                t = 0.119 + 0.137 * j
                k.brace(
                    (-0.184, 0.468 + (d - 0.188) * t, h + 0.037 - (h + 0.158) * t),
                    (0.184, 0.468 + (d - 0.188) * t, h + 0.037 - (h + 0.158) * t),
                    0.084,
                    0.037,
                    "inox",
                    bevel=0.003,
                )
    # Only the raised shoulder is solid. The exterior toes sink under the local terrain.
    box(c, (0.0, 0.456, h * 0.405), (7.82, 0.648, h * 1.21))


def service_cover(p, c, colour):
    """A flush inspection port, deliberately below an ankle and away from all steps."""
    from .stock import flange

    p.disc((0.0, 0.0, 0.004), 0.938, 0.014, "gun", n=12, b=0.002)
    flange(p, (0.0, 0.0, 0.014), 0.895, 0.034, 0.01, colour, n=24)
    p.disc((0.0, 0.0, 0.013), 0.714, 0.01, "ridge", n=24, b=0.002)
    p.disc((0.0, 0.0, 0.017), 0.547, 0.01, "deck", n=16, b=0.002)
    for phi in range(0, 360, 45):
        k = p.place(yaw=phi)
        box(k, (0.612, 0.0, 0.02), (0.056, 0.211, 0.009), "gun")
        bolt(k, (0.785, 0.0, 0.014), 0.026, "inox")
    for s in BOTH:
        lip(p, (s * 0.286, 0.0, 0.025), (0.139, 0.247, 0.013), "rubber", "gun", 0.01)
        box(p, (s * 0.286, 0.0, 0.032), (0.045, 0.209, 0.006), "inox")
    box(p, (0.0, 0.0, 0.025), (0.436, 0.031, 0.006), "gun")
