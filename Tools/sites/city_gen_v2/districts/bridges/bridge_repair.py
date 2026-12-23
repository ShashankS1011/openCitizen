"""Fit existing Meridian NEXT skyways to surveyed receivers, in site metres.

The signed quarter layout owns the rigid changes. This module never edits the source
tape, installed streets or quarter layout. Add the returned parts to the Works
manifest and append its placements after the shared concourse entries.
"""

from __future__ import annotations
from collections import Counter, defaultdict
import json
from pathlib import Path

import numpy as np

from Tools.sites.city_gen_v2.quarters import renewal
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources
from .bridge_assembly import solve
from .bridge_refits import changes as changes, positioned
from .bridge_scan import survey_all
from .bridge_surfaces import variants


def preview(work, assemblies, jobs, omitted, approaches, *, films=()):
    """Build a survey-only layout from the district after its raised kerbs have been fitted."""
    from Tools.sites.city_gen_v2.quarters.publish import MASTER, Site, read, LAYOUT
    from Tools.sites.city_gen_v2.urban_blocks import concourse, night_market, surveys

    plan = read(Path(work) / "finished" / LAYOUT.name)
    catalogue = read(MASTER)
    floors, entries, walks = concourse.set_out(
        Site(catalogue), catalogue, sections=[job["bid"] for job in jobs])
    plan["concourse_floors"] = floors
    plan["walks"].extend(walks)
    plan["renewal"] = renewal.load().retire({701: night_market.RETIRE, **omitted}).document()
    names = plan["block_part_ids"]
    known = {key: i for i, key in enumerate(names)}
    if entries and assemblies["placements"][-len(entries) :] != entries:
        raise ValueError("Missing shared concourse entries in the Works survey")
    for key, pose in assemblies["placements"]:
        if key.startswith("ub49_span_"):
            raise ValueError("Remove previous bridge bearings before repeating their survey")
        if key not in known:
            known[key] = len(names)
            names.append(key)
        plan["instances"].append([known[key], 0, *pose])
    for town in kit.projects():
        surveys.apply(plan, town)
    for job in jobs:
        plan["walks"].extend(job["walks"])
    plan.setdefault("survey_walks", []).extend(films)
    plan["walkways"] = {
        "approaches": [
            dict(points=[a, *bends, b], closed=False) for (a, b), bends in approaches.items()
        ]
    }
    return plan


def _tiles(parts, folder):
    """One paired Works mesh per occupied tile. Keep all members of a span together."""
    folder.mkdir(exist_ok=True, parents=True)
    batches = defaultdict(list)
    by_span = {}
    for key, p in sorted(parts.items()):
        if key[0] not in by_span:
            mid = p.end.put([-0.5 * p.end.length, 0.0, 0.0])
            by_span[key[0]] = tuple(np.floor(mid[:2] / 400.0).astype(int))
        batches[by_span[key[0]]].append(p)
    records, placements, names = [], [], {}
    for (x, y), batch in sorted(batches.items()):
        label = f"ub49_span_{'w' if x<0 else 'e'}{abs(x)}_{'s' if y<0 else 'n'}{abs(y)}"
        points = np.vstack([p.tri.reshape((-1, 3)) for p in batch])
        centre = np.round(0.5 * (points.min(0) + points.max(0)), 3)
        mesh = kit.studio()
        for part in batch:
            for slot, faces in part.groups.items():
                mesh.mesh.faces[slot].extend(part.end.put(faces) - centre)
            names[part.address] = label
        doc = kit.export(mesh, label, folder, study=False)
        if not doc["collision_triangles"]:
            raise ValueError("Missing bridge collision proxy " + label)
        records.append(doc)
        placements.append([label, [*centre.tolist(), 0.0]])
    return records, placements, names


def _report(city, active, bridges, pieces, seats, names, retry, issues, hold):
    result = []
    for sp in bridges:
        ends = []
        for e in sp.ends:
            slot = sp.number, e.side
            p = pieces.get(slot)
            q = seats.get(slot)
            tip = e.origin.round(5).tolist()
            record = dict(
                slot=e.side,
                host=e.host,
                row=e.address,
                tip=tip,
                receiving_meshes=[k for k, r in variants(city, active, e.host)],
                method=q.mode if q is not None and slot not in issues else "unresolved",
            )
            if q is not None:
                record["bearings"] = e.put(q.points).round(5).tolist()
            if p is not None:
                record.update(
                    part=names[slot],
                    deck_m=round(p.length, 5),
                    termination=p.closure,
                    half_width_m=round(p.end.section.half, 5),
                )
            if slot in retry:
                record["first_conflict"] = retry[slot]
            if slot in issues:
                record["unresolved"] = issues[slot]
            ends.append(record)
        entry = dict(
            span=sp.number,
            rows=[sp.first, sp.last],
            key=sp.key,
            preserved_span_m=round(sp.ends[0].length, 5),
            ends=ends,
        )
        if sp.ends[0].section.family == "walk":
            entry["undertray"] = names.get((sp.number, 2))
            if (sp.number, 2) in hold:
                entry["undertray_conflict"] = hold[sp.number, 2]
        result.append(entry)
    return result


def _finish(work, layout, assets, active, bridges, adjustments, profiles, refit):
    values = solve(assets, layout, active, bridges, profiles, verify_stock=refit)
    pieces, seats, issues, hold, retry, sweeps = values
    changed = list(assets.changed())
    if changed:
        raise ValueError(("Sources changed during bridge survey", changed[:3]))
    parts, placements, names = _tiles(pieces, Path(work) / "meridian_works")
    records = _report(assets.city(), active, bridges, pieces, seats, names, retry, issues, hold)
    unresolved = [
        dict(span=n, side=side, reason=why) for (n, side), why in sorted({**issues, **hold}.items())
    ]
    methods = Counter(e["method"] for row in records for e in row["ends"])
    moved = {r[0] for r in adjustments}
    summary = dict(
        spans=len(bridges),
        endpoints=2 * len(bridges),
        attached=2 * len(bridges) - len(issues),
        retained=methods["nested"],
        fitted=sum(k[1] != 2 for k in pieces),
        shifted_spans=sum(sp.first in moved for sp in bridges),
        undertrays=sum(k[1] == 2 for k in pieces),
        alternatives=len(retry),
        protected_sweeps=sweeps,
        validated_stock_envelopes=len(bridges) if refit else 0,
        shifted_rows=len(adjustments),
        parts=len(parts),
        methods=dict(sorted(methods.items())),
        terminations=dict(sorted(Counter(p.closure for p in pieces.values() if p.slot != 2).items())),
        triangles=sum(r["triangles"] for r in parts),
        collision_triangles=sum(r["collision_triangles"] for r in parts),
        unresolved=len(unresolved),
    )
    return dict(
        parts=parts,
        placements=placements,
        changes=adjustments,
        records=records,
        unresolved=unresolved,
        summary=summary,
    )


def stage(work, layout, *, folders=(), overrides=None, refit=True):
    """Generate paired structural bearings. No playable routes or doors are registered.

    Pass a complete survey layout or the result of preview(). The default uses
    the same translations as changes(), whether or not the street overlay
    has been applied yet. The optional overrides map is for staged tower checks
    only, by immutable base row to absolute (x,y,uniform_scale) in site metres.
    """
    if isinstance(layout, (str, Path)):
        layout = json.loads(Path(layout).read_bytes())
    assets = Sources(folders)
    for path in (renewal.INDEX, renewal.ENVELOPES, renewal.INTERACTIONS):
        assets.watch(path)
    city = assets.city()
    active = list(assets.active())
    for i, (x, y, scale) in (overrides or {}).items():
        k, row = active[i]
        if (
            len(row) not in (6, 9)
            or any(row[6:8])
            or not np.isfinite([x, y, scale]).all()
            or scale <= 0.0
        ):
            raise ValueError(f"Invalid staged receiver transform {i}")
        active[i] = (k, [*row[:2], x, y, *row[4:6], 0.0, 0.0, scale])
    bridges, adjustments = positioned(city, active, refit)
    retired = {r[0] for r in layout.get("renewal", {}).get("rows", ())}
    for sp in bridges:
        if retired.intersection({*range(sp.first, sp.last + 1), *(e.host for e in sp.ends)}):
            raise ValueError(f"Removed span or bridge receiver {sp.number}")
    profiles = survey_all(assets, city, active, bridges)
    return _finish(work, layout, assets, active, bridges, adjustments, profiles, refit)
