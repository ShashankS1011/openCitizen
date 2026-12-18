"""Minor repairs, water marks, ceramic hooks and woven soft furnishings."""
from __future__ import annotations

from math import sin,cos,pi
from random import Random

from .craft import WOOD,CHAR,CLAY,AWNING,SACK,WOOL,IVORY,CHALK,SLATE,prism,rivet,plate,crest
from .keepsakes import turned,aloe,manuscript,teapot
from ..waterfront_mesh import oval


def worn(p,span,seed,base,edge=.0):
    """Chipped lime plaster running down one corner of a decorated field.

    Patch outlines are irregular but connected to the face. A sparse
    strip of old brick and a re-plastered crack remain behind the loss.
    Positive local Z is the relief direction, as on a vertical elevation.
    """
    rnd=Random(seed)
    pitch=span/rnd.randrange(8,14)
    n=max(6,round(span/pitch))
    previous=.048
    for i in range(n):
        y=span*i/n
        h=span/n
        a=max(.004,min(.161,previous+rnd.gauss(.0,.039)))
        b=.01+rnd.random()*.054
        depth=.019+rnd.uniform(-.004,.0)
        if i in (2,n-2) or rnd.random()<.171:
            previous=.04
            continue
        prism(p,[(edge,y),(edge+previous,y),(edge+a,y+h),(edge,y+h)],-.002,depth,base)
        for j in range(4):
            x=edge+.5*(a+previous)+rnd.gauss(.0,.026)
            v=y+h*rnd.random()
            rx=rnd.uniform(.004,.031)
            ry=rnd.uniform(.004,.017)
            prism(p,[(x-rx,v-ry*.5),(x,v-ry),(x+rx,v+.004),(x-.12*rx,v+ry)],-.001,
                  .016+.001*j,p.stone if j==2 else base)
        previous=a


def marks(p,seed):
    """A scored hatch and tiny water traces under a sill, in wall space."""
    rng=Random(seed)
    for k in range(6):
        x=rng.uniform(-.183,.174)
        h=rng.uniform(.04,.296)
        v=rng.uniform(.008,.022)
        prism(p,[(x-v,.0),(x-.003,-h),(x+.004,-h),(x+v,.0)],-.001,.012,
              p.hull if k%3 else p.stone)


def jug(p,x,y,z,r,h,mat):
    q=p.moved(x,y,z)
    q.loft([oval(.0,.0,h*u,r*v,r*v,14)for u,v in (
        (.0,.629),(.038,.674),(.069,.678),(.139,.732),(.442,1.),(.612,.953),
        (.813,.498),(.887,.429),(.913,.443),(.942,.534),(.994,.571),(.998,.437),(.836,.394))],
        mat,caps=False)
    q.drum(.0,.0,.85*h,.401*r,.401*r,h*.016,p.tire,12)
    q.ring(.0,.0,.436*h,1.014*r,1.014*r,r*.051,.036*h,p.sand,14)
    q.ring(.0,.0,.91*h,.504*r,.504*r,r*.077,.041*h,p.bronze,14)
    # A single handle returned to the neck.
    points=[(.446,.829),(.887,.842),(1.179,.768),(1.246,.672),(1.142,.592),(.963,.533)]
    for (a,b),(u,v)in zip(points,points[1:]):
        q.beam((a*r,.0,b*h),(u*r,.0,v*h),r*.156,mat,n=7)


def drying(p,x,z,length,seed):
    """A length of tied peppers, each flesh strung just above the stem."""
    rng=Random(seed)
    q=p.moved(x,-.178,z)
    q.beam((.0,.0,.0),(.0,.0,-length),.007,p.woodgrain,n=5)
    for i in range(int(length/.039)):
        a=.039*i+.054
        tilt=137.*i+rng.uniform(-14.,14.)
        m=q.moved(z=-a,yaw=tilt)
        w=rng.uniform(.019,.033)
        h=rng.uniform(.079,.141)
        m.beam((.0,.0,.0),(.019,.0,-.014),.008,p.sage,n=5)
        m.loft([oval(x*h,.0,-.009-v*h,r*w,r*w,7)for x,v,r in (
            (.139,.0,.324),(.179,.107,.793),(.259,.251,1.),(.443,.674,.712),(.648,.912,.371),(.772,.969,.06))],
            CLAY if i%3==0 else p.red)
    q.drum(.0,.0,-length-.044,.013,.013,.092,SACK,7)


def crockery(p):
    """A weighted rail over the row of customer-sized jugs on the floor."""
    q=p.elevation()
    q.box(.0,1.419,.082,1.469,.097,.246,CHAR,cut=.012)
    q.box(.0,1.457,.143,1.529,.033,.159,WOOD,cut=.009)
    for s in (-1.,1.):
        x=.516*s
        q.box(x,1.306,.053,.127,.226,.144,WOOD)
        q.box(x,1.412,.188,.137,.079,.049,p.bronze)
        rivet(q,x,1.417,.219,.018,CHAR)
        q.beam((x,1.187,.023),(x,1.389,.151),.046,p.bronze,n=6)
    for i,a in enumerate((-.548,-.316,-.133,.084,.294)):
        r=(.093,.084,.053,.098,.068)[i]
        h=(.381,.252,.195,.276,.153)[i]
        mat=(p.cobalt,p.hull,SLATE,CLAY,IVORY)[i]
        jug(p,a,-.117,1.473,r,h,mat)
    # A short copper spice rail, a tally of the day's stock and a
    # handful of preserved peppers still drying under their hooks.
    q.box(.0,2.645,.077,1.488,.084,.246,WOOD,cut=.009)
    q.box(.0,2.645,.201,1.356,.029,.023,p.bronze)
    q.box(-.256,2.362,.043,.871,.461,.139,p.woodgrain,cut=.036)
    q.box(-.256,2.366,.117,.816,.403,.029,CHAR,cut=.017)
    p.text("SOUTH OASIS",-.251,-.137,2.461,.758,.092,p.sand)
    p.text("KARRIS",-.251,-.137,2.281,.461,.098,p.linen)
    for s in (-1.,1.):
        plate(q,-.256+s*.318,2.282,.067,.116,.139,p.blue,.013)
    for j,(u,h) in enumerate(((.241,.49),(.427,.712),(.561,.368))):
        q.ring(u,2.546,.176,.039,.069,.009,.012,p.bronze,10)
        drying(p,u,2.497,h,939+j)


def curtain(p,red):
    """A slightly twisted blanket hung to dry. Different ends of its
    weight are bound to the timber rail with hand-twisted copper wire."""
    rnd=Random(1747 if red else 1769)
    dark=p.wine if red else p.cobalt
    light=p.linen if red else p.hull
    edge=p.hull if red else IVORY
    p.beam((-.833,-.149,2.797),(.833,-.149,2.797),.063,CHAR,n=8)
    for sign in (-1.,1.):
        x=sign*.734
        p.box(x,-.009,2.822,.136,.079,.196,WOOD,cut=.022)
        p.beam((x,.0,2.797),(x,-.173,2.797),.067,p.bronze,n=7)
        p.drum(x,-.163,2.799,.051,.051,.08,p.bronze,9)
    def point(x,v,z=.0):
        t=x*.873
        y=-.141+.037*cos(21.*x+1.67*v)+.016*sin(36.*x-2.8*v)
        return (.641*x+.043*sin(v*2.61),y-z,2.797-1.614*v+.059*v*t+.023*sin(6.*x)*v)
    def patch(corners,mat):
        p.face(corners,mat)
        p.face(corners[::-1],mat)
    a,b=24,36
    for i in range(a):
        x=-1.+2.*i/a
        u=-1.+2.*(i+1)/a
        if i%3==0:
            hook=point(x,.0)
            p.section(x=hook[0],y=-.149,z=2.797).ring(.0,.0,.0,.061,.06,.012,.019,p.bronze,12)
        for j in range(b):
            y,v=j/b,(j+1)/b
            d=abs((i+3)%6-3)+abs((j+3)%6-3)
            mat=dark
            if j in (1,5,30,34) or i in (0,23):
                mat=light
            elif j in (3,32) or i in (2,21):
                mat=p.bronze
            elif 5<j<30:
                mat=dark if d<2 else light if d==3 else p.woodgrain
            if rnd.random()<.008:
                mat=SACK
            patch([point(x,y),point(u,y),point(u,v),point(x,v)],mat)
        t=point(u,1.)
        h=rnd.uniform(.039,.081)
        p.beam(t,(t[0]-.011,t[1],t[2]-h),.018,light if i%4 else WOOL,n=5)
