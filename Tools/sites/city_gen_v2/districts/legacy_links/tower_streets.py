"""Reserve real street approaches before furnishing the retained tower blocks."""
from __future__ import annotations

from dataclasses import dataclass

import shapely as s

from ...quarters.publish import packed
from .. import legacy_links
from . import arcades, frontage, live
from .public_knots import public_knots


# The western entrance below High Street is reached via the adjacent court.
# Once the court joins the detailed blocks it becomes a normal public anchor.
INTERCHANGE = {736: 735}


@dataclass
class Approaches:
    hosts: list
    planned: dict

    def lanes(self):
        for street in self.planned.get("streets", ()):
            yield s.LineString([p[:2] for p in street["points"]]).buffer(.38, quad_segs=3)
        for block in self.planned.get("blocks", ()):
            for role, _, path in block["routes"]:
                if role in ("gate", "contact"):
                    yield s.LineString([p[:2] for p in path]).buffer(.38, quad_segs=3)


def prepare(district, data):
    """Find marked crossings and existing sidewalk knots at their true XYZ."""
    built = set(data["sections"])
    hosts = [h for h in district.towers if h.bid not in built]
    if not hosts:
        return Approaches([], {})
    bids = {h.bid for h in hosts}
    bids |= {b for a,b in INTERCHANGE.items() if a in bids and b not in built}
    initial = legacy_links.grade(district.work, data, folders=district.folders,
                                 bids=sorted(bids), scope='quarter', hints=False,
                                 towers=hosts, stairs=district.stairs)
    plan = frontage.extend(data, initial, folders=district.folders)
    plan = frontage.unite(data, plan, folders=district.folders)
    return Approaches(hosts, plan)


def audit(hosts, batch):
    knots = {tuple(p) for row in batch["rows"] for p in live.zip_points(row)}
    entrances = []
    for h in hosts:
        reached = [i for i, pt in enumerate(h.portals()) if h.xyz(*pt) in knots]
        if not reached:
            raise ValueError(("Detached tower", h.address, h.bid))
        entrances.append(dict(address=h.address, bid=h.bid, portals=reached,
                              offered=len(h.portals())))
    return entrances


def install(district, data, traffic, approaches):
    """Re-test the routes against the installed fittings and final terrain."""
    if not approaches.hosts:
        return None
    batch = legacy_links.replay(data, approaches.planned, folders=district.folders)
    doors = audit(approaches.hosts, batch)
    first = len(data["walks"])
    legacy_links.install(data, traffic, batch)
    points = public_knots(data, batch, {h.bid for h in approaches.hosts}, offset=first)
    if missing := [h.address for h in approaches.hosts if not points.get(h.bid)]:
        raise ValueError(("Missing external tower walk", missing))
    summary = dict(counters=len(batch["index"].get("market", ())),
                   lots=len(points), hosts=len(doors), links=len(batch["streets"]),
                   entrances=sum(len(d["portals"]) for d in doors),
                   offered=sum(d["offered"] for d in doors), walks=len(batch["rows"]),
                   sweeps=batch["metrics"].get("sweeps", 0))
    (district.work/"tower_streets.json").write_bytes(packed(dict(
        summary=summary, doors=doors, first=first, blocks=sorted(points),
        held=batch["held"], streets=batch["streets"], checked=batch["metrics"])))
    print("Outer tower streets", summary, flush=True)
    shops = arcades.install(data, traffic, approaches.hosts, folders=district.folders)
    (district.work/"tower_arcades.json").write_bytes(packed(shops))
    print("Outer tower shops", shops["summary"], flush=True)
    from .. import parvis, terrace_life
    furniture = terrace_life.install(district,data,traffic,approaches.hosts,points)
    parvis.install(district, data, approaches.hosts, batch, furniture["sites"])
    return batch
