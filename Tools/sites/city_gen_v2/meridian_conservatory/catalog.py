"""Civic garden footprint, pedestrian entries and seat poses.

Right-handed site metres. View from -Y, +X right, +Z up. Every seat point
is on top of its slats, halfway between its knees and backrest. Approach
points are on the ground in front of that seat. Facing is a unit vector.
"""

from __future__ import annotations
from dataclasses import dataclass
import json
from math import cos, radians, sin
from pathlib import Path

FOLDER = "/Game/Art/Modular/Conservatory"
SCHEMA = "meridian_conservatory_v1"
MANIFEST = "meridian_conservatory.json"
PAVING = 0.04
ROOT = -0.76
SEAT = 0.49
HEADROOM = 2.68

# Surveyed lower face of one collector per pair. Site position and aim
# tangent, distance up to the socket, aperture, luminous flux and reach.
DOWNLIGHT = {
    "manta": ((1.03646, 1.439776, 3.213454), (-0.964707, -0.263325, 0.0), 0.322, 0.718, 0.097, 1420, 4.52),
    "tide": ((-1.579679, 1.507772, 3.438594), (0.822836, 0.568278, 0.0), 0.322, 0.762, 0.106, 1550, 4.78),
    "iris": ((0.173528, 2.9448, 3.244439), (0.035497, 0.99937, 0.0), 0.373, 0.92, 0.128, 1870, 5.09),
    "gyre": ((3.028929, 2.493313, 3.668811), (0.999893, 0.014637, 0.0), 0.373, 1.05, 0.124, 2090, 5.88),
    "regatta": ((1.552286, 2.073573, 5.171466), (0.995935, -0.090078, 0.0), 0.433, 1.277, 0.143, 3210, 6.94),
    "aurora": ((3.394854, 0.052563, 3.558864), (0.99995, 0.009951, 0.0), 0.433, 1.186, 0.137, 2330, 6.23),
}


@dataclass(frozen=True)
class Arbor:
    """Local Y points from a sitting guest into the planted island."""

    x: float
    y: float
    yaw: float
    count: int
    radius: float
    offset: float
    pitch: float
    curve: int

    @property
    def span(self):
        return self.pitch * self.count

    def station(self, u, ahead=0.0):
        """Point and normal at signed distance u along the seat midline."""
        theta = u / self.radius
        dx = self.curve * sin(theta)
        dy = -cos(theta)
        x = self.radius * sin(theta) + ahead * dx
        y = self.curve * self.radius * (1.0 + dy) - self.offset + ahead * dy
        return x, y, dx, dy

    def present(self, x, y, z):
        c, s = cos(radians(self.yaw)), sin(radians(self.yaw))
        return [round(a, 5) for a in (c * x - s * y, s * x + c * y, z)]

    def seats(self, group):
        for i in range(self.count):
            x, y, dx, dy = self.station((i - 0.5 * (self.count - 1)) * self.pitch)
            d = self.present(dx, dy, 0.0)
            q = self.present(x, y, SEAT)
            q[0] = round(q[0] + self.x, 5)
            q[1] = round(q[1] + self.y, 5)
            yield dict(
                group=group,
                index=i,
                point=q,
                facing=d,
                approach=[round(q[j] + 0.82 * d[j], 5) for j in (0, 1)] + [PAVING],
            )


# Three sizes of fan seat (convex) and gathering nook (concave).
# Shape, planter and support share an anchor. A second pair can face
# across the walk or serve as seating for the adjoining shopfronts.
ISLANDS = {
    "s": (3, 1.254, 1.254, 0.706, 1),
    "u": (3, 2.04, 0.84, 0.703, -1),
    "m": (4, 1.748, 1.748, 0.742, 1),
    "v": (4, 2.42, 1.19, 0.754, -1),
    "l": (5, 2.046, 2.046, 0.749, 1),
    "w": (5, 2.81, 1.29, 0.745, -1),
}


@dataclass(frozen=True)
class Garden:
    family: str
    width: int
    depth: int
    height: float
    walk: float
    cross: float
    islands: tuple
    warm: bool

    @property
    def id(self):
        return f"pc42_{self.family}_{self.width:02d}"

    @property
    def a(self):
        return self.width * 0.5

    @property
    def b(self):
        return self.depth * 0.5

    @property
    def arbors(self):
        return tuple(Arbor(x, y, yaw, *ISLANDS[key]) for x, y, yaw, key in self.islands)

    @property
    def bounds(self):
        return [[-self.a, -self.b, ROOT], [self.a, self.b, self.height]]

    def lights(self):
        (x, y, z), (u, v, _), _, width, height, flux, reach = DOWNLIGHT[self.family]
        tone = [1.0, 0.653, 0.297] if self.warm else [0.835, 0.949, 1.0]
        for key, s in (("lamp", 1.0), ("cross", -1.0)):
            yield dict(
                id=key,
                kind="rect",
                priority=3,
                point=[s * x, s * y, z],
                aim=[0.0, 0.0, -1.0],
                axis=[s * u, s * v, 0.0],
                width_m=width,
                height_m=height,
                lumens=flux,
                reach_m=reach,
                colour=tone,
            )

    def entry(self):
        exits = []
        routes = []
        for role, p, q, d, width in (
            ("arcade", [-self.a, 0.0, PAVING], [self.a, 0.0, PAVING], [1, 0, 0], self.walk),
            ("passage", [0.0, -self.b, PAVING], [0.0, self.b, PAVING], [0, 1, 0], self.cross),
        ):
            exits.append(dict(role=role, point=p, facing=[-v for v in d], width_m=width))
            exits.append(dict(role=role, point=q, facing=d, width_m=width))
            routes.append(dict(role=role, points=[p, q], width_m=width, height_m=HEADROOM))
        return dict(
            id=self.id,
            path=f"{FOLDER}/SM_{self.id}.SM_{self.id}",
            family=self.family,
            width_m=self.width,
            depth_m=self.depth,
            height_m=self.height,
            floors=1,
            roof_m=self.height,
            pavement_z_m=PAVING,
            foundation_z_m=ROOT,
            bounds_min=self.bounds[0],
            bounds_max=self.bounds[1],
            collision_bounds_min=self.bounds[0],
            collision_bounds_max=self.bounds[1],
            through=True,
            doors=[],
            exits=exits,
            routes=routes,
            seats=[s for g, a in enumerate(self.arbors) for s in a.seats(g)],
            lights=list(self.lights()),
        )


def gardens():
    yield Garden("manta", 8, 8, 4.78, 2.0, 2.0, ((2.64, 2.64, -45, "s"), (-2.64, -2.64, 135, "s")), False)
    yield Garden("tide", 8, 8, 5.06, 2.0, 2.0, ((2.65, -2.65, -135, "u"), (-2.65, 2.65, 45, "u")), True)
    yield Garden(
        "iris",
        14,
        14,
        6.95,
        3.1,
        3.1,
        ((4.19, 4.19, -45, "m"), (-4.19, 4.19, 45, "m"), (-4.19, -4.19, 135, "m"), (4.19, -4.19, -135, "m")),
        True,
    )
    yield Garden(
        "gyre",
        14,
        14,
        7.28,
        3.1,
        3.1,
        ((4.28, 4.08, -23, "v"), (-4.08, 4.28, 67, "v"), (-4.28, -4.08, 157, "v"), (4.08, -4.28, 247, "v")),
        False,
    )
    yield Garden(
        "regatta",
        22,
        16,
        8.72,
        4.0,
        5.0,
        ((6.91, 4.77, -34, "w"), (-6.91, 4.77, 34, "w"), (-6.91, -4.77, 146, "w"), (6.91, -4.77, -146, "w")),
        False,
    )
    yield Garden(
        "aurora",
        22,
        16,
        9.32,
        4.0,
        5.0,
        ((6.39, 4.86, -63, "l"), (-6.39, 4.86, 63, "l"), (-6.39, -4.86, 117, "l"), (6.39, -4.86, -117, "l")),
        True,
    )


def inventory():
    return dict(schema=SCHEMA, folder=FOLDER, parts=[g.entry() for g in gardens()])


def draft(output):
    Path(output).write_text(json.dumps(inventory(), indent=2) + "\n")
