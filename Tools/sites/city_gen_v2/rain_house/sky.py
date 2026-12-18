"""Night tea under the windcatcher. A continuous guarded roof walk leads
back above the clock bridge and out over the original paired galleries.
"""
from __future__ import annotations

import math
from random import Random

from . import plan as a
from .craft import (arrow,block,cloth,courses,grille,lantern,oval,portal,pot,prism,
                    quatrefoil,rect,rosette,rug,sign,tile_band)


def parapet(p,x,y,u,v,k=0):
    """A waist wall with a cool sandstone cap and openings at eye height."""
    width=math.hypot(u-x,v-y)
    q=p.moved((x+u)*.5,(y+v)*.5,a.SKY,math.degrees(math.atan2(v-y,u-x)))
    q.box(.0,.0,.174,width,.217,.381,p.adobe,True)
    q.box(.0,.0,.406,width,.232,.091,p.sand,True)
    n=max(1,round(width/1.481))
    for j in range(n):
        w=width/n
        frame=q.moved((j-(n-1)*.5)*w,.0,.721)
        if k%2:
            grille(frame,w-.064,.611,max(2,round(w/.245)),2,p.woodgrain,True)
        else:
            frame.box(.0,.0,.0,w-.041,.124,.514,p.hull,True)
            for side in (0.,180.):
                tile_band(frame.moved(yaw=side),.0,-.072,.0,w-.114,.26,p.cobalt,p.wall)
    q.box(.0,.0,1.049,width,.319,.128,p.sand,True,cut=.041)
    for j in range(n+1):
        v=q.moved(x=(j-n*.5)*width/n)
        v.box(.0,.0,.581,.203,.218,1.155,p.adobe,True,.03)
        v.box(.0,.0,1.159,.237,.26,.075,p.bronze,cut=.043)
        if not j or j==n or j%3==2:
            v.drum(.0,.0,1.221,.068,.068,.098,p.warm,8)
            v.drum(.0,.0,1.274,.081,.081,.031,p.woodgrain,8)


def terrace(p):
    h=a.SKY
    # Stair landing opens onto the crown of the bridge. Below this
    # threshold the lattice still closes the hall on the middle storey.
    q=p.moved(5.801,10.285,a.UPPER)
    q.box(.0,.0,.335,1.973,.241,.696,p.adobe,True)
    q.box(.0,.0,3.147,1.973,.266,.407,p.hull,True)
    grille(q.moved(z=1.791),1.917,2.21,6,7,p.woodgrain,True)
    q.box(.0,.0,2.997,1.97,.332,.063,p.timber)
    block(p,-.06,7.684,h-.291,7.331,10.408,h,p.stone,True)
    # Integrated parapets around the light wells, stairs and two domes.
    parapet(p,-.004,7.769,7.248,7.769,1)
    parapet(p,7.229,7.826,7.229,10.203)
    parapet(p,-3.417,2.381,-3.417,10.244,1)
    parapet(p,-3.418,10.229,-1.384,10.229)
    parapet(p,.011,5.849,.011,7.799,1)
    parapet(p,2.527,10.218,4.548,10.218)
    parapet(p,4.643,10.217,4.643,14.641,1)
    parapet(p,4.693,14.397,4.693,18.306)
    parapet(p,4.694,18.382,12.582,18.382,1)
    parapet(p,12.613,14.15,12.613,18.394)
    # Close the narrow gap around the old dome lantern, without a
    # barrier across the public path from the stairs to the overlook.
    block(p,-1.44,9.976,h-.216,2.781,10.242,h+.766,p.hull,True)
    p.box(.672,10.083,h+.793,4.217,.308,.094,p.sand)
    tile_band(p,.681,9.949,h+.517,3.762,.211,p.blue,p.wall,16)
    for x in (-1.24,2.446):
        lantern(p,x,9.831,h+1.014,.131,.276)
    # Main roof and balcony. Two exposed girders and the original
    # terrace wall carry the new floor. No pilaster enters the market.
    block(p,-3.416,2.309,h-.312,7.815,5.92,h,p.hull,True)
    block(p,3.912,-1.881,h-.282,7.846,2.309,h,p.woodgrain,True)
    for x in (4.422,7.563):
        for y in (-1.434,1.612):
            p.box(x,y,1.783,.262,.263,3.41,p.timber,True,cut=.042)
            p.box(x,y,1.027,.294,.295,.12,p.bronze)
            for s in (-1.,1.):
                p.beam((x,y,2.731),(x+s*.633,y,3.342),.138,p.woodgrain,.137)
            p.box(x,y,3.202,.336,.39,.26,p.stone,cut=.046)
    for y in (-1.432,.0,1.622,3.462,5.642):
        p.box(5.853,y,3.372,4.461,.274,.278,p.woodgrain,True)
    for y in (3.144,5.296):
        p.box(3.841,y,3.132,8.173,.231,.32,p.timber)
        for x in (1.116,6.882):
            p.beam((x,1.986,2.012),(x,y,3.019),.17,p.timber,.21,True)
    for i in range(10):
        p.box(4.146+i*.385,.207,h-.017,.372,3.942,.052,p.timber,cut=.014)
    parapet(p,-3.424,2.436,.111,2.436)
    parapet(p,.177,2.412,4.041,2.412)
    parapet(p,3.999,-1.768,3.999,2.374,1)
    parapet(p,4.036,-1.733,7.733,-1.733,1)
    parapet(p,7.738,-1.741,7.738,5.822,1)
    parapet(p,.0,5.824,7.75,5.824)
    # Shaded teahouse and removable rugs. Leave the view of the upper
    # market unobstructed from both real guest seats and both standing rails.
    for x in (-.872,4.082,7.577):
        for y in (2.551,5.674):
            p.box(x,y,5.209,.129,.128,3.084,p.woodgrain,True,cut=.019)
            for z in (4.052,6.076,6.314):
                p.box(x,y,z,.17,.172,.101,p.brass,cut=.026)
            p.beam((x,y,6.391),(x-.372,y,6.71),.061,p.bronze)
        p.box(x,4.096,6.672,.126,3.997,.11,p.timber)
    for x,w in ((1.57,5.014),(5.838,3.613)):
        cloth(p,x,4.123,6.741,w,3.36,.382,p.linen if x<3. else p.hide,p.cobalt,int(x))
        for dx in ((-2.077,1.948) if x<3. else (-.88,.71)):
            lantern(p,x+dx,4.032,6.222,.138,.331,stem=.217)
    cloth(p,9.894,a.HIGH,6.184,5.03,4.31,.314,p.hide,p.wine,3)
    rug(p,5.942,.493,h+.009,3.03,3.677,1)
    rug(p,5.802,12.309,h+.001,1.331,3.536,0)
    # The turn under the flag is a small notice point, not a dead end.
    sign(p,5.947,17.904,5.395,2.058,.613,"WIND   PRESS",p.warm,p.fabric,"COOLING   YARD")
    for j in range(2):
        p.box(5.138+j*1.633,17.917,4.566,.095,.098,1.733,p.timber)
    trough(p.moved(5.942,17.347,h))
    trough(p.moved(-2.789,5.569,h,90.))
    for y in (11.046,13.381):
        lantern(p,4.771,y,h+1.36,.113,.284)
        p.beam((4.772,y,h+.996),(4.772,y,h+1.293),.062,p.bronze,n=8)
    q=p.moved(4.735,12.207,h,90.)
    sign(q,.0,-.024,1.225,1.663,.41,"MINT   TEA",p.lit,p.fabric)
    arrow(q,.576,-.064,1.225,180.,.137,p.lit)


def trough(p):
    p.box(.0,.0,.205,1.6,.461,.398,p.timber,True,.062)
    p.rim(.0,.0,.376,1.678,.538,.062,.086,.091,p.bronze)
    p.box(.0,.0,.422,1.572,.441,.019,p.graphite,cut=.048)
    rng=Random(43)
    for j in range(12):
        plant=p.moved((j-5.5)*.124,rng.uniform(-.153,.153),.386,yaw=rng.uniform(.0,360.))
        h=rng.uniform(.177,.536)
        for i in range(6):
            q=plant.moved(yaw=i*59.)
            top=(h*.431,.0,h*(1.-.031*i))
            mid=(h*.188,.0,h*.615)
            a=[(.0,.0,.0),(mid[0],-.031,mid[2]),top,(mid[0],.031,mid[2])]
            q.face(a,p.leaf if i%3 else p.sage)
            q.face(a[::-1],p.sage)


def sherbet(p):
    """The work surface has the surveyed handoff lip at y=-.805 m.
    The offset of the vendor's hip, hands and cups is shared with Sundial.
    """
    p.taper(.0,-.487,.0,2.949,.549,.095,
            [(.0,.033),(.142,.033),(.226,.0),(.819,.0),(.92,.044)],p.woodgrain,True)
    courses(p,.0,-.76,.018,2.763,.297,81)
    tile_band(p,.0,-.783,.61,2.81,.321,p.cobalt,p.wall,12)
    for x in (-1.357,-.342,.342,1.357):
        p.box(x,-.781,.483,.054,.111,.841,p.bronze,cut=.014)
    for s in (-1.,1.):
        p.box(s*1.421,-.46,.479,.174,.653,.889,p.timber,True,cut=.035)
    p.taper(.0,-.491,.91,3.202,.754,.107,[(0.,.021),(.024,0.),(.08,0.)],p.brass)
    p.taper(.0,-.493,.982,3.21,.772,.106,
            [(0.,.022),(.026,.0),(.079,.0),(.098,.019)],p.wall,True,4)
    # Two serving trays, copper urn, cork cups and bundled mint cuttings.
    for x in (-1.103,1.108):
        p.drum(x,-.477,1.091,.231,.212,.022,p.bronze,22)
        p.ring(x,-.477,1.108,.229,.218,.028,.02,p.brass,22)
    pot(p,1.113,-.474,1.113,.17,.417,p.bronze,p.brass)
    p.drum(1.114,-.475,1.538,.115,.115,.037,p.brass,16)
    p.beam((1.246,-.477,1.254),(1.361,-.482,1.313),.082,p.brass,n=12)
    p.beam((1.36,-.482,1.313),(1.396,-.482,1.434),.047,p.brass,n=9)
    for j in range(3):
        pot(p,-1.11+.084*(j-1),-.571+.076*(j%2),1.115,.044,.109,p.wall,p.blue,edges=11)
    pot(p,-1.131,-.411,1.117,.083,.191,p.fabric,p.wall,edges=12)
    for j in range(6):
        q=p.moved(-1.132,-.413,1.251,j*61.)
        q.beam((.0,.0,.0),(.08,.0,.163+j*.013),.016,p.leaf,n=6)
        q.beam((.06,.0,.141),(.152,.0,.246),.038,p.sage,.02,n=6)
    # Driftwood hooks pick up the bolted shade frame behind the server.
    for s in (-1.,1.):
        p.box(s*1.316,.914,1.496,.142,.137,2.987,p.woodgrain,True,.026)
        p.beam((s*1.313, .914,2.303),(s*.897, .914,2.756),.086,p.bronze)
        lantern(p,s*.999,.73,2.283,.132,.32,stem=.271)
    p.box(.0,.906,2.945,3.006,.194,.176,p.timber)
    sign(p,.0,.821,2.741,2.251,.601,"WIND    TEA",p.warm,p.cobalt,"MINT    AND    MYRTLE")

