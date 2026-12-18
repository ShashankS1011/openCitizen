"""The Third Bell window and the buyer's working shelves.

Each piece sits on a known bearing surface in local metres. Ceramic bands
share their edges with the body so the glaze cannot flicker or hover.
"""
from __future__ import annotations

import math

from ..waterfront_mesh import oval
from .detail import PORCELAIN


def turn(q, profile, material, sides=26):
    """Turn an outline, optionally changing finish at each new shoulder."""
    last = None
    for z, r, *change in profile:
        ring = oval(.0, .0, z, r, r, sides)
        if last is not None:
            q.band(last, ring, change[0] if change else material)
        last = ring
    q.face(last, material)


def sprig(q, size):
    """Three embossed tea leaves in a vertical plane. Positive height faces out."""
    for a, reach in ((-55., .87), (0., 1.14), (55., .87)):
        r = q.moved(y=-.48*size, yaw=a)
        length = reach*size
        for s, side in ((1., q.brass), (-1., q.sage if a==.0 else q.linen)):
            edge = ((.0,.0),(.117,.141),(.171,.299),(.192,.47),
                    (.164,.633),(.118,.751),(.0,1.))
            r.face([(s*u*size, v*length, .0) for u,v in (edge if s > 0 else edge[::-1])], side)
        r.face([(-.022*size, .0, .003), (.022*size, .0, .003), (.0, length*.88, .003)], q.bronze)
    r = q.moved(y=-.61*size)
    r.face([(-.04*size, -.11*size, .0), (.04*size, -.11*size, .0),
            (.06*size, .19*size, .0), (-.06*size, .19*size, .0)], q.brass)


def packet(q, colour, h=.217, w=.119):
    """Gusseted bags with folded tops and a single seal on the joint."""
    q.taper(.0, .0, .0, w, .113, .018, ((0., .009), (.023, .0), (.68*h, .0)), q.linen)
    q.loft([[(u*w, v*d, a*h) for u,v in ((-.47,-1),(.47,-1),(.47,1),(-.47,1))]
            for a,d in ((.666, .054), (.947, .008))], q.linen)
    q.box(.0, -.003, h*.939, w, .029, .021, colour)
    q.box(.0, -.057, h*.419, w*.467, .006, h*.362, colour)
    q.box(.0, -.061, h*.371, w*.268, .006, .007, q.brass)


def bowl(q, band, count=1):
    for i in range(count):
        base = q.moved(z=i*.048)
        # Only the last bowl needs the glazed inside.
        profile = [(.0,.039),(.013,.039,band),(.024,.059),(.052,.078),
                   (.075,.085),(.084,.087,band)]
        if i==count-1:
            profile.extend(((.084,.078),(.054,.071),(.021,.041)))
        turn(base, profile, PORCELAIN, 20)


def jar(q, r, h, glaze, band):
    """Shouldered tea caddy with a snug wooden bung and an inlaid metal lip."""
    turn(q, ((.0,.69*r),(.048*h,.69*r),(.09*h,.78*r,band),
             (.183*h,.901*r),(.29*h,.969*r),(.441*h,r),(.588*h,r),
             (.657*h,.982*r),(.69*h,.958*r,band),
             (.797*h,.842*r),(.844*h,.589*r),(.929*h,.565*r),
             (.948*h,.636*r,band),(.966*h,.637*r,band)), glaze)
    q.drum(.0,.0,.982*h,.568*r,.568*r,.036*h,q.wood,16)
    q.drum(.0,.0,h+.012,.155*r,.155*r,.027,q.brass,10)


def tools(q):
    # A scoop and trimming tongs left in a flared porcelain holder.
    turn(q, ((.0,.054),(.021,.053),(.174,.072),(.188,.074,q.cobalt),
             (.188,.063),(.121,.056)), PORCELAIN, 14)
    for i, (dx, dy, h) in enumerate(((.073,.031,.33),(-.089,.021,.295),(-.031,-.045,.349))):
        q.beam((dx*.28,dy*.28,.122),(dx,dy,h),.012,q.timber,n=6)
        if i==0:
            q.elevation(dx,dy,h).drum(.0,.017,.0,.03,.048,.008,q.brass,10)


def kettle(q, glaze, band):
    """Stoneware kettle with a turned neck, swept open spout and arched bail."""
    turn(q, ((.0,.082),(.016,.082,band),(.024,.109),(.045,.136),(.081,.154),
             (.122,.159),(.151,.156),(.166,.151,band),(.187,.142),(.202,.129),
             (.228,.091),(.242,.092,band),(.249,.083),(.258,.042)), glaze, 36)
    q.drum(.0,.0,.271,.023,.033,.029,q.wood,14)
    # Sweep the tapered pourer, keeping its mouth open and dark.
    neck = ((.109,.091,.048,-.25),(.159,.111,.04,-.58),(.195,.151,.03,-.98),
            (.223,.216,.021,-1.02),(.239,.238,.023,-.68),(.239,.238,.015,-.68))
    rings = []
    for x,z,r,a in neck:
        rings.append([(x+h*math.sin(a),v,z+h*math.cos(a)) for v,h,_ in oval(.0,.0,.0,r,r,12)])
    q.loft(rings[:-1],glaze,caps=False)
    q.band(rings[-2],rings[-1],band)
    q.face(rings[-1],q.black)
    handles=[]
    for i in range(21):
        a=math.pi*i/20.
        handles.append([((.131+r)*math.cos(a),v,.191+(.226+r)*math.sin(a))
                        for r,v,_ in oval(.0,.0,.0,.01,.014,8)])
    for i,(a,b) in enumerate(zip(handles,handles[1:])):
        q.band(a,b,band if i in (0,1,6,13,18,19) else q.timber if i<6 or i>13 else q.wood)


def flower(q):
    """A single cut branch, secured under the lip of a celadon bud vase."""
    turn(q, ((.0,.049),(.016,.047,q.brass),(.039,.071),(.09,.08),
             (.156,.071),(.195,.038),(.234,.029),(.257,.033,q.brass)), q.blue, 18)
    points = ((.0,.0,.234),(-.041,.011,.347),(-.018,.016,.425),(.091,.0,.537))
    for a,b in zip(points,points[1:]):
        q.beam(a,b,.009,q.wood,n=5)
    for i,(x,y,z) in enumerate(((-.133,.015,.404),(.128,.041,.436),(-.064,.03,.511),(.088,.0,.538))):
        stem=points[min(i+1,2)]
        q.beam(stem,(x,y,z),.006,q.timber,n=5)
        tip=q.elevation(x,y,z)
        for k in range(5):
            e=tip.moved(yaw=72.*k+31.*i)
            petal=[(.0,.0,.0),(.014,.022,.004),(.009,.033,.006),
                   (.0,.036,.008),(-.009,.031,.005),(-.011,.024,.0)]
            e.face(petal,PORCELAIN)
            e.face(petal[::-1],PORCELAIN)
        tip.drum(.0,.0,.0,.011,.011,.014,q.brass,6)
        leaf=q.elevation(*stem).moved(yaw=66.*i+37.)
        leaf.face([(.0,.0,.0),(.019,.054,.009),(.0,.091,.0),(-.021,.056,.0)],q.leaf)


def tray(q, w, height=.026):
    q.taper(.0,.0,.0,w,.341,.057,((.0,.016),(.014,.0),(height,.0)),q.wood)
    q.rim(.0,.0,height,w,.341,.012,.057,.009,q.brass)
    return q.moved(z=height)


def bundle(q, w, colour, n):
    """Tied paper parcels for the next shipment."""
    for i in range(n):
        u=q.moved(z=.062*i,yaw=3.6*i)
        u.box(.0,.0,.031,w,.219,.062,q.linen,cut=.023)
        u.box(-.134*w,.0,.031,.034,.222,.066,colour)
        u.box(.0,.021,.031,w+.005,.023,.069,q.brass)




def mountain(q, w, h):
    """Marquetry of the tea hills. Keep a dark field below the ridgeline."""
    q.box(.0,.0,.0,w,h,.037,q.indigo,cut=.066)
    q.rim(.0,.0,.018,w,h,.014,.066,.016,q.brass,3)
    q.drum(.128*w,.087*h,.021,.161*h,.161*h,.009,q.brass,32)
    # The two nearer ridges overlap the lower slope and the sun.
    for j, (points, material) in enumerate((
        ((.42,.326,.534,.563,.725,.527,.459,.586,.612,.554,.742,.567,.371),q.cobalt),
        ((.395,.518,.462,.36,.221,.281,.33,.456,.48,.37,.315,.296,.161),q.fabric),
        ((.313,.248,.349,.306,.197,.142,.172,.198,.25,.308,.364,.385,.352),q.wood)
    )):
        z=.027+j*.004
        base=.07-.5
        row=[((i/(len(points)-1)-.5)*.928*w,(v-.5)*h) for i,v in enumerate(points)]
        for (a,b),(x,y) in zip(row,row[1:]):
            q.face(((a,base*h,z),(x,base*h,z),(x,y,z),(a,b,z)),material)
            # A hairline of inlaid bronze along the crest.
            q.face(((a,b,z),(x,y,z),(x,y+.012*h,z),(a,b+.012*h,z)),q.brass)
    for i in range(3):
        q.box((-.264+i*.061)*w,(.262+i*.043)*h,.024,(.128+i*.061)*w,.014*h,.009,q.linen)


def stand(m):
    """Stepped merchandise bays frame an open recess behind the buyer."""
    # These coordinates match the fixed apothecary drawers. The bottom
    # of the old cabinet rail is low enough to see through the doorway.
    m.box(1.709,8.592,1.858,3.314,.048,2.243,m.indigo)
    m.box(1.71,8.386,2.959,3.401,.451,.074,m.wood)
    m.box(1.71,8.211,2.903,3.318,.052,.041,m.warm)
    for x in (.073,3.343,1.179,2.247):
        m.box(x,8.392,1.858,.049,.398,2.19,m.wood)
        m.box(x,8.195,1.879,.024,.017,2.093,m.brass)
    for x,z,w in ((1.71,1.176,3.278),(1.71,2.496,3.278),
                  (.624,1.795,1.079),(2.794,1.716,1.076)):
        m.box(x,8.39,z-.034,w,.401,.068,m.timber,cut=.014)
        m.box(x,8.185,z-.032,w,.031,.029,m.brass)
        m.box(x,8.208,z-.071,w,.042,.017,m.bronze)
        # Diffuser recessed into the underside, visible only from below.
        m.box(x,8.254,z-.071,w-.09,.031,.008,m.warm)
    mountain(m.elevation(1.713,8.545,2.171),.92,.417)
    for s in (-1.,1.):
        for i in range(3):
            m.box(1.713+s*(.442+i*.023),8.533,1.561,.011,.031,.773,m.bronze)
    # Upper shelf. Paired storage jars, folded parcels, unpriced samples.
    for x,r,h,c in ((.281,.123,.301,m.fabric),(.612,.146,.336,PORCELAIN),(.926,.102,.245,m.blue)):
        jar(m.moved(x,8.38,2.496),r,h,c,m.brass)
    bundle(m.moved(1.479,8.399,2.496,yaw=-6.),.399,m.wine,3)
    bundle(m.moved(1.949,8.374,2.496,yaw=4.),.374,m.fabric,2)
    for x,y,h,c,a in ((2.391,8.351,.222,m.wine,7.),(2.566,8.354,.256,m.wine,11.),
                     (2.761,8.34,.217,m.cobalt,-5.)):
        packet(m.moved(x,y,2.496,yaw=a),c,h,.142)
    jar(m.moved(3.099,8.341,2.496),.129,.284,m.cobalt,m.brass)
    # Left, mountain cuttings beside two finished caddies. Right,
    # kettle, matching cups and spare bowls, ready to be taken down.
    flower(m.moved(.891,8.349,1.795))
    jar(m.moved(.31,8.353,1.795),.133,.409,PORCELAIN,m.cobalt)
    jar(m.moved(.584,8.361,1.795),.104,.24,PORCELAIN,m.cobalt)
    display=tray(m.moved(2.794,8.385,1.716),.971)
    kettle(display.moved(.167,yaw=169.),PORCELAIN,m.blue)
    bowl(display.moved(-.338,-.03),m.blue,2)
    # Low working shelves. Each set has room for a hand to lift it.
    low=tray(m.moved(.627,8.382,1.176),.989)
    kettle(low.moved(-.214,yaw=-14.),m.cobalt,m.brass)
    bowl(low.moved(.216,-.021),m.brass,2)
    bowl(low.moved(.392,.024),m.cobalt)
    tools(m.moved(2.478,8.396,1.176))
    bundle(m.moved(2.94,8.354,1.176,yaw=4.),.409,m.fabric,3)
    # A bottom rail and two housings carry the small drawers below the
    # service ledge. Leave the centre free for the buyer's working space.
    m.box(1.71,8.378,.752,3.302,.396,.063,m.wood,cut=.015)
    m.box(1.71,8.175,.754,3.272,.021,.018,m.brass)
    for x in (.625,2.795):
        m.box(x,8.439,.944,1.062,.268,.323,m.wood)
    for x in (.292,.625,.958,2.462,2.795,3.128):
        m.box(x,8.339,.939,.313,.171,.302,m.timber,cut=.009)
        m.box(x,8.247,.979,.142,.021,.051,m.bronze)
        m.box(x,8.233,.979,.113,.009,.037,m.linen)
        m.box(x,8.224,.896,.139,.062,.021,m.brass,cut=.008)


def windows(m):
    # Nothing crosses the original glazing or the mullions. Woodwork
    # carries an individual still life at each window facing the arcade.
    for x in (3.071,7.419):
        for z in (.865,1.447):
            m.box(x,.264,z,1.87,.319,.052,m.timber,cut=.028)
            m.box(x,.097,z+.011,1.864,.017,.064,m.brass)
        for u in (x-.909,x+.909):
            m.box(u,.168,1.486,.046,.207,1.242,m.wood)
            m.box(u,.054,1.656,.017,.029,.426,m.brass)
    kettle(m.moved(2.686,.209,1.473,yaw=-7.),PORCELAIN,m.cobalt)
    bowl(m.moved(3.131,.213,1.473),m.cobalt)
    bowl(m.moved(3.332,.199,1.473),m.cobalt,2)
    flower(m.moved(3.721,.217,1.473))
    bundle(m.moved(2.528,.225,.891,yaw=5.),.42,m.wine,3)
    for x,h in ((3.091,.279),(3.412,.363),(3.719,.251)):
        jar(m.moved(x,.235,.891),.124,h,m.cobalt,m.brass)
    for x,r,h,c in ((6.807,.116,.381,PORCELAIN),(7.108,.15,.299,m.blue),
                    (7.459,.111,.229,m.fabric)):
        jar(m.moved(x,.222,1.473),r,h,c,m.brass)
    tools(m.moved(7.879,.231,1.473))
    bowl(m.moved(6.792,.23,.891),m.cobalt,3)
    bowl(m.moved(7.006,.209,.891),m.cobalt,2)
    kettle(m.moved(7.762,.199,.891,yaw=169.),m.cobalt,m.brass)
    # Keep the tasting tins and their individual lids clear. These parcels
    # are on the shallow timber sill behind them, on the shop side of glass.
    for x,c,count in ((-7.896,m.wine,3),(-6.918,m.fabric,2),(-4.268,m.wine,3),(-3.479,m.cobalt,2)):
        for j in range(count):
            packet(m.moved(x+j*.149,.157,.85,yaw=-3.+6.*j),c,.202+.046*(j%2))

