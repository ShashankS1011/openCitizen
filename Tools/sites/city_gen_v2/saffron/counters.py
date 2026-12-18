"""Walk from the queue to the actual pickup target of the scripted handoff."""
from __future__ import annotations

import json
import math

import numpy as np

from ....world.orbital_decks import deck_survey as ds
from ....world.orbital_decks.parts import BAR as OLD
from ..concord import survey as promenade
from ..concord.datum import here
from ..sightlines import obstruction
from . import layout
from .plan import HOST, KIT

# All stations use the same service pose. Up x Front is -X in the authored
# (right handed) frame. These targets include the guest's shoulder offset.
CUP=(-.144,-.805,1.08)
GUEST=(CUP[0]-.16,CUP[1]-.47,.0)


def room_tests(base,market,directory):
    from .survey import scene
    yield "market",ds.MeshDirectory(directory),scene(base,market)
    for name in ("orbit_anchorage","orbit_highport","meridian_next_capital_quay_v1","meridian_next_concord_v1"):
        changes=json.loads(HOST.with_name(name+".json").read_text())
        if name.endswith("concord_v1"):
            source,site=promenade.scene(base,changes,directory)
            # Only Concord's bar receives the new package.
            first=len(base["block_part_ids"])
        else:
            source=ds.MeshDirectory(directory)
            site=changes
            first=0
        for i,pid in enumerate(site["block_part_ids"]):
            if i>=first and pid==OLD:
                site["block_part_ids"][i]=layout.COUNTER
        for i,r in enumerate(site["instances"]):
            if len(r)==6:
                site["instances"][i]=[*r,.0,.0,1.]
        yield name,source,site


def station_windows(directory=KIT):
    checked=0
    for name in ("orbit_anchorage","orbit_highport"):
        source=ds.MeshDirectory(directory)
        site=json.loads(HOST.with_name(name+".json").read_text())
        ids=site["block_part_ids"]
        stores=[r[2] for r in site["instances"] if ids[r[0]] in ("od01_tea","od01_post")]
        if len(stores)!=2:
            raise ValueError("Missing orbital concessions")
        panels=0
        ids.append("sm01_shopfront")
        for r in site["instances"]:
            if ids[r[0]]=="od01_gallery" and any(abs(x-r[2])<6.1 for x in stores):
                r[0]=len(ids)-1
                panels+=1
        if panels!=3:
            raise ValueError("Carrier changed at concession opening")
        for collision in (True,False):
            for x in stores:
                for dx in (-.49,.0,.49):
                    for side in (-.219,.0,.219):
                        for height in (1.292,1.599,1.779):
                            start=(x+dx,69.336,ds.FLOOR+1.659)
                            stop=(x+side,67.033,ds.FLOOR+height)
                            hit=obstruction(source,site,start,stop,collision)
                            if hit is not None:
                                raise ValueError(f"{name} kiosk staff obscured by {hit}")
                            checked+=1
    return checked


def entrances(frame,name,pid):
    def local(x,y):
        return here(frame,x,y,.0)
    if pid==layout.HANDOFF:
        x,y,z,yaw=frame
        if x>0:
            yield local(-.04,-1.468)
        elif y<760.:
            yield local(.0,-1.471)
        else:
            yield (-350.957,782.614,23.67)
            yield (-351.305,782.622,23.67)
    elif name.startswith("orbit"):
        yield (-178.,6.55,-8.64) if frame[0]<-100. else (-46.989,57.4,-8.64)
    elif name.endswith("concord_v1"):
        yield (46.627,383.745,9.696)
    else:
        yield local(.0,-1.839)


def check(source,site,frame,starts,collision,verbose=False):
    goal=here(frame,*GUEST)
    cup=here(frame,*CUP)
    if math.dist(goal[:2],cup[:2])>.502:
        raise ValueError("Excessive horizontal reach")
    x,y,h=goal
    plan=source.project(site,ds.Section((x-2.,y-2.,x+2.,y+2.),h,120),collision)
    lowest=1.
    for start in starts:
        for p in np.linspace(start,goal,num=71):
            i,j=plan.grid(*p[:2])
            radius=plan.clear[i,j]
            lowest=min(lowest,float(radius))
            if radius<.366:
                message=f"{frame} collision={collision} {start} to {goal}: {plan.describe(site,p)}"
                if not verbose:
                    raise ValueError(message)
                print(message)
                break
    return round(lowest,3)


def audit(base,market,directory=KIT,verbose=False):
    results={}
    for name,source,site in room_tests(base,market,directory):
        for i,r in enumerate(site["instances"]):
            pid=site["block_part_ids"][r[0]]
            if pid not in (layout.BAR,layout.COUNTER,layout.HANDOFF):
                continue
            frame=r[2:6]
            starts=list(entrances(frame,name,pid))
            key=f"{name}_{i}"
            results[key]=[check(source,site,frame,starts,collision,verbose) for collision in (True,False)]
    return results
