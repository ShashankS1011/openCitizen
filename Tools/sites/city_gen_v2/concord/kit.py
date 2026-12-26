"""Build the civic promenade as independent modules with hidden collision."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from ....world.orbital_decks.parts import Part
from ....world.orbital_decks.deck_survey import BASE

from . import atlas, court, crossing, suites


KIT=BASE/"concord"
FOLDER="/Game/Art/Modular/Concord"
MANIFEST="concord.json"
PIECES={
    "cc01_span": crossing.build,
    "cc01_atlas": atlas.build,
    "cc01_forum": court.build,
    "cc01_suites": suites.build,
}


def package(name):
    return f"{FOLDER}/SM_{name}.SM_{name}"


def compile_kit(directory=KIT):
    sections=[]
    for name,make in PIECES.items():
        body=Part()
        body.mesh.signage="quiet"
        make(body)
        for part in body.export(name,directory):
            signature=hashlib.sha256((directory/(part["id"]+".glb")).read_bytes())
            if "collision_triangles" in part:
                signature.update((directory/(part["id"]+"_c.glb")).read_bytes())
            part.update(signature=signature.hexdigest(),moving=False)
            sections.append(part)
            print(part["id"],part["triangles"],part.get("collision_triangles",0),len(part["materials"]))
    manifest=dict(schema="concord_v1",folder=FOLDER,parts=sections)
    (directory/MANIFEST).write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    return sections


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    compile_kit(parser.parse_args().out_dir)

