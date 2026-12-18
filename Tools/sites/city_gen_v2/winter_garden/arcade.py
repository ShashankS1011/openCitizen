"""The market sits beside the west greenhouse, open to both road and rear street."""
from __future__ import annotations

import math

from ..capital import elevator
from ..capital.motifs import balustrade,corner,navigation,sign
from .plan import BASE, CAR_X, CAR_Y, ENTRY, FLOORS, PARK, RAMP_X, RAMP_Y, SILL, SKY, STREET

LEFT=17.098
RIGHT=39.913
FRONT=-9.661
BACK=14.823
W=RIGHT-LEFT
CX=(RIGHT+LEFT)*.5
RISERS=22
TREAD=.337
START=-3.921
END=START+RISERS*TREAD
UP=34.757
DOWN=37.612
MIDDLE=(PARK+BASE)*.5
RECEPTION=(23.271,-2.116,BASE)


def approach(p):
    # Widen every lower step in all directions. Sidewalk users should
    # never have to climb the full 53 cm terrace change in one step.
    for x,y in ((RAMP_X,RAMP_Y),(ENTRY,RAMP_Y-.032)):
        for i in range(3):
            z=STREET+(BASE-STREET)*(i+1)/3.
            width=4.412+(2-i)*.897
            edge=y-(3-i)*.524
            back=-14.217
            bottom=STREET-.064
            p.box(x,(edge+back)*.5,(z+bottom)*.5,width,back-edge,z-bottom,p.stone,True,cut=.31,segments=2)
            p.box(x,edge+.034,z-.006,width-.62,.089,.019,p.brass)
            p.box(x,edge-.006,z-.061,width-.771,.018,.042,p.graphite)
            for side in (-1.,1.):
                p.box(x+side*(width*.5-.494),edge-.018,z-.054,.248,.038,.033,p.warm)
        for a in (-1.,1.):
            q=p.moved(x+a*2.453,y+.479,BASE)
            q.drum(.0,.0,.139,.197,.197,.381,p.bronze,12,True)
            q.drum(.0,.0,.641,.119,.119,.713,p.graphite,12,True)
            q.drum(.0,.0,.989,.128,.128,.165,p.warm,12)
            q.drum(.0,.0,1.093,.146,.146,.076,p.brass,12)


def slab(p,z,upper=False):
    """A real cut through each slab for the lift and the gallery stair."""
    def span(a,b,c,d):
        h=.283 if z>BASE else .178
        p.box((a+b)*.5,(c+d)*.5,z-h*.5,b-a,d-c,h,p.stone,True)
        if z>BASE:
            p.box((a+b)*.5,(c+d)*.5,z-h-.073,b-a,d-c,.141,p.plaster,True)
    limit=BACK if z<SKY else 13.16
    edge=FRONT if z<SKY else -12.313
    west=LEFT if z<SKY else -16.293
    east=RIGHT
    span(west,CAR_X-2.18,edge,limit)
    span(CAR_X-2.18,CAR_X+2.18,edge,SILL)
    span(CAR_X-2.18,CAR_X+2.18,2.039,limit)
    if upper:
        span(CAR_X+2.18,UP-1.284,edge,limit)
        span(UP-1.284,DOWN+1.258,edge,START)
        span(UP-1.284,DOWN+1.258,END+1.841,limit)
        span(DOWN+1.258,east,edge,limit)
    else:
        span(CAR_X+2.18,east,edge,limit)
    # Narrow brass border at the visible edge, with floor lamps facing down.
    p.box((east+west)*.5,edge-.041,z-.165,east-west,.112,.309,p.bronze,True)
    p.box((east+west)*.5,edge-.103,z-.202,east-west,.042,.039,p.warm)
    p.box((east+west)*.5,limit-.021,z-.112,east-west,.097,.191,p.bronze)
    for x in (west,east):
        p.box(x,(limit+edge)*.5,z-.163,.135,limit-edge,.31,p.bronze)
    # Concourse paving leads from each stair to the respective destination.
    if z<SKY:
        for x in (ENTRY,RAMP_X):
            edge=FRONT if z>BASE else -14.37
            for side in (-1.,1.):
                v=x+1.12*side
                p.box(v,(edge-2.621)*.5,z+.005,.066,-2.621-edge,.009,p.bronze)
                for i in range(4):
                    p.box(v,-3.011-i*1.971,z+.009,.071,.41,.012,p.warm)
        for side in (-1.,1.):
            p.box(25.515,-6.39+side*1.04,z+.006,10.971,.042,.011,p.bronze)
    if z==BASE:
        p.box(CX,(FRONT-14.514)*.5,BASE-.054,W,FRONT+14.514,.108,p.stone,True)
        for x in (RAMP_X,ENTRY):
            p.box(x,-14.479,BASE-.064,4.511,.269,.134,p.stone,True)


def stair(p):
    """Two opposing 22-riser runs, 7.361 m total, joined by a broad landing."""
    step=(PARK-BASE)/(2*RISERS)
    for i,x in enumerate((UP,DOWN)):
        z0=BASE if i==0 else MIDDLE
        sense=1. if i==0 else -1.
        y0=START if i==0 else END
        for j in range(RISERS):
            z=z0+step*(j+1)
            y=y0+sense*TREAD*(j+.5)
            p.box(x,y,z-.134,2.548,TREAD+.001,.268,p.stone,True)
            p.box(x,y-sense*.129,z-.012,2.541,.052,.034,p.brass)
            if j%2==0:
                for a in (-1.,1.):
                    p.box(x+a*1.046,y-sense*.171,z-.074,.217,.017,.047,p.warm)
        for sign_ in (-1.,1.):
            xx=x+sign_*1.192
            a=(xx,y0,z0+.063)
            b=(xx,y0+sense*TREAD*RISERS,z0+step*RISERS+.063)
            balustrade(p,a,b,True,steps=True)
            p.beam((xx,y0,z0-.155),(xx,b[1],b[2]-.218),.143,p.graphite,.201)
        p.beam((x,y0,z0-.191),(x,b[1],b[2]-.211),2.312,p.wood,.092)
    centre=(UP+DOWN)*.5
    p.box(centre,END+.92,MIDDLE-.182,5.412,1.84,.364,p.stone,True)
    for x in (UP-1.186,DOWN+1.186):
        balustrade(p,(x,END,MIDDLE),(x,END+1.74,MIDDLE))
    balustrade(p,(UP-1.186,END+1.736,MIDDLE),(DOWN+1.186,END+1.736,MIDDLE))
    for x in (UP-1.316,DOWN+1.307):
        balustrade(p,(x,START+.016,PARK),(x,END+1.879,PARK))
    balustrade(p,(UP-1.316,END+1.882,PARK),(DOWN+1.307,END+1.882,PARK))
    balustrade(p,(UP-1.316,START-.057,PARK),(UP+1.288,START-.057,PARK))
    for x in (UP,DOWN):
        corner(p,x,END+1.369,BASE,MIDDLE-.371,.667)
    # The space beneath this stair is a closed servicing cupboard.
    for x in (UP,DOWN):
        p.box(x,END+.187,BASE+1.222,2.52,1.712,2.444,p.graphite,True)
        for i in range(6):
            p.box(x,END+1.042,BASE+.53+.259*i,1.961,.061,.092,p.bronze)


def frame(p):
    approach(p)
    slab(p,BASE)
    slab(p,PARK,True)
    stair(p)
    for x in (LEFT+.342,22.163,27.046,32.887,RIGHT-.355):
        for y in (FRONT+.36,BACK-.403):
            corner(p,x,y,BASE,PARK-.329,.814)
            corner(p,x,y,PARK,PARK+5.462,.654)
        for y in (4.29,9.571):
            if 27.<x<34.:continue
            corner(p,x,y,BASE,PARK-.334,.751)
    # A projecting marquise above both street portals.
    p.box(CX,-11.48,BASE+4.961,W+1.916,3.988,.201,p.graphite,True,cut=1.31,segments=5)
    p.rim(CX,-11.48,BASE+4.894,W+2.037,4.083,.112,1.341,.364,p.brass,5)
    for j in range(46):
        x=CX+(j-22.5)*.477
        p.box(x,-11.559,BASE+4.781,.181,3.376,.196,p.timber)
    for x in (RAMP_X,ENTRY):
        q=p.moved(x,-13.14,BASE+4.403)
        title="FLOWER MARKET" if x==RAMP_X else "GARDEN LIFT"
        sign(q,title,6.051,.977)
        for side in (-1.,1.):
            q.beam((side*2.216,2.987,.498),(side*1.189,.0,.447),.116,p.steel)
            q.box(side*1.343,1.832,.221,.118,2.708,.111,p.warm)
    for z in (BASE,PARK):
        # Repeating slatted cornice, with actual clear gaps under it.
        p.box(CX,FRONT+.54,z+5.205,W,.821,.711,p.plaster)
        for i in range(38):
            p.box(CX+(i-18.5)*.578,FRONT+.061,z+5.178,.439,.144,.593,p.timber)
        p.box(CX,FRONT+.043,z+4.791,W+.166,.241,.069,p.warm)
        for x in (RAMP_X,ENTRY):
            p.ring(x,-6.227,z+4.691,1.31,1.276,.09,.042,p.brass,28)
            p.ring(x,-6.227,z+4.664,1.287,1.258,.056,.026,p.white,28)
            for a in (-1.,1.):
                p.beam((x+a,-6.227,z+4.691),(x+a,-6.227,z+(5.521 if z==PARK else 6.99)),.023,p.steel)
    for y in (FRONT+.108,BACK-.104):
        balustrade(p,(LEFT+.18,y,PARK),(RIGHT-.174,y,PARK),True)
    for x in (LEFT+.089,RIGHT-.09):
        balustrade(p,(x,FRONT+.18,PARK),(x,BACK-.16,PARK))
    # Plant room floor above the indoor balcony, leaving the entire shaft open.
    for x in (22.116,36.042):
        w=9.823 if x<27. else 7.564
        p.box(x,2.377,PARK+5.647,w,24.134,.492,p.graphite,True)
        p.box(x,2.377,PARK+5.372,w-.159,23.881,.16,p.linen)
    p.box(29.633,-6.131,PARK+5.645,6.264,6.982,.483,p.graphite,True)
    p.box(29.633,8.379,PARK+5.645,6.264,12.211,.483,p.graphite,True)


def shaft(p):
    elevator.shaft(p,origin=(CAR_X,CAR_Y,.0,.0),floors=FLOORS,title="GARDEN")
    for i in range(10):
        z=13.506+i*4.131
        p.box(CAR_X,2.126,z,4.669,.27,.201,p.brass,True)
        p.box(CAR_X,2.266,z+.007,3.976,.051,.067,p.warm)
        for side in (-1.,1.):
            x=CAR_X+side*2.433
            p.box(x,.16,z,.373,4.141,.175,p.steel,True)
            p.box(x+side*.198,.16,z+.039,.06,4.134,.041,p.warm)
            p.beam((x,.16,z),(x+side*1.06,.16,z+1.563),.164,p.bronze)




LOBBY=.52
HOST=(.0,-2.164,LOBBY)
SOUTH=-16.578
LIP=-13.761


def conservatory(p):
    """Recover the old lobby. Its deck is 52 cm above the tower origin."""
    # Below it the terrace is at +.14m and road sidewalk at -.39m, with
    # an existing lamp in front of the door. Set every rise back far
    # enough to let someone on either side of the column walk up freely.
    for i in range(5):
        z=STREET+(LOBBY+.012-STREET)*(i+1)/5.
        a=SOUTH+(LIP-SOUTH)*i/5.
        b=LIP+.431
        w=5.518+(4-i)*.463
        p.box(.0,(a+b)*.5,(z+STREET-.09)*.5,w,b-a,z-STREET+.09,p.stone,True,cut=.193,segments=4)
        p.box(.0,a+.038,z-.012,w-.46,.086,.031,p.brass)
        p.box(.0,a-.007,z-.097,w-.57,.019,.047,p.bronze)
        for side in (-1.,1.):
            p.box(side*(w*.5-.486),a-.018,z-.079,.331,.04,.049,p.warm)
    p.box(.0,-14.767,4.672,10.857,3.526,.244,p.bronze,True,cut=.833,segments=6)
    p.rim(.0,-14.767,4.751,10.96,3.743,.081,.872,.273,p.fabric,6)
    for x in (-3.177,3.177):
        p.box(x,-13.93,2.361,.379,.581,4.327,p.timber,True,cut=.099)
        p.beam((x,-14.061,3.146),(x,-15.761,4.53),.161,p.bronze)
        p.box(x,-14.243,2.344,.052,.029,2.203,p.warm)
    for i in range(16):
        p.box((i-7.5)*.593,-14.857,4.474,.241,2.746,.161,p.wood)
    sign(p.moved(.0,-16.713,4.619),"HYDRO DOME",6.728,.914,p.fabric)
    for side in (-1.,1.):
        q=p.moved(side*4.079,-16.544,4.651)
        navigation(q,"01",.618)
        # Recover the existing landing, display real glazing and copper
        # light fins on the flanks, keeping the lobby portal untouched.
        q=p.moved(side*9.113,-13.233,.0)
        for j in range(4):
            x=(j-1.5)*3.117
            q.box(x,.0,2.473,.25,.321,4.863,p.bronze,True)
            q.box(x,-.182,2.484,.051,.041,3.937,p.brass)
            q.beam((x,.0,4.873),(x,-.976,7.672),.244,p.bronze)
            q.beam((x,-.976,7.618),(x,1.478,10.931),.244,p.bronze)
            q.box(x,-.974,7.667,.562,.453,.293,p.sand)
        for z,y in ((1.117,.0),(4.462,.0),(7.654,-1.),(10.879,1.406)):
            q.box(.0,y,z,10.539,.678,.253,p.plaster,cut=.199)
            q.box(.0,y-.386,z-.023,10.193,.108,.078,p.warm)
    # Raise the original curved reception to a comfortable height. A
    # hollow edge leaves the original drawer and terminal mesh intact.
    def edge(t,r):
        return (math.sin(t)*r,.98-math.cos(t)*r)
    for i in range(16):
        a,b=[math.radians(-28.+k*3.5) for k in (i,i+1)]
        for r,z,width,h,mat in ((4.38,1.462,1.017,.132,p.sand),
                (4.363,1.317,.932,.167,p.wood),(4.921,1.171,.055,.548,p.timber),
                (4.955,1.323,.029,.044,p.warm),(4.935,.915,.045,.044,p.brass)):
            u,v=edge(a,r),edge(b,r)
            p.beam((*u,z),(*v,z),width,mat,h,mat in (p.wood,p.sand))
    for side in (-1.,1.):
        x=1.386*side
        q=p.moved(x,-3.142,1.528,yaw=side*17.)
        q.box(.0,.0,.041,.594,.385,.082,p.graphite,cut=.066,segments=3)
        q.box(.0,.0,.147,.108,.11,.184,p.bronze)
        q.box(.0,.0,.299,.621,.063,.324,p.wood)
        q.box(.0,-.043,.299,.576,.033,.287,p.cobalt)
        q.text("01",.0,-.065,.299,.397,.19,p.white)
    # Roof halo and service sign bridge the old water planter bays.
    sign(p.moved(.0,-.868,3.786),"SEED ARCHIVE",5.671,.724,p.fabric)
    for side in (-1.,1.):
        p.beam((side*2.119,-.868,3.821),(side*2.119,-.868,11.934),.049,p.bronze)
    for x in (-4.777,4.777):
        p.ring(x,-6.768,4.866,1.323,1.323,.093,.101,p.timber,36)
        p.ring(x,-6.768,4.819,1.288,1.288,.077,.049,p.warm,36)
        for a in (-1.,1.):
            p.box(x+a*1.143,-6.768,8.277,.058,.059,6.813,p.bronze)

