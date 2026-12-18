"""The 27-riser ascent and 25 m clear span over the Capitol carriageway."""
from __future__ import annotations

import math

from .datum import DEPTH, END, FLIGHTS, GALLERY, HALF_WIDTH as W, LANDING, RISERS, STAIR_RUN, STREET, TREAD
from .metalwork import guard, lamp, pier


Z=GALLERY-STREET


def flight(p,base,z):
    for j in range(RISERS):
        y=-base-DEPTH*(j+.5)
        h=z+TREAD*(j+1)
        p.box(.0,y,h*.5-.086,2*W,DEPTH,h+.172,p.stone,True)
        # Recessed toe lights outside the two busy walking lines.
        p.box(.0,y+DEPTH*.5+.004,h-.046,2*W+.021,.041,.041,p.bronze)
        p.box(.0,y+DEPTH*.5+.006,h-.022,2*W+.02,.021,.009,p.brass)
        for side in (-1.,1.):
            for x,span in ((W-.722,.834),(.485,.47)):
                p.box(side*x,y+DEPTH*.5+.021,h-.082,span,.028,.033,p.lit)
    end=base+RISERS*DEPTH
    rise=RISERS*TREAD
    for side in (-1.,1.):
        x=side*W
        p.beam((x,-base,z+.07),(x,-end,z+rise+.07),.335,p.hull,depth=.332)
        p.beam((x,-base,z+.224),(x,-end,z+rise+.224),.363,p.brass,depth=.053)
        guard(p,x,-base,-end,z+.157,z+rise+.157,timber=True)
        # Recessed bronze frieze on the long cheek walls.
        if z>.0:
            u=p.moved(x=side*(W+.022),y=-.5*(base+end),yaw=side*90.)
            u.elevation().box(0.,z*.5,.0,end-base-.2,z-.18,.086,p.bronze,cut=.116)
            for i in range(15):
                u.box((i-7)*.185,-.068,z*.5,.107,.103,z-.302,u.hull,cut=.024)
            u.box(0.,-.129,.197,end-base-.324,.049,.044,p.brass)
    return end,z+rise


def land(p,start,z):
    mid=-start-LANDING*.5
    p.box(.0,mid,z*.5-.086,2*W,LANDING,z+.172,p.stone,True)
    for side in (-1.,1.):
        x=side*W
        p.box(x,mid,z+.052,.347,LANDING,.336,p.hull)
        p.box(x,mid,z+.216,.369,LANDING,.047,p.brass)
        guard(p,x,-start,-start-LANDING,z+.157,timber=True)
        pier(p.moved(x=side*(W+.372),y=mid),z+1.4,.83)
        lamp(p,side*(W+.372),mid,z+1.841,scale=.847)
    p.box(.0,mid,z+.002,2*W-.512,.041,.005,p.bronze)
    return start+LANDING


def truss(p):
    """Paired cantilevers and the arched tie above the parapet."""
    a,b=STAIR_RUN,END
    d=b-a
    def arch(index):
        t=index/40.
        return (.0,-a-t*d,Z+.138+4.68*4.*t*(1.-t))
    pts=[arch(i) for i in range(41)]
    for i,(u,v) in enumerate(zip(pts[:-1],pts[1:])):
        p.beam(u,v,.411,p.hull,.526)
        p.beam((.212,u[1],u[2]),(.212,v[1],v[2]),.043,p.brass,.136)
        p.beam((-.212,u[1],u[2]),(-.212,v[1],v[2]),.043,p.brass,.136)
        p.beam((0.,u[1],u[2]+.269),(0.,v[1],v[2]+.269),.132,p.blue,.086)
        p.beam((0.,u[1],u[2]-.266),(0.,v[1],v[2]-.266),.116,p.lit,.034)
        if 3<=i<=37 and i%2==1:
            p.beam((.0,u[1],Z-.195),u,.073,p.bronze,n=8)
            for level in (Z+.41,u[2]-.41):
                p.drum(.0,u[1],level,.077,.077,.225,p.brass,10)
    p.box(.0,-(a+b)*.5,Z-.234,.517,d+.06,.818,p.hull)
    p.box(.0,-(a+b)*.5,Z-.41,.543,d+.046,.194,p.bronze)
    p.box(.0,-(a+b)*.5,Z-.586,.554,d+.024,.052,p.lit)
    for j in range(16):
        y=-a-(j+.5)*d/16.
        p.box(0.,y,Z-.186,.526,1.423,.222,p.graphite,cut=.043)
        p.box(0.,y,Z-.189,.556,.871,.042,p.brass)
    guard(p,.0,-a,-b,Z+.157,timber=True,shield=True)


def deck(p):
    a,b=STAIR_RUN,END
    d=b-a
    p.box(.0,-(a+b)*.5,Z-.252,2*W,d,.504,p.stone,True)
    # Underdeck beams are above even the taller truck envelopes.
    for j in range(11):
        y=-a-(j+.5)*d/11.
        p.box(.0,y,Z-.512,2*W,.314,.266,p.slate)
        p.box(.0,y,Z-.619,2*W+.156,.374,.064,p.bronze)
        for side in (-1.,1.):
            p.box(side*2.554,y,Z-.671,1.513,.184,.079,p.white)
    for side in (-1.,1.):
        truss(p.moved(x=side*W))
        for x,w,mat in ((.144,.03,p.brass),(2.962,.108,p.bronze),(3.205,.046,p.brass),(3.579,.317,p.wood)):
            p.box(side*x,-a-.5*d,Z+.004,w,d,.009,mat)
        for j in range(11):
            y=-a-(j+.5)*d/11.
            p.box(side*1.428,y,Z+.003,2.659,.026,.008,p.steel)
        # Deep foundation piers just beyond the curb. Distance from underside
        # to tarmac is checked by the route survey over the full lane width.
        for y in (-a-.34,-b+.62):
            q=p.moved(x=side*(W-.376),y=y,z=-1.56)
            pier(q,Z+1.046,2.18)
            q.box(0.,0.,Z+.791,1.387,2.241,.413,p.bronze,cut=.191)
    # Two swept bows brace the trusses at their crowns. The narrow skylights
    # only cover the structural ties, keeping the central view of the dial.
    for group in (-1.,1.):
        y=-a-d*(.5+.175*group)
        for side in (-1.,1.):
            for k in range(1,4):
                x=side*(W-k*.318)
                p.beam((x,y,Z+4.391+.313*k),(x,y+group*1.039,Z+3.943+.419*k),.096,p.brass)
            q=p.moved(x=side*W,y=y)
            q.beam((.0,.0,Z+4.391),(-side*1.317,.0,Z+5.684),.246,p.hull,.351)
            q.beam((-side*1.317,.0,Z+5.684),(-side*W,.0,Z+5.684),.246,p.hull,.351)
            q.beam((.0,group*1.039,Z+3.943),(-side*1.317,group*1.039,Z+5.684),.213,p.hull,.258)
            q.beam((-side*1.317,group*1.039,Z+5.684),(-side*W,group*1.039,Z+5.684),.213,p.hull,.258)
        mid=y+group*.521
        p.face([(-W+1.26,mid-.49,Z+5.692),(W-1.26,mid-.49,Z+5.692),
                (W-1.26,mid+.49,Z+5.692),(-W+1.26,mid+.49,Z+5.692)],p.glass)
        for x in (-2.227,2.227):
            p.beam((x,mid-.59,Z+5.676),(x,mid+.59,Z+5.676),.097,p.bronze)
            lamp(p,x,mid,Z+5.626,.387,1.27)


def build(p):
    start=z=.0
    for i in range(FLIGHTS):
        end,z=flight(p,start,z)
        if i<FLIGHTS-1:
            start=land(p,end,z)
    assert math.isclose(end,STAIR_RUN) and math.isclose(z,Z)
    p.box(0.,-STAIR_RUN+1.102,-.819,2*W-.144,2.314,1.867,p.bronze,True,cut=.067)
    deck(p)

