"""Publish optional Mos Karris fittings from the installed Medina survey."""
from __future__ import annotations

import argparse
from hashlib import sha1,sha256
import json
from pathlib import Path

from ..kharis_medina import SIDECARS,MANIFEST
from ..medina_survey import ROOT
from . import (bastion,bazaar,cabinets,ceilings,craft,gateway,homes,keepsakes,
               objects,panels,platework,shades,siting,survey,wall)

KIT=ROOT/"SourceAssets/generated/loc_kit/kharis_craft"
DOC="kharis_craft_manifest.json"
SCHEMA="mos_karran_craft_v1"
OUT=SIDECARS/(SCHEMA+".json")
FOLDER="/Game/Art/Modular/KharisCraft"


def pieces():
    for module in (gateway,ceilings,wall,panels,keepsakes,cabinets,platework,
                   shades,bastion,bazaar):
        yield from module.pieces()


def compile_kit(directory=KIT):
    records=[]
    for name,make in pieces():
        piece=craft.piece()
        make(piece)
        model,=piece.export("kh01_"+name,directory)
        if model.get("collision_triangles") or model["glass"]:
            raise ValueError("Expected non-colliding opaque fitting: "+name)
        pid=model["id"]
        model["signature"]=sha256((directory/(pid+".glb")).read_bytes()).hexdigest()
        model["moving"]=False
        records.append(model)
    (directory/DOC).write_text(json.dumps(dict(schema=SCHEMA,folder=FOLDER,parts=records),indent=2)+"\n")
    print("Generated",len(records),"parts,",sum(d["triangles"]for d in records),"triangles",flush=True)


def decor(index,unit,fixed,mounts=(),tables=()):
    def bindings(seq):
        return [[i,old,index[name]] for i,old,name in seq]
    return dict(shell=unit["parent_part_id"],
                survey=[*unit["origin"],unit["yaw_deg"],len(unit["props"]),len(unit["structural_details"])],
                fixed=[[index[name],*pose] for name,pose in fixed],
                mounts=bindings(mounts),tables=bindings(tables))


def room_survey(index):
    _,units,adobe=homes.catalog()
    rooms={h.name:decor(index,h.data,h.fixed(),objects.panels(h.data),objects.on_surface(h.data))
           for h in adobe}
    for key in sorted(bastion.HOUSES):
        unit=units[key]
        rooms[key]=decor(index,unit,bastion.fittings(unit))
    return rooms


def outside():
    for h,names,_,_ in siting.selection():
        for name in names:
            yield name,h.entry,h.key
    yield from bazaar.outer()


def layer():
    names=[name for name,_ in pieces()]
    index={name:j for j,name in enumerate(names)}
    ids=["kh01_"+k for k in names]
    required=[FOLDER+"/SM_"+k for k in ids]
    blocks=[pkg+".SM_"+k for pkg,k in zip(required,ids)]
    scene=survey.street()
    placements=[]
    anchors={}
    rooms=room_survey(index)
    for name,pose,i in outside():
        r=scene["instances"][i]
        if len(r) not in (6,9):
            raise ValueError("Unexpected anchor shape at "+str(i))
        anchors[i]=[i,scene["block_part_ids"][r[0]],*r[2:]]
        placements.append([index[name],0,*pose])
    if len(ids)!=64 or len(rooms)!=1139 or len(ids)!=len(index):
        raise ValueError("Review installed kit and address counts")
    return dict(schema=SCHEMA,site="mos_karran_v2",base_seed=202612,
                interiors_sha1=sha1((SIDECARS/MANIFEST).read_bytes()).hexdigest(),
                required=required,blocks=blocks,block_part_ids=ids,
                anchors=[anchors[i]for i in sorted(anchors)],instances=placements,homes=rooms)


def packed(data):
    return json.dumps(data,allow_nan=False,separators=(",",":"))+"\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit",type=Path,default=KIT)
    parser.add_argument("--output",type=Path,default=OUT)
    parser.add_argument("--check",action="store_true",help="recompose and verify installed survey")
    parser.add_argument("--layout-only",action="store_true",help="reuse existing GLBs")
    args=parser.parse_args()
    if not args.check and not args.layout_only:
        compile_kit(args.kit)
    from ....unreal.import_kharis_craft import validate
    records=validate(args.kit)
    data=layer()
    if [r["id"]for r in records]!=data["block_part_ids"]:
        raise ValueError("The supplied kit differs from this survey")
    text=packed(data)
    if args.check:
        if args.output.read_text()!=text:
            raise ValueError("The installed survey is stale")
    else:
        args.output.write_text(text)
    rooms=data["homes"]
    print(len(data["anchors"]),"anchors",len(data["instances"]),"instances",len(rooms),"addresses")
    print({key:sum(len(r[key])for r in rooms.values()) for key in ("fixed","mounts","tables")})
    print(args.output,sha256(text.encode()).hexdigest())


if __name__=="__main__":
    main()
