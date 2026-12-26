"""Continuous street, two open stairs and the public circuit above the shops."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from math import cos, radians, sin

from ... import vendors
from .. import leases
from . import plan as p

SEAT_X = 7.18
SEAT_Y = 14.26
SEAT_H = 0.495
SEAT_TURN = 11.52
BENCH = (-1.07, 1.07)


@dataclass(frozen=True)
class Lobby(leases.Lobby):
    @property
    def section(self):
        return p.FAMILIES[self.key]

    def tenants(self):
        return list(p.tenants(self.section, self.address, self.district))

    def light(self):
        from . import lightwork

        choice = lightwork.style(self)
        return ("ub49_lantern_bay_" + self.section.name + "_" + choice, choice)

    def placements(self):
        yield [self.light()[0], list(self.pose)]
        for lease in self.tenants():
            x, y, z, yaw = lease.origin
            pose = [*self.xyz(x, y, z), (yaw + self.pose[3]) % 360.0]
            yield [lease.name, pose]
            if lease.name == "nl41_optic":
                yield [lease.name + "_glass", list(pose)]

    def portals(self):
        s = self.section
        # In the wide halls a raised public garden can nearly touch the
        # outer sill. Keep the shared turning node a full metre inside.
        inset = 1.16 if s.wide else 0.68
        return [(s.ox + a * (s.width - inset), 0.0) for a in (-1.0, 1.0)] + [
            (s.ox, b * (s.depth - inset)) for b in (-1.0, 1.0)
        ]


def branches(lobby):
    s = lobby.section
    tag = f"arcade {lobby.address}"
    result = dict(
        bid=lobby.bid,
        placements=list(lobby.placements()),
        walks=[],
        labels=[],
        counters=[],
        activity=[],
    )

    def make(group, world, title):
        idx = len(result["walks"])
        result["walks"].append([lobby.bid, group, *(c for xyz in world for c in xyz)])
        result["labels"].append(title)
        return idx

    def route(*points, title=tag):
        return make(15, [lobby.xyz(*xyz) for xyz in points], title)

    # Every real door has its own customer approach and the short final reach
    # into the counter. The probe is never used as a walkable destination.
    doors = defaultdict(list)
    for j, lease in enumerate(lobby.tenants()):
        join, public, probe, slots, xy = leases._room(lobby, lease)
        name = lease.name
        i = make(14, public, f"{lobby.address}.{j} {name} booth")
        counter = make(4, probe, name + " at counter")
        result["counters"].append([counter, name])
        identifier = f"arcade/{lobby.address}/{j}"
        result["activity"].append(
            vendors._place(lobby, identifier, "counter", name, xy, i, slots)
        )
        doors[lease.spine, lease.outer].append(join)

    # Feed each bank from the same four branches on the longitudinal walk.
    # The outer islands share the aisle used by the nearest of the two banks.
    ox = s.ox
    lines = {}
    for island in p.islands(s):
        for face in (False, True):
            branch = lines.setdefault((island.side, island.end, face), [])
            branch.extend(doors[island.index, face])
    for (side, end, face), line in sorted(lines.items()):
        y = end * (17.08 if face else 2.22)
        order = sorted(line, key=lambda xy: side * (xy[0] - ox))
        if s.wide and not face and side * end == s.turn:
            # Thread the public aisle past the bottom of the moving crowd
            # at the stair before continuing to the second bank of shops.
            for i, d in enumerate(order):
                if side * (d[0] - ox) > p.RISE_X:
                    order[i:i] = [
                        (ox + side * t, end * 1.228) for t in (13.49, p.RISE_X, 18.42)
                    ]
                    break
        route((ox, y), *order)
    left, right, near, far = lobby.portals()
    route(left, (ox - p.RISE_X, 0.0), (ox, 0.0), (ox + p.RISE_X, 0.0), right)
    route(near, *[(ox, u) for u in (-17.08, -2.22, 0.0, 2.22, 17.08)], far)

    def up(a, b):
        return (ox + a, b, p.DECK)

    for side in (-1.0, 1.0):
        end = side * s.turn
        x = side * p.RISE_X
        route(
            (ox + x, 0.0),
            (ox + x, end * 1.228),
            (ox + x, end * p.FIRST, p.WALK),
            up(x, end * p.LAND),
            up(x, end * p.STAIR_TOP),
            up(side * p.BAR, end * p.STAIR_TOP),
            title=tag + " gallery stair",
        )
        route(up(side * p.BAR, -p.RING), up(side * p.BAR, p.RING))
        for end in (-1.0, 1.0):
            route(
                up(side * p.BAR, end * p.RING),
                up(side * p.BAR, end * SEAT_TURN),
                up(side * p.BAR, end * p.STAIR_TOP),
            )
        route(up(-p.BAR, side * p.RING), up(p.BAR, side * p.RING))

    # Each of the four sheltered overlooks is accessible both ways around.
    # Both seated occupants are reached from an explicit shared standing turn.
    for j, (side, end) in enumerate(p.CORNERS):
        x = side * SEAT_X
        near, far = (x + side * i for i in BENCH)
        route(
            up(near, end * SEAT_TURN),
            up(far, end * SEAT_TURN),
            up(side * p.BAR, end * SEAT_TURN),
        )
        yaw = radians(lobby.pose[3])
        face = [round(end * sin(yaw), 6), round(-end * cos(yaw), 6), 0.0]
        start = len(result["walks"])
        slots = []
        for i, u in enumerate((near, far)):
            seat = up(u, end * SEAT_Y)
            approach = up(u, end * (SEAT_Y - 1.41))
            name = ("visit " if i == 0 else "") + f"{lobby.address} loggia {j}.{i}"
            route(approach, up(u, end * SEAT_TURN), title=name)
            slots.append(
                dict(
                    use="seat",
                    point=list(lobby.xyz(*seat)),
                    approach=list(lobby.xyz(*approach)),
                    facing=face,
                    seat_height=SEAT_H,
                )
            )
        place = vendors._place(
            lobby,
            f"arcade/{lobby.address}/loggia/{j}",
            "waiting",
            "",
            (ox + x, end * SEAT_Y),
            start,
            slots,
        )
        result["activity"].append(place)
    return result
