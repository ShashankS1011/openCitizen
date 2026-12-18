"""Survey of the rear, transit-facing side of Concord.

The station is rotated by 1.83 degrees relative to the highway. Align the
forecourt to the first frame and the crossing and gallery to the second.
"""
from __future__ import annotations

import math


STATION = (19.04, 450.02, 7.50, -1.83)
CAPITOL = (32.32, 343.28, 3.50, .0)
LOBBY = (307.08, 270.736, 6.476, 6.16)
STREET = 5.14
STATION_FLOOR = 7.50
STREET_FRAME = (*STATION[:2], STREET, STATION[3])
GALLERY = 9.696
STAIR_X = 18.32
STAIR_START = 424.46
STAIR = (STAIR_X, STAIR_START, STREET, .0)
FLIGHTS = 3
RISERS = 9
DEPTH = .349
LANDING = 1.37
TREAD = (GALLERY-STREET)/(FLIGHTS*RISERS)
STAIR_RUN = FLIGHTS*RISERS*DEPTH+(FLIGHTS-1)*LANDING
# Facing south from the station, walking toward the mural.
MURAL = (32.32, 379.28, GALLERY, 180.)
TERRACE = 8.72
END = STAIR_START-MURAL[1]-TERRACE
ENTRANCE_X = MURAL[0]-STAIR[0]
HALF_WIDTH = 3.954
BAR_X, BAR_Y = -14.56, -2.602


def here(frame,x,y,z=.0):
    u,v,h,yaw=frame
    c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
    return [round(u+c*x-s*y,4),round(v+s*x+c*y,4),round(h+z,4)]


def yaw_for(facing):
    return math.degrees(math.atan2(facing[1],facing[0]))


def heading(frame,yaw):
    t=math.radians(yaw+frame[3])
    return [round(math.cos(t),6),round(math.sin(t),6),.0]


def stair_route(x=.0):
    for i in range(FLIGHTS):
        origin=-i*(RISERS*DEPTH+LANDING)
        yield here(STAIR,x,origin,i*RISERS*TREAD)
        yield here(STAIR,x,origin-RISERS*DEPTH,(i+1)*RISERS*TREAD)

NEWS = (-7.461, -18.378)

