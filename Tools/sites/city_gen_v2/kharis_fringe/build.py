"""Build the outer Mos Karris yards, their shallow foundations and wind deposits."""

from __future__ import annotations

import argparse
from collections import Counter
from functools import partial
from hashlib import sha1
import json
from pathlib import Path

import numpy as np

from ....unreal.import_kharis_fringe import validate, SOURCE as KIT, FOLDER, DOC, NAMES, SCHEMA
from ..kharis_medina import SIDECARS, MANIFEST
from ..kharis_souk.build import craft
from ..kharis_windworks.build import packed
from . import court, depot, dew, firing, freight, hoist, salvage, scree, shade, stills, yards
from .earth import Layout, terrain
from .forms import Work
from .survey import Survey, WALL, CARAVAN, C, bounds


OUT = SIDECARS / (SCHEMA + ".json")
PIECES = {
    "dewcomb": dew.dewcomb,
    "gallery": court.gallery,
    "exchange": shade.exchange,
    "keel": salvage.keel,
    "derrick": hoist.derrick,
    "cowl": hoist.cowl,
    "hall": depot.hall,
    "kiln": firing.kiln,
    "pan": stills.pan,
    "still": stills.still,
    "header": stills.header,
    "rampart": partial(scree.wall, mode="rampart"),
    "bank": partial(scree.wall, mode="bank"),
    "shale": partial(scree.wall, mode="shale"),
    "shipment": freight.shipment,
    "reel": freight.reel,
    "casks": freight.casks,
    "screen": freight.screen,
}


def compile_kit(directory):
    if tuple(PIECES) != NAMES:
        raise ValueError("Importer and kit differ")
    directory.mkdir(parents=True, exist_ok=True)
    parts = []
    for name, make in PIECES.items():
        p = Work(name)
        make(p)
        parts.append(p.export(directory))
    manifest = dict(schema=SCHEMA, folder=FOLDER, parts=parts)
    (directory / DOC).write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")


def installed(directory):
    prior = json.loads((craft.KIT / craft.DOC).read_text())
    materials = {key for part in prior["parts"] for key in part["materials"]}
    records = validate(directory, materials)
    if [p["id"] for p in records] != ["kf01_" + k for k in NAMES]:
        raise ValueError("Stale workyard order")
    return records


def fit(directory):
    scene = Survey(directory)
    layout = Layout(scene, directory, NAMES)
    rows = yards.placements(layout)
    terrain(scene, rows, yards.BANKS)
    return scene, rows, yards.fill(layout)


def reject_load_clips(directory, rows, loads):
    for seat, parent in loads:
        q = seat.plan
        cloud = bounds(directory / ("kf01_" + q.name + ".glb"))
        cloud[:, :2] = (q.frame(cloud[:, :2]) - parent.origin) @ parent.axes
        low, high = cloud.min(0) - 0.105, cloud.max(0) + 0.105
        # Hold the whole load clear of the actual visible structure
        # and the separate collision. Keep the throughway available.
        for kind in ("", "_c"):
            t = C.mesh(directory / ("kf01_" + parent.plan.name + kind + ".glb"))
            if C.intersects(t, low, high):
                raise ValueError(f"Load intersects shelter at {q}")
        if any(seat.separation(u) < 0.85 for u in rows if u not in (seat, parent)):
            raise ValueError(f"Obstructed shelter at {q}")


def grade_stats(scene, rows):
    dz = scene.adjust - scene.base
    cut = dz != 0.0
    if not cut.any() or (cut & ~scene.allowed).any() or np.abs(dz).max() > 2.9:
        raise ValueError("Terrain change crosses protected ground")
    slope_x = np.abs(np.diff(scene.adjust, axis=1)) * 0.25
    slope_y = np.abs(np.diff(scene.adjust, axis=0)) * 0.25
    slope = np.hypot(np.maximum(slope_x[:-1], slope_x[1:]), np.maximum(slope_y[:, :-1], slope_y[:, 1:]))
    touched = cut[:-1, :-1] | cut[1:, :-1] | cut[:-1, 1:] | cut[1:, 1:]
    steepest = float(slope[touched].max())
    if steepest > 0.59:
        raise ValueError("Unexpected bank gradient")
    low, high, flight, radius = 0.0, 0.0, 1.0e6, 0.0
    for seat in rows:
        x, y = seat.sample(0.34)
        z = scene.sample(x, y) - seat.foot
        low = min(low, float(z.min()))
        high = max(high, float(z.max()))
        a = np.r_[seat.centre - seat.radius, seat.foot + seat.lo[2]]
        b = np.r_[seat.centre + seat.radius, seat.foot + seat.hi[2]]
        flight = min(flight, float(scene.flight_margin(a, b)))
        radius = max(radius, float(np.hypot(x, y).max()))
    if low < -0.17 or high > 0.236 or flight < 58.0 or radius > 536.0:
        raise ValueError(f"Contact or flight clearance outside survey {low} {high} {flight} {radius}")
    return dict(
        edit_count=int(cut.sum()),
        max_slope=round(steepest, 5),
        max_cut_m=round(float(dz.min()), 4),
        max_fill_m=round(float(dz.max()), 4),
        ground_above_foot_m=[round(low, 4), round(high, 4)],
        min_flight_clearance_m=round(flight, 3),
        max_radius_m=round(radius, 3),
        protected_rows=len(scene.city.rows),
        foot_segments=len(scene.city.routes),
        road_segments=len(scene.lanes),
    )


def layer(directory, report, *, fitted=None):
    scene, plots, loads = fit(directory) if fitted is None else fitted
    rows = plots + [seat for seat, _ in loads]
    reject_load_clips(directory, rows, loads)
    if len(rows) != 237 or {seat.plan.name for seat in rows} != set(NAMES):
        raise ValueError("Survey and layout differ")
    report.update(grade_stats(scene, rows))
    report["parts"] = dict(Counter(seat.plan.name for seat in rows))
    ids = ["kf01_" + k for k in NAMES]
    required = [FOLDER + "/SM_" + k for k in ids]
    blocks = [pkg + ".SM_" + k for pkg, k in zip(required, ids)]
    anchors = []
    for i, r in enumerate(scene.site["instances"]):
        if scene.site["block_part_ids"][r[0]] == WALL:
            anchors.append([i, WALL, *r[2:]])
    if len(anchors) != 24:
        raise ValueError("Bastion survey changed")
    instances = []
    for seat in rows:
        p = seat.plan
        instances.append([NAMES.index(p.name), 0, p.x, p.y, seat.foot, p.yaw])
    # The runtime compares every old height before writing any of these.
    # Preserve all untouched numbers, grid weights and terrace controls.
    before, after = scene.base.ravel(), scene.adjust.ravel()
    changes = [[int(i), float(before[i]), float(after[i])] for i in np.flatnonzero(before != after)]
    return dict(
        schema=SCHEMA,
        site="mos_karran_v2",
        base_seed=202612,
        interiors_sha1=sha1((SIDECARS / MANIFEST).read_bytes()).hexdigest(),
        caravan_sha1=sha1(CARAVAN.read_bytes()).hexdigest(),
        required=required,
        blocks=blocks,
        block_part_ids=ids,
        anchors=anchors,
        instances=instances,
        changes=changes,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, default=KIT)
    cli.add_argument("--output", type=Path, default=OUT)
    cli.add_argument("--report", type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--layout-only", action="store_true")
    args = cli.parse_args()
    if not args.check and not args.layout_only:
        compile_kit(args.kit)
    records = installed(args.kit)
    print(
        "Verified",
        len(records),
        "paired assets,",
        sum(q["triangles"] for q in records),
        "triangles",
        flush=True,
    )
    report = {}
    plan = layer(args.kit, report)
    text = packed(plan)
    if args.check:
        if args.output.read_text() != text:
            raise ValueError("Stale workyard survey")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(len(plan["instances"]), "surveyed placements", report)


if __name__ == "__main__":
    main()
