"""CPU measurements made against the physical street in its finished state.

Use the actual template triangles, all three rotations, the calibrated scale
of loose kit pieces and the later Wall Walk and Rain House placements.
AABB tests discard distant blocks before testing each intervening triangle.
"""
from __future__ import annotations

from functools import lru_cache
import json

import numpy as np

from ..kharis_medina import SIDECARS,APPROACHES
from ..wall_walk import sites
from ..wall_walk.survey import source
from ..rain_house import plan as rain
from ..arcades.layout import relative
from ....world.orbital_decks.deck_survey import corners,local_triangles,runtime_row
from ....world.orbital_decks.clearance import intersects


@lru_cache(None)
def street():
    from .homes import catalog
    base=catalog()[0]
    ids=list(base["block_part_ids"])
    rows=list(base["instances"])
    well=json.loads((SIDECARS/APPROACHES).read_text())["wellhouse_v1"]
    walk=json.loads(sites.FILE.read_text())
    guild=json.loads(rain.DATA.read_text())
    for item in [well,*walk["houses"]]:
        i=item["instance"]
        if rows[i]!=item["base"]:
            raise ValueError("Tower match failed")
        unit=item["unit"]
        kind=unit["parent_part_id"]
        if kind not in ids:
            ids.append(kind)
        rows[i]=[ids.index(kind),0,*unit["origin"],unit["yaw_deg"]]
    for edit in walk["street_edits"]:
        i=edit["instance"]
        if rows[i]!=edit["base"]:
            raise ValueError("Street edit conflict")
        rows[i]=edit["after"]
    new=len(ids)
    ids.extend(guild["block_part_ids"])
    cuts={q["entry"]:q["index"] for q in guild["cuts"]}
    for entry,row in enumerate(guild["instances"]):
        added=[row[0]+new,*row[1:]]
        if entry in cuts:
            rows[cuts[entry]]=added
        else:
            rows.append(added)
    for edit in guild["reseat"]:
        rows[edit["index"]]=edit["changed"]
    return {"block_part_ids":ids,"instances":rows}


def extents(rows,boxes):
    """Place every measured mesh AABB, including pitched and rolled pieces."""
    xyz=np.array([boxes[r[0]] for r in rows],dtype=np.float64)
    scale=np.array([np.broadcast_to(r[8] if len(r)>8 else 1.,(3,))for r in rows])
    xyz*=scale[:,None,:]
    for i,j,index in ((1,2,7),(2,0,6),(0,1,5)):
        angle=np.radians([r[index] if len(r)>index else .0 for r in rows])
        c=np.cos(angle)[:,None]
        s=np.sin(angle)[:,None]
        x,y=xyz[:,:,i],xyz[:,:,j]
        xyz[:,:,i],xyz[:,:,j]=c*x-s*y,s*x+c*y
    xyz+=np.array([r[2:5] for r in rows])[:,None,:]
    return xyz.min(1),xyz.max(1)


class Measurements:
    def __init__(self):
        scene=street()
        paths=source().sources
        self.ids=scene["block_part_ids"]
        self.rows=[runtime_row(self.ids[r[0]],r) for r in scene["instances"]]
        self.files=[paths[n] for n in self.ids]
        self.low,self.high=extents(self.rows,[corners(q)[0] for q in self.files])

    def local(self,frame,index):
        r=list(self.rows[index])
        r[2:5]=relative(frame,r[2:5])
        r[5]-=frame[3]
        return local_triangles(self.files[r[0]],r)

    def neighbours(self,frame,skip=(),width=2.74,low=-.3,high=3.62):
        x,y,z,_=frame
        limit=(self.low[:,0]<x+width)&(self.high[:,0]>x-width)
        limit&=(self.low[:,1]<y+width)&(self.high[:,1]>y-width)
        limit&=(self.low[:,2]<z+high)&(self.high[:,2]>z+low)
        return [int(i)for i in np.flatnonzero(limit) if i not in skip]

    def obstructions(self,frame,skip,checks):
        result={}
        for i in self.neighbours(frame,skip):
            t=self.local(frame,i)
            a=t.min(1)
            b=t.max(1)
            for key,boxes in checks.items():
                if key in result:
                    continue
                for lo,hi in boxes:
                    ok=np.all((a<hi)&(b>lo),axis=1)
                    if np.any(ok) and intersects(t[ok],lo,hi):
                        result[key]=(i,self.ids[self.rows[i][0]])
                        break
        return result


@lru_cache(None)
def survey():
    return Measurements()
