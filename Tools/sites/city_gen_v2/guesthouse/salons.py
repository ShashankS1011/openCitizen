"""Reception desk, breakfast room, navigators' club and the back-of-house floor."""
from __future__ import annotations

import math

from ..capital import motifs
from ..winter_garden.glasshouse import pot
from ..waterfront_mesh import oval
from . import objects as obj
from .structure import CLEAR,bird


def service_bell(p,x,y,z):
    q=p.moved(x,y,z)
    q.drum(.0,.0,.014,.126,.126,.028,p.wood,20)
    q.drum(.0,.0,.031,.119,.119,.021,p.brass,20)
    q.loft([oval(.0,.0,h,r,r,20) for h,r in
            ((.052,.112),(.069,.114),(.097,.097),(.132,.073),(.147,.031))],p.brass,True)
    q.drum(.0,.0,.169,.014,.014,.054,p.silver,8)
    q.drum(.0,.0,.191,.042,.042,.021,p.brass,13)


def ledger(p,x,y,z):
    """Guest-facing e-ink folio on a warm wood wedge."""
    q=p.moved(x,y,z)
    q.box(.0,.0,.028,.516,.299,.056,p.bronze,True,cut=.041,segments=3)
    q.box(.0,.0,.064,.483,.267,.026,p.black,cut=.041,segments=3)
    q.box(.0,.0,.082,.421,.224,.016,p.indigo,cut=.024)
    q.label("KEYS",.0,.027,.095,.337,.098,p.white)
    q.box(-.06,-.069,.096,.155,.013,.008,p.brass)
    q.box(.093,-.069,.096,.081,.013,.008,p.cyan)


def desk(p):
    q=p.moved(y=-.758)
    q.taper(.0,.0,.0,3.495,.757,.332,
            ((.0,.077),(.062,.035),(.153,.02),(.324,.0),(.917,.0),(.974,.069)),p.wood,True,7)
    q.rim(.0,.0,.129,3.511,.766,.032,.334,.062,p.brass,8)
    q.rim(.0,.0,.835,3.529,.768,.032,.334,.036,p.brass,8)
    q.box(.0,.0,.962,3.651,.883,.115,p.stone,True,.379,8)
    q.rim(.0,.0,.922,3.67,.898,.037,.377,.027,p.brass,8)
    for sx in (-1.,1.):
        for i in range(9):
            q.box(sx*(.976+i*.059),-.367,.531,.026,.091,.553,p.brass,cut=.009)
    motifs.sign(q.moved(y=-.409,z=.539),"RECEPTION",1.772,.432,p.fabric,p.lit)
    ledger(q,.678,-.131,1.0195)
    service_bell(q,-.611,-.177,1.0195)
    obj.lamp(q,1.377,.051,1.0195)
    obj.stack(q,-1.285,.042,1.0195,144,3)
    # Brass pigeonholes and a clock behind the host. The two slots with laid
    # out keys agree with the two rooms that can be booked here.
    b=p.moved(y=1.112)
    b.box(.0,.0,1.301,3.452,.319,2.602,p.wood,True,.111,4)
    b.box(.0,.0,2.626,3.612,.395,.151,p.brass,True,.125,4)
    b.box(.0,.0,2.724,3.754,.487,.103,p.wood,True,.179,4)
    for y in (-.163,.163):
        b.box(.0,y,1.223,3.392,.026,2.371,p.fabric)
    for side in (-1.,1.):
        x=side*.914
        b.box(x,-.181,1.572,1.216,.123,1.656,p.wood)
        for j in range(3):
            for k in range(4):
                u=x+(j-1)*.363
                z=.999+k*.37
                b.box(u,-.245,z,.321,.064,.326,p.black)
                if (j+k+int(side*2.))%3:
                    b.box(u,-.259,z-.029,.284,.079,.195,p.linen if j!=1 else p.hide)
                b.box(u,-.278,z-.074,.304,.097,.128,p.timber,cut=.017)
                b.box(u,-.338,z-.078,.119,.017,.052,p.brass)
    clock=b.elevation(.0,-.246,2.336)
    clock.drum(.0,.0,.0,.406,.406,.147,p.brass,28)
    clock.drum(.0,.0,.077,.354,.354,.051,p.linen,28)
    clock.ring(.0,.0,.111,.333,.333,.019,.027,p.bronze,28)
    for i in range(12):
        a=math.tau*i/12.
        clock.drum(.281*math.cos(a),.281*math.sin(a),.108,.017,.017,.028,p.wood,7)
    clock.drum(.0,.0,.124,.033,.033,.031,p.brass,16)
    # A matching sign from the rear hall, visible on return down the stair.
    face=b.moved(y=.218,z=1.637,yaw=180.)
    motifs.sign(face,"CHECK OUT",2.523,.509,p.wood,p.lit)
    bird(face.moved(z=.537,y=-.183),.514,p.brass)
    for x in (-1.497,1.497):
        for i in range(3):
            b.box(x+(i-1)*.084,.187,1.221,.041,.048,2.274,p.brass)
    for x in (-1.585,1.585):
        p.box(x,1.111,3.24,.124,.232,1.153,p.wood,True,.02)
    motifs.sign(p.moved(y=1.031,z=3.231),"TERN HOUSE",3.249,.591,p.fabric,p.lit)


def lobby(p):
    desk(p)
    obj.rosette(p,.0,-2.796,1.873)
    for i in range(9):
        a=math.tau*i/9.
        obj.pendant(p,1.177*math.cos(a),-2.796+1.177*math.sin(a),2.735+.222*math.cos(a*3.),.153)
    for i in range(3):
        a=math.tau*i/3.
        obj.pendant(p,.332*math.cos(a),-2.796+.332*math.sin(a),2.744+.118*i,.181)
    # A sunburst lap of blackwood, ochre and brushed brass under the transom.
    q=p.moved(y=-5.842)
    q.drum(.0,.0,.009,2.195,2.195,.028,p.fabric,52)
    q.ring(.0,.0,.028,2.206,2.206,.047,.018,p.brass,52)
    q.ring(.0,.0,.027,1.997,1.997,.027,.013,p.brass,52)
    q.ring(.0,.0,.026,1.136,1.136,.033,.014,p.brass,42)
    for i in range(24):
        a=i*math.tau/24.
        c,s=math.cos(a),math.sin(a)
        q.beam((1.225*c,1.225*s,.027),(1.897*c,1.897*s,.027),.025,p.brass,.009)
    q.label("TERN",.0,.012,.038,1.659,.411,p.brass)
    for x in (-3.136,3.457):
        pot(p.moved(x,-7.966),125 if x<0. else 136,.378,.761,x<0.)
    # The long beams lead the eye in from the street and separate the salons.
    for x in (-2.994,3.32):
        p.box(x,-3.798,3.669,.296,9.827,.265,p.wood,True,.059)
        p.box(x,-3.782,3.518,.242,9.732,.054,p.brass)
        for y in (-7.335,-2.151,.126):
            p.drum(x,y,3.475,.123,.123,.081,p.warm,13)


def cafe_table(p,x,y,food=0):
    q=p.moved(x,y)
    q.drum(.0,.0,.049,.312,.312,.086,p.wood,18,True)
    q.drum(.0,.0,.368,.094,.094,.708,p.bronze,11,True)
    q.drum(.0,.0,.739,.571,.571,.067,p.wood,23,True)
    q.drum(.0,.0,.778,.555,.555,.027,p.stone,23)
    q.ring(.0,.0,.728,.576,.576,.021,.036,p.brass,23)
    obj.place_setting(q,-.26,.0,.792,-90.,food=food)
    if food!=2:
        obj.place_setting(q,.26,.0,.792,90.,food=(food+1)%3)


def breakfast(p):
    # A continuous banquette. Leave the central aisle and rear walk clear.
    q=p.moved(-9.126,-4.268)
    q.box(.0,.0,.25,.847,7.718,.5,p.wood,True,.228,4)
    q.box(-.346,.0,.862,.276,7.749,.893,p.fabric,True,.122,4)
    for j in range(9):
        y=(j-4)*.832
        q.box(.091,y,.491,.727,.816,.158,p.fabric,True,.091,4)
        q.box(-.214,y,.936,.187,.778,.658,p.fabric,cut=.083,segments=4)
    q.box(-.339,.0,1.319,.226,7.63,.05,p.brass,cut=.074)
    for i in range(3):
        y=-6.786+i*2.445
        cafe_table(p,-7.904,y,i)
        obj.pendant(p,-7.911,y,2.398,.256)
    # Two welcoming tables looking through the front glazing.
    p.box(-5.433,-8.18,.497,2.241,.627,.994,p.timber,True,.248,5)
    p.box(-5.433,-8.18,.987,2.309,.688,.103,p.stone,True,.251,5)
    for j in range(3):
        p.drum(-6.11+j*.233,-8.202,1.151,.088,.088,.242,p.wall if j==1 else p.brass,12)
        p.drum(-6.11+j*.233,-8.202,1.283,.093,.093,.028,p.wood,12)
    obj.tea(p,-4.874,-8.095,1.039,164.)
    q=p.moved(-4.432,-1.897,0.,yaw=-90.)
    q.box(.0,.0,.501,1.844,.621,1.002,p.wood,True,.093,4)
    q.box(.0,.0,1.031,1.977,.724,.107,p.stone,True,.093,4)
    obj.tea(q,-.416,.0,1.085,-13.)
    for i in range(7):
        q.drum(.449,.0,1.101+i*.027,.179,.179,.024,p.wall,15)
    motifs.sign(q.moved(y=.121,z=2.115),"TEA",1.317,.371,p.wood,p.lit)
    for x in (-8.369,-6.884,-5.397):
        p.box(x,-3.791,3.673,.129,9.588,.201,p.wood)
    for y in (-7.148,-2.421):
        obj.pendant(p,-5.51,y,2.647,.176)


def chart(p):
    """A mechanical orrery, brass chart rings and the head of a cutaway globe."""
    p.drum(.0,.0,.138,.553,.553,.276,p.wood,26,True)
    p.taper(.0,.0,.219,1.035,1.035,.481,((.0,.0),(.218,.149),(.424,.173),(.559,.035)),
            p.bronze,True,5)
    p.drum(.0,.0,.812,.901,.901,.113,p.wood,32,True)
    p.drum(.0,.0,.874,.836,.836,.045,p.indigo,32)
    p.ring(.0,.0,.89,.917,.917,.063,.056,p.brass,32)
    for j in range(5):
        p.ring(.0,.0,.899,.284+j*.128,.284+j*.128,.009,.012,p.brass,32)
    p.drum(.0,.0,1.141,.068,.068,.513,p.brass,12,True)
    obj.globe(p.moved(z=1.418),.393,p.cobalt,True)
    p.ring(.0,.0,1.415,.405,.405,.017,.024,p.brass,32)
    p.elevation(.0,.0,1.41).ring(.0,.0,.0,.483,.483,.022,.033,p.brass,36)
    for i in range(4):
        a=i*math.tau/4.+.671
        x,y=math.cos(a)*.688,math.sin(a)*.688
        z=1.122+.236*(i%3)
        p.beam((x,y,.913),(x,y,z),.026,p.brass,n=6)
        obj.globe(p.moved(x,y,z),.077+.022*(i%3),p.warm if i==1 else p.brass)


def club(p):
    obj.rug(p,6.922,-4.246,5.136,7.596,p.indigo)
    obj.rosette(p,7.21,-5.789,1.377,1)
    chart(p.moved(7.116,-5.993))
    obj.pendant(p,7.09,-5.984,2.721,.36)
    q=p.moved(9.263,-1.397,yaw=-90.)
    obj.archive(q,.0,.0,.0,2.783,11,count=5)
    motifs.sign(q.moved(y=-.24,z=3.014),"SAILING CHARTS",2.849,.31,p.wood,p.lit)
    obj.painting(p.moved(x=9.636,y=-2.813,yaw=-90.),.0,.0,2.033,.921,1.144,86)
    for i in range(2):
        q=p.moved(x=5.238,y=-6.821+3.744*i)
        q.drum(.0,.0,.323,.226,.226,.646,p.wood,12,True)
        q.drum(.0,.0,.698,.471,.471,.104,p.timber,20,True)
        if i:
            obj.stack(q,.096,.0,.752,177,3)
            obj.cup(q,-.18,.062,.751,73.)
        else:
            obj.reading(q,.0,.0,.751,49.)
        obj.pendant(q,.0,.0,2.661,.223)
    pot(p.moved(8.917,-7.868),43,.352,.531,True)
    for y in (-7.364,-3.782,-.296):
        p.box(6.913,y,3.667,5.367,.143,.221,p.wood)


def kitchen(p):
    # Marble worktops, provision bins, a hotplate and a brass range hood.
    for x,y,w,d in ((-6.948,8.243,5.353,.741),(-9.201,6.206,.789,3.398),
                    (-4.79,5.656,.78,3.498)):
        p.box(x,y,.475,w,d,.95,p.wood,True,.071,3)
        p.box(x,y,.956,w+.091,d+.061,.086,p.stone,True,.084,3)
    for x in (-9.023,-8.181,-7.339,-6.497,-5.655,-4.813):
        p.box(x,7.871,.501,.807,.053,.823,p.timber,cut=.017)
        p.box(x,7.802,.782,.428,.08,.041,p.brass,cut=.019)
    q=p.moved(-8.834,5.792,yaw=90.)
    for y in (.0,.327):
        for x in (-.516,.0,.516):
            q.drum(x,y,1.018,.147,.147,.039,p.black,13)
            q.ring(x,y,1.043,.122,.122,.027,.024,p.silver,13)
    q.box(.0,.12,2.471,2.158,1.09,.279,p.steel,True,.117,4)
    q.taper(.0,.12,2.597,1.971,1.047,.452,((.0,.0),(.538,.32)),p.steel,n=5)
    q.box(.0,.12,3.456,1.121,.38,.694,p.steel)
    q.box(.0,-.282,2.327,1.812,.121,.043,p.lit)
    for i in range(4):
        p.drum(-8.736+i*.27,8.273,1.147,.103,.103,.288,(p.wall,p.brass,p.sand,p.hide)[i],12)
    for i in range(3):
        obj.place_setting(p,-4.759,4.437+i*.667,1.0,-90.,food=i)
    for y in (5.037,6.811):
        obj.pendant(p,-6.376,y,2.737,.167)


def laundry(p):
    # Washer-dryers, folded linen stacks, a blanking panel and the linen trolley.
    for i in range(3):
        q=p.moved(.614+i*1.251,8.036)
        q.box(.0,.0,.802,1.204,1.021,1.604,p.steel,True,.118,4)
        q.box(.0,-.48,1.418,1.137,.142,.245,p.wood,cut=.044)
        for j in range(3):
            q.box(-.411+.111*j,-.56,1.411,.072,.041,.059,p.lit if j==i else p.brass)
        t=q.elevation(y=-.516,z=.719)
        t.drum(.0,.0,.0,.497,.497,.117,p.brass,23)
        t.drum(.0,.0,.068,.429,.429,.104,p.black,23)
        t.drum(.0,.0,.127,.369,.369,.045,p.indigo,23)
        t.ring(.0,.0,.164,.299,.299,.01,.021,p.steel,23)
    obj.archive(p.moved(-3.683,6.168,yaw=90.),.0,.0,.0,3.974,13,5,False)
    q=p.moved(3.073,4.409)
    q.box(.0,.0,.516,3.197,.894,1.032,p.timber,True,.104,4)
    q.box(.0,.0,1.031,3.273,.989,.081,p.stone,True,.101,4)
    for j in range(4):
        for k in range((3,1,4,2)[j]):
            q.box((j-1.5)*.701,.0,1.129+k*.115,.613,.416,.115,
                  p.wall if j%2 else p.linen,cut=.124,segments=4)
    for x in (-1.169,2.681):
        obj.pendant(p,x,6.134,2.667,.237)


def service(p):
    kitchen(p)
    laundry(p)



def hand(p):
    """A local brass pivot. Runtime rotates both hands from +Z on site time."""
    p.box(.0,.0,.095,.025,.015,.314,p.wood,cut=.007)
    p.box(.0,-.011,.157,.006,.006,.158,p.brass)
    q=p.elevation()
    q.drum(.0,.0,.0,.033,.033,.024,p.bronze,12)
    q.drum(.0,.0,.017,.02,.02,.018,p.wood,12)
    q.box(.0,.224,.0,.038,.048,.016,p.wood,cut=.013,segments=3)

