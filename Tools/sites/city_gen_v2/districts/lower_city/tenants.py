"""Walk the physical aperture, worktop and upper reading floor of each business.

One sweep of the assembled street checks every room even if its street has
no registered station connection yet. Only signed connections can export an
activity and only their customer and clerk positions are numbered as stops.
"""

from __future__ import annotations
from collections import Counter
from math import dist

import numpy as np

from ...quarters import wards
from ...quarters.publish import packed
from ...urban_blocks.verify.layout import Walk
from ...urban_blocks.verify.replay import measure
from .. import vendors, thresholds
from ..legacy_links import geometry
from . import addresses, operators, interior


def verges():
    """Keep the throat and outside turn free of market carts or street benches."""
    for h in addresses.site_plan()[1]:
        yield h.span.axis.box(h.a - 0.10, -1.8, h.b + 0.10, -0.12)


def doors():
    for h, v in operators.lets(addresses.site_plan()[1]):
        unique = f"{h.span.bid}/retail/{h.span.edge}/{h.seed:08x}"
        yield unique, h, v


def floorplan(h):
    return {
        kind: np.round([h.xy(*p) for p in pts], 5) for kind, pts in interior.routes(h)
    }


def activity(key, h, v, routes, walk):
    c, s = h.axis.rotation

    def slot(use, path, sign=1.0):
        return dict(
            use=use,
            point=path[-1].tolist(),
            approach=path[-2].tolist(),
            seat_height=0.0,
            facing=[round(-s * sign, 6), round(c * sign, 6), 0.0],
        )

    entry = routes["counter"]
    positions = [slot("customer", entry), slot("staff", routes["staff"], -1.0)]
    if h.depth > 5.0:
        positions.append(slot("queue", entry[:-2]))
    ward = wards.local(h.span.zone, h.span.bid, h.axis.x, h.axis.y)
    shift = 0.45 + 0.35 * min(1.0, ward.density)
    night = 0.92 if v.trade in ("tea", "bowls") else 0.26
    night += 0.45 * (1.0 - night) if h.span.zone == "neon_underworld" else 0.0
    return dict(
        id=key,
        block=h.span.bid,
        kind=v.trade,
        district=h.span.zone,
        trade=ward.trade,
        wealth=round(v.quality, 4),
        seediness=round(v.patina, 4),
        day=round(shift, 4),
        night=round(shift * night, 4),
        walk=walk,
        slots=positions,
    )


def inspect(world, stores):
    """Certify real world room crossings, both ways, including transformed props."""
    stats = Counter()
    problems = []
    for key, h, v, paths in stores:
        paths2 = [
            Walk(i, 15, q, None)
            for i, p in enumerate(paths.values())
            for q in (p, p[::-1])
        ]
        scene = world.scene([w.points for w in paths2])
        result = measure(scene, paths2)
        for fault in result["failures"]:
            problems.append((key, "movement", fault))
        for role, path in paths.items():
            if not thresholds._continuous(scene, path):
                problems.append((key, role, "support"))
        stats.update(
            rooms=1,
            sweeps=result["sweeps"],
            footfalls=result["floor_samples"],
            approaches=len(paths),
            lofts=int(h.loft),
        )
    places = [activity(key, h, v, paths, 0) for key, h, v, paths in stores]
    issues = vendors.validate(world.district, places)
    stats.update(probes=sum(len(r["slots"]) for r in places))
    problems.extend((row["id"], "slot", row) for row in issues)
    return dict(stats), problems


def install(district, data, traffic):
    from . import footpath, neighbors, register, streets

    world = geometry.Geometry(data, district.folders)
    stores = footpath.prepare(
        world, [(key, h, v, floorplan(h)) for key, h, v in doors()]
    )
    metrics, faults = inspect(world, stores)
    if faults:
        raise ValueError(("Lower street cannot open", len(faults), faults[:3]))
    paths = list(neighbors.walkways(world, stores))
    print(
        "Lower street local checks", metrics, len(paths), "neighbour links", flush=True
    )
    contacts = streets.plan(world, data, stores)
    world.check()
    start = len(data["walks"])
    old = len(data["activity"]["places"])
    served = register.append(data, traffic, stores, contacts, paths)
    counts = Counter(
        "municipal" if joined else "quarter" for path, joined in contacts.values()
    )
    metrics.update(
        streets=len({h.span.bid for _, h, v, p in stores}),
        active=len(served),
        places=len(data["activity"]["places"]) - old,
        active_slots=sum(len(p["slots"]) for p in data["activity"]["places"][old:]),
        walks=len(data["walks"]) - start,
        public_contacts=dict(counts),
        adjacent=len(paths),
    )
    reports = []
    for i, (key, h, v, routes) in enumerate(stores):
        entry = routes["counter"]
        reports.append(
            dict(
                key=key,
                bid=h.span.bid,
                edge=h.span.edge,
                address=i,
                opening=entry[0].tolist(),
                counter=entry[-1].tolist(),
                shop=v.trade,
                depth=h.depth,
                loft=h.loft,
                signed=i in served,
                direct=i in contacts,
            )
        )
    audit = dict(
        summary=metrics,
        first=start,
        doors=reports,
        pavements=[
            [i, j, round(sum(dist(a, b) for a, b in zip(path, path[1:])), 2)]
            for i, j, path in paths
        ],
    )
    (district.work / "lower_access.json").write_bytes(packed(audit))
    print("Lower street access", metrics, flush=True)
    return audit
