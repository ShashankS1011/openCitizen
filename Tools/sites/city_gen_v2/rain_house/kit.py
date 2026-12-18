"""Publish the original bridge, plaster arcade and studio kit."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from . import architecture,atelier,craft,plan as a,sky,waterworks


STATIC={
    "rh01_register":architecture.register,
    "rh01_clock":architecture.clock,
    "rh01_span":architecture.span,
    "rh01_ink":architecture.ink,
    "rh01_stair":architecture.stair,
    "rh01_wash":architecture.wash,
    "rh01_shop":architecture.shop,
    "rh01_crown":sky.terrace,
    "rh01_sherbet":sky.sherbet,
    "rh01_clay":atelier.clay,
    "rh01_desk":atelier.clerk,
    "rh01_press":atelier.basin,
    "rh01_loom":atelier.dye,
    "rh01_diverter":waterworks.clock,
    "rh01_taps":waterworks.vessels,
}
MOVING={
    "rh01_urn":atelier.thrown,
    "rh01_mark":waterworks.mark,
    "rh01_job":waterworks.active_job,
    "rh01_wax":atelier.wheel,
    "rh01_boat":atelier.shuttle,
    "rh01_valve":waterworks.toggle,
    "rh01_level":waterworks.water,
    "rh01_jet":waterworks.spill,
    "rh01_selector":waterworks.selector,
    "rh01_time":waterworks.sun_hand,
}


def compile_kit(directory=a.KIT,selection=None):
    entries=[]
    for name,generate in (STATIC|MOVING).items():
        if selection and name not in selection:
            continue
        p=craft.new()
        generate(p)
        for part in p.export(name,directory):
            pid=part["id"]
            signature=hashlib.sha256()
            files=[pid+".glb"]
            if part.get("collision_triangles"):
                files.append(pid+"_c.glb")
            for file in files:
                signature.update((directory/file).read_bytes())
            part.update(moving=name in MOVING,signature=signature.hexdigest())
            print(pid,part["triangles"],part.get("collision_triangles",0),len(part["materials"]),flush=True)
            entries.append(part)
    if not selection:
        (directory/a.MANIFEST).write_text(json.dumps(dict(schema=a.SLUG,parts=entries,folder=a.FOLDER),
                                                      indent=2,allow_nan=False)+"\n")
    return entries


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir",type=Path,default=a.KIT)
    compile_kit(p.parse_args().out_dir)

