"""Compile the new shop and gallery meshes with matching walkable geometry."""
from __future__ import annotations

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path

from ....world.orbital_decks import passage, salon
from ....world.orbital_decks.parts import Part
from ..capital.kit import absolute
from . import bridge, craft, housing, paving, port, shops, waystations
from .plan import ALLEY, DECK, FOLDER, KIT, LAND, MANIFEST, SCHEMA, X

STAIR=(X,741.021,LAND)
SPAN=(X,759.,DECK)
HALL=(-351.,736.,LAND)
ARCADE=(-372.,737.,LAND)
LOOKOUT=(-343.54,781.53,ALLEY)


def _repair(p):
    absolute(shops.atelier,ARCADE)(p)
    absolute(shops.loom,ARCADE)(p)


def _shopfront(p):
    """Keep the pressure barrier but omit the trim through the shop counters."""
    passage.gallery(p,concession=True)
    # The existing, separately placed od01_gallery_glass is unchanged.
    del p.mesh.faces[p.glass,False]


PIECES={
    "sm01_rise":absolute(bridge.rise,STAIR),
    "sm01_gantry":absolute(bridge.gallery,SPAN),
    "sm01_galleries":absolute(housing.colonnade,HALL),
    "sm01_corner":housing.older,
    "sm01_floor":housing.level,
    "sm01_loft":partial(housing.level,older=True),
    "sm01_cooling":housing.roof,
    "sm01_tank":housing.tank,
    "sm01_lantern":shops.lamp_shop,
    "sm01_repair":_repair,
    "sm01_pavilion":shops.pavilion,
    "sm01_lookout":absolute(shops.overlook,LOOKOUT),
    "sm01_clock":craft.stamp,
    "sm01_stamp":partial(craft.stamp,finish=True),
    "sm01_handoff":waystations.handoff,
    "sm01_baker":waystations.bakery,
    "sm01_triage":waystations.clinic,
    "sm01_desk":waystations.agent,
    "sm01_lights":waystations.concourse,
    "sm01_sill":waystations.seam,
    "sm01_street":absolute(paving.street,paving.COURT),
    "sm01_terrace":absolute(paving.upper,paving.UPPER),
    "sm01_counter":partial(salon.cocktail_bar,open_middle=True),
    "sm01_marketbar":partial(salon.cocktail_bar,open_middle=True,label="SAFFRON"),
    "sm01_shopfront":_shopfront,
    **{"sm01_"+name:getattr(port,name)for name in port.PARTS},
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
            obj.update(signature=signature.hexdigest(),moving=False)
            result.append(obj)
            print(pid,obj["triangles"],obj.get("collision_triangles",0),len(obj["materials"]),flush=True)
    manifest=dict(schema=SCHEMA,folder=FOLDER,parts=result)
    (directory/MANIFEST).write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    compile_kit(parser.parse_args().out_dir)

