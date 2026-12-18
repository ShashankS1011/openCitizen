"""The port's calendar. Machined rings and a meridian arm over a stepped tidal gauge."""
from math import cos, radians, sin, tau

import numpy as np

from ..harbour.metal import bend, CONCRETE, GRATE, STONE
from ..waterfront_mesh import oval


def turned(m, profile, finish, n=56, solid=False):
    m.loft([oval(0,0,z,r,r,n) for z,r in profile],finish,solid)


def recess(m,r,top,bottom,a,b,hue,count=13):
    """Arc of paving or seating, split where the drains leave the rim."""
    def pt(d,t,h):
        return d*cos(t),d*sin(t),h
    inn,out=r
    rows = [[pt(d,t,h) for h,d in ((bottom,inn),(bottom,out),(top,out),(top,inn))]
            for t in np.linspace(radians(a),radians(b),count)]
    # Traversal follows increasing azimuth. The section normal faces tangent.
    m.loft([q[::-1] for q in rows],hue)


def bench(m, r, bands=6, visible=None):
    # Backed by the raised curb, seated on a dark metal drum. Every plank
    # spans the two stainless carrier rails.
    arc=360/bands
    for k in range(bands):
        if visible and k not in visible:
            continue
        a=m.moved(yaw=arc*k)
        for q in (.16,.50):
            recess(a,(r+q-.057,r+q+.057),.414,.324,1.,arc-1.,m.steel)
        for i in range(3):
            lo=r+.074+i*.172
            recess(a,(lo,lo+.158),.49,.399,1.5,arc-1.5,m.wood if i==1 else m.timber)
        for t in (3.,arc*.5,arc-3.):
            leg=a.moved(yaw=t)
            leg.box(r+.33,0,.272,.397,.167,.226,m.tire,cut=.028)
            leg.box(r+.33,0,.187,.464,.197,.088,m.bronze,cut=.021)
            for q in (.163,.503):
                leg.drum(r+q,0,.49,.018,.018,.009,m.steel,9)
        for t in (2.17,arc-2.17):
            a.moved(yaw=t).box(r+.32,0,.479,.546,.035,.041,m.bronze)
        a.box(r+.26,0,.21,.67,.147,.363,m.graphite,cut=.043)
        a.box(r+.552,0,.355,.091,.152,.132,m.bronze,cut=.031)
        a.box(r+.601,0,.366,.01,.09,.052,m.warm)


def shoreline(m):
    turned(m,[(-.39,4.31),(.043,4.31),(.135,4.215),(.174,4.21)],CONCRETE,88)
    turned(m,[(.124,3.62),(.529,3.61),(.661,3.54)],STONE,80)
    m.ring(0,0,.057,4.316,4.316,.024,.047,m.bronze,88)
    m.ring(0,0,.174,4.186,4.186,.045,.018,m.steel,88)
    m.ring(0,0,.266,3.685,3.685,.193,.21,m.tire,80)
    m.ring(0,0,.642,3.643,3.643,.271,.081,m.bronze,80)
    m.ring(0,0,.671,3.6,3.6,.123,.078,m.brass,80)
    bench(m,3.601,8)
    m.drum(0,0,.662,3.416,3.416,.018,m.cobalt,80)
    for k in range(32):
        q=m.moved(yaw=360*k/32)
        q.box(3.578,0,.713,.171,.016,.012,m.steel)
        q.box(3.179,0,.672,.212 if k%4 else .38,.029,.019,m.brass)
        q.drum(3.248,0,.688,.044,.044,.038,m.tire,10)
        q.drum(3.248,0,.707,.025,.025,.014,m.warm,10)
    for i,r in enumerate((3.394,3.093,2.719,2.05,1.468)):
        m.ring(0,0,.677,r,r,.025 if i else .061,.022,m.steel if i%2 else m.bronze,88)
    m.drum(0,0,.703,.772,.772,.101,m.tire,48)
    m.drum(0,0,.755,.674,.674,.099,m.brass,48)
    for t in range(5):
        m.ring(0,0,.804,.576-.091*t,.576-.091*t,.028,.025,m.tire,48)
    m.drum(0,0,.817,.164,.164,.05,m.cyan,32)
    # Simple rounded collision for the continuous stone and seat.
    m.drum(0,0,.031,4.291,4.291,.264,-1,36,True)
    m.drum(0,0,.304,4.18,4.18,.33,-1,36,True)
    m.drum(0,0,.56,3.603,3.603,.231,-1,36,True)


def spindle(m):
    """North/south trunnions carry the arm. Its coaxial star is threaded through
    the central hub, and the sundial bends back to clear both bearing races.
    """
    for a in (m,m.moved(yaw=180)):
        turned(a.moved(x=2.61),[(.59,.628),(.764,.628),(.899,.537),
                                  (1.32,.506),(1.49,.428)],m.tire,32)
        a.ring(2.61,0,.87,.593,.593,.091,.144,m.brass,32)
        curve=[(2.61,0,1.16),(2.63,0,1.54),(2.86,0,2.14),
               (3.25,0,2.95),(3.56,0,3.78),(3.74,0,4.69),
               (3.81,0,5.58),(3.82,0,6.55),(3.74,0,7.33),
               (3.54,0,8.09),(3.08,0,9.28),(2.08,0,10.97)]
        widths = [.81,.835,.76,.715,.574,.55,.57,.618,.443,.372,.296,.117]
        thickness=[.741,.74,.634,.563,.481,.395,.36,.45,.361,.337,.229,.099]
        bend(a,curve,widths,thickness,STONE,along=(0,1,0),cut=.038)
        for j in (-1,1):
            rail=[(x,j*w*.49,z) for (x,_,z),w in zip(curve,widths)]
            bend(a,rail,.086,.131,a.bronze,along=(0,1,0),cut=.015)
            highlight=[(x,j*w*.49+.043*j,z) for (x,_,z),w in zip(curve,widths)]
            bend(a,highlight,.016,.029,a.warm,along=(0,1,0))
        for i in range(1,5):
            a.beam(curve[i-1],curve[i],.64,-1,solid=True)
            x,y,z=curve[i]
            a.beam((x,-.46,z),(x,.46,z),.19,a.graphite,n=18)
            for j in (-1,1):
                a.beam((x,.446*j,z),(x,.493*j,z),.141,a.brass,n=16)
        arm=a.section(3.36,0,6.29)
        arm.drum(0,0,.263,.351,.351,.699,m.graphite,36)
        arm.drum(0,0,.542,.414,.414,.211,m.brass,36)
        arm.drum(0,0,.654,.341,.341,.094,m.tire,36)
        arm.ring(0,0,.697,.287,.287,.024,.034,m.cyan,36)
        arm.drum(0,0,.717,.149,.149,.126,m.steel,24)
        a.beam((.586,0,6.29),(3.513,0,6.29),.132,m.slate,n=12)
        for t in (.868,1.247,2.58,2.764):
            a.section(t,0,6.29).drum(0,0,0,.105,.105,.155,m.brass,14)
    ring=m.elevation(0,0,6.29)
    ring.ring(0,0,0,3.49,3.49,.291,.415,m.graphite,96)
    ring.ring(0,0,0,3.505,3.505,.08,.362,m.steel,96)
    for j in (-1,1):
        ring.ring(0,0,j*.21,3.465,3.465,.067,.051,m.brass,96)
        ring.ring(0,0,j*.202,3.232,3.232,.053,.045,m.bronze,96)
        for t in range(120):
            tick=ring.moved(yaw=3*t)
            tick.box(3.313,0,j*.213,.142 if t%5==0 else .064,
                     .044 if t%5==0 else .023,.046,m.warm if t%5==0 else m.steel)


def pearl(m,r,finish,n=24):
    # A spun ellipsoid with a tiny flat at either pole for the dowel.
    turned(m,[(r*sin(t),r*cos(t)) for t in np.linspace(-1.488,1.488,15)],finish,n)


def calendar(m):
    shoreline(m)
    spindle(m)
    core=m.moved(z=6.29)
    pearl(core,.824,m.brass,48)
    core.ring(0,0,0,.875,.875,.074,.093,m.bronze,56)
    core.ring(0,0,0,.883,.883,.042,.035,m.warm,56)
    core.ring(0,0,-.761,.344,.344,.105,.121,m.bronze,32)
    core.drum(0,0,-.805,.259,.259,.082,m.warm,32)
    for i in range(24):
        q=core.moved(yaw=15*i)
        meridian=[(.827*cos(t),0,.827*sin(t)) for t in np.linspace(-1.47,1.47,17)]
        bend(q,meridian,.031,.039,m.steel if i%2 else m.warm,along=(0,1,0),sides=7)
    for angle,r,shift,hue,moon in [(-24,2.822,58,m.bronze,m.hull),(38,2.149,212,m.brass,m.cobalt),
                                     (-62,1.561,318,m.steel,m.orange)]:
        a=radians(angle)
        # The axle is shared by all three tilted orbits.
        from ....world.orbital_decks.parts import Part
        plane=Part(m.mesh,
                   lambda x,y,z:core.pt(x,y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)),m.flip)
        plane.ring(0,0,0,r,r,.076,.059,hue,84)
        plane.ring(0,0,0,r,r,.078,.059,-1,32,True)
        plane.ring(0,0,0,r+.008,r+.008,.03,.022,m.lit,84)
        for step in (shift,shift+180):
            arm=plane.moved(yaw=step)
            hub=arm.moved(x=r-.037)
            pearl(hub,r*.103 if step==shift else r*.058,moon if step==shift else m.bronze)
            if step==shift:
                hub.ring(0,0,0,r*.129,r*.129,r*.035,.018,m.silver,32)
            for side in (-1,1):
                t=radians((14 if step==shift else 8)*side)
                arm.drum(cos(t)*(r-.037),sin(t)*(r-.037),0,.064,.064,.161,m.steel,12)
    # A solid cylindrical blocker would fill walkable space between
    # the two pylons. Keep the span and its trunnions hollow instead.
    core.elevation().ring(0,0,0,3.48,3.48,.28,.402,-1,48,True)
    core.drum(0,0,0,.783,.783,1.39,-1,18,True)
    core.beam((-3.88,0,0),(3.88,0,0),.125,-1,solid=True,n=8)


def lamps():
    return [dict(id='ripples',kind='rect',priority=2,point=[0.,0.,5.434],axis=[1.,0.,0.],
                 aim=[0.,0.,-1.],width_m=.62,height_m=.43,lumens=2540,reach_m=6.76,
                 colour=[1.,.52,.209])]
