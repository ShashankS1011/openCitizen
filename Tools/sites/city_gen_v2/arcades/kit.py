"""Compile the arcade kit. Structural hosts and tenants instance independently."""
import hashlib
import json
from Tools.world.orbital_decks.parts import Part
from . import plan as a, flights,structure,vault,tenant,objects,citysigns,post
from functools import partial

COMPONENTS={"ap01_stairs":flights.lower,"ap01_markethall":structure.shell}


for house in a.HOUSES:
    COMPONENTS["ap01_"+house.key]=partial(vault.hall,house=house)


SIDE={name:side for h in a.HOUSES for name,side in zip(h.tenant,(-1,1))}
for shop in a.TENANTS:
    COMPONENTS["ap01_"+shop.key]=partial(tenant.fit,t=shop,side=SIDE[shop.key])


for name in a.PRECINCTS.values():
    COMPONENTS["ap01_name_"+name.lower()]=partial(objects.plate,title=name)
for route in citysigns.POSTS:
    COMPONENTS["ap01_route_"+route]=partial(citysigns.build,leg=route)
COMPONENTS.update(ap01_parcel=objects.parcel,ap01_hand=objects.pointer,ap01_car=objects.gondola,
                  ap01_crest=objects.crest,ap01_sorting=post.build)
MOVING={"ap01_parcel","ap01_hand","ap01_car"}


def components(index=0,title=None,shops=None,live_clock=False):
    house=a.HOUSES[index]
    display=title or ("UPTOWN","NEON","CIVIC","ATLAS","SUMMIT")[index]
    for name in ("markethall","stairs",house.key,"name_"+display.lower(),*(shops or house.tenant)):
        yield "ap01_"+name, (.0,.0,.0,.0)
    if house.motif=="clock" and not live_clock:
        yield "ap01_crest",(.0,.0,.0,.0)


def compile_kit(directory=a.KIT,selection=None):
    pieces=[]
    for name,build in COMPONENTS.items():
        if selection and name not in selection:
            continue
        p=Part()
        p.mesh.signage="quiet"
        if name.startswith("ap01_name_"):
            p.mesh.sign_gap=.0075  # to the fascia of the arcade house behind it
        build(p)
        for entry in p.export(name,directory):
            print(entry['id'],entry['triangles'],entry.get('collision_triangles',0),len(entry["materials"]),flush=True)
            pid=entry['id']
            sig=hashlib.sha256((directory/(pid+".glb")).read_bytes())
            if "collision_triangles" in entry:
                sig.update((directory/(pid+"_c.glb")).read_bytes())
            entry.update(signature=sig.hexdigest(),moving=pid in MOVING)
            pieces.append(entry)
    if not selection:
        manifest=dict(schema=a.SCHEMA,folder=a.FOLDER,parts=pieces)
        (directory/a.MANIFEST).write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    return pieces
