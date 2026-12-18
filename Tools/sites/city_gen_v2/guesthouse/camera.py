"""Public stacks, first-light photographic lab and physical lost property."""
from __future__ import annotations

import math

from ..capital import motifs
from ..winter_garden.glasshouse import pot
from . import objects as obj
from .structure import bird,CLEAR


def library(p):
    obj.rug(p,-2.142,6.041,13.97,4.773,p.fabric)
    # Built-in reference stacks, a short reading table and two open aisles.
    for x,y,a,w,n in ((-9.317,6.222,90.,4.178,43),(-7.635,4.116,180.,3.139,115),
                      (2.875,4.116,180.,3.138,275),(4.681,6.276,-90.,3.973,35)):
        q=p.moved(x,y,yaw=a)
        obj.archive(q,0.,0.,.0,w,n,6)
        q.box(.0,-.187,3.249,w,.169,.095,p.wood)
        q.box(.0,-.251,3.221,w-.131,.107,.07,p.warm)
    for x in (-7.276,-5.036,-.86,3.138):
        q=p.moved(x,8.218)
        q.box(.0,.0,.454,2.161,.712,.907,p.wood,True,.046,2)
        q.box(.0,.0,.921,2.199,.788,.117,p.stone,True,.074,3)
        for i in range(4):
            q.box((i-1.5)*.501,-.347,.482,.478,.107,.714,p.timber,cut=.027)
            q.box((i-1.5)*.501,-.42,.646,.172,.069,.046,p.brass,cut=.019)
        obj.stack(q,.459,.036,.98,65+int(x),3)
        if x<0.:
            obj.lamp(q,-.673,.0,.98)
        else:
            obj.cup(q,-.307,-.092,.98,36.)
    q=p.moved(-6.866,6.417)
    for sx in (-1.,1.):
        q.box(sx*.893,.0,.392,.188,.86,.784,p.wood,True,.075,3)
    q.box(.0,.0,.772,2.891,1.044,.133,p.wood,True,.184,4)
    q.rim(.0,.0,.782,2.9,1.066,.033,.192,.042,p.brass,4)
    obj.reading(q,.0,.231,.839,174.)
    obj.stack(q,.823,.03,.839,43,3)
    obj.tea(q,-.841,-.136,.839,5.)
    obj.pendant(q,.0,.0,2.246,.273)
    for x in (-7.889,-2.176,3.03):
        p.box(x,6.209,3.622,.248,5.019,.143,p.wood)
        p.box(x,6.209,3.544,.089,4.92,.029,p.brass)
    for i in range(4):
        obj.pendant(p,-3.239+i*1.671,6.832,2.717+.195*(i%2),.171)
    obj.painting(p,-7.631,3.421,1.842,2.887,1.807,32)
    q=p.moved(2.923,3.395,1.937)
    motifs.navigation(q,"02",.862)
    for x in (-8.762,4.159):
        pot(p.moved(x,7.781),int(abs(x)*17.),.283,.536,x>0.)


def bellows(p):
    """Tripod plate camera. Lens, leather concertina and rolled brass focusing rail."""
    for i in range(3):
        a=(i+.5)*math.tau/3.
        x,y=math.sin(a)*.591,math.cos(a)*.591
        p.beam((x,y,.053),(.0,.0,1.318),.088,p.timber,solid=True,n=6)
        p.drum(x,y,.056,.063,.063,.124,p.brass,7)
    p.drum(.0,.0,1.263,.174,.174,.179,p.brass,13,True)
    p.box(.0,.0,1.354,.441,.897,.094,p.timber,True,.032)
    p.box(.0,.268,1.632,.586,.132,.527,p.wood,True,.031)
    p.box(.0,-.222,1.632,.529,.102,.491,p.timber,True,.021)
    for x in (-.206,.206):
        p.beam((x,-.442,1.401),(x,.434,1.401),.033,p.brass,n=6)
    for i in range(8):
        p.box(.0,-.143+i*.043,1.628,.467-(i%2)*.056,.045,.446-(i%2)*.064,p.wine)
    q=p.elevation(.0,-.272,1.656)
    q.drum(.0,.0,.093,.171,.171,.186,p.brass,15)
    q.drum(.0,.0,.218,.143,.143,.125,p.black,15)
    q.ring(.0,.0,.271,.159,.159,.039,.107,p.brass,15)
    q.drum(.0,.0,.294,.111,.111,.053,p.cobalt,15)
    q.drum(-.045,.047,.322,.026,.023,.015,p.lit,7)


def enlarger(p):
    p.box(.0,.0,.041,.869,.826,.082,p.slate,True,.089,3)
    p.box(.0,.21,.797,.13,.168,1.581,p.steel,True,.036)
    p.box(.0,-.037,1.254,.647,.657,.218,p.graphite,True,.071,3)
    p.drum(.0,-.082,1.381,.254,.254,.182,p.steel,15,True)
    for i in range(5):
        r=.227-i*.017
        p.drum(.0,-.091,1.128-.046*i,r,r,.051,p.wood if i%2 else p.black,15)
    p.drum(.0,-.091,.89,.179,.179,.118,p.brass,15)
    p.drum(.0,-.091,.83,.151,.151,.047,p.warm,15)


def laboratory(p):
    # A glass-fronted gallery. A separate red-light alcove houses the original
    # cameras and negative racks. The restoration station faces the visitor.
    obj.rug(p,-6.921,6.11,4.324,3.982,p.wine)
    for x in (-7.882,-5.844):
        bellows(p.moved(x,6.511,yaw=31. if x< -7. else -23.))
        obj.pendant(p,x,6.521,2.642,.248)
    q=p.moved(-9.263,6.233,yaw=90.)
    obj.archive(q,.0,.0,.0,4.121,44,5,False)
    motifs.sign(q.moved(y=-.24,z=3.016),"ARCHIVE",2.243,.449,p.wood,p.lit)
    q=p.moved(-4.131,7.893)
    q.box(.0,.0,.511,3.066,1.159,1.022,p.graphite,True,.073)
    q.box(.0,.0,1.018,3.154,1.197,.099,p.stone,True,.067)
    for x in (-.793,.793):
        enlarger(q.moved(x,.0,1.07))
        q.box(x,-.569,.544,1.412,.085,.779,p.timber,cut=.033)
        q.box(x,-.637,.769,.739,.084,.049,p.brass,cut=.023)
    # The red safelights are vertical sconces and a thin ceiling runner.
    for x in (-8.471,-5.312,-2.334):
        p.box(x,6.211,3.647,.146,4.777,.188,p.black)
        p.box(x,6.208,3.526,.117,4.691,.059,p.amber)
    for y in (5.018,7.696):
        p.box(-2.095,y,1.767,.193,.193,3.533,p.wood,True,.073)
        p.box(-2.095,y,2.511,.229,.216,.713,p.amber,cut=.087)
    p.box(-2.095,6.341,3.471,.278,4.612,.372,p.wood)
    p.box(-2.095,6.316,3.278,.236,4.597,.078,p.brass)
    # Front bench with sloping film carriage, loupe and blank projection screen.
    t=p.moved(.337,7.992)
    t.box(.0,.0,.529,3.722,1.192,1.058,p.wood,True,.178,5)
    t.box(.0,.0,1.028,3.793,1.261,.149,p.steel,True,.169,5)
    t.box(.0,-.322,1.124,1.372,.447,.115,p.black,True,.091,4)
    t.box(.0,-.339,1.188,1.113,.272,.021,p.brass,cut=.061)
    t.box(.0,-.476,1.198,.627,.079,.041,p.cyan)
    t.label("PLATE",.0,-.276,1.203,.493,.108,p.black)
    motifs.sign(t.moved(y=-.631,z=.676),"RESTORATION",2.509,.454,p.indigo,p.lit)
    t.box(.0,.277,2.181,3.677,.287,2.291,p.wood,True,.09,3)
    b=t.elevation(.0,.088,2.316)
    b.box(.0,.0,.0,3.417,1.608,.174,p.brass,cut=.107,segments=5)
    b.box(.0,.0,.094,3.291,1.512,.086,p.black,cut=.089,segments=5)
    b.rim(.0,.0,.141,3.07,1.377,.019,.067,.029,p.slate,4)
    for i in range(4):
        t.box(.0,.051,1.299+i*.026,2.119,.193,.019,p.bronze)
    for x in (-1.341,1.341):
        t.drum(x,-.323,1.198,.139,.139,.191,p.black,16)
        t.drum(x,-.323,1.319,.152,.152,.077,p.steel,16)
        t.drum(x,-.323,1.358,.119,.119,.033,p.amber,16)
    for j in range(3):
        obj.pendant(t,(j-1)*1.141,-.994,2.917,.182)
    q=p.moved(4.622,6.276,yaw=-90.)
    obj.archive(q,.0,.0,.0,3.937,77,5,False)
    motifs.sign(q.moved(y=-.241,z=3.018),"DRY STORE",2.632,.341,p.wood,p.lit)


def plate(p):
    """Actual removable object, centred on the brass-edged case lid."""
    p.box(.0,.0,.023,.441,.249,.046,p.brass,cut=.022)
    p.box(.0,.0,.049,.399,.21,.021,p.indigo,cut=.016)
    p.label("FIRST LIGHT",.0,-.028,.061,.335,.047,p.white)
    bird(p.moved(y=.037,z=.071,yaw=180.).elevation().moved(yaw=180.),.101,p.lit)
    for x in (-.141,.141):
        for y in (-.071,.071):
            p.box(x,y,.061,.093,.011,.012,p.amber)


def first_light(p):
    """Lenticular projection of the first crossing. Lighted city, bridge and
    mail packet emerge from a dark plate once the player develops it here.
    """
    q=p.elevation()
    q.box(.0,.0,.0,3.169,1.469,.047,p.indigo,cut=.065,segments=5)
    q.drum(.623,.155,.042,.418,.418,.038,p.warm,42)
    for j in range(3):
        r=.443+j*.039
        q.ring(.623,.155,.076,r,r,.011,.021,p.brass,42)
    for i in range(6):
        z=-.185-i*.057
        q.box(.0,z,.09,3.091,.041,.033,p.blue if i%2 else p.cobalt)
        q.box(.614,z,.117,.776-.034*i,.016,.027,p.lit)
    for j in range(9):
        x=-1.425+j*.124
        h=.148+(.139,.264,.031,.414,.127,.052,.021,.017,.172)[j]
        q.box(x,h*.5-.193,.109,.119,h,.059,p.bronze if j%3 else p.slate)
        for i in range(1+int(h/.121)):
            q.box(x,-.157+i*.071,.149,.069,.023,.023,p.lit)
    # Tall bridge pylons on the left, with a little astronomical tide gauge.
    for x in (-1.169,-.367):
        q.box(x,.032,.166,.074,.871,.068,p.wood)
        q.box(x,.469,.195,.076,.055,.034,p.lit)
        for s in (-1.,1.):
            q.beam((x,.449,.154),(x+s*.357,-.169,.154),.022,p.brass,.047)
    q.box(-.89,-.163,.199,1.331,.041,.053,p.brass)
    q.box(.0,-.526,.119,2.996,.041,.043,p.brass)
    s=q.moved(.641,-.216,.179)
    s.box(.0,.0,.0,1.019,.109,.09,p.wood,cut=.051)
    s.box(-.023,.087,.0,.653,.117,.079,p.bronze,cut=.023)
    s.box(-.062,.182,.0,.231,.119,.087,p.wood,cut=.027)
    for i in range(6):
        s.box((i-3.)*.091,.081,.071,.062,.037,.069,p.white)
    for i in range(3):
        s.box(.639+i*.121,-.009-.048*i,.034,.11,.021,.031,p.cyan)
    bird(p.moved(-.079,-.171,.422),.221,p.lit)
    bird(p.moved(-.296,-.163,.221),.125,p.brass)
    p.text("FIRST LIGHT    CROWN QUAY",.0,-.187,-.615,2.061,.097,p.lit)

