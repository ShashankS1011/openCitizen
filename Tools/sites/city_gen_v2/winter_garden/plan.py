"""City metres relative to the greenhouse opposite Crown Quay."""
from __future__ import annotations

import math

from ..concord.datum import here
from ..walkin_survey import ROOT

SITE=ROOT/"Content/Places/meridian_next_v2.json"
OUTPUT=SITE.with_name("meridian_next_winter_garden_v1.json")
KIT=ROOT/"SourceAssets/generated/loc_kit/winter_garden"
MANIFEST="winter_garden.json"
SCHEMA="winter_garden_v1"
FOLDER="/Game/Art/Modular/WinterGarden"
FRAME=(199.49,339.65,4.,6.16)
ANCHOR="cdi2_botanical_greenhouse_tower_32m"
STREET=-.39
ROAD=-.55
ROAD_Y=-30.238
STEP=.174
BASE=.179
RAMP_X=19.037
RAMP_Y=-14.886
ENTRY=30.
CAR_X=30.
CAR_Y=.0
SILL=CAR_Y-1.462
SHAFT="Garden Lift"
LEVELS=("Flower Market","Canopy Hall","Winter Garden")
PARK=7.54
SKY=55.82
FLOORS=(BASE,PARK,SKY)
CAB="wg01_lift"
BAR="sm01_counter"
COUNTER=(20.928,7.781,SKY)
KIOSK="mktr_ticket_holo_kiosk_2m"
EYE=(-8.14,-9.5,SKY)
COACH="wg01_tram"
STOP_NAMES=("Crown Quay","East Arcade","Winter Garden","Parliament")


def local(point):
    x,y,z=point[:3]
    t=math.radians(FRAME[3])
    a,b=x-FRAME[0],y-FRAME[1]
    return [round(q,4)for q in (a*math.cos(t)+b*math.sin(t),b*math.cos(t)-a*math.sin(t),z-FRAME[2])]


def world(x,y,z):
    return here(FRAME,x,y,z)


def heading(deg):
    t=math.radians(FRAME[3]+deg)
    return [round(math.cos(t),6),round(math.sin(t),6),.0]


def package(pid):
    return f"{FOLDER}/SM_{pid}.SM_{pid}"


def lift():
    stops=[]
    panels=[]
    for i,(h,label) in enumerate(zip(FLOORS,LEVELS)):
        stops.append(dict(floor_idx=i,label=label,z_m=world(CAR_X,CAR_Y,h)[2],
                          portal_pos=world(CAR_X,CAR_Y-1.55,h),door_facing=heading(-90.)))
        panels.append(dict(floor_idx=i,pos=world(CAR_X+1.261,CAR_Y-2.004,h+1.426)))
    return dict(shaft_id=SHAFT,style="garden",domain="passenger",stops=stops,speed_mps=7.51,
                cab_pos=world(CAR_X,CAR_Y,BASE),cab_size_m=[4.06,2.912,3.06],cab_yaw_deg=FRAME[3],
                cab_ue_static_mesh=package(CAB),mount_call_panels=True,cab_panel_m=[1.601,-.642,1.511],
                call_panels=panels)

