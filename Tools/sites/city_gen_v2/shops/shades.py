"""Portico furniture inspired by a maritime city under a changing sky.

The high fascia is an architectural weather screen, separate from the
pedestrian lettering. These castings have no animated parts or new lights.
"""
from __future__ import annotations

import math
from random import Random

from Tools.sites.city_gen_v2.homes.forms import rotate,plate
from .stock import globe
from .future import summit


def planter(q,style,hand):
    """Break up the original planter block with layered, folded leaves."""
    p=q.moved(hand*5.8,-2.85,.558)
    p.box(.0,.0,.016,1.498,1.119,.044,p.bronze,cut=.071,segments=3)
    p.box(.0,.0,.032,1.392,.997,.073,p.woodgrain,cut=.071)
    p.rim(.0,.0,.032,1.558,1.142,.049,.097,.092,p.steel,3)
    p.rim(.0,.0,.102,1.57,1.157,.032,.097,.024,p.brass,3)
    seed=Random(style*91+int(hand))
    tall=style in (0,3)
    for i in range(8):
        x=(i%4-1.5)*.303
        y=.153*(1 if i%2 else -1)*(1 if i<4 else -1)
        h=seed.uniform(.238,.557)+(.32 if tall and abs(x)<.303 else .0)
        p.drum(x,y,.091,.063,.059,.119,p.wood,7)
        for k in range(8):
            s=p.moved(x,y,.055,yaw=seed.random()*180.+k*112.)
            rise=h*(.31+k*.119)
            reach=seed.uniform(.124,.307)*(1.-.054*k)
            width=seed.uniform(.029,.071)
            pts=[
                (.0,.0,.0),(.414*reach,-width,.669*rise),(.46*reach,.0,.761*rise),
                (.393*reach,width,.694*rise),(reach,.0,rise)]
            a=p.leaf if k%3 else p.sage
            for tri in ((0,1,2),(0,2,3),(2,1,4),(2,4,3)):
                s.face(tuple(pts[j]for j in tri),a)
                s.face(tuple(pts[j]for j in tri[::-1]),p.sage)
        if (i+style)%3==0:
            p.drum(x,y,h*.622,.008,.008,h*1.234,p.sage,6)
            globe(p.moved(x,y),.047,h*1.23,p.orange if style%2 else p.wine,7)


def solar(p,m,edge):
    """Sloped heat collectors, daylight fins and two rising ribbons."""
    for side in (-1.,1.):
        for j in range(19):
            d=.594+j*.572
            x=side*d
            h=.81+(.5+.5*math.cos(d*.834))*.61
            y=-.96-.14*math.sin(.72*d)
            angle=20.*math.sin(1.18*d)
            q=p.moved(x,y,.084,yaw=side*angle)
            q.box(.0,.0,.0,.442,.221,h,p.cobalt,cut=.091,segments=2)
            q.box(.0,-.117,.0,.381,.063,h-.11,p.slate,cut=.031)
            q.box(-.139,-.154,.0,.038,.014,h-.197,edge)
            q.box(.082,-.155,.0,.116,.018,h-.171,m)
        for sign in (-1.,1.):
            u=None
            for j in range(25):
                d=.236+j*.438
                point=(side*d,-1.214,sign*(.621+.173*math.cos(d*.834))+.071)
                if u:
                    p.beam(u,point,.119,p.hull,depth=.194)
                u=point
        p.beam((side*10.74,-1.21,.633),(side*10.74,-1.21,-.496),.174,p.hull,depth=.204)


def tides(p,m,edge):
    """Section of a curved rain collector. The rake of the vanes follows the arc."""
    for n in range(35):
        x=(n-17)*.611
        a=math.sin(x*.464)
        q=p.moved(x,-.928)
        q.beam((-.312*a,.0,-.612),(.312*a,.0,.619),.201,p.bronze,depth=.307)
        q.beam((-.312*a,-.176,-.572),(.312*a,-.176,.572),.031,edge,depth=.052)
    for side in (-1.,1.):
        prev=None
        for j in range(45):
            x=(j-22)*.493
            cur=(x,-1.231+.13*math.cos(x*.62),side*.358+.343*math.sin(x*.464))
            if prev:
                p.beam(prev,cur,.117,m,depth=.226)
            prev=cur
    for x in (-8.533,-3.424,3.325,8.439):
        q=p.elevation(x,-1.292,.077)
        q.drum(.0,.0,.051,.317,.317,.087,p.wood,23)
        q.ring(.0,.0,.108,.311,.311,.061,.071,edge,24)
        q.drum(.0,.0,.118,.193,.193,.052,p.hull,21)
        q.drum(.055*math.copysign(1.,x),.0,.163,.122,.122,.041,p.darkport,18)


def intake(q,edge,r=.677):
    """Staggered turbine blades with an offset luminous hub and two rims."""
    q.drum(.0,.0,.0,r,r,.193,q.darkport,24)
    for j in range(11):
        p=q.moved(yaw=360.*j/11.)
        p.beam((.0,.144,.134),(.171,.554,.118),.137,q.steel,depth=.036)
    q.ring(.0,.0,.1,r,r,.068,.192,q.armour,28)
    q.ring(.0,.0,.173,r-.061,r-.061,.027,.074,edge,28)
    q.drum(.0,.0,.149,.195,.195,.144,q.graphite,16)
    q.drum(.0,.0,.222,.098,.098,.054,q.brass,12)
    q.ring(.0,.0,.233,.155,.155,.019,.023,q.lit,16)


def ducts(p,m,edge):
    for j in range(8):
        z=(j-3.5)*.167
        p.beam((-10.81,-.886,z),(10.81,-.886,z),.136,
               p.bronze if j in (1,4) else p.slate,n=9)
    for j in range(11):
        x=(j-5)*1.933
        p.box(x,-.91,.0,.157,.259,1.492,p.trim,cut=.044)
    for s in (-1.,1.):
        intake(p.elevation(2.209*s,-1.122,.0),edge)
        for j in range(5):
            x=s*(6.823+.765*j)
            p.beam((x-.352*s,-1.111,-.675),(x+.351*s,-1.111,.695),.412,p.slate,depth=.331)
            p.beam((x-.291*s,-1.357,-.583),(x+.309*s,-1.357,.611),.106,
                   p.orange if j%2 else p.hull,depth=.089)


def orchard(p,m,edge):
    for i in range(22):
        x=(i-10.5)*.967
        q=p.moved(x,-.786)
        for side in (-1.,1.):
            q.beam((.0,.0,-.628),(.416*side,-.099,.0),.101,p.hull,depth=.163)
            q.beam((.0,.0,.642),(.416*side,-.099,.0),.101,edge,depth=.163)
        q.beam((.0,.0,-.755),(.0,.0,.763),.074,p.timber)
        q.beam((-.338,-.147,-.21),(.343,-.147,.21),.066,m)
        if i%3:
            q.elevation(.0,-.296,.0).drum(.0,.0,.0,.127,.127,.081,
                                          p.brass if i%2 else p.cobalt,14)
    for side in (-1.,1.):
        for k in range(3):
            x=side*(6.738+k*1.647)
            q=p.elevation(x,-1.019,.441)
            q.box(.0,.0,.0,1.481,.429,.159,p.wood,cut=.163,segments=3)
            for i in range(7):
                q.box((i-3)*.171,.0,.091,.057,.28,.106,edge,cut=.022)


def hood(q,style,m,edge):
    p=q.moved(z=5.271)
    p.box(.0,-.428,.0,22.47,.267,1.514,p.graphite,cut=.127)
    for side in (-1.,1.):
        p.box(.0,-.627,side*.714,22.502,.547,.149,m,cut=.051)
        p.box(.0,-.912,side*.738,22.442,.037,.093,edge)
        p.box(side*11.133,-.703,.0,.211,.635,1.552,p.slate,cut=.071)
        p.box(side*11.066,-.999,.0,.171,.16,1.392,p.bronze,cut=.063)
        for z in (-.328,.342):
            p.box(side*5.8,-.841,z,.176,.651,.13,p.steel)
    for j in range(8):
        u=(j-3.5)*2.724
        p.box(u,-.701,.0,.109,.411,1.566,p.trim)
        p.box(u,-.733,.653,.671,.491,.145,p.slate,cut=.059)
    (solar,tides,ducts,orchard,ducts)[style](p,m,edge)
    # Eclipse at the central crossing. An armillary index on a pivot between
    # the old piers keeps the portico legible without a second product banner.
    p.box(.0,-.939,.013,1.327,1.062,1.127,p.graphite,cut=.101)
    dial=p.elevation(.0,-1.514,.082)
    dial.drum(.0,.0,.0,.87,.87,.153,p.darkport,36)
    dial.ring(.0,.0,.043,.866,.866,.073,.144,edge,36)
    dial.ring(.0,.0,.069,.794,.794,.034,.097,p.hull,36)
    summit(dial,style)


def reveal(q,m,edge,style):
    """A raised weather seal and articulated frame at a central entrance."""
    for side in (-1.,1.):
        for z in (.296,1.813):
            x=side*.894
            q.box(x,-.058,z,.153,.139,.38,pigment(style,q),cut=.051,segments=2)
            q.box(x,-.134,z,.083,.028,.19,edge,cut=.013)
            q.box(x,-.151,z,.044,.012,.097,pigment(style,q))
        q.beam((side*.904,-.073,2.293),(side*.602,-.073,2.588),.136,m,depth=.176)
        q.beam((side*.909,-.127,2.171),(side*.437,-.127,2.635),.027,edge)
        q.box(side*.893,-.043,1.054,.076,.103,1.242,pigment(style,q),cut=.024)
        q.box(side*.893,-.103,1.048,.039,.021,1.227,edge)
        for k in range(7):
            u=side*(.483+.039*k)
            q.box(u,-.054,2.588,.017,.078,.108,edge)
    q.box(.0,.018,2.621,.929,.314,.129,m,cut=.046)
    q.box(.0,-.149,2.618,.644,.027,.021,q.lit)
    q.box(.0,.008,2.476,1.031,.152,.031,pigment(style,q))


def pigment(style,q):
    return (q.graphite,q.wood,q.slate,q.bronze,q.tire)[style]



def commission(q,style,side,timber,edge):
    """A relief on each end wall. These can be seen along the aisle from a doorway."""
    a=q.elevation(.0,-.101,.0)
    key=(style%4)*2+int(side>0)
    if key in (0,3):
        # Orbit charts. Phase and tilt differ between the exchange and the court.
        globe(q.moved(.0,-.153),.212,.0,q.blue if key==0 else q.bronze)
        for j in range(3):
            r=a.moved(yaw=(-27.,39.,98.)[j]+key*13.)
            r.ring(.0,.0,.074+j*.047,.944,.332+.116*j,.027,.03,
                   q.silver if j==1 else edge,26)
            x=.944*math.cos(1.5*j+.6)
            y=(.332+.116*j)*math.sin(1.5*j+.6)
            r.drum(x,y,.119+j*.048,.099,.099,.134,q.lit if j==1 else q.brass,14)
    elif key in (1,6):
        # A narrow stepped relief. The city's skyline and an eclipse above it.
        a.drum(-.326,.479,.066,.363,.363,.104,q.hull,24)
        a.drum(-.221,.536,.147,.257,.257,.112,timber,23)
        for n in range(13):
            x=(n-6)*.141
            h=.304+.253*math.sin(x*8.+key)+.089*(n%4)
            a.box(x,-.74+h*.5,.119,.108,h,.21,edge if n%3 else q.steel)
            a.box(x,-.74+h,.226,.089,.029,.022,q.lit)
        a.box(.0,-.798,.113,1.916,.076,.239,q.slate)
        for n in range(5):
            a.box(.168,-.88-.049*n,.133,1.361-.13*n,.019,.177,q.steel)
    elif key in (2,7):
        # A porthole garden in a half-depth planter.
        a.drum(.0,.0,.0,.851,.851,.068,timber,26)
        a.ring(.0,.0,.084,.849,.849,.108,.181,edge,28)
        a.ring(.0,.0,.173,.786,.786,.012,.037,q.lit,26)
        for n in range(9):
            p=a.moved(yaw=40.*n+6.*key)
            p.box(.0,.395,.133,.143,.59,.084,q.leaf if n%2 else q.sage,cut=.069,segments=4)
        a.drum(.0,.0,.153,.162,.162,.161,q.hull,16)
    else:
        intake(a,edge)
        for s in (-1.,1.):
            q.box(.827*s,-.106,.0,.093,.081,2.154,q.bronze)
            for i in range(5):
                q.box(.821*s,-.14,.681-i*.339,.176,.067,.176,edge,cut=.021)
    q.box(.0,-.123,-1.161,1.415,.077,.026,q.lit)
