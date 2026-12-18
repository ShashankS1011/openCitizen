"""Local coordinate contract of the Weather Exchange halls.

Each pivot is at the centre of the public floor at lot grade. +Z is
uphill, −Y the main frontage. Coordinates are unscaled site metres.
Both halls supply their own floor. Do not duplicate the road on top.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

FOLDER = "/Game/Art/Modular/Exchange44"
MANIFEST = "exchange44.json"
SCHEMA = "meridian_exchange44_v1"
ROOT = -0.76
PAVING = 0.04
AVENUE = 3.60
HEAD = 3.55
ROOM_HEAD = 2.68


def package(key):
    name = "SM_" + key
    return f"{FOLDER}/{name}.{name}"


def floor_point(x, y):
    return [round(x, 5), round(y, 5), PAVING]


def way(role, p, facing, width):
    return dict(role=role, point=p, facing=facing, width_m=width)


def route(role, points, width, height):
    return dict(role=role, points=points, width_m=width, height_m=height)


@dataclass(frozen=True)
class Room:
    name: str
    sx: int
    sy: int
    start: float
    end: float
    lane: float
    width: float
    exit: str

    def point(self, x, y):
        return floor_point(x * self.sx, y * self.sy)

    def entry(self, hall):
        a, b = self.start, self.end
        f = self.lane
        w = self.width
        inward = [0, -self.sy, 0]
        gate = way(self.name, self.point(a, 1.8), inward, w)
        points = [
            self.point(a, 0.0),
            gate["point"],
            self.point(a, f),
            self.point(0.5 * (a + b), f),
            self.point(b, f),
        ]
        if self.exit == "side":
            exit = way(self.name, self.point(hall.a, f), [self.sx, 0, 0], w)
            points.append(exit["point"])
        elif self.exit == "back":
            exit = way(self.name, self.point(b, hall.b), [0, self.sy, 0], w)
            points.append(exit["point"])
        else:
            exit = way(self.name, self.point(b, 1.8), inward, w)
            points.extend([exit["point"], self.point(b, 0.0)])
        return gate, exit, route(self.name, points, w, ROOM_HEAD)


@dataclass(frozen=True)
class Hall:
    name: str
    width: float
    depth: float
    height: float
    rooms: tuple[Room, ...]

    @property
    def aviary(self):
        return self.name == "aviary"

    @property
    def id(self):
        return "ex44_" + self.name

    @property
    def a(self):
        return self.width * 0.5

    @property
    def b(self):
        return self.depth * 0.5

    @property
    def plates(self):
        return [self.id + "_glass"] if self.aviary else []

    @property
    def lower(self):
        return [-self.a, -self.b, ROOT]

    @property
    def upper(self):
        return [self.a, self.b, self.height]

    def entry(self):
        from .light import lights

        exits = []
        doors = []
        routes = []
        for axis, reach in (("east_west", self.a), ("south_north", self.b)):
            ends = []
            for sign in (-1, 1):
                dx = sign if axis == "east_west" else 0
                dy = sign if axis == "south_north" else 0
                ends.append(way(axis, floor_point(reach * dx, reach * dy), [dx, dy, 0], AVENUE))
            exits.extend(ends)
            routes.append(
                route(axis, [ends[0]["point"], floor_point(0.0, 0.0), ends[1]["point"]], AVENUE, HEAD)
            )
        for room in self.rooms:
            first, second, path = room.entry(self)
            doors.extend([first, second])
            routes.append(path)
        return dict(
            id=self.id,
            path=package(self.id),
            family=self.name,
            width_m=self.width,
            depth_m=self.depth,
            height_m=self.height,
            bounds_min=self.lower,
            bounds_max=self.upper,
            collision_bounds_min=self.lower,
            collision_bounds_max=self.upper,
            pavement_z_m=PAVING,
            foundation_z_m=ROOT,
            floors=1,
            through=True,
            doors=doors,
            exits=exits,
            routes=routes,
            companions=self.plates,
            lights=lights(self),
        )


HALLS = (
    Hall(
        "ferment",
        24.0,
        14.0,
        8.6,
        (
            Room("orchard", -1, -1, 4.834, 9.217, 3.592, 1.68, "side"),
            Room("tasting", 1, -1, 4.777, 9.552, 3.546, 1.64, "return"),
            Room("mash", -1, 1, 4.934, 9.593, 3.457, 1.52, "return"),
            Room("brine", 1, 1, 4.892, 8.982, 3.71, 1.61, "back"),
        ),
    ),
    Hall(
        "aviary",
        32.0,
        18.0,
        11.5,
        (
            Room("foil", -1, -1, 5.339, 12.081, 4.845, 1.73, "side"),
            Room("nectar", 1, -1, 4.951, 12.789, 4.374, 1.8, "return"),
            Room("sunthread", -1, 1, 4.855, 12.76, 4.917, 1.79, "return"),
            Room("tidebow", 1, 1, 4.938, 11.879, 4.267, 1.66, "back"),
        ),
    ),
)


def inventory():
    return dict(schema=SCHEMA, folder=FOLDER, parts=[hall.entry() for hall in HALLS])


@dataclass(frozen=True)
class Threshold:
    """Street door in hall drawing coordinates, with unit outward normal."""

    role: str
    x: float
    y: float
    dx: int
    dy: int
    width: float

    def outside(self, distance=1.08):
        return self.x + distance * self.dx, self.y + distance * self.dy

    def apron(self, distance=2.26, margin=0.0):
        """Bounds for axis.box(*t.apron()), width optional extra on each jamb."""
        if distance <= 0.0 or margin < 0.0:
            raise ValueError("Invalid entrance clearance")
        x, y = self.outside(distance)
        w = self.width * 0.5 + margin
        u, v = abs(self.dy) * w, abs(self.dx) * w
        return min(x, self.x) - u, min(y, self.y) - v, max(x, self.x) + u, max(y, self.y) + v


@lru_cache(maxsize=len(HALLS))
def thresholds(key):
    """All six street entrances, including the two independent shop approaches."""
    hall = next((item for item in HALLS if item.id == key), None)
    if hall is None:
        raise KeyError(key)
    plan = hall.entry()
    result = []
    for item in (*plan["exits"], *plan["doors"]):
        x, y, _ = item["point"]
        if abs(x) == hall.a or abs(y) == hall.b:
            result.append(Threshold(item["role"], x, y, *item["facing"][:2], item["width_m"]))
    return tuple(result)
