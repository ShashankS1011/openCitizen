"""Build the Winter Garden, waterfront vehicles and civic towers."""
from __future__ import annotations

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path

from ....world.orbital_decks.parts import Part
from ..capital import elevator
from ..capital.kit import absolute
from . import arcade, curb, rolling_stock, glasshouse, orangery, towers
from .plan import BASE, CAB, CAR_X, CAR_Y, COACH, FOLDER, KIT, MANIFEST, SCHEMA, SKY

MOVING={COACH,"wg01_scarlet","wg01_wheel","wg01_leaf","wg01_step",CAB}

PIECES={
    "wg01_arcade":absolute(arcade.frame,(CAR_X,CAR_Y,BASE)),
    "wg01_shaft":absolute(arcade.shaft,(CAR_X,CAR_Y,BASE)),
    "wg01_hydro":arcade.conservatory,
    "wg01_atrium":absolute(glasshouse.exhibits,(CAR_X,CAR_Y,BASE)),
    "wg01_orangery":absolute(orangery.platform,(11.311,CAR_Y,SKY)),
    "wg01_pier":absolute(orangery.pier,(CAR_X,CAR_Y,13.1)),
    "wg01_roses":glasshouse.bed,
    "wg01_lilies":partial(glasshouse.bed,show=True),
    "wg01_bouquets":glasshouse.bouquet,
    CAB:partial(elevator.cabin,badge="WG",title="GARDEN",labels=("03  GARDEN","02  CANOPY","01  MARKET"),name="BAY"),
    "wg01_shelter":curb.shelter,
    "wg01_refuge":curb.refuge,
    "wg01_crossing":curb.crossing,
    **{"wg01_stop_"+s:partial(curb.nameplate,index=i) for i,s in enumerate(("crown","east","garden","civic"))},
    COACH:rolling_stock.coach,
    "wg01_scarlet":partial(rolling_stock.coach,scarlet=True),
    "wg01_wheel":rolling_stock.wheel,
    "wg01_step":rolling_stock.step,
    "wg01_leaf":rolling_stock.leaf,
    **towers.MODULES,
}


def compile_kit(directory=KIT):
    result=[]
    for name,assemble in PIECES.items():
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
    (directory/MANIFEST).write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    compile_kit(parser.parse_args().out_dir)
