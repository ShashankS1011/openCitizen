"""Lay forecourt finishes on existing elevated streets without changing their grade."""

from __future__ import annotations

from ...quarters.publish import packed
from ...urban_blocks import kit
from ..roadside import fittings
from . import inlay, plan, survey


def compose(surfaces, batch, furniture):
    paths = plan.lines(batch)
    parts, poses, rows = {}, [], []
    for site in surfaces:
        p = plan.draw(site, paths[site.bid], furniture)
        if p is None:
            continue
        if p.key in parts:
            raise ValueError(("Repeated forecourt", site.bid))
        parts[p.key] = p
        rows.append(
            dict(
                bid=p.bid,
                zone=p.zone,
                role="parvis",
                first=len(poses),
                pose=p.pose,
                floor=round(p.surface.area, 2),
                avenue=round(p.path.area, 2),
                doors=round(p.porches.area, 2),
                courts=round(p.garden.area, 2),
                drains=round(p.drains.area, 2),
                inlays=len(p.circles),
                studs=len(p.anchors),
            )
        )
        poses.append([p.key, p.pose])
    return parts, poses, rows


def export(folder, parts):
    for key, p in parts.items():
        m = kit.studio()
        inlay.decorate(m, p)
        rec = kit.export(m, key, folder)
        if (
            rec["collision_triangles"]
            or rec["lights"]
            or rec["bounds_min"][2] < 0.005
            or rec["bounds_max"][2] > 0.031
        ):
            raise ValueError(("Surface must lie flush on the existing ground", key))
        yield rec


def install(district, data, hosts, batch, furniture):
    # Survey first. Importing tools must see exactly the same shell as the survey.
    surfaces = survey.surface(data, district.folders, hosts)
    parts, poses, settings = compose(surfaces, batch, furniture)
    if not parts:
        return
    first = fittings.extend(district, data, parts, poses, settings, export)
    for n, (key, pose) in enumerate(poses):
        row = data["instances"][first + n]
        if row[1] or data["block_part_ids"][row[0]] != key or row[2:] != pose:
            raise ValueError(("Displaced parvis", first + n, key))
    summary = {
        name: round(sum(site[name] for site in settings), 2)
        for name in ("floor", "avenue", "doors", "courts", "drains", "inlays", "studs")
    }
    summary["sites"] = len(poses)
    (district.work / "forecourts.json").write_bytes(
        packed(dict(first=first, summary=summary, sites=settings))
    )
    print("Tower paving", summary, flush=True)
    return settings
