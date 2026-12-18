"""Panel locations shared with the authored lamp geometry and the city pool."""

from __future__ import annotations

import math
from dataclasses import dataclass

WARM = (1.0, 0.627, 0.31)
AMBER = (1.0, 0.514, 0.264)
RAIN = (0.453, 0.872, 1.0)
DUSK = (0.849, 0.914, 1.0)
LEAF = (0.553, 1.0, 0.85)


@dataclass(frozen=True)
class Panel:
    name: str
    priority: int
    x: float
    y: float
    z: float
    width: float
    height: float
    tilt: float
    colour: tuple[float, float, float]
    power: int
    radius: float

    def entry(self, room):
        u = math.radians(self.tilt)
        return dict(
            id=self.name,
            kind="rect",
            priority=self.priority,
            point=[round(self.x * room.sx, 6), round(self.y * room.sy, 6), self.z],
            axis=[room.sx, 0, 0],
            aim=[0.0, round(room.sy * math.sin(u), 6), round(-math.cos(u), 6)],
            width_m=self.width,
            height_m=self.height,
            colour=list(self.colour),
            lumens=self.power,
            reach_m=self.radius,
        )


def fixtures(hall, i):
    room = hall.rooms[i]
    hr = hall.aviary
    task = (LEAF, WARM, DUSK, RAIN)[i] if hr else (WARM, WARM, AMBER, DUSK)[i]
    passage = (DUSK, LEAF, WARM, DUSK)[i] if hr else (WARM, DUSK, AMBER, WARM)[i]
    x = 0.5 * (room.start + room.end)
    # Each of the four rooms has its own broad working light.
    yield Panel(
        ("task", "counter", "bench", "serving")[i],
        4,
        x,
        room.lane + 0.055,
        3.624 if hr else 3.286,
        1.474 if hr else 1.201,
        0.203,
        13.0,
        task,
        2015 if hr else 1715,
        4.807 if hr else 4.143,
    )
    # A light under each split bearing brings definition to the inner avenue.
    yield Panel(
        ("lintel", "gate", "cross", "plenum")[i],
        3,
        3.051 if hr else 2.843,
        2.243,
        4.276 if hr else 3.874,
        0.88,
        0.152,
        -21.0,
        passage,
        2179 if hr else 1936,
        5.677 if hr else 5.229,
    )


def lights(hall):
    return [p.entry(r) for i, r in enumerate(hall.rooms) for p in fixtures(hall, i)]
