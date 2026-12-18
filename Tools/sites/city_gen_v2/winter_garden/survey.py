"""Sightlines, serving aisles, cabin geometry and rolling clearance on both face sets."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image,ImageDraw

from ....world.orbital_decks import clearance as cc, deck_survey as ds
from . import route
from .plan import FRAME, ROOT, local


def scene(base,layer,directory):
    """Use the greenhouse as a local frame for the terraces, road and nearby kit."""
    src=ds.MeshDirectory(directory)
    for path in (ROOT/"SourceAssets/generated/cities/arden_meridian").glob("*.glb"):
        src.sources[path.stem]=path
    ids=list(base["block_part_ids"])
    off=len(ids)
    ids.extend(layer.get("block_part_ids",[]))
    rows=[]
    fitted={r["host"] for r in layer.get("facades",[])}
    for index,row in enumerate(base["instances"]):
        if index in fitted:continue
        pid=ids[row[0]]
        delta=928. if pid.startswith("meridian_next_chunk_") else 86.
        if not (79.-delta<row[2]<304.+delta and 271.-delta<row[3]<383.+delta):
            continue
        rows.append(row)
    rows.extend([[r[0]+off,*r[1:]]for r in layer.get("instances",[]) if
                  33.<r[2]<380. and 147.<r[3]<452.])
    transformed=[[*r[:2],*local(r[2:5]),r[5]-FRAME[3],*(r[6:] if len(r)>6 else (.0,.0,1.))] for r in rows]
    return src,dict(block_part_ids=ids,instances=transformed)


class Volume:
    """Index triangles once for repeated player and vehicle casts."""
    def __init__(self,src,site,lo,hi,collision):
        self.collision=collision
        self.modules=[]
        low=np.array(lo)
        high=np.array(hi)
        for i,t in src.query(site,lo,hi,collision):
            mn,mx=t.min(axis=1),t.max(axis=1)
            ok=np.all((mx>=low)&(mn<=high),axis=1)
            if ok.any():
                self.add(i,t[ok])

    def add(self,key,t):
        self.modules.append((key,t,t.min(1),t.max(1),t.min((0,1)),t.max((0,1))))

    def query(self,site,lo,hi,collision=True,skip=()):
        assert collision==self.collision
        for i,t,a,b,m,n in self.modules:
            if i in skip or np.any(n<lo) or np.any(m>hi):
                continue
            keep=(a[:,0]<=hi[0])&(b[:,0]>=lo[0])&(a[:,1]<=hi[1])&(b[:,1]>=lo[1])&(a[:,2]<=hi[2])&(b[:,2]>=lo[2])
            if keep.any():
                yield i,t[keep]

    project=ds.MeshDirectory.project


def street_sweep(src,site,collision,verbose=False):
    # Include both ends of the body in each tangent turn and all four
    # tyre traces. The door sill clears a 16 cm curb at every stop.
    track,stops=route.street()
    track=track[:-1]
    direction=np.roll(track,-1,axis=0)-np.roll(track,1,axis=0)
    direction/=np.linalg.norm(direction[:,:2],axis=1)[:,None]
    cross=np.c_[-direction[:,1],direction[:,0],np.zeros(len(track))]
    def position(x,y):
        return track+x*direction+y*cross
    wheels=0
    delta=.0
    hits=0
    xmin,xmax=-94.,96.
    ymin,ymax=-46.,-16.
    pitch=42
    mask=Image.new("I",(int((xmax-xmin)*pitch),int((ymax-ymin)*pitch)),0)
    pen=ImageDraw.Draw(mask)
    blocks=Volume(src,site,(xmin,ymin,-.81),(xmax,ymax,3.18),collision)
    for i,t,*_ in blocks.modules:
        blocked=t[(t[:,:,2].max(1)>-.246)&(t[:,:,2].min(1)<2.91)]
        coords=np.rint((blocked[:,:,:2]-(xmin,ymin))*pitch).astype("i4")
        for face in coords.reshape((-1,6)).tolist():
            pen.polygon(face,fill=i+1)
    cells=np.asarray(mask)
    for j in range(len(track)):
        centre=track[j,:2]
        u,v=direction[j,:2],cross[j,:2]
        front=4.154
        side=1.461
        corners=centre+np.array([a*u*front+b*v*side for a in (-1,1) for b in (-1,1)])
        a,b=np.floor((corners.min(0)-[xmin,ymin])*pitch).astype(int)
        c,d=np.ceil((corners.max(0)-[xmin,ymin])*pitch).astype(int)
        y,x=np.nonzero(cells[b:d+1,a:c+1])
        points=(np.c_[x+a,y+b]/pitch+[xmin,ymin])-centre
        inside=(np.abs(points@u)<=front)&(np.abs(points@v)<=side)
        if inside.any():
            hit=int(cells[b+y[inside][0],a+x[inside][0]])-1
            name=site["block_part_ids"][site["instances"][hit][0]]
            detail=f"Coach at {j} {track[j].round(3)} clips {name}, {points[inside][0]+centre}"
            if not verbose:
                raise ValueError(detail)
            if hits<4:
                print(detail)
            hits+=1
    for x in (-route.AXLE,route.AXLE):
        for y in (-route.WHEEL_Y,route.WHEEL_Y):
            pts=position(x,y)
            for start in range(0,len(pts),14):
                class Ray:
                    def line(self,side,pitch):
                        return pts[start:start+14]
                trace=cc.Profile(blocks,site,Ray(),collision).sample()
                dev=np.abs(trace[:,2]-trace[:,3])
                delta=max(delta,float(dev.max()))
                wheels+=len(trace)
                if dev.max()>.037:
                    message=f"Wheel track {x},{y} at {start}: {trace[dev.argmax()].round(4)}"
                    if not verbose:
                        raise ValueError(message)
                    print(message)
    return dict(poses=len(track),blocked=hits,wheels=wheels,worst_m=round(delta,4))



def footways(src,site,layer,collision,verbose=False):
    """Walk with three traces across the body, checking steps and headroom.
    A single centre line is insufficient for shop counters and hand rails."""
    volumes={}
    samples=0
    worst=.0
    hits=0
    detail=[]
    routes=[]
    for rec in layer["walk_paths"]:
        a,b=[local(p) for p in rec["points"]]
        if math.dist(a,b)<.01:
            raise ValueError("Collapsed public link "+rec["name"])
        routes.append((rec["name"],a,b))
    for i,r in enumerate(layer["npc_spots"]):
        if r["pose"].startswith("q1_driver_"):
            # The driver stands on the movable hull, verified at each platform.
            continue
        x,y,z=local(r["point"])
        routes.append(("resident_"+str(i),(x-.338,y,z),(x+.338,y,z)))
    for name,a,b in routes:
        lo=tuple(int(x//26.)for x in np.minimum(a,b))
        hi=tuple(int(x//26.)for x in np.maximum(a,b))
        if (lo,hi) not in volumes:
            volumes[lo,hi]=Volume(src,site,np.array(lo)*26.-[1.,1.,.58],(np.array(hi)+1.)*26.+[1.,1.,2.51],collision)
        volume=volumes[lo,hi]
        profile=cc.Profile(volume,site,cc.Rise(name,a,b,.875,.0,.0),collision)
        for side in (-.361,.0,.361):
            q=profile.sample(side,.064)
            deck=q[:,3]
            clearance=q[:,4]-deck
            diffs=np.abs(np.diff(deck))
            err=(deck<-50.)|(clearance<2.013)|np.r_[False,diffs>.27]
            if np.any(err):
                hits+=1
                bad=q[err][0]
                i=int(bad[-1])
                pid=site["block_part_ids"][site["instances"][i][0]] if i>=0 else "step"
                msg=f"{name} offset={side} {bad[:5].round(3)} {pid}"
                if not verbose:
                    raise ValueError(msg)
                if not any(a[0]==name for a in detail):
                    detail.append((name,msg))
            worst=max(float(diffs.max()),worst)
            samples+=len(q)
    if verbose:
        print("\n".join(m for a,m in detail))
    return dict(samples=samples,links=len(routes),blocked=hits,worst_m=round(worst,4))



def openings(src,site,layer,collision,verbose=False):
    """Sweep the elevator and verify every door on both vehicle liveries."""
    from ..sightlines import obstruction
    from .plan import BASE, CAB, CAR_X, CAR_Y, COACH, FLOORS, SKY, SILL, here
    hulls=0
    steps=.0
    people=0
    failed=[]
    def problem(message):
        if not verbose:raise ValueError(message)
        failed.append(message)
        print(message)
    lo=(CAR_X-2.045,-1.456,BASE+.027)
    hi=(CAR_X+2.045,1.482,SKY+3.033)
    for i,t in src.query(site,lo,hi,collision):
        if cc.intersects(t,lo,hi):
            problem("Cabin binds on "+site["block_part_ids"][site["instances"][i][0]])
    for key,i in zip(("archive","market","graft","tea"),range(4)):
        a=local(layer["player_spots"]["garden_"+key]["point"])
        b=local(layer["npc_spots"][i]["point"])
        for h in (1.461,1.6,1.68):
            hit=obstruction(src,site,np.add(a,[.0,.0,1.631]),np.add(b,[.0,.0,h]),collision)
            if hit is not None:problem(f"Hidden {key} at {hit}")
            people+=1
    docked={k:v[:] for k,v in site.items()}
    def place(pid,p,yaw=.0):
        parts=docked["block_part_ids"]
        if pid not in parts:
            parts.append(pid)
        docked["instances"].append([parts.index(pid),0,*p,yaw,.0,.0,1.])
    def inspect(label,a,b):
        nonlocal hulls,steps
        test=cc.Profile(src,docked,cc.Rise(label,a,b,.885,.0,.0),collision)
        for side in (-.364,.0,.364):
            q=test.sample(side,.026)
            deck=q[:,3]
            roof=q[:,4]
            # A capsule bridges the gap between the landing and a
            # movable step. Reject any gap longer than five samples.
            ok=deck>-50.
            ends=np.flatnonzero(ok)
            if not ok[0] or not ok[-1] or np.diff(ends).max()>6:
                problem(f"{label} offset={side} seam at {q[~ok][0,:4]}")
            if np.any(roof[ok]-deck[ok]<2.035) or np.max(np.abs(deck[ok]-q[ok,2]))>.211:
                problem(f"{label} offset={side} {q[ok][(roof[ok]-deck[ok]).argmin()]}")
            delta=float(np.abs(np.diff(deck[ok])).max())
            if delta>.27:problem(f"{label} step={delta}")
            steps=max(steps,delta)
            hulls+=len(q)
    for h in FLOORS:
        place(CAB,(CAR_X,CAR_Y,h))
        inspect(f"lift {h}",(CAR_X,-3.088,h),(CAR_X,.21,h))
    for i,frame in enumerate(route.frames()):
        place(COACH if i%2==0 else "wg01_scarlet",frame[:3],frame[3])
        for side in (-1.,1.):
            place("wg01_leaf",here(frame,side*1.359,-1.414,route.CABIN_Z),frame[3])
        place("wg01_step",here(frame,.0,-1.458,.263),frame[3])
        inspect(f"Q1_{i}",here(frame,.0,-3.441,.184),here(frame,.0,.118,route.CABIN_Z))
        inspect(f"crew_{i}",here(frame,-2.947,.0,route.CABIN_Z),here(frame,route.DRIVER_X+.355,.0,route.CABIN_Z))
    return dict(door_steps=round(float(steps),4),samples=hulls,sightlines=people,errors=len(failed))



def audit(base,layer,directory):
    from . import layout, towers
    from .plan import MANIFEST
    import json
    # Check the rail envelope before replacing the six lots that still
    # held versions of the same older building. Keep each within the old
    # lot's surveyed bound and below the previous roof height.
    sizes={entry["id"]:entry for entry in json.loads((directory/MANIFEST).read_text())["parts"]}
    rails=np.concatenate([np.asarray(r["track"]) for r in base["high_line"]["lines"]])
    lots=[]
    for ref in layer["facades"]:
        if ref["host"] not in towers.LOTS:continue
        pos=np.array(ref["origin"][:2])
        pid=layer["block_part_ids"][layer["instances"][ref["entry"]][0]]
        d=sizes[pid]
        size=np.maximum(np.abs(d["bounds_min"]),np.abs(d["bounds_max"]))
        limit=(34.,27.,194.66) if ref["host"]==110 else (22.47,24.,163.83)
        clear=float(np.linalg.norm(rails[:,:2]-pos,axis=1).min()-np.linalg.norm(size[:2]))
        if np.any(size>limit) or clear<4.2:raise ValueError("Footprint changed for "+pid)
        lots.append((pid,round(clear,3)))
    combined=layout.combined(layer)
    src,site=scene(base,combined,directory)
    result=dict(lots=lots)
    for collision,name in ((True,"collision"),(False,"visible")):
        result[name]=dict(walk=footways(src,site,combined,collision),
                          boarding=openings(src,site,combined,collision),
                          street=street_sweep(src,site,collision))
    return result

