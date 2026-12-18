"""Crown Quay arrivals terrace. A light steel roof over the four ticket kiosks.

The 64 m landing square and both market entrances retain their original
clearance. Load-bearing points are confined to the existing banner pylons
and monoliths measured from the imported static meshes.
"""
from __future__ import annotations
import math
from random import Random

from .detail import ICE, GOLD, LIME, TILE, IRON
from .detail import pendant, lamp, rosette

FRAME=(213.273,214.47,6.36,6.16)


def brow(m,sign):
    # Harbour-side wing. The soffit falls away from the taller central
    # arch, with a clerestory slot between the two weather-sealed spans.
    origin=6.8
    end=33.
    xmean=(origin+end)*.5
    span=end-origin
    def roof(f,g):
        u=1.-f
        return (sign*(origin+span*f),33.123+g*9.027+.474*f,
                5.314+1.575*u*u+.84*(1.-g)**2+.145*math.sin(2.*math.pi*f))
    def support(t,g,dh):
        x,y,z=roof(t,g)
        return x,y,z+dh

    for i in range(16):
        s=i/16.
        t=s+1/16.
        for j in range(4):
            a=j/4.
            b=a+.25
            if i%4!=2 or j!=1:
                # Two sides of the curved roof, with bronze joints below.
                for h,mat in ((-.096,LIME),(.056,m.slate)):
                    row=[support(f,g,h) for f,g in ((s,a),(t,a),(t,b),(s,b))]
                    m.face(row if sign*h>0 else row[::-1],mat)
            else:
                m.face([support(f,g,.0) for f,g in ((s,a),(t,a),(t,b),(s,b))],m.glass)
            if i%2==0:
                m.beam(support(s,a,-.197),support(s,b,-.197),.146,m.bronze,depth=.297)
                m.beam(support(s,a,.078),support(s,b,.078),.147,m.slate)
                if j==1:
                    m.beam(support(s,a,-.356),support(s,b,-.356),.083,m.warm,depth=.024)
            if i%4 in (2,3) or j in (0,3):
                m.beam(support(s,a,-.059),support(t,a,-.059),.078,m.bronze,depth=.167)
        for g in (.0,1.):
            for dip,size,w,mat in ((.021,.222,.176,m.bronze),(-.317,.19,.514,m.cobalt),
                                   (-.606,.208,.09,m.brass),(-.684,.147,.031,m.warm)):
                m.beam(support(s,g,dip),support(t,g,dip),size,mat,depth=w)
            m.beam(support(s,g,-.889),support(t,g,-.889),.083,m.bronze)
            m.beam(support(s,g,-.613),support(s,g,-.956),.043,m.bronze)
    # Trusses near the back side are divided into 1.6 m bays. Their
    # ends seat on the existing six metre banners and the information
    # monolith. The public can still pass below them, even next to a post.
    g=.579
    for i in range(16):
        s=i/16.
        t=s+1/16.
        delta=.698+.596*math.sin(math.pi*s)
        lo=.698+.596*math.sin(math.pi*t)
        m.beam(support(s,g,-.228),support(t,g,-.228),.191,m.graphite,depth=.298)
        m.beam(support(s,g,-delta),support(t,g,-lo),.261,m.graphite,depth=.195)
        m.beam(support(s,g,-delta-.104),support(t,g,-lo-.104),.064,m.brass,depth=.036)
        m.beam(support(s,g,-.246),support(s,g,-delta),.086,m.bronze)
        m.beam(support(s,g,-delta if i%2 else -.218),
               support(t,g,-.218 if i%2 else -lo),.075,m.bronze)
    for f in (.0,1.):
        for j in range(4):
            m.beam(support(f,j*.25,-.197),support(f,(j+1)*.25,-.197),.421,m.graphite,depth=.327)
        x=sign*(origin if f==.0 else end)
        y=39.5 if f==.0 else 37.9
        z=6.085 if f==.0 else 3.218
        m.box(x,y,z+.066,1.27,.669,.247,m.bronze,cut=.071)
        if f:
            m.box(x,y,z+.626,.638,.534,1.273,m.cobalt,cut=.127,segments=3)
            for s in (-1,1):
                m.box(x+s*.268,y-.254,z+.629,.069,.119,1.236,m.brass)
            m.box(x,y-.294,z+.688,.207,.072,.966,m.warm)
        for side in (.0,.29,.72,1.):
            m.beam((x,y,z+.16),support(f,side,-.287),.183,m.bronze,n=8)
        m.beam((x,y,z+.159),support(f,g,-.517),.189,m.graphite)
    # Front panel is offset toward the two arcades and clears the
    # existing four kiosks. Labels are integral to the structure.
    for x,signword,under in ((sign*12.394,"CITY LINES","TICKETS"),
                              (sign*26.47,"CUSTOMS" if sign>0 else "WEST MARKET",
                               "EAST WALK" if sign>0 else "PASTRY HALL")):
        h=5.126 if abs(x)<19. else 4.327
        q=m.moved(x,34.192,h)
        for d in (-3.127,3.127):
            q.beam((d,.0,.137),(d,.0,1.948 if h>5. else 1.579),.051,m.bronze,n=8)
        q.elevation().box(.0,.0,.0,7.067,1.432,.192,m.cobalt,cut=.174,segments=4)
        for yaw in (.0,180.):
            r=q.moved(yaw=yaw)
            r.elevation(.0,-.117).rim(.0,.0,.0,6.936,1.318,.031,.148,.032,m.brass,4)
            r.text(signword,.0,-.138,.187,5.911,.483,m.linen)
            r.text(under,.0,-.137,-.341,3.561,.219,m.warm)
            for s in (-1.,1.):
                r.box(s*2.575,-.134,-.336,.791,.051,.022,m.brass)
        q.box(.0,.0,-.729,6.722,.181,.037,m.white)
    # Segmented back extrusion and concealed lighting over the kiosks.
    for x in (10.5,14.,19.947,28.65):
        i=sign*x
        h=roof((x-origin)/span,.394)[2]
        m.box(i,36.892,h-.62,2.138,.666,.171,m.bronze,cut=.181)
        m.box(i,36.892,h-.713,1.994,.553,.046,m.white,cut=.179)
        for dx in (-.769,.769):
            m.beam((i+dx,36.892,h-.603),(i+dx,36.892,h+.03),.031,m.bronze,n=6)


def gate(m):
    # Arch over the existing open causeway. The span includes the
    # last pylon on each wing, forming one continuous frame from below.
    def profile(f,y):
        x=f*13.6-6.8
        z=7.303+2.134*(1.-(x/6.8)**2)
        return x,y,z
    for j in range(6):
        y=33.427+j*1.784
        for i in range(16):
            a=profile(i/16.,y)
            b=profile((i+1)/16.,y)
            m.beam(a,b,.225,m.bronze,depth=.314)
            if j in (0,5):
                m.beam((a[0],y,a[2]+.179),(b[0],y,b[2]+.179),.268,m.brass,depth=.08)
                m.beam((a[0],y,a[2]-.188),(b[0],y,b[2]-.188),.238,m.warm,depth=.043)
            if j<5:
                c=profile((i+1)/16.,y+1.784)
                d=profile(i/16.,y+1.784)
                if i in (0,1,14,15):
                    m.face((a,b,c,d),m.cobalt)
                    m.face((d,c,b,a),m.wood)
                else:
                    m.face((a,b,c,d),m.glass)
                if i%2==0:
                    m.beam(a,d,.106,m.bronze)
        for s in (-1.,1.):
            m.box(6.794*s,y,7.011,.297,.281,.668,m.graphite)
    # Hand-lettered name band, projecting bronze brackets and the brass
    # crest that is visible from the far edge of the pad.
    for y,yaw,label in ((33.706,.0,"CROWN QUAY"),(42.135,180.,"APRON  01")):
        q=m.moved(.0,y,6.472,yaw=yaw)
        for s in (-1.,1.):
            for x,rise in ((5.644,1.539),(3.418,2.476)):
                q.beam((s*x,.0,.933),(s*x,.0,rise+.031),.092,m.brass,n=8)
            q.beam((s*6.707,.0,.596),(s*5.66,.0,-.815),.152,m.bronze)
        q.elevation().box(.0,.0,.0,12.37,2.002,.387,m.cobalt,cut=.327,segments=5)
        q.elevation(.0,-.207).rim(.0,.0,.0,12.217,1.841,.059,.268,.066,m.brass,5)
        q.text(label,.0,-.258,.19,10.224,.81,m.linen)
        q.text("PORT  MERIDIAN",.0,-.251,-.537,6.178,.278,m.warm)
        for s in (-1.,1.):
            q.box(s*4.457,-.243,-.553,2.233,.052,.036,m.brass)
        u=q.elevation(.0,-.309,1.875)
        u.drum(.0,.0,.0,1.061,1.061,.278,m.cobalt,n=56)
        rosette(q.elevation(.0,-.458,1.875),1.032,phase=0.,classic=False)
        for s in (-1.,1.):
            for i in range(4):
                length=3.131-.51*i
                q.box(s*(length*.5+.797),-.204,1.216+.157*i,length,.244,.094,m.brass)
    for x in (-3.992,3.992):
        pendant(m,x,37.013,5.673,8.666,.83)


def gallery(m):
    for s in (-1.,1.):
        brow(m,s)
    gate(m)
    stiffeners(m)


def station_lights():
    for sign in (-1.,1.):
        yield lamp((sign*3.992,37.013,5.361),(sign*3.172,38.412,.196),(.716,.64),6470,7.41)
        for x in (10.5,14.,19.947,28.65):
            t=(x-6.8)/26.2
            h=5.314+1.575*(1.-t)**2+.84*(1.-.394)**2+.145*math.sin(2.*math.pi*t)-.774
            yield lamp((x*sign,36.892,h),(x*sign,38.669,.946),(1.894,.537),4990,6.107,ICE)
    yield lamp((.0,33.148,6.733),(.0,33.462,6.451),(7.216,.226),1210,2.117,GOLD)


def stiffeners(m):
    """Load paths follow the four live posts. Leave the old ticket
    kiosk canopies and maps unobstructed, including at player eye height."""
    for side in (-1.,1.):
        x=6.8*side
        m.taper(x,39.478,.0,1.48,.94,.126,[(.0,.0),(.163,.0),(.276,.065),(.939,.065),(.998,.122)],TILE)
        for dx in (-.511,.511):
            m.box(x+dx,39.445,3.413,.177,.847,5.976,m.cobalt,cut=.057)
            m.box(x+dx,39.015,3.411,.104,.064,5.383,m.brass)
        m.box(x,39.081,3.483,1.041,.202,5.618,m.cobalt)
        for h in (.96,1.113,4.961,5.157,5.796):
            m.box(x,39.422,h,1.321,.969,.074,m.bronze,cut=.117)
        for d in (-.376,.376):
            m.box(x+d,38.962,2.896,.071,.069,3.267,m.warm)
        m.text("01",x,38.943,3.003,.64,.588,m.linen)
        # Paired inclined props support the overhang. Lowest points
        # stay within the pylon to a height of more than three metres.
        for d in (-.387,.387):
            for y,h in ((33.381,7.054),(37.128,6.724),(42.213,6.951)):
                m.beam((x+d,39.402,3.632),(x+d,y,h),.226,m.graphite,depth=.31)
                m.beam((x+d+side*.116,39.402,3.635),(x+d+side*.116,y,h),.079,m.brass)
            m.beam((x+d,39.397,4.563),(x+side*4.418,38.548,5.692),.196,m.bronze)
        m.beam((x,39.394,4.059),(x-side*2.859,39.141,8.37),.188,m.bronze)
        x=side*33.
        for d in (-.221,.221):
            m.beam((x+d,37.917,3.343),(x+d,33.546,5.707),.206,m.graphite)
            m.beam((x+d,37.917,3.398),(x-side*3.654,37.88,4.861),.188,m.graphite)
        for j in range(22):
            x=side*(8.613+j*1.013)
            h=4.94+1.646*((33.-abs(x))/26.2)**2
            if abs(x)>16.4:
                m.box(x,41.861,h+.04,.614,.519,.393,m.slate,cut=.051)
                m.box(x,41.596,h+.04,.489,.023,.201,m.black)
                for k in range(4):
                    m.box(x+.327-k*.119,41.572,h+.04,.017,.029,.198,m.brass)


def tie(m,shade,r=1.):
    m.drum(.0,.0,.008,.248*r,.248*r,.013,m.black,24)
    m.ring(.0,.0,.013,.246*r,.246*r,.047*r,.012,shade,24)
    m.ring(.0,.0,.016,.199*r,.199*r,.018*r,.009,m.graphite,24)
    m.ring(.0,.0,.013,.162*r,.162*r,.032*r,.016,m.trim,20)
    m.box(.0,.0,.017,.287*r,.076*r,.018,m.steel,cut=.021)
    m.box(.0,.0,.022,.158*r,.037*r,.016,m.graphite,cut=.012)
    for i in range(4):
        m.moved(yaw=90*i+45.).drum(.222*r,.0,.024,.013,.013,.01,m.bronze,n=6)


def drain(m,length,count):
    m.box(.0,.0,.008,length,.308,.012,m.graphite,cut=.042)
    for sign in (-1.,1.):
        m.box(.0,.139*sign,.015,length,.027,.014,m.trim)
    gap=(length-.03)/count
    for j in range(count):
        x=(j-(count-1)*.5)*gap
        m.box(x,.0,.016,gap*.547,.265,.011,m.slate if j%9 else IRON)
        if j%5==0:
            for s in (-1.,1.):
                m.drum(x,.105*s,.024,.012,.012,.008,m.bronze,n=6)


def threshold(m):
    # A rolled maintenance seam, a weathered inspection hatch and
    # paired scuppers under the canopy. Existing markings remain visible.
    for sign in (-1.,1.):
        for j in range(5):
            q=m.moved(sign*(3.717+j*6.989),36.535,.0)
            drain(q,6.794,80)
        for k in range(6):
            q=m.moved(35.476*sign,-26.458+k*10.159,.0,yaw=90.)
            drain(q,9.642,96)
        for x in (10.5,14.):
            q=m.moved(sign*x,38.076)
            q.box(.0,.0,.026,2.814,2.986,.011,TILE,cut=.183,segments=4)
            q.rim(.0,.0,.026,2.73,2.902,.043,.141,.012,m.brass,4)
            for j in range(4):
                q.box(.0,-1.217+.083*j,.038,1.818,.028,.013,m.steel)
            for s in (-1.,1.):
                q.box(1.171*s,.0,.039,.071,1.937,.011,m.cyan)
        for i in range(4):
            x=sign*(6.873+i*7.492)
            q=m.moved(x,37.432)
            q.box(.0,.0,.018,.889,.634,.021,m.slate,cut=.097,segments=3)
            q.rim(.0,.0,.031,.822,.573,.034,.072,.007,m.graphite,3)
            for u in (-.31,.31):
                q.box(u,.0,.041,.038,.178,.009,m.bronze,cut=.008)
    # The pedestrian lane starts at the two white chevrons, where the
    # ramp clears the hull. Keep increases below three centimetres.
    for sign in (-1.,1.):
        for j in range(13):
            q=m.moved(sign*2.,16.75+j*1.208)
            q.box(.0,.0,.021,.188,1.09,.021,m.hull)
            q.box(sign*.183,.0,.021,.047,1.14,.018,m.orange)
            if j%2:
                q.box(.0,.0,.032,.132,.244,.007,m.graphite)
                q.box(.0,.0,.039,.083,.145,.007,m.warm)
    for x in (-16.,16.):
        q=m.moved(x,35.053)
        q.label("WALK",.0,.0,.021,2.696,.617,m.hull)
    for y in (17.328,24.073,29.417):
        m.label("ARRIVALS" if y==24.073 else "01",.0,y,.027,3.246 if y==24.073 else 1.47,.684,m.hull)
    m.label("CROWN QUAY",.0,35.388,.034,3.376,.481,m.hull)
    # Low tie points at the edge of the painted landing square. One
    # battered control cover at each service bay tells a different age.
    rng=Random(7764)
    for i in range(24):
        q=m.moved(yaw=15.*i+7.5)
        tie(q.moved(22.131,.0,.0),q.slate if i%2 else q.weathered)
        if i%2==0:
            tie(q.moved(10.281,.0,.0),q.bronze,.73)
        if i%3==1:
            u=q.moved(28.517,.0,.0)
            u.box(.0,.0,.017,1.588,.958,.016,m.graphite,cut=.073)
            u.box(.0,.0,.029,1.526,.894,.013,m.slate if i%2 else m.weathered,cut=.047)
            for j in range(14):
                u.box(-.665+.101*j,.0,.036,.051,.516,.009,m.graphite)
            for s in (-1.,1.):
                for sx in (-1.,1.):
                    u.drum(.699*s,.36*sx,.039,.018,.018,.013,m.bronze,n=6)
        # A worn, interrupted edge on the white ring.
        for j in range(4):
            angle=rng.uniform(-6.21,6.21)
            u=q.moved(yaw=angle)
            u.box(31.503,.0,.031,rng.uniform(.013,.127),rng.uniform(.027,.284),.003,m.weathered)
            u.box(31.19,.0,.019,.097,.277,.013,m.trim)

