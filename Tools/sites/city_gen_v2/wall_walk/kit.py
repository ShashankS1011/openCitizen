"""Build the six Wall Walk houses as a separate Nanite kit."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from ....world.orbital_decks.parts import Part
from ....world.orbital_decks.deck_survey import BASE

from . import architecture


KIT=BASE/"wall_walk"
FOLDER="/Game/Art/Modular/WallWalk"
MANIFEST="wall_walk.json"


def compile_kit(directory=KIT):
    sections=[]
    for style in range(len(architecture.NAMES)):
        name=architecture.key(style)
        body=Part()
        body.mesh.lettering_style = "copper"
        architecture.build(body,style)
        part,=body.export(name,directory)
        signature=hashlib.sha256()
        for suffix in (".glb","_c.glb"):
            signature.update((directory/(name+suffix)).read_bytes())
        part.update(signature=signature.hexdigest(),moving=False)
        sections.append(part)
        print(name,part["triangles"],part["collision_triangles"],len(part["materials"]))
    manifest=dict(schema="wall_walk_v1",folder=FOLDER,parts=sections)
    (directory/MANIFEST).write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    return sections


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    compile_kit(parser.parse_args().out_dir)
