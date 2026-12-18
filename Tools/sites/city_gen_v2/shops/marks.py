"""Sign painters' marks, interior stall headers and double-faced blade signs."""

from __future__ import annotations

import math

from Tools.sites.city_gen_v2.homes.forms import mark,plate
from .layout import SHOPS

# Recess colour, edge foil, tiny pilot lights. Luminous elements are limited
# to slender lines, glyph strokes and the occasional glass in a light fitting.
COLOURS=(
    ("cobalt","silver","cyan"), ("wine","brass","lit"),
    ("timber","wall","lit"), ("fabric","brass","lit"),
    ("darkport","brass","cyan"), ("wood","brass","lit"),
    ("bronze","wall","lit"), ("fabric","timber","lit"),
    ("wine","brass","lit"), ("slate","orange","amber"),
    ("cobalt","linen","lit"), ("darkport","bronze","lit"),
    ("red","wall","lit"), ("wood","brass","lit"),
    ("slate","steel","cyan"), ("fabric","wall","lit"),
)


def accents(p,role):
    return tuple(getattr(p,key) for key in COLOURS[role])


def seal(p,role,x,y,z,size,foil,tone):
    """A scalable, small trade emblem on a -Y face. Positive Z is up."""
    q=p.elevation(x,y,z)
    r=size*.5

    def stroke(a,b,w=.09,m=foil,h=.007):
        q.beam((a[0]*r,a[1]*r,h),(b[0]*r,b[1]*r,h),r*w,m,depth=.009)

    def arc(u,v,d,m=foil,h=.006,w=.091,n=24):
        q.ring(u*r,v*r,h,r*d,r*d,w*r,.009,m,n)

    def dot(u,v,d,m=tone,h=.012):
        q.drum(u*r,v*r,h,d*r,d*r,.011,m,14)

    if role==0: # binocular
        arc(-.39,.0,.4)
        arc(.39,.0,.4)
        dot(-.39,.0,.154)
        dot(.39,.0,.154)
        stroke((-.4,.655),(.4,.655),.095,tone)
    elif role==1:
        for j in range(7):
            u=(j-3)*.24
            v=(.33,.52,.239,.829,.693,.271,.476)[j]
            stroke((u,-v),(u,v),.106,tone if j==3 else foil)
    elif role==2:
        for j in range(3):
            x=-.398+.388*j
            stroke((x-.12,-.48),(x+.09,.554),.151,tone if j==0 else foil)
        stroke((-.707,-.738),(.699,-.738))
    elif role==3:
        for side in (-1.,1.):
            a=(.0,-.79)
            for b in ((side*.49,-.296),(side*.44,.259),(.0,.903)):
                stroke(a,b,.106)
                a=b
        stroke((.0,-.8),(.0,.384),.105,tone,.019)
    elif role==4:
        q.ring(.0,.0,.006,r*.882,r*.42,r*.091,.01,foil,21)
        dot(.0,.0,.236)
        dot(.622,.239,.14,foil,.018)
    elif role==5:
        arc(.0,.0,.829)
        stroke((.0,.0),(.0,.538),.113,tone)
        stroke((.0,.0),(.433,-.235),.132,tone)
        dot(.0,.0,.123,foil,.02)
    elif role==6:
        for j in range(3):
            v=j*.434-.442
            d=(.412,.771,.524)[j]
            stroke((-d,v),(d,v),.189,tone if j==1 else foil)
    elif role==7:
        arc(.49,-.19,.263,foil,.0)
        q.box(-.1*r,-.231*r,.011,1.043*r,.767*r,.014,foil,cut=.132*r,segments=3)
        stroke((-.224,.432),(-.102,.843),.103,tone)
        stroke((.166,.432),(.283,.843),.103,tone)
    elif role==8:
        for j in (-1.,1.):
            stroke((.0,-.536),(j*.746,-.391),.169)
            stroke((.0,.0),(j*.746,.147),.17,tone)
            stroke((.0,.541),(j*.746,.675),.166)
    elif role==9:
        for side in (-1.,1.):
            for dx in (.58,.892):
                stroke((side*(dx-.217),-.48),(side*dx,.0),.094)
                stroke((side*dx,.0),(side*(dx-.217),.48),.094)
        dot(.0,.0,.162)
    elif role==10:
        for j in (-1.,0.,1.):
            stroke((j*.414,-.76),(j*.414,.76))
            stroke((-.738,j*.401),(.738,j*.401),.109,tone,.022)
    elif role==11:
        q.loft([[(-a*r,b*r,h),(a*r,b*r,h),(.42*r,.627*r,h),(-.42*r,.627*r,h)]
                for a,b,h in ((.697,-.181,.0),(.697,-.181,.014))],foil)
        dot(.0,-.466,.168)
    elif role==12:
        for side in (-1.,1.):
            stroke((.0,-.808),(side*.664,.0),.121)
            stroke((side*.664,.0),(.0,.81),.119)
        dot(.0,.0,.216)
    elif role==13:
        stroke((-.552,-.259),(-.552,.723),.136)
        stroke((.552,-.259),(.552,.723),.136)
        stroke((-.608,-.203),(.0,-.541),.135)
        stroke((.608,-.203),(.0,-.541),.135)
        stroke((.0,-.823),(.0,.765),.114,tone,.017)
    elif role==14:
        arc(.0,.0,.211,foil)
        for n in range(8):
            t=n*math.pi*.25
            c,s=math.cos(t), math.sin(t)
            stroke((c*.414,s*.414),(c*.802,s*.802),.092,tone if n%2 else foil)
    else:
        for side in (-1.,1.):
            stroke((side*.399,.0),(side*.79,.284),.134)
            stroke((side*.399,.0),(side*.79,-.282),.134)
        dot(.0,.0,.364)


def blade(p,role):
    """Fit around both original 1.75 m blade surfaces, suspended above the canopy."""
    m,edge,light=accents(p,role)
    for side in (-1.,1.):
        q=p.moved(.142*side,yaw=90.*side)
        plate(q,.0,-.009,.0,1.824,.963,.061,m,.061,3)
        plate(q,.0,-.046,.0,1.722,.877,.024,p.darkport,.071,3)
        seal(q,role,.0,-.069,.0,.824,light,edge)
        for s in (-1.,1.):
            q.box(s*.621,-.062,.0,.24,.028,.028,edge)
            q.box(s*.798,-.062,.0,.041,.023,.543,edge)


def crown(p,role):
    """The trade at the door lintel and the maker’s mark on the rear bench."""
    m,edge,light=accents(p,role)
    _,title,trade,legend=SHOPS[role]
    # The existing stringer behind the canopy hides this at long range.
    # Set the lower mark across the open well for a pedestrian.
    if role in (1,3,5,11,13):
        plate(p,.0,-.003,3.011,4.565,.639,.192,m,.301,5)
        plate(p,.0,-.104,3.011,4.421,.535,.022,p.darkport,.245,4)
        mark(p,trade,.0,-.124,3.015,2.466,.238,light)
        for side in (-1.,1.):
            x=side*1.76
            p.elevation(x,-.119,3.011).ring(.0,.0,.009,.121,.121,.028,.028,edge,18)
            p.elevation(x,-.119,3.011).drum(.0,.0,.012,.052,.052,.032,light,14)
    elif role in (0,4,9,12,14):
        plate(p,.0,-.049,3.018,4.614,.62,.102,p.graphite,.081)
        plate(p,-.983,-.101,3.018,2.365,.488,.026,m,.076)
        mark(p,trade,-.978,-.118,3.018,2.059,.251,light)
        seal(p,role,1.846,-.125,3.018,.501,light,edge)
        for j in range(3):
            p.box(.93,-.127,2.925+j*.094,1.104,.018,.019,edge)
    else:
        plate(p,.0,-.027,3.018,4.605,.65,.139,m,.075,4)
        mark(p,trade,.0,-.11,3.015,2.582,.242,light)
        for s in (-1.,1.):
            p.box(s*1.742,-.113,3.014,.733,.022,.016,edge)
            p.box(.0,-.114,3.015+s*.247,4.213,.019,.017,edge)
    p.box(.0,2.978,3.341,4.847,.302,.595,p.graphite,cut=.086)
    mark(p,title,.0,2.818,3.425,3.608,.256,p.lit)
    mark(p,legend,.0,2.816,3.159,2.699,.107,edge)
    for s in (-1.,1.):
        p.box(s*2.229,2.814,3.372,.087,.034,.354,edge)
        for j in range(4):
            p.box(s*2.063,2.813,3.272+j*.067,.123,.019,.024,m)


# Drawn in the original building's Z-up frame. Both stall rows face the
# central well. The public entrance faces south. Each cap encloses the old
# plane by at least 20 mm on all four edges and terminates in a metal bezel.
TARGETS=(
    (.0,-10.545,7.95,.0,4.8,.78),
    *[(s*x,y,z,-90.*s,2.1,.44)for s in (-1.,1.)for x,z,ys in
      ((7.785,3.16,(-5.2,.0,5.2)),(8.085,7.18,(-3.4,2.4)))for y in ys],
)
MARKETS=(
    ("GRAND BAZAAR","HERBS","INFUSIONS","PANTRY","FINE CLOTH","LOOM",
     "OILS","GRAIN","CITRUS","CROCKERY","PRINTS"),
    ("IRON HALL","HONEY","COFFEE","PRESERVES","BOOKS","PAPER",
     "FLOUR","FRUITS","BUTTER","POTTERY","CLOCKS"),
    ("THE VAULTS","PRODUCE","SPICES","SEEDS","PAPER","SILK",
     "SALT","GROCER","TEA","CERAMICS","LANTERNS"),
    ("GARDEN COURT","ORCHARD","PULSES","DYES","PLANTS","TABLEWARE",
     "OIL","BREAD","FLOWERS","MUSIC","FABRICS"),
)
STAMPS=(
    (6,3,7,2,10,10,6,2,3,6,8),
    (5,3,7,6,8,8,2,3,6,6,5),
    (11,3,3,3,8,10,6,2,7,6,11),
    (3,3,3,6,3,6,6,2,3,1,10),
)


def bazaar(p,style):
    from . import fountain,hall
    fountain.crown(p,style)
    for i,(x,y,z,angle,w,h) in enumerate(TARGETS):
        m,edge,light=accents(p,STAMPS[style][i])
        if abs(x)==7.785:
            hall.stall(p.moved(.0,y,yaw=angle),style,i,m,edge)
        q=p.moved(x,y,z,angle)
        plate(q,.0,-.004,.0,w+.072,h+.068,.071,p.bronze,.026,2)
        plate(q,.0,-.043,.0,w+.011,h+.014,.023,p.darkport,.032,3)
        q.box(.0,-.062,-.412*h,.903*w,.015,.018,m)
        if i:
            seal(q,STAMPS[style][i],-.387*w,-.066,.0,.321,edge,light)
            mark(q,MARKETS[style][i],.085*w,-.066,.01,.69*w,.162,light)
            q.box(-.285*w,-.066,.0,.012,.018,.24,edge)
        else:
            mark(q,MARKETS[style][i],.0,-.067,.008,.774*w,.394,p.lit)
            for side in (-1.,1.):
                seal(q,STAMPS[style][i],side*2.11,-.069,.0,.503,edge,light)
