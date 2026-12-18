"""Common survey, floor and ownership coordinates, in the hotel frame (+Y inland)."""
from __future__ import annotations

from dataclasses import dataclass
import math

from ..walkin_survey import ROOT

SITE=ROOT/"Content/Places/meridian_next_v2.json"
INTERIORS=SITE.parent/"CityInteriors/meridian_next_v2_interior_manifest_v2.json"
OUTPUT=SITE.with_name("meridian_next_tern_house_v1.json")
KIT=ROOT/"SourceAssets/generated/loc_kit/tern_house"
MANIFEST="tern_house.json"
SCHEMA="tern_house_v1"
FOLDER="/Game/Art/Modular/TernHouse"
TARGET="cdi2_interior_luxury_hotel_lobby_20m"
LOBBY="mn_50646"
ENTRANCE=(.0,-8.83,.0)
CROWN=(135.104,251.459,6.476,6.16)

# The 20 m x 18 m street wall is identical at each surveyed plot. Street-side
# galleries stay within one metre of this line to clear the old cable runs.
FRONT=-8.83
BACK=8.83
SIDE=9.83
HEIGHT=4.08
SLAB=.245
LINTEL=2.504
RISERS=12
TREAD=.303
STAIR=3.616
HALF=STAIR+RISERS*TREAD
WELL=5.27
STAIR_W=2.102
UP_X=6.403
DOWN_X=8.564
ROOF=3.*HEIGHT
HALL=2.482
DIVIDE=1.36
PASSAGE=4.479
PILLOW=3.244
BATH=6.116
WEST=-1
EAST=1

# Ship and room numbers are not indices into the reordered actor list.
ROOMS=(201,202,301,302)
GUEST=(201,302)
OTHER=(202,301)
CLERK=(.0,.111,.0)
DESK=(.0,-2.045,.0)
LAUNDRY=(-.933,7.786,.0)
PROOF=(.338,7.765,HEIGHT*2.)
PLATE_XY=(4.419,-7.659)

# One set of doors defines openings in the wall, mechanical leaves, room
# signs, navigation and access. Angle in the floor plane denotes the wall
# tangent. +90 degrees gives the return of an X wall.
@dataclass(frozen=True)
class Gate:
    name:str
    x:float
    y:float
    level:int
    angle:float
    width:float
    code:int=0
    height:float=LINTEL
    @property
    def z(self):
        return self.level*HEIGHT
    @property
    def point(self):
        return (self.x,self.y,self.z)
    def position(self,d):
        a=math.radians(self.angle)
        return (self.x-d*math.sin(a),self.y+d*math.cos(a),self.z)


def level(code):
    return code//100-1


def hand(code):
    return WEST if code%2 else EAST


def shell(code,x,y,z=.0):
    return hand(code)*x,y,level(code)*HEIGHT+z


def suite(code):
    side=hand(code)
    base=level(code)
    return (Gate(f"room_{code}",side*PASSAGE,DIVIDE,base,.0,1.815,code),
            Gate(f"bath_{code}",side*BATH,-.994,base,90.,1.442),
            Gate(f"sleep_{code}",side*PILLOW,-4.538,base,90.,1.836))


KITCHEN=Gate("kitchen",-7.111,STAIR,0,.0,1.826)
LINEN=Gate("linen",-1.521,STAIR,0,.0,1.791)
WORKSHOP=Gate("studio",1.544,STAIR,2,.0,1.811)
GATES=tuple(q for n in ROOMS for q in suite(n))+(KITCHEN,LINEN,WORKSHOP)


def package(pid):
    return f"{FOLDER}/SM_{pid}.SM_{pid}"


def style(index,code):
    """Four plans. Keep Crown's west room a reading suite and the east a studio."""
    return (ROOMS.index(code)+index*3)%4


def house_key(uid):
    return int(uid.removeprefix("mn_"))

