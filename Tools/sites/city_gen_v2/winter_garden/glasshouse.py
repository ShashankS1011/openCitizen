"""The bud room, seasonal exhibits and the winter garden above the old conservatory."""
from __future__ import annotations

import math
import random

from ..capital.motifs import arrow, balustrade, corner, navigation, sign
from ..waterfront_mesh import oval
from . import arcade
from .plan import BASE,CAR_X,CAR_Y,COUNTER,EYE,PARK,SKY

BUD=arcade.RECEPTION
GLAZIER=(24.221,3.842,PARK)
GROWER=(7.777,1.852,SKY)


def blade(p,a,r,h,w,mat,drop=.26):
    """Splayed leaf with a raised midrib, curved tip and turned underside."""
    q=p.moved(yaw=a)
    start=(.0,.0,.0)
    tip=(r,.0,h-drop)
    ridge=(r*.549,.0,h+.067*w)
    for side in (-1.,1.):
        outer=(r*.497,w*side,h-w*.41)
        for b in ((start,outer,ridge),(ridge,outer,tip)):
            q.face(b,mat)
            q.face(b[::-1],mat)


def blossom(p,seed,scale=1.,orchid=False):
    """A burst of waxy petals and two or three buds on each mature stalk."""
    rng=random.Random(seed)
    a=rng.random()*360.
    for i in range(29 if orchid else 18):
        r=rng.uniform(.29,.65)*(1.-.29*i/30.)
        h=rng.uniform(.2,.51)+.017*i
        blade(p,a+i*137.5,r*scale,h*scale,rng.uniform(.041,.139)*scale,
              rng.choice([p.sage,p.leaf,p.fabric,p.leaf]),scale*(.41-i*.0107))
    for i in range(13 if orchid else 7):
        t=a+i*2.4
        r=rng.uniform(.117,.387)*scale
        z=rng.uniform(.636,1.054)*scale
        x,y=math.cos(t)*r,math.sin(t)*r
        p.beam((.0,.0,.0),(x,y,z),.011*scale,p.leaf)
        q=p.moved(x,y,z)
        hue=rng.choice([p.linen,p.wall,p.red] if orchid else [p.wine,p.red,p.orange])
        for j in range(6):
            r=rng.uniform(.087,.134)*scale
            blade(q,t+j*60.,r,.052*scale,r*.461,hue,-.023*scale)
        q.drum(.0,.0,.023*scale,.029*scale,.029*scale,.051*scale,p.orange,5)


def pot(p,seed,r=.344,h=.498,show=False):
    """Thrown stoneware with a drain dish, brass inlay and rolled lip."""
    main=(p.plaster,p.blue,p.adobe,p.indigo,p.sand)[seed%5]
    p.loft([oval(.0,.0,z*h,a*r,a*r,18) for z,a in
            ((.0,.621),(.049,.728),(.114,.71),(.354,.864),(.67,.971),(.88,.942),(.918,.997),(1.,1.))],main)
    p.drum(.0,.0,h*.5,r*.94,r*.94,h,-1,12,True)
    for z,a in ((.233,.808),(.319,.873),(.9,.989)):
        p.drum(.0,.0,h*z,a*r,a*r,.031*h,p.brass,18)
    p.drum(.0,.0,h+.002,r*.886,r*.886,.011,p.wood,18)
    blossom(p.moved(z=h),seed,r*2.76,show)


def bed(p,show=False):
    """A raised bed that doubles as a spot to sit alongside the market."""
    z=.734
    p.box(.0,.0,z*.5,3.927,1.14,z,p.stone,True,cut=.371,segments=4)
    p.rim(.0,.0,.639,3.989,1.19,.136,.386,.051,p.bronze,4)
    p.box(.0,.0,.732,3.734,.981,.061,p.wood,cut=.306,segments=4)
    for i in range(9):
        x=(i-4.)*.38
        blossom(p.moved(x,(-1)**i*.22,.742),47+i,.77+i%3*.154,show and i%3!=0)
    for a in (-1.,1.):
        p.box(1.13*a,-.735,.209,.149,.45,.414,p.graphite,True)
    p.box(.0,-.816,.44,2.916,.491,.103,p.woodgrain,True,cut=.112,segments=3)
    for j in range(3):
        p.box(.0,-.814+(j-1)*.158,.501,2.883,.133,.042,p.timber,cut=.046)


def bouquet(p):
    """Tiered endcap, repeated with rotations under the market awnings."""
    for i in range(3):
        h=.145+i*.349
        y=(i-1)*.477
        p.box(.0,y,h*.5,2.486,.476,h,p.timber,True)
        p.box(.0,y-.239,h-.061,2.475,.024,.056,p.brass)
        for j in range(5):
            pot(p.moved((j-2)*.48,y,h),210+j+13*i,.193,.228,i==1 and j%2==0)
    for sign_ in (-1.,1.):
        p.box(sign_*1.221,.651,1.067,.054,.08,2.134,p.bronze,True)
    sign(p.moved(.0,.651,2.06),"CUT FLOWERS",2.588,.419,p.fabric)


def room(p,title):
    """Stationary florists sort and wrap behind the central wooden counter."""
    p.box(.0,1.677,1.911,5.89,.208,3.822,p.timber,True)
    for i in range(13):
        p.box((i-6)*.436,1.551,1.843,.351,.108,3.4,p.wood,cut=.038)
    for i in range(4):
        x=(i-1.5)*1.832
        p.box(x,1.373,1.904,.077,.385,3.808,p.bronze,True)
    for x in (-2.744,2.744):
        p.box(x,-1.134,1.913,.172,.152,3.826,p.wood,True,cut=.037)
        p.box(x,-1.21,1.927,.061,.021,3.271,p.brass)
        p.box(x,.115,3.414,.141,2.623,.116,p.bronze)
    p.box(.0,.014,3.839,6.282,4.25,.172,p.slate,True,cut=.372,segments=3)
    for i in range(13):
        p.box((i-6)*.472,-.061,3.731,.479,4.077,.095,p.fabric if i%2 else p.linen)
        p.box((i-6)*.472,-2.101,3.56,.474,.099,.319,p.fabric if i%2 else p.linen)
        p.elevation((i-6)*.472,-2.101,3.421).drum(.0,.0,.0,.23,.136,.102,p.fabric if i%2 else p.linen,14)
    for x in (-1.691,1.691):
        p.ring(x,-.374,3.393,.598,.598,.058,.059,p.brass,24)
        p.ring(x,-.374,3.372,.587,.587,.051,.041,p.warm,24)
        for a in (-1.,1.):
            p.box(x+.481*a,-.374,3.548,.022,.021,.312,p.trim)
    sign(p.moved(.0,-1.147,2.861),title,5.286,.824,p.fabric)
    for i in range(3):
        z=.592+.822*i
        p.box(.0,1.306,z,5.616,.431,.071,p.sand,True)
        p.box(.0,1.131,z-.046,5.623,.034,.062,p.brass)
        # Mixed sacks of peat, twine and hand-written packets on the back shelves.
        for j in range(11):
            if (j*3+i*7)%11>=9:
                continue
            q=p.moved((j-5)*.491,1.311,z+.035,7.*((3*j+i)%5-2))
            if (j*3+i*7)%8<=3:
                r=.107+.029*((i+j)%3)
                h=.297+((j-i)%4)*.068
                q.drum(.0,.0,h*.5,r,r,h,p.slate if j%3==0 else p.blue if j%4 else p.wine,14)
                q.drum(.0,.0,h*.481,r+.002,r+.002,.163,p.linen,14)
                q.drum(.0,.0,h,r*1.038,r*1.038,.056,p.brass,14)
            else:
                for a in (-1.,1.):
                    h=.356+((i*7+j+int(a))%7)*.04
                    q.box(a*.103,.0,h*.5,.188,.246,h,p.plaster if j%2 else p.indigo,cut=.021)
                    q.box(a*.103,-.124,h*.556,.153,.011,.154,p.leaf if i%2 else p.linen)
                    q.box(a*.103,-.132,h*.511,.108,.009,.021,p.brass)
    p.box(.0,-.971,.472,3.221,.672,.944,p.wood,True,cut=.151,segments=3)
    p.box(.0,-.971,.996,3.318,.761,.104,p.sand,True,cut=.138,segments=4)
    p.rim(.0,-.971,.947,3.291,.724,.036,.151,.039,p.bronze,3)
    for j in range(23):
        p.box((j-11)*.127,-1.313,.472,.077,.041,.809,p.timber,cut=.011)
    for j in range(4):
        c=p.moved(1.037+.259*(j%2),-.818-.279*(j//2),1.048)
        c.drum(.0,.0,.118,.098,.098,.236,p.steel,12)
        c.drum(.0,.0,.181,.106,.106,.034,p.fabric,12)
    pot(p.moved(-1.238,-1.003,1.047),19,.207,.31)
    p.box(-.69,-.99,1.067,.392,.319,.039,p.indigo,cut=.044)
    p.box(-.67,-.99,1.103,.336,.301,.043,p.linen)
    p.box(-.702,-.99,1.128,.063,.315,.018,p.wine)


def exhibits(p):
    """A walk between the specimens with working room behind the potting bench."""
    room(p.moved(*BUD),"STEMS AND SEEDS")
    room(p.moved(*GLAZIER),"THE GRAFT ROOM")
    for z in (BASE,PARK):
        for x in (17.62,21.973,27.304,32.481,39.132):
            for y in (7.11,12.595):
                q=p.moved(x,y,z)
                r=.677 if y>10. else .571
                if x==21.973 and y<10.:
                    continue
                # Distribute the trellis bays at the same pitch as the structural piers.
                for i in range(9):
                    q.box(.0,.0,2.871+(i-4)*.308,1.68,.071,.039,p.timber)
                for a in (-1.,1.):
                    q.box(a*.807,.0,2.523,.069,.073,4.999,p.bronze,True)
                q.box(.0,.0,.392,r*2.681,r*1.993,.784,p.linen,True,cut=.221,segments=3)
                q.box(.0,.0,.789,r*2.572,r*1.927,.043,p.wood,cut=.207,segments=3)
                blossom(q.moved(z=.796),782+round(x*y*z),r*2.876,True)
                for i in (-1.,1.):
                    blossom(q.moved(i*.571,-.331,.796),76+int(i),.692)
    for z in (BASE,PARK):
        sign(p.moved(31.,-8.842,z+3.791),"03 WINTER GARDEN",4.327,.597)
        p.beam((31.,-8.826,z+3.992),(31.,-8.826,z+4.957),.063,p.bronze)
        if z==BASE:
            q=p.moved(35.754,-5.216,z+3.836)
            sign(q,"02 CANOPY",3.092,.614)
            for side in (-1.,1.):
                q.beam((side,0.,.21),(side,0.,3.152),.05,p.bronze)
        q=p.moved(22.163,7.412,z+4.023)
        navigation(q,"WG",.641,True)
        drop=(5.381 if z==PARK else 6.93)-4.
        q.box(.0,.0,drop*.5-.03,.072,.063,drop,p.steel)

