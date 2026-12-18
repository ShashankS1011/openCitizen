"""Civic rail canopies and platform identity at the two ends of the rim line."""
from __future__ import annotations


def rib(p,colour,lamp):
    # Cast posts are deep enough to carry the load of both sign cabinets.
    for s in (-1.,1.):
        q=p.moved(x=s*2.438,side=s)
        q.taper(0.,0.,0.,.548,1.013,.13,
                [(.0,.0),(.138,.0),(.214,.052),(.454,.052),(.536,.102),(3.93,.102)],
                p.steel,True,n=3)
        q.box(.0,.0,.271,.514,.933,.315,p.bronze,True,cut=.089,segments=3)
        q.box(.0,.0,2.163,.424,.877,3.47,colour,True,cut=.132,segments=4)
        for k in range(4):
            q.box(-.217,-.252+.168*k,1.781,.041,.119,2.495,p.wood,cut=.014)
        for side in (-1.,1.):
            q.box(.0,.454*side,1.992,.233,.102,2.747,p.graphite,cut=.039)
            q.box(.0,.512*side,1.943,.087,.047,2.321,lamp,cut=.021)
            for k in range(3):
                q.box(-.001,.497*side,3.222-.111*k,.178,.041,.038,p.brass)
        q.beam((.0,0.,2.957),(-1.239,.0,4.357),.651,p.hull,.781)
        q.beam((-.267,.0,2.732),(-1.568,.0,4.171),.122,p.brass,.713)
        q.beam((-.346,.0,2.686),(-1.727,.0,4.217),.085,lamp,.527)
        for j in range(4):
            q.box(-.396-j*.255,.0,3.619+j*.222,.129,.955,1.086-j*.116,colour,cut=.029)
    p.box(.0,.0,4.312,5.432,1.361,.461,p.slate,True,cut=.213,segments=3)
    p.box(.0,.0,4.117,4.989,1.36,.214,p.hull,cut=.212,segments=3)
    for i in range(19):
        p.box((i-9)*.225,.0,3.978,.164,1.278,.176,p.timber,cut=.041)
    p.box(.0,.0,3.889,4.11,.323,.116,lamp,cut=.045)


def directory(q,colour,lamp,number,title,sub):
    q.elevation().box(.0,3.85,.619,4.592,1.188,.323,colour,cut=.271,segments=5)
    q.elevation().box(.0,3.848,.767,4.503,1.076,.162,q.brass,cut=.213,segments=5)
    q.elevation().box(.0,3.849,.864,4.423,.998,.127,q.darkport,cut=.166,segments=5)
    q.elevation().box(-1.624,3.841,.935,.897,.81,.044,colour,cut=.131,segments=4)
    q.text(number,-1.623,-.965,3.842,.717,.427,q.white)
    q.text(title,.407,-.941,4.028,2.762,.268,q.white)
    q.text(sub,.391,-.941,3.621,2.767,.165,lamp)
    q.box(.458,-.936,3.83,2.877,.019,.016,q.brass)
    for side in (-1.,1.):
        q.box(side*2.105,-.929,3.856,.053,.028,.513,lamp)
        q.box(side*1.823,-.494,3.214,.796,.251,.127,q.trim,cut=.041)
        q.box(side*1.81,-.519,3.127,.677,.153,.068,lamp,cut=.062)


def build(p,west):
    # Looking in the +X direction. Site coordinates are right-handed.
    q=p.moved(yaw=-90.)
    colour=p.orange if west else p.blue
    lamp=p.warm if west else p.cyan
    rib(q,colour,lamp)
    directory(q,colour,lamp,"01" if west else "02",
              "RIM SHUTTLE" if west else "RIM TRANSFER",
              "TEA   SUNDIAL" if west else "BERTH   DISPATCH")
    directory(q.moved(yaw=180.),colour,lamp,"01" if west else "02",
              "ARRIVALS" if west else "RIM SHUTTLE",
              "GALLERIA" if west else "ARRIVALS")
    # Guide strips stop at the existing blue lines rather than crossing.
    for s in (-1.,1.):
        p.box(.0,s*1.129,.027,1.875,.185,.014,colour,cut=.057)
        for i in range(9):
            p.box((i-4)*.193,s*1.127,.038,.088,.109,.019,p.brass,cut=.024)
        for j in range(3):
            x=(.509-j*.263)*s
            for d in (-1.,1.):
                p.beam((x-.073*s,(.526+d*.24)*s,.023),(x+.092*s,.526*s,.023),.063,p.hull,.015)
    p.label("01" if west else "02",.0,.0,.026,.527,.31,p.white)


def backdrop(p,west):
    """Rail-side glass map cabinets cantilevered over the waiting bench."""
    col=p.orange if west else p.blue
    tone=p.warm if west else p.cyan
    p.elevation().box(.0,2.973,.0,4.874,1.632,.233,col,cut=.201,segments=5)
    p.elevation().box(.0,2.971,.122,4.746,1.522,.14,p.darkport,cut=.142,segments=4)
    p.text("NEXT   STOP",-.927,-.201,3.485,1.873,.131,tone)
    p.text("BERTH  02" if west else "GALLERIA",.944,-.206,3.482,1.402,.173,p.white)
    for x in (-1.776,1.776):
        p.box(x,.0,4.03,.159,.14,.739,p.brass)
        p.box(x,.0,3.94,.204,.179,.307,p.hull)
    p.box(.0,-.197,3.071,3.634,.021,.059,col)
    for j,(title,x) in enumerate((("ARRIVALS",-1.644),("LOUNGE",-.562),("DOCK",.533),("BERTH",1.611))):
        q=p.elevation(x,-.221,3.066)
        q.ring(.0,.0,.0,.135,.135,.037,.029,tone if j in (0,3) else p.steel,16)
        q.drum(.0,.0,.0,.09,.09,.027,p.white if j in (0,3) else p.black,16)
        p.text(title,x,-.212,2.674,.813,.113,p.wall)
    p.box(.0,-.23,2.415,4.031,.05,.032,tone)
    # Stepped edge lighting and a shallow armrest beside the waiting area.
    for s in (-1.,1.):
        q=p.moved(x=s*2.602)
        q.box(.0,.0,1.786,.181,.27,3.554,p.trim,True,cut=.047)
        q.box(.0,-.142,1.978,.118,.078,3.023,col,cut=.023)
        q.box(.0,-.192,1.991,.046,.021,2.771,tone)
        q.box(.0,-.488,.316,.618,1.193,.618,p.bronze,True,cut=.117,segments=3)
        q.box(.0,-.481,.631,.661,1.253,.076,p.stone,True,cut=.119,segments=3)
        q.box(.0,-.283,.671,.472,.287,.034,p.graphite,cut=.033)
        q.box(.0,-.263,.689,.306,.139,.016,p.cyan,cut=.03)
