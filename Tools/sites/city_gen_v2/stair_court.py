"""Foundry stair courts in Meridian NEXT.

Generate just the two paired modules. The site owns the continuous road
beneath the bridge, so these models contain only the side floors. All
coordinates and reservations are expressed in metres, in the lot frame.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from .stair_court_lights import lights


DEST = Path(__file__).resolve().parents[3] / "SourceAssets/generated/loc_kit/meridian_stair_court"
FOLDER = "/Game/Art/Modular/StairCourt"
MANIFEST = "stair_court.json"
SCHEMA = "meridian_stair_court_v1"

# Exterior bounds and interfaces shared with the placement generator.
X = 9.0
Y = 4.6
ROAD = 1.9
COURT = 0.04
ROOT = -0.76
CENTRE = 3.20
LOW = -7.40
HIGH = -1.15
APPROACH = -8.19
RISES = 25
PITCH = (HIGH - LOW) / RISES
GATE = 3.18
LOWER = 2.975
ROOM = 3.037
UPPER = 1.317
UNDER = 3.14


def xyz(x, y, z):
    return [round(x, 5), round(y, 5), round(z, 5)]


def portal(role, point, width, normal):
    return dict(role=role, point=point, facing=normal, width_m=width)


def route(role, points, width, head=2.36):
    return dict(role=role, points=points, width_m=width, height_m=head)


@dataclass(frozen=True)
class Court:
    family: str
    height: float
    roof: float
    bridge: float
    west: int
    services: tuple[tuple[str, str], tuple[str, str]]

    @property
    def bath(self):
        return self.family == "bath"

    @property
    def id(self):
        return "sc42_" + self.family

    @property
    def path(self):
        name = "SM_" + self.id
        return f"{FOLDER}/{name}.{name}"

    @property
    def rise(self):
        return (self.bridge - COURT) / RISES

    def ramp(self, x):
        return COURT + self.rise * min(RISES, max(0.0, (x - LOW) / PITCH))

    def local(self, side, x, y, z):
        """Each branch uses local +X uphill, +Y into the building."""
        return xyz(side * x, side * self.west * y, z)

    def climb(self, side):
        def at(x, y, z):
            return self.local(side, x, y, z)

        # Include both changes of grade and intermediate QA bearings.
        points = [at(APPROACH, 0.0, COURT), at(APPROACH, ROAD, COURT), at(APPROACH, CENTRE, COURT)]
        for i in range(0, RISES + 1, 5):
            u = LOW + PITCH * i
            points.append(at(u, CENTRE, self.ramp(u)))
        points.append(at(0.0, CENTRE, self.bridge))
        return points

    def records(self):
        a = self.climb(1)
        b = self.climb(-1)
        horizontal = [xyz(-X, 0.0, COURT), xyz(X, 0.0, COURT)]
        middle = [
            self.local(1, 0.0, ROAD, self.bridge),
            xyz(0.0, 0.0, self.bridge),
            self.local(-1, 0.0, ROAD, self.bridge),
        ]
        crossing = [horizontal[0], *a, *middle, *b[::-1], horizontal[1]]
        routes = [route("alley", horizontal, 2.0 * ROAD, UNDER - COURT), route("stairs", crossing, 1.2)]
        doors = []
        exits = [portal("alley", v, 2.0 * ROAD, [s, 0, 0]) for v, s in zip(horizontal, (-1, 1))]
        stairs = []
        for sign, names in zip((1, -1), self.services):

            def at(x, y, z):
                return self.local(sign, x, y, z)

            facing = [0, -sign * self.west, 0]
            doors.append(portal(names[0], at(GATE, ROAD, COURT), 1.679, facing))
            doors.append(portal(names[1], at(UPPER, ROOM, self.bridge), 1.404, [-sign, 0, 0]))
            stairs.append(
                dict(
                    side="west" if sign > 0 else "east",
                    threshold=portal("stair", at(APPROACH, ROAD, COURT), 1.217, facing),
                    base=at(LOW, CENTRE, COURT),
                    top=at(HIGH, CENTRE, self.bridge),
                    clear_width_m=1.65,
                    treads=RISES - 1,
                    risers=RISES,
                    rise_m=round(self.rise, 6),
                    going_m=PITCH,
                    centreline=[at(LOW + PITCH * i, CENTRE, COURT + self.rise * i) for i in range(RISES + 1)],
                )
            )
            routes.append(
                route(
                    names[0],
                    [
                        at(GATE, 0.0, COURT),
                        at(GATE, ROAD, COURT),
                        at(GATE, LOWER, COURT),
                        at(4.769, LOWER, COURT),
                        at(6.501, LOWER, COURT),
                    ],
                    1.1,
                )
            )
            routes.append(
                route(
                    names[1],
                    [
                        at(0.0, CENTRE, self.bridge),
                        at(0.0, ROOM, self.bridge),
                        at(UPPER, ROOM, self.bridge),
                        at(3.181, ROOM, self.bridge),
                        at(5.36, ROOM, self.bridge),
                        at(6.571, ROOM, self.bridge),
                    ],
                    1.1,
                )
            )
        return doors, exits, routes, stairs

    def entry(self):
        doors, exits, routes, stairs = self.records()
        return dict(
            id=self.id,
            path=self.path,
            family=self.family,
            width_m=X * 2.0,
            depth_m=Y * 2.0,
            height_m=self.height,
            floors=4,
            roof_m=self.roof,
            pavement_z_m=COURT,
            foundation_z_m=ROOT,
            bounds_min=[-X, -Y, ROOT],
            bounds_max=[X, Y, self.height],
            collision_bounds_min=[-X, -Y, ROOT],
            collision_bounds_max=[X, Y, self.height],
            through=True,
            doors=doors,
            exits=exits,
            routes=routes,
            stairs=stairs,
            lights=lights(self),
            bridge_z_m=self.bridge,
            clear_under_bridge_m=round(UNDER - COURT, 3),
            paving_by_site=[[-X, -ROAD, COURT], [X, ROAD, COURT]],
        )


COURTS = (
    Court("works", 17.84, 14.762, 4.115, -1, (("toolroom", "dynamo"), ("galley", "inspection"))),
    Court("bath", 15.62, 13.66, 3.94, 1, (("stillroom", "winter_tea"), ("apothecary", "lantern_loggia"))),
)


def inventory():
    return dict(schema=SCHEMA, folder=FOLDER, parts=[c.entry() for c in COURTS])


def model(court):
    from . import stair_court_rig as rig, stair_court_walk as walk
    from . import stair_court_walls as walls, stair_court_rooms as rooms

    p = rig.start(court)
    walk.build(p, court)
    for side in (1, -1):
        q = rig.flank(p, court, side)
        walls.build(q, court, side)
        rooms.build(q, court, side)
    walls.crossings(p, court)
    return p


def compile_kit(directory=DEST):
    from . import stair_court_rig as rig
    import numpy as np
    from .chunk_mesh import _GLB
    from .civic.finish import dressed
    from .windward.panes import glazing

    out = Path(directory)
    out.mkdir(exist_ok=True, parents=True)
    manifest = inventory()
    for court, item in zip(COURTS, manifest["parts"], strict=True):
        p = model(court)
        visible, hull = rig.batches(p)
        art = _GLB(court.id)
        for slot, t in visible.items():
            dressed(art, t, p.mesh.materials[slot])
        glazing(art, p.mesh.bays)
        proxy = _GLB(court.id + "_c")
        proxy.primitive(hull, None)
        for mesh in (np.concatenate(list(visible.values())), hull):
            got = [mesh.min(axis=(0, 1)), mesh.max(axis=(0, 1))]
            if not np.allclose(got, [item["bounds_min"], item["bounds_max"]], rtol=0.0, atol=1.0e-5):
                raise ValueError(f"{court.id} outside its approved lot {got}")
        stamp = sha256()
        for obj, suffix in ((art, ""), (proxy, "_c")):
            path = out / (court.id + suffix + ".glb")
            obj.write(path)
            stamp.update(path.read_bytes())
        slots = [s["name"] for s in art.doc["materials"]]
        if len(slots) != len(set(slots)):
            raise ValueError(f"Duplicate sections in {court.id}")
        bays = len(p.mesh.bays)
        item.update(
            materials=slots,
            bays=bays,
            glass=False,
            moving=False,
            triangles=sum(map(len, visible.values())) + 2 * bays,
            collision_triangles=len(hull),
            signature=stamp.hexdigest(),
        )
    (out / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group()
    dest.add_argument("--out", type=Path, default=DEST)
    dest.add_argument("--inventory", type=Path)
    args = parser.parse_args()
    if args.inventory:
        args.inventory.write_text(json.dumps(inventory(), indent=2) + "\n")
        return
    for item in compile_kit(args.out)["parts"]:
        print(item["id"], item["triangles"], "visible", item["collision_triangles"], "collision")


if __name__ == "__main__":
    main()
