"""The individual businesses visible at street level in the Crown arcades."""
from __future__ import annotations

import math
from random import Random

if __package__:
    from .waterfront_mesh import Model, oval
    from .wayfinding import lettering
else:
    from waterfront_mesh import Model, oval
    from wayfinding import lettering


NAMES = {
    "BAKERY":"BREAD     COFFEE", "CANTINA":"MOON TIDE", "BAZAAR":"SPICE QUAY",
    "HOTEL":"HOTEL AZUR", "LOBBY":"MARINER", "ARCHIVE":"PUBLIC ARCHIVE",
    "EXCHANGE":"OLD EXCHANGE", "GUILD":"GUILD HOUSE", "CUSTOMS":"ARRIVALS",
    "MARKET":"SYNTH MARKET", "REPAIR":"SHIP SERVICE", "DINER":"DOCK DINER",
    "CLINIC":"FIRST AID", "LOUNGE":"BLUE ROOM", "SUITES":"PARK SUITES",
    "PRECINCT":"INFORMATION",
}
DRINKS = ("LOUNGE","CANTINA","DINER")
FOOD = ("BAKERY","BAZAAR",*DRINKS)
GARDEN = ("SUITES","HOTEL","LOBBY")
SERVICE = ("ARCHIVE","EXCHANGE","PRECINCT","CUSTOMS","GUILD")


def _food(m,label,width,seed):
    rng = Random(seed)
    # Each sill supports numbered rows of ceramics, pastries or glassware.
    w = width-.49
    for k in range(3):
        z = .82+.439*k
        m.box(0.,-.66,z,w,.66,.066,m.wood,True,.029)
        m.box(0.,-1.003,z,w+.04,.048,.097,m.gold)
        count = 7 if label=="BAZAAR" else 12
        for i in range(count):
            x = ((i+.5)/count-.5)*w
            tint = [m.ivory,m.red,m.wood,m.teal,m.orange,m.titanium][rng.randrange(6)]
            if label in DRINKS:
                h = rng.uniform(.23,.356)
                m.drum(x,-.694,z+h*.4+.025,.073,.073,h*.8,tint,8)
                m.drum(x,-.694,z+h*.46,.077,.077,h*.21,m.gold,8)
                m.drum(x,-.694,z+h*.878,.034,.034,h*.47,m.ink,8)
                m.drum(x,-.694,z+h*1.10,.038,.038,.026,m.ivory,8)
            elif label=="BAZAAR":
                m.loft([oval(x,-.65,z+dz,r,r,7) for r,dz in
                        ((.11,.031),(.197,.16),(.151,.29),(.118,.33))],tint)
                m.drum(x,-.65,z+.332,.135,.135,.027,m.gold,8)
                m.drum(x,-.65,z+.365,.047,.047,.049,m.dark,8)
            elif k==2 and i<6:
                m.drum(x,-.73,z+.151,.096,.096,.224,m.pearl,9)
                m.drum(x,-.73,z+.239,.102,.102,.032,m.teal,9)
            else:
                for v in (-.552,-.811):
                    m.loft([oval(x,v,z+dz,r,.88*r,8) for r,dz in
                            ((.083,.034),(.134,.097),(.124,.165),(.061,.22))],m.wood if i%2 else m.orange)
                    m.box(x-.025,v,z+.219,.021,.106,.022,m.ivory)
                    m.box(x+.025,v,z+.219,.021,.106,.022,m.ivory)
    for sign in (-1.,1.):
        m.box(sign*w*.3,-1.046,1.321,.53,.068,.152,m.teal)
        lettering(m.mesh,lambda x,z:m.pt(sign*w*.3+x,-1.088,1.321+z),"12 CR" if sign<0 else "8 CR",.439,.079,m.ivory)


def _specimen(m,width,seed):
    rng = Random(seed)
    for i in range(3):
        u = (i-1)*width*.274
        h = .32 if i==1 else .21
        m.loft([oval(u,-.61,z,rx,rx*.88,12) for z,rx in
                ((.85,.266),(.85+h,.355),(.917+h,.371))],m.wood if i==1 else m.slate)
        m.ring(u,-.61,.909+h,.381,.341,.067,.083,m.gold,12)
        for j in range(13):
            theta = j*2.4
            a = .55*math.cos(theta)
            b = .39*math.sin(theta)
            c = rng.uniform(.28,.94)
            root = (u,-.61,.915+h)
            tip = (u+a,-.61+b,.92+h+c)
            middle = (u+a*.42,-.61+b*.42,1.+h+.78*c)
            left = (middle[0]-b*.21,middle[1]+a*.16,middle[2]-.05)
            right = (middle[0]+b*.21,middle[1]-a*.16,middle[2]+.025)
            for face in ((root,middle,left),(middle,tip,left),(root,right,middle),(middle,right,tip),
                         (root,left,tip),(root,tip,right)):
                m.face(face,m.green if (i+j)%3 else m.olive)


def _service(m,label,width,seed):
    rng = Random(seed)
    w = width-.71
    m.box(0.,-.431,1.571,w,.068,1.24,m.slate)
    for sign in (-1.,1.):
        m.box(0.,-.481,1.571+sign*.534,w-.162,.073,.041,m.titanium)
    if label=="CLINIC":
        for k in range(2):
            m.box(0.,-.49,1.61,.73 if k else .21,.068,.21 if k else .73,m.ivory)
        for sign in (-1.,1.):
            for i in range(7):
                curve = [0.,0.,-.12,.29,-.21,.04,0.,0.]
                u = .582+i*.168
                m.beam((sign*u,-.52,1.58+curve[i]),(sign*(u+.168),-.52,1.58+curve[i+1]),.033,m.cyan)
    elif label in SERVICE:
        # Enamel city plan with line diagram, indexes and a service window.
        for j in range(6):
            for i in range(9):
                x = -w*.398+i*w*.044
                z = 1.18+j*.147
                m.box(x,-.51,z,w*.037,.07,.112,rng.choice((m.titanium,m.ink,m.teal,m.slate)))
        route = [(-w*.461,1.26),(-w*.29,1.26),(-w*.26,1.61),(-w*.156,1.628),
                 (-w*.102,1.93),(-w*.01,1.927)]
        for a,b in zip(route,route[1:]):
            m.beam((a[0],-.597,a[1]),(b[0],-.597,b[1]),.029,m.amber)
            m.box(a[0],-.598,a[1],.068,.065,.068,m.ivory)
        for j,title in enumerate(("HARBOUR","CAPITOL","SKYPORT","METRO")):
            z = 1.91-j*.207
            lettering(m.mesh,lambda u,v:m.pt(w*.213+u,-.527,z+v),title,w*.312,.136,m.ivory)
            m.box(.421*w,-.532,z,.12,.063,.034,m.cyan)
    else:
        for i in range(3):
            x = (i-1)*w*.304
            m.beam((x,-.41,1.59),(x,-.83,1.59),.74,m.ink,n=16)
            m.beam((x,-.83,1.59),(x,-.88,1.59),.656,m.orange,n=16)
            m.beam((x,-.88,1.59),(x,-.92,1.59),.58,m.steel,n=16)
            for j in range(8):
                a = j*math.tau/8
                m.beam((x,-.95,1.59),(x+.267*math.cos(a),-.95,1.59+.267*math.sin(a)),
                       .086,m.titanium)
            m.beam((x,-.961,1.59),(x,-1.,1.59),.166,m.cyan,n=9)


def _awning(m,width,material):
    # A convex canopy in alternating strips with a striped rolled edge.
    count = 13
    w = width+.59
    for i in range(count):
        u = ((i+.5)/count-.5)*w
        tint = material if i%2==0 else m.pearl
        for j in range(6):
            def arc(f):
                a = .5*math.pi*f/6.
                return (u,-.08-1.79*math.sin(a),2.71+.71*math.cos(a))
            m.beam(arc(j),arc(j+1),w/count+.004,tint,.069)
        m.box(u,-1.876,2.657,w/count+.008,.08,.21,tint)
        m.beam((u-.5*w/count,-1.878,2.562),(u+.5*w/count,-1.878,2.562),.091,tint,n=8)


def _blade(m,label,u,material):
    """The sign projects from a bracket and reads from both directions."""
    m.box(u,-.12,3.31,.316,.39,.637,m.slate,True,.057)
    m.box(u,-1.31,3.55,.152,2.69,.128,m.gold,True)
    for y in (-1.22,-2.28):
        m.drum(u,y,3.364,.036,.036,.428,m.steel,8)
    m.box(u,-1.75,2.715,.161,1.46,1.27,m.slate,True,.073)
    for sign in (-1.,1.):
        # Facing the pier on one side, the forecourt on the other.
        p = m.moved(u+sign*.091,-1.75,2.715,sign*90.)
        p.box(0.,-.016,0.,1.313,.049,1.149,material,cut=.024)
        p.box(0.,-.052,0.,1.207,.051,1.044,m.dark,cut=.022)
        if label in ("BAKERY","DINER"):
            p.box(-.041,-.094,.093,.398,.044,.263,m.amber)
            p.box(-.041,-.094,-.063,.533,.047,.033,m.amber)
            p.box(.197,-.094,.092,.099,.046,.159,m.amber)
            for i in range(3):
                x = -.15+i*.11
                p.beam((x,-.109,.276),(x+.04,-.109,.386),.025,m.ivory)
        elif label=="CLINIC":
            p.box(0.,-.092,.122,.428,.036,.156,m.ivory)
            p.box(0.,-.097,.122,.156,.039,.428,m.ivory)
        elif label in DRINKS:
            p.face(((-.235,-.103,.318),(0.,-.103,.071),(.235,-.103,.318)),m.amber)
            p.box(0.,-.092,.013,.047,.045,.196,m.amber)
            p.box(0.,-.092,-.083,.254,.047,.047,m.amber)
        else:
            for i in range(6):
                def point(a):
                    return (.228*math.cos(a),-.094,.139+.228*math.sin(a))
                p.beam(point(i*math.pi/3.),point((i+1)*math.pi/3.),.039,m.cyan)
            p.box(0.,-.094,.139,.239,.045,.032,m.ivory)
        lettering(m.mesh,lambda x,z:p.pt(x,-.105,-.294+z),label,1.054,.159,m.ivory)


def _threshold(q,u,width,height,depth,shop_color,front):
    # The awning line and the doorway plane can differ by over three
    # metres. Carry the case to the actual wall and light the recess.
    warm = shop_color==q.red
    edge = q.gold if warm else q.titanium
    light = q.window if warm else q.cyan
    for sign in (-1.,1.):
        x = u+sign*(width*.5+.187)
        q.box(x,depth-.281,height*.5,.267,.418,height+.038,edge,True,.031)
        q.box(x,depth-.537,height*.48,.116,.104,.74*height,q.slate)
        q.box(x,depth-.598,height*.48,.045,.034,.696*height,light)
        q.box(x,depth-.305,.246,.367,.481,.469,q.slate,True,.068)
        q.box(x,depth-.305,.503,.407,.523,.077,q.gold,cut=.062)
        q.box(x,depth-.379,height-.188,.41,.647,.307,q.dark,True,.085)
        end = max(depth,.48)
        q.box(u+sign*(width*.47),.5*end-.229,.035,.081,end+.279,.021,q.gold)
        q.box(u+sign*(width*.44),.5*end-.229,.033,.168,end+.279,.018,q.slate)
    q.box(u,depth-.381,height+.087,width+.781,.628,.211,edge,True,.093)
    q.box(u,depth-.636,height-.033,width-.163,.226,.064,light)
    # A recessed intercom on the queue side.
    x = u+math.copysign(width*.5+.422,u)
    q.box(x,depth-.371,1.24,.31,.26,.653,q.slate,True,.057)
    q.box(x,depth-.523,1.31,.262,.068,.381,q.ink)
    q.box(x,depth-.565,1.385,.173,.026,.072,q.cyan)
    for j in range(4):
        q.box(x,depth-.564,1.281-.039*j,.171,.027,.024,q.titanium)
    # Finish the unoccupied gap behind the display itself. Keep the
    # upper shop window open above the weather strip.
    for x in (-front*.47,front*.47):
        q.box(x,depth*.5,2.72,.11,depth+.32,.151,edge)
        q.box(x,depth-.18,1.38,.121,.162,2.75,q.dark,True,.047)
    q.box(0.,depth*.5,2.83,front,.27+depth,.148,q.slate,True,.103)
    for j in range(3):
        q.box(0.,depth*(j+1)*.25,2.935,front,.091,.082,q.gold)


def _pendants(q,offset,width,level):
    # Suspended clusters brighten the side of the arcade facing the sea.
    for j in range(3):
        x = offset+width*(j-1)*.278
        y = -1.47
        h = 2.316+.107*((j+1)%2)
        q.drum(x,y,.5*(h+level),.018,.018,level-h,q.steel,6)
        q.drum(x,y,h,.174,.174,.445,q.window,10)
        for dz in (-.246,.24):
            q.drum(x,y,h+dz,.187,.187,.081,q.slate,10)
        for k in (-1.,1.):
            q.box(x+.177*k,y,h,.029,.076,.427,q.gold)


def _window(m,s,seed):
    label = s["label"]
    u,width = s["window"]
    sign = 1 if s["center"][1]>25. else -1
    q = m.moved(u,25.+sign*s["inset"],.08,0. if sign>0 else 180.,-1. if m.flip else 1.)
    frame = m.gold if label in FOOD or label in GARDEN else m.titanium
    color = m.red if label in ("BAKERY","BAZAAR","DINER") else m.teal if label!="REPAIR" else m.orange
    q.box(0.,-.53,.409,width,1.06,.816,m.slate,True,.135)
    q.box(0.,-.609,.782,width+.09,1.184,.16,frame,True,.14)
    q.box(0.,-.196,1.62,width,.34,1.557,m.ink,True,.079)
    q.box(0.,-.581,2.251,width+.097,1.17,.143,m.steel,True,.081)
    for x in (-width*.49,width*.49):
        q.box(x,-.59,1.52,.126,1.087,1.97,frame,True,.051)
        q.box(x,-1.14,1.53,.058,.066,1.366,m.amber)
    q.box(0.,-.953,2.161,width-.36,.211,.074,m.window)
    if label in FOOD:
        _food(q,label,width,seed)
        _awning(q,width,color)
    elif label in GARDEN:
        _specimen(q,width,seed)
    else:
        _service(q,label,width,seed)
    # Header plate faces the street below the canopy roll.
    h = 2.339 if label in FOOD else 2.532
    q.box(0.,-1.137,h,width+.16,.164,.446 if label in FOOD else .624,color,True,.073)
    q.box(0.,-1.224,h,width-.07,.022,.357 if label in FOOD else .531,m.dark)
    lettering(q.mesh,lambda x,z:q.pt(x,-1.251,h+z),NAMES[label],width-.261,.247 if label in FOOD else .344,m.ivory)
    if label not in FOOD:
        for k in range(4):
            q.box(0.,-.437-k*.39,3.253-k*.096,width+.61,.42,.143,m.teal if k%2 else frame,True,.04)
        q.box(0.,-1.82,2.952,width+.76,.164,.071,m.cyan)
    # Place the blade on the opposite side from its pavement marker.
    orientation = sign*(-1. if m.flip else 1.)
    x = (s["front"]-u)*orientation
    width_m,height_m,recess = s["portal"]
    _threshold(q,x,width_m,height_m,recess,color,width)
    blade = x-2.125*orientation
    q.box(blade,recess*.5,3.51,.153,recess+.34,.166,q.gold)
    q.box(blade,recess-.18,3.46,.183,.259,.546,q.slate)
    _blade(q,label,blade,color)
    if label in ("CANTINA","BAKERY","BAZAAR","DINER"):
        # The pendants are outside the swing of a shop's sliding panels.
        offset = x+4.73*orientation
        q.box(offset,-.762+.5*recess,3.626,3.442,1.772+recess,.232,m.wood,True,.253)
        for k in (-1.,1.):
            q.beam((offset+k,recess-.13,4.29),(offset+k,-1.41,3.65),.134,m.gold)
        _pendants(q,offset,3.1,3.65)


def arcade_windows(mesh,slots,market,pt):
    if not market.get("shops") or "window" not in market["shops"][0]:
        return
    m = Model(mesh,slots,pt,market["side"]<0)
    for i,s in enumerate(market["shops"]):
        _window(m,s,i+502)
    # Compass medallions at the busiest arcade crossings. The inlays are
    # flush and emit no collision faces or extra runtime components.
    for i,x in enumerate((49.6,73.3,97.4,120.9)):
        q = m.moved(x,25.,.134,11.25*i)
        q.ring(0.,0.,0.,2.27,2.27,.073,.014,m.gold,48)
        q.ring(0.,0.,.002,2.13,2.13,.218,.014,m.slate,48)
        q.ring(0.,0.,.006,1.845,1.845,.044,.014,m.gold,48)
        q.drum(0.,0.,.008,.38,.38,.013,m.slate,24)
        for k in range(16):
            a = k*math.tau/16
            def compass(r,b=0.):
                return (r*math.cos(a+b),r*math.sin(a+b),.019)
            p = compass(1.74 if k%4==0 else (1.47 if k%2==0 else 1.13))
            q.face((compass(.32,-.189),p,compass(.61)),m.gold)
            q.face((compass(.61),p,compass(.32,.189)),m.slate)
            q.box(*compass(2.02),.11,.11,.014,m.window if k%4==0 else m.gold)
