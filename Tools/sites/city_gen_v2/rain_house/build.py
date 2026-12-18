"""Generate, audit and publish the reversible Rain House layer."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import kit, layout, plan as a, survey


def build(directory=a.KIT,output=a.DATA,existing=False):
    directory.mkdir(exist_ok=True,parents=True)
    if not existing:
        kit.compile_kit(directory)
    proof=survey.survey(directory)
    result=layout.generate(directory)
    Path(output).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("Rain House",[(k,len(result[k])) for k in (
        "required","instances","walk_paths","fixtures","npc_spots")])
    print(proof)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,default=a.KIT)
    p.add_argument("--output",type=Path,default=a.DATA)
    p.add_argument("--existing",action="store_true",help="Audit an already built mesh kit")
    args=p.parse_args()
    build(args.directory,args.output,args.existing)
