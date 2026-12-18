"""Shared metalwork profiles and solid fall protection, modelled in metres."""
from __future__ import annotations

import math


def guard(p,x,y0,y1,z0,z1=None,*,timber=False,shield=False):
    """Handrail along Y. The invisible proxy fills all the baluster openings."""
    z1=z0 if z1 is None else z1
    span=abs(y1-y0)
    n=math.ceil(span/1.43)
    for j in range(n+1):
        y=y0+(y1-y0)*j/n
        z=z0+(z1-z0)*j/n
        p.box(x,y,z+.518,.072,.094,1.078,p.bronze,cut=.017)
        p.box(x,y,z+.065,.137,.203,.143,p.brass,cut=.032)
        p.box(x,y,z+.964,.101,.119,.085,p.brass)
    for h,w,m in ((.153,.057,p.bronze),(.837,.036,p.brass),(1.067,.082,p.wood if timber else p.bronze)):
        p.beam((x,y0,z0+h),(x,y1,z1+h),w,m,n=10)
    if shield:
        p.face([(x,y0,z0+.15),(x,y1,z1+.15),(x,y1,z1+.84),(x,y0,z0+.84)],p.glass)
    else:
        for h in (.36,.595):
            p.beam((x,y0,z0+h),(x,y1,z1+h),.024,p.steel,n=6)
    p.beam((x,y0,z0+.497),(x,y1,z1+.497),.101,-1,depth=1.119,solid=True)


def pier(p,h,scale=1.,solid=True):
    w=.495*scale
    p.taper(.0,.0,-.142,w+.28,w+.28,.124,
            [(.0,.0),(.201,.0),(.23,.028),(.288,.028),(.369,.092),(.72,.092),(.778,.111)],
            p.bronze,False,4)
    p.box(0.,0.,.368,w+.146,w+.146,.041,p.brass,cut=.062,segments=3)
    p.taper(.0,.0,.53,w,w,.116,[(.0,.0),(.54,.0),(h-1.13,.048),(h-.67,.048)],
            p.hull,False,4)
    p.box(0.,0.,h*.5-.08,w,w,h+.157,-1,solid)
    for k in range(4):
        q=p.moved(yaw=k*90)
        q.beam((0.,-w*.5,.828),(0.,-w*.5+.046,h-.602),.162,p.graphite,.047)
        q.beam((0.,-w*.5-.026,.902),(0.,-w*.5+.019,h-.717),.032,p.brass,.018)
        q.box(.0,-w*.5-.036,1.44,.05,.029,.614,p.warm)
    p.box(.0,.0,h-.254,w+.056,w+.056,.386,p.bronze,cut=.094,segments=4)
    p.box(.0,.0,h-.339,w+.072,w+.072,.048,p.brass,cut=.102,segments=4)
    p.box(.0,.0,h-.052,w+.277,w+.277,.146,p.graphite,cut=.121,segments=4)


def lamp(p,x,y,z,drop=.0,scale=1.):
    w=.189*scale
    if drop:
        p.drum(x,y,z-drop*.5,.025,.025,drop,p.bronze,10)
    z-=drop
    p.drum(x,y,z-.026,w*1.32,w*1.32,.116,p.bronze,16)
    p.drum(x,y,z-1.39*w,w,w,w*2.31,p.lit,16)
    for k in range(6):
        t=k*math.pi/3.
        p.drum(x+w*math.cos(t),y+w*math.sin(t),z-1.36*w,.017,.017,w*2.6,p.brass,6)
    p.drum(x,y,z-w*2.63,w*1.09,w*1.09,.048,p.brass,16)
    p.drum(x,y,z-w*2.74,w*.72,w*.72,.042,p.white,12)


def sunburst(q,r,emboss=.0,rays=20):
    q.ring(0.,0.,emboss,r*.693,r*.693,r*.039,r*.093,q.brass,40)
    q.ring(0.,0.,emboss,r*.461,r*.461,r*.021,r*.098,q.warm,40)
    q.drum(0.,0.,emboss+.015,r*.376,r*.376,r*.115,q.bronze,40)
    q.drum(0.,0.,emboss+.074,r*.324,r*.324,r*.03,q.lit,40)
    for k in range(rays):
        t=k*math.tau/rays
        a,b=math.cos(t),math.sin(t)
        length=r*(1. if k%2==0 else .86)
        q.face([(u*a-v*b,u*b+v*a,emboss+.017) for u,v in
                ((r*.74,-r*.044),(length,0.),(r*.74,r*.044))],q.brass)

