"""Meridian's second line of civic buildings.

All dimensions are site metres. The pivot is in the centre of the lot at
street grade. Walk in from -Y, with +X to your right. The reservations
include all sun shades, upper walkways, parapets and roof plant.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


FOLDER = "/Game/Art/Modular/CourtCity"
MANIFEST = "court_city.json"
SCHEMA = "meridian_court_city_v1"
NAMES = ("cove", "forge", "crest")
# Frontage, depth, storeys, and the families open through to the rear.
LOTS = (
    (10, 8, (5, 6, 7), ("forge",)),
    (16, 10, (8, 9, 6), ("cove", "crest")),
    (20, 8, (6, 5, 8), ("forge", "crest")),
    (22, 14, (9, 7, 11), ("cove", "forge")),
    (28, 18, (12, 11, 9), ("cove", "crest")),
    (32, 22, (11, 13, 14), ("forge", "crest")),
    (8, 6, (6, 5, 7), ()),
    (14, 6, (7, 5, 6), ("cove", "forge")),
)
COURT_FAMILIES = ("keel", "loom", "delta")
SLIMS = (
    (8, 6, (5, 7, 6), ()),
    (10, 8, (7, 8, 5), ("keel", "delta")),
    (14, 6, (5, 6, 8), ("loom",)),
)
WORKSHOPS = ("hall", "works", "yard")
LOW = (
    (8, 6, (4, 3, 3), ()),
    (14, 6, (3, 4, 4), ("hall", "yard")),
)
PAVING = 0.04
ROOT = -0.76
SOFFIT = 4.916
PIANO = 5.52


@dataclass(frozen=True)
class Lot:
    ordinal: int
    width: int
    depth: int
    family: str
    floors: int
    through: bool

    @property
    def id(self):
        return f"cc41_{self.family}_{self.width:02d}"

    @property
    def path(self):
        obj = "SM_" + self.id
        return f"{FOLDER}/{obj}.{obj}"

    @property
    def a(self):
        return self.width * 0.5

    @property
    def b(self):
        return self.depth * 0.5

    @property
    def secondary(self):
        return self.family in COURT_FAMILIES

    @property
    def low(self):
        return self.family in WORKSHOPS

    @property
    def design(self):
        if self.low:
            return NAMES[WORKSHOPS.index(self.family)]
        return NAMES[COURT_FAMILIES.index(self.family)] if self.secondary else self.family

    @property
    def pitch(self):
        return {
            "cove": 3.52,
            "forge": 3.81,
            "crest": 3.61,
            "keel": 3.41,
            "loom": 3.56,
            "delta": 3.82,
            "hall": 3.46,
            "works": 3.874,
            "yard": 3.639,
        }[self.family]

    @property
    def roof(self):
        return round(PIANO + (self.floors - 1) * self.pitch, 3)

    @property
    def height(self):
        if self.low:
            return round(self.roof + {"hall": 1.964, "works": 2.56, "yard": 2.128}[self.family], 3)
        cap = {"cove": 3.86, "forge": 5.66, "crest": 4.89, "keel": 4.28, "loom": 4.18, "delta": 4.09}[
            self.family
        ]
        return round(self.roof + cap + min(3.6, 0.163 * (self.width - 10)), 3)

    @property
    def bounds(self):
        return [[-self.a, -self.b, ROOT], [self.a, self.b, self.height]]

    @property
    def porch(self):
        return 2.97 if self.depth == 6 else 3.14 if self.depth == 8 else 3.51 if self.depth <= 14 else 3.95

    @property
    def sidewalk(self):
        return round(-self.b + 0.5 * (self.porch + 0.53), 4)

    @property
    def wall_y(self):
        return round(-self.b + self.porch, 4)

    @property
    def cross(self):
        """Width between the two party walls, before the service trim."""
        if not self.through:
            return 0.0
        return 3.12 if self.width <= 10 else 3.83 if self.width <= 20 else 4.43 if self.width <= 22 else 5.66

    @property
    def retail_width(self):
        return round(self.a - 0.4 - max(0.12, 0.5 * self.cross), 4)

    @property
    def centre(self):
        return round(self.a - 0.4 - 0.5 * self.retail_width, 4)

    @property
    def rooms(self):
        if (
            self.width >= 20
            or self.family == "cove"
            and self.width >= 10
            or self.width == 14
            or self.family == "keel"
            and self.width == 8
        ):
            return (-1, 1)
        if self.low:
            return (-1,) if self.family == "hall" else (1,)
        if self.secondary:
            return (1,) if self.family == "loom" else (-1,)
        return (-1,) if self.ordinal % 2 else (1,)

    @property
    def retail_depth(self):
        if self.depth == 6:
            return 2.69
        return round(min(7.34, self.depth - self.porch - 1.19, 3.48 + self.retail_width * 0.414), 4)

    @property
    def customer_stop(self):
        """A clear approach to the service ledge, measured from the door.

        Reserve the final 450 mm for the visitor's body. Shallow studios
        move the counter back under the service flue to keep that margin.
        """
        return 1.3035 if self.depth == 6 else self.retail_depth * 0.55

    @property
    def aperture(self):
        return round(min(3.16, max(1.71, self.retail_width * 0.47)), 4)

    @property
    def stations(self):
        return {
            "cove": ("gallery", "conservatory"),
            "forge": ("optician", "workshop"),
            "crest": ("lounge", "tea"),
            "keel": ("tea", "gallery"),
            "loom": ("workshop", "draper"),
            "delta": ("conservatory", "lounge"),
            "hall": ("gallery", "tea"),
            "works": ("optician", "workshop"),
            "yard": ("workshop", "lounge"),
        }[self.family]

    @property
    def door_x(self):
        return tuple(side * self.centre for side in self.rooms)

    def entry(self):
        doors = []
        routes = []

        def route(role, points, width, clearance=2.64):
            routes.append(
                dict(
                    role=role,
                    points=[[round(x, 4), round(y, 4), PAVING] for x, y in points],
                    width_m=round(width, 4),
                    height_m=clearance,
                )
            )

        def gate(role, x, y, width, facing):
            return dict(role=role, point=[x, y, PAVING], facing=facing, width_m=round(width, 4))

        route("arcade", [(-self.a, self.sidewalk), (self.a, self.sidewalk)], 1.54)
        exits = [
            gate("arcade", -self.a, self.sidewalk, 1.54, [-1, 0, 0]),
            gate("arcade", self.a, self.sidewalk, 1.54, [1, 0, 0]),
        ]
        if self.through:
            route("passage", [(0.0, -self.b), (0.0, self.b)], self.cross - 0.92, 3.06)
            exits.extend(
                [
                    gate("passage", 0.0, self.b, self.cross - 0.92, [0, 1, 0]),
                    gate("passage", 0.0, -self.b, self.cross - 0.92, [0, -1, 0]),
                ]
            )
        for s, x in zip(self.rooms, self.door_x):
            width = round(self.aperture - 0.31, 4)
            role = self.stations[0 if s < 0 else 1]
            door = gate(role, x, self.wall_y, width, [0, -1, 0])
            doors.append(door)
            route(role, [(x, -self.b), (x, self.wall_y + self.customer_stop)], width, 2.42)
            exits.append(gate("shop", x, -self.b, width, [0, -1, 0]))
        return dict(
            id=self.id,
            path=self.path,
            family=self.family,
            width_m=self.width,
            depth_m=self.depth,
            height_m=self.height,
            floors=self.floors,
            roof_m=self.roof,
            pavement_z_m=PAVING,
            foundation_z_m=ROOT,
            bounds_min=self.bounds[0],
            bounds_max=self.bounds[1],
            collision_bounds_min=self.bounds[0],
            collision_bounds_max=self.bounds[1],
            through=self.through,
            doors=doors,
            exits=exits,
            routes=routes,
        )


def lots():
    for index, (width, depth, levels, open_to_rear) in enumerate(LOTS + SLIMS + LOW):
        names = (
            NAMES if index < len(LOTS) else COURT_FAMILIES if index < len(LOTS) + len(SLIMS) else WORKSHOPS
        )
        for j, (kind, count) in enumerate(zip(names, levels, strict=True)):
            yield Lot(3 * index + j, width, depth, kind, count, kind in open_to_rear)


def inventory():
    return dict(schema=SCHEMA, folder=FOLDER, parts=[lot.entry() for lot in lots()])


def draft(output):
    Path(output).write_text(json.dumps(inventory(), indent=2) + "\n")
