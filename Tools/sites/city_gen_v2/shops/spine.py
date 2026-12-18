"""Fit the common passage between the four front windows and rear counters.

The held-open centre bays retain their overhead carriages. Outdoor hardware
and its clearances stay where the original module put them. The end bays are
windows with a full plinth, reached from the public aisle inside.
"""
from __future__ import annotations

import math

from Tools.sites.city_gen_v2.homes.forms import plate,rotate,fern
from . import stock,shades
from .layout import CENTRES


def finishes(p,style):
    return (
        (p.cobalt,p.silver,p.darkport,p.deck),
        (p.wine,p.brass,p.wood,p.stone),
        (p.slate,p.orange,p.graphite,p.deck),
        (p.fabric,p.brass,p.timber,p.stone),
        (p.slate,p.steel,p.darkport,p.deck),
    )[style]


def pavement(p,style):
    """Replace the old export's two stacked map decals on each machine."""
    m,edge,timber,_=finishes(p,style)
    # Compressor ventilation on the small right-side island. Leave the top
    # accessible. No signs promise a new quest, transaction or button.
    q=p.moved(8.80,-2.225,.56)
    plate(q,.0,.0,.0,1.645,.673,.049,p.graphite,.101,3)
    for i in range(15):
        x=(i-7)*.09
        h=.429 if abs(i-7)<6 else .316
        plate(q,x,-.029,.0,.056,h,.022,timber,.026,3)
        q.box(x,-.049,.0,.026,.019,.84*h,edge)
    q.box(.0,-.055,.0,1.413,.027,.019,p.slate)
    # A real set of cups with tapered bodies, visible in the vending recess.
    q=p.moved(-10.4,-1.053,1.40)
    plate(q,.0,-.007,.0,.946,1.163,.055,p.darkport,.077,3)
    for i in range(3):
        z=(i-1)*.276
        for j in range(4):
            x=(j-1.5)*.173
            q.box(x,-.046,z,.103,.028,.157,p.steel if i==1 else m,cut=.014)
            q.box(x,-.062,z-.028,.096,.017,.063,(p.blue,p.wall,p.timber,p.wine)[(i+j+style)%4])
            q.box(x,-.052,z+.091,.059,.031,.028,p.silver)
        q.box(.0,-.054,z-.103,.757,.049,.026,edge)
    q.box(.0,-.041,.478,.638,.016,.023,p.lit)
    if style==4:
        return
    r=p.moved(8.8,-1.625,1.10)
    if style==0:
        for i in (-1.,1.):
            for j in range(3):
                r.moved(.927*i,yaw=i*(j-1)*6.).box(.0,.0,j*.081+.045,.619,.384,.083,
                                                         (p.timber,p.blue,p.wine)[j])
        stock.radio(r,.712,1)
    elif style==1:
        r.box(.0,.0,.037,1.729,.554,.074,p.wood,cut=.076)
        for j in range(6):
            stock.vessel(r,(j-2.5)*.262,.0,.074,.184+(j%3)*.048,.114,
                         (p.fabric,p.hull,p.wine)[j%3],j)
    elif style==2:
        for j in range(2):
            q=r.moved((j-.5)*1.277)
            q.box(.0,.0,.143,.712,.417,.286,p.slate,cut=.062)
            q.box(.0,.0,.303,.725,.448,.051,p.timber,cut=.054)
            for s in (-1.,1.):
                q.box(.211*s,.0,.159,.066,.451,.323,p.tire,cut=.019)
                q.box(.211*s,-.236,.118,.093,.033,.109,p.steel)
    else:
        for i in (-1.,1.):
            fern(r,i*.945,.0,.733,3,p.timber)
        stock.tea(r,.867)


def floor(p,style):
    """Thin flush surface layers. The matched floor mesh remains the contact."""
    m,edge,timber,mat=finishes(p,style)
    p.box(.0,1.753,.004,22.61,3.15,.008,p.graphite)
    for j in range(20):
        u=(j-9.5)*1.128
        p.box(u,1.753,.008,1.119,3.129,.008,mat,cut=.036)
        if style in (0,2):
            for s in (-1.,1.):
                p.box(u+.416*s,2.157,.013,.006,.41,.004,timber)
    for s in (-1.,1.):
        y=1.579+s*.797
        p.box(.0,y,.013,22.482,.091,.008,timber)
        p.box(.0,y+s*.048,.014,22.482,.029,.008,edge)
    if style==1:
        for x in CENTRES:
            p.ring(x,1.584,.014,.644,.644,.023,.007,edge,28)
            p.ring(x,1.584,.013,.58,.58,.048,.007,timber,28)
            for j in range(8):
                q=p.moved(x,1.584,yaw=45.*j)
                q.box(.0,.411,.016,.016,.127,.006,m)
    elif style==3:
        for j in range(15):
            p.moved((j-7)*1.44,1.57,yaw=45.).rim(.0,.0,.012,.837,.837,.027,.063,.008,edge)
    for x in CENTRES[1:3]:
        p.box(x,.211,.011,1.648,.594,.021,m)
        p.box(x,-.072,.024,1.633,.031,.008,edge)
        for j in range(9):
            p.box(x+.127*(j-4),.231,.024,.024,.327,.006,timber)
        p.box(x,.524,.016,1.637,.026,.011,edge)


def ceiling(p,style):
    m,edge,timber,_=finishes(p,style)
    # Zero-reveal overlap above the original lintel. A broad soffit catches
    # daylight and sits above the working rails in each opening.
    p.box(.0,1.758,4.016,22.641,3.144,.201,p.deck)
    for j,x in enumerate(CENTRES):
        q=p.moved(x,1.754,3.916)
        q.box(.0,.0,-.027,5.617,2.966,.081,timber,cut=.21,segments=3)
        if style==0:
            q.box(.0,.0,-.077,5.237,2.322,.083,m,cut=.448,segments=4)
            q.box(.0,.0,-.1,4.974,2.088,.107,p.darkport,cut=.514,segments=4)
            q.rim(.0,.0,-.171,4.846,1.966,.046,.512,.023,edge,4)
            for k in range(13):
                u=(k-6)*.343
                q.box(u,.0,-.191,.044,1.717-.296*(abs(u)>1.919),.113,p.trim)
            for s in (-1.,1.):
                q.box(.0,.607*s,-.148,4.368,.057,.061,p.lit)
        elif style==1:
            for offset in (-1.367,1.367):
                r=q.moved(x=offset)
                r.drum(.0,.0,-.078,1.218,1.218,.074,p.tire,32)
                for radius,z,mat in ((1.194,-.118,edge),(.924,-.164,p.bronze),(.42,-.224,edge)):
                    r.ring(.0,.0,z,radius,radius,.037,.052,mat,28)
                for k in range(10):
                    a=r.moved(yaw=36.*k)
                    a.beam((.0,.27,-.222),(.0,1.13,-.153),.043,m,depth=.062)
                r.drum(.0,.0,-.298,.237,.237,.335,p.wood,16)
                r.drum(.0,.0,-.385,.453,.453,.073,p.brass,24)
                r.drum(.0,.0,-.431,.299,.299,.042,p.lit,20)
        elif style==2:
            for i in range(6):
                y=(i-2.5)*.32
                rad=.062 if i%2 else .122
                q.beam((-2.81,y,-.216),(2.81,y,-.216),2.*rad,(p.slate,p.tire,p.steel)[i%3],n=10)
                for side in (-1.,1.):
                    u=side*1.794
                    q.beam((u-.071,y,-.216),(u+.071,y,-.216),2.*rad+.042,p.bronze,n=10)
            for s in (-1.,1.):
                q.box(1.313*s,.0,-.311,.296,2.391,.283,p.slate,cut=.097)
                q.box(1.313*s,.0,-.427,.222,2.14,.098,p.graphite,cut=.085)
                q.box(1.313*s,.0,-.474,.044,2.016,.023,p.white)
        elif style==3:
            q.box(.0,.0,-.077,5.226,2.308,.073,p.timber,cut=.235)
            for k in range(15):
                a=(k-7)*.331
                q.box(a,.0,-.189,.081,2.097,.206,p.wood)
            for k in range(6):
                a=(k-2.5)*.321
                q.box(.0,a,-.218,5.131,.055,.101,edge)
            for u in (-1.589,.0,1.589):
                q.drum(u,.0,-.331,.045,.045,.471,p.brass,8)
                q.drum(u,.0,-.582,.277,.277,.186,m,16)
                q.drum(u,.0,-.694,.211,.211,.048,p.lit,16)
    for j,x in enumerate((-11.337,-5.8,.0,5.8,11.337)):
        p.box(x,1.683,3.722,.167,2.679,.332,edge,cut=.041)
        p.box(x,1.675,3.548,.11,2.51,.023,p.graphite)
        p.box(x,1.671,3.527,.044,2.28,.024,p.lit)
        for y,a in ((.283,1.),(3.259,-1.)):
            p.box(x,y,1.792,.171,.198,3.606,p.slate)
            p.beam((x,y,2.901),(x,y+a*.713,3.624),.19,m,depth=.197)
            p.beam((x,y+a*.036,2.822),(x,y+a*.827,3.553),.068,edge)


def ends(p,style):
    m,edge,timber,_=finishes(p,style)
    for s in (-1.,1.):
        # The old mesh had no side returns behind its opaque window backing.
        # Form a complete indoor envelope below the retained canopy.
        p.box(11.509*s,1.913,2.433,.351,3.37,5.12,timber,True)
        for side in (-1.,1.):
            q=p.moved((11.51+.174*side)*s,1.703,1.711,yaw=90.*s*side)
            plate(q,.0,-.027,.0,2.539,3.112,.057,m,.178,3)
            plate(q,.0,-.057,.0,2.249,2.71,.049,p.graphite,.153,3)
            if side>0:
                # A maintenance grille faces the back lane, not a false door.
                for i in range(17):
                    a=rotate(q,.0,-.108,.916-i*.117,23.)
                    a.box(.0,.0,.0,1.849,.109,.037,p.steel)
                for x in (-1.016,1.016):
                    q.box(x,-.107,.0,.063,.051,2.307,edge)
            else:
                shades.commission(q,style,s,timber,edge)


def reveal(p,style):
    m,edge,timber,_=finishes(p,style)
    for x in CENTRES:
        # Outer service windows. Central openings retain their travelling
        # track but the two leaves are folded into the uprights.
        q=p.moved(x,.0)
        if abs(x)>4.:
            q.box(.0,.362,.398,1.742,.647,.785,timber,cut=.061)
            q.box(.0,.361,.827,1.74,.679,.084,edge,cut=.041)
            for j in range(8):
                q.box((j-3.5)*.177,.021,.403,.119,.061,.569,m,cut=.025)
            if style<=1:
                for j in range(4):
                    stock.vessel(q,(j-1.5)*.374,.36,.869,.247+.083*(j%2),.132,
                                 (m,p.sand,p.timber,p.wall)[j],j)
            else:
                fern(q,.0,.369,.832,style,p.sand,base=.869)
        else:
            for s in (-1.,1.):
                q.box(.849*s,.196,1.275,.053,.361,2.552,p.slate)
                q.box(.849*s,-.008,1.273,.029,.042,2.544,edge)
                q.box(.849*s,-.029,2.211,.031,.029,.362,p.lit)
                u=q.moved(.785*s,.196)
                for j in range(3):
                    u.box(.037*s,.062*j-.063,1.279,.027,.031,2.551,timber)
                q.beam((.831*s,.187,2.398),(.599*s,.187,2.636),.11,m)
            plate(q,.0,.219,2.584,1.736,.198,.296,m,.063)
            q.box(.0,.091,2.479,1.277,.048,.021,p.lit)
        # A physical front to the transom, the original door tracks and the
        # inside face of the vent. Keep the aperture to the shop well open.
        q.box(.0,.331,3.134,4.901,.079,1.34,p.slate)
        q.box(.0,.379,3.133,4.603,.037,1.096,timber)
        for j in range(5):
            q.box(.0,.419,2.784+j*.153,4.292,.057,.061,m)
        q.box(.0,.393,2.528,3.604,.033,.018,p.lit)
        if style==4:
            # The few addresses occupied by through-street geometry retain
            # a continuous roll shutter. No handle or open entrance cue.
            q.box(.0,-.066,1.287,4.951,.119,2.645,p.tire)
            for j in range(19):
                q.box(.0,-.146,.097+j*.136,4.834,.065,.126,p.slate)
                q.box(.0,-.179,.143+j*.136,4.811,.026,.018,p.trim)
            for s in (-1.,1.):
                q.box(2.348*s,-.198,1.292,.117,.047,2.424,edge)
            q.box(.0,-.179,.199,4.519,.044,.127,p.graphite)
    for x in (-5.8,.0,5.8):
        # The existing structural piers are wider than the adjacent cases.
        p.box(x,.443,1.721,.755,.226,3.413,timber)
        p.box(x,.556,1.867,.596,.093,2.969,m)
        p.box(x,.616,1.874,.127,.041,2.437,edge)
        p.box(x,.643,1.881,.034,.027,2.224,p.lit)


def collision(p,closed):
    """Keep mixed trades out of the collision hierarchy. These sweeps are
    common to all 16 back bars and display plinths. The base carries floor,
    pillars, vending and pavement details independently.
    """
    p.box(.0,1.79,3.953,22.62,3.22,.099,-1,True)
    p.box(.0,2.926,1.509,22.646,.964,3.058,-1,True)
    for x in CENTRES:
        if closed:
            p.box(x,-.093,1.596,4.952,.186,3.181,-1,True)
        if abs(x)>4.:
            p.box(x,.369,1.193,4.876,.675,2.386,-1,True)
        else:
            for s in (-1.,1.):
                p.box(x+1.642*s,.369,1.219,1.636,.675,2.438,-1,True)
            p.box(x,.224,2.679,4.842,.356,.398,-1,True)
        p.box(x,.247,3.368,4.804,.359,1.045,-1,True)


def run(p,style):
    pavement(p,style)
    m,edge,*_=finishes(p,style)
    shades.hood(p,style,m,edge)
    for side in (-1.,1.):
        shades.planter(p,style,side)
        if style!=4:
            shades.reveal(p.moved(side*2.9),m,edge,style)
    ends(p,style)
    floor(p,style)
    ceiling(p,style)
    reveal(p,style)
    collision(p,style==4)
