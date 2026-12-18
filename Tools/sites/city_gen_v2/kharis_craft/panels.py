"""Household displays occupying measured wall-hanging cleats.

These shallow pieces fit the fabric mounts as well as cabinet mounts.
Faces look down local -Y. The ochre townscape consists of individual
glazed strata, carved blocks and punched copper dots of light.
"""
from __future__ import annotations

from functools import partial
from math import sin,cos,pi
from random import Random

from .craft import CHAR,WOOD,IVORY,SLATE,KILIM,AWNING,SACK,RUG,WOOL,plate,crest,rivet,prism


def backing(q,timber,metal):
    # Two long cleats go back into the measured host plaster.
    for y in (-.405,.361):
        q.box(.0,y,-.021,1.744,.054,.164,timber)
    q.box(.0,.0,.032,1.74,1.052,.042,timber)
    for s in (-1.,1.):
        q.box(.894*s,.0,.052,.058,1.163,.092,timber,cut=.013)
        q.box(.859*s,.0,.083,.022,1.118,.032,metal)
        for y in (-.46,.477):
            q.box(.885*s,y,.09,.081,.051,.032,metal)
            rivet(q,.886*s,y,.111,.012,timber)
        q.box(.0,.549*s,.042,1.826,.083,.098,timber)
        q.box(.0,.518*s,.082,1.718,.042,.044,metal)
        q.box(.0,.577*s,.083,1.779,.027,.039,timber)


def scene(p,twilight):
    q=p.elevation()
    rng=Random(509 if twilight else 347)
    backing(q,CHAR,p.bronze)
    sky=p.cobalt if twilight else p.plaster
    q.box(.0,.0,.052,1.706,1.012,.018,sky)
    # A single sun in the sky, two tiny moons over the gorge.
    cx,cy=(-.434,.232) if twilight else (.363,.134)
    q.drum(cx,cy,.064,.196,.196,.007,p.hull if twilight else p.red,n=42)
    for t in (.217,.237):
        q.ring(cx,cy,.065,t,t,.005,.006,p.bronze,segments=42)
    if twilight:
        for i in range(93):
            x,y=rng.uniform(-.811,.81),rng.uniform(-.04,.461)
            if (x-cx)**2+(y-cy)**2>.071:
                r=rng.uniform(.0024,.0082)
                q.drum(x,y,.065,r,r,.004,IVORY,n=5)
    else:
        for i in range(12):
            x,y=rng.uniform(-.743,.696),rng.uniform(.024,.468)
            if (x-cx)**2+(y-cy)**2>.097:
                q.box(x,y,.065,rng.uniform(.051,.199),rng.uniform(.005,.013),.005,p.hull)
    for n,g in enumerate((-.184,.192)):
        q.drum(cx-.484 if not twilight else cx+.571,.347-g*.228,.065,.029-.009*n,.029-.009*n,.006,p.bronze,10)
    # The broken facing of the mesa. Adjacent strips share edge vertices.
    def layer(seq,z,m):
        for (x0,y0),(x1,y1) in zip(seq,seq[1:]):
            prism(q,[(x0,-.499),(x1,-.499),(x1,y1),(x0,y0)],z,.005,m)
    layer([(-.853,.153),(-.784,.156),(-.699,.26),(-.564,.259),(-.538,.177),(-.503,.17),
           (-.467,.022),(-.349,-.018),(-.237,.086),(-.122,.082),(-.061,-.021),
           (.103,.061),(.224,.046),(.365,-.112),(.483,.102),(.536,.121),(.56,.183),
           (.659,.181),(.687,.309),(.776,.319),(.829,.122),(.849,.106)],.07,
          p.sage if twilight else p.sand)
    layer([(-.85,.034),(-.749,.016),(-.693,-.049),(-.521,-.053),(-.435,.043),(-.294,.052),
           (-.279,-.007),(-.163,-.036),(-.087,-.164),(.052,-.13),(.123,-.267),(.287,-.151),
           (.346,-.062),(.417,-.097),(.587,.052),(.725,.109),(.733,.162),(.853,.157)],.077,
          p.tire if twilight else p.adobe)
    # Glazed rooflines and ventilation towers. Each block has its own
    # asymmetrically lit windows, parapet cap and shaded return.
    for i in range(12):
        x=(i-5.5)*.14
        a=rng.uniform(-.171,.017)
        if i in ((7,9)if twilight else(2,3)):
            a+=.161
        z=.082+(i%2)*.003
        lit=p.bronze if twilight else p.plaster
        q.box(x,.5*(a-.329),z,.131,a+.329,.005,lit if i%3 else p.hull)
        q.box(x+.051,.5*(a-.329),z+.004,.028,a+.329,.006,CHAR if twilight else WOOD)
        q.box(x,a,z+.008,.124,.012,.006,p.sand if i%3 else CHAR)
        if i%3==1:
            q.box(x-.024,a+.049,z+.001,.041,.111,.007,p.sand)
            q.box(x-.021,a+.076,z+.007,.024,.052,.005,CHAR)
            q.box(x-.022,a+.119,z+.009,.055,.023,.005,lit)
        if i%3==2:
            q.drum(x,a+.003,z-.001,.057,.057,.006,p.sand,17)
        for j in range(3):
            for k in range(4):
                u=x-.047+j*.033
                v=a-.033-.043*k
                if v>-.308 and rng.random()<.79:
                    q.box(u,v,z+.007,.016,.028,.005,p.lit if twilight and rng.random()<.31 else CHAR)
    # A short caravan track cut into the stone at the bottom of the mosaic.
    heights=[(-.852,-.179),(-.711,-.219),(-.574,-.234),(-.221,-.263),(.016,-.249),
             (.135,-.272),(.249,-.259),(.354,-.292),(.497,-.176),(.703,-.225),(.853,-.138)]
    layer(heights,.098,p.cobalt if twilight else WOOD)
    for i in range(5):
        a,b=rng.uniform(-.769,.719),-.347-.028*i
        q.box(a,b,.104,rng.uniform(.072,.159),.01,.005,p.hull)
    for i in range(4):
        u=-.388+.205*i
        animal=q.moved(u,-.371+rng.uniform(-.018,.017),.103)
        # An inlaid pack train. Stagger the leading hooves, saddle bags
        # and head heights along the line of the steep path.
        ink=IVORY if i!=2 else p.sand
        prism(animal,[(-.063,.009),(-.045,.031),(-.004,.043),(.042,.031),
                      (.061,.011),(.029,-.011),(-.041,-.01)],0.,.006,ink)
        head=.061+.017*(i%2)
        prism(animal,[(.021,.017),(.061,head),(.068,head-.006),(.06,.014),(.031,-.003)],
              .0,.007,ink)
        animal.drum(.068,head-.003,.0,.019,.009,.007,ink,7)
        for s in (-1.,1.):
            for j in range(2):
                h=.009*(i%2)+.022*j-.017
                path=s*.037+h
                animal.beam((path,-.003,.0),(path+.009*s,-.03,.0),.009,ink)
                animal.beam((path+.009*s,-.03,.0),(path+s*(.02 if (i+j)%2 else -.003),-.063,.0),.007,ink)
        animal.box(-.014,.009,.005,.047,.031,.004,p.bronze,cut=.006)
        animal.box(-.014,.01,.007,.034,.021,.004,CHAR)
    for x in (.415,.514):
        t=q.moved(x,-.37,.103)
        t.box(.0,.0,.0,.017,.044,.007,p.plaster)
        t.drum(.0,.027,.0,.011,.011,.007,p.hull,6)
        prism(t,[(-.021,-.042),(-.004,.0),(.009,.0),(.018,-.042)],.0,.006,IVORY)
        for dx in (-.011,.011):
            t.box(dx,-.056,.0,.006,.023,.006,p.sand)


def card(q,u,v,z,w,h,tilt,stock,dye,heading=""):
    # A thumbed corner, twin ruled margins and a wax tally seal.
    t=q.moved(u,v,z,tilt)
    x,y=w*.5,h*.5
    leaf=((-x,-y),(x-.044,-y),(x,.047-y),(x,y),(-x,y))
    prism(t,leaf,.0,.004,stock)
    prism(t,[(x-.044,-y),(x,.047-y),(x-.038,.054-y)],.003,.005,dye)
    t.box(-x+.045,.0,.003,.004,h*.76,.003,dye)
    t.box(-x+.038,.0,.003,.003,h*.76,.003,dye)
    mark=.0
    if heading:
        # Bold header rules break up the forms at different scales.
        t.box(.0,y-.052,.004,w*.553,.019,.005,dye)
        mark=.031
    for i in range(max(2,int((h-.124)/.024))):
        k=.7 if i%4==2 else .924 if i%5 else .431
        if i%6==4:continue
        a=-x+.061
        size=(w-.095)*k
        t.box(a+size*.5,y-.056-.024*i-mark,.003,size,.005,.004,dye)
    t.ring(x-.061,-y+.079,.005,.037,.037,.009,.006,dye,12)
    t.box(x-.06,-y+.079,.009,.055,.008,.004,dye)
    rivet(t,.0,y-.011,.01,.013,dye)


def notices(p,duty):
    q=p.elevation()
    backing(q,p.woodgrain,p.bronze)
    q.box(.0,.0,.055,1.692,1.017,.013,CHAR)
    q.box(.0,.0,.062,1.62,.971,.006,SACK if duty else RUG)
    p.text("DAY SHIFT" if duty else "IN TRANSIT",.287,-.091,.403,.615,.093,p.tire if duty else p.wall)
    q.box(.291,.312,.084,.759,.016,.01,p.bronze)
    # A well-used bulletin rail. Notes overlap where they were pinned
    # on different days and no loose lower corner crosses the bottom rail.
    card(q,-.522,.191,.075,.447,.492,6.,p.linen,CHAR)
    card(q,-.181,.142,.085,.266,.414,-8.,p.plaster,p.red,"seal")
    card(q,-.337,-.205,.094,.269,.428,-4.,IVORY,p.tire,"list")
    card(q,.243,.029,.075,.356,.458,4.,p.sand,CHAR,"seal")
    card(q,.419,-.173,.084,.299,.447,-6.,p.linen,p.red,"stamp")
    card(q,.676,.148,.093,.223,.269,-2.,IVORY,p.tire)
    card(q,-.591,-.241,.083,.211,.237,7.,p.sand,CHAR)
    for i in range(2):
        for j in range(3):
            x=.097-.085*i
            y=-.411+.058*j
            q.box(x,y,.079,.071,.044,.013,p.cobalt if j==0 else p.red)
            q.box(x,y,.09,.051,.018,.012,p.plaster)
    if duty:
        for j in range(3):
            x=.65+j*.072
            q.box(x,-.15,.076,.037,.141,.018,p.tire)
            rivet(q,x,-.122,.093,.014,p.wall)
        q.box(.0,.505,.088,.838,.044,.046,p.tire)
        q.box(-.01,.474,.101,.769,.013,.012,p.warm)


def weave(p,wine):
    """A small horizontal spool loom with the last stripe still unfinished."""
    q=p.elevation()
    wood=WOOD if wine else p.woodgrain
    backing(q,wood,p.bronze)
    dark=p.wine if wine else p.cobalt
    edge=p.sand if wine else p.blue
    q.box(.0,.0,.057,1.704,.989,.025,CHAR)
    for side in (-1,1):
        q.box(-.117,.426*side,.078,1.277,.076,.054,wood)
        q.box(-.117,.426*side,.11,1.235,.024,.011,p.bronze)
    # Warp and bands share their pin positions. A spine of stepped
    # diamonds straddles the two halves of a steep irrigation pattern.
    for j in range(44):
        q.box(-.685+.026*j,.034,.074,.006,.732,.006,p.linen if j%2 else p.sand)
    q.box(-.135,-.091,.079,1.114,.605,.009,dark)
    for j in range(12):
        x=-.645+.092*j
        q.box(x,.215,.08,.087,.056-.004*(j%7),.009,dark)
        for y in (-.28,.116):
            plate(q,x,y,.094,.127,.085,p.linen,.009)
            plate(q,x,y,.054,.083,.092,edge,.01)
    for i in range(6):
        x=-.603+i*.186
        plate(q,x,-.08,.181,.234,.085,edge,.008)
        plate(q,x,-.08,.146,.184,.095,p.linen,.008)
        plate(q,x,-.08,.091,.121,.104,dark,.008)
    for y in (-.353,-.341,.181,.196):
        q.box(-.133,y,.09,1.104,.009,.014,p.linen)
    # Lying shuttle, thread bobbins and the comb.
    t=q.moved(-.446,.288,.087,yaw=-5.)
    t.box(.0,.0,.0,.316,.035,.024,p.bronze,cut=.017)
    t.box(.0,.0,.009,.222,.026,.021,p.sand)
    for i in range(9):
        t.box(-.079+i*.021,.0,.021,.011,.021,.012,dark)
    for i,shade in enumerate((p.linen,edge,dark)):
        y=.308-i*.213
        q.box(.625,y,.086,.242,.03,.047,wood)
        for j in range(5):
            q.box(.621+(j-2)*.031,y,.093,.028,.136-.011*abs(j-2),.034,shade)
        for s in (-1,1):
            q.box(.625+s*.092,y,.086,.015,.162,.042,p.bronze)
    q.box(.648,-.263,.093,.261,.043,.023,wood)
    for i in range(9):
        q.box(.534+i*.028,-.339,.088,.009,.124,.018,p.bronze)


def field(p,instruments):
    """An open circuit diagram or a pinned elevation chart."""
    q=p.elevation()
    backing(q,p.tire if instruments else WOOD,p.bronze)
    q.box(.0,.0,.055,1.714,1.001,.022,SLATE if instruments else p.cobalt)
    x0=-.27
    for i in range(4):
        r=.191+.076*i
        q.ring(x0,-.028,.071,r,r,.006,.007,p.sage if i%2 else p.bronze,48)
    for i in range(28):
        t=q.moved(x0,-.028,.077,yaw=i*360./28.)
        t.box(.0,.403,.0,.011,.071 if i%7==0 else .033,.012,p.linen)
        if i%2==0:
            t.box(.0,.255,.0,.011,.019,.013,p.bronze)
    for j in range(4):
        t=q.moved(x0,-.028,.074,yaw=j*90.)
        t.box(.0,.217,.0,.008,.454,.008,p.sage)
    for j in range(9):
        t=q.moved(x0,-.028,.081,yaw=17.+31.*j)
        d=.128+.089*(j%4)
        t.drum(.0,d,.0,.017,.017,.009,p.lit if j==4 and instruments else p.plaster,n=8)
    arm=q.moved(x0,-.028,.097,yaw=67. if instruments else 31.)
    prism(arm,[(.0,.429),(.034,.0),(.0,-.129),(-.034,.0)],0.,.019,p.bronze)
    rivet(arm,.0,.0,.004,.038,p.tire)
    # Discrete signal apertures. Labels are short to leave the needles clear.
    p.text("SIGNAL" if instruments else "NORTH",.499,-.08,.412,.486,.073,p.wall)
    if instruments:
        for row in range(3):
            y=.224-row*.183
            q.box(.482,y,.072,.537,.152,.021,p.tire)
            for col in range(18):
                h=.093*abs(sin((col-1.)*(.166+.079*row)))+.015
                q.box(.251+col*.027,y+h*.5-.057,.085,.017,h,.008,
                      p.sage if col>14 else p.lit if (row==1 and col%3) else p.blue)
        q.box(.49,-.34,.076,.519,.15,.016,p.tire)
        for i in range(6):
            x=.29+i*.084
            q.drum(x,-.342,.091,.029,.029,.022,p.bronze,n=12)
            q.box(x,-.337,.111,.01,.025,.009,p.wall)
    else:
        card(q,.487,.033,.084,.446,.561,3.,p.linen,CHAR,"ink")
        q.box(.449,-.386,.073,.575,.071,.018,WOOD)
        for k in range(17):
            x=.183+k*.033
            q.box(x,-.377,.091,.008,.023+.017*(k%4==0),.021,p.sand)


def pans(p):
    """Hanging copper dishes and an incomplete row of little spoons."""
    q=p.elevation()
    backing(q,WOOD,p.bronze)
    for j in range(12):
        q.box(.0,-.449+.08*j,.054,1.69,.076,.021,p.woodgrain if j%5 else CHAR)
    for x,y,r in [(-.48,.063,.318),(.096,-.013,.174),(.535,-.108,.228)]:
        q.box(x,(.42+y+r)*.5,.076,.036,.449-y-r,.026,p.tire)
        rivet(q,x,.428,.085,.019,p.bronze)
        q.drum(x,y,.074,r,r,.021,p.bronze,n=32)
        q.ring(x,y,.091,r*.925,r*.925,r*.085,.017,p.sand,32)
        q.ring(x,y,.091,r*.749,r*.749,r*.024,.018,WOOD,28)
        crest(q,x,y,.089,r*.538,p.tire,p.bronze,p.sand)
    for i in range(4):
        x=.338+.129*i
        q.box(x,.365,.071,.014,.171,.022,p.bronze)
        q.drum(x,.237,.082,.036,.061,.024,p.sand if i%3 else p.bronze,n=12)
        q.drum(x,.235,.093,.03,.052,.011,WOOD,n=12)
        rivet(q,x,.443,.091,.018,p.tire)
    for i in range(3):
        x=-.659+i*.31
        q.box(x,-.376,.079,.256,.044,.017,CHAR)
        q.box(x,-.372,.095,.198,.028,.026,p.bronze)


PIECES={
    "gorge":partial(scene,twilight=False),"night":partial(scene,twilight=True),
    "notes":partial(notices,duty=False),"shifts":partial(notices,duty=True),
    "loom":partial(weave,wine=True),"indigo":partial(weave,wine=False),
    "receiver":partial(field,instruments=True),"survey":partial(field,instruments=False),
    "pans":pans,
}


def pieces():
    yield from PIECES.items()
