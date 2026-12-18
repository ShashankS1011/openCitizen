"""Cut the actual architectural shells into three new meshes.

All operations refer to fixed, surveyed source versions in metres (Z up).
UVs, smooth normals, triangle winding and primitive/material order are kept.
No boolean resampling or changes to the base kit are required.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

import numpy as np

from Tools.site_letters.publish.refresh_archived import merge, read_glb, subset, write_glb


@dataclass(frozen=True)
class Front:
    pid: str
    digest: str
    gate: float
    front: float
    rear: float
    opening: float
    wall: str


FRONTS={
    "step": Front("cdi_stepped_terrace_apartments_32m",
                  "8995a3c858cc3bd9aa8479d3faa787f2dcf347b3ec145305695fc0151641b7e3",
                  3.48, -5.30, 12.90, 2.42, "cdi_pearl_limestone"),
    "block": Front("cdi_brutalist_concrete_tenement_32m",
                   "037d5fe1867f607eb8101810340757214d7bbe62b848f561c7064df544c856e5",
                   9.60, -7.20, 11.00, 2.42, "cdi_brutalist_concrete"),
    "deco": Front("cdi2_artdeco_residential_crescent_32m",
                  "96cf2ecd499c5c2c46a95e33d7d7090fea28728ed67878c1e7356a2e83008318",
                  2.85, -6.60, 12.11, 1.82, "cdi_pearl_limestone"),
}
WINDOWS=(-11.40,-3.80,3.80,11.40)
SILL=1.018
CROWN=2.873
WINDOW=4.84
PROXIES={
    "block":"3510d09026cd7db674c4da2cf6bc20e8a3271a30106dab828e373bdaf50cef91",
    "step":"565b767715cf3392303eb1fdbf14ac1701ae8d56f5a68d67bd7d818fe645038f",
    "deco":"0738511107e9d1e750dc698df7a77b86a1a109611cd66f7caa998b54837a60b2",
}


def window(style,x):
    # Keep every original exterior louver, meter and rib. The outer pair
    # move towards the city corners and the inner pair face the centreline.
    if style=="deco":
        return x,WINDOW
    sign=1. if x>0 else -1.
    if abs(x)>8.:
        return sign*12.585,3.31
    return sign*2.568,3.211


def tag(material):
    return {"CDI_Day_PearlLimestone":"cdi_pearl_limestone",
            "CDI2_Day_w1_cdi_pearl_limestone":"cdi_pearl_limestone",
            "CDI2_Day_TravertineFluted":"cdi2_travertine_fluted",
            "CDI_Day_BrutalistConcrete":"cdi_brutalist_concrete",
            "CDI_Day_CantinaPlaster":"cdi_cantina_plaster",
            "CDI_Day_SignagePlate":"mk_signage_plate"}.get(material, material.removeprefix("CDI_Day_base_"))



def openings(style):
    f=FRONTS[style]
    r=f.opening*.5
    if style=="deco":
        yield (f.wall, "cdi2_travertine_fluted"), (
            (f.gate-r,f.front,.003), (f.gate+r,2.46,2.94))
        return
    yield (f.wall, "cdi_cantina_plaster"), (
        (f.gate-r,f.front-.24,.052), (f.gate+r,f.front+.21,2.96))
    for centre in WINDOWS:
        x,w=window(style,centre)
        yield (f.wall,), (
            (x-w*.5,f.rear-.17,SILL), (x+w*.5,f.rear+.14,CROWN))


def xyz(pos):
    return np.stack((pos[...,0],-pos[...,2],pos[...,1]),axis=-1)


def outside(poly,axis,value,sign):
    """Half-space split in double precision, linear UV and normal interpolation."""
    a,b=[],[]
    prev=poly[-1]
    last=(prev[axis]-value)*sign
    for v in poly:
        now=(v[axis]-value)*sign
        if last*now<0:
            edge=prev+(v-prev)*(last/(last-now))
            edge[axis]=value
            a.append(edge)
            b.append(edge)
        if now<=0:
            a.append(v)
        if now>=0:
            b.append(v)
        prev,last=v,now
    return a,b


def cut(group, box, *, structural=False):
    """Partition a triangle into a convex discarded core and disjoint retained pieces."""
    pos=xyz(group["POSITION"])
    faces=group["INDEX"]
    tri=pos[faces]
    todo=np.all((tri.max(1)>np.asarray(box[0])+1e-7)&(tri.min(1)<np.asarray(box[1])-1e-7),axis=1)
    if structural:
        # The one-material crescent companion also contains the desk and
        # palm. None of their triangles reaches the lintel.
        todo &= tri[:,:,2].max(1)>2.52
    if not todo.any():
        return group
    erase=np.zeros_like(todo)
    add=[]
    planes=[(i,row[i],1-2*j) for i in (0,2,1) for j,row in enumerate(box)]
    for ix in np.flatnonzero(todo):
        ids=faces[ix]
        poly=list(np.column_stack((pos[ids],group["NORMAL"][ids],group["TEXCOORD_0"][ids])).astype(float))
        fringe=[]
        for axis,value,sign in planes:
            piece,poly=outside(poly,axis,value,sign)
            if len(poly)<3:
                break
            for k in range(1,len(piece)-1):
                fringe.append((piece[0],piece[k],piece[k+1]))
        if len(poly)>=3:
            add.extend(fringe)
            erase[ix]=True
    if not erase.any():
        return group
    base=subset(group,~erase)
    if not add:
        return base
    batch=np.asarray(add,dtype="<f4")
    tr=batch[:,:,:3]
    keep=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1)>1.e-9
    batch=batch[keep].reshape(-1,8)
    n=batch[:,3:6]
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-9)
    return merge(base,{"POSITION":np.stack((batch[:,0],batch[:,2],-batch[:,1]),axis=1),
                       "NORMAL":n,"TEXCOORD_0":batch[:,6:8],
                       "INDEX":np.arange(len(batch),dtype=faces.dtype).reshape(-1,3)})


def lift(material,group):
    """Retract nine complete slats. Raise the bottom seal, fittings and stripe as one.

    The surveyed bar intersects the first hinge by 7 mm. Its vertices can
    be distinguished exactly by the span of the hinge pin. The existing
    frame, keypad, motor, sill, lights and final two slats stay in place.
    """
    counts={"mk_armor_hull":(1320,1100,0),"mk_gunmetal":(3036,2304,220),
            "mk_steel_frame":(1100,880,0),"mk_chrome":(232,0,232),
            "mk_upholstery":(44,0,44),"mk_signage_plate":(2,0,2)}
    if material not in counts:
        return group
    tri=xyz(group["POSITION"])[group["INDEX"]]
    low,high=tri.min(1),tri.max(1)
    active=np.all((low>=(7.077,-8.541,1.18))&(high<=(12.123,-8.294,2.995)),axis=1)
    hinge=np.all(np.abs(np.abs(tri[:,:,0]-9.6)-2.4684)<.0001,axis=1)
    bar=active&(high[:,2]<1.398)&~hinge
    remove=active&~bar&(high[:,2]<2.692)
    if (active.sum(),remove.sum(),bar.sum())!=counts[material]:
        raise ValueError(f"Unrecognised shutter detail {material}: {active.sum()} {remove.sum()} {bar.sum()}")
    base=subset(group,~(remove|bar))
    if not bar.any():
        return base
    raised=subset(group,bar)
    raised["POSITION"][:,1]+=9*.142*1.02
    return merge(base,raised)


def tuck(group,collision=False):
    # The old portico palm lives inside the side bay. Pull the farthest
    # tips behind the diagonal rib so they no longer poke through the wall.
    pos=xyz(group["POSITION"])
    hit=((pos>(2.57,-8.594,.64))&(pos<(3.416,-6.25,2.825))).all(1)
    if collision:
        tri=pos[group["INDEX"]]
        extras=((tri.min(1)>(2.57,-8.594,.644))&(tri.max(1)<(4.94,-6.25,2.825))).all(1)
        active=np.zeros_like(hit)
        active[np.unique(group["INDEX"][extras])]=True
        hit &= active
    if not hit.any():
        return group
    out=dict(group)
    v=out["POSITION"]=group["POSITION"].copy()
    v[hit,0]+=(3.416-v[hit,0])*.641
    n=out["NORMAL"]=group["NORMAL"].copy()
    n[hit,0]/=.359
    n[hit]/=np.maximum(np.linalg.norm(n[hit],axis=1,keepdims=True),1.e-10)
    return out


def transform(style,data):
    f=FRONTS[style]
    if sha256(data).hexdigest()!=f.digest:
        raise ValueError(f"Re-survey {f.pid} before using this operation")
    doc,groups=read_glb(data)
    slots=[tag(doc["materials"][row["material"]]["name"]) for row in doc["meshes"][0]["primitives"]]
    if len(groups)!=len(slots):
        raise ValueError(f"Material count mismatch {f.pid}")
    for i,(material,group) in enumerate(zip(slots,groups)):
        if set(group)!={"POSITION","NORMAL","TEXCOORD_0","INDEX"}:
            raise ValueError("Unexpected vertex format")
        if style=="deco" and material.endswith("mkl_foliage_lush"):
            group=tuck(group)
        if style=="block":
            group=lift(material,group)
        for materials,box in openings(style):
            if material in materials:
                group=cut(group,box)
        if not len(group["INDEX"]):
            raise ValueError(f"Empty slot {i}")
        groups[i]=group
    return write_glb(doc,groups)


def collider(style,data):
    """Cut the original lightweight cook companion, leaving far decks intact."""
    if sha256(data).hexdigest()!=PROXIES[style]:
        raise ValueError(f"Unexpected host collision source for {style}")
    doc,groups=read_glb(data)
    if len(groups)!=1:
        raise ValueError("Expected the dedicated merged companion")
    part=tuck(groups[0],True) if style=="deco" else groups[0]
    for _,box in openings(style):
        part=cut(part,box,structural=style=="deco")
    if style=="block":
        # Between the existing rails and down to the seal stop of the
        # retracted shutter. The contact below the sill stays continuous.
        part=cut(part,((7.088,-8.534,1.121),(12.112,-8.311,2.524)))
    return write_glb(doc,[part])
