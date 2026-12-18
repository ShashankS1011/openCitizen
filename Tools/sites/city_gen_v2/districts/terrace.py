"""Cast the seating bank, aisle stairs and outer walk of a cooling garden."""
from __future__ import annotations

from math import ceil,degrees,radians

from ..urban_blocks.fabrication import at,ASHLAR,CONCRETE
from .bowl import RISE,PITCH,BALCONY,FLOOR,arc,fan,polar


def sector(m,x,y,a,b,base,top,slot,face=None,solid=False,*,outer=None,count=None):
    """Extrude a radial strip. The outer lip may be higher than the inner."""
    if not (0.<x<y and a<b and top>base):
        raise ValueError(('sector',x,y,a,b,base,top))
    if face is None:face=slot
    if outer is None:outer=top
    knots=arc(a,b) if count is None else fan(a,b,count)
    def slab(t):
        i,o=polar(x,t),polar(y,t)
        return ((*i,base),(*o,base),(*o,outer),(*i,top))
    old=slab(knots[0])
    m.face(old,face,solid)
    for t in knots[1:]:
        p=slab(t)
        for j,k in enumerate((face,face,slot,face)):
            n=(j+1)%4
            m.face((old[j],p[j],p[n],old[n]),k,solid)
        old=p
    m.face(old[::-1],face,solid)


def bench(m,x,a,b,z,row,signal):
    """Segmented timber caps, separate nosing and a recessed strip lamp."""
    h=z+3*RISE
    sector(m,x,x+PITCH,a,b,-.012,h-.062,ASHLAR,CONCRETE)
    sector(m,x,x+PITCH,a,b,-.016,h,-1,solid=True)
    sector(m,x-.036,x+.29,a,b,h-.128,h-.068,m.graphite)
    sector(m,x-.052,x+.012,a,b,h-.091,h-.077,m.brass)
    sector(m,x+.482,x+PITCH,a,b,h-.063,h-.007,m.stone)
    n=max(1,ceil(radians(b-a)*x/2.1))
    for j in range(n):
        c=a+(b-a)*j/n
        d=a+(b-a)*(j+1)/n
        seam=degrees(.007/x)
        for s in range(3):
            r=x-.075+s*.185
            sector(m,r,r+.181,c+seam,d-seam,h-.064,h,
                   m.timber if (row+j)%6 else m.wood)
        if j%3==1:
            width=.38*(d-c)
            centre=.5*(d+c)
            sector(m,x-.038,x+.003,centre-width,centre+width,h-.126,h-.099,signal)
        centre=.5*(c+d)
        f=m.moved(*polar(x-.003,centre),h-.204,centre)
        f.box(0.,0.,0.,.029,.17,.094,m.tire,cut=.009)
        f.box(-.016,0.,0.,.008,.091,.022,m.steel)


def flight(m,q,a,signal):
    s,t=a-q.aisle,a+q.aisle
    x=q.inner
    run=PITCH/3.
    # The smooth surface passes through mid tread and meets the upper walk
    # a half-tread before the final nosing. Side limits follow the masonry.
    sector(m,x-run*.5,q.edge-run*.5,s,t,-.026,FLOOR,-1,solid=True,outer=q.height)
    sector(m,q.edge-run*.5,q.edge,s,t,-.026,q.height,-1,solid=True)
    for i in range(q.steps):
        z=FLOOR+(i+1)*RISE
        u=x+run*i
        sector(m,u,u+run,s,t,-.012,z,m.stone,ASHLAR)
        sector(m,u-.026,u+.114,s,t,z-.044,z+.005,m.graphite)
        sector(m,u+.031,u+.052,s,t,z+.005,z+.008,m.brass)
        size=degrees(.21/u)
        for c in (s+size*.92,t-size*1.92):
            sector(m,u-.032,u-.023,c,c+size,z-.037,z-.008,signal)
    if q.steps<5:return
    for j in (-1,1):
        yaw=a+j*(q.aisle-degrees(.148/x))
        v=m.moved(0.,0.,0.,yaw)
        u=x-run*.35
        stop=q.edge-.09
        high=q.height+.039
        for off,w,mat in ((.997,.081,m.bronze),(.914,.036,m.hull),(.421,.027,m.steel)):
            v.beam((u,0.,FLOOR+off),(stop,0.,high+off),w,mat,n=8)
        for i in range(q.rows+1):
            f=i/q.rows
            px=u+(stop-u)*f
            h=FLOOR+(high-FLOOR)*f
            post=v.moved(px,0,h)
            post.box(0.,0.,.396,.102,.078,1.197,m.graphite,cut=.019)
            post.box(0.,0.,.195,.14,.13,.226,m.slate,cut=.022)
            post.box(0.,0.,.883,.132,.104,.085,m.brass,cut=.023)
            post.box(0.,-j*.052,.845,.081,.023,.073,signal)
        half=degrees(.061/x)
        sector(m,u,stop,yaw-half,yaw+half,-.02,FLOOR+1.04,-1,solid=True,outer=high+1.04)


def gallery(m,q,signal):
    a,b=-q.opening,q.opening
    z=q.height
    edge=q.edge
    back=q.back
    sector(m,edge,back,a,b,-.022,z,m.stone,CONCRETE,True)
    for r,w,material in ((edge+.03,.062,m.brass),(back-.71,.24,m.graphite),
                         (back-.673,.052,m.steel),(back-.409,.036,m.steel)):
        sector(m,r,r+w,a,b,z+.002,z+.009,material)
    # Camera-facing and street-facing returns. The lower plinth remains
    # continuous below the openings on the viewing side.
    sector(m,back-.26,back,a,b,z-.001,z+.492,m.hull,ASHLAR)
    sector(m,back-.31,back+.067,a,b,z+.433,z+.514,m.timber)
    sector(m,back-.21,back+.01,a,b,z,z+1.152,-1,solid=True)
    for h,thick,clr in ((.657,.033,m.steel),(.837,.047,m.graphite),
                        (1.088,.128,m.slate),(1.143,.063,m.brass)):
        sector(m,back-.15-thick*.55,back-.15+thick*.55,a,b,
               z+h-.45*thick,z+h+.45*thick,clr)
    for h,w,c in ((.073,.19,m.graphite),(.256,.158,m.steel),(z-.37,.18,m.bronze),
                 (z-.21,.102,m.graphite),(z-.173,.042,signal)):
        sector(m,back-.05,back+.047,a,b,h,h+w,c)
    span=round(radians(b-a)*back/2.05)
    for i,v in enumerate(fan(a+.37,b-.37,span)):
        at_angle=m.moved(*polar(back,v),0,v)
        at_angle.box(-.151,0.,z+.755,.096,.141,.753,m.graphite,cut=.016)
        at_angle.box(-.151,0.,z+.584,.125,.17,.137,m.steel,cut=.014)
        at_angle.box(.049,0.,z*.46,.195,.201,z*.90,m.slate,cut=.041)
        at_angle.box(.109,0.,.19,.304,.315,.37,m.graphite,cut=.052)
        if i%3==1:
            at_angle.box(.167,0.,z-.722,.104,.24,.604,m.tire,cut=.032)
            at_angle.box(.223,0.,z-.714,.023,.076,.477,signal)
        if i%5==2:
            at_angle.fixture('bench',(.205,0.,z-.21),(.72,0.,-.70),
                             (.924,.12),638,3.46,(1.,.595,.226),(0.,1.,0.))
    # Guard both ends of the balcony, with visible anchor castings.
    for side in (-1.,1.):
        f=m.moved(0.,0.,z,q.opening*side)
        for x in (edge+.14,back-.19):
            f.box(x,-.08*side,.55,.138,.14,1.12,m.slate,cut=.021)
        for h,w in ((.32,.05),(.545,.034),(.769,.034),(1.09,.105)):
            f.box(edge+BALCONY*.5,-.08*side,h,BALCONY-.25,.113,w,m.steel)
        f.box(edge+BALCONY*.5,-.08*side,.56,BALCONY-.18,.12,1.12,-1,True)


def build(m,q,*,neon=False):
    b=at(m,q.axis)
    signal=m.rose if neon else m.warm
    gallery(b,q,signal)
    for a,d in q.wings:
        for j in range(q.rows):
            bench(b,q.inner+j*PITCH,a,d,FLOOR+3*RISE*j,j,signal)
    for a in q.flights:
        flight(b,q,a,signal)

