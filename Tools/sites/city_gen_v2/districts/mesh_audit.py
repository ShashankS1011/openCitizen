"""Export and walk ordinary Meridian lots on CPU, without publishing a city.

    python3 -m Tools.sites.city_gen_v2.districts.mesh_audit --out audit.json

One Source plans every eligible lot with the same retirements, even for --only.
Each batch installs only its own new work against the retained base. No other
new batches, Quarters overlay, cross-street links, kerb changes or engine cook
are tested. A pass does not replace districts.publish or a gameplay test.

Use --resume with the same inputs to continue after the last complete batch.
Use --only BID with a new output to replay the entire batch surrounding BID.
"""
from __future__ import annotations

import argparse
from collections import Counter
import gc
import hashlib
import json
import math
from pathlib import Path
import tempfile
import time
import traceback

from ..quarters import renewal, survey as city
from ..urban_blocks import kit
from . import construction, journeys, pedestrian, thresholds, verify_walks, walkways
from .survey import Source


SCOPE = ("Lot meshes and walks against the retained base plus new work in the same batch. "
         "Excludes other batches, Quarters overlays, crossings, kerb updates and cooked assets.")
MAX_AREA = 42000.0
# Leave room for the largest individual part between size checks. Exceptionally
# large lots get their own batch, never an arbitrary reduction in mesh quality.
MAX_BYTES = 128_000_000


def batches(source, size, only=None):
    """Deterministic adjacent clusters. A targeted replay keeps the original peers."""
    pending = set(source.buildable)
    targets = pending.copy() if only is None else set(only)
    if size < 1 or not targets or not targets <= pending:
        raise ValueError("Choose eligible ordinary addresses and a positive batch size")
    groups = []
    rows = source.rows
    while pending:
        seed = min(pending)
        group = [seed]
        pending.remove(seed)
        area = rows[seed]["area"]
        while len(group) < size:
            candidates = {n for bid in group for n, *_ in rows[bid]["adjacent"]
                          if n in pending and area + rows[n]["area"] <= MAX_AREA}
            if not candidates:
                break
            n = min(candidates, key=lambda k: (math.dist(rows[seed]["centre"], rows[k]["centre"]), k))
            group.append(n)
            pending.remove(n)
            area += rows[n]["area"]
        if targets.intersection(group):
            groups.append(group)
    return groups


def _fingerprint(source, folders, retired, floors, graph, groups):
    """Pin the plans, loaded generator code and resolved asset revisions on resume."""
    stamp = hashlib.sha256(renewal.encoded([source.rows, retired, floors, graph, groups,
                                            renewal.load().basis]))
    base = Path(__file__).resolve().parents[1]
    for path in sorted(base.rglob("*.py")) + [city.SOURCE / "SpaceSite.cpp"]:
        stamp.update(str(path).encode())
        stamp.update(path.read_bytes())
    # The installed city is many GB. Match Sources.watch's revision checks
    # instead of reading every unrelated mesh into memory at startup.
    paths = set(city.files(*folders).values())
    for parent in {p.parent for p in paths}:
        paths.update(parent.glob("*.json"))
    for path in sorted(paths):
        stat = path.stat()
        stamp.update(renewal.encoded([str(path), stat.st_size, stat.st_mtime_ns, stat.st_ino]))
    return stamp.hexdigest()


def _context(jobs, retired):
    """fit() accepts a list, not a header. Carry other retirements on a copy."""
    active = [row for job in jobs for row in job["removed"]]
    if len(set(active)) != len(active) or not set(active) <= set(retired):
        raise ValueError("Inconsistent retirement rows")
    first = dict(jobs[0], removed=[*jobs[0]["removed"], *sorted(set(retired) - set(active))])
    return [first, *jobs[1:]]


class _Oversized(Exception):
    pass


def _stage(source, row, folder, parts):
    """Discard the town after exporting all production geometry for this lot."""
    bid = row["bid"]
    row["stage"] = "plan"
    district = source.plan(bid)
    row.update(zone=district.site.district, form=district.key, gates=len(district.site.entries_used))
    row["stage"] = "construction"
    g = construction.full(district)
    b = g.block
    if issues := b.town.validate():
        raise ValueError(issues[:3])
    row["stage"] = "journeys"
    job = journeys.document(g)
    if not job["walks"]:
        raise ValueError("No public routes")
    row.update(routes=len(job["walks"]), placements=len(job["placements"]), removed=len(job["removed"]))
    plan = dict(bid=bid, z=district.site.z, gates=list(district.site.entries_used))
    row["stage"] = "export"

    def record(part):
        key = part["id"]
        if key in parts:
            raise ValueError(f"Duplicate export {key}")
        parts[key] = part
        if sum(p.stat().st_size for p in folder.glob("*.glb")) > MAX_BYTES:
            raise _Oversized(f"Staged mesh budget exceeded at {key}")

    for part in construction.export_parts(b, folder):
        record(part)
    for key, build in construction.shared([b]):
        if key not in parts:
            mesh = kit.studio()
            build(mesh)
            record(kit.export(mesh, key, folder))
    return job, plan


def _exception(row, error):
    trace = traceback.extract_tb(error.__traceback__, limit=-5)
    row.update(ok=False, error=f"{type(error).__name__}: {str(error)[:700]}",
               trace=[f"{Path(f.filename).name}:{f.lineno} {f.name}" for f in trace])


def _check(row, job, plan, check, graph):
    """Keep exact collision witnesses. Do not retain successful per-sweep arrays."""
    bid = row["bid"]
    if check["bid"] != bid or check["route_count"] != row["routes"]:
        raise ValueError("Collision result disagrees with generated walks")
    doors = [d for d in check["doors"] if d["address"].startswith(f"block[{bid}].")]
    bad = [d for d in doors if d["status"] != "usable"]
    row.update(sweeps=check["sweeps"], floor_samples=check["floor_samples"],
               usable_walks=len(check["usable_walks"]), usable_doors=len(doors)-len(bad),
               missed=check["counters"]["missed"], blocked=check["sweeps_blocked"],
               lost=check["steps_lost"], zero_steps=check["zero_steps"])
    if not check["ok"] or row["missed"] or bad:
        row.update(stage="collision", failures=check["failures"], failed_walks=check["failed_walks"],
                   activity_failures=check.get("activity_failures",[]),
                   doors=bad, error="Unusable walk, counter or door")
        return
    if graph:
        row["stage"] = "graph"
        layout = dict(walks=job["walks"], street_links=[])
        local = dict(ok=check["ok"], base=True, blocks=[check], unreachable=row["missed"],
                     failed_doors=len(bad))
        index = walkways.build(layout, [job], [plan], local)
        network = pedestrian.graph(layout, index)
        row.update(edges=len(network["edges"]) // 2, portals=len(network["portals"]))
    row.update(stage="complete", ok=True)


def _batch(source, rows, folder, folders, retired, floors, graph):
    jobs, plans, parts = [], [], {}
    for row in rows:
        job, plan = _stage(source, row, folder, parts)
        jobs.append(job)
        plans.append(plan)
    (folder / "inventory.json").write_bytes(renewal.encoded(dict(parts=list(parts.values()))))
    roots = (*folders, folder)
    scoped = _context(jobs, retired)
    for row in rows:
        row["stage"] = "thresholds"
    changes = thresholds.fit(scoped, folders=roots)
    for row in rows:
        row.update(stage="collision", fitted=[edit[1:] for edit in changes if edit[0] == row["bid"]])
    report = verify_walks.verify(dict(blocks=scoped, concourse_floors=floors), folders=roots)
    if not report["base"] or report["removed"] != len(retired):
        raise ValueError("Missing base placements or retirement rows")
    for row, job, plan, check in zip(rows, jobs, plans, report["blocks"], strict=True):
        try:
            _check(row, job, plan, check, graph)
        except MemoryError:
            raise
        except Exception as exc:
            _exception(row, exc)
    return dict(ids=[r["bid"] for r in rows], parts=len(parts),
                bytes=sum(p.stat().st_size for p in folder.iterdir()),
                changed_legacy_sources=report["changed_legacy_sources"])


def _inspect(source, ids, work, folders, retired, floors, graph):
    """Clean up all GLBs before a retry. Never silently lose a failed lot."""
    start = time.monotonic()
    rows = [dict(bid=bid, ok=False, batch=ids) for bid in ids]
    try:
        with tempfile.TemporaryDirectory(prefix="mesh-audit-", dir=work) as temp:
            info = _batch(source, rows, Path(temp), folders, retired, floors, graph)
        info["seconds"] = round(time.monotonic() - start, 3)
        return rows, [info]
    except MemoryError:
        raise
    except Exception as exc:
        if isinstance(exc, OSError) and not isinstance(exc, FileNotFoundError):
            raise
        stage = next((r["stage"] for r in reversed(rows) if "stage" in r), "batch")
        detail = dict(stage=stage)
        _exception(detail, exc)
        capacity = isinstance(exc, _Oversized)
    if len(ids) == 1:
        rows[0].update(detail)
        return rows, [dict(ids=ids, **detail)]
    mid = len(ids) // 2
    rows, groups = [], []
    for half in (ids[:mid], ids[mid:]):
        subrows, subgroup = _inspect(source, half, work, folders, retired, floors, graph)
        rows.extend(subrows)
        groups.extend(subgroup)
    # A failure that only appears with neighbours is still a failure.
    if all(r["ok"] for r in rows) and not capacity:
        for row in rows:
            row.update(detail, batch=ids)
    return rows, [dict(ids=ids, split=True, **detail), *groups]


def _save(out, report):
    rows = report["blocks"]
    n = sum(row["ok"] for row in rows)
    totals = {key: sum(r.get(key, 0) for r in rows) for key in
              ("routes", "usable_walks", "sweeps", "blocked", "floor_samples", "lost",
               "zero_steps", "usable_doors", "missed", "edges", "portals")}
    totals.update(attempted=len(rows), ok=n, fail=len(rows)-n,
                  failures=Counter(r["stage"] for r in rows if not r["ok"]),
                  fitted=sum(len(r.get("fitted", ())) for r in rows))
    report["totals"] = totals
    with tempfile.NamedTemporaryFile(dir=out.parent, delete=False) as fp:
        tmp = Path(fp.name)
        try:
            fp.write(renewal.encoded(report))
            fp.flush()
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    tmp.replace(out)
    print(f"{len(rows)}/{report['target']} lots, {n} passed, {len(rows)-n} failed", flush=True)


def run(out, observations=None, only=None, *, folders=(), size=6, graph=True, resume=False):
    out = Path(out)
    folders = tuple(Path(folder).resolve() for folder in folders)
    if out.exists() and not resume:
        raise FileExistsError(f"Choose a new output or use --resume for {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    ids = sorted(b["block_id"] for b in city.chunks(json.loads(city.GEOMETRY.read_bytes()), "terraces"))
    print(f"Surveying {len(ids)} addresses", flush=True)
    source = Source(ids, observations, folders=folders)
    groups = batches(source, size, only)
    retired = renewal.load().retire(source.omitted).rows if source.omitted else ()
    floors = json.loads(city.source("quarters").read_bytes())["concourse_floors"]
    key = _fingerprint(source, folders, retired, floors, graph, groups)
    target = sum(map(len, groups))
    if out.exists():
        report = json.loads(out.read_bytes())
        done = report["done"]
        expected = [bid for group in groups[:done] for bid in group]
        if (report["revision"] != key or not 0 <= done <= len(groups)
                or [r["bid"] for r in report["blocks"]] != expected):
            raise ValueError("Changed inputs or inconsistent checkpoint. Start a new report.")
    else:
        report = dict(status="running", scope=SCOPE, revision=key, surveyed=len(ids), graph=graph,
                      eligible=len(source.buildable), target=target, retired=len(retired), done=0,
                      groups=groups, batch_size=size, folders=list(map(str, folders)),
                      observations=str(observations) if observations else None, blocks=[], batches=[])
        _save(out, report)
    for group in groups[report["done"]:]:
        rows, info = _inspect(source, group, out.parent, folders, retired, floors, graph)
        report["blocks"].extend(rows)
        report["batches"].extend(info)
        report["done"] += 1
        for row in rows:
            if not row["ok"]:
                print(f"FAIL {row['bid']} {row['stage']} {row['error']}", flush=True)
        if report["done"] == len(groups):
            report["status"] = "complete"
        _save(out, report)
        gc.collect()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--observations", type=Path)
    parser.add_argument("--folder", type=Path, action="append", default=[])
    parser.add_argument("--only", type=int, nargs="+", help="Replay the full batches containing these IDs")
    parser.add_argument("--batch-size", type=int, default=6)
    parser.add_argument("--no-graph", action="store_true", help="Skip local pedestrian graph checks")
    parser.add_argument("--resume", action="store_true", help="Reuse completed batches of the same run")
    args = parser.parse_args()
    if args.observations and args.observations.resolve() == args.out.resolve():
        parser.error("Choose a separate output for the report")
    result = run(args.out, args.observations, args.only, folders=args.folder, size=args.batch_size,
                 graph=not args.no_graph, resume=args.resume)
    return int(bool(result["totals"]["fail"]))


if __name__ == "__main__":
    raise SystemExit(main())
