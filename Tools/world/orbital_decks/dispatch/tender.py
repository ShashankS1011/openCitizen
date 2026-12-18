"""Orbital parcel tender. +Y is forward, with the cargo iris on the aft face."""
from __future__ import annotations

import math

from ....sites.city_gen_v2.waterfront_mesh import oval, rect
from . import dimensions as dims


Z=2.219


def trunk(p):
    # Tapered pressure hull, with a faceted beetleback over the cargo hold.
    q=p.moved(yaw=90.).section()
    def hull(levels,material):
        q.loft([rect(0.,z,y,w,h,r,3) for y,z,w,h,r in levels],material)
    hull([(-4.406,-.009,3.284,2.217,.616),(-4.159,.0,3.937,2.736,.643),
          (-3.692,.0,4.034,2.831,.618),(-.749,.0,4.034,2.831,.618),
          (.541,.109,3.502,2.568,.634),(1.769,.184,3.217,2.069,.471),
          (4.372,.0,2.831,1.786,.427),(4.871,-.182,1.823,1.173,.397)],p.hull)
    hull([(-4.003,.0,4.026,2.774,.62),(-3.821,.0,4.192,2.991,.691),
          (-3.024,.0,4.192,2.991,.691),(-2.936,.0,4.036,2.838,.622)],p.orange)
    hull([(-1.298,.0,4.091,2.887,.627),(-1.219,.0,4.236,3.018,.637),
          (-.809,.0,4.236,3.018,.637),(-.704,.0,4.042,2.85,.629)],p.cobalt)
    hull([(1.322,.713,2.766,1.457,.371),(1.997,.769,2.617,1.58,.437),
          (3.262,.736,2.381,1.474,.38),(4.566,.438,1.891,.886,.254)],p.slate)
    hull([(2.014,.92,2.663,1.234,.306),(2.181,.92,2.723,1.351,.331),
          (3.094,.903,2.571,1.341,.318),(4.593,.544,1.966,.728,.216)],p.darkport)
    p.beam((.0,2.287,1.616),(.0,3.066,1.603),.084,p.steel)
    p.beam((.0,3.066,1.603),(.0,4.661,.931),.087,p.steel)
    for s in (-1.,1.):
        p.beam((1.348*s,2.706,.454),(1.228*s,2.829,1.403),.087,p.steel)
        p.beam((s*.856,3.207,1.543),(s*.632,4.618,.896),.054,p.brass)
        p.beam((s*.933,4.529,.427),(s*.634,4.859,.031),.194,p.graphite)
        p.beam((s*.884,4.662,.164),(s*.691,4.916,.04),.086,p.white)
    p.box(.0,.743,1.333,1.216,1.794,.33,p.graphite,cut=.073)
    p.box(.0,.738,1.528,.584,1.127,.208,p.orange,cut=.084)
    p.drum(.0,.838,1.723,.213,.213,.188,p.steel,18)
    p.drum(.0,.838,1.831,.156,.156,.136,p.beacon,16)
    p.taper(.0,-2.236,1.379,2.504,2.667,.188,
            [(.0,.0),(.105,.0),(.242,.101)],p.slate,n=3)
    for i in range(9):
        p.box(.0,-3.029+i*.206,1.642,1.815,.132,.092,p.graphite,cut=.042)
    for side in (-1.,1.):
        p.box(.935*side,-1.234,-1.409,.357,5.168,.321,p.graphite,cut=.144)
        p.box(.935*side,-1.24,-1.591,.387,4.892,.103,p.tire,cut=.107)


def iris(p):
    q=p.elevation(y=-4.359)
    q.loft([oval(.0,.0,h,r,r,48) for h,r in
            ((.0,1.171),(.088,1.228),(.154,1.228),(.207,1.13),(.295,1.13))],p.graphite)
    q.ring(.0,.0,.311,1.113,1.113,.086,.096,p.steel,48)
    q.ring(.0,.0,.367,1.064,1.064,.042,.064,p.cyan,48)
    q.drum(.0,.0,.361,.968,.968,.105,p.black,40)
    for k in range(12):
        h=q.moved(yaw=k*30.)
        h.box(.0,1.148,.355,.146,.151,.129,p.hull,cut=.031)
        h.box(.0,1.149,.414,.061,.077,.056,p.orange,cut=.011)
        h.face([(.021,.489,.447),(.15,.089,.447),(.463,.736,.447),
                (.073,.881,.447)],p.slate if k%2 else p.trim)
    q.drum(.0,.0,.466,.461,.461,.088,p.bronze,28)
    q.drum(.0,.0,.518,.389,.389,.059,p.graphite,28)
    for j in range(3):
        q.box(.0,(j-1)*.111,.566,.467,.039,.079,p.amber)
    for s in (-1,1):
        p.elevation().box(1.372*s,-.267,4.452,.289,.873,.178,p.darkport,cut=.067)
        for j in range(5):
            p.box(1.372*s,-4.551,-.535+.133*j,.22,.031,.081,p.amber if j%2 else p.hull)


def nacelle(p):
    # A shrouded induction bell and twin racing strakes on a common pylon.
    p.box(1.84,-.123,.0,1.297,4.479,.817,p.slate,cut=.276,segments=3)
    p.box(2.249,-.913,-.039,.435,2.93,.996,p.brass,cut=.073)
    q=p.elevation(x=2.66,y=-3.52,z=.047)
    q.loft([oval(.0,.0,z,r,r,18)for z,r in
            ((-6.971,.372),(-6.182,.683),(-5.391,.728),(-3.301,.75),
             (-1.641,.654),(-.323,.607),(.213,.532))],p.cobalt)
    for j in range(5):
        q.ring(.0,.0,-.21-j*.239,.692,.692,.098,.127,p.steel,20)
    q.ring(.0,.0,.132,.612,.612,.153,.433,p.graphite,24)
    q.drum(.0,.0,.381,.497,.497,.124,p.tire,24)
    for r in (.241,.428):
        q.ring(.0,.0,.455,r,r,.063,.058,p.cyan,24)
    p.box(2.746,-.269,.744,.702,3.988,.277,p.hull,cut=.164,segments=4)
    p.box(2.743,-.517,.912,.54,3.345,.136,p.graphite,cut=.108)
    for j in range(8):
        p.box(2.75,-1.786+.316*j,.988,.476,.219,.054,p.steel,cut=.037)
    p.box(2.532,2.641,.549,.681,.956,.443,p.orange,cut=.224,segments=4)
    p.box(3.337,1.166,.0,.204,2.036,.468,p.hull,cut=.072)
    p.box(3.446,1.119,.027,.111,1.271,.118,p.lit)
    p.box(3.277,-1.413,.05,.217,1.437,.453,p.orange,cut=.061)
    p.beam((2.845,.611,-.079),(2.994,-1.176,-1.371),.207,p.steel,.421)
    p.beam((2.736,-2.74,-.101),(2.994,-1.176,-1.371),.183,p.steel,.327)
    p.box(2.979,-1.07,-1.414,.378,1.892,.204,p.graphite,cut=.123)
    p.beam((2.666,-1.231,.749),(2.99,-2.18,1.557),.114,p.trim,.456)
    p.beam((2.99,-2.18,1.557),(2.99,-2.635,1.557),.159,p.orange,.196)


def build(p):
    trunk(p)
    iris(p)
    for side in (-1.,1.):
        nacelle(p.moved(side=side))
    p.label("CARGO",.0,-2.19,1.697,1.523,.257,p.wall)


def cradle(p):
    """Clear envelope for a 7.1 m tender. Pilots leave along the +Y axis."""
    # Piers only below the launch path or alongside it.
    p.box(.0,5.667,-.622,9.861,11.446,1.135,p.graphite,True,cut=1.344,segments=3)
    p.box(.0,5.639,-.068,9.616,11.349,.211,p.slate,True,cut=1.337)
    for side in (-1.,1.):
        x=side*4.584
        p.box(x,4.319,.152,.343,8.395,.591,p.hull,True,cut=.087)
        p.box(x,4.313,.468,.301,8.26,.066,p.amber)
        for j in range(3):
            y=1.151+j*3.381
            p.taper(x,y,.31,.74,1.121,.137,
                    [(.0,.0),(.844,.0),(1.178,.164),(2.826,.169)],p.steel,True)
            p.box(x,y,3.097,.556,.81,.23,p.graphite,cut=.11)
            p.box(x,y,3.242,.417,.538,.241,p.lit,cut=.061)
            p.beam((x,y,-.374),(side*3.41,y-1.172,-2.893),.365,p.bronze)
            p.beam((side*3.412,y-1.173,-2.886),(side*3.391,y-.081,-.179),.343,p.slate)
        p.box(2.44*side,5.73,.071,.212,9.653,.058,p.orange)
        for y in (4.,7.7):
            p.box(.936*side,y,.292,.54,1.881,.517,p.trim,True,cut=.091)
            p.box(.936*side,y,.521,.654,1.921,.102,p.black,True,cut=.044)
        p.box(side*1.748,1.157,.451,.343,2.26,1.239,p.graphite,True,cut=.117)
        p.box(side*1.748,1.157,1.087,.307,2.197,.113,p.orange,cut=.096)
    # Concentric seals approach the pressure door from the station.
    q=p.moved(yaw=180.).elevation(z=Z)
    for k in range(7):
        r=1.211-.025*(k%2)
        q.ring(.0,.0,.447+.294*k,r,r,.213,.269,p.graphite if k%2 else p.trim,32)
    q.ring(.0,.0,2.36,1.267,1.267,.293,.293,p.hull,32)
    q.ring(.0,.0,2.528,1.222,1.222,.114,.094,p.amber,32)
    q.ring(.0,.0,2.633,1.046,1.046,.112,.122,p.graphite,32)

