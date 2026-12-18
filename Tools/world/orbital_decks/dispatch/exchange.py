"""Glazed transfer room and pressure hall for the parcel tender berths."""
from __future__ import annotations

import math

from ..passage import threshold
from . import dimensions as a


H=6.582
W=a.RIGHT-a.LEFT
MID=.5*(a.RIGHT+a.LEFT)


def pier(p,h=H):
    p.taper(0.,.0,-.044,.73,.956,.147,
            [(.0,.0),(.31,.0),(.39,.071),(1.181,.071),(1.314,.143),
             (h-1.179,.143),(h-.334,.0),(h+.095,.0)],p.graphite,n=3)
    p.box(.0,.0,h*.5,.488,.754,h,-1,True)
    p.box(.0,-.467,.694,.365,.053,.382,p.orange,cut=.018)
    p.box(.0,-.359,2.992,.231,.061,3.261,p.hull)
    p.box(.0,-.397,2.906,.051,.033,2.898,p.cyan)
    p.box(.0,-.354,5.238,.162,.096,.524,p.trim)
    for s in (-1.,1.):
        p.beam((s*.218,-.201,4.916),(s*1.47,-.192,h-.08),.216,p.slate,.371)
        p.beam((s*.212,-.466,4.916),(s*1.459,-.466,h-.066),.079,p.brass)


def panel(p,w,h=H):
    # The inner rail is part of the real viewing sill.
    p.box(.0,.0,.277,w,.403,.552,p.slate,True)
    p.box(.0,.0,h-.511,w,.48,1.082,p.hull,True)
    p.window(.0,.0,(h-.499)*.5,w,h-1.562)
    p.box(.0,-.172,.593,w,.361,.115,p.graphite,True)
    p.box(.0,-.166,h-1.038,w,.421,.148,p.graphite)
    p.box(.0,-.272,h-1.154,w-.621,.187,.079,p.white)
    p.beam((-w*.5,-.323,1.002),(w*.5,-.323,1.002),.062,p.brass,n=10)
    for x in (-w*.416,.0,w*.416):
        p.beam((x,-.132,.488),(x,-.323,.998),.061,p.steel)
    for i in range(4):
        x=(i-1.5)*.231
        p.beam((x-.091,-.208,h-.638),(x+.057,-.208,h-.349),.075,p.bronze,.018)
    p.box(.0,.223,.229,w,.281,.385,p.hull)
    p.box(.0,.221,h-.447,w,.321,.762,p.slate)
    p.box(.0,.389,h-.593,w*.79,.037,.154,p.blue)


def portal(p):
    """Replacing the north wall only. The centre stays entirely open."""
    for s,lo,hi in ((-1.,-6.5,-1.513),(1.,1.513,9.5)):
        count=2 if s>0. else 1
        w=(hi-lo)/count
        for j in range(count):
            q=p.moved(x=lo+(j+.5)*w)
            panel(q,w,6.021)
            if j:
                q.box(-.5*w,0.,2.998,.166,.487,5.996,p.graphite,True)
    threshold(p,width=3.248)
    p.box(.0,0.,4.704,3.122,.487,2.665,p.slate,True)
    for yaw,name,sub in ((.0,"DISPATCH","FREIGHT AND MAIL"),(180.,"TRANSFER","RIM LINE   BERTH 02")):
        q=p.moved(yaw=yaw)
        q.elevation().box(.0,4.092,.391,4.388,1.133,.337,p.graphite,cut=.186,segments=3)
        q.elevation().box(.0,4.093,.571,4.203,.998,.126,p.darkport,cut=.133,segments=3)
        q.text(name,.0,-.657,4.284,3.364,.356,p.warm)
        q.text(sub,.0,-.657,3.846,3.28,.177,p.wall)
        for side in (-1.,1.):
            q.box(side*1.912,-.645,4.087,.057,.056,.654,p.cyan)
            q.box(side*1.587,-.252,2.012,.122,.308,2.715,p.hull)
            q.box(side*1.599,-.421,2.066,.055,.034,1.097,p.lit)


def shell(p):
    # 39.5 by 22 m. The east wall faces the capital pad, but is tucked
    # behind the tower, clear of the actual landing and approach volumes.
    p.taper(MID,11.,.0,W,22.,.454,
            [(-3.54,.396),(-2.476,.194),(-1.323,.037),(-.25,.0),(-.061,.0)],p.slate,True,n=3)
    p.box(MID,11.,-.195,W,22.,.39,p.deck,True)
    p.box(MID,11.,H+.156,W,22.,.425,p.graphite,True)
    for edge in (a.LEFT,a.RIGHT):
        side=1. if edge==a.LEFT else -1.
        for i in range(4):
            v=i*5.5
            panel(p.moved(edge,v+2.75,yaw=side*90.),5.5)
        for y in (.236,5.5,11.,16.5,21.739):
            pier(p.moved(edge,y,yaw=side*90.))
    # The southern windows look over the shuttle guideway. The remaining
    # width mates with the open entrance in the transfer wall.
    for i in range(5):
        x=a.LEFT+2.55+i*5.1
        panel(p.moved(x=x,yaw=180.),5.1)
    for i in range(1,6):
        pier(p.moved(x=a.LEFT+i*5.1,yaw=180.))
    # Observation face. Mullions stay clear of the three berths.
    for lo,hi in ((a.LEFT,-30.5),(-30.5,-19.5),(-19.5,-8.5),(-8.5,2.5),(2.5,a.RIGHT)):
        panel(p.moved(x=(lo+hi)*.5,y=22.),hi-lo)
    for x in (-30.5,-19.5,-8.5,2.5):
        pier(p.moved(x=x,y=22.))
    for i in range(11):
        x=MID+(i-5)*3.54
        p.box(x,11.,H-.048,3.472,21.111,.386,p.slate,cut=.139)
        p.box(x,11.,H-.226,2.841,20.419,.332,p.darkport,cut=.187)
        for j in range(5):
            y=2.841+j*4.09
            p.box(x,y,H-.401,2.629,3.705,.217,p.hull,cut=.262,segments=3)
            p.box(x,y,H-.5,2.365,3.423,.134,p.graphite,cut=.185)
            for k in range(4):
                p.box(x-.813+.542*k,y,H-.561,.241,3.147,.088,p.warm if i%3==2 else p.white,cut=.087)
            if j in (0,4):
                p.box(x,22. if j else .0,H+.483,2.686,.748,.514,p.trim,cut=.121)
        p.box(x,11.,H+.392,3.487,20.911,.357,p.slate,cut=.328)
        p.box(x,11.,H+.567,3.042,20.441,.18,p.hull,cut=.345)
        for y in (3.5,11.,18.5):
            p.box(x,y,H+.689,2.406,2.668,.145,p.trim,cut=.202)
            for k in range(7):
                p.box(x,y+(k-3)*.281,H+.814,2.184,.167,.106,p.graphite,cut=.041)
    for y in (1.944,7.526,12.817,20.663):
        p.box(MID,y,H-.369,W,.477,.817,p.graphite,cut=.136)
        p.box(MID,y,H-.785,W-.092,.573,.093,p.steel)
        p.box(MID,y,H-.838,W-1.694,.092,.034,p.blue)
    for i in range(11):
        x=MID+(i-5)*3.54
        p.box(x,11.,-2.698,.526,21.34,.953,p.graphite)
        p.beam((x,21.919,-.731),(x,18.92,-4.004),.496,p.hull)
        p.beam((x,18.92,-4.004),(x,4.4,-4.004),.44,p.steel)
        p.beam((x,4.4,-4.004),(x,1.2,-.731),.496,p.hull)


def floor(p):
    for i in range(16):
        x=MID+(i-7.5)*2.388
        for j in range(9):
            y=1.503+j*2.356
            p.box(x,y,.005,2.372,2.338,.012,p.slate if (i+j)%4==0 else p.deck,cut=.114)
            if (i+j)%4==0:
                p.box(x,y+.973,.013,1.869,.036,.005,p.trim)
    p.box(.0,3.074,.014,3.928,6.152,.023,p.carpet,cut=.037)
    for s in (-1.,1.):
        p.box(s*1.429,2.853,.025,.146,5.703,.009,p.orange)
        p.box(s*1.638,2.853,.025,.026,5.703,.009,p.white)
    p.box(-12.647,12.123,.016,30.972,3.631,.021,p.carpet,cut=.73,segments=5)
    for side in (-1,1):
        p.box(-12.634,12.123+side*1.627,.028,29.883,.085,.013,p.steel)
    for j,x in enumerate(a.BAYS):
        mark=[p.blue,p.orange,p.linen][j]
        for side in (-1,1):
            p.box(x+side*2.414,17.719,.021,.141,7.406,.019,mark)
            p.box(x+side*2.604,17.719,.021,.054,7.406,.019,p.trim)
        p.ring(x,15.287,.027,1.361,1.361,.07,.016,p.brass,40)
        p.label("0"+str(j+1),x,12.114,.032,1.453,1.297,p.hull)


def stage(p):
    shell(p)
    floor(p)

