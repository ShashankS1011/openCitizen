"""Build the Tern House guest suites, public galleries and practical roof."""
from __future__ import annotations

import argparse
import hashlib
import json
from functools import partial
from pathlib import Path

from ....world.orbital_decks.parts import Part
from . import camera,partitions,structure,salons,suites,roof,quay
from .plan import FOLDER,HEIGHT,KIT,MANIFEST,ROOF,SCHEMA,ROOMS,hand,shell,style


def core(p):
    structure.plinth(p)
    structure.shell(p)
    for n in range(1,4):
        structure.slab(p.moved(z=n*HEIGHT))


def vestibules(p):
    for floor in range(4):
        structure.landing(p.moved(z=floor*HEIGHT),floor)


def floors(p):
    for floor in (1,2):
        partitions.private(p.moved(z=floor*HEIGHT),floor)


SALONS=("reader","surveyor","painter","cartographer")

PIECES={
    "th01_house":core,
    "th01_door":partitions.leaf,
    "th01_clock":salons.hand,
    "th01_water":suites.stream,
    quay.TRIMMED:quay.build,
    "th01_library":camera.library,
    "th01_lab":camera.laboratory,
    "th01_plate":camera.plate,
    "th01_photo":camera.first_light,
    "th01_belvedere":roof.deck,
    **{"th01_"+name:partial(roof.profile,variant=i)
       for i,name in enumerate(("tent","vault","pagoda"))},
    "th01_stair":structure.stair,
    "th01_landings":vestibules,
    "th01_salons":partitions.commons,
    "th01_desk":salons.lobby,
    "th01_breakfast":salons.breakfast,
    "th01_club":salons.club,
    "th01_service":salons.service,
    "th01_suite_walls":floors,
    "th01_west":partial(suites.guestroom,west=True),
    "th01_east":partial(suites.guestroom,west=False),
    **{"th01_"+name: partial(suites.salon,variant=i)
       for i,name in enumerate(SALONS)},
    **{"th01_"+k:partial(structure.identity,variant=i)
       for i,k in enumerate(("fern","sound","claret"))},
}
MOVING={"th01_plate","th01_photo","th01_door","th01_clock","th01_water"}


def components(index):
    """Repeat the same core and openings at each plot. Vary the public finishes."""
    for pid in ("house","salons","desk","breakfast","club","service","landings","suite_walls",("fern","sound","claret")[index%3]):
        yield "th01_"+pid,(.0,.0,.0)
    yield "th01_library",(.0,.0,HEIGHT)
    yield "th01_lab",(.0,.0,HEIGHT*2.)
    yield "th01_belvedere",(.0,.0,ROOF)
    yield "th01_"+("tent","vault","pagoda")[index%3],(.0,.0,ROOF)
    for level in range(3):
        yield "th01_stair",(.0,.0,HEIGHT*level)
    for code in ROOMS:
        yield "th01_west" if hand(code)<0 else "th01_east",shell(code,.0,.0)
        yield "th01_"+SALONS[style(index,code)],shell(code,7.776,-5.562)


CHAIR="mkhs_designer_accent_armchair_1m"
SOFA="mkl_lounge_sofa_curved"


def furniture(index):
    """Use real registered seats with a viable front approach and room to stand."""
    def prop(pid,room,xyz,yaw=.0):
        return dict(part_id=pid,room=room,local_pos=xyz,yaw_deg=yaw)
    yield prop(SOFA,"breakfast",(-6.521,.322,.0))
    yield prop(SOFA,"club",(6.878,.166,.0))
    yield prop(CHAIR,"breakfast",(-5.823,-6.746,.0),168.)
    yield prop(CHAIR,"library",(-2.901,7.698,HEIGHT),0.)
    yield prop(CHAIR,"library",(1.092,7.813,HEIGHT),17.)
    yield prop(SOFA,"garden",(-4.757,6.052,ROOF+.022),.0)
    yield prop(SOFA,"garden",(-4.756,.886,ROOF+.022),180.)
    yield prop(CHAIR,"garden",(2.416,-5.272,ROOF+.022),-11.)
    yield prop(CHAIR,"garden",(5.633,-4.582,ROOF+.022),18.)
    for code in ROOMS:
        for i in (-1.,1.):
            yield prop(CHAIR,f"salon_{code}",shell(code,7.783+i*.759,-3.777,.0),-i*hand(code)*9.)


def compile_kit(directory=KIT,selection=None):
    result=[]
    for name,assemble in PIECES.items():
        if selection is not None and name not in selection:
            continue
        part=Part()
        part.mesh.signage="quiet"
        assemble(part)
        for entry in part.export(name,directory):
            pid=entry["id"]
            sig=hashlib.sha256((directory/(pid+".glb")).read_bytes())
            if "collision_triangles" in entry:
                sig.update((directory/(pid+"_c.glb")).read_bytes())
            entry.update(signature=sig.hexdigest(),moving=pid.removesuffix("_glass") in MOVING)
            result.append(entry)
            print(pid,entry["triangles"],entry.get("collision_triangles",0),len(entry["materials"]),flush=True)
    manifest=dict(schema=SCHEMA,folder=FOLDER,parts=result)
    if selection is None:
        (directory/MANIFEST).write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    compile_kit(parser.parse_args().out_dir)

