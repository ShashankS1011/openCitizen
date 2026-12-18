"""Two paired gatehouses fitted to the native bay of each host.

One hangs under the station ring around a downward-facing observation
well. Its twin sits on piles in the bay and has a raised lantern roof,
tall sail shades, a paper loft and a compass in lieu of the floor window.
"""
from __future__ import annotations

import math

from ...sites.city_gen_v2.waterfront_mesh import oval, rect
from . import crest,plan as a,vestibule


WIDTH=a.EAST-a.WEST
MID=(a.EAST+a.WEST)*.5
DEPTH=a.PORCH-a.FRONT
Y=(a.PORCH+a.FRONT)*.5
WELL=(-14.533,-17.661)
R=3.12


def foundation(p,city):
    """Ribbed carrier with an open well or a masonry skirt over driven piers."""
    if city:
        p.taper(MID,Y,.0,WIDTH+.37,DEPTH+.396,.36,
                [(-1.728,.624),(-1.222,.239),(-.442,.012),(-.062,.0)],p.cobalt,True)
        p.box(MID,Y,-.101,WIDTH,DEPTH,.202,p.stone,True)
        p.rim(MID,Y,-.571,WIDTH+.62,DEPTH+.617,.313,.386,.193,p.brass)
        p.rim(MID,Y,-.304,WIDTH+.68,DEPTH+.68,.388,.411,.073,p.warm)
        for x in (a.WEST+1.838,MID,a.EAST-1.838):
            for y in (-4.733,-13.474,-23.872):
                q=p.moved(x,y)
                q.drum(.0,.0,-14.71,.562,.562,27.116,p.slate,14,True)
                # Perpendicular timber knees on a metal ring.
                for yaw in (.0,90.,180.,270.):
                    u=q.moved(yaw=yaw)
                    u.beam((.0,.0,-5.64),(1.498,.0,-1.164),.512,p.wood,.438)
                    u.beam((.0,.0,-2.648),(1.327,.0,-1.675),.146,p.brass)
                for z in (-18.348,-17.711,-6.1,-5.754,-1.956):
                    q.drum(.0,.0,z,.715,.715,.228,p.bronze,16)
                    q.ring(.0,.0,z,.729,.728,.047,.081,p.steel,16)
        return
    def slab(x0,y0,x1,y1):
        w,d=x1-x0,y1-y0
        x,y=.5*(x0+x1),.5*(y0+y1)
        p.box(x,y,-.228,w,d,.456,p.deck,True)
        p.box(x,y,-.434,w-.066,d-.086,.319,p.slate)
        p.box(x,y,-.656,w-.361,d-.318,.28,p.graphite,cut=.447)
        for i in range(max(1,round(w/1.55))):
            u=x0+(i+.5)*w/max(1,round(w/1.55))
            p.box(u,y,-.818,.888,d-.713,.534,p.hull,cut=.314)
            p.box(u,y,-1.073,.537,d-.942,.314,p.trim,cut=.211)
    x,y=WELL
    slab(a.WEST,a.FRONT,a.EAST,y-R)
    slab(a.WEST,y+R,a.EAST,a.PORCH)
    slab(a.WEST,y-R,x-R,y+R)
    slab(x+R,y-R,a.EAST,y+R)
    p.face(rect(x,y,.0,2.*R,2.*R),p.glass)
    p.box(x,y,-.041,2.*R,2.*R,.082,-1,True)
    p.rim(x,y,-.11,2.*R+.394,2.*R+.394,.202,.307,.141,p.brass)
    for i in (-1.,1.):
        p.box(x+i*R,y,-.147,.261,2.*R,.338,p.graphite)
        p.box(x,y+i*R,-.147,2.*R,.261,.338,p.graphite)
        p.box(x+i*(R+.047),y,.021,.054,2.*R-.377,.033,p.cyan)
        p.box(x,y+i*(R+.047),.021,2.*R-.377,.054,.033,p.cyan)
        p.box(x+i*1.398,y,-.077,.086,2.*R,.262,p.slate)
        p.box(x,y+i*1.398,-.077,2.*R,.086,.262,p.slate)
    for s in (-1.,1.):
        q=p.moved(x+R*s,y,yaw=90.*s)
        q.label("ARDEN",.0,.372,.032,1.896,.275,p.hull)
    # An underframe to the transfer tower, kept above the lower fuel pod.
    for x in (-18.741,-8.747,2.187,7.136):
        p.box(x,-12.241,-1.393,1.064,26.912,1.116,p.cobalt,True,cut=.293)
        p.box(x,-12.241,-1.981,.879,24.883,.224,p.armour,cut=.242)
        for i in range(7):
            p.box(x,-2.923-i*3.177,-2.163,.914,.682,.369,p.trim,cut=.153)
        p.beam((x,-22.109,-1.473),(x,-11.673,-3.373),.734,p.slate)
        p.beam((x,-11.673,-3.373),(x,-.17,-1.399),.734,p.slate)
    for y in (-24.911,-12.484,-3.771):
        p.box(MID,y,-1.327,WIDTH,.718,.847,p.hull,cut=.21)
        p.box(MID,y,-1.897,WIDTH-.847,.452,.37,p.steel)
        p.box(MID,y,-2.063,WIDTH-1.823,.188,.195,p.cyan)


def fenestration(q,w,city,solid=False):
    """Inside is -Y, outside is +Y. Place the actual glass at the mullions."""
    wall=q.timber if city else q.cobalt
    h=a.AIR
    sill=.762 if city else .452
    if solid:
        q.box(.0,.0,h*.5,w,.42,h,q.hull,True)
        q.box(.0,-.219,h*.498,w-.129,.307,h-.127,wall)
        q.box(.0,.118,h*.5,w-.225,.616,h-.342,q.slate,cut=.225)
    else:
        q.box(.0,.0,sill*.5,w,.341,sill,q.hull,True)
        q.box(.0,.0,h-.439,w,.492,.886,q.slate,True)
        q.window(.0,.0,(sill+h-.87)*.5,w,h-.862-sill)
        q.box(.0,.021,sill,w,.536,.119,wall)
        q.box(.0,-.262,sill-.066,w,.084,.041,q.brass)
        q.box(.0,-.137,h-.92,w,.376,.149,q.graphite)
        q.box(.0,-.211,h-.991,w-.533,.164,.073,q.warm if city else q.white)
        q.box(.0,-.171,h-.224,w,.296,.477,wall)
        for u in (-.32,.32):
            q.box(u*w,.0,2.774,.084,.177,4.861,q.bronze if city else q.trim)
            if city:
                q.beam((u*w,.0,3.723),(.0,.0,5.044),.096,q.brass)
        for height in ((1.04,1.166) if city else (.778,.91)):
            q.beam((-w*.5,-.202,height),(w*.5,-.202,height),.042,q.brass,n=8)
        for x in (-w*.317,w*.318):
            q.beam((x,-.161,sill),(x,-.202,1.061),.044,q.steel,n=8)
        # Squared outer glazing retainers, visor and cleaning rails.
        q.box(.0,.236,sill*.4,w-.328,.251,sill*.59,q.graphite)
        q.box(.0,.339,sill*.4,w-.52,.128,sill*.28,q.brass)
        q.box(.0,.273,h-.317,w-.238,.26,.342,q.hull,cut=.082)
        q.box(.0,.436,h-.337,w-.796,.089,.063,q.amber if city else q.cyan)


def mullion(q,city):
    h=a.AIR
    col=q.wood if city else q.cobalt
    q.taper(.0,.0,.0,.707,.811,.121,
            [(.0,.0),(.503,.0),(.776,.083),(3.778,.083),(5.208,.0),(h+.142,.0)],
            col,True)
    for z in (.324,.702,4.199,5.878):
        q.box(.0,.0,z,.731,.841,.085,q.brass,cut=.136)
    q.box(.0,-.331,2.702,.223,.091,3.557,q.timber if city else q.hull)
    q.box(.0,-.369,2.481,.044,.076,2.111,q.warm)
    q.box(.0,.387,2.771,.341,.302,4.482,q.hull,cut=.085)
    q.box(.0,.578,2.678,.212,.141,2.712,col,cut=.059)
    q.box(.0,.681,2.438,.121,.128,1.918,q.steel)
    for s in (-1.,1.):
        q.beam((s*.083,-.232,4.177),(s*1.362,-.239,h-.217),.147,q.brass)
        q.beam((s*.133,-.107,3.732),(s*1.668,-.093,h-.194),.163,col)
        q.beam((s*.317,.188,.762),(s*.584,.282,.0),.094,q.steel)


def shell(p,city):
    vestibule.entry(p,city)
    vestibule.doorway(p,city)
    vestibule.umbilical(p)
    foundation(p,city)
    for s,x in ((-1.,a.WEST),(1.,a.EAST)):
        for i in range(6):
            y=a.FRONT+2.+4.*i
            q=p.moved(x,y,yaw=-s*90.)
            fenestration(q,4.,city,solid=(s>0. and i in (3,4)) or (s<0. and i==5))
        for i in range(7):
            mullion(p.moved(x,a.FRONT+i*4.,yaw=-s*90.),city)
    for y,yaw,start,end in ((a.FRONT,180.,a.X-3.205,a.X+3.205),(a.PORCH,.0,-2.584,2.584)):
        for lo,hi in ((a.WEST,start),(end,a.EAST)):
            count=max(1,round((hi-lo)/3.789))
            w=(hi-lo)/count
            for i in range(count):
                x=lo+w*(i+.5)
                fenestration(p.moved(x,y,yaw=yaw),w,city,
                             solid=y>a.FRONT and x<-.1)
                if i:
                    mullion(p.moved(x-w*.5,y,yaw=yaw),city)
        for x in (start,end):
            mullion(p.moved(x,y,yaw=yaw),city)
    # Warm parallel ribs around the clear lantern. It is an actual skylight.
    left,right=a.X-3.88,a.X+3.88
    h=a.AIR
    for x0,x1 in ((a.WEST,left),(right,a.EAST)):
        w=x1-x0
        x=(x0+x1)*.5
        p.box(x,Y,h+.171,w,DEPTH+.073,.419,p.cobalt if city else p.graphite,True)
        for i in range(6):
            y=-4.-4.*i
            p.box(x,y,h-.129,w-.146,3.741,.247,p.wood if city else p.deck,cut=.277)
            p.box(x,y,h-.278,w-.679,3.321,.186,p.linen if city else p.hull,cut=.548,segments=4)
            p.rim(x,y,h-.448,w-.931,3.121,.05,.492,.086,p.bronze if city else p.trim,3)
            p.box(x,y,h-.392,w-1.76,.731,.169,p.wood if city else p.graphite,cut=.307,segments=4)
            p.box(x,y,h-.489,w-2.046,.138,.051,p.warm if city else p.white,cut=.042)
        p.box(x,Y,h+.422,w-.75,DEPTH-.417,.227,p.bronze if city else p.steel,cut=.364)
    canopy(p,city)
    cap(p,city)


def canopy(p,city):
    h=a.AIR+.051
    # Unequal facets of a glazed barrel vault, tied to the full width
    # of the ship hall. Penetrations at each end are fully closed.
    def profile():
        levels=((-3.88,.0),(-3.385,1.07),(-2.771,1.683),(-1.458,2.283),
                (.0,2.462),(1.458,2.283),(2.771,1.683),(3.385,1.07),(3.88,.0))
        return [(a.X+x,h+z*(1.32 if city else .881)) for x,z in levels]
    ring=profile()
    col=p.wood if city else p.cobalt
    for i in range(7):
        y=-2.-4.*i
        for j,((x,z),(nx,nz)) in enumerate(zip(ring,ring[1:])):
            p.beam((x,y,z),(nx,y,nz),.211,col,.152)
            p.beam((x,y,z-.083),(nx,y,nz-.083),.077,p.brass)
            if i<6:
                if j==0:
                    p.box(x,y-2.,z,.367,4.,.456,col)
                p.box(nx,y-2.,nz,.183,4.,.218,col)
                # Outer glass plus a closed solid below each pane.
                top=[(x,y-4.,z),(nx,y-4.,nz),(nx,y,nz),(x,y,z)]
                base=[(u,v,w-.075) for u,v,w in top]
                p.face(top,p.glass)
                p.loft((base,top),-1,True)
        p.box(a.X,y,h-.394,8.683,.237,.351,col)
        p.box(a.X,y,h-.616,7.798,.183,.092,p.brass)
        for s in (-1.,1.):
            p.beam((a.X+s*2.027,y,h-.262),(a.X+s*3.647,y,h+.415),.107,p.steel)
            p.box(a.X+s*3.917,y,h-.566,.49,.41,.662,p.bronze)
    for s,y in ((-1.,a.FRONT),(1.,a.PORCH)):
        rim=[(u,y,v) for u,v in reversed(ring)]
        p.loft(([ (x,y+.084,z) for x,y,z in rim ],rim),col,True)
        q=p.moved(a.X,y,6.92,180. if s>0. else .0)
        crest.bird(q,.0,-.117,.0,1.324,p.warm,p.brass)
        for t in (-1.,1.):
            q.box(1.376*t,-.146,.0,1.14,.211,.118,p.brass)
            q.box(1.376*t,-.252,.0,.887,.171,.052,p.warm)


def cap(p,city):
    """Prominent pier roof or armoured, serviceable transfer hull."""
    if city:
        for edge,sign in ((a.WEST,-1.),(a.EAST,1.)):
            for i in range(6):
                y=-4.-4.*i
                q=p.moved(edge,y,5.783,-sign*90.)
                q.box(.0,.761,.0,4.015,1.859,.144,p.wood)
                q.box(.0,1.669,-.076,4.013,.243,.216,p.brass)
                q.box(.0,1.637,-.185,3.94,.073,.114,p.warm)
                for j in range(-2,3):
                    x=j*.673
                    q.beam((x,.159,.0),(x,1.704,-.007),.097,p.bronze)
                    q.beam((x,.31,-.768),(x,1.685,-.123),.076,p.brass)
        for edge,s in ((a.WEST,-1.),(a.EAST,1.)):
            for j in (0,1,2):
                y=-5.18-8.412*j
                q=p.moved(edge-5.571*s,y,6.466)
                q.taper(.0,.0,.0,7.847,7.893,.933,[(.0,.0),(.416,.0),(.836,.543),(.988,1.237)],p.cobalt)
                q.rim(.0,.0,.457,7.764,7.782,.102,.878,.093,p.brass)
                q.box(.0,.0,1.002,5.329,5.386,.184,p.wood,cut=.662,segments=4)
                for t in range(7):
                    q.box((t-3)*.672,.0,1.123,.517,4.88,.236,p.bronze,cut=.153)
    else:
        for edge,s in ((a.WEST,-1.),(a.EAST,1.)):
            for i in range(6):
                q=p.moved(edge-s*4.415,-4.-4.*i,6.517)
                q.taper(.0,.0,.0,7.564,3.772,.581,[(.0,.0),(.32,.0),(.512,.312)],p.hull,True,3)
                q.box(.0,.0,.556,6.689,2.96,.194,p.slate,cut=.386)
                q.rim(.0,.0,.607,6.295,2.643,.093,.367,.081,p.brass)
                for j in range(7):
                    q.box((j-3)*.741,.0,.698,.496,1.915,.223,p.trim,cut=.124)
                if i%3:
                    continue
                q.taper(.0,.0,.711,3.962,2.253,.344,
                        [(.0,.0),(.491,.0),(.642,.311)],p.cobalt,True)
                for v in (-1.,1.):
                    q.box(.0,v*1.121,.962,2.639,.118,.261,p.cyan)
                for j in range(4):
                    q.drum((j-1.5)*.664,.0,1.435,.282,.282,.27,p.armour,11)
    # Name on front facade visible on the final approach.
    q=p.moved(a.X,a.FRONT,6.222)
    for s,word in ((-1.,"STARLING"),(1.,"POST")):
        r=q.moved(s*8.66,-.624)
        crest.plate(r,.0,.0,.0,7.59,1.375,word,p.warm)
        for t in (-1.,1.):
            r.beam((2.678*t,.0,.0),(2.678*t,.833,-.727),.092,p.brass)

