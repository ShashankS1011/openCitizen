"""A study in three tools. Hand-bound publications, survey optics and paper presses.

Use the poses and actual light posts of streets.shelves.study. The
existing linen page and its line marks end at .833 m. The new leaves
turn over the binding and carry the line drawings in relief.
"""
from __future__ import annotations

import math

from .forms import bezier,face,legend,line,mono,roll,route,stripe,sweep,washer

DESKS=((-7.709,2.268,1.23,-90.),(-6.154,8.469,1.23,.0),(-5.165,8.907,5.21,.0))
EDITION=(14,15,3,7,22,12)
LENSES=((0,-1.),(0,1.),(1,1.),(2,-1.))


def paper(m):
    # One curved gathering, not a stack of slab boxes. Flat drawing
    # surface between gutter and fore edge. Each end has folded ends.
    sections=((.001,.036),(.012,.042),(.026,.051),(.039,.054),
              (.202,.054),(.217,.053),(.232,.049),(.243,.043))
    m.loft([[(x,y,z)for y,z in ((-.135,.028),(.135,.028),(.137,h),(-.137,h))]
            for x,h in sections],m.linen)
    # Raised leaf with an actual turned-under lip and a shaded fore
    # edge. The second and third gilded lines come down to its ends.
    m.loft([[(x,y,z)for y,z in ((-.137,h-.0014),(.137,h-.0014),(.139,h+.001),(-.139,h+.001))]
            for x,h in sections],m.wall)
    for y in (-.136,.136):
        for z in (.036,.041):
            m.box(.127,y,z,.197,.0018,.0018,m.hide)
    for h in (.035,.039):
        m.box(.243,.0,h,.0015,.263,.0019,m.timber)
    # A formed corner cap binds the red covers beneath the paper.
    for s in (-1.,1.):
        m.box(.252,.13*s,.019,.027,.047,.019,m.brass,cut=.007,segments=1)
        m.box(.23,.15*s,.018,.057,.011,.018,m.brass)
    face(m,.041,.0,.056,.002,.249,m.timber)
    face(m,.199,.0,.056,.002,.249,m.timber)
    for s in (-1.,1.):
        face(m,.12,.124*s,.056,.16,.002,m.timber)


def frontispiece(m,number):
    # Section of the launch, a channel bridge, or an observatory,
    # reflecting which folio is open. The drawing is real geometry.
    q=m.moved(.12,.0,.057)
    route(q,.0,.078,.0,number,.102,.049,m.cobalt)
    if number in (14,7,22):
        q.drum(.023,-.022,.0003,.036,.036,.0013,m.brass,n=18)
        stripe(q,[(-.065,-.035,.0017),(.014,-.035,.0017),(.046,-.032,.0017),
                  (.066,-.023,.0017)],.009,m.cobalt)
        face(q,-.009,-.022,.0014,.079,.019,m.cobalt,.004)
        face(q,-.004,-.011,.0018,.093,.004,m.cobalt)
        face(q,-.017,-.006,.0021,.028,.011,m.cobalt)
        for i in range(4):
            face(q,-.037+i*.016,-.022,.0024,.01,.008,m.linen)
    elif number in (15,12):
        for s in (-1.,1.):
            face(q,s*.04,-.021,.0,.007,.075,m.indigo)
            for k in range(3):
                stripe(q,[(s*.04,.007-k*.006,.0004),(s*(.006+k*.011),-.028,.0004)],.002,m.cobalt)
        face(q,.0,-.028,.0007,.136,.005,m.bronze)
    else:
        mono(q,.0,-.023,.0,.041,m.cobalt)
    for k in range(3):
        stripe(q,[((i-7)*.009,-.069-k*.012+.006*math.sin(.7*i),.0004)for i in range(15)],.004,
               m.fabric if k==1 else m.cobalt)


def map_leaf(m,number):
    q=m.moved(-.12,.0,.057)
    face(q,.0,.0,.0,.149,.235,m.cobalt)
    for i in range(4):
        dy=-.093+i*.019
        stripe(q,[(j*.012-.066,math.sin(j*.61+number)*.009+dy,.0007)
                  for j in range(12)],.0026,m.brass)
    route_points=bezier((-.059,-.053,.0012),(.123,.003,.0012),(-.092,.101,.0012),(.069,.09,.0012),15)
    stripe(q,route_points,.003,m.linen)
    for i in (0,3,6,10,14):
        x,y,_=route_points[i]
        q.drum(x,y,.0017,.0065,.0065,.0013,m.linen,n=8)
    sweep(q,-.038,.08,.0014,.021,.003,.0,360.,m.brass,16)
    face(q,-.038,.08,.0015,.0025,.058,m.linen)
    face(q,-.038,.08,.0015,.047,.0025,m.linen)


def volume(m,number):
    for s in (-1.,1.):
        paper(m.moved(side=s))
    # Bookmark tail drapes over the spine without marking the table.
    m.box(.0,.013,.028,.011,.32,.009,m.wine)
    m.box(.0,-.145,.022,.017,.027,.01,m.brass,cut=.004)
    frontispiece(m,number)
    map_leaf(m,number)


def glass(m,edition):
    """A swung-out double bezel and integral chart reticle. Local +Z faces the reader."""
    for r,t,z,h,slot in ((.15,.024,.0,.032,m.bronze),(.156,.017,.012,.012,m.brass),
                         (.138,.008,.013,.008,m.hull),(.152,.007,-.019,.012,m.graphite)):
        m.ring(.0,.0,z,r,r,t,h,slot,segments=40)
    face(m,.0,.0,.006,.265,.265,m.glass,.132,10)
    # Sparse reticle. The transparent lens still shows the open page
    # underneath. No painted reflection or visual effect in the camera.
    for i in range(20):
        q=m.moved(yaw=i*18.)
        q.box(.143,.0,.019,.012 if i%5 else .021,.003,.003,
              m.hull if i%5 else m.graphite)
    for a in (9.,99.,189.,279.):
        sweep(m,.0,.0,.008,.109,.0027,a,72.,m.cyan,12)
    path=bezier((-.065,-.069,.009),(.136,.012,.009),(-.127,.071,.009),(.072,.072,.009),19)
    stripe(m,path,.0041,m.cyan)
    for i in (0,6,10,15,19):
        x,y,_=path[i]
        m.drum(x,y,.010,.0083,.0083,.0018,m.white,n=8)
    # Illumination is conducted through the lower shoe.
    q=m.moved(.0,-.144,.0)
    q.box(.0,.0,.013,.097,.046,.034,m.graphite,cut=.01)
    q.box(.0,.0,.031,.079,.035,.004,m.brass,cut=.009)
    route(q,.0,.0,.034,edition,.053,.023,m.graphite)
    q.box(.0,.024,.0,.071,.006,.018,m.cyan)


def optic(m,edition):
    """The reading machine is bolted to the study lamp. All dims from book centre."""
    x,y,z=-.101,-.016,.201
    tip=roll(m,x,y,z,angle=51.)
    glass(tip,edition)
    # A long bronze swing arm behind the lens, two steel hinge pins,
    # spin knob and a return bow through the lamp post clamp.
    m.drum(.0,.283,.219,.031,.031,.072,m.bronze,n=14)
    m.drum(.0,.283,.255,.037,.037,.012,m.brass,n=14)
    arm=[(.0,.283,.218),(-.244,.241,.219),(-.27,.142,.219),(-.27,-.016,.201)]
    line(m,arm,.021,m.bronze,depth=.036)
    m.drum(-.244,.241,.219,.025,.025,.061,m.brass,n=12)
    m.drum(-.244,.241,.25,.015,.015,.017,m.graphite,n=8)
    m.box(-.255,.189,.244,.038,.14,.016,m.bronze,cut=.014)
    m.box(-.246,.19,.253,.008,.07,.004,m.warm)
    m.beam((-.126,.259,.233),(-.268,.075,.23),.012,m.brass,n=6)
    m.beam((-.254,.024,.212),(-.278,.024,.212),.042,m.brass,n=10)
    key=m.section(-.273,y,z)
    key.drum(.0,.0,.0,.031,.031,.061,m.graphite,n=16)
    key.drum(.0,.0,.003,.032,.032,.029,m.brass,n=14)
    key.drum(.0,.0,-.036,.027,.027,.034,m.bronze,n=12)
    key.drum(.0,.0,-.054,.016,.016,.011,m.hull,n=8)
    m.beam((-.249,y,z),(-.237,y,z),.021,m.brass,n=10)
    for u in (-1.,1.):
        tip.box(.141*u,.0,.006,.023,.041,.036,m.graphite,cut=.008)
        washer(tip,.14*u,.0,.029,.011)


def shade(m,edition):
    # The old green lamp and its warm source are retained. End faces
    # hinge from the base of its actual shade. A stamped sun at each end
    # restores the silhouette from the sideways gallery chairs.
    m.drum(.0,.0,.813,.069,.069,.034,m.bronze,n=16)
    m.drum(.0,.0,.834,.041,.041,.022,m.brass,n=12)
    m.drum(.0,.0,1.166,.029,.029,.061,m.bronze,n=12)
    for s in (-1.,1.):
        q=m.moved(side=s)
        m.box(.0,s*.072,1.215,.412,.014,.013,m.brass)
        q.box(.238,.0,1.247,.036,.174,.124,m.bronze,cut=.012)
        q.box(.238,.0,1.311,.032,.14,.012,m.brass,cut=.004)
        k=q.section(.263,.0,1.247)
        k.drum(.0,.0,.0,.055,.055,.033,m.brass,n=16)
        k.drum(.0,.0,.019,.044,.044,.008,m.cobalt,n=16)
        mono(k,.0,.0,.024,.035,m.hull)
        q.box(.224,.0,1.168,.021,.14,.037,m.brass)
        for j in range(3):
            q.box(.238,-.089,1.225+j*.022,.022,.007,.009,m.brass)
    # A return bail above the shade ties its two rings to the index.
    for s in (-1.,1.):
        m.beam((s*.226,.0,1.307),(s*.169,.0,1.363),.012,m.brass,n=6)
        m.box(s*.114,.0,1.362,.118,.013,.013,m.brass)
    q=m.elevation(.0,.0,1.364)
    q.box(.0,.0,.0,.129,.067,.034,m.bronze,cut=.017,segments=2)
    q.box(.0,.0,.017,.119,.059,.011,m.cobalt,cut=.014)
    route(q,.0,.0,.024,edition,.096,.042,m.hull)


def build(m):
    for j,(x,y,z,a) in enumerate(DESKS):
        q=m.moved(x,y,z,a)
        for s in (-1.,1.):
            edition=EDITION[j*2+int(s>0)]
            p=q.moved(s*1.148)
            for d in (-1.,1.):
                v=p.moved(.0,d*.283,.799,yaw=.0 if d<0 else 180.)
                volume(v,edition if d<0 else EDITION[(j+int(s>0)+2)%len(EDITION)])
                if d<0 and (j,s) in LENSES:
                    optic(v,edition)
            shade(p,edition)
        for s in (-1.,1.):
            w=q.moved(.0,s*.159,.889,yaw=.0 if s<0 else 180.).elevation()
            w.box(.0,.0,.0,1.017,.143,.029,m.bronze,cut=.044)
            w.box(.0,.0,.016,.985,.123,.015,m.cobalt,cut=.032)
            legend(w,("LANDINGS","RIVER ATLAS","THE CITY")[j],.0,.0,.025,.74,.073,m.linen)
            for k in (-1.,1.):
                washer(w,k*.435,.0,.027,.017)
