"""Flat, street and furniture transforms shared by the exporter and physical checks."""
from __future__ import annotations

import math

from Tools.sites.city_gen_v2.guesthouse.layout import at
from Tools.world.orbital_decks.parts import Part

from . import commons,daylight,flats,forms,frame
from .layout import (CHAIR, CORNERS, ENTRY, FLOOR, FRONTS, HEIGHT, SALONS,
                     SOFFIT, TERRACES, components, core_types)


def catalogue():
    pieces={style:(frame.build,style) for style in FRONTS}
    for plan in core_types():
        pieces[plan.name]=(flats.flat,plan)
        pieces[CORNERS[plan.kind]+"_"+plan.side]=(daylight.build,plan.kind,plan.hand)
    for n in range(1,5):
        pieces[f"number_{n}"]=(forms.number,n)
    for i,label in enumerate(SALONS):
        pieces[label]=(commons.build,i)
    for i,label in enumerate(TERRACES):
        pieces[label]=(commons.terrace,i)
    pieces["leaf"]=(forms.leaf,)
    return pieces


def piece(label):
    make,*args=catalogue()[label]
    p=Part()
    make(p.moved(z=FLOOR) if label in TERRACES else p,*args)
    return p


def doors(floor):
    for k,(x,plan) in enumerate(zip(floor.bays,floor.flats)):
        yield k+1,x+plan.mirror(plan.front),floor.bay_y,-plan.hand


def chairs(floor):
    for k,(x,plan) in enumerate(zip(floor.bays,floor.flats)):
        dx,dy,yaw=plan.chair
        yield k+1,x+plan.mirror(dx),floor.bay_y+dy,yaw*plan.hand


def poses(floor,alpha=0.):
    """For the CPU assembly only. The leaf and the seats are live components."""
    for label,x,y,angle in components(floor):
        if not label.endswith("_glass"):
            yield label,x,y,.0,angle
    for i,x,y,sign in doors(floor):
        yield "leaf",x+sign*.92*ENTRY*alpha,y,FLOOR,.0
    for i,x,y,angle in chairs(floor):
        yield CHAIR,x,y,FLOOR,angle


def outline(floor):
    """Owner-space room bounds. Room IDs remain local to their building."""
    frame=floor.front
    if floor.style=="deco":
        yield "passage","gallery",1.933,-4.939,3.752,2.923,2.735
        yield "spine","garden_walk",-5.891,2.923,5.891,floor.bay_y,3.105
    else:
        x=min(floor.bays,key=lambda v:abs(frame.gate-v))
        yield "passage","lobby",x-3.68,frame.front,x+3.68,floor.common_y,SOFFIT
        yield "spine","gallery",-15.178,floor.common_y,15.178,floor.bay_y,SOFFIT
    for centre,label in zip(floor.common,floor.public):
        if floor.style=="deco":
            y0,y1=floor.bay_y,floor.bay_y+6.35
            role="terrace"
        else:
            y0,y1=floor.common_y-6.33,floor.common_y
            role="workshop" if label in ("press","workshop") else "salon"
        yield label,role,centre-3.68,y0,centre+3.68,y1,SOFFIT
    y=floor.bay_y
    for k,(x,plan) in enumerate(zip(floor.bays,floor.flats)):
        edge,end=plan.wet
        # Split on the real partition. Never cover the same bed with two room boxes.
        def rect(a,b,c,d):
            xs=sorted((x+plan.hand*a,x+plan.hand*c))
            return xs[0],y+b,xs[1],y+d,SOFFIT
        yield f"day_{k+1}","apartment",*rect(edge,.0,3.689,6.39)
        yield f"bath_{k+1}","bathroom",*rect(-3.689,.0,edge,end)
        yield f"night_{k+1}","bedroom",*rect(-3.689,end,edge,6.39)


def furnish(unit,floor):
    base=dict(unit)
    frame=(*unit["origin"],unit["yaw_deg"])
    tag=unit["unit_id"]
    yaw=math.radians(frame[3])
    rooms=list(unit["rooms"])
    if floor.style=="block":
        # The generic HOMES bounds were centred on the sealed middle bay,
        # the actual street porch and the existing door are in the east bay.
        rooms[0]=dict(rooms[0],local_aabb=[6.331,-11.0,0.,12.869,-7.2,3.5])
    for name,role,x0,y0,x1,y1,h in outline(floor):
        cool=role in ("bathroom","workshop")
        warm=role in ("bedroom","salon")
        c=[.806,.929,1.] if cool else [1.,.784,.507] if warm else [1.,.886,.704]
        lumens={"bathroom":744,"bedroom":879,"apartment":1584,"gallery":1430}.get(role,1760)
        rooms.append(dict(room_id=name,role=role,floor_idx=0,is_subterranean=False,
                          local_aabb=[round(x,4) for x in (x0,y0,FLOOR,x1,y1,FLOOR+h)],
                          lighting=dict(color_rgb=c,lumens=lumens)))
    front=[]
    for i,x,y,sign in doors(floor):
        point=[round(x,4),round(y,4),FLOOR]
        front.append(dict(door_id=f"home_{tag}_{i}",frame_style="home_pocket",floor_idx=0,
                    swing_sign=sign,leaf_state="closed",is_open_arch=False,
                    local_pos=point,world_pos=at(frame,point),width_m=ENTRY,height_m=HEIGHT,
                    world_normal=[round(math.sin(yaw),7),round(-math.cos(yaw),7),.0]))
    chairs_out=list(unit["props"])
    for i,x,y,angle in chairs(floor):
        point=[round(x,4),round(y,4),FLOOR]
        chairs_out.append(dict(prop_id=f"{tag}_window_{i}",part_id=CHAIR,floor_idx=0,
                           room_id=f"day_{i}",category="furniture",scale=1.,local_pos=point,
                           world_pos=at(frame,point),yaw_deg=round((frame[3]+angle)%360.,3)))
    base.update(interior_doors=front,props=chairs_out,rooms=rooms)
    return base
