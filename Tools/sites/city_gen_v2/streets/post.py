"""The letter room on the west side of the Capitol square."""
from __future__ import annotations
import math
from random import Random
from . import plan as p


def brass(m,x,y,z,colour):
    m.elevation(x,y,z).drum(.0,.0,.0,.153,.153,.055,m.bronze,16)
    m.elevation(x,y-.03,z).ring(.0,.0,.0,.133,.133,.027,.025,m.brass,16)
    m.elevation(x,y-.049,z).drum(.0,.0,.0,.082,.082,.031,colour,16)


def capsule(m):
    # Constant-bore rings in the line leave room for either end cap.
    # Local Z follows the tangent of the rising tube.
    m.drum(.0,.0,.0,.117,.117,.466,m.red,20)
    m.drum(.0,.0,.0,.12,.12,.241,m.hull,20)
    for side in (-1.,1.):
        m.drum(.0,.0,.173*side,.128,.128,.041,m.amber,20)
        m.drum(.0,.0,.227*side,.127,.127,.06,m.bronze,20)
    m.text("6",.0,-.123,.0,.101,.111,m.graphite)


def selector(m):
    m.elevation().drum(.0,.0,.0,.19,.19,.123,m.brass,24)
    m.box(.0,-.088,.092,.051,.037,.231,m.warm)
    m.elevation().drum(.0,.0,.113,.046,.046,.081,m.graphite,12)


def lever(m):
    m.beam((.0,.0,.0),(.0,-.169,.228),.052,m.brass,n=8)
    m.beam((-.176,-.169,.228),(.176,-.169,.228),.079,m.white,n=12)


def air(m):
    # Arcs have the same centre and bore through both the roof and shop.
    x=5.322
    line=[(x,5.119,1.532),(x,5.119,3.139)]
    for j in range(1,13):
        a=math.pi*.5*j/12.
        line.append((x,4.151+.968*math.cos(a),3.139+.968*math.sin(a)))
    line.append((x,-3.011,4.107))
    for j in range(1,13):
        a=math.pi*.5*j/12.
        line.append((x,-3.011-.968*math.sin(a),3.139+.968*math.cos(a)))
    line.append((x,-3.979,1.387))
    # Glass envelope, paired brass rails, rubber relief sleeves, hangers.
    for a,b in zip(line,line[1:]):
        # Long glass runs have no closed end caps in the path of the mail.
        if abs(b[2]-a[2])<.0001:
            tube=m.moved(x=a[0],yaw=-90.).section()
            tube.ring(.0,a[2],(-a[1]-b[1])*.5,.209,.209,.012,abs(b[1]-a[1]),m.glass,20)
        elif abs(a[1]-b[1])<.0001:
            m.ring(a[0],a[1],(a[2]+b[2])*.5,.209,.209,.012,abs(b[2]-a[2]),m.glass,20)
        else:
            m.beam(a,b,.407,m.glass,n=14)
        for d in (-.211,.211):
            m.beam((a[0]+d,*a[1:]),(b[0]+d,*b[1:]),.043,m.brass,n=8)
    for y in (5.119,-3.979):
        for z in (1.546,2.058,2.722,3.11):
            m.ring(x,y,z,.244,.244,.063,.068,m.bronze,20)
        m.drum(x,y,1.812,.216,.216,2.717,-1,12,True)
        m.box(x+.343,y,2.169,.123,.114,3.196,m.cobalt,True)
        for z in (2.058,3.11):
            m.beam((x+.235,y,z),(x+.341,y,z),.071,m.bronze,n=8)
    for y in (-3.011,-2.,-1.,.0,1.,2.,3.,4.151):
        m.elevation(x,y,4.107).ring(.0,.0,.0,.253,.253,.055,.088,m.bronze,20)
        if y>=-2.:
            m.beam((x,y,4.357),(x,y,5.077),.049,m.graphite,n=8)
    m.drum(x,-3.979,.614,.533,.533,1.31,m.cobalt,20,True)
    m.drum(x,-3.979,1.263,.449,.449,.127,m.brass,20)
    m.drum(x,-3.979,1.369,.332,.332,.078,m.slate,20)
    # Sorting station and working controls. Each destination is both
    # named and coded by a different number of dots.
    m.box(x,5.119,.629,3.261,1.076,1.179,m.cobalt,True,cut=.178,segments=3)
    m.box(x,5.119,1.2,3.339,1.162,.122,m.bronze,True,cut=.11,segments=2)
    m.drum(x,5.119,1.304,.35,.35,.166,m.brass,18)
    m.box(4.341,5.021,1.652,1.173,.436,.806,m.slate,True,cut=.066)
    m.box(4.341,4.787,1.655,1.093,.078,.729,m.graphite)
    m.box(4.343,4.705,1.997,.224,.024,.019,m.amber)
    m.box(4.341,4.705,1.331,.161,.024,.014,m.steel)
    for j,(label,n) in enumerate((("QUAY",2),("GALLERY",4),("HIGHPORT",6))):
        a=-j*math.tau/3.
        c,s=math.cos(a),math.sin(a)
        u,v=4.341-.307*s,1.652+.268*c
        for k in range(n):
            h=math.tau*k/n
            m.elevation(u+.057*math.cos(h),4.733,v+.046*math.sin(h)).drum(.0,.0,.0,.014,.014,.016,m.warm,8)
        # Outer labels stay off the pointer, detents and brass caps.
        if not j:
            m.text(label,4.664,4.718,1.918,.327,.079,m.linen)
        else:
            m.text(label,u,4.718,1.372,.438,.067,m.linen)
    m.box(6.341,5.096,1.531,.771,.547,.577,m.graphite,True,cut=.072)
    m.box(6.341,4.808,1.534,.583,.041,.52,m.orange)
    m.text("SEND",6.341,4.765,1.374,.372,.097,m.black)
    for u,label in ((4.316,"ROUTE"),(6.333,"LETTER")):
        m.box(u,4.571,.653,1.243,.073,.873,m.bronze)
        m.box(u,4.521,.643,1.033,.031,.472,m.graphite)
        m.text(label,u,4.493,.642,.839,.148,m.linen)
    for j,(z,title) in enumerate(((2.823,"2   QUAY"),(2.521,"4   GALLERY"),(2.223,"6   HIGHPORT"))):
        m.box(4.336,5.286,z,1.593,.136,.303,m.cobalt)
        m.text(title,4.336,5.206,z,1.301,.134,m.linen if j!=2 else m.warm)
    for u in (3.731,4.907):
        m.box(u,5.354,2.382,.093,.093,1.251,m.brass)


def bins(m,columns):
    dice=Random(columns*99364)
    for i in range(columns):
        x=(i+.5-columns*.5)*.582
        m.box(x,.0,1.846,.571,.658,3.693,m.wood,True)
        for j in range(6):
            z=.38+j*.546
            m.box(x,-.337,z,.481,.032,.463,m.black)
            if dice.random()<.48:
                m.box(x,-.386,z,.498,.136,.442,dice.choice((m.bronze,m.timber,m.cobalt)))
                m.box(x,-.471,z,.177,.067,.034,m.brass)
            else:
                for k in range(dice.randrange(1,6)):
                    m.box(x,-.362-k*.027,z-.176+k*.058,dice.uniform(.28,.44),.266,.052,m.linen)
            m.box(x,-.366,z+.247,.184,.03,.046,m.linen)
            m.text(str(j*columns+i+1),x,-.382,z+.244,.127,.026,m.black)
    m.box(.0,-.23,3.652,.586*columns+.095,.652,.14,m.bronze)
    m.box(.0,-.539,3.561,.549*columns,.061,.037,m.warm)


def service(m):
    m.box(-2.487,6.222,.476,4.803,.88,.948,m.wood,True,cut=.123)
    m.box(-2.487,6.222,.963,4.94,1.019,.116,m.bronze,True,cut=.126,segments=3)
    m.box(-2.487,6.222,1.037,4.881,.987,.055,m.stone,True,cut=.126,segments=3)
    m.box(-2.487,5.764,.552,4.57,.052,.594,m.cobalt)
    m.text("CITY MAIL",-2.487,5.722,.566,3.739,.288,m.linen)
    for j in range(3):
        x=-4.26+j*.424
        m.box(x,6.219,1.12,.28,.42,.106,m.bronze,cut=.042)
        m.drum(x,6.218,1.252,.063,.063,.22,m.wood,12)
        m.drum(x,6.218,1.366,.099,.099,.09,m.brass,12)
    for j in range(5):
        m.box(-.833+j*.021,6.187,1.162+j*.128,.792,.562,.125,m.hide if j%2 else m.linen)
        m.box(-.833+j*.021,6.187,1.162+j*.128,.041,.591,.13,m.blue)
    for j,x in enumerate((-5.856,-1.093,4.093)):
        bins(m.moved(x,11.477,.063),7+j)
    bins(m.moved(-8.157,5.261,.063,yaw=90.),11)
    m.box(4.581,9.257,.572,5.987,1.125,1.046,m.timber,True)
    m.box(4.581,9.257,1.164,6.098,1.161,.147,m.bronze)
    for k in range(6):
        u=2.027+k*.958
        m.box(u,9.257,1.526,.721,.714,.57,m.cobalt,True,cut=.063)
        m.box(u,9.257,1.823,.736,.733,.043,m.brass)
        m.box(u,8.896,1.584,.532,.029,.234,m.linen)
        m.text(str(k+1),u,8.876,1.611,.24,.144,m.black)


def build(m):
    # Low house, broad stepped footing toward the curb. The existing
    # sidewalk rises 299 mm at the sill and needs an intermediate tread.
    m.box(.0,6.013,-.074,17.563,12.629,.277,m.stone,True,cut=.166)
    m.box(.0,-2.1,-.027,7.485,3.61,.187,m.stone,True)
    m.box(.0,-4.384,.02,7.448,.962,.233,m.stone,True)
    m.box(.0,-4.992,.067,7.448,.571,.298,m.stone,True)
    m.box(.0,-4.672,.128,7.482,.063,.038,m.brass)
    m.box(.0,12.15,2.52,17.412,.32,5.061,m.hull,True)
    for s in (-1,1):
        m.box(s*8.66,6.056,2.467,.319,12.198,4.929,m.stone,True)
        for i in range(5):
            m.box(s*8.929,1.127+i*2.437,2.509,.251,1.832,4.869,m.timber,True,cut=.095)
        m.box(s*5.418,.0,.502,6.481,.384,1.061,m.hull,True)
        m.window(s*5.418,.0,2.094,6.469,2.223)
        m.box(s*5.418,.0,3.429,6.468,.289,.44,m.bronze,True)
        m.box(s*5.418,.0,4.796,6.482,.289,.523,m.hull,True)
        if s<0:
            m.box(s*5.418,.0,4.093,6.482,.289,.917,m.stone,True)
        else:
            for x,w in ((3.525,2.836),(7.086,3.034)):
                m.box(x,.0,4.093,w,.289,.917,m.stone,True)
        for j in range(6):
            x=s*(2.168+j*1.254)
            m.box(x,.0,2.09,.091,.228,2.398,m.bronze)
        for y in (-1.816,5.547,11.611):
            m.box(s*8.651,y,2.567,.336,.455,5.328,m.bronze,True,cut=.067)
    for x in (-2.126,2.126):
        m.box(x,.0,2.361,.313,.426,4.777,m.bronze,True,cut=.045)
    m.box(.0,.0,4.221,4.328,.332,1.61,m.hull,True)
    m.box(.0,-.326,4.084,6.223,.442,1.101,m.cobalt,True,cut=.107,segments=2)
    m.text("LETTER ROOM",.0,-.568,4.116,5.463,.571,m.linen)
    for x in (-2.878,2.878):
        brass(m,x,-.559,4.11,m.warm)
    # Lightweight canopy and repeating dormer clerestories.
    m.box(.0,5.395,5.133,18.726,14.925,.341,m.hull,True,cut=.258,segments=3)
    m.box(.0,5.359,5.309,18.822,15.042,.091,m.brass,cut=.236,segments=3)
    m.box(.0,5.375,5.403,18.603,14.712,.143,m.cobalt,True,cut=.211,segments=3)
    for j in range(5):
        x=(j-2)*3.386
        m.taper(x,5.674,5.421,2.731,12.264,.287,[(.0,.0),(.295,.0),(.954,.317)],m.stone,n=3)
        m.box(x,-.427,5.788,1.858,.091,.283,m.darkport)
        m.box(x,-.479,5.772,1.766,.038,.054,m.warm)
        m.box(x,5.674,6.396,2.13,11.531,.061,m.darkport,cut=.228)
        m.box(x,5.674,4.959,.781,11.593,.102,m.wood)
        m.box(x,5.674,4.897,.216,11.344,.042,m.white)
    m.box(.0,2.647,.071,2.608,5.188,.017,m.indigo)
    m.box(-2.487,6.632,3.926,4.428,.234,.641,m.cobalt)
    m.text("OUTGOING",-2.487,6.508,3.914,3.664,.332,m.linen)
    for x in (-4.358,-.525):
        m.beam((x,6.632,4.),(x,6.632,4.991),.029,m.bronze,n=8)
    air(m)
    service(m)

