"""Placement and light sockets for Meridian's rare public towers.

Right handed site metres. The origin lies under the central concourse,
street to the south (-Y), upper survey datum at Z=6. All bays share the
same public thresholds as CourtCity lot cc41_cove_22.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

FOLDER = "/Game/Art/Modular/MeridianBeacons"
SCHEMA = "meridian_beacons_v1"
MANIFEST = "meridian_beacons.json"
PAVING, ROOT = 0.04, -0.76
DOOR_X = 6.4075
WARM = (1.0, 0.653, 0.297)
ICE = (0.417, 0.801, 1.0)
PEARL = (0.835, 0.949, 1.0)


def _threshold(role, x, y, fx, fy, width):
    return dict(role=role, point=[x, y, PAVING], facing=[fx, fy, 0], width_m=width)


def _route(role, x, y, a, b, width, height):
    return dict(role=role, points=[[x, y, PAVING], [a, b, PAVING]], width_m=width, height_m=height)


@dataclass(frozen=True)
class Tower:
    family: str
    height: float
    floors: int
    pitch: float
    rooms: tuple[str, str]
    lamp_z: float
    colours: tuple[tuple[float, float, float], ...]
    flux: tuple[int, int, int]
    width: int = 22
    depth: int = 14

    @property
    def key(self):
        return "mb43_" + self.family

    @property
    def roof(self):
        return round(6.0 + (self.floors - 1) * self.pitch, 3)

    def lights(self):
        result = []
        for i, (name, x, y, w) in enumerate(
            (("task", -DOOR_X, 1.06, 1.88), ("rack", DOOR_X, 1.06, 1.88), ("cross", 0.0, -0.72, 1.55))
        ):
            result.append(
                dict(
                    id=name,
                    kind="rect",
                    priority=4 if i < 2 else 3,
                    point=[x, y, self.lamp_z],
                    aim=[0.0, 0.0, -1.0],
                    axis=[1.0, 0.0, 0.0],
                    width_m=w,
                    height_m=0.154,
                    lumens=self.flux[i],
                    reach_m=6.89 if i < 2 else 6.45,
                    colour=list(self.colours[i]),
                )
            )
        return result

    def entry(self):
        portals = tuple(zip(self.rooms, (-DOOR_X, DOOR_X)))
        minimum = [-11.0, -7.0, ROOT]
        maximum = [11.0, 7.0, self.height]
        mesh = "SM_" + self.key
        return dict(
            id=self.key,
            path=f"{FOLDER}/{mesh}.{mesh}",
            family=self.family,
            width_m=self.width,
            depth_m=self.depth,
            height_m=self.height,
            floors=self.floors,
            roof_m=self.roof,
            pavement_z_m=PAVING,
            foundation_z_m=ROOT,
            bounds_min=minimum,
            bounds_max=maximum,
            collision_bounds_min=minimum,
            collision_bounds_max=maximum,
            through=True,
            doors=[_threshold(role, x, -3.49, 0, -1, 2.85) for role, x in portals],
            exits=[
                _threshold("arcade", -11.0, -4.98, -1, 0, 1.54),
                _threshold("arcade", 11.0, -4.98, 1, 0, 1.54),
                _threshold("passage", 0.0, 7.0, 0, 1, 3.51),
                _threshold("passage", 0.0, -7.0, 0, -1, 3.51),
                *[_threshold("shop", x, -7.0, 0, -1, 2.85) for _, x in portals],
            ],
            routes=[
                _route("arcade", -11.0, -4.98, 11.0, -4.98, 1.54, 2.64),
                _route("passage", 0.0, -7.0, 0.0, 7.0, 3.51, 3.06),
                *[_route(role, x, -7.0, x, 0.3333, 2.85, 2.42) for role, x in portals],
            ],
            lights=self.lights(),
        )


def lots():
    yield Tower("sound", 62.0, 13, 3.6, ("survey", "gallery"), 4.51, (ICE, PEARL, ICE), (3380, 3140, 2870))
    yield Tower(
        "crucible", 88.0, 17, 4.4, ("foundry", "engineering"), 4.75, (WARM, PEARL, WARM), (4060, 3690, 3390)
    )
    yield Tower(
        "orchard", 74.0, 15, 3.8, ("orchard", "conservatory"), 4.62, (PEARL, WARM, PEARL), (3850, 3370, 2980)
    )


def inventory():
    return dict(schema=SCHEMA, folder=FOLDER, parts=[g.entry() for g in lots()])


def draft(output):
    Path(output).write_text(json.dumps(inventory(), indent=2) + "\n")
