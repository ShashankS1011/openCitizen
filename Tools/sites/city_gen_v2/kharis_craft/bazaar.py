"""Additional fittings in a few surveyed public markets.

The tile rings are drawn to the actual soffit of the 1.34 courtyard
arch, pegs to the 1.18 awning and lettering to the ordinary 4 m stall.
These never displace a physical stall, canopy, drain or interaction.
"""
from __future__ import annotations
from math import cos,sin,pi
from random import Random
from functools import lru_cache
import math
import numpy as np

from .craft import CHAR,WOOD,WOOL,SACK,AWNING,IVORY,CLAY,BELT,prism,plate,rivet,crest,rosary
from .shades import cloth
from .survey import survey
from ....world.orbital_decks.clearance import intersects


# Cross section of dressed plaster, measured 500 mm off-axis.
SOFFIT=((.0,5.811),(.613,5.779),(1.004,5.754),(1.510,5.684),
        (1.836,5.612),(2.091,5.523),(2.312,5.438),(2.544,5.341),
        (2.893,5.152),(3.127,4.991),(3.327,4.83),(3.47,4.678),
        (3.53,4.602),(3.61,4.488),(3.68,4.32),(3.77,4.122))


def bottom(u):
    x=abs(u)
    for (a,k),(b,v) in zip(SOFFIT,SOFFIT[1:]):
        if x<=b:
            return k+(v-k)*(x-a)/(b-a)
    raise ValueError("Outside the measured arch")


def vault(p):
    r=Random(27013)
    for side in (-1.,1.):
        q=p.moved(yaw=0. if side>0. else 180.).elevation()
        # The existing light pendant stays at the crown, between the
        # two inner rings. Leave its side cables on the original lip.
        for j in range(41):
            u,v=(j-20.5)*.181,(j-19.5)*.181
            high0=bottom(u)
            high1=bottom(v)
            def cut(a,b,h1,h2,centre,depth,m):
                z,w=bottom(a),bottom(b)
                prism(q,[(a,z+h1),(b,w+h1),(b,w+h2),(a,z+h2)],centre,depth,m)
            # Mortar is continuous. The outer courses stand proud by
            # slightly different amounts as if several had been repaired.
            cut(u,v,-.197,.096,.497,.311,p.hull)
            cut(u+.001,v-.001,-.219,-.169,.523,.302,p.bronze)
            cut(u+.003,v-.003,-.174,.027,.571,.198,IVORY if j%2 else p.cobalt)
            shade=p.blue if j%2 else IVORY
            mid=.5*(u+v)
            z=.5*(high0+high1)-.087
            a=math.degrees(math.atan2(high1-high0,v-u))
            node=q.moved(mid,z,.671,a)
            plate(node,.0,.0,.14,.132,.0,shade,.014)
            if j%6==2:
                plate(node,.0,.0,.068,.066,.012,p.bronze,.018)
            if j in (5,13,31,36):
                for k in range(5):
                    node.drum(r.uniform(-.044,.044),r.uniform(-.048,.047),
                              .008,.012,.016,.005,p.stone,6)
        # Turn the moulding into the side wall of the vault. The top
        # return goes into the first stone, above a forged copper corbel.
        inner=p.moved(side*3.595,.0,.0,-90. if side>0. else 90.).elevation()
        inner.box(.0,3.566,.01,1.296,1.153,.148,p.sand,cut=.042)
        for z,width,height,mat in ((3.99,1.419,.126,p.wood),(4.064,1.46,.074,p.bronze),
                                    (4.223,1.518,.271,p.sand),(4.372,1.452,.055,p.blue),
                                    (3.066,1.314,.103,p.wood)):
            inner.box(.0,z,.042,width,height,.209,mat,cut=.023)
        rosary(inner.moved(y=4.214),1.303,8,.15,p.cobalt,p.wood,p.bronze)
        crest(inner,.0,3.548,.091,.358,p.blue,IVORY,p.bronze)
        for s in (-1.,1.):
            inner.box(.493*s,3.546,.089,.056,.819,.043,p.bronze)
            for z in (3.228,3.849):
                rivet(inner,.493*s,z,.112,.036,p.wood)
            inner.beam((s*.471,2.841,-.019),(s*.471,3.043,.107),.093,p.wood,n=6)


def valance(p):
    # Rivet to the two front posts. The slightly sagging line is seen
    # both against the sky and against the underside of the original sail.
    rng=Random(18841)
    q=p.moved(yaw=180.)
    def peg(x):
        return (x,-2.071-.025*(1.-(x/2.159)**2),
                3.461-.153*(1.-(x/2.159)**2))
    def band(x,drop):
        a,b,c=peg(x)
        v=drop/.411
        ripple=.016*sin(23.*x+v*.311)+.005*cos(55.*x+.74*v)
        return a,b-(ripple+.021)*v,c-drop
    for sign in (-1.,1.):
        x=sign*2.147
        q.box(x,-2.038,3.457,.186,.184,.231,p.wood,cut=.017)
        for z in (3.399,3.519):
            q.box(x,-2.037,z,.204,.189,.029,p.bronze,cut=.022)
        # A short, sun-faded lap binding protects the pole at hand height.
        for j in range(9):
            z=1.053+.027*j
            x0=sign*(2.098+.028*z)
            q.drum(x0,-2.028,z,.082,.08,.0273,BELT if j in (0,7) else SACK,11)
    n=13
    for j in range(n):
        a,b=(j-n/2)*.315,(j+1-n/2)*.315
        length=.24+(abs(j-6)**1.42)*.017
        base=p.indigo if j%5 in (2,3) else p.wine
        edge=WOOL if j%2 else AWNING
        if j in (1,11):base=WOOD
        for h in range(6):
            l,r=(h+.0)/6.,(h+1.)/6.
            x0=a+.003+l*.309
            x1=a+.003+r*.309
            v0=length+.051*sin(pi*l)
            v1=length+.051*sin(pi*r)
            for k,u,material in ((.0,.133,edge),(.133,.748,base),(.748,.827,edge),(.827,1.,base)):
                cloth(q,band(x0,k*v0),band(x0,u*v0),band(x1,u*v1),band(x1,k*v1),material)
            q.beam(band(x0,v0),band(x1,v1),.013,edge,n=5)
        for k in (.15,.46,.797):
            x=a+.003+.309*k
            u=band(x,length+.051*sin(pi*k))
            v=(x+rng.uniform(-.008,.012),u[1]-.006,u[2]-rng.uniform(.043,.104))
            q.beam(u,v,.007,p.wood,n=5)
            q.drum(*v,.014,.016,.032,p.bronze if k<.6 else p.sand,7)
        a,b=peg(a),peg(b)
        q.beam(a,b,.034,p.woodgrain,n=7)
    for sign in (-1.,1.):
        q.beam(peg(sign*2.036),peg(sign*2.175),.039,p.bronze,n=7)


def frontcloth(q):
    """Sun-faded strip rolled over the ridge of the stall counter."""
    def edge(x,d):
        y=-.665-.017*d-.009*d*cos(x*27.-d*.887)-.003*sin(7.*x)
        z=.983-d*(.533+.016*sin(9.*x)+.013*sin(5.*x)+.036*x)
        return x,y,z
    def colour(j):
        if j in (1,25,6,20):
            return q.wine
        if j in (2,24,4,22,9,17):
            return q.woodgrain
        if j in (0,26,13):
            return BELT
        return WOOL
    rnd=Random(71109)
    for j in range(27):
        a=-.129+j*.049
        b=a+.049
        t=colour(j)
        cloth(q,(a,-.488,.982),(b,-.488,.982),edge(b,.0),edge(a,.0),t)
        for u,v in ((.0,.12),(.12,.189),(.189,.371),(.371,.69),(.69,.78),(.78,.91),(.91,1.)):
            tone=q.wine if u==.69 and j%3 else q.wood if u==.12 else t
            cloth(q,edge(a,u),edge(b,u),edge(b,v),edge(a,v),tone)
        if j%4!=2:
            for step in (.14,.68):
                x=a+step*.049
                u=edge(x,1.)
                v=(x+rnd.uniform(-.01,.01),u[1]-.004,u[2]-rnd.uniform(.037,.119))
                q.beam(u,v,.011,SACK,n=5)
    q.box(.527,-.529,.979,1.281,.039,.013,q.woodgrain)
    for x in (-.076,1.125):
        q.drum(x,-.527,.987,.014,.013,.012,q.bronze,7)


def samples(q):
    """Shallow tasting bowls on the leading shelf, outboard of the jars."""
    rnd=Random(2229)
    for j,x in enumerate((-.845,-.638,.163,.41,.602)):
        y=-.557+rnd.uniform(-.009,.006)
        base=.9788 if x<.0 else .982
        height=.033+.017*rnd.random()
        tone=CHAR if j<2 else CLAY
        q.drum(x,y,base+height*.5,.082,.083,height,tone,17)
        q.ring(x,y,base+height+.004,.087,.087,.011,.013,q.bronze if j%3 else IVORY,17)
        for k in range(12):
            t=k*pi/4.+.054*j
            d=.056 if k<=7 else .022
            a=x+cos(t)*d
            b=y+sin(t)*d
            c=base+height+.009+rnd.uniform(.0,.005)
            q.moved(a,b,c,yaw=t*57.).drum(.0,.0,.0,.019,.014,.027,
                                         BELT if (j+k)%3 else SACK,7)
    # A short stack of copper tokens laid on the fabric.
    for j in range(3):
        for i in range(5 if j==0 else 2):
            q.drum(.862+j*.051+rnd.uniform(-.003,.003),
                   -.596+rnd.uniform(-.012,.013),.984+.004*i,.022,.022,.004,q.bronze,12)


def scales(p):
    """Gild the existing blank sign. Sundries and pans hang to one side."""
    q=p.moved(yaw=180.)
    frontcloth(q)
    samples(q)
    f=q.elevation(.0,-.88,2.177)
    f.box(.0,.0,.008,1.21,.227,.022,CHAR,cut=.012)
    f.box(.0,.0,.02,1.15,.191,.011,p.wine,cut=.013)
    q.text("DATES",.0,-.909,2.177,.625,.128,p.linen)
    for s in (-1.,1.):
        crest(f,s*.463,.0,.033,.077,p.bronze,p.wine,p.linen)
        for d in (-1.,1.):
            rivet(f,s*.586,d*.092,.02,.013,p.brass)
    # A drying rail hung from the front of the stall roof. Counter goods
    # extend 460 mm so the hanging merchandise sits 200 mm ahead of them.
    q.beam((-1.47,-.735,2.316),(-.566,-.735,2.316),.046,p.woodgrain,n=7)
    for x in (-1.29,-.729):
        q.beam((x,-.725,2.349),(x,-.74,2.424),.038,p.bronze,n=7)
    for x,drop in ((-.906,1.939),(-1.197,1.668)):
        q.beam((x,-.735,2.318),(x,-.738,drop),.009,p.bronze,n=5)
        q.drum(x,-.738,drop,.029,.029,.04,p.bronze,8)
        for j in range(3):
            a=2.*pi*j/3.
            q.beam((x,-.738,drop),(x+.143*cos(a),-.738+.143*sin(a),drop-.212),.006,p.bronze,n=5)
        q.drum(x,-.738,drop-.234,.147,.147,.043,p.bronze,17)
        q.ring(x,-.738,drop-.206,.153,.153,.012,.015,p.brass,20)
        for j in range(16):
            a=pi*j/8.
            radius=.095 if j%2==0 else .046
            q.drum(x+cos(a)*radius,-.738+sin(a)*radius,drop-.207+(j%3)*.004,.027,.029,.026,
                   p.wood if j%2 else BELT,7)
    rng=Random(2077)
    # Hand-turned tassels in different stages of wear on the other side.
    for j,x in enumerate((.812,1.043,1.364)):
        z=1.789+rng.uniform(-.17,.16)
        q.beam((x,-.742,2.39),(x,-.747,z),.009,SACK,n=6)
        for k in range(7):
            q.drum(x,-.747,z+.023*k,.013,.012,.022,p.bronze if k%2 else WOOL,7)
        q.drum(x,-.747,z-.016,.037,.038,.061,p.wine if j%2 else p.indigo,8)
        for k in range(8):
            a=pi*k*.25
            dx=.024*cos(a)
            dy=.024*sin(a)
            q.beam((x+dx,-.747+dy,z-.025),(x+dx*1.922,-.747+dy*1.922,z-.158+rng.uniform(-.027,.01)),
                   .019,WOOL if k%4 else p.wine,n=5)



def pieces():
    yield "valance",valance
    yield "scales",scales
    yield "vault",vault


TARGETS={
    ("fs_awning_canopy_4m",1.18):("valance",11.,.38,(
        ((-2.06,1.921,2.656),(2.06,2.199,3.588)),
        ((-2.251,1.921,3.309),(2.251,2.199,3.588)),
        ((2.005,1.921,1.01),(2.258,2.111,1.329)),
        ((-2.258,1.921,1.01),(-2.005,2.111,1.329)))),
    ("fs_market_stall_4m",1.):("scales",35.,.145,(
        ((-1.478,.573,1.358),(1.478,.953,2.435)),
        ((-1.218,.613,.214),(.155,.725,.979)),
        ((-1.219,.435,.954),(1.047,.691,1.101)),)),
    ("fs_courtyard_arch_8m",1.34):("vault",40.,.426,(
        ((-3.781,-.719,4.069),(3.781,.719,5.929)),
        ((-3.72,-.794,2.753),(-3.318,.794,4.567)),
        ((3.318,-.794,2.753),(3.72,.794,4.567)))),
}
# Start with the principal vaulted lane and expand into the district.
PRIORITY=(1626,1627,1579)


def rejected(m,row,index,boxes):
    frame=row[2:6]
    w=max(abs(x) for box in boxes for point in box for x in point[:2])
    lo=min(a[2] for a,b in boxes)
    hi=max(b[2] for a,b in boxes)
    for other in m.neighbours(frame,[index],width=1.415*w,low=lo,high=hi):
        t=m.local(frame,other)
        mn,mx=t.min(1),t.max(1)
        for a,b in boxes:
            ok=np.all((mx>a)&(mn<b),axis=1)
            if np.any(ok) and intersects(t[ok],a,b):
                return True
    return False


@lru_cache(None)
def installations():
    from .survey import street
    m=survey()
    source=street()
    results=[]
    points={}
    rows=source["instances"]
    for j in (*PRIORITY,*(i for i in range(len(rows)) if i not in PRIORITY)):
        r=rows[j]
        if len(r)!=6 and (len(r)!=9 or any(r[6:8])):
            continue
        kind=m.ids[r[0]]
        install=TARGETS.get((kind,r[8] if len(r)==9 else 1.))
        if not install:
            continue
        name,pitch,chance,limits=install
        if j not in PRIORITY and Random(j+75).random()>=chance:
            continue
        where=tuple(r[2:6])
        close=points.setdefault(name,[])
        if any(math.dist(other,where[:3])<pitch for other in close) or rejected(m,r,j,limits):
            continue
        results.append((name,where,j))
        close.append(where[:3])
    return results


def outer():
    yield from installations()
