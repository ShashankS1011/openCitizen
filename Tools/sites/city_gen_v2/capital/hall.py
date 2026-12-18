"""Sunlit passenger pavilion with three stacked halls around a moving lift."""
from __future__ import annotations

import math

from . import elevator
from .motifs import arrow, balustrade, corner, light, navigation, pile, sign
from .plan import (BASE, CAR_X, DECK, DEPTH, EAST, END, FLOORS, LOFT, NORTH,
                   RISE, RISERS, SILL, SOUTH, STAIR_X, START, WEST, WIDTH, X,
                   stairs)


HALF=2.481
ROOF=LOFT+7.439
PANE=5.943


def slab(p,z):
    # Slab edges coincide with the actual sills, not the lift's axis.
    def floor(x0,y0,x1,y1):
        w,d=x1-x0,y1-y0
        x,y=(x0+x1)*.5,(y0+y1)*.5
        p.box(x,y,z-.286,w,d,.572,p.armour,True)
        tx=max(1,round(w/3.31))
        ty=max(1,round(d/3.31))
        for i in range(tx):
            for j in range(ty):
                u,v=x0+(i+.5)*w/tx,y0+(j+.5)*d/ty
                tint=p.timber if z==LOFT else p.stone if (i*9+j*13)%17 else p.wall
                p.box(u,v,z+.005,w/tx-.019,d/ty-.019,.016,tint,cut=.037)
    floor(WEST,SOUTH,SILL,-WIDTH)
    floor(WEST,WIDTH,SILL,NORTH)
    if z==DECK:
        floor(SILL,SOUTH,STAIR_X-HALF,NORTH)
        floor(STAIR_X+HALF,SOUTH,EAST,NORTH)
        floor(STAIR_X-HALF,SOUTH,STAIR_X+HALF,END)
        floor(STAIR_X-HALF,START,STAIR_X+HALF,NORTH)
        for side in (-1.,1.):
            x=STAIR_X+side*(HALF+.062)
            balustrade(p,(x,START+.04,z),(x,END-.04,z),True)
            p.box(x,(START+END)*.5,z-.398,.156,START-END,.854,p.steel)
        balustrade(p,(STAIR_X-HALF,START+.051,z),(STAIR_X+HALF,START+.051,z),True)
        p.box(STAIR_X,START,z-.412,2.*HALF,.139,.814,p.cobalt)
    else:
        floor(SILL,SOUTH,EAST,NORTH)
    # Brass string courses outline the safe floor around the central void.
    for x in (-57.823,-54.152):
        p.box(x,-6.,z+.018,.063,34.437,.012,p.brass)
        p.box(x+.106,-6.,z+.018,.02,34.43,.015,p.brass)
    for i in range(13):
        p.box(-57.439,-21.71+2.621*i,z+.019,.117,.564,.012,p.warm)
    for y in (-23.768,11.765):
        p.box(X,y,z-.266,24.756,.87,.539,p.graphite,cut=.124)
        p.box(X,y+math.copysign(.372,y),z-.127,24.836,.142,.073,p.cyan)
    for x in (-66.876,-43.129):
        p.box(x,-6.,z-.259,.689,36.414,.52,p.graphite,cut=.127)
        p.box(x-.368 if x<X else x+.368,-6.,z-.157,.129,36.351,.108,p.bronze)
    if z!=LOFT:
        # Articulated edges visible on approach from the water.
        for x in range(-63,-45,5):
            for y in (SOUTH,NORTH):
                p.box(x,y,z-.516,1.459,1.09,.243,p.steel,cut=.131)


def stairwell(p):
    half=HALF-.089
    for index,(a,z,b,h) in enumerate(stairs()):
        for j in range(RISERS):
            y=a-DEPTH*(j+.5)
            top=z+(j+1)*(h-z)/RISERS
            p.box(STAIR_X,y,top-.233,2.*HALF,DEPTH+.003,.466,p.stone,True)
            p.box(STAIR_X,y+.126,top+.005,2.*half,.055,.011,p.brass)
            if j%2==0:
                p.box(STAIR_X,y+.178,top-.087,2.*half,.021,.031,p.warm)
        if index:
            for side in (-1.,1.):
                x=STAIR_X+side*(half-.182)
                p.box(x,a+.687,.5*(z+BASE),.487,.681,z-BASE,p.cobalt,True,cut=.081)
        for side in (-1.,1.):
            x=STAIR_X+side*(half-.089)
            balustrade(p,(x,a,z+.07),(x,b,h+.06),True,steps=True)
            p.beam((x,a,z-.281),(x,b,h-.281),.42,p.steel,.463,True)
            p.beam((x-side*.221,a,z-.346),(x-side*.221,b,h-.346),.074,p.warm)
        if index<2:
            new_a=list(stairs())[index+1][0]
            p.box(STAIR_X,(b+new_a)*.5,h-.278,2.*HALF,b-new_a,.556,p.stone,True)
            for side in (-1.,1.):
                x=STAIR_X+side*(half-.089)
                balustrade(p,(x,b,h+.06),(x,new_a,h+.07),True,steps=True)
    # The first two flights rise over a compact inaccessible luggage room.
    # The third flight leaves a real walk-through space facing the water.
    for side in (-1.,1.):
        x=STAIR_X+side*(half-.083)
        for a,z,b,h in list(stairs())[:2]:
            p.beam((x,a,z-.172),(x,b,h-.172),.316,p.cobalt,.377)
            if z>BASE:
                p.box(x,(a+b)*.5,(BASE+z-.261)*.5,.121,a-b,z-BASE-.261,p.steel,True)
    a,z,b,h=list(stairs())[1]
    p.box(STAIR_X,b,z-.131,2.*half,.223,2.*(z-BASE)-.269,p.slate,True)
    sign(p.moved(STAIR_X,b-.176,BASE+2.861),"BAGGAGE",3.692,.649)
    for j in range(9):
        p.box(STAIR_X,b-.14,BASE+.357+j*.219,4.537,.091,.132,p.graphite)
    # Guard the underside where the sloping head clearance is less than 2m.
    for j in range(3,RISERS):
        y=START-(j+.5)*DEPTH
        h=(j+1)*RISE/(3*RISERS)-.227
        p.box(STAIR_X,y,BASE+h*.5,2.*half-.217,DEPTH+.005,h,p.steel,True)
    p.box(STAIR_X,START-RISERS*DEPTH-.68,BASE+1.198,2.*half-.217,1.375,2.396,p.steel,True)
    t=p.moved(STAIR_X,START-.38,BASE+3.397,180.)
    sign(t,"CAPITAL  BERTHS",4.236,.787)
    for s in (-1.,1.):
        t.box(s*1.778,.0,1.347,.071,.141,1.993,p.bronze)


def wall(p,door=False,lift=False,overhang=True):
    """Six metre centre-to-centre facade unit. Interior is the -Y side."""
    if lift:
        # Glazing across the moving guide slots belongs to the shaft.
        for side in (-1.,1.):
            p.box(side*2.556,.0,3.818,.708,.338,7.676,p.cobalt,True)
            p.box(side*2.501,.18,3.68,.171,.216,7.217,p.steel)
    elif door:
        p.box(.0,.0,5.748,PANE,.324,3.263,p.slate,True)
        p.window(.0,-.169,5.779,4.774,2.437)
        p.box(.0,-.211,4.19,PANE,.341,.369,p.bronze)
        p.box(.0,-.313,3.981,4.119,.149,.058,p.white)
        for side in (-1.,1.):
            p.box(side*2.701,.0,2.072,.603,.454,4.245,p.cobalt,True,cut=.073)
            p.box(side*2.45,.0,2.079,.104,.569,3.974,p.brass)
            p.box(side*2.371,.0,2.079,.038,.569,3.928,p.warm)
            p.box(side*2.621,.0,.273,.753,.686,.546,p.steel,True,cut=.067)
    else:
        p.box(.0,.0,.539,PANE,.427,1.078,p.hull,True)
        p.box(.0,-.077,1.106,PANE,.741,.122,p.stone,True,cut=.038)
        p.box(.0,-.244,.876,PANE,.217,.166,p.timber)
        p.box(.0,-.217,.727,PANE,.166,.044,p.warm)
        p.window(.0,.0,3.874,PANE,5.597)
        p.box(.0,.0,6.924,PANE,.398,.926,p.slate,True)
        p.box(.0,-.231,6.524,PANE,.317,.114,p.brass)
        p.box(.0,-.366,6.426,PANE,.093,.064,p.warm)
        p.box(.0,.0,4.836,PANE,.172,.107,p.steel)
        for j in (-1.,1.):
            x=j*1.36
            p.box(x,.0,3.939,.121,.282,5.772,p.trim)
            p.box(x,-.143,3.337,.032,.039,4.14,p.brass)
            p.beam((x,-.094,5.211),(.0,-.088,6.47),.089,p.brass)
            p.beam((x,-.079,5.211),(2.589*j,-.079,6.461),.093,p.bronze)
            p.box(j*2.578,.024,3.712,.249,.343,5.906,p.cobalt)
            p.box(j*2.577,-.094,3.619,.098,.301,5.996,p.bronze)
    if overhang:
        p.box(.0,.689,6.815,6.,1.706,.183,p.bronze)
        for j in range(-3,4):
            p.beam((j*.838,.0,6.096),(j*.838,1.274,6.759),.084,p.steel)
        p.box(.0,1.551,6.856,5.986,.11,.143,p.orange)
        p.box(.0,1.537,6.742,5.997,.083,.066,p.warm)


def build(p, *, lantern_door=False):
    # The lift and stair cuts continue uninterrupted through their shafts.
    for floor,z in enumerate(FLOORS):
        slab(p,z)
        for i in range(4):
            x=WEST+3.+i*6.
            wall(p.moved(x,NORTH-.159,z))
            if floor!=1:
                wall(p.moved(x,SOUTH+.159,z,180.))
        for i in range(6):
            y=SOUTH+3.+i*6.
            if i not in (3,4):
                wall(p.moved(EAST-.159,y,z,-90.))
                wall(p.moved(WEST+.159,y,z,90.), door=lantern_door and floor==2 and i==2)
        # A 12 m bay centred on the lift replaces the pair at y=-3/+3.
        for side in (-1.,1.):
            q=p.moved(X+side*11.841,.0,z,-90.*side)
            wall(q,door=floor==0 and side>0,lift=side<0,overhang=side>0)
            for s in (-1.,1.):
                offset=4.5*s
                q.box(offset,.0,3.68,3.,.321,7.36,p.wall,True)
                q.box(offset,.221,3.89,2.349,.242,6.846,p.slate)
                q.box(offset,.372,3.929,.346,.146,6.478,p.bronze)
                q.box(offset,.468,4.018,.164,.071,5.975,p.cyan)
                q.box(offset,-.182,3.816,2.761,.147,6.934,p.timber)
                q.box(offset,-.269,3.526,.092,.063,6.27,p.brass)
            for off in (-2.917,2.917):
                corner(q,off,.0,.0,7.51,.772)
        for x in (WEST+.262,EAST-.262):
            for y in (-23.714,-18.,-12.,-6.,6.,11.712):
                corner(p,x,y,z,z+7.491,.858)
        for x in (-61.,-55.,-49.):
            corner(p,x,NORTH-.232,z,z+7.498,.886)
            if floor!=1 or x!=X:
                corner(p,x,SOUTH+.262,z,z+7.497,.858)
        if floor==1:
            # The central south opening leads out onto the capital piers.
            for x in (-63.994,-46.005):
                wall(p.moved(x,SOUTH+.159,z,180.),overhang=False)
            wall(p.moved(X,SOUTH+.159,z,180.),door=True,overhang=False)
            for s in (-1.,1.):
                p.box(X+s*4.498,SOUTH+.164,z+3.593,3.047,.439,7.359,p.cobalt,True)
                p.box(X+s*4.498,SOUTH+.043,z+2.813,.416,.977,5.361,p.bronze)
                arrow(p,X+s*4.488,SOUTH+.788,z+2.592,s<0)
        # Warm overhead ribs, kept out of the lift and the stair opening.
        for i in range(6):
            y=SOUTH+3.+i*6.
            x0=SILL+.211
            x1=STAIR_X-HALF-.176 if floor==0 else EAST-.291
            span=x1-x0
            mid=(x0+x1)*.5
            p.box(mid,y,z+7.236,span,.459,.416,p.graphite)
            p.box(mid,y,z+6.972,span,.292,.159,p.wood)
            light(p,mid,y,z+6.844,span-1.528)
    for i in range(5):
        x=WEST+1.318+i*5.341
        p.box(x,-6.,BASE-.927,1.387,35.997,1.139,p.graphite,cut=.187)
        for y in (-22.,-12.,-2.,9.983):
            pile(p.moved(z=BASE-1.),x,y,1.138,26.)
            for s in (-1.,1.):
                p.beam((x,y,-4.362),(x+2.537*s,y,BASE-.522),.619,p.steel)
    stairwell(p)
    elevator.shaft(p)
    # The bridge across the four metre gap is a continuous, covered public walk.
    link=p.moved(X,-26.,DECK)
    link.box(.0,.0,-.478,10.226,4.017,.956,p.slate,True)
    link.box(.0,.0,.004,9.961,3.99,.019,p.stone)
    link.box(.0,.0,5.441,11.776,4.228,.472,p.cobalt,True,cut=.139)
    light(link,.0,.0,5.156,5.887)
    for s in (-1.,1.):
        link.box(s*4.881,.0,.528,.366,4.011,1.056,p.timber,True)
        link.moved(x=s*4.881,yaw=-90.*s).window(.0,.0,3.106,4.011,4.239)
        link.box(s*4.897,.0,1.06,.485,4.,.118,p.brass)
        link.box(s*2.28,.0,.03,.184,4.004,.019,p.blue)
    sign(p.moved(EAST+.37,.0,BASE+4.331,90.),"CAPITAL   QUAY",7.882,1.182)
    sign(p.moved(EAST-.531,.0,BASE+3.782,-90.),"SPICE   PIER",4.811,.769)
    sign(p.moved(X,SOUTH+.561,DECK+3.952,180.),"DEPARTURES",6.14,.947)
    sign(p.moved(X,SOUTH-.57,DECK+4.318),"LANTERN   ROOM",6.117,.86)
    for side in (-1.,1.):
        navigation(p.moved(EAST+.674,side*4.477,BASE+2.748,90.),"CQ",.941)

