"""Generate the opt-in Mos Karris Windworks kit and surveyed street layer."""
from __future__ import annotations

import argparse
from functools import partial
from hashlib import sha1
import json
from pathlib import Path

from ..kharis_craft import build as craft, survey
from ..kharis_medina import SIDECARS, MANIFEST
from ..medina_survey import ROOT
from ....unreal.import_kharis_windworks import validate, FOLDER, DOC, SCHEMA
from . import arcade, canopy, market, niche, wind, layout
from .clay import Kiln

KIT = ROOT/"SourceAssets/generated/loc_kit/kharis_windworks"
OUT = SIDECARS/(SCHEMA+".json")
PIECES = {
    "tidal": arcade.archivolt,
    "sand": partial(arcade.archivolt, pale=True),
    "vent": arcade.pier,
    "fired": arcade.lower,
    "dawn": partial(canopy.grille, fan=True),
    "loop": canopy.grille,
    "lath": canopy.laths,
    "sail": canopy.sail,
    "blue_sail": partial(canopy.sail, dark=True),
    "impeller": arcade.fan,
    "cooler": niche.cooler,
    "reeds": niche.reeds,
    "gale": wind.scoops,
    "coil": partial(wind.scoops, pair=False),
    "veil": wind.veil,
    "turn": market.turn_rail,
    "cord": market.cord,
    "synth": market.synth,
}


def compile_kit(directory):
    records = []
    for name, make in PIECES.items():
        piece = Kiln()
        make(piece)
        records.append(piece.export("kw01_"+name, directory))
    manifest = dict(schema=SCHEMA, folder=FOLDER, parts=records)
    (directory/DOC).write_text(json.dumps(manifest, indent=2, allow_nan=False)+"\n")


def installed(directory):
    # A complete set of compatible materials already exists in the older
    # Medina kit. No new material creation or guesses from the GLB colours.
    prior = json.loads((craft.KIT/craft.DOC).read_text())
    materials = {key for part in prior["parts"] for key in part["materials"]}
    records = validate(directory, materials)
    if [p["id"] for p in records] != ["kw01_"+key for key in PIECES]:
        raise ValueError("Stale Windworks kit order")
    return records


def layer(directory, report=None):
    scene = survey.street()
    names = list(PIECES)
    ids = ["kw01_"+k for k in names]
    required = [FOLDER+"/SM_"+k for k in ids]
    blocks = [pkg+".SM_"+k for pkg, k in zip(required, ids)]
    seats = layout.resolve(directory, names, report)
    if {name for _, name, _, _ in seats} != set(names):
        raise ValueError("An entire class of fittings lost its seats")
    owners = sorted({i for i, _, _, _ in seats})
    index = {i:j for j, i in enumerate(owners)}
    anchors = []
    for i in owners:
        r = scene["instances"][i]
        anchors.append([i, scene["block_part_ids"][r[0]], *r[2:]])
    return dict(schema=SCHEMA, site="mos_karran_v2", base_seed=202612,
                interiors_sha1=sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest(),
                required=required, blocks=blocks, block_part_ids=ids, anchors=anchors,
                mounts=[index[i] for i, _, _, _ in seats],
                instances=[[names.index(name), 0, *pose] for _, name, pose, _ in seats])


def packed(data):
    return json.dumps(data, separators=(",", ":"), allow_nan=False)+"\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, default=KIT)
    cli.add_argument("--output", type=Path, default=OUT)
    cli.add_argument("--report", type=Path, help="write optional survey statistics")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="validate installed meshes and replay the survey")
    mode.add_argument("--layout-only", action="store_true", help="keep installed meshes")
    args = cli.parse_args()
    if not args.check and not args.layout_only:
        compile_kit(args.kit)
    records = installed(args.kit)
    print("Verified", len(records), "meshes,", sum(q["triangles"] for q in records), "triangles", flush=True)
    report = {}
    plan = layer(args.kit, report)
    text = packed(plan)
    if args.check:
        if args.output.read_text() != text:
            raise ValueError("Stale Windworks survey")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    print(len(plan["instances"]), "fittings on", len(plan["anchors"]), "hosts,",
          report["tested_envelopes"], "reserved walking and interaction envelopes")


if __name__ == "__main__":
    main()
