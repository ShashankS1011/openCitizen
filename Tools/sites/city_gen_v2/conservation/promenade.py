"""Two delicate rain galleries fitted to the old harbour arches.

The apertures over all sixteen shop crossings stay open. The shorter
glazed sections are at the two ends of each bay, held by existing ribs.
Clear glass is a different mesh from opaque railings and lamps.
"""
from __future__ import annotations

import math
from random import Random

from ..market_arcade import BAYS, FOOT, SPRING
from ..guesthouse.layout import at
from . import quay
from .detail import TILE, LIME, AGED, SHELL
from .detail import lamp, pendant
from .planting import leaf


def entrances():
    start=at(quay.FRAME,(.0,25.,.0))
    return [(*start,quay.FRAME[-1]),(*start,quay.FRAME[-1]+180.)]


def garland(m,x,y,side,seed):
    rnd=Random(seed)
    # Creeper on wire strands, attached to the rain gutters. The
    # trailing tips never descend onto the projecting enamel signs.
    for j in range(7):
        u=x-.719+j*.231
        h=rnd.uniform(.299,.799)
        last=(u,y,3.978)
        m.beam((u,y,4.182),last,.016,m.bronze,n=5)
        for k in range(8):
            t=k/7.
            a=2.117*k+u
            x1=u+.036*math.cos(a)+t*.096
            y1=y+.051*math.sin(a)+side*.046
            point=(x1,y1,3.983-h*t)
            m.beam(last,point,.012,m.sage,n=5)
            for s in (-1.,1.):
                b=a+s*1.124
                tip=(x1+.166*math.cos(b),y1+.139*math.sin(b),point[2]-.18)
                leaf(m,point,tip,rnd.uniform(.043,.081),b+1.57,m.leaf if k%4 else m.sage)
            last=point


def crown(m,x,idx):
    # Open floral fan sits over the existing two-way signs. All sight
    # lines through the spring of each arch remain unchanged.
    for sign in (-1.,1.):
        y=sign*FOOT
        m.box(x,y,2.13,.342,.294,2.913,m.wood,cut=.066)
        for k in (-1.,1.):
            m.box(x+.178*k,y,2.091,.047,.297,2.748,m.brass,cut=.019)
            m.box(x+.182*k,y-sign*.07,1.976,.057,.048,1.046,m.warm)
        for z,r in ((.681,.213),(.752,.191),(2.687,.191),(3.103,.196),(3.433,.206)):
            m.box(x,y,z,2*r,2*r,.057,m.bronze,cut=.05)
        # Curved braces split at the head of the post.
        for d in (-1.,1.):
            last=(x+d*.052,y,2.994)
            for j in range(1,9):
                t=j*.5*math.pi/8.
                point=x+d*1.719*(1.-math.cos(t)),y,2.994+1.171*math.sin(t)
                m.beam(last,point,.079,m.brass,n=6)
                last=point
            if (x!=BAYS[0] or d>0) and (x!=BAYS[-1] or d<0):
                m.box(x+d*1.386,y,4.046,2.415,.296,.174,m.bronze,cut=.068)
                m.box(x+d*1.386,y-sign*.139,4.024,2.212,.053,.042,m.warm)
                if d==sign or idx in (0,4):
                    garland(m,x+d*1.367,y,sign,idx*317+int(d))
        m.box(x,y,3.954,.447,.587,.219,m.bronze,cut=.087)
    for sign in (-1.,1.):
        for i in range(8):
            y=.224+.186*i
            m.beam((x,.066*sign,5.114),(x,y*sign,6.201-.194*y),.037,m.bronze,n=6)
        m.beam((x,.031*sign,5.104),(x,1.831*sign,5.714),.093,m.brass,depth=.078)
        m.beam((x,1.836*sign,5.719),(x,2.211*sign,5.763),.063,m.brass)
    q=m.section(x,.0,5.834)
    q.drum(.0,.0,.0,.433,.433,.173,m.cobalt,n=32)
    for sign in (-1.,1.):
        q.ring(.0,.0,.103*sign,.399,.399,.024,.028,m.brass,32)
        q.drum(.0,.0,.113*sign,.212,.212,.038,m.warm,n=20)


def greenhouse(m):
    for i,x in enumerate(BAYS):
        crown(m,x,i)
    for idx,(x,end) in enumerate(zip(BAYS,BAYS[1:])):
        for q,direction in ((x,1.),(end,-1.)):
            def profile(index,yaw):
                return (q+direction*(index*.922+.216),3.527*math.sin(yaw),SPRING+2.248*math.cos(yaw))
            for i in range(7):
                for k in range(8):
                    angle=(k-4)*math.pi/15.
                    nxt=angle+math.pi/15.
                    a=profile(i,angle)
                    b=profile(i+1,angle)
                    c=profile(i+1,nxt)
                    d=profile(i,nxt)
                    m.face((a,b,c,d) if direction>0 else (a,d,c,b),m.glass)
                    if i%2 or not i:
                        m.beam(a,d,.076,m.bronze if i<6 else m.brass,depth=.117)
                    if k%2==0:
                        m.beam(a,b,.065,m.bronze,depth=.096)
                    if i==6:
                        m.beam(b,c,.156,m.brass,depth=.139)
                    if k==7:
                        m.beam(c,d,.065,m.bronze,depth=.096)
            for side in (-1.,1.):
                p=profile(7,side*4*math.pi/15.)
                m.beam(p,(p[0],side*2.891,5.392),.083,m.bronze)
                m.beam((p[0],side*1.75,6.021),(p[0],side*2.891,5.392),.057,m.brass)
            pendant(m,q+direction*2.993,.0,4.442,6.483,.667)
        # Alternating stone panels mark the two sides of the aisle,
        # interrupted by wide thresholds directly opposite each shop.
        for side in (-1.,1.):
            for origin,direction in ((x,1.),(end,-1.)):
                for j in range(8):
                    u=origin+direction*(.674+j*.838)
                    v=side*2.999
                    m.box(u,v,.106,.82,.617,.009,TILE if j%3 else LIME)
                    m.box(u,v,.114,.807,.081,.009,m.brass)
                    if j%3==0:
                        m.box(u,v,.121,.351,.049,.007,m.cobalt)
                m.box(origin+direction*3.566,side*2.582,.108,6.517,.053,.013,m.bronze)
                m.box(origin+direction*3.566,side*2.522,.108,6.517,.017,.013,AGED)


def lighting():
    for x,y in zip(BAYS,BAYS[1:]):
        for u in (x+2.993,y-2.993):
            yield lamp((u,.0,4.183),(u,.0,.392),(.53,.531),3800,5.454,SHELL)

