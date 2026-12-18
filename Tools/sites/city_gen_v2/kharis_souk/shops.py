"""Woven insulation, coin drawers, slow fans and tools around usable fittings."""
from __future__ import annotations

from math import pi
from random import Random

import numpy as np

from ..kharis_windworks.arcade import keycap, impeller
from ..kharis_windworks.canopy import cloth
from .make import Module, solid, point, dye, collar
from .goods import vessel, dial
from .shade import lamp


def kilim(p, width, height, tint, hanging=False):
    """Lengthwise bands and offset geometric weft on a sagging cloth."""
    rng=Random(tint.seed)
    def surface(x,y,d):
        a=2.*np.asarray(x)/width
        b=2.*np.asarray(y)/height
        wave=np.sin(2.*pi*a+.26*b)*np.cos(3.*pi*b+.417*a)
        if hanging:
            return point(x+.016*np.sin(2.*pi*b)*(1.-a*a),
                         y-.041*(1.-a*a),
                         d+.028*wave+.041*np.cos(a*3.14)*(1.-b))
        return point(x,y,d+.002*wave)
    def panel(x0,x1,y0,y1,d,coat,u=4,v=4):
        q = surface(np.linspace(x0,x1,u)[None,:],np.linspace(y0,y1,v)[:,None],d)
        cloth(p,q,coat,.006)
    def diamond(x,y,rx,ry,d,col):
        p.lid(surface([x,x+rx,x,x-rx],[y-ry,y,y+ry,y],d),col)
    half=width*.5
    h=height*.5
    panel(-half,half,-h,h,0.,tint.sail,17,17)
    for sign in (-1.,1.):
        for offset,width0,mat in ((.061,.067,"reed"),(.124,.021,tint.piping),(.193,.068,tint.band)):
            u=sign*(half-offset)
            panel(u-width0*.5,u+width0*.5,-h,h,.006,mat,2,21)
            v=sign*(h-offset)
            panel(-half+.249,half-.249,v-width0*.5,v+width0*.5,.006,mat,15,2)
        for i in np.linspace(-half+.013,half-.013,29):
            j=rng.uniform(.047,.119)
            p.rod(surface(i,h*sign,.001),surface(i+rng.uniform(-.016,.014),sign*(h+j),.001),
                  .008,"reed",5)
    for y in np.linspace(-h+.416,h-.416,5):
        for sign in (-1,1):
            diamond(sign*(half-.309),y,.063,.136,.039 if hanging else .009,tint.piping)
    for i,y in enumerate(np.linspace(-h+.641,h-.641,3)):
        # Wireframe lozenges follow the same cloth surface. Thin cords
        # stand proud of the angular, hand-dyed centre.
        for size,col in ((.882,"reed"),(.633,tint.enamel),(.469,"linen")):
            xs=np.array([0.,half-.409,0.,-half+.409,0.])*size
            ys=y+np.array([-.384,0.,.384,0.,-.384])*size
            points=[]
            for j in range(4):
                points.extend(surface(np.linspace(xs[j],xs[j+1],6,endpoint=False),
                                      np.linspace(ys[j],ys[j+1],6,endpoint=False),.014))
            p.tube(points,.016,col,5,loop=True)
        diamond(0.,y,.072,.092,.027 if hanging else .015,"reed")


def drawers(p,n,coat):
    """Banks of individual, skewed weighing drawers with finger loops."""
    for i in range(n):
        x=(i-(n-1)*.5)*.348
        q=p.place((x,0.,0.),yaw=.58*np.sin(82*i))
        q.tile((0.,0.,0.),(.338,.069,.211),"timber",.023,.005,1)
        q.tile((0.,.035,.045),(.142,.021,.063),"bronze",.012,.003,1)
        q.tile((0.,.045,.045),(.094,.011,.037),coat if i%3 else "slip",.006)
        q.tube([(-.064,.034,-.017),(-.057,.064,-.036),
                (.057,.064,-.036),(.064,.034,-.017)],.011,"brass",6)


def wall(a):
    """Overlapping old outer faces are backed up by the exchanger wall.
    Nothing extends into the dwelling on the other side of the party wall.
    """
    m=Module("bins",(a.width-.611,-4.,0.),90.)
    p,c=m.visual,m.walk
    tint=dye(a.seed)
    solid(p,-3.79,3.804,-.232,.027,-.19,3.336,"lime")
    solid(c,-3.79,3.804,-.181,.031,-.069,3.298)
    for i,x in enumerate(np.linspace(-3.746,3.746,8)):
        solid(p,x-.058,x+.058,-.118,.142,.0,3.107,"timber",.013)
        for z in (.179,1.821,2.543):
            p.tile((x,.071,z),(.19,.195,.104),"bronze",.017)
        if i<7:
            f = p.place((x+.529,.096,.0))
            for j in range(7):
                f.place((0.,.0,2.156+j*.096),roll=28.).tile(
                    (0.,0.,0.),(.977,.14,.067),"cedar" if j%3 else "bronze",.011,.002,1)
            for j in range(3):
                u=(j-1)*.296
                f.tile((u,0.,1.082),(.255,.116,1.467),
                       "clay" if j%2==i%2 else "sand",.092,.019,2)
    p.tile((0.,.126,1.983),(7.5,.252,.165),"timber",.029)
    # Capped header has strips of copper at a different interval than the
    # sleepers on the wall. A zinc jacket wraps over the top of each drum.
    for z in (2.904,3.057):
        p.rod((-3.82,.062,z),(3.82,.062,z),.057,"bronze")
        for i in range(5):
            collar(p,(1.743*(i-2),.062,z),(1.743*(i-2)+.15,.062,z),.081,"brass")
    return m


def regulator(a):
    # Existing north door terminates against the outer stair. The inner
    # screen is a machine rather than a second, misleading door.
    m=Module("bellows",(a.width-6.,0.,0.),180.)
    p,c=m.visual,m.walk
    tint=dye(a.seed)
    solid(c,-1.16,1.14,.139,.604,-.175,2.679)
    p.tile((0.,.298,1.279),(2.378,.461,2.837),"timber",.179,.034)
    p.tile((0.,.528,1.311),(2.113,.116,2.498),"bronze",.167,.018)
    p.tile((0.,.578,1.3),(1.907,.057,2.361),"iron",.096,.021)
    impeller(p.front(-.232,.622,1.777),.568,.061,11,"brass")
    for i in range(6):
        q=p.place((.683,.618,1.239+i*.186))
        q.tile((0.,0.,0.),(.327,.096,.154),"clay",.021)
        for j in (-1,1):
            q.tile((j*.047,.047,0.),(.043,.041,.089),"brass",.009)
    for sign in (-1,1):
        for j in range(2):
            x=sign*(1.118+.134*j)
            z=2.577+.13*j
            p.tube([(x,.359,.159),(x,.41,.413),(x,.41,z-.272),
                    (x+sign*.12,.416,z),(x+sign*.327,.41,z),
                    (x+sign*.508,.198,z)],.036,"brass",8)
            for h in (.451,1.839):
                collar(p,(x,.41,h),(x,.41,h+.139),.071,"clay")
    for i in range(6):
        p.place((0.,.646,.278+.119*i),roll=24.).tile(
            (0.,0.,0.),(1.683,.16,.074),"timber",.02)
    for x in (-.777,-.394,-.132,.449,.689):
        p.tile((x,.652,1.084),(.187,.072,.129),tint.enamel,.022)
        keycap(p.front(),x,1.084,.701,.028)
    return m


def passage(a):
    m=Module("vault",(3.3,-5.2,.0))
    p,c=m.bench()
    tint=dye(a.seed)
    q=p.place((.257,-5.477,a.upper+1.521),yaw=270.)
    face=q.front()
    face.disc((0.,0.,.038),.861,.087,"timber",33)
    face.disc((0.,0.,.085),.807,.023,"iron",33)
    # An openwork solar calendar on the upper landing. Changing angle of
    # sunlight through the baffle makes the outer needles catch in turn.
    for j in range(23):
        u=face.place(yaw=360.*j/23.)
        u.polygon([(-.069,.511),(.0,.437),(.062,.511),(.031,.738),(-.029,.771)],
                  .079,.124,"clay" if j%5 else "brass",chamfer=.148)
        if j%3:
            u.tile((0.,.599,.122),(.024,.146,.018),"slip",.007,.002,1)
    face.disc((0.,0.,.113),.391,.051,"bronze",21)
    face.disc((0.,0.,.145),.319,.033,"slip",21)
    face.disc((.116,.034,.169),.252,.027,"clay",21)
    p.rod((4.725,-6.725,2.663),(4.725,-6.725,3.142),.011,"iron",6)
    lamp(p,(4.725,-6.725,2.546),.888)
    # Gear access beneath the flight. The triangular stringer is backed
    # with a close fitting wall and repaired timber cassette.
    for flip in (False,True):
        q=p.place((0.,-4.425 if not flip else -5.996,0.),yaw=180. if flip else 0.,mirror=flip)
        # The mount is deliberately just behind the stair side rail.
        for i in range(4):
            x0=3.282
            z=.226+.227*i
            n=7-i
            end=x0+n*.348
            drawers(q.place(((x0+end)*.5,-.12,z)),n,tint.enamel)
        q.tile((4.46,-.139,.061),(2.529,.182,.133),"cedar",.022)
        q.tile((3.913,-.086,1.371),(1.27,.113,.507),"iron",.06)
        for j in range(8):
            q.tile((3.435+.137*j,-.034,1.371),(.051,.115,.394),"bronze",.016)
    k=p.place((3.096,-5.212,1.016),yaw=90.)
    k.tile((0.,-.016,0.),(1.142,.172,1.838),"timber",.047)
    for j in range(6):
        k.tile(((j-2.5)*.16,.076,0.),(.102,.092,1.791),"cedar",.017)
    dial(k.front(0.,.132,.273),.368,tint,25.)
    for sign in (-1,1):
        k.tile((.419*sign,.153,-.543),(.081,.057,.512),"bronze",.02)
    solid(c,2.962,3.231,-5.781,-4.631,0.,1.938)
    # A run of hanging weft panels protects the passage below the loft.
    for i in range(3):
        x=1.395+1.602*i
        q=p.place((x,-7.566,1.336))
        kilim(q.front(),1.378,2.255,dye(a.seed+i),True)
        q.rod((-.758,-.064,1.147),(.758,-.064,1.147),.029,"bronze")
        for sign in (-1,1):
            q.rod((.67*sign,-.071,1.147),(.67*sign,-.249,1.289),.024,"brass")
    return m


def decor(a):
    m=Module("linen",(5.,-2.,0.))
    p,c=m.bench()
    tint=dye(a.seed,True)
    # The low table and its four working cushion places are streamed props.
    # Anchor the mat and the pendant to their surveyed centre.
    x=a.width-2.896
    kilim(p.place((x,-2.374,.007),yaw=90.),3.129,3.503,tint)
    p.rod((x,-2.374,2.414),(x,-2.374,3.446),.013,"iron",7)
    lamp(p,(x,-2.374,2.251),.92)
    # A turned hanging beam above the real exchange counter.
    p.brace((1.271,-2.479,2.602),(5.917,-2.479,2.602),.146,.152,"timber",bevel=.012)
    for x in (1.359,2.728,4.417,5.803):
        p.rod((x,-2.479,2.611),(x,-2.479,3.424),.027,"bronze")
        p.tile((x,-2.479,2.599),(.083,.187,.189),"brass",.018)
    for x in (1.788,3.198,4.517):
        p.rod((x,-2.479,2.631),(x,-2.479,2.317),.013,"iron",6)
        lamp(p,(x,-2.479,2.168),.748)
    solid(c,1.277,5.926,-2.554,-2.407,2.531,2.697)
    # Header rails and two independent diagonal hangers carry the open
    # edge of the heavy gallery. Braces ground both ends into solid wall.
    for x in (3.561,7.383):
        p.rod((x,-6.317,a.upper-.122),(x,-6.317,a.upper+3.751),.046,"bronze")
        p.tile((x,-6.317,a.upper-.162),(.174,.169,.212),"timber",.027)
        collar(p,(x,-6.317,a.upper+.992),(x,-6.317,a.upper+1.232),.091,"brass")
    solid(p,.14,7.824,-6.369,-6.227,a.upper+3.454,a.upper+3.609,"timber",.014)
    return m
