"""The orchard in reduced gravity.

Runners of a single rootstock are trained around the brass uprights. Separate
pots are set back from the walking line. Thin leaves have two real faces and
a raised vein, and the nursery stage sits on the rotating carriage.
"""
from __future__ import annotations
import math
import random
from ...sites.city_gen_v2.waterfront_mesh import oval
from ...sites.city_gen_v2.winter_garden.glasshouse import blossom
from . import plan as a
from .motifs import sprig


def leaf(p,x,y,z,turn,rise,length,width,mat,droop=.0):
    """A lanceolate lamina folded about its midrib and turned toward the light."""
    q=p.moved(x,y,z,yaw=turn)
    a=(.0,.0,.0)
    b=(length,.0,rise-droop)
    c=(.462*length,.0,rise*.666+width*.226)
    for s in (-1.,1.):
        d=(.413*length,s*width,rise*.542-width*.162)
        for face in ((a,c,d),(c,b,d)):
            q.face(face,mat)
            q.face(face[::-1],mat)


def twig(p,seed,height=1.,fruit=True,scarlet=False):
    """Short woody shoot bearing alternating waxy leaves and small stone fruit."""
    rng=random.Random(seed)
    a=rng.random()*360.
    p.beam((-.02,.0,-.09),(.37*height,.0,.366*height),.026*height,p.woodgrain)
    for i in range(17):
        r=rng.uniform(.145,.371)*height
        hue=rng.choice((p.wine,p.orange,p.red,p.wine,p.leaf) if scarlet else (p.leaf,p.sage,p.leaf,p.fabric,p.leaf))
        x=(.014+.021*i)*height
        q=p.moved(x,.0,x,yaw=a+i*137.52)
        # Twist the blade around a bowed spine. A vein-side fold avoids
        # the flat fan silhouette when viewed through the upper gallery.
        fall=rng.uniform(-.465,.412)+i*.019
        h=rng.uniform(.131,.257)
        w=r*rng.uniform(.227,.319)
        twist=rng.uniform(-.46,.46)
        for s in (1.,-1.):
            L=(s*.0,.0,.0)
            B=(r*.377,.0,r*(h+fall*.377))
            C=(r*.71,.0,r*(.71*h+fall*.698))
            T=(r,.0,r*fall)
            M=(r*.304,s*w,r*(h*.522+fall*.291)-w*(.272+twist*s))
            D=(r*.632,s*w*.817,r*(h*.235+fall*.541)-w*(.283-twist*s))
            for face in ((L,M,B),(B,M,D),(B,D,C),(C,D,T)):
                q.face(face,hue)
                q.face(face[::-1],hue)
    if fruit:
        x=.137*height
        pigment=rng.choice((p.orange,p.orange,p.red,p.sand))
        for i in range(rng.randint(1,3)):
            r=rng.uniform(.044,.074)*height
            q=p.moved(x+i*.044,-.089*height+.084*height*i,-x+i*.066)
            q.beam((.0,.0,r*.828),(-i*.044,.089*height-.084*height*i,2*x-i*.066),.012*height,p.wood)
            q.loft([oval(.0,.0,s*r,r*t,r*t,8) for s,t in ((-.94,.287),(-.463,.861),(.196,1.),(.77,.64),(.89,.183))],pigment)
            q.drum(.0,.0,-r*.976,r*.143,r*.143,.007,p.wood,6)


def branch(p,a,b,width,rng):
    """A tapering branch rather than stacked uniform cylinders."""
    v=tuple(b[j]-a[j] for j in range(3))
    n=math.hypot(*v)
    f=(v[0]/n,v[1]/n,v[2]/n)
    m=math.hypot(f[0],f[1])
    u=(-f[1]/m,f[0]/m,0.) if m>.002 else (1.,0.,0.)
    w=(-f[2]*u[1],f[2]*u[0],f[0]*u[1]-f[1]*u[0])
    def ring(point,r):
        return [tuple(point[j]+r*(math.cos(t)*u[j]+math.sin(t)*w[j]) for j in range(3))
                for t in (math.tau*k/7 for k in range(7))]
    p.loft([ring(a,width*.51),ring(b,width*.353)],p.woodgrain if rng.random()<.71 else p.wood)


def crown(p):
    """Multi-stem fruit tree roughly 11 m tall. Train leading branches
    above the upper gallery so the clerk remains visible at the approach."""
    rng=random.Random(847214)
    for i in range(3):
        front=math.tau*i/3
        trunk=[]
        for j in range(9):
            b=front+.294*j-.077*math.sin(4.6*j)
            r=.283+math.cos(j*1.397)*.156+j*.086
            trunk.append((math.cos(b)*r,math.sin(b)*r,.813+j*1.193))
        for j,(start,end) in enumerate(zip(trunk,trunk[1:])):
            branch(p,start,end,.737-.071*j,rng)
        for j in range(7):
            k=2+j
            origin=trunk[k]
            sweep=front+1.157*j
            # Leave an avenue beneath the boughs towards the Night Mail gallery.
            length=(4.831-abs(j-3.58)*.357)*rng.uniform(.822,1.149)
            if j==0:
                length*=.758
            def bough(u,v=.0):
                t=sweep+v+math.sin(2.3*u)*.258
                return (origin[0]+math.cos(t)*length*u,origin[1]+math.sin(t)*length*u,
                        origin[2]+1.073*math.sin(u*1.947)+.729*u)
            middle=bough(.368)
            fork=bough(.707)
            tip=bough(.99)
            branch(p,origin,middle,.282-.016*j,rng)
            branch(p,middle,fork,.181-.009*j,rng)
            branch(p,fork,tip,.136-.007*j,rng)
            for m in (-1,0,1):
                t=bough(rng.uniform(.743,1.148),m*.379)
                if m:
                    branch(p,fork,t,.087,rng)
                for b in range(4):
                    turn=sweep+.492*b-.782*m
                    a0=(t[0]+math.cos(turn)*.269*b,t[1]+math.sin(turn)*.269*b,
                        t[2]+rng.uniform(-.401,.761))
                    branch(p,t,a0,.059,rng)
                    twig(p.moved(*a0,yaw=math.degrees(turn)+b*137.),i*839+j*107+m*33+b,
                         height=rng.uniform(1.16,1.619),fruit=rng.random()<.381,scarlet=(j+i+b*2)%9==1)
    for i in range(9):
        q=p.moved(yaw=40.*i)
        branch(q,(.293,.0,1.482),(1.371,.0,.801),.274,rng)
        branch(q,(1.371,.0,.801),(1.644,.237,.633),.147,rng)
        for k in range(5):
            r=rng.uniform(.426,.929)
            leaf(q,1.102,.0,.821,k*67.,rng.uniform(.383,.702),r,.187,p.leaf if k%2 else p.sage,.31)


def palm(p,seed=1,small=False):
    rng=random.Random(seed)
    # Offset mantle of alternating strips, joined with an older root crown.
    top=3.261 if small else 5.534
    trunk=[]
    for j in range(7):
        angle=seed*.447+j*.512
        d=.093+.031*j
        trunk.append((d*math.cos(angle),d*math.sin(angle),.363+(top-.363)*j/6))
    for j,(x,y) in enumerate(zip(trunk,trunk[1:])):
        branch(p,x,y,.318-.017*j,rng)
        p.drum(*y,.179-.01*j,.179-.01*j,.113,p.bronze if j==0 else p.wood,8)
    for i in range(13):
        q=p.moved(*trunk[-1],yaw=seed*41.+i*137.52)
        r=rng.uniform(1.132,2.193) if small else rng.uniform(1.842,2.708)
        h=(.531+.102*i)*rng.uniform(.766,1.013)
        def at(t):
            return (t*r,.0,h*math.sin(t*2.13)-t*t*(1.99-.118*i))
        for j in range(4):
            q.beam(at(j*.25),at((j+1)*.25),.039,p.sage)
        for j in range(9):
            t=.19+.097*j
            x,y,z=at(t)
            size=.252+.247*math.sin(j*.381)
            for s in (-1.,1.):
                leaf(q,x,y,z,s*(62.-1.73*j),.161,size,.084,
                     rng.choice((p.sage,p.leaf,p.fabric,p.leaf)),.262-.017*j)
        x,y,z=at(.985)
        leaf(q,x,y,z,.0,.12,.328,.094,p.leaf,.291)


def fern(p,seed,scale=1.,turn=.0):
    r=random.Random(seed)
    for i in range(19):
        length=r.uniform(.261,.764)*scale
        leaf(p,.0,.0,.0,turn+i*137.51,(.241+.031*i)*scale,length,.182*length,
             r.choice((p.leaf,p.fabric,p.sage,p.leaf)),(.438-i*.023)*scale)


def trough(p,orchard=False):
    """Shallow gravity-fed tray on resilient mountings, facing -Y."""
    p.box(.0,.0,.182,3.919,1.088,.364,p.graphite,True,cut=.268,segments=3)
    p.taper(.0,.0,.114,4.218,1.452,.512,[(.0,.172),(.163,.048),(.579,.0)],p.hull,True,3)
    p.rim(.0,.0,.634,4.278,1.487,.091,.512,.118,p.bronze,3)
    p.box(.0,.0,.706,4.113,1.323,.037,p.tire,cut=.394,segments=2)
    p.rim(.0,.0,.234,4.081,1.312,.05,.444,.046,p.warm)
    for i in range(8):
        q=p.moved(-1.637+.471*i,(-1)**i*.179,.727)
        if i in (1,4,6):
            blossom(q,434+i,.801 if orchard else .621,orchid=orchard)
        else:
            fern(q,117+i,.731 if i%2 else .922)
    if orchard:
        palm(p.moved(z=.273),seed=23,small=True)


def trellis(p):
    """Suspended root pocket, cables and leafy pendant vines."""
    for x in (-1.38,1.38):
        p.drum(x,.0,1.414,.023,.023,3.132,p.brass,8)
        p.drum(x,.0,2.71,.06,.06,.431,p.steel,8)
        p.beam((x,.0,2.915),(x,1.583,2.915),.069,p.bronze)
        p.beam((x,.0,2.501),(x,.772,2.915),.057,p.steel)
    p.box(.0,.0,.0,3.654,.591,.224,p.bronze,cut=.176)
    p.box(.0,.0,-.112,3.419,.416,.117,p.tire,cut=.163)
    p.box(.0,.0,-.192,2.687,.234,.07,p.warm,cut=.072)
    p.rim(.0,.0,.073,3.71,.632,.064,.204,.101,p.brass)
    rng=random.Random(127)
    for j in range(13):
        x=-1.54+j*.257
        side=1. if j%2 else -1.
        n=rng.randint(5,11)
        a=(x,side*.145,.149)
        for k in range(n):
            b=(x+.091*math.sin(.93*k),side*(.266+.096*math.sin(k*.776)),.151-.117*k)
            p.beam(a,b,.017,p.sage)
            leaf(p,*b,90.*side+(-1)**k*79.,.114,.227,.087,rng.choice((p.sage,p.fabric,p.leaf,p.leaf)),.191)
            a=b


def island(p):
    """Tree support and stationary gaskets. Rotating specimens ride outside."""
    for z,r,h,ink,solid in ((.183,2.934,.366,p.graphite,True),(.331,2.986,.121,p.brass,False),
                             (.406,2.813,.123,p.slate,True),(.573,1.822,.441,p.bronze,True),
                             (.791,1.751,.045,p.tire,False)):
        p.drum(.0,.0,z,r,r,h,ink,48,solid)
    p.ring(.0,.0,.149,2.941,2.941,.038,.039,p.warm,64)
    p.ring(.0,.0,.791,1.84,1.84,.103,.097,p.brass,48)
    # Swept reserve for the ring and latch. Never let a moving specimen
    # push a standing visitor in a 120-degree indexing move.
    p.drum(.0,.0,.863,2.875,2.875,1.309,-1,48,True)
    q=p.moved(y=3.089,yaw=180.)
    q.box(.0,.0,.153,2.069,.682,.281,p.graphite,True,cut=.204)
    q.box(.0,.0,.523,1.992,.493,.801,p.hull,True,cut=.11)
    q.box(.0,.0,.769,2.174,.628,.207,p.wood,True,cut=.127)
    q.elevation().box(.0,1.082,.047,2.189,.492,.439,p.bronze,True,cut=.087)
    q.elevation().box(.0,1.082,.287,2.112,.426,.063,p.black,cut=.075)
    q.text("NURSERY",.0,-.332,1.122,.613,.081,p.linen)
    q.text("SELECT   THEN   GROW",.0,-.332,.994,.812,.041,p.warm)
    for side,label in ((-1.,"TURN"),(1.,"GROW")):
        x=.711*side
        q.elevation().drum(x,1.158,.344,.102,.102,.071,p.steel,16)
        q.elevation().drum(x,1.158,.382,.084,.084,.039,p.cyan if side<0 else p.warm,16)
        q.text(label,x,-.333,.997,.32,.057,p.wall)
    for i in range(6):
        b=p.moved(yaw=30.+i*60.)
        b.drum(.0,1.842,1.712,.063,.063,2.572,p.brass,8)
        b.beam((.0,1.842,2.682),(.0,2.634,2.177),.071,p.bronze)
        b.drum(.0,2.521,2.217,.274,.274,.081,p.steel,12)
        b.drum(.0,2.521,2.164,.212,.212,.031,p.warm,12)
        b.drum(.0,1.842,2.891,.093,.093,.079,p.amber,8)
    p.ring(.0,.0,2.684,1.896,1.896,.082,.103,p.brass,48)


def carousel(p):
    """Three clearly indexed drawers. Labels always face out."""
    p.ring(.0,.0,.598,2.776,2.776,.904,.257,p.wood,48)
    p.ring(.0,.0,.725,2.815,2.815,.093,.076,p.brass,48)
    p.ring(.0,.0,.506,2.791,2.791,.052,.031,p.bronze,48)
    for j,name in enumerate(("TEA","CITRUS","PLUM")):
        q=p.moved(yaw=j*120.).moved(y=2.331,yaw=180.)
        q.box(.0,.0,.853,1.452,.722,.286,p.hull,cut=.22)
        q.rim(.0,.0,.971,1.487,.763,.052,.22,.08,p.brass)
        q.box(.0,.0,1.008,1.336,.627,.027,p.tire,cut=.172)
        for k in (-.473,.473):
            fern(q.moved(k,.0,1.031),j*3+int(k*3)+733,.42)
        # The dial rises above the fixed console. A locket on the stem
        # matches the printed colour of the sample in the post office.
        q.drum(.0,-.331,1.349,.041,.041,.784,p.brass,8)
        q.elevation().box(.0,1.746,.345,.891,.206,.073,p.graphite,cut=.067)
        q.text(name,.0,-.389,1.751,.648,.112,p.linen)
        q.elevation().box(.0,1.636,.371,.727,.023,.021,(p.blue,p.orange,p.red)[j])
        q=p.moved(yaw=60.+120*j).moved(y=2.298,yaw=180.)
        q.drum(.0,.0,.812,.329,.329,.207,p.bronze,12)
        q.drum(.0,.0,.959,.218,.218,.123,p.steel,12)
        q.elevation().box(.0,.841,.344,.283,.189,.06,p.cobalt,cut=.026)
        q.text("0"+str(j+1),.0,-.381,.844,.193,.107,p.wall)


def bud(p):
    """A single grown specimen, reused at the three angled holsters."""
    p.drum(.0,.0,.134,.027,.027,.267,p.leaf,7)
    blossom(p.moved(z=.191),1973,scale=.549,orchid=True)

