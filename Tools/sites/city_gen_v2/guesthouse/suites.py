"""Two handed shells and four interchangeable furnished guest libraries.

Broad clearance from the salon through to a bathroom and a private sleeping
room lets a player leave their belongings on a desk without blocking the bed.
"""
from __future__ import annotations

import math

from . import objects as obj
from . import textiles,folio
from .plan import BATH,DIVIDE,FRONT,PILLOW,PLATE_XY
from .structure import CLEAR,bird
from ..capital import motifs
from ..waterfront_mesh import oval
from ..winter_garden.glasshouse import pot

BED=(1.614,-.417)
WASH=(7.311,.728)
WRITING=(4.479,-8.177)
SITTING=(7.665,-3.803)
DESK_H=.873


def pillows(p):
    for hand in (-1.,1.):
        q=p.moved(hand*.447,.637,.851,hand*5.)
        textiles.pillow(q,.968)


def bedroom(p,accent):
    q=p.moved(*BED)
    q.taper(.0,.0,.0,1.969,2.377,.283,((.0,.174),(.106,.156),(.221,.022),(.441,.0)),
            p.wood,True,7)
    q.rim(.0,.0,.318,1.997,2.369,.031,.239,.058,p.brass,5)
    q.box(.0,.0,.5,1.968,2.281,.317,p.linen,True,.211,6)
    q.box(.0,-.086,.674,2.011,2.105,.267,p.wall,True,.186,5)
    q.box(.0,-.344,.788,1.978,1.604,.149,p.linen,True,.194,5)
    textiles.turn_down(q,accent)
    pillows(q)
    q.box(.0,1.314,1.122,2.421,.287,2.241,p.wood,True,.119,5)
    for j in range(7):
        x=.31*(j-3.)
        z=2.112-abs(j-3.)*.069
        q.box(x,1.189,z*.5,.295,.228,z,accent,True,.111,4)
        q.box(x,1.183,z+.022,.296,.231,.036,p.brass,cut=.108,segments=3)
    for side in (-1.,1.):
        x=1.221*side
        q.box(x,.763,.341,.409,.58,.682,p.wood,True,.092,4)
        q.box(x,.763,.689,.424,.611,.083,p.stone,True,.093,4)
        q.box(x,.457,.431,.354,.061,.289,p.timber)
        q.drum(x,.437,.451,.038,.038,.087,p.brass,9)
        obj.pendant(q,x,.684,1.477,.199)
    obj.stack(q,-1.266,.759,.734,75,2)
    obj.cup(q,1.223,.707,.734,31.,True)
    obj.painting(q,.0,1.527,2.814,2.411,.899,46)
    obj.rug(p,1.624,-3.109,2.579,3.101,accent)
    # Opposite window has a velvet chest and a timber wardrobe, not a bare wall.
    w=p.moved(.603,-6.199,yaw=90.)
    w.box(.0,.0,1.547,2.318,.717,3.094,p.wood,True,.089,3)
    for i in range(4):
        x=(i-1.5)*.559
        w.box(x,-.351,1.592,.541,.082,2.793,p.timber,True,.029)
        w.elevation(x,-.4,1.577).rim(.0,.0,.0,.481,2.657,.019,.061,.029,p.brass)
        w.box(x+.188*(-1)**i,-.43,1.311,.062,.106,.599,p.brass,cut=.028)
    w.box(.0,.0,3.109,2.409,.761,.104,p.brass,cut=.057)
    p.box(1.791,-8.05,.252,1.929,.781,.503,p.wood,True,.179,5)
    p.box(1.791,-8.05,.547,1.988,.817,.165,accent,True,.147,5)
    obj.stack(p,2.374,-8.042,.631,43,3)
    textiles.tide(p.moved(x=.199,y=-3.222,z=1.735,yaw=90.),accent)
    obj.rosette(p,1.623,-4.733,1.078,2)
    obj.pendant(p,1.623,-4.733,2.724,.21)
    p.box(2.978,-1.372,3.669,.127,4.412,.149,p.wood)
    p.box(2.977,-1.391,3.592,.077,4.337,.026,p.lit)


def bathroom(p):
    """Stone mosaics, glazed walk-in shower, WC, basin and folded linen."""
    q=p.moved(x=7.936,y=-.766)
    q.box(.0,.0,.019,3.409,3.84,.038,p.stone,True)
    for i in range(6):
        q.box((i-2.5)*.544,.0,.039,.021,3.826,.006,p.brass)
    for j in range(8):
        q.box(.0,(j-3.5)*.466,.041,3.391,.019,.008,p.bronze)
    # The sink is centred on the west side of the rear wall.
    q=p.moved(*WASH)
    q.box(.0,.0,.441,1.76,.721,.867,p.wood,True,.109,4)
    q.box(.0,.0,.889,1.839,.791,.075,p.stone,True,.144,5)
    q.drum(.0,.0,.951,.374,.257,.073,p.silver,23,True)
    q.ring(.0,.0,.989,.411,.278,.054,.122,p.wall,23)
    q.drum(.0,.0,.993,.038,.038,.014,p.black,9)
    q.beam((.0,.318,.89),(.0,.318,1.243),.053,p.brass,n=8)
    q.beam((.0,.318,1.243),(.0,.085,1.243),.053,p.brass,n=8)
    q.beam((.0,.085,1.243),(.0,.085,1.178),.047,p.silver,n=8)
    for i in (-1.,1.):
        q.drum(i*.176,.308,1.003,.041,.041,.147,p.brass,9)
        q.box(i*.406,-.367,.482,.782,.049,.667,p.timber)
        q.box(i*.406,-.403,.686,.213,.062,.041,p.brass)
    for j in range(3):
        x=-.802+j*.124
        q.drum(x,-.119,1.016,.048,.048,.179,(p.wall,p.indigo,p.fabric)[j],9)
        q.drum(x,-.119,1.122,.029,.029,.062,p.brass,7)
    m=q.elevation(.0,.413,1.97)
    m.drum(.0,.0,.0,.779,.742,.131,p.brass,32)
    m.drum(.0,.0,.071,.742,.706,.033,p.silver,32)
    m.ring(.0,.0,.093,.711,.68,.033,.026,p.lit,36)
    # Water closet faces left. Shower entrance faces south-west.
    c=p.moved(x=9.248,y=.41,yaw=-90.)
    c.box(.0,.165,.522,.724,.393,1.026,p.wall,True,.103,4)
    c.loft([oval(.0,-.241,z,a,b,16) for z,a,b in
            ((.047,.206,.217),(.28,.162,.216),(.486,.312,.379))],p.wall,True)
    c.drum(.0,-.241,.492,.318,.39,.047,p.linen,20)
    c.drum(.0,.134,1.049,.059,.059,.024,p.silver,11)
    s=p.moved(x=8.902,y=-1.816)
    s.box(.0,.0,.092,1.394,1.637,.116,p.wall,True,.143,4)
    s.drum(.0,.0,.153,.103,.103,.024,p.steel,12)
    s.window(.0,.793,1.449,1.419,2.619)
    s.box(.0,.793,2.751,1.47,.069,.085,p.brass,True)
    for x in (-.687,.683):
        s.box(x,.793,1.408,.059,.079,2.806,p.brass,True)
    for i in range(8):
        s.box(.702,(i-3.5)*.19,1.536,.062,.159,2.769,p.blue if i%2 else p.stone)
    s.box(.594,.0,1.476,.099,.109,1.979,p.brass,True,.043)
    s.beam((.592,.0,2.441),(.0,.0,2.441),.081,p.silver,n=8)
    s.drum(.0,.0,2.396,.206,.206,.083,p.brass,18)
    s.drum(.0,.0,2.354,.191,.191,.024,p.steel,18)
    s.box(.571,.0,1.226,.152,.316,.123,p.silver,True,.043)
    t=p.moved(7.073,-2.554)
    t.box(.0,.0,1.413,1.126,.074,.068,p.brass)
    for j in range(2):
        t.box((j-.5)*.464,.092,1.132,.416,.072,.683,p.linen,cut=.03)
        t.box((j-.5)*.464,.119,.936,.418,.049,.031,p.hide)
    for x in (7.318,8.875):
        p.drum(x,-.76,3.601,.187,.187,.176,p.brass,16)
        p.drum(x,-.76,3.504,.149,.149,.027,p.white,16)


def writing(p):
    q=p.moved(*WRITING)
    q.box(.0,.0,DESK_H-.073,2.001,.922,.146,p.wood,True,.149,5)
    q.rim(.0,.0,DESK_H-.106,2.014,.936,.028,.153,.036,p.brass,5)
    for x in (-.801,.801):
        q.box(x,.0,.377,.238,.734,.753,p.timber,True,.057,3)
        q.box(x,.0,.078,.271,.793,.156,p.brass,cut=.061)
    obj.lamp(q,.772,.0,DESK_H)
    obj.stack(q,-.717,.0,DESK_H,8,3)
    # Brass-trimmed travel case, with a vacant plate recess on top.
    t=p.moved(PLATE_XY[0],-8.031,DESK_H)
    t.box(.0,.0,.122,.876,.489,.244,p.hide,True,.082,4)
    t.rim(.0,.0,.178,.881,.493,.026,.084,.022,p.brass,5)
    t.box(.0,.0,.249,.536,.297,.047,p.wood,True,cut=.067,segments=4)
    for x in (-.339,.339):
        t.box(x,.0,.142,.069,.514,.27,p.wood,cut=.029)
        t.box(x,.267,.148,.106,.041,.094,p.brass,cut=.019)
    t.box(.0,.271,.144,.329,.068,.062,p.brass,cut=.025)
    for x in (-.196,.196):
        t.box(x,.272,.142,.067,.091,.075,p.brass,cut=.027)
    obj.pendant(p,4.383,-6.771,2.893,.153)


def guestroom(p,west):
    q=p.moved(side=-1. if west else 1.)
    accent=p.indigo if west else p.fabric
    bedroom(q,accent)
    amenities(q)
    bathroom(q)
    writing(q)
    obj.rug(q,6.829,-5.558,5.337,4.379,accent)
    # Deep-set illuminated portal niches and a brass door chain tray.
    for y in (.647,-2.258):
        q.box(3.489,y,1.754,.116,.202,1.041,p.wood,cut=.046)
        q.box(3.548,y,1.751,.111,.094,.879,p.lit,cut=.042)
    q.box(4.553,-1.029,3.614,.589,2.839,.211,p.wood,cut=.114,segments=3)
    q.box(4.553,-1.033,3.499,.433,2.695,.063,p.warm,cut=.111,segments=3)
    q.box(7.892,-3.164,3.262,3.512,.215,.153,p.wood)
    q.box(7.901,-3.168,3.184,3.363,.193,.035,p.lit)
    q.box(7.889,-3.091,3.493,3.496,.119,.514,p.wood)
    pot(q.moved(9.113,-7.898),91 if west else 212,.312,.522,west)


def instrument(p):
    """A brass transit telescope on a tripod with a focussing ring."""
    for i in range(3):
        a=math.tau*i/3.
        x,y=.487*math.cos(a),.487*math.sin(a)
        p.beam((x,y,.048),(.0,.0,1.372),.087,p.wood,solid=True,n=6)
        p.drum(x,y,.042,.077,.077,.084,p.brass,8)
    p.drum(.0,.0,1.329,.167,.167,.135,p.brass,14,True)
    p.drum(.0,.0,1.458,.074,.074,.296,p.bronze,12)
    def end(t):
        return (t*.111,-t,1.612+t*.254)
    p.beam(end(-.489),end(.414),.274,p.brass,solid=True,n=16)
    p.beam(end(-.747),end(-.402),.112,p.bronze,n=13)
    p.beam(end(.397),end(.712),.337,p.bronze,solid=True,n=19)
    for t,d in ((-.743,.152),(-.454,.304),(.012,.316),(.401,.363),(.701,.392)):
        p.beam(end(t-.037),end(t+.037),d,p.brass,n=17)
    p.beam(end(.733),end(.752),.321,p.blue,n=17)


def salon(p,variant):
    """A room for a reader, a surveyor, a painter or a marine cartographer.
    The origin is the centre of a 3.2 x 5 m outer sitting bay, any handedness.
    """
    obj.rosette(p,.0,-.131,1.431,variant)
    for i in range(3):
        obj.pendant(p,(i-1)*.582,-.131,2.526+.223*abs(i-1),.217)
    obj.painting(p,.0,2.559,2.121,2.862,1.557,14+variant*21)
    folio.rail(p)
    # A low table near the south windows, well clear of the entry to the sofa.
    q=p.moved(-.362 if variant==1 else .0,-1.956)
    if variant==1:
        instrument(q.moved(y=.409))
        folio.finder(q.moved(y=.409))
        obj.stack(q,1.126,.039,.03,57,3)
        return
    if variant==2:
        t=q.moved(y=.314)
        for x in (-.562,.562):
            t.beam((x,.0,.0),(.0,.0,2.226),.078,p.wood,solid=True)
        t.beam((.0,-.549,.0),(.0,.0,2.131),.065,p.wood,solid=True)
        t.box(.0,.021,1.413,1.554,.129,1.117,p.wood,True)
        folio.marine(t.moved(y=.127,z=1.413,yaw=180.))
        folio.brushes(t)
        t.box(.0,.171,.826,1.593,.357,.074,p.timber,True)
        for j in range(5):
            t.drum((j-2)*.217,.244,.899,.073,.073,.087,
                   (p.wine,p.fabric,p.indigo,p.wall,p.brass)[j],9)
        return
    q.drum(.0,.0,.059,.531,.531,.118,p.wood,18,True)
    q.drum(.0,.0,.329,.133,.133,.596,p.bronze,12,True)
    q.box(.0,.0,.656,2.066,.916,.129,p.wood,True,.317,6)
    q.rim(.0,.0,.636,2.079,.938,.037,.32,.042,p.brass,6)
    if variant==0:
        obj.reading(q,-.142,.056,.721,174.)
        folio.bookmark(q)
        folio.spectacles(q)
        obj.cup(q,-.667,.139,.721,31.)
        obj.stack(q,.645,-.043,.721,55,5)
        obj.stack(q,.407,.164,.721,56,3)
    else:
        folio.harbour(q)



def amenities(p):
    """Room controls face the occupant, including the mirrored east plan."""
    q=p.moved(.193,-1.414,1.536,yaw=90.)
    if q.flip:
        q=q.moved(side=-1.)
    q.box(.0,.0,.0,.811,.099,.638,p.timber,True,.041,3)
    b=q.elevation(.0,-.056,.0)
    b.box(.0,.0,.0,.737,.563,.05,p.brass,cut=.087,segments=5)
    b.box(.0,.0,.021,.695,.521,.031,p.black,cut=.062,segments=4)
    b.box(.0,.031,.037,.623,.311,.014,p.indigo,cut=.021)
    q.text("ROOM",.0,-.104,.079,.371,.097,p.lit)
    q.text("REST   PLAN",.0,-.105,-.047,.507,.061,p.wall)
    for j in range(3):
        b.drum(.132+j*.066,-.189,.059,.018,.018,.043,p.cyan if not j else p.brass,10)
    for j in range(5):
        b.box(-.262+.041*j,-.189,.053,.021,.047,.018,p.bronze)
    q=p.moved(1.791,-7.661,.296,yaw=180.)
    if q.flip:
        q=q.moved(side=-1.)
    motifs.sign(q,"LUGGAGE",1.032,.213,p.wood,p.lit)
    for x in (-.623,.623):
        q.box(x,-.024,.011,.127,.062,.295,p.brass,True,.022,3)
        q.box(x,-.061,.072,.163,.052,.077,p.timber,cut=.024)
        q.drum(x,.047,.206,.028,.028,.03,p.brass,8)
    q.box(.0,-.037,.189,.327,.089,.042,p.brass,cut=.021)
    for x in (-.202,.202):
        q.box(x,-.029,.191,.05,.074,.089,p.brass,cut=.019)


def stream(p):
    """From the spout at 1.178 to the basin. A silver tongue and ripples."""
    p.loft([oval(.0,.0,z,r,r,13) for z,r in
            ((-.183,.023),(-.164,.013),(-.073,.015),(-.011,.018),(.0,.016))],p.silver)
    for i in range(3):
        w=.054+i*.037
        p.ring(.0,.0,-.181-i*.0009,w,w*.867,.006,.005,p.blue,17)
    for j in range(11):
        a=math.tau*j/11.
        t=.028+.042*math.cos(j*.49)**2
        p.drum(t*math.sin(a),t*math.cos(a),-.169+.019*math.sin(j)**2,.006,.006,.013,p.silver,6)

