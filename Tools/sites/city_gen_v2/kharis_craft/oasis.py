"""Kiln-fired wall relief in the South Oasis Bazaar corner tavern.

An old chain bridge across the aquifer, the settlement in the last light
and a pair of single-sailed ferries. Layers of shaped clay share a shallow
plaster bed. The small losses along the edges expose the backing colour.
"""
from __future__ import annotations

from math import sin,cos,pi
from random import Random

from .craft import CHAR,WOOD,CHALK,CLAY,BELT,LIME,SLATE,IVORY,prism,rivet,crest,plate


def stretch(p,x,y,z,dx,dy,width,mat):
    p.beam((x,y,z),(x+dx,y+dy,z),width,mat,depth=.006,n=4)


def rolling(p,points,base,level,material):
    for (x0,y0),(x1,y1)in zip(points,points[1:]):
        prism(p,[(x0,base),(x1,base),(x1,y1),(x0,y0)],level,.006,material)


def tower(q,a,b,w,h,k,rng,mat,shade):
    panel=q.moved(a,b,.0)
    panel.box(.0,h*.5,.0,w,h,.008,mat)
    panel.box(.41*w,.495*h,.005,.18*w,.99*h,.007,shade)
    cap=panel.moved(.0,h,.0)
    cap.box(.0,.0,.0,w*1.034,.013,.01,shade)
    if k in (2,8,9,15,17):
        r=w*.411
        cap.drum(.0,.003,-.005,r,r,.006,mat,21)
        cap.drum(.0,.003,.0,r*.74,r*.89,.008,CLAY,21)
        cap.box(.0,.043,.005,.008,.081,.005,shade)
        rivet(cap,.0,r+.011,.006,.008,q.bronze)
    if k in (0,4,7,10,13):
        a=h*.37
        v=w*.391
        cap.box(.0,a*.5,.0,v,a,.007,mat)
        cap.box(v*.347,a*.469,.005,v*.318,a*.938,.006,shade)
        cap.box(.0,a,.0,v*1.32,.016,.008,mat)
        cap.box(.0,a*.687,.007,v*.441,.034,.005,shade)
        cap.box(.0,a*.538,.009,v*.286,.016,.006,IVORY)
        cap.drum(.0,a+.011,-.001,v*.396,v*.494,.008,q.cobalt,11)
    n=max(2,round(w/.032))
    m=max(1,round(h/.059))
    for i in range(n-1):
        for j in range(m-1):
            if rng.random()<.31:
                continue
            x=w*(-.39+.65*(i+.5)/(n-1))
            y=h*(j+.75)/m
            panel.box(x,y,.006,.012,.023,.006,shade if rng.random()<.642 else q.linen)


def bridge(q,n):
    width=1.531
    u=q.moved(-1.231,-.246,.093)
    pitch=width/n
    u.box(.0,.148,.0,width,.074,.009,q.stone)
    u.box(.0,.193,.007,width+.006,.018,.006,WOOD)
    u.box(.0,.215,.003,width,.006,.006,q.sand)
    for i in range(36):
        x=width*((i+.5)/36.-.5)
        u.box(x,.207,.004,.006,.023,.006,q.sand)
    for i in range(n+1):
        x=width*(i/n-.5)
        u.box(x,.0,.0,.057,.249,.011,q.stone)
        u.box(x+.009,.0,.009,.034,.244,.008,WOOD)
        u.box(x,-.094,.012,.079,.036,.007,q.hull)
        u.box(x,.159,.008,.049,.032,.009,q.hull)
        if i<n:
            v=u.moved(x+pitch*.5,.0,.0)
            for j in range(9):
                a,b=pi*j/9.+.006,pi*(j+1)/9.-.006
                r=pitch*.5
                def point(t,f):
                    return (f*r*cos(t),.01+f*r*sin(t))
                prism(v,[point(a,.62),point(b,.62),point(b,.992),point(a,.992)],
                      .007,.009,q.sand if j%3 else CLAY)
        if i in (1,n-1):
            u.box(x,.241,.007,.051,.101,.011,q.sand)
            u.drum(x,.302,.011,.027,.036,.012,q.bronze,n=11)
            for s in (-1.,1.):
                stretch(u,x,.261,.011,s*.135,-.081,.011,q.sand)


def skiff(q,x,y,w,side,cloth):
    u=q.moved(x,y,.123,side=side)
    c=w*.5
    prism(u,[(-c,.0),(-c*.716,-w*.133),(c*.686,-w*.151),(c,.041*w)],.0,.011,CHAR)
    u.box(.0,-.043*w,.005,w*.742,w*.043,.008,q.sand)
    u.box(-.031*w,.356*w,.0,w*.027,.772*w,.012,WOOD)
    prism(u,[(-.047*w,.056*w),(-.047*w,.699*w),(-c*.87,.193*w)],.0,.008,cloth)
    prism(u,[(.016*w,.62*w),(.016*w,.063*w),(.33*w,.112*w)],.005,.007,CLAY)
    prism(u,[(-.026*w,.687*w),(-.026*w,.774*w),(.242*w,.707*w)],.003,.006,q.red)
    for i in range(3):
        u.box(w*(i-1)*.062,-w*(.211+.048*i),.004,w*(.662-.13*i),.007,.005,q.blue)


def reed(q,x,y,size,tilt):
    stem=q.moved(x,y,.153,yaw=tilt)
    h=size*.908
    prism(stem,[(-.014,.0),(.014,.0),(.004,h),(-.004,h)],.0,.005,q.tire)
    for j in range(5):
        u=stem.moved(.0,h*(.294+.145*j),.001,yaw=(31.+j*3.)*(1 if j%2 else -1))
        plate(u,.0,h*.159,.038,h*.357,.0,q.sage,.005)
    stem.drum(.0,h,.005,.014,h*.162,.006,q.bronze,8)


def kiln(q):
    rng=Random(3039)
    # Shaped sky tiles and copper solar arc.
    q.box(.0,.0,.019,4.25,1.36,.041,LIME)
    q.box(.0,.006,.041,4.213,1.314,.018,q.cobalt)
    sun=q.moved(.667,.203)
    sun.drum(.0,.0,.052,.343,.343,.009,q.sand,72)
    sun.drum(.0,.0,.057,.307,.307,.011,q.bronze,72)
    sun.drum(.0,.0,.062,.293,.293,.007,q.red,72)
    for i in range(32):
        r=sun.moved(yaw=i*11.25)
        r.box(.0,.356,.057,.009,.047,.006,q.sand)
        if i%4==0:
            plate(r,.0,.388,.025,.053,.057,q.bronze,.008)
    for k in range(60):
        x,y=rng.uniform(-2.08,2.08),rng.uniform(.173,.618)
        if (x-.667)**2+(y-.203)**2<.197:
            continue
        r=rng.uniform(.004,.011)
        q.drum(x,y,.055,r,r,.007,q.sand if k%2 else q.bronze,6)
    q.drum(-1.574,.437,.056,.088,.088,.007,CHALK,26)
    q.drum(-1.555,.457,.061,.079,.079,.007,q.cobalt,26)
    for i in range(12):
        x=rng.uniform(-1.871,1.892)
        if abs(x-.667)<.53:
            continue
        q.box(x,rng.uniform(.133,.418),.059,rng.uniform(.089,.291),.007,.006,q.blue)
    rolling(q,[(-2.1,.361),(-1.914,.372),(-1.707,.143),(-1.603,.144),(-1.551,.292),(-1.324,.361),
               (-1.274,.221),(-1.163,.22),(-.979,.107),(-.799,-.043),(-.686,.016),(-.466,.143),
               (-.336,.093),(-.089,.014),(.145,.176),(.363,.047),(.611,-.061),(.912,.107),
               (1.038,.064),(1.177,.326),(1.359,.346),(1.408,.233),(1.538,.288),
               (1.656,.26),(1.746,.031),(1.869,.177),(2.1,.335)],-.217,.068,q.stone)
    rolling(q,[(-2.101,.229),(-1.979,.254),(-1.848,.027),(-1.69,.059),(-1.521,.172),(-1.302,.088),
               (-1.103,.041),(-.799,-.107),(-.716,-.156),(-.404,.017),(-.079,.014),(.271,-.081),
               (.531,-.111),(.682,.019),(.904,.041),(1.136,.293),(1.344,.166),(1.474,.183),
               (1.618,.015),(1.777,.029),(2.091,.149)],-.268,.076,CLAY)
    # The water is a separate glazed field. The reflections shorten
    # towards the distant bank and break up under the hulls.
    q.box(.0,-.427,.079,4.205,.449,.011,SLATE)
    for i in range(84):
        x=rng.uniform(-1.913,1.914)
        y=rng.uniform(-.609,-.243)
        q.box(x,y,.085,rng.uniform(.038,.239),rng.uniform(.006,.019),.008,q.blue if i%4 else q.cobalt)
    for i in range(21):
        x=.672+rng.uniform(-.141,.141)
        y=-.215-.019*i
        q.box(x,y,.091,rng.uniform(.041,.331),.009,.007,q.sand if i%2 else q.bronze)
    for i in range(20):
        u=(i-9.5)*.122+.686
        h=rng.uniform(.129,.292)
        if i in (4,13,17):
            h+=.163
        tower(q.moved(z=.089+.014*(i%2)),u,-.227,.11+rng.uniform(.0,.027),h,i,rng,
              q.hull if i%3 else CHALK,CHAR if i%3 else WOOD)
    bridge(q,6)
    skiff(q,-.314,-.409,.364,-1.,q.sand)
    skiff(q,.939,-.441,.216,1.,q.linen)
    for i in range(12):
        x=rng.uniform(-1.1,.147)
        y=.527-.111*(x+.892)**2+rng.uniform(-.056,.04)
        t=q.moved(x,y,.113,yaw=rng.uniform(-19.,19.))
        span=rng.uniform(.017,.064)
        for sign in (-1.,1.):
            prism(t,[(.0,.0),(.0,.01),(span*sign,.51*span)],.0,.006,q.linen)
    rolling(q,[(-2.088,-.38),(-1.966,-.288),(-1.868,-.361),(-1.763,-.359),(-1.637,-.411),(-1.509,-.521),
               (-1.33,-.599),(-1.043,-.641),(-.721,-.624),(-.288,-.638),(.181,-.633),(.621,-.615),
               (1.11,-.52),(1.338,-.509),(1.502,-.371),(1.68,-.414),(1.802,-.304),(2.092,-.172)],-.655,.139,CHAR)
    for group in (-1.882,-1.586,1.472,1.827):
        for j in range(5):
            reed(q,group+rng.uniform(-.139,.149),-.536,rng.uniform(.182,.544),rng.uniform(-19.,19.))


def relief(p):
    q=p.elevation()
    q.box(.0,.0,.003,4.573,1.653,.069,p.woodgrain,cut=.036)
    # The tiny inlaid pieces share a thin, shallow relief over a
    # continuous timber and lime bed. Keep the carving close to the
    # surface at oblique angles instead of projecting the silhouettes.
    from .craft import Part
    cross=Part(p.mesh,lambda u,v,h:q.pt(u,v,.029+h*.304),q.flip)
    kiln(cross)
    for s in (-1.,1.):
        for w,h,y,d,t,mat in ((4.421,.083,.688,.108,.093,CHAR),(4.412,.043,.658,.148,.042,p.bronze),
                               (4.533,.073,.813,.059,.098,p.hull),(4.621,.022,.857,.063,.134,p.bronze)):
            q.box(.0,s*y,d,w,h,t,mat)
        q.box(s*2.163,.0,.071,.111,1.544,.087,CHAR,cut=.009)
        q.box(s*2.118,.0,.126,.041,1.391,.048,p.bronze)
        q.box(s*2.273,.0,.089,.108,1.738,.17,WOOD,cut=.017)
        q.box(s*2.286,.0,.151,.052,1.67,.061,p.bronze)
        for i in range(41):
            x=(i-20)*.108
            plate(q,x,.753*s,.096,.067,.077,p.sand if i%2 else p.blue,.031)
        for d in (-1.,1.):
            q.drum(s*2.217,d*.754,.137,.091,.091,.116,CHAR,n=12)
            crest(q,s*2.217,d*.754,.19,.093,CHAR,p.sand,p.bronze)
    # Worn glazed tiles expose dark nicks. The surface has been repaired
    # more often on the lower edge and near the copper fasteners.
    rng=Random(1377)
    for k in range(40):
        y=(1. if k<10 else -1.)*rng.uniform(.566,.629)
        x=rng.uniform(-1.963,1.97)
        for j in range(3):
            a=x+rng.uniform(-.017,.021)
            b=y+rng.uniform(-.008,.008)
            r=rng.uniform(.004,.014)
            prism(q,[(a-r,b),(a,b-r*.381),(a+r,b+r*.017),(a-r*.147,b+r*.401)],.053,.062,p.stone)
