"""Four physical clues around the brass-wing guest album.

A copy of the finished print and the four brass tiles are independent
movable pieces. The backing frame is part of the suite's normal furniture.
"""
from __future__ import annotations

import math
from ..waterfront_mesh import oval
from .structure import bird


def rail(p):
    # Unclaimed positions are visibly recessed. The same four sockets
    # work in every branch and in both handed versions of the plan.
    q=p.elevation(.0,2.513,1.119)
    q.box(.0,.0,.0,1.939,.417,.107,p.wood,cut=.068,segments=4)
    q.rim(.0,.0,.053,1.886,.376,.018,.054,.026,p.brass)
    for i in range(4):
        x=(i-1.5)*.436
        q.box(x,.0,.065,.401,.274,.042,p.bronze,cut=.039)
        q.box(x,.0,.089,.371,.237,.016,p.black,cut=.031)
        q.drum(x,.0,.098,.047,.047,.022,p.wood,10)


def bookmark(p):
    """A brass disc slipped between the pages on a red ribbon."""
    q=p.moved(-.201,.038,.776,174.)
    q.box(.0,-.069,.0,.029,.291,.009,p.wine)
    q.box(.0,-.191,.007,.048,.012,.009,p.brass)
    q.drum(.0,.0,.006,.101,.101,.017,p.brass,24)
    q.drum(.0,.0,.016,.093,.093,.009,p.indigo,24)
    # A tern, in the book's own plane. The frame maps its -Y face to +Z.
    tile=q.moved(z=.028,yaw=180.).elevation().moved(yaw=180.)
    bird(tile,.082,p.lit)


def spectacles(p):
    q=p.moved(.159,-.177,.737,16.)
    for s in (-1.,1.):
        q.ring(s*.056,.0,.0,.053,.046,.005,.009,p.brass,16)
        q.beam((s*.104,.0,.0),(s*.119,-.132,.0),.009,p.brass,n=6)
        q.beam((s*.119,-.132,.0),(s*.116,-.147,.022),.011,p.hide,n=6)
    q.beam((-.01,.0,.006),(.01,.0,.006),.008,p.brass,n=6)


def finder(p):
    """A three-star locator immediately below the telescope eyepiece."""
    q=p.moved(.0,.226,.949,180.)
    q.box(.0,.128,.0,.097,.331,.093,p.bronze,True)
    r=q.elevation()
    r.box(.0,.0,.0,.684,.267,.082,p.brass,True,.056,4)
    r.box(.0,.0,.051,.636,.226,.034,p.indigo,cut=.038,segments=3)
    for j in (-1.,.0,1.):
        x=j*.21
        def ray(i,level):
            radius=.096 if i%2==0 else .037
            theta=i*math.pi/4.
            return x+radius*math.sin(theta),radius*math.cos(theta),level
        for i in range(8):
            r.face((ray(i+1,.068),ray(i,.068),(x,.0,.093)),p.lit if i%2 else p.brass)


def marine(p):
    """A standing study of a two-sailed packet under a copper sun."""
    q=p.elevation()
    q.box(.0,.0,.0,1.491,1.08,.073,p.timber,cut=.016)
    q.rim(.0,.0,.038,1.477,1.068,.047,.021,.038,p.brass)
    q.box(.0,.0,.051,1.366,.947,.032,p.plaster)
    q.drum(-.334,.211,.069,.18,.18,.027,p.orange,25)
    for j in range(8):
        z=-.136-j*.041
        q.box(.0,z,.089,1.362,.045,.012,p.blue if j<4 else p.indigo)
        q.box(-.335,z,.123,.307-.021*j,.008,.012,p.lit if j%3==0 else p.brass)
        q.box(.271,z,.122,.412+.137*math.sin(j),.012,.01,p.silver)
    # Close the thin relief so side angles read the depth of the canvas.
    def surface(points,material):
        q.loft([[(u,v,w)for u,v in points] for w in (.119,.148)],material)
    surface(((-.235,-.123),(-.129,-.24),(.322,-.246),(.489,-.127)),p.wood)
    surface(((-.209,-.079),(.068,-.079),(.068,.334)),p.wine)
    surface(((.136,-.082),(.462,-.082),(.136,.309)),p.wine)
    q.box(.1,.069,.154,.032,.673,.038,p.bronze)
    q.box(.13,-.198,.155,.502,.024,.013,p.linen)
    q.box(.028,.331,.155,.144,.043,.011,p.warm)


def brushes(p):
    """A rag, three brushes, tipped metal pots and spots of colour."""
    q=p.moved(.674,.243,.872)
    q.drum(.0,.0,.111,.091,.091,.222,p.steel,13)
    q.ring(.0,.0,.22,.102,.102,.02,.021,p.silver,15)
    for j in (-1.,.0,1.):
        q.beam((.0,.0,.073),(j*.113,j*.016,.433-j*.074),.022,p.wood,n=6)
        q.beam((j*.113,j*.016,.433-j*.074),(j*.145,j*.021,.518-j*.074),
               .043,(p.wine,p.plaster,p.indigo)[int(j+1)],n=6)
    q=p.moved(-.532,.276,.896)
    q.box(.0,.0,.0,.259,.168,.043,p.linen,cut=.018)
    q.box(.0,.0,.029,.231,.128,.03,p.wall,cut=.013)
    q.box(.0,-.069,.041,.218,.021,.027,p.wine)


def harbour(p):
    """A hand-carved chart of the city and a striped lighthouse.
    Small brass posts and a relief line trace a packet's route.
    """
    q=p.moved(yaw=180.)
    q.box(.0,.0,.74,1.681,.738,.053,p.sand,cut=.037)
    q.box(.0,.0,.774,1.591,.686,.019,p.indigo,cut=.033)
    q.rim(.0,.0,.774,1.63,.713,.024,.023,.033,p.brass)
    # A high shoreline, small terraces and a quay in the water.
    for j in range(17):
        x=.092*(j-8)
        depth=.126+max(.0,.113*math.cos(j*.63))+.064*math.sin(j*.461+.88)
        q.box(x,.336-depth*.5,.811,.093,depth,.055,p.timber,cut=.008)
        if j<9:
            h=.123+.108*math.sin(j*1.433)
            q.box(x,.286,.823+h*.5,.083,.082,h,p.bronze if j%3 else p.stone,cut=.007)
            if j%2==0:
                q.drum(x,.286,.831+h,.032,.032,.017,p.lit,7)
    for j in range(2):
        q.box(-.55+.219*j,.042,.819,.076,.343,.043,p.brass)
    q.drum(.526,.03,.843,.193,.184,.119,p.stone,17)
    for j in range(5):
        a=.107-j*.008
        q.loft([oval(.526,.03,.899+j*.073+d*.073,a-d*.008,a-d*.008,13)
                for d in (.0,1.)],p.wine if j%2 else p.wall,True)
    q.drum(.526,.03,1.275,.129,.129,.032,p.wood,14)
    q.drum(.526,.03,1.357,.069,.069,.149,p.lit,13)
    q.drum(.526,.03,1.422,.108,.108,.033,p.brass,16)
    q.loft([oval(.526,.03,z,r,r,14) for z,r in ((1.429,.091),(1.481,.016))],p.wine)
    for j in range(12):
        x=.062*j-.533
        y=-.239+.018*j+.028*math.cos(j*.816)
        q.drum(x,y,.794,.013,.013,.023,p.warm,7)
    f=q.moved(.346,-.129,.784,26.)
    f.box(.0,.0,.029,.243,.093,.057,p.wood,cut=.044,segments=5)
    f.box(.0,.0,.079,.161,.068,.056,p.linen,cut=.015)
    f.drum(-.05,.0,.132,.019,.019,.067,p.bronze,8)
    q.label("CROWN QUAY",-.062,-.263,.791,.484,.079,p.lit)

