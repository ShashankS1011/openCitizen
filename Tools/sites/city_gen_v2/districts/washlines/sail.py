"""A mended rain screen laced between two edge ropes.

The low side sheds water. Panels of old sailcloth meet in doubled seams, and
later patches are sewn on top of them. The cloth cups between its eyelets.
"""

from __future__ import annotations

from math import pi, sin
from random import Random

from .cloth import HUB
from .hardware import Slack, along, lead

WIDE = 0.94


def sail(m, length):
    half = 0.5 * length
    r = Random(f"rain {length}")
    dye = {4: (m.linen, m.hide, m.carpet, m.fabric), 6: (m.hide, m.linen, m.carpet, m.indigo),
           8: (m.linen, m.carpet, m.hide, m.wine), 10: (m.linen, m.hide, m.fabric, m.carpet)}[length]
    lead(m, half, HUB, m.tire)
    end = half - HUB - 0.16
    hem = end - 0.1
    ropes = []
    for y, z, extra in ((-WIDE - 0.09, -0.3, 0.04), (WIDE + 0.09, 0.27, 0.0)):
        ropes.append(Slack((-end, y, z), (end, y, z), 0.026 * length + 0.05 + extra, -0.09 if y > 0 else 0.09))
    for s in (-1.0, 1.0):
        hub = s * (half - HUB)
        q = along(m, hub, -s)
        q.lathe(((-0.06, 0.014), (-0.045, 0.032), (0.02, 0.032), (0.045, 0.016)), m.brass, 8)
        # The gaff is slung from the hub by a crow's foot of three wires.
        a, b = ((s * end, w.a[1], w.a[2]) for w in ropes)
        m.beam(a, b, 0.044, m.brass, n=8)
        for t in (0.03, 0.5, 0.97):
            m.beam((hub, 0.0, 0.0), tuple(p + (q_ - p) * t for p, q_ in zip(a, b)), 0.012, m.tire, n=4)
    for rope in ropes:
        rope.draw(m, 0.021, m.tire, 0.6, 5)

    nx = round(2.0 * hem / 0.3)
    ny = 8
    eyes = 2

    def cloth(s, t, lift=0.0):
        """s and t run from -1 to 1 along the alley span and across it."""
        x = s * hem
        lo, hi = (w.at(x) for w in ropes)
        u = 0.5 * (t + 1.0)
        # Each edge is drawn towards its rope at the eyelets only.
        cup = abs(sin(pi * (s + 1.0) * 0.5 * nx / eyes)) if abs(t) > 0.99 else 0.0
        reach = WIDE - 0.045 * cup
        y = t * reach + 0.5 * (lo[1] + WIDE + 0.09 + hi[1] - WIDE - 0.09)
        z = lo[2] + u * (hi[2] - lo[2])
        belly = (1.0 - t * t) * (0.16 + 0.035 * sin(5.1 * s + 1.0) + 0.02 * sin(11.0 * s + 3.0 * t))
        belly *= 1.0 - 0.75 * s**6
        crease = 0.012 * sin(9.0 * t + 3.0 * s) * (1.0 - t * t)
        flutter = 0.022 * sin(13.0 * s) if t < -0.99 else 0.0
        return x + 0.03 * (1.0 - t * t) * s, y, z - belly + crease + flutter - 0.02 * cup + lift

    # Seams are straight, but no two cloths are cut to the same width.
    cuts, at = [0], 0
    while at < nx:
        at = min(nx, at + r.choice((2, 3, 3, 4)))
        if nx - at < 2:
            at = nx
        cuts.append(at)
    rows = [r.choice((3, 4, 5, 8)) for _ in cuts]
    tone, colour = {}, 0
    for k, _ in enumerate(cuts[1:]):
        for part in (0, 1):
            # The fourth dye is the strong one, so it stays a rare find.
            colour = (colour + r.choice((1, 2))) % 3
            tone[k, part] = dye[3 if r.random() < 0.17 else colour]
    ss = [-1.0 + 2.0 * i / nx for i in range(nx + 1)]
    ts = [-1.0 + 2.0 * j / ny for j in range(ny + 1)]
    top = [[cloth(s, t, 0.005) for t in ts] for s in ss]
    low = [[cloth(s, t, -0.005) for t in ts] for s in ss]
    for i in range(nx):
        k = next(n for n, c in enumerate(cuts[1:]) if i < c)
        for j in range(ny):
            c = tone[k, int(j >= rows[k])]
            m.face((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]), c)
            m.face((low[i][j + 1], low[i + 1][j + 1], low[i + 1][j], low[i][j]), c)
        for j in (0, ny):
            q = (low[i][j], low[i + 1][j], top[i + 1][j], top[i][j])
            m.face(q if j == 0 else q[::-1], tone[k, int(j > 0 and ny > rows[k])])
    for i in (0, nx):
        for j in range(ny):
            q = (low[i][j], low[i][j + 1], top[i][j + 1], top[i][j])
            m.face(q[::-1] if i == 0 else q, dye[0])

    def strip(points, width, coat, cross):
        """Doubled cloth standing 6 mm proud of the underside."""
        a, b = [], []
        for s, t in points:
            d = (0.5 * width / hem, 0.0) if cross else (0.0, 0.5 * width / WIDE)
            a.append(cloth(s - d[0], t - d[1], -0.012))
            b.append(cloth(s + d[0], t + d[1], -0.012))
        for i in range(len(points) - 1):
            q = (a[i], b[i], b[i + 1], a[i + 1])
            m.face(q if not cross else q[::-1], coat)

    # A deep valance on the low side keeps slanting rain off the walk. It is
    # what one sees first from along the lane.
    fine = 3 * nx
    levels = (0.0, 0.78, 1.0)

    def skirt(i, j, side):
        x, y, z = cloth(-1.0 + 2.0 * i / fine, -1.0)
        v = levels[j]
        # Shallow scallops from eyelet to eyelet, with soft gathers in between.
        drop = 0.29 + 0.05 * abs(sin(pi * i / 6.0)) + 0.025 * sin(0.31 * i)
        fold = (0.028 * sin(1.35 * i + 0.8) + 0.03 * sin(0.37 * i)) * v
        return x, y + side * 0.004 + fold + 0.05 * v, z - drop * v

    for i in range(fine):
        k = next(n for n, c in enumerate(cuts[1:]) if i < 3 * c)
        for j in range(2):
            c = dye[(k + 2) % 3] if j == 0 else dye[3 if length in (6, 10) else 1]
            m.face([skirt(u, w, -1.0) for u, w in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))], c)
            m.face([skirt(u, w, 1.0) for u, w in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))], c)

    inner = [0.97 * t for t in ts]
    for k, c in enumerate(cuts[1:-1]):
        strip([(ss[c], t) for t in inner], 0.055, dye[(k + 3) % 4], True)
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        if rows[k] < ny:
            t = ts[rows[k]]
            strip([(s, t) for s in ss[a : b + 1]], 0.05, dye[(k + 1) % 4], False)
    # Later repairs, a little crooked, with a visible border of thread.
    for k in range(max(2, round(hem * 1.1))):
        cs, ct = -0.8 + 1.6 * (k + r.uniform(0.2, 0.8)) / max(2, round(hem * 1.1)), r.uniform(-0.6, 0.6)
        w, h, turn = r.uniform(0.13, 0.24), r.uniform(0.1, 0.2), r.uniform(-0.3, 0.3)
        for grow, lift, coat in ((1.0, -0.013, dye[(k + 1) % 4]), (0.8, -0.018, dye[(k + 3) % 4])):

            def spot(u, v):
                x, y = u * w * grow, v * h * grow
                return cloth(cs + (x - turn * y) / hem, ct + (y + turn * x) / WIDE, lift)

            for i in range(2):
                for j in range(2):
                    m.face((spot(i - 1, j), spot(i, j), spot(i, j - 1), spot(i - 1, j - 1)), coat)
    # Lacing runs over the rope and back through every eyelet.
    for j, rope in ((0, ropes[0]), (ny, ropes[1])):
        for i in range(0, nx + 1, eyes):
            x, y, z = cloth(ss[i], ts[j])
            back = -0.06 if i == nx else 0.06
            for dx in (-0.35 * back, back):
                m.beam((x, y, z), rope.at(max(-end, min(end, x + dx))), 0.011, m.tire, n=3)
            m.box(x, y - (0.03 if j else -0.03), z, 0.05, 0.05, 0.018, m.brass, cut=0.012)
    for s in (-1.0, 1.0):
        for t in (-0.75, -0.25, 0.25, 0.75):
            p = cloth(s, t)
            u = 0.5 * (t + 1.0)
            a, b = (w.a for w in ropes)
            q = (s * end, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)
            m.beam(p, q, 0.011, m.tire, n=3)
    m.solid(0.0, 0.0, -0.25, 2.0 * hem, 1.7, 0.4)
