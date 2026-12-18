"""Small wall runs and stone thresholds fitted to measured clear spans."""
from __future__ import annotations

from functools import partial
import math
from random import Random

from .craft import KILIM,CHAR,WOOD,IVORY,SLATE,AWNING,DUST,plate,crest,rivet,prism

# Joints have a real dark reveal and a raised lip. Width comes from the
# clear wall. The face is within seven centimetres of the surveyed plaster.
WIDTH=2.72
HEIGHT=.829


def skirting(p,w,h,stone,edge):
    p.box(.0,.003,h*.5,w,.087,h,stone)
    p.box(.0,-.016,.054,w,.103,.111,edge)
    p.box(.0,-.061,.115,w,.025,.021,stone)
    p.box(.0,-.019,h-.034,w,.106,.068,edge)
    p.box(.0,-.067,h-.074,w,.017,.019,stone)


def hearth(p,w,h,rnd):
    """Thin glazed tesserae held by a contrasting lime bed."""
    skirting(p,w,h,p.plaster,p.stone)
    d=p.elevation(y=-.049)
    rise=h-.241
    pitch=w/12.
    for j in range(12):
        x=(j-5.5)*pitch
        for i in range(3):
            y=.139+(i+.5)*rise/3
            tone=p.stone if i!=2 else p.cobalt
            if rnd.random()<.143:
                tone=p.hull if i!=2 else p.blue
            d.box(x,y,.0,pitch-.009,rise/3-.009,.026,tone)
            if i==2:
                plate(d,x,y,pitch*.911,rise*.244,.014,p.plaster,.009)
                plate(d,x,y,pitch*.441,rise*.104,.021,p.blue,.008)
            elif i==1 and j%4==0:
                plate(d,x,y,pitch*.296,rise*.117,.014,p.hull,.009)
    for y in (.143,.747,.541):
        d.box(.0,y,.016,w,.016,.014,p.bronze)


def boards(p,w,h,rnd):
    """Wear and old tool marks are concentrated on board ends."""
    skirting(p,w,h,CHAR,p.woodgrain)
    d=p.elevation(y=-.047)
    span=w/15
    for i in range(15):
        x=(i-7)*span
        d.box(x,.434,.0,span-.009,.618,.022,WOOD if i%4 else p.woodgrain)
        d.box(x-.063,.43,.012,.011,.616,.01,CHAR)
        if rnd.random()<.297:
            y=rnd.uniform(.325,.497)
            d.box(x+.014,y,.009,span*.521,.136,.018,p.woodgrain)
        if i%3==0:
            d.box(x,.434,.014,.048,.634,.025,CHAR)
            for y in (.189,.687):
                rivet(d,x,y,.029,.014,p.bronze)
    d.box(.0,.687,.018,w,.035,.015,p.bronze)
    d.box(.0,.19,.012,w,.063,.026,p.woodgrain)


def chase(p,w,h,rnd):
    """A scuffed service chase with inspection catches and air returns."""
    skirting(p,w,h,p.tire,p.woodgrain)
    d=p.elevation(y=-.046)
    for j in range(4):
        x=(j-1.5)*w/4.
        d.box(x,.446,.0,w/4.-.018,.598,.019,p.sage if j!=1 else p.trim,cut=.034)
        d.box(x,.612,.009,.471,.077,.013,p.tire,cut=.019)
        for i in range(8):
            d.box(x+(i-3.5)*.053,.617,.017,.024,.075,.009,p.woodgrain)
        for side in (-1.,1.):
            d.box(x+.316*side,.376,.014,.036,.451,.023,p.bronze)
            rivet(d,x+.316*side,.23,.026,.016,p.tire)
        if j==2:
            d.box(x,.391,.014,.187,.14,.017,p.tire)
            d.box(x,.398,.023,.12,.021,.018,p.bronze)
        else:
            for k in range(5):
                d.box(x+rnd.uniform(-.199,.211),rnd.uniform(.168,.273),.011,
                      rnd.uniform(.017,.124),.014,.014,p.trim)


def flash(p,wood):
    """A tread insert on the existing 1.79 × .462 m opening slab."""
    base,edge=(WOOD,CHAR) if wood else (p.hull,p.deck)
    p.box(.0,.0,.002,1.732,.405,.011,edge,cut=.041)
    for s in (-1.,1.):
        p.box(.0,.18*s,.009,1.69,.026,.009,p.bronze)
        p.box(.0,.141*s,.008,1.686,.042,.012,base)
    count=15 if wood else 9
    pitch=1.693/count
    rnd=Random(617)
    for i in range(count):
        x=(i-(count-1)*.5)*pitch
        p.box(x,.0,.009,pitch-.008,.208,.011,base if i%5 else p.stone,cut=.009)
        if wood:
            for v in (-1.,1.):
                rivet(p,x,v*.076,.012,.009,p.bronze)
        elif i%2:
            for index in range(5):
                p.box(x-.068+index*.034,.0,.014,.014,.162,.007,edge)
        else:
            plate(p,x,.0,pitch*.791,.133,.016,p.bronze,.004)
    for j in range(10):
        x=rnd.uniform(-.592,.592)
        p.box(x,rnd.uniform(-.173,.165),.016,rnd.uniform(.019,.064),.007,.004,p.stone if j%2 else edge)


def panel(p,kind):
    fn={"sands":hearth,"cedars":boards,"chase":chase}[kind]
    fn(p,WIDTH,HEIGHT,Random(2987))


def pieces():
    for style in ("sands","cedars","chase"):
        yield style,partial(panel,kind=style)
    for wood,series in ((True,"sill"),(False,"bond")):
        yield series,partial(flash,wood=wood)
