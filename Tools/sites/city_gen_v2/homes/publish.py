"""Build optional Meridian homes from verified source meshes, without changing them.

Run python3 -m Tools.sites.city_gen_v2.homes.publish from the project root.
All four architectural copies and their collision meshes use a new package.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import hashlib
import io
import json
from pathlib import Path
import struct

from Tools.sites.city_gen_v2.chunk_mesh import _GLB
from Tools.sites.city_gen_v2.guesthouse.layout import at
from Tools.sites.city_gen_v2.walkin_survey import read_triangles

from . import assembly,carve,layout,repair

SOURCE=layout.ROOT/"SourceAssets/generated/loc_kit"
PREFIX="mh01_"
HOSTS={key:value.pid for key,value in carve.FRONTS.items()} | {"walkin":repair.PID}


def info(data):
    doc=json.loads(data[20:20+struct.unpack_from("<I",data,12)[0]])
    primitives=doc["meshes"][0]["primitives"]
    count=sum(doc["accessors"][p["indices"]]["count"] for p in primitives)//3
    names=[doc["materials"][p["material"]]["name"] for p in primitives if "material" in p]
    return count,names


def stripped(data):
    """The walk-in has no companion. Retain its full, true stair and landing profile."""
    stream=io.BytesIO()

    class Memory:
        @staticmethod
        def open(mode):
            return nullcontext(stream)

    proxy=_GLB(repair.PID+"_c")
    proxy.primitive(read_triangles(data),None)
    proxy.write(Memory)
    return stream.getvalue()


def paths(base,source):
    files={}
    for style,pid in HOSTS.items():
        ref=base["blocks"][base["block_part_ids"].index(pid)]
        folder=Path(ref).parent.name
        if folder not in ("city_diversity_interiors_kit","city_diversity_interiors_kit_w2",
                           "city_diversity_interiors_kit_w3"):
            raise ValueError(f"Unrecognized source for {pid}")
        path=source/folder/(pid+".glb")
        copies=[(path,repair.DIGEST if style=="walkin" else carve.FRONTS[style].digest)]
        if style!="walkin":
            copies.append((path.with_name(pid+"_c.glb"),carve.PROXIES[style]))
        for name,expected in copies:
            if hashlib.sha256(name.read_bytes()).hexdigest()!=expected:
                raise ValueError(f"{name} changed. Re-survey the source before cutting")
        files[style]=(ref,copies)
    return files


def packets(files):
    for style,pid in HOSTS.items():
        ref,source=files[style]
        original=source[0][0].read_bytes()
        before,materials=info(original)
        if style=="walkin":
            visual=repair.coalesce(repair.transform(original))
            collider=stripped(visual)
        else:
            visual=carve.transform(style,original)
            collider=carve.collider(style,source[1][0].read_bytes())
        count,after=info(visual)
        nc,_=info(collider)
        shared=repair.SHARED if style=="walkin" else {}
        if after!=[name for name in materials if name not in shared] or len(set(after))!=len(after) or len(after)>64:
            raise ValueError(f"Material layout changed in {pid}")
        stamp=hashlib.sha256(visual)
        stamp.update(collider)
        meta=dict(id=pid,style=style,source_mesh=ref,source_triangles=before,materials=after,
                  source_materials=materials,shared=shared,
                  source_sha256=[digest for path,digest in source],triangles=count,
                  collision_triangles=nc,signature=stamp.hexdigest())
        yield meta,visual,collider


def modules(output):
    parts=[]
    for label in assembly.catalogue():
        name=PREFIX+label
        for part in assembly.piece(label).export(name,output):
            pid=part["id"]
            stamp=hashlib.sha256((output/(pid+".glb")).read_bytes())
            if part.get("collision_triangles"):
                stamp.update((output/(pid+"_c.glb")).read_bytes())
            part.update(moving=label=="leaf",signature=stamp.hexdigest())
            parts.append(part)
    if len(parts)!=36 or len({m["id"] for m in parts})!=len(parts):
        raise ValueError("Unexpected modules")
    return parts


def sidecar(base,parts):
    info=layout.UNITS.read_bytes()
    stock=json.loads(info)
    units=stock["full_shells"]
    fitted=list(layout.addresses(units))
    repairs=[u for u in units if u["parent_part_id"]==repair.PID]
    if len(repairs)!=107 or len(fitted)!=484:
        raise ValueError("Original housing inventory changed")
    keys=list(HOSTS.values())+[p["id"] for p in parts]
    index={n:i for i,n in enumerate(keys)}
    actor={}
    for i,r in enumerate(base["instances"]):
        pid=base["block_part_ids"][r[0]]
        if pid in index:
            key=(pid,*r[2:])
            if key in actor:
                raise ValueError(f"Ambiguous original pose {key}")
            actor[key]=i
    houses=[]
    rows=[]
    owners=[]
    for unit,floor in fitted+[(u,None) for u in repairs]:
        outer=unit["parent_part_id"]
        frame=(*unit["origin"],unit["yaw_deg"])
        host=actor[(outer,*frame)]
        old=base["instances"][host]
        houses.append(dict(id=unit["unit_id"],host=host,style=floor.style if floor else "walkin"))
        rows.append([index[outer],*old[1:]])
        if floor:
            if unit["interior_doors"]:
                raise ValueError(f"Conflicting interior doors at {unit['unit_id']}")
            owners.append(assembly.furnish(unit,floor))
    if len({m["host"] for m in houses})!=len(houses):
        raise ValueError("Repeated building")
    for unit,floor in fitted:
        frame=(*unit["origin"],unit["yaw_deg"])
        for label,x,y,angle in layout.components(floor):
            rows.append([index[PREFIX+label],0,*at(frame,(x,y,0.)),round((frame[3]+angle)%360.,5)])
    required=[layout.FOLDER+"/SM_"+n for n in keys]
    blocks=[f"{p}.SM_{name}" for p,name in zip(required,keys)]
    summary={k:stock["summary"][k] for k in ("city_name","city_title","city_version","planet_theme")}
    summary.update(matched_building_units=len(owners),tier2_full_shells_count=len(owners))
    return dict(schema=layout.SCHEMA,site=layout.SITE,interiors_sha1=hashlib.sha1(info).hexdigest(),
                blocks=blocks,block_part_ids=keys,required=required,instances=rows,homes=houses,
                summary=summary,full_shells=owners)


def compact(info):
    return json.dumps(info,separators=(",",":"),allow_nan=False)+"\n"


def export(source,output,places):
    base=json.loads(layout.BASE.read_bytes())
    inputs=paths(base,source)
    if output.resolve()==source.resolve() or source.resolve() in output.resolve().parents:
        raise ValueError("Keep the derivative outside loc_kit")
    if places.name!=layout.PLACES.name:
        raise ValueError("Write to a separate homes layer only")
    hosts=[]
    directory=output/"hosts"
    directory.mkdir(exist_ok=True,parents=True)
    for meta,visual,collider in packets(inputs):
        pid=meta["id"]
        (directory/(pid+".glb")).write_bytes(visual)
        (directory/(pid+"_c.glb")).write_bytes(collider)
        hosts.append(meta)
        print(pid,meta["source_triangles"],"->",meta["triangles"],"collision",meta["collision_triangles"],flush=True)
    parts=modules(output)
    plan=sidecar(base,parts)
    manifest=dict(schema=layout.SCHEMA,folder=layout.FOLDER,parts=parts,hosts=hosts)
    places.parent.mkdir(exist_ok=True,parents=True)
    (output/layout.MANIFEST).write_text(compact(manifest))
    places.write_text(compact(plan))
    print(f"{len(hosts)} hosts, {len(parts)} modules, {len(plan['homes'])} buildings, "
          f"{len(plan['instances'])} placements, {len(plan['full_shells'])} fitted halls")
    return manifest


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source",type=Path,default=SOURCE)
    cli.add_argument("--output",type=Path,default=layout.KIT)
    cli.add_argument("--places",type=Path,default=layout.PLACES)
    cli.add_argument("--verify",action="store_true",help="Also reopen every finished proxy and survey the cuts")
    args=cli.parse_args()
    manifest=export(args.source,args.output,args.places)
    if args.verify:
        from .verify import verify
        verify(args.output,args.places,manifest)


if __name__=="__main__":
    main()
