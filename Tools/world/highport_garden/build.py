"""Build the self-contained Highport glasshouse plan, with host validation."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from . import layout,lights,plan as a,routes,survey


def generate(directory=a.KIT):
    report=layout.placements_in_report(directory)
    report.update(walk_paths=list(routes.links()),npc_spots=list(routes.posts()),
                  player_spots=dict(routes.marks()),lights=list(lights.layout()))
    return report


def write(directory=a.KIT,out=a.OUT):
    from ...unreal.import_highport_garden import validate
    validate(directory)
    result=generate(directory)
    survey.service_space(directory)
    print(survey.walk(directory))
    out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print({k:len(v) for k,v in result.items() if isinstance(v,(list,dict))})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=a.KIT)
    parser.add_argument("--output",type=Path,default=a.OUT)
    ns=parser.parse_args()
    write(ns.source,ns.output)

