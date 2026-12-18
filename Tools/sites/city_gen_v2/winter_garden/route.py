"""Two curb lanes and a pair of tangent turnarounds on the continuous civic boulevard."""
from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import CubicSpline

from .plan import COACH, FRAME, ROAD_Y, STOP_NAMES, local, package, world

# Measured road knots. The local axis at mid-block coincides with the street.
CENTRE=((84.,294.76,3.46),(118.,299.61,3.45),(158.,304.37,3.45),
        (186.,307.78,3.45),(220.,311.45,3.45),(254.,314.98,3.47),
        (282.67,317.86,3.49),(322.,321.63,3.53))
KNOTS=np.array([local(p)for p in CENTRE])
SPLINE=CubicSpline(KNOTS[:,0],KNOTS[:,1:],bc_type="natural")
RADIUS=6.92
LEFT=-76.6
RIGHT=80.
# Stop origins at the centre of the open doorway. Cars face east at the southern curb.
STOPS=(-15.41,34.418,19.037,-62.766)
DOOR_OFFSET=.0
BODY_LENGTH=7.872
BODY_WIDTH=2.798
BODY_HEIGHT=3.218
CABIN_Z=.346
AXLE=2.369
TYRE=.386
WHEEL_Y=1.199
DRIVER_X=2.693
STARTS=(0,2,3)


def course(x):
    y,z=SPLINE(x)
    a,b=SPLINE(x,1)
    return np.array((x,y,z)),math.atan2(a,1.)


def offset(x,side,angle=.0):
    p,t=course(x)
    # Leave the traffic island and its original glasshouse on the
    # island side of the door. Ease back into the pickup lane.
    blend=min(abs((x+56.53)/19.67),1.)
    detour=.5*(1.+math.cos(blend*math.pi)) if side>0. else .0
    r=RADIUS-detour*4.38
    return p+np.array((r*side*math.sin(t+angle),-r*side*math.cos(t+angle),.0))


def street():
    # Sample tightly through the half circles and hit each stop exactly.
    points=[]
    indices=[]
    def line(a,b,side):
        for x in np.linspace(a,b,int(math.ceil(abs(b-a)/.63)),endpoint=False):
            points.append(offset(x,side))
    def turn(x,side):
        for a in np.linspace(.0,math.pi,86,endpoint=False):
            points.append(offset(x,side,a))
    for i,(a,b,side) in enumerate(((LEFT,STOPS[0],1.),(STOPS[0],STOPS[1],1.),
                                     (RIGHT,STOPS[2],-1.),(STOPS[2],STOPS[3],-1.))):
        if i==2:
            line(STOPS[1],RIGHT,1.)
            turn(RIGHT,1.)
        line(a,b,side)
        indices.append(len(points))
    line(STOPS[3],LEFT,-1.)
    turn(LEFT,-1.)
    points.append(points[0])
    return np.array(points),indices


def service():
    track,indices=street()
    return dict(track=[world(*p) for p in track],
                stops=[dict(label=name,index=i) for name,i in zip(STOP_NAMES,indices)],
                starts=list(STARTS),fleet=[package(COACH),package("wg01_scarlet"),package(COACH)],
                tire=package("wg01_wheel"),step=package("wg01_step"),door=package("wg01_leaf"))

def frames():
    track,stops=street()
    for j in stops:
        d=track[j+1]-track[j-1]
        yield (*track[j],math.degrees(math.atan2(d[1],d[0])))
