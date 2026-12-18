"""Compile Starling Post terminal variants against the original architectural kits."""
from __future__ import annotations

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path

from ..orbital_decks.parts import Part
from . import deck, hall, office, plan as a, rooms, skylark, vestibule


PIECES={
    "sp01_transfer":vestibule.transfer,
    "sp01_lantern":vestibule.lantern,
    "sp01_orbit":partial(hall.shell,city=False),
    "sp01_quay":partial(hall.shell,city=True),
    "sp01_skylark":skylark.cabin,
    "sp01_gate":skylark.gate,
    "sp01_office":office.office,
    "sp01_deck":deck.deck,
    "sp01_press":partial(rooms.room,city=False),
    "sp01_loft":partial(rooms.room,city=True),
    "sp01_planet":rooms.planet,
    "sp01_mural":rooms.mural,
    "sp01_blue":office.stamp,
    "sp01_red":partial(office.stamp,red=True),
    "sp01_shade":skylark.visor,
    "sp01_gear":skylark.gear,
    "sp01_clock":vestibule.minute,
    "sp01_hour":vestibule.hour,
}


def compile_kit(directory=a.KIT,selection=None):
    parts=[]
    for name,make in PIECES.items():
        if selection is not None and name not in selection:
            continue
        p=Part()
        make(p)
        for part in p.export(name,directory):
            pid=part["id"]
            files=[directory/(pid+".glb")]
            if "collision_triangles" in part:
                files.append(directory/(pid+"_c.glb"))
            digest=hashlib.sha256()
            for f in files:
                digest.update(f.read_bytes())
            part.update(signature=digest.hexdigest(),moving=name in a.MOVING)
            parts.append(part)
            print(pid,part["triangles"],part.get("collision_triangles",0),len(part["materials"]),flush=True)
    if selection is None:
        doc=dict(schema=a.SCHEMA,folder=a.FOLDER,parts=parts)
        (directory/a.MANIFEST).write_text(json.dumps(doc,indent=2,allow_nan=False)+"\n")
    return parts


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=a.KIT)
    compile_kit(parser.parse_args().out_dir)

