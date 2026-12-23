"""Raised station approaches on the edges of the hill and shipping quays.

Frames follow the measured sidewalk. A span's two staircases need not
line up across an avenue. The deck turns between independent landings.
Heights and dimensions are in site metres relative to each frame.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, degrees, dist

from .datum import PREFIX, Stair, point


@dataclass(frozen=True)
class Span:
    key: str
    block: int
    origin: tuple[float, float, float, float]
    stair: Stair
    opposite: Stair
    breadth: float
    # Base levels of the end bearing, each rest, and the final cheek.
    bases: tuple[tuple[float, ...], tuple[float, ...]]
    offsets: tuple[float, float]
    bay: float = 0.0

    @property
    def part(self):
        return PREFIX + self.key

    @property
    def top(self):
        return self.stair.top

    def world(self, x, y, z):
        return point(self.origin, x, y, z)

    @property
    def ends(self):
        return tuple(
            (s.x + self.breadth * (0.5 if s.yaw else -0.5), s.y)
            for s in (self.stair, self.opposite)
        )

    @property
    def run(self):
        (x, y), (u, v) = self.ends
        return (x, y - self.stair.width / 2), (u, v + self.opposite.width / 2)

    @property
    def length(self):
        return dist(*self.run)

    @property
    def yaw(self):
        (x, y), (u, v) = self.run
        return degrees(atan2(u - x, y - v))

    @property
    def centre(self):
        (x, y), (u, v) = self.run
        return (x + u) * 0.5, (y + v) * 0.5

    def pins(self, side):
        s = (self.stair, self.opposite)[side]
        x, y = self.ends[side]
        direction = -1 if s.yaw else 1
        y += self.offsets[side]
        yield x, y, self.bases[side][0], self.top
        for i, (start, z, rest) in enumerate(s.flights(), 1):
            end = start + s.span
            x = s.x + direction * (end + (0.5 * rest if rest else -0.48))
            yield x, y, self.bases[side][i], z - s.rise * (s.rise_count - (0 if rest else 2))

    def crossing(self):
        a, b = self.ends
        return [
            self.world(*k)
            for k in (
                *reversed(list(self.stair.down())),
                *((*xy, self.top + 0.013) for xy in (a, self.run[0], self.centre, self.run[1], b)),
                *self.opposite.down(),
            )
        ]


@dataclass(frozen=True)
class StepHead:
    key: str
    block: int
    origin: tuple[float, float, float, float]
    stair: Stair

    @property
    def part(self):
        return PREFIX + self.key

    def world(self, x, y, z):
        return point(self.origin, x, y, z)


@dataclass(frozen=True)
class Access:
    station: int
    pieces: tuple[Span | StepHead, ...]
    anchor: str
    join: tuple[float, float, float]

    @property
    def label(self):
        return f"existing door{self.station}"

    @property
    def block(self):
        return self.pieces[0].block


DELTA = StepHead(
    "waterstep",
    96,
    (1488.0, 1588.0, 36.0, 0.0),
    Stair(0.62, 0.28, 0.0, 0.095, -0.975, 2.08, 8, 0.288, ()),
)
LOFT = Span(
    "loft",
    764,
    (229.0, 1120.0, 19.0, 0.0),
    Stair(1.225, 11.15, 0.0, 6.12, 0.722, 1.90, 11, 0.313, (1.268, 1.268)),
    Stair(1.225, -16.48, 0.0, 6.12, -0.668, 2.06, 14, 0.30, (1.45, 1.45)),
    2.07,
    ((1.001, 0.895, 0.796, 0.722), (-0.668,) * 4),
    (0.0, 0.0),
    1.0,
)
CHANNEL = Span(
    "channel",
    909,
    (1267.74601, 929.00180, 16.0, 48.647299),
    Stair(14.65, 14.42, 180.0, 5.46, 0.09, 2.08, 11, 0.329, (1.33, 1.33)),
    Stair(8.21, -13.91, 0.0, 5.46, 1.64, 1.68, 12, 0.33, (1.388,)),
    2.34,
    ((0.218, 0.164, 0.116, 0.08), (1.64,) * 3),
    (0.0, -0.48),
    -1.0,
)
KILN = Span(
    "kiln",
    909,
    (1328.00492, 777.28364, 16.0, 11.998067),
    Stair(-38.525, 14.064, 0.0, 4.92, 1.64, 1.72, 10, 0.331, (1.34,)),
    Stair(-34.327, -12.837, 180.0, 4.92, -0.808, 1.84, 12, 0.321, (1.315, 1.315)),
    2.18,
    ((1.64,) * 3, (-0.19, -0.425, -0.637, -0.80)),
    (0.354, 0.09),
)
RIVER = Access(12168, (DELTA,), "entrance 0", (1549.123, 1586.56, 30.97570))
UPTOWN = Access(12200, (LOFT,), "shop shop8 street0.12", (246.122, 1102.35646, 18.366))
EAST = Access(12169, (CHANNEL, KILN), "entrance 5", (1283.329, 754.048, 15.268))
ROUTES = (RIVER, UPTOWN, EAST)
