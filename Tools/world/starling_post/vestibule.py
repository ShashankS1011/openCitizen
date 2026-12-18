"""Each port opens through a single bay in its own architectural language.

The same frame remains in use for every other entrance, landing, collision,
airlock, step and window. Callbacks are used only while building this kit.
"""
from __future__ import annotations

from ...sites.city_gen_v2.capital import hall, kit as capital
from ..orbital_decks import berth
from ..orbital_decks.dispatch import exchange
from ..orbital_decks.passage import threshold

from . import crest,plan as a


def south(p):
    """The gap between the lockers and the luggage scanner, facing south."""
    x=434.-a.PORTS[0].origin[0]
    for lo,hi,n in ((-8.,x-2.,2),(x+2.,8.,1)):
        w=(hi-lo)/n
        for i in range(n):
            q=p.moved(x=lo+(i+.5)*w)
            exchange.panel(q,w,6.025)
            if i:
                q.box(-w*.5,.0,3.066,.269,.514,6.096,p.graphite,True)
            q.box(.0,-.299,.302,w*.703,.229,.256,p.cobalt)
    q=p.moved(x=x)
    threshold(q)
    q.box(.0,.0,5.556,4.,.441,1.012,p.hull,True)
    crest.plate(q,.0,-.434,4.108,4.755,1.306,"MERIDIAN",p.warm,"STARLING POST    FREE FLIGHTS")
    crest.plate(q.moved(yaw=180.),.0,-.431,3.938,4.286,.915,"RIM TRANSFER",p.cyan)
    for side in (-1.,1.):
        q.box(side*2.192,.0,3.038,.437,.732,6.056,p.cobalt,True)
        q.box(side*2.177,-.397,2.693,.166,.178,4.679,p.brass)
        q.box(side*2.177,-.485,2.114,.055,.06,2.916,p.amber)
        q.box(side*2.176,-.457,.539,.424,.16,.836,p.trim,cut=.054)
    crest.bird(p,-3.871,-.426,2.293,2.013,p.hull,p.amber)
    q.moved(yaw=180.).label("GATE  3",.0,-1.177,.031,2.711,.489,p.hull)


def transfer(p):
    berth.airlock(p,south_wall=south)


def lantern(p):
    q=p.moved(*(-v for v in capital.HALL_ORIGIN))
    hall.build(q,lantern_door=True)
    t=q.moved(-66.841,-9.,17.28,90.)
    crest.plate(t,.0,-.603,3.44,4.976,1.131,"HIGHPORT",p.warm,"STARLING POST    FREE FLIGHTS")
    for side in (-1.,1.):
        t.beam((side*1.967,-.573,3.873),(side*1.967,-.123,4.312),.061,p.brass,n=8)
        t.box(2.442*side,-.334,1.414,.124,.217,1.897,p.orange)
    crest.plate(t.moved(yaw=180.),.0,-.468,3.445,4.983,.868,"LANTERN ROOM",p.warm)
    t.moved(yaw=180.).label("GATE  3",.0,-1.412,.029,3.128,.544,p.blue)


def entry(p,city):
    wc=5.164
    p.box(.0,-1.002,-.179,wc,2.024,.366,p.slate,True)
    p.box(.0,-1.107,.007,wc-.159,1.886,.026,p.wood if city else p.deck)
    p.box(.0,-1.002,5.35,wc,2.034,1.267,p.graphite,True)
    p.box(.0,-.927,4.659,4.017,.386,.194,p.wood)
    p.box(.0,-1.095,4.531,3.967,.218,.073,p.white)
    for s in (-1.,1.):
        x=(wc*.5-.193)*s
        p.box(x,-1.108,2.526,.376,1.947,5.124,p.hull,True)
        p.box(x-.143*s,-1.221,1.978,.167,1.127,3.699,p.graphite)
        p.box(x-.182*s,-1.247,2.024,.111,.818,3.049,p.timber if city else p.cobalt)
        p.box(x-.237*s,-1.246,2.012,.064,.081,2.647,p.warm)
        p.box(1.45*s,-1.19,.024,.085,1.671,.018,p.orange)
    p.box(.0,-2.097,5.263,5.772,.51,1.657,p.slate,True)
    crest.plate(p,.0,-2.424,3.722,4.553,1.024,
                "LANTERN ROOM" if city else "RIM TRANSFER",
                p.warm if city else p.cyan,
                "FERRY    LIFT    BERTHS" if city else "HANGAR    TRAIN    BERTH")
    for s in (-1.,1.):
        p.beam((s*1.937,-2.421,4.116),(s*1.937,-2.421,5.144),.041,p.brass,n=8)


def doorway(p,city):
    """Pressurized central bin accepts two sliding leaves clear of the jambs."""
    q=p.moved(a.X,a.GATE)
    q.box(.0,-.421,-.153,6.334,.923,.298,p.graphite,True)
    q.box(.0,-.417,.003,3.152,.931,.012,p.steel,True)
    for y in (-.688,-.38,-.129,.231):
        q.box(.0,y,.022,2.745,.042,.036,p.orange)
    q.box(.0,.0,4.419,6.449,.853,3.546,p.hull,True)
    q.box(.0,-.089,2.591,6.179,.267,.127,p.steel)
    for s in (-1.,1.):
        for face in (-1.,1.):
            q.box(s*2.307,.273*face,1.321,1.793,.199,2.642,p.cobalt,True)
            q.box(s*1.493,.404*face,1.263,.184,.233,2.516,p.bronze)
            q.box(s*1.497,.533*face,1.269,.06,.061,1.98,p.warm)
        q.box(s*2.312,.412,1.341,1.104,.246,2.407,p.graphite,cut=.083)
        q.box(s*2.317,.485,1.387,.871,.154,2.233,p.wood,cut=.061)
        q.box(s*2.291,.476,.168,1.277,.356,.307,p.tire,cut=.121)
        for z in (.597,.64,.683,1.913,1.956,1.999):
            q.box(s*2.306,.573,z,.78,.041,.019,p.brass)
        r=q.moved(s*2.308,.609,1.334,180.)
        r.elevation().box(.0,.0,.022,.613,.904,.182,p.trim,cut=.061)
        r.elevation().box(.0,.0,.124,.541,.796,.103,p.darkport,cut=.054)
        r.text("03",.0,-.181,.117,.339,.32,p.amber)
        r.text("GATE",.0,-.181,-.194,.434,.114,p.wall)
        q.box(s*2.69,.379,4.406,.197,.432,3.044,p.bronze)
    # The dial shows the live port time on both sides of the route.
    f=q.moved(y=.451,yaw=180.)
    crest.plate(f,.0,.0,3.109,4.646,.945,a.PORTS[int(city)].destination,
                p.warm,"WINDOW SEAT    FREE FLIGHT")
    crest.plate(q,.0,-.498,4.368,5.417,1.419,"STARLING POST",p.white,
                "MERIDIAN    HIGHPORT")
    v=p.moved(*a.CLOCK,yaw=180.).elevation()
    v.drum(.0,.0,-.052,.956,.956,.236,p.bronze,56)
    v.drum(.0,.0,.081,.869,.869,.112,p.darkport,56)
    v.ring(.0,.0,.128,.809,.809,.022,.057,p.brass,56)
    for j in range(60):
        u=v.moved(yaw=j*6.)
        u.box(.0,.709,.152,.043 if j%5==0 else .021,.136 if j%5==0 else .062,
              .029,p.warm if j%5==0 else p.hull)
    for s in (-1.,1.):
        for z in (4.659,4.913):
            q.box(s*1.801,.419,z,1.388,.147,.117,p.brass)
        q.box(s*1.797,.436,4.787,1.314,.118,.074,p.warm)


def minute(p):
    p.taper(.0,.269,.011,.066,.757,.028,[(.0,.0),(.041,.0)],p.orange)
    p.box(.0,.396,.058,.037,.464,.026,p.wall)
    p.drum(.0,.0,.046,.092,.092,.121,p.brass,22)


def hour(p):
    p.taper(.0,.194,.011,.103,.563,.042,[(.0,.0),(.041,.0)],p.brass)
    p.box(.0,.271,.057,.069,.343,.025,p.warm)



def umbilical(p):
    """Flexible pressure bellows from the outer platform seal to the hull.

    The end of the final lip sits eight millimetres short of the cabin ring.
    Departure therefore separates two seals without blade interpenetration.
    """
    q=p.moved(a.X,a.FRONT)
    for s in (-1.,1.):
        q.box(1.641*s,-.369,1.225,.452,.419,2.614,p.tire,True)
    q.box(.0,-.369,2.684,3.789,.419,.343,p.tire,True)
    q.box(.0,-.441,-.111,3.694,.301,.227,p.graphite)
    for i in range(5):
        y=-.211-i*.078
        q.elevation(y=y).rim(.0,1.246,.0,3.783,3.144,.17,.286,.048,p.armour,4)
    q.elevation(y=-.542).rim(.0,1.241,.0,3.69,3.012,.36,.277,.018,p.bronze,4)
    q.elevation(y=-.569).rim(.0,1.241,.0,3.706,3.043,.272,.293,.016,p.black,4)

