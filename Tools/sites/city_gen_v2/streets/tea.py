"""Third Bell. Trading room under the Neon Ward viaduct."""
from __future__ import annotations

import math
from random import Random
from ..waterfront_mesh import rect
from ..crossroads import third_bell


def canister(m,x,y,z,r,h,colour):
    m.drum(x,y,z+h*.5,r,r,h,colour,14)
    m.drum(x,y,z+h*.893,r+.011,r+.011,.031,m.brass,14)
    m.drum(x,y,z+.037,r+.008,r+.008,.024,m.bronze,14)
    m.box(x,y-r,z+h*.497,r*.953,.012,h*.35,m.linen)
    for i in (-1,0,1):
        m.box(x+i*r*.21,y-r-.007,z+h*.509,r*.09,.005,h*.218,m.wood)


def drawers(m,number,seed):
    m.box(.0,.0,1.503,number*.547+.221,.558,3.006,m.wood,True)
    m.box(.0,.0,3.028,number*.547+.312,.668,.117,m.bronze)
    dice=Random(seed)
    for i in range(number):
        x=(i+.5-number*.5)*.547
        for j in range(5):
            z=.379+j*.507
            mat=dice.choice((m.timber,m.wood,m.hide))
            m.box(x,-.258,z,.524,.161,.477,mat)
            m.box(x,-.346,z+.091,.248,.023,.092,m.linen)
            m.box(x,-.361,z+.092,.177,.018,.026,m.bronze)
            m.box(x,-.387,z-.068,.204,.067,.027,m.brass,cut=.011)
        if i==0:m.box(.0,-.339,2.728,number*.547,.042,.078,m.bronze)
        if dice.random()>.13:
            canister(m,x,-.11,3.09,.13,.364,dice.choice((m.wine,m.cobalt,m.sage)))


def lantern(m,x,y,z,large):
    r=.198 if not large else .342
    m.beam((x,y,z+r*.86),(x,y,z+1.513),.013,m.bronze,n=6)
    m.drum(x,y,z,r,r,1.547*r,m.warm,18)
    for sign in (-1,1):
        m.drum(x,y,z+sign*r*.738,r+.014,r+.014,.056,m.bronze,18)
        m.drum(x,y,z+sign*r*.913,r*.52,r*.52,.112,m.brass,14)
    for j in range(10):
        a=math.tau*j/10.
        m.box(x+r*math.cos(a),y+r*math.sin(a),z,.018,.018,r*1.433,m.wine)


def trade(m):
    # Tea sorting, central booth. The route for both the shopper and
    # the person at the scale stays open on the west side.
    m.taper(1.72,5.808,.064,4.884,.896,.18,[(.0,.084),(.162,.0),(.894,.0)],m.wood,True)
    m.box(1.72,5.808,.977,5.036,.986,.103,m.timber,True,cut=.114,segments=3)
    m.box(1.72,5.318,.89,4.834,.092,.066,m.brass)
    m.box(1.72,5.326,.147,4.732,.041,.046,m.bronze)
    for i in range(4):
        x=1.721+(i-1.5)*1.158
        m.box(x,5.351,.531,1.069,.086,.499,m.fabric)
        for sign in (-1,1):
            m.box(x+.42*sign,5.291,.53,.041,.031,.411,m.brass)
    for k in range(5):
        canister(m,3.294+(k%2)*.32,5.624+.202*(k//2),1.029,.092,.222+.038*(k%3),m.sage if k%2 else m.wine)
    # One balance beam and two suspended cups.
    m.taper(.136,5.765,1.029,.854,.423,.073,[(.0,.0),(.093,.012),(.145,.031)],m.bronze)
    m.drum(.136,5.765,1.391,.038,.038,.556,m.brass,12)
    m.beam((-.191,5.765,1.683),(.476,5.765,1.652),.033,m.brass)
    for x,b in ((-.183,.064),(.458,.0)):
        for sign in (-1,1):
            m.beam((x,5.765,1.674),(x+.122*sign,5.765,1.275+b),.009,m.brass,n=6)
        m.drum(x,5.765,1.264+b,.128,.128,.041,m.brass,14)
        m.drum(x,5.765,1.292+b,.086,.086,.038,m.sage,14)
    # Steeping kettle and plumbing.
    m.box(-5.196,7.026,.529,3.807,1.166,.961,m.wood,True,cut=.059)
    m.box(-5.196,7.026,1.012,3.91,1.226,.087,m.bronze,True,cut=.071)
    for j in range(3):
        x=-6.453+1.237*j
        m.drum(x,7.061,1.153,.412,.412,.195,m.graphite,24)
        m.drum(x,7.061,1.738,.39,.39,1.,m.brass,28)
        m.drum(x,7.061,2.282,.429,.429,.176,m.bronze,24)
        m.drum(x,7.061,2.371,.292,.292,.138,m.cobalt,20)
        m.beam((x,7.061,2.358),(x,7.061,3.946),.125,m.bronze,n=10)
        m.beam((x,7.061,3.946),(x,9.722,3.946),.123,m.bronze,n=10)
        for z in (1.39,2.063):
            m.ring(x,7.061,z,.411,.411,.036,.073,m.cobalt,24)
        m.elevation(x,6.653,1.782).drum(.0,.0,.0,.152,.152,.093,m.linen,20)
        m.beam((x,6.592,1.782),(x+.079,6.592,1.876),.014,m.wine)
        m.beam((x,6.686,1.246),(x,6.37,1.246),.083,m.bronze,n=10)
        m.box(x,6.48,1.354,.174,.052,.036,m.wine)
        m.beam((x,6.482,1.24),(x,6.482,1.353),.021,m.brass)
    drawers(m.moved(1.706,9.027,.066),10,42)
    drawers(m.moved(6.661,9.027,.066),6,24)
    drawers(m.moved(-8.215,4.146,.066,yaw=90.),7,75)


def samples(m):
    # Three separate lids lift to reveal the new crop. Each tin is
    # legible from the door as well as from the shop floor.
    q=m.moved(-4.74,1.324,yaw=180.)
    q.box(.0,.0,.533,4.03,.906,.946,m.wood,True,cut=.167,segments=2)
    q.box(.0,.0,.993,4.211,1.,.112,m.timber,True,cut=.162,segments=2)
    q.box(.0,.0,.858,4.1,.93,.046,m.brass)
    for i,(label,body,leaf) in enumerate((("PEEL",m.orange,m.hide),("MOSS",m.sage,m.leaf),("EMBER",m.wine,m.oxide))):
        x=(i-1)*1.178
        q.drum(x,.0,1.099,.351,.351,.091,m.bronze,24,True)
        q.ring(x,.0,1.296,.289,.289,.028,.319,body,24)
        q.drum(x,.0,1.396,.276,.276,.041,leaf,24)
        q.drum(x,.0,1.261,.275,.275,.321,-1,12,True)
        q.ring(x,.0,1.452,.294,.294,.027,.044,m.brass,24)
        q.box(x,-.467,.597,1.066,.075,.319,m.bronze)
        q.text(label,x,-.513,.607,.849,.147,m.linen)
        dice=Random(12+i)
        for j in range(49):
            u=dice.uniform(-.144,.144)
            v=dice.uniform(-.144,.144)
            q.moved(x+u,v,1.419+dice.uniform(.0,.02),yaw=dice.random()*360.).box(.0,.0,.0,.091,.024,.017,leaf if j%5 else m.hide,cut=.006)


def lid(m):
    m.drum(.0,.0,.0,.308,.308,.053,m.bronze,32)
    m.drum(.0,.0,.033,.239,.239,.027,m.brass,24)
    m.drum(.0,.0,.084,.078,.078,.09,m.wood,16)
    m.ring(.0,.0,.052,.172,.172,.012,.021,m.warm,24)


def facade(q,half,left,right,window):
    # Full-height sliding shutters bank either side of a flush portal.
    for a,b in ((-half,left),(right,half)):
        x=.5*(a+b);w=b-a
        q.box(x,.0,.384,w,.322,.772,q.adobe,True)
        q.box(x,.0,.796,w+.057,.457,.109,q.wood,True)
        q.window(x,.0,1.988,w,2.277)
        q.box(x,.0,3.441,w,.27,.623,q.timber,True)
        for u in (a+.066,b-.066):
            q.box(u,.0,1.969,.139,.286,3.919,q.wood,True)
        if window:
            count=max(3,math.ceil(w/1.549))
            for i in range(count-1):
                u=a+(i+1)*w/count
                q.box(u,.0,2.009,.081,.168,2.34,q.bronze)
            for i in range(6):
                q.box(x,-.124,2.622+.081*i,w-.083,.052,.032,q.wood)
    q.box((left+right)*.5,.0,3.464,right-left,.204,.67,q.wood,True)


def build(m):
    m.box(.0,4.781,-.071,17.637,9.988,.273,m.stone,True,cut=.203)
    # Solid walls bear the two tall stock cupboards.
    m.box(.0,9.527,2.119,17.206,.28,4.224,m.plaster,True)
    m.box(-8.637,4.739,2.117,.289,9.643,4.22,m.adobe,True)
    for x in (-8.418,-5.663,-2.912,-.084,2.47,5.288,8.446):
        m.box(x,9.363,2.031,.163,.18,3.963,m.wood,True)
    facade(m,8.731,-1.594,1.594,True)
    facade(m.moved(8.67,4.762,yaw=90.),4.773,-2.24,.596,True)
    for x in (-8.622,-1.635,1.635,8.622):
        for y in (-1.642,9.527):
            m.box(x,y,2.144,.209,.209,4.301,m.wood,True,cut=.052)
            m.drum(x,y,.299,.206,.206,.786,m.bronze,12,True)
            m.drum(x,y,3.677,.19,.19,.191,m.brass,12)
    m.box(.0,4.12,3.979,18.439,11.873,.409,m.wood,True,cut=.161)
    # Two curved copper roofs, cap rain spines and projecting purlins.
    for side in (-1,1):
        roof=[]
        for j in range(17):
            u=j/16.
            x=side*9.751*u
            edge=4.49+1.732*(1.-u)**2+.491*u**7
            roof.append((x,edge))
        for y in (-2.338,10.75):
            for a,b in zip(roof,roof[1:]):
                m.beam((a[0],y,a[1]),(b[0],y,b[1]),.273,m.bronze,depth=.214)
                m.beam((a[0],y,a[1]-.139),(b[0],y,b[1]-.139),.183,m.timber,depth=.092)
        for j,(a,b) in enumerate(zip(roof,roof[1:])):
            x,z=a;u,h=b
            m.beam((x,4.206,z),(u,4.206,h),13.066,m.cobalt,depth=.187,solid=True)
            m.beam((x,4.206,z+.077),(x-.027,4.206,z+.092),13.08,m.bronze,depth=.198)
            if j%3==1:
                m.beam((x,-2.443,z-.171),(x,10.908,z-.171),.122,m.timber)
    m.beam((.0,-2.322,6.296),(.0,10.89,6.296),.174,m.brass,n=8)
    third_bell.exchange(m)
    for x in (-7.147,-3.673,3.673,7.147):
        # Pull the inner pair into the recess. Leave the corner
        # pendants, rain chains and existing work lights in place.
        lantern(m,x,-1.559 if abs(x)>4. else -1.032,2.906,True)
    for x in (-4.72,1.731,5.856):
        lantern(m,x,4.07,2.703,False)
    m.box(.0,2.684,.073,2.16,4.772,.012,m.fabric)
    for x in (-.922,.922):
        m.box(x,2.693,.081,.028,4.573,.006,m.brass)
    from . import stalls
    trade(m)
    samples(m)
    stalls.garden(m)

