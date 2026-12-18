"""Fitted opaline reflectors, drawn and aimed in one coordinate system.

The six terminals and brackets in the reading room sit on the actual
gallery soffit, timber ribs and ferry's wrought saddles. Only these
five small, unrimmed diffusers get a light. They supplement the existing
bounded pools. No directional light, environment or camera changes.
"""
from __future__ import annotations

import math

from Tools.world.orbital_decks.parts import Part

from ..conservation.detail import SHELL, lamp
from ..guesthouse.layout import at
from ..reading.forms import line, washer
from ..reading.packet import HANG, ANCHORS


def panels():
    # Orient +Z along the emitted cone, +X along the long side.
    # Each point lies 24 mm in front of its opal lens.
    # The north pair overlap at the standing readers. The broad cutoff
    # reaches the tilted card on the atlas table without a sixth light.
    yield lamp((-8.349,11.131,3.823),(-8.349,10.387,2.741),(.824,.233),1610,5.32,SHELL)
    tilt=math.atan2(1.351,1.61)
    yield lamp((-9.727,9.032,4.069),(-8.117,10.383,2.596),(1.024,.209),
               2620,5.43,(.876,.948,1.),(-math.sin(tilt),math.cos(tilt),.0))
    yield lamp((-8.811,2.286,3.824),(-10.364,2.286,1.848),(1.794,.245),
               3060,3.817,SHELL,(.0,1.,.0))
    yield lamp((-11.424,1.843,7.539),(-13.493,1.843,4.051),(7.684,.193),
               15840,7.986,SHELL,(.0,1.,.0))
    a=math.radians(HANG[3])
    yield lamp(at(HANG,(.0,2.086,2.547)),at(HANG,(.0,.252,.071)),(3.412,.222),
               6910,4.597,SHELL,(math.cos(a),math.sin(a),.0))


def frame(m,f):
    x=f["axis"]
    z=f["aim"]
    y=(z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0])
    return Part(m.mesh,lambda u,v,h:m.pt(*(p+a*u+b*v+c*h
                                         for p,a,b,c in zip(f["point"],x,y,z))),m.flip)


def opal(m,w,d,section,colour):
    # In section the glass rolls over a pear-shaped metal shell.
    # The skirt is open to the acoustic lining and the ends are thicker
    # than the visible central fin. Angled surfaces catch the floor bounce.
    lip=.017 if section else .029
    b=d*.5
    ends=((-w*.5-.156,.27),(-w*.5-.112,.71),(-w*.5-.057,.957),
          (-w*.5+.066,1.),(.0,1.034),(w*.5-.066,1.),
          (w*.5+.057,.957),(w*.5+.112,.71),(w*.5+.156,.27))
    profile=((-1.,-.047),(-1.012,-.059),(-.86,-.107),(-.401,-.166),
             (.113,-.169),(.946,-.132),(1.061,-.071),(1.01,-.047))
    def shaped(points,dx=.0,extension=.0):
        return [[(x+math.copysign(extension,x) if x else x,t*s*(b+lip+dx),-.052+s*(z+.052))
                 for t,z in points]for x,s in ends]
    m.loft(shaped(profile),m.bronze)
    m.loft(shaped(((-.968,-.055),(.968,-.055),(.92,-.036),(-.92,-.036)),
                  dx=-.013,extension=.003),m.brass)
    m.box(.0,.0,-.048,w+.006,d,.048,m.white if colour else m.warm,
          cut=d*.36,segments=3)
    for sign in (-1.,1.):
        points=[(x,sign*(b+lip)*s,-.048)for x,s in ends]
        line(m,points,.018,m.brass)
        for row in range(3 if section else 1):
            w0=w*(.439-.088*row)
            m.beam((-w0,sign*(b*.969+.009),-.061-row*.006),
                   (w0,sign*(b*.969+.009),-.061-row*.006),.009,m.cobalt)
    # Recessed access panels and end-grain on the non-luminous rear.
    m.box(.0,-.035,-.169,w-.193,.109,.041,m.cobalt,cut=.024,segments=2)
    for x in (w*.5-.145,-w*.5+.145):
        m.box(x,.0,-.17,.047,.16,.051,m.brass,cut=.013)
    m.box(.0,-.034,-.192,w*.64,.009,.008,m.hull)
    if not section:
        # A second rolled reflecting fin with a fine rolled lip.
        arch=[(x,(1.49-s)*-.29,-.137*s) for x,s in ends]
        for k,(a,c) in enumerate(zip(arch,arch[1:])):
            p,q=ends[k],ends[k+1]
            u,v=(p[0],(p[1]-.05)*.178,-.097),(q[0],(q[1]-.05)*.178,-.097)
            # A folded wing lies behind the light. It never covers the lens.
            l0,l1=(a[0],a[1]-.066,a[2]-.111),(c[0],c[1]-.066,c[2]-.111)
            m.face((u,v,l1,l0),m.hull)
            m.face([(x,y,h-.015) for x,y,h in (u,l0,l1,v)],m.cobalt)
            m.beam(l0,l1,.023,m.brass,n=6)
        for sign in (-1.,1.):
            m.beam((sign*w*.461,-.062,-.112),
                   (sign*w*.442,-.201,-.233),.016,m.brass)
    for edge in (-1.,1.):
        m.box((w*.5+.093)*edge,.0,-.08,.044,d*.934,.114,m.graphite,
              cut=.014,segments=2)
        washer(m,(w*.5+.093)*edge,.0,-.017,.028)


def socket(m,x,y,z):
    m.drum(x,y,z,.074,.074,.052,m.bronze,14)
    m.drum(x,y,z-.027,.061,.061,.018,m.brass,14)
    m.drum(x,y,z-.061,.043,.043,.064,m.graphite,12)


def harp(m,a,b,depth=.021):
    m.beam(a,b,depth,m.bronze,n=8)
    for t in (.03,.924):
        x,y,z=(i+(j-i)*t for i,j in zip(a,b))
        m.drum(x,y,z,depth*.99,depth*.99,.043,m.brass,10)


def hang(m,fixture,i):
    q=frame(m,fixture)
    w,d=fixture["width_m"],fixture["height_m"]
    opal(q,w,d,i>2,i in (1,4))
    if i==0:
        # End of the joist at the north map. One swivel, two clevises.
        x,y=-8.349,11.324
        socket(m,x,y,4.55)
        m.drum(x,y,4.317,.037,.037,.443,m.bronze,12)
        m.drum(x,y,4.088,.068,.068,.081,m.brass,14)
        for s in (-1.,1.):
            q0=q.pt(s*.314,.0,-.161)
            m.beam((x,y,4.115),q0,.041,m.bronze)
            m.beam((x,y,4.315),q0,.013,m.brass,n=6)
    if i==1:
        # Elastic suspension in a separate bay of the slatted mezzanine.
        for sign in (-1.,1.):
            target=q.pt(sign*.38,-.035,-.166)
            x,y=target[:2]
            y=6.89+.357*round((y-6.89)/.357)
            socket(m,x,y,4.823)
            harp(m,(x,y,4.796),target,.015)
    if i==2:
        # Two fine falls to a sling on the ninth timber, outside the table sightlines.
        for sign in (-1.,1.):
            yy=2.286+.707*sign
            socket(m,-8.811,yy,8.916)
            target=q.pt(.707*sign,-.031,-.164)
            harp(m,(-8.811,yy,8.901),target,.013)
            m.beam((-8.811,yy,4.461),q.pt(.707*sign,.121,-.102),.014,m.brass)
    if i==3:
        # Thirteenth acoustic slat. The wall wash also covers the
        # newly hung enamel panel between the atlas and mezzanine.
        for s in (-1.,1.):
            a=q.pt(s*2.857,.0,-.114)
            x,y=-11.355,a[1]
            socket(m,x,y,8.817)
            harp(m,(x,y,8.746),a,.024)
            m.beam(a,q.pt(s*3.087,.096,-.072),.029,m.brass)
    if i==4:
        # The yoke is a separate rail across the stair-facing lifting
        # tackle. No bar cuts the name or the windows of the ferry.
        rig=m.moved(*HANG)
        for x,y in ANCHORS:
            if y<.0:
                continue
            top=(x,y,2.906)
            rig.box(*top,.14,.124,.202,m.bronze,cut=.019)
            rig.box(x,y,2.838,.159,.149,.035,m.brass,cut=.03)
            to=q.pt(x,.0,-.107)
            m.beam(rig.pt(*top),to,.066,m.bronze,depth=.097)
            m.beam(rig.pt(x,y,3.358),to,.022,m.brass,n=8)
            rig.box(x,y,3.358,.176,.114,.076,m.graphite,cut=.021)
            for r in (-1.,1.):
                rig.drum(x+.037*r,y,3.407,.022,.022,.028,m.brass,10)


def build(m):
    for i,f in enumerate(panels()):
        hang(m,f,i)
