"""Deterministic GLBs with custom collision and separate glass."""
from __future__ import annotations

from functools import partial
import hashlib
import json

from ..orbital_decks.parts import Part
from . import plan as a,passage,botany,envelope,mail,fitout


COMPONENTS={
    "vestibule":passage.throat, "platform":passage.platform, "selector":passage.selector,
    "drum":envelope.floor, "shell":envelope.canopy, "sun":envelope.sun,
    "stair":passage.stair, "balcony":passage.balcony,
    "counter":mail.counter, "postmark":mail.press, "note":mail.note,
    "daylight":mail.starboard, "herbs":mail.exchange,
    "dawn":partial(mail.case,seed=677), "night":partial(mail.case,seed=801),
    "root":botany.island, "carousel":botany.carousel, "bud":botany.bud,
    "tree":botany.crown, "palm":botany.palm,
    "fern":botany.trough, "orchid":partial(botany.trough,orchard=True),
    "vine":botany.trellis, "lamps":fitout.lamps, "dial":fitout.dial,
    "baffle":fitout.canopy, "needle":fitout.needle,
}


def compile_kit(directory=a.KIT,selection=None):
    parts=[]
    for name,make in COMPONENTS.items():
        if selection and name not in selection:
            continue
        model=Part()
        make(model)
        for part in model.export("hg01_"+name,directory):
            files=[directory/(part["id"]+".glb")]
            if "collision_triangles" in part:
                files.append(directory/(part["id"]+"_c.glb"))
            checksum=hashlib.sha256()
            for path in files:
                checksum.update(path.read_bytes())
            part.update(signature=checksum.hexdigest(),moving=name in a.MOVING)
            parts.append(part)
            print(part["id"],part["triangles"],part.get("collision_triangles",0),len(part["materials"]),flush=True)
    if not selection:
        doc=dict(schema=a.SCHEMA,folder=a.FOLDER,parts=parts)
        (directory/a.MANIFEST).write_text(json.dumps(doc,indent=2,allow_nan=False)+"\n")
    return parts


if __name__=="__main__":
    import argparse
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=a.KIT)
    parser.add_argument("names",nargs="*")
    args=parser.parse_args()
    compile_kit(args.out_dir,args.names or None)

