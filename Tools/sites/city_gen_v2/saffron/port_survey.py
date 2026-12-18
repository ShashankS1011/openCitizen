"""Apply the capital checks to the terminal with the additive services."""
from __future__ import annotations

import json

import numpy as np

from ....world.orbital_decks import clearance as cc
from ..capital import survey as previous
from ..capital.plan import OUTPUT, BAR
from ..sightlines import obstruction
from . import layout, port


def assembly(data):
    dock=json.loads(OUTPUT.read_text())
    extra=data["quay_service"]
    off=len(dock["block_part_ids"])
    dock["instances"].extend([[r[0]+off,*r[1:]] for r in extra["instances"]])
    for key in ("block_part_ids","npc_spots","blocks","walk_paths","lights"):
        dock[key].extend(extra[key])
    return dock


def audit(base,data,directory,verbose=False):
    combined=assembly(data)
    bar_slots={"bartender_station","bar_stool_0","bar_stool_2"}
    result=previous.audit(base,combined,directory,verbose,fitted_bar=(layout.COUNTER,bar_slots))
    for name,test in result.items():
        if isinstance(test,dict) and test.get("faults",0) and not verbose:
            raise ValueError(name)
    src,site=previous.scene(base,combined,directory)
    site["block_part_ids"][site["block_part_ids"].index(BAR)]=layout.COUNTER
    runs=sights=errors=0
    for collision in (True,False):
        index=previous.View(src,site,collision)
        for name,chain in layout.visits(data["quay_service"]):
            for i,(a,b) in enumerate(zip(chain,chain[1:])):
                r=cc.Rise(name,previous.local(a),previous.local(b),.916,.0,.0)
                trace=cc.Profile(index,site,r,collision)
                for side in (-.373,.0,.373):
                    sample=trace.sample(side,.071)
                    runs+=len(sample)
                    fault=(sample[:,4]-sample[:,3]<2.03)|(np.abs(sample[:,2]-sample[:,3])>.245)
                    if fault.any():
                        errors+=1
                        q=sample[fault][0]
                        who=site["block_part_ids"][site["instances"][int(q[-1])][0]]
                        detail=f"{name} leg {i} side {side} collision={collision} {who}, {q.round(3)}"
                        if not verbose:
                            raise ValueError(detail)
                        if errors<12:
                            print(detail)
        for x,y,angle in port.OFFICES:
            for height in (1.442,1.561,1.712):
                eye=(x,y-(2.16 if angle==.0 else -2.16),port.DECK+1.624)
                hit=obstruction(index,site,eye,(x,y,port.DECK+height),collision)
                if hit:
                    raise ValueError(f"Counter obscured at {hit}")
                sights+=1
    return dict(**result,visits=runs,windows=sights,blocked=errors)
