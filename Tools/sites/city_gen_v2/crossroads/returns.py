"""Upper lanterns and the back of the entrance, viewed from the reading floor."""
from __future__ import annotations

from .. import quiet_signs
from .channels import cubic, ribbon


def lamp(m):
    # The original eleven pilaster slats are on 168 mm centres. Three
    # short saddles land on the centre slat and into the stone behind it.
    for z in (-1.534,.0,1.534):
        m.box(.0,-.116,z,.114,.289,.159,m.bronze,cut=.021)
        m.box(.0,-.173,z,.223,.044,.049,m.brass)
    m.box(.0,-.208,.0,.103,.111,3.953,m.bronze,cut=.032,segments=2)
    # Tapered crystal lantern and the dark top and bottom sockets.
    m.taper(.0,-.239,.0,.269,.154,.054,
            ((-1.202,.052),(-.889,.006),(.748,.0),(1.08,.046)),m.warm,n=3)
    for z,w in ((-1.209,.263),(1.084,.297)):
        m.drum(.0,-.236,z,w*.5,.094,.099,m.bronze,16)
        m.drum(.0,-.236,z,w*.55,.106,.027,m.brass,16)
    for side in (-1.,1.):
        q=m.moved(side=side)
        frame=q.elevation(y=-.187)
        edge=cubic((.0,-1.873),(.55,-.853),(.781,.561),(.0,1.842),19)
        ribbon(frame,edge,.052,.098,m.brass)
        # Bent vanes run back to separate wall strips. Adjacent blades
        # leave the fluted wall visible from the other side of the hall.
        for i,x in enumerate((.168,.336,.504)):
            start=-1.462+.362*i
            stop=1.278+.338*i
            blade=q.moved(x,-.146,.0,yaw=-16.-8.*i)
            blade.taper(.0,.0,start,.066,.133,.011,
                        ((.0,.022),(.204,.0),(stop-start-.224,.0),(stop-start,.022)),
                        m.wood if i==1 else m.bronze,n=1)
            for z in (start+.217,stop-.24):
                q.box(x,-.079,z,.06,.189,.059,m.brass)
    tip=m.elevation(y=-.273)
    for z in (-1.869,1.857):
        tip.drum(.0,z,.0,.095,.095,.14,m.brass,16)
        tip.drum(.0,z,.069,.064,.064,.064,m.wood,12)


def build(m):
    for s in (-1.,1.):
        lamp(m.moved(s*13.957,-6.744,5.524,yaw=-90.*s))
    # Keep the lower reveal clear behind the hanging ferry. The internal
    # lettering is in the high part of the original limestone return.
    q=m.moved(.0,-8.426,7.813,yaw=180.)
    for z in (-.701,-.481,.0):
        q.box(.0,-.089,z,3.386,.124,.046,m.bronze)
        for x in (-1.577,-.606,.606,1.577):
            q.box(x,-.051,z,.061,.164,.093,m.brass)
    quiet_signs.on(q.elevation(y=-.123),"ARDEN LIBRARY",3.651,.637,.045,m.brass)
    # A linen plate caught between the two lower rails.
    quiet_signs.on(q.elevation(y=-.122,z=-.591),"CIVIC READING ROOM",3.53,.206,.05,
                   m.cobalt,look="enamel",coat="linen")
    for side in (-1.,1.):
        g=q.moved(side=side)
        spring=cubic((2.278,-1.916),(2.321,.633),(1.827,.857),(.0,.857),18)
        ribbon(g.elevation(y=-.124),spring,.079,.139,m.bronze)
        ribbon(g.elevation(y=-.196),spring,.027,.04,m.brass)
        for x,z in ((2.261,-1.447),(2.141,-.161),(.968,.813)):
            g.box(x,-.084,z,.121,.229,.159,m.bronze,cut=.032)

