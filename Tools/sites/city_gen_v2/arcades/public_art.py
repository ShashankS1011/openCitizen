"""Hand-built objects at the two ends of the Uptown Express.

Keep the clock, dial and posted route consistent. North is up on the
station map. A train repeats the sliding-door pattern on the actual line.
"""
import math


def pictogram(p,blue,gold):
    t=p.elevation()
    t.ring(0.,.0,.441,.441,.441,.038,.032,gold,36)
    t.drum(0.,0.,.447,.391,.391,.043,blue,36)
    for j in range(12):
        q=t.moved(yaw=j*30.)
        q.box(.0,.321,.481,.014,.06,.013,gold)
    t.drum(0.,0.,.498,.041,.041,.018,gold,14)
    for h,w,a in ((.241,.033,57.),(.182,.048,-34.)):
        t.moved(yaw=a).box(.0,h/2.,.487,w,h,.021,gold)


def express(p):
    # Public ticket window. The reader's display is separate from the
    # two drum lights flanking it. Its centre is also the runtime target.
    p.taper(.0,.0,-.093,3.333,1.005,.251,
            ((.0,.0),(.278,.0),(.402,.117)),p.slate,True,4)
    p.box(.0,.0,.309,3.213,.947,.077,p.brass,cut=.119)
    for x in (-1.231,1.231):
        p.box(x,.0,1.515,.253,.431,2.407,p.bronze,True,.093,4)
        for j in range(3):
            p.box(x+.056*(j-1),-.22,1.412,.033,.044,1.974,p.brass)
        p.drum(x,.0,.568,.24,.334,.492,p.slate,14)
        p.drum(x,.0,.873,.224,.303,.067,p.brass,14)
        p.beam((x,.0,2.117),(x,-.697,2.988),.097,p.brass,n=8)
        p.drum(x,-.373,2.464,.111,.111,.32,p.lit,12)
        for z in (2.268,2.662):
            p.drum(x,-.373,z,.138,.138,.067,p.bronze,12)
    p.box(.0,.0,1.465,2.291,.23,2.162,p.indigo,True,.081,4)
    # The high, double-facing cap reads from the hotel and the cafe.
    p.box(.0,.0,2.665,3.217,.47,.733,p.cobalt,True,.161,4)
    p.box(.0,-.139,3.064,3.548,1.195,.098,p.bronze,True,.23,4)
    p.box(.0,-.174,3.121,3.329,1.087,.061,p.blue,cut=.244,segments=5)
    p.box(.0,-.736,3.048,3.121,.026,.037,p.lit)
    for ang in (.0,180.):
        q=p.moved(yaw=ang)
        q.elevation().rim(.0,2.668,.237,3.068,.603,.021,.104,.019,p.brass)
        q.text("UPTOWN EAST",.0,-.258,2.69,2.011,.261,p.white)
        q.text("ARCADE EXPRESS",.0,-.125,2.12,1.991,.186,p.lit)
        q.text("CROWN QUAY",.0,-.125,.646,1.84,.159,p.hull)
    p.elevation().box(.0,1.418,.132,1.991,1.003,.034,p.steel,cut=.113,segments=4)
    p.elevation().box(.0,1.418,.154,1.869,.935,.024,p.darkport,cut=.081,segments=4)
    p.elevation().box(.0,1.377,.188,.923,.764,.105,p.blue,True,.061,3)
    p.elevation().box(.0,1.377,.243,.859,.69,.017,p.cobalt,cut=.06)
    p.text("UPTOWN",.0,-.258,1.55,.686,.12,p.white)
    p.text("BOARD",.0,-.259,1.296,.584,.126,p.cyan)
    p.elevation().box(.0,1.151,.261,.402,.027,.014,p.cyan,cut=.006)
    for j in range(3):
        p.elevation().box(.693,1.646-.121*j,.193,.217,.034,.018,p.steel)
    for i in range(3):
        for j in range(4):
            x,z=-.757+.097*i,1.62-.136*j
            p.elevation().box(x,z,.197,.067,.077,.056,p.hull,cut=.012)
            digit=(str(i+1+j*3) if j<3 else ("X","0","O")[i])
            p.text(digit,x,-.229,z,.046,.049,p.indigo)
    p.box(.0,-.346,.903,2.107,.671,.061,p.wood,True,.121)
    p.box(.0,-.669,.923,1.889,.023,.043,p.brass)
    p.box(.696,-.177,1.189,.344,.108,.054,p.brass,cut=.017)
    for x in (-.636,.636):
        p.box(x,-.209,.41,.422,.298,.048,p.steel,cut=.062)
    # Projecting clock and a matching face on the rear, below the roof.
    pictogram(p.moved(.0,.0,1.394,yaw=180.),p.cobalt,p.lit)
    p.drum(.0,.0,3.218,.233,.233,.112,p.brass)
    p.drum(.0,.0,3.411,.153,.153,.297,p.lit,12)
    p.drum(.0,.0,3.595,.187,.187,.065,p.bronze,12)
    for side in (-1.,1.):
        q=p.moved(side*1.384,-.118,2.105,yaw=side*90.)
        q.box(.0,.0,.0,1.265,.084,.316,p.bronze,True,.041,3)
        q.elevation().box(.0,.0,.054,1.203,.268,.024,p.indigo,cut=.061,segments=3)
        q.text("UPTOWN",.0,-.071,.0,1.143,.178,p.cyan)
        q.beam((.47,.0,.113),(.47,.0,.886),.027,p.brass,n=8)
        q.beam((-.417,.0,.114),(-.417,.0,.881),.027,p.brass,n=8)


def skyline(t):
    # Printed skyline in enamel and brass. This is graphic silhouette,
    # not another set of distant buildings in the city.
    t.drum(2.947,1.136,.0,.734,.734,.029,t.orange,44)
    for j in range(6):
        t.box(3.312,1.026+.105*j,.044,1.811,.023,.027,t.cobalt)
    for j in range(27):
        x=.855+.183*j
        y=.123+.34*(1.+math.sin(13.556*j))*math.cos(j*.871)**2
        if j%5==3:
            y+=.195
        t.box(x,y*.5,.092,.191,y,.071,t.indigo)
        if j in (2,7,9,12,15,19,23):
            t.box(x,y+.052,.095,.153,.129,.047,t.indigo)
            t.box(x,y+.133,.099,.041,.182,.041,t.indigo)
        for k in range(1,1+int(y*6.)):
            t.box(x+.046,.112*k,.133,.031,.051,.012,t.blue)
    for x,high,r,w in ((2.01,1.181,.191,.511),(3.87,1.275,.233,.461),(4.481,1.617,.094,.259)):
        t.box(x,high*.5,.137,w,high,.069,t.darkport)
        for k in range(4):
            t.box(x-w*.373+k*w*.248,high*.5,.174,.024,high-.031,.014,t.brass)
        t.drum(x,high,.146,r,r,.057,t.darkport,20)
        t.box(x,high+r,.151,.028,.267,.044,t.darkport)
        t.box(x,high,.18,w+.049,.057,.016,t.brass)


def train(t):
    t.box(.0,.0,.0,4.637,.527,.081,t.hull,cut=.151,segments=5)
    t.box(.0,-.117,.061,4.493,.048,.055,t.orange)
    for i in range(3):
        x=1.497*(i-1)
        t.box(x,.063,.064,1.273,.221,.047,t.indigo,cut=.061,segments=3)
        for j in range(4):
            t.box(x-.373+j*.247,.063,.094,.018,.225,.018,t.hull)
    for x in (-.763,.763):
        t.box(x,-.032,.098,.135,.463,.026,t.blue)
    for x in (-2.188,2.188):
        t.box(x,.039,.111,.156,.131,.047,t.lit,cut=.037,segments=3)
    t.box(.0,-.337,.053,5.074,.065,.057,t.brass)


def station(p):
    # Freestanding public art against the district sorting office. Narrow
    # supports accommodate the existing 21 mm per metre pavement grade.
    t=p.elevation()
    for i,x in enumerate((-5.646,-2.061,1.896,5.627)):
        p.box(x,.137,2.082,.177,.184,4.569,p.bronze,True,.047)
        p.box(x,.113,.161,.461,.519,.741,p.slate,True,.069,3)
        p.box(x,.123,.411,.38,.441,.072,p.brass,cut=.038)
    t.box(.0,2.376,.0,11.936,3.948,.166,p.cobalt,True,.18,5)
    t.rim(.0,2.376,.084,11.891,3.883,.044,.151,.068,p.brass)
    t.box(-2.247,2.02,.094,6.783,2.871,.026,p.indigo,cut=.069)
    p.text("UPTOWN EAST",-.22,-.11,3.879,7.918,.589,p.white)
    for side in (-1,1):
        t.box(4.678*side,3.884,.119,1.677,.058,.025,p.brass)
        t.box(4.678*side,3.745,.117,1.548,.033,.023,p.brass)
    skyline(t.moved(.0,1.439,.10))
    train(t.moved(3.129,1.109,.233))
    # Actual two-turn pedestrian itinerary from the east end.
    p.text("TERN HOUSE",-4.404,-.144,3.031,1.892,.205,p.lit)
    p.text("ARCADE",-2.289,-.144,1.22,1.521,.236,p.cyan)
    p.text("RIVER STEPS",-3.129,-.144,2.431,1.71,.163,p.hull)
    p.text("METRO",.247,-.144,.842,1.084,.172,p.orange)
    for x0,z0,x1,z1,k in ((-4.519,2.783,-4.803,2.783,p.lit),(-4.803,2.783,-4.803,1.577,p.lit),
                          (-4.803,1.577,-2.196,1.577,p.lit),(-2.196,1.577,-1.837,1.936,p.cyan),
                          (-1.837,1.936,-.449,1.936,p.cyan),(-.449,1.936,.31,1.193,p.cyan)):
        t.beam((x0,z0,.159),(x1,z1,.159),.068,k,.036)
    for x,z,k in ((-4.519,2.783,p.lit),(-2.196,1.577,p.cyan),(.31,1.193,p.orange)):
        t.drum(x,z,.181,.131,.131,.028,k,20)
        t.drum(x,z,.199,.059,.059,.027,p.indigo,14)
    # An angled canopy carries the low voltage tubes and drainage trim.
    p.box(.0,-.137,4.394,12.329,.797,.073,p.bronze,True,.104)
    p.box(.0,-.122,4.466,12.104,.691,.073,p.blue,cut=.075)
    for i in range(4):
        p.box((i-1.5)*3.029,-.487,4.351,2.827,.045,.057,p.lit)

