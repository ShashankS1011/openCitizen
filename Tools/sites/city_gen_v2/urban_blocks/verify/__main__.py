"""Verify authored routes and optional Meridian survey data on source GLBs."""

from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path
import time

from ...quarters import survey
from . import Camera, Trace, validate_many


def entry(value):
    module, sep, name = value.partition(":")
    if not sep:
        raise ValueError("Expected module:function")
    if "." not in module:
        module = __package__.rsplit(".", 1)[0] + "." + module
    loaded = importlib.import_module(module)
    return loaded, getattr(loaded, name)


def run(args):
    _, place = entry(args.placed)
    towns = []
    ingress = {}
    withdraw = {}
    for key in args.project or ["east_foundry:draft"]:
        module, draft = entry(key)
        town = draft() if args.seed is None else draft(seed=args.seed)
        if args.block is not None and args.block != town.bid:
            continue
        towns.append(town)
        ingress[town.bid] = getattr(module, "INGRESS", None)
        if getattr(module, "RETIRE", None):
            withdraw[town.bid] = module.RETIRE
    if not towns:
        raise ValueError("Requested block unavailable")
    default = towns[0].bid if len(towns) == 1 else None
    extra = {town.bid: [] for town in towns}
    cameras = {town.bid: [] for town in towns}
    if args.paths:
        rows = json.loads(args.paths.read_bytes())
        for i, row in enumerate(rows):
            bid = row.get("block", default)
            if bid not in extra:
                raise ValueError(f"Missing or unknown block on trace {i}")
            label = str(row.get("name", i))
            if row.get("kind") == "camera":
                cameras[bid].append(
                    Camera(
                        label,
                        row["points"],
                        row.get("target"),
                        row.get("seconds", 0.0),
                        row.get("fov", 75.0),
                    )
                )
            elif row.get("service"):
                extra[bid].append(Trace.counter(label, row["points"], row["service"]))
            else:
                extra[bid].append(Trace(row.get("kind", "waypoint"), label, row["points"]))
    assembly = json.loads(args.assembly.read_bytes()) if args.assembly else []
    overlay = json.loads(args.overlay.read_bytes()) if args.overlay else {}
    if (
        not args.layout
        and not args.isolated
        and not args.no_context
        and withdraw
        and "renewal" not in overlay
    ):
        from ...quarters import renewal

        overlay["renewal"] = renewal.load().retire(withdraw).document()
    result = validate_many(
        towns,
        place,
        folders=args.folder,
        layout=args.layout,
        group=args.group,
        extra=extra,
        cameras=cameras,
        ingress=ingress,
        assembly=assembly,
        overlay=overlay,
        ground=not args.isolated,
        context=not args.isolated and not args.no_context,
        dense=args.dense,
        radius=args.radius,
        height=args.height,
        spacing=args.spacing,
        journeys=args.journeys,
        draft_walks=args.draft_walks,
        linked_group=args.linked_group,
    )
    if default is None or result["links"]:
        return result
    report = result["blocks"][default]
    report["status"] = result["status"]
    report["shared"] = result["shared"]
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--project",
        action="append",
        help="Urban module:factory or full import path. Repeat for a batch",
    )
    cli.add_argument(
        "--placed", default="kit:placed", help="Urban module:function returning the real placements"
    )
    cli.add_argument("--seed", type=int)
    cli.add_argument("--block", type=int, help="Require this project block ID")
    cli.add_argument(
        "--folder",
        type=Path,
        action="append",
        default=[],
        help="Export overrides, last matching asset wins",
    )
    cli.add_argument("--paths", type=Path, help="Additional local foot or eye traces")
    cli.add_argument("--assembly", type=Path, help="Extra site-space placements for a draft")
    cli.add_argument("--overlay", type=Path, help="Draft renewal and concourse_floors JSON")
    layout = cli.add_mutually_exclusive_group()
    layout.add_argument(
        "--draft-walks",
        action="store_true",
        help="Build public graph walks directly from each draft",
    )
    layout.add_argument("--layout", type=Path, help="Replay site-space survey JSON")
    layout.add_argument(
        "--published",
        dest="layout",
        action="store_const",
        const=survey.source("quarters"),
        help="Replay the installed Meridian Quarters layout",
    )
    cli.add_argument("--group", type=int, help="Select an engine walk group, e.g. 12 for the films")
    cli.add_argument(
        "--linked-group",
        type=int,
        help="Also verify a group on remaining blocks, e.g. 13 for station links",
    )
    cli.add_argument(
        "--journeys",
        action="store_true",
        help="Also pass entire published walks through the design capsule and floor checks",
    )
    cli.add_argument(
        "--isolated",
        action="store_true",
        help="Check a self-contained indoor kit without Meridian terrain",
    )
    cli.add_argument(
        "--no-context",
        action="store_true",
        help="Skip surrounding city assets while keeping ground tiles",
    )
    cli.add_argument("--dense", action="store_true", help="Use nine stair lanes instead of five")
    cli.add_argument("--radius", type=float, default=0.49)
    cli.add_argument("--height", type=float, default=2.0)
    cli.add_argument("--spacing", type=float, default=0.073)
    cli.add_argument("--json", type=Path, help="Write the complete machine-readable report")
    args = cli.parse_args()
    start = time.monotonic()
    try:
        report = run(args)
    except (
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
        ImportError,
    ) as error:
        report = dict(schema="urban_verification_v1", status="incomplete", error=str(error))
    if args.json:
        args.json.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(f"{report['status']} in {time.monotonic() - start:.2f}s")
    if "error" in report:
        print(report["error"])
        return 2
    if "blocks" in report:
        print("Shared", report["shared"])
        for item in report["blocks"].values():
            display(item)
        for item in report["links"].values():
            display(item)
    else:
        display(report)
    return {"ok": 0, "issues": 1, "incomplete": 2}[report["status"]]


def display(report):
    print("Scene", json.dumps(report["scene"], sort_keys=True))
    if "design" in report:
        design = report["design"]
        print(
            "Design",
            design["counts"],
            "support samples",
            design["floor_samples"],
            "counter tests",
            design["counters"]["tested"],
            "art advisories",
            len(design["visual_only"]["unexpected"]),
        )
    if "rails" in report:
        print("Handrail rays", report["rails"]["rays"])
    if "replay" in report:
        replay = report["replay"]
        print(
            "Replay",
            replay["groups"],
            "sweeps",
            replay["sweeps"],
            "blocked",
            replay["sweeps_blocked"],
            "support samples",
            replay["floor_samples"],
            "counter tests",
            replay["counters"]["tested"],
        )
    if "journeys" in report:
        audit = report["journeys"]
        print(
            "Full paths",
            audit["counts"],
            "support samples",
            audit["floor_samples"],
            "art advisories",
            len(audit["visual_only"]["unexpected"]),
        )
    if "cameras" in report:
        print("Cameras", len(report["cameras"]["views"]))
    for failure in report["failures"][:10]:
        print(json.dumps(failure)[:1000])


if __name__ == "__main__":
    raise SystemExit(main())
