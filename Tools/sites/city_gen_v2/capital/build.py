"""Publish the optional Capital Quay layer, after surveying actual kit geometry."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .layout import generate
from .plan import KIT, OUTPUT, SITE


def build(output=OUTPUT,directory=KIT,site=SITE):
    from .survey import audit
    base=json.loads(site.read_text())
    data=generate(base,directory)
    stats=audit(base,data,directory)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    print("Capital Quay", {k:len(data[k]) for k in
          ("pads","blocks","instances","npc_spots","walk_paths","lights","transfers")})
    print(stats)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    parser.add_argument("--kit",type=Path,default=KIT)
    parser.add_argument("--site",type=Path,default=SITE)
    args=parser.parse_args()
    build(args.output,args.kit,args.site)
