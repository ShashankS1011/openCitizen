"""Survey of three station-edge cuts between municipal and parcel levels.

Dimensions are metres. The two elevated pavilions use the station's frame.
The loggia and its stair align with the Capitol, not the skew rail stop.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin

import numpy as np

PREFIX = "ub49_station_"


@dataclass(frozen=True)
class Stair:
    """The first and last risers are vertical, leaving N-1 full treads."""

    x: float
    y: float
    yaw: float
    top: float
    foot: float
    width: float
    rise_count: int
    going: float
    rests: tuple[float, ...]

    @property
    def rise(self):
        return (self.top - self.foot) / ((len(self.rests) + 1) * self.rise_count)

    @property
    def span(self):
        return (self.rise_count - 1) * self.going

    def flights(self):
        start = 0.0
        for i, rest in enumerate((*self.rests, 0.0)):
            yield start, self.top - i * self.rise_count * self.rise, rest
            start += self.span + rest

    def down(self):
        """Plan landings inside each tread and preserve a steady descent.

        The leading edge of a box stair is shared by two independent collision
        hulls. A vertical ray on that edge can miss both in Chaos. Move each
        target down the same grade as the noses, leaving the walk clear of
        the lip and the joins between meshes. Keep the two landing anchors.
        """
        shift = 0.38
        for start, level, _ in self.flights():

            def at(t, z):
                return point((self.x, self.y, 0.0, self.yaw), start + t, 0.0, level + z)

            yield at(-self.going, 0.013)
            yield at(-0.42 * self.going, 0.013)
            for k in range(self.rise_count):
                yield at((k + shift) * self.going, 0.123 - (k + 1 + shift) * self.rise)
            yield at(self.span + self.going, 0.013 - self.rise_count * self.rise)


@dataclass(frozen=True)
class Landing:
    key: str
    block: int
    station: int
    origin: tuple[float, float, float, float]
    join: tuple[float, float, float]
    stair: Stair
    # Measured bearings on existing supported surfaces. No projected
    # building footprint or bounding box counts as structural support.
    bearings: tuple[tuple[float, float, float], ...]
    footprint: tuple[tuple[float, float, float, float], ...]

    @property
    def label(self):
        return f"existing door{self.station}"

    @property
    def part(self):
        return PREFIX + self.key

    def world(self, x, y, z):
        if self is LOGGIA:
            return np.array([x, y, z], dtype=float).round(5)
        return point(self.origin, x, y, z)


def point(origin, x, y, z):
    u, v, h, yaw = origin
    c, s = cos(radians(yaw)), sin(radians(yaw))
    return np.round([u + c * x - s * y, v + s * x + c * y, h + z], 5)


QUAY = Landing(
    "tidal",
    43,
    12178,
    (333.01, 330.83, 7.5, 346.52),
    (321.76382, 348.36601, 4.366),
    Stair(-14.24, 2.48, 90.0, -0.01, -3.168, 2.25, 10, 0.338, (1.72,)),
    (
        (-18.21, -3.71, -3.977),
        (-13.88, -3.71, -3.973),
        (-18.21, 0.62, -3.815),
        (-13.88, 0.62, -3.811),
        (-14.24, 6.36, -3.168),
        (-14.24, 10.5, -3.168),
    ),
    ((-19.16, -4.55, -12.85, 2.56), (-15.52, 2.46, -12.85, 10.66)),
)
DOCK = Landing(
    "transfer",
    907,
    12180,
    (1318.36, 285.38, 7.5, 363.49),
    (1335.61773, 293.09508, 6.866),
    Stair(14.75, 6.65, 0.0, -0.01, -0.668, 2.46, 4, 0.34, ()),
    (
        (13.67, -7.0, -3.194),
        (15.95, -7.0, -3.192),
        (13.67, -2.17, -3.033),
        (15.95, -2.17, -3.032),
        (13.67, 1.75, -0.668),
        (14.65, 1.75, -0.668),
        (13.67, 7.2, -0.668),
        (15.52, 6.65, -0.668),
    ),
    ((12.85, -7.94, 16.64, -0.46), (12.85, -0.55, 15.31, 5.28), (12.85, 5.28, 15.94, 8.05)),
)
LOGGIA = Landing(
    "orrery",
    41,
    12176,
    (82.0, 385.0, 9.64, 0.0),
    (113.75, 386.56, 3.984),
    Stair(91.42, 386.64, 0.0, 9.704, 3.846, 1.86, 12, 0.343, (2.37, 2.17)),
    (
        (57.0, 386.92, 9.5),
        (67.0, 386.92, 9.5),
        (80.0, 386.92, 9.5),
        (82.0, 386.92, 9.5),
        (85.0, 384.1, 9.64),
        (90.0, 386.92, 9.5),
        (92.0, 386.92, 7.5),
        (96.2, 386.92, 7.5),
        (98.0, 386.92, 3.838),
        (101.9, 386.92, 3.842),
        (104.0, 386.92, 3.843),
        (107.43, 386.92, 3.846),
    ),
    (
        (56.36, 385.77, 91.52, 388.12),
        (89.18, 385.53, 91.53, 386.25),
        (82.4, 380.6, 89.47, 385.86),
        (91.27, 385.54, 107.67, 387.83),
    ),
)
SITES = (QUAY, DOCK, LOGGIA)
