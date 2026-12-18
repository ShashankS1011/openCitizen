"""Survey marks, parcel limits and the two 22-tread flights.

Dimensions in the frame of the original upstreet water shop. Its front
wall at y=-2 faces the upper market. Over the 8.4 m lane behind it the
second shop faces the other way, 3.325 m below. Keep both entrances.
"""
from __future__ import annotations

import math
from pathlib import Path

from ..next_routes import turn, transform
from ..walkin_survey import ROOT


MARKET="medina_gallery_03003"
HOUSE="medina_house_32261"
SLUG="mos_karran_medina_rain_v1"
KIT=ROOT/"SourceAssets/generated/loc_kit/rain_house"
FOLDER="/Game/Art/Modular/RainHouse"
MANIFEST="rain_house.json"
DATA=ROOT/"Content/Places/CityInteriors"/(SLUG+".json")
ORIGIN=(54.447,208.934,17.69)
BEARING=14.
STREET=-3.325
UPPER=.10
SKY=3.70
LOW=16.23
HIGH=12.37
START=7.279
GOING=.308
COUNT=11
TOP=START+COUNT*GOING
TURN=11.469
LANE=.87
HALF=.796
LAND=5.826
GATE=-1.723
DYE=1.296
# Replace just these adobe wall and roof panels. Every original row is
# validated before opening either of the two gates. Do not renumber rows.
REPLACE={
    3005:("fs_wall_adobe_4m","rh01_register"),
    32275:("fs_wall_adobe_4m","rh01_ink"),
    32277:("fs_wall_adobe_4m","rh01_clock"),
    32278:("fs_wall_adobe_4m","rh01_stair"),
    32282:("fs_roof_terrace_4m","rh01_shop"),
    32283:("fs_roof_corrugated_shed_4m","rh01_wash"),
}
# Move the dome to the room above, and the original rooftop cistern to
# the same height as the windcatcher terrace. The raw parts are unchanged.
RESEAT={
    3063:("fs_roof_terrace_4m",(6.002,.004,.05),.0,1.),
    32281:("fs_roof_dome_4m",(2.698,16.344,3.70),-90.,.893),
    54156:("mkst_wall_alley_sconce_pair_2m",(3.029,18.657,-.92),180.,.94),
    56727:("sh2_moisture_cistern_cluster",(9.494,16.213,3.70),.0,.815),
}


def world(x,y,z):
    return transform(ORIGIN,BEARING,(x,y,z))


def local(pt):
    return (*turn(pt[0]-ORIGIN[0],pt[1]-ORIGIN[1],-BEARING),pt[2]-ORIGIN[2])


def track(y):
    """The ascent towards the roof reverses relative to the market stairs."""
    return (STREET,UPPER,1.) if y==LOW else (UPPER,SKY,-1.)


def steps(y):
    """Centre of each actual tread. First flight +X, then return."""
    begin,end,side=track(y)
    for i in range(COUNT):
        x=START+GOING*(i+.5)
        for k in (0,1):
            h=begin+(end-begin)/(2*COUNT)*(2*COUNT-i if k else i+1)
            yield x,y+side*(1.-2*k)*LANE,h


def ascend(y):
    lo,hi,s=track(y)
    y1,y2=y+LANE*s,y-LANE*s
    return ((LAND,y1,lo),(START,y1,lo),(TOP,y1,(lo+hi)*.5),
            (TURN,y1,(lo+hi)*.5),(TURN,y2,(lo+hi)*.5),
            (TOP,y2,(lo+hi)*.5),(START,y2,hi),(LAND,y2,hi))


# Counter origin and the two stool-free vendor positions, in our frame.
# Hand poses and cup release align to the standard .14/1.08 m working lip.
TILL=(1.473,-.569,.004,-90.)
HOST=(TILL[0]+.84,TILL[1],TILL[2])
SHERBET=(1.832,3.535,SKY,180.)
SERVER=(SHERBET[0],SHERBET[1]-.35,SKY)
GUEST=(SHERBET[0]+.304,SHERBET[1]+1.275,SKY)
RIM=(SHERBET[0]+.144,SHERBET[1]+.805,SKY+1.08)
SETTEE=(5.942,.509,SKY+.019,90.)
PARLOUR=(-1.641,16.564,STREET+.019,180.)


# Datum for the dial, three brass valves and the visible water level.
NAMES=("INDIGO","KILN","GARDEN")
ROTOR=(2.097,11.06,1.426)
SUN=(3.05,11.034,2.316)
TAPS=(7.,8.963,10.929)
PIPE=10.733
FLOW_Y=11.164
FLOOR=STREET+.455
HEIGHT=.226
ARM=STREET+1.168


KILNER=(3.573,16.574,STREET)
KILN_MARK=(4.445,17.407,STREET+1.317)
POTTER=(6.824,-.327,.05)
URN=(POTTER[0],POTTER[1],POTTER[2]+.936)
WHEEL=(.128,11.366,STREET+1.466)
FLAG=(-3.344,.061,1.316)
BOAT=(-2.551,16.395,UPPER+1.323)


def motion():
    yield "rh01_urn",URN,.0,1.
    yield "rh01_wax",WHEEL,180.,1.
    yield "rh01_job",FLAG,90.,1.
    yield "rh01_mark",(TAPS[1],FLOW_Y+.208,FLOOR+HEIGHT*3.),180.,1.
    yield "rh01_boat",BOAT,90.,1.
    for p,pt in (("rh01_selector",ROTOR),("rh01_time",SUN)):
        yield p,pt,180.,1.
    for i,x in enumerate(TAPS):
        yield "rh01_valve",(x-.508,FLOW_Y+.193,ARM),180.,1.
        yield "rh01_level",(x,FLOW_Y,FLOOR),180.,.172+HEIGHT*(1.+i)
        if i==1:
            yield "rh01_jet",(x,FLOW_Y,FLOOR+1.383),180.,1.


# Officer's printed duplicate and maintenance turnbook are on the west
# wall, always reachable even when the staff have stepped away.
ORDER=(-3.437,.062,1.396)
BOOK=(.934,17.32,1.136)
ARTISAN=(2.639,17.201,UPPER)
SCALE=(.128,11.622,STREET+1.466)
BELL=(.541,5.569,SKY+1.223)
KEEPERS=((-.404,16.623,STREET),(.948,16.872,STREET))

