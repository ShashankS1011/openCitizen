"""A shop under the Neon District viaduct. Rack joinery, display china,
street lamps, rain chain, copper drain and covered tea drying screens.
"""
from __future__ import annotations
import math

from ..waterfront_mesh import oval
from . import teaware, teafront
from ..crossroads import pennants
from .detail import GOLD, MARBLE, TILE, CARPET
from .detail import foliage, lamp


def china(m):
    teaware.windows(m)
    teaware.stand(m)
    teafront.hanging(m)
    teafront.joinery(m)


def lattice(q,x,y,w,num):
    for z in (1.22,2.183):
        q.box(x,y-.019,z,w+.066,.059,.047,q.bronze,cut=.009)
    for z in (.869,1.415):
        q.box(x,-.113,z,.146,.069,.078,q.bronze,cut=.013)
        for s in (-1.,1.):
            q.elevation(x+.053*s,-.149,z).drum(.0,.0,.0,.011,.011,.009,q.brass,10)
    for j in range(num+1):
        u=x+(j/num-.5)*w
        q.box(u,y,1.691,.039,.072,.966,q.wood)
        if j<num:
            q.beam((u,y,1.782),(u+.5*w/num,y,2.197),.039,q.wood)
            q.beam((u+.5*w/num,y,2.197),(u+w/num,y,1.782),.039,q.wood)
            q.beam((u,y,2.181),(u+.5*w/num,y,1.954),.027,q.brass)
            q.beam((u+.5*w/num,y,1.954),(u+w/num,y,2.181),.027,q.brass)


def display(m):
    # Reversible botanical sign panels on the opaque upper transoms.
    for sign in (-1.,1.):
        x=5.51*sign
        m.elevation(x,-.474,3.454).box(.0,.0,.0,3.72,.479,.107,m.fabric,cut=.088)
        m.text("MOSS   EMBER" if sign<0 else "PEEL   RAIN",x,-.537,3.441,3.244,.184,m.linen)
        m.box(x,-.514,3.175,3.496,.172,.061,m.brass)
        m.box(x,-.603,3.137,3.283,.091,.026,m.warm)
        for j in range(3):
            m.box(x+(j-1)*1.486,-.291,3.43,.051,.419,.13,m.bronze)
        # Lower relief stops short of the central sliding entrance.
        for j in range(4):
            u=sign*(2.76+j*1.404)
            m.box(u,-.203,.389,1.343,.093,.644,m.timber,cut=.029)
            m.elevation(u,-.251,.39).rim(.0,.0,.0,1.221,.531,.037,.071,.027,m.brass)
            for t in range(11):
                m.box(u-.511+.102*t,-.259,.382,.026,.022,.43,m.bronze)
        for x in (2.713,7.207):
            x*=sign
            m.box(x,-.333,.827,1.761,.421,.183,m.bronze,cut=.037)
            foliage(m,x,-.396,.935,1.708,round(17+x*121),.354)
        # Pair of circular panels spanning the narrow members.
        for u in (1.817,8.442):
            x=sign*u
            m.elevation(x,-.257,1.984).drum(.0,.0,.0,.326,.326,.148,m.cobalt,n=32)
            teafront.badge(m,x,-.351,1.984,.302)
        q=m.moved(sign*1.584,.063,.0,yaw=-90*sign)
        q.box(.0,.0,1.471,.962,.053,2.711,m.wood)
        q.box(.0,-.041,1.471,.811,.041,2.514,m.fabric)
        q.elevation(.0,-.072,1.471).rim(.0,.0,.0,.789,2.41,.025,.136,.034,m.brass,4)
        q.box(.0,-.119,1.142,.061,.07,.623,m.brass)
        lattice(q,.0,-.074,.713,4)
    teafront.entry(m)
    m.box(1.133,4.813,.08,5.847,.887,.012,CARPET,cut=.156)
    m.rim(1.133,4.813,.088,5.753,.836,.021,.129,.006,m.brass,3)


def ceiling(m):
    # Radial woven reed filters sit between the dark beams. Their lower
    # rim is clear of the existing glass lanterns.
    for i in range(19):
        x=(i-9)*.924
        m.box(x,4.593,3.694,.113,9.551,.168,m.wood)
        m.box(x,4.591,3.611,.056,9.554,.027,m.bronze)
    for y in (.657,4.21,7.532):
        m.box(.0,y,3.519,17.607,.173,.181,m.wood)
        m.box(.0,y-.103,3.517,17.613,.052,.062,m.brass)
    for x in (-4.736,1.706,5.845):
        m.ring(x,4.068,3.331,1.286,1.286,.106,.118,m.bronze,48)
        m.ring(x,4.068,3.258,1.229,1.229,.048,.041,m.warm,48)
        for i in range(24):
            q=m.moved(x,4.068,.0,yaw=i*15.)
            q.beam((.238,.0,3.553),(1.249,.0,3.352),.042,m.timber)
    for x,w in ((1.711,5.414),(-5.14,3.318),(6.513,2.911)):
        m.box(x,7.912,3.25,w,.433,.118,m.bronze,cut=.048)
        m.box(x,7.903,3.176,w-.172,.252,.033,m.warm,cut=.016)
        for side in (-1.,1.):
            m.box(x+side*w*.39,7.919,3.573,.047,.062,.573,m.brass)
    for x in (1.162,2.016):
        m.box(x,5.711,3.615,.411,.471,.379,m.bronze)
        m.box(x,5.711,3.411,.321,.389,.042,m.white)
    # Grouped brass identification bands on the glass tea boilers.
    for j in range(3):
        x=-6.453+1.237*j
        q=m.moved(x,6.639,1.493)
        q.box(.0,.0,.0,.468,.149,.151,m.indigo,cut=.029)
        q.text(("01","02","03")[j],.0,-.083,.0,.372,.087,m.linen)
        for v in (-.247,.247):
            m.beam((x+v,6.768,1.541),(x+v,6.768,1.929),.024,m.bronze,n=6)
    m.box(-4.726,1.281,2.631,3.67,.411,.137,m.bronze,cut=.061)
    m.box(-4.726,1.281,2.542,3.552,.283,.037,m.warm)
    for x in (-6.119,-3.444):
        m.box(x,1.28,3.176,.027,.027,1.18,m.bronze)


def paper(m,x,y,z,r,slot,tassel):
    rings=[(-.91,.49),(-.76,.81),(-.53,.977),(.52,.977),(.768,.807),(.916,.532)]
    m.loft([oval(x,y,z+h*r,t*r,t*r,16) for h,t in rings],slot)
    for j in range(9):
        w=(j-4)*.167
        outer=r*(1.004-.17*max(.0,abs(w)-.53)/.238)
        m.ring(x,y,z+r*w,outer,outer,r*.066,.009,m.wine,16)
    for s in (-1.,1.):
        m.drum(x,y,z+s*.942*r,.551*r,.551*r,.043,m.bronze,n=14)
    m.drum(x,y,z-r-.131*tassel,.011,.011,.297*tassel,m.brass,n=6)
    m.drum(x,y,z-r-.321*tassel,.028,.028,.158*tassel,m.wine,n=8)


def pergola(m):
    # A braided canopy bridges the two fixed garden awnings. Everything
    # above the central lane clears the heads underneath by at least 60 cm.
    points=((8.025,-2.129,4.101,8.005,-9.523,2.933),
            (1.751,-1.888,4.128,-.161,-10.869,2.928),
            (-3.344,-1.932,4.126,-3.726,-10.056,2.935))
    # As the cable falls the lamps become smaller. Shorten the drop and
    # fringe together, keeping the cap below the wire and the tail above
    # the pedestrian envelope. The last hook stops short of the lamppost.
    fixtures={1:(.164,.428,1.),4:(.219,.428,1.),7:(.148,.254,.73),10:(.124,.219,.46)}
    for row,(x1,y1,z1,x2,y2,z2) in enumerate(points):
        offsets={9:-.14,10:-.6}
        if row==0:
            offsets.update({1:.72,2:.39})
        def trace(t):
            return (x1+t*(x2-x1)+.093*math.sin(math.pi*t),y1+t*(y2-y1),
                    z1+(z2-z1)*t-.426*math.sin(math.pi*t))
        last=trace(.0)
        for i in range(1,16):
            # The first light must hang beyond the projecting TEA blade.
            # Let the neighbouring pennant share the shift along the catenary.
            p=trace((i+offsets.get(i,.0))/15.)
            m.beam(last,p,.022,m.bronze,n=6)
            last=p
            if i in fixtures:
                r,drop,tassel=fixtures[i]
                z=p[2]-drop
                m.beam(p,(p[0],p[1],z+.091),.012,m.bronze,n=6)
                paper(m,p[0],p[1],z,r,m.warm if (i+row)%3 else m.amber,tassel)
            elif i<11:
                q=m.moved(*p,yaw=5.+row*3.)
                q.beam((.0,.0,.0),(.0,.0,-.173),.013,m.brass,n=6)
                q.elevation(.0,.0,-.299).box(.0,.0,.0,.151,.279,.014,
                      (m.fabric,m.wine,m.linen,m.orange)[i%4],cut=.016)
                q.box(.0,-.009,-.319,.043,.009,.127,m.brass)
    # Copper tips and eaves; long bronze shade ribs across the stem wall.
    for u in (-7.931,-6.823,-5.714,-4.64,-3.551,-2.434,2.434,3.551,4.64,5.714,6.823,7.931):
        m.beam((u,-.15,3.447),(u,-2.142,3.758),.071,m.wood)
        m.beam((u,-.151,3.327),(u,-1.519,3.699),.049,m.brass)
    m.box(.0,-2.142,3.818,17.612,.196,.167,m.bronze)
    for i in range(57):
        x=(i-28)*.302
        m.beam((x,-.162,3.692),(x,-2.087,3.836),.238,m.timber if i%4 else m.wood,depth=.07)
    # Alternate planes so each rain-chain link threads both neighbours.
    # Mount outside the bronze post collar and into the existing drain.
    for side in (-1.,1.):
        q=m.moved(8.887*side,-1.649,.0)
        q.beam((-.266*side,.0,3.629),(.03*side,.0,3.629),.052,m.bronze)
        for j in range(16):
            q.moved(yaw=90.*(j%2)).elevation(.0,.0,.236+.218*j).ring(
                .0,.0,.0,.075,.131,.019,.024,m.bronze,16)
        q.drum(.0,.0,.074,.181,.181,.136,m.bronze,n=20)
        q.drum(.0,.0,.141,.156,.156,.017,m.black,n=20)


def column(m):
    # Approximate the measured taper of the concrete girder to within
    # two centimetres. Wrapping the rivets in the panel keeps every
    # corner tight to the old form, clear of the service drain.
    q=m.moved(-8.29,-6.49,.0,yaw=-44.077)
    def frame(t):
        return 2.30+.311*t,2.101-.201*t
    def fill(z):
        return (z+5.21)/11.958
    for z,w,h,mat in ((.21,.071,.26,m.bronze),(.451,.057,.082,m.brass),(.62,.047,.133,m.wood),
                      (2.84,.056,.061,m.brass),(3.071,.106,.201,m.wood),(3.244,.081,.052,m.brass),
                      (5.923,.052,.113,m.bronze),(6.303,.095,.193,m.graphite)):
        x,y=frame(fill(z))
        q.box(.0,.0,z,x+2.*w,y+2.*w,h,mat,cut=.062)
    for i in range(4):
        r=q.moved(yaw=i*90.)
        pennants.hang(r,i,teafront.badge)
        for side in (-1.,1.):
            for j in range(3):
                a=side*(.801+j*.053)
                def post(h):
                    u,v=frame(fill(h))
                    return (a,-.5*(v if i%2==0 else u)-.023,h)
                r.beam(post(.513),post(6.256),.036,m.brass if j==1 else m.bronze,n=6)
        x,y=frame(fill(4.226))
        depth=y*.5 if i%2==0 else x*.5
        r.box(.0,-depth-.036,4.506,.629,.119,2.221,m.cobalt)
        r.box(.0,-depth-.099,4.484,.131,.073,2.098,m.warm)


def paving(m):
    from .streets import grid
    # Survey of the east-west pedestrian passage, including its exact
    # 0.10 m shoulder and central copper conduit. The steam vent stays open.
    for s in (-1.,1.):
        y=-4.+s*2.261
        for j in range(31):
            x=-24.58+j*1.414
            m.box(x,y,.107,1.397,.351,.014,TILE if j%5==0 else MARBLE)
            m.box(x,y,.119,.142,.296,.012,m.bronze)
            if j%5==0:
                m.box(x,y,.129,.061,.259,.017,m.warm)
        for j in range(29):
            x=-24.481+j*1.499
            if -4.49<x<-2.09:
                continue
            m.box(x,-4.+s*1.113,.027,.032,1.746,.009,m.bronze)
        for x in (-19.441,-13.864,-5.168,4.938,10.679,16.279):
            grid(m.moved(.0,.0,.019),x,-4.+s*1.533,1.196,3)
        m.box(-3.104,-4.+s*.357,.028,44.591,.069,.009,m.bronze)
    for x in (-16.939,-10.696,-1.096,7.224,14.71):
        q=m.moved(x,-4.,.04)
        q.drum(.0,.0,.002,.185,.185,.009,m.brass,n=24)
        q.drum(.0,.0,.011,.158,.158,.009,m.graphite,n=24)
        q.ring(.0,.0,.021,.107,.107,.016,.009,m.brass,20)


def interior(m):
    ceiling(m)
    china(m)
    display(m)


def garden(m):
    pergola(m)
    column(m)
    paving(m)


def lights():
    for x in (-5.512,5.512):
        yield lamp((x,-.739,3.129),(x,-.09,.852),(3.222,.127),2120,3.344,GOLD)
    yield lamp((.0,-1.863,3.392),(.0,-.173,3.416),(3.964,.206),1580,3.028)
    yield lamp((-.039,.604,3.231),(-.037,1.846,.622),(2.41,.147),2980,4.348)
    for x,w in ((1.711,5.31),(-5.14,3.281),(6.513,2.856)):
        yield lamp((x,7.737,3.105),(x,8.211,1.331),(w,.221),2730,3.681)
    yield lamp((-4.726,1.365,2.489),(-4.726,1.312,.989),(3.481,.285),1210,2.783)
    for x in (1.162,2.016):
        yield lamp((x,5.674,3.341),(1.715,6.831,1.467),(.311,.347),1310,3.131)
    for x,y in ((8.021,-4.226),(1.247,-4.432),(-3.336,-4.477)):
        yield lamp((x,y,2.976),(x-.266,y,.341),(.31,.295),1010,3.993,GOLD)

