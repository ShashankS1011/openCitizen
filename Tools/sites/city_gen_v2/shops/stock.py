"""Counter goods and display pieces. All dimensions in the tenant frame."""
from __future__ import annotations

import math
from random import Random

from Tools.sites.city_gen_v2.homes.forms import fern,plate,rotate
from Tools.sites.city_gen_v2.waterfront_mesh import oval

from .marks import accents
from . import future


def lens(p,x,y,z,angle=.0):
    p=p.moved(x,y,z,angle)
    for side in (-1.,1.):
        p.beam((side*.275,.0,.0),(.0,.0,.52),.037,p.brass)
        p.drum(side*.275,.0,.013,.056,.056,.026,p.tire,10)
    p.beam((.0,.165,.0),(.0,.0,.499),.031,p.steel)
    p.drum(.0,.0,.565,.132,.132,.154,p.slate,14)
    p.elevation(.0,-.128,.551).drum(.0,.0,.0,.119,.119,.076,p.brass,16)
    p.drum(.0,.0,.667,.074,.074,.097,p.graphite,12)
    q=rotate(p,.0,.0,.837,8.).elevation()
    for d,r,h,m in ((-.106,.214,.327,p.hull),(.042,.171,.114,p.slate),
                    (.114,.213,.116,p.brass),(.193,.18,.045,p.cobalt),
                    (.219,.125,.036,p.darkport),(.241,.062,.027,p.blue)):
        q.drum(.0,.0,d,r,r,h,m,16)
    q.ring(.0,.0,.191,.203,.203,.023,.05,p.graphite,18)
    for j in range(3):
        q.ring(.0,.0,-.097-j*.046,.224,.224,.016,.018,p.armour,16)


def disc(p,x,y,z,r,tag,lit=False):
    q=p.elevation(x,y,z)
    q.drum(.0,.0,.0,r,r,.043,p.tire if tag%3 else p.wood,22)
    for k in range(2):
        rr=r*(.886-k*.203)
        q.ring(.0,.0,.023,rr,rr,.007,.008,p.graphite if tag%3 else p.bronze,22)
    q.drum(.0,.0,.031,r*.346,r*.346,.018,[p.orange,p.red,p.fabric,p.blue][tag%4],16)
    q.ring(.0,.0,.042,r*.27,r*.27,.014,.011,p.lit if lit else p.wall,14)
    q.drum(.0,.0,.055,.021,.021,.014,p.tire,10)


def loaf(p,x,y,z,variant):
    r=.146 if variant%2 else .135
    l=.142 if variant%2 else .174
    q=p.moved(x,y,z,yaw=(-1)**variant*9.)
    q.loft([oval(.0,.0,h,r*d,l*d,10)for h,d in
            ((.0,.803),(.049,1.),(.144,.79),(.162,.491))],p.timber if variant!=2 else p.sand)
    for x in (-.059,.0,.059):
        q.beam((x-.024,-.052,.145),(x+.023,.055,.16),.016,p.wall if variant==2 else p.sand)


def vessel(p,x,y,z,h,r,glaze,variant):
    profiles=(
        ((.0,.703),(.126,.736),(.688,1.),(.91,.893),(1.,.956)),
        ((.0,.648),(.128,.69),(.32,1.),(.737,.91),(.891,.61),(1.,.694)),
        ((.0,.44),(.168,.931),(.482,1.),(.887,.52),(1.,.568)),
        ((.0,.538),(.111,.639),(.716,.789),(.931,1.),(1.,.963)),
    )
    profile=profiles[variant%4]
    q=p.moved(x,y,z)
    q.loft([oval(.0,.0,v*h,d*r,d*r,12)for v,d in profile],glaze)
    u=profile[-1][1]*r
    q.drum(.0,.0,h+.003,u*.803,u*.803,.009,p.darkport,12)
    q.ring(.0,.0,h,u,u,r*.136,.019,p.brass,12)


def globe(p,r,h,mat,n=14):
    q=p.moved(z=h)
    q.loft([oval(.0,.0,z*r,a*r,a*r,n) for z,a in
            ((-.958,.291),(-.7,.714),(-.362,.931),(.0,1.),(.362,.931),(.7,.714),(.958,.291))],mat)


def planets(p,angle,s=.0):
    """Physical orrery with offset outriders, an inclined hoop and a pedestal."""
    p=p.moved(yaw=angle)
    p.drum(.0,.0,.084,.225,.225,.168,p.slate,16)
    p.drum(.0,.0,.187,.214,.214,.042,p.brass,16)
    p.drum(.0,.0,.49,.024,.024,.581,p.brass,10)
    globe(p,.151,.78,p.amber if s else p.bronze)
    q=p.elevation(.0,.0,.78)
    q.ring(.0,.0,.0,.412,.412,.026,.054,p.brass,32)
    q.ring(.0,.0,.0,.363,.363,.014,.022,p.steel,28)
    for j,u in enumerate((-.268,.309,.391)):
        h=(.867,.703,.909)[j]
        p.beam((.0,.0,.78),(u,.0,h),.017,p.brass)
        globe(p.moved(u),(.081,.05,.052)[j],h,(p.hull,p.blue,p.red)[j],12)
    a=rotate(p,.0,.0,.78,34.)
    a.ring(.0,.0,.0,.442,.183,.02,.017,p.bronze,28)


def dial(p,r,angle,slot,pressure=False):
    """A circular face in the elevation plane, finely divided at quarter hours."""
    p.drum(.0,.0,.0,r,r,.087,p.graphite,32)
    p.ring(.0,.0,.038,r*.986,r*.986,r*.103,.071,p.brass,32)
    p.drum(.0,.0,.056,.842*r,.842*r,.044,slot,28)
    for j in range(12):
        q=p.moved(yaw=30.*j)
        q.box(.0,.701*r,.089,r*(.047 if j%3 else .095),r*.154,.014,p.darkport)
    p.beam((.0,.0,.101),(r*.59*math.cos(angle),r*.59*math.sin(angle),.101),r*.071,p.red)
    if not pressure:
        p.beam((.0,.0,.119),(-.23*r,.351*r,.119),r*.093,p.tire)
    p.drum(.0,.0,.132,r*.093,r*.093,.046,p.brass,10)


def tea(p,h=1.):
    """A ribbed two-handled brass urn on a trivet."""
    q=p.moved()
    q.drum(.0,.0,.072,.248,.248,.144,p.bronze,16)
    q.drum(.0,.0,.167,.145,.145,.102,p.steel,14)
    q.loft([oval(.0,.0,z*h,r,r,16)for z,r in
            ((.192,.144),(.296,.252),(.781,.232),(.893,.159),(.95,.248))],p.brass)
    for side in (-1.,1.):
        a=(side*.224,.0,.366*h)
        for b in ((side*.383,.0,.416*h),(side*.399,.0,.653*h),(side*.218,.0,.677*h)):
            q.beam(a,b,.041,p.wood,n=7)
            a=b
    for j in (.346,.78,.94):
        r=.248 if j!=.78 else .234
        q.ring(.0,.0,h*j,r+.012,r+.012,.033,.035,p.bronze,16)
    q.drum(.0,.0,.968*h,.214,.214,.044,p.wood,16)
    q.drum(.0,.0,1.031*h,.069,.069,.102,p.brass,12)
    q.box(.0,-.243,.417*h,.061,.154,.046,p.graphite)
    q.drum(.0,-.297,.426*h,.023,.023,.127,p.silver,8)
    q.box(.0,-.293,.485*h,.109,.027,.034,p.red)


def bookrow(p,seed,width,h):
    r=Random(seed)
    x=-width*.5
    while x+.04<width*.5:
        w=min(width*.5-x,r.uniform(.044,.114))
        z=h*r.uniform(.645,.96)
        d=r.uniform(.192,.254)
        m=r.choice((p.wood,p.fabric,p.blue,p.sand,p.wine,p.timber,p.darkport))
        p.box(x+w*.5,.0,z*.5,w-.005,d,z,m)
        if r.randrange(3):
            p.box(x+w*.5,-d*.5,z*.741,w*.82,.009,.014,p.brass)
            p.box(x+w*.5,-d*.5,z*.181,w*.67,.009,.029,p.sand)
        x+=w


def radio(p,s,tag):
    plate(p,.0,.0,.311*s,.906*s,.62*s,.313*s,p.timber if tag%2 else p.slate,.071*s,3)
    plate(p,.0,-.161*s,.312*s,.816*s,.53*s,.035*s,p.graphite,.045*s)
    q=p.elevation(.0,-.183*s,.313*s)
    q.drum(-.15*s,.0,.0,.21*s,.21*s,.044,p.tire,18)
    q.ring(-.15*s,.0,.021,.209*s,.209*s,.022*s,.023,p.steel,18)
    q.drum(-.15*s,.0,.026,.077*s,.077*s,.03,p.bronze,14)
    for j in range(2):
        q.drum((.159+.127*j)*s,-.093*s,.017,.052*s,.052*s,.055,p.brass,10)
    q.box(.203*s,.079*s,.011,.28*s,.081*s,.029,p.darkport)
    q.box(.206*s,.079*s,.029,.197*s,.016*s,.011,p.cyan if tag==2 else p.orange)


def lantern(p,r,style):
    q=p.moved()
    c=(p.bronze,p.fabric,p.wine,p.cobalt)[style%4]
    q.drum(.0,.0,r*.115,.86*r,.86*r,r*.23,p.bronze,14)
    q.drum(.0,.0,r*.734,.105*r,.105*r,r*1.052,p.brass,10)
    q.drum(.0,.0,r*1.353,.412*r,.412*r,r*.584,p.lit,14)
    q.loft([oval(.0,.0,h*r,d*r,d*r,14)for h,d in
            ((1.51,.976),(1.82,.946),(2.764,.53),(2.891,.157))],c)
    q.ring(.0,.0,r*1.546,r,r,.053*r,.026,p.brass,14)


def kite(p,w,h,m):
    corners=[(.0,.0,.5*h),(-w*.5,.0,.107*h),(.0,.0,-h*.5),(w*.5,.0,.107*h)]
    point=(.0,.104,.0)
    for j in range(4):
        p.face((corners[j-1],corners[j],point),m if j%2 else p.wall)
        p.face((point,corners[j],corners[j-1]),p.linen)
    for j in range(2):
        p.beam(corners[j],corners[j+2],.019,p.timber)
    for j in range(3):
        p.beam((.0,.0,-.5*h),(j*.159-.113,.0,-.5*h-.274),.017,m)


def harp(p,s):
    q=p.elevation(.0,.0,.0)
    pts=[(-.394,.0),(.215,.0),(.404,1.05),(.071,.966)]
    pts=[(x*s,z*s,.0)for x,z in pts]
    for j in range(4):
        q.beam(pts[j-1],pts[j],s*.066,p.timber if j else p.brass,depth=.126*s)
    for j in range(7):
        t=(j+1)/8.
        x0=(-.394+.609*t)*s
        x1=(.071+.333*t)*s
        q.beam((x0,.0,.0),(x1,(.966+.084*t)*s,.0),.011,p.brass)
    p.box(.0,.0,.054*s,.917*s,.317*s,.108*s,p.wood,cut=.042)


def sugar(p,x,y,z,size,j):
    q=p.moved(x,y,z)
    for i in range(4):
        q.drum(.0,.0,(i+.5)*size*.43,size,size,size*.41,(p.sand,p.wine,p.wall,p.timber)[(j+i)%4],10)
    q.drum(.0,.0,size*1.831,.608*size,.608*size,size*.227,p.sand,10)


def fabric(p,x,y,h,r,shade):
    q=p.moved(x,y)
    q.drum(.0,.0,h*.5,r,r,h,shade,12)
    q.ring(.0,.0,h,r*.813,r*.813,.017,.015,p.linen,12)
    q.box(.0,-r,h*.313,r*.94,.028,.132,p.timber,cut=.014)
    q.box(.0,-r-.016,h*.307,r*.689,.012,.021,p.wall)


def vignette(p,role,side):
    """One task on a plinth. Origin is the middle of the 1.29 m ledge."""
    m,edge,light=accents(p,role)
    a=1 if side>0 else 0
    if role==0 and side>0:
        future.orbiter(p,p.brass)
    elif role==1 and side<0:
        future.wave(p)
    elif role==2 and side>0:
        future.chamber(p,loaf)
    elif role==3 and side<0:
        future.pod(p)
    elif role==9 and side>0:
        future.control(p)
    elif role==10 and side<0:
        future.pressure(p,p.linen)
    elif role==0:
        lens(p,.0,.0,.0,7.*side)
    elif role==1:
        p.box(.0,.0,.17,.862,.364,.34,p.wood,cut=.045)
        p.box(.0,.0,.368,.886,.394,.069,p.graphite,cut=.037)
        disc(p,.0,.0,.802,.406,1+2*a,True)
        p.box(.0,.09,.596,.088,.107,.401,p.brass)
    elif role in (2,6,8,10,15):
        levels=2 if role in (6,10)else 3
        for j in range(levels):
            z=.681*j if levels==2 else .468*j
            p.box(.0,.0,z+.029,1.093,.479,.058,p.wood if role!=2 else p.timber)
            q=p.moved(z=z+.058)
            for i in range(1 if role==8 else 2 if role in (2,6)else 4):
                k=i+2*j+a
                if role==2:
                    loaf(q,(i-.5)*.421,.0,k%2*.001,k)
                elif role==6:
                    vessel(q,(i-.5)*.487,.0,.0,.474-.058*(k%3),.175,(p.sand,p.blue,p.red,p.hull)[k%4],k)
                elif role==8:
                    bookrow(q,k,1.054,.384)
                elif role==10:
                    fabric(q,(i-1.5)*.249,.0,.536+.031*(k%2),.114,(p.fabric,p.wine,p.sand,p.cobalt)[k%4])
                else:
                    sugar(q,(i-1.5)*.242,.0,.0,.109,k)
    elif role==3:
        fern(p,.0,.0,.725,4+a,p.sand)
        for u in (-1.,1.):
            p.drum(.336*u,.0,1.26,.011,.011,.635,edge,6)
            fern(p,u*.336,.0,.441,3+a,p.wood,base=.948)
    elif role==4:
        planets(p,9.*side,1.)
    elif role in (5,14):
        p.box(.0,.0,.122,.785,.376,.241,p.wood,cut=.055)
        p.box(.0,.0,.336,.246,.169,.254,p.brass,cut=.042)
        dial(p.elevation(.0,-.055,.826),.427,.592+a,edge,role==14)
        if role==14:
            for x in (-.5,.5):
                p.drum(x,.0,.593,.036,.036,1.186,p.steel,10)
    elif role==7:
        tea(p)
        for x in (-.446,.446):
            vessel(p,x,.0,.0,.152,.094,p.hull,a)
    elif role==9:
        radio(p,1.,a)
        p.beam((.267,.0,.602),(.484,.0,1.238),.017,p.silver)
    elif role==11:
        lantern(p,.291,a+2)
    elif role==12:
        kite(p.moved(z=.873),.912,1.153,p.red if a else p.blue)
        p.drum(.0,.0,1.505,.011,.011,.142,p.steel,6)
    elif role==13:
        harp(p,1.124)
