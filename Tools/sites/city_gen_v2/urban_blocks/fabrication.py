"""Conforming polygonal floors, equipment bays and modular bearings."""
from __future__ import annotations
import math

import numpy as np
import shapely as s

from ..nightlane.metal import Fit, STOCK
from ..harbour.metal import FACES, CONCRETE, GRATE, PILE, STONE, GRIT
from ....world.orbital_decks.parts import PALETTE
from ..quarters.paving import triangulate
from .plans import Axis, clean, contour, edges, union

MAT=STOCK+FACES[len(PALETTE):]
CONCRETE,GRATE,CHAR,ASHLAR,SHALE=range(len(STOCK),len(MAT))


def studio():
    m=Fit()
    m.mesh.materials=MAT
    return m


def at(m,axis,z=0):
    return m.moved(axis.x,axis.y,z,axis.angle)


def runs(path):
    """Retain direction at clipped opening ends, including interior rings."""
    if path.geom_type=='LineString':
        pts=path.coords
        for (x,y),(u,v) in zip(pts,pts[1:]):
            length=math.hypot(u-x,v-y)
            if length>.003:
                yield Axis((x+u)*.5,(y+v)*.5,math.degrees(math.atan2(v-y,u-x))),length
    elif path.geom_type in ('MultiLineString','GeometryCollection'):
        for a in path.geoms:
            yield from runs(a)


def plate(m,shape,low,high,top,sides=None,bottom=None,solid=False):
    """Seal both faces and every return, including slots and inner courtyards."""
    if high<=low:
        raise ValueError((high,low))
    def field(coat,z,down):
        for a in surface:
            m.face([(x,y,z)for x,y in (a[::-1]if down else a)],coat,solid)
    surface=triangulate(shape)
    field(top,high,False)
    field(top if bottom is None else bottom,low,True)
    for pose,length in edges(shape):
        a=pose.xy(-length*.5,0.)
        b=pose.xy(length*.5,0.)
        m.face([(*a,low),(*b,low),(*b,high),(*a,high)],top if sides is None else sides,solid)


def inlay(m,g,z,coat):
    for a in triangulate(g):
        m.face([(x,y,z) for x,y in a],coat)


def bands(m,outline,z,lines):
    inner=outline
    depth=0.
    for stop,coat in lines:
        if stop<=depth:raise ValueError(stop)
        mid=contour(outline,-stop)
        if coat is not None:
            inlay(m,clean(inner.difference(mid)),z,coat)
        inner=mid
        depth=stop
    return inner


def tube(m,a,b,width,slot):
    m.beam(a,b,width,slot,n=8)


def outline(m,g,z,slot,thick):
    for a,length in edges(g):
        p=at(m,a,z)
        p.box(0,0,0,length,thick,thick,slot)


def mark(m,lateral,above,length,width,coat):
    x0,x1=-length*.5,length*.5
    y0,y1=lateral-width*.5,lateral+width*.5
    m.face(((x0,y0,above),(x1,y0,above),(x1,y1,above),(x0,y1,above)),coat)

