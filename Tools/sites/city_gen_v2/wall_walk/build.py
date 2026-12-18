"""Generate a standalone Wall Walk overlay, optionally using a staged asset kit."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import sites, survey
from .kit import KIT


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=sites.FILE)
    parser.add_argument("--kit",type=Path,default=KIT)
    opt=parser.parse_args()
    data,roads=sites.compile_layout()
    data["audit"]=survey.audit(data,roads,opt.kit)
    samples=data["audit"]["homes"].values()
    print(len(data["houses"]),"buildings,",len(data["street_edits"]),"resited loose objects")
    print(sum(q["samples"] for q in samples),"samples,",max(q["max_step_m"] for q in samples),
          "max step,",min(q["headroom_m"] for q in samples),"minimum headroom")
    print(data["audit"]["variants"])
    opt.out.write_text(json.dumps(data,separators=(",",":"),allow_nan=False)+"\n")


if __name__=="__main__":
    main()
