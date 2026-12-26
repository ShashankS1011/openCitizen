"""Compile the standalone Capital Quay assets and their exact collision partners."""
from __future__ import annotations

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path

from ....world.orbital_decks.parts import Part

from . import boarding, cupola, elevator, hall, interiors, promenade, runway
from .plan import BASE, CAB, FOLDER, KIT, MANIFEST, NAMES, SCHEMA, X


def absolute(make,origin):
    def place(p):
        make(p.moved(*(-v for v in origin)))
    return place


BRIDGE_ORIGIN=(-32.,.0,.0)
HALL_ORIGIN=(X,-6.,BASE)
PIECES={
    "cq01_span":absolute(boarding.bridge,BRIDGE_ORIGIN),
    "cq01_pavilion":absolute(hall.build,HALL_ORIGIN),
    "cq01_cupola":absolute(cupola.roof,HALL_ORIGIN),
    "cq01_desks":absolute(interiors.furniture,HALL_ORIGIN),
    CAB:elevator.cabin,
    "cq01_promenade":promenade.promenade,
    "cq01_window":promenade.horizon,
    "cq01_end":promenade.endcap,
    "cq01_exit":promenade.threshold,
    "cq01_board":promenade.directory,
    "cq01_crossing":promenade.walkout,
    "cq01_berth":runway.anchorage,
    "cq01_crane":runway.crane,
    **{"cq01_"+name.lower():partial(promenade.nameplate,index=i) for i,name in enumerate(NAMES)},
}


def compile_kit(directory=KIT):
    result=[]
    for name,assemble in PIECES.items():
        part=Part()
        part.mesh.signage="quiet"
        assemble(part)
        for obj in part.export(name,directory):
            pid=obj["id"]
            signature=hashlib.sha256((directory/(pid+".glb")).read_bytes())
            if "collision_triangles" in obj:
                signature.update((directory/(pid+"_c.glb")).read_bytes())
            obj.update(signature=signature.hexdigest(),moving=pid==CAB)
            result.append(obj)
            print(pid,obj["triangles"],obj.get("collision_triangles",0),len(obj["materials"]),flush=True)
    manifest=dict(schema=SCHEMA,folder=FOLDER,parts=result)
    (directory/MANIFEST).write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    compile_kit(parser.parse_args().out_dir)
