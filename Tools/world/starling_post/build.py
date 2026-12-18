"""Emit paired, host-bound reports after a walkthrough of the installed kit."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from ..orbital_decks import deck_survey
from . import plan as a,routes,survey


def inspect(directory):
    manifest=json.loads((directory/a.MANIFEST).read_text())
    if manifest["schema"]!=a.SCHEMA or manifest["folder"]!=a.FOLDER:
        raise ValueError("Wrong Skylark kit")
    parts={part["id"]:part for part in manifest["parts"]}
    if len(parts)!=26:
        raise ValueError("Incomplete paired kit")
    for pid,part in parts.items():
        digest=hashlib.sha256((directory/(pid+".glb")).read_bytes())
        if part.get("collision_triangles"):
            digest.update((directory/(pid+"_c.glb")).read_bytes())
        if digest.hexdigest()!=part["signature"]:
            raise ValueError(f"Digest mismatch for {pid}")
    return parts


def compile_report(index,parts):
    port=a.PORTS[index]
    src=a.HOSTS[index]
    original=survey.read(src)
    candidate={}
    for name in (a.OLD[index],a.OLD[index]+"_glass"):
        block=original["block_part_ids"].index(name)
        rows=[row for row in original["instances"] if row[0]==block]
        if len(rows)!=1:
            raise ValueError(f"Ambiguous terminal host {name}")
        replacement=name.replace(a.OLD[index],a.NEW[index])
        candidate[name]=dict(source=original["blocks"][block],target=a.asset(replacement),
                             kind=replacement,instance=rows[0][2:6])
    doc=dict(schema=a.SCHEMA,port=index,origin=port.origin,yaw=round(port.yaw,5),
             host=src,host_sha1=hashlib.sha1((a.PLACES/(src+".json")).read_bytes()).hexdigest(),
             required=[a.asset(p).split(".")[0] for p in parts],bay=candidate,
             blocks=[],block_part_ids=[],instances=[],player_spots={},npc_spots=[],walk_paths=[],lights=[])
    def place(name,where,yaw=.0):
        ids=doc["block_part_ids"]
        for pid in (name,name+"_glass") if name+"_glass" in parts else (name,):
            if pid not in ids:
                ids.append(pid)
                package=(a.asset(pid) if pid in parts else
                         f"/Game/Art/Modular/MicroKitHighSociety/SM_{pid}.SM_{pid}")
                doc["blocks"].append(package)
            pal=0 if index else 1
            doc["instances"].append([ids.index(pid),pal,*port.xyz(*where),round(yaw+port.yaw,5)])
    for pid,position in a.stationary(index):
        place(pid,position)
    for pid,position,yaw in a.furniture(index):
        place(pid,position,yaw)
    def marker(key,pt,yaw):
        return dict(id="starling_"+key,point=port.xyz(*pt),facing=port.vector(yaw))
    entrance=routes.entry(index)[0]
    for text,at,yaw in (
            ("arrival",entrance,90. if index else .0),("door",(.0,.0,.0),-90.),
            ("counter",a.CUSTOMER,.0),("postmarks",(-3.62,-6.731,.0),-90.),
            ("archive",(-12.877,-7.626,.0),90.),("gate",a.HOLD,-90.),
            ("sky",(-14.56,-17.862,.0),-90.),("ferry",(-.021,-4.131,.0),90.)):
        doc["player_spots"]["starling_"+text]=marker(text,at,yaw)
    for tag,role,pose,pt,yaw in routes.actors(index):
        spot=marker(tag,pt,yaw)
        spot.update(role=role,pose=pose)
        if tag in ("observer","regular"):
            spot.update(social=True)
        doc["npc_spots"].append(spot)
    for label,points in routes.walk(index):
        for n,(start,end) in enumerate(zip(points,points[1:])):
            if min(start[1],end[1])<a.HOLD[1]-.01:
                continue  # vehicle and its moving doors stay out of the public walk network
            doc["walk_paths"].append(dict(name=f"starling_{label}_{n:02d}",closed=False,
                                          points=[port.xyz(*start),port.xyz(*end)]))
    for label,pt,lumens,radius,colour in routes.lights(index):
        doc["lights"].append(dict(name="starling_"+label,point=port.xyz(*pt),colour=colour,
                                  lumens_suggested=lumens,radius_m=radius,source_radius_m=.318))
        if index==0:
            panels=list(routes.station_panels(label))
            if panels:
                for lamp in panels:
                    lamp["point"]=port.xyz(*lamp.pop("at"))
                    for field in ("aim","axis"):
                        x,y,z=lamp[field]
                        c,s,_=port.vector(.0)
                        lamp[field]=[round(x*c-y*s,8),round(x*s+y*c,8),z]
                doc["lights"][-1]["panels"]=panels
    return doc


def audit(index,directory):
    source=deck_survey.MeshDirectory(directory)
    site=survey.local_scene(index,source)
    cases=[]
    for collision in (False,True):
        survey.loading(index,source,site,collision)
        result=survey.audit_routes(index,source,site,collision)
        result.update(eye_lines=survey.vision(index,source,site,collision),collision=collision)
        cases.append(result)
    return dict(routes=cases,gate=survey.pressure(source,site),views=survey.sight(source,site))


def write(directory=a.KIT,out_dir=a.PLACES):
    parts=inspect(directory)
    for i,slug in enumerate(a.REPORTS):
        plan=compile_report(i,parts)
        result=audit(i,directory)
        out_dir.mkdir(parents=True,exist_ok=True)
        path=out_dir/(slug+".json")
        path.write_text(json.dumps(plan,indent=2,allow_nan=False)+"\n")
        print(path,len(plan["instances"]),len(plan["walk_paths"]),result,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=a.PLACES)
    parser.add_argument("--kit-dir",type=Path,default=a.KIT)
    args=parser.parse_args()
    write(args.kit_dir,args.out_dir)

