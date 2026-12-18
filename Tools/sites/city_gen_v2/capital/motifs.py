"""Coloured navigation lights, handrails and the fluted brass ornament."""
from __future__ import annotations

import math


def sign(p,title,w,height=.72,back=None,lit=None):
    """Face -Y. Set signs just behind the door plane, at least 2.75 m up."""
    if back is None:
        back=p.cobalt
    delta=max(.018,min(.076,height*.075))
    q=p.elevation()
    q.box(.0,.0,.0,w,height,.14,p.bronze,cut=height*.214,segments=4)
    q.box(.0,.0,.082,w-delta,height-delta,.054,back,cut=height*.189,segments=4)
    q.rim(.0,.0,.112,w-2.*delta,height-2.*delta,delta*.196,height*.148,.007,p.brass,3)
    p.text(title,.0,-.124,.0,w-4.26*delta,height*.566,lit if lit is not None else p.white)


def balustrade(p,a,b,light=False,h=1.103,steps=False,industrial=False):
    """Square footplate and bright rounded top, with a continuous solid waist."""
    rough=p.graphite if industrial else p.steel
    top=p.orange if industrial else p.brass
    def run(z,w,mat,depth,n=4,solid=False):
        p.beam((a[0],a[1],a[2]+z),(b[0],b[1],b[2]+z),w,mat,depth,solid,n)
    if not steps:
        run(.094,.166,rough,.184,solid=True)
    run(h,.089,top,.089,8,True)
    run(h-.082,.089,rough,.069,solid=True)
    run(.551,.069,p.slate,.065,solid=True)
    if light:
        run(h-.129,.068,p.warm,.023)
    if not industrial:
        run(.273,.035,rough,.041)
        run(.813,.03,rough,.041)
    n=math.ceil(math.dist(a,b)/(3.9 if industrial else 2.717))
    for i in range(n+1):
        x,y,z=[s+(t-s)*i/n for s,t in zip(a,b)]
        p.box(x,y,z+h*.482,.087,.087,h,rough,True)
        if not industrial:
            p.box(x,y,z+.194,.132,.132,.316,p.bronze,cut=.017)
            p.box(x,y,z+.399,.111,.111,.021,p.brass)


def light(p,x,y,z,span=2.36,blue=False):
    p.box(x,y,z,span,.271,.111,p.trim,cut=.071)
    p.box(x,y,z-.063,span-.12,.202,.036,p.white if blue else p.warm,cut=.06)


def navigation(p,label,radius=1.,blue=False):
    """Enamel disc with open compass and cardinal-point glints."""
    r=radius
    q=p.elevation()
    q.drum(.0,.0,.0,r,r,.184,p.bronze,48)
    q.drum(.0,.0,.101,.927*r,.927*r,.041,p.indigo,48)
    q.ring(.0,.0,.127,.899*r,.899*r,.036*r,.021,p.brass,48)
    q.ring(.0,.0,.127,.774*r,.774*r,.013*r,.024,p.cyan if blue else p.warm,48)
    for j in range(28):
        a=j*math.tau/28.
        s,c=math.sin(a)*r,math.cos(a)*r
        q.beam((s*(.67 if j%7 else .563),c*(.67 if j%7 else .563),.162),
               (s*.753,c*.753,.162),r*(.041 if j%7 else .083),p.steel,.027)
    p.text(label,.0,-.156,.0,r*1.069,r*.646,p.cyan if blue else p.white)


def arrow(p,x,y,z,right=True,slot=None):
    side=1. if right else -1.
    tint=p.warm if slot is None else slot
    p.box(x,y,z,.717,.038,.053,tint)
    for i in (-1.,1.):
        p.beam((x+.126*side,y,z+i*.164),(x+.347*side,y,z),.055,tint)


def corner(p,x,y,lo,hi,wide=1.,heavy=False):
    """Tapered fluted pier column. Lantern and double collar at its top."""
    height=hi-lo
    w=wide
    q=p.moved(x,y,lo)
    q.taper(.0,.0,.0,w,w,.181*w,[(.0,.01),(.23,.0),(.33,.094*w),(.942,.094*w),(.994,.128*w),
            (height-1.052,.128*w),(height-.718,.009),(height,.009)],p.graphite if heavy else p.wall,True,3)
    q.box(.0,.0,.358,w*.863,w*.863,.122,p.steel,cut=.143*w)
    q.box(.0,.0,.968,w*.804,w*.804,.082,p.brass,cut=.094*w)
    q.box(.0,.0,height-.739,w,w,.155,p.steel,cut=.096*w)
    q.box(.0,.0,height-.594,w,w,.059,p.warm,cut=.096*w)
    for side in (-1.,1.):
        q.box(.0,side*.373*w,height*.5,.482*w,.055,height-2.181,p.slate,cut=.012)
        q.box(.0,side*.403*w,height*.5,.056*w,.022,height-2.367,p.brass)
        q.box(side*.371*w,.0,height*.5,.075,.33*w,height-2.164,p.steel,cut=.031)
        q.box(side*.414*w,.0,height*.5,.026,.069*w,height-2.273,p.warm)


def pile(p,x,y,r,depth,heavy=False):
    """Conical concrete caisson driven below the harbour bed."""
    q=p.moved(x,y,.0)
    q.drum(.0,.0,-depth*.5,r,r,depth,p.slate if heavy else p.stone,12,True)
    q.drum(.0,.0,-1.113,1.255*r,1.255*r,.946,p.graphite,12)
    q.drum(.0,.0,-1.413,1.273*r,1.273*r,.256,p.steel,12)
    q.drum(.0,.0,-2.099,1.051*r,1.051*r,.23,p.orange,12)

