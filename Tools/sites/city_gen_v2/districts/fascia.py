"""Modular rainscreens, condenser walls and service risers on old frontages."""
from __future__ import annotations

from math import ceil,floor,pi,cos,sin

from ..urban_blocks.fabrication import at,GRATE,CONCRETE
from .casings import planes


def riser(p,w,h,metal,accent):
    # A vertical bank of heat exchangers. The ends disappear into the
    # continuous supply and return pipes along the whole frontage.
    p.box(0.,-.039,0.,w,.07,h,p.tire)
    n=min(8,max(3,int(w/.22)))
    pitch=(w-.12)/n
    for j in range(n):
        x=(j-(n-1)*.5)*pitch
        r=.066 if j%3==1 else .047
        a=p.moved(x,-.103)
        a.drum(0.,0.,0.,r,r,h,metal if j%3 else a.bronze,8)
        for side in (-1,1):
            a.drum(0,0,side*(h*.5-.15),r+.022,r+.022,.137,a.graphite,8)
            a.drum(0,0,side*(h*.5-.246),r+.013,r+.013,.064,a.orange if j%3==0 else a.steel,8)
    for z in (-.21*h,.21*h):
        p.box(0.,-.144,z,w,.082,.086,p.graphite)
        p.box(0.,-.188,z,w*.58,.022,.027,p.steel)
    p.box(.26*w,-.163,.18*h,.202,.089,.378,p.tire)
    p.box(.26*w,-.209,.18*h,.082,.014,.162,accent)


def cassette(p,w,h,trim,signal,i):
    """Ceramic hatch, curved corners, two clamps and an inspection head."""
    q=p.elevation()
    q.plate(w,h,.076,trim,cut=.185,n=2)
    q.moved(z=.073).banding(w-.13,h-.12,.052,.022,p.slate,cut=.154,n=2)
    # A large quiet field makes the fine latches and gauges legible.
    aim=q.moved(w*.224,.04*h,.077)
    aim.plate(.31,.691,.059,p.tire,cut=.049)
    aim.moved(z=.053).plate(.226,.415,.022,p.graphite,cut=.061)
    aim.box(-.013,.235,.067,.201,.025,.024,signal)
    for j in range(4):
        aim.box(-.05+.014*j,.12-.072*j,.079,.077+.027*j,.027,.011,signal if j==i%4 else p.steel)
    for side in (-1,1):
        q.box(-w*.405,side*h*.245,.086,.055,.284,.035,p.slate)
        q.box(-w*.4,side*h*.245,.121,.123,.197,.068,p.graphite)
        q.box(-w*.386,side*h*.245,.155,.044,.185,.02,p.bronze)
    q.box(-.231*w,-.37*h,.081,.16*w,.044,.017,p.orange)
    for k in range(4):q.box((k-1.5)*.094,-.37*h,.081,.061,.044,.017,p.steel)


def slats(p,w,h,trim,signal,split):
    p.box(0.,-.042,0.,w,.082,h,p.black)
    if split:
        p.box(0.,-.083,.19*h,w-.19,.025,.32*h,signal)
    n=max(4,int(h/.198))
    for j in range(n):
        z=(j-(n-1)*.5)*h/n
        q=p.moved(0.,-.122,z).pitched(31.5)
        q.box(0.,0.,0.,w-.103,.119,min(h/n-.036,.104),trim if j else p.steel)
    for side in (-1,1):p.box(side*(w*.5-.036),-.097,0.,.071,.137,h,p.slate)
    if w>1.79:
        p.box(-.206*w,-.156,0.,.035,.086,h,p.graphite)
        p.box(.164*w,-.156,0.,.035,.086,h,p.graphite)
    if split:p.box(.257*w,-.19,-.237*h,.24*w,.017,.035,p.orange)


def venetian(p,w,h,i,mood):
    """A clerestory beyond canted horizontal sunlight baffles."""
    p.box(0.,-.047,0.,w,.092,h,p.darkport)
    lit=(i*5+mood)%7 in (0,1,3)
    air=(p.honey,p.cyan,p.warm)[mood]
    p.box(0.,-.104,0.,w-.109,.048,h-.128,p.pane if not lit else p.hull)
    q=p.moved(x=w*.084)
    for j in (-1,1):
        q.box(j*.24*w,-.139,0.,.056,.086,h,p.tire)
    p.box(0.,-.133,h*.34,w-.054,.089,.048,p.steel)
    for j in range(4):
        z=h*(.41-.118*j)
        a=p.moved(0,-.221,z).pitched(28.)
        a.box(0,0,0,w-.046,.319,.045,p.graphite if j==0 else p.armour)
        a.box(0.,-.139,0.,w-.073,.062,.051,p.slate)
    if lit:
        p.box(0.,-.16,.317*h,w-.181,.03,.043,air)
    p.box(0.,-.149,-h*.361,w-.07,.246,h*.258,p.slate)
    p.box(0.,-.253,-h*.27,w-.05,.15,.076,p.graphite)
    p.box(-.033*w,-.275,-h*.371,w*.75,.017,.032,p.bronze)


def face(m,q,mood):
    w=q.span
    z0=q.low
    height=q.high-q.low
    p=at(m,q.pose,z0)
    seed=q.ordinal*7+mood
    outer=(p.weathered,p.slate,p.armour)[mood]
    trim=(p.steel,p.graphite,p.bronze)[mood]
    palette=(p.warm,p.arc,p.rose)
    signal=palette[mood]
    ground=z0<1.45
    field=min(height,3.24) if ground else 0.
    p.box(0,-.012,height*.5,w,.038,height,p.graphite)
    p.solid(0.,-.092,height*.5,w,.181,height)
    def breakline(z,base):
        p.box(0,-.072,z,w,.154,.182,trim)
        p.box(0,-.143,z-.031,w,.068,.039,p.tire)
        if not base:p.box(.01*w,-.155,z+.058,w*.941,.031,.025,p.bronze)
    if field:
        bottom=.297
        end=field-.22
        span=end-bottom
        p.box(0,-.073,bottom*.5,w,.139,bottom,CONCRETE)
        breakline(.238,True)
        n=max(1,round(w/2.53))
        step=w/n
        for i in range(n):
            x=(i-(n-1)*.5)*step
            f=p.moved(x,0.,(bottom+end)*.5)
            slot=(i+seed)%6
            size=step-.126
            if slot==2:
                riser(f,size,span-.021,trim,signal)
            elif slot in (1,3):
                slats(f,size,span-.02,outer,signal,slot==1)
            else:
                cassette(f,size,span-.03,outer if slot else p.armour,signal,i)
            if i:f.box(-step*.5,-.087,0.,.098,.18,span+.028,p.graphite)
        breakline(field-.145,False)
        if w>2.31:
            p.box(0.,-.123,field-.02,w-.071,.222,.098,p.graphite)
            for k in range(n):
                if (k+seed)%3:continue
                lamp=p.moved((k-(n-1)*.5)*step,-.184,field-.116)
                lamp.box(0,0,0,step*.62,.124,.146,p.tire)
                lamp.box(0,-.059,-.021,step*.555,.027,.062,signal)
        gap=height-field
        if gap<=.646:return
    else:
        gap=height
    levels=max(1,round(gap/3.26))
    lift=gap/levels
    cols=max(1,round(w/3.15))
    pitch=w/cols
    for j in range(levels):
        middle=field+(j+.5)*lift
        for i in range(cols):
            a=p.moved((i-(cols-1)*.5)*pitch,0.,middle)
            if lift>1.5 and (i+seed)%5!=1:
                venetian(a,pitch-.106,lift-.449,i+j,mood)
            else:
                slats(a,pitch-.109,lift-.321,outer,signal,False)
            if i:a.box(-pitch*.5,-.112,0.,.093,.193,lift,trim)
        breakline(field+(j+1)*lift-.102,False)
        if lift>1.65:
            z=field+j*lift+.134
            p.box(0.,-.177,z,w,.351,.245,p.graphite)
            p.box(0.,-.336,z+.043,w,.063,.066,trim)
            for k in range(cols):
                hook=p.moved((k-(cols-1)*.5)*pitch,-.354,z)
                hook.box(0,0,0,.168,.126,.273,p.tire)
                hook.box(0,-.056,0.,.069,.047,.092,p.orange)


def build(m,key,mood):
    for q in planes(key):face(m,q,mood)

