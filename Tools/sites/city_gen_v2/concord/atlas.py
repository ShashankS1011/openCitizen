"""The Atlas Walk. A public orrery cast into the north face of the Capitol."""
from __future__ import annotations

import math
import random

from ..waterfront_mesh import oval
from .directory import display
from .datum import BAR_X, BAR_Y, ENTRANCE_X, HALF_WIDTH as W, TERRACE
from .metalwork import guard, lamp, pier, sunburst


def planet(q,x,y,r,c,ring=False):
    """Domed repoussé discs, picked out in contrasting oxide and enamel."""
    q.drum(x,y,.069,r+.123,r+.123,.149,q.bronze,32)
    q.ring(x,y,.154,r+.115,r+.115,.059,.061,q.brass,32)
    q.loft([oval(x,y,.114+r*h,r*s,r*s,36) for s,h in
            ((1.,.0),(.99,.065),(.908,.134),(.762,.206),(.534,.268),(.274,.307))],c)
    q.ring(x,y,.229,r*.82,r*.82,.029,.061,q.brass,32)
    q.ring(x,y,.126+r*.314,r*.25,r*.25,.019,.027,q.brass,24)
    if ring:
        hoop=q.moved(x,y,.114+r*.35,19.)
        hoop.ring(0.,0.,0.,r*1.77,r*.444,.054,.076,q.brass,40)
        hoop.ring(0.,0.,.021,r*1.62,r*.364,.034,.076,q.lit,40)
        for side in (-1.,1.):
            hoop.drum(side*r,.0,-r*.217,.071,.071,r*.425,q.bronze,10)


def orrery(p):
    """Cast chart of Helion. Radii are architectural, not to astronomical scale."""
    p.elevation().box(.0,8.685,.197,22.88,12.734,.408,p.bronze,cut=1.333,segments=8)
    q=p.elevation(.0,-.398,8.675)
    q.box(.0,.0,.026,22.481,12.32,.11,p.darkport,cut=1.171,segments=8)
    q.rim(.0,.0,.043,22.544,12.391,.061,1.18,.118,p.brass,8)
    q.rim(.0,.0,.084,22.079,11.944,.031,.993,.031,p.brass,8)
    face=q.moved(z=.083)
    rand=random.Random(8901)
    for i in range(174):
        x=rand.uniform(-10.47,10.47)
        y=rand.uniform(-5.35,5.35)
        r=rand.uniform(.008,.039)
        face.drum(x,y,.013,r,r,.033,p.lit if i%5==0 else p.steel,6)
        if i%13==0:
            face.box(x,y,.021,r,.184,.042,p.brass)
            face.box(x,y,.021,.143,r,.042,p.brass)
    # Orbital ellipses rise off the enamel in concentric brass fillets.
    for i,(rx,ry) in enumerate(((2.914,1.716),(4.955,2.757),(6.872,3.794),(9.721,5.022))):
        face.ring(.0,.0,.069,rx,ry,.044,.09,p.brass,128)
        if i==2:
            face.ring(.0,.0,.052,rx+.128,ry+.128,.018,.079,p.cyan,128)
        for k in range(52):
            a=k*math.tau/52.
            w=.062 if k%4 else .105
            face.beam((math.cos(a)*rx,math.sin(a)*ry,.117),
                      (math.cos(a)*(rx+w),math.sin(a)*(ry+w),.117),.026,p.brass)
    sunburst(face,1.69,.127,32)
    planet(face,-2.41,.966,.288,p.red)
    planet(face,-4.558,-1.079,.41,p.oxide)
    planet(face,5.33,2.396,.559,p.blue)
    planet(face,4.082,3.051,.164,p.silver)
    planet(face,8.09,-2.784,1.038,p.cobalt,True)
    planet(face,6.11,-3.868,.158,p.stone)
    planet(face,9.419,-1.692,.195,p.blue)
    for side in (-1.,1.):
        x=side*9.634
        for k in range(6):
            face.box(x,4.967-.158*k,.054,1.593-.108*k,.033,.079,p.bronze)
        for k in range(11):
            face.box(x+(k-5)*.143,-4.872,.093,.043,.211+.074*(k%3),.096,p.brass)
    p.text("HELION",.0,-.77,8.675,1.192,.164,p.darkport)
    for name,x,z,width in (("ARDEN",6.819,12.213,1.931),("KHARIS",-5.86,6.631,2.13),
                           ("CINDER",-3.938,10.315,2.076),("BRANNOCH",5.914,4.356,2.341)):
        p.elevation().box(x,z,.695,width+.19,.484,.096,p.bronze,cut=.091,segments=3)
        p.text(name,x,-.759,z,width,.252,p.white)


def ribs(p):
    for side in (-1.,1.):
        q=p.moved(side=side)
        q.elevation().box(11.864,7.728,.156,.572,15.151,.456,p.hull,cut=.194)
        q.elevation().box(11.864,7.728,.384,.099,14.897,.081,p.brass)
        for k in range(21):
            x=12.562+k*.471
            height=3.245+9.601*(.5+.5*math.cos(k*.309))
            q.box(x,-.121,7.603,.274,.331,14.454,p.wood,cut=.063)
            q.box(x,-.283,7.603,.212,.366,height,p.bronze,cut=.042)
            q.box(x,-.469,7.603,.062,.051,height-.119,p.brass)
            if k%3==1:
                q.box(x,-.469,7.603-height*.5+.548,.109,.071,.797,p.lit)
        for z in (.252,14.964):
            q.box(17.29,-.313,z,10.712,.823,.457,p.hull,cut=.169)
            q.box(17.29,-.709,z+.062,10.609,.082,.095,p.brass)
        # Deep stone bookends make the end bays read from the station.
        for x in (22.515,23.312):
            z0=.0
            q.taper(x,-.443,z0,.763,1.113,.211,[(0.,.0),(.773,.0),(1.035,.118),
                   (13.384,.118),(14.14,.0),(15.223,.0)],p.hull,n=5)
            q.box(x,-.82,7.212,.206,.382,11.904,p.graphite)
            q.box(x,-1.013,7.212,.073,.099,11.786,p.brass)
        q.box(17.26,-.638,9.299,9.311,.408,3.704,p.blue,cut=.165)
        q.elevation().box(17.26,9.299,.827,9.072,3.415,.261,p.darkport,cut=.962,segments=8)
        q.elevation().rim(17.26,9.299,.964,8.949,3.254,.074,.908,.099,p.brass,8)
        x=17.26*side
        p.text("CONCORD" if side>0 else "ARDEN",x,-.999,9.712,7.679,1.166,p.lit)
        p.text("ATLAS WALK" if side>0 else "MERIDIAN",x,-1.002,8.476,6.928,.584,p.wall)
        for k in range(3):
            q.elevation().box(17.26,11.516+k*.258,.354,8.728-1.511*k,.154,.287,p.brass,cut=.061)
        for k in (-1.,1.):
            q.elevation().box(17.26+k*3.697,5.261,.496,.753,3.13,.446,p.darkport,cut=.276)
            for i in range(6):
                q.box(17.26+k*3.697,-.722,4.207+.426*i,.49,.091,.133,p.lit)


def roof(p):
    """Small zinc-and-walnut loggia over the public counter."""
    q=p.moved(x=BAR_X,y=BAR_Y)
    for side in (-1.,1.):
        for v in (-2.236,1.719):
            pier(q.moved(x=side*3.07,y=v),3.98,.78)
            q.beam((side*3.07,v,2.907),(side*2.153,v,3.916),.14,p.brass)
        q.box(side*3.073,-.262,3.929,.273,5.38,.328,p.wood)
    for i in range(29):
        q.box((i-14)*.234,-.233,3.906,.159,5.412,.257,p.timber,cut=.037)
    q.box(0.,-.213,4.084,6.977,5.503,.229,p.bronze,cut=.251,segments=3)
    q.taper(.0,-.224,4.155,6.978,5.516,.254,[(.0,.0),(.116,.0),(.367,.203)],p.hull,n=4)
    q.box(0.,-2.743,3.852,6.794,.236,.37,p.darkport,cut=.086)
    q.text("SUNDIAL",0.,-2.876,3.852,3.546,.216,p.warm)
    for x in (-2.816,2.816):
        q.box(x,-2.873,3.849,.631,.046,.052,p.lit)
    for x in (-1.83,1.83):
        lamp(q,x,-1.761,3.891,.684,.716)


def railing(p):
    # The east and west edges adjoin the original balcony, and stay open.
    left,right=ENTRANCE_X-W,ENTRANCE_X+W
    for x0,x1 in ((-23.832,left),(right,23.832)):
        run=x1-x0
        x=(x0+x1)*.5
        p.box(x,-TERRACE+.129,.056,run,.294,.214,p.hull)
        p.box(x,-TERRACE+.129,.166,run,.336,.031,p.brass)
        guard(p.moved(x,-TERRACE+.129,yaw=90.),.0,-run*.5,run*.5,.113,timber=True)
    for x in (-23.836,23.836):
        guard(p,x,-TERRACE,-7.078,.113,timber=True)
    for x in (left,right,-23.818,23.818,-2.,-9.8,3.945,-16.8):
        p.box(x,-TERRACE+.156,.683,.439,.41,1.447,p.hull,True,cut=.084)
        p.box(x,-TERRACE+.156,1.354,.509,.48,.154,p.bronze,cut=.073)
        lamp(p,x,-TERRACE+.156,1.953,scale=1.)


def build(p):
    # A continuous top covers three slightly different reveals on the old
    # fascia. At the two ends the height change into the stock stone is 56 mm.
    p.box(.0,-TERRACE*.5,-.124,47.897,TERRACE,.248,p.stone,True)
    p.box(.0,-TERRACE+.17,-.451,47.888,.406,.678,p.hull,True)
    p.box(.0,-TERRACE-.051,-.599,47.873,.092,.154,p.bronze)
    p.box(.0,-TERRACE-.091,-.705,47.873,.087,.051,p.lit)
    for i in range(-11,12):
        p.box(i*2.,-4.22,.002,.021,7.842,.006,p.bronze)
        p.box(i*2.,-8.691,-.824,.281,.175,.511,p.hull)
    for y in (-1.07,-5.54,-7.978):
        p.box(.0,y,.004,47.899,.047,.011,p.brass)
    for i in range(5):
        p.ring(.0,-4.41,.007,2.615-i*.113,2.615-i*.113,.041,.008,p.bronze,96)
    p.label("ATLAS WALK",0.,-4.412,.013,4.184,.436,p.bronze)
    p.box(.0,-.341,.527,23.531,.842,1.054,p.hull,True,cut=.12)
    p.box(.0,-.755,.941,23.425,.041,.079,p.brass)
    p.elevation().box(.0,1.714,.009,23.628,1.448,.194,p.wall,cut=.253,segments=4)
    p.text("THE WORLDS OF HELION",0.,-.142,1.714,14.821,.715,p.bronze)
    orrery(p)
    ribs(p)
    railing(p)
    roof(p)
    display(p,18.761,-2.954)

