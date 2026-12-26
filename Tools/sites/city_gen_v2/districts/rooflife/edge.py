"""The missing top of a plain box: coping, seams and scuppers."""

from __future__ import annotations

from math import atan2, degrees

import shapely as s
from shapely.geometry.polygon import orient


def coping(m, outline, clear, seed, *, membrane=None):
    """outline: slab in local metres. clear: the part without fixed objects.

    The cap sits on the slab edge and hides the bare arris. Seams are 14 mm
    high, so they read from the street above but catch nobody's foot.
    """
    ring = orient(s.simplify(outline, 0.02), 1.0)
    pts = list(ring.exterior.coords)[:-1]
    metal = (m.graphite, m.oxide, m.hull, m.bronze)[seed % 4]
    h = 0.36 + 0.09 * (seed % 3)
    for a, b in zip(pts, [*pts[1:], pts[0]]):
        line = s.LineString([a, b])
        if line.length < 0.4:
            continue
        ux, uy = (b[0] - a[0]) / line.length, (b[1] - a[1]) / line.length
        q = m.moved((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, yaw=degrees(atan2(uy, ux)))
        w = line.length
        q.box(0, 0.17, h / 2 - 0.02, w - 0.36, 0.2, h, q.slate, cut=0.01)
        n = max(1, round(w / 2.4))
        for i in range(n):
            q.box((i + 0.5) * w / n - w / 2, 0.15, h + 0.012, w / n - 0.016, 0.33, 0.05, metal, cut=0.012)
            if i:
                q.box(i * w / n - w / 2, 0.15, h + 0.02, 0.07, 0.345, 0.06, metal, cut=0.012)
        for i in range(max(1, n // 2)):
            x = (i + 0.5) * w / max(1, n // 2) - w / 2
            q.box(x, 0.285, 0.055, 0.34, 0.05, 0.13, q.black, cut=0.01)
            q.rim(x, 0.3, -0.005, 0.4, 0.05, 0.03, 0.01, 0.15, q.steel, 1)
        q.solid(0, 0.15, h / 2, w, 0.34, h + 0.07)
    for x, y in pts:
        m.box(x + (0.15 if x < outline.centroid.x else -0.15), y + (0.15 if y < outline.centroid.y else -0.15), h / 2, 0.38, 0.38, h + 0.13, metal, cut=0.05, segments=2)
    x0, y0, x1, y1 = clear.bounds
    coat = m.darkport if membrane is None else membrane
    n = max(3, round((x1 - x0) / 2.05))
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        for part in s.get_parts(s.intersection(clear.buffer(-0.12), s.LineString([(x, y0), (x, y1)]))):
            if part.length > 0.7:
                (_, a), (_, b) = part.coords[0], part.coords[-1]
                m.box(x, (a + b) / 2, 0.003, 0.09, abs(b - a), 0.022, coat, cut=0.005)
