"""Positions in the existing site frame. +Y climbs the market street."""
from __future__ import annotations

import math

from ..concord.datum import here
from ..walkin_survey import ROOT

HOST=ROOT/"Content/Places/meridian_next_v2.json"
OUTPUT=HOST.with_name("meridian_next_saffron_v1.json")
KIT=ROOT/"SourceAssets/generated/loc_kit/saffron_market"
FOLDER="/Game/Art/Modular/SaffronMarket"
SCHEMA="saffron_market_v1"
MANIFEST="saffron_market.json"
CAFE=(161.361,214.123,6.476,186.16)
CLINIC=(259.883,264.289,6.476,6.16)
CAPITOL=(19.04,450.02,7.5,358.17)
STATION=(-390.49,734.6,19.29,49.63)
KITCHEN=(-344.54,781.53,23.67,270.)
LAND=17.64
LOFT=20.52
BALCONY=23.56
DECK=26.44
ALLEY=23.64
X=-361.08
START=728.087
GOING=.331
REST=1.36
RISE=.16
END=START+55*GOING+2*REST
DOWN=769.31
BASE=DOWN+17*.342
EAST=-354.123
WEST=-369.7
ROOM_Y=735.71
NOODLE=(-350.824,784.412,23.67)
TIME_CARD=(-380.615,728.831,20.676,229.63)
PRIZE=(-352.312,784.36,25.088,.0)
CLOCK_1=(X,727.636,21.046)
CLOCK_2=(X,757.364,30.06)
# Existing stair to the surface street beside the bridge.
STREET_X=-365.444
SIGN_NAME="SAFFRON STEPS"


def heading(yaw):
    angle=math.radians(yaw)
    return [round(math.cos(angle),6),round(math.sin(angle),6),.0]


def centre(frame,u,v,z=.0):
    return tuple(here(frame,u,v,z))


def upstairs():
    y=START
    z=LAND
    for steps in (18,19,18):
        y1=y+steps*GOING
        z1=z+steps*RISE
        yield y,z,y1,z1,steps
        y,z=y1+REST,z1


def package(pid):
    return f"{FOLDER}/SM_{pid}.SM_{pid}"

