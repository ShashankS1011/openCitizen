"""A letterpress and the six things which inspired the merchants' marks.

Use the north end of the first-floor cabinet. The press and the open
picture case are independent of the item on sale downstairs. These are
the physical counterparts of the stories in SpaceArcadeStories.h.
"""
import math
from . import plan as a

PLINTH=(13.224,1.143,a.FLOOR+.854)
EYE=(11.664,1.143,a.FLOOR)
LETTER=(12.936,1.143,5.963)


def press(p,shade):
    # Screw press with upper platen, wooden tommy bar, ink pad and an
    # unfinished sheet. The worm has a curved highlight at reading range.
    p.taper(.0,.0,.0,.413,.436,.051,((.0,.0),(.057,.0),(.088,.029)),p.bronze,n=4)
    p.box(.0,.0,.119,.326,.37,.074,p.graphite,cut=.046)
    p.box(.0,-.022,.161,.263,.344,.017,p.linen,cut=.012)
    p.box(.0,-.137,.169,.236,.043,.007,p.cobalt)
    for j in range(3):
        p.box(-.079+j*.049,-.157,.174,.021,.016,.005,p.linen)
    p.box(.0,.0,.314,.311,.263,.059,p.slate,cut=.051)
    p.box(.0,.0,.28,.246,.223,.012,p.darkport)
    for s in (-1.,1.):
        p.drum(s*.169,.035,.376,.026,.026,.642,p.steel,10)
        for z in (.113,.523,.673):
            p.drum(s*.169,.035,z,.044,.044,.082,p.brass,10)
    p.taper(.0,.035,.599,.439,.169,.057,((.0,.0),(.079,.0),(.129,.049)),shade,n=4)
    p.drum(.0,.0,.557,.026,.026,.451,p.graphite,12)
    prior=None
    for i in range(65):
        point=(.028*math.cos(i*.7854),.028*math.sin(i*.7854),.365+i*.0036)
        if prior:
            p.beam(prior,point,.012,p.brass,n=4)
        prior=point
    p.drum(.0,.0,.791,.058,.058,.102,p.brass,10)
    bar=p.moved(z=.791,yaw=-17.)
    bar.beam((-.206,.0,.0),(.206,.0,.0),.033,p.timber,n=8)
    for s in (-1.,1.):
        bar.drum(.193*s,.0,.0,.042,.042,.074,p.wood,10)
        bar.drum(.193*s,.0,.0,.031,.031,.104,p.wood,10)


def ferry(p):
    # The ticket has been pinned to an atlas page. The outline of a
    # rowing boat on the bottom half remains visible under the salt line.
    q=p.elevation(.0,.024,.348)
    q.box(.0,.0,.005,.716,.67,.033,p.cobalt,cut=.058,segments=3)
    q.box(.0,.0,.027,.69,.634,.017,p.linen,cut=.045)
    q.rim(.0,.0,.034,.644,.599,.009,.028,.011,p.indigo)
    q.box(.0,.217,.041,.623,.108,.012,p.indigo)
    p.text("QUAY 04",.0,-.027,.559,.503,.073,p.lit)
    for h in (-.223,-.108,-.147):
        for i in range(8):
            q.box((i-3.5)*.071,h+.018*math.sin(.89*i),.047,.049,.011,.011,p.cobalt)
    for s in (-1.,1.):
        q.beam((s*.234,.048,.047),(s*.14,-.079,.047),.038,p.red,.014)
        q.beam((s*.141,-.078,.047),(.0,-.079,.047),.038,p.red,.015)
    q.box(.0,.048,.049,.493,.031,.017,p.red)
    # A little brass crab watching from the counter.
    crab=p.moved(.188,-.148)
    crab.drum(.0,.0,.062,.086,.063,.053,p.bronze,12)
    for s in (-1.,1.):
        for j in range(3):
            y=.043*(j-1)
            crab.beam((.038*s,y,.064),(.106*s,y*1.41,.041),.014,p.brass)
            crab.beam((.106*s,y*1.41,.041),(.122*s,y*1.57,.006),.014,p.brass)
        crab.drum(s*.033,-.04,.089,.012,.012,.046,p.black,8)
        crab.drum(s*.084,-.069,.11,.031,.028,.041,p.red,8)
        crab.beam((s*.057,-.031,.066),(s*.084,-.069,.11),.016,p.bronze)


def rose(p):
    # Folded paper petals, torn edges and verdigris wire.
    p.box(.0,.036,.311,.682,.091,.611,p.wine,cut=.029)
    p.box(.0,.037,.311,.661,.128,.577,p.timber,cut=.031)
    p.box(.0,.032,.319,.616,.166,.521,p.linen,cut=.012)
    for j in range(9):
        p.box(-.26,.032,.536-j*.051,.071,.191,.014,p.brass)
    p.beam((-.081,-.059,.066),(.106,-.096,.406),.017,p.fabric,n=6)
    q=p.elevation(.107,-.092,.414)
    for i in range(10):
        stem=q.moved(yaw=36.*i)
        r=.141 if i%2==0 else .173
        u=(.0,.014,.022)
        v=(-.067,r*.64,.064)
        w=(.0,r,.021)
        x=(.067,r*.64,.064)
        fold=(.0,r*.64,.118 if i%2==0 else .087)
        for side,m,n in ((True,u,x),(True,x,w),(False,w,v),(False,v,u)):
            for points in ((m,n,fold),(fold,n,m)):
                stem.face(points,p.red if side else p.wine)
    q.drum(.0,.0,.104,.041,.041,.067,p.brass,11)
    for i in range(3):
        q=p.elevation(.011,-.064,.237).moved(yaw=i*65.+96.)
        q.box(.0,.081,.018,.087,.133,.027,p.sage,cut=.042,segments=3)
        q.box(.0,.077,.034,.012,.146,.011,p.brass)
    for i in (-1,1):
        p.box(i*.276,.042,.047,.045,.327,.088,p.bronze,cut=.011)


def loaf(p):
    # The day's bread under a paper slip, with the last slice stood up
    # against its heel and a thin, unmistakable golden crust.
    p.box(.0,.0,.046,.707,.374,.093,p.timber,cut=.041)
    p.box(.0,.0,.093,.672,.366,.022,p.linen,cut=.022)
    for i in range(5):
        u=-.132+(i-2)*.079
        p.section(u,-.04,.264).drum(.0,.0,.0,.151,.164,.089,p.hide if i%2 else p.bronze,17)
        p.section(u,-.04,.264).drum(.0,.0,.0,.153,.165,.061,p.timber,17)
    for j in range(3):
        p.beam((-.261+j*.112,-.043,.421),(-.166+j*.112,.097,.396),.015,p.sand)
    q=p.moved(.203,-.132,.119,yaw=16.).elevation()
    q.box(.0,.129,.0,.274,.252,.046,p.bronze,cut=.052)
    q.drum(.0,.246,.004,.154,.132,.061,p.bronze,20)
    q.box(.0,.133,.029,.249,.235,.014,p.linen,cut=.051)
    q.drum(.0,.243,.035,.139,.121,.012,p.linen,20)
    for j in range(9):
        q.drum(.082*math.sin(1.977*j),.135+.022*j,.043,.006,.006,.011,p.hide,6)
    p.beam((-.287,-.073,.106),(-.29,-.073,.541),.021,p.brass)
    p.box(-.127,-.062,.566,.427,.041,.148,p.sand,cut=.013)
    p.text("NIGHT",-.127,-.089,.564,.36,.07,p.wine)


def landing_light(p):
    # A split Fresnel bezel now carries an herb cutting in wet sand.
    q=p.elevation(.0,.041,.338)
    q.drum(.0,.0,.013,.322,.322,.119,p.graphite,23)
    q.drum(.0,.0,.081,.272,.272,.072,p.orange,23)
    q.drum(.0,.0,.127,.226,.226,.039,p.sand,22)
    for j in range(3):
        r=.145+j*.043
        q.ring(.0,.0,.149,r,r,.017,.021,p.lit if j%2 else p.amber,22)
    for i in range(12):
        t=q.moved(yaw=i*30.)
        t.drum(.0,.287,.077,.021,.021,.027,p.steel,6)
    p.taper(.0,-.119,.0,.605,.192,.057,((.0,.0),(.139,.0),(.173,-.045)),p.bronze,n=3)
    p.box(.0,-.128,.175,.601,.171,.019,p.hide,cut=.026)
    for k in range(5):
        x=(k-2)*.104
        stem=p.moved(x,-.158,.177)
        h=.258+.219*math.sin(k*.791)
        stem.beam((.0,.0,.0),(x*.44,-.007,h),.017,p.sage,n=6)
        for j in range(4):
            t=.429+.18*j
            r=stem.elevation(t*x*.44,-.017,t*h).moved(yaw=(-1.)**j*(31.+8.*j))
            r.box(.0,.05,.0,.058,.122,.021,p.leaf if j%2 else p.fabric,cut=.024,segments=3)
            r.box(.0,.044,.012,.006,.098,.004,p.sage)


def seam(p):
    p.box(.0,.0,.057,.611,.381,.114,p.slate,cut=.074,segments=3)
    q=p.elevation(.0,.0,.373)
    q.box(.0,.0,.018,.57,.567,.113,p.indigo,cut=.093,segments=3)
    q.ring(.0,.0,.077,.251,.251,.012,.066,p.brass,18)
    q.ring(.0,.0,.134,.221,.221,.015,.008,p.blue,18)
    for s in (-1.,1.):
        q.beam((.0,.0,.167),(.021*s,.033,.167),.048,p.cyan)
        q.beam((.021*s,.033,.167),(.138*s,.097,.167),.042,p.cyan)
        q.beam((.138*s,.097,.167),(.119*s,.149,.167),.029,p.cyan)
        q.box(s*.28,.0,.077,.043,.41,.12,p.slate,cut=.013)
    q.beam((.0,.0,.167),(.011,-.187,.167),.052,p.cyan)
    for j in range(10):
        t=q.moved(yaw=36.*j)
        t.box(.0,.239,.137,.047,.04,.033,p.steel,cut=.012)
    p.box(.0,-.15,.071,.344,.117,.118,p.bronze,cut=.032)
    p.text("QUARRY",.0,-.215,.076,.322,.061,p.hull)


def cart(p):
    # A retired departure display clamped to a four-wheel trolley.
    p.box(.0,.0,.127,.682,.363,.087,p.cobalt,cut=.041)
    p.box(.0,.0,.176,.63,.319,.025,p.timber,cut=.036)
    for s in (-1.,1.):
        p.box(s*.19,.0,.104,.027,.372,.028,p.brass)
        for t in (-1.,1.):
            q=p.moved(s*.19,.191*t,.097,yaw=90.*(t+1)).elevation()
            q.drum(.0,.0,.0,.097,.097,.052,p.black,16)
            q.drum(.0,.0,.029,.077,.077,.018,p.red,14)
            q.drum(.0,.0,.049,.025,.025,.022,p.steel,10)
        p.box(s*.233,.033,.301,.042,.073,.246,p.bronze)
    p.box(.0,.036,.424,.709,.107,.298,p.graphite,cut=.043)
    p.box(.0,-.019,.425,.634,.027,.249,p.black,cut=.011)
    p.text("HIGHPORT",.0,-.041,.481,.547,.064,p.amber)
    p.text("GATE 07",.0,-.041,.366,.46,.061,p.white)
    for j in range(6):
        p.box((j-2.5)*.086,-.037,.421,.079,.01,.006,p.brass)


OBJECTS=dict(tempo=ferry,selvedge=rose,clement=loaf,orchid=landing_light,lucent=seam,trundle=cart)


def build(p,t,side):
    c,k=getattr(p,t.color),getattr(p,t.sign)
    q=p.moved(PLINTH[0]*side,*PLINTH[1:],yaw=-90.*side)
    q.box(.0,.156,.794,1.546,.143,1.611,p.wood,True,.044)
    q.elevation().box(.0,.767,-.071,1.465,1.461,.046,c,cut=.114,segments=3)
    q.elevation().rim(.0,.767,-.045,1.383,1.404,.024,.073,.014,p.brass,3)
    q.box(.0,.024,.087,1.427,.558,.172,p.timber,True,.054)
    q.box(.0,.018,.182,1.478,.577,.039,p.brass,cut=.048)
    q.box(.0,-.042,.233,1.354,.463,.073,p.wood,cut=.03)
    press(q.moved(-.444,-.063,.272),c)
    OBJECTS[t.key](q.moved(.256,-.03,.272))
    q.box(.0,-.281,.176,1.381,.056,.157,p.indigo,cut=.026)
    q.text("MAKERS BOOK",.0,-.313,.178,1.223,.087,p.lit)
    q.box(.0,-.018,1.437,1.587,.544,.087,p.bronze,cut=.062)
    q.box(.0,-.179,1.388,1.403,.123,.05,p.white,cut=.041)
    q.text("PRESS",.0,-.059,1.234,.934,.184,k)
    for d in (-1.,1.):
        q.elevation(.532*d,-.059,1.233).drum(.0,.0,.0,.035,.035,.027,p.brass,10)
        q.box(.725*d,-.064,.838,.037,.043,1.117,p.brass)


TITLES=("TIDE TABLE","EVERY FLIGHT","NIGHT BAKERS","GROWING LIGHT","FORKED SKY","LAST CALL")


def plate(p,t,side):
    # A ceramic print faces the landing on each side. This sign also
    # shows that the stair continues, without narrowing the turn.
    idx=a.TENANTS.index(t)
    c=getattr(p,t.color)
    sky=(p.cobalt,p.wine,p.sage,p.fabric,p.indigo,p.cobalt)[idx]
    sun=(p.lit,p.sand,p.orange,p.brass,p.blue,p.red)[idx]
    q=p.moved(5.701*side,6.858,a.FLOOR+1.647,yaw=-90.*side)
    r=q.elevation()
    r.box(.0,.0,.049,3.924,2.379,.101,p.wood,True,.164,4)
    r.rim(.0,.0,.101,3.806,2.264,.064,.112,.072,p.brass,3)
    r.box(.0,.0,.116,3.681,2.132,.038,p.linen,cut=.037)
    r.box(.0,.123,.139,3.477,1.657,.037,sky,cut=.058)
    r.drum(.834-.183*idx,.371,.163,.476,.476,.021,sun,32)
    for j in range(4):
        r.box(-.176,.216+.103*j,.177,3.035,.031,.014,sky)
    if idx==0:
        # A tide clock in the harbour.
        r.box(-.771,.181,.18,.469,.869,.037,p.stone)
        r.drum(-.77,.493,.218,.299,.299,.025,p.brass,24)
        r.drum(-.77,.493,.242,.262,.262,.028,p.linen,24)
        r.beam((-.77,.491,.266),(-.77,.708,.266),.037,p.cobalt)
        r.beam((-.77,.491,.266),(-.64,.423,.266),.029,p.cobalt)
    elif idx==1:
        # A paper flower above the tower district.
        for j in range(8):
            t0=r.moved(.653,.403,.192,yaw=45*j)
            t0.box(.0,.213,.0,.161,.325,.035,p.red,cut=.079,segments=4)
        r.drum(.653,.403,.211,.099,.099,.029,p.brass,15)
        for j in range(4):
            x=-1.431+j*.333
            d=.104+.046*math.sin(j*.97)
            z=.628-.029*j
            for s in (-1.,1.):
                r.beam((x,z,.214),(x+d*s,z+.084,.214),.041,p.linen)
    elif idx in (2,3):
        for j in range(5):
            x=-1.247+j*.314
            h=.72-.174*math.sin(j*1.245)
            v=r.moved(x,-.132,.2,yaw=8.-3.*j)
            v.box(.0,h*.47,.0,.018,h,.019,p.linen)
            for k in range(4):
                s=1. if k%2 else -1.
                v.beam((.0,h-k*.111,.003),(.124*s,h+.133-k*.111,.003),
                       .069 if idx==2 else .124,p.brass if idx==2 else p.leaf,.022)
    elif idx==4:
        for j in (-1,0,1):
            x=j*1.081
            v=r.moved(x,-.129,.213,yaw=-j*16.)
            v.beam((.0,.0,.0),(.0,.398,.0),.093,p.cyan)
            for s in (-1.,1.):
                v.beam((.0,.384,.0),(.225*s,.651,.0),.093,p.cyan)
                v.beam((s*.225,.639,.0),(.194*s,.789,.0),.081,p.cyan)
    else:
        r.beam((-1.693,.749,.192),(1.693,.591,.192),.047,p.brass)
        r.box(.573,.359,.204,.767,.388,.028,p.linen,cut=.097,segments=3)
        for s in (-1.,.0,1.):
            r.box(.573+s*.224,.389,.225,.176,.176,.029,p.cobalt,cut=.021)
            r.box(.573+s*.224,.583,.213,.042,.131,.039,p.graphite)
        r.box(.573,.24,.228,.698,.048,.023,p.red)
    for j in range(16):
        x=(j-7.5)*.209
        u=.174+.39*math.sin(j*.804-idx*1.04)**4
        r.box(x,-.441+.5*u,.211,.191,u,.027,p.darkport)
        if j%3==1:
            r.box(x,-.391+u,.213,.113,.117,.023,p.darkport)
        for h in range(j%3):
            r.box(x,-.38+u-h*.061,.232,.117,.019,.017,sun)
    r.box(.0,-.494,.171,3.474,.358,.037,p.indigo)
    for j in range(4):
        r.box(.397-.119*j,-.473-j*.053,.214,.716-.135*j,.014,.022,p.brass)
    q.text(f"{idx+1:02d}   "+TITLES[idx],.0,-.144,-.873,2.301,.156,p.darkport)
    q.box(.0,-.185,1.226,3.694,.36,.083,p.bronze,cut=.041)
    q.box(.0,-.312,1.177,3.493,.053,.048,p.lit)

