"""Load-bearing outer berth, personnel transfer tower and approach beacons."""
from __future__ import annotations

import math

from .dispatch import exchange
from .passage import threshold


def inset(q,w,d):
    q.box(0.,0.,-.022,w-.067,d-.064,.074,q.weathered,cut=.121)
    q.rim(0.,0.,.012,w-.663,d-.644,.031,.205,.013,q.trim)
    # A quarter turn of each recessed handling lug locks a panel down.
    for s in (-1.,1.):
        for t in (-1.,1.):
            x,y = s*(w*.5-.207),t*(d*.5-.21)
            q.drum(x,y,.018,.113,.113,.012,q.tire,8)
            q.drum(x,y,.027,.073,.073,.019,q.steel,6)
            q.box(x,y,.037,.096,.039,.014,q.graphite)


def beacon(p):
    p.taper(0.,0.,0.,1.834,1.82,.216,[(0.,0.),(.76,0.),(1.046,.181)],p.slate,True)
    p.taper(0.,0.,1.036,1.454,1.441,.196,[(0.,0.),(1.224,.238),(1.481,.268)],p.hull,True)
    p.drum(0.,0.,3.16,.368,.368,2.864,p.graphite,12)
    for i in range(5):
        p.drum(0.,0.,2.896+i*.396,.411,.411,.241,p.amber,16)
    p.drum(0.,0.,4.793,.512,.512,.243,p.steel,16)
    p.drum(0.,0.,5.086,.327,.327,.364,p.beacon,16)
    p.drum(0.,0.,5.296,.381,.381,.091,p.slate,16)


def angled_bay(q,w):
    # A self-contained machine bay on the armour below the landing surface.
    q.elevation().box(0.,-3.64,-.041,w,6.259,1.139,q.graphite,cut=.697)
    q.elevation().box(0.,-3.43,.537,w-.752,5.198,.417,q.hull,cut=.556)
    q.elevation().box(0.,-3.29,.839,w-1.514,4.441,.314,q.slate,cut=.612)
    q.elevation().box(0.,-3.48,.987,w-2.12,3.372,.141,q.black,cut=.485)
    for side in (-1.,1.):
        for i in range(4):
            x=side*(w*.5-1.761-i*.976)
            q.box(x,-1.041,-3.819,.615,.154,1.683,q.trim)
            q.box(x,-1.147,-3.14,.414,.073,.157,q.lit if i%3 else q.tire)
        q.beam((side*(w*.5-.078),-.399,-1.048),(side*(w*.5-.078),1.938,-8.19),.794,q.steel)
    for j in range(6):
        q.box(0.,-1.089,-2.497-j*.38,3.989,.232,.168,q.steel)
    q.box(0.,-.944,-1.47,w-2.569,.21,.158,q.amber)


def dock(p):
    """An unobstructed 160 × 90 m landing rectangle inside a clipped apron.

    Aircraft approach from +X. On foot, deck personnel can walk from the
    terminal along the service lane without crossing the ship's envelope.
    """
    p.taper(0.,0.,0.,172.,108.,12.,
            [(-10.419,4.97),(-8.47,2.046),(-5.422,.48),(-2.18,.04),(-.15,0.),(-.043,.0)],p.graphite,True,1)
    # A nominally smooth top, with raised marking layers below 5 cm.
    p.box(0.,0.,-.067,171.884,107.884,.134,p.slate,True,cut=11.966)
    for i in range(21):
        for j in range(13):
            x,y = (i-10)*8.,(j-6)*8.
            if abs(x)+abs(y)>120.:
                continue
            inset(p.moved(x,y),8.,8.)
    p.rim(0.,0.,.022,170.,105.,.425,11.,.022,p.orange,1)
    p.rim(0.,0.,.027,166.,101.,.131,10.,.025,p.hull,1)
    p.rim(0.,0.,.027,160.,90.,.699,8.,.025,p.hull,1)
    p.rim(.0,.0,.049,157.,87.,.262,6.,.016,p.warm,1)
    p.rim(.0,.0,.031,152.,82.,.133,6.,.018,p.orange,1)
    # Offset hull reference circles and centre-of-mass mark.
    for r in (28.6,30.421,37.37,38.44):
        p.ring(.0,.0,.058,r,r,.33,.024,p.hull if r<31. else p.stone,96)
    for i in range(72):
        q = p.moved(yaw=i*5.)
        q.box(33.921,.0,.064,4.607 if i%3 else 5.876,.361,.018,p.amber if i%3==0 else p.orange)
    for s in (-1.,1.):
        p.box(.0,s*11.,.043,89.,.153,.025,p.hull)
        p.box(.0,s*11.986,.047,83.856,.412,.023,p.orange)
        p.box(.0,s*24.342,.041,31.84,.389,.027,p.orange)
        for j in range(14):
            x = (j-6.5)*10.
            p.box(x,s*39.197,.063,6.123,.176,.018,p.hull)
            p.box(x,s*43.876,.059,4.48,.411,.026,p.amber)
            p.box(x,s*48.113,.056,9.176,.716,.019,p.black)
            for k in range(15):
                p.box(x-4.226+.603*k,s*48.10,.071,.397,.467,.022,p.trim)
        for j in range(8):
            beacon(p.moved((j-3.5)*19.,s*51.129))
        for x in (-76.,76.):
            beacon(p.moved(x,s*46.722))
        # Gusseted service ledge inside the safety stripe.
        p.box(.0,s*52.376,.298,147.,.51,.648,p.tire,True)
        p.box(.0,s*52.274,.543,147.,.45,.173,p.orange)
        for j in range(36):
            x = j*4.08-71.4
            p.box(x,s*52.05,.429,2.524,.114,.061,p.warm)
            p.box(x,s*51.996,.665,.173,.174,1.246,p.steel)
        for z in (.898,1.246):
            p.beam((-73.,s*51.998,z),(73.,s*51.998,z),.106,p.steel,n=8)
        for x in (-83.935,83.935):
            beacon(p.moved(x,s*36.21))
            for i in range(22):
                p.moved(x=x,y=s*(3.65+i*1.408),yaw=-32.).box(0.,0.,.051,2.074,.438,.021,p.orange)
        p.moved(x=s*54.,yaw=s*90.).label("02",0.,0.,.082,18.,13.,p.hull)
        p.moved(x=s*54.,yaw=s*90.).label("RIM",0.,-9.859,.076,14.687,3.242,p.orange)
        for i in range(5):
            x = 29.+10.4*i
            p.beam((x+5.068,s*8.306,.067),(x,s*1.81,.067),.654,p.hull,.027)
        p.box(0.,s*1.714,.049,149.,.239,.031,p.cyan)
    p.moved(x=-61.,yaw=90.).label("TRANSFER",.0,7.389,.073,25.,3.244,p.hull)
    p.ring(.0,.0,.067,6.48,6.48,.66,.019,p.hull,40)
    p.box(.0,.0,.077,4.168,.532,.02,p.orange)
    p.box(.0,.0,.077,.532,4.168,.02,p.orange)
    # Deep, open support system below. The trusses converge on the
    # narrower pressure spine and machinery catwalks.
    p.taper(.0,.0,-24.77,159.,67.,14.,[(.0,6.943),(4.81,3.187),(12.117,0.),(14.66,.0)],p.slate,True)
    for s in (-1.,1.):
        q = p.moved(y=s*53.485,yaw=180. if s>0 else 0.)
        for j in range(9):
            angled_bay(q.moved(x=(j-4)*16.),15.264)
        q = p.moved(x=s*85.33,yaw=90. if s>0 else -90.)
        for j in range(5):
            angled_bay(q.moved(x=(j-2)*16.),15.481)
        p.beam((-78.,s*32.,-18.),(78.,s*32.,-18.),2.398,p.trim)
        p.beam((-72.,s*28.561,-22.54),(72.,s*28.561,-22.54),2.982,p.hull)
        for i in range(2):
            y = s*(33.413+i*2.004)
            z = -13.697+2.313*i
            p.beam((-76.,y,z),(76.,y,z),2.208,p.steel,n=12)
        for i in range(10):
            x = (i-4.5)*15.76
            p.beam((x,s*52.,-5.18),(x,s*28.525,-22.546),1.989,p.hull)
            p.beam((x,s*48.,-6.102),(x,s*30.239,-18.763),2.506,p.cobalt)
            p.beam((x,s*49.242,-7.85),(x,s*29.,-22.886),.306,p.warm)
            p.box(x,s*23.829,-21.481,3.431,12.843,5.716,p.trim,cut=.628)
        p.box(0.,s*15.479,-24.744,130.,6.292,2.31,p.graphite,cut=1.216)
        for i in range(7):
            p.box((i-3)*18.412,s*15.479,-25.971,16.532,4.144,1.114,p.hull,cut=.749)


def airlock(p, *, south_wall=None):
    """A clear 3 m door at each end, direct sight of the ship from customs.
    The entry is 2.751 m south of the rail guideway's central datum.
    """
    # Coordinate origin in the centre of the chamber, 8 m east of guideway.
    p.box(0.,0.,-.286,16.,24.,.572,p.slate,True)
    p.box(0.,0.,6.142,16.,24.,.512,p.graphite,True)
    # The west return wall closes the rail channel at the end of the walk.
    for s in (-1.,1.):
        q = p.moved(x=s*7.89,yaw=-s*90.)
        if s<0:
            for i in (-1.,1.):
                q.box(i*7.,.0,2.971,10.,.368,5.942,p.slate,True)
                q.elevation().box(i*7.,2.598,.238,9.731,4.811,.213,p.hull,cut=.39)
                q.elevation().box(i*7.,2.638,.392,8.979,4.014,.161,p.cobalt,cut=.34)
                for j in range(5):
                    q.box(i*(5.27+.815*j),-.514,1.31,.532,.18,1.064,p.trim,cut=.064)
                q.box(i*6.741,-.47,4.367,7.853,.111,.053,p.warm)
            q.elevation().box(0.,4.114,.394,3.963,.711,.136,p.black,cut=.116)
            q.text("GALLERIA",0.,-.472,4.127,2.952,.313,p.warm)
        else:
            for sign in (-1.,1.):
                for i in range(2):
                    x = sign*(4.5+i*5.)
                    q.box(x,.0,.406,5.,.375,.812,p.cobalt,True)
                    q.window(x,.0,2.836,5.,4.16)
                    q.box(x,0.,5.438,5.,.346,1.201,p.hull,True)
                    q.box(x,-.17,.804,4.813,.339,.122,p.steel)
                    q.box(x,-.179,4.894,4.713,.332,.156,p.steel)
                    q.box(x,-.274,4.777,4.28,.168,.078,p.white)
                for x in (2.136,7.,11.766):
                    q.box(sign*x,.0,2.986,.29,.474,5.973,p.graphite,True)
                    q.box(sign*x,-.231,2.201,.198,.174,4.42,p.hull)
                    q.beam((sign*x,-.12,3.94),(sign*(x-.692),-.12,4.962),.256,p.steel)
            q.elevation().box(0.,4.145,.395,3.957,.733,.189,p.black,cut=.079)
            q.text("BERTH  02",.0,-.502,4.136,3.043,.315,p.amber)
        threshold(q)
        q.box(0.,0.,5.422,4.,.29,1.071,p.hull,True)
    for s in (-1.,1.):
        if s>0.:
            exchange.portal(p.moved(x=-1.5,y=11.842))
            continue
        q=p.moved(y=s*11.842,yaw=180.)
        if south_wall is not None:
            south_wall(q)
            continue
        q.box(0.,0.,3.02,16.,.384,6.04,p.graphite,True)
        for j in range(4):
            x = (j-1.5)*4.
            q.elevation().box(x,2.733,.208,3.989,5.289,.152,p.hull,cut=.197)
            q.elevation().box(x,2.621,.327,3.577,4.844,.191,p.steel,cut=.278)
            q.elevation().box(x,2.916,.433,3.271,3.95,.109,p.slate,cut=.271)
        q.elevation().box(0.,4.216,.494,13.592,1.074,.23,p.black,cut=.216)
        q.text("RIM   TRANSFER",0.,-.624,4.219,8.853,.726,p.cyan)
        for i in range(8):
            q.box((i-3.5)*1.968,.254,3.268,1.89,1.03,5.655,p.trim,cut=.209)
    for j in range(8):
        x=(j-3.5)*2.
        p.box(x,0.,5.681,1.896,23.46,.622,p.hull,cut=.244)
        p.box(x,0.,5.397,1.723,20.582,.164,p.trim,cut=.469)
        for s in (-1.,1.):
            for i in range(4):
                y = s*(1.415+i*2.854)
                p.box(x,y,.003,1.96,2.819,.015,p.deck,cut=.133)
                p.box(x,y,5.289,1.452,2.233,.113,p.slate,cut=.242)
                p.rim(x,y,5.188,1.266,2.011,.054,.153,.065,p.white)
    for s in (-1.,1.):
        p.box(.0,s*1.411,.013,16.,.142,.015,p.orange)
        p.box(.0,s*1.722,.016,16.,.041,.019,p.cyan)
        for x in (-5.,-1.,3.):
            p.beam((x,s*.311,.014),(x-1.187,s*.794,.014),.137,p.stone,.008)
    p.taper(.0,.0,-14.9,18.4,30.,3.,[(0.,2.351),(6.,.572),(13.,0.),(14.641,.0)],p.graphite,True)
    # Robotic control stack. Entire tower remains west of the flight box.
    p.taper(0.,0.,6.286,17.626,27.839,2.639,[(0.,0.),(3.274,0.),(4.83,1.183)],p.hull,True)
    p.taper(0.,0.,10.638,13.713,23.181,1.291,[(0.,.41),(6.631,.164),(9.118,1.539)],p.cobalt,True)
    p.taper(0.,0.,19.031,19.121,27.416,2.432,[(0.,2.276),(1.981,0.),(5.53,0.),(6.861,.901)],p.slate,True)
    p.rim(.0,.0,20.749,19.222,27.495,.422,2.461,.181,p.amber)
    p.rim(.0,.0,24.316,19.232,27.515,.403,2.468,.244,p.hull)
    for s in (-1.,1.):
        q = p.moved(x=s*9.489,yaw=s*90.)
        q.elevation().box(0.,8.318,.0,21.476,2.796,1.874,p.slate,cut=.324)
        q.elevation().box(0.,8.346,1.034,20.498,2.417,.553,p.black,cut=.163)
        q.text("02  OUTER  BERTH",0.,-1.353,8.346,16.989,1.592,p.amber)
        for j in range(14):
            x=(j-6.5)*1.557
            q.elevation().box(x,22.744,.13,1.443,2.268,.343,p.darkport,cut=.096)
            q.box(x,-.316,22.199,1.215,.041,.277,p.lit if (j%4)!=2 else p.black)
        for i in range(9):
            x=(i-4)*2.394
            q.box(x,2.178,15.075,1.721,1.226,5.691,p.hull,cut=.315)
            q.box(x,1.682,13.481,.771,.914,1.141,p.bronze,cut=.133)
    for x in (-5.,5.):
        p.drum(x,8.,27.,2.178,2.178,3.343,p.graphite,16)
        p.drum(x,8.,29.,1.771,1.771,.762,p.hull,16)
        p.drum(x,8.,32.,.236,.236,5.62,p.steel,10)
        p.drum(x,8.,34.91,.278,.278,.344,p.beacon,10)

