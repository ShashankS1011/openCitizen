"""Perimeter houses with a turning public route and a counter branch.

The -Y and +X elevations are public, the +Y and -X walls join the next lots.
All rotations take place about the centre of the exact square floor.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

FOLDER = "/Game/Art/Modular/MeridianCorners"
SCHEMA = "meridian_corners_v1"
MANIFEST = "meridian_corners.json"
ROOT = -0.76
PAVING = 0.04

HARBOR = "maritime_harbor"
HILL = "hillside_oldtown"
CIVIC = "capitol_civic"
HOME = "midtown_residential"
PORT = "grand_starport"
WORKS = "east_foundry"
NIGHT = "neon_underworld"

PEARL = (0.826, 0.944, 1.0)
JADE = (0.251, 0.926, 0.817)
ICE = (0.241, 0.601, 1.0)
GOLD = (1.0, 0.477, 0.194)
SILK = (1.0, 0.744, 0.374)


@dataclass(frozen=True)
class Corner:
    family: str
    service: str
    width: int
    height: float
    levels: tuple[float, ...]
    districts: tuple[str, ...]
    lamps: tuple[tuple[float, float, float], ...]

    @property
    def key(self):
        return "cr48_" + self.family

    @property
    def a(self):
        return 0.5 * self.width

    @property
    def b(self):
        return self.a

    @property
    def landing(self):
        return self.levels[0]

    @property
    def small(self):
        return self.width == 6

    @property
    def door(self):
        return 1.9 if self.small else 2.4

    @property
    def wall(self):
        return round(self.a - 0.317, 3)

    @property
    def stop(self):
        return (-1.493, 0.201) if self.small else (-2.461, 1.127)

    def lights(self):
        # First lamp faces the counter across the branch, second and third
        # illuminate the real approach to each end of the corner walk.
        z = round(self.landing - 0.674, 3)
        if self.small:
            fixtures = [
                (-1.418, 0.344, 1.238, 1440),
                (0.197, -1.574, 1.163, 1160),
                (1.573, 0.227, 1.048, 1240),
            ]
        else:
            fixtures = [
                (-2.255, 1.264, 2.062, 2570),
                (0.139, -2.984, 1.691, 1890),
                (3.043, 0.113, 1.813, 1940),
            ]
        return [
            dict(
                id=name,
                priority=4 if name != "cross" else 3,
                kind="rect",
                point=[x, y, z],
                aim=[0.0, 0.0, -1.0],
                axis=[0.0, 1.0, 0.0] if name == "cross" else [1.0, 0.0, 0.0],
                width_m=w,
                height_m=0.186,
                lumens=flux,
                reach_m=round(z + 2.08, 3),
                colour=list(rgb),
            )
            for name, (x, y, w, flux), rgb in zip(
                ("task", "rack", "cross"), fixtures, self.lamps, strict=True
            )
        ]

    def entry(self):
        def door(role, dist, turn):
            return dict(
                role=role,
                point=[dist, 0.0, 0.04] if turn else [0.0, -dist, 0.04],
                facing=[1.0, 0.0, 0.0] if turn else [0.0, -1.0, 0.0],
                width_m=self.door,
            )

        def route(role, points, w, h):
            return dict(role=role, points=[[x, y, PAVING] for x, y in points], width_m=w, height_m=h)

        x, y = self.stop
        a = round(self.a - 0.041, 3)
        first = [(0.0, -a), (0.0, 0.0)]
        routes = [
            route("corner", first + [(a, 0.0)], 1.72 if self.small else 2.1, 2.26),
            route(self.service, first + [(x, 0.0), (x, y)], 0.856, 1.93),
        ]
        lo = [-self.a, -self.a, ROOT]
        hi = [self.a, self.a, self.height]
        mesh = f"SM_{self.key}"
        return dict(
            id=self.key,
            path=f"{FOLDER}/{mesh}.{mesh}",
            family=self.family,
            districts=list(self.districts),
            width_m=self.width,
            depth_m=self.width,
            height_m=self.height,
            floors=len(self.levels),
            roof_m=self.levels[-1],
            pavement_z_m=PAVING,
            foundation_z_m=ROOT,
            bounds_min=lo,
            bounds_max=hi,
            collision_bounds_min=lo,
            collision_bounds_max=hi,
            through=True,
            doors=[door(self.service, self.wall, j) for j in (False, True)],
            exits=[door("shop", self.a, j) for j in (False, True)],
            routes=routes,
            lights=self.lights(),
        )


def lots():
    yield Corner(
        "optician", "optics", 6, 11.75, (3.804, 6.739, 9.688), (NIGHT, WORKS, PORT, HOME), (PEARL, ICE, JADE)
    )
    yield Corner(
        "tea",
        "teahouse",
        6,
        14.5,
        (3.917, 6.93, 9.886, 12.643),
        (HOME, HILL, NIGHT, HARBOR),
        (SILK, GOLD, SILK),
    )
    yield Corner(
        "observatory",
        "sky charts",
        10,
        20.8,
        (4.46, 7.962, 11.214, 14.497, 17.613),
        (CIVIC, PORT, HOME, HILL),
        (PEARL, SILK, PEARL),
    )
    yield Corner(
        "sailhouse",
        "sails",
        10,
        17.6,
        (4.286, 7.519, 10.824, 14.112),
        (HARBOR, WORKS, PORT, HILL),
        (PEARL, GOLD, ICE),
    )


def inventory():
    return dict(schema=SCHEMA, folder=FOLDER, parts=[g.entry() for g in lots()])


def draft(path):
    Path(path).write_text(json.dumps(inventory(), indent=2) + "\n")
