"""Two stepped breakwaters on the dry projections of Meridian's actual terrain.

These shoulders are 12 to 24 m beyond the visible quay line. Reconcile
their grade with the same bilinear field the planet samples. Carry the
spurs past the underwater contour and take the open caissons down to bed.
Nothing in this module replaces the ground field or adjusts the sea.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
import math
import numpy as np

from . import layout, breaker
from .metal import CONCRETE, GRATE


@lru_cache(maxsize=1)
def field():
    data = json.loads(layout.BASE.read_bytes())["terrace_field"]
    height, width = data["grid_h"], data["grid_w"]
    weights = np.asarray(data["weights"]).reshape(height, width)
    grade = np.asarray(data["heights_m"], dtype=float).reshape(height, width)
    return grade, weights, np.asarray([data["origin_x_m"], data["origin_y_m"]]), data["grid_res_m"]


def bed(xy):
    z, c, origin, pitch = field()
    u = (np.asarray(xy)[..., :2] - origin) / pitch
    index = np.floor(u).astype(int)
    x, y = index.reshape(-1, 2).T
    s, t = (u - index).reshape(-1, 2).T

    def bilinear(f):
        return (
            ((1.0 - s) * f[y, x] + s * f[y, x + 1]) * (1.0 - t)
            + ((1.0 - s) * f[y + 1, x] + s * f[y + 1, x + 1]) * t
        ).reshape(index.shape[:-1])

    if bilinear(c).min() < 255.0 - 1.0e-6:
        raise ValueError("Armour outside the known bed")
    return bilinear(z)


@dataclass(frozen=True)
class Reach:
    name: str
    origin: tuple[float, float, float]
    tile: int
    first: int
    last: int
    levels: tuple[tuple[float, float], ...]

    @property
    def start(self):
        return self.levels[0][0]

    @property
    def stop(self):
        return self.levels[-1][0]


WEST = Reach(
    "littoral",
    (-178.0, 202.0, 0.0),
    14,
    23,
    28,
    (
        (-244.0, 17.0),
        (-229.0, 24.0),
        (-221.0, 24.0),
        (-202.0, 20.0),
        (-194.0, 20.0),
        (-182.0, 22.0),
        (-164.0, 26.0),
        (-154.0, 26.0),
        (-142.0, 22.0),
        (-129.0, 24.0),
        (-116.0, 22.0),
        (-106.0, 16.0),
        (-95.0, 8.6),
    ),
)
EAST = Reach(
    "shelf",
    (547.0, 300.0, 0.0),
    17,
    15,
    19,
    (
        (461.0, 9.8),
        (469.0, 16.0),
        (480.0, 21.0),
        (503.0, 21.0),
        (516.0, 25.0),
        (531.0, 32.5),
        (539.0, 32.5),
        (553.0, 29.7),
        (567.0, 24.0),
        (577.0, 24.0),
        (597.0, 27.0),
        (608.0, 27.0),
        (618.0, 24.0),
    ),
)


@lru_cache(maxsize=2)
def knots(reach):
    faces = [layout.bank(reach.tile, j) for j in range(reach.first, reach.last + 1)]
    points = [faces[0].q["p0"]]
    for a, b in zip(faces, faces[1:]):
        points.append(0.5 * (np.asarray(a.q["p1"]) + b.q["p0"]))
    points.append(faces[-1].q["p1"])
    x, y, z = np.asarray(points).T
    if x[0] > reach.start or x[-1] < reach.stop or min(np.diff(x)) <= 0.0:
        raise ValueError("Uncovered seawall")
    return x, y, z


def profile(reach, x):
    axis, shore, elev = knots(reach)
    y = np.interp(x, axis, shore)
    z = np.interp(x, axis, elev)
    out = np.interp(x, *np.asarray(reach.levels).T)
    # Slight longitudinal drift forms the haunches of each underwater sill.
    drift = (
        (0.25 + 0.083 * math.sin((x + 164.0) / 16.0))
        if reach.tile == 14
        else (-0.087 + 0.091 * math.cos((x - 501.0) / 23.0))
    )
    return y, z, out, drift


# The sections are ordered land to water. Fractions parametrise the width
# of each sill. Vertical edges are shared, including at panel joints.
RELIEF = (
    (0.0, -0.233),
    (0.051, -0.233),
    (0.078, -0.259),
    (0.088, -0.362),
    (0.24, -0.375),
    (0.247, -0.413),
    (0.255, -0.456),
    (0.379, -0.473),
    (0.397, -0.556),
    (0.409, -0.582),
    (0.585, -0.642),
    (0.616, -0.719),
    (0.631, -0.901),
    (0.731, -1.169),
    (0.754, -1.419),
    (0.791, -1.543),
    (0.866, -1.947),
    (0.887, -2.163),
    (0.97, -2.846),
    (1.0, -3.557),
    (1.012, -6.113),
    (1.012, -15.15),
)


def row(reach, x, datum=0.0):
    y, z, out, drift = profile(reach, x)
    p = np.array([(-0.119 + (out + 0.119) * u, h) for u, h in RELIEF])
    a, b = p.T
    return np.column_stack((x + drift * a, y - a, z + b - datum)) - reach.origin


def faces(m, reach, sections):
    # Every longitudinal butt joint is mitred in three dimensions and is
    # an actual shadow groove. The drainage channels stay open to daylight.
    for (left, slot), (right, _) in zip(sections, sections[1:]):
        for i in range(len(left) - 1):
            m.face([left[i], left[i + 1], right[i + 1], right[i]], slot[i], True)
    for table, flip in ((sections[0][0], True), (sections[-1][0], False)):
        for a, b in zip(table, table[1:]):
            p = [a, b, np.r_[b[:2], -13.0], np.r_[a[:2], -13.0]]
            if flip:
                p.reverse()
            m.face(p, CONCRETE, True)


def lanes(m, reach):
    regular = (
        m.graphite,
        m.steel,
        m.bronze,
        m.slate,
        m.graphite,
        GRATE,
        CONCRETE,
        m.steel,
        m.graphite,
        CONCRETE,
        m.slate,
        m.graphite,
        CONCRETE,
        m.graphite,
        m.steel,
        CONCRETE,
        m.graphite,
        CONCRETE,
        m.tire,
        CONCRETE,
        CONCRETE,
    )
    groove = (m.graphite,) * (len(RELIEF) - 1)
    rows = []
    length = reach.stop - reach.start
    count = round(length / 3.723)
    centres = np.linspace(reach.start, reach.stop, count + 1)
    centres[1:-1] += 0.53 * np.sin(np.arange(1, count) * 1.345)
    for i, (start, end) in enumerate(zip(centres, centres[1:])):

        def over():
            slots = list(regular)
            if i % 6 in (0, 5):
                for k in (6, 9, 12):
                    slots[k] = m.weathered if reach.tile == 17 else m.slate
            if i % 8 in (0, 1):
                slots[3] = m.bronze
            return slots

        rows.append((row(reach, start + 0.046), over()))
        rows.append((row(reach, end - 0.046), groove))
        if i < count - 1:
            rows.extend([(row(reach, end - 0.022, 0.045), groove), (row(reach, end + 0.022, 0.045), groove)])
    profile = np.array([entry[0] for entry in rows]) + reach.origin
    # The final two returns run underwater. The preceding armoured toe
    # must stand above the bed at every crest or it is the wrong survey.
    clearance = profile[:, :, 2] - bed(profile)
    if clearance[:, :-2].min() < 0.24 or clearance[:, -1].max() > -0.55:
        raise ValueError(("Terrain does not fit sea armour", clearance[:, :-2].min(), clearance[:, -1].max()))
    faces(m, reach, rows)


def build(m, reach):
    lanes(m, reach)
    breaker.ribs(m, reach)
