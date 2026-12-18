"""Garden design in metres from the rim train's glazed south wall.
X follows the train east. Y points toward the arriving train.
"""
from __future__ import annotations
import json
import math

from ..orbital_decks.deck_survey import FLOOR,ROOT

KIT=ROOT/"SourceAssets/generated/loc_kit/highport_garden"
FOLDER="/Game/Art/Modular/HighportGarden"
SCHEMA="highport_garden_v1"
MANIFEST="highport_garden_manifest.json"
PLACES=ROOT/"Content/Places"
HOST=PLACES/"orbit_highport.json"
OUT=PLACES/(SCHEMA+".json")
X,Y,Z=156.,68.,FLOOR
ENDPOINTS=(-72.,408.)
GATE=6.302
CAB=9.1
BTN=.536
FACE=1.702
CAPTION=1.662
NECK=6.18
WALL=15.37
AXIS=-(NECK+WALL)
N=16
HALF=WALL*math.tan(math.pi/N)
R=WALL/math.cos(math.pi/N)
LINTEL=7.55
CAP=17.38
LAND=4.08
HEAD=-26.26
CADENCE=.335
FLIGHT=12*CADENCE
LANDING=1.55
TAIL=HEAD+2*FLIGHT+LANDING
WIDTH=2.31
STAIR=7.297
COUNTER=-29.08
CLERK=(.0,COUNTER-.982,LAND)
HEAR=(.0,COUNTER+1.112,LAND)
MAIL=(-.612,COUNTER+.666,LAND+1.209)
POSTMARK=(.664,COUNTER+.193,LAND+1.336)
OBSERVE=(.0,-34.059,LAND+1.059)
TURN=(.0,AXIS+3.471,1.158)
SPINE=(0.,AXIS,0.)
# The lamps are translated on a carriage, not glued to the sphere.
SHADE=(0.,AXIS,CAP-1.58)
MOVING=("selector","carousel","sun","postmark","bud","note","needle")


def add(local):
    return [round(a+b,6) for a,b in zip((X,Y,Z),local)]


def package(pid):
    return f"{FOLDER}/SM_{pid}.SM_{pid}"


def source():
    return json.loads(HOST.read_text())


def foot(step=0):
    """Position at the centre of a stair tread or preceding landing."""
    if not 0<=step<=24:
        raise ValueError("Tread index")
    y=TAIL-(step-.5)*CADENCE-(LANDING if step>12 else 0.)
    return round(y,5),round(step*LAND/24,5)

