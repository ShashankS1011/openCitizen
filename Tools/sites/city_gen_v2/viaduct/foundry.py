"""Open industrial bowstrings at the two long East Bank terminal approaches.

The east approaches span 238 and 102 metres over the occupied bank.
One light, outward-leaning rib carries each edge. At the terminal the two
ribs rest on curved portals directly over an existing ring interchange.
All members are outside the running coffer. No braces cross over a car.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from ....world.orbital_decks.parts import Part
from . import crossheads, survey
from .fabrication import plate


@dataclass(frozen=True)
class Span:
    name: str
    line: int
    pier: int
    stop: int
    rise: float
    origin: tuple[float, float, float]


BRIDGES = (
    Span("foundry", 2, 1024, 1092, 19.8, (1950.0, 850.0, 0.0)),
    Span("estuary", 5, 29, 0, 11.84, (1280.0, 310.0, 0.0)),
)


def sample(span):
    line = survey.collect()[0][span.line]
    step = 1 if span.pier < span.stop else -1
    ids = np.arange(span.pier, span.stop + step, step, dtype=int)
    data = line.samples[ids].copy()
    if not data[0, 7] or data[1:, 7].any() or not data[-1, 4]:
        raise ValueError("No cantilever at this mount")
    data[-1] = 0.145 * data[-1] + 0.855 * data[-2]
    data[:, 5:7] *= step
    data[-1, 5:7] /= np.linalg.norm(data[-1, 5:7])
    return data


def abutment(span):
    # Project the terminal shoe to a chord of E2. It is essential to
    # match the actual crossing point, not a nominal station centre.
    line = survey.collect()[0][1]
    p = sample(span)[-1]
    seg = np.diff(line.samples[:, :2], axis=0)
    rel = p[:2] - line.samples[:-1, :2]
    a = np.clip((rel * seg).sum(1) / (seg * seg).sum(1), 0.0, 1.0)
    i = np.linalg.norm(rel - a[:, None] * seg, axis=1).argmin()
    base = line.samples[i] * (1.0 - a[i]) + line.samples[i + 1] * a[i]
    base[5:7] /= np.linalg.norm(base[5:7])
    shift = np.dot(p[:2] - base[:2], (-base[6], base[5]))
    dz = p[2] - base[2]
    if not (abs(shift) < 3.25 and 7.7 < dz < 8.0 and base[4] == 1.0):
        raise ValueError("Changed ring interchange")
    return crossheads.Joint(
        line.name, int(i), base, survey.collect()[0][span.line].name, 0.0, float(shift), float(dz)
    )


def bearing(m, y):
    """A broad keyed shoe, with a steel bearing pin in the outer flange."""
    # Haunch the keyed bearing through the skin and into the original
    # deck. A copper knee shows the thickness of the bearing in elevation.
    fold = [(4.831, -1.078), (5.215, -0.216), (6.696, -0.169), (6.61, -0.657), (5.159, -1.494)]
    plate(m.section(), fold, -1.417, 1.417, m.slate)
    for x in (-0.841, 0.841):
        plate(
            m.section(),
            [(4.822, -1.411), (6.319, -0.461), (6.168, -0.871), (5.451, -1.467)],
            x - 0.145,
            x + 0.145,
            m.bronze,
        )
    m.box(0.0, y, 0.246, 3.216, 1.356, 1.078, m.graphite, cut=0.235)
    m.box(0.0, y, 0.754, 2.963, 1.319, 0.189, m.bronze, cut=0.175)
    body = m.moved(y=y).moved(yaw=180.0, side=-1.0).elevation()
    plate(
        body,
        [(-1.47, 0.041), (1.47, 0.041), (1.167, 0.529), (0.519, 0.973), (-0.55, 0.973), (-1.138, 0.607)],
        0.572,
        0.749,
        m.slate,
    )
    body.drum(0.0, 0.529, 0.773, 0.344, 0.344, 0.154, m.brass, n=12)
    body.drum(0.0, 0.529, 0.852, 0.246, 0.246, 0.086, m.graphite, n=12)
    body.box(0.0, 0.529, 0.896, 0.341, 0.103, 0.048, m.steel)


def profile(span):
    p = sample(span)
    run = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))]
    t = run / run[-1]
    crest = 4.0 * t * (1.0 - t)
    # A copper flange follows a shallow reverse sweep above the street grade.
    # Keep spandrels open over the rising street grades.
    z = p[0, 2] * (1.0 - t) + p[-1, 2] * t + 0.866 + crest * (span.rise * (1.0 + 0.112 * (2.0 * t - 1.0)))
    if np.any(z - p[:, 2] < 0.73):
        raise ValueError("Arch would dive through deck")
    return p, 6.082 + 1.31 * crest, z


def anchor(m, x, y, z, tx, ty):
    return m.moved(x, y, z, math.degrees(math.atan2(ty, tx)))


def landing(head, cradle):
    """A double thickness bearing in the portal under a suspended terminal."""
    crossheads.cradle(head, cradle)
    h = cradle.lift
    # Carry the portal through to the upper deck even at oblique crossings.
    head.box(0.0, 0.0, h - 2.72, 1.406, 11.154, 0.441, head.slate, cut=0.265)
    head.box(0.0, 0.0, h - 2.901, 1.538, 10.727, 0.166, head.bronze, cut=0.202)
    head.box(0.0, cradle.offset, h - 2.357, 2.917, 5.072, 0.284, head.graphite, cut=0.326)
    for post in (head, head.moved(yaw=180.0, side=-1.0)):
        panel = post.section()
        plate(
            panel,
            [(5.811, -0.177), (5.793, 3.849), (5.812, 4.754), (6.934, 3.667), (6.696, 0.476)],
            -0.526,
            0.526,
            head.slate,
        )
        plate(panel, [(6.294, 0.14), (6.33, 4.275), (7.071, 3.67), (6.876, 0.636)], -0.359, 0.359, head.hull)
        plate(panel, [(5.018, 4.984), (5.459, 5.33), (6.812, 3.64), (6.126, 3.23)], -0.759, 0.759, head.graphite)


def hanger_foot(m):
    # Key the pin directly to the old web below the ceramic facing.
    plate(
        m.section(),
        [(4.899, -0.754), (5.182, -0.172), (6.333, -0.203), (6.112, -0.565), (5.337, -1.008)],
        -0.28,
        0.28,
        m.graphite,
    )
    m.box(0.0, 5.922, 0.11, 0.808, 0.782, 0.916, m.slate, cut=0.114)
    m.box(0.0, 5.937, 0.317, 0.878, 0.839, 0.158, m.bronze, cut=0.082)


def form(span):
    p, y, z = profile(span)
    origin = np.array(span.origin)
    line = Part()
    cradle = abutment(span)
    x, y0, z0 = cradle.base[:3] - origin
    head = anchor(line, x, y0, z0, *cradle.base[5:7])
    landing(head, cradle)
    n = len(p)
    for hand in (1.0, -1.0):
        flank = hand * np.column_stack((-p[:, 6], p[:, 5], np.zeros(n)))

        def point(i, out, h):
            q = p[i, :3] - origin + flank[i] * (y[i] + out)
            return q[0], q[1], z[i] + h - origin[2]

        def shoe(i):
            a = anchor(line, *(p[i, :3] - origin), *p[i, 5:7])
            return a if hand > 0.0 else a.moved(yaw=180.0, side=-1.0)

        def rail(shape, slot):
            # Sections face along the bow. Each separate material has
            # recessed returns over the weathering seam.
            signs = shape if hand > 0.0 else shape[::-1]
            rings = [[point(i, *a) for a in signs] for i in range(n)]
            trim = {line.graphite: 0.0, line.hull: 0.024, line.steel: 0.047, line.brass: 0.061}[slot]
            for i, d in ((0, 1.0), (-1, -1.0)):
                shift = np.r_[p[i, 5:7], 0.0] * d * trim
                rings[i] = [tuple(v + shift) for v in rings[i]]
            line.loft(rings, slot)

        rail(
            [(-0.375, -0.442), (0.265, -0.442), (0.502, -0.232), (0.502, 0.251), (0.112, 0.517), (-0.375, 0.386)],
            line.graphite,
        )
        rail([(0.061, -0.216), (0.552, -0.165), (0.597, 0.185), (0.339, 0.407), (0.059, 0.384)], line.hull)
        rail([(-0.283, -0.188), (-0.174, 0.524), (-0.311, 0.573), (-0.491, 0.408), (-0.475, -0.144)], line.steel)
        rail([(0.21, 0.462), (0.384, 0.201), (0.511, 0.32), (0.157, 0.556)], line.brass)
        for k in (0, n - 1):
            bearing(shoe(k), 5.997)
        # Use the real spacing of the support path. Alternately splay
        # each pair of rods to put the brace against a measured crest.
        panel_count = int(round(n / 4.0))
        for j in range(1, panel_count):
            i = round(j * (n - 1) / panel_count)
            k = i + (1 if j % 2 else -1)
            local = shoe(i)
            hanger_foot(local)
            if j % 3 == 1:
                local.box(0.0, 6.323, 0.137, 0.439, 0.094, 0.067, line.lit)
            start = np.array(local.pt(0.0, 6.014, 0.288))
            finish = np.array(point(k, 0.0, -0.191))
            if finish[2] < start[2] + 1.3:
                raise ValueError("Suspension too short")
            line.beam(start, finish, 0.21, line.steel, depth=0.205)
            line.beam(start + flank[i] * 0.166, finish + flank[k] * 0.166, 0.101, line.brass, depth=0.101)
            clasp = shoe(k)
            clasp.box(0.0, y[k], z[k] - p[k, 2] - 0.419, 0.602, 0.806, 0.37, line.slate, cut=0.111)
    return line
