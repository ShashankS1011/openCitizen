"""Upper floors, sea galleries and clock lantern for the two quay markets."""
from __future__ import annotations

import math
from random import Random

if __package__:
    from .waterfront_mesh import Model, oval, rect
    from .skyline import cupola, stack
    from .wayfinding import lettering
else:
    from waterfront_mesh import Model, oval, rect
    from skyline import cupola, stack
    from wayfinding import lettering


# True roof plates in the walk-in library. Bounds include signs, vent stacks
# and aerials. Building on the bounding box leaves suspended roof gardens.
ROOF = {
    "BAKERY":8., "BAZAAR":8.9, "LOBBY":12.4, "EXCHANGE":8.,
    "CANTINA":8.4, "HOTEL":10., "ARCHIVE":11., "GUILD":8.,
    "CUSTOMS":8.7, "MARKET":5.2, "REPAIR":7.3, "DINER":5.2,
    "CLINIC":5.2, "LOUNGE":10., "SUITES":9., "PRECINCT":9.,
}
SUITES = {"LOBBY":2,"HOTEL":5,"SUITES":4,"MARKET":2,"LOUNGE":3,"GUILD":2}
HOTEL_NAMES = {"LOBBY":"MARINER", "HOTEL":"HOTEL AZUR", "SUITES":"PARK SUITES",
               "MARKET":"GALLERIA", "LOUNGE":"BLUE ROOM", "GUILD":"TRADE GUILD"}
MARQUEES = {
    "BAKERY":"CAFE", "BAZAAR":"CROWN BAZAAR", "LOBBY":"MARINER", "EXCHANGE":"EXCHANGE",
    "CUSTOMS":"CUSTOMS", "MARKET":"GALLERIA", "REPAIR":"SHIPWRIGHTS", "DINER":"BAY DINER",
}


def _word(m,x,y,z,text,width,height,material):
    lettering(m.mesh,lambda u,v:m.pt(x+(-u if m.flip else u),y,z+v),text,width,height,material)


def _garden(m,x,y,z,width,seed,depth=.78):
    """Brass-edged troughs, low evergreen foliage and trailing leaves."""
    m.box(x,y,z+.21,width,depth,.43,m.slate,True,.114)
    m.box(x,y,z+.447,width+.11,depth+.09,.081,m.gold,cut=.144)
    m.box(x,y,z+.493,width-.095,depth-.08,.039,m.soil)
    count = max(1,round(width/.56))
    rng = Random(seed)
    for i in range(count):
        a = x+(i+.5-count/2.)*width/count
        b = y+rng.uniform(-.16,.11)
        h = rng.uniform(.24,.48)
        m.loft([oval(a,b,z+.48+dz*h,rx,ry,7,phase=.26*r) for r,(dz,rx,ry) in
                enumerate(((-.13,.21,.26),(.7,.39,.37),(1.,.21,.17)))],m.olive if i%3==0 else m.green)
        for j in range(4):
            u = a+rng.uniform(-.31,.31)
            c = b-.19
            d = z+.42+h*rng.uniform(.52,1.24)
            v = c-rng.uniform(.22,.48)
            e = d-rng.uniform(.21,.74)
            mat = m.green if j else m.olive
            m.face(((u-.13,c,d),(u,v,e),(u+.13,c,d)),mat)
            m.face(((u+.13,c,d),(u,v,e),(u,c+.12,d+.073)),mat)
            m.face(((u-.13,c,d),(u,c+.12,d+.073),(u,v,e)),mat)


def _gallery(m,shop,roof):
    """A raised public-facing balcony above the clear seafront walk."""
    x = shop["center"][0]
    outer = shop["rear"]
    w = shop["width"]-.68
    n = round(w/4.4)
    front = min(outer-.96,-7.28)
    center = .5*(outer+front)
    depth = outer-front+.41
    # The narrowest passage is behind the bazaar, between the stone
    # parapet at -8.64 and the outermost post at -6.16.
    h = 4.04
    m.box(x,center,h,w+.36,depth,.35,m.ivory,True,.29,2)
    m.box(x,front-.21,h-.047,w+.37,.236,.186,m.slate)
    m.box(x,front-.342,h-.062,w+.17,.053,.061,m.amber)
    m.box(x,front-.03,h+.857,w,.166,.112,m.gold,True)
    m.box(x,front-.03,h+.465,w,.141,.055,m.titanium)
    for i in range(n+1):
        u = x+(i/n-.5)*(w-.26)
        y = outer-.27
        m.box(u,y,1.94,.39,.42,3.88,m.ivory,True,.053)
        m.box(u,y,.384,.56,.55,.62,m.slate,True,.059)
        m.box(u,y,.703,.61,.61,.088,m.gold,cut=.063)
        m.box(u,y-.225,2.21,.102,.068,2.33,m.gold)
        m.box(u,y-.265,2.27,.057,.026,1.74,m.amber)
        m.box(u,y,3.76,.74,.71,.31,m.gold,cut=.055)
        m.beam((u,y-.11,2.64),(u,front+.17,h-.157),.169,m.steel,.265)
        m.box(u,front-.03,h+.58,.141,.221,.79,m.steel,True)
        # Vertical spines return the rhythm to the roofline without
        # replacing the existing upper windows.
        if roof>6.58:
            m.box(u,y,.5*(h+roof),.21,.49,roof-h,m.slate,True)
            m.box(u,y-.27,(h+roof)*.5,.131,.131,roof-h,m.gold)
        if i>=n:
            continue
        span = (w-.26)/n
        v = u+.5*span
        m.box(v,center,h-.202,span*.69,.31,.073,m.window)
        if shop["label"] not in ("BAZAAR","DINER"):
            # Stone bays on the blank service walls. Keep the hall arch
            # and the diner's existing sea view open to the water.
            near = outer-.126
            for k in range(1+int(roof>7.21)+int(roof>10.86)):
                z = (1.93,6.02,9.6)[k]
                width = min(span-.82,3.52)
                m.box(v,near,z,width,.22,1.96,m.slate,True,.078)
                m.box(v,near-.121,z,width-.21,.051,1.724,m.ink)
                m.box(v,near-.145,z+.75,width-.29,.037,.068,m.window)
                m.box(v,near-.22,z-.866,width+.22,.54,.173,m.ivory)
                for dx in (-.25,0.,.25):
                    m.box(v+dx*width,near-.159,z,.062,.051,1.66,m.gold)
                if k==0:
                    for j in range(4):
                        m.box(v,near-.187-j*.113,z+1.21-j*.083,width+.19,.132,.136,m.teal)
        if i%2==0:
            _garden(m,v,front+.26,h+.19,span-.88,i+round(x))
        elif roof>7.:
            # Concealed-reveal hatches and hinged bronze brises soleil.
            for j in range(5):
                m.box(v,outer-.46-j*.16,roof-.53-.105*j,span-.42,.21,.152,m.gold)
        for j in (1,2,3):
            m.box(u+span*j/4.,front-.03,h+.547,.062,.137,.646,m.slate)
    # A secondary lintel above the original delivery entrances.
    title = MARQUEES[shop["label"]]
    width = min(w*.76,1.09*len(title)+1.)
    m.box(x,front-.34,h+.49,width,.296,1.15,m.slate,True,.132)
    m.box(x,front-.34,h+1.077,width+.19,.37,.098,m.gold,cut=.136)
    _word(m,x,front-.51,h+.47,title,width-.48,.684,m.ivory)


def _colonnade(m,w,d,z,trim):
    for i in range(4):
        width,depth = (w,d) if i%2==0 else (d,w)
        q = m.moved(0.,0.,z,i*90.)
        y = -.5*depth
        n = round(width/4.66)
        for j in range(n+1):
            u = (j/n-.5)*(width-.94)
            q.box(u,y+.31,1.63,.37,.514,3.28,m.ivory,True,.083)
            q.box(u,y+.31,.43,.53,.68,.91,trim,True,.068)
            q.box(u,y+.31,3.05,.71,.67,.449,m.gold,True,.069)
            if j<n:
                q.box(u+(width-.94)/(2*n),y+.31,3.28,(width-.94)/n,.71,.45,trim,True)
        q.box(0.,y+.23,3.565,width,.93,.21,m.ivory,True)
        q.box(0.,y-.26,3.51,width,.071,.095,m.amber)
    m.box(0.,0.,z+1.64,w-2.92,d-3.04,3.37,m.ink,True,1.03,2)
    m.box(0.,0.,z+3.73,w+.43,d+.43,.27,m.slate,True,.441,2)


def _barrel(m,w,d,z,rise):
    for i in range(12):
        points = []
        for j in (i,i+1):
            a = math.pi*(j/12.-.5)
            points.append((w*.5*math.sin(a),z+rise*math.cos(a)))
        (a,h),(b,k) = points
        m.face(((a,-d*.5,h),(b,-d*.5,k),(b,d*.5,k),(a,d*.5,h)),m.ink,True)
        m.face(((a,-d*.5,h),(0.,-d*.5,z),(b,-d*.5,k)),m.ink,True)
        m.face(((a,d*.5,h),(b,d*.5,k),(0.,d*.5,z)),m.ink,True)
        m.beam((a,-d*.5,h),(a,d*.5,h),.131,m.gold)
        for j in range(7):
            y = (j/6.-.5)*d
            m.beam((a,y,h),(b,y,k),.218,m.ivory)
    for sign in (-1.,1.):
        m.box(sign*w*.5,0.,z+.16,.43,d+.26,.592,m.gold)


def _suite_floors(m,label,w,d,z,seed):
    floors = SUITES[label]
    style = "capsule" if label in ("HOTEL","MARKET","LOUNGE") else "cut"
    tint = m.teal if label in ("LOBBY","GUILD","MARKET") else m.ivory
    side = m.titanium if label=="SUITES" else m.gold
    width,depth = w-1.41,d-1.41
    def shape(t):
        taper = 2.51*t if floors>2 else .67*t
        return (0.,0.,width-taper,depth-taper,2.45)
    top = stack(m,z,floors,shape,style,tint,side,seed,height=3.65,ledge=.38,period=3,fins=2)
    for k in range(floors):
        cx,cy,u,v,r = shape(k/floors)
        for sign in (-1.,1.):
            balcony = m.moved(0.,sign*(v*.5+.22),z+k*3.65,180. if sign>0. else 0.)
            balcony.box(0.,0.,.078,u*.67,1.45,.211,m.ivory,True,.419,3)
            balcony.box(0.,-.677,1.08,u*.62,.086,.087,m.gold,True)
            for j in range(9):
                x = (j/8.-.5)*u*.62
                balcony.box(x,-.677,.612,.064,.081,.901,m.slate)
            if (k+int(sign))%2==0:
                _garden(balcony,-u*.16,-.263,.2,u*.26,seed+k,.61)
            balcony.box(0.,-.662,.094,u*.54,.172,.076,m.window)
    _,_,u,v,_ = shape(1.)
    m.box(0.,0.,top+.061,u+.34,v+.36,.389,m.ivory,True,2.25,3)
    m.box(0.,0.,top+.304,u+.53,v+.56,.13,m.gold,cut=2.32,segments=3)
    m.box(0.,0.,top+.914,u*.58,v*.59,1.32,m.slate,True,.85)
    if floors>=3:
        cupola(m,0.,.11,top+1.37,min(4.36,u*.27),min(3.57,v*.25),3.84,20)
    for sign in (-1.,1.):
        q = m.moved(0.,0.,top,180. if sign>0. else 0.)
        q.box(0.,-.5*v,1.17,u*.74,.43,1.56,m.slate,True,.16)
        q.box(0.,-.5*v,1.98,u*.77,.51,.14,m.gold,cut=.19)
        _word(q,0.,-.5*v-.253,1.21,HOTEL_NAMES[label],u*.68,.892,m.amber)


def _roof(m,shop,index):
    label = shop["label"]
    z = ROOF[label]+.116
    x,y = shop["center"]
    w = shop["width"]-1.02
    d = shop["depth"]-3.82
    # Center on the actual occupied room behind the entry awning.
    center = shop["rear"]+(.5*d+.48)*(1. if y<25. else -1.)
    q = m.moved(x,center,z)
    if y<25.:
        _gallery(m,shop,z)
    q.box(0.,0.,.105,w,d,.32,m.ivory,True,.451,2)
    q.box(0.,0.,.281,w+.19,d+.19,.133,m.gold,cut=.462,segments=2)
    if label in SUITES:
        _suite_floors(q,label,w,d,.34,index*79)
    elif label in ("EXCHANGE","CANTINA","ARCHIVE"):
        _colonnade(q,w-1.28,d-1.28,.32,m.slate if label!="ARCHIVE" else m.teal)
        if label!="CANTINA":
            cupola(q,0.,0.,4.13,w*.31,d*.36,5.5,20)
        else:
            _garden(q,0.,-d*.5+.81,4.2,w*.68,116)
            for sign in (-1.,1.):
                q.box(sign*w*.28,.22,4.49,3.42,3.54,.735,m.ink,True,.321)
    elif label in ("BAKERY","BAZAAR","DINER","CLINIC"):
        _barrel(q,w*.65,d-.82,.34,3.85 if label=="BAZAAR" else 2.77)
        for k in (-1.,1.):
            for j in range(4):
                q.box(k*w*.418,d*(j-1.5)*.218,.68,w*.118,d*.204,.62,m.ink,True,.131)
        if label=="CLINIC":
            for i in range(4):
                a = q.moved(0.,0.,0.,90.*i)
                v = (-.5*d if i%2==0 else -.5*w)
                a.box(0.,v,1.37,2.77,.283,2.62,m.teal,True,.112)
                a.box(0.,v-.159,1.37,1.73,.076,.526,m.ivory)
                a.box(0.,v-.159,1.37,.526,.077,1.73,m.ivory)
    else:
        q.box(0.,0.,1.42,w*.68,d*.67,2.23,m.slate,True,.89,2)
        q.box(0.,0.,2.61,w*.73,d*.72,.242,m.ivory,True,.942,2)
        for i in range(7):
            q.box(0.,-d*.34,.64+i*.262,w*.55,.27,.118,m.titanium)
        for sign in (-1.,1.):
            q.drum(sign*w*.17,.35,3.26,1.71,1.71,1.39,m.steel,16,True)
            for h in (2.82,3.47,3.95):
                q.ring(sign*w*.17,.35,h,1.76,1.76,.114,.143,m.orange,16)
        if label!="REPAIR":
            q.drum(0.,1.,6.08,.149,.149,6.92,m.pearl,10)
            for i in range(5):
                q.box(0.,1.,6.17+i*.63,4.46-.54*i,.215,.167,m.gold)
            q.drum(0.,1.,9.55,.215,.215,.43,m.beacon,10)


def _clock(m):
    """Walk-through lantern at the western end of the tide walk."""
    m.drum(0.,0.,.135,5.31,5.31,.15,m.chalk,28,True)
    m.ring(0.,0.,.217,5.22,5.22,.139,.019,m.gold,28)
    for i in range(8):
        a = math.tau*(i+.5)/8
        u,v = 4.43*math.cos(a),4.43*math.sin(a)
        m.drum(u,v,2.99,.33,.33,5.59,m.ivory,10,True)
        m.drum(u,v,.61,.49,.49,.87,m.gold,12,True)
        m.drum(u,v,5.26,.59,.59,.74,m.slate,12,True)
        m.drum(u,v,5.39,.627,.627,.15,m.amber,12)
    m.drum(0.,0.,5.94,5.62,5.62,.744,m.slate,28,True)
    m.ring(0.,0.,6.26,5.73,5.73,.49,.25,m.gold,28)
    m.box(0.,0.,9.11,7.43,7.43,5.62,m.ivory,True,.75,3)
    for i in range(4):
        q = m.moved(0.,0.,9.18,i*90.)
        def disk(r,d,y,mat):
            q.beam((0.,y,0.),(0.,y-d,0.),2*r,mat,n=36)
        disk(2.42,.18,-3.66,m.gold)
        disk(2.25,.152,-3.84,m.ink)
        for k in range(12):
            a = k*math.tau/12.
            q.beam((1.77*math.sin(a),-4.03,1.77*math.cos(a)),
                   (2.083*math.sin(a),-4.03,2.083*math.cos(a)),.128,m.window)
        for x,z in ((-.83,1.39),(1.46,.58)):
            q.beam((0.,-4.066,0.),(x,-4.066,z),.169,m.ivory)
        disk(.239,.21,-4.02,m.amber)
    m.drum(0.,0.,12.07,5.09,5.09,.69,m.gold,24,True)
    cupola(m,0.,0.,12.38,4.18,4.18,4.12)


def _cargo(m):
    """Eastern wind scoop and solar charger above a covered rest stop."""
    _colonnade(m,10.45,10.64,.06,m.teal)
    for sign in (-1.,1.):
        m.beam((sign*3.2,0.,3.7),(sign*2.7,.48,12.43),.58,m.ivory,1.06,True)
        m.beam((sign*3.2,-.54,3.7),(sign*2.7,-.07,12.43),.113,m.cyan)
        m.box(sign*2.7,.48,12.63,.73,1.18,.41,m.orange,cut=.16)
        m.drum(sign*2.7,.48,13.11,.143,.143,.69,m.amber)
    for i in range(9):
        z = 6.22+i*.579
        m.beam((-4.92,.14,z),(4.92,.14,z),.69,m.ink,.441)
        m.beam((-4.92,-.23,z-.19),(4.92,-.23,z-.19),.111,m.titanium,.132)
    _garden(m,0.,-4.13,3.96,7.49,351)


def decorate_frontage(mesh,slots,market,pt):
    if not market.get("shops") or "center" not in market["shops"][0]:
        return
    m = Model(mesh,slots,pt,market["side"]<0)
    for i,shop in enumerate(market["shops"]):
        _roof(m,shop,i)
    end = m.moved(140.67,.661,0.)
    if market["side"]<0:
        _clock(end)
    else:
        _cargo(end)
    # The supported lower gallery follows the edge of this market wing.
    # Exposed fins and cross-bracing cast a second, darker line at low tide.
    for i in range(13):
        x = 44.13+8.49*i
        m.box(x,-8.9,-3.31,.77,1.22,6.45,m.stone,True,.145)
        m.box(x,-9.46,-2.99,.57,.53,4.25,m.slate,True,.132)
        for h in (-.83,-1.22,-2.83,-4.41):
            m.box(x,-9.49,h,.77,.58,.219,m.gold)
        if i<12:
            m.beam((x,-9.18,-1.31),(x+8.49,-9.18,-4.46),.369,m.slate,.29)
            m.beam((x,-9.18,-4.46),(x+8.49,-9.18,-1.31),.369,m.slate,.29)
            m.box(x+4.24,-9.11,-4.47,8.51,.67,.44,m.slate)
            m.box(x+4.24,-9.16,-.62,5.3,.276,.113,m.amber)
            m.box(x+4.24,-8.76,1.076,8.62,.36,.141,m.gold,cut=.069)
            m.box(x+4.24,-8.76,1.175,8.62,.232,.065,m.teal)
            m.box(x,-8.76,.716,.584,.522,1.489,m.ivory,True,.074)
            m.box(x,-8.76,1.494,.629,.571,.163,m.gold,cut=.088)
            m.drum(x,-8.76,1.743,.213,.213,.356,m.window,10)
    for i in range(13):
        x = 45.+i*8.
        m.box(x,-7.137,.092,.051,2.66,.014,m.steel)
        m.box(x+2.,-7.98,.108,2.82,.084,.026,m.gold)
