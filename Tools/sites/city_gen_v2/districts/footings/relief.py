"""Flared jambs, fluted air intakes and serviced metalwork on inclined walls.

Each drawing is in metres with X along the wall, Y up its face and Z out.
All structural profiles return to the host itself. The lamps are emissive
diffusers under real hoods, with no additional point or shadow lights.
"""
from __future__ import annotations

import math

from Tools.sites.city_gen_v2.urban_blocks.fabrication import GRATE
from . import lower


def rib(q, stations, finish, back=-.006, solid=False):
    """Bevelled channel swept up the wall. Every station has its own reveal."""
    rows = []
    for h,x,w,d in stations:
        r = w*.5
        e = min(.051,r*.44,(d-back)*.33)
        rows.append([(x+u,h,z) for u,z in ((-r,back),(-r,d-e),(-r+e,d),
                                           (r-e,d),(r,d-e),(r,back))])
    q.loft(rows,finish,solid)


def cassette(q,w,h,main,signal,index):
    """Weather-sealed inspection cover seated between two capture rails."""
    q.plate(w,h,.072,q.graphite,cut=.087,n=1)
    q.moved(z=.068).plate(w-.079,h-.088,.039,main,cut=.065,n=1)
    x = (.27 if index%2 else -.27)*w
    q.box(x,-.025,.121,.153,h*.67,.054,q.tire,cut=.031)
    q.box(x,.14*h,.151,.068,h*.17,.016,signal)
    for i in (-1,1):
        q.box(-x,.315*h*i,.118,w*.18,.083,.036,q.steel)
        q.box(-x,.315*h*i,.139,.082,.029,.015,q.graphite)
    for i in range(3):
        q.box(x,-.104*h-i*.051,.149,.081,.018,.013,q.bronze)


def louvers(q,w,h,signal,dense=True):
    """A bent grille behind a load-bearing central spline."""
    q.box(0.,0.,.038,w,h,.082,q.tire,cut=min(.092,h*.16))
    q.box(0.,0.,.081,w-.088,h-.096,.032,GRATE)
    count = max(3, min(10, round(h/(.167 if dense else .27))))
    pitch = (h-.136)/count
    for i in range(count):
        p = q.moved(y=(i-(count-1)*.5)*pitch,z=.115).pitched(-29.)
        p.box(0.,0.,0.,w-.125,.054,.087,q.slate)
    for side in (-1,1):
        x = (w*.5-.08)*side
        q.box(x,0.,.108,.079,h-.087,.112,q.graphite)
        q.box(x,.207*h,.164,.043,.26*h,.017,signal)
    if w>2.29:
        q.box(0.,0.,.121,.129,h-.017,.106,q.graphite)
        q.box(0.,0.,.174,.061,.43*h,.016,q.bronze)


def grate(p,w,h,metal,signal,phase):
    """Shallow kick plates and removable equipment screens within arm's reach."""
    q = p.moved(y=.5*h)
    q.box(0.,0.,.019,w,h,.05,p.graphite,cut=.059)
    q.solid(0.,0.,.081,w-.016,h-.016,.174,cut=.06)
    if w<1.7 or phase%3==1:
        louvers(q,w-.098,h-.099,signal)
        return
    # A tall panel has a removable foot grille, separate from the hatch.
    low = min(.76,h*.32) if h>1.98 else 0.
    rise = h-low-.17
    top = q.moved(y=low*.5)
    if low:
        louvers(q.moved(y=(low-h)*.5+.052),w-.136,low-.084,signal)
    dh = w*.56
    cassette(top.moved(-w*.175),dh,rise,metal,signal,phase)
    louvers(top.moved(w*.288),w*.322,rise,p.steel,False)
    q.box(0.,h*.5-.037,.061,w-.129,.061,.137,p.bronze)


def condenser(p,w,h,metal,signal,phase):
    """Overhead air return with an overhanging, illuminated rain hood."""
    q = p.moved(y=h*.5)
    q.box(0.,0.,.047,w,h,.102,p.graphite,cut=.097)
    q.solid(0.,0.,.104,w-.025,h-.04,.218,cut=.09)
    inner = h-.23
    n = max(2,round(w/1.09))
    pitch = (w-.18)/n
    for j in range(n):
        x = (j-(n-1)*.5)*pitch
        r = q.moved(x,-.025,.064)
        r.box(0.,0.,.051,pitch-.032,inner,.104,p.tire,cut=.049)
        if (j+phase)%4==0:
            cassette(r.moved(z=.078),pitch-.084,inner-.076,metal,signal,j)
        else:
            r.box(0.,0.,.104,pitch-.097,inner-.076,.026,GRATE)
            # Deep inclined fins cast independent shadows.
            for k in range(5):
                a = (k-2)*(pitch-.125)/5.
                r.moved(a,0.,.158).elevation().moved(yaw=24.).box(
                    0.,0.,0.,.056,.138,inner-.183,p.slate)
        if j:
            r.box(-pitch*.5,0.,.149,.049,inner+.04,.207,p.bronze)
    top = p.moved(y=h-.098)
    top.box(0.,0.,.153,w-.026,.166,.317,metal,cut=.037)
    top.box(0.,-.052,.316,w-.202,.072,.091,p.graphite,cut=.019)
    top.box(0.,-.061,.358,w*.62,.032,.025,signal)
    p.box(0.,.048,.092,w-.159,.079,.19,p.slate)
    for side in (-1,1):
        q.box((w*.5-.047)*side,0.,.121,.086,h-.18,.26,p.graphite)


def shoe(p,w,h,metal,signal,phase):
    """Kerb-height armored kick rail with a returned lower edge."""
    q = p.moved(y=h*.5)
    q.plate(w,h,.049,p.tire,cut=.111)
    q.solid(0.,0.,.067,w-.036,h-.048,.143,cut=.119)
    n = max(2,round(w/1.03))
    step = (w-.166)/n
    for i in range(n):
        a = q.moved(x=(i-(n-1)*.5)*step,z=.045)
        a.plate(step-.024,h-.139,.071,metal if i%3 else p.armour,cut=.079,n=1)
        a.box(0.,-.14*h,.078,step*.76,.06,.026,p.graphite,cut=.022)
        for side in (-1,1):
            a.drum(side*step*.33,.24*h,.077,.034,.034,.022,p.tire,8)
    q.box(0.,-.299*h,.093,w-.064,.123,.131,p.graphite,cut=.045)
    q.box(0.,-.285*h,.15,w-.206,.038,.031,p.bronze)
    for side in (-1,1):
        a = q.moved(x=side*(w*.5-.231))
        a.box(0.,.081,.091,.269,h-.224,.158,p.tire,cut=.045)
        a.box(0.,.193,.159,.134,h*.216,.026,p.bronze)


def manifold(p,w,h,metal,signal,phase):
    """Paired pressure headers. Sweep their intake lines into the end blocks."""
    q = p.moved(y=h*.5,side=-1 if phase%2 else 1)
    q.plate(w,h,.061,p.graphite,cut=.126,n=2)
    q.solid(0.,0.,.115,w-.099,h-.069,.24,cut=.096)
    cassette(q.moved(x=-.34*w,z=.055),w*.261,h-.14,metal,signal,phase)
    q.box(.407*w,0.,.125,w*.146,h*.84,.257,p.tire,cut=.093)
    q.box(.408*w,-h*.22,.257,w*.116,.049,.045,signal)
    q.box(.408*w,h*.126,.257,w*.116,.247,.041,p.slate,cut=.025)
    for i in range(3):
        v = (i-1)*.142
        x = w*(.082-.04*i)
        q.cable([(-.217*w,v-.087,.109),(-.178*w,v-.087,.198),
                 (x-.34,v-.087,.198),(x-.25,v-.064,.198),
                 (x-.051,v+.093,.198),(x+.01,v+.114,.198),
                 (.309*w,v+.114,.198),(.361*w,v+.114,.137)],
                 .095,p.bronze if i==1 else p.steel,n=7)
        for t in (-.153,.282):
            y = v+(.114 if t>0 else -.087)
            q.beam((t*w-.038,y,.198),(t*w+.038,y,.198),.132,p.tire,n=8)
    for x in (-.122*w,.244*w):
        q.box(x,0.,.144,.087,h-.137,.273,p.graphite,cut=.022)
        q.box(x,0.,.28,.039,h*.44,.027,p.bronze)
    p.box(0.,h-.061,.094,w-.248,.083,.201,p.slate)


def canopy(p,w,h,metal,signal,phase):
    """A shaded intake above a bronze lip, with independent end struts."""
    q = p.moved(y=.5*h)
    q.box(0.,0.,.051,w,h,.114,p.graphite,cut=.046)
    q.solid(0.,0.,.12,w-.025,h-.073,.253,cut=.069)
    louvers(q.moved(y=-.065,z=.094),w-.378,h-.284,p.steel)
    p.box(0.,h-.148,.153,w,.256,.318,metal,cut=.058)
    p.box(0.,h-.099,.311,w-.192,.093,.095,p.bronze,cut=.043)
    p.box(0.,h-.231,.317,w-.406,.075,.057,p.tire)
    for side in (-1,1):
        p.box(side*w*.29,h-.238,.344,w*.27,.033,.021,signal)
        q.box(side*(.5*w-.148),-.051,.116,.174,h-.129,.239,p.graphite)
        q.box(side*(.5*w-.148),.143,.225,.112,h*.34,.08,p.bronze)


def blade(p,w,h,metal,signal,phase):
    """A stepped cradle supporting high, staggered condenser fins."""
    q = p.moved(y=.5*h)
    q.plate(w,h,.074,p.graphite,cut=.135)
    q.solid(0.,0.,.115,w-.08,h-.11,.241,cut=.134)
    a = .18*h
    p.box(0.,a*.5+.078,.068,w-.133,a,.102,GRATE)
    n = max(3,round(w/.44))
    step = (w-.154)/n
    for i in range(n):
        t = (i+.5-n*.5)/n
        x = (w-.154)*t
        lo = a+.09+h*.142*abs(t)
        hi = h*(.94-.193*abs(t))
        r = p.moved(x)
        rib(r,[(lo,0.,step*.52,.166),(lo+.307,0.,step*.65,.313),
               (hi-.135,0.,step*.65,.336),(hi,0.,step*.54,.227)],metal,.044)
        if i%3==phase%3:
            r.box(0.,(hi+lo)*.5,.325,.052,(hi-lo)*.62,.045,signal)
    for side in (-1,1):
        q.box(side*(.5*w-.069),0.,.106,.106,h-.22,.219,p.bronze)
    p.box(0.,.081,.096,w-.136,.143,.207,p.slate)
    p.box(0.,h-.118,.132,w-.087,.196,.277,p.tire,cut=.055)
    p.box(0.,h-.144,.27,w*.65,.043,.016,signal)


def shoulder(p,w,h,metal,signal):
    """Splayed twin structural profiles with an inset bronze expansion joint."""
    # The lower bearing is narrower than the cornice. The rolling change
    # of section follows the vertical load down into a replaceable shoe.
    profile = [(.006,.058,.106,.166),(.09,.048,.091,.21),
               (.225,.044,.067,.227),(.59,.044,.068,.346),
               (.715,.062,.081,.462),(.802,.105,.113,.568),
               (.874,.176,.145,.626),(.922,.254,.152,.654),
               (.956,.272,.144,.524)]
    stations = [(h*y,w*x,w*u,d) for y,x,u,d in profile]
    rib(p,stations,p.slate,solid=True)
    rib(p,[(y,x,u*.63,d+.038) for y,x,u,d in stations],metal,.043)
    rib(p,[(y,x,u*.18,d+.054) for y,x,u,d in stations[1:-1]],p.bronze,.092)
    a,b = stations[2:4]
    p.beam((a[1],a[0],a[3]+.063),(b[1],b[0],b[3]+.063),.034,signal,.024)
    p.box(w*.055,.101*h,.098,w*.103,.259,.21,p.tire,cut=.058)
    p.box(w*.055,.101*h,.213,w*.079,.086,.044,p.bronze)


def crown(q,w,h,metal,signal,phase):
    """Stepped crown with tactile edge trim and recessed maintenance lights."""
    q.box(0.,.966*h,.098,w,.062*h,.207,q.graphite,cut=.123)
    q.box(0.,.968*h,.26,w-.194,.038*h,.233,metal,cut=.069)
    q.box(0.,.957*h,.385,w-.267,.017*h,.035,q.bronze)
    q.box(0.,.941*h,.159,w*.46,.104,.215,q.tire,cut=.032)
    q.box(0.,.939*h,.268,w*.349,.038,.016,signal)
    if phase%2:
        # Three graduated keystones at the centre of the lintel.
        for i in (-1,0,1):
            x = i*.214
            t = .174 if i else .285
            q.box(x,.962*h,.397,.161,t,.105,q.graphite,cut=.033)
            q.box(x,.962*h,.449,.065,t*.83,.021,q.bronze)


def pier(p,w,h,metal,signal,phase):
    """Deep arch over a low intake. Leave original concrete visible between ribs."""
    for side in (-1,1):
        shoulder(p.moved(-.5*side*w,side=side),w,h,metal,signal)
    crown(p,w,h,metal,signal,phase)
    p.box(0.,.088,.064,w-.064,.176,.142,p.graphite,cut=.038)
    p.box(0.,.046,.126,w-.168,.039,.063,p.bronze)
    foot = min(1.9,.198*h)
    grate(p.moved(y=.09),w*.696,foot,p.armour,signal,phase)
    # Cavity behind the architectural fins. A stepped lower sill returns
    # to the concrete between each pair of main buttresses.
    bottom = foot+.394
    top = .765*h
    height = top-bottom
    half = w*.319
    p.box(0.,bottom-.126,.068,half*2+.21,.221,.155,p.graphite,cut=.068)
    p.box(0.,bottom-.151,.154,half*2-.084,.036,.026,p.bronze)
    if phase%3==0:
        blade(p.moved(y=bottom),half*1.48,height,p.slate,signal,phase)
    elif phase%3==1 and half>1.8 and height>3.75:
        # Staggered heat returns between the heavy upper braces.
        for side in (-1.,1.):
            x = side*half*.75
            p.box(x,bottom+1.97,.071,.119,4.07,.158,p.graphite)
        condenser(p.moved(y=bottom),half*1.84,1.35,metal,signal,phase)
        manifold(p.moved(y=bottom+1.454),half*1.84,1.103,metal,signal,phase)
        canopy(p.moved(y=bottom+2.684),half*1.59,min(1.69,height-2.73),p.slate,signal,phase)
    else:
        # A folded, bronze-edged radiator rising towards the main rib.
        p.box(0.,bottom+.33,.054,half*1.59,.167,.13,p.bronze,cut=.054)
        p.box(0.,top-.34*height,.066,half*1.42,.128,.142,p.slate)
        for j in (-2,-1,0,1,2):
            x = j*.317*half
            cap = top-.22*abs(j)*height*.47
            lo = bottom+height*.029*abs(j)
            width = half*(.169 if j else .255)
            t = p.moved(x)
            rib(t,[(lo-.075,0.,width,.147),(lo+.142,0.,width,.237),
                   (cap-.211,0.,width,.284),(cap,0.,width*.69,.036)],p.graphite,solid=True)
            t.box(0.,.5*(cap+lo),.197,width*.52,(cap-lo)*.78,.206,metal)
            if not j:
                t.box(0.,.5*(cap+lo),.301,.086,(cap-lo)*.62,.082,p.bronze)
                t.box(0.,.5*(cap+lo),.343,.031,(cap-lo)*.54,.014,signal)


def build(m,bay,tower=True,style=0):
    """Use the real facet's upward axis and slope, including its inward lean."""
    ux,uy,_ = bay.plane.rotation[0]
    angle = math.degrees(math.atan2(uy,ux))
    slope = -math.degrees(math.asin(bay.plane.normal[2]))
    x,y,z = bay.plane.host([bay.mid,bay.sill,0.])
    p = m.moved(x,y,z,angle).pitched(slope).elevation()
    if bay.style in lower.STYLES:
        from . import screens
        return screens.build(p,bay)
    steel = (m.armour,m.slate,m.hull)[style%3] if tower else m.slate
    light = (m.warm,m.arc,m.jade)[style%3] if tower else m.honey
    action = dict(pier=pier,blade=blade,condenser=condenser,grate=grate,shoe=shoe)[bay.style]
    if bay.style=='condenser':
        if bay.span>4. and bay.sill<4. and bay.rise<1.6:
            action = manifold
        elif bay.sill>8.:
            action = canopy
    action(p,bay.span,bay.rise,steel,light,bay.phase+style)
