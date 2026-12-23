"""Rebuild the Meridian streets kit and its independently gated city layer.

    python3 -m Tools.sites.city_gen_v2.streets
    python3 -m Tools.sites.city_gen_v2.streets --check

Use --output and --kit to generate a candidate outside the published tree.
"""
from __future__ import annotations
import argparse
import json
import hashlib
from pathlib import Path

from . import curbs,kit,layout,plan as p
from ..arcades.plan import BASE


def encode(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit",type=Path,default=p.KIT)
    parser.add_argument("--output",type=Path,default=p.OUT)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--layout-only",action="store_true")
    args=parser.parse_args()
    if not args.check and not args.layout_only:
        kit.compile_kit(args.kit)
    from ....unreal.import_meridian_streets import validate
    parts=validate(args.kit)
    data=layout.generate(json.loads(BASE.read_text()),args.kit)
    encoded=encode(data)
    # Keep custom projections isolated from the installed source tree.
    target=(p.ROOT/"Source/SpaceGame/Private" if args.output.resolve()==p.OUT.resolve()
            else args.output.parent)/"SpaceStreetFits.h"
    if args.check:
        if target.read_text()!=curbs.header():
            raise ValueError(f"{target} is stale")
        if args.output.read_text()!=encoded:
            raise ValueError(f"{args.output} is stale")
    else:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(encoded)
        target.write_text(curbs.header())
    print("Meridian streets",len(parts),"modules,",
          len(data["required"]),"packages,",
          len(data["instances"]),"placements,",
          len(data["npc_spots"]),"residents,",
          len(data["walk_paths"]),"links,",
          len(data["lights"]),"lamps,",
          sum(row["vehicles"] for row in data["lanes"]),"vehicles")
    print(args.output,hashlib.sha256(encoded.encode("utf-8")).hexdigest())


if __name__=="__main__":
    main()
