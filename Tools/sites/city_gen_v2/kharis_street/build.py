"""Generate the opt-in Mos Karris street kit and surveyed street layer."""

from __future__ import annotations

import argparse
from functools import partial
from hashlib import sha1
import json
from pathlib import Path

from ..kharis_craft import build as craft, survey
from ..kharis_medina import SIDECARS, MANIFEST
from ..medina_survey import ROOT
from ....unreal.import_kharis_street import validate, FOLDER, DOC, SCHEMA
from . import cupboards, curved, deck, lantern, layout, rigging, shade, stays, watering
from ..kharis_windworks.clay import Kiln

KIT = ROOT / "SourceAssets/generated/loc_kit/kharis_street"
OUT = SIDECARS / (SCHEMA + ".json")
PIECES = {
    "pulley": rigging.pulley,
    "journal": rigging.journal,
    **{key: partial(rigging.brace, length=length) for key, length in zip(stays.STOCK, rigging.BARS)},
    "harp": lantern.harp,
    "span": lantern.span,
    "vane": lantern.vane,
    "pocket": lantern.pocket,
    "lattice": deck.lattice,
    "iris": deck.iris,
    "rain": curved.rain,
    "cistern": curved.cistern,
    "scuppers": curved.scuppers,
    "spring": cupboards.spring,
    "winding": cupboards.winding,
    "dyer": cupboards.dyer,
    "lapis": partial(shade.upright, hand=-1.0),
    "madder": partial(shade.upright, hand=1.0),
    "spill": shade.spill,
    "basin": watering.basin,
}


@watering.palette()
def compile_kit(directory):
    records = []
    for name, make in PIECES.items():
        piece = Kiln()
        make(piece)
        records.append(piece.export("kt01_" + name, directory))
    manifest = dict(schema=SCHEMA, folder=FOLDER, parts=records)
    (directory / DOC).write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")


def installed(directory):
    # A complete set of compatible materials already exists in the older
    # Medina kit. No new material creation or guesses from the GLB colours.
    prior = json.loads((craft.KIT / craft.DOC).read_text())
    materials = {key for part in prior["parts"] for key in part["materials"]}
    records = validate(directory, materials)
    if [p["id"] for p in records] != ["kt01_" + key for key in PIECES]:
        raise ValueError("Stale street kit order")
    return records


def layer(directory, report=None):
    scene = survey.street()
    names = list(PIECES)
    ids = ["kt01_" + k for k in names]
    required = [FOLDER + "/SM_" + k for k in ids]
    blocks = [pkg + ".SM_" + k for pkg, k in zip(required, ids)]
    seats = layout.resolve(directory, names, report)
    if len(seats) != 2304:
        raise ValueError("The Mos Karris street inventory changed. Check the host survey and camera records")
    if {m.name for m in seats} != set(names):
        raise ValueError("An entire class of fittings lost its seats")
    owners = sorted({i for m in seats for i in (m.owner, m.mate) if i >= 0})
    index = {i: j for j, i in enumerate(owners)}
    anchors = []
    for i in owners:
        r = scene["instances"][i]
        anchors.append([i, scene["block_part_ids"][r[0]], *r[2:]])
    # Preserve the original six-value placements for package resolution.
    # The associated mount supplies an optional second anchor, pitch and scale.
    return dict(
        schema=SCHEMA,
        site="mos_karran_v2",
        base_seed=202612,
        interiors_sha1=sha1((SIDECARS / MANIFEST).read_bytes()).hexdigest(),
        required=required,
        blocks=blocks,
        block_part_ids=ids,
        anchors=anchors,
        mounts=[[index[m.owner], index.get(m.mate, -1), m.pitch, m.scale] for m in seats],
        instances=[[names.index(m.name), 0, *m.centre, m.yaw] for m in seats],
    )


def packed(data):
    return json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n"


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
            raise ValueError("Stale street survey")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(
        len(plan["instances"]),
        "fittings on",
        len(plan["anchors"]),
        "hosts,",
        report["tested_envelopes"],
        "reserved walking and interaction envelopes",
    )


if __name__ == "__main__":
    main()
