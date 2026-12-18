"""Mos Karran waterworks and the compact salvage hoist.

The existing V4 cistern and M4 industrial shaft are static shells. A moving
car needs a load-bearing floor. The reservoir above the market is also
visited from outside, so that specific building gets a continuous, pierced
shell with a real headhouse and a shaft integrated into all four levels.
"""
from __future__ import annotations

import math

from ..waterfront_mesh import oval
from .medina import rosette


CENTER = 2.423       # x and y of cab in building-local metres
D = 3.6              # vertical distance between adjacent stops
HALF = 1.37          # clear shaft half-width (car 1.317 m including rails)
R = 4.243            # existing envelope
P = R-.132
W = R*2.
H = D*4.
CAB = "pp01_salvage_car"
SHUTTER = "pp01_roller"
TOWER = "pp01_wellhouse"


def car(p):
    p.box(0.,0.,-.087,2.634,2.634,.174,p.tire,True,.032)
    p.box(0.,0.,2.897,2.634,2.634,.164,p.graphite,True,.032)
    p.box(0.,-.013,-.022,2.352,2.36,.051,p.deck,cut=.084)
    for side in (-1.,1.):
        p.box(0.,side*1.11,.006,2.151,.026,.008,p.brass)
        p.box(side*1.105,0.,.006,.027,2.178,.008,p.brass)
    for a in (-.63,-.214,.214,.63):
        p.box(0.,a,.005,2.11,.014,.006,p.tire)
    for yaw in (0.,90.,270.):
        # Scribed wood, relief panels, punched vents and a brass rail.
        r=p.moved(yaw=yaw)
        r.box(0.,1.263,1.411,2.60,.104,2.83,p.tire,True)
        for x in (-.782,0.,.782):
            r.box(x,1.196,1.849,.755,.045,1.547,p.bronze,cut=.018)
            r.box(x,1.173,1.849,.718,.026,1.511,p.woodgrain,cut=.011)
            if yaw or x:
                for k in range(5):
                    r.box(x,1.152,2.491-k*.051,.455,.031,.024,p.black)
            r.box(x,1.174,.46,.737,.064,.695,p.deck,cut=.01)
            r.box(x,1.123,.867,.046,.198,.074,p.tire)
        r.beam((-1.076,1.044,.88),(1.076,1.044,.88),.049,p.brass,n=12)
        for z in (.095,1.035,2.601,2.751):
            r.box(.0,1.164,z,2.362,.086,.059,p.bronze)
        r.box(.0,1.171,2.677,2.323,.035,.031,p.lit)
        for x in (-1.113,1.113):
            r.box(x,1.113,1.415,.169,.169,2.84,p.tire,cut=.021)
            r.box(x,1.033,1.874,.031,.025,1.031,p.lit)
    p.box(0.,0.,2.806,1.662,1.662,.047,p.steel,cut=.18)
    p.box(0.,0.,2.773,1.476,1.476,.038,p.lit,cut=.156)
    for i in range(-2,3):
        p.box(i*.27,0.,2.744,.054,1.51,.027,p.tire)
    for side in (-1.,1.):
        p.box(side*1.195,-1.204,1.429,.211,.163,2.838,p.tire,True)
        p.box(side*1.17,-1.104,1.395,.088,.041,2.739,p.brass)
    p.box(.0,-1.239,2.717,2.412,.15,.242,p.tire,True)
    p.box(.0,-1.147,2.692,1.286,.044,.032,p.amber)
    # Enamel maker's mark, arrow inlay and dim analog indicator.
    panel=p.moved(0.,1.116,1.648)
    panel.elevation().box(0.,0.,-.008,.562,.872,.089,p.tire,cut=.038)
    panel.elevation().box(0.,0.,.043,.508,.825,.023,p.fabric,cut=.025)
    rosette(panel,.0,-.069,.121,.238,p.brass,p.fabric)
    panel.text("KARRAN",0.,-.067,-.16,.369,.087,p.lit)
    panel.text("FREIGHT",0.,-.067,-.281,.387,.054,p.wall)
    # Small selector with battened sides where the round UI will appear.
    panel=p.moved(1.121,-.689,1.38,270.)
    panel.elevation().box(0.,0.,-.024,.483,.726,.113,p.tire,cut=.04)
    panel.elevation().box(0.,0.,.036,.416,.641,.042,p.bronze,cut=.023)
    panel.elevation().box(0.,0.,.058,.337,.517,.016,p.black,cut=.013)
    panel.text("LIFT",0.,-.07,.161,.25,.061,p.wall)
    for i in (0,1):
        for j in (0,1):
            x,z=i*.143-.0715,.028-j*.15
            panel.elevation(x,0.,z).drum(0.,0.,.07,.054,.054,.036,p.steel,16)
            panel.elevation(x,0.,z).drum(0.,0.,.089,.037,.037,.009,p.lit if i else p.tire,16)


def decks(p):
    """Four real floor plates. The opening continues below the car skirt."""
    for level in range(4):
        h=D*level
        def floor(a,b,c,d):
            if c-a<.003 or d-b<.003:
                return
            p.box((a+c)*.5,(b+d)*.5,h-.106,c-a,d-b,.212,p.sand,True)
        l,r=CENTER-HALF,CENTER+HALF
        floor(-P,-P,P,l)
        p.box(CENTER,l+.017,h-.061,2.489,.038,.122,p.bronze,True)
        floor(-P,r,P,P)
        floor(-P,l,l,r)
        floor(r,l,P,r)
        # A thin dark line marks a change of floor inside the lift.
        for y in (.458,.997):
            p.box(CENTER,y,h+.006,2.554,.044,.012,p.brass)
        for j in range(12):
            p.box(CENTER+(j-5.5)*.203,.516,h+.007,.114,.044,.012,p.woodgrain)
    p.box(0.,0.,-.828,W,W,1.232,p.sand,True,.176)
    p.box(0.,0.,H+.117,W,W,.234,p.plaster,True,.076)
    for side in (-1.,1.):
        p.box(CENTER+side*(HALF+.064),CENTER,H*.5,.128,2.976,H,p.graphite,True)
    p.box(CENTER,CENTER+HALF+.064,H*.5,2.75,.128,H,p.graphite,True)
    for level in range(4):
        front=p.moved(CENTER,CENTER-1.452,D*level)
        for s in (-1.,1.):
            front.box(s*1.289,.0,1.329,.388,.122,2.658,p.wood,True)
            front.box(s*1.326,-.081,1.324,.127,.095,2.658,p.timber)
            front.box(s*1.125,-.088,1.329,.048,.04,2.658,p.brass)
            for z in (.144,2.426,2.556):
                front.box(s*1.309,-.099,z,.287,.103,.066,p.brass)
        front.box(.0,.0,3.119,2.972,.124,.962,p.wood,True)
        front.box(.0,-.096,2.96,2.96,.113,.423,p.bronze,cut=.049)
        front.box(.0,-.162,2.95,2.783,.048,.341,p.tire)
        text=("STREET", "OFFICE", "QUARTERS", "CISTERN")[level]
        front.text(f"{level+1}   {text}",0.,-.195,2.956,1.718,.147,p.lit)
        for s in (-1.,1.):
            rosette(front,s*1.163,-.192,2.95,.156,p.brass,p.tire)


def span(p,lo,hi,bottom,top,mat=None):
    if hi-lo>.008 and top-bottom>.008:
        # A thick wall, an inset baseboard and a dark cedar dado.
        p.box((lo+hi)*.5,-P,(bottom+top)*.5,hi-lo,.264,top-bottom,mat or p.adobe,True)
        if bottom<.01 or abs(bottom/D-round(bottom/D))<.02:
            p.box((lo+hi)*.5,-P+.14,bottom+.087,hi-lo,.042,.164,p.woodgrain)
            p.box((lo+hi)*.5,-P+.143,bottom+.879,hi-lo,.046,.054,p.timber)


def wall(p,level,windows,entrance=False):
    h=level*D
    sill,head=h+1.694,h+3.043
    if entrance:
        span(p,-R,-1.356,h,h+D)
        span(p,1.356,R,h,h+D)
        span(p,-1.356,1.356,h+2.681,h+D)
        return
    if not windows:
        span(p,-R,R,h,h+D)
        return
    span(p,-R,R,h,sill)
    span(p,-R,R,head,h+D)
    left=-R
    for x in windows:
        span(p,left,x-.695,sill,head)
        left=x+.695
        r=p.moved(x,-P,(sill+head)*.5)
        for z in (-.65,.65):
            r.box(0.,0.,z,1.67,.441,.123,p.woodgrain,True,.025)
            r.box(0.,0.,z*1.16,1.875,.347,.082,p.sand,cut=.036)
        # Fixed timber screen permits a view over the bazaar.
        for u in (-.677,.0,.677):
            r.box(u,-.063,0.,.08,.18,1.316,p.woodgrain)
        for v in (-.464,.411,.535):
            r.box(.0,-.086,v,1.336,.116,.049,p.bronze)
        r.box(0.,-.044,-.577,1.427,.437,.067,p.brass)
        r.box(0.,-.293,.611,1.854,.439,.087,p.timber,cut=.021)
        for s in (-1.,1.):
            r.box(s*.853,-.172,-.03,.245,.11,1.321,p.fabric,cut=.022)
            r.box(s*.849,-.24,.031,.036,.058,1.072,p.brass)
            r.beam((s*.611,-.17,.24),(s*.611,-.446,.601),.059,p.woodgrain)
    span(p,left,R,sill,head)


def struts(p):
    for k in range(4):
        v=p.moved(yaw=k*90)
        center=-P-.19
        v.box(-P,-P,7.139,.691,.691,14.99,p.sand,True,.125,3)
        for h in (0.,3.6,7.2,10.8,14.4):
            if h>.001:
                v.box(0.,center,h-.228,8.45,.196,.235,p.timber,cut=.049)
                v.box(0.,center,h-.094,8.531,.24,.07,p.bronze,cut=.035)
                for i in range(-6,7):
                    v.box(i*.61,center,h-.319,.139,.574,.149,p.woodgrain,cut=.029)
            for z in (.0,.24):
                v.box(-P,-P,h+z-.133,.805,.805,.143,p.bronze,cut=.193,segments=2)
            if h<14.:
                v.box(-P,-P,h+.469,.763,.763,.51,p.adobe,cut=.154,segments=2)
    for k in (1,2,3):
        r=p.moved(yaw=k*90)
        # Utility stacks project farther from blank north and west walls.
        x=2.67 if k!=3 else -2.67
        if k==2:
            reservoir(r,.0,-5.215,1.521,11.63,.923)
            for z in (1.53,7.09,13.03):
                r.box(0.,-4.771,z,2.024,1.334,.236,p.tire,True,.08)
                for u in (-.677,.677):
                    r.beam((u,-4.118,z-1.16),(u,-5.231,z-.038),.14,p.bronze)
        for j in range(3):
            u=x+(j-1)*.402
            radius=(.089,.212,.154)[j]
            r.drum(u,-4.497,7.34,radius,radius,15.36,p.bronze if j==1 else p.oxide,16)
            for n in range(8):
                r.drum(u,-4.497,.412+n*1.826,radius+.035,radius+.034,.091,p.tire,16)
            r.beam((u,-4.497,14.844),(u,-2.116,15.149),radius*1.89,p.bronze,n=12)
        for n in range(4):
            r.box(x,-4.461,1.59+n*3.61,1.54,.737,.113,p.graphite,cut=.112)
        r.box(x,-4.403,1.433,1.595,.726,3.051,-1,True)


def reservoir(p,x,y,z,h,r):
    p.loft([oval(x,y,z+v*h,w*r,w*r,36) for v,w in (
        (0.,.756),(.036,.928),(.078,1.),(.938,1.),(.972,.922),(1.,.768))],p.oxide,True)
    for k in range(5):
        p.drum(x,y,z+(.103+.202*k)*h,1.034*r,1.034*r,.106,p.tire,36)
    p.drum(x,y,z+h,r*.65,r*.65,.191,p.bronze,32)
    p.drum(x,y,z+h+.14,r*.581,r*.581,.147,p.deck,32)


def top(p):
    # Low, banded reservoir above the family rooms. It retains the
    # cistern's circular silhouette and the city's weathered metal finish.
    q=p.moved(z=H)
    q.box(0.,0.,.246,8.9,8.9,.246,p.sand,True,.322,3)
    reservoir(q,0.,0.,.354,2.746,3.047)
    for i in range(4):
        r=q.moved(yaw=i*90)
        r.box(0.,-4.337,.487,8.289,.16,.416,p.adobe,True)
        for x in (-3.77,-2.25,-.75,.75,2.25,3.77):
            r.box(x,-4.332,.985,.065,.065,.73,p.bronze)
        r.beam((-4.347,-4.332,1.303),(4.347,-4.332,1.303),.082,p.bronze,n=8)
        r.beam((-4.347,-4.332,1.005),(4.347,-4.332,1.005),.035,p.bronze,n=8)
    for x in (-.74,.74):
        q.beam((x,-3.348,.371),(x,-2.623,3.524),.176,p.oxide,n=10)
        q.beam((x,-2.623,3.524),(x,-1.614,3.524),.176,p.oxide,n=10)
    q.drum(.0,.0,3.664,.158,.158,.723,p.tire)
    q.drum(.0,.0,4.022,.143,.143,.171,p.beacon)


def mantle(p):
    """A captive vertical water gauge, woven screens and service brackets."""
    q=p.moved(y=-4.26)
    x=.146
    q.box(x,-.181,9.15,.911,.424,10.57,p.woodgrain,cut=.078)
    q.box(x,-.421,9.19,.787,.146,10.342,p.bronze,cut=.038)
    q.box(x,-.504,9.23,.624,.047,9.984,p.fabric)
    for side in (-1.,1.):
        q.beam((x+side*.378,-.543,4.461),(x+side*.378,-.543,14.43),.062,p.tire,n=8)
        for j in range(9):
            q.box(x+side*.381,-.446,4.659+j*1.167,.151,.287,.097,p.brass)
    for i in range(24):
        q.box(x,-.552,5.311+i*.301,.443,.058,.18,p.blue if i<=14 else p.tire)
    for i,z in enumerate((4.781,12.871)):
        q.box(x,-.567,z,.552,.099,.579,p.tire)
        q.text(("07","H2O")[i],x,-.627,z,.383,.225,p.lit)
    rosette(q,x,-.61,13.713,.347,p.brass,p.tire)
    # Curved awnings. Stitched strips, separate edge cord and toggles.
    for level,sides in ((1,(0,1)),(2,(1,)),(3,(0,))):
        for side in sides:
            v=q.moved((2.12 if side else -1.8),-.23,level*D+2.942)
            for j in range(7):
                u=(j-3)*.321
                c=p.fabric if side==0 else p.red
                mat=c if j%3 else p.woodgrain
                run=((0.,.182),(-.371,.171),(-.78,.087),(-1.212,-.12),(-1.264,-.234))
                for (a,b),(l,h) in zip(run,run[1:]):
                    pts=[(u-.16,l,h),(u+.16,l,h),(u+.16,a,b),(u-.16,a,b)]
                    v.face(pts,mat)
                    v.face(pts[::-1],mat)
                v.box(u,-1.267,-.261,.31,.026,.063,p.timber)
            v.beam((-1.147,-1.197,-.15),(1.147,-1.197,-.15),.055,p.brass,n=8)
            for sign in (-1.,1.):
                v.beam((sign*1.084,.081,-.493),(sign*1.084,-1.197,-.15),.057,p.brass,n=8)
                v.beam((sign*1.084,-.417,-.356),(sign*1.084,.021,.155),.045,p.woodgrain)
            if level==1:
                v.box(0.,-.416,-1.301,2.226,1.223,.119,p.woodgrain,True,.057)
                v.beam((-1.075,-.997,-.626),(1.075,-.997,-.626),.083,p.bronze,n=8)
                for j in range(-6,7):
                    v.box(j*.175,-.968,-.967,.035,.052,.644,p.tire)
                for sign in (-1.,1.):
                    v.beam((sign*1.044,-.911,-1.343),(sign*1.044,.165,-2.039),.142,p.timber)
                    v.beam((sign*1.044,-.98,-.628),(sign*1.044,.01,-.628),.073,p.bronze,n=8)


def gate(p):
    q=p.moved(y=-4.26)
    q.box(.0,-.475,-.092,4.21,1.51,.164,p.sand,True,.123,3)
    q.box(.0,-1.463,-.177,4.638,.479,.155,p.sand,True,.098,3)
    for side in (-1.,1.):
        q.box(1.459*side,-.003,1.124,.378,.763,2.241,p.sand,True,.086,3)
        q.box(1.461*side,-.054,.169,.525,.865,.351,p.woodgrain,True,.111,2)
        q.box(1.472*side,-.308,1.096,.129,.172,1.651,p.bronze,cut=.034)
        q.box(1.471*side,-.393,1.113,.056,.013,1.514,p.warm)
        q.box(1.492*side,-.051,2.079,.524,.836,.181,p.timber,cut=.083)
        q.box(1.491*side,-.057,2.201,.616,.864,.102,p.brass,cut=.059)
    # Stone arch springs above eye level. Use separate voussoirs with
    # narrow recessed joints; all routes use their actual triangles.
    qz=q.elevation(y=.431,z=2.214)
    for i in range(15):
        st,ed=math.pi*(i+.017)/15.,math.pi*(i+.983)/15.
        outline=[]
        for a,rx,ry in ((st,1.226,.526),(st,1.705,.836),(ed,1.705,.836),(ed,1.226,.526)):
            outline.append((rx*math.cos(a),ry*math.sin(a)))
        qz.loft([[(x,y,t) for x,y in outline] for t in (0.,.893)],p.sand if i%2 else p.plaster,True)
    for u in (-2.611,2.611):
        q.box(u,-.256,.643,1.095,.718,1.323,p.adobe,True,.087)
        q.box(u,-.318,1.313,1.134,.732,.118,p.woodgrain,True,.084)
        q.box(u,-.127,1.991,.933,.219,1.257,p.graphite,True,.021)
        for h in range(6):
            q.box(u,-.254,1.51+h*.153,.718,.135,.077,p.bronze,cut=.031)
        for s in (-1.,1.):
            q.drum(u+s*.38,-.599,.694,.072,.072,1.48,p.tire,12)
        q.box(u,-.176,2.569,.788,.175,.056,p.lit)
    q.box(.0,-.39,3.156,4.846,.986,.157,p.woodgrain,True,.11,2)
    q.box(.0,-.865,3.03,4.461,.114,.465,p.bronze,cut=.019)
    q.box(.0,-.929,3.036,4.383,.049,.387,p.fabric)
    q.text("WELLHOUSE   07",0.,-.965,3.061,3.083,.202,p.lit)
    for u in (-1.864,1.864):
        rosette(q,u,-.964,3.041,.245,p.brass,p.fabric)
        q.beam((u,-.169,2.566),(u,-.742,3.112),.136,p.timber)
        q.beam((u,-.601,3.122),(u,-.601,2.673),.039,p.brass,n=8)
        q.drum(u,-.601,2.543,.147,.147,.347,p.warm,8)
        for v in (-1.,1.):
            q.drum(u,-.601,2.543+v*.179,.189,.189,.061,p.tire,8)


def tower(p):
    decks(p)
    for i in range(4):
        wall(p,i,(-1.8,2.12) if i else (),not i)
        wall(p.moved(yaw=90.),i,())
        wall(p.moved(yaw=180.),i,())
        wall(p.moved(yaw=270.),i,(1.66,))
    struts(p)
    top(p)
    mantle(p)
    gate(p)


def shutter(p):
    # The runtime door contract is a 1 m cube stretched to the current
    # aperture. A fluted roller shutter remains legible as it retracts.
    p.box(0.,0.,0.,1.,.59,1.,p.tire)
    p.box(0.,0.,0.,1.,1.,1.,-1,True)
    for side in (-1.,1.):
        p.box(side*.471,0.,0.,.057,.966,.994,p.bronze,cut=.021)
        for k in range(-5,6):
            u=.083*k
            p.box(u,side*.327,0.,.079,.091,.988,p.woodgrain,cut=.013)
            p.box(u,side*.344,.011,.058,.106,.594,p.timber,cut=.019)
            for z in (-.354,.354):
                p.box(u,side*.332,z,.079,.153,.027,p.brass,cut=.009)
            p.box(u,side*.379,.022,.081,.119,.056,p.bronze)
            if abs(k)<=2:
                p.box(u,side*.446,.022,.069,.072,.011,p.lit)


RECIPE={CAB:car,TOWER:tower,SHUTTER:shutter}
