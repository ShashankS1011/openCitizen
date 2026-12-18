"""All fixed emitters land under a real fixture. One shadow on the letter desk."""
from __future__ import annotations
import math
from . import plan as a

WARM=(1.,.766,.537)
PAPER=(1.,.886,.779)
GLASS=(.668,.844,1.)
FLOWER=(1.,.826,.773)


def fixture(name,at,look,width,height,lm,reach,colour,along=(1.,.0,.0),shade=False):
    vector=[d-s for s,d in zip(at,look)]
    aim=[round(x/math.hypot(*vector),7) for x in vector]
    panel=dict(aim=aim,axis=along,width_m=width,height_m=height,point=a.add(at),
               lumens=lm,reach_m=reach,shadow=shade)
    return dict(name="glasshouse_"+name,point=a.add(at),colour=colour,
                lumens_suggested=lm*.68,radius_m=reach,source_radius_m=.254,panels=[panel])


def layout():
    yield fixture("porch",(.0,-3.049,4.546),(.0,-3.049,.0),2.429,.144,5520,6.2,GLASS)
    yield fixture("arch",(.0,-7.397,4.761),(.0,-8.991,.0),2.615,.352,4450,6.154,WARM)
    for j,(x,h) in enumerate(((-3.312,4.762),(.0,5.217),(3.312,4.762))):
        yield fixture("lobby"+str(j),(x,-12.337,h-.41),(x,-13.113,.0),
                      .611,.585,4770,6.32,WARM if x else PAPER)
    for side,label in ((-1.,"west"),(1.,"east")):
        x=side*a.STAIR
        for j,(y,h) in enumerate(((-17.876,5.51),(-21.612,6.882),(-25.411,7.991))):
            yield fixture(label+str(j),(x,y,h-.411),(x,y+.242,1.21*j),
                          .636,.618,5780,6.873,PAPER if j==1 else WARM)
        yield fixture(label+"_rack",(side*4.388,-29.794,a.LAND+3.001),
                      (side*4.644,-29.794,a.LAND+.721),2.21,.167,1725,3.569,PAPER,(.0,1.,.0))
        yield fixture(label+"_herbs",(side*3.892,-28.49,2.689),(side*3.42,-28.49,.0),
                      .434,.421,1820,3.982,WARM)
        yield fixture(label+"_space",(side*3.118,-32.668,2.714),(side*3.095,-32.981,.0),
                      .541,.493,1450,3.649,GLASS)
    # The two strips on the same overhang have different functions.
    # A large shaded key lights the sorter's eyes, the rear strip illuminates
    # the ledger, status dial and waiting passengers without a hard silhouette.
    yield fixture("receipt",(.0,a.COUNTER+1.117,a.LAND+2.676),(.0,a.COUNTER-.824,a.LAND+1.13),
                  3.426,.194,4430,4.399,PAPER,shade=True)
    yield fixture("sky",(.0,a.COUNTER-1.117,a.LAND+2.676),(.0,-32.934,a.LAND+.841),
                  3.426,.176,3823,5.842,GLASS)
    for j,y in enumerate((-28.929,-31.943)):
        yield fixture("bed"+str(j),(.0,y,2.063),(.0,y,.0),3.393,.616,1085,2.416,FLOWER)
    yield fixture("seeds",(.0,a.AXIS+1.861,2.693),(.0,a.AXIS+3.078,.544),
                  2.235,.216,1664,3.284,PAPER)
    for i in (2,4,6,8,10,12,14):
        t=i*math.tau/a.N
        x,y=-math.sin(t),math.cos(t)
        yield fixture("window"+str(i),(x*14.993,a.AXIS+y*14.993,6.937),
                      (x*12.302,a.AXIS+y*12.302,.0),4.616,.514,8850,8.646,
                      WARM if i%4 else GLASS,(round(y,7),round(-x,7),.0))

