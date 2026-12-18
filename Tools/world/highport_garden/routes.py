"""Public, staff and mobility paths expressed in garden-local metres."""
from __future__ import annotations

import json
import math
from . import layout,plan as a
from ...sites.city_gen_v2.guesthouse.layout import at,heading,spot
from ...sites.city_gen_v2.walkin_survey import INTERACTIONS

WAIT=(.0,4.625,.0)
LANE=(.0,3.25,.0)
CROSS=(.0,-10.947,.0)
GROW=(.0,-16.949,.0)
FRONT=(.0,-27.741,a.LAND)
WINDOW=(.0,-32.928,a.LAND)
ENTRANCE=[WAIT,LANE,(.0,.0,.0),(.0,-6.179,.0),CROSS]


def stair(sign):
    x=a.STAIR*sign
    return [(x,a.TAIL+.917,.0),(x,a.TAIL,.0),(x,a.TAIL-a.FLIGHT,2.04),
            (x,a.TAIL-a.FLIGHT-a.LANDING,2.04),(x,a.HEAD,a.LAND),(x,-27.722,a.LAND)]


def side(sign):
    x=a.STAIR*sign
    return [CROSS,(sign*4.613,-13.43,.0),
            *stair(sign),(sign*4.116,-27.741,a.LAND),FRONT]


def overlook(sign):
    return [FRONT,(2.932*sign,-27.746,a.LAND),(2.948*sign,-31.327,a.LAND),
            (1.312*sign,-32.131,a.LAND),WINDOW]


def lower(sign):
    return [CROSS,(sign*4.789,-15.735,.0),(sign*4.684,a.AXIS,.0),(sign*4.111,-25.846,.0),
            (sign*3.519,-27.818,.0),(sign*3.152,-32.477,.0),(sign*1.377,-33.972,.0)]


def crew():
    return [a.CLERK,(.0,-30.798,a.LAND),(-2.799,-30.818,a.LAND),(-2.932,-27.746,a.LAND)]


def public():
    yield "vestibule",ENTRANCE
    yield "nursery",[CROSS,GROW]
    for sign,word in ((-1.,"west"),(1.,"east")):
        yield word+"_stair",side(sign)
        yield word+"_gallery",overlook(sign)
        yield word+"_garden",lower(sign)
    yield "citrus",[(.0,-16.413,.0),(3.126,-16.413,.0),(4.789,-15.735,.0)]
    yield "harvest",[(.0,-26.966,.0),(3.519,-27.818,.0)]
    yield "west_harvest",[(.0,-26.966,.0),(-3.519,-27.818,.0)]
    yield "car_gate",[WAIT,(.0,5.707,.0),(.0,6.384,.188),(.0,7.352,.188),(.0,9.289,.188)]


def residents():
    """Positions, including every aisle a retired reader or sorter walks."""
    yield "Night Mail sorter","worker",a.CLERK,90.,"serve_side",[]
    yield "Tea breeder","scientist",(-3.343,-19.169,.0),-34.,"stand",[
        ((-3.731,-18.878,.0),129.,.0),((-4.052,-21.712,.0),4.,8.),
        ((-3.864,-23.547,.0),37.,4.),((-3.731,-21.43,.0),46.,.0)]
    yield "First edition","traveller",(1.561,-12.677,.0),23.,"social",[]
    yield "Galleria gardener","merchant",(3.161,-11.964,.0),205.,"social",[]
    yield "Propagation technician","engineer",(1.284,-30.431,.0),86.,"stand",[
        ((-.588,-30.456,.0),-87.,7.),((-1.911,-30.593,.0),-112.,5.)]
    yield "Evening hand","traveller",(-3.732,-29.287,a.LAND),174.,"stand",[
        ((-3.649,-30.571,a.LAND),-178.,7.),((-3.86,-29.816,a.LAND),-174.,2.)]
    yield "Pollen tender","scientist",(-10.197,-17.312,.0),149.,"stand",[
        ((-10.237,-18.631,.0),-108.,6.),((-10.148,-21.183,.0),-166.,8.),
        ((-10.211,-18.517,.0),63.,.0)]
    yield "Night visitor","pilot",(10.207,-23.229,.0),14.,"social",[]
    yield "Lounge visitor","traveller",(11.828,-22.823,.0),199.,"social",[]


def seats():
    props={p["part_id"]:p for p in json.loads(INTERACTIONS.read_text())["props"]}
    for i,(pid,*frame) in enumerate(layout.placements()):
        if pid in (layout.CHAIR,layout.SOFA):
            for j,slot in enumerate(props[pid]["slots"]):
                yield f"{pid}_{i}_{j}",at(frame,slot["entry_stand_local_m"]),at(frame,slot["seat_hip_local_m"])


def links():
    for name,path in public():
        if name=="car_gate":
            continue
        for n,(u,v) in enumerate(zip(path,path[1:])):
            yield dict(name=f"glasshouse_{name}_{n}",closed=False,points=[a.add(u),a.add(v)])


def posts():
    for index,(name,role,position,yaw,pose,visits) in enumerate(residents()):
        yield dict(id="glasshouse_"+str(index),**spot(name,role,position,yaw,pose,visits,layout.FRAME))


def marks():
    for name,where,yaw in (
            ("entrance",WAIT,-90.),("lobby",CROSS,-90.),("garden",GROW,-90.),
            ("mail",FRONT,-90.),("daylight",WINDOW,-90.),("canopy",(-4.341,-27.448,a.LAND),48.),
            ("west",(-a.STAIR,-14.641,.0),-90.),("east",(a.STAIR,-14.641,.0),-90.),
            ("herbs",(.0,-26.966,.0),-90.),("platform",LANE,90.)):
        key="glasshouse_"+name
        yield key,dict(id=key,point=a.add(where),facing=heading(yaw))

