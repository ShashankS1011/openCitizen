"""The real skyport passenger route, measured in the existing apron frame."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from math import dist, isfinite

import numpy as np
import shapely as s

from ...quarters import reserve, survey
from ...quarters.plan import Axis

BLOCK = 922
HOST = "mc6_unified_skyport_apron_180m"
NAMES = ("Skyport West", "Skyport Central", "Skyport East")
CROSS_AISLE = 24.0
HALF_WIDTH = 2.25
TAIL = 12.0
EDGE = 36.62
FRONT = "lane apronEast apronWest"


@dataclass(frozen=True)
class Exit:
    name: str
    index: int
    centre: tuple
    ramp_foot: tuple
    x: float
    y: float
    tie: tuple
    street: int
    step: int


@dataclass(frozen=True)
class Access:
    axis: Axis
    z: float
    exits: tuple
    pads: object
    streets: object

    def local(self, point):
        dx, dy = point[0] - self.axis.x, point[1] - self.axis.y
        c, u = self.axis.rotation
        return c * dx + u * dy, c * dy - u * dx, point[2] - self.z

    def world(self, x, y, h):
        return (*self.axis.xy(x, y), self.z + h)

    @cached_property
    def passengers(self):
        lanes = [s.LineString([(e.x, e.y), (e.x, EDGE), self.local(e.tie)[:2]]) for e in self.exits]
        lanes.append(
            s.LineString([(self.exits[0].x - TAIL, CROSS_AISLE), (self.exits[-1].x + TAIL, CROSS_AISLE)])
        )
        return s.union_all([p.buffer(HALF_WIDTH) for p in lanes])

    @cached_property
    def clear(self):
        """Apron-local exclusion for dressings, including the signed receiving walks."""
        return s.union_all([self.pads, self.passengers, self.streets])

    @cached_property
    def site_clear(self):
        return self.axis.global_geometry(self.clear)


def _street(job, frame):
    """Find a single public street along the seaward toe of the apron.

    A level shop route often runs parallel to the street within centimetres.
    Only the group's actual through walk can accept a new street junction.
    """
    through, walks = [], []
    named = FRONT in job["labels"]
    for i, (w, name) in enumerate(zip(job["walks"], job["labels"], strict=True)):
        if w[0] != BLOCK or w[1] not in (14, 15, 18):
            continue
        pts = np.asarray(w[2:], float).reshape(-1, 3)
        local = [frame.local(p) for p in pts]
        walks.append(s.LineString([p[:2] for p in local]))
        if w[1] != 15 or name.startswith(("existing ", "entrance ", "visit ")):
            continue
        if named and name != FRONT:
            continue
        # Every new tenancy may insert a junction in the promenade. Accept
        # one straight-through chain of adjacent segments, never isolated
        # pieces of parallel shop routes or a detour behind a building.
        chain = []
        for j, (a, b) in enumerate(zip(local, local[1:])):
            if not all(37.4 <= q[1] <= 38.0 and -0.21 < q[2] < -0.11 for q in (a,b)):
                chain = []
                continue
            if chain and (b[0]-a[0]) * (a[0]-chain[-1][1]) <= 0.:
                chain = []
            if abs(a[0]-b[0]) < .001:
                continue
            chain.append((j,a[0],b[0],pts[j],pts[j+1]))
            if min(chain[0][1],b[0]) <= -56. and max(chain[0][1],b[0]) >= 56.:
                through.append((i,tuple(chain)))
                chain = []
    if len(through) != 1:
        raise ValueError("Missing or ambiguous skyport through street")
    return through[0], s.union_all([p.buffer(1.35) for p in walks])


def access(jobs, *, source=None):
    """Return local reservations, or None for a batch outside the skyport."""
    work = [j for j in jobs if j["bid"] == BLOCK]
    if not work:
        return None
    (job,) = work
    city = survey.load() if source is None else source
    hosts = [(k, r) for k, r in enumerate(city["instances"]) if city["block_part_ids"][r[0]] == HOST]
    if len(hosts) != 1 or len(hosts[0][1]) != 6:
        raise ValueError("Expected the original level skyport apron")
    host, (_, _, x, y, z, yaw) = hosts[0]
    if not all(map(isfinite, (x, y, z, yaw))) or any(host in j.get("removed", ()) for j in jobs):
        raise ValueError("Skyport host is invalid or retired")
    frame = Access(Axis(x, y, yaw), z, (), None, None)
    (i, chain), streets = _street(job, frame)
    names = [p["name"] for p in city["pads"]]
    mirror = city.get("landing_pads", city["pads"])
    selected = []
    for k, name in enumerate(NAMES):
        if names.count(name) != 1:
            raise ValueError(f"Missing or ambiguous landing pad {name}")
        index = names.index(name)
        p = city["pads"][index]
        centre, toe = tuple(p["centre"]), tuple(p["ramp_foot"])
        expected = (56.0 * (k - 1), -28.0 if k == 1 else -26.0, 0.18)
        u, v, h = frame.local(toe)
        c, t = frame.axis.rotation
        size = 34.0 if k == 1 else 30.0
        if (
            index >= len(mirror)
            or mirror[index] != p
            or not all(map(isfinite, (*toe, *centre, *p["nose"], *p["size_m"], p["clear_height_m"])))
            or dist(frame.local(centre), expected) > 0.003
            or dist((u, v, h), (expected[0], expected[1] + 9.0, 0.18)) > 0.003
            or dist(p["nose"], (t, -c, 0.0)) > 0.00001
            or dist(p["size_m"], (size, size)) > 0.002
            or not p.get("checked_clear")
            or p["clear_height_m"] < 250.0
        ):
            raise ValueError(f"Changed skyport departure geometry at {name}")
        j,a,b,first,last = min(chain, key=lambda r: max(min(r[1:3])-u,u-max(r[1:3]),0.))
        fraction = min(1.,max(0.,(u - a) / (b - a)))
        tie = first + fraction * (last - first)
        for knot in (first, last):
            if dist(tie, knot) < 0.1:
                tie = knot
        selected.append(Exit(name, index, centre, toe, u, v, tuple(tie.round(5).tolist()), i, j))
    # Civic reservations include the full margin for wing and approach clearance.
    zones = reserve.civic(city, {})
    masks = [frame.axis.local_geometry(next(zones)) for _ in names]
    return Access(frame.axis, z, tuple(selected), s.union_all([masks[e.index] for e in selected]), streets)
