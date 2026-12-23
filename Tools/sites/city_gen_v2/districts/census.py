"""Measure ordinary Meridian plans in their full city context, one block at a time.

    python3 -m Tools.sites.city_gen_v2.districts.census --out /tmp/reach.json

Add --footprints to retain map layers for districts.atlas. Pass --observations
for a recent districts.habitat JSON. Use --only 416 417
to replay those addresses with the same surrounding buildings and approaches
as the full run. This measures plans and their routes. Use verify_walks after
export to test actual mesh collision.
"""
from __future__ import annotations

import argparse
from collections import Counter
import gc
import json
from pathlib import Path
import time
import traceback

from ..quarters import survey as city
from . import construction, habitat, journeys, measure
from .survey import Source


def inspect_lot(source, bid, traces, footprints=False):
    """Never retain a design, mesh or individual walk between iterations."""
    survey = source.rows[bid]
    rec = dict(bid=bid, zone=survey["zone"], trade=survey["trade"],
               form=source.briefs[bid]["form"], ok=False, ms={})
    start = last = time.perf_counter()

    def timed(stage):
        nonlocal last
        now = time.perf_counter()
        rec["ms"][stage] = round((now - last) * 1000, 2)
        last = now

    stage = "plan"
    try:
        district = source.plan(bid)
        if district is None:
            raise ValueError("Missing street plan")
        rec.update(gates=len(district.site.entries_used), doors=len(district.original),
                   retired=len(district.parcel.removed), supports=len(district.parcel.restored))
        timed(stage)
        stage = "construct"
        ground = construction.full(district)
        town = ground.block.town
        timed(stage)
        stage = "validate"
        issues = town.validate()
        if issues:
            raise ValueError(issues[0])
        timed(stage)
        stage = "measure"
        shapes = measure.area_shapes(ground)
        rec.update(measure.metrics(ground, shapes))
        if footprints:
            from .atlas import diagram
            rec["diagram"] = diagram(ground.d.site.axis, shapes)
        rec.update(occupied_pct=round(rec["areas"]["occupied"] * 100 / rec["areas"]["plot"], 3),
                   shelters=len(ground.block.outside.shelters),
                   square_stops=len(ground.block.outside.stands),
                   suspended_runs=len(ground.block.outside.spans),
                   upper_m2=round(town.floor(1).plate.area, 2) if town.stairs else 0.)
        timed(stage)
        stage = "journeys"
        job = journeys.document(ground)
        if not job["walks"]:
            raise ValueError("No public routes")
        rec.update(placements=len(job["placements"]), removed=len(job["removed"]),
                   routes=len(job["walks"]), counters=len(job["counters"]),
                   interior_walks=sum(w[1] == 16 for w in job["walks"]), ok=True)
        timed(stage)
    except MemoryError:
        raise
    except Exception as exc:
        timed(stage)
        first = exc.args[0] if exc.args else None
        issue = first[0] if isinstance(first, tuple) and first else first
        if not isinstance(issue, str) or len(issue) > 64:
            issue = type(exc).__name__
        rec.update(error=f"{stage} / {issue}", detail=str(exc)[:460])
        examples = traces.setdefault(rec["error"], [])
        if len(examples) < 2:
            frames = traceback.extract_tb(exc.__traceback__, limit=-6)
            stack = [f"{Path(f.filename).name}:{f.lineno} {f.name}" for f in frames]
            examples.append(dict(bid=bid, trace=stack, message=rec["detail"]))
    rec["seconds"] = round(time.perf_counter() - start, 4)
    return rec


def summarize(rows):
    """Count every failure. Weight land usage by surveyed area of passing lots."""
    passed = [r for r in rows if r["ok"]]
    counts = ("wings", "stairs", "shops", "benches", "banks", "passages", "gates",
              "routes", "placements", "removed", "counters", "supports", "doors",
              "shelters", "retired", "interior_walks")
    tallies = {k: sum(r[k] for r in passed) for k in counts}
    tallies["upper_m2"] = round(sum(r["upper_m2"] for r in passed), 2)
    areas = {k: round(sum(r["areas"][k] for r in passed), 2)
             for k in (passed[0]["areas"] if passed else ())}
    coverage = {k: round(100 * a / areas["plot"], 3) for k, a in areas.items() if k != "plot"}
    ratios = sorted(r["occupied_pct"] for r in passed)
    distribution = {str(p): ratios[round((len(ratios)-1) * p / 100)]
                    for p in (0, 10, 25, 50, 75, 90, 100) if ratios}
    return dict(attempted=len(rows), ok=len(passed), fail=len(rows)-len(passed),
                tallies=tallies, areas=areas, weighted_coverage=coverage, occupied_pcts=distribution,
                failures=Counter(r["error"] for r in rows if not r["ok"]),
                with_upper=sum(bool(r["stairs"]) for r in passed),
                with_passages=sum(bool(r["passages"]) for r in passed),
                multiple_gates=sum(r["gates"] > 1 for r in passed),
                no_new_wings=sum(not r["wings"] for r in passed),
                no_shops=sum(not r["shops"] for r in passed),
                occupied_ge80=sum(p >= 80 for p in ratios), occupied_ge90=sum(p >= 90 for p in ratios),
                seconds=round(sum(r["seconds"] for r in rows), 3))


def run(out, observations=None, only=None, footprints=False, *, folders=()):
    """Write compact, atomic checkpoints and return the final report."""
    start = time.perf_counter()
    ids = sorted(b["block_id"] for b in city.chunks(json.loads(city.GEOMETRY.read_bytes()), "terraces"))
    source = Source(ids, observations, folders=folders)
    targets = source.buildable if only is None else tuple(sorted(only))
    if not targets or len(set(targets)) != len(targets) or set(targets) - set(source.buildable):
        raise ValueError("Select distinct, eligible ordinary blocks")
    unbuilt = {k: "landmark" if k in habitat.FIXED else source.briefs[k]["form"]
               for k in ids if k not in source.buildable}
    meta = dict(buildable=len(source.buildable), requested=len(targets), proposed_pairs=len(source.pairs),
                source_seconds=round(time.perf_counter()-start, 2),
                scope="Planned routes and occupied areas before mesh export or collision verification")
    rows, traces = [], {}

    def save(status):
        by = {k: {v: summarize([r for r in rows if r[k] == v]) for v in sorted({r[k] for r in rows})}
              for k in ("zone", "form")}
        totals = summarize(rows)
        report = dict(status=status, surveyed=len(ids), meta=meta, unbuilt=unbuilt, totals=totals,
                      elapsed_s=round(time.perf_counter()-start, 2), traces=traces, blocks=rows, **by)
        out.parent.mkdir(parents=True, exist_ok=True)
        pending = out.with_suffix(out.suffix + ".tmp")
        pending.write_text(json.dumps(report, separators=(",", ":"), allow_nan=False) + "\n")
        pending.replace(out)
        print(f"{len(rows)}/{len(targets)} attempted, {totals['ok']} passed, {totals['fail']} failed",
              flush=True)
        return report

    for bid in targets:
        rows.append(inspect_lot(source, bid, traces, footprints))
        if len(rows) % 10 == 0:
            gc.collect()
        if len(rows) % 25 == 0 and len(rows) < len(targets):
            save("running")
    return save("complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observations", type=Path)
    parser.add_argument("--folder", type=Path, action="append", default=[])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", type=int, nargs="+")
    parser.add_argument("--footprints", action="store_true", help="Retain generated lot plans for the city map")
    args = parser.parse_args()
    if args.observations and args.observations.resolve() == args.out.resolve():
        parser.error("Choose a separate output for the report")
    return int(bool(run(args.out, args.observations, args.only, args.footprints, folders=args.folder)["totals"]["fail"]))


if __name__ == "__main__":
    raise SystemExit(main())
