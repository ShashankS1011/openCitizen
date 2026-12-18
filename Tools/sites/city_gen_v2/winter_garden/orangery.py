"""Iron orchard, coastal terrace and three-storey service cores."""
from __future__ import annotations

import math

from ..capital.motifs import balustrade,corner,sign
from . import arcade
from .plan import CAR_X, SKY

RADIUS=9.713
HEIGHT=10.37
SPRING=3.463
START=-15.539
BAY=4.014
END=START+8*BAY
CENTRE=1.136
FRONT=CENTRE-RADIUS
BACK=CENTRE+RADIUS


def contour(x,a,extra=.0):
    return (x,CENTRE-(RADIUS+extra)*math.cos(a),SPRING+(HEIGHT+extra)*math.sin(a))


def vault(p):
    """Ribbed glazing panels over the public garden, open to the coastal terrace."""
    n=36
    for j in range(9):
        x=START+BAY*j
        q=p.moved(x,.0,.0)
        for y in (FRONT,BACK):
            corner(q,.0,y,.0,SPRING+.223,.426)
            q.box(.0,y,SPRING+.027,.841,.672,.193,p.bronze,cut=.144)
            if 0<j<8:
                for side in (-1.,1.):
                    a,b=(.0,y,SPRING-1.253),(side*1.117,y,SPRING-.042)
                    q.beam(a,b,.127,p.bronze)
                    q.beam((side*.374,y,SPRING-1.017),(side*.374,y,SPRING),.056,p.brass)
        for i in range(n):
            a,b=i*math.pi/n,(i+1)*math.pi/n
            q.beam(contour(.0,a),contour(.0,b),.163,p.bronze,.201)
            q.beam(contour(.0,a,-.114),contour(.0,b,-.114),.063,p.brass)
            if j==8:
                continue
            q.face([contour(.0,a),contour(BAY,a),contour(BAY,b),contour(.0,b)],p.glass)
            q.beam(contour(.0,a),contour(BAY,a),.073,p.brass if i%3==0 else p.trim)
            if i%3==0:
                q.beam(contour(.0,a,.221),contour(BAY,a,.221),.142,p.bronze)
                q.beam(contour(.0,a,.324),contour(BAY,a,.324),.083,p.warm if i%6==0 else p.brass,.065)
                q.beam(contour(.0,a),contour(.0,a,.277),.126,p.bronze)
            if i in (14,15,20,21):
                # Shade the fruit trees at the hottest angle of sun.
                q.beam(contour(.0,a+.024,.27),contour(BAY,a+.024,.27),.296,p.fabric,.121)
        if j%2:
            for y in (CENTRE-4.226,CENTRE+4.226):
                for z,r in ((5.33,.982),(5.58,1.19),(6.182,.887)):
                    q.ring(.0,y,z,r,r,.052,.064,p.brass,24)
                    q.ring(.0,y,z-.023,r-.041,r-.041,.024,.046,p.warm,24)
                for u in (-1.,1.):
                    q.beam((.0,y+u*.771,5.33),(.0,y+u*.771,12.38),.041,p.wood)
                    q.beam((.0,y+u*.997,5.36),(.0,y+u*.771,6.157),.04,p.silver)
        if j==0 or j==8:
            for k in range(18):
                t0=k*math.pi/18.
                t1=t0+math.pi/18.
                x0,y0,z0=contour(.0,t0)
                x1,y1,z1=contour(.0,t1)
                q.face([(.0,CENTRE,SPRING),(.0,y0,z0),(.0,y1,z1)],p.glass)
                q.beam((.0,CENTRE,SPRING),(.0,y0,z0),.061,p.brass)
            q.beam((.0,FRONT,SPRING),(.0,BACK,SPRING),.217,p.bronze)
            day=q.section(.0,CENTRE,SPRING)
            for i in (1,2,3):
                # Keep the actual portal clear below springing height.
                r=1.14*i
                for k in range(18):
                    t0=k*math.pi/18.
                    t1=(k+1)*math.pi/18.
                    day.beam((r*math.cos(t0),r*math.sin(t0),.0),(r*math.cos(t1),r*math.sin(t1),.0),.093,p.bronze)
            for side in (-1.,1.):
                for k in range(3):
                    y=CENTRE+side*(4.873+k*1.883)
                    end=q.moved(y=y,yaw=90.)
                    end.window(.0,.0,SPRING*.5,1.888,SPRING)
                    end.box(side*.938,.0,SPRING*.5,.114,.129,SPRING,p.bronze)
            q.elevation(0.,CENTRE,SPRING).box(.0,.0,.0,.197,.283,7.822,p.bronze)
            if j==8:
                for side in (-1.,1.):
                    sign(q.moved(.0,CENTRE,SPRING,90.*side),"WINTER GARDEN" if side>0 else "SUNDIAL TEA",6.246,.921,p.fabric)
        if j>0:
            for y in (FRONT,BACK):
                q.box(-.5*BAY,y,SPRING,BAY,.308,.316,p.bronze)
                q.box(-.5*BAY,y,SPRING-.157,BAY,.212,.053,p.warm)
                if y==BACK or j in (1,2,5,7,8):
                    q.window(-.5*BAY,y,.5*SPRING,BAY,SPRING)
                    q.box(-.5*BAY,y,.558,BAY,.174,1.116,p.plaster,True)
                    q.box(-.5*BAY,y,1.101,BAY,.242,.131,p.bronze)
                    for k in range(3):
                        q.box((k-3)*BAY*.25,y,2.266,.067,.109,2.254,p.brass)
    # Enamel fascia conceals slab joints on the seaward side.
    for sign_ in (1.,-1.):
        x=START+BAY*(2. if sign_<0. else 6.)
        q=p.moved(x,FRONT-.228,SPRING)
        title="WINTER GARDEN" if sign_<0 else "ORCHARD 03"
        sign(q,title,7.326,.898,p.fabric)


def pier(p):
    """Elevator spine, open transfer voids, connecting beams, planted cooling fins."""
    for i in range(2):
        x,w=(22.019,8.942) if i==0 else (36.039,6.864)
        q=p.moved(x,.0,13.09)
        h=SKY-13.38
        q.box(.0,1.813,.5*h,w-.488,19.151,h,p.cobalt,True,cut=.833,segments=4)
        for j in range(10):
            a=(j+.5)*h*.1
            inner=q.moved(z=a)
            inner.box(.0,1.612,.0,w-.079,20.047,3.912,p.darkport,cut=1.198,segments=4)
            for side in (-1.,1.):
                for k in range(6):
                    y=-6.366+k*3.041
                    if (k*7+j+i)%11<4:
                        inner.box(side*(w*.5-.018),y,.041,.068,2.219,1.833,p.lit if (k*11+j*3+i)%9==0 else p.slate)
                    inner.box(side*(w*.5+.061),y+1.461,.0,.206,.174,4.127,p.steel)
                if (j+i)%3!=1:
                    inner.box(w*.214*side,-8.426,.131,w*.314,.092,2.532,p.trim if (i+j)%3 else p.lit)
            inner.box(.0,1.631,-1.87,w+.174,20.744,.699,p.plaster,cut=.791,segments=3)
            inner.box(.0,1.631,-1.528,w+.227,20.802,.103,p.bronze,cut=.836,segments=3)
            if (j+i)%3==0:
                inner.box(.0,1.701,-1.495,w+.611,21.12,.137,p.warm,cut=.888,segments=3)
        for side in (-1.,1.):
            q.box(side*(w*.501-.097),1.977,h*.5,.417,19.591,h,p.sand,cut=.152,segments=3)
            q.box(side*(w*.501-.097),-7.841,h*.493,.202,.112,h*.934,p.brass)
            for j in range(2):
                v=side*(w*.373-(.923*j))
                q.box(v,-8.691,h*.499,.391,.718,h+.291,p.hull,cut=.091)
                q.box(v,-9.079,h*.493,.087,.084,h-.679,p.brass)
        q.box(.0,-8.976,h*.5,.966,.54,h,p.timber)
        for j in range(68):
            q.box(.0,-9.321,.41+j*.619,.792,.222,.134,p.brass)
        for side in (-1.,1.):
            q.beam((side*(w*.212),-6.173,h-7.321),(side*(w*.498),-11.319,h-.313),.774,p.sand,.936)
        q.box(.0,1.463,h-.812,w+.724,21.538,1.712,p.sand,True,cut=.847,segments=3)
    for j in range(4):
        z=15.471+j*11.281
        q=p.moved(CAR_X,8.612,z)
        q.box(.0,.0,.0,7.103,4.912,2.131,p.darkport,True,cut=.37)
        for side in (-1.,1.):
            q.box(.0,.0,side*1.046,7.481,5.383,.381,p.stone)
            q.box(.0,.0,side*1.221,7.318,5.112,.043,p.warm)
            q.beam((-3.464,2.391*side,-.921),(3.438,2.391*side,.921),.143,p.brass)
            q.beam((3.464,2.391*side,-.921),(-3.438,2.391*side,.921),.143,p.bronze)
    # Existing tower terminates 3.6 m below the deck. A vented attic
    # distributes its weight and continues the iron glazing grid.
    p.box(.0,.0,53.468,29.823,23.639,3.916,p.graphite,True,cut=.913,segments=3)
    for j in range(9):
        p.box(.0,.0,52.696+j*.321,30.163,23.792,.157,p.bronze,cut=.723,segments=3)
    for j in range(9):
        x=START+BAY*j
        for a in (-1.,1.):
            p.box(x,a*11.919,53.824,.561,.593,3.41,p.stone,True)
    for x in (-14.,-.079,12.948,24.,35.243):
        p.box(x,-12.091,SKY-.911,8.861,.079,.581,p.brass)
        p.box(x,-12.143,SKY-.921,8.169,.038,.076,p.warm)
    sign(p.moved(.0,-12.49,SKY-.981),"MERIDIAN   WINTER GARDEN",21.372,1.677,p.fabric)


def clock(p):
    """Standing orrery makes the slow turn of the sun visible in the pool."""
    q=p.moved(-5.776,1.471,.0)
    # Compass paving gives the open room scale without making steps.
    for r in (3.629,3.775,5.732,5.889):
        q.ring(.0,.0,.006,r,r,.039,.008,p.brass if r<3.71 or r>5.83 else p.bronze,64)
    for i in range(36):
        segment=q.moved(yaw=i*10.)
        if i%3==0:
            segment.face(((3.807,.0,.007),(5.177,-.23,.007),(5.685,.0,.007),(5.177,.23,.007)),p.bronze)
            segment.face(((3.807,.0,.008),(5.177,-.23,.008),(5.685,.0,.008)),p.brass)
        else:
            segment.box(4.717,.0,.003,1.968,.036,.009,p.bronze)
    q.drum(.0,.0,.219,3.371,3.371,.438,p.plaster,48,True)
    q.drum(.0,.0,.466,3.446,3.446,.147,p.bronze,48,True)
    q.drum(.0,.0,.546,3.031,3.031,.045,p.blue,48)
    q.ring(.0,.0,.521,3.37,3.37,.267,.193,p.sand,48)
    for j in range(6):
        r=.803+j*.381
        q.ring(.0,.0,.571,r,r,.021,.014,p.silver,48)
    q.drum(.0,.0,1.036,.717,.717,.994,p.wood,18,True)
    q.drum(.0,.0,1.589,.799,.799,.223,p.brass,24,True)
    q.drum(.0,.0,2.361,.17,.17,1.461,p.silver,16,True)
    for j in range(4):
        g=q.moved(z=3.82,yaw=j*36.).elevation()
        r=1.367+j*.413
        g.ring(.0,.0,.0,r,r,.084,.127,p.brass if j%2==0 else p.bronze,48)
        g.ring(.0,.0,.0,r-.069,r-.069,.041,.094,p.warm,48)
        for i in range(12):
            x,y=math.cos(i*math.pi/6.),math.sin(i*math.pi/6.)
            g.beam((x*(r-.161),y*(r-.161),.0),(x*(r+.167),y*(r+.167),.0),.063,p.bronze)
    for k in (1.,-1.):
        q.drum(k*1.069,.0,3.82,.347,.347,.581,p.linen,16)
        q.drum(k*1.069,.0,3.82,.381,.381,.169,p.warm,16)
    q.drum(.0,.0,3.84,.81,.81,1.556,p.warm,32)
    for j in range(7):
        z=j*.185-.56
        r=1.004-abs(z)*.37
        q.ring(.0,.0,3.841+z,r,r,.073,.062,p.bronze,32)
    q.box(.0,.0,3.921,4.091,3.991,4.763,-1,True,cut=1.622)


def platform(p):
    arcade.slab(p,SKY)
    q=p.moved(z=SKY)
    for x in (-16.177,39.782):
        balustrade(q,(x,-12.214,.0),(x,13.069,.0),True)
    for y in (-12.214,13.069):
        balustrade(q,(-16.177,y,.0),(39.782,y,.0),True)
    for y in (-9.943,-11.671,11.181,12.422):
        q.box(11.698,y,.003,55.661,.083,.011,p.bronze)
    for i in range(8):
        x=START+BAY*(i+.5)
        for y in (FRONT+.317,BACK-.317):
            for a in (-1.,1.):
                q.box(x,y+a*.113,.004,BAY,.051,.009,p.bronze)
            q.box(x,y,.007,3.016,.104,.014,p.brass)
    for y in (-1.437,1.498):
        q.box(9.147,y,.003,17.467,.063,.009,p.timber)
        for i in range(15):
            q.box(1.462+i*1.094,y,.006,.269,.069,.009,p.brass)
    for y in (-6.745,-4.884):
        q.box(20.4,y,.003,19.481,.072,.01,p.brass)
    for x in (14.998,18.969,25.741,33.421):
        q.box(x,.0,.003,.071,18.939,.008,p.bronze)
    for i in range(51):
        x=-15.282+i*1.074
        for y in (-10.264,12.782):
            q.box(x,y,.004,.351,.051,.007,p.brass)
    # Canopy shelter over the outdoor cafe.
    q.box(26.643,7.063,4.886,19.843,9.989,.374,p.stone,True,cut=.987,segments=4)
    for i in range(21):
        x=17.547+i*.913
        q.box(x,7.071,4.613,.369,9.52,.216,p.timber)
        if i%4==1:
            q.box(x,7.051,4.519,.18,9.57,.071,p.warm)
    for x in (17.316,24.711,35.793):
        for y in (2.739,11.406):
            corner(q,x,y,.0,4.726,.557)
    for y in (11.89,2.219):
        q.box(26.648,y,4.742,19.371,.274,.681,p.fabric,True)
        q.box(26.643,y-.149,4.441,19.243,.042,.041,p.brass)
    for i in range(9):
        q.box(26.63,2.543+i*.993,5.093,18.841,.848,.147,p.indigo)
    sign(q.moved(20.91,2.098,4.627),"SUNDIAL TEA",6.764,.886,p.fabric)
    q.box(20.879,10.273,1.843,6.013,.206,3.686,p.timber,True)
    for i in range(23):
        q.box(18.007+i*.263,10.127,1.788,.169,.121,3.422,p.wood,cut=.013)
    for i in range(3):
        q.box(20.893,9.964,2.431+i*.339,5.821,.164,.086,p.brass)
    # Keep roof clear of the observation lift's lantern.
    vault(q)
    clock(q)

