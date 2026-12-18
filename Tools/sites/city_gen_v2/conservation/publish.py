"""Publish a deterministic layer of fitted visual finishes, without editing hosts."""
from __future__ import annotations
from pathlib import Path
import json
from hashlib import sha256
import argparse

from ..streets import plan as p
from . import detail,library,quay,streets,planting,bell,civic,arcology,promenade

KIT=p.ROOT/"SourceAssets/generated/loc_kit/meridian_finishes"
MANIFEST="meridian_finishes_manifest.json"
PLACES=p.ROOT/"Content/Places/meridian_next_finishes_v1.json"
FOLDER="/Game/Art/Modular/MeridianFinishes"
SCHEMA="meridian_finishes_v1"


def pieces():
    yield "canopy",library.exterior,p.LIBRARY
    yield "reading",library.interior,p.LIBRARY
    yield "arrival",quay.gallery,quay.FRAME
    yield "deck",quay.threshold,quay.FRAME
    yield from streets.pieces()
    yield from planting.pieces()
    yield "bell",bell.interior,p.TEA
    yield "garden",bell.garden,p.TEA
    yield "letter",civic.build,p.CIVIC
    yield "glassway",arcology.base,arcology.FRAME
    yield "portico",arcology.portico,p.LIBRARY
    yield "walk",promenade.greenhouse,promenade.entrances()


def lamps():
    for frame in promenade.entrances():
        for f in promenade.lighting():
            yield detail.place_lamp(f,frame)
    for f in civic.lights():
        yield detail.place_lamp(f,p.CIVIC)
    for f in bell.lights():
        yield detail.place_lamp(f,p.TEA)
    for f in quay.station_lights():
        yield detail.place_lamp(f,quay.FRAME)
    for f in library.lights():
        yield detail.place_lamp(f,p.LIBRARY)


def compile_kit(directory=KIT,select=()):
    records=[]
    for name,make,frame in pieces():
        if select and name not in select:
            continue
        mesh=detail.piece()
        make(mesh)
        parts=mesh.export("mf01_"+name,directory)
        for rec in parts:
            assert not rec.get("collision_triangles")
            pid=rec['id']
            rec["signature"]=sha256((directory/(pid+".glb")).read_bytes()).hexdigest()
            rec["moving"]=False
            records.append(rec)
            print(pid,rec['triangles'],len(rec['materials']),flush=True)
    if not select:
        manifest=dict(schema=SCHEMA,folder=FOLDER,parts=records)
        (directory/MANIFEST).write_text(json.dumps(manifest,indent=2)+"\n")


def layer(directory=KIT):
    ids=[]
    rows=[]
    blocks=[]
    required=[]
    for name,make,where in pieces():
        pid="mf01_"+name
        placements=where if isinstance(where,list) else [where]
        for tag in (pid,pid+"_glass"):
            if not (directory/(tag+".glb")).is_file():
                continue
            package=FOLDER+"/SM_"+tag
            blocks.append(package+".SM_"+tag)
            required.append(package)
            index=len(ids)
            ids.append(tag)
            for frame in placements:
                rows.append([index,0,*frame])
    return dict(schema=SCHEMA,site='meridian_next_v2',required=required,blocks=blocks,block_part_ids=ids,
                instances=rows,lights=list(lamps()))


def compose(directory=KIT):
    host=json.loads(p.OUT.read_text())
    fitted=layer(directory)
    n=len(host["block_part_ids"])
    host["block_part_ids"].extend(fitted["block_part_ids"])
    host["instances"].extend([[n+row[0],*row[1:]]for row in fitted["instances"]])
    town=p.load(p.KIT,host)
    town.src.sources.update({pid:directory/(pid+".glb") for pid in fitted["block_part_ids"]})
    return town


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit",type=Path,default=KIT)
    cli.add_argument("--output",type=Path,default=PLACES)
    cli.add_argument("--check",action="store_true")
    cli.add_argument("--layout-only",action="store_true")
    cli.add_argument("pieces",nargs="*")
    args=cli.parse_args()
    if not args.check and not args.layout_only:
        compile_kit(args.kit,args.pieces)
        if args.pieces:
            return
    from ....unreal.import_meridian_finishes import validate
    parts=validate(args.kit)
    contents=layer(args.kit)
    if {part["id"] for part in parts}!=set(contents["block_part_ids"]):
        raise ValueError("Unexpected kit contents")
    packed=json.dumps(contents,allow_nan=False,separators=(",",":"))+"\n"
    if args.check:
        if args.output.read_text()!=packed:
            raise ValueError("Stale finishes layer")
    else:
        args.output.write_text(packed)
    print(len(parts),"modules",len(contents["instances"]),"instances",len(contents["lights"]),"lights")
    print(args.output,sha256(packed.encode()).hexdigest())


if __name__=="__main__":
    main()

