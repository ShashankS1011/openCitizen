"""Arden city library. Brass and limestone framing on a twenty metre span.

Follows the existing solid columns, roof, desk and two levels of shelves.
Each branch stops above a clear door or returns to an existing wall.
"""
from __future__ import annotations

import math
from random import Random

from .detail import MARBLE, TILE, CARPET, WINDOW, GOLD, ICE
from .detail import rosette, band, pendant, foliage, lamp
from ..crossroads import library as harbour, returns


def fan(m,x,y,z,r):
    """Pinned, fanned blades. The rising sun on the old harbour almanac."""
    q=m.elevation(x,y,z)
    for i in range(19):
        t=math.pi*(i+.5)/19.
        a=r*(.649 if i%2 else .786+.15*math.sin(t))
        b=t-.074
        c=t+.074
        q.face([(.26*r*math.cos(t),.26*r*math.sin(t),.0),
                (a*math.cos(b),a*math.sin(b),.011),
                (a*math.cos(c),a*math.sin(c),.011)],m.brass if i%2 else m.bronze)
    for sign in (-1.,1.):
        for j in range(20):
            def mark(k):
                a=.5*(1.-sign)*math.pi*.5+k*math.pi/40
                return r*math.cos(a),r*math.sin(a),.007
            q.beam(mark(j),mark(j+1),.021,m.brass)
    q.box(.0,.0,.009,r*2.29,.036,.03,m.brass)
    q.drum(.0,.0,.016,.16*r,.16*r,.038,m.bronze,n=32)
    q.drum(.0,.0,.042,.131*r,.131*r,.022,m.warm,n=32)


def cornice(m):
    # Projecting limestone drip course on the existing overhang.
    for h,d,t,s in ((8.812,.426,.076,m.bronze),(8.926,.482,.162,MARBLE),
                    (9.019,.54,.038,m.brass),(9.104,.491,.119,m.wood),
                    (9.215,.533,.087,m.bronze),(9.294,.626,.054,m.warm)):
        m.box(.0,-13.752,h,32.084,d,t,s,cut=.082,segments=3)
    for j in range(63):
        x=.493*(j-31)
        m.box(x,-13.93,8.762,.17,.113,.074,m.bronze)
    for x in (-13.2,-9.6,-6.,-3.2,3.2,6.,9.6,13.2):
        # Each pilaster reaches the roof in its own set of folded ribs.
        for d in (-.124,.0,.124):
            u=x+d
            a=1.-abs(d)*2.31
            curve=[(u,-9.699-a*4.002*(1.-math.cos(t)),7.856+.941*math.sin(t))
                   for t in [j*math.pi/18. for j in range(10)]]
            for p,q in zip(curve,curve[1:]):
                m.beam(p,q,.091,m.brass if d==.0 else m.bronze,depth=.082)
        m.box(x,-9.696,4.907,.41,.146,6.546,m.bronze,cut=.04)
        for d in (-.143,-.047,.047,.143):
            m.box(x+d,-9.777,4.871,.024,.046,6.612,m.brass,cut=.009)
        m.box(x,-9.796,5.971,.097,.024,1.827,m.warm)
        for z,w in ((1.316,.535),(1.384,.492),(1.494,.463),(7.946,.482),(8.072,.517)):
            m.box(x,-9.352,z,w,1.025,.082,m.brass if w<.5 else MARBLE,cut=.021)
    # Recessed coffers over both wings. A wider illuminated entrance head.
    for x in (-11.38,-7.8,.0,7.8,11.38):
        w=3.166 if x else 4.843
        m.rim(x,-11.659,9.046,w,3.729,.096,.294,.105,m.wood,4)
        m.rim(x,-11.659,9.033,w-.238,3.491,.026,.193,.035,m.brass,4)
        m.rim(x,-11.659,9.025,w-.346,3.383,.057,.177,.028,m.warm,4)
    for x in (-4.633,4.633):
        pendant(m,x,-11.901,6.208,9.177,.962)
    harbour.porches(m)


def threshold(m):
    # Leaves held against their jambs. The pair of hand pulls, worn
    # kick plates, stops and closers all stay within 5 cm of the reveal.
    for sign in (-1.,1.):
        q=m.moved(2.54*sign,-8.412,1.242,yaw=-90.*sign)
        q.box(.0,.0,1.984,2.381,.055,3.968,m.wood,cut=.026)
        q.box(.0,-.033,2.309,1.942,.021,2.83,WINDOW)
        q.elevation(.0,-.05,2.336).rim(.0,.0,.0,2.027,2.89,.036,.169,.037,m.brass,4)
        q.box(.0,-.052,.272,2.336,.024,.448,m.bronze)
        q.box(.0,-.074,2.987,.043,.027,1.426,m.brass)
        q.box(.0,-.074,2.288,1.986,.029,.041,m.brass)
        for s in (-1.,1.):
            q.box(.883*s,-.111,1.236,.121,.067,.094,m.bronze)
            q.box(.883*s,-.111,1.746,.121,.067,.094,m.bronze)
            q.beam((.883*s,-.167,1.153),(.883*s,-.167,1.829),.043,m.brass,n=10)
        # Narrow traditional lanterns built into the entrance jamb.
        x=sign*2.972
        m.box(x,-9.886,3.12,.4,.102,1.807,m.bronze,cut=.052)
        m.box(x,-9.967,3.136,.262,.122,1.288,m.warm,cut=.053)
        for d in (-.102,.0,.102):
            m.box(x+d,-10.041,3.13,.019,.031,1.398,m.brass)
        for d in (-.69,.69):
            m.box(x,-9.966,3.117+d,.338,.26,.086,m.brass,cut=.027)
    m.box(.0,-9.917,5.207,5.362,.421,.148,m.bronze)
    m.box(.0,-9.917,5.121,5.224,.357,.035,m.white)
    harbour.tympanum(m)
    # Stone and bronze stair-cheek inserts, cut around the six existing treads.
    for j in range(6):
        z=.2*(j+1)
        y=-14.06+j*.72
        for s in (-1.,1.):
            m.box(s*7.154,y-.009,z-.055,7.79,.022,.094,m.bronze)
            for i in range(3):
                m.box(s*(3.99+i*.216),y+.36,z+.009,.055,.705,.011,m.brass)
        m.box(.0,y+.36,z+.006,6.392,.689,.011,TILE)
        m.box(.0,y+.059,z+.011,6.289,.032,.009,m.brass)
        for x in (-2.936,2.936):
            m.box(x,y+.367,z+.018,.077,.643,.011,m.brass)
        for i in range(7):
            m.box((i-3)*2.943,y-.008,z-.122,.476,.028,.031,m.warm)


def exterior(m):
    cornice(m)
    threshold(m)
    harbour.windows(m)
    for x in (-13.59,13.59):
        foliage(m,x,-13.016,1.812,2.919,int(abs(x)*7),.713)


def wall_chart(m,seed,title):
    """A relief map of a river estuary and the harbour survey line."""
    m.box(.0,.0,.0,3.599,.198,2.49,m.wood,cut=.047)
    m.box(.0,-.108,.0,3.493,.046,2.385,m.linen)
    m.box(.0,-.138,.144,3.217,.014,1.872,m.cobalt)
    m.elevation(.0,-.135,.0).rim(.0,.0,.0,3.504,2.396,.038,.069,.029,m.brass)
    rnd=Random(seed)
    shore=[-.097-.211*math.sin(j*.638)+.221*math.cos(j*.148)+rnd.uniform(-.091,.091) for j in range(33)]
    for i in range(32):
        x=-1.6+i*.1
        a,b=shore[i],shore[i+1]
        q=m.elevation(.0,-.153,.09)
        q.face([(x,a,.0),(x+.1,b,.0),(x+.1,.973,.0),(x,.973,.0)],m.hide)
        for step in (.0,.048,.147,.25):
            q.face([(x,a-step-.0045,.008),(x+.1,b-step-.0045,.008),
                    (x+.1,b-step+.0045,.008),(x,a-step+.0045,.008)],m.linen)
    for i in range(7):
        m.box(-1.5+i*.5,-.163,.127,.006,.005,1.829,m.bronze)
    for j in range(3):
        m.box(.0,-.164,-.341+.5*j,3.18,.006,.006,m.bronze)
    rosette(m.elevation(1.11,-.174,.656),.335,phase=0.,classic=False,inlaid=True)
    m.text(title,.0,-.145,-.937,2.503,.168,m.bronze)
    m.box(.0,-.254,1.296,2.295,.417,.101,m.bronze,cut=.041)
    m.box(.0,-.394,1.233,2.228,.087,.033,m.warm)


def gallery(m):
    # Upper balcony reveals. A colonnade sits behind the landing rail,
    # leaving the entire old circulation path across the landing intact.
    for k,x in enumerate((-11.821,-5.983,.0,5.983,11.821)):
        m.box(x,6.401,4.751,4.961,.378,.135,m.bronze)
        for xoff in (-1.998,1.998):
            m.box(x+xoff,6.401,4.866,.087,.418,.337,m.brass)
    for loc,title,seed in (
            ((-4.084,12.0,7.434),"FIRST SURVEY  2178",2003),
            ((.048,12.0,7.423),"CRESCENT BAY",2004)):
        wall_chart(m.moved(*loc),seed,title)
    # Light the stair at the inside edge, pattern the shelf side.
    for i in range(20):
        z=1.4+i*.2
        y=.2+i*.29
        m.box(11.2,y+.145,z+.007,1.385,.277,.011,TILE)
        m.box(11.2,y+.032,z+.015,1.376,.026,.014,m.brass)
        for x in (10.444,11.956):
            m.box(x,y+.145,z+.008,.052,.279,.013,m.brass)
        if i%2:
            m.box(11.2,y-.01,z-.072,.627,.018,.038,m.warm)
    for x in (9.889,12.522):
        m.beam((x,.224,2.19),(x,6.0,6.189),.087,m.bronze,n=10)
        m.beam((x,.224,2.139),(x,6.0,6.138),.023,m.white,n=8)
    # Alternating felt backings, brass returns and paired enamel caps.
    for j in range(13):
        x=-12.739+j*1.811
        m.box(x,6.243,5.726,.081,.082,.826,m.wood)
        m.box(x,6.233,6.234,.104,.13,.079,m.brass)
        if 4<=j<=10:
            m.elevation(x,6.246,5.831).drum(.0,.0,.0,.238,.238,.051,m.cobalt,n=20)
            m.elevation(x,6.202,5.831).ring(.0,.0,.0,.218,.218,.019,.046,m.brass,20)
            m.elevation(x,6.187,5.831).drum(.0,.0,.0,.044,.044,.024,m.warm,n=16)
    # Cut brass against indigo on the wall behind the upper press.
    for x in (-10.211,7.08):
        m.box(x,11.628,8.762,6.227,.119,.076,m.brass)
        for j in range(9):
            m.box(x-2.51+j*.629,11.756,8.246,.222,.041,.771 if j%2 else .48,m.bronze)


def acoustic(m):
    # Curved slats die into a shallow timber reveal 6 m over the floor.
    # Centre span is clear of the original ring chandelier and its wires.
    for side in (-1.,1.):
        for j in range(17):
            x=(3.087+j*.636)*side
            z=8.251+.731*math.cos((j-9.471)*.173)
            m.box(x,-1.623,(z+9.321)*.5,.247,13.124,9.321-z,m.wood if j%3 else m.woodgrain,cut=.053)
            m.box(x,-1.623,z-.017,.268,13.148,.062,m.bronze)
            if j%3==0:
                m.box(x,-1.69,z-.056,.103,12.733,.029,m.warm)
        for y in (-6.238,2.286):
            pendant(m,side*5.79,y,5.337,9.38,.729,20)
        pendant(m,side*10.71,-2.874,6.449,9.38,.695,20)
    for j in range(14):
        x=-12.775+j*1.965
        m.box(x,8.846,9.176,.096,6.673,.287,m.wood)
    for h,r,w,mat in ((8.289,2.986,.073,m.bronze),(8.223,2.867,.057,m.brass),
                      (8.151,2.746,.103,m.warm)):
        band(m.moved(.0,-1.5),r,w,h,.15,mat)
    # Suspend a small horizontal chart inside the innermost ring.
    q=m.moved(.0,-1.5)
    for s in (-1.,1.):
        q.beam((.0,.0,6.507),(.56*s,.0,5.781),.023,m.brass,n=6)
    band(q,.592,.021,5.821,.044,m.brass)
    for i in range(8):
        q.moved(yaw=45.*i).beam((.013,.0,5.82),(.579,.0,5.82),.023,m.brass,n=6)
    for i in range(18):
        a=i*math.pi/9.
        x=.582*math.cos(a)
        y=.582*math.sin(a)
        h=.359+.097*(i%6)
        q.beam((x,y,5.829),(x,y,5.838-h),.023,m.brass,n=6)
        q.drum(x,y,5.816-h,.028,.028,.308,m.warm,n=8)


def carpet(m):
    # Eight-point survey rose is repeated in the two paper hangings
    # and the etched kick plate. The original perimeter stays visible.
    m.box(.0,-2.361,1.236,5.341,13.347,.012,MARBLE)
    m.box(.0,-2.283,1.244,4.919,13.471,.009,CARPET)
    m.rim(.0,-2.283,1.247,4.848,13.334,.047,.38,.008,m.brass,5)
    m.rim(.0,-2.283,1.25,4.694,13.173,.012,.36,.007,m.brass,5)
    for z,w,slot in ((1.248,2.249,TILE),(1.253,2.183,MARBLE),(1.257,2.128,TILE)):
        m.drum(.0,-1.671,z,w,w,.003,slot,n=96)
    rosette(m.moved(.0,-1.671,1.261),2.086,phase=0.,inlaid=True)
    # Metal scraper mat and cut-stone mullions at the threshold.
    m.box(.0,-8.617,1.262,4.512,.89,.011,m.bronze)
    for j in range(15):
        m.box(.0,-9.012+j*.056,1.272,4.459,.026,.011,m.tire)
    for s in (-1.,1.):
        for x in (2.871,6.592,12.983):
            m.box(x*s,-1.583,1.235,.077,12.221,.009,m.bronze)
        m.box(s*7.89,-7.311,1.239,10.42,.047,.008,m.bronze)
        m.box(s*7.89,4.169,1.239,10.42,.047,.008,m.bronze)
        q=m.moved(s*4.6,-2.,1.239)
        band(q,1.297,.037,.0,.008,m.brass,48)
        band(q,1.409,.107,.0,.008,TILE,48)
    m.box(-.367,8.248,5.212,25.43,1.426,.007,CARPET)
    m.rim(-.367,8.248,5.215,25.314,1.382,.038,.276,.003,m.brass,4)


def correspondence(m):
    # Existing till is on the centreline. Keep the bell and employee's
    # sightline clear. Handwritten stack and inkstand go under the lip.
    for side in (-1.,1.):
        q=m.moved(side*1.163,5.29,2.344,yaw=side*16.)
        q.box(.0,.0,.046,.471,.447,.087,m.wood,cut=.021)
        q.box(.0,.0,.092,.436,.399,.016,m.hide,cut=.013)
        for j in range(4):
            r=q.moved(-.033+.009*j,-.015+j*.008,.109+j*.027,yaw=j*6.-21.)
            r.box(.0,.0,.0,.343,.186,.024,m.indigo if j%2 else m.wine)
            r.box(.0,-.093,.0,.309,.004,.016,m.linen)
            if j==3:
                r.box(-.107,.0,.016,.023,.189,.007,m.brass)
        q.box(.09,.051,.231,.164,.098,.041,m.linen)
        q.box(.088,.051,.256,.13,.059,.013,m.brass)
    q=m.moved(-.715,5.134,2.388,yaw=23.)
    q.drum(.0,.0,.106,.068,.068,.211,m.bronze,n=20)
    for j in range(6):
        q.beam((.0,.0,.0),(.063*math.cos(j),.063*math.sin(j),.22+.028*j),.014,m.brass if j%2 else m.red,n=6)
    for x in (-.373,.373):
        m.box(x,4.856,2.39,.572,.196,.012,m.hide)
        for j in range(7):
            m.box(x,4.799+.019*j,2.397,.41-(j%3)*.037,.004,.002,m.linen)


def interior(m):
    carpet(m)
    gallery(m)
    acoustic(m)
    correspondence(m)
    archive(m)
    stacks(m)


def lights():
    yield from lower_lights()
    # Outside sun and cool entrance wash. Two sloping emissions under
    # the canopy silhouette the brass cones without lighting the street.
    yield lamp((.0,-10.016,5.061),(.0,-9.733,1.542),(5.121,.278),5420,5.454)
    yield lamp((.0,-10.026,5.289),(.0,-9.942,6.412),(4.172,.187),875,2.67)
    yield lamp((.0,-12.771,8.911),(.0,-13.126,1.273),(3.932,2.398),14300,9.294,ICE)
    for s in (-1.,1.):
        yield lamp((s*4.633,-11.901,5.836),(s*4.934,-12.169,.184),(.969,.959),7680,7.326)
        yield lamp((s*10.996,-12.074,8.848),(s*11.451,-11.444,2.31),(2.462,2.466),8750,9.23,ICE)
        for y in (-6.238,2.286):
            yield lamp((s*5.79,y,5.081),(s*5.812,y+.247,1.862),(.624,.563),4580,5.997)
        yield lamp((s*10.71,-2.874,6.155),(s*10.69,-2.58,1.451),(.557,.446),4930,6.184)
    yield lamp((.0,-1.5,5.249),(.0,-1.271,1.286),(2.671,2.631),6990,6.542)
    yield lamp((11.441,4.342,7.859),(11.48,3.33,2.202),(.313,2.391),5480,7.216)
    yield lamp((11.419,.79,7.983),(11.4,6.388,6.153),(.194,2.391),3540,7.492)
    for x in (5.053,8.284,11.646):
        yield lamp((x,11.221,3.746),(x,11.497,2.391),(2.822,.098),1240,3.817)
    for x in (-4.084,.048):
        yield lamp((x,11.599,8.633),(x,11.854,7.133),(2.117,.087),757,2.649,GOLD)


def archive(m):
    from ..streets.shelves import catalogue
    from .detail import piece
    # Two new rear cases back onto the existing blind wall. A turned
    # cypress card file and an old survey clock close the last bay.
    for j,x in enumerate((5.053,8.284)):
        case=piece()
        catalogue(case,7+j)
        for (slot,_),tris in case.mesh.triangles().items():
            if slot<0:
                continue
            faces=tris.copy()
            faces[:,:,0]+=x
            faces[:,:,1]=12.069+.344*faces[:,:,1]
            faces[:,:,2]+=1.23
            m.mesh.faces[slot,False].extend(faces)
    for x in (-13.31,-11.43,-8.384,-4.536,-1.124,3.402,6.676,9.863,13.571):
        m.box(x,11.971,3.064,.103,.432,3.651,m.wood,cut=.026)
        m.box(x,11.741,3.056,.041,.021,3.659,m.brass)
    for z,d,h,mat in ((4.788,.89,.149,m.wood),(4.644,.851,.158,MARBLE),(4.553,.763,.039,m.brass),
                      (4.371,.701,.331,m.wood),(4.174,.849,.131,m.bronze),(3.989,.91,.209,m.wood)):
        m.box(.0,11.896,z,27.481,d,h,mat)
    for x,label in ((-9.857,"ARCHIVE"),(-3.791,"COLLECTION"),(1.55,"FOLIO"),(6.14,"BAZAAR")):
        m.text(label,x,11.537,4.339,2.086,.226,m.linen)
    # Single clock on the blank wall faces the head of the stair.
    m.box(11.75,11.97,3.146,2.91,.618,2.21,m.wood)
    q=m.elevation(11.754,11.625,3.026)
    q.drum(.0,.0,.0,.923,.923,.293,m.bronze,n=56)
    q.ring(.0,.0,.158,.916,.916,.051,.073,m.brass,56)
    q.drum(.0,.0,.163,.852,.852,.051,m.linen,n=56)
    q.ring(.0,.0,.193,.663,.663,.018,.011,m.bronze,48)
    for i in range(60):
        u=q.moved(yaw=i*6.)
        u.box(.761,.0,.205,.133 if i%5==0 else .053,.035 if i%5==0 else .011,.019,m.bronze)
    for angle,r in ((54.,.689),(148.,.533)):
        q.moved(yaw=angle).box((r-.143)*.5,.0,.236,.143+r,.059,.036,m.black)
    q.drum(.0,.0,.272,.077,.077,.072,m.brass,20)
    for x in (10.131,13.227):
        m.box(x,11.868,3.141,.149,.361,3.407,m.wood)
    m.box(11.672,12.006,1.634,3.038,.442,.791,m.wood)
    m.box(11.672,11.972,2.026,3.118,.495,.081,m.brass)
    # A tall grain of alternating veneer on the inner returns of the
    # balustrade. Both openings still look all the way to the street.
    for sign in (-1.,1.):
        for y in (-6.744,9.968):
            for i in range(11):
                u=y-.84+.168*i
                m.box(13.971*sign,u,5.11,.147,.075,7.49,m.wood if i%2 else m.bronze,cut=.022)
            for z in (1.492,8.667):
                m.box(13.984*sign,y,z,.24,1.924,.096,m.brass)
    returns.build(m)


# The lower pass is covered by a second, much lower slab. Its underside
# is exactly 4.87 m above the pavilion origin, 3.64 m over the reader.
LOWER_SPANS=(-10.24,-6.184,-2.565,3.728,8.047)


def shallow_map(m):
    """An illuminated coastal plate between the case uprights."""
    m.box(.0,.0,.0,2.671,.217,2.191,m.wood,cut=.045)
    q=m.elevation(.0,-.112,.0)
    q.box(.0,.0,.018,2.574,2.097,.056,MARBLE)
    q.box(.0,.128,.052,2.342,1.644,.043,m.cobalt)
    q.rim(.0,.128,.067,2.366,1.681,.032,.068,.029,m.brass)
    rnd=Random(33219)
    slots=28
    coastal=[.212*math.sin(j*.51)+.126*math.cos(j*.786)+rnd.uniform(-.101,.102) for j in range(slots+1)]
    for i in range(slots):
        a,b=coastal[i:i+2]
        x=-1.139+2.278*i/slots
        xn=-1.139+2.278*(i+1)/slots
        q.face([(x,a,.077),(xn,b,.077),(xn,.916,.077),(x,.916,.077)],m.hide)
        for depth in (.0,.088,.206):
            q.face([(x,a-depth-.0045,.081),(xn,b-depth-.0045,.081),
                    (xn,b-depth+.0045,.081),(x,a-depth+.0045,.081)],m.linen)
    for i in range(8):
        q.box((i-3.5)*.317,.128,.084,.006,1.563,.007,m.bronze)
    for i in range(5):
        q.box(.0,.128+(i-2)*.318,.083,2.276,.006,.007,m.bronze)
    rosette(q.moved(-.688,.538,.089),.252,0.,classic=False,inlaid=True)
    m.text("ARDEN SOUND",.0,-.185,-.835,1.777,.141,m.bronze)
    m.box(.0,-.22,1.096,2.344,.451,.087,m.bronze)
    m.box(.0,-.396,1.047,2.209,.094,.031,m.warm)


def stacks(m):
    # Transverse ribs wrap the inner edge of the existing mezzanine.
    # The flight meets its original deck above and south of this field.
    for x in (-13.556,-12.054,-8.349,-4.518,-.96,2.153,5.979,9.972,13.533):
        q=m.moved(x,9.055)
        q.box(.0,.0,4.812,.188,4.961,.152,m.wood)
        q.box(.0,.0,4.733,.231,4.974,.044,m.bronze)
        q.box(.0,.0,4.711,.107,4.973,.029,m.brass)
        for sign in (-1.,1.):
            y=sign*2.283
            q.box(.0,y,4.692,.266,.314,.186,m.wood)
            q.beam((.0,y,4.597),(.0,sign*1.801,4.723),.074,m.bronze,depth=.141)
    # Shallow felt strips above the pool lights. Broken lengths avoid a
    # procession of identical bright rectangles through every bay.
    for j in range(13):
        y=6.89+j*.357
        m.box(.0,y,4.851,27.44,.182,.069,m.wood if j%4 else m.woodgrain)
    for j,x in enumerate(LOWER_SPANS):
        y=9.794
        w=2.657 if j in (0,2,3) else 3.021
        for s in (-1.,1.):
            m.box(x+s*w*.378,y,4.718,.077,.463,.277,m.bronze,cut=.021)
            m.box(x+s*w*.451,y,4.626,.034,.594,.084,m.brass)
        m.box(x,y,4.624,w+.061,.633,.099,m.wood,cut=.083,segments=2)
        m.box(x,y,4.577,w,.601,.058,m.bronze,cut=.071,segments=2)
        m.box(x,y,4.541,w-.147,.481,.033,m.warm,cut=.054,segments=2)
        for side in (-1.,1.):
            m.box(x,y+.236*side,4.521,w-.23,.053,.033,m.brass)
    shallow_map(m.moved(-9.913,12.087,2.746))
    # Framed chart on the actual east return behind the stairs.
    q=m.moved(13.928,6.451,3.045,yaw=-90.)
    q.box(.0,.0,.0,3.107,.114,3.086,m.wood,cut=.036)
    q.box(.0,-.061,.0,2.911,.054,2.897,MARBLE)
    face=q.elevation(.0,-.116,.0)
    face.drum(.0,.093,.0,1.188,1.188,.086,m.cobalt,64)
    face.ring(.0,.093,.053,1.119,1.119,.017,.031,m.brass,64)
    rosette(face.moved(.0,.093,.063),1.042,0.,classic=False,inlaid=True)
    for s in (-1.,1.):
        q.box(.0,-.14,1.471*s,3.053,.202,.074,m.bronze)
    q.box(.0,-.184,1.393,2.71,.107,.062,m.wood)
    q.box(.0,-.186,1.351,2.575,.081,.026,m.warm)
    q.text("EAST  14",.0,-.105,-1.269,1.328,.139,m.bronze)
    for j in range(11):
        y=3.625+(j-5)*.167
        m.box(13.923,y,2.989,.109,.079,3.281,m.woodgrain if j%3 else m.wood)


def lower_lights():
    for j,x in enumerate(LOWER_SPANS):
        width=2.34 if j in (0,2,3) else 2.72
        # Bounced warm white from the opal diffuser. These short reaches
        # leave both the high gallery and the press landing unchanged.
        yield lamp((x,9.794,4.476),(x,9.652,2.73),(width,.39),994 if j<3 else 843,3.79)
    yield lamp((-9.913,11.584,3.738),(-9.913,11.994,2.621),(2.013,.071),449,2.469,GOLD)
    yield lamp((13.591,6.451,4.247),(13.845,6.451,2.994),(2.31,.084),515,2.533,GOLD,(0.,1.,.0))
