"""Compose a complete, optional city layer without editing the NEXT manifest."""
from __future__ import annotations

import json
from ..guesthouse.layout import at,heading,spot
from . import plan as p,roads,routes,curbs,avenue,terraces,people


def generate(base,directory,include_routes=True):
    modules=set()
    required=[p.WHEEL.split(".")[0]]
    for rec in json.loads((directory/p.MANIFEST).read_text())["parts"]:
        pid=rec["id"]
        modules.add(pid)
        required.append(p.package(pid).split(".")[0])
        if "collision_triangles" in rec:
            required.append(p.package(pid+"_c").split(".")[0])
    data=dict(schema=p.SCHEMA,site=base["name"],required=required,streets=curbs.changes(base),
              blocks=[],block_part_ids=[],instances=[],walk_paths=list(routes.links()),
              npc_spots=list(people.posts()),player_spots=dict(people.marks()),lights=[],signals=[])
    ids=data["block_part_ids"]

    def add(name,frame,required=True):
        pid="sl01_"+name
        if pid not in modules:
            if required: raise ValueError(pid)
            return
        for key in (pid,pid+"_glass"):
            if key not in modules:
                continue
            if key not in ids:
                ids.append(key)
                data["blocks"].append(p.package(key))
            data["instances"].append([ids.index(key),0,*frame])

    add("pavilion",p.LIBRARY)
    add("library",p.LIBRARY)
    add("exchange",p.TEA)
    add("letter",p.CIVIC)
    data["signals"]=list(avenue.signals())
    for pole in data["signals"]:
        add("signal",pole["frame"])
    add("kiosk",(449.081,892.372,11.52,.0))
    add("depot",(-68.182,352.988,3.945,-90.))
    def reuse(name,frame):
        if name not in ids:
            if name==terraces.CHAIR:
                path=f"/Game/Art/Modular/MicroKitHighSociety/SM_{name}.SM_{name}"
            else:
                path=base["blocks"][base["block_part_ids"].index(name)]
            ids.append(name)
            data["blocks"].append(path)
        data["instances"].append([ids.index(name),2,*frame])

    terraces.populate(add,reuse)
    for pos,lm,r,c,source in terraces.lamps():
        data["lights"].append(dict(kind="street",point=pos,lumens_suggested=lm,
                                   radius_m=r,colour=c,source_radius_m=source))
    data["lights"].extend(terraces.reading_lights())
    if include_routes:
        data["lanes"]=roads.routes()
    return data

