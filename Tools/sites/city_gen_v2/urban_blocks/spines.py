"""Arcade frames carry shop canopies into the surrounding structural bays."""
from math import ceil, pi, cos, sin, tau

from .fabrication import at, plate, mark, tube, CONCRETE, GRATE
from .stalls import faces
from .plans import PITCH, CLEAR, edges, union, contour, clean
from ..nightlane.metal import radial
import shapely as s


def arcade(f,w,station,inset=0.):
    columns=f
    if inset:
        f=f.moved(y=inset)
    # The shop lintel is continuous across the individual tenancies. The
    # connector above it seats the rim of the shared floor plate.
    f.box(0.,-.138,4.133,w+.008,.421,.374,f.graphite)
    f.box(0.,-.279,4.255,w+.02,.237,.153,f.slate)
    f.box(0.,-.219,3.947,w-.018,.381,.098,f.tire)
    n=max(1,ceil(w/4.3))
    a=w/n
    for i in range(n):
        q=f.moved((i-(n-1)/2)*a)
        q.box(0.,-.341,4.069,a-.048,.078,.179,q.armour)
        q.box(.098,-.379,4.094,a-.401,.031,.036,q.bronze)
        if (i+station)%4!=1:
            q.box(0.,-.26,3.891,a-.53,.124,.029,q.warm if (i+station)%5 else q.arc)
        for sign in (-1,1):
            q.box(sign*(a*.5-.124),-.38,4.051,.138,.09,.342,q.tire)
    for sign in (-1,1):
        q=columns.moved(sign*(w*.5-.046),-.138)
        q.box(0,0,2.04,.123,.397,4.08,q.tire)
        q.box(0,-.212,2.29,.084,.084,3.58,q.steel)
        q.box(0,-.014,.421,.179,.461,.842,q.slate,cut=.038)
        q.box(0,-.262,.615,.148,.037,.197,q.orange)
        q.box(0,-.084,3.77,.216,.49,.52,q.armour,cut=.046)
        q.solid(0.,0.,1.99,.141,.44,4.)


def facework(m,length,k,level):
    """Panel the exposed cheeks of the service spine.

    Reveal openings face -Y. The service rooms are behind a pressure wall,
    with meter, ventilation, belt and plinth all at common datum heights.
    """
    if length<.167:return
    for h,d,w,key in [(.13,.18,.244,m.tire),(.38,.125,.227,CONCRETE),
                      (3.671,.145,.084,m.steel),(4.102,.222,.428,m.graphite)]:
        m.box(0,-d*.41,h,length-.021,d,w,key)
    if length<.86:return
    n=ceil(length/3.95)
    for j in range(n):
        size=length/n
        q=m.moved((j-(n-1)*.5)*size)
        metal=(q.slate,q.weathered,q.graphite,q.armour,q.oxide)[(k+n+level)%5]
        q.box(0.,-.064,2.019,size-.059,.152,3.018,metal,cut=.029)
        q.box(.0,-.088,3.705,size-.019,.214,.203,q.tire)
        q.box(0.,-.12,.614,size-.019,.119,.169,q.graphite)
        if size<1.23:continue
        for side in (-1,1):
            q.box(side*(size/2-.052),-.137,2.071,.103,.16,3.752,q.graphite)
        # Leave unframed daylight around the sprung opening of each vent.
        short=size<1.98
        upper=(j+k*2)%5
        if size>=2.46 and upper in (0,2):
            q.box(0.,-.142,2.197,2.235,.094,2.65,q.steel,cut=.149)
            continue
        if upper in (1,4) or short:
            slot=size-.433
            for h in ((1.427,2.79)if not short else (2.4,)):
                q.box(0,-.181,h,slot,.122,.994,q.black)
                for i in range(7):
                    q.box(0,-.274,h+(i-3)*.13,slot-.065,.117,.046,q.slate)
                q.box(-slot*.33,-.254,h+.385,.072,.055,.036,q.honey)
            continue
        # The recess is large enough for a dedicated HISM equipment unit.
        w=1.666 if upper in (0,2) else size-.523
        q.box(0.,-.159,2.23,w,.092,2.304,q.tire)
        q.box(0.,-.186,2.23,w-.133,.097,2.05,q.graphite)
        for i in range(3):
            q.box((i-1)*.309,-.247,2.25,.176,.042,1.888,q.slate)
        if upper==0:
            q.box(0.,-.212,1.143,w-.185,.137,.117,q.amber)
        if upper==3:
            q.box(0,-.277,2.87,w-.21,.19,.524,q.armour)
            q.box(0,-.368,2.934,w-.46,.108,.086,q.bronze)
            q.box((w-.69)*.5,-.416,2.876,.128,.049,.079,q.honey)
        else:
            for h in (.9,3.281):
                q.box(0,-.294,h,w-.077,.115,.128,q.steel)


def aisle(m,a,length,width,floor):
    """An occupied floor can bridge the lower passage without closing it."""
    c=at(m,a)
    for sign in (-1,1):
        p=c.moved(sign*(width/2-.146),0)
        p.box(0,0,3.739,.344,length-.1,.449,p.graphite)
        p.box(-sign*.134,0,3.514,.127,length-.314,.131,p.bronze)
        for i in range(3):
            x=.236+.159*i
            p.beam((-x*sign,-length*.47,3.936),(-x*sign,length*.47,3.936),
                   (.173,.113,.074)[i],(p.slate,p.steel,p.tire)[i],n=8)
        for y in (-length*.5+.643,length*.5-.643):
            q=p.moved(0.,y)
            q.box(0,0,1.936,.406,.474,3.873,q.graphite,cut=.043)
            q.box(0,0,.441,.478,.565,.882,q.slate,cut=.076)
            q.box(0,0,3.154,.535,.615,.317,q.steel,cut=.03)
            q.box(0,0,1.11,.464,.483,.138,q.orange,cut=.018)
            q.box(-sign*.21,0,1.93,.042,.14,.816,q.arc if floor else q.honey)
            q.solid(0.,0.,1.834,.468,.548,3.68)
    n=ceil(length/4.3)
    for j in range(n):
        q=c.moved(y=length*((j+.5)/n-.5))
        q.box(0.,0.,3.752,width,.272,.239,q.armour)
        q.box(0.,0.,3.591,width-.424,.331,.104,q.tire)
        q.box(0.,0.,3.502,width-.96,.162,.081,q.white if j%3==1 else q.warm)
    c.fixture('bay',(0.,0.,3.397),(0.,0.,-1.),(width-.82,.19),1628,6.1,
              (.17,.56,1.)if floor else (1.,.486,.164))


def core(m,town,j,*,entries=None,wall=None,fit=None):
    spine=town.footings[j]
    if spine is not None and not isinstance(spine,list) and not spine.is_empty:
        plate(m,spine,-.271,CLEAR,m.slate,CONCRETE,m.tire,True)
    for n,f in enumerate(town.walls):
        if f.level==j:
            p=at(m,f.axis)
            if f.purpose=='arcade':
                inset=fit(f.axis,f.length*.5+.011,.426,3.876,4.332) if fit else 0.
                arcade(p,f.length,n,inset)
    # Dress only walls that actually face open streets.
    for k,pose,w in faces(town,j):
        if wall is None:
            facework(at(m,pose),w,k,j)
        else:
            wall(m,pose,w,k,j)
        if w>.4:
            at(m,pose).solid(0,-.096,1.87,w-.022,.245,3.776)
    for level,axis,span,gap,name in (town.entries if entries is None else entries):
        if j==level:
            aisle(m,axis,span,gap,level)

