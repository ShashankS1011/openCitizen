"""Cast trade plates borne by the street-facing pier of an open arch.

The original square brass switch survives on the opposite side. Lettering
is raised off the enamel bed and lit from a small covered brow.
"""
from __future__ import annotations

from functools import partial
from math import cos,sin,pi

from .craft import CHAR,WOOD,IVORY,SLATE,crest,rivet,prism,plate,rosary

TRADES={
    "clinic":"clinic",
    "book_shop":"books",
    "diner":"diner",
    "noodle_bar":"noodles",
    "domed_tea_house":"tea",
    "tea_room":"tea",
    "spice_shop":"spice",
    "repair_workshop":"parts",
    "courier_office":"post",
    "water_trade":"water",
    "salvage_shop":"parts",
    "dry_goods_market":"goods",
    "dispatch":"post",
    "hostel_lobby":"rooms",
    "signal_shop":"signal",
}


def stamp(p,name):
    """A low-relief pictogram inside a 330 mm roundel."""
    material={
        "tea":p.wine,"clinic":p.cobalt,"spice":WOOD,"rooms":p.sage,"goods":p.woodgrain,
        "books":p.indigo,"parts":p.weathered,"water":p.blue,"signal":SLATE,"post":p.red,
        "noodles":p.wine,"diner":p.sage,
    }[name]
    p.drum(.0,.0,.006,.176,.176,.015,material,32)
    p.ring(.0,.0,.015,.168,.168,.008,.009,p.bronze,32)
    q=p.moved(z=.013)
    ink=p.linen
    if name in ("diner","noodles","tea"):
        cup=name=="tea"
        w=.089 if cup else .127
        a=-.011
        if cup:
            q.ring(.068,-.031,.0,.052,.049,.016,.011,ink,16)
        q.box(.0,a-.081,.0,.127,.018,.011,ink)
        q.box(.0,a+.014,.0,2.*w+.009,.014,.011,ink)
        prism(q,[(-w,a),(-.051,a-.065),(.051,a-.065),(w,a)],.0,.013,ink)
        for i in range(3):
            u=(i-1)*.058
            v=.046+(.019 if i==1 else .0)
            for j in range(2):
                q.moved(u,v+j*.029,.0,yaw=(1 if j==0 else -1)*24.).box(.0,.0,.0,.012,.043,.011,ink)
    elif name=="water":
        q.drum(.0,-.028,.0,.086,.083,.01,ink,23)
        prism(q,[(-.077,.009),(.0,.131),(.077,.009)],.0,.009,ink)
        q.drum(.0,-.038,.006,.053,.051,.006,material,17)
        q.drum(.013,-.013,.009,.041,.041,.006,ink,16)
    elif name=="clinic":
        for j in (0,90):
            q.moved(yaw=j).box(.0,.0,.0,.068,.237,.014,ink)
        plate(q,.0,.0,.061,.075,.011,p.bronze,.006)
    elif name=="parts":
        q.ring(.0,.0,.0,.102,.102,.041,.011,ink,22)
        for i in range(8):
            q.moved(yaw=45.*i).box(.0,.102,.0,.054,.052,.012,ink)
        q.drum(.0,.0,.003,.028,.028,.012,p.bronze,6)
    elif name=="rooms":
        q=q.moved(yaw=-36.)
        q.ring(.0,.054,.0,.066,.066,.027,.011,ink,19)
        q.box(.0,-.064,.0,.029,.153,.012,ink)
        for k in range(2):
            q.box(.031,-.082-.034*k,.0,.062,.018,.013,ink)
    elif name=="signal":
        q.drum(.0,.0,.0,.027,.027,.014,ink,13)
        for j in range(2):
            r=.068+j*.048
            for s in (1.,-1.):
                for k in range(9):
                    u=q.moved(yaw=k*13.-52.)
                    u.box(s*r,.0,.0,.017,r*.244,.01,ink)
    elif name=="books":
        for s in (-1.,1.):
            prism(q,[(.006*s,.056),(.114*s,.083),(.114*s,-.064),(.006*s,-.092)],.0,.012,ink)
            for k in range(3):
                q.moved(.056*s,.043-.023*k,.009,yaw=14.*s).box(.0,.0,.0,.066,.008,.005,material)
    elif name=="spice":
        q.box(.0,-.005,.0,.016,.227,.012,ink)
        for j in range(3):
            for s in (-1.,1.):
                plate(q.moved(.043*s,-.059+.056*j,.0,yaw=-51.*s),.0,.0,.046,.117,.0,ink,.012)
        plate(q,.0,.108,.036,.062,.0,ink,.014)
    elif name=="post":
        q.box(.0,.0,.0,.224,.14,.013,ink)
        for s in (-1.,1.):
            q.moved(.05*s,.022,.007,yaw=37.*s).box(.0,.0,.0,.131,.012,.009,material)
        rivet(q,.0,-.009,.013,.021,p.bronze)
    else:
        q.box(.0,-.023,.0,.179,.141,.012,ink,cut=.013)
        q.ring(.0,.034,.0,.061,.079,.014,.013,ink,16)
        q.box(.0,-.014,.006,.139,.026,.01,material)


def plaque(p,name):
    house=name in ("tea","water","spice","diner","noodles","books","rooms")
    market=name in ("post","goods","signal")
    material=CHAR if house else p.tire
    band=p.bronze if house else p.trim
    base=p.woodgrain if house else SLATE
    x=1.623
    z=1.674
    q=p.elevation(x,-.0,z)
    for side in (-1.,1.):
        q.box(.0,side*.255,.231,.367,.084,.139,p.trim)
    q.box(.0,.0,.29,.501,.678,.075,base,cut=.032)
    q.box(.0,.0,.329,.449,.648,.023,material,cut=.036)
    if house:
        q.drum(.0,.187,.29,.25,.216,.07,base,24)
        q.drum(.0,.187,.329,.225,.196,.024,material,24)
        for k in range(15):
            u=q.moved(.0,.163,.333,yaw=(k-7.)*12.)
            rivet(u,.0,.203,.016,.012,band)
        q.box(.0,-.353,.297,.409,.069,.062,p.wood)
        rosary(q.moved(.0,-.354,.0),.367,7,.336,band,p.hull,p.blue)
        for off in (-.131,.0,.131):
            rivet(q,off,-.389,.299,.019,band)
            q.box(off,-.416,.287,.013,.063,.012,band)
            q.drum(off,-.448,.294,.02,.026,.017,p.blue if off else p.red,8)
    else:
        for side in (-1.,1.):
            q.box(.226*side,.0,.332,.02,.629,.067,band)
            q.box(.0,.319*side,.332,.474,.025,.061,band)
            for j in (-1.,1.):
                rivet(q,.219*side,.312*j,.361,.016,p.bronze)
        q.box(.0,-.337,.291,.443,.051,.071,p.weathered)
        for k in range(5):
            q.box((k-2)*.059,-.341,.333,.032,.029,.013,p.orange if market else p.tire)
    stamp(q.moved(.0,.087,.34),name)
    for v in (-.244,-.137):
        q.box(.0,v,.346,.381,.011,.013,p.bronze)
    p.text(name.upper(),x,-.353,z-.191,.409,.077,p.linen)
    # A single inset brass lip serviceable from the pavement.
    zz=.389 if house else .333
    q.box(.0,zz,.357,.343,.027,.156,band,cut=.008)
    q.box(.0,zz-.016,.401,.264,.012,.051,p.tire)
    q.box(.0,zz-.023,.406,.203,.009,.029,p.lit)


def pieces():
    for name in sorted(set(TRADES.values())):
        yield "plate_"+name,partial(plaque,name=name)
