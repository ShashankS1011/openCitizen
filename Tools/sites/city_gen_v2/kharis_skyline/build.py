"""Build and validate the harbour lantern, market drum and district roofscapes."""
from __future__ import annotations

import argparse
from functools import partial
from hashlib import sha1
import json
from pathlib import Path

from ..kharis_craft import survey
from ..kharis_medina import SIDECARS, MANIFEST
from ..kharis_windworks.build import packed
from ..kharis_souk.build import craft
from ....unreal.import_kharis_skyline import validate, SOURCE as KIT, FOLDER, DOC, SCHEMA
from . import port, cistern, flues, layout
from .details import Structure

OUT = SIDECARS/(SCHEMA+".json")
PIECES = {
    "dockmaster": port.dockmaster,
    "cistern": cistern.cistern,
    "bazaar": cistern.bazaar,
    "windmill": flues.windmill,
    "kiln": flues.kiln,
    "dryer": flues.dryer,
    "tall_dryer": partial(flues.dryer, high=True),
    "still": flues.still,
    "gate": partial(flues.gate, flag=True),
    "post": flues.gate,
}


def compile_kit(directory):
    directory.mkdir(parents=True, exist_ok=True)
    parts = []
    for name, make in PIECES.items():
        part = Structure(name)
        make(part)
        parts.append(part.export(directory))
    manifest = dict(schema=SCHEMA, folder=FOLDER, parts=parts)
    (directory/DOC).write_text(json.dumps(manifest, indent=2, allow_nan=False)+"\n")


def installed(directory):
    prior = json.loads((craft.KIT/craft.DOC).read_text())
    materials = {key for part in prior["parts"] for key in part["materials"]}
    records = validate(directory, materials)
    if [p["id"] for p in records] != ["ksky_"+key for key in PIECES]:
        raise ValueError("Stale skyline order")
    return records


def layer(directory, report):
    scene = survey.street()
    names = list(PIECES)
    ids = ["ksky_"+k for k in names]
    required = [FOLDER+"/SM_"+k for k in ids]
    blocks = [pkg+".SM_"+k for pkg, k in zip(required, ids)]
    seats = layout.resolve(scene, directory, names, report)
    if {name for _, name, _, _ in seats} != set(names) or len(report["groups"]) != 7:
        raise ValueError(f"Missing roofs {report}")
    anchors = []
    instances = []
    for i, name, pose, _ in seats:
        r = scene["instances"][i]
        anchors.append([i, scene["block_part_ids"][r[0]], *r[2:]])
        instances.append([names.index(name), 0, *pose])
    return dict(schema=SCHEMA, site="mos_karran_v2", base_seed=202612,
                interiors_sha1=sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest(),
                required=required, blocks=blocks, block_part_ids=ids,
                anchors=anchors, instances=instances)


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
    print("Verified", len(records), "paired meshes,", sum(q["triangles"] for q in records), "triangles", flush=True)
    report = {}
    plan = layer(args.kit, report)
    text = packed(plan)
    if args.check:
        if args.output.read_text() != text:
            raise ValueError("Stale skyline survey")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    print(len(plan["instances"]), "surveyed structures", report)


if __name__ == "__main__":
    main()
