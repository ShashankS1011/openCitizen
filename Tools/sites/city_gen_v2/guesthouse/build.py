"""Build and survey the optional Tern House layer without changing the city.

    python3 -m Tools.sites.city_gen_v2.guesthouse.build

The generated manifest is written only after the original street tile,
current model signatures and the paired collision surveys have passed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ....unreal import import_tern_house as importer
from . import kit,layout,plan,survey


def build(directory=plan.KIT,output=plan.OUTPUT,existing=False):
    if not existing:
        kit.compile_kit(directory)
    parts=importer.validate(directory)
    base=json.loads(plan.SITE.read_text())
    layer=layout.generate(base,directory)
    summary=survey.audit(base,layer,directory)
    counts={k:len(layer[k]) for k in ("required","blocks","instances","full_shells","walk_paths","npc_spots","lights","fixtures")}
    print("Exterior and interior survey",summary,flush=True)
    print(f"{len(parts)} Tern modules",counts,flush=True)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(layer,separators=(",",":"),allow_nan=False)+"\n")
    return layer


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit",type=Path,default=plan.KIT)
    cli.add_argument("--layer",type=Path,default=plan.OUTPUT)
    cli.add_argument("--existing",action="store_true",help="Reuse a previously exported kit")
    args=cli.parse_args()
    build(args.kit,args.layer,args.existing)

