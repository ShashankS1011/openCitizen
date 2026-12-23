"""Passenger pauses along, and clear of, the through walk."""

from dataclasses import dataclass
from math import cos, radians, sin
from statistics import mean

import numpy as np

from ...urban_blocks.verify.layout import Walk
from . import fixtures
from .datum import DOCK, LOGGIA, QUAY, point
from .outer import CHANNEL, DELTA, KILN, LOFT


@dataclass(frozen=True)
class Venue:
    kind: str
    x: float
    y: float
    yaw: float
    joint: tuple[float, float]

    def slots(self):
        if self.kind == "waiting":
            for x in (0.0, -fixtures.PITCH, fixtures.PITCH):
                yield "seat", x, 0.0, -0.986, fixtures.CUSHION
        elif self.kind == "claim":
            for x in (-0.506, 0.506):
                yield "stand", x, -0.831, -1.064, 0.0
        else:
            yield "stand", 0.0, -0.924, -1.134, 0.0


def _bay(span, kind):
    x, y = span.centre
    yaw = radians(span.yaw)
    offset = 2.42 * span.bay
    return Venue(
        kind, x + offset * cos(yaw), y + offset * sin(yaw), span.yaw - 90.0 * span.bay, (x, y)
    )


VENUES = {
    LOFT: (_bay(LOFT, "waiting"),),
    CHANNEL: (_bay(CHANNEL, "lookout"),),
    DELTA: (),
    KILN: (),
    QUAY: (
        Venue("waiting", -17.084, 1.542, 0.0, (-14.26, -1.28)),
        Venue("lookout", -17.084, -3.713, 180.0, (-14.26, -2.88)),
    ),
    DOCK: (Venue("claim", 15.949, -4.43, -90.0, (13.84, -4.43)),),
    LOGGIA: (
        Venue("waiting", 85.52, 381.78, 180.0, (85.52, 386.78)),
        Venue("observatory", 88.123, 384.26, -90.0, (85.52, 386.78)),
    ),
}
DEMAND = {
    "waiting": (0.809, 0.618),
    "lookout": (0.779, 0.568),
    "observatory": (0.64, 0.867),
    "claim": (0.853, 0.69),
}


def furnish(m, site):
    for v in VENUES[site]:
        p = m.moved(v.x, v.y, site.stair.top, v.yaw)
        if v.kind == "waiting":
            fixtures.chairs(p, site is QUAY)
        elif v.kind == "claim":
            fixtures.pickup(p)
        else:
            fixtures.dial(p, site in (QUAY, CHANNEL))


def _slots(site, v, route):
    top = site.stair.top

    def at(x, y):
        return site.world(*point((v.x, v.y, top, v.yaw), x, y, 0.0)).tolist()

    anchor = site.world(*v.joint, top)
    candidates = route[
        (np.linalg.norm(route[:, :2] - anchor[:2], axis=1) < 0.00003)
        & (abs(route[:, 2] - anchor[2]) < 0.021)
    ]
    if len(candidates) != 1:
        raise ValueError(("Missing or duplicated station venue junction", site.key, v.kind))
    tie = candidates[0]
    for use, x, contact, start, height in v.slots():
        angle = radians(site.origin[3] + v.yaw)
        sign = -1.0 if use == "seat" else 1.0
        facing = [round(-sign * sin(angle), 6), round(sign * cos(angle), 6), 0.0]
        first = at(x, start)
        slot = dict(
            use=use, point=at(x, contact), approach=first, seat_height=height, facing=facing
        )
        path = [first]
        if site is QUAY and use == "seat":
            path.append(at(x, -1.819))
        yield slot, np.array([*path, tie])


def plan(site, job, main):
    if not VENUES[site]:
        return []
    context = job["activity"]
    wealth = round(mean(p["wealth"] for p in context), 4)
    seediness = round(mean(p["seediness"] for p in context), 4)
    pending = []
    for v in VENUES[site]:
        n = len(job["walks"]) + 1 + sum(len(walks) for walks, _, _ in pending)
        slots = []
        walks = []
        names = []
        for i, (slot, branch) in enumerate(_slots(site, v, main)):
            slots.append(slot)
            walks.append(Walk(n + i, 15, branch, None))
            prefix = "visit " if not i else ""
            names.append(f"{prefix}station {site.key} {v.kind} {i}")
        day, night = DEMAND[v.kind]
        place = dict(
            id=f"{site.block}/station/{v.kind}",
            block=site.block,
            kind=v.kind,
            district=context[0]["district"],
            trade=context[0]["trade"],
            wealth=wealth,
            seediness=seediness,
            day=day,
            night=night,
            walk=n,
            slots=slots,
        )
        pending.append((walks, names, place))
    return pending
