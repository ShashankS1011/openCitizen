"""Civic Sorting Room and threshold. Retain the pneumatic apparatus."""
from __future__ import annotations


from .detail import AGED, MARBLE, TILE, GOLD, ICE
from .detail import pendant, lamp, rosette
from .library import wall_chart


def seal(q,r):
    q.ring(.0,.0,.0,r,r,.091*r,.039,q.brass,32)
    q.ring(.0,.0,.0,r*.88,r*.88,.021*r,.027,q.brass,32)
    q.box(.0,.0,.01,1.236*r,.688*r,.034,q.linen,cut=.09*r)
    for s in (-1.,1.):
        q.beam((.0,-.034*r,.044),(.591*r*s,.303*r,.044),.029*r,q.bronze)
        q.beam((.273*r*s,.127*r,.043),(.568*r*s,-.327*r,.043),.023*r,q.bronze)


def facade(m):
    for s in (-1.,1.):
        x=5.441*s
        # Deep enamel mullions carry the gold name band and shade
        # the plate-glass on each side. The high return tube stays free.
        for j in range(6):
            u=s*(2.168+j*1.254)
            m.box(u,-.181,2.132,.118,.163,2.217,m.cobalt,cut=.027)
            m.box(u,-.266,2.146,.064,.046,2.082,m.brass)
            m.box(u,-.291,2.125,.033,.017,1.739,m.warm)
        for z,w in ((1.008,.469),(1.087,.574),(3.198,.36),(3.31,.448)):
            m.box(x,-.136,z,6.625,w,.071,m.bronze,cut=.023)
        for j in range(4):
            u=s*(3.077+j*1.513)
            q=m.elevation(u,-.209,.531)
            q.box(.0,.0,.0,1.469,.784,.057,MARBLE,cut=.044)
            q.rim(.0,.0,.034,1.376,.707,.031,.044,.026,m.bronze)
            if j%2==0:
                seal(m.elevation(u,-.264,.531),.309)
            else:
                for k in range(13):
                    q.box(.553-k*.092,.0,.041,.038,.527,.036,m.slate)
        x=s*2.132
        m.box(x,-.237,1.822,.282,.203,2.868,m.cobalt,cut=.068)
        for z in (.479,.611,2.989,3.201):
            m.box(x,-.143,z,.384,.544,.076,m.brass,cut=.031)
        m.box(x,-.327,2.021,.156,.103,.91,m.white,cut=.051)
        m.box(x,-.378,2.023,.028,.033,.955,m.bronze)
        q=m.moved(x,.551,.063,yaw=-90.*s)
        q.box(.0,.0,1.667,1.417,.157,3.301,m.wood,cut=.047)
        q.box(.0,-.099,1.717,1.288,.058,2.942,m.cobalt)
        q.elevation(.0,-.144,1.79).rim(.0,.0,.0,1.106,2.616,.043,.172,.048,m.brass,4)
        seal(q.elevation(.0,-.159,2.366),.458)
        q.box(.0,-.192,1.164,.811,.084,.076,m.brass,cut=.033)
        # Small paired canopy ribs and a fascia beyond the roof drip.
        for i in range(7):
            u=(2.2+.989*i)*s
            m.box(u,-1.041,4.817,.126,2.002,.232,m.bronze)
            m.box(u,-1.128,4.682,.052,1.761,.067,m.brass)
        m.box(5.593*s,-2.081,4.756,7.638,.166,.458,m.cobalt)
        m.box(5.593*s,-2.181,4.764,7.512,.043,.061,m.brass)
        m.box(5.593*s,-2.081,4.523,7.454,.167,.035,m.warm)
    m.box(.0,-1.102,4.746,3.781,1.965,.301,m.cobalt)
    m.box(.0,-2.137,4.732,3.893,.169,.321,m.brass)
    m.box(.0,-1.67,4.574,3.761,.766,.084,m.white)
    for j in range(3):
        m.box(.0,-.273+j*.099,.079,3.87,.029,.011,m.bronze)
    for side in (-1.,1.):
        m.box(side*1.532,-2.189,.074,.073,3.289,.013,m.brass)
        m.box(side*1.636,-2.189,.074,.048,3.289,.012,TILE)
        for j in range(11):
            m.box(side*2.611,-.603-j*.294,.074,1.647,.013,.014,AGED)
    for y in (-3.745,-.433):
        m.box(.0,y,.074,7.282,.076,.011,m.bronze)
    q=m.moved(.0,-2.091,.078)
    q.drum(.0,.0,.0,1.234,1.234,.011,TILE,n=56)
    rosette(q.moved(z=.009),1.195,phase=0.)


def inside(m):
    # Upper beamwork keeps the existing light strips, stringers and
    # tube independent. Undersides throw a small pool at each fitting.
    for j in range(4):
        x=(j-1.5)*3.386
        m.box(x,6.306,4.781,.158,11.676,.299,m.bronze,cut=.061)
        m.box(x,6.306,4.621,.079,11.531,.023,m.brass)
    for x in (-5.951,1.824):
        pendant(m,x,3.134,3.507,4.983,.665)
        for v in (-.331,.331):
            m.box(x+v,3.134,4.877,.457,.983,.097,m.wood)
    for x in (-5.856,-1.093,4.093):
        m.box(x,10.687,3.774,3.828,.366,.088,m.cobalt,cut=.037)
        m.box(x,10.681,3.693,3.751,.278,.073,m.white)
        for u in (-1.504,1.504):
            m.beam((x+u,10.686,3.777),(x+u,10.686,4.996),.031,m.bronze,n=6)
    # A date stamp book, folded correspondence and terminal stylus. Keep
    # the centre of the mahogany service bench free of equipment.
    q=m.moved(-2.645,6.029,1.079)
    q.box(.0,.0,.0,1.013,.42,.019,m.wine,cut=.053)
    q.box(.0,.0,.011,.948,.392,.011,m.hide,cut=.037)
    for j in range(3):
        r=q.moved(-.24+j*.017,.0,.031+.02*j,yaw=-11+6*j)
        r.box(.0,.0,.0,.368,.231,.017,m.linen)
        r.box(-.073,.0,.009,.061,.232,.003,m.fabric)
        r.drum(.103,.043,.009,.026,.026,.011,m.red,n=14)
    q.box(.337,.0,.039,.177,.288,.038,m.bronze,cut=.031)
    for j in range(3):
        q.beam((.276+j*.056,-.143,.067),(.309+j*.056,.153,.067),.014,m.brass,n=6)
    m.box(-2.487,6.531,3.557,4.393,.458,.081,m.bronze,cut=.031)
    m.box(-2.487,6.533,3.499,4.287,.394,.033,m.white)
    # Parcel side wall is clear of the pneumatic works. Its route
    # survey is lit by its own cased lamp rather than a whole-room wash.
    wall_chart(m.moved(8.319,6.114,2.573,yaw=-90.),1781,"TIDES    HIGHPORT")
    m.box(-2.487,4.748,.078,3.354,1.339,.018,TILE,cut=.179)
    m.rim(-2.487,4.748,.084,3.311,1.217,.027,.131,.009,m.brass)
    for x in (-1.214,1.214):
        m.box(x,1.984,.082,.051,3.739,.009,m.brass)


def build(m):
    facade(m)
    inside(m)


def lights():
    yield lamp((.0,-1.638,4.498),(.0,-.041,3.743),(3.682,.612),3340,3.048)
    yield lamp((.0,-1.249,4.476),(.0,-1.137,.722),(3.571,.691),4760,5.918)
    for s in (-1.,1.):
        yield lamp((5.645*s,-1.989,4.461),(s*5.261,-.149,1.112),(5.149,.157),3840,5.08,GOLD)
    for x in (-5.856,-1.093,4.093):
        yield lamp((x,10.522,3.614),(x,11.016,1.155),(3.713,.233),3210,3.67)
    for x in (-5.951,1.824):
        yield lamp((x,3.134,3.227),(x,3.421,.681),(.579,.539),2580,4.67)
    yield lamp((-2.487,6.281,3.452),(-2.487,7.193,1.395),(4.097,.418),2730,4.016)
    yield lamp((-2.487,6.366,3.441),(-2.487,4.124,1.371),(3.947,.422),1670,3.67,ICE)
    yield lamp((7.869,6.114,3.798),(8.124,6.114,2.543),(2.118,.079),773,2.889,GOLD,(.0,1.,.0))

