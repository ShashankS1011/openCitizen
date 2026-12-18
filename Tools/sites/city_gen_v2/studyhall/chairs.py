"""Reading slips, a folded tide shawl and a hinged brass tea shelf.

Everything follows the actual six walnut pods, yaw included. The top of
the outer cap sits at .935 m, with a 560 mm radius and +20 mm eccentricity.
The lumbar pad is inclined at 74 degrees. Leave the complete sit motion free,
including the forward ottoman and the prop grip between the armrests.
"""
from __future__ import annotations

import math

from ..reading.forms import face, line, mono, roll, stripe, sweep, washer
from .leaves import cup, pencil, spectacles, ticket

PODS=((-10.333,1.159,1.23,84.),(-10.336,3.414,1.23,94.),
      (-9.841,8.469,1.23,87.),(-2.467,8.51,1.23,273.),
      (-8.852,8.882,5.21,94.),(-1.496,8.907,5.21,261.))


def slip(m,colour,pattern):
    # Removable wool sleeve fitted to the highest part of the bolster.
    # The binding follows its double curvature rather than a flat label.
    p=roll(m,.0,.18,.66,74.)
    def uv(x,y,raise_=.0):
        z=.089-.039*(x/.257)**4-.034*(y/.148)**4
        return (x,y,z+raise_+.0018*math.sin(55.*x-9*y))
    w=.113
    for side in (-1.,1.):
        for k in range(4):
            a=side*k*w*.25
            b=a+side*w*.25
            for j in range(8):
                u=-.151+.03775*j
                v=u+.03775
                t=[uv(a,u),uv(b,u),uv(b,v),uv(a,v)]
                p.face(t if side>0 else t[::-1],colour)
        # Two rows of welt cord and machine stitching.
        line(p,[uv(w*side,.151*k/6.,.001)for k in range(-6,7)],.006,m.hide,n=6)
        for i in range(17):
            a=i*.015-.124
            b=a+.01
            x=.101*side
            p.face([uv(x-.001,b,.002),uv(x-.001,a,.002),uv(x+.001,a,.002),uv(x+.001,b,.002)],m.linen)
    for j in range(3):
        edge=[]
        for i in range(23):
            x=-.089+.178*i/22
            y=-.043-j*.018+.011*math.sin(x*54+pattern*.73)
            edge.append(uv(x,y,.002))
        for a,b in zip(edge,edge[1:]):
            p.face([a,b,uv(b[0],b[1]+.0055,.002),uv(a[0],a[1]+.0055,.002)],m.linen)
    # Padded medallion is slightly proud of the woven surface.
    p.drum(.0,.034,.089,.043,.043,.009,m.indigo,20)
    p.ring(.0,.034,.0945,.042,.042,.003,.002,m.hide,20)
    mono(p,.0,.034,.0959,.033,m.linen)


def cover(m,colour):
    # A hand-folded throw. Knots drape over the outside edge while the
    # turned cuff meets the cushion. Side mirrors flip the winding.
    knots=((.377,.936),(.397,.966),(.439,.979),(.524,.966),(.566,.946),
           (.578,.907),(.589,.853),(.593,.758),(.592,.664),(.601,.557),(.598,.519))
    def vertex(t,j,lift=.0):
        a=math.radians(57.+(31.+min(max(j-3,0),3)*7.4)*t)
        r,z=knots[j]
        soften=.006*math.sin(t*21+1.1)+.004*math.sin(t*51.)
        warp=soften*min(j*.42,1.)
        y0=.02-.011*math.sin(t*4.)
        if j<=4:
            z+=warp+lift
        else:
            r+=warp*(.65+j*.07)+lift
        z+=max(j-5,0.)*.005*(t+math.cos(4.*t))
        return r*math.sin(a),y0+r*math.cos(a),z
    for i in range(21):
        a,b=i/21.,(i+1)/21.
        for j in range(len(knots)-1):
            before,after=vertex(a,j),vertex(b,j)
            end,start=vertex(b,j+1),vertex(a,j+1)
            slot=m.linen if i in (1,19) else (m.wine if j==9 else colour)
            m.face([before,after,end,start],slot)
            inner=[vertex(u,k,-.007)for u,k in ((a,j),(a,j+1),(b,j+1),(b,j))]
            m.face(inner,m.indigo if slot==colour else slot)
            if i==0:
                m.face([start,before,inner[0],inner[1]],m.hide)
            if i==20:
                m.face([after,end,inner[2],inner[3]],m.hide)
            if j==9:
                m.face([end,start,inner[1],inner[2]],m.wine)
            if j==0:
                m.face([before,(before[0]*.99,before[1],before[2]-.02),
                        (after[0]*.99,after[1],after[2]-.02),after],m.hide)
    for t in (.0,1.):
        line(m,[vertex(t,j)for j in range(len(knots))],.009,m.hide,n=6)
    for j in (2,8,10):
        line(m,[vertex(t/21.,j,.002)for t in range(22)],.007,
             m.linen if j>3 else m.hide)
    for i in range(13):
        t=(i+.5)/13.
        x,y,z=vertex(t,10)
        fall=.058+.027*math.cos(t*7.+3.)
        m.beam((x,y,z),(x+.012*t,y+.004,z-fall),.011,colour,n=5)
        m.drum(x+.004,y+.002,z-.014,.009,.009,.01,m.linen,6)


def bracket(q):
    # Fastened to the far end of the left or right rim. The tray sits
    # outside the arm sweep even when the reader is standing beside it.
    q.beam((.529,-.122,.663),(.615,-.258,.775),.033,q.bronze,.055)
    q.beam((.53,-.089,.608),(.582,-.373,.748),.024,q.brass,.032)
    faceplate=q.section(.552,-.099,.645)
    faceplate.box(.0,.0,.0,.114,.152,.04,q.bronze,cut=.022)
    faceplate.drum(.0,.0,.024,.041,.041,.021,q.brass,12)
    faceplate.drum(.0,.0,.039,.026,.026,.011,q.graphite,12)
    for s in (-1.,1.):
        washer(faceplate,.0,s*.057,.024,.011)
    q.beam((.606,-.458,.761),(.606,-.21,.761),.046,q.bronze)
    q.drum(.606,-.328,.77,.069,.069,.047,q.brass,16)
    q.drum(.606,-.328,.792,.083,.083,.019,q.bronze,20)
    # Rim and felt pad. Top surface 834 mm above the floor.
    shelf=q.moved(.606,-.328,.803)
    shelf.taper(.0,.0,-.007,.328,.367,.058,[(.0,.022),(.017,.0),(.029,.0)],q.wood,n=4)
    shelf.rim(.0,.0,.02,.329,.368,.013,.059,.019,q.brass,4)
    shelf.box(.0,.0,.026,.302,.341,.009,q.fabric,cut=.043,segments=4)


def tray(m):
    bracket(m)
    q=m.moved(.606,-.328,.834)
    cup(q.moved(.07,.091),m.wall)
    ticket(q.moved(-.026,-.061,.0,yaw=8.),14,True)
    spectacles(q.moved(-.044,-.064,.0042,yaw=-7.))
    pencil(q.moved(.117,-.051,yaw=7.))


def rail(m,i):
    # Reversible felt caps on the outer rim catch the aisle light.
    for side in ((1.,) if i in (0,5) else (-1.,) if i in (1,4) else (-1.,1.)):
        q=m.moved(side=side)
        a=math.radians(18.)
        end=q.moved(.523*math.cos(a),.02-.523*math.sin(a),.0,yaw=-18.)
        end.box(.0,-.001,.647,.074,.018,.519,m.bronze,cut=.006)
        end.box(.0,-.011,.647,.041,.006,.442,m.cobalt)
        for h in (.45,.841):
            washer(end.elevation(.0,-.016,h),.0,.0,.0,.012)
        end.box(.0,-.004,.923,.082,.026,.059,m.brass,cut=.009)


def runner(m):
    # Both chair and stool sets stand on the same 1.230 m terrazzo.
    # A single quiet woven island in that footprint. No raised nosing.
    q=m.moved(-9.833,2.108,1.229,yaw=-90.)
    w,d,r=3.934,2.891,.801
    q.taper(.0,.0,.0,w,d,r,[(.0,.0),(.006,.013)],m.carpet,n=9)
    q.rim(.0,.0,.004,w-.034,d-.034,.039,r-.017,.0039,m.indigo,8)
    q.rim(.0,.0,.005,w-.183,d-.183,.015,r-.091,.003,m.hide,8)
    q.rim(.0,.0,.005,w-.285,d-.285,.011,r-.142,.003,m.hide,8)
    for s in (-1.,1.):
        # A few long tide contours, in short lengths on the narrow side.
        p=q.moved(yaw=90. if s>0. else -90.)
        for j in range(3):
            points=[(-.941+i*.026,1.524-.067*j+.031*math.sin(i*.166+j*.382),.0087)
                    for i in range(73)]
            stripe(p,points,.028,m.fabric)
        for k in (-1.,1.):
            a=q.moved(s*1.162,k*.637,yaw=(.0 if s>0 else 90.) if k>0 else (270. if s>0 else 180.))
            for rr in (.506,.559):
                sweep(a,.0,.0,.008,rr,.022,.0,90.,m.indigo,16)
    for s in (-1.,1.):
        p=q.moved(.0,s*1.132,.008,yaw=180. if s>0 else .0)
        for j in range(9):
            a=-1.088+.272*j
            h=.047 if j%2 else .076
            p.face([(a-.093,.0,.0),(a,-h,.0),(a+.093,.0,.0),(a,h,.0)],m.indigo)
            face(p,a,.0,.0009,.029,.019,m.hide)
            if j:
                face(p,a-.136,.0,.0,.04,.017,m.hide)


def welt(m):
    # An inlaid spring band, rolled over the rear seam of the two
    # reading pods. It passes behind the fixed cushion and tea bracket.
    def item(i,r,h):
        a=math.radians(-.5+181.*i/30.)
        return r*math.cos(a),.02+r*math.sin(a),h
    for i in range(30):
        for r0,r1,h,slot in ((.497,.546,.937,m.cobalt),(.501,.511,.938,m.brass),
                             (.526,.538,.938,m.brass)):
            m.face([item(i,r0,h),item(i,r1,h),item(i+1,r1,h),item(i+1,r0,h)],slot)
        m.face([item(i,.546,.931),item(i+1,.546,.931),item(i+1,.546,.937),item(i,.546,.937)],m.cobalt)
        m.face([item(i,.497,.937),item(i+1,.497,.937),item(i+1,.497,.931),item(i,.497,.931)],m.cobalt)
    for i in (0,30):
        cap=[item(i,r,h) for r,h in ((.497,.931),(.546,.931),(.546,.937),(.497,.937))]
        m.face(cap if i==0 else cap[::-1],m.brass)
    for i in (1,10,20,29):
        x,y,h=item(i,.52,.938)
        m.drum(x,y,h,.014,.014,.005,m.bronze,8)
        m.drum(x,y,h+.004,.008,.008,.006,m.brass,6)


def build(m):
    runner(m)
    for i,frame in enumerate(PODS):
        p=m.moved(*frame)
        if i in (0,2,4):
            slip(p,(m.indigo,m.wine,m.fabric)[i//2],i)
        if i in (0,3):
            cover(p.moved(side=-1.),m.fabric if i==0 else m.indigo)
        if i==0:
            tray(p)
        if i==1:
            bracket(p.moved(side=-1.))
            q=p.moved(-.606,-.328,.834)
            ticket(q.moved(.003,.044,.0,-21.),15)
            pencil(q.moved(.074,-.062,.0,-35.))
        rail(p,i)
        if i<2:
            welt(p)
