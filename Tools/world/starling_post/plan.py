"""Common datums for a through service. Local +Y points back to the port.

An upright corridor continues through an actual facade bay in each host.
Only the final boarding bridge, twin sliding gates and vehicle are common.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ...sites.city_gen_v2.capital import plan as pier
from ...sites.city_gen_v2.walkin_survey import ROOT
from ..orbital_decks.deck_survey import FLOOR


KIT=ROOT/"SourceAssets/generated/loc_kit/starling_post"
FOLDER="/Game/Art/Modular/StarlingPost"
MANIFEST="starling_post.json"
SCHEMA="starling_post_v1"
PLACES=ROOT/"Content/Places"
HOSTS=("orbit_highport","meridian_next_capital_quay_v1")
REPORTS=("highport_starling_post_v1","meridian_next_starling_post_v1")
OLD=("od01_transfer","cq01_pavilion")
NEW=("sp01_transfer","sp01_lantern")
WING=("sp01_orbit","sp01_quay")
ROOMS=("sp01_press","sp01_loft")
MOVING=("sp01_skylark","sp01_gate","sp01_shade","sp01_gear","sp01_clock","sp01_hour","sp01_blue","sp01_red")
# Each door has a seal on the platform as well as the moving ship.
AIR=6.06
WEST,EAST=-19.92,9.18
PORCH=-2.
FRONT=-26.
X=-5.37
GATE=FRONT+.083
HATCH=FRONT-.812
CLOSED=.708
OPEN=2.093
WIDTH=2.74
SEAT=(.0,-9.321,.479)
AISLE=(1.047,-9.221,.0)
STAND=(.0,-8.292,.0)
DESK=(4.528,-10.432)
CLERK=(DESK[0]+.998,DESK[1],.0)
CUSTOMER=(DESK[0]-1.072,DESK[1],.0)
BADGE=(X+2.308,GATE+.79,1.334)
STAMP=(-3.622,-8.021,1.488)
CLOCK=(-5.37,FRONT+.653,4.813)
FAX=(-3.224,-9.37,.0)
HOLD=(X,FRONT+2.42,.0)
CAB=(X,HATCH,.0)


@dataclass(frozen=True)
class Port:
    origin: tuple
    yaw: float
    name: str
    destination: str

    def xyz(self,x,y,z=.0):
        c,s,_=self.vector(.0)
        return [round(a+b,5) for a,b in zip(self.origin,(x*c-y*s,y*c+x*s,z))]

    def vector(self,yaw):
        a=math.radians(yaw+self.yaw)
        return [round(math.cos(a),10),round(math.sin(a),10),.0]

    def local(self,xyz):
        c,s,_=self.vector(.0)
        x,y,z=(u-v for u,v in zip(xyz,self.origin))
        return x*c+y*s,y*c-x*s,z


PORTS=(Port((430.39,71.25-11.842,FLOOR),.0,"HIGHPORT","MERIDIAN"),
       Port(tuple(pier.world(pier.WEST+.159,-9.,pier.LOFT)),pier.FRAME[3]-90.,"MERIDIAN","HIGHPORT"))


def asset(name):
    return f"{FOLDER}/SM_{name}.SM_{name}"


def cabins(which):
    name="sp01_skylark"
    yield name, CAB
    yield name+"_glass", CAB
    yield "sp01_gear",CAB
    yield "sp01_shade",(X,HATCH-11.971,3.036)
    for y in (GATE,HATCH):
        for side in (-1,1):
            yield "sp01_gate",(X+side*OPEN,y,.0)


def stationary(which):
    yield WING[which],(.0,.0,.0)
    yield ROOMS[which],(.0,.0,.0)
    yield "sp01_office",(.0,.0,.0)
    yield "sp01_deck",(.0,.0,.0)
    yield "sp01_mural" if which else "sp01_planet",(.0,.0,.0)



CHAIR="mkhs_designer_accent_armchair_1m"
SOFA="mkhs_curved_velvet_lounge_sofa_4m"


def furniture(city):
    """Furnished seats, kept separately addressable by the smart registry."""
    yield SOFA,(5.417,-16.487,.0),.0
    yield CHAIR,(7.677,-20.59,.0),-119.
    yield CHAIR,(2.11,-20.518,.0),112.
    yield CHAIR,(-11.067,-24.408,.0),-152.
    yield CHAIR,(-16.907,-24.131,.0),151.
    yield CHAIR,(-10.291,-18.026,.0),-97. if not city else -68.
    yield CHAIR,(-17.627,-8.662,.0),78.
    yield CHAIR,(5.862,-3.718,.0),6.

