"""A 55-step market street climbing over an existing thoroughfare.

There are two doors off the landings and an independent walk underneath
beside the original stairs. Clear span over the full road, no centre pier.
"""
from __future__ import annotations

import math

from ..capital.motifs import arrow
from .craft import canopy, lanterns, panel, rail, shade
from .plan import (ALLEY, BALCONY, BASE, CLOCK_1, CLOCK_2, DECK, DOWN, END, GOING, LAND,
                   LOFT, REST, SIGN_NAME, START, X, upstairs)

HALF=1.976
RAIL=1.896


def _flight(p,y,z,end,top,n,openings=False):
    depth=(end-y)/n
    dz=(top-z)/n
    height=max(z,top)
    for i in range(n):
        centre=y+(i+.5)*depth
        h=z+dz*(i+(1 if dz>0. else 0))
        p.box(X,centre,h-.144,2*HALF,depth,.288,p.slate,True)
        for j in (-1.,1.):
            p.box(X+j*.929,centre,h-.008,1.833,depth-.015,.029,p.timber,cut=.009)
            p.box(X+j*1.741,centre-.119,h+.009,.124,.036,.011,p.warm)
        side=-1. if dz>=0. else 1.
        p.box(X,centre+side*(depth*.5-.025),h-.018,3.761,.044,.046,p.bronze)
        if not i%3:
            p.box(X,centre+side*depth*.506,h-.067,.878,.021,.021,p.amber)
    # Sloping underside covers each sawtooth and joins steel stringers.
    canopy(p,X,y,z-.119,X,end,top-.119,3.729,p.graphite,.162,True)
    for s in (-1.,1.):
        x=X+s*RAIL
        p.beam((x,y,z-.138),(x,end,top-.138),.197,p.bronze,.381)
        p.beam((x+s*.098,y,z-.143),(x+s*.098,end,top-.143),.028,p.red,.154)
        rail(p,(x,y,z+.096),(x,end,top+.096))
    if not openings:
        return
    p.box(X,end+.5*REST,top-.246,2*HALF,REST,.492,p.graphite,True)
    p.box(X,end+.5*REST,top-.019,3.927,REST-.011,.047,p.timber)
    for x in (X-1.063,X+.572,X+.872,X+1.17):
        p.box(x,end+.5*REST,top+.007,.027,REST-.011,.013,p.brass)
    # The right-hand gap leads directly to an occupied balcony.
    rail(p,(X-RAIL,end,top),(X-RAIL,end+REST,top))
    for side in (-1.,1.):
        support=p.moved(X+side*RAIL,end+.167,LAND)
        h=top-LAND-.25
        support.box(.0,.0,h*.5,.282,.316,h,p.graphite,True)
        support.box(.0,.0,.296,.431,.462,.631,p.slate,True,cut=.062)
        support.box(.0,.0,.439,.461,.473,.059,p.red)
        support.beam((.0,.0,h-1.517),(-side*1.184,.0,h),.152,p.bronze)


def _arch(p,x,y,z,width,h,lit=True):
    for side in (-1.,1.):
        a=x+side*width*.5
        p.box(a,y,z+h*.5,.217,.287,h,p.oxide,True)
        p.box(a,y,z+.317,.311,.38,.634,p.graphite,True,cut=.064)
        p.box(a,y-.157,z+1.963,.082,.036,2.176,p.bronze)
        p.box(a,y-.172,z+1.643,.04,.017,1.558,p.amber if lit else p.blue)
        p.beam((a,y,z+h-1.149),(a-side*.987,y,z+h-.1),.131,p.wood)
        p.beam((a,y,z+h),(x,y,z+h+.509),.17,p.wood)
    p.box(x,y,z+h-.136,width+.556,.257,.264,p.graphite,True)
    p.box(x,y-.131,z+h-.109,width+.666,.037,.079,p.red)


def _gates(p):
    # The clocks are text surfaces, with no planes over the glyphs.
    for i,(x,y,z) in enumerate((CLOCK_1,CLOCK_2)):
        h=LAND if i==0 else DECK
        _arch(p,x,y+.23,h,4.356 if not i else 4.768,z-h+.994)
        q=p.moved(x,y+.176,z)
        panel(q,2.28,.641)
        panel(q.moved(z=.692),4.917,.734,SIGN_NAME if i==0 else "NOODLE LANE",p.white,p.red)
        q.box(.0,.135,.327,4.92,.176,.026,p.brass)
        for s in (-1.,1.):
            f=q.moved(s*1.54,-.126,.0,-17.*s)
            shade(f,.221,.573,p.amber)
            f.drum(.0,.0,.324,.019,.019,.311,p.steel)
        reverse=q.moved(y=.289,z=.653,yaw=180.)
        panel(reverse,4.207,.613,"NEON MARKET STATION" if i==0 else "COAST LINE",p.warm,p.darkport)
        q.box(.0,.307,1.178,5.263,1.53,.184,p.bronze,cut=.078)
        for j in range(20):
            q.box((j-9.5)*.254,.309,1.29,.114,1.488,.104,p.red,cut=.029)


def _cables(p):
    for i,y in enumerate((731.9,738.89,746.27,750.17,754.08,762.41,767.04,771.364,775.051)):
        z=DECK
        if y<END:
            k=int((y-START)//(18*GOING+REST))
            z=LAND+.16*(y-START-REST*k)/GOING
        elif y>=DOWN:
            z=DECK-(y-DOWN)*2.8/(BASE-DOWN)
        width=4.632 if END<y<DOWN else 3.986
        _arch(p,X,y,z,width,4.659 if i%2 else 4.422,i%2==0)
        if i in (3,4):
            # The centre stays clear so the destination and race timer
            # remain readable all the way from the upper landing.
            for side in (-1.,1.):
                q=p.moved(X+side*1.956,y,z+3.642)
                shade(q,.196,.528,p.warm,12)
                q.drum(.0,.0,.416,.013,.013,.239,p.bronze,8)
        else:
            lanterns(p.moved(X,y,.0),width-.537,z+4.006,1.014 if i==7 else 1.281 if i%3 else .883,.307,i!=2,i)
        if i in (3,7):
            # Floor names are legible in both directions.
            for s in (-1.,1.):
                q=p.moved(X+s*2.433,y-.221,z+2.188,0. if s>0. else 180.)
                panel(q,.673,2.108)
                for j,ch in enumerate("WALK" if s>0. else "RAIL"):
                    q.text(ch,.0,-.149,.659-.433*j,.263,.353,p.cyan)


def rise(p):
    flights=list(upstairs())
    for j,(y,h,v,e,n) in enumerate(flights):
        _flight(p,y,h,v,e,n,j<2)
    # Low end is fitted with the market's lock-up stores. Fill the space
    # under the first treads so pedestrians cannot get wedged underneath.
    for i in range(18):
        h=.16*(i+1)
        p.box(X,START+(i+.5)*GOING,LAND+h*.471,3.755,GOING+.001,h*.973,p.slate,True)
    for s in (-1.,1.):
        q=p.moved(X+1.893*s,START+4.376,LAND,90.*s)
        q.box(.0,.02,.732,1.961,.125,1.431,p.trim,True)
        for j in range(8):
            q.box(.0,-.062,.196+.163*j,1.829,.064,.084,p.graphite)
        panel(q.moved(x=.459,y=-.12,z=.674),.751,.369,"STORES")
    _gates(p)
    _cables(p)


def gallery(p):
    length=DOWN-END
    h=DECK
    y=(END+DOWN)*.5
    q=p.moved(X,y,h)
    q.box(.0,.0,-.249,4.946,length,.498,p.graphite,True)
    for j in range(16):
        g=(j-7.5)*length/16.
        q.box(.0,g,-.042,4.61,length/16.-.016,.094,p.deck)
        q.box(.0,g,-.613,4.748,.261,.264,p.slate)
        for side in (-1.,1.):
            q.box(side*2.06,g,.0,.284,length/16.-.034,.028,p.oxide)
            q.box(side*1.624,g,.0,.027,length/16.-.035,.026,p.brass)
    for s in (-1.,1.):
        rail(p,(X+s*2.299,END,h),(X+s*2.299,DOWN,h))
        rail(p,(X+s*RAIL,END,h),(X+s*2.299,END,h))
        rail(p,(X+s*RAIL,DOWN,h),(X+s*2.299,DOWN,h))
        for base in (END+.773,DOWN-.405):
            side=p.moved(X+2.012*s,base,LAND)
            foot=ALLEY-LAND if base>760. else .0
            height=h-LAND-foot
            # South foot lands on an existing sloping pavement at z~20 m.
            side.box(.0,.0,foot+height*.47,.632,.703,height+.761,p.slate,True,cut=.126)
            side.box(.0,.0,foot+height*.36,.778,.741,.811,p.graphite,True,cut=.137)
            side.box(.0,.0,foot+height*.36+.21,.786,.762,.121,p.red,cut=.146)
            side.box(.0,.0,h-LAND-.75,.925,1.218,.519,p.graphite,True,cut=.112)
        # The truss top rail follows the crest of a shallow arch.
        for i in range(12):
            p0,p1=[math.pi*k/12. for k in (i,i+1)]
            a,b=[(X+s*2.465,END+length*t/math.pi,h+.039+1.331*math.sin(t)) for t in (p0,p1)]
            p.beam(a,b,.18,p.red)
            p.beam((a[0],a[1],h-.317),(b[0],b[1],h-.317),.281,p.oxide)
            p.beam(a,(a[0],a[1],h-.32),.118,p.trim)
            p.beam(a,(b[0],b[1],h-.32),.114,p.steel)
        sign=p.moved(X+s*2.601,y,h+.44,90.*s)
        panel(sign,9.274,1.188,"SAFFRON NIGHT MARKET",p.warm,p.red)
        for k in range(5):
            y0=END+length*k/5.
            y1=y0+length/5.
            cx=X+s*1.496
            canopy(p,cx,y0,h+4.972,cx,y1-.01,h+4.972,2.01,p.red if (k+int(s))%3 else p.oxide,.094)
            p.box(X+s*2.403,(y0+y1)*.5,h+4.879,.221,y1-y0-.02,.223,p.bronze)
            p.box(X+s*.57,(y0+y1)*.5,h+4.996,.184,y1-y0,.223,p.timber)
            p.box(X+s*.57,(y0+y1)*.5,h+4.863,.046,y1-y0-.019,.057,p.warm)
    _flight(p,DOWN,h,BASE,ALLEY,17)
    panel(p.moved(X,DOWN+.16,h+3.562),3.897,.621,"KITCHEN   TURN RIGHT",p.warm)
    for s in (-1.,1.):
        p.box(X+s*1.781,DOWN+.198,h+2.308,.086,.131,2.755,p.steel)

