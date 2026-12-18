"""Fitted street shops, open arcade, first-floor gallery and public bridge."""
import math
from . import flights
from .plan import AXIS,DX,ENTRY_X,FLOOR,FRONT,RUN,TOP


def deck(p,x0,y0,x1,y1,z,k,t=.325):
    p.box(.5*(x0+x1),.5*(y0+y1),z-.5*t,x1-x0,y1-y0,t,k,True)


def screen(p,a,b,h,height,k,d=.16):
    if b>a:
        p.box((a+b)*.5,0.,h+height*.5,b-a,d,height,k,True)


def baluster(p,x0,x1,y,z,glass=False):
    """Continuous collision, intermittent posts and an open view over the city."""
    w=x1-x0
    x=(x1+x0)*.5
    p.box(x,y,z+.054,w,.127,.108,p.graphite)
    p.box(x,y,z+1.049,w,.121,.068,p.wood)
    p.box(x,y,z+.998,w,.068,.038,p.brass)
    p.box(x,y,z+.54,w,.083,1.08,-1,True)
    n=max(1,math.ceil(w/(1.771 if glass else 1.314)))
    for i in range(n+1):
        u=x0+w*i/n
        p.box(u,y,z+.537,.064,.069,1.051,p.bronze,cut=.014)
        p.box(u,y,z+.104,.098,.125,.179,p.brass)
        if glass and i:
            p.elevation(u-.5*w/n,y,z+.544).box(0.,0.,0.,w/n-.148,.805,.018,p.glass)
    if not glass:
        for h in (.287,.481,.671,.864):
            p.box(x,y,z+h,w,.021,.028,p.steel)


def rail(p,x,y0,y1,z,glass=False):
    baluster(p.moved(x,y0,z,yaw=90.),0.,y1-y0,0.,0.,glass)


def frame(p,x0,x1,z0,z1,bar=1.27,door=False):
    """A brass shop light or a walk-through opening, depending on the bay."""
    x=.5*(x0+x1)
    z=.5*(z0+z1)
    w=x1-x0
    h=z1-z0
    if not door:
        p.window(x,-.018,z,w-.047,h-.036)
        p.box(x,.0,z0,w+.024,.176,.064,p.bronze)
        n=max(1,round(w/bar))
        for i in range(1,n):
            p.box(x0+w*i/n,-.019,z,.043,.083,h,p.brass)
        if h>2.:
            p.box(x,-.04,z1-.414,w,.071,.049,p.brass)
    p.box(x,.0,z1,w+.07,.174,.068,p.bronze)
    for xx in (x0,x1):
        p.box(xx,.0,z,.073,.172,h,p.bronze)
        p.box(xx,-.093,z,.025,.027,h,p.brass)
        p.box(xx,-.019,z0+.119,.108,.191,.218,p.slate)


def corner(p,a,z,h,slot):
    x,y=a
    p.box(x,y,z+h*.5,.246,.296,h,slot,True,.028)
    p.box(x,y,z+.238,.294,.338,.476,p.slate,cut=.037)
    p.box(x,y,z+h-.201,.318,.352,.33,p.brass,cut=.048)
    p.box(x,y,z+h-.396,.326,.354,.042,p.lit,cut=.034)


def street(p):
    # Shared geometry for both shops, reflected about the stair centre.
    # The 2.08 metre clear door is aligned with the unbroken sales aisle.
    storefront=p.moved(y=FRONT)
    for a,b in ((5.746,6.984),(9.11,9.37),(13.41,13.847)):
        screen(storefront,a,b,0.,4.121,p.wood)
    screen(storefront,6.984,13.41,3.026,1.107,p.wood,.21)
    screen(storefront,9.37,13.41,0.,.411,p.slate,.22)
    frame(storefront,9.37,13.41,.414,3.026)
    frame(storefront,6.984,9.11,.006,3.027,door=True)
    storefront.box(11.38,-.079,.42,4.217,.235,.097,p.brass)
    storefront.box(11.38,-.04,3.03,4.207,.248,.078,p.brass)
    for x in (5.812,13.767):
        corner(p,(x,FRONT),0.,4.173,p.slate)
    # West/east return windows let someone at the foot of the stairs
    # see the residents at work. Both wings open on the back concourse.
    atrium=p.moved(x=5.785,yaw=90.)
    x0=FRONT
    for a,b in ((x0,-6.674),(-2.14,1.676),(3.753,4.527),(7.995,9.311)):
        screen(atrium,a,b,.0,3.266,p.plaster)
    for a,b in ((-6.674,-2.14),(4.527,7.995)):
        screen(atrium,a,b,.0,.723,p.slate)
        frame(atrium,a,b,.723,3.271)
    screen(atrium,x0,9.31,3.266,.827,p.wood)
    frame(atrium,1.676,3.753,.0,3.266,door=True)
    for a in (-6.63,-2.128,1.664,3.758,4.541,7.987):
        atrium.box(a,.109,1.913,.089,.064,3.75,p.bronze)
    # In each store the front salesroom and the repair section share
    # a public aisle. A rear window admits light through both.
    cut=p.moved(y=.804)
    screen(cut,9.276,13.814,.0,4.1,p.wood,.184)
    screen(cut,5.825,6.944,.0,4.1,p.wood,.184)
    screen(cut,6.944,9.276,3.041,1.062,p.wood,.184)
    frame(cut,6.944,9.276,.0,3.041,door=True)
    cut.box(8.111,-.16,3.33,2.68,.183,.244,p.bronze)
    cut.box(8.111,-.258,3.222,2.291,.053,.016,p.lit)


def wing(p):
    # Opaque spandrels and an alternating pattern of high windows make
    # the two levels legible from the boulevard and from the terrace.
    street(p)
    outer=p.moved(x=13.824,yaw=90.)
    back=p.moved(y=9.328)
    for z,h,y in ((0.,FLOOR,FRONT),(FLOOR,TOP-FLOOR,-5.337)):
        screen(back,5.79,13.89,z,1.152,p.sand,.216)
        screen(back,5.79,13.89,z+h-.991,.991,p.sand,.216)
        for a,b in ((5.79,6.317),(13.261,13.89)):
            screen(back,a,b,z+1.152,h-2.143,p.sand,.216)
        frame(back,6.317,13.261,z+1.153,z+h-.99)
        screen(outer,y,9.394,z,h*.212,p.stone,.183)
        screen(outer,y,9.394,z+h-.921,.921,p.stone,.183)
        w=(9.33-y)/4.
        for j in range(4):
            x=y+j*w
            screen(outer,x,x+.851,z+h*.212,h*.788-.921,p.stone,.183)
            frame(outer,x+.851,x+w,z+h*.212,z+h-.921)
            outer.box(x+.44,-.121,z+h*.5,.333,.195,h,p.slate,cut=.058)
            outer.box(x+.44,-.229,z+h*.493,.041,.038,h*.747,p.lit)
    # Upper retail wings have a front entrance from the balustraded
    # terrace, and a level entrance from the escalator landing.
    q=p.moved(y=-5.337,z=FLOOR)
    for a,b in ((5.72,6.907),(9.124,9.463),(13.32,13.804)):
        screen(q,a,b,0.,2.983,p.wood)
    screen(q,5.72,13.804,2.983,.805,p.wood)
    screen(q,9.42,13.36,.0,.624,p.wood)
    frame(q,9.463,13.32,.624,2.982)
    frame(q,6.907,9.124,.0,2.982,door=True)
    s=p.moved(x=5.786,z=FLOOR,yaw=90.)
    screen(s,-5.38,9.31,2.987,.811,p.stone)
    for a,b in ((-5.38,-4.933),(.651,2.33),(4.513,9.31)):
        screen(s,a,b,0.,2.987,p.stone)
    screen(s,-4.933,.651,.0,.633,p.wood)
    frame(s,-4.933,.651,.633,2.987)
    frame(s,2.33,4.513,.0,2.987,door=True)
    baluster(p,3.041,13.747,-7.993,FLOOR,True)
    rail(p,13.74,-7.993,-5.273,FLOOR)
    rail(p,3.055,-7.993,1.921,FLOOR,True)
    baluster(p,2.591,3.055,1.917,FLOOR)
    # The fourth elevation survives placement beside a lower building.
    for x in (6.069,7.473,12.051,13.624):
        p.box(x,9.55,4.184,.137,.265,8.37,p.bronze,cut=.028)
        p.box(x,9.595,4.192,.215,.303,.443,p.brass)


def shell(p):
    # The footing reaches through steep pavement cuts on the east ridge.
    p.box(.0,-.02,-2.1,27.733,19.62,3.652,p.sand,True,.23,2)
    deck(p,-14.,-9.962,14.,9.86,.0,p.stone,.353)
    deck(p,-13.93,1.8,13.93,9.606,FLOOR,p.stone)
    deck(p,-13.93,-8.23,-2.956,1.8,FLOOR,p.stone)
    deck(p,2.956,-8.23,13.93,1.8,FLOOR,p.stone)
    for s in (-1.,1.):
        wing(p.moved(side=s))
    p.box(.0,9.446,4.375,27.91,.296,.23,p.bronze)
    p.box(.0,9.408,.438,11.65,.288,.875,p.slate,True)
    back=p.moved(y=9.407)
    frame(back,-5.743,5.743,.874,FLOOR-.287)
    frame(back,-5.746,5.746,FLOOR,TOP-.263)
    p.box(.0,9.38,8.331,27.824,.266,.279,p.brass)
    flights.stairs(p)
    # Keep a full 2 m of headroom above the upper stair. The edge of
    # the east landing meets its last step at +3.37 m, never before.
    deck(p,-13.938,-5.663,13.938,3.616,TOP,p.stone)
    deck(p,-13.938,3.616,-5.711,9.625,TOP,p.stone)
    deck(p,RUN*.5,3.616,13.938,9.625,TOP,p.stone)
    baluster(p,-5.697,RUN*.5,3.557,TOP)
    rail(p,-5.751,3.574,9.504,TOP)
    rail(p,RUN*.5+.041,3.574,AXIS-1.171,TOP)
    rail(p,RUN*.5+.041,AXIS+1.171,9.467,TOP)
    for side in (-1.,1.):
        g=p.moved(side=side)
        rail(g,13.837,-5.556,9.494,TOP)
        baluster(g,5.73 if side<0 else RUN*.5,13.837,9.503,TOP)
    baluster(p,-13.837,13.837,-5.552,TOP,True)
    # Trims signal the real thresholds and stair direction in dim weather.
    for sign in (-1.,1.):
        stair=p.moved(side=sign)
        stair.box(8.453,-8.231,4.238,10.972,.197,.304,p.bronze,cut=.036)
        stair.box(8.444,-8.339,4.238,10.721,.046,.037,p.lit)
        stair.box(8.509,-5.677,8.317,10.819,.14,.331,p.bronze)
        stair.box(10.112,-8.948,.0055,7.105,1.089,.011,p.slate,cut=.032)
        for i in range(12):
            stair.box(10.118,-9.426+i*.086,.012,7.114,.022,.005,p.brass)
        stair.box(1.356,-7.422,.005,2.103,4.51,.01,p.slate,cut=.117)
        for x in (.259,2.449):
            stair.box(x,-7.419,.007,.022,4.519,.014,p.brass)
        for h in (.12,.723):
            stair.box(8.46,9.685,4.4+h,10.758,.157,.087,p.bronze)
        stair.box(9.621,9.665,1.66,7.777,.211,.214,p.stone,cut=.014)
        for j in range(9):
            stair.box(6.153+j*.887,9.765,3.881,.035,.027,7.64,p.brass)

