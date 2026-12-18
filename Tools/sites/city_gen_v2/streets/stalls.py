"""Movable field furniture belonging to the three public rooms."""
from __future__ import annotations
from random import Random
import math
from ..waterfront_mesh import oval
from . import shelves


def bloom(m,seed):
    """Tea flowers and curled leaves in a shallow basket."""
    dice=Random(seed)
    m.loft([oval(.0,.0,z,r,r,12) for z,r in ((.0,.11),(.098,.249),(.167,.277),(.199,.285))],m.hide)
    for z,r in ((.048,.182),(.106,.261),(.156,.279),(.197,.291)):
        m.ring(.0,.0,z,r,r,.024,.016,m.wood,12)
    for i in range(24):
        q=m.moved(yaw=137.*i)
        length=dice.uniform(.212,.482)
        width=dice.uniform(.042,.109)
        height=dice.uniform(.218,.439)
        peak=height-length*.66
        if i%6==1:
            q.beam((.0,.0,.155),(.202,.0,height+.266),.012,m.sage,n=5)
            for j in range(5):
                flower=q.moved(.202,.0,height+.258,yaw=j*72.)
                flower.drum(.032,.0,.0,.035,.021,.021,m.linen,5)
            q.drum(.202,.0,height+.277,.02,.02,.031,m.orange,6)
        ribs=[(.0,.176,.011),(.42*length,.20+height,width*.78),(.84*length,.249+peak,width*.61),(length,.136+peak,.004)]
        for sign in (-1.,1.):
            shade=dice.choice((q.sage,q.fabric,q.leaf,q.leaf))
            for (a,b,w),(c,d,r) in zip(ribs,ribs[1:]):
                flap=[(a,.0,b),(c,.0,d),(c,sign*r,d+.044),(a,sign*w,b+.038)]
                q.face(flap,shade)
                q.face(flap[::-1],shade)


def pot(q):
    # Slipped pot, cane handle and four unfinished tea samples.
    q.drum(.0,.0,.023,.257,.257,.034,q.wood,16)
    q.loft([oval(.0,.0,z,r,r,16) for z,r in ((.04,.105),(.104,.159),(.182,.161),(.243,.117))],q.stone)
    q.drum(.0,.0,.244,.119,.119,.026,q.cobalt,14)
    q.drum(.0,.0,.275,.049,.049,.061,q.brass,10)
    q.beam((-.138,.0,.128),(-.249,.0,.235),.07,q.stone,n=8)
    q.beam((-.249,.0,.235),(-.274,.0,.283),.058,q.stone,n=8)
    q.elevation(.0,.0,.247).ring(.0,.0,.0,.193,.208,.026,.035,q.hide,16)
    q.elevation(.0,.0,.247).ring(.0,.0,.0,.199,.215,.008,.041,q.brass,16)
    for j in range(4):
        u=.31+.124*(j%2)
        v=(j//2)*.166-.104
        q.loft([oval(u,v,z,r,r,10)for z,r in ((.0,.044),(.069,.058),(.078,.053))],q.stone)
        q.drum(u,v,.079,.047,.047,.004,(q.wood,q.hide,q.wine,q.bronze)[j],10)


def garden(m):
    # Keep a clear band between the lift lids, the eastern door and
    # both sides of the trader's scale. Hangers start above eye height.
    for i,(x,y,z) in enumerate(((-7.1,2.12,2.536),(-3.61,7.756,2.573),(-2.601,8.226,2.327),
                                (4.917,8.162,2.461),(5.967,8.25,2.225),(6.936,2.39,2.676))):
        q=m.moved(x,y,z)
        bloom(q,72+i)
        for j in range(3):
            a=j*math.tau/3.
            q.beam((.277*math.cos(a),.277*math.sin(a),.186),(.0,.0,3.866-z),.013,q.bronze,n=5)
    # Show the cups left in place between tastings, and a folded cloth.
    pot(m.moved(2.584,5.733,1.034,yaw=54.))
    for i in range(3):
        m.box(2.695,6.057,1.047+i*.036,.487,.209,.034,m.wine if i==1 else m.linen,cut=.031)


def canopy(m,pigment,wide,depth,h):
    # A curved valance with a metal anchor at the end of every rib.
    count=15
    w=wide/count
    for j in range(count):
        x=(j-(count-1)*.5)*w
        colour=m.linen if j%4==1 else pigment
        for side in (-1,1):
            m.beam((x,side*.05,h+.293),(x,side*depth*.271,h+.219),w+.003,colour,depth=.063)
            m.beam((x,side*depth*.271,h+.219),(x,side*depth*.5,h),w+.003,colour,depth=.055)
            m.elevation(x,side*depth*.499,h-.081).box(.0,.0,.0,w+.002,.243,.033,colour,cut=.094,segments=3)
            m.box(x,side*depth*.499,h-.161,w,.041,.021,m.brass)
    for x in (-wide*.441,.0,wide*.441):
        for side in (-1,1):
            m.beam((x,.0,h+.257),(x,side*depth*.5,h-.042),.04,m.wood,n=8)
    m.box(.0,.0,h+.281,wide+.033,.144,.092,m.bronze)


def table(m):
    for x in (-1.815,1.815):
        m.drum(x,.0,.167,.233,.233,.414,m.bronze,10,True)
        m.drum(x,.0,1.306,.067,.067,2.645,m.wood,8,True)
        m.beam((x,.0,2.023),(x*.711,.0,2.785),.066,m.wood)
        m.beam((x,.0,2.829),(x,.0,2.954),.031,m.slate)
        m.drum(x*.772,.0,2.597,.086,.086,.371,m.warm,10)
    canopy(m,m.fabric,4.419,3.526,2.584)
    m.box(.0,.0,.38,2.69,1.02,.76,-1,True)
    m.box(.0,.0,.366,2.145,.326,.734,m.wood)
    m.box(.0,.0,.732,2.75,1.074,.079,m.timber,cut=.15,segments=3)
    m.box(.0,.0,.777,2.615,.496,.013,m.wine)
    pot(m.moved(-.737,.0,.789,yaw=180.))
    bloom(m.moved(.47,.0,.789),420)
    m.box(.991,.0,.871,.233,.188,.174,m.brass,cut=.028)


def barrow(m):
    for x in (-1.491,1.491):
        for y in (-.327,.327):
            m.elevation(x,y,.173).drum(.0,.0,.0,.18,.18,.115,m.tire,12)
            m.elevation(x,y,.173).drum(.0,.0,.0,.126,.126,.122,m.steel,12)
        m.box(x,.326,1.414,.061,.066,2.502,m.wood)
        m.box(x,.327,2.231,.098,.098,.117,m.warm)
    m.box(.0,.0,.973,3.291,1.081,1.937,-1,True)
    m.box(.0,.0,.583,3.337,.97,.751,m.wood,cut=.063)
    m.box(.0,.0,.955,3.414,1.071,.068,m.bronze,cut=.059)
    m.box(.0,.425,1.444,3.221,.112,1.143,m.wood)
    m.box(.0,-.48,.614,2.998,.071,.48,m.cobalt)
    m.text("CITY EDITION",.0,-.525,.609,2.621,.235,m.linen)
    m.box(.0,.321,2.129,3.322,.152,.303,m.cobalt)
    m.text("FOLIO",.0,.238,2.136,1.504,.227,m.warm)
    m.box(.0,.0,2.033,3.252,.628,.083,m.timber)
    for y,z in ((-.29,1.001),(.13,1.522),(.13,1.005)):
        r=Random(round(z*1781))
        for x in (-.946,.0,.946):
            shelves.books(m,x,y,z,.863,r)
        m.box(.0,y,z-.039,3.13,.403,.066,m.timber)
    canopy(m,m.wine,3.73,1.941,2.52)


def parcels(m):
    m.box(.0,.0,.711,1.486,.931,1.422,-1,True)
    for x in (-.59,.59):
        for y in (-.29,.29):
            m.elevation(x,y,.134).drum(.0,.0,.0,.143,.143,.083,m.tire,10)
            m.elevation(x,y,.134).drum(.0,.0,.0,.066,.066,.107,m.steel,10)
    m.box(.0,.0,.233,1.466,.893,.123,m.cobalt,cut=.033)
    for x in (-.676,.676):
        m.box(x,.364,.805,.078,.073,1.101,m.bronze)
    m.box(.0,.364,1.334,1.445,.079,.071,m.hide)
    for j in range(3):
        for i in range(2):
            x=.324*(1 if i else -1)
            z=.478+j*.369
            m.box(x,-.082,z,.617,.673,.342,(m.hide,m.sage,m.woodgrain)[(i+j)%3],cut=.012)
            m.box(x,-.418,z,.311,.013,.133,m.linen)
            for k in range(4):
                m.box(x-.082,-.43,z-.041+.026*k,.104,.013,.009,m.black)
            for side in (-1,1):
                m.box(x+side*.215,-.082,z,.033,.698,.353,m.bronze)
            m.box(x+.076,-.431,z,.078,.012,.072,m.wine)

