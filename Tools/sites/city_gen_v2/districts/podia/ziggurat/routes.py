"""Walk and visit records for the measured tower placements.

Pose follows the base tape after its part and class columns. Public points are
returned in city metres. All activity walks begin at the actual slot approach
and finish on the through aisle. The four optional hand rays are independent
of group 4 because the desks belong to this fixed shell, not to a trade lease.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, isfinite, radians, sin

from ....quarters import wards
from ....urban_blocks.plans import Axis
from ... import vendors
from .furniture import AISLE, BANK, PITCH, SEAT, STAND
from .halls import X
from .stones import RAIL, ROOM, WALK

PROGRAMS = ("registry", "reading", "mint", "gallery")


@dataclass(frozen=True)
class Lobby:
    address: int
    bid: int
    district: str
    pose: tuple

    def __post_init__(self):
        if (
            len(self.pose) != 7
            or any(not isfinite(c) for c in self.pose)
            or any(self.pose[4:6])
            or self.pose[6] not in (0.482, 0.439)
        ):
            raise ValueError("Expected the surveyed ziggurat scale and upright pose")

    @property
    def key(self):
        from .shaft import HOST
        return HOST

    @property
    def axis(self):
        return Axis(*self.pose[:2], self.pose[3])

    @property
    def climate(self):
        return wards.local(self.district, self.bid, *self.pose[:2])

    @property
    def scale(self):
        return self.pose[6]

    def xyz(self, x, y, z=WALK):
        a, b = self.axis.xy(x * self.scale, y * self.scale)
        return tuple(round(float(c), 5) for c in (a, b, z * self.scale + self.pose[2]))

    def placements(self):
        return ()

    def portals(self):
        # Stay on the verified municipal plateau and away from the lip
        # before seeking an external connection. The two towers have the
        # same square terrace in city metres and different installed scales.
        t, z = 47.0 / self.scale, 0.14 / self.scale
        return [(-t, 0.0, z), (t, 0.0, z), (0.0, -t, z), (0.0, t, z)]


def portals(pose):
    """Return west, east, south and north in city metres."""
    lobby = Lobby(0, 0, "", tuple(pose))
    return [lobby.xyz(*v) for v in lobby.portals()]


def branches(address, bid, district, pose):
    lobby = Lobby(address, bid, district, tuple(pose))
    result = dict(bid=bid, placements=[], walks=[], labels=[], counters=[], activity=[])

    def walk(title, points):
        index = len(result["walks"])
        result["walks"].append([bid, 15, *(c for p in points for c in lobby.xyz(*p))])
        result["labels"].append(title)
        return index

    west, east, south, north = lobby.portals()
    knots = (-93.64, -91.0, -RAIL, -ROOM, 0.0, ROOM, RAIL, 91.0, 93.64)

    def route(v):
        return WALK if abs(v) < 93.0 else 0.14 / lobby.scale

    title = f"arcade {address}"
    walk(title + " east", [west, *[(x, 0.0, route(x)) for x in knots], east])
    walk(title + " north", [south, *[(0.0, y, route(y)) for y in knots], north])
    for i, key in enumerate(PROGRAMS):
        bank = Axis(0.0, 0.0, i * 90.0)
        angle = radians(lobby.pose[3] + 90.0 * i)
        facing = [round(sin(angle), 6), round(-cos(angle), 6), 0.0]

        def at(x, y):
            return bank.xy(x, y)

        def activity(label, kind, x, y, start, tie, *, seats=False):
            slots = []
            token = f"{address} {key} {label}"
            for j, offset in enumerate((0.0, -PITCH, PITCH) if seats else (0.0,)):
                p = at(x + offset, y)
                a = at(x + offset, start)
                last = at(x, tie)
                route = walk(("visit " if not j else "") + f"{token} {j}", [a, last])
                if not j:
                    main = route
                slots.append(
                    dict(
                        use="seat" if seats else "stand",
                        point=list(lobby.xyz(*p)),
                        approach=list(lobby.xyz(*a)),
                        facing=facing,
                        seat_height=round(SEAT * lobby.scale, 6) if seats else 0.0,
                    )
                )
            place = vendors._place(
                lobby,
                f"arcade/{address}/{key}/{label}",
                kind,
                "",
                tuple(c * lobby.scale for c in at(x, y)),
                main,
                slots,
            )
            result["activity"].append(place)

        walk(
            title + " " + key,
            [at(x, -ROOM) for x in (0.0, 11.0, 15.0, X - AISLE, X, X + AISLE, 62.0, 67.0, RAIL)],
        )
        walk(
            title + " " + key + " corner",
            [
                at(x, y)
                for x, y in (
                    (0.0, -RAIL),
                    (28.5, -RAIL),
                    (37.0, -RAIL),
                    (RAIL, -37.0),
                    (RAIL, -ROOM),
                    (RAIL, 0.0),
                )
            ],
        )
        activity("desk", key, X, STAND - ROOM, -2.947 - ROOM, -ROOM)
        activity("bench", "waiting", 28.5, -66.978, -69.398, -RAIL, seats=True)
        for sign, label in ((-1.0, "aisle"), (1.0, "window")):
            activity(
                label,
                "waiting",
                X + AISLE * sign,
                BANK - ROOM,
                BANK - 2.42 - ROOM,
                -ROOM,
                seats=True,
            )
    return result


def desk_rays(data):
    """Yield (name, start, direction) for a horizontal reach at 70 cm."""
    for p in data["activity"]:
        if p["kind"] in PROGRAMS:
            slot = p["slots"][0]
            x, y, z = slot["point"]
            yield p["id"], (x, y, z + 0.70), tuple(slot["facing"])
