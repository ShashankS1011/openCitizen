"""Carved screens and restored joinery in three existing corner taverns.

The active hall has an old vault door, a cage lift and a row of working
shutters. All three are the original rooms. Nothing spans the opening or
shaft; every fitting attaches to a measured face of the runtime liners.
Units use the building's exact local frame in metres.
"""
from __future__ import annotations

from math import sin,cos,pi
from random import Random

from .craft import WOOD,CHAR,SACK,AWNING,WOOL,SLATE,IVORY,CHALK,CLAY,BELT,LIME,prism,crest,rivet,plate
from .keepsakes import turned,aloe,manuscript,tray
from ..rain_house.craft import lantern,quatrefoil
from ..waterfront_mesh import oval

LEFT=-7.95
RIGHT=-.32
FRONT=-8.05
BACK=1.824
BEAMS=(-5.55,-3.05,-.55)
EYE=(-4.13,-3.05,3.08)
HALL=(-7.95,-8.05,.0,-.32,1.954,3.6)
HOUSES={"bldg_00047_u0":"oasis","bldg_00032_u0":"brass","bldg_00031_u0":"refuge"}


def verify(h):
    rooms=[q for q in h["rooms"] if q["floor_idx"]==0 and q["role"]=="kharis_cantina_hall"]
    if (h["parent_part_id"]!="kwg_wall_corner_bastion_16m" or len(rooms)!=1 or
        tuple(rooms[0]["local_aabb"])!=HALL or h["interior_doors"][0]["local_pos"]!=[-5.635,1.954,.0] or
        h["interior_doors"][0]["width_m"]!=1.25 or h["flush_street_doorway"]["local_pos"]!=[-4.135,-8.05,.0]):
        raise ValueError("Mismatched public room in "+h["unit_id"])
    beams=[d["local_center"][1] for d in h["structural_details"]
           if d["room_id"]==rooms[0]["room_id"]and d["kind"]=="ceiling_vault_beam"]
    if tuple(beams)!=BEAMS:
        raise ValueError("No supporting beams in "+h["unit_id"])


def fittings(h):
    verify(h)
    yield "bastion",(.0,.0,.0,.0,1.)
    yield HOUSES[h["unit_id"]],(.0,.0,.0,.0,1.)


def scar(p,x,y,z,w,h,seed,mat):
    """Individual flaked edges and nicks, with a dark core inside the scar."""
    rng=Random(seed)
    q=p.moved(x,y,z,rng.uniform(-17.,17.))
    for i in range(8):
        u=rng.gauss(.0,w*.31)
        v=rng.gauss(.0,h*.31)
        a=rng.uniform(.034,.21)*w
        b=rng.uniform(.091,.39)*h
        prism(q,[(u-a,v),(u,v-b),(u+a,v-.18*b),(u+.26*a,v+b)],.0007*i,.002,mat if i else p.stone)


def threshold(p,center,width,depth,lifted=False):
    """Flush four-millimetre inlays within the existing slab."""
    q=p.moved(*center)
    q.box(.0,.0,.001,width,depth,.006,p.deck,cut=.019)
    n=max(4,round(width/.218))
    pitch=(width-.028)/n
    for i in range(n):
        x=(i-(n-1)*.5)*pitch
        q.box(x,.0,.004,pitch-.009,depth-.023,.005,p.stone if i%3 else p.hull,cut=.011)
    for s in (-1.,1.):
        q.box(.0,s*(depth*.5-.039),.006,width-.049,.018,.003,p.bronze)
    if lifted:
        q.box(.0,.0,.006,width-.043,.038,.004,CHAR)
        for i in range(n*2):
            q.box(((i+.5)/n-.995)*width*.5,.0,.008,pitch*.477,.03,.003,p.bronze)


def floor(p):
    # Border the old kilim with one narrow glazed runner. It does not
    # cover the room's actual rug, its seats, amphorae or low cargo.
    for sign in (-1.,1.):
        base=p.moved(-4.13,-3.05,yaw=90.-90.*sign)
        u=2.928
        for j in range(18):
            x=(j-8.5)*.25
            q=base.moved(x,u)
            q.box(.0,.0,.001,.245,.151,.009,p.deck if j%3 else p.stone,cut=.007)
            if j%2:
                plate(q,.0,.0,.212,.127,.005,p.sand,.004)
                plate(q,.0,.0,.118,.068,.007,CLAY,.004)
        for s in (-1.,1.):
            base.box(.0,u+.086*s,.001,4.532,.02,.01,p.bronze)
        # A vertical side at either edge of the rug.
        for j in range(17):
            base.box(2.314,.333*(j-8),.0,.14,.327,.01,p.hull if j%3 else p.stone,cut=.009)
        base.box(2.251,.0,.004,.014,5.602,.005,p.bronze)
    threshold(p,(-4.135,-7.787,.0),2.447,.494,True)
    threshold(p,(-5.635,1.596,.0),1.189,.414)
    rng=Random(1794)
    for j in range(12):
        scar(p,rng.uniform(-5.121,-3.219),rng.uniform(-7.484,-6.48),.001,.103,.026,81+j,p.stone)


def strakes(p,w,seed,cap=True):
    """Blue glazed dado, a repointed skirting and polished cap."""
    rng=Random(seed)
    q=p.elevation()
    q.box(.0,.464,.002,w,.905,.061,p.deck)
    n=max(2,round(w/.264))
    pitch=w/n
    for i in range(n):
        x=(i-(n-1)*.5)*pitch
        for j in range(3):
            mat=(CLAY if i%9 else p.stone)if j==0 else (p.stone if rng.random()<.79 else p.hull)
            q.box(x,.164+.226*j,.032+rng.uniform(-.002,.002),pitch-.012,.219,.051,mat,cut=.009)
        q.box(x,.804,.033,pitch-.009,.133,.054,p.cobalt if i%7 else SLATE)
        plate(q,x,.805,pitch*.931,.122,.057,p.sand,.016)
        plate(q,x,.805,pitch*.571,.076,.065,p.blue,.009)
        if i%4==1:
            scar(q,x,.352,.061,pitch*.373,.021,i+41,p.stone)
    q.box(.0,.054,.037,w,.109,.073,p.deck,cut=.009)
    q.box(.0,.118,.071,w,.026,.033,p.bronze)
    q.box(.0,.712,.061,w,.024,.032,CHAR)
    if cap:
        q.box(.0,.919,.047,w,.091,.089,WOOD)
        q.box(.0,.908,.083,w,.029,.042,p.bronze)


def architrave(p,width,depth,height,bay):
    """Outer lintel on the old stepped arch. The stone cheeks end
    outside the original 1.25 m throat, leaving both returns visible."""
    q=p.elevation()
    r=.5*width
    c=r+.102
    for s in (-1.,1.):
        x=s*c
        # Split the stone in lengths a mason could actually carry.
        q.box(x,.5*height,.017,.146,height,.074,p.deck)
        n=10 if bay else 8
        step=(height-.361)/n
        for i in range(n):
            y=.249+(i+.5)*step
            q.box(x,y,.051,.133,step-.009,.077,p.sand if i%5 else p.hull,cut=.012)
            if i%3==2:
                q.box(x,y,.085,.109,.072,.033,p.blue)
                rivet(q,x,y,.107,.019,p.bronze)
            if i in (0,3,7):
                scar(q,x,y-.04,.091,.044,.032,332+i,p.stone)
        for v,w,h,m in ((.121,.173,.242,CLAY),(.257,.153,.037,p.deck),
                        (height-.167,.168,.078,p.bronze),(height-.09,.194,.109,WOOD)):
            q.box(x,v,.058,w,h,.133,m,cut=.009)
        q.box(x+.061*s,height-.314,.019,.043,.631,.059,WOOD)
    q.box(.0,height+.067,.067,width+.48,.129,.181,CHAR,cut=.014)
    q.box(.0,height+.066,.152,width+.398,.107,.029,p.woodgrain)
    q.box(.0,height+.124,.169,width+.483,.031,.048,p.bronze)
    n=19 if bay else 11
    for j in range(n):
        x=(j-(n-1)*.5)*(width+.25)/n
        plate(q,x,height+.062,.106,.084,.171,p.sand,.015)
        rivet(q,x,height+.066,.181,.014,p.bronze)
    # A blind, pointed relief above the vault, with a short half-round
    # voussoir course. The doorway itself stays square and fully open.
    if not bay:
        def point(k,r):return r*.819*cos(k),height+.138+r*.493*sin(k)
        for j in range(17):
            a,b=pi*j/17.+.003,pi*(j+1)/17.-.003
            prism(q,[point(a,.741),point(b,.741),point(b,1.),point(a,1.)],.054,.126,
                  p.sand if j%2 else CLAY)
            prism(q,[point(a,.646),point(b,.646),point(b,.719),point(a,.719)],.081,.063,p.bronze)
        q.box(.0,height+.17,.058,1.046,.079,.081,CHAR)
        for i in range(7):
            x=(i-3)*.151
            q.box(x,height+.262,.061,.028,.227 if abs(i-3)>1 else .387,.058,WOOD)
        quatrefoil(p,.0,-.127,height+.29,.115,p.bronze,p.cobalt)
    else:
        q.box(.0,height+.216,.059,width+.33,.16,.11,p.stone)
        for i in range(13):
            x=(i-6)*.216
            plate(q,x,height+.211,.192,.139,.119,p.cobalt if i%2 else CHAR,.021)
            plate(q,x,height+.211,.104,.093,.131,p.sand,.016)

def lantern_cage(p):
    # Brass rings and open trefoil ribs dress the original light, centred
    # at z=3.08. Its original shade, rod and light remain inside.
    q=p.moved(*EYE)
    q.ring(.0,.0,.106,.491,.491,.083,.049,CHAR,36)
    q.ring(.0,.0,.088,.433,.433,.024,.041,p.brass,36)
    q.ring(.0,.0,-.227,.298,.298,.022,.037,p.bronze,24)
    for i in range(12):
        v=q.moved(yaw=i*30.)
        v.drum(.432,.0,.172,.022,.022,.141,p.bronze,7)
        for u,w,h in ((.437,.362,.031),(.353,.332,-.061),(.322,.289,-.158)):
            v.beam((u,.0,h+.061),(w,.0,h-.061),.019,p.bronze,n=6)
        if i%2==0:
            v.beam((.324,.0,-.117),(.326,.0,-.241),.013,WOOD,n=5)
            v.drum(.326,.0,-.261,.018,.018,.046,p.blue,7)
            v.drum(.326,.0,-.292,.025,.025,.032,p.bronze,7)
    for x in (-.4,.4):
        q.box(x,.0,.153,.202,.299,.127,CHAR,cut=.022)


def trusses(p):
    # Centre of each original UE beam sits at 3.38 - .12 + .02 m.
    # Its underside is still visible between the outer cheeks.
    for i,y in enumerate(BEAMS):
        q=p.moved(-4.135,y)
        for side in (-1.,1.):
            q.box(.0,side*.127,3.274,7.571,.058,.231,WOOD)
            q.box(.0,side*.144,3.188,7.499,.031,.023,p.bronze)
            q.box(.0,side*.106,3.146,7.561,.109,.047,CHAR)
            for joint in (-3.426,-2.989,-1.237,1.237,2.989,3.426):
                q.box(joint,side*.125,3.224,.072,.101,.173,p.bronze,cut=.009)
                q.box(joint,side*.121,3.121,.082,.126,.038,p.woodgrain)
        for side in (-1.,1.):
            a=q.moved(side=side)
            # A pair of arch haunches stiffens each turn. Both settle onto
            # the upper course above the head of the louvred window strip.
            for h,z,x,w,d,m in ((.133,3.308,3.632,.4,.36,p.stone),
                                 (.086,3.183,3.618,.416,.306,CHAR),
                                 (.096,3.084,3.632,.309,.276,WOOD),
                                 (.078,2.986,3.681,.244,.247,p.sand)):
                a.box(x,.0,z,w,d,h,m,cut=.023)
            for f in (-1.,1.):
                u=a.elevation(.0,.142*f,.0)
                prism(u,[(3.021,3.119),(3.629,2.856),(3.684,3.109)],.0,.062,CHAR)
                u.beam((3.027,3.097,.0),(3.631,2.842,.0),.057,p.woodgrain,n=6)
            for k in range(3):
                t=(k+.5)/3.
                a.box(3.104+t*.463,.0,3.059-t*.194,.046,.351,.064,p.bronze,cut=.009)
            a.drum(3.73,.0,2.87,.073,.073,.224,WOOD,8)
            a.drum(3.73,.0,2.752,.085,.085,.058,p.bronze,9)
    for a in (-1.,1.):
        q=p.moved(-4.135,-3.046,side=a)
        q.box(3.702,.0,3.272,.248,9.976,.258,p.woodgrain)
        q.box(3.62,.0,3.185,.139,9.949,.109,WOOD)
        q.box(3.615,.0,3.127,.114,9.932,.029,p.bronze)
        # Side gallery of exposed narrow split cane above contrasting
        # painted binders. The middle panels retain the old plaster.
        rnd=Random(29+int(a))
        for center_y in BEAMS:
            v=center_y+3.046
            for j in range(12):
                x=3.522-.074*j
                q.box(x,v+.009,3.328,.066,2.493,.128,WOOD if rnd.random()<.74 else p.woodgrain)
        q.box(2.65,.0,3.283,.098,9.993,.202,CHAR)
        q.box(2.65,.0,3.181,.119,9.964,.034,p.woodgrain)
        q.box(2.632,.0,3.161,.049,9.902,.019,p.bronze)
        # A narrow prayer rail, with small cap blocks projecting below.
        for i in range(14):
            y=(i-6.5)*.691
            q.box(3.601,y,3.131,.215,.106,.134,WOOD,cut=.011)
    lantern_cage(p)


def soffit(p):
    """Two octagonal central fields sit between the old beams."""
    for i,cy in enumerate((-4.304,-1.793)):
        q=p.moved(-4.135,cy,3.38)
        for y in (-1.022,1.022):
            q.box(.0,y,-.051,5.261,.054,.13,p.woodgrain)
            q.box(.0,y,-.109,5.247,.086,.029,p.bronze)
        q.drum(.0,.0,-.057,1.207,.926,.142,WOOD,8)
        q.ring(.0,.0,-.131,1.239,.957,.093,.09,CHAR,8)
        q.ring(.0,.0,-.164,1.175,.888,.033,.053,p.bronze,8)
        q.drum(.0,.0,-.123,1.13,.841,.037,p.sand,8)
        q.ring(.0,.0,-.137,.581,.556,.129,.047,p.woodgrain,16)
        q.drum(.0,.0,-.151,.433,.433,.052,p.cobalt if i else p.sage,16)
        for j in range(8):
            u=q.moved(yaw=45.*j)
            plate(u,.247,.0,.307,.123,-.177,p.sand,.032)
            u.drum(.248,.0,-.193,.027,.027,.021,p.bronze,n=7)
            x=.902*cos(pi*j/4.)
            y=.711*sin(pi*j/4.)
            q.drum(x,y,-.159,.068,.068,.046,CLAY,8)
        q.drum(.0,.0,-.201,.107,.107,.092,p.bronze,12)
        for s in (-1.,1.):
            for x in (1.32,2.578):
                q.box(s*x,.0,-.047,.079,2.117,.111,WOOD)
            for v in range(8):
                x=s*(1.448+v*.146)
                q.box(x,.0,-.03,.141,2.034,.084,p.stone if v%3 else CHALK)
            q.box(s*1.939,.0,-.094,1.234,.072,.088,WOOD)


def rear(p):
    q=p.moved(-5.635,BACK,.0)
    architrave(q,1.25,.26,2.381,False)
    # Above the left spice rack, with a shallow fitted shelf and the
    # sort of smoky hooks and old lids that collect by a cook's door.
    t=q.moved(-1.554)
    t.box(.0,-.083,1.543,1.205,.233,.072,WOOD,cut=.012)
    t.box(.0,-.201,1.549,1.191,.027,.023,p.bronze)
    t.box(.0,-.039,2.536,1.243,.176,.093,p.woodgrain)
    for sign in (-1.,1.):
        t.box(.548*sign,-.019,2.044,.089,.107,1.138,p.woodgrain,cut=.011)
        t.box(.548*sign,-.047,1.583,.112,.14,.114,p.wood)
        t.box(.548*sign,-.047,2.473,.12,.107,.183,CLAY)
    g=t.elevation()
    g.box(.0,2.041,.012,1.066,.951,.076,CHAR)
    g.box(.0,2.254,.067,.971,.096,.072,WOOD)
    for i,x in enumerate((-.341,-.106,.093,.312)):
        r=(.083,.111,.063,.117)[i]
        h=2.039-i*.06+.071*(i%2)
        g.drum(x,2.253,.101,.034,.034,.058,p.bronze,7)
        g.box(x,.5*(h+2.239),.119,.022,2.23-h,.024,p.woodgrain)
        g.drum(x,h,.129,r,r,.043,p.bronze if i%2 else CLAY,14)
        g.drum(x,h,.151,r*.812,r*.812,.023,p.tire,14)
        g.drum(x,h,.159,r*.303,r*.303,.021,p.sand,14)
        turned(t,x,-.108,1.5785,.074 if i in (1,3) else .053,.141+.064*(i%2),IVORY if i%2 else SLATE,p.bronze)
    # The raised crest is above head height and outside the adjacent
    # cage call plate. The votive's centre is warm glass, the rest metal.
    t=q.moved(1.584)
    t.box(.0,.006,1.988,1.269,.063,1.955,p.hull,cut=.038)
    t.box(.0,-.031,1.984,1.187,.034,1.807,WOOD)
    t.box(.0,-.047,1.998,1.096,.041,1.715,p.stone)
    t.box(.0,-.07,2.113,1.011,.023,1.406,p.cobalt)
    for sign in (-1.,1.):
        t.box(sign*.53,-.075,2.113,.037,.046,1.589,p.bronze)
    g=t.elevation()
    for m in range(3):
        y=1.274+m*.13
        g.box(.0,y,.089,.975,.018,.029,p.bronze)
    quatrefoil(t,.0,-.134,2.593,.172,p.bronze,CHAR)
    t.box(.0,-.214,2.431,.106,.347,.077,CHAR)
    t.beam((.0,-.079,2.214),(.0,-.299,2.426),.047,p.bronze,n=7)
    lantern(t,.0,-.339,1.911,.147,.451,p.lit,.29)
    t.box(.0,-.039,.482,1.29,.142,.781,p.deck,cut=.031)
    t.box(.0,-.074,.512,1.172,.117,.583,p.stone,cut=.015)
    t.box(.0,-.073,.923,1.33,.163,.084,WOOD,cut=.017)
    t.box(.0,-.112,.098,1.264,.132,.177,SLATE)


def shutters(p):
    # Runtime west wall origin is -8.17, length 14.224 m in local Y.
    # Piers are 65 cm wide offshore of the first shutter cheek.
    p.box(LEFT+.022,-3.16,1.742,.152,9.357,.071,p.woodgrain)
    p.box(LEFT+.086,-3.16,1.777,.047,9.342,.024,p.bronze)
    p.box(LEFT+.038,-3.16,1.674,.058,9.357,.039,p.hull)
    for j in (1,2,3):
        cy=-8.17+14.224*j/5.
        q=p.moved(LEFT,cy,yaw=90.)
        q.box(.0,-.029,2.398,.551,.103,1.254,p.hull,cut=.034)
        q.box(.0,-.087,2.431,.437,.041,1.146,p.stone)
        for x in (-.226,.226):
            q.box(x,-.091,2.396,.041,.048,1.223,p.woodgrain)
        q.box(.0,-.086,2.894,.566,.106,.141,WOOD)
        v=q.elevation()
        for i in range(5):
            plate(v,.0,1.904+i*.169,.234,.161,.114,p.cobalt if i%2 else p.blue)
            plate(v,.0,1.904+i*.169,.126,.071,.122,p.sand)
        # Pulled draw cords go down one cheek of the old shade. The
        # weighted knot can be caught on a dowel to hold the screen.
        for x in (.351,.376):
            q.beam((x,-.116,3.117),(x,-.128,2.027+.097*(x>.371)),.012,SACK,n=5)
            q.drum(x,-.128,2.019+.097*(x>.371),.025,.025,.044,WOOD,10)
        q.box(.361,-.086,3.131,.163,.25,.086,p.woodgrain,cut=.016)


def hall(p):
    trusses(p)
    patina(p)
    floor(p)
    rear(p)
    shutters(p)
    # Low wear rails terminate before any casing or furniture.
    strakes(p.moved(RIGHT,-3.09,yaw=-90.),8.758,71)
    strakes(p.moved(LEFT,-3.066,yaw=90.),9.039,13)
    p.box(RIGHT-.049,-3.191,.072,.126,9.069,.159,p.deck,cut=.009)
    p.box(LEFT+.021,-3.189,.072,.098,9.112,.142,p.deck,cut=.009)
    architrave(p.moved(-4.135,FRONT,yaw=180.),2.619,.24,2.612,True)
    for s in (-1.,1.):
        strakes(p.moved(-4.135+2.779*s,FRONT,yaw=180.),1.894,24+int(s))


def south_oasis(p):
    from .oasis import relief
    from . import traces
    soffit(p)
    relief(p.moved(RIGHT,-3.05,1.937,yaw=-90.))
    traces.crockery(p.moved(RIGHT,-.051,yaw=-90.,side=.801))
    traces.curtain(p.moved(RIGHT,-6.551,yaw=-90.),True)
    kitchen(p)

def patina(p):
    from . import traces
    for x,y,a,seed in ((RIGHT,1.258,-90.,126),(LEFT,-7.911,90.,122),(RIGHT,-5.435,-90.,609),
                        (-4.596,BACK,.0,613),(-5.974,FRONT,180.,771),(-2.497,FRONT,180.,991)):
        v=p.moved(x,y,1.05,yaw=a).elevation()
        traces.worn(v,1.719,seed,p.hull)
    for h in range(6):
        y=-7.221+1.262*h
        traces.marks(p.moved(LEFT,y,1.677,yaw=90.).elevation(),h+131)
    # Dark marks beneath the roof caused by a leaking join between
    # metal flashing and the exterior clay.
    for i,x in enumerate((-7.014,-6.021,-4.321)):
        traces.marks(p.elevation(x,BACK,3.316),i+331)


def kitchen(p):
    from . import panels,traces
    panels.pans(p.moved(-1.384,FRONT,2.401,yaw=180.))
    # There is no shelf in the entrance itself. Three mugs sit on
    # the shadowed wall to the side, above the original amphorae.
    v=p.moved(-6.834,FRONT,yaw=180.)
    v.box(.0,-.056,1.479,1.621,.255,.054,p.woodgrain,cut=.017)
    v.box(.0,-.178,1.467,1.599,.021,.047,p.bronze)
    for s in (-1.,1.):
        v.box(s*.611,-.03,1.315,.071,.143,.311,CHAR,cut=.009)
        v.beam((.611*s,-.084,1.204),(.611*s,-.163,1.452),.034,p.woodgrain,n=6)
    for j in range(4):
        x=(j-1.5)*.176-.317
        turned(v,x,-.069,1.506,.073,.174-.013*j,p.cobalt if j%2 else p.sand,p.bronze)
    traces.jug(v,.154,-.074,1.506,.088,.364,CLAY)
    traces.jug(v,.477,-.075,1.506,.104,.287,IVORY)
    v.box(.0,.009,2.303,1.529,.094,.704,p.adobe)
    v.box(.0,-.033,2.303,1.405,.077,.618,p.stone,cut=.029)
    v.box(.0,-.073,2.303,1.337,.068,.534,CHAR,cut=.017)
    for sign in (-1.,1.):
        v.box(.628*sign,-.111,2.301,.024,.474,.029,p.bronze)
    v.text("TAMARIND",.0,-.115,2.403,1.069,.134,p.sand)
    v.text("FIG AND ALMOND",.0,-.115,2.218,1.126,.091,p.linen)


def postern(p):
    """Small owner-led tavern. Faded loom, customer receipts and herbs."""
    from . import panels,traces,cabinets
    q=p.moved(RIGHT,-3.05,yaw=-90.)
    panels.weave(q.moved(-1.191,.0,1.995),False)
    panels.notices(q.moved(1.052,.0,2.027),False)
    traces.curtain(q.moved(-3.006,side=.742),False)
    cabinets.larder(p.moved(-1.419,FRONT,2.419,yaw=180.))
    # A drying rail for seed crops and the seat cushion mending.
    q.box(.0,-.063,2.746,4.527,.29,.089,p.woodgrain,cut=.018)
    for j in range(7):
        x=(j-3)*.683
        q.box(x,-.16,2.719,.079,.18,.099,CHAR)
        q.box(x,-.178,2.707,.049,.074,.121,p.bronze)
    q.box(.0,-.074,1.313,4.551,.266,.066,p.woodgrain)
    q.box(.0,-.198,1.316,4.435,.026,.031,p.bronze)
    for s in (-1.,1.):
        x=s*1.484
        q.box(x,-.042,1.141,.097,.124,.291,WOOD)
        q.beam((x,-.069,1.041),(x,-.167,1.286),.043,CHAR,n=7)
    traces.jug(q,-1.707,-.111,1.346,.094,.259,p.sand)
    traces.jug(q,-1.907,-.106,1.346,.074,.211,CLAY)
    for i in range(6):
        tray(q,-1.407,-.103,1.346+.015*i,.108,.092,p.sand if i%2 else p.cobalt)
    for i in range(3):
        manuscript(q,1.561,-.103,1.346+.043*i,i*8.-9.,(p.wine,p.hide,WOOD)[i],.231,.134,.043)
    aloe(q,1.935,-.103,1.346,.068,147,CLAY)
    q=p.moved(RIGHT,-6.483,yaw=-90.)
    q.box(.0,-.07,2.811,1.49,.266,.112,WOOD)
    for j in range(6):
        x=-.557+j*.184
        traces.drying(q,x,2.766,.741-.183*(j%3),77+j)
    for x in (-7.069,-1.484):
        p.box(x,-3.05,3.13,.116,9.793,.112,CHAR,cut=.021)
        for y in BEAMS:
            p.box(x,y,3.088,.189,.218,.076,p.trim)


def brass(p):
    """A stationer's corner, with a roof of repurposed iron shutters."""
    from . import panels,traces,cabinets
    q=p.moved(RIGHT,-3.023,yaw=-90.)
    panels.field(q.moved(-1.253,.0,2.092),True)
    cabinets.radio(q.moved(1.118,.0,2.053))
    panels.notices(p.moved(-6.889,FRONT,2.455,yaw=180.),True)
    q.box(.0,-.05,1.269,4.437,.238,.063,CHAR)
    for s in (-1.,1.):
        q.box(1.773*s,-.07,1.147,.094,.177,.241,p.trim)
    for j in range(5):
        x=-1.324+j*.201
        q.drum(x,-.082,1.446,.072,.072,.293,CLAY if j==0 else p.weathered,n=12)
        q.drum(x,-.082,1.558,.074,.074,.021,p.bronze,n=12)
        q.drum(x,-.082,1.594,.056,.056,.024,CHAR,n=12)
    for k in range(3):
        q.box(1.438+.072*k,-.094,1.356+k*.111,.45,.137,.111,p.woodgrain,cut=.017)
    q=p.moved(RIGHT,-6.51,yaw=-90.)
    q.box(.0,-.054,2.407,1.693,.221,.132,CHAR)
    q.box(.0,-.063,1.344,1.561,.069,.156,p.trim)
    for j in range(6):
        x=-.633+.211*j
        q.beam((x,-.117,1.36),(x,-.117,2.401),.05,p.trim if j%2 else p.bronze,n=8)
        q.drum(x,-.117,2.11-.12*(j%4),.037,.037,.194,p.weathered,n=7)
    traces.curtain(p.moved(RIGHT,-.048,yaw=-90.,side=.742),True)
    for x in (-6.523,-1.701):
        p.box(x,-3.05,3.135,.126,9.913,.145,p.trim)
        for y in (-4.873,-3.922,-2.106,-1.064):
            p.box(x,y,3.049,.219,.666,.065,CHAR,cut=.036)
            p.box(x,y,3.017,.127,.59,.024,p.warm,cut=.011)
            for j in range(5):
                p.box(x,y+(j-2)*.123,3.002,.149,.038,.036,p.trim)


def pieces():
    yield "bastion",hall
    yield "oasis",south_oasis
    yield "refuge",postern
    yield "brass",brass
