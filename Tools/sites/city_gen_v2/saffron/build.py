"""Survey the routes and serving surfaces, then publish the optional layer."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .layout import generate
from .plan import HOST, KIT, OUTPUT


def build(output=OUTPUT,directory=KIT,site=HOST):
    from . import counters, port_survey, survey
    from ....unreal.import_saffron_market import validate
    validate(directory)
    base=json.loads(site.read_text())
    data=generate(base,directory)
    for key,layer in (("Saffron Steps",data),("Capital Quay services",data["quay_service"])):
        print(key,{k:len(layer[k]) for k in ("blocks","instances","npc_spots","walk_paths","lights")},flush=True)
        if any(not (0<=r[1]<len(base["palette_names"])) for r in layer["instances"]):
            raise ValueError("An unknown palette would omit an instance in Build")
    print("Market",survey.audit(base,data,directory),flush=True)
    print("Pickup clearance",counters.audit(base,data,directory),flush=True)
    print("Concession sightlines",counters.station_windows(directory),flush=True)
    print("Quay",port_survey.audit(base,data,directory),flush=True)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    parser.add_argument("--kit",type=Path,default=KIT)
    parser.add_argument("--site",type=Path,default=HOST)
    args=parser.parse_args()
    build(args.output,args.kit,args.site)
