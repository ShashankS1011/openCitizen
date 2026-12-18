"""Small-scale evidence of use. Follow the originally generated book placements."""
from __future__ import annotations

import math
from random import Random

from Tools.sites.city_gen_v2.streets import shelves

from .folio import DESKS
from .forms import face,legend,line,mono,route,washer

SHELVES=(
    *((-13.548,y,1.23,90.,i) for i,y in enumerate((-1.741,1.653,8.067))),
    *((x,11.647,1.23,.0,i+3) for i,x in enumerate((-6.311,-2.873,1.796))),
    *((x,11.63,5.21,.0,i+1) for i,x in enumerate((-11.954,-8.714,5.738,9.162))),
)


class Bindery:
    """Mirror the catalogue and collect only the cases of the books.

    Identical seeds, cabinet and page breaks to the real shelf generator.
    Rear planes, ornaments, solid shapes and existing labels are skipped.
    """
    def __init__(self,m):
        self.part=m
        self.items=[]

    def __getattr__(self,name):
        return getattr(self.part,name)

    def box(self,x,y,z,w,d,h,slot,*args,**kwargs):
        if d in (.252,.243):
            self.items.append((x,y,z,w,d,h,slot))

    def text(self,*args,**kwargs):
        return


def bind(m,row,j):
    x,y,z,w,d,h,slot=row
    edge=w*.5
    if d==.243:
        # The title board on a flat stack is the exposed edge of the paper.
        # Dark spine straps and the two thin endpapers sit to either side.
        q=m.elevation(x,y-d*.5,z)
        for s in (-1.,1.):
            face(q,.0,s*h*.426,.0011,w-.01,.003,m.brass)
            face(q,s*(edge-.013),.0,.0083,.009,h*.84,m.hide)
        return
    # Top cut of a standing volume, inset within its actual cover.
    face(m,x,y+.002,z+.5*h+.001,w-.014,d-.016,m.linen)
    if j%5==1:
        face(m,x+w*.21,y-.015,z+.5*h+.0016,.007,d-.016,m.wine)
    q=m.elevation(x,y-d*.5,z)
    ink=m.indigo if slot in (m.linen,m.slate) else (m.linen if j%3==0 else m.brass)
    # Vellum bands curve very slightly over the board; catch the light
    # over the long shelf without overwriting its original gilt tab.
    base=h*(.102 if j%3==0 else .077)
    face(q,.0,base,.0014,w-.013,.003,ink)
    if j%4==1:
        face(q,.0,base-.012,.0014,w-.013,.003,ink)
    mark=min(.026,w*.25)
    k=q.moved(.0,-.039,.0013)
    if j%5==0:
        k.face([(-mark,.0,.0),(.0,-mark,.0),(mark,.0,.0),(.0,mark,.0)],ink)
        face(k,.0,.0,.0006,.013,.013,slot)
    elif j%5==3:
        face(k,.0,.0,.0,.004,.068,ink)
        for yy in (-.027,.027):
            face(k,.0,yy,.0,.031,.004,ink)
    else:
        face(k,.0,.0,.0,.019,.019,ink)
    # Bound quarter calf on the larger editions. The sides of the
    # original cloth remain visible through the two recessed folds.
    if w>.139:
        for s in (-1.,1.):
            t=s*(edge-.004)
            q.face([(t,-h*.48,.0),(t+.004,-h*.48,.0021),(t+.004,h*.483,.0021),(t,h*.483,.0)],m.hide)
            face(q,t-.003*math.copysign(1.,s),.0,.0017,.003,h*.946,ink)


def cabinet(m,number,slot):
    # A recessed stop at either end of each shelf, shelf address plus
    # shallow receiving rail. Old title, book tabs and uplight stay clear.
    for row in range(5):
        z=.266+.422*row
        q=m.elevation(.0,-.224,z)
        q.box(.0,.0,.0,2.943,.017,.012,m.brass)
        x=-1.219+.999*((row+number)%3)
        q.box(x,.0,.013,.289,.043,.015,m.graphite,cut=.008)
        face(q,x,.0,.021,.19,.012,m.brass)
        for s in (-1.,1.):
            face(q,x+.114*s,.0,.021,.009,.021,m.hull)
    for s in (-1.,1.):
        x=s*1.313
        q=m.elevation(x,-.245,2.376)
        q.box(.0,.0,.006,.251,.153,.027,m.cobalt,cut=.037,segments=2)
        if s<0:
            route(q,.0,.0,.022,f"{slot+1:02d}",.158,.086,m.hull)
        else:
            mono(q,.0,.0,.022,.059,m.brass)
        # Cast brass mat and toe around the oak pilaster.
        q=m.elevation(s*1.484,-.242,.176)
        q.box(.0,.0,.0,.107,.227,.042,m.bronze,cut=.022)
        q.box(.0,.064,.028,.108,.033,.032,m.brass)
        washer(q,.0,-.031,.027,.024)


def work(m):
    # The head, side cheeks and return eccentrics are tied to the
    # stationary casting. The swept volume of the carriage stays clear, including its push bar.
    for s in (-1.,1.):
        c=m.moved(side=s)
        q=c.elevation(1.26,-.347,1.821)
        q.ring(.0,.0,.008,.232,.232,.013,.029,m.graphite,segments=32)
        for j in range(28):
            a=math.radians(j*360/28)
            p=q.moved(.221*math.cos(a),.221*math.sin(a),.025,yaw=math.degrees(a))
            p.box(.0,.0,.0,.044,.029,.018,m.bronze)
            face(p,.0,.0,.01,.016,.018,m.brass)
            if j%7==0:
                # Four cast bridges to the existing dark central boss.
                p.box(-.081,.0,-.004,.124,.023,.032,m.brass)
        c.box(1.26,-.367,1.559,.126,.141,.126,m.graphite,cut=.039)
        c.box(1.26,-.423,1.564,.169,.061,.081,m.brass,cut=.021)
        y=c.elevation(1.26,-.461,1.564)
        y.drum(.0,.0,.0,.039,.039,.016,m.bronze,n=12)
        line(c,[(1.139,-.364,1.995),(.983,-.364,1.879),(.983,-.364,1.23),(1.13,-.362,1.01)],.041,m.brass,n=8)
        for z in (1.224,1.621,1.808):
            c.box(1.063,-.337,z,.205,.08,.044,m.bronze)
            c.box(.982,-.373,z,.057,.049,.06,m.graphite)
        # Long backing rail above the printed sheets. Outside the
        # carriage extremity at |X| .845 m at every point of its stroke.
        c.box(.978,-.159,1.398,.073,.349,.084,m.bronze)
        c.beam((.985,-.144,1.437),(.985,-.144,2.074),.037,m.steel,n=8)
        for z in (1.487,1.546,1.938):
            c.drum(.985,-.144,z,.053,.053,.032,m.brass,n=10)
        q=c.elevation(.699,-.573,.557)
        q.box(.0,.0,.008,1.052,.392,.019,m.cobalt)
        q.rim(.0,.0,.015,1.07,.401,.014,.026,.013,m.brass)
        for k in (-1.,1.):
            washer(q,.46*k,-.144,.029,.019)
        # The engraved dial is attached directly to the shaft in the
        # original yoke. Do not draw over its bearing or pointer.
        q=c.elevation(1.26,-.418,1.821)
        for j in range(16):
            a=math.radians(j*22.5)
            p=q.moved(.112*math.cos(a),.112*math.sin(a),.0,yaw=math.degrees(a))
            face(p,.0,.0,.0,.021,.004,m.linen)
        washer(q,.0,.0,.009,.025)
    q=m.elevation(.0,-.181,2.154)
    for s in (-1.,1.):
        for i in range(3):
            x=s*(.925+.087*i)
            face(q,x,.0,.004,.078,.117-.03*i,m.brass)
    for x in (-.699,.699):
        p=m.elevation(x,-.593,.448)
        legend(p,"BOARD" if x<0 else "LEAVES",.0,.0,.0,.414,.081,m.linen)


def build(m):
    for i,(x,y,z,a,n) in enumerate(SHELVES):
        q=m.moved(x,y,z,a)
        b=Bindery(m)
        shelves.catalogue(b,n)
        if not 62<=len(b.items)<=144:
            raise ValueError(f"Catalogue changed at {i}")
        for j,row in enumerate(b.items):
            bind(q,row,i+j)
        cabinet(q,n,i)
    for j,(x,y,z,a) in enumerate(DESKS):
        q=m.moved(x,y,z,a)
        b=Bindery(m)
        shelves.books(b,.0,.0,1.011,1.046,Random(758))
        for k,row in enumerate(b.items):
            bind(q,row,k)
    work(m.moved(1.837,10.832,5.21))
