"""Seat the heat exchangers shared by East Foundry on their original castings."""

from __future__ import annotations

from collections import Counter
from math import asin, degrees
from pathlib import Path
import numpy as np

from . import plant, recovery, survey, tea, arc, stops, risers
from ..roadside.measure import _box_hit
from ...urban_blocks import kit

PREFIX = "ub49_foot_foundry_"


def model(slot):
    """The same service piece can repeat between addresses at one inclination."""
    bay = slot.bay
    lean = round(bay.plane.normal[2] * 1000000)
    if bay.style in ("kiosk", "cover"):
        return bay.style, 0, lean
    # Alternate air supply, condensers and compression chambers over the
    # junctions below. Tall hoods at corners follow the bevel of the slab.
    face, index = divmod(slot.ordinal, 100)
    k = slot.building.row + 2 * face + index
    if bay.style == "riser":
        variant = (k // 4) % 2
    elif bay.holes:
        variant = 4 if bay.mid > 0.0 else 5
    elif abs(bay.plane.normal[0] * bay.plane.normal[1]) > 0.1:
        variant = 2 if bay.style == "toe" else 3
    else:
        variant = k % 5 if bay.style == "toe" else (k + k // 4) % 4
    return bay.style, variant, lean


def draw(spec):
    style, kind, lean = spec
    m = kit.studio()
    p = m.pitched(-degrees(asin(lean * 1e-6))).elevation()
    if style == "kiosk":
        tea.kiosk(p)
    elif style == "riser":
        risers.riser(p, kind)
    elif style == "cover":
        arc.cover(p, lean)
    else:
        (plant.exchange if style == "toe" else recovery.plant)(p, kind)
    return m


def profile(m, spec):
    """Enclose both draw and simulation geometry in the wall frame."""
    t = spec[2] * 1e-6
    c = (1.0 - t * t) ** 0.5
    groups = m.mesh.triangles()
    if not any(solid for _, solid in groups):
        raise ValueError("Missing thermal plant collision")
    return np.concatenate(list(groups.values())) @ np.array([[1.0, 0.0, 0.0], [0.0, t, -c], [0.0, c, t]])


def check(panel, tri):
    """Protected source openings are through-pockets, including on the proxy."""
    lo = tri.min((0, 1))
    hi = tri.max((0, 1))
    if (
        lo[0] < -panel.span * 0.5
        or lo[1] < 0.0
        or lo[2] < -0.016
        or hi[0] > panel.span * 0.5
        or hi[1] > panel.rise
        or hi[2] > panel.depth
        or lo[2] > -0.001
    ):
        raise ValueError(("Equipment escaped its service recess", panel.style, lo, hi))
    for x, y, u, v in panel.holes:
        if _box_hit(tri - [(x + u) * 0.5, (y + v) * 0.5, 0.5], np.array([0.5 * (u - x), 0.5 * (v - y), 1.0])):
            raise ValueError("Obstructed original valve or weather hood")


def stage(work, plan, jobs, *, folders=(), plans=(), reserved=()):
    if any(k.startswith(PREFIX) for k in plan["block_part_ids"]):
        raise ValueError("Pressure wall already furnished")
    folder = Path(work) / "meridian_works"
    if folder.resolve() == kit.DEST.resolve():
        raise ValueError("Build in a staging area")
    folder.mkdir(parents=True, exist_ok=True)
    slots, blocked = survey.fit(plan, jobs, folders=folders, reserved=reserved)
    offers = stops.select(plan, jobs, slots, blocked, folders, plans)
    risers = {
        (s.building.row, s.ordinal)
        for i, s in enumerate(slots)
        if s.bay.style == "riser" and i not in blocked
    } - offers.keys()
    parts, placements, rows = [], [], []
    catalog = {}
    fitted = []
    for i, slot in enumerate(slots):
        identity = (slot.building.row, slot.ordinal)
        if (slot.bay.style in ("kiosk", "cover")) != (identity in offers):
            continue
        if (slot.bay.style == "riser") != (identity in risers):
            continue
        detail = dict(
            block=slot.bid,
            address=slot.building.row,
            bay=slot.ordinal,
            band=slot.bay.style,
            position=slot.pose(),
        )
        rows.append(detail)
        if i in blocked:
            detail.update(excluded=blocked[i])
            continue
        spec = model(slot)
        if spec not in catalog:
            key = tea.KEY if spec[0] == "kiosk" else PREFIX + "{}_{}_{}".format(*spec)
            m = draw(spec)
            tri = profile(m, spec)
            check(slot.bay, tri)
            part = kit.export(m, key, folder)
            parts.append(part)
            catalog[spec] = key, tri
        key, tri = catalog[spec]
        if slot.bay.holes:
            check(slot.bay, tri)
        fitted.append(slot)
        placements.append([key, slot.pose()])
        detail.update(key=key)
    survey.independent(fitted)
    summary = dict(
        sites=len({r["block"] for r in rows if "key" in r}),
        hosts=len({r["address"] for r in rows if "key" in r}),
        assets=len(parts),
        placements=len(placements),
        pieces=dict(Counter(r["band"] for r in rows if "key" in r)),
        excluded=dict(Counter(r["excluded"] for r in rows if "excluded" in r)),
        triangles=sum(p["triangles"] for p in parts),
    )
    return dict(
        parts=parts, placements=placements, summary=summary, rows=rows, services=list(offers.values())
    )


def _preview(data, poses):
    """Include the new deck pieces before they enter the signed manifest."""
    names = list(data["block_part_ids"])
    rows = list(data["instances"])
    keys = {name: i for i, name in enumerate(names)}
    for key, pose in poses:
        if key not in keys:
            keys[key] = len(names)
            names.append(key)
        rows.append([keys[key], 0, *pose])
    return dict(data, block_part_ids=names, instances=rows)


def extend(district, data, pieces, poses):
    """Extend the removable Works batch, keeping every old local walk index."""
    from ...quarters.publish import packed

    preview = _preview(data, poses)
    reserved = ([a, *p, b] for (a, b), p in district.resident_approaches.items())
    result = stage(
        district.work,
        preview,
        district.jobs,
        plans=district.plans,
        folders=district.folders,
        reserved=reserved,
    )
    services = result["services"]
    mounts = result["placements"]
    if services:
        stops.prove(_preview(preview, mounts), district.jobs, services, mounts, district.folders)
        jobs = {r["bid"]: r for r in district.jobs}
        plans = {r["bid"]: r for r in district.plans}
        for record in services:
            bid = record["bid"]
            stops.append(jobs[bid], record, plans[bid])
    pieces.extend(result["parts"])
    poses.extend(mounts)
    summary = dict(result["summary"], counters=len(services))
    (district.work / "foundry_walls.json").write_bytes(
        packed(dict(summary=summary, rows=result["rows"], services=services))
    )
    print("Foundry returns", summary, flush=True)
    return summary
