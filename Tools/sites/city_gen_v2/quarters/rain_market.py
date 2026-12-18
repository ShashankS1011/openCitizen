"""Folded tents at the meeting point of two interior passages.

All four shoes engage the roof plates of the adjacent stalls. The narrowest
counters are only 1.2 m deep. Nothing crosses a stall front below the roof.
The bottom of each lamp is above a 3.6 m pedestrian clearance.
"""
from math import cos, sin, tau

import numpy as np

from ..harbour.metal import bend, skin, pin
from .rain_calendar import turned


def foot(m):
    m.taper(0,0,4.244,.531,.55,.072,[(0.,0.),(.145,.008),(.239,.102)],m.tire)
    m.box(0,0,4.419,.506,.534,.053,m.brass,cut=.072)
    for j in (-1,1):
        for k in (-1,1):
            pin(m,.156*j,.166*k,4.457,.041)
    m.drum(0,0,4.659,.118,.118,.606,m.slate,12)
    for z in (4.51,4.724,4.911):
        m.drum(0,0,z,.141,.141,.065,m.bronze,16)
    m.ring(0,0,4.685,.137,.137,.027,.103,m.warm,16)
    m.box(0,0,4.949,.315,.329,.222,m.graphite,cut=.062)
    m.box(0,0,4.61,.276,.293,.695,-1,True)


def vent(m,colour):
    m.ring(0,0,5.817,.675,.675,.224,.27,m.graphite,40)
    m.ring(0,0,5.941,.718,.718,.228,.069,m.brass,40)
    m.ring(0,0,5.677,.632,.632,.134,.058,m.steel,40)
    m.drum(0,0,5.904,.146,.146,.151,m.slate,24)
    m.drum(0,0,5.96,.089,.089,.081,m.brass,16)
    for j in range(10):
        q=m.moved(yaw=j*36.)
        q.beam((.034,.052,5.913),(.491,-.11,5.861),.194,m.steel,.042)
        q.box(.566,0,5.932,.167,.083,.112,m.tire,cut=.016)
    # Chain hanger, split diffusion fins and shade. A step back in each
    # flange leaves a shadow line on the body even under flat skylight.
    for side in (-1,1):
        q=m.moved(x=.517*side)
        q.box(0,0,5.688,.217,.279,.188,m.tire,cut=.068,segments=2)
        q.beam((0,0,5.66),(-.19*side,0,4.369),.041,m.bronze,n=9)
    turned(m.moved(z=4.026),[(.232,.465),(.268,.483),(.333,.397),(.35,.342),
                                (.54,.241),(.588,.112)],colour,36)
    m.ring(0,0,4.287,.492,.492,.083,.067,m.bronze,36)
    m.drum(0,0,4.119,.347,.347,.372,m.warm,36)
    m.ring(0,0,3.939,.371,.371,.147,.063,m.brass,36)
    for i in range(12):
        m.moved(yaw=i*30.).beam((.425,0,4.295),(.342,0,3.923),.033,m.bronze,n=6)
    m.drum(0,0,4.198,.37,.37,.572,-1,14,True)
    m.drum(0,0,5.806,.658,.658,.312,-1,20,True)


def panel(m,tint):
    # Quadrant facing -Y. Radial coordinates pass continuously through
    # both diagonal seams with the same endpoints. No pinched centre cap.
    def sail(u,t):
        r=.513
        x=r*sin(u*tau/8)
        y=-r*cos(u*tau/8)
        k=sin(t*np.pi)
        return (x*(1-t)+u*2.39*t,
                y*(1-t) - t*(2.39-.533*(1-u*u)),
                5.836-.846*t-.419*k*(1.-.96*u*u)-.367*t*(1.-u*u)
                + .035*k*cos(2*np.pi*u))
    # Going from the outer ring to the inner ring gives a positive face.
    for j in range(8):
        start=-1.+j*.25
        grid=[[sail(u,t) for u in np.linspace(start,start+.25,5)] for t in np.linspace(1,0,13)]
        skin(m,grid,.036,m.linen if j in (1,6) else tint)
        if j!=0:
            seam=[sail(start,t) for t in np.linspace(0,1,13)]
            bend(m,seam,.045,.066,m.bronze,cut=.01)
    coarse=[[sail(u,t) for u in np.linspace(-1.,1.,5)] for t in np.linspace(1,0,5)]
    skin(m,coarse,.085,-1,True)
    edge=[sail(u,1.) for u in np.linspace(-1.,1.,27)]
    bend(m,edge,.106,.128,m.tire,along=(0.,1.,0.),cut=.027)
    bend(m,[(x,y,z-.07) for x,y,z in edge],.059,.033,m.warm,along=(0.,1.,0.))
    frame=[sail(1.,t) for t in np.linspace(1,0,11)]
    bend(m,frame,.173,.182,m.slate,cut=.043)
    bend(m,[(x,y,z+.088) for x,y,z in frame],.082,.061,m.brass,cut=.011)
    m.beam((2.39,-2.39,4.692),(.429,-.429,5.745),.101,m.graphite,n=10)
    # A tied cable dips below the side rail without meeting the lamp.
    cord=[(1.996*t,-1.9-.112*t*t,4.011+.614*t*t) for t in np.linspace(-1.,1.,25)]
    bend(m,cord,.034,.034,m.tire,along=(0.,1.,0.),sides=8)
    for j in (-1,1):
        m.beam((j*1.996,-2.012,4.625),(j*2.39,-2.39,4.847),.043,m.tire,n=8)
    for i in range(-3,4):
        t=i*.281
        x,y,z=1.996*t,-1.9-.112*t*t,4.011+.614*t*t
        m.drum(x,y,z-.05,.042,.042,.166,m.steel,8)
        m.drum(x,y,z-.153,.067,.067,.117,m.lit,12)
        m.ring(x,y,z-.132,.079,.079,.024,.045,m.bronze,12)


def tent(m, fabric):
    vent(m,m.bronze if fabric=='wine' else m.cobalt)
    for i in range(4):
        a=m.moved(yaw=i*90)
        foot(a.moved(2.39,-2.39))
        panel(a,getattr(m,fabric))


def awning(m):
    tent(m,'wine')


def ocean(m):
    tent(m,'blue')


def lights(cool):
    return [dict(id='crossing',priority=3,point=[0.,0.,3.891],aim=[0.,0.,-1.],
                 axis=[1.,0.,0.],width_m=.445,height_m=.445,reach_m=6.28,
                 lumens=1760,colour=[1.,.71,.52] if cool else [1.,.505,.248])]

