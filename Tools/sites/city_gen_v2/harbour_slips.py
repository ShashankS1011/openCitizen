"""Crescent Bay terminals, from the pilot lights down to the lower ferry deck."""
from __future__ import annotations

import math

if __package__:
    from .coastal_service import LANDING_DEPTH, stair_profile
    from .waterfront_mesh import Model, oval, rect
    from .port_cart import tug
    from .wayfinding import lettering
else:
    from coastal_service import LANDING_DEPTH, stair_profile
    from waterfront_mesh import Model, oval, rect
    from port_cart import tug
    from wayfinding import lettering


def _wind_mast(m,height):
    """Two splayed struts, approach light and a cantilevered cargo spar."""
    m.box(0.,0.,.35,3.11,3.6,.76,m.stone,True,.49)
    m.box(0.,0.,.79,3.32,3.84,.25,m.slate,True,.53)
    m.box(0.,0.,.98,3.2,3.69,.163,m.orange,cut=.53)
    m.box(0.,0.,1.51,2.44,2.97,1.12,m.steel,True,.33)
    for sign in (-1.,1.):
        a = (sign*.83,.13,1.73)
        b = (sign*.52,-.77,height-1.19)
        m.beam(a,b,.57,m.pearl,.84,True)
        m.beam((a[0],-.34,a[2]),(b[0],-1.23,b[2]),.094,m.amber)
        m.beam((a[0],1.17,a[2]),(b[0],-.33,b[2]-2.2),.39,m.titanium,.44)
    for i in range(5):
        h = 2.42+(height-4.53)*i/5
        m.box(0.,.36-(h-2.)*.106,h,1.66,.41,.173,m.steel)
    m.box(0.,-.66,height-1.38,2.16,2.02,1.08,m.slate,True,.26)
    m.box(0.,-.66,height-.74,2.56,2.35,.25,m.orange,cut=.37)
    m.drum(0.,-.66,height-.46,.61,.61,.53,m.steel,12)
    m.drum(0.,-.66,height+.17,.46,.46,.74,m.beacon,12)
    m.drum(0.,-.66,height+.59,.52,.52,.15,m.pearl,12)
    sh = height-2.
    m.box(0.,-3.53,sh,.94,10.57,.52,m.orange,True,.17)
    m.box(0.,-3.53,sh-.35,1.08,10.65,.18,m.steel)
    m.beam((0.,-1.4,height-.89),(0.,-8.45,sh+.21),.097,m.steel,n=6)
    m.beam((0.,-1.31,sh-1.88),(0.,-5.,sh-.31),.43,m.titanium)
    m.box(0.,-7.84,sh-.67,1.63,1.59,.67,m.dark,cut=.18)
    m.box(0.,-7.84,sh-1.003,1.35,1.38,.111,m.amber,cut=.17)
    for x in (-.29,.29):
        m.drum(x,-7.74,sh-2.34,.042,.042,2.93,m.steel,7)
    m.box(0.,-7.74,sh-3.71,1.12,.49,.72,m.orange,cut=.11)
    for x in (-.31,0.,.31):
        m.beam((x-.09,-8.,sh-3.95),(x+.09,-8.,sh-3.46),.111,m.dark)
    m.drum(0.,-7.74,sh-4.27,.204,.204,.53,m.steel,10)
    m.drum(0.,-7.74,sh-4.56,.33,.33,.16,m.slate,10)


def _rail(m,a,b,h=.99,light=False):
    v = [(a[0],a[1],a[2]+.08),(b[0],b[1],b[2]+.08)]
    m.beam(*v,.215,m.steel,.19,True)
    v = [(a[0],a[1],a[2]+h),(b[0],b[1],b[2]+h)]
    m.beam(*v,.114,m.gold if light else m.titanium,.094,True)
    m.beam(*[(x,y,z-.433) for x,y,z in v],.069,m.steel,.069,True)
    if light:
        m.beam(*[(x,y,z-.062) for x,y,z in v],.063,m.amber,.023)
    n = max(1,round(math.dist(a,b)/2.15))
    for i in range(n+1):
        u,v,z = [p+(q-p)*i/n for p,q in zip(a,b)]
        m.box(u,v,z+h*.5,.116,.116,h,m.slate,True)


def _way_down(m,x,drop,plan=None):
    """Continuous rail, tactile nosings and concealed lights at every flight."""
    flights = list(stair_profile(drop,plan))
    first = 0.
    high = 0.
    for i,(a,b,level) in enumerate(flights):
        y = -(a+b)*.5
        m.box(x,y,level-.365,4.3,b-a+.009,.73,m.chalk,True)
        m.box(x,-a-.047,level+.009,4.26,.091,.015,m.steel)
        m.box(x,-a-.167,level+.009,4.19,.037,.018,m.gold)
        if i%3==1:
            m.box(x,-b-.007,level-.041,4.1,.023,.038,m.amber)
        if b-a>1.1 or i==len(flights)-1:
            last = b-1.54 if b-a>1.1 else b
            runs = [(first,last,high,level)]
            if b>last:
                runs.append((last,b,level,level))
            for u,v,t,z in runs:
                for sign in (-1.,1.):
                    p = x+2.255*sign
                    m.beam((p,-u,t-.235),(p,-v,z-.235),.39,m.slate,.949,True)
                    _rail(m,(p,-u,t+.13),(p,-v,z+.13),light=True)
            if b-a>1.1:
                for sign in (-1.,1.):
                    p = x+sign*1.7
                    m.box(p,y,level-(26.+level)*.5,.7,.83,26.+level,m.stone,True)
            first,high = b,level


def _marquee(m,x,w,z):
    """A shallow copper gullwing over the ticket counters and benches."""
    for sign in (-1.,1.):
        a = x+sign*(w*.5-.53)
        m.box(a,0.,z+1.89,.41,.59,3.87,m.slate,True,.061)
        m.box(a,0.,z+.29,.56,.68,.64,m.stone,True,.091)
        m.box(a,.29,z+2.38,.112,.069,1.86,m.amber)
        m.beam((a,.18,z+2.71),(a,1.72,z+3.92),.166,m.gold)
        m.beam((a,-.18,z+2.71),(a,-1.72,z+3.92),.166,m.gold)
    for i in range(2):
        s = 1.-i*2
        m.beam((x,0.,z+3.75),(x,s*2.3,z+4.18),w,m.ivory,.218,True)
        m.box(x,s*2.29,z+4.18,w,.28,.37,m.steel)
        m.box(x,s*2.44,z+4.22,w-.4,.045,.063,m.cyan)
        m.box(x,s*1.8,z+3.904,w-1.64,.262,.078,m.window)
    count = round(w/1.46)
    for i in range(count):
        a = x+(i/(count-1)-.5)*w
        for sign in (-1.,1.):
            m.beam((a,0.,z+3.86),(a,sign*2.34,z+4.31),.095,m.gold,.148)


def _terminal(m,dock):
    f = dock["ferry"]
    edge = f["edge"]
    # Positive local Y now points back towards the city.
    z = -f["drop"]
    X = edge-6.42
    Y = -f["end"]
    n = m.moved(0.,Y,z)
    n.box(0.,LANDING_DEPTH*.5,-.478,2.*X,LANDING_DEPTH,.956,m.pearl,True,.52)
    # Industrial expansion joints and a string of glass deck lights.
    for k in range(-int(X/2),int(X/2)+1):
        n.box(k*2.,5.48,.01,.036,10.77,.011,m.slate)
        n.box(k*2.,5.38,.019,.34,.34,.012,m.steel)
        n.box(k*2.,5.38,.025,.18,.18,.013,m.amber)
    n.box(0.,.047,-.49,X*2.-.86,.31,.92,m.slate,True)
    n.box(0.,-.13,-.35,X*2.-1.29,.06,.134,m.teal)
    for side in (-1.,1.):
        x = side*f["stair_x"]
        _way_down(m.moved(0.,-edge,0.),x,f["drop"],f.get("plan_drop"))
        _rail(n,(side*2.23,.14,0.),(side*(X-.4),.14,0.),light=True)
        _rail(n,(side*(X-.17),.28,0.),(side*(X-.17),10.7,0.))
        _rail(n,(side*(X-.38),10.89,0.),(x+side*2.3,10.89,0.))
        _rail(n,(0.,10.89,0.),(x-side*2.3,10.89,0.))
        for k in range(4):
            u = side*(2.54+(X-4.)*k/3.)
            for v in (.53,10.46):
                n.box(u,v,-10.,1.25,1.1,19.1,m.stone,True,.15)
                n.box(u,v,-1.,1.81,1.87,.39,m.slate,cut=.21)
            n.box(u,.12,-.38,.54,.75,2.58,m.dark,True,.121)
            n.box(u,.12,.89,.65,.84,.16,m.orange,cut=.12)
        _marquee(n.moved(0.,2.06,0.),side*10.85,14.83,0.)
        # Distinct quiet seats beyond the aisle on each side.
        for u in (side*14.95,side*(X-2.46)):
            n.box(u,2.58,.41,3.41,.8,.19,m.wood,True,.09)
            n.box(u,2.22,.73,3.41,.18,.79,m.wood,True,.08)
            for j in (-1.,1.):
                n.box(u+j*1.11,2.58,.17,.21,.59,.37,m.steel,True)
                n.box(u+j*1.55,2.57,.583,.12,.72,.34,m.gold)
        # The bridge ends on the launch itself. Its handrails stop short
        # of the boarding door to leave an open 3.55 m crossing.
        _rail(n,(side*1.93,-.19,0.),(side*1.93,-3.14,0.),light=True)
    n.box(0.,-1.63,-.119,3.98,3.63,.262,m.titanium,True,.093)
    for x in (-1.64,1.64):
        n.box(x,-1.59,.024,.141,3.57,.019,m.orange)
    for k in range(12):
        n.box(0.,-k*.291,.031,3.09,.031,.016,m.steel)
    # Overlay the ship's shared line diagram with the destination at
    # this particular berth. This reader is located inside the cabin.
    express = f["express"]["name"].upper()
    q = m.moved(-8.733,-f["launch"],z,90.)
    q.box(0.,.022,1.214,4.02,.112,.497,m.slate,cut=.053)
    q.box(0.,-.047,1.214,3.91,.033,.407,m.ink)
    lettering(q.mesh,lambda x,h:q.pt(x,-.071,1.225+h),"EXPRESS   "+express,3.67,.224,m.amber)
    for gate in f["gates"]:
        u = gate["x"]
        n.box(u,1.31,2.74,3.38,.38,.931,m.dark,True,.14)
        n.box(u,1.31,3.23,3.49,.46,.131,m.gold,cut=.128)
        text = f'{gate["number"]:02d}  {gate["service"]}'
        lettering(n.mesh,lambda x,z:n.pt(u-x,1.512,2.969+z),text,2.4,.241,n.amber)
        lettering(n.mesh,lambda x,z:n.pt(u-x,1.512,2.58+z),gate["name"].upper(),3.16,.332,n.ivory)
        # At arm's length the overhead enamel plate sits above the
        # camera. A low repeat label follows the reader itself.
        n.box(u,1.663,1.758,1.244,.083,.38,m.dark,cut=.032)
        lettering(n.mesh,lambda x,z:n.pt(u-x,1.712,1.831+z),gate["name"].upper(),1.137,.094,n.amber)
        lettering(n.mesh,lambda x,z:n.pt(u-x,1.712,1.677+z),"WATERBUS",.67,.068,n.ivory)
        for side in (-1.,1.):
            x = u+side*.3
            n.box(x,1.711,1.365,.456,.048,.298,m.ink,cut=.022)
            for i in range(4):
                n.box(x,1.742,1.454-.057*i,.357-.03*i,.025,.021,m.cyan if i==0 else m.titanium)
        for v in (-.69,.69):
            n.box(u+v,1.24,2.24,.114,.216,.47,m.steel)
    # A recessed nameplate faces the water, backed by a baffled service
    # gallery and a pair of splayed supports at the stair head.
    span = (f["stair_x"]-3.23)*2.
    deck = m.moved(0.,-edge,0.)
    deck.box(0.,0.,-.519,span,.79,3.08,m.slate,True,.415)
    deck.box(0.,0.,1.06,span+.25,.91,.214,m.gold,cut=.395)
    deck.box(0.,-.399,-.56,span-1.2,.17,2.53,m.dark,cut=.064)
    deck.box(0.,-.51,-1.67,span-1.61,.041,.095,m.cyan)
    title = f'{dock["number"]:02d}  {dock["label"].upper()}'
    lettering(m.mesh,lambda x,z:deck.pt(x,-.505,-.354+z),title,min(28.,span-2.),1.63,m.ivory)
    for side in (-1.,1.):
        x = side*f["stair_x"]
        # Landing direction from the pilot strip, facing inland.
        deck.box(x,-.25,3.48,5.17,.58,.93,m.slate,True,.17)
        deck.box(x,-.25,3.99,5.46,.73,.145,m.gold,cut=.19)
        for k in (-1.,1.):
            deck.box(x+k*2.39,-.25,1.66,.354,.41,3.64,m.pearl,True)
            deck.box(x+k*2.39,-.025,1.88,.111,.062,2.01,m.cyan)
        lettering(m.mesh,lambda u,v:deck.pt(x-u,.062,3.54+v),"BAY FERRIES",4.37,.431,m.ivory)
        lettering(m.mesh,lambda u,v:deck.pt(x+u,-.563,3.54+v),"ARRIVALS",4.08,.419,m.amber)
    for i in range(int(span/5.)):
        u = (i-int(span/5.)*.5+.5)*5.
        deck.box(u,.12,-12.,.91,1.07,22.5,m.stone,True,.12)
        deck.box(u,-.49,-2.15,1.06,.24,.56,m.titanium)
        deck.beam((u,-.32,-3.24),(u+2.46,1.32,-1.84),.29,m.titanium)


def _pad(m,dock,*,plated=False):
    edge = dock["ferry"]["edge"]
    half = edge-10.
    # The replacement plates already have working joints and inlaid numbers.
    # Keep the raised dividers only for the plain, one-piece apron.
    pitch = half/5.
    for i in (() if plated else range(-5,6)):
        for side in (1.,-1.):
            q = m.moved(0.,0.,0.,90. if side<0. else 0.)
            q.box(i*pitch,0.,.009,.034,2*half+.89,.014,m.steel)
            for j in range(-5,6):
                if (j+i)%3==0:
                    q.box(i*pitch,j*pitch,.014,.64,.159,.01,m.slate)
    for sign in (-1.,1.):
        for i in range(9):
            x = sign*(half+1.91)
            y = half*(i-4)/5.
            m.box(x,y,.034,1.24,2.45,.021,m.steel,cut=.187)
            m.box(x,y,.049,1.04,2.22,.014,m.chalk,cut=.148)
            m.box(x,y,.06,.24,1.83,.012,m.cyan if i%2==0 else m.orange)
        _wind_mast(m.moved(sign*(edge-6.76),-edge+5.04,0.),13.45 if dock["number"]==1 else 9.1)
        # Leave the gates to the two arcades open beside the main pad.
        if dock["number"]==1:
            tug(m.moved(sign*37.57,-24.09,0.,90.*sign),True)
            # The sea-facing maintenance walk is also a second way into
            # each arcade. Keep the rail out of the signed opening.
            intervals = ((-edge+8.,-8.22),(-6.13,10.81))
        else:
            intervals = ((-edge+8.,10.81),)
        for low,high in intervals:
            if low+.15<high:
                _rail(m,(sign*(edge-.22),low,0.),(sign*(edge-.22),high,0.),light=True)
        for i in range(4):
            u = sign*(edge-8.)*i/4.
            v = sign*(edge-8.)*(i+1)/4.
            m.box((u+v)*.5,edge-.11,-1.15,abs(v-u)-.15,.37,.88,m.slate)
            if i:
                _rail(m,(u,edge-.11,0.),(v,edge-.11,0.))
    # Lettering lies flat. The approach from the water reads it upright.
    if not plated:
        lettering(m.mesh,lambda x,h:m.pt(x, -half*.64+h,.043),f'{dock["number"]:02d}',half*.63,half*.32,m.chalk)
    for dy in (.39,.44):
        for sign in (-1.,1.):
            m.beam((sign*2.84,half*dy,.026),(0.,half*dy+1.55,.026),.33,m.pearl,.014)
    # The harbour approach lights pace the walk between the two arcades.
    for side in (-1.,1.):
        x = side*(edge-.93)
        for y in (12.55,32.27) if dock["number"]==1 else (11.3,19.74):
            m.box(x,y,.38,.71,.83,.79,m.slate,True,.143)
            m.box(x,y,2.65,.32,.43,4.81,m.gold,True,.062)
            m.box(x,y,4.81,.51,.62,.69,m.teal,cut=.09)
            for i in (-1.,1.):
                m.beam((x,y,4.88),(x,y+i*1.86,4.18),.159,m.titanium,.25)
                m.box(x,y+i*1.8,4.13,.47,.91,.16,m.amber)


def decorate_pier(mesh,slots,berth,pt,*,plated=False):
    if "ferry" in berth:
        m = Model(mesh,slots,pt)
        _pad(m,berth,plated=plated)
        _terminal(m,berth)
