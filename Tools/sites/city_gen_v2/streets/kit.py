"""Publish independently instanced shop, service and traffic meshes."""
from __future__ import annotations

import hashlib
import json
from functools import partial

from ....world.orbital_decks.parts import Part
from . import fleet,plan as p,pavilion,shelves,avenue,tea,post,stalls


COMPONENTS=dict(civic=partial(fleet.express,mail=True),postdoor=partial(fleet.shutter,mail=True),envelope=fleet.envelope,
                press=fleet.express,freight=fleet.freight,fresh=fleet.produce,car=fleet.commuter,
                brake=fleet.brake,shutter=fleet.shutter,issue=fleet.delivery)
MOVING=set(COMPONENTS)
COMPONENTS.update(pavilion=pavilion.donor,library=shelves.build,platen=shelves.platen)
COMPONENTS.update(exchange=tea.build,tea_lid=tea.lid,letter=post.build,lever=post.lever,selector=post.selector,carrier=post.capsule)
MOVING.update(("platen","tea_lid","lever","selector","carrier"))
COMPONENTS.update(barrow=stalls.barrow,parasol=stalls.table,baggage=stalls.parcels)
COMPONENTS.update(signal=avenue.post,walk=avenue.walk,pause=avenue.pause,
                  red=partial(avenue.lens,colour="beacon"),amber=partial(avenue.lens,colour="amber"),
                  go=partial(avenue.lens,colour="cyan"),lamp=avenue.light,
                  kiosk=avenue.shelter,depot=partial(avenue.shelter,press=False),box=avenue.signal_letter)
MOVING.update(("walk","pause","red","amber","go"))


def compile_kit(directory=p.KIT,selection=None):
    pieces=[]
    for name,build in COMPONENTS.items():
        if selection and name not in selection:
            continue
        mesh=Part()
        mesh.mesh.signage="quiet"
        build(mesh)
        for entry in mesh.export("sl01_"+name,directory):
            key=entry['id']
            stamp=hashlib.sha256((directory/(key+".glb")).read_bytes())
            if "collision_triangles" in entry:
                stamp.update((directory/(key+"_c.glb")).read_bytes())
            entry.update(signature=stamp.hexdigest(),moving=name in MOVING)
            print(key,entry["triangles"],entry.get("collision_triangles",0),len(entry["materials"]),flush=True)
            pieces.append(entry)
    if not selection:
        manifest=dict(schema=p.SCHEMA,folder=p.FOLDER,parts=pieces)
        (directory/p.MANIFEST).write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    return pieces
