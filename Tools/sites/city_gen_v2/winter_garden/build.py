"""Compile meshes, check both physical and visual geometry and emit a compatible sidecar."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import kit,layout,survey
from .plan import KIT,OUTPUT,SITE


def generate(directory=KIT,output=OUTPUT):
    base=json.loads(SITE.read_text())
    kit.compile_kit(directory)
    plan=layout.generate(base,directory)
    result=survey.audit(base,plan,directory)
    print(json.dumps(result,indent=2))
    output.write_text(json.dumps(plan,indent=2,allow_nan=False)+"\n")
    return plan,result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",type=Path,default=KIT)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    cli=parser.parse_args()
    generate(cli.out_dir,cli.output)

