"""Architectural joinery for curved and battered Meridian tower envelopes.

A bay faces -Y at y=0 in the local frame. Deep light shelves stay above a
3.6 m clear height. Lower trims follow the actual slope of the masonry.
"""
from __future__ import annotations

import math

from Tools.world.orbital_decks.parts import Part

from .panes import window


def battered(p,offset,slope=0.,datum=0.):
    """Follow an inward taper in the outward building normal."""
    return Part(p.mesh,lambda x,y,z:p.pt(x,y-offset+(z-datum)*slope,z),p.flip)


def chord(p,radius,span,theta,inside=False):
    a=math.radians(theta)
    extent=math.radians(span)*.5
    r=math.cos(extent)*radius
    q=p.moved(math.sin(a)*r,-math.cos(a)*r,yaw=theta+(180. if inside else 0.))
    return q,2*math.sin(extent)*radius


def crest(p,x,y,z,r,lit=True):
    """Navigators' insignia. Two tide lines passing through an open compass."""
    q=p.elevation(x,y,z)
    q.drum(0,0,0,r,r,r*.292,p.graphite,n=36)
    q.ring(0,0,r*.157,r*.953,r*.953,r*.063,r*.061,p.brass,32)
    q.ring(0,0,r*.168,r*.811,r*.811,r*.026,r*.046,p.steel,32)
    q.drum(0,r*.329,r*.152,r*.198,r*.198,r*.066,p.warm if lit else p.hull,n=20)
    for j in range(2):
        path=[]
        for n in range(13):
            x=n/6.-1.
            path.append((x*.696*r, (-.089-j*.223+.131*math.sin(math.pi*x))*r, .174*r))
        for a,b in zip(path,path[1:]):
            q.beam(a,b,.051*r,p.brass if j else p.hull,depth=.057*r)


def lobby(p,width,seed,*,service=False):
    """One shop-height bay, two thin lights and recessed graphite reveal."""
    w=width
    if w<2.1:
        raise ValueError("Use a blank pilaster at the return")
    q=p.elevation()
    q.box(0,2.271,.018,w-.024,4.292,.154,p.darkport,cut=.072)
    # Raised skirting, expansion seam and a continuous metal foot.
    for z,h,x,t,coat in ((.193,.18,.118,.126,p.graphite),(.473,.342,.107,.076,p.slate),
                         (.679,.048,.133,.095,p.bronze),(.778,.086,.126,.13,p.wood)):
        p.box(0,-x,z,w-.097,t,h,coat)
    for s in (-1,1):
        v=s*(w*.5-.138)
        p.box(v,-.082,2.213,.209,.168,4.278,p.bronze,cut=.039)
        p.box(v,-.169,2.18,.077,.033,4.181,p.brass,cut=.012)
        p.box(v,-.196,2.974,.032,.032,1.412,p.lit)
        p.box(v,-.13,.331,.247,.181,.616,p.graphite,cut=.063,segments=3)
        for z in (1.32,1.59):
            p.box(v,-.155,z,.232,.102,.082,p.steel,cut=.017)
    if service:
        q.box(0,2.355,.099,w-.529,2.962,.091,p.slate,cut=.177)
        q.rim(0,2.346,.145,w-.631,2.867,.041,.173,.053,p.brass)
        crest(p,0,-.223,2.474,min(w*.242,.783))
        for j in range(6):
            p.box(0,-.219,1.181+j*.071,w*.533,.049,.042,p.graphite,cut=.018)
    else:
        window(p,0,-.103,2.301,w-.505,2.939,(seed*11+1)%16,0 if seed%5 else 1)
        # A real projecting transom occludes the bay and casts a shadow.
        p.box(0,-.127,3.273,w-.467,.062,.076,p.graphite)
        for j in (-1,1):
            x=j*(w-.464)*.324
            p.box(x,-.141,2.305,.046,.067,2.959,p.bronze)
        p.box(0,-.122,3.906,w-.378,.111,.131,p.brass)
        for j in range(3):
            p.box(0,-.133,4.019+.086*j,w-.381,.155,.039,p.wood)
    # A rail below the light tray, on paired consoles tied back to the wall.
    p.box(0,-.305,4.503,w-.063,.928,.246,p.slate,cut=.114)
    p.box(0,-.721,4.531,w-.109,.165,.159,p.bronze,cut=.049)
    p.box(0,-.664,4.374,w*.803,.078,.055,p.lit)
    for s in (-1,1):
        x=s*(w*.5-.337)
        p.beam((x,-.107,3.983),(x,-.719,4.448),.121,p.bronze)
        p.box(x,-.136,4.098,.196,.142,.317,p.graphite,cut=.033)


def transom(p,width,seed,low=4.985,high=8.38):
    """A second glazed level, cantilevered from the heavy base."""
    h=high-low
    z=.5*(high+low)
    p.box(0,-.026,z,width-.054,.41,h+.48,p.cobalt,cut=.096)
    window(p,0,-.241,z,width-.51,h,(seed*5+3)%16,(seed//2)%3)
    for s in (-1,1):
        x=s*(width*.5-.176)
        p.box(x,-.269,z,.172,.497,h+.437,p.bronze,cut=.055)
        p.box(x,-.517,z-.138,.078,.054,h*.623,p.steel)
        p.box(x*.61,-.278,z,.067,.084,h+.192,p.graphite)
    p.box(0,-.204,low-.027,width-.061,.483,.145,p.hull)
    p.box(0,-.234,high+.091,width-.036,.765,.214,p.bronze,cut=.071)
    p.box(0,-.52,high+.218,width-.232,.149,.073,p.brass)


def office(p,x,z,w,h,seed,rail=0,colour=None):
    """An upper bay with an outboard eyebrow. Alternate left/right vents."""
    if colour is None:colour=p.slate
    q=p.moved(x,0,z)
    # Denser mullions and larger cold storage blinds on service levels.
    blind=(seed*seed*7+seed*3+13)%17
    screen=3 if blind==4 else 2 if blind%5==3 else 1 if blind%2 else 0
    window(q,0,-.132,0,w-.281,h-.355,(seed*11+seed//11)%16,screen)
    q.box(0,.011,0,w-.054,.267,h-.039,p.graphite)
    q.box(-w*.5+.106,-.149,0,.149,.236,h-.027,colour)
    q.box(0,-.26,-h*.5+.109,w-.031,.354,.174,colour)
    if seed%7 not in (0,1):
        q.box(w*.154 if seed%2 else -w*.181,-.18,0,.064,.136,h-.114,p.steel)
    if rail:
        q.box(.0,-.336,h*.5-.144,w-.104,.619,.181,p.hull if rail==1 else p.bronze,cut=.069)
        if seed%5==1:
            q.box(.0,-.576,h*.5-.258,w*.628,.042,.069,p.warm)


def ribbon(p,nx,nz,span,bottom,top,seed,*,contrast=False):
    """Recessed window runs between the main vertical piers of a tower."""
    w,h=span/nx,(top-bottom)/nz
    for j in range(nz):
        z=bottom+(j+.5)*h
        rail=(1 if contrast else 2) if j%4==3 or j==nz-1 else 0
        for i in range(nx):
            office(p,(i+.5-nx*.5)*w,z,w,h,seed+i*17+j*7,rail,p.cobalt if contrast else p.slate)
    for i in range(0,nx+1,2):
        x=(i-nx*.5)*w
        p.box(x,-.235,(bottom+top)*.5,.266,.62,top-bottom+.094,
              p.hull if contrast else p.bronze,cut=.073)
        for j in range(0,nz-1,6):
            p.box(x,-.557,bottom+(j+.91)*h,.086,.038,h*.818,p.brass)

