"""Mountable Mos Karran stock, signage, till controls and wall art.

The upper edge of the adobe panel has a reed cap. All fittings originate
2.00 m above the finished floor at the wall face, look down -Y, and fit
the same 1.90 x .255 x 1.24 m envelope, with two back cleats buried in
the mounting surface. The cart and till fit specific surveyed props.
"""
from __future__ import annotations

from functools import partial
import math
from random import Random

from ..waterfront_mesh import oval


def rosette(p, x, y, z, r, trim, fill):
    """Small eight-pointed inset and centre stud."""
    front = p.elevation(x,y,z)
    a = r*.58
    for turn,mat in ((0,trim),(45,fill),(0,trim)):
        q = front.moved(yaw=turn)
        q.box(0.,0.,.0,a*2,a*2,.005,mat)
        front = front.moved(z=.006)
        a *= .77
    front.drum(0.,0.,-.001,r*.18,r*.18,.006,fill,8)


def cart(p, style):
    """Wrap both atlas quads and the angled menu of the 3 m synth cart."""
    title, accent, menu = (
        ("KARRAN TEA",p.fabric,("MINT","3","DATES","5")),
        ("SALT OVEN",p.red,("BREAD","6","CAKES","4")),
        ("OASIS CAFE",p.cobalt,("COFFEE","4","MILK","2")),
    )[style]
    for i in (0,1):
        q = p.moved(0.,-.78,2.52,yaw=180*i)
        q.elevation(y=.061).box(0.,0.,0.,2.30,.427,.024,q.brass,cut=.034,segments=3)
        q.elevation(y=.076).box(0.,0.,0.,2.25,.394,.009,accent,cut=.022)
        q.text(title,.0,-.086,.047,1.62,.184,q.lit)
        q.text("MOS   KARRAN",.0,-.086,-.113,1.13,.062,q.wall)
        for side in (-1.,1.):
            rosette(q,.951*side,-.085,0.,.186,q.brass,accent)
            q.box(.563*side,-.086,-.11,.352,.009,.011,q.brass)
    # The menu plane turns 80 degrees away from the frontage. Preserve
    # the stock post, hanging bracket and clearance under the rain valance.
    q = p.moved(1.47545,-.04625,1.66,80.)
    q.elevation(y=-.009).box(.0,.0,.0,.724,.604,.017,q.brass,cut=.02)
    q.elevation(y=-.021).box(.0,.0,.0,.693,.575,.01,q.tire,cut=.014)
    q.text("TODAY",.0,-.03,.18,.49,.074,q.lit)
    q.box(.0,-.031,.086,.55,.006,.009,accent)
    for k in (0,1):
        q.text(menu[2*k],-.074,-.032,.0-k*.164,.387,.077,q.wall)
        q.text(menu[2*k+1],.222,-.032,.0-k*.164,.061,.077,q.lit)


def till(p,harbour=False):
    """Inner keypad and local tax plaque on arch_checkout_pos_counter."""
    p.box(.0,-.41,.62,.688,.028,.204,p.bronze,cut=.009)
    p.elevation(y=-.425).box(.0,.62,.0,.658,.178,.009,p.fabric,cut=.024)
    p.text("MERIDIAN" if harbour else "MOS KARRAN",0.,-.434,.644,.565,.067,p.wall)
    p.text("LOCAL TRADE",0.,-.434,.578,.41,.036,p.brass)
    p.taper(0.,.313,.951,.376,.186,.025,[(0.,0.),(.037,0.),(.045,.009)],p.tire)
    for i in range(-3,4):
        for j in (-1,0,1):
            # Central pair of large confirm keys are at +/-.110, .338,
            # 1.020 in stock prop space. Touch normals are upward.
            if abs(i)==2 and j!=-1:
                if j==0:
                    p.box(i*.055,.338,1.007,.045,.079,.026,p.brass,cut=.006)
                    p.box(i*.055,.338,1.019,.035,.004,.003,p.lit if i<0 else p.cyan)
            else:
                p.box(i*.055,.316+j*.044,1.004,.043,.035,.02,p.steel,cut=.004)
    p.box(0.,.218,.979,.116,.03,.028,p.tire)


def cabinet(p, title, accent, framing=None, lining=None):
    wood = p.wood if framing is None else framing
    for z in (-.415,.394):
        p.box(0.,.006,z,1.745,.153,.083,wood)
    p.box(0.,-.043,0.,1.76,.055,1.12,wood)
    p.box(0.,-.073,-.07,1.702,.016,.879,lining or p.bronze)
    for x in (-.854,.854):
        p.box(x,-.136,-.012,.066,.17,1.146,wood,cut=.012)
        p.box(x,-.16,-.013,.076,.173,.078,p.brass)
    p.box(0.,-.129,.461,1.717,.148,.168,accent,cut=.019)
    p.box(0.,-.129,.56,1.873,.227,.043,wood,cut=.042)
    p.box(0.,-.129,.539,1.798,.223,.009,p.brass)
    p.box(0.,-.129,-.551,1.815,.227,.058,wood,cut=.034)
    p.text(title,0.,-.212,.455,1.198,.089,p.lit)
    for x in (-.703,.703):
        rosette(p,x,-.21,.46,.083,p.brass,accent)


def pot(p, x,y,z,r,h, mat, sealed=True):
    """Wheel-thrown vessel with tapered foot and rolled rim."""
    p.loft([oval(x,y,z+hh*h,r*w,r*w,12) for hh,w in (
        (0.,.61),(.51,1.),(.66,.956),(.83,.646),(.939,.683),(.94,.764),(1.,.775)
    )],mat)
    p.drum(x,y,z+.56*h,r*1.014,r*1.014,.022,p.brass,12)
    if sealed:
        p.drum(x,y,z+h+.008,r*.796,r*.796,.019,p.timber,12)
        p.drum(x,y,z+h+.022,r*.16,r*.16,.018,p.brass,8)
    else:
        p.drum(x,y,z+h+.002,r*.64,r*.64,.008,p.tire,12)


def spice(p,tea=False):
    cabinet(p,"SPICE   EXCHANGE" if not tea else "THE   TEA   TRAIL",p.red if not tea else p.fabric)
    accent = [p.wall,p.blue,p.tire,p.red,p.fabric,p.wall,p.wood]
    rand = Random(17 if tea else 68)
    for z in (-.057,.382):
        p.box(.0,-.146,z-.017,1.723,.211,.038,p.timber,cut=.012)
        p.box(.0,-.245,z-.02,1.658,.012,.023,p.brass)
    for i in range(9):
        x=-.72+i*.18
        mat = rand.choice(accent)
        if not tea or i<4:
            # Loose tins alternate with hand glazed spice jars.
            h = rand.uniform(.162,.306)
            p.drum(x,-.163,-.055+h*.5,.071,.071,h,mat,10)
            p.drum(x,-.163,-.055+h,.075,.075,.024,p.brass,10)
            p.box(x,-.234,.043,.091,.008,.047,p.wall)
            p.box(x,-.239,.043,.045,.006,.01,p.bronze)
        if tea and i>=5:
            h = .112
            for j in range(i%2+1):
                pot(p,x,-.167,-.053+j*h,.062,h,p.wall,False)
            p.elevation(x+.054,-.16,.013).ring(0.,0.,0.,.028,.031,.008,.021,p.wall,10)
        if not (i==6 and not tea):
            pot(p,x+rand.uniform(-.01,.01),-.162,-.52,.075,rand.uniform(.171,.363),mat)


def keys(p):
    cabinet(p,"CARAVAN   ROOMS",p.fabric)
    for z in (-.283,.138):
        p.box(.0,-.089,z,1.647,.034,.379,p.tire)
        for i in range(7):
            x = (i-3)*.232
            p.box(x,-.112,z,.203,.026,.353,p.wood,cut=.007)
            num = i + (11 if z<0 else 21)
            p.box(x,-.128,z+.117,.155,.017,.091,p.brass,cut=.007)
            p.text(str(num),x,-.144,z+.116,.11,.055,p.tire)
            p.elevation(x,-.151,z+.028).drum(0.,0.,0.,.014,.014,.058,p.brass,8)
            if num not in (13,14,21,25,27):
                p.elevation(x,-.16,z).ring(0.,0.,0.,.032,.034,.008,.012,p.brass,10)
                q = p.elevation(x,-.167,z).moved(yaw=9*(i%3-1))
                q.box(0.,-.076,.0,.067,.128,.016,p.red if i%3 else p.blue,cut=.017)
                q.box(.029,-.07,.012,.011,.081,.01,p.brass)
                q.box(.026,-.097,.013,.029,.021,.01,p.brass)


def chart(p, medical=False):
    cabinet(p,"RESERVE   MEDICAL" if medical else "WATER   RECLAMATION",
            p.blue if medical else p.cobalt,p.steel,p.graphite)
    if medical:
        for x in (-.599,.592):
            p.box(x,-.136,-.086,.424,.106,.722,p.wall,cut=.019)
            p.box(x,-.197,-.04,.236,.019,.065,p.red)
            p.box(x,-.197,-.04,.066,.021,.237,p.red)
            p.box(x,-.168,.287,.233,.042,.04,p.black)
            p.box(x,-.196,-.34,.147,.015,.025,p.steel)
        for z in (-.087,-.478):
            p.box(.0,-.151,z,.714,.194,.033,p.steel)
            for k in range(6):
                x=(k-2.5)*.112
                h=.201+(k%3)*.05
                p.drum(x,-.158,z+h*.5,.044,.044,h,p.wall,8)
                p.drum(x,-.158,z+h,.045,.045,.042,p.blue if k%2 else p.orange,8)
                p.box(x,-.198,z+.092,.062,.01,.063,p.tire)
    else:
        for i in range(2):
            x=i*1.08-.54
            p.box(x,-.142,-.038,.33,.113,.701,p.black,cut=.02)
            for k in range(12):
                p.box(x,-.209,-.303+k*.048,.226,.016,.024,
                      p.cyan if k<7+i*3 else p.bronze)
            p.box(x,-.144,-.39,.14,.091,.225,p.steel)
        q=p.elevation(y=-.132,z=-.019)
        q.drum(.0,.0,.0,.313,.313,.094,p.brass,32)
        q.drum(.0,.0,.047,.283,.283,.011,p.wall,32)
        for i in range(-7,8):
            q.moved(yaw=i*16).box(.0,.226,.063,.016,.063,.013,p.tire)
        q.moved(yaw=-37).box(.0,.057,.074,.019,.283,.019,p.red)
        q.drum(.0,.0,.086,.039,.039,.033,p.brass)


def geography(p):
    """An inlaid travel map above the dispatcher desks and the atlas shop."""
    cabinet(p,"THE   KHARIS   ROAD",p.tire,lining=p.cobalt)
    q=p.elevation(y=-.089)
    for i,h in enumerate((.121,.201,.061,.176,.124,.289,.043)):
        x=(i-3)*.222
        q.face([(x-.145,-.039,.0),(x+.139,-.039,.0),(x,h,.0)],p.bronze)
    q.drum(-.539,.207,.008,.085,.085,.009,p.lit,16)
    points=[(-.731,-.26),(-.522,-.148),(-.43,-.29),(-.18,-.31),
            (.064,-.139),(.321,-.335),(.529,-.209),(.747,-.142)]
    for i,(x,z) in enumerate(points):
        q.drum(x,z,.021,.025,.025,.019,p.wall,8)
        if i:
            q.beam((*points[i-1],.012),(x,z,.012),.012,p.brass)
    for x,z,name in ((-.51,-.394,"THE WELLS"),(.062,-.064,"KARRAN"),(.599,-.409,"ORBIT")):
        p.text(name,x,-.123,z,.307,.046,p.wall)
    for x in (-.758,.759):
        p.box(x,-.151,.128,.014,.013,.303,p.brass)


def kilim(p,cool=False):
    """Handloom panel with a crested caning pole and loose cord fringe."""
    a,b,c=(p.cobalt,p.blue,p.wall) if cool else (p.red,p.orange,p.brass)
    q=p.elevation(y=-.077)
    p.beam((-.915,-.07,.55),(.915,-.07,.55),.049,p.timber,n=10)
    for x in (-.756,.756):
        p.box(x,.006,.55,.127,.211,.111,p.brass,cut=.021)
    q.box(.0,.036,.0,1.615,1.017,.022,a,cut=.006)
    for side in (-1.,1.):
        q.box(.763*side,.039,.014,.036,.98,.008,c)
        q.box(.7*side,.039,.014,.017,.98,.008,b)
        for z in (-.338,.405):
            q.box(.0,z,.014,1.417,.053,.006,b)
            q.box(.0,z+.022,.019,1.45,.008,.005,c)
    for i in range(-2,3):
        u=i*.276
        for r,z,col in ((.135,.017,b),(.094,.022,c),(.058,.029,a)):
            q.face([(u-r,.035,z),(u,.035-2*r,z),(u+r,.035,z),(u,.035+2*r,z)],col)
        x=u+.139
        if i<2:
            for v in (-.177,.246):
                q.moved(x,v,.03,45.).box(.0,.0,.0,.074,.074,.01,c)
    for i in range(-17,18):
        x=i*.046
        h=.093+.041*math.sin(i*.54)**2
        p.box(x,-.08,-.47-h*.5,.026,.017,h,c if i%4==0 else b)


RECIPE={
    **{f"pp01_cart_{k}":partial(cart,style=k) for k in range(3)},
    "pp01_till":till, "pp01_harbour_till":partial(till,harbour=True),
    "pp01_tea":partial(spice,tea=True), "pp01_spice":spice,
    "pp01_keys":keys, "pp01_clinic":partial(chart,medical=True), "pp01_water":chart,
    "pp01_atlas":geography, "pp01_indigo":partial(kilim,cool=True), "pp01_ochre":kilim,
}
