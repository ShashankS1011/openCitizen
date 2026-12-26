"""Recover usable stair, soffit and parapet sections in the raised streets.

Run after all upper fittings, immediately before lookouts.layout.attach().
Every part and placement is in the signed, removable decks batch. No change
to the existing walk graph, activity numbering, luminaires or staff leases.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace
from math import dist

from ...quarters.publish import packed
from ...quarters.wards import unit
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources
from . import clearance, flights, shoulders, survey, sweeps, wells

BUILDERS = {style: part for part in (flights, shoulders, wells) for style in part.STYLES}


def model(style):
    m = kit.studio()
    BUILDERS[style].build(m, style)
    return m


def _order(q):
    order = {"flight": 0, "well": 1, "edge": 2}
    return order[q.kind], -q.priority, q.bid, q.pose, q.style


def _conflict(a, b):
    return any(z1 < h2 and h1 > z2 and g.distance(c) < 0.18 for g, z1, h1 in a for c, z2, h2 in b)


def choose(proposals, galleries):
    """Keep a rhythm across overlapping leases and stagger adjacent runs."""
    bays = Counter(q["bid"] for q in galleries if q.get("points"))
    chosen = []
    spans = []
    ward = defaultdict(list)
    ward_beds = defaultdict(list)
    for q in sorted(proposals, key=_order):
        if q.style in shoulders.BEDS:
            ward_beds[q.bid].append(q)
        bid = q.bid
        batch = ward[bid, q.kind]
        if q.kind != "flight":
            edge = q.kind == "edge"
            if len(batch) >= (1 if edge else 2) + 2 * bays[bid]:
                continue
            separation = (9.8 if edge else 6.35) + unit("space", bid, *q.pose) * 2.38
            if any(dist(p.pose[:2], q.pose[:2]) < separation for p in batch):
                continue
            if q.style in shoulders.TABLES and any(p.style in shoulders.TABLES for p in batch):
                continue
        occupied = list(q.volumes())
        if any(
            dist(p.pose[:2], q.pose[:2]) < 24.0 and _conflict(occupied, v)
            for p, v in zip(chosen, spans)
        ):
            continue
        chosen.append(q)
        spans.append(occupied)
        batch.append(q)
    # A standing table can share its own continuous parapet and runoff course
    # with one adjoining bed. Keep the same spacing to the next group.
    for table in [q for q in chosen if q.style in shoulders.TABLES]:
        for other in sorted(ward_beds[table.bid], key=_order):
            if (
                abs(other.pose[3] - table.pose[3]) > 0.001
                or abs(other.pose[2] - table.pose[2]) > 0.001
            ):
                continue
            if min(dist(table.axis.xy(x, 0.0), other.pose[:2]) for x in (-3.67, 3.67)) > 0.007:
                continue
            if any(
                dist(q.pose[:2], other.pose[:2]) < 8.0 and q != table
                for q in ward[table.bid, "edge"]
            ):
                continue
            style = "rill" if table.style == "worktop" else "orchard"
            companion = replace(other, style=style)
            occupied = list(companion.volumes())
            if any(
                dist(p.pose[:2], other.pose[:2]) < 24.0 and _conflict(occupied, v)
                for p, v in zip(chosen, spans)
            ):
                continue
            chosen.append(companion)
            spans.append(occupied)
            break
    return chosen


def measure(assets, data, jobs, plans, poses, galleries):
    candidates, missing = survey.propose(assets, jobs, plans, galleries)
    reserved = sweeps.protect(assets, data, jobs, candidates)
    contacts = clearance.intruders(assets, data, poses, candidates, reserved)
    if changed := list(assets.changed()):
        raise ValueError(("Rainwalk inputs changed", changed[:4]))
    free = [q for i, q in enumerate(candidates) if i not in reserved and i not in contacts]
    final = choose(free, galleries)
    counts = Counter(q.kind for q in final)
    summary = dict(
        candidates=len(candidates),
        excluded=sum(missing.values()),
        protected=len(reserved),
        obstructed=len(contacts),
        spaced=len(free) - len(final),
        flights=counts["flight"],
        wells=counts["well"],
        edges=counts["edge"],
        tables=sum(q.style in shoulders.TABLES for q in final),
        blocks=len({q.bid for q in final}),
        models=len({q.part for q in final}),
    )
    reasons = {
        "unsupported": dict(missing),
        "use": dict(Counter(reserved.values())),
        "mesh": dict(Counter(contacts.values())),
    }
    return final, summary, reasons


def extend(district, data, pieces, poses, galleries):
    """Add approved mounts only. Append once to local jobs and once to Works."""
    out = district.work / "meridian_works"
    if out.resolve() == kit.DEST.resolve():
        raise ValueError("Build rainwalk fittings in a staging area")
    jobs = district.jobs
    if any(k.startswith(survey.PREFIX) for k, p in poses) or any(
        k.startswith(survey.PREFIX) for j in jobs for k, p in j["placements"]
    ):
        raise ValueError("Repeated rainwalk stage")
    sites, summary, reasons = measure(
        Sources(district.folders), data, jobs, district.plans, poses, galleries
    )
    unique = {q.part: q.style for q in sites}
    parts = []
    for key, style in sorted(unique.items()):
        record = kit.export(model(style), key, out, study=False)
        if record["lights"] or not record["collision_triangles"]:
            raise ValueError(("Missing paired passive fitting", key))
        parts.append(record)
    positions = {j["bid"]: j for j in jobs}
    receipts = []
    for q in sites:
        active = [q.part, list(q.pose)]
        poses.append(active)
        positions[q.bid]["placements"].append(active)
        receipts.append(
            dict(bid=q.bid, host=q.mount, key=q.part, kind=q.kind, pose=q.pose, aisle=q.reach)
        )
    pieces.extend(parts)
    (district.work / "rainwalk.json").write_bytes(
        packed(dict(summary=summary, skipped=reasons, rows=receipts))
    )
    print("Raised street fittings", summary, flush=True)
    return summary
