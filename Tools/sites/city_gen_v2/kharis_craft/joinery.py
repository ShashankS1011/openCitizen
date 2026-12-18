"""Clear pieces of each surveyed wall, preserving doors and furniture."""
from __future__ import annotations

import math
from random import Random

from . import wall


def interval(rows,start,end):
    for a,b in rows:
        if start>a:
            yield a,min(b,start)
        if end<b:
            yield max(a,end),b


def edges(home):
    """Room boundary, decorated from the inside face."""
    room=home["rooms"][0]
    x0,y0,floor,x1,y1,head=room["local_aabb"]
    x=.5*(x0+x1)
    y=.5*(y0+y1)
    for xx,yy,ang,size in ((x,y1,0,x1-x0),(x,y0,180,x1-x0),(x0,y,90,y1-y0),(x1,y,-90,y1-y0)):
        yield xx,yy,floor,ang,size


def limits(box,c,g):
    x,y,_,ang,_=g
    dx,dy=c[ang]
    a,b,z,u,v,t=box
    xs=sorted([(a-x)*dx+(b-y)*dy,(u-x)*dx+(v-y)*dy])
    ys=sorted([-(a-x)*dy+(b-y)*dx,-(u-x)*dy+(v-y)*dx])
    return (*xs,*ys,z,t)


CARDINAL={0:(1,0),180:(-1,0),90:(0,1),-90:(0,-1)}


def survey_wall(home,external,g):
    x,y,z,ang,size=g
    i,j=CARDINAL[ang]

    def rel(a,b):
        u,v=a-x,b-y
        return i*u+j*v,-j*u+i*v

    anchored=[]
    for px,py,key in external:
        # Ignore shutter recesses, curved bays and the entry sill.
        along,inset=rel(px,py)
        if abs(inset-.24)>.028 or key not in ("fs_wall_adobe_4m","fs_wall_corrugated_4m"):
            continue
        # The inside of a corrugated sheet is recessed from the bulk of
        # adobe next to it. Measure its own depth instead of assuming a
        # continuous room plaster line.
        shift=.0 if key=="fs_wall_adobe_4m" else .088
        anchored.append((along-1.927,along+1.927,shift))

    for partition in home["interior_walls"]:
        direction=partition["axis"]
        same=(direction=="X" and i) or (direction=="Y" and j)
        if not same:
            continue
        t=partition["fixed_coord"]

        def locate(d):
            return rel(d,t) if direction=="X" else rel(t,d)

        a,inset=locate(partition["span_min"])
        b,_=locate(partition["span_max"])
        if abs(inset-.105)>.014:
            continue
        run=[(min(a,b)+.059,max(a,b)-.059)]
        for door in partition["doorways"]:
            center,_=locate(door["center"])
            gap=door["width_m"]*.5+.194
            run=list(interval(run,center-gap,center+gap))
        anchored.extend((a,b,.0) for a,b in run)
    ext=size*.5-.119
    for a,b,shift in sorted(anchored):
        if min(b,ext)-max(a,-ext)<1.229:
            continue
        bands=[(max(a,-ext),min(b,ext))]
        for prop in home["props"]:
            left,right,low,high,base,top=limits(prop["local_aabb"],CARDINAL,g)
            if base<z+.864 and top>z and high>shift-.143 and low<shift+.026:
                bands=list(interval(bands,left-.049,right+.049))
        for lo,hi in bands:
            if hi-lo>1.28:
                yield lo,hi,shift


def wainscot(home,external):
    role=home["rooms"][0]["role"]
    utility=role in {"signal_shop","repair_workshop","water_trade","salvage_shop"}
    ceramic=role in {"tea_room","noodle_bar","diner","clinic","water_trade"}
    design="chase" if utility else "sands" if ceramic else "cedars"
    rng=Random(int(home["unit_id"].split("_")[-1])*113)
    if role in ("hostel_lobby","home","book_shop") and rng.random()<.43:
        design="sands"
    candidates=[]
    for g in edges(home):
        x,y,z,ang,size=g
        u,v=CARDINAL[ang]
        for lo,hi,shift in survey_wall(home,external,g):
            if hi-lo<1.53:
                continue
            # Keep tile proportions legible. Prefer the section facing
            # the door, then the longest available continuous surfaces.
            span=min(hi-lo,3.833)
            mid=(lo+hi)*.5
            xyz=(x+u*mid-v*shift,y+v*mid+u*shift,z)
            score=span+rng.uniform(.0,.54)+(.67 if ang==0 else .0)
            scale=round((span-.033)/wall.WIDTH,6)
            frame=(*[round(q,4)for q in xyz],ang,scale)
            candidates.append((score,frame))
    for _,frame in sorted(candidates,reverse=True)[:4]:
        yield design,frame


def treads(home):
    timber=home["archetype"]in {"kharis_home","kharis_book_shop","kharis_spice_shop","kharis_tea_room"}
    for item in home["structural_details"]:
        if item["kind"]!="medina_step":
            continue
        w,d,h=item["size_m"]
        if abs(w-1.79)>.004 or abs(d-.462)>.004:
            continue
        x,y,z=item["local_center"]
        if abs(y+home["footprint_m"][1]*.5)>.009:
            continue
        yield "sill" if timber else "bond",(x,y,round(z+h*.5,4),.0,1.)
