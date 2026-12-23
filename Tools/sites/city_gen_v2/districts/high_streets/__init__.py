"""Optional third public floor on occupied, sufficiently broad city galleries."""

from __future__ import annotations

from itertools import chain
import numpy as np
import shapely as s

from ...urban_blocks import kit
from .. import aisle_clearance, deck_pockets, podia
from . import arcade, colonnade, routes, service, structure, survey
from .service import prove as prove
from .structures_around import Neighbours, surrounding


def _shortlist(picks, limit=10):
    """Do not spend the survey budget on near-identical translations."""
    chosen = {}
    for p in picks:
        group = chosen.setdefault(p.span, [])
        if len(group) >= limit:
            continue
        if any(
            q.pose.angle == p.pose.angle and abs(q.pose.x - p.pose.x) + abs(q.pose.y - p.pose.y) < 1.3
            for q in group
        ):
            continue
        group.append(p)
        yield p


def _volume(p, z):
    return (
        p.pose.global_geometry(s.box(p.span.edges[0] - 4.32, -6.78, p.span.edges[1] + 4.32, 6.78)),
        z - 0.53,
        z + structure.PITCH + max(2.48, p.span.height + 0.08),
    )


def _inspect(district, data, jobs, plans, galleries):
    corridors = deck_pockets.Corridors(deck_pockets._uses(district, data, jobs.values()))
    art = aisle_clearance.Furnishings(district, jobs.values())
    people = aisle_clearance.Occupants(jobs.values())
    offers = []
    targets = []
    for r, j, root, z, plate, walls, knots in survey.sites(district, jobs, plans, galleries):
        shortlist = list(_shortlist(survey.locations(plate, walls, root, z, corridors, knots)))
        if not shortlist:
            continue
        cells = []
        for p in shortlist:
            cells.append((p, len(targets)))
            targets.append(_volume(p, z))
        offers.append((r, j, z, plate, walls, cells))
    if not offers:
        return
    occupied = surrounding(district, data, targets)
    built = []
    selected = set()
    for r, job, z, plate, walls, cells in offers:
        # At most one addition per site. Another plate on the same lot
        # can still receive the separate gallery furnishing pass.
        if job["bid"] in selected:
            continue
        knots = routes._reachable(job, r, plate, walls, z)
        for p, i in cells:
            shape, low, high = targets[i]
            if any(not (z1 > high or z2 < low) and s.dwithin(shape, g, 0.25) for g, z1, z2 in built):
                continue
            bid = job["bid"]
            space = Neighbours(district, bid, occupied[i], targets[i], z)
            if space.obstruction(p):
                continue
            entry = routes.propose(
                district, art, people, job, r, p, z, plate, walls, plans[bid]["zone"], knots
            )
            if entry is not None:
                scheme = arcade.fit(
                    district,
                    corridors,
                    space,
                    art,
                    people,
                    job,
                    p,
                    z,
                    plate,
                    walls,
                    entry,
                    plans[bid]["zone"],
                    knots,
                )
                yield p.span, entry, scheme
                selected.add(bid)
                built.append(targets[i])
                break


def stage(work, data, jobs, plans, galleries, *, folders=()):
    """Fit after gallery.connect and before assigning global walk offsets.
    Write the arcade frames and shared worktop in meridian_works. The caller applies
    additive job records, updates the kit manifest, then performs the final
    district replay of the complete assembly.
    """
    district = podia.scene(data, folders)
    records = []
    frames = {}
    byid = {j["bid"]: j for j in jobs}
    tea = False
    for span, entry, scheme in _inspect(district, data, byid, {p["bid"]: p for p in plans}, galleries):
        records.append(entry)
        index = 1 + entry["stairs"]
        frame = span, tuple(k for k, p in entry["placements"][index : index + 2]), scheme
        known = frames.setdefault(entry["module"], frame)
        # Frame construction depends on the two room envelopes, never
        # which trade occupies each envelope.
        if known[0] != span or known[2] != scheme:
            raise ValueError(("Two different gallery frames", entry["module"]))
        tea |= any(k == service.TEA for k, p in entry["placements"])
    if list(district.assets.changed()):
        raise ValueError("Changed sky street survey source")
    parts = []
    if tea:
        parts.append(kit.export(colonnade.tea(), service.TEA, work / "meridian_works", study=False))
    for name, (span, keys, scheme) in sorted(frames.items()):
        m = structure.module(span, keys, scheme)
        parts.append(kit.export(m, name, work / "meridian_works", study=False))
    return dict(parts=parts, records=records)


def _validate(job, record):
    """Disallow an unregistered lower join or a private indoor shortcut."""
    from .. import walkways

    bid = job["bid"]
    n = record["stairs"]
    if n != len(record["joins"]) or n not in (1, 2) or len(record["walks"]) != len(record["labels"]):
        raise ValueError(("Incomplete high street", bid))
    staff = {
        i
        for p, ids in zip(record.get("activity", ()), record.get("branches", ()), strict=True)
        for u, i in zip(p["slots"], ids, strict=True)
        if u["use"] == "staff"
    }
    service_nodes = set()

    paths = {}
    doors = []
    counters = {i: k for i, k in record["counters"]}
    for i, row in enumerate(record["walks"]):
        points = walkways._points(row)
        delta = np.diff(points, axis=0)
        if row[0] != bid or np.any(
            abs(delta[:, 2]) > 0.74 * np.linalg.norm(delta[:, :2], axis=1) + 0.001
        ):
            raise ValueError(("High street grade or identity", bid, i))
        if row[1] == 14:
            if i in staff:
                service_nodes.add(points[0])
            else:
                paths[i] = points
        elif row[1] == 16:
            doors.append(points[0])
        elif row[1] != 4 or i not in counters:
            raise ValueError(("Unknown street probe", bid, i))
    if (
        len(doors) != record["shops"]
        or len(counters) != len(record["counters"])
        or any(record["walks"][i][1] != 4 for i in counters)
    ):
        raise ValueError(("Missing upper tenant", bid))
    for i, (w, k) in enumerate(record["joins"]):
        old = job["walks"][w]
        if old[1] != 14 or paths[i][0] != walkways._points(old)[k]:
            raise ValueError(("High street does not join the gallery", bid, i))
    service_roots = {p for row in record["walks"] if row[1] == 16 for p in walkways._points(row)}
    if not service_nodes <= set(chain(*paths.values())) | service_roots:
        raise ValueError(("Detached counter aisle", bid))
    kept = {p["id"] for p in job.get("activity", ())}
    for p, indices in zip(record.get("activity", ()), record.get("branches", ()), strict=True):
        if p["block"] != bid or p["id"] in kept or p["walk"] not in paths:
            raise ValueError(("Repeated or detached arcade venue", p["id"]))
        kept.add(p["id"])
        for q, index in zip(p["slots"], indices, strict=True):
            if (
                not 0 <= index < len(record["walks"])
                or record["walks"][index][1] not in (14, 16)
                or record["walks"][index][-3:] != q["approach"]
            ):
                raise ValueError(("Unsigned arcade venue", p["id"]))
    branch = record.get("arcade", {}).get("return_node")
    if branch:
        w, k = branch
        exits = [
            v[-3:]
            for v, name in zip(record["walks"], record["labels"], strict=True)
            if name == "arcade street return"
        ]
        if (
            w < 0
            or w >= len(job["walks"])
            or job["walks"][w][1] != 14
            or k < 0
            or exits != [list(walkways._points(job["walks"][w])[k])]
        ):
            raise ValueError(("Shifted arcade return", bid))
    reached = walkways._flood(paths, paths[0][0])
    if any(q not in reached for q in chain(*paths.values(), doors)):
        raise ValueError(("Orphaned high street", bid))


def append(jobs, plans, staged):
    """Append only. Counter indices in each record are relative to its own
    walks, so another additive furnishing pass may already have run. Returns
    the new placements only, for attaching to the live Quarters assembly.
    """
    byid = {j["bid"]: j for j in jobs}
    stats = {p["bid"]: p for p in plans}
    placements = []
    for record in staged["records"]:
        bid = record["bid"]
        job, plan = byid[bid], stats[bid]
        if record["placements"][0] in job["placements"]:
            raise ValueError(("Repeated high street", bid))
        _validate(job, record)
        start = record["first_walk"] = len(job["walks"])
        for key in ("walks", "labels", "placements"):
            job[key].extend(record[key])
        job["counters"].extend([start + i, key] for i, key in record["counters"])
        if record.get("activity"):
            job.setdefault("activity", []).extend(
                dict(p, walk=start + p["walk"]) for p in record["activity"]
            )
        plan["stairs"] += record["stairs"]
        plan["shops"] += record["shops"]
        plan["floors"] = max(plan["floors"], record["floors"])
        placements.extend(record["placements"])
    return placements
