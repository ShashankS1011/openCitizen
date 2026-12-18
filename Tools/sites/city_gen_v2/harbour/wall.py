"""Tidal concrete, pile heads and landing ladders on the two dredged reaches.

These castings sit outside the measured 280 mm half-width parapet, always
on its seaward face. The blocked-out pier sites take their own transverse
brackets. Keep the old Capitol edge, both bridge mouths and the Tern pier.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import layout
from .metal import Part, shell, CONCRETE


@dataclass(frozen=True)
class Reach:
    name: str
    origin: tuple[float, float, float]
    tile: int
    intervals: tuple[tuple[int, float, float], ...]


WEST = Reach(
    "forebay",
    (-43.0, 245.0, 0.0),
    14,
    (
        (28, 3.812, 19.968),
        (29, -15.24, 1.241),
        (29, 8.716, 14.833),
        (30, -17.086, 17.03),
        (31, -6.015, -2.458),
        (31, 2.426, 8.976),
    ),
)
EAST = Reach(
    "seagate",
    (404.0, 309.0, 0.0),
    17,
    ((11, -16.661, 16.846), (12, -4.911, 4.533), (13, -11.641, 11.219), (14, -16.731, 16.357)),
)
DAVIT = (14, 29, 4.981)
FORK = (17, 14, -1.408)


def reach_positions():
    for r in (WEST, EAST):
        yield r.name, (*r.origin, 0.0)


def bent(m, r, number, x):
    bank = layout.bank(r.tile, number)
    position = bank.survey(x) - r.origin
    pivot = m.moved(*position, bank.yaw)

    def frame(u, v, w):
        return pivot.pt(u, v, w + u * bank.rise)

    return Part(m.mesh, frame)


def strip(m, length):
    # Old outer face falls from Y=-.40 at height 0. The coping over it
    # stops at -.28. Interlock with both. The sea wall itself is unaltered.
    m.box(0.0, -0.428, -3.628, length, 0.163, 7.428, CONCRETE, True)
    m.box(0.0, -0.351, 0.342, length + 0.013, 0.207, 0.487, m.slate, True)
    m.box(0.0, -0.382, 0.551, length, 0.273, 0.174, m.bronze)
    m.box(0.0, -0.45, 0.613, length - 0.027, 0.224, 0.094, m.graphite)
    m.box(0.0, -0.542, 0.132, length - 0.026, 0.306, 0.121, m.steel)
    m.box(0.0, -0.56, -0.041, length - 0.011, 0.298, 0.232, m.graphite)
    m.box(0.0, -0.683, 0.021, length - 0.093, 0.067, 0.041, m.lit)
    # The fender courses meet the underside of the flange in shadow.
    m.box(0.0, -0.517, -0.86, length - 0.023, 0.159, 0.218, m.bronze)
    m.box(0.0, -0.534, -2.715, length - 0.036, 0.206, 0.24, m.graphite)
    m.box(0.0, -0.587, -4.951, length - 0.049, 0.26, 0.21, m.tire)


def panel(m, width, i):
    # Slotted fascia with a rebate above each removable tidal plate.
    w = width - 0.079
    m.box(0.0, -0.537, 0.372, w, 0.191, 0.233, m.graphite, cut=0.058)
    m.box(0.0, -0.592, 0.37, w - 0.117, 0.107, 0.146, m.hull, cut=0.028)
    if i % 3 == 1:
        m.box(w * 0.235, -0.661, 0.409, 0.513, 0.064, 0.081, m.bronze, cut=0.016)
        m.box(w * 0.208, -0.703, 0.436, 0.271, 0.032, 0.028, m.steel)
    else:
        for u in (-0.245, 0.245):
            m.box(w * u, -0.648, 0.372, w * 0.295, 0.047, 0.043, m.bronze, cut=0.013)
    m.box(0.0, -0.558, -0.512, w, 0.178, 0.674, m.slate)
    m.box(0.0, -0.636, -0.536, w - 0.207, 0.125, 0.437, m.graphite)
    count = max(2, round(w * 0.837))
    pitch = (w - 0.489) / count
    for j in range(count):
        x = pitch * (j + 0.5 - count * 0.5)
        m.box(x, -0.69, -0.501, pitch - 0.088, 0.081, 0.214, m.steel, cut=0.032)
    # Outward angled heel protects the old dressed masonry.
    shell(
        m,
        [
            (0.0, -0.502, -5.339, w - 0.337, 0.284, 0.093),
            (0.0, -0.682, -2.618, w - 0.159, 0.561, 0.112),
            (0.0, -0.56, -0.859, w - 0.056, 0.328, 0.081),
        ],
        CONCRETE,
        True,
    )
    for k in range(2):
        x = w * (0.5 * k - 0.25)
        m.box(x, -0.876, -2.022, w * 0.5 - 0.147, 0.219, 1.86, m.slate if i % 4 == 1 else m.graphite, cut=0.094)
        m.box(x, -0.924, -2.173, w * 0.5 - 0.292, 0.183, 1.173, CONCRETE, cut=0.071)
        m.box(x, -0.963, -1.318, w * 0.5 - 0.298, 0.13, 0.094, m.bronze)
    m.box(0.0, -0.967, -3.07, w - 0.271, 0.287, 0.364, m.tire, cut=0.108)


def spar(m, tall):
    """Pressure head and wet return. Keep the top below the sightline of the promenade."""
    shell(
        m,
        [
            (0.0, -0.691, -6.419, 0.627, 0.653, 0.166),
            (0.0, -0.988, -2.752, 0.767, 1.075, 0.126),
            (0.0, -0.908, -0.462, 0.939, 1.044, 0.188),
            (0.0, -0.653, 0.188, 0.968, 0.806, 0.124),
        ],
        m.slate,
        True,
    )
    for z, y, w in ((-1.077, -1.142, 0.961), (-2.76, -1.179, 0.926), (-3.36, -1.14, 0.889)):
        m.box(0.0, y, z, w, 0.843, 0.242, m.graphite, cut=0.124)
        m.box(0.0, y - 0.297, z + 0.073, w - 0.196, 0.293, 0.122, m.bronze, cut=0.059)
    m.box(0.0, -1.504, -1.901, 0.49, 0.211, 1.397, m.tire, cut=0.056)
    m.box(0.0, -1.518, -0.719, 0.382, 0.289, 0.578, m.steel, cut=0.055)
    p = m.moved(0.0, -0.781)
    p.box(0.0, 0.0, 0.187, 1.016, 0.895, 0.241, m.bronze, cut=0.16)
    p.drum(0.0, 0.0, 0.4, 0.394, 0.394, 0.287, m.graphite, 12, True)
    p.drum(0.0, 0.0, 0.641, 0.274, 0.274, 0.256, m.steel, 10)
    p.drum(0.0, 0.0, 0.773, 0.387, 0.387, 0.147, m.bronze, 10)
    if tall:
        p.drum(0.0, 0.0, 0.916, 0.272, 0.272, 0.175, m.lit, 12)
        p.drum(0.0, 0.0, 1.048, 0.315, 0.315, 0.119, m.graphite, 12)
        p.drum(0.0, 0.0, 1.13, 0.204, 0.204, 0.069, m.hull, 12)
        p.drum(0.0, 0.0, 0.813, 0.312, 0.312, 0.542, -1, 8, True)
    else:
        p.box(0.0, 0.0, 0.634, 1.29, 0.271, 0.177, m.graphite, cut=0.053)


def posts(r):
    for k, (number, start, end) in enumerate(r.intervals):
        span = layout.bank(r.tile, number)
        if (span.q["has_dock_landing"] and min(abs(start), abs(end)) < 2.38) or max(
            abs(start), abs(end)
        ) > span.length * 0.5:
            raise ValueError("Quay dressing reaches a landing mouth")
        total = end - start
        # Edge shoes are set in from either end of each physical wall.
        n = max(1, round(total / 6.884))
        ds = total / n
        for i in range(n):
            centre = start + (i + 0.5) * ds
            yield number, centre, ds, k * 7 + i


def build(m, reach):
    for number, a, b in reach.intervals:
        strip(bent(m, reach, number, 0.5 * (a + b)), b - a)
    for number, x, ds, k in posts(reach):
        p = bent(m, reach, number, x)
        panel(p, ds, k)
        if ds > 4.9:
            spar(p.moved(x=ds * (0.385 if k % 3 == 0 else -0.355)), k % 4 == 1)
