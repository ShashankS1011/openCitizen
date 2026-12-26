"""Produce the standalone public-places editor import set."""
from __future__ import annotations

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path

from ....world.orbital_decks.parts import Part
from . import east_market, hoist, landing, medina
from .loop import (ARCADE,CABIN,DOOR,FOLDER,GANGWAY,GEOM,JETTY,KIT)


def compile_kit(directory=KIT):
    spec=json.loads(GEOM.read_text())
    chunk=next(c for c in spec["chunks"] if any(d["number"]==1 for d in c.get("berths",())))
    dock=next(d for d in chunk["berths"] if d["number"]==1)
    recipe={GANGWAY:partial(landing.crown,dock=dock),JETTY:partial(east_market.pavilion,dock=dock),
            DOOR:landing.gate,CABIN:landing.cabin, ARCADE:partial(landing.arcade,chunk=chunk)}
    recipe.update(medina.RECIPE)
    recipe.update(hoist.RECIPE)
    sections=[]
    for name,build in recipe.items():
        model=Part()
        if name in medina.RECIPE or name in hoist.RECIPE:
            model.mesh.lettering_style = "copper"
        else:
            model.mesh.signage = "quiet"
        build(model)
        for part in model.export(name,directory):
            names=[part["id"]+".glb"]
            if part.get("collision_triangles"):
                names.append(part["id"]+"_c.glb")
            signature=hashlib.sha256()
            for item in names:
                signature.update((directory/item).read_bytes())
            part.update(signature=signature.hexdigest(),moving=name in (DOOR,CABIN,hoist.CAB,hoist.SHUTTER))
            sections.append(part)
            print(part["id"],part["triangles"],part.get("collision_triangles",0),
                  part["bounds_min"],part["bounds_max"])
    (directory/"public_places.json").write_text(json.dumps(
        {"schema":"public_places_v1","folder":FOLDER,"parts":sections},
        indent=2,allow_nan=False)+"\n")
    return sections


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    compile_kit(parser.parse_args().out_dir)

