"""Publish the district roof kit and its ordered edit list."""
from __future__ import annotations

import argparse
from hashlib import sha1
from pathlib import Path
import json

from ..kharis_craft import build as craft
from ..kharis_medina import SIDECARS, MANIFEST
from ..kharis_windworks.build import packed
from ....unreal.import_kharis_roofs import validate, SOURCE as KIT, FOLDER, DOC, SCHEMA
from . import masonry, shade, machines, bay

OUT=SIDECARS/(SCHEMA+".json")
PIECES=(
    masonry.malqaf, masonry.vault, masonry.cupola, masonry.basin, masonry.still, masonry.furnace,
    shade.awl, shade.madder, shade.indigo, shade.sail,
    machines.loft, machines.receiver, machines.venturi, machines.spar,
)


def compile_kit(directory):
    directory.mkdir(exist_ok=True,parents=True)
    parts=[]
    envelopes={}
    for make in PIECES:
        name=make.__name__
        part=bay.Bay(name)
        make(part.p,part.c)
        rec,p=part.export(directory,"bronze" if make.__module__==machines.__name__ else "clay")
        parts.append(rec)
        envelopes[name]=p
    data=dict(schema=SCHEMA,folder=FOLDER,parts=parts)
    (directory/DOC).write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    return envelopes


def installed(directory):
    prior=json.loads((craft.KIT/craft.DOC).read_text())
    materials={key for p in prior["parts"] for key in p["materials"]}
    records=validate(directory,materials)
    if [p["id"] for p in records]!=["krf_roof_"+f.__name__ for f in PIECES]:
        raise ValueError("Stale district kit order")
    return records


def layer(directory,envelopes):
    from . import layout
    selections,report=layout.plan(directory,envelopes)
    names=list(envelopes)
    ids=["krf_roof_"+k for k in names]
    pkgs=[FOLDER+"/SM_"+k for k in ids]
    anchors,instances=[],[]
    for i,k,row in sorted(selections):
        anchors.append([i,bay.HOST,*row[2:]])
        instances.append([names.index(k),*row[1:6]])
    if {k for _,k,r in selections}!=set(names):
        raise ValueError("Not every roof pattern was seated")
    return dict(schema=SCHEMA,site="mos_karran_v2",base_seed=202612,
                interiors_sha1=sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest(),
                required=pkgs,blocks=[p+".SM_"+k for p,k in zip(pkgs,ids)],
                block_part_ids=ids,anchors=anchors,instances=instances,
                survey=report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit",type=Path,default=KIT)
    parser.add_argument("--output",type=Path,default=OUT)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--kit-only",action="store_true")
    args=parser.parse_args()
    if args.check:
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as dest:
            envelopes=compile_kit(Path(dest))
            if installed(Path(dest)) != installed(args.kit):
                raise ValueError("Stale district roofs")
    else:
        envelopes=compile_kit(args.kit)
    records=installed(args.kit)
    print("District roofs",len(records),sum(p["triangles"] for p in records),"triangles",flush=True)
    if args.kit_only:
        return
    result=layer(args.kit,envelopes)
    content=packed(result)
    if args.check:
        if args.output.read_text()!=content:
            raise ValueError("Stale roof layout")
    else:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(content)
    print("survey",len(result["anchors"]),result["survey"],flush=True)


if __name__=="__main__":
    main()
