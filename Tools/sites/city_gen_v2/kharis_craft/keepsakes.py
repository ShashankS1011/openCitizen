"""Personal objects on the clear parts of an existing sideboard.

The two raised inserts on arch_credenza_low are left clear. The furniture
transform already includes rug height and calibration. These pieces inherit
that transform, have no collision and never occupy a seat or service point.
"""
from __future__ import annotations

from functools import partial
from math import pi,sin,cos
from random import Random

from .craft import CHAR,WOOD,KILIM,WOOL,IVORY,SLATE,SACK,prism,pot,crest,rivet
from ..waterfront_mesh import oval

TOP=.805


def turned(p,x,y,z,r,h,mat,trim):
    # A rolled ceramic lip. The dark inner floor sits below the rim.
    q=p.moved(x,y,z)
    profile=[(.0,.62),(.021,.68),(.069,.68),(.092,.662),(.248,.83),
             (.61,1.),(.903,.988),(.939,1.012),(.986,1.01),(1.,.976),(.995,.905),
             (.729,.871),(.441,.77)]
    q.loft([oval(.0,.0,t*h,r*v,r*v,16)for t,v in profile],mat,caps=False)
    q.drum(.0,.0,.447*h,r*.774,r*.774,h*.028,p.tire,16)
    for v,t in ((.082,.683),(.737,1.014)):
        q.ring(.0,.0,v*h,t*r,t*r,r*.083,.047*h,trim,16)


def tray(q,x,y,z,rx,ry,mat):
    u=q.moved(x,y,z)
    u.drum(.0,.0,.004,rx*.779,ry*.77,.009,mat,20)
    u.loft([oval(.0,.0,h,rx*v,ry*v,24)for h,v in (
        (.002,.711),(.01,.891),(.016,.991),(.022,1.),(.022,.926),(.014,.856),(.009,.703))],
        mat,caps=False)
    u.drum(.0,.0,.01,rx*.711,ry*.717,.002,mat,24)


def manuscript(q,x,y,z,angle,tint,w,d,h):
    p=q.moved(x,y,z,yaw=angle)
    for s in (.003,h-.003):
        p.box(.0,.0,s,w,d,.006,tint,cut=.006)
    p.box(.001,.0,h*.5,w-.016,d-.014,h-.009,p.linen)
    p.box(-w*.5+.004,.0,h*.5,.008,d,h,tint,cut=.003)
    p.rim(.003,.001,h,w-.029,d-.031,.002,.006,.001,p.bronze,3)
    p.box(.014,.026,h,w*.361,d*.082,.0018,p.bronze)


def teapot(q,x,y,z,angle,mat):
    p=q.moved(x,y,z,yaw=angle)
    p.loft([oval(.0,.0,v,r,r,22)for v,r in (
        (.0,.048),(.006,.055),(.012,.052),(.025,.071),(.054,.083),(.087,.078),
        (.113,.067),(.126,.051),(.132,.051),(.137,.053),(.14,.041))],mat)
    for mid,r,h in ((.018,.06,.004),(.119,.062,.006),(.14,.055,.006),(.149,.039,.013)):
        p.drum(.0,.0,mid,r,r,h,p.bronze,22)
    p.drum(.0,.0,.163,.011,.011,.019,CHAR,10)
    p.drum(.0,.0,.174,.017,.017,.006,p.bronze,14)
    # The spout loft narrows towards an open lip. Cast handle with a
    # dark wood grip, each joint sunk into the body.
    spout=[(.049,.048,.028),(.092,.058,.023),(.111,.093,.018),(.124,.118,.013),
           (.145,.124,.014),(.149,.128,.014),(.149,.128,.008),(.145,.122,.008)]
    p.loft([oval(x,.0,h,r,r,12)for x,h,r in spout],mat,caps=False)
    p.drum(.145,.0,.122,.009,.009,.002,CHAR,12)
    curve=[(-.042-.067*cos(pi*(u/16.-.5)),.0,.081+.049*sin(pi*(u/16.-.5)))for u in range(17)]
    for j,(a,b)in enumerate(zip(curve,curve[1:])):
        p.beam(a,b,.015,CHAR if 3<=j<13 else p.bronze,n=8)


def leaf(p,at,length,width,bearing,angle,tone):
    """Bent lanceolate blade with a rolled central vein."""
    q=p.moved(*at,yaw=bearing)
    top=q.pt
    for side in (-1.,1.):
        last=None
        for i in range(6):
            t=i/5.
            span=length*cos(angle)*t
            z=length*sin(angle)*t+length*.22*sin(pi*t)
            # Start at the stem with just enough width for a folded edge.
            w=width*(.013+.98*sin(pi*t))
            lead=(span,.0,z)
            edge=(span,side*w,z-.246*w)
            if last:
                a,b=last
                quad=[a,b,edge,lead]
                q.face(quad if side<0 else quad[::-1],tone)
                q.face(quad[::-1] if side<0 else quad,tone)
            last=lead,edge


def aloe(p,x,y,z,rad,seed,pot_mat):
    rng=Random(seed)
    h=rad*1.411
    pot(p,x,y,z,rad,h,pot_mat,p.bronze,edges=16,neck=.792)
    for j in range(29):
        t=j/29.
        leaf(p,(x,y,z+h*.91),rad*(1.31+1.18*t)*rng.uniform(.89,1.03),
             rad*rng.uniform(.134,.28),j*137.53,
             .239+t*1.368,p.leaf if j%3 else p.sage)


def envelope(p,x,y,z,a):
    t=p.moved(x,y,z,yaw=a)
    t.box(.0,.0,.002,.171,.109,.004,p.linen)
    prism(t,[(-.085,.053),(.085,.053),(.0,-.014)],.005,.002,p.plaster)
    rivet(t,.0,-.016,.008,.018,p.red)


def keepsake(p,x,y,z,a):
    u=p.moved(x,y,z,yaw=a)
    # A folding frame with a tiny hammered landscape.
    u.box(.0,.0,.013,.178,.087,.026,WOOD,cut=.008)
    u.box(.0,.0,.101,.184,.026,.158,p.bronze,cut=.013)
    q=u.elevation(.0,-.015,.1)
    q.box(.0,.0,.0,.161,.129,.006,p.sand)
    q.drum(.036,.026,.005,.025,.025,.006,p.red,n=18)
    for i in range(6):
        h=.027+.053*(i%3)*.51
        x=(i-2.5)*.027
        q.box(x,-.063+h*.5,.005,.026,h,.006,CHAR if i%2 else p.hull)
        q.box(x,-.068+h*.6,.009,.011,.015,.004,p.linen)
    q.box(.0,-.046,.011,.156,.033,.004,p.cobalt)
    u.beam((.0,.006,.131),(.0,.081,.0),.009,p.bronze)
    u.box(.0,.081,.006,.113,.013,.012,WOOD)


def home(p):
    u=p.moved(z=TOP)
    manuscript(u,-.211,-.041,.0,-5.,p.wine,.218,.262,.04)
    manuscript(u,-.21,-.043,.04,2.,p.cobalt,.213,.261,.031)
    envelope(u,-.211,-.043,.071,13.)
    keepsake(u,.208,.119,.0,-13.)
    tray(u,.167,-.083,.0,.132,.071,p.bronze)
    for i in range(6):
        u.drum(.145+.04*sin(i*3),-.087+.017*cos(i*5),.014+.004*i,
               .018,.018,.004,p.brass if i%2 else p.wood,12)
    turned(u,-.886,.012,.0,.069,.181,IVORY,p.blue)
    # A reed pen and its brush ferrule seated in the cup.
    for j in range(4):
        u.beam((-.886,.0,.108),(-.973+.054*j,.039*sin(j*5),.28+.063*sin(j)),.011,
               WOOD if j%2 else p.bronze,n=6)
    aloe(u,.932,.023,.0,.079,67,p.cobalt)


def tea(p):
    u=p.moved(z=TOP)
    tray(u,.0,.0,.0,.325,.193,p.bronze)
    teapot(u,.011,.038,.011,-28.,p.cobalt)
    for x in (-.156,.147):
        turned(u,x,-.064,.011,.044,.051,IVORY,p.blue)
    for i in range(3):
        tray(u,-.898,.043,.018*i,.096,.099,p.wall if i!=1 else p.blue)
    pot(u,.94,.048,.0,.073,.224,p.stone,WOOD,edges=16)
    u.drum(.94,.048,.233,.062,.062,.019,WOOD,16)
    u.drum(.94,.048,.25,.023,.023,.022,p.bronze,12)


def pantry(p):
    u=p.moved(z=TOP)
    tray(u,-.097,-.021,.0,.211,.16,WOOD)
    rng=Random(704)
    colors=(p.sage,p.hull,p.orange,p.sand)
    # Six unequal stone fruit nestle against the inner lip of the bowl.
    for i,(x,y,r,h)in enumerate(((-.163,-.063,.041,.0),(-.077,-.07,.044,.0),
                                (.011,-.047,.047,.0),(-.046,.041,.042,.0),
                                (-.141,.036,.048,.0),(-.121,-.044,.039,.075))):
        v=u.moved(x,y,.011+h,yaw=i*56.103)
        v.loft([oval(.0,.0,r*z,r*w,.93*r*w,14)for z,w in (
            (.0,.46),(.24,.773),(.68,.984),(1.319,.941),(1.61,.81),(1.86,.341),(1.77,.086))],
               colors[i%len(colors)])
        v.beam((.0,.0,1.63*r),(.0,.013,2.13*r),.007,CHAR,n=5)
        leaf(v,(.0,.007,1.95*r),.039,.009,rng.uniform(.0,360.),.123,p.leaf)
    pot(u,.281,.029,.0,.113,.231,p.hull,p.stone,edges=14)
    u.drum(.281,.029,.238,.079,.079,.017,CHAR,16)
    pot(u,-.907,-.011,.0,.091,.161,p.stone,WOOD,edges=15)
    turned(u,.937,-.03,.0,.084,.153,p.sage,p.stone)


def linens(p):
    u=p.moved(z=TOP)
    for i in range(4):
        q=u.moved(-.146+.008*sin(i),.0,.047*i,yaw=-6.+i*3.371)
        tint=(KILIM,WOOL,p.linen,SLATE)[i]
        q.box(.0,.0,.023,.352,.302,.046,tint,cut=.021,segments=5)
        q.box(.0,-.15,.021,.314,.009,.009,IVORY)
        for j in range(15):
            q.box((j-7)*.02,-.154,.012,.007,.009,.021,WOOL)
    keepsake(u,.193,.072,.0,7.)
    envelope(u,.211,-.075,.0,-18.)
    aloe(u,-.899,.029,.0,.069,122,p.sand)
    turned(u,.924,.081,.0,.076,.147,p.cobalt,p.bronze)


PIECES={"souvenirs":home,"carafe":tea,"fruit":pantry,"linens":linens}


def pieces():
    yield from PIECES.items()
