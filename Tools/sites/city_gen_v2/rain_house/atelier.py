"""The Kharis water guild's residents work here.

Small ceramic filters, ledgers and tied hanks are made for the space.
The loft has a family shelf and a half-finished copy of the gallery rug.
"""
from __future__ import annotations

import math
from random import Random

from . import plan as a
from .craft import (arrow,block,cloth,courses,grille,lantern,oval,pot,prism,quatrefoil,rect,
                    rosette,rug,sign,tile_band)
from .waterworks import badge,bend,flowpipes,paint


def ledger(p,x,y,z,angle,open_book=False):
    """Split leather cover with a folded summary and a loose receipt."""
    q=p.moved(x,y,z,angle)
    for i in range(2 if open_book else 1):
        u=q.moved((i-.5)*.239 if open_book else .0)
        u.box(.0,.0,.011,.242,.305,.022,p.wine,cut=.01)
        u.box(.0,.0,.034,.231,.286,.029,p.linen,cut=.007)
        if open_book:
            for j in range(7):
                u.box(-.042,.096-.035*j,.049,.086+.019*math.sin(j),.009,.002,p.cobalt)
                u.box(.058,.096-.035*j,.049,.053,.008,.002,p.wine)
            u.box(.052,.006,.05,.004,.255,.002,p.red)
        else:
            u.box(.0,.0,.054,.242,.305,.019,p.wine,cut=.011)
            u.box(-.091,.0,.062,.018,.294,.008,p.brass)
            u.rim(.011,.0,.063,.184,.249,.009,.036,.002,p.brass)
            u.label("GUILD",.009,.012,.068,.171,.076,p.brass)
    if open_book:
        q.box(.0,.0,.038,.009,.296,.037,p.woodgrain)
        q.moved(.097,-.107,.0,-19.).box(.0,.0,.056,.047,.219,.005,p.wall)


def vessel_shelf(p,w,count=7,seed=0):
    """Small shelf at its horizontal datum. A few hanks are missing."""
    rng=Random(seed)
    p.box(.0,.0,-.043,w,.341,.086,p.woodgrain,cut=.044)
    for s in (-1.,1.):
        p.beam((.385*w*s,.133,-.386),(.385*w*s,-.12,-.08),.051,p.bronze)
    for j in range(count):
        if j==1 and seed%2 or j==count-1 and seed%3:
            continue
        x=(j-.5*(count-1))*(w-.115)/count
        m=rng.choice([p.wall,p.cobalt,p.fabric,p.woodgrain,p.hull])
        r=min((w-.134)/(2*count)-.008,rng.uniform(.083,.132))
        h=rng.uniform(.158,.337)
        if (j+seed)%3:
            pot(p,x,.0,.0,r,h,m,p.bronze,edges=11,neck=rng.uniform(.383,.716))
            if j%2:
                p.drum(x,.0,h+.015,r*.451,r*.451,.047,p.timber,11)
        else:
            for i in range(rng.randrange(2,6)):
                p.box(x,.0,.022+i*.039,r*1.762,.186,.034,m if i%2 else p.linen,cut=.012)


def pin(p,x,y,z,w,h,colour,angle=0.):
    q=p.elevation(x,y,z).moved(yaw=angle)
    q.box(.0,.0,.0,w,h,.008,colour,cut=.011)
    for j in range(6):
        q.box(-.058*w,.239*h-.107*j*h,.005,w*(.727-.013*((j*23)%17)),h*.033,.002,p.timber)
    q.drum(.0,.42*h,.008,.009,.009,.013,p.brass,6)
    q.drum(.241*w,-.322*h,.005,.119*w,.119*w,.011,p.wine,9)


def assignment(p):
    """West board with an accessible duplicate of the officer's shift book."""
    q=p.moved(-3.651,.061,.0,90.)
    q.box(.0,.0,1.443,2.234,.189,2.398,p.timber,True,cut=.041)
    q.elevation(y=-.116).box(.0,1.442,.0,2.142,2.224,.092,p.wood,cut=.098)
    q.box(.0,-.173,1.144,2.016,.065,1.441,p.indigo)
    sign(q,.0,-.164,2.328,2.097,.423,"BELL   ORDERS")
    for i in range(3):
        x=(i-1)*.573
        u=q.moved(x,-.225,1.259)
        u.box(.0,.0,.057,.523,.057,.981,p.brass,cut=.022)
        u.box(.0,-.026,.057,.492,.028,.938,p.linen)
        badge(u,.0,-.067,.236,.183,i)
        u.text(a.NAMES[i],.0,-.053,-.05,.429,.091,p.tire)
        u.box(.0,-.052,-.153,.416,.025,.028,paint(p,i))
        for k in (-1.,0.,1.):
            u.box(.11*k,-.067,-.276,.07,.021,.065,p.woodgrain)
    q.box(.0,-.264,.769,2.112,.347,.137,p.timber,True,cut=.036)
    q.box(.0,-.28,.81,2.164,.385,.046,p.brass,cut=.015)
    for j in range(4):
        pin(q,(j-1.5)*.415,-.181,1.966,.317,.217,p.linen if j%2 else p.hull,(-7,5,0,4)[j])
    ledger(q,-.589,-.294,.837,4.1)
    q.box(.0,-.045,.282,2.271,.304,.414,p.sand,True,.042)
    tile_band(q,.0,-.213,.289,2.129,.164,p.cobalt,p.wall,12)
    for i in (-1,1):
        q.box(1.142*i,-.087,1.413,.127,.22,2.437,p.bronze,True,.02)
        lantern(q,1.1*i,-.311,2.104,.095,.261,stem=.467)
        q.box(1.109*i,-.192,2.687,.229,.435,.071,p.woodgrain)


def clerk(p):
    assignment(p)
    # Worktop and receipt printer are the same live props as other clerks.
    q=p.moved(3.708,-.018,.0,-90.)
    courses(q,.0,.0,.023,3.229,.716,1632,p.stone)
    q.box(.0,-.052,.717,3.299,.214,.112,p.woodgrain)
    q.box(.0,-.122,.781,3.274,.138,.022,p.brass)
    q.box(.0,.0,1.604,3.184,.081,1.734,p.slate)
    for s in (-1.,1.):
        q.box(s*1.574,-.063,1.589,.159,.192,1.786,p.timber,cut=.021)
        q.box(s*1.579,-.125,1.561,.028,.102,1.594,p.brass)
    sign(q,.0,-.095,2.338,2.899,.564,"OLD   MEDINA",p.warm,p.cobalt,"UPPER   EXCHANGE")
    # A district map engraved behind the registrar's right shoulder.
    q.box(.531,-.063,1.39,1.806,.063,1.063,p.stone)
    for i,name in enumerate(a.NAMES):
        lane=q.moved(-.032+i*.563,-.139,1.498)
        badge(lane,.0,.0,.104,.178,i)
        lane.text(name,.0,-.01,-.175,.47,.122,p.indigo)
        for j in range(3):
            lane.box((j-1)*.109,-.011,-.369,.063,.051,.151,paint(q,i),cut=.013)
    vessel_shelf(q.moved(-.983,-.197,1.147),.82,4,7)
    for j in range(3):
        pin(q,-1.188+j*.211,-.125,1.794,.217,.354,p.linen if j!=1 else p.hull,7-j*6)
    for x in (1.049,2.964):
        p.box(x,-.016,3.292,.137,3.487,.184,p.woodgrain)
    lantern(p,1.143,-.356,2.566,.172,.389,stem=.536)
    flowpipes(p,.318,1.573,.0)
    p.box(1.876,1.778,1.272,2.734,.161,2.03,p.adobe,True)
    for i in range(2):
        vessel_shelf(p.moved(1.938,1.687,1.062+i*.554),2.416,9,17+i)
    # Bell staff's coat hooks and the cloth kept for the register.
    for i in range(3):
        u=p.moved(.738+i*.754,1.711,2.214)
        u.box(.0,.0,.0,.645,.196,.098,p.woodgrain)
        u.drum(.0,-.094,.0,.061,.061,.214,p.bronze,8)
    rug(p,.254,-.371,.002,1.122,2.258,3)
    # The chipped soup bowl. A small fish marks the volume of a scoop.
    q=p.moved(-2.782,1.273,.0)
    q.box(.0,.0,.415,.423,.451,.814,p.timber,True,cut=.047)
    q.box(.0,.0,.838,.52,.55,.068,p.woodgrain,True,cut=.031)
    q.box(.0,.0,.89,.451,.473,.041,p.linen)
    q.loft([oval(.0,.0,h,r,r,23) for h,r in ((.91,.091),(.927,.119),(.969,.154),
            (1.029,.183),(1.034,.171),(.978,.141),(.949,.119),(.927,.071))],p.wall)
    q.ring(.0,.0,1.02,.182,.182,.01,.015,p.cobalt,24)
    u=q.elevation(.0,.142,.991)
    u.drum(.0,.0,.0,.036,.013,.021,p.blue,11)
    prism(u,[(-.026,.0),(-.05,.014),(-.05,-.014)],.0,.027,p.indigo)
    u.drum(.016,.0,.013,.003,.003,.012,p.black,8)
    q.box(.0,-.242,.689,.333,.029,.121,p.cobalt)
    q.text("ONE  CUP",.0,-.261,.692,.301,.061,p.wall)


def loom(p):
    """A full-height A frame. Flat reed, depth-separated warp, two
    harnesses, toothed advance wheels and the half-woven blue panel.
    Direction of work is -Y. A moving shuttle fits between the sheds.
    """
    for s in (-1.,1.):
        x=s*1.029
        p.box(x,.0,.117,.195,1.16,.214,p.woodgrain,True,cut=.042)
        p.box(x,.182,1.301,.138,.137,2.57,p.timber,True,cut=.021)
        p.beam((x,-.469,.192),(x,.18,1.563),.101,p.woodgrain,.112,True)
        for j,z in enumerate((.35,1.17,1.848,2.246)):
            p.box(x,.182,z,.173,.166,.103,p.bronze,cut=.011)
            p.elevation(x,.073,z).drum(.0,.0,.0,.037,.037,.066,p.brass,8)
    for y,z in ((.182,2.294),(-.289,.571)):
        p.section().drum(y,z,.0,.123,.123,2.363,p.woodgrain,16,True)
        p.section().drum(y,z,.0,.161,.161,1.658,p.indigo,18,True)
        p.section(x=1.156).ring(y,z,.0,.211,.211,.1,.071,p.brass,19)
        for j in range(16):
            p.section(x=1.163,y=y,z=z).moved(yaw=j*22.5).box(.178,.0,.0,.112,.032,.063,p.bronze)
    # Four sets of warp threads, colours carried by the two selvages.
    for i in range(53):
        x=(i-26)*.0291
        m=(p.wine,p.fabric,p.linen,p.cobalt)[i%4] if abs(i-26)>19 else p.linen
        d=.046*(i%2)
        p.beam((x,-.17+d,1.184),(x,.021+d,2.278),.009,m,.012)
    q=p.elevation(y=-.172,z=1.186)
    q.box(.0,.0,.0,1.884,.117,.101,p.timber)
    for i in (-1.,1.):
        q.box(i*.72,.0,.063,.044,.134,.063,p.bronze)
    # The lower panel hangs off the front roller, fringed with dark ties.
    p.face([(-.791,-.438,.574),(.791,-.438,.574),(.791,-.165,1.177),(-.791,-.165,1.177)],p.indigo)
    for j in range(3):
        z=.679+j*.198
        y=-.449+(z-.564)*.451
        for i in range(6):
            x=(i-2.5)*.247
            tint=(p.linen,p.blue,p.wine)[(i+j)%3]
            p.face([(x+u,y+.454*v,z+v) for u,v in ((.0,-.083),(.112,.0),(.0,.083),(-.112,.0))],tint)
    p.box(.0,-.462,.439,1.622,.043,.285,p.indigo)
    for i in range(23):
        p.box((i-11)*.066,-.468,.239,.033,.023,.164+.038*math.sin(4.*i),p.linen)
    p.box(.0,.078,1.441,1.644,.07,1.802,-1,True)


def shuttle(p):
    """Hand-carved boat carrying a turned brass pirn."""
    for s in (-1.,1.):
        p.box(.0,s*.068,.0,.439,.038,.053,p.timber,cut=.017)
        p.beam((s*.163,.0,.0),(s*.335,.0,.0),.151,p.woodgrain,.067,n=6)
        p.box(s*.232,.0,.0,.027,.148,.069,p.brass)
    p.section().drum(.0,.0,.0,.037,.037,.271,p.brass,9)
    p.section().drum(.0,.0,.0,.065,.065,.194,p.wine,13)


def reams(p,x,y,z,seed,quantity):
    rng=Random(seed)
    for i in range(quantity):
        q=p.moved(x+rng.uniform(-.016,.016),y+rng.uniform(-.012,.012),
                  z+i*.078,yaw=rng.uniform(-3.9,3.9))
        colour=rng.choice([p.linen,p.wine,p.indigo,p.fabric,p.hide,p.linen])
        q.box(.0,.0,.037,.763,.493,.072,colour,cut=.041,segments=2)
        q.box(.0,-.244,.037,.687,.027,.023,p.linen if i%2 else p.timber)
        for s in (-1.,1.):
            q.box(s*.251,.0,.041,.034,.503,.075,p.bronze if i%3 else p.hide)



def model_boat(p):
    """Skiff built from a bent reed shuttle. One broken oar and a
    lateen sail in two tones left over from the guild's first runner.
    """
    hull=((-1.,.0),(-.663,-.852),(.442,-1.),(1.,.0),(.442,1.),(-.663,.852))
    p.loft([[(u*w,v*d,h+u*u*.032) for u,v in hull]
            for w,d,h in ((.173,.058,-.014),(.222,.091,.064),(.231,.094,.079))],p.timber)
    p.loft([[(u*.23,v*.094,h+u*u*.032) for u,v in hull] for h in (.068,.083)],p.brass,caps=False)
    p.drum(.0,.0,.221,.006,.006,.296,p.bronze,8)
    p.beam((-.161,.0,.117),(.061,.0,.391),.009,p.timber,n=6)
    q=p.elevation(y=-.014)
    prism(q,[(-.151,.117),(.046,.371),(.204,.143)],.0,.009,p.indigo)
    prism(q,[(-.108,.132),(.047,.334),(.061,.144)],.007,.003,p.linen)
    prism(q,[(.071,.274),(.078,.143),(.167,.154)],.007,.003,p.wine)
    q.drum(.039,.178,.014,.017,.017,.004,p.brass,12)
    p.box(-.102,-.126,.008,.168,.028,.013,p.woodgrain)
    p.beam((-.082,-.123,.009),(.098,-.144,.018),.009,p.timber,n=7)


def vine(p,x,y,z,r,h,angle=0.):
    """Broad, asymmetrically creased leaves on a forked stem."""
    q=p.moved(x,y,z,angle)
    m=p.leaf
    q.drum(.0,.0,.426*h,.014,.014,h*.847,p.sage,6)
    for j in range(7):
        v=q.moved(.0,.0,(.131+.105*j)*h,j*137.)
        s=r*(1.-j*.082)
        v.beam((.0,.0,.0),(.4*s,.0,.154*h),.012,p.sage,n=6)
        tip=(1.014*s,.018,.169*h)
        knot=(.239*s,.0,.09*h)
        mid=(s*.664,.0,.271*h)
        for u in (-1.,1.):
            bend=(.628*s,u*.262*s,.193*h)
            v.face([knot,mid,bend] if u>0 else [knot,bend,mid],m)
            v.face([tip,bend,mid] if u>0 else [tip,mid,bend],p.sage if j%3 else m)
            v.face([tip,mid,bend] if u>0 else [tip,bend,mid],m)
            v.face([knot,bend,mid] if u>0 else [knot,mid,bend],p.sage)


def fabric_rail(p,n,seed):
    """The rail varies in height and depth with each length of cloth."""
    rng=Random(seed)
    for s in (-1.,1.):
        p.box(s*.49*n*.433,.0,.0,.068,.379,.085,p.timber)
    p.section().drum(-.151,.0,.0,.034,.034,.467*n,p.bronze,9)
    for i in range(n):
        z=-rng.uniform(1.123,1.878)
        x=(i-.5*(n-1))*.433
        u=p.moved(x,-.18,.0)
        c=(p.indigo,p.linen,p.wine,p.fabric,p.hide,p.blue)[(i+seed)%6]
        trim=p.linen if c!=p.linen else p.bronze
        u.box(.0,.0,z*.501,.378,.032,-z+.054,c,cut=.012)
        for j in range(6):
            x=(j-2.5)*.059
            u.box(x,-.017,z*.5,.032,.026,-z,c,cut=.009)
            u.box(x,-.023,z-.023,.018,.019,.081+.018*math.sin(3.1*j),trim)
        for dz in (.097,.274):
            u.box(.0,-.037,z+dz,.373,.012,.031,trim)
        for j in range(3):
            u.elevation(.11*(j-1),-.039,z+.191).moved(yaw=45.).box(.0,.0,.0,.072,.072,.01,trim)
        u.elevation().ring(.0,.055,-.027,.066,.072,.019,.043,p.brass,10)


def frame(p,w,d,h,mat):
    p.box(.0,.0,h-.063,w,d,.126,mat,True,cut=.051,segments=2)
    p.box(.0,.0,h-.123,w-.016,d-.014,.019,p.brass,cut=.019)
    for s in (-1.,1.):
        for t in (-1.,1.):
            x=s*(w*.5-.081)
            y=t*(d*.5-.079)
            p.box(x,y,.5*(h-.098),.122,.117,h-.098,p.woodgrain,True,cut=.026)
            p.box(x,y,.173,.141,.136,.118,p.bronze)
    p.box(.0,.0,.214,w-.086,d-.092,.068,p.woodgrain)
    p.box(.0,.0,.5*h,w-.042,d-.075,h-.122,-1,True)


def dye(p):
    """Pigment loft to the north of the stair. The shut workbook, a model
    and patched shuttle from the same loom are visible through the arch.
    """
    loom(p.moved(-2.814,16.395,a.UPPER,90.))
    q=p.moved(-.119,17.659,a.UPPER)
    frame(q,3.514,.806,.965,p.timber)
    model_boat(q.moved(.063,.032,.966,-14.))
    ledger(q,1.049,-.146,.967,-7.1,True)
    # A cracked inkwell with a hollow reed pen and a loose stack of dyes.
    pot(q,1.441,.029,.966,.084,.133,p.fabric,p.brass,edges=11)
    q.beam((1.438,.043,1.065),(1.512,.149,1.309),.017,p.timber,n=8)
    for i in range(5):
        u=q.moved(-1.371+.211*i,-.028+.131*math.cos(i*7.),.964)
        h=.107+.057*math.sin(.8*i)
        pot(u,.0,.0,.0,.097,h+.021,p.wall,p.blue,edges=13,neck=.839)
        u.drum(.0,.0,h+.012,.07,.07,.014,(p.indigo,p.blue,p.fabric,p.oxide,p.wine)[i],13)
        if i%2:
            for j in range(3):
                u.beam((.0,.0,h),(.057*j-.04,.018,h+.127+.063*j),.013,p.timber,n=6)
    q.box(.411,-.247,.984,.478,.078,.026,p.bronze,cut=.031)
    for j in range(8):
        q.box(.221+.052*j,-.28,.992,.009,.039,.017,p.wall)
    reams(q,-.972,.0,.249,47,5)
    reams(q,.473,.0,.249,3,6)
    pot(p,3.898,17.664,.1,.231,.448,p.wine,p.timber,True)
    vine(p,3.898,17.664,.523,.374,.856,-23.)
    # Bolts of uncut cloth in the corner by the window.
    for j in range(4):
        h=1.277+.333*math.sin(3.79*j)
        x=3.414+.216*(j%2)
        y=17.851-.252*(j//2)
        p.drum(x,y,a.UPPER+.5*h,.103,.103,h,(p.linen,p.indigo,p.fabric,p.wine)[j],15,True)
        for z in (.323,h-.045):
            p.drum(x,y,z,.108,.108,.086,p.timber,14)
        p.ring(x,y,a.UPPER+h,.092,.092,.031,.029,p.bronze,14)
    q=p.moved(1.569,14.679,a.UPPER,180.)
    frame(q,3.052,.538,.633,p.woodgrain)
    fabric_rail(q.moved(.333,.008,2.854),6,5)
    reams(q,-.834,.0,.639,68,5)
    reams(q,.071,.0,.639,12,2)
    pot(q,1.052,.0,.632,.142,.293,p.wall,p.timber)
    for j in range(5):
        v=q.moved(1.049,0.,.917,54.*j)
        v.beam((.0,.0,-.063),(.141,.0,.29+.029*j),.023,p.bronze,n=7)
        v.beam((.13,.0,.271+.029*j),(.163,.0,.351+.029*j),.043,p.hide,n=9)
    rug(p,.802,16.11,a.UPPER,5.617,1.638,2)
    p.box(.264,16.371,3.389,6.068,.155,.153,p.woodgrain)
    for i,x in enumerate((-.624,2.518)):
        lantern(p,x,16.333,2.851,.153 if i else .205,.388,stem=.294)
    p.box(.0,17.994,1.092,7.891,.241,.119,p.woodgrain)
    tile_band(p,1.114,17.847,.842,5.983,.231,p.indigo,p.brass,25)
    vessel_shelf(q.moved(-2.048,-.069,1.97),.781,4,5)
    pin(q,-2.109,-.037,1.346,.419,.642,p.linen,-5.)
    sign(q,-2.002,-.158,2.72,.984,.398,"DYE",p.lit,p.indigo)
    lantern(q,-2.113,-.246,2.411,.082,.239,stem=.196)



def press(p):
    """Guild die and press on a low stone plinth. The wheel and counter
    weights are seated on a burnished spindle above the damp cylinder.
    """
    p.box(.0,.0,.312,1.221,.836,.631,p.slate,True,cut=.085)
    p.box(.0,-.027,.646,1.262,.912,.096,p.timber,True,cut=.046)
    p.drum(.0,.0,.732,.262,.262,.091,p.bronze,18)
    p.drum(.0,.0,.794,.247,.237,.034,p.brass,17)
    q=p.moved(.0,-.051,.0)
    q.box(.0,.0,1.693,.981,.344,.212,p.bronze,True,cut=.041)
    for s in (-1.,1.):
        q.drum(s*.421,.0,1.137,.057,.057,1.106,p.woodgrain,11,True)
        for h in (.82,1.521,1.691):
            q.drum(s*.421,.0,h,.089,.09,.15,p.brass,13)
        q.box(s*.376,.0,1.853,.223,.391,.102,p.bronze)
        q.elevation(s*.33,-.176,1.699).drum(.0,.0,.0,.063,.063,.064,p.brass,9)
    q.drum(.0,.0,1.328,.068,.068,.982,p.bronze,12)
    for j in range(7):
        q.drum(.0,.0,1.023+.071*j,.103,.103,.028,p.timber,12)
    q.drum(.0,.0,.976,.213,.213,.154,p.bronze,19)
    q.ring(.0,.0,.919,.231,.231,.062,.043,p.brass,17)
    p.box(.0,-.264,1.252,.874,.539,.919,-1,True)
    for i in range(3):
        badge(p,(i-1)*.353,-.428,.351,.128,i)


def wheel(p):
    q=p.elevation()
    q.ring(.0,.0,.0,.347,.347,.041,.072,p.brass,21)
    q.drum(.0,.0,-.115,.091,.091,.363,p.woodgrain,17)
    q.drum(.0,.0,.086,.068,.068,.039,p.brass,11)
    for angle in range(0,360,72):
        u=q.moved(yaw=angle+13.)
        u.box(.178,.0,.0,.285,.028,.052,p.bronze)
    q.drum(.269,-.169,.041,.023,.023,.096,p.bronze,11)
    q.drum(.269,-.169,.111,.049,.049,.094,p.woodgrain,13)


def ceramic_tank(p,r,h,c):
    """Damp staining below a curved return spout. White-line patina
    marks the safe fill. Slats are individually held by two iron straps."""
    p.drum(.0,.0,.375*h,.987*r,.987*r,.753*h,p.woodgrain,24,True)
    for j in range(19):
        t=p.moved(yaw=j*(360./19))
        t.box(.933*r,.0,.5*h,r*.164,r*.286,h,p.timber if j%3==2 else p.woodgrain,cut=.022)
    for v in (.129,.73,.95):
        p.ring(.0,.0,h*v,1.029*r,1.029*r,.098,.073,p.bronze,27)
    p.ring(.0,.0,h,1.046*r,1.046*r,.075,.052,p.timber,28)
    p.ring(.0,.0,h*.883,.976*r,.976*r,.174,.021,p.wall,22)
    p.drum(.0,.0,h*.803,.937*r,.937*r,.026,c,23)
    if c==p.wine:
        for j in range(4):
            p.moved(yaw=19.*j-27.).box(.0,-.992*r,h*.764,.152,.061,.036,p.indigo,cut=.019)
    p.drum(.0,.983*r,.831*h,.057,.057,h*1.659,p.bronze,9)
    bend(p,(.0,.983*r,1.654*h),(.0,.985*r,1.86*h),(.0,.645*r,1.836*h),.094,p.bronze)
    bend(p,(.0,.645*r,1.836*h),(.0,.239*r,1.834*h),(.0,.24*r,1.616*h),.094,p.brass)
    p.drum(.0,.24*r,1.613*h,.079,.079,.093,p.bronze,11)
    for t in (.224,.514,.832):
        p.ring(.0,.0,h*t,1.03*r,1.03*r,.056,.04,p.trim,22)
    for s in (-1.,1.):
        p.section(x=s*1.014*r).ring(.0,h*.514,.0,.103,.103,.044,.046,p.brass,11)


def wear(p,width,seed,depth=.041):
    rng=Random(seed)
    # Chips in the dado and old runoff, at the exact wall plane.
    p.box(.0,.0,.362,width,depth,.724,p.deck)
    q=p.elevation(y=-depth*.52)
    for i in range(int(width*5)):
        h=rng.uniform(.144,.719)
        x=rng.uniform(-.493,.493)*width
        v=rng.uniform(.011,.111)
        q.face([(x,.0,.0),(x+v,.0,.0),(x+v*.79,h,.0),(x+.04*v,h*.773,.0)],
               p.stone if i%3 else p.slate)
    tile_band(p,.0,-depth*.621,.72,width,.103,p.indigo,p.wall,max(4,int(width*5)))


def basin(p):
    z=a.STREET
    # Lower store and cool room. The high half-window belongs to the
    # old street frontage and remains open above the guild press.
    q=p.moved(.128,11.111,z,180.)
    press(q)
    q.box(.0,.473,1.61,2.214,.128,2.864,p.woodgrain)
    q.box(.0,.399,1.704,2.083,.142,2.319,p.slate)
    sign(q,.0,.179,2.415,1.741,.554,"WATER   SEAL",p.lit,p.indigo,"LOWER   WELLS")
    wear(q.moved(y=.262),3.764,9)
    for i in (-1.,1.):
        q.box(.948*i,.223,1.539,.193,.179,3.081,p.timber)
        q.beam((i*.904,.246,2.479),(i*.901,-.121,2.473),.066,p.woodgrain,n=7)
        lantern(q,.901*i,-.097,2.049,.119,.267,stem=.291)
        for h in (.91,1.296,1.889):
            q.drum(i*.939,.237,h,.148,.148,.072,p.bronze,7)
    # The old relief on the western wall shows between filter frames.
    q=p.moved(-2.242,12.366,z,90.)
    for j in (-1.,1.):
        ceramic_tank(q.moved(.76*j),.582,.851,p.indigo if j<0 else p.wine)
    q.box(.0,.699,2.301,3.23,.347,.174,p.timber)
    q.box(.0,.676,2.14,3.384,.371,.164,p.woodgrain,cut=.039)
    sign(q,.0,.451,2.146,2.496,.456,"SOAK   PANS",p.warm,p.wine)
    for x in (-1.48,.0,1.48):
        q.box(x,.642,1.113,.142,.165,2.317,p.timber)
        for z0 in (.851,1.747):
            q.box(x,.662,z0,.215,.281,.135,p.bronze,cut=.031)
    q=p.moved(-2.939,15.74,z,90.)
    q.box(.0,.0,1.483,4.182,.182,2.53,p.deck,True)
    q.box(.0,-.183,2.416,4.203,.381,.129,p.timber)
    q.box(-.763,-.069,1.403,2.379,.196,1.926,p.woodgrain)
    fabric_rail(q.moved(-.786,-.245,2.274),5,3)
    q.box(.037,-.135,.37,4.21,.149,.711,p.hull)
    for j in range(4):
        vessel_shelf(q.moved(1.037,-.379,1.+.448*j),1.263,4,193+j)
    q=p.moved(2.097,12.066,z,-90.)
    q.box(.0,.0,.696,2.123,.536,1.392,p.timber,True,cut=.052)
    q.box(.0,.0,1.428,2.159,.617,.128,p.woodgrain,cut=.036)
    q.box(.0,-.282,.696,1.989,.062,1.156,p.indigo)
    for i in (-1.,1.):
        q.box(.452*i,-.319,.69,.73,.069,.891,p.timber,cut=.04)
        q.elevation(.239*i,-.349,.811).drum(.0,.0,.0,.064,.064,.073,p.brass,11)
    for j in range(5):
        pot(q,-.826+j*.401,.0,1.494,.177,.482+.144*math.sin(.967*j),p.wall if j%2 else p.fabric,p.brass)
    q.box(.0,.144,2.352,2.134,.429,.293,p.hull)
    grille(q.moved(z=2.729),2.131,.384,8,2,p.bronze)
    # Attached roof hooks and hanging lamps in a slight arc.
    for i,(x,y) in enumerate(((.094,13.336),(-1.065,15.482),(1.24,16.255))):
        p.box(x,y,-.213,.238,.459,.197,p.woodgrain)
        lantern(p,x,y,-.816,.181,.373,stem=.359)
    rug(p,-1.887,16.449,z,1.923,2.805,0)
    rug(p,.097,12.752,z,2.326,1.535,2)
    # The broken pottery being weighed at the west threshold.
    q=p.moved(4.105,17.548,z)
    q.box(.0,.341,1.684,1.208,.158,1.492,p.hull,True,cut=.051)
    q.box(.0,.212,1.569,1.132,.146,1.229,p.indigo)
    sign(q,-.389,.129,2.428,1.773,.466,"KILN",p.lit,p.wine,"COLLECTION")
    q.box(.0,.0,.894,1.125,.383,.112,p.timber,cut=.041)
    q.drum(.0,.012,1.376,.048,.048,.916,p.bronze,8)
    q.box(.0,.012,1.745,1.062,.101,.083,p.brass,cut=.039)
    for j in (-1.,1.):
        u=q.moved(.426*j,.012,1.274-.068*j)
        for k in range(3):
            a1=2*math.pi*k/3.
            u.beam((.0,.0,.45+.068*j),(.174*math.cos(a1),.174*math.sin(a1),.0),.012,p.woodgrain,n=5)
        u.drum(.0,.0,.0,.193,.193,.039,p.bronze,11)
        for i in range(3):
            u.moved(-.068+.061*i,.0,.042+.009*i,i*62.).box(.0,.0,.0,.091,.067,.038,p.stone)
    # Fabric and practical supplies laid back from the public stair's
    # approach. Seat pair and weighing patrons at the lower window.
    q=p.moved(3.763,17.711,z)
    frame(q,1.819,.651,.892,p.timber)
    reams(q,-.578,.0,.899,72,3)
    ledger(q,-.626,-.047,1.146,6.)
    for j in range(3):
        x=-.879+j*.492
        pot(q,x,-.097,.246,.163,.491,p.wall if j%2 else p.timber,p.bronze)
    q.box(.0,.209,2.422,1.703,.29,.261,p.timber)
    q.box(.0,.207,1.997,1.722,.187,.197,p.woodgrain)
    q=p.moved(3.481,14.421,z,180.)
    sign(q,.0,-.061,1.582,1.314,.565,"SEAL",p.warm,p.indigo)
    arrow(q,-.574,-.075,1.237,180.,.106,p.bronze)
    # The seal room shares a wall with the taps. The base is
    # splash-stained and the pressure pipe runs back under the landing.
    q=p.moved(4.413,10.771,z,180.)
    q.box(.0,.0,1.61,2.811,.144,3.169,p.slate,True)
    wear(q.moved(y=-.087),2.861,46)
    flowpipes(q,-.998,-.266,.0)
    q.box(.0,-.25,1.743,1.357,.203,2.553,p.timber)
    q.box(.0,-.386,1.707,1.257,.111,2.482,p.cobalt)
    sign(q,.0,-.472,2.396,1.487,.414,"MEASURE",p.warm,p.cobalt)
    for j,name in enumerate(("DRAW","CLOSE","SEAL")):
        h=1.876-.517*j
        q.text(str(j+1),-.433,-.466,h,.19,.205,p.lit)
        q.text(name,.144,-.465,h,.729,.156,p.wall)
        if j!=2:
            q.box(.0,-.475,h-.257,1.114,.05,.036,p.brass)
    q=p.moved(12.356,12.281,z,-90.)
    wear(q,3.474,28)
    q.box(.0,.0,1.764,3.511,.172,.179,p.timber)
    for j in range(2):
        vessel_shelf(q.moved(.422,-.161,1.108+.791*j),1.726,6,46+j)
    q.box(-.794,-.077,1.881,.51,.177,1.312,p.timber)
    bend(q,(-.818,-.172,1.317),(-.814,-.221,1.987),(-1.342,-.212,2.399),.143,p.bronze)
    q=p.moved(9.384,14.141,z)
    q.box(.0,.0,1.553,5.756,.087,3.144,p.slate,True)
    wear(q.moved(y=-.097),5.682,241)
    for i in range(3):
        fabric_rail(q.moved(1.934*(i-1),-.129,2.496),3,i*4)
        q.box(1.934*(i-1),-.116,2.676,1.723,.273,.245,p.woodgrain)
    q.box(.0,-.106,2.81,5.841,.311,.111,p.timber)
    q=p.moved(3.017,12.284,z,90.)
    q.box(.0,.0,1.572,2.826,.239,3.102,p.hull,True)
    sign(q,.0,-.155,2.347,2.024,.451,"CUPBOARD",p.warm,p.wine)
    for j in range(2):
        vessel_shelf(q.moved(.0,-.247,.987+.612*j),2.469,8,64+j)
    for x in (4.477,10.61):
        lantern(p,x,12.528,-.843,.166,.319,stem=.456)
        p.box(x,12.532,-.18,.335,.304,.169,p.woodgrain)


    # Seat backs and two custom enamel panels behind the cooling bench.
    q=p.moved(-.634,17.948,z)
    for x in (-1.713,.0,1.789):
        q.box(x,.0,1.418,.111,.132,2.82,p.timber)
    for j in range(2):
        v=q.moved(-.88+j*1.741,.0,1.599)
        v.box(.0,-.019,.0,1.545,.137,1.636,p.timber,cut=.063,segments=2)
        u=v.elevation(y=-.096)
        u.box(.0,.0,.0,1.437,1.517,.079,p.indigo if j else p.wine,cut=.178,segments=3)
        u.rim(.0,.0,.047,1.392,1.483,.041,.167,.036,p.brass)
        u.ring(.0,.0,.063,.527,.527,.019,.034,p.linen,26)
        for i in range(8):
            t=u.moved(yaw=i*45.)
            prism(t,[(.216,.0),(.429,.137),(.614,.0),(.429,-.137)],.081,.021,p.linen)
            prism(t,[(.328,.0),(.427,.081),(.531,.0),(.427,-.081)],.094,.01,p.blue if not j else p.wine)
            t.drum(.225,.081,.068,.027,.027,.036,p.brass,8)
        u.drum(.0,.0,.067,.147,.147,.026,p.brass,15)
        u.drum(.0,.0,.086,.102,.102,.023,p.lit,13)
    tile_band(q,.013,-.047,.634,3.388,.103,p.cobalt,p.wall,18)
    q.box(.0,-.069,2.566,3.513,.237,.163,p.woodgrain)
    p.box(-.614,17.811,z+.381,3.681,.313,.766,p.timber,True,.029)
    p.box(-.603,17.741,z+.643,3.612,.351,.22,p.indigo,cut=.079)
    # A rare tuft of green on the damp side of the sharp turn.
    pot(p,4.814,17.654,z,.191,.453,p.wall,p.blue,True)
    vine(p,4.814,17.654,z+.412,.363,.711,7.)



def thrown(p):
    """Turning platen and a single rough-glazed vessel, centred on the
    potter's spindle. The worn figures run round the belly of the urn.
    """
    p.drum(.0,.0,-.019,.381,.381,.062,p.timber,31)
    p.ring(.0,.0,.0,.363,.363,.038,.039,p.bronze,32)
    p.ring(.0,.0,.011,.291,.291,.008,.021,p.wall,31)
    pot(p,.0,.0,.021,.253,.543,p.cobalt,p.brass,edges=29,neck=.698)
    for i in range(12):
        q=p.moved(yaw=30.*i)
        q.elevation(.0,-.253,.311).moved(yaw=45.).box(.0,.0,.0,.079,.079,.008,
                                                         p.linen if i%4 else p.wine)
        q.box(.0,-.248,.199,.014,.019,.066,p.woodgrain)
        q.box(.0,-.214,.431,.039,.041,.052,p.brass)
    for s in (-1.,1.):
        p.elevation(.239*s,.0,.335).ring(.0,.0,.0,.099,.146,.041,.043,p.bronze,18)
    p.drum(.091,.0,.56,.014,.013,.024,p.bronze,7)


def clay(p):
    """The clay bench now opens onto the upper market. A pale sail and
    the low tile rail mark the passage between pottery and tea pavilion.
    """
    z=a.POTTER[2]
    q=p.moved(*a.POTTER)
    q.drum(.0,.0,.267,.191,.191,.536,p.stone,13,True)
    q.drum(.0,.0,.548,.278,.278,.201,p.timber,14,True)
    q.drum(.0,.0,.729,.108,.108,.397,p.bronze,16,True)
    q.drum(.0,.0,.107,.403,.403,.122,p.timber,24,True)
    q.ring(.0,.0,.164,.401,.401,.049,.055,p.brass,24)
    q.ring(.0,.0,.547,.308,.308,.073,.074,p.bronze,23)
    q.drum(.0,.0,.843,.313,.313,.083,p.bronze,21,True)
    q.drum(.0,.0,1.166,.333,.333,.586,-1,17,True)
    for i in range(8):
        q.moved(yaw=i*45.).box(.265,.0,.173,.181,.087,.048,p.woodgrain,cut=.013)
    # Half-finished clay beside the spindle. The colours on the slate
    # refer to the three lettered enamel glazes on the rear shelf.
    q=p.moved(6.013,1.053,z)
    frame(q,2.636,.741,.824,p.woodgrain)
    for j in range(7):
        x=(j-3)*.357
        if j%3:
            pot(q,x,-.01+.14*math.sin(1.77*j),.825,.164,.459+.067*math.sin(2.*j),
                p.hull if j%2 else p.adobe,p.timber,edges=15)
        else:
            for n in range(2+(j%3)):
                q.drum(x,.0,.861+n*.063,.151,.153,.064,p.timber,18)
                q.drum(x,.0,.893+n*.063,.153,.153,.013,p.wall,19)
    for j in range(4):
        pot(q,.649-.44*j,-.019,.249,.183,.342,p.wall,p.wine,edges=12)
    q.box(.0,.46,1.917,2.836,.161,1.241,p.slate)
    q.box(.0,.479,1.947,2.977,.121,1.388,p.timber)
    tile_band(q,.0,.326,2.437,2.807,.159,p.wine,p.linen,19)
    for s in (-1.,1.):
        q.box(s*1.364,.444,1.349,.129,.187,2.697,p.timber)
        q.beam((s*1.333,.359,1.373),(s*1.216,.036,.862),.117,p.timber,.13)
    for j in range(3):
        x=(j-1)*.846
        q.box(x,.17,1.562,.764,.437,.099,p.timber)
        for k in (-1.,1.):
            pot(q,x+k*.151,.17,1.617,.129,.313+.059*math.sin(2.*k+j),paint(p,j),p.brass)
        q.text(("COBALT","OCHRE","CEDAR")[j],x,.287,2.123,.706,.115,p.lit)
    q=p.moved(7.556,-.114,z,-90.)
    for j in range(3):
        vessel_shelf(q.moved(z=1.033+j*.523),2.318,6,117+j)
    q.box(.0,.076,1.667,2.444,.131,2.226,p.sand)
    q.box(.0,-.132,.736,2.394,.381,.516,p.timber,True)
    tile_band(q,.0,-.347,.746,2.326,.173,p.cobalt,p.linen,14)
    # Front sign hangs between existing wooden supports, above head level.
    q=p.moved(5.957,-1.579,z)
    sign(q,.0,-.162,2.593,2.36,.541,"POTTER",p.warm,p.wine,"MEDINA   GLAZE")
    for x in (-1.463,1.479):
        q.box(x,-.037,2.349,.091,.157,.225,p.bronze)
        lantern(q,x,-.286,2.162,.118,.286,stem=.299)
        q.box(x,-.166,2.604,.139,.455,.103,p.timber)
        q.beam((x,-.166,2.604),(x*.73,-.141,2.631),.064,p.bronze)
    q.box(.0,.092,2.907,3.213,.466,.164,p.woodgrain)
    for x in (-.921,.921):
        q.drum(x,-.165,2.856,.027,.027,.176,p.brass,8)
    p.box(5.318,-.243,z+.008,.961,2.848,.016,p.slate,cut=.082)
    for t in (-1.,1.):
        p.box(5.31+t*.42,-.21,z+.017,.027,2.71,.015,p.brass)
    # Glazed jars in the west corner double as a soft street marker.
    for i,(x,y,r,h) in enumerate(((4.417,-2.381,.259,.543),(4.926,-2.422,.177,.389),
                                 (4.786,-1.029,.211,.436))):
        pot(p,x,y,z,r,h,p.woodgrain if i==1 else p.cobalt,p.brass,True)
        if i!=2:
            vine(p,x,y,z+h-.05,r*1.264,h*1.473,i*24.)
    # The awning across the guild window is fixed to a narrow wood beam
    # with slotted hooks, keeping the public lane clear below 2.7 metres.
    q=p.moved(1.931,-2.307,.0)
    q.box(.0,.092,3.432,3.974,.316,.184,p.timber)
    for s in (-1.,1.):
        q.box(1.694*s,-.523,3.372,.095,1.214,.092,p.woodgrain)
        q.beam((1.694*s,.0,2.792),(1.694*s,-.85,3.328),.066,p.bronze,n=8)
    cloth(q,.0,-.538,3.437,3.471,1.166,.147,p.indigo,p.wall,16)
    q.box(.0,-1.134,3.332,3.426,.067,.163,p.indigo)
    tile_band(q,.0,-1.185,3.358,3.385,.132,p.blue,p.wall,18)
    for i in range(12):
        x=(i-5.5)*.287
        q.elevation(x,-1.14,3.249).drum(.0,.0,.0,.142,.142,.037,p.indigo,16)
        q.elevation(x,-1.169,3.203).drum(.0,.0,.0,.025,.025,.027,p.brass,11)
    q.box(.0,-.126,.139,2.991,.421,.266,p.hull,True,cut=.049)
    q.box(.0,-.137,.302,3.041,.451,.088,p.timber,True,cut=.024)
    for j in range(3):
        x=(j-1)*.563
        pot(q,x,-.226,.348,.177,.426+.043*j,p.wall,p.blue)
        vine(q,x,-.226,.7,.253,.417,.953*j)
    tile_band(q,.0,-.348,.147,2.949,.114,p.cobalt,p.wall,21)
    # Cloth waiting for collection. Bands are hung around the booth
    # columns and wound back to the wall above the wash basin.
    for v in (-3.632,-.383):
        u=p.moved(v,-2.255)
        u.box(.0,.0,1.821,.237,.264,2.513,p.woodgrain,True,cut=.026)
        for h in (.644,1.893,2.752):
            u.box(.0,.0,h,.262,.273,.141,p.brass,cut=.033)
        u.box(.0,-.118,1.615,.189,.084,1.823,p.indigo)
        for k in range(4):
            u.elevation(.0,-.167,.902+.343*k).moved(yaw=45.).box(.0,.0,.0,.092,.092,.023,p.white if v<-.5 else p.brass)

