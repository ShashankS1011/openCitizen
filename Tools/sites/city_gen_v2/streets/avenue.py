"""Tactile street signals, public call stands and parcel shelters."""
from __future__ import annotations
import math

from ..guesthouse.layout import at
from . import plan as p


def signals():
    # Each post denotes one walk direction. The overhead display faces
    # approaching traffic, the repeater below it faces a pedestrian.
    for index,((x,y,z),w,h,ground) in enumerate(zip(p.SIGNALS,(10.811,6.829),(10.812,10.846),
                                                 ((11.437,11.645,11.669,11.462),(11.603,11.78,11.727,11.558)))):
        for j,(u,v) in enumerate(((w,-h),(w,h),(-w,h),(-w,-h))):
            yaw=j*90.
            origin=(round(x+u,4),round(y+v,4),ground[j],yaw)
            lane=1-j%2
            yield dict(signal=index,axis=lane,frame=origin,button=at(origin,(.21,-.169,1.106)),
                       mark=at(origin,(1.39,-1.436,.0)))


def post(m):
    m.drum(.0,.0,.093,.291,.291,.552,m.graphite,16,True)
    m.drum(.0,.0,.364,.288,.288,.058,m.orange,16)
    m.drum(.0,.0,2.758,.149,.149,5.282,m.slate,16,True)
    m.drum(.0,.0,4.428,.159,.159,1.829,m.orange,16)
    for h in (.49,1.691,2.423,3.542,4.966):
        m.drum(.0,.0,h,.179,.179,.044,m.brass,12)
    # Two-rod cantilever. No support enters the carriageway.
    m.beam((.042,.0,4.672),(-5.991,.0,5.328),.209,m.graphite,n=8)
    m.beam((.042,.0,5.246),(-6.333,.0,5.487),.175,m.slate,n=8)
    m.beam((.0,.0,5.338),(-6.177,.0,5.585),.031,m.warm,n=6)
    for j in range(5):
        x=-.546-j*1.106
        m.beam((x,.0,4.672-.109*x),(x-.883,.0,5.246-.04*x),.093,m.slate,n=6)
    m.elevation(-4.819,-.22,4.849).box(.0,.0,.0,2.19,.927,.324,m.graphite,cut=.123,segments=3)
    m.elevation(-4.819,-.388,4.849).box(.0,.0,.0,2.029,.774,.037,m.black,cut=.112,segments=3)
    for i in (-1.,.0,1.):
        x=-4.819+.642*i
        lens=m.elevation(x,-.429,4.849)
        lens.ring(.0,.0,.0,.286,.286,.034,.171,m.slate,20)
        lens.drum(.0,.0,-.037,.242,.242,.078,m.darkport,16)
        m.box(x,-.45,5.146,.608,.353,.063,m.slate,cut=.027)
    # Repeater. When the blue bar is lit, a crossing is open. The
    # red pause case has its own shape for colour-blind pedestrians.
    q=m.moved(.182,-.196)
    q.elevation(.0,.0,2.168).box(.0,.0,.0,.688,.718,.197,m.graphite,cut=.056)
    q.box(.0,-.107,2.168,.592,.019,.61,m.black)
    q.box(.0,-.173,2.531,.693,.282,.046,m.orange,cut=.016)
    m.box(.148,-.094,1.146,.318,.213,.58,m.orange,cut=.046,segments=2)
    m.box(.149,-.213,1.153,.236,.043,.49,m.black)
    m.elevation(.165,-.245,1.106).drum(.0,.0,.0,.092,.092,.047,m.cyan,16)
    m.text("CALL",.156,-.244,1.307,.176,.053,m.hull)
    # Street name wings illuminate the open approach at night.
    m.box(-.421,-.193,3.364,2.743,.143,.55,m.cobalt,cut=.047)
    m.box(-.421,-.274,3.119,2.611,.022,.023,m.warm)
    m.text("ARCHIVE WAY",-.417,-.274,3.391,2.352,.262,m.linen)


def lens(m,colour):
    q=m.elevation()
    q.drum(.0,.0,.0,.216,.216,.031,getattr(m,colour),n=24)


def walk(m):
    q=m.elevation()
    # Blue pedestrian silhouette, facing the open crossing.
    q.drum(.035,.177,.0,.068,.068,.019,m.cyan,n=12)
    for u,v in (((-.059,-.031),(.011,.119)),((-.022,.064),(-.112,.073)),
                ((-.112,.073),(-.16,-.018)),((.014,.101),(.091,.0)),((.091,.0),(.166,-.022)),
                ((-.04,-.019),(-.136,-.187)),((-.055,-.01),(.067,-.097)),((.067,-.097),(.086,-.204))):
        m.beam((u[0],.0,u[1]),(v[0],.0,v[1]),.048,m.cyan)


def pause(m):
    for sign in (-1,1):
        m.box(sign*.103,.0,.0,.095,.02,.351,m.beacon)


def shelter(m,press=True):
    # Back wall toward +Y. Wait and browse faces are both accessible.
    for x in (-1.724,1.724):
        m.taper(x,.0,-.211,.337,.414,.065,[(.0,.0),(.356,.0),(.411,.046)],m.bronze,True)
        m.box(x,.0,1.519,.142,.187,2.924,m.cobalt,True,cut=.04)
        m.beam((x,-.941,2.854),(x,.0,2.244),.072,m.brass,n=8)
        m.beam((x,.0,2.244),(x,.941,2.854),.072,m.brass,n=8)
        m.box(x,-.095,1.624,.046,.018,1.744,m.warm)
    m.taper(.0,.0,2.788,4.492,2.686,.371,[(.0,.128),(.069,.0),(.194,.0),(.269,.088)],m.cobalt,n=3)
    m.taper(.0,.0,3.036,4.36,2.541,.318,[(.0,.0),(.072,.0),(.136,.09)],m.hull,n=3)
    m.box(.0,.0,3.188,3.708,2.141,.039,m.darkport,cut=.176,segments=3)
    for y in (-.992,.992):
        m.box(.0,y,2.775,3.732,.093,.041,m.white)
    m.box(.0,.0,1.974,3.438,.147,1.389,m.cobalt,True,cut=.036)
    m.box(.0,.0,.494,3.273,.51,.173,m.wood,True,cut=.052)
    for x in (-1.134,1.134):
        m.box(x,.0,.269,.19,.456,.51,m.slate,True)
    for j,(title,sub) in enumerate((("FOLIO VAN" if press else "CIVIC MAIL","COLLECT AT CURB"),
                                    ("LIBRARY 14" if press else "POST ROOM","DOORS OPEN"))):
        q=m.moved(yaw=j*180.)
        q.text(title,.0,-.081,2.315,2.928,.314,m.linen)
        q.text(sub,.0,-.081,1.643,2.439,.178,m.warm)
        q.box(.0,-.073,1.948,2.699,.013,.041,m.brass)
        for x in (-1.264,1.264):
            q.box(x,-.077,1.949,.059,.014,.121,m.linen)


def light(m):
    # Reuse the familiar brass ornament from the library railing.
    m.drum(.0,.0,.143,.211,.211,.50,m.graphite,12,True)
    m.drum(.0,.0,2.14,.061,.061,3.795,m.bronze,8,True)
    m.drum(.0,.0,3.887,.173,.173,.185,m.cobalt,12)
    m.drum(.0,.0,4.191,.132,.132,.493,m.warm,12)
    m.drum(.0,.0,4.435,.351,.351,.065,m.cobalt,16)
    m.drum(.0,.0,4.507,.231,.231,.131,m.brass,16)
    for i in range(4):
        a=i*math.pi*.5
        m.beam((.201*math.cos(a),.201*math.sin(a),3.955),(.201*math.cos(a),.201*math.sin(a),4.423),.018,m.bronze,n=6)


def signal_letter(m):
    m.elevation(.0,.0,1.26).box(.0,.0,.0,.891,2.614,.207,m.cobalt,cut=.149,segments=3)
    m.box(.0,.0,1.311,.866,.222,2.645,-1,True)
    m.box(.0,-.123,1.659,.774,.063,.43,m.darkport)
    m.text("POST",.0,-.167,1.692,.656,.183,m.linen)
    m.elevation(.0,-.116,2.19).ring(.0,.0,.0,.249,.249,.027,.046,m.brass,segments=20)
    m.elevation(.0,-.146,2.19).drum(.0,.0,.0,.148,.148,.075,m.warm,16)
    m.box(.0,-.166,1.302,.616,.196,.102,m.brass,cut=.029)
    m.box(.0,-.123,1.174,.557,.079,.101,m.black)
    m.box(.0,-.117,.618,.563,.031,.368,m.graphite)
    for j in range(4):
        m.box(.0,-.143,.516+j*.062,.388,.017,.023,m.bronze)

