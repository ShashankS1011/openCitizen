"""Site-space routes through the two fitted Aspire halls and their real seats."""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, isfinite, radians, sin

from ....quarters import wards
from ....urban_blocks.plans import Axis
from ... import vendors
from .arcade import SEAT
from .source import KEY

GROUND = .14  # Height of each real terrace above its host origin, in site metres.


def mouths():
    """Street-side ends of the two through runs, in local metres."""
    return ((-73., 0.), (73., 0.), (0., -91.), (0., 42.))


def routes():
    """Shared turns, door planes and seat branches in local XY."""
    return (
        tuple((0., y) for y in (-91., -61.56, -42., 0., 42.)),
        tuple((x, 0.) for x in (-73., -60.67, -42., -23.33, 0., 23.33, 42., 60.67, 73.)),
        *(tuple((x, y) for y in (-42., -23.65, -14.33, 0., 14.33, 23.65, 42.))
          for x in (-42., 42.)),
        tuple((x, -42.) for x in (-53.665, -42., 0., 42., 53.665)),
        tuple((x, 42.) for x in (-42., -30.335, 0., 30.335, 42.)),
    )


def portals():
    """The inner thresholds, local XY and outward yaw (zero faces negative Y)."""
    return tuple(gate for x in (-42., 42.) for gate in (
        (x, -23.65, 0.), (x, 23.65, 180.), (x-18.67, 0., -90.), (x+18.67, 0., 90.)))


@dataclass(frozen=True)
class Lobby:
    address: int
    bid: int
    district: str
    pose: tuple

    def __post_init__(self):
        if (len(self.pose) != 7 or any(not isfinite(v) for v in self.pose) or
                any(self.pose[4:6]) or self.pose[6] not in (.87, .606)):
            raise ValueError("Expected one of the two upright fitted Aspire poses")

    @property
    def key(self):
        return KEY

    @property
    def scale(self):
        return self.pose[6]

    @property
    def axis(self):
        return Axis(*self.pose[:2], self.pose[3])

    @property
    def climate(self):
        return wards.local(self.district, self.bid, *self.pose[:2])

    def xyz(self, x, y, z=None):
        # The walkable pavement comes from another mesh and is never scaled.
        a, b = self.axis.xy(x*self.scale, y*self.scale)
        height = GROUND if z is None else z*self.scale
        return tuple(round(float(c), 5) for c in (a, b, self.pose[2]+height))

    def portals(self):
        return mouths()

    def placements(self):
        return ()


def ascents(lobby):
    """The original high terminal has no stairs down to the street. Keep
    these two surveyed ascents separate from the ground pedestrian graph."""
    for x in (-10.78, 10.78):
        yield [lobby.xyz(*p) for p in (
            (0., -46., 48.8), (x, -46., 48.8), (x, -44.88, 48.8),
            (x, -44.04, 48.88), (x, -27.72, 55.68), (x, -26.99, 55.6),
            (x, -25.53, 55.6), (x, -23.4, 55.6))]


def _waiting():
    # Each seat frame is centred on the back of a real two-seat bench.
    for side in (-1., 1.):
        hall = 42.*side
        yield Axis(side*(13.89-.916), -61.56, -90.*side), (0., -61.56)
        for end in (-1., 1.):
            x = hall+side*end*11.665
            yield Axis(x, -end*(33.91+.189), 90.-90.*end), (x, -42.*end)
            for face in (-1., 1.):
                y = 14.33*end
                yield Axis(hall+face*4.84, y, -90.*face), (hall, y)


def branches(address, bid, district, pose):
    """Zero-based local indices. No fabricated shop, door service or hand probe."""
    lobby = Lobby(address, bid, district, tuple(pose))
    result = dict(bid=bid, placements=[], walks=[], labels=[], counters=[],
                  activity=[], ascents=list(ascents(lobby)))

    def walk(label, *points):
        index = len(result["walks"])
        result["walks"].append([bid, 15, *(v for p in points for v in lobby.xyz(*p))])
        result["labels"].append(label)
        return index

    for i, route in enumerate(routes()):
        walk(f"arcade {address} concourse {i}", *route)
    for i, (frame, turn) in enumerate(_waiting()):
        angle = radians(lobby.pose[3]+frame.angle)
        facing = [round(sin(angle), 6), round(-cos(angle), 6), 0.]
        start = len(result["walks"])
        slots = []
        for seat, u in enumerate((-1.218, 1.218)):
            point, approach = frame.xy(u, -.625), frame.xy(u, -2.23)
            label = "visit " if not seat else ""
            walk(f"{label}{address} waiting {i}.{seat}", approach, turn)
            slots.append(dict(use="seat", point=list(lobby.xyz(*point)), facing=facing,
                              approach=list(lobby.xyz(*approach)),
                              seat_height=round(SEAT*lobby.scale-GROUND, 6)))
        xy = tuple(v*lobby.scale for v in frame.xy(.0, -.625))
        result["activity"].append(vendors._place(
            lobby, f"arcade/{address}/waiting/{i}", "waiting", "", xy, start, slots))
    return result
