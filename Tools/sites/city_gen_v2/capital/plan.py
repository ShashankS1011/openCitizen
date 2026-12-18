"""Dimensions in metres relative to the Spice Pier ferry arrival mark.

+Y points inland, -Y is the departure course on all five capital pads.
The existing controller reads reflected Unreal Y, so authored yaw stays in
the right handed city convention. Keep this frame exact across compiler,
live QA and offline geometric sweeps.
"""
from __future__ import annotations

import math

from ..concord.datum import here
from ..walkin_survey import ROOT


SITE=ROOT/"Content/Places/meridian_next_v2.json"
OUTPUT=SITE.with_name("meridian_next_capital_quay_v1.json")
KIT=ROOT/"SourceAssets/generated/loc_kit/capital_quay"
MANIFEST="capital_quay.json"
SCHEMA="capital_quay_v1"
FOLDER="/Game/Art/Modular/CapitalQuay"
FRAME=(-682.307,-86.041,1.392,13.55)
# Continues over the 0.99 m west handrail of the ferry platform.
BOARDING=-20.11
# The existing lower ferry path turns into the new stair balustrade.
# Move only its shared corner, keeping the stair toe and ticket machine.
JOIN=(-17.,-.04,.0)
PIER_TURN=([-703.156,-85.659,1.392],[-701.916,-90.808,1.392],[-694.935,-89.126,1.392])
STEPS=9
GOING=.381
BASE=1.44
FIRST=BOARDING-STEPS*GOING
# Main terminal. Entrance at (-43,0) facing east.
X=-55.
WEST,EAST=X-12.,X+12.
NORTH,SOUTH=12.,-24.
FLIGHTS=3
RISE=7.92
RISERS=16
DEPTH=.337
LANDING=1.37
STAIR_X=-50.32
START=-2.37
END=START-FLIGHTS*RISERS*DEPTH-(FLIGHTS-1)*LANDING
DECK=BASE+RISE
LOFT=DECK+RISE
FLOORS=(BASE,DECK,LOFT)
LEVELS=("Spice Pier","Capital berths","Lantern Room")
CAR_X=-64.863
CAR_Y=.0
SILL=CAR_X+1.462
WIDTH=2.238
CAR_YAW=90.
LENGTH=4.06
# Berth numbering proceeds from the city side to the outer coast.
NAMES=("Aster","Beacon","Coral","Dawn","Ember")
BERTHS=tuple(41.-120.*i for i in range(5))
MAIN_Y=-34.
PIER_Y=-156.
APRON=103.
WIDTH_M=96.
LENGTH_M=192.
HEIGHT_M=250.
SCREEN=(-3.521,-46.325,1.45)
RIBS=tuple(range(-487,90,12))
CAB="cq01_cab"
KIOSK="mktr_ticket_holo_kiosk_2m"
BAR="mkhs_upscale_cocktail_bar_4m"
COUNTER=(-51.84,5.712)
UPPER=(-55.,6.01)
CENTRE=(-55.,-34.)
SHAFT="Lantern Express"


def package(name):
    return f"{FOLDER}/SM_{name}.SM_{name}"


def world(x,y,z):
    return here(FRAME,x,y,z)


def heading(yaw):
    r=math.radians(yaw+FRAME[3])
    return [round(math.cos(r),6),round(math.sin(r),6),.0]


def stairs():
    for i in range(FLIGHTS):
        y=START-i*(RISERS*DEPTH+LANDING)
        h=BASE+RISE*i/FLIGHTS
        yield y,h,y-RISERS*DEPTH,h+RISE/FLIGHTS


def reader(i):
    return -65.419,-7.09-3.19*i,DECK


def cab():
    x,y,z=CAR_X,CAR_Y,BASE
    keys=[]
    floors=[]
    for i,(h,label) in enumerate(zip(FLOORS,LEVELS)):
        floors.append(dict(floor_idx=i,label=label,z_m=world(x,y,h)[2],portal_pos=world(x+1.55,y,h),
                           door_facing=heading(.0)))
        keys.append(dict(floor_idx=i,pos=world(x+2.004,y+1.261,h+1.426)))
    return dict(shaft_id=SHAFT,style="harbour",domain="passenger",stops=floors,speed_mps=5.12,
                cab_pos=world(x,y,z),cab_size_m=[LENGTH,2.912,3.06],cab_yaw_deg=FRAME[3]+CAR_YAW,
                cab_ue_static_mesh=package(CAB),mount_call_panels=True,cab_panel_m=[1.601,-.642,1.511],
               call_panels=keys)

