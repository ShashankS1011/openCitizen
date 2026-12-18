"""Street eaves picking up the existing pegs on a four-metre adobe wall.

The lantern hangs out from the centre line. It has an unobstructed cone
below the fabric and is clear of the wall slats, lanyards and corner ties.
"""
from __future__ import annotations

from math import sin,cos,pi,hypot
from functools import partial
from random import Random

from .craft import CHAR,WOOD,SACK,AWNING,WOOL,KILIM,plate,rivet,prism


def hem(p,a,b,w,mat):
    p.beam(a,b,w,mat,n=5)


def posts(p,width,distance,upper,shade,brace,metal):
    for s in (-1.,1.):
        x=s*(width-.065)
        end=(x,-distance,upper)
        q=p.elevation()
        q.box(x,2.707,.241,.142,.573,.139,brace,cut=.021)
        for y in (2.471,2.928):
            q.box(x,y,.309,.161,.052,.061,metal,cut=.012)
            rivet(q,x,y,.346,.019,p.tire)
        a=(x,-.291,2.934)
        p.beam(a,end,.073,brace,n=8)
        b=(x,-.278,2.488)
        c=tuple((1.-.63)*u+.63*v for u,v in zip(a,end))
        p.beam(b,c,.043,metal,n=6)
        # Paired gusset and a collar retaining the nose of the rail.
        d=tuple((1.-.83)*u+.83*v for u,v in zip(a,end))
        p.beam((x,-.276,3.433),d,.019,metal,n=5)
        p.beam(d,end,.087,metal,n=8)
        p.box(x,-distance,upper,.109,.104,.128,brace,cut=.016)
        p.drum(x,-distance,upper+.088,.044,.044,.063,metal,10)
        p.box(x,-.209,3.418,.137,.147,.169,brace,cut=.019)
        for j in range(3):
            p.box(x,-.279,3.376+.037*j,.151,.03,.022,metal)
        # The top rear bar spans both brackets, concealing fixing pins.
    p.beam((-width,-.238,3.425),(width,-.238,3.425),.082,brace,n=8)
    p.beam((-width,-distance,upper),(width,-distance,upper),.063,shade,n=9)


def cloth(p,a,b,c,d,mat):
    p.face((a,b,c,d),mat)
    p.face((d,c,b,a),mat)


def stitched(p,fancy):
    W=1.689 if fancy else 1.594
    L=1.787 if fancy else 1.573
    H=2.944 if fancy else 3.013
    rng=Random(150 if fancy else 93)
    base=AWNING if fancy else SACK
    trim=p.wine if fancy else p.woodgrain
    stripe=p.sand if fancy else WOOL
    posts(p,W,L,H,trim,p.wood if fancy else p.woodgrain,p.bronze)
    nx=44 if fancy else 31
    ny=11
    def pt(x,v,offset=.0):
        y=-.24-v*(L-.24)
        # A fairly tight rear drape leaves the original wall lantern
        # visible from both inside and outside at ordinary eye height.
        z=(1.-v)*(3.459+offset)+v*(H+.029+offset)
        a=.033 if fancy else .058
        ripple=(sin(33.*x+v*1.416)+.39*cos(47.*x-11.*v))*.011
        z+=sin(pi*v)*(-a*(1.-(x/W)**2)+ripple)
        return (x,y,z)
    def skirt(x,u):
        depth=.209 if fancy else .097
        edge=pt(x,1.)
        curl=.024*sin(9.*x+.2)+.008*sin(33.*x)
        y=edge[1]-.031-.021*sin(u*pi*.5)+u*curl
        z=edge[2]-depth*u-.03*u*(1.-cos(x*11.*pi/(2.*W)))+.004*sin(x*17.)*u
        return (x,y,z)

    def colour(i):
        if fancy:
            return trim if i%8 in (0,1,2,3) else p.linen if i%8 in (4,7) else base
        return trim if i in (1,4,25,27) else stripe if i in (2,17,26) else base
    # Seamed, double-sided canvas. Drip edge and folded hem follow the
    # same points as the surface instead of floating as ruler-straight trim.
    for i in range(nx):
        x0=W*(2.*i/nx-1.)
        x1=W*(2.*(i+1)/nx-1.)
        tone=colour(i)
        for j in range(ny):
            v,w=j/ny,(j+1)/ny
            a,b,c,d=pt(x0,v),pt(x1,v),pt(x1,w),pt(x0,w)
            cloth(p,a,b,c,d,tone)
            if i%7==0 or i==nx-1:
                hem(p,b,c,.009,p.hide if not fancy else p.sand)
            if not fancy and 10<=i<15 and j in (5,6):
                # A short patch stands proud on the upper face. There is
                # corresponding backing cloth inside the shop entrance.
                for h in (-.005,.005):
                    cloth(p,pt(x0,v,h),pt(x1,v,h),pt(x1,w,h),pt(x0,w,h),WOOL)
        cloth(p,d,c,skirt(x1,.0),skirt(x0,.0),tone)
        for y,v in ((.0,.71),(.71,.812),(.812,1.)):
            cloth(p,skirt(x0,y),skirt(x1,y),skirt(x1,v),skirt(x0,v),stripe if y==.71 else tone)
        hem(p,skirt(x0,1.),skirt(x1,1.),.009,p.bronze if fancy else trim)
        if fancy and i%4==1:
            a=skirt(x1,.984)
            b=(a[0],a[1]-.003,a[2]-rng.uniform(.039,.081))
            hem(p,a,b,.011,trim)
            p.drum(*b,.018,.018,.022,p.bronze,8)
            p.drum(b[0],b[1],b[2]-.026,.018,.018,.044,p.wine,8)
        # Stitching on the downturned edge also breaks up the silhouette.
        if i%2==0:
            a=skirt(x1,.68)
            b=skirt(x1,.931)
            hem(p,a,b,.006,p.sand if fancy else CHAR)
    for s in (-1.,1.):
        for j in range(ny):
            hem(p,pt(W*s,j/ny),pt(W*s,(j+1)/ny),.021,trim)


def rack(p,alloy):
    W=1.739 if alloy else 1.653
    L=1.577 if alloy else 1.642
    H=3.031 if alloy else 2.987
    grain=CHAR if alloy else p.woodgrain
    metal=p.trim if alloy else p.bronze
    boards=p.weathered if alloy else WOOD
    posts(p,W,L,H,metal,grain,metal)
    def at(x,t):
        return x,-.247-t*(L-.247),3.451-t*(3.451-H-.044)
    for x in (-W+.035,-.536,.536,W-.035):
        p.beam(at(x,.0),at(x,1.),.039,grain,n=4)
    rng=Random(165 if alloy else 167)
    n=16 if alloy else 27
    for j in range(n):
        t=(j+.5)/n
        a,y,z=at(.0,t)
        w=W+rng.uniform(-.031,.03)
        x=rng.uniform(-.014,.014)
        tint=grain if rng.random()<.087 else boards
        if alloy:
            p.beam((x-w,y-.024,z+.043),(x+w,y-.024,z+.043),.033,tint,depth=.086,n=4)
            p.beam((x-w,y+.009,z+.036),(x+w,y+.009,z+.036),.029,tint,depth=.082,n=4)
            for s in (-1.,1.):
                p.drum(s*(W-.057),y,z+.062,.014,.014,.016,metal,6)
        else:
            h=rng.uniform(.04,.054)
            p.beam((x-w,y,z+.022),(x+w,y,z+.022),h,tint,n=6)
            if j in (4,10,23):
                p.beam((-.951,y,z+.022),(-.584,y,z+.022),h+.008,p.hide,n=7)
    for s in (-1.,1.):
        x=(W-.152)*s
        for d in (-.018,.018):
            a=at(x+d,.0)
            b=at(x+d,1.)
            hem(p,(a[0],a[1],a[2]+.056),(b[0],b[1],b[2]+.056),.017,metal if alloy else SACK)
        p.box(s*(W-.317),-L,H-.052,.436,.108,.064,grain,cut=.019)
        p.box(s*(W-.317),-L,H-.084,.411,.072,.013,p.lit)
    # Frieze at the drip edge. Relief sits above eye level.
    p.box(.0,-L-.03,H-.033,2.*W-.002,.054,.11,boards,cut=.011)
    q=p.elevation(.0,-L-.055,H-.033)
    q.box(.0,-.047,.016,2.*W-.022,.021,.024,metal)
    if alloy:
        for i in range(12):
            x=(i-5.5)*.249
            q.box(x,.0,.012,.191,.038,.017,p.tire)
            rivet(q,x-.066,.0,.022,.009,p.orange)
            q.box(x+.034,.0,.021,.047,.018,.012,metal)
    else:
        for i in range(22):
            x=(i-10.5)*.143
            plate(q,x,.0,.136,.072,.008,p.sand if i%2 else p.blue)
            plate(q,x,.0,.066,.038,.017,p.wood)


def pieces():
    yield "cloth",partial(stitched,fancy=True)
    yield "sail",partial(stitched,fancy=False)
    yield "alloy",partial(rack,alloy=True)
    yield "reeds",partial(rack,alloy=False)
