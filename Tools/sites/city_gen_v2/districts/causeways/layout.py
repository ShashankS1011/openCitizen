"""Measure both river edges independently, including grade and junction mitres."""

from __future__ import annotations

from dataclasses import dataclass
from math import degrees, dist

from ...nightlane.metal import Fit
from ...street_surface import StreetNetwork
from ...streets import plan as streets


@dataclass(frozen=True)
class Bank:
    # Coordinates in the frame of a single original road half. x increases
    # the same way on both banks, y is outward from the pedestrian surface.
    sign: int
    x: float
    end: float
    y: float
    z: float
    slope: float
    skew: float
    start: float
    stop: float

    def extent(self, x):
        return self.y + (x - self.x) * self.skew

    def height(self, x):
        return self.z + (x - self.x) * self.slope

    def fit(self, model, mid):
        def point(x, y, z):
            return model.pt(x - mid, self.sign * (self.extent(x) + y), self.height(x) + z)

        return Fit(model.mesh, point=point, mirror=self.sign < 0, lights=model.lights)


def bank(arm, hand, sign, theme):
    p = hand.outside(int(sign < 0))
    q = hand.outside(int(sign > 0))
    x, end = map(arm.chainage, (p, q))

    def width(point):
        return sign * ((point[1] - arm.a[1]) * arm.dx - (point[0] - arm.a[0]) * arm.dy)

    run = end - x
    if run < 68.0 or min(width(p), width(q)) < arm.road + 0.97:
        raise ValueError("Short or collapsed river frontage")
    # The longest span sits between a public pier and the ferry approach.
    # Its corners are shared landings. Other crossings keep their return
    # well clear of the angled junctions, lamps and crossing stripes.
    start, stop = x + 1.2, end - 1.2
    if theme == "fan":
        if sign > 0:
            start = max(start, 38.0)
        else:
            stop = min(stop, arm.length - 37.5)
    if theme == "arch" and sign < 0:
        stop = min(stop, arm.length - 23.5)
    return Bank(
        sign,
        x,
        end,
        width(p),
        p[2] - arm.a[2],
        (q[2] - p[2]) / run,
        (width(q) - width(p)) / run,
        start,
        stop,
    )


@dataclass(frozen=True)
class River:
    theme: str
    origin: tuple
    axis: tuple
    grade: float
    length: float
    left: Bank
    right: Bank
    halves: tuple

    @property
    def pose(self):
        from math import atan2

        x, y, z = self.origin
        u, v = self.axis
        h = self.length * 0.5
        return [round(n, 5) for n in (x + h * u, y + h * v, z, degrees(atan2(v, u)))]

    @property
    def common(self):
        return max(self.left.start, self.right.start), min(self.left.stop, self.right.stop)

    def site(self, x, y, z):
        a, b, c = self.origin
        u, v = self.axis
        return (a + u * x - v * y, b + v * x + u * y, c + z)

    def edge(self, side, x, y, z):
        face = self.left if side > 0 else self.right
        return self.site(x, side * (face.extent(x) + y), face.height(x) + z)


def spans():
    """The short street joints have no river edge and keep their original kerbs."""
    network = StreetNetwork(streets.chunks(), district_bridges=True)
    for row in network.bridges:
        a, b = network.halves(row)
        length = a.length
        if length <= 60.0:
            continue
        if abs(a.road - 11.0) > 0.01 or abs(a.pavement - 3.5) > 0.01:
            raise ValueError("Remeasure the bridge cross-section")
        if length > 230.0:
            theme = "fan"
        elif length > 165.0:
            theme = "arch"
        elif length > 145.0:
            theme = "siding"
        else:
            theme = "truss"
        result = River(
            theme, a.a, (a.dx, a.dy), a.grade, length, bank(a, a, 1, theme), bank(a, b, -1, theme), (a, b)
        )
        for arm, side in ((a, 1), (b, -1)):
            for i in (0, 1):
                p = arm.outside(i)
                if dist(p, result.edge(side, a.chainage(p), 0.0, 0.0)) > 0.00001:
                    raise ValueError("Handrail missed the stone edge")
        yield result
