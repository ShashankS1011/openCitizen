"""Freestanding steel stair with an intermediate landing and a continuous grade."""
from .plans import RUN, PITCH, STAIR, TREAD, RISE
from ..harbour.metal import plate
from .fabrication import tube, GRATE


def handrail(m,x,z,x2,z2,n):
    for side in (-1,1):
        y=side*(STAIR*.5-.128)
        a=m.moved(0,y)
        for h,w,mat in ((1.087,.072,m.steel),(.993,.048,m.orange),(.456,.038,m.steel),(.144,.073,m.graphite)):
            a.beam((x,0.,z+h),(x2,0.,z2+h),w,mat,n=10 if h>.96 else 4)
        for j in range(n):
            t=(j+.5)/n
            p=a.moved(x+(x2-x)*t,0.,z+(z2-z)*t)
            p.box(0,0,.410,.078,.102,1.31,m.graphite,cut=.009)
            p.box(0,0,.156,.158,.162,.256,m.steel,cut=.026)
            p.box(0,0,.969,.134,.152,.128,m.tire,cut=.015)
            p.box(0,-side*.076,.985,.066,.012,.034,m.warm,cut=.004)
        # Closed, smooth guard, keeping the walking path independent of each bolt.
        plate(a.elevation(),[(x,z-.2),(x2,z2-.2),(x2,z2+1.11),(x,z+1.11)],-.06,.06,-1,True)


def flight(m):
    count=RISE//2
    slope=TREAD*count
    mid=RUN-slope*2
    h=PITCH*.5
    rise=h/count
    for x,z in ((0,0),(slope+mid,h)):
        f=m.moved(x,0,z)
        # The collision top passes through the centre of every tread.
        plate(f.elevation(),[(-.042,-.216),(slope+.042,h-.216),(slope+.042,h+.022),(-.042,-.022)],
              -STAIR*.5,STAIR*.5,-1,True)
        for i in range(count):
            a=f.moved((i+.5)*TREAD,0,(i+.5)*rise)
            a.box(0.,0.,-.038,TREAD-.006,STAIR-.185,.077,GRATE)
            a.box(-TREAD*.5+.019,0.,-rise*.59,.039,STAIR-.189,rise,m.graphite)
            a.box(-TREAD*.5+.028,0.,-.007,.057,STAIR-.156,.027,m.steel)
            for v in (-.031,.012,.069):
                a.box(v,0,.002,.021,STAIR-.288,.005,m.tire)
            for side in (-1,1):
                q=a.moved(0,side*1.123,0)
                q.box(-.109,0,.006,.043,.238,.01,m.orange)
                if i%4==0:
                    q.box(-.15,0.,-.102,.051,.24,.081,m.black,cut=.009)
                    q.box(-.179,0.,-.104,.009,.184,.028,m.honey)
        for side in (-1,1):
            a=f.moved(y=side*1.426)
            a.beam((0,0,-.114),(slope,0,h-.114),.155,m.slate,.278)
            a.beam((0,0,-.22),(slope,0,h-.22),.208,m.graphite,.071)
            a.beam((0,side*.074,-.14),(slope,side*.074,h-.14),.034,m.orange,n=6)
            a.beam((0,0,.055),(slope,0,h+.055),.12,m.steel,.13)
            a.beam((0,-side*.777,-.247),(slope,-side*.777,h-.247),.144,m.tire,.242)
            for j in range(4):
                dx=(j+.5)*slope/4.
                a.box(dx,side*.085,dx*h/slope-.122,.164,.055,.234,m.steel,cut=.008)
        handrail(f,0,0,slope,h,4)
    m.box(RUN*.5,0,h-.129,mid+.06,STAIR,.258,m.graphite,True)
    m.box(RUN*.5,0,h-.03,mid-.04,STAIR-.184,.069,m.deck)
    for x,z in ((slope,h),(RUN-slope,h),(RUN,PITCH)):
        m.box(x,0,z-.054,.165,STAIR-.09,.122,m.steel)
        m.box(x+.042,0,z+.008,.029,STAIR-.206,.007,m.orange)
    handrail(m,slope,h,RUN-slope,h,2)
    # Both diagonal strings meet the transverse landing rib. The pair of
    # flared supports under the landing carry the lower lintel.
    for side in (-1,1):
        f=m.moved(RUN*.5,side*1.248,0)
        f.taper(0,0,0,.64,.541,.121,((-.024,0),(.162,0),(.26,.067),(.315,.067)),m.slate)
        f.box(0,0,h*.5,.385,.298,h-.34,m.graphite,cut=.044)
        f.box(0,side*.146,h*.5,.185,.059,h-.55,m.bronze,cut=.012)
        for delta in (-1.,1.):
            f.beam((0,0,h-1.24),(.756*delta,0,h-.23),.187,m.slate,.278)
        f.solid(0,0,h*.5,.532,.478,h,cut=.06)
        f.box(0,0,h-.302,mid+.18,.336,.232,m.graphite,cut=.042)
        f.box(0,side*.185,h-.252,mid-.163,.043,.071,m.amber,cut=.012)
    # Bed the collision shoe in the landing. The visible metal flashing
    # runs back down the stair, where collision follows the continuous ramp.
    m.box(RUN-.04,0,PITCH-.11,.206,STAIR-.126,.22,m.slate)
    m.solid(RUN+.025,0,PITCH-.11,.074,STAIR-.126,.22)
    m.fixture('shade',(RUN*.5,0,h-.354),(0.,0.,-1.),(1.1,.3),519,3.31,(.97,.459,.092))

