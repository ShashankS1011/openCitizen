"""One hanging assembly. All poses are upright, yaw in degrees, at unit scale.

X of a foot is the actual wall normal. The swivel is 240 mm off its face.
The line, pipe or rail runs along local X of a shared body and slides over a
rigid boom from each swivel. Bodies come in 2 m steps. A short or a long boom
takes up the rest of the *measured* chord, so nothing is ever stretched and
an oblique gap needs no special part.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, degrees, floor, hypot

import numpy as np
from shapely.geometry import Polygon

PIVOT = 0.240
PREFIX = "ub49_wash_"
STEP = 2
# From the swivel to the tip of either boom, and the least length by which
# the boom stays inside the straight first part of a body.
BOOMS = {"sleeve": 0.65, "arm": 1.15}
# A tube needs a ball coupling and a socket as wide as itself instead.
PLUMBED = {"foot": "port", "sleeve": "socket", "arm": "main"}
LAP = 0.15
# The first part of a body is straight, on the axis and slim.
INSET = 0.575
LENGTHS = {
    "hem": (4, 6, 8, 10, 12),
    "sail": (4, 6, 8, 10),
    "loom": (6, 8, 10, 12),
    "duct": (6, 8, 10, 12),
    "brise": (6, 8, 10),
    "pearl": (6, 8, 10, 12),
}
# Reach on each side of the beam, drop below, rise above. These dimensions
# include a fitting margin around all detail, including wind-blown fabric.
SPACE = {
    "hem": (0.66, 1.51, 0.30),
    "sail": (1.13, 1.16, 0.36),
    "loom": (0.62, 1.32, 0.30),
    "duct": (0.40, 0.55, 0.34),
    "brise": (1.09, 0.40, 0.46),
    "pearl": (0.50, 1.18, 0.30),
}


@dataclass(frozen=True)
class Anchor:
    address: int
    x: float
    y: float
    nx: float
    ny: float

    @property
    def pivot(self):
        return self.x + self.nx * PIVOT, self.y + self.ny * PIVOT

    @property
    def yaw(self):
        return degrees(atan2(self.ny, self.nx))


@dataclass(frozen=True)
class Air:
    """Yawed rectangular prism, measured in world metres."""

    x: float
    y: float
    nx: float
    ny: float
    left: float
    right: float
    width: float
    low: float
    high: float
    shoe: int | None = None

    def xy(self, t, u):
        return self.x + t * self.nx - u * self.ny, self.y + t * self.ny + u * self.nx

    def polygon(self):
        return Polygon(
            (
                self.xy(self.left, -self.width),
                self.xy(self.right, -self.width),
                self.xy(self.right, self.width),
                self.xy(self.left, self.width),
            )
        )

    def volume(self):
        return self.polygon(), self.low, self.high

    def local(self, points):
        """Points from the world frame to a box centred at the origin."""
        x, y = self.xy(0.5 * (self.left + self.right), 0.0)
        basis = np.array(((self.nx, -self.ny, 0.0), (self.ny, self.nx, 0.0), (0.0, 0.0, 1.0)))
        return (points - [x, y, 0.5 * (self.low + self.high)]) @ basis

    @property
    def half(self):
        return np.array((0.5 * (self.right - self.left), self.width, 0.5 * (self.high - self.low)))


def fit(chord):
    """The even body length for a chord between two swivels, in metres."""
    return STEP * floor(chord / STEP + 1.0e-9)


@dataclass(frozen=True)
class Span:
    block: int
    a: Anchor
    b: Anchor
    z: float
    walk: tuple
    style: str

    def axis(self):
        x, y = self.a.pivot
        u, v = self.b.pivot
        d = hypot(x - u, y - v)
        return (x + u) * 0.5, (y + v) * 0.5, (u - x) / d, (v - y) / d, d

    @property
    def centre(self):
        return self.axis()[:2]

    @property
    def chord(self):
        return self.axis()[4]

    @property
    def length(self):
        return fit(self.chord)

    @property
    def boom(self):
        return "sleeve" if self.chord - self.length < 2.0 * (BOOMS["sleeve"] - LAP) else "arm"

    @property
    def model(self):
        return PREFIX + f"{self.style}_{self.length:02d}"

    def boxes(self):
        """The shoulder and rail remain narrow right up to the building."""
        z = self.z
        for foot in (self.a, self.b):
            yield Air(
                foot.x, foot.y, foot.nx, foot.ny, -0.018, 0.311, 0.135, z - 0.116, z + 0.116, foot.address
            )
        x, y, nx, ny, d = self.axis()
        w, drop, rise = SPACE[self.style]
        yield Air(x, y, nx, ny, -d * 0.5 - 0.055, d * 0.5 + 0.055, 0.103, z - 0.118, z + 0.118)
        side = self.length * 0.5 - INSET
        yield Air(x, y, nx, ny, -side, side, w, z - drop, z + rise)

    def volumes(self):
        """List of (shapely polygon, absolute bottom z, absolute top z) for planning."""
        return [box.volume() for box in self.boxes()]

    def poses(self):
        """Original wall poses, free-yaw booms and one shared body."""
        x, y, nx, ny, _ = self.axis()
        yaw = degrees(atan2(ny, nx))
        rows = []

        def name(role):
            return PREFIX + (PLUMBED[role] if self.style == "duct" else role)

        def add(name, x, y, angle):
            turn = (angle + 180.0) % 360.0 - 180.0
            rows.append((name, [round(float(v), 5) for v in (x, y, self.z, turn)]))

        for foot, angle in ((self.a, yaw), (self.b, yaw + 180.0)):
            add(name("foot"), foot.x, foot.y, foot.yaw)
            add(name(self.boom), *foot.pivot, angle)
        add(self.model, x, y, yaw)
        return rows


def ceiling(spans, level):
    """For boroughs.lot.Lot. Heights are relative to that lot's walking datum."""
    return [(lo - level, shape) for bridge in spans for shape, lo, _ in bridge.volumes()]
