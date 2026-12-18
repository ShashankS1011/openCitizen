"""Four independently placed daylight ends with seats at measured interaction pads."""
from __future__ import annotations

import math

from Tools.sites.city_gen_v2.guesthouse import objects as obj,textiles

from . import forms as f
from .layout import FLOOR


def writing(p):
    # Layered correspondence and an open orbital reader on a walnut cantilever.
    q=p.moved(1.631,5.964)
    q.box(.0,.0,.798,2.979,.693,.101,p.wood,True,cut=.129,segments=3)
    for s in (-1.,1.):
        q.box(1.21*s,.0,.401,.218,.576,.802,p.timber,True,cut=.069)
        q.box(1.21*s,.0,.064,.237,.581,.092,p.brass,cut=.055)
    q.box(.0,-.019,.746,2.856,.641,.018,p.brass,cut=.101)
    obj.reading(q,-.263,-.102,.856,-6.,p.indigo)
    obj.stack(q,-1.029,.031,.852,47,4)
    obj.cup(q,1.113,-.142,.852,12.)
    q.drum(.41,.097,.883,.189,.131,.062,p.graphite,12)
    q.box(.41,.116,1.061,.039,.039,.347,p.bronze)
    u=f.rotate(q,.416,.039,1.302,-9.)
    f.plate(u,.0,.0,.0,.892,.547,.059,p.bronze,.061)
    f.plate(u,.0,-.037,.0,.846,.484,.041,p.darkport,.029)
    h=u.elevation(y=-.064)
    for r in (.079,.137,.174):
        h.ring(-.174,.0,.0,r,r,.006,.006,p.steel,24)
    for i in range(6):
        h.box(.181,.118-i*.047,.005,.317-(i%3)*.043,.017,.013,p.lit if i<2 else p.hull)
    h.drum(-.19,.125,.006,.029,.029,.009,p.cyan,11)
    h.drum(-.251,-.094,.006,.024,.024,.009,p.orange,11)
    # Tall hinged returns and an articulated brass reading shade.
    obj.archive(p.moved(3.427,4.141,yaw=-90.),.0,.0,.0,2.03,43,count=4)
    f.lamp(p,1.981,5.61,.449,1.73)


def meal(p):
    q=p.moved(2.561,5.637)
    q.drum(.0,.0,.079,.398,.406,.133,p.wood,19,True)
    q.taper(.0,.0,.079,.28,.364,.112,((.0,.0),(.37,.048),(.62,.0)),p.bronze,True,4)
    q.drum(.0,.0,.735,.703,.562,.101,p.stone,24,True)
    q.ring(.0,.0,.775,.707,.565,.019,.026,p.wood,24)
    obj.place_setting(q,-.201,-.079,.787,-27.,2)
    obj.cup(q,.33,.107,.789,42.,full=False)
    # Radiant brass arcs echo the floating table.
    f.cove(q,.0,.0,1.147,.432,p.brass)
    q=p.moved(3.48,3.834,yaw=-90.)
    q.box(.0,.0,.431,1.396,.366,.853,p.timber,True,cut=.05)
    q.box(.0,.0,.878,1.464,.412,.066,p.wood,True,cut=.05)
    f.plate(q,.0,-.191,.456,1.244,.662,.046,p.wine,.036)
    for s in (-1.,1.):
        q.box(s*.051,-.219,.479,.04,.058,.277,p.brass)
    for i in range(5):
        z=.987+.062*i
        q.box(.27,.0,z,.429,.283,.066,p.linen if i%2 else p.hide,cut=.059,segments=3)
    f.fern(q,-.362,.0,.633,37.,p.blue,.916)
    obj.painting(q,.0,.143,1.984,1.41,.948,53)
    p.box(.762,6.013,.367,.889,.39,.714,p.timber,True,cut=.043)
    p.box(.762,6.013,.73,.931,.436,.079,p.stone,True,cut=.044)
    f.fern(p,.761,6.021,.743,13.,p.hull,.772)


def moss(p):
    """A seed steward's working ledge with stacked vegetative grafts."""
    p.box(1.685,5.979,.344,3.247,.603,.688,p.timber,True,cut=.108,segments=2)
    p.box(1.685,5.979,.704,3.314,.621,.06,p.slate,True,cut=.079)
    for i in range(6):
        x=.322+i*.539
        f.plate(p,x,5.671,.376,.471,.427,.059,p.sage)
        p.box(x,5.623,.379,.201,.076,.044,p.brass)
        f.fern(p,x,5.967,.58+.177*math.cos(11.*i),i*37.,p.wall if i%2 else p.sand,.734)
    # Suspended grow hoops and hose returns.
    q=p.moved(3.412,4.268,yaw=-90)
    q.box(.0,.017,1.327,1.728,.318,2.621,p.wood,True,cut=.118)
    q.box(.0,-.109,1.353,1.579,.091,2.361,p.graphite,cut=.043)
    for j in range(3):
        a=q.moved(y=-.193,z=.652+.687*j)
        a.box(.0,.0,-.289,1.606,.207,.106,p.bronze,cut=.023)
        a.box(.0,-.092,.281,1.578,.111,.051,p.white)
        for i in range(6):
            x=(i-2.5)*.241
            a.elevation(x,.0,.041).ring(.0,.0,.0,.079,.174,.021,.03,p.steel,12)
            a.box(x,.0,-.122,.13,.142,.253,(p.sage,p.leaf,p.adobe)[(i+j)%3],cut=.039)
            a.box(x,-.076,-.124,.072,.019,.041,p.linen)
    f.cove(p,2.467,4.18,.683,.321,p.sage)


def radio(p):
    """Recorder's cabinet, with layered drivers, jack panel and an exposed reel pair."""
    q=p.moved(1.707,5.96)
    q.box(.0,.0,.447,2.931,.523,.872,p.wood,True,cut=.063)
    q.box(.0,.0,.872,3.008,.591,.063,p.brass,True,cut=.069)
    for i in (-1,1):
        s=q.elevation(i*1.217,-.283,.473)
        s.box(.0,.0,.0,.393,.637,.071,p.black,cut=.076,segments=3)
        for j in (-1,1):
            s.ring(.0,.149*j,.053,.136,.136,.021,.054,p.steel,14)
            s.drum(.0,.149*j,.073,.063,.063,.039,p.trim,12)
    for i in range(11):
        x=(i-5)*.147
        q.box(x,-.267,.414,.024,.061,.461,p.timber)
        q.box(x,-.281,.746,.047,.039,.061,p.lit if i in (1,2,4) else p.steel)
    r=q.elevation(.39,-.037,1.187)
    r.box(.0,.0,.0,.942,.601,.163,p.slate,cut=.041)
    for k in (-1.,1.):
        r.drum(k*.226,.037,.081,.187,.187,.063,p.graphite,23)
        r.ring(k*.226,.037,.139,.189,.189,.032,.054,p.steel,23)
        for i in range(6):
            t=i*math.pi/3.+.41*k
            r.beam((k*.226,.037,.151),(k*.226+.174*math.cos(t),.037+.174*math.sin(t),.151),
                   .031,p.bronze,depth=.019)
        r.drum(k*.226,.037,.15,.067,.067,.059,p.brass,12)
    r.box(.0,-.194,.133,.731,.026,.021,p.linen)
    obj.stack(q,-.738,.0,.905,77)
    obj.archive(p.moved(3.46,4.042,yaw=-90.),.0,.0,.0,1.733,112,count=5,books=False)
    f.lamp(p,1.691,4.728,.236,2.136,p.white)


def build(p,kind,hand):
    q=p.moved(z=FLOOR,side=hand)
    (writing,meal,moss,radio)[kind](q)
    # The folded drape passes the edge of the multi-pane window, leaving
    # a clear sight line from the doorway and the chair across to the city.
    q.box(.0,6.071,3.129,5.783,.101,.119,p.wood)
    accent=(p.indigo,p.linen,p.fabric,p.wine)[kind]
    textiles.drop(q,2.356,6.082,.482,1.296,3.115,accent,.604,.3+kind)
    textiles.drop(q,-2.776,6.115,.511,1.392,3.115,p.linen,.686,.66*kind)
