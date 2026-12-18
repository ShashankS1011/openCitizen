"""Generate the optional Meridian archival hall, keeping every host module unmodified.

Run in the project root with python3 -m Tools.sites.city_gen_v2.reading.publish.
The two path switches let an offline trial run entirely in a scratch directory.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

from Tools.sites.city_gen_v2.conservation import detail, publish as finishes
from Tools.sites.city_gen_v2.streets import plan as p

from . import binding,cornice,folio,packet,register,tide

SITE="meridian_next_v2"
SCHEMA="meridian_archive_v1"
FOLDER="/Game/Art/Modular/MeridianFinishes/Archive"
MANIFEST="meridian_archive_manifest.json"
KIT=p.ROOT/"SourceAssets/generated/loc_kit/meridian_archive"
PLACES=p.ROOT/"Content/Places/meridian_next_archive_v1.json"
HOSTS=("sl01_pavilion","sl01_pavilion_glass","sl01_library","mf01_reading","mf01_canopy","mf01_portico")
PIECES=(("cornice",cornice.build),("tide",tide.build),("packet",packet.exhibit),
        ("folio",folio.build),("binding",binding.build),("register",register.build))
IDS=tuple("ma01_"+name for name in
          ("cornice","tide","tide_glass","packet","packet_glass","folio","folio_glass","binding","register"))


def host_info():
    """The six host modules are already placed once at a common frame."""
    if p.LIBRARY!=(430.84,908.53,12.50,.0):
        raise ValueError("Survey datum changed")
    base=json.loads(p.OUT.read_text(encoding="utf8"))
    fitted=json.loads(finishes.PLACES.read_text(encoding="utf8"))
    poses={}
    for doc in (base,fitted):
        if doc["site"]!=SITE:
            raise ValueError("Expected the Meridian street and finish plans")
        for row in doc["instances"]:
            pid=doc["block_part_ids"][row[0]]
            if pid in HOSTS:
                if pid in poses or tuple(row[2:])!=p.LIBRARY or row[1]!=0:
                    raise ValueError(f"Duplicate or misplaced host {pid}")
                poses[pid]=row
    if set(poses)!=set(HOSTS):
        raise ValueError("Missing a host from the library survey")
    return base,fitted


def panels():
    # Four small practical whites with existing attenuation, fade and
    # packed-light fallback. Unit axes are coplanar to the emitters.
    x,y,z,a=packet.HANG
    c=math.cos(math.radians(a))
    s=math.sin(math.radians(a))
    yield detail.lamp((x+.411*s,y-.411*c,z+2.064),(x,y,z+.24),(3.166,.118),
                      817,3.637,detail.SHELL,(c,s,.0))
    for sign in (-1.,1.):
        yield detail.lamp((15.395*sign,.001,7.921),(14.831*sign,.001,5.209),
                          (6.387,.118),1137,4.667,detail.SHELL,(.0,1.,.0))
    yield detail.lamp((13.245,-2.017,8.002),(13.314,-2.017,5.313),
                      (3.542,.097),863,4.651,detail.GOLD,(.0,1.,.0))


def layer():
    packages=[FOLDER+"/SM_"+pid for pid in IDS]
    return dict(schema=SCHEMA,site=SITE,required=packages,
                blocks=[pkg+".SM_"+pid for pkg,pid in zip(packages,IDS)],
                block_part_ids=list(IDS),instances=[[k,0,*p.LIBRARY]for k in range(len(IDS))],
                lights=[detail.place_lamp(lamp,p.LIBRARY)for lamp in panels()])


def compile_kit(directory,places):
    host_info()
    pieces=[]
    for name,build in PIECES:
        m=detail.piece()
        build(m)
        for row in m.export("ma01_"+name,directory):
            pid=row["id"]
            if row.get("collision_triangles") or pid!=IDS[len(pieces)] or row["glass"]!=pid.endswith("_glass"):
                raise ValueError(f"Unexpected visual or collision on {pid}")
            row["signature"]=sha256((directory/(pid+".glb")).read_bytes()).hexdigest()
            row["moving"]=False
            pieces.append(row)
    if len(pieces)!=len(IDS):
        raise ValueError("Incomplete archive")
    plan=layer()
    manifest=dict(schema=SCHEMA,folder=FOLDER,parts=pieces)
    places.parent.mkdir(parents=True,exist_ok=True)
    (directory/MANIFEST).write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
    places.write_text(json.dumps(plan,indent=2)+"\n",encoding="utf8")
    return pieces


def compose(directory,contents):
    """Mirror the real two preceding layers for player and resident tests."""
    host,fitted=host_info()
    for doc in (fitted,contents):
        n=len(host["block_part_ids"])
        host["block_part_ids"].extend(doc["block_part_ids"])
        host["instances"].extend([[n+row[0],*row[1:]]for row in doc["instances"]])
    town=p.load(p.KIT,host)
    for plan,folder in ((fitted,finishes.KIT),(contents,directory)):
        town.src.sources.update({pid:folder/(pid+".glb")for pid in plan["block_part_ids"]})
    return town


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output",type=Path,default=KIT)
    cli.add_argument("--plan",type=Path,default=PLACES)
    args=cli.parse_args()
    parts=compile_kit(args.output,args.plan)
    for item in parts:
        print(f"{item['id']:<23} {item['triangles']:>7} facets, {len(item['materials']):>2} slots")
    print(f"{len(parts)} parts, {sum(p['triangles'] for p in parts):,} triangles, "
          f"{len(layer()['lights'])} fitted sources, no collision")


if __name__=="__main__":
    main()
