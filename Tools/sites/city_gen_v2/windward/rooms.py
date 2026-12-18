"""Sixteen furnished bays seen behind Meridian's sealed clerestory glazing.

Y goes into the room. Leave a gap between the shadowed gallery and the
furniture closer to the window. These two depths are shaded together but
stored separately so their silhouettes can move past one another in flight.
"""
from __future__ import annotations

import math
from random import Random

from ..conservation import detail
from ..homes.forms import fern
from ..shops import stock

WIDTH, DEPTH, HEIGHT = 5., 4.5, 3.1
NEAR = 1.28
NAMES = (
    "wire room", "listening lounge", "green bench", "chart office",
    "judges' reading room", "marine gallery", "night shift", "sailmakers",
    "dispatch", "conservatory", "recording room", "tea library",
    "hibernation suite", "glassworks", "optical studio", "bound volumes",
)


def desk(p, x, y, length, height, finish, depth=.68):
    p.box(x, y, height-.052, length, depth, .104, finish, cut=.062, segments=2)
    p.box(x, y, height-.134, length-.12, depth-.044, .061, p.brass)
    for s in (-1, 1):
        p.box(x+s*(length*.5-.149), y, height*.5, .12, depth-.13, height, p.graphite)
        p.box(x+s*(length*.5-.149), y, .044, .201, depth-.083, .088, p.bronze)


def stacks(p, x, seed):
    p.box(x, 4.38, 1.405, 1.48, .197, 2.82, p.wood)
    for s in (-1, 1):
        p.box(x+s*.701, 4.199, 1.405, .082, .491, 2.82, p.wood)
        p.box(x+s*.701, 3.946, 1.405, .036, .024, 2.74, p.brass)
    for i in range(5):
        z=.436+i*.482
        p.box(x, 4.174, z-.028, 1.42, .398, .056, p.timber)
        if (i+seed)%4==3:
            for s in (-1,1):
                p.box(x+s*.317, 4.164, z+.134, .536, .299, .254, p.cobalt)
                p.box(x+s*.317, 4.012, z+.157, .136, .027, .062, p.hull)
        else:
            stock.bookrow(p.moved(x, 4.11, z), i+seed*19, 1.234, .38)
    p.box(x, 4.161, 2.654, 1.25, .219, .072, p.lit)


def chart(p, x, y, z, width, colour, seed):
    q=p.elevation(x, y, z)
    q.box(0,0,0,width,width*.56,.111,p.bronze,cut=.051)
    q.box(0,0,.067,width-.11,width*.56-.091,.041,p.darkport,cut=.043)
    for k in range(4):
        radius=width*(.141+.022*k)
        q.ring(-.154*width,.0,.092,radius,radius,.011,.008,p.slate if k!=2 else colour,32)
    q.drum(-.154*width,.0,.095,.131*width,.131*width,.018,p.blue,28)
    for k in range(8):
        q.box(width*.281, width*(.153-.043*k), .095,
              width*(.12+.108*abs(math.sin(k*4.3+seed))), .022, .014,
              colour if k in (0,3,4) else p.steel)
    phase=math.tau*seed/13
    q.drum(-width*.154+width*.189*math.cos(phase), width*.189*math.sin(phase),
           .106,.054,.054,.014,p.white,12)


def couch(p, x, y, finish):
    p.box(x,y,.243,2.103,.759,.341,p.wood,cut=.102,segments=3)
    for u in (-.467,.467):
        p.box(x+u,y,.481,.904,.683,.21,finish,cut=.088,segments=3)
        p.box(x+u,y+.295,.767,.902,.182,.582,finish,cut=.071,segments=3)
    for u in (-.984,.984):
        p.box(x+u,y,.516,.21,.791,.534,finish,cut=.077,segments=3)
    p.box(x-.522,y+.111,.731,.505,.238,.381,p.linen,cut=.102,segments=2)


def lining(p, i, side, service):
    """Distinct wall profiles, all outside the movable foreground plane."""
    q=p.moved(side*2.382,2.21,1.426,90.*-side).elevation()
    style=(i + (2 if side>0 else 0))%5
    if style==0:
        # Recessed oval port with porcelain collar and a hinged fan of slats.
        q.drum(.0,.0,.0,1.501,.98,.092,p.darkport,32)
        q.ring(.0,.0,.066,1.387,.857,.094,.063,p.steel,32)
        q.ring(.0,.0,.103,1.333,.802,.021,.012,p.cyan,32)
        for j in range(-4,5):
            t=j*.157
            l=2.456*math.sqrt(1.-(t/.766)**2)
            q.box(.0,t,.109,l,.072,.088,p.cobalt)
    if style==1:
        # Arched dial heads above the timber cupboards.
        for j in range(3):
            x=(j-1)*1.156
            q.box(x,-.162,.019,1.09,1.82,.216,p.wood)
            q.drum(x,.657,.027,.539,.52,.213,p.wood,24)
            q.ring(x,.506,.137,.411,.411,.044,.053,p.brass,22)
            q.drum(x,.506,.141,.286,.286,.028,p.linen,22)
            q.box(x,-.496,.139,.82,.81,.035,p.timber,cut=.104)
    if style==2:
        # Six illuminated slits showing between the ribs of a curved liner.
        for j in range(13):
            x=(j-6)*.276
            h=1.35+.727*math.sin((x+1.99)*1.45+i)
            q.box(x,.07,.0,.248,h,.176,p.slate,cut=.087)
            if j%2:
                q.box(x,.07,.092,.054,h-.311,.041,p.cyan if service else p.lit)
    if style==3:
        # Low embroidered panel and brass hanging bar.
        q.box(.066,.102,.026,2.732,1.58,.078,p.indigo if service else p.wine)
        q.box(.066,.925,.049,3.156,.117,.094,p.brass)
        for n in range(3):
            q.ring(.066+(n-1)*.816,.102,.072,.64,.517,.028,.022,p.brass,28)
        q.drum(.066,.102,.118,.354,.354,.039,p.linen,18)


def soffit(p, i, pulse):
    if i%4==0:
        for j in range(5):
            y=.447+j*.885
            for s in (-1,1):
                p.beam((.0,y,2.985),(s*2.316,y,2.696),.168,p.cobalt,.213)
                p.beam((s*.235,y,2.871),(s*1.801,y,2.657),.054,pulse,.043)
    elif i%4==1:
        p.drum(.0,2.185,3.003,1.444,1.444,.113,p.wood,44)
        for r,c in ((1.294,p.brass),(1.206,pulse),(.713,p.brass)):
            p.ring(.0,2.185,2.911,r,r,.06,.086,c,40)
        for j in range(20):
            q=p.moved(y=2.185,yaw=18.*j)
            q.box(.952,.0,2.935,.403,.054,.04,p.bronze)
    elif i%4==2:
        for j in range(9):
            x=(j-4)*.31
            p.box(x,2.114,2.994,.194,3.892,.175,p.timber)
        for y in (.671,3.217):
            p.box(0,y,2.886,2.73,.074,.055,pulse)


def build(i):
    wall=detail.piece()
    props=detail.piece()
    p=wall
    rng=Random(723+i*181)
    # Change the finishes, fittings and outline as well as the lighting.
    linen=(p.plaster,p.wall,detail.MARBLE,p.wood,p.indigo,p.cobalt,p.timber,p.slate)
    backing=linen[(i*3+i//4)%8]
    fabric=(p.indigo,p.wine,p.fabric,p.hide)[(i*3+i//2)%4]
    service=i in (0,3,6,7,8,10,13,14)
    pulse=p.cyan if service else p.lit
    p.box(0,DEPTH+.051,HEIGHT/2,5.43,.102,HEIGHT+.28,backing)
    p.box(0,2.25,-.079,5.27,4.57,.158,p.timber if i%3 else p.deck)
    p.box(0,2.25,HEIGHT+.057,5.27,4.57,.114,p.hull)
    for sign in (-1,1):
        x=sign*WIDTH*.5
        p.box(x+sign*.068,2.25,HEIGHT/2,.136,4.61,3.26,p.stone if i%2 else p.plaster)
        p.box(x-sign*.073,2.25,2.93,.149,4.56,.317,p.cobalt if service else p.wood)
        p.box(x-sign*.032,2.25,.117,.068,4.56,.234,p.bronze)
        for k in range(5):
            y=.411+k*.874
            p.box(x-sign*.052,y,1.51,.112,.086,2.74,p.wood if i%2 else p.bronze)
            if (k+i)%4==1:
                p.box(x-sign*.086,y,1.732,.108,.139,.781,p.lit)
        p.box(sign*1.617,2.361,3.025,.141,3.725,.15,p.graphite)
        p.box(sign*1.617,2.361,2.936,.071,3.627,.044,pulse)
        lining(p,i,sign,service)
    for k in range(3):
        p.box(0, .317+1.821*k, 3.03,5.,.121,.154,p.bronze)
    soffit(p,i,pulse)
    p.box(0,2.182,.016,3.96,2.596,.03,fabric,cut=.343,segments=3)
    p.rim(0,2.182,.031,3.781,2.423,.036,.241,.006,p.brass)
    x=1 if i in (0,1,4,6,10,11,14) else -1
    if i in (0,1,4,7,11,15):
        stacks(p,x*1.634,i+3)
        if i in (4,11,15):
            stacks(p,-x*1.634,i+7)
            if i==15:
                stacks(p,0,i+10)
    else:
        for j in range(3):
            p.box((j-1)*1.544,4.398,1.527,1.456,.214,2.792,
                  (backing,p.wood,p.slate)[(j+i)%3],cut=.058)
        p.box(0,4.231,2.81,4.673,.238,.066,pulse)
    if i in (0,3,6,8,10,14):
        center=-x*.573 if i==0 else 0
        chart(p,center,4.132,1.97,2.266 if i==0 else 2.93,pulse,i)
        desk(p,center,3.404,2.792,.919,p.timber)
        stock.radio(p.moved(center-.722,3.396,.919),.751,i%3)
        if i%3:stock.lens(p,center+.675,3.427,.919,-21.)
        else:stock.planets(p.moved(center+.713,3.414,.919),-10.,1)
        p.drum(.0,2.591,.301,.071,.071,.562,p.steel,10)
        p.box(.0,2.591,.599,.61,.574,.101,p.graphite,cut=.091)
        p.box(.0,2.347,.887,.627,.139,.733,fabric,cut=.05)
    elif i in (1,4,7,11,12,15):
        if i not in (4,11,15):
            chart(p,-x*.679,4.128,1.944,1.91,pulse,i)
        couch(p,-x*.399,3.174,fabric)
        if i in (4,11,15):
            stock.lantern(p.moved(x*1.42,3.035,.0),.513,i)
        else:
            fern(p,x*1.70,3.124,1.53,i)
    else:
        desk(p,0,3.575,3.794,.639,p.stone)
        for j in range(3):
            if i in (2,9):
                fern(p,(j-1)*1.291,3.604,1.15+rng.random()*.66,j*3+i,base=.639)
            elif j==1:
                stock.planets(p.moved(0,3.571,.639),11.,.8)
            else:
                stock.lantern(p.moved((j-1)*1.138,3.501,.639),.51,i+j)
    # A local pendant and its cable always meet the ceiling.
    px,py=x*rng.uniform(.17,1.29),rng.uniform(1.9,2.62)
    ph=rng.uniform(2.27,2.58)
    p.drum(px,py,(ph+3.11)*.5,.022,.022,3.11-ph,p.graphite,8)
    p.drum(px,py,ph,.295,.295,.154,p.brass,22)
    p.drum(px,py,ph-.073,.231,.231,.084,p.lit,22)

    # One shallow layer in front of the room. Its hardware, leaves and
    # fabric occlude the rear layer directly, with no translucent primitives.
    q=props
    if service:
        desk(q,-x*.366,NEAR,2.557,.811,p.slate)
        if i in (0,8,10):
            chart(q,-x*.566,NEAR-.142,1.267,1.344,p.cyan,i)
        elif i==7:
            stock.fabric(q.moved(z=.811),-.349,NEAR,.657,.211,p.wine)
            stock.fabric(q.moved(z=.811),.292,NEAR,.579,.196,p.indigo)
        else:
            stock.lens(q,-x*.526,NEAR,.811,22.)
        stock.lantern(q.moved(x*.58,NEAR,.811),.203,i)
    elif i in (2,5,9,13):
        couch(q,-x*.36,NEAR,fabric)
    else:
        desk(q,.0,NEAR,1.795,.557,p.wood)
        stock.radio(q.moved(-x*.392,NEAR,.557),.811,i%3)
        stock.lantern(q.moved(x*.548,NEAR,.557),.313,i)
    fern(q,x*1.799,NEAR,rng.uniform(1.104,1.864),i+15)
    if i in (1,4,5,9,12,15):
        for k in range(8):
            q.box(-x*2.087,NEAR,2.743-.136*k,.641,.164,.058,p.wood)
    temp=(.63,.817,1.) if service else (1.,.716,.471)
    intensity=(1.,.648,.267,1.07)[(i+i//3)%4]
    lights=[
        ((px,py,ph-.178),(.187,.18,.044),(3.01,1.627,.734)),
        ((-.238,1.819,2.786),(1.282,.742,.051),tuple(3.65*c for c in temp)),
        ((.1,.142,1.802),(1.788,.044,.972),(.512,.788,1.15)),
        ((-x*1.204,3.324,2.644),(.66,.336,.042),(.868,.907,1.097) if service else (1.92,.948,.385)),
    ]
    return wall,props,lights,tuple(.172*c+.053 for c in temp),intensity

