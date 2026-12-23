"""Replay ordinary city blocks against Meridian's installed collision sources.

Use verify(blocks, folders=[...]) or run this module from the repository root.
All poses and feet are absolute right-handed site metres. No draft town, design
graph, editor, or cooked assets are required.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

from ..quarters import survey
from ..urban_blocks.plans import Axis
from ..urban_blocks.verify import layout
from ..urban_blocks.verify.assembly import placements
from ..urban_blocks.verify.geometry import matrix, rounded
from ..urban_blocks.verify.replay import RADIUS, measure
from ..urban_blocks.verify.scene import Frame
from ._walk_scene import District
from . import vendors

SITE = Frame(SimpleNamespace(basis=Axis(0.0, 0.0, 0.0), ground=0.0))


def _add(rows, label):
    return [(k, [0, 0, *p], f"{label}[{i}]") for i, (k, p) in enumerate(placements(rows))]


def _read(source):
    if isinstance(source, dict) and "blocks" in source:
        header, blocks = source, source["blocks"]
    else:
        header, blocks = {}, [source] if isinstance(source, dict) else source
    if not isinstance(blocks, (list, tuple)) or not all(isinstance(b, dict) for b in blocks):
        raise ValueError("Expected a block mapping or an array of block mappings")
    removed = set()
    for group in [header, *blocks]:
        for row in group.get("removed", ()):
            if type(row) is not int or row < 0 or row in removed:
                raise ValueError(f"Invalid or repeated original removal {row}")
            removed.add(row)
    additions = _add(header.get("placements", ()), "shared")
    jobs = {}
    for block in blocks:
        bid = block["bid"]
        if type(bid) is not int or bid < 0 or bid in jobs:
            raise ValueError(f"Invalid or repeated block ID {bid}")
        rows = _add(block["placements"], f"block[{bid}].placement")
        walks = layout.walks(SimpleNamespace(frame=SITE, block=bid), block)
        if len(walks) != len(block["walks"]):
            raise ValueError(f"Walk in wrong block {bid}")
        labels = block.get("labels", [f"{bid}/g{w.group}/walk[{w.index}]" for w in walks])
        if (
            len(labels) != len(walks)
            or not isinstance(labels, (tuple, list))
            or not all(isinstance(n, str) and n for n in labels)
        ):
            raise ValueError(f"Expected one text label for each walk in {bid}")
        jobs[bid] = (rows, walks, labels)
        additions.extend(rows)
    if not jobs:
        raise ValueError("No blocks to test")
    return jobs, additions, removed, header.get("concourse_floors", ())


def _label(scene, result, walks, labels):
    """Keep indices on shared failing legs even if only one leg was physically swept."""
    failed = set()
    for issue in result["failures"]:
        if issue["kind"] == "reach":
            issue["index"] = issue.pop("label")
            issue["section"] = len(walks[issue["index"]].points) * 3 - 1
        if issue["kind"] == "unsupported" and issue["gap_m"] is not None:
            _, face = scene.ray(np.asarray(issue["point"]) + [0, 0, 0.42], [0, 0, -1], 1.03)
            if face is not None:
                issue["owner"] = scene.who(face)
        for ref in issue.get("routes", [issue]):
            i = ref["index"]
            failed.add(i)
            ref["label"] = labels[i]
            j = ref["segment"] = (ref["section"] - 5) // 3
            ref["from_xyz"], ref["to_xyz"] = map(rounded, walks[i].points[j : j + 2])
    return failed


def _doors(district, rows, walks, failed):
    """Associate real, transformed door apertures with their crossing routes.

    An endpoint exactly at the sill is acceptable if the body proceeds into
    the room. A path running parallel to the aperture does not test it.
    """
    a = np.concatenate([w.points[:-1] for w in walks])
    b = np.concatenate([w.points[1:] for w in walks])
    index = np.repeat(np.arange(len(walks)), [len(w.points) - 1 for w in walks])
    for key, row, address in rows:
        doors = district.spec.get(key, {}).get("doors", ())
        if not doors:
            continue
        turn = matrix(row[5])
        for number, door in enumerate(doors):
            centre = np.asarray(door["point"]) @ turn + row[2:5]
            face = (np.asarray(door["facing"]) @ turn)[:2]
            norm = np.linalg.norm(face)
            if norm < 1.0e-5:
                raise ValueError(f"Invalid door normal on {key}")
            face = face / norm
            # Allow up to 1 mm of registration rounding, without relaxing
            # physical tests. All body and floor checks use the raw points.
            left = (a[:, :2] - centre[:2]) @ face
            right = (b[:, :2] - centre[:2]) @ face
            cross = (np.maximum(left, right) >= -0.001) & (np.minimum(left, right) < -0.001)
            ids = np.flatnonzero(cross)
            t = np.clip(left[ids] / (left[ids] - right[ids]), 0.0, 1.0)
            offset = a[ids] + (b[ids] - a[ids]) * t[:, None] - centre
            lateral = abs(offset[:, :2] @ [-face[1], face[0]])
            touched = (lateral + RADIUS <= door["width_m"] * 0.5 + 0.001) & (abs(offset[:, 2]) <= 0.16)
            walked = sorted(set(map(int, index[ids[touched]])))
            clear = [i for i in walked if i not in failed]
            yield dict(
                address=address,
                mesh=key,
                door=number,
                role=door["role"],
                point=rounded(centre),
                status="usable" if clear else "failed_route" if walked else "untested",
                walks=walked,
                clear_walks=clear,
            )


def _block(district, bid, rows, walks, labels):
    scene = district.scene(walks)
    result = measure(scene, walks)
    failed = _label(scene, result, walks, labels)
    # Shared and adjacent buildings can have doors along the same approach.
    external = [
        (h.key, [0, 0, *h.part.pose], h.part.plot)
        for h in scene.host
        if h.part.plot.startswith(("shared[", "block[")) and not h.part.plot.startswith(f"block[{bid}].")
    ]
    doors = list(_doors(district, rows + external, walks, failed))
    result.update(
        bid=bid,
        ok=not failed,
        labels=labels,
        failed_walks=sorted(failed),
        usable_walks=[i for i in range(len(walks)) if i not in failed],
        doors=doors,
        usable_doors=sum(d["status"] == "usable" for d in doors),
        untested_doors=sum(d["status"] == "untested" for d in doors),
        mesh_counts=dict(scene.kinds),
        triangles=len(scene.tri),
    )
    return result


def _concourse(district, rows, bids):
    """Check station walks in the final street scene without renumbering local routes."""
    from .crossings_grade import floor_gaps

    reports = []
    for i, row in enumerate(rows):
        if row[0] not in bids or row[1] != 13:
            continue
        walk = layout.Walk(i, row[1], np.asarray(row[2:], float).reshape(-1, 3), None)
        scene = district.scene([walk])
        audit = measure(scene, [walk])
        gaps = [[j, float(s), float(t)] for j, s, t in floor_gaps(scene, walk.points)]
        reports.append(dict(bid=row[0], walk=i, gaps=gaps, ok=not audit["failures"] and not gaps,
                            **audit))
    return reports


def verify(blocks, *, folders=(), base=True, inspect=None, shared_walks=()):
    """Test a mapping, list, or {"blocks":[...]} as one simultaneously installed batch."""
    jobs, additions, removed, floors = _read(blocks)
    refits = blocks.get("span_refits",()) if isinstance(blocks,dict) else ()
    fixtures = blocks.get("fixture_refits", ()) if isinstance(blocks, dict) else ()
    district = District(folders, additions, removed, floors, base, refits=refits, fixtures=fixtures)
    reports = [_block(district, bid, *job) for bid, job in jobs.items()]
    local = blocks.get("blocks", [blocks]) if isinstance(blocks,dict) else blocks
    for job, report in zip(local, reports, strict=True):
        places = job.get("activity", ())
        for place in places:
            i = place["walk"]
            if (place["block"] != job["bid"] or type(i) is not int or i<0 or i>=len(job["walks"]) or
                    job["walks"][i][1] not in (14,15) or i not in report["usable_walks"]):
                raise ValueError(f"Invalid public walk for {place['id']}")
        issues = vendors.validate(district, places)
        report.update(activity_places=len(places), activity_slots=sum(len(p["slots"]) for p in places),
                      activity_failures=issues, ok=report["ok"] and not issues)
    stations = _concourse(district, shared_walks, jobs)
    if inspect is not None:
        inspect(district)
    changed = list(district.assets.changed())
    if changed:
        raise ValueError(f"Sources changed during verification: {changed[:3]}")
    totals = {
        name: sum(r[name] for r in reports)
        for name in (
            "route_count",
            "sweeps",
            "sweeps_blocked",
            "activity_places",
            "activity_slots",
            "floor_samples",
            "steps_lost",
            "zero_steps",
        )
    }
    # One shared aperture may be crossed from both adjoining blocks.
    statuses = defaultdict(set)
    for block in reports:
        for door in block["doors"]:
            statuses[door["address"], door["door"]].add(door["status"])
    totals["usable_doors"] = sum("usable" in value for value in statuses.values())
    totals["untested_doors"] = sum(value == {"untested"} for value in statuses.values())
    totals["failed_doors"] = len(statuses) - totals["usable_doors"] - totals["untested_doors"]
    totals["unreachable"] = sum(r["counters"]["missed"] for r in reports)
    totals["usable_walks"] = sum(len(r["usable_walks"]) for r in reports)
    return dict(
        ok=all(r["ok"] for r in reports) and all(r["ok"] for r in stations),
        stations=stations,
        base=base,
        blocks=reports,
        **totals,
        removed=len(removed),
        added=len(additions),
        scene=dict(district.counts),
        changed_legacy_sources=district.source_changes,
    )


def installed(indices):
    """Rebuild just the requested published walks with the complete level-three context."""
    doc, _ = layout.read(survey.source("quarters"))
    stops = dict(doc.get("counters", ()))
    rows = defaultdict(lambda: dict(placements=[], walks=[], counters=[], labels=[]))
    for i in indices:
        if type(i) is not int or not 0 <= i < len(doc["walks"]):
            raise ValueError(f"Invalid installed walk {i}")
        r = doc["walks"][i]
        block = rows[r[0]]
        block["bid"] = r[0]
        if i in stops:
            block["counters"].append([len(block["walks"]), stops[i]])
        block["walks"].append(r)
        block["labels"].append(f"installed[{i}]")
    keys = doc["block_part_ids"]
    extra = []
    for row in doc["instances"]:
        if len(row) != 6:
            raise ValueError("Published fixture needs an unsupported extended pose")
        extra.append([keys[row[0]], row[2:]])
    return dict(
        blocks=list(rows.values()),
        placements=extra,
        removed=[r[0] for r in doc.get("renewal", {}).get("rows", ())],
        concourse_floors=doc.get("concourse_floors", ()),
        span_refits=doc.get("span_refits", ()),
        fixture_refits=doc.get("fixture_refits", ()),
    )


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", nargs="?", type=Path)
    p.add_argument("--folder", action="append", type=Path, default=[])
    p.add_argument("--installed-walk", type=int, action="append", default=[])
    p.add_argument("--json", type=Path)
    args = p.parse_args(argv)
    if bool(args.source) == bool(args.installed_walk):
        p.error("Supply a block file or one or more --installed-walk indices")
    try:
        source = json.loads(args.source.read_bytes()) if args.source else installed(args.installed_walk)
        result = verify(source, folders=args.folder)
        report = json.dumps(result, allow_nan=False, indent=2)
        if args.json:
            args.json.write_text(report + "\n")
            print(json.dumps({k: v for k, v in result.items() if k != "blocks"}))
        else:
            print(report)
        return 0 if result["ok"] else 1
    except (ValueError, TypeError, KeyError, IndexError, OSError) as error:
        print(f"Incomplete input: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
