"""Build the five pierced panels and all walkable shop and terrace pieces."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ....unreal.import_kharis_souk import DOC, FOLDER, SCHEMA, validate
from ..kharis_craft import build as craft
from ..kharis_medina import SIDECARS
from ..medina_survey import ROOT
from . import check, goods, plan, shade, shell, shops, site

KIT=ROOT/"SourceAssets/generated/loc_kit/kharis_souk"
OUT=SIDECARS/(SCHEMA+".json")


def modules(a):
    return [*a.arches(), shell.floors(a),shell.throat(a),shell.staircase(a),shell.high_walk(a),
            shade.portico(a),shade.portico(a,True),shade.head(a),shade.louver(a),
            goods.condenser(a),goods.balance(a),goods.ice(a),shops.wall(a),
            shops.regulator(a),shops.passage(a),shops.decor(a)]


def packed(data):
    return json.dumps(data,separators=(",",":"),allow_nan=False)+"\n"


def installed(folder):
    prior=json.loads((craft.KIT/craft.DOC).read_text())
    materials={key for part in prior["parts"] for key in part["materials"]}
    return validate(folder,materials)


def build(directory,output,verify=False):
    seats=site.pilot()
    parts=modules(seats.pair)
    layer=plan.layer(seats,parts)
    if not verify:
        directory.mkdir(parents=True,exist_ok=True)
        records=[m.export(directory)for m in parts]
        (directory/DOC).write_text(json.dumps(dict(schema=SCHEMA,folder=FOLDER,parts=records),
                                               indent=2,allow_nan=False)+"\n")
    records=installed(directory)
    if [r["id"] for r in records]!=layer["block_part_ids"]:
        raise ValueError("Sidecar and mesh order do not match")
    if verify and packed(layer)!=output.read_text():
        raise ValueError("The fitted site changed. Rebuild and review the two houses.")
    for result in check.validate(seats,layer,directory):
        print("Hull" if result["collision"] else "Visual",result)
    if not verify:
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(packed(layer))
    print(f"Verified {len(records)} paired parts, {sum(p['triangles'] for p in records)} visible and "
          f"{sum(p['collision_triangles'] for p in records)} collision triangles, "
          f"{len(layer['cuts'])} openings and {len(layer['walk_paths'])} surveyed links")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit",type=Path,default=KIT)
    parser.add_argument("--output",type=Path,default=OUT)
    parser.add_argument("--check",action="store_true",help="Audit existing files without rewriting them")
    parser.add_argument("--candidates",action="store_true",help="List unverified pairs of vacant shell footprints")
    a=parser.parse_args()
    if a.candidates:
        for q in site.candidates():
            print(q)
        return
    build(a.kit,a.output,a.check)


if __name__=="__main__":
    main()
