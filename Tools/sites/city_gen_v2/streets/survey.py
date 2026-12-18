"""Recheck public circulation and sightlines in the composed city.

Runs against the same visual and cook companion GLBs used at import,
including the original host buildings, viaducts, streets and other layers.
"""
from __future__ import annotations

import math
import numpy as np

from . import plan as p,routes as r,walksheet
from ..arcades import access
from ..arcades.layout import relative
from ..winter_garden.survey import Volume
from ....world.orbital_decks import clearance as cc


LEVELS=(p.LIBRARY,p.TEA,p.CIVIC,(*p.SIGNALS[1],.0))


def doors():
    yield ("issue",r.DELIVERY[-1],r.ISSUE,2.429)
    yield ("press",r.GALLERY[-1],r.PRESS,2.27)
    yield ("bell",(432.634,912.826,13.73),r.BELL,2.197)
    for k,t in enumerate(r.TINS):
        yield (f"tin{k}",r.TASTING[-1],t,2.536)
    yield ("dial",r.DIAL[-1],r.WHEEL,2.51)
    yield ("handle",r.DIAL[-1],r.LEVER,2.514)
    yield ("box",r.DROP[-1],r.OUTBOX,2.35)
    yield ("letter",r.DEPOT[-1],r.PACKET,2.425)
    for name,start,clerk in (("archive",r.LIBRARY[-1],r.LIBRARIAN),
                             ("third bell",r.TEA[-1],r.TEA_BUYER),("dispatch",r.LETTER[-1],r.POSTAL)):
        yield (name,start,np.add(clerk,(.0,.0,1.46)),3.16)


def controls(layer):
    yield from doors()
    for k,signal in enumerate(layer["signals"]):
        mark=(r.PAINT,r.SECOND)[k//4][(k+1)%4]
        yield f"signal{k}",mark,signal["button"],2.721
        j=k%4
        if j in (0,3) or k==1:
            path=walksheet.crossing((r.PAINT,r.SECOND)[k//4])
            yield f"visitor{k}",path[(2,5,0,1)[j]],signal["button"],2.721


def rays(t,head,point):
    # Möller–Trumbore from an actual eye, respecting both triangle faces.
    d=point-head
    edge=t[:,1]-t[:,0]
    span=t[:,2]-t[:,0]
    h=np.cross(d,span)
    scale=np.einsum("ij,ij->i",edge,h)
    mask=np.abs(scale)>1.e-9
    q=head-t[mask,0]
    r=np.cross(q,edge[mask])
    s=scale[mask]
    u=np.einsum("ij,ij->i",q,h[mask])/s
    v=(r@d)/s
    w=np.einsum("ij,ij->i",r,span[mask])/s
    return w[(u>=.0)&(v>=.0)&(u+v<=1.)&(w>=.0)&(w<=1.)]


def clear(city,layer):
    n=0
    shields=[]
    for name,at,target,limit in controls(layer):
        frame=(*at,.0)
        site=city.local(frame,14.)
        if name=="issue":
            site["block_part_ids"].append("sl01_press")
            site["instances"].append([len(site["block_part_ids"])-1,0,*relative(frame,(*p.VAN,11.35)),180.])
        if name=="letter":
            site["block_part_ids"].append("sl01_civic")
            site["instances"].append([len(site["block_part_ids"])-1,0,*relative(frame,(*p.DEPOT,3.779)),90.])
        mark=np.subtract(target,at)
        bounds=city.src.query(site,np.array([-3.,-3.,-.01]),np.array([3.,3.,2.367]),True)
        nearby=[]
        for i,faces in bounds:
            keep=(faces.max(1)>[-3.,-3.,.76]).all(1)&(faces.min(1)<[3.,3.,1.89]).all(1)
            if keep.any():
                nearby.append((site["block_part_ids"][site["instances"][i][0]],faces[keep]))
        for offset in ((.0,.0),(.061,.0),(-.061,.0),(.0,.061),(.0,-.061)):
            for height in (1.476,1.623,1.734):
                eye=np.asarray((*offset,height))
                d=np.linalg.norm(mark-eye)
                if d>limit:
                    raise ValueError((name,"reach",d))
                for module,triangles in nearby:
                    h=rays(triangles,eye,mark)
                    occlusion=(1.-h.min(initial=1.))*d
                    if occlusion>.1099:
                        shields.append((name,module,offset,height,round(float(occlusion),3)))
                n+=1
    if shields:
        raise ValueError((len(shields),shields[0],set((a,b)for a,b,*_ in shields)))
    return n


def public():
    yield p.LIBRARY,(r.LIBRARY,r.DELIVERY,r.GALLERY,r.PAINT,r.WEST_WING,r.BARROW,r.MORNING,r.GIVE_WAY,r.CHAIR_PATH)
    yield p.CIVIC,(r.LETTER,r.DIAL,r.DROP,r.POST_NEIGHBOUR,r.YARD,r.DEPOT)
    yield p.TEA,(r.TEA,r.TASTING,r.TEA_DOOR,r.PARASOL,r.TEA_NEIGHBOUR)
    yield LEVELS[3],(r.SECOND,)


def circulation(city,solid=True):
    total=0
    worst=.0
    for frame,paths in public():
        site=city.local(frame,120.)
        groups=[[relative(frame,at)for at in path]for path in paths]
        line=np.concatenate(groups)
        vol=Volume(city.src,site,line.min(0)-[1.17,1.17,1.59],line.max(0)+[1.17,1.17,2.81],solid)
        for i,path in enumerate(groups):
            ok,stats=access.station(vol,site,path,solid,pitch=.062,offset=.36)
            if not ok:
                raise ValueError(("visitor",frame,i,solid,stats))
            total+=stats[0]
            worst=max(worst,stats[1])
    return total,worst


def residents(city,layer,solid=True):
    total=0
    seen=set()
    for origin in LEVELS:
        site=city.local(origin,78.)
        spots=[]
        for item in [*layer["npc_spots"],*layer["player_spots"].values()]:
            nearest=min(LEVELS,key=lambda a:math.dist(a[:3],item["point"]))
            if nearest!=origin:continue
            points=np.asarray([relative(origin,v["point"])for v in [item,*item.get("windows",[])]])
            spots.append((item["note"],points))
        line=np.concatenate([points for name,points in spots])
        vol=Volume(city.src,site,line.min(0)-[1.2,1.2,1.4],line.max(0)+[1.2,1.2,2.7],solid)
        broad=[]
        for j,t,*_ in vol.modules:
            key=site["block_part_ids"][site["instances"][j][0]]
            broad.append((key,t,t.min(1),t.max(1)))
        for name,points in spots:
            if name in seen: raise ValueError(f"Duplicate {name}")
            seen.add(name)
            if len(points)>1:
                ok,stats=access.station(vol,site,[*points,points[0]],solid,pitch=.116,offset=.345)
                if not ok:raise ValueError((name,solid,stats))
                total+=stats[0]
            point=points[0]
            lo=point+np.array([-.299,-.299,.144])
            hi=point+np.array([.299,.299,1.946])
            for part,t,mn,mx in broad:
                near=np.all((mx>lo)&(mn<hi),axis=1)
                if near.any() and cc.intersects(t[near],lo,hi):
                    raise ValueError((name,part,solid))
    return total,len(seen)


def seats(city,layer,solid=True):
    import json
    from ..guesthouse.layout import at
    from . import terraces
    defs=json.loads((p.ROOT/"Content/Animation/SmartObjects/prop_interaction_registry.json").read_text())["props"]
    slots={obj["part_id"]:obj["slots"]for obj in defs if obj["part_id"] in (terraces.CHAIR,terraces.BENCH)}
    count=0
    faults=[]
    for i,(idx,colour,*frame) in enumerate(layer["instances"]):
        key=layer["block_part_ids"][idx]
        if key not in slots:continue
        site=city.local(frame,7.)
        for seat in slots[key]:
            stand=np.asarray(seat["entry_stand_local_m"])
            bottom=stand+[-.383,-.383,.139]
            top=stand+[.383,.383,1.991]
            for j,t in city.src.query(site,bottom,top,solid):
                if cc.intersects(t,bottom,top):
                    faults.append((i,seat["slot_name"],at(frame,stand),site["block_part_ids"][site["instances"][j][0]]))
            count+=1
    if faults:raise ValueError(faults)
    return count

