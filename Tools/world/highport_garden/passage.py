"""Pressure vestibule, skyway wayfinding, rim train choices and upper walk."""
from __future__ import annotations

import math
from . import plan as a
from .motifs import plaque,sprig,tile,guard,pendant
from ..orbital_decks.passage import threshold


def throat(p):
    threshold(p)
    # The fascia is open on both sides of the pressure seal.
    for s in (-1,1):
        f=p.moved(yaw=180. if s>0 else 0.)
        q=f.moved(y=-.377,z=3.409)
        q.text("GLASSHOUSE" if s>0 else "RIM SHUTTLE",.0,.0,.0,2.534,.193,p.white)
        q=f.moved(y=-.393,z=4.262)
        q.text("NIGHT  MAIL" if s>0 else "GALLERIA   BERTH 02",.0,.0,.0,2.141,.193,p.warm)
        sprig(q.moved(-1.413),.175,p.warm,p.white)
        sprig(q.moved(1.413),.175,p.warm,p.white)
    w=a.HALF
    for sign in (-1.,1.):
        s=sign*(2.+w)*.5
        p.box(s,-.291,2.687,w-2.,.457,5.377,p.slate,True)
        p.box(s,-.18,2.553,w-2.,.323,4.962,p.hull,True)
        p.box(sign*w*.959,-3.15,.326,.317,5.836,.657,p.slate,True)
        p.box(sign*w*.944,-3.16,.651,.438,5.886,.132,p.wood,True)
        p.box(sign*w,-3.18,4.838,.253,5.919,.696,p.hull,True)
        q=p.moved(sign*w,-3.254,yaw=90.)
        q.window(.0,.0,2.593,5.904,3.91)
        q.box(.0,.0,2.382,5.871,.099,.137,p.brass)
        for y in (-.545,-2.235,-3.966,-5.846):
            p.box(sign*(w-.04),y,2.691,.367,.179,4.252,p.steel,True)
            p.box(sign*(w-.156),y,2.525,.227,.071,3.774,p.bronze)
            p.box(sign*(w-.117),y+.211,4.642,.127,.049,1.121,p.warm)
            p.beam((sign*(w-.247),y,3.488),(sign*1.813,y,4.776),.213,p.hull)
            p.beam((sign*(w-.311),y,3.426),(sign*1.786,y,4.648),.076,p.brass)
    p.box(.0,-a.NECK*.5,-.242,w*2+.177,a.NECK+.034,.483,p.slate,True)
    p.box(.0,-a.NECK*.5,.0,w*2-.113,a.NECK-.003,.021,p.stone)
    p.box(.0,-a.NECK*.5,.012,2.642,a.NECK-.178,.014,p.fabric,cut=.172)
    for s in (-1.,1.):
        p.box(s*1.397,-a.NECK*.5,.018,.077,a.NECK-.21,.021,p.brass)
        p.box(s*2.581,-a.NECK*.5,.016,.057,a.NECK-.096,.017,p.warm)
        p.beam((s*2.457,-.012,-1.652),(s*2.457,-6.347,-1.447),.527,p.graphite,.663)
        p.beam((s*1.815,-.034,-.823),(s*1.815,-6.297,-.823),.449,p.cobalt,n=10)
        p.box(s*2.546,-a.NECK*.5,-.976,.293,a.NECK,1.093,p.steel)
    p.box(.0,-a.NECK*.5,5.199,w*2+.157,a.NECK+.017,.434,p.graphite,True)
    for i in range(13):
        x= (i-6)*.389
        p.box(x,-a.NECK*.5,4.943,.219,a.NECK-.113,.273,p.timber,cut=.036)
    for i in range(5):
        y=-.461-i*1.294
        p.box(.0,y,4.75,4.886,.183,.128,p.bronze)
        p.box(.0,y,4.641,2.493,.129,.081,p.warm)
    for s in (-1,1):
        p.box(s*1.453,-3.,5.396,2.657,5.413,.315,p.hull,cut=.185)
        p.box(s*1.453,-3.,5.603,2.414,5.128,.181,p.slate,cut=.182)
        p.box(s*.511,-3.,5.703,.119,3.343,.051,p.cyan)
    # A much wider second arch opens into the high orchard.
    u=p.moved(y=-a.NECK)
    u.box(.0,.0,6.188,2*w+.148,.481,2.757,p.hull,True)
    u.box(.0,.036,5.386,2*w,.54,.484,p.cobalt)
    for s in (-1.,1.):
        u.box(s*(w-.112),.0,2.414,.35,.487,4.933,p.graphite,True)
        u.box(s*(w-.344),.0,2.141,.147,.512,4.246,p.brass)
        u.beam((s*(w-.322),.0,3.541),(s*1.693,.0,4.84),.287,p.slate,.582)
        u.beam((s*(w-.422),.0,3.494),(s*1.646,.0,4.728),.104,p.warm)
    plaque(u.moved(y=.384,z=4.314,yaw=180.),"NIGHT MAIL",3.693,.617,p.cobalt,True,"BALCONY     VIA EITHER STAIR")
    plaque(u.moved(y=-.393,z=4.394),"SHUTTLE",3.813,.611,p.cobalt,True,"WEST GALLERIA     EAST BERTH 02")
    for s in (-1.,1.):
        u.box(s*1.447,.289,4.643,.073,.113,.767,p.steel)
        u.box(s*1.447,-.289,4.666,.073,.113,.767,p.steel)


def platform(p):
    """Paired wayfinding on each platform, outside the old door leaves."""
    for s in (-1.,1.):
        q=p.moved(s*2.542,-.247,2.047)
        tile(q,1.656,1.013,p.brass,p.darkport,.069,.107)
        q.text("RIM   01",.0,-.059,.326,1.337,.138,p.warm)
        q.box(.0,-.059,.051,1.123,.01,.031,p.hull)
        for i,label in enumerate(("WEST","GARDEN","EAST")):
            x=(i-1)*.516
            q.elevation().drum(x,.051,.073,.049,.049,.035,p.amber if i==1 else p.cyan,12)
            q.text(label,x,-.081,-.111,.419,.067,p.linen)
        q.text("CHOOSE ON BOARD",.0,-.074,-.327,1.374,.108,p.white)


def selector(p):
    """Mounted to the brass cross rail inside the car. All three keys
    face the open doors and fall within the seated player's reach."""
    q=p.moved(y=a.FACE+.137,z=a.CAPTION)
    tile(q,1.762,.685,p.bronze,p.darkport,.111,.117)
    q.box(.0,.0,.0,1.701,.156,.663,-1,True,cut=.041)
    q.box(.0,-.083,.018,1.163,.026,.027,p.brass)
    for i,label in enumerate(("GALLERIA","GARDEN","BERTH 02")):
        x=(i-1)*a.BTN
        q.text(label,x,-.081,.222,.445,.074,p.linen)
        q.elevation().drum(x,.0,.087,.128,.128,.062,p.steel,16)
        q.elevation().drum(x,.0,.116,.099,.099,.034,p.cobalt if i!=1 else p.fabric,16)
        if i==1:
            sprig(q.moved(x,-.137),.083,p.warm,p.linen)
        else:
            sign=i-1
            q.box(x,-.137,.0,.123,.016,.019,p.cyan)
            for v in (-1.,1.):
                q.beam((x+sign*.062,-.137,.0),(x+sign*.02,-.137,.042*v),.016,p.cyan)
        q.text(("WEST","GLASSHOUSE","EAST")[i],x,-.081,-.207,.464,.051,p.warm if i==1 else p.white)
    for x in (-.737,.737):
        q.drum(x,.045,-.411,.039,.039,.438,p.bronze,10)
        q.elevation().drum(x,-.533,.0,.071,.071,.136,p.steel,10)


def stair(p):
    """Open stringer of the Night Mail counter. Exact 170 mm rises.
    Continuous collision strips beneath the handrail prevent falling between posts.
    """
    for i in range(1,25):
        y,z=a.foot(i)
        p.box(.0,y,z-.101,a.WIDTH,a.CADENCE,.202,p.slate,True)
        p.box(.0,y,z-.022,a.WIDTH-.031,a.CADENCE,.051,p.timber)
        p.box(.0,y+.137,z-.013,a.WIDTH-.06,.059,.046,p.brass)
        p.box(.0,y+.165,z-.078,a.WIDTH-.161,.023,.024,p.warm)
        if i%4==0:
            for s in (-1.,1.):
                p.box(s*.851,y-.013,z+.009,.195,.09,.011,p.steel,cut=.026)
    mid=a.TAIL-a.FLIGHT-a.LANDING*.5
    p.box(.0,mid,a.LAND*.5-.154,a.WIDTH,a.LANDING,.308,p.graphite,True)
    p.box(.0,mid,a.LAND*.5-.024,a.WIDTH-.015,a.LANDING,.052,p.timber)
    for s in (-1.,1.):
        x=s*(a.WIDTH*.5-.047)
        for j in range(2):
            y=a.TAIL-j*(a.FLIGHT+a.LANDING)
            z=j*a.LAND*.5
            for rise in (-.233,1.079,.999):
                p.beam((x,y,z+rise),(x,y-a.FLIGHT,z+rise+a.LAND*.5),.143 if rise<0 else .102,
                       p.bronze if rise<0 else p.wood if rise>1. else p.brass)
            p.beam((x,y,z+.517),(x,y-a.FLIGHT,z+a.LAND*.5+.517),.093,-1,1.11,True)
            p.beam((x,y,z+.313),(x,y-a.FLIGHT,z+a.LAND*.5+.313),.043,p.steel)
            p.beam((x,y,z+.578),(x,y-a.FLIGHT,z+a.LAND*.5+.578),.043,p.steel)
            for k in range(7):
                q=y-a.FLIGHT*k/6
                h=z+a.LAND*.5*k/6
                p.drum(x,q,h+.398,.045,.045,1.357,p.brass if k%3 else p.steel,8)
                p.drum(x,q,h+.91,.064,.064,.092,p.bronze,8)
            if j==0:
                p.box(x,mid,a.LAND*.5+.524,.107,a.LANDING,1.077,-1,True)
                for h in (-.234,.313,.578,.999,1.079):
                    p.box(x,mid,a.LAND*.5+h,.104,a.LANDING,.101,p.wood if h>1. else p.brass)
        p.box(x,mid,.884,.207,.472,1.776,p.slate,True,cut=.093)
        p.box(x,mid,1.652,.247,.512,.212,p.bronze)
        p.box(x,mid,.176,.249,.518,.28,p.graphite)
        p.drum(x,a.TAIL,.581,.091,.091,1.151,p.bronze,12)
        p.drum(x,a.TAIL,1.156,.126,.126,.097,p.warm,12)
        for y,z in ((a.HEAD,3.959),(a.TAIL,.093)):
            p.box(x,y,z,.178,.173,.417,p.bronze,cut=.056)
    # There is no artificial wall under the upper flight. Low triangular
    # sections beneath the lower run are filled with a seed bank cabinet.
    p.box(.0,a.TAIL-2.927,.29,a.WIDTH-.191,2.143,.581,p.wood,True)
    p.box(.0,a.TAIL-3.391,.821,a.WIDTH-.213,1.222,.517,p.steel,True)
    p.box(.0,a.TAIL-1.358,.143,a.WIDTH-.278,.986,.286,p.bronze,True)
    p.box(.0,mid,.795,a.WIDTH-.198,a.LANDING,1.59,p.wood,True)
    for s in (-1.,1.):
        u=p.moved(s*1.031,mid,.876,yaw=s*90.)
        for i in range(3):
            for j in range(4):
                x,y=(i-1)*.392,(j-1.5)*.247
                u.elevation().box(x,y,.045,.35,.216,.122,p.timber,cut=.017)
                u.elevation().box(x,y,.117,.139,.049,.039,p.brass,cut=.01)


def balcony(p):
    """Rear overlook. Garden side is open, solid access through both stair heads."""
    y0=a.HEAD
    y1=-31.15
    width=17.22
    p.box(.0,(y0+y1)*.5,a.LAND-.154,width,y0-y1,.308,p.graphite,True)
    p.box(.0,(y0+y1)*.5,a.LAND-.012,width-.031,y0-y1,.034,p.stone)
    maxx=5.872
    p.box(.0,-33.103,a.LAND-.154,2*maxx,3.906,.308,p.graphite,True)
    p.box(.0,-33.103,a.LAND-.012,2*maxx-.024,3.906,.034,p.stone)
    for j in range(2):
        y=-26.522-j*4.255
        p.box(.0,y,a.LAND+.011,16.717,.054,.013,p.brass)
        p.box(.0,y-.123,a.LAND+.011,16.717,.021,.013,p.slate)
        p.box(.0,y,a.LAND-.364,17.051,.451,.211,p.hull)
        p.box(.0,y,a.LAND-.469,16.788,.134,.101,p.bronze)
    for x in (-5.57,5.57):
        p.box(x,-30.614,a.LAND+.017,.067,8.342,.015,p.brass)
        p.box(x,-30.614,a.LAND-.324,.241,8.273,.309,p.bronze)
        for y in (-26.863,-30.576):
            p.drum(x,y,1.876,.233,.233,3.78,p.graphite,12,True)
            p.drum(x,y,.321,.324,.324,.627,p.bronze,12,True)
            p.drum(x,y,3.513,.341,.341,.446,p.hull,12)
            p.drum(x,y,3.233,.293,.293,.127,p.warm,12)
            for s in (-1.,1.):
                p.beam((x,y,2.877),(x+s*1.287,y,3.848),.197,p.steel)
        guard(p.moved(x*1.044,-33.121,a.LAND,90.),3.907)
    guard(p.moved(.0,y0-.071,a.LAND),12.172)
    guard(p.moved(.0,-34.986,a.LAND),maxx*2)
    for s in (-1.,1.):
        guard(p.moved(s*8.549,(y0+y1)*.5,a.LAND,90.),4.874)
        guard(p.moved(s*7.217,y1+.052,a.LAND),2.646)
        q=p.moved(s*3.883,-28.493,2.894)
        pendant(q,.891,.278)
        q=p.moved(s*3.118,-32.673,2.946)
        pendant(q,.826,.315)
    # Platform ledger and painted name fascia face the arriving visitor.
    plaque(p.moved(.0,y0+.177,a.LAND-.254,yaw=180.),"NIGHT  MAIL",6.718,.796,p.cobalt,True)
    for x in (-4.15,4.15):
        q=p.moved(x,y0+.124,a.LAND-.227,yaw=180.)
        q.elevation().drum(.0,.0,.0,.431,.431,.211,p.bronze,16)
        q.elevation().drum(.0,.0,.118,.377,.377,.069,p.fabric,16)
        sprig(q.moved(y=-.162),.337,p.warm,p.linen)
    for x in (-a.STAIR,a.STAIR):
        plaque(p.moved(x,a.TAIL-1.136,3.846,180.),"POST      02" if x<0 else "SKY DECK",2.583,.414,p.cobalt,True)
        for s in (-1,1):
            h=5.247
            p.drum(x+s*1.062,a.TAIL-1.136,4.027+h*.5,.033,.033,h,p.brass,8)


