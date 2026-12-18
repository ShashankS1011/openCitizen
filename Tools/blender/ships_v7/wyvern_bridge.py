"""Cockpit bridge hardware for the Wyvern V7. X forward, +Y port, metres."""
from __future__ import annotations

import math
import numpy as np

if __package__:
    from .build_wyvern_refit import X, Y, Z, mark, crest, mfd_frame
    from .wyvern_refit_mesh import Mesh, disc, norm, ring
    from .wyvern_ink import engrave
else:
    from build_wyvern_refit import X, Y, Z, mark, crest, mfd_frame
    from wyvern_refit_mesh import Mesh, disc, norm, ring
    from wyvern_ink import engrave


# Opposed pointers above the attitude globe. Distance reads shutter
# opening at each exhaust. Pointers slide toward the ends on takeoff.
CENTRE = np.array((7.635,0.,1.152))
NORMAL = norm(-X+Z*.238)
RIGHT = -Y
TOP = np.cross(NORMAL,RIGHT)
SCALE = np.array((RIGHT,TOP,NORMAL))
HOME = .0205
TRAVEL = .048
RAIL = CENTRE+NORMAL*.0237


def cursor():
    m=Mesh()
    m.box(-NORMAL*.001,(.0056,.0156,.0026),"Keel",.0009,.0005,SCALE)
    m.box(NORMAL*.0005,(.0036,.011,.0012),"Cool",.0005,.0004,SCALE)
    for s in (-1.,1.):
        m.face([RIGHT*dx+TOP*(s*z)+NORMAL*.0009 for dx,z in
                ((-.0037,.0106),(.0037,.0106),(.0,.0062))],"Amber",NORMAL)
    return m


def _flow(m):
    def at(x,z,d):
        return CENTRE+RIGHT*x+TOP*z+NORMAL*d
    def pad(x,z,d,w,h,b,paint,clip=.003,edge=.001):
        m.box(at(x,z,d),(w,h,b),paint,clip,edge,SCALE)
    # A continuous dark glass ribbon with a bright machined return
    # along the curved lower edge. Two quiet flanking segments repeat
    # the cabin and heated-glass states from the outer consoles.
    outline=[(-.113,-.003),(-.096,.014),(-.068,.016),(.068,.016),(.096,.014),
             (.113,-.003),(.093,-.016),(-.093,-.016)]
    for d,scale,thickness,paint,edge in (
        (.011,1.095,.051,"Keel",.0035),(.018,1.05,.011,"Steel",.0015),
        (.021,1.039,.004,"Carbon",.0008),(.0228,1.,.002,"Seal",.0004)):
        m.plate([at(u*scale,v*scale,d) for u,v in outline],NORMAL,thickness,paint,edge)
    for side,paint in ((-1.,"Lock"),(1.,"Amber")):
        for i in range(3):
            x=side*(.078+.006*i)
            m.beam(at(x,-.007,.0231),at(x+side*.004,.007,.0231),.0035,.00047,
                   "Carbon",NORMAL,.00018)
            m.beam(at(x,-.006,.0233),at(x+side*.004,.006,.0233),.0016,.00052,
                   paint,NORMAL,.00022)
    engrave(m,"FLOW",at(0.,0.,.0232),RIGHT,TOP,.0068,"Cool",15.,.20)
    for s in (-1.,1.):
        pad(s*.045,0.,.0232,.052,.0024,.00062,"Seal",.0004,.0002)
        for k in range(11):
            r=s*(HOME+k*TRAVEL*.1)
            large=k%5==0
            pad(r,(.007 if large else .009),.0233,.00128 if large else .00091,.007 if large else .0035,
                .0006,"Copper" if k==10 else "Cool" if large else "Ceramic",.0001,.0001)
        pad(s*.045,-.0078,.0234,.052,.0013,.0006,"Slate",.0002,.0002)
        for d in (-.0098,.0098):
            pad(s*.086,d,.0199,.0014,.004,.0012,"Carbon",.0003,.0002)
    for s in (-1.,1.):
        a=at(.1*s,-.001,.003)
        b=np.array((7.754,-s*.227,1.095))
        q=norm(b-a)
        up=norm(np.cross(-X,q))*s
        front=norm(np.cross(q,up))*s
        m.beam(a,b,.023,.036,"Carbon",front,.007)
        m.beam(a+front*.018,b+front*.019,.009,.008,"Steel",front,.002)
        for t in (.347,.84):
            c=(1.-t)*a+t*b+front*.022
            m.box(c,(.022,.031,.011),"Keel",.005,.002,(q,up,front))
            m.keeper(c+front*.006,front,.0041,"Steel")


def _pocket(m,s):
    """Recessed map tray and plug board on the tapered side walls."""
    n=norm((-.287,-s,-.481))
    v=norm(np.cross(Z,n))
    h=norm(np.cross(n,v))
    x=norm(v-.315*s*h)
    z=norm(np.cross(n,x))
    axes=(x,z,n)
    origin=np.array((7.713,s*(1.492-.287*.613+.481*.041),1.019))
    def at(u,v,d):
        return origin+x*u+z*v+n*d
    def pad(u,v,d,w,h,b,paint,clip=.006,edge=.001):
        m.box(at(u,v,d),(w,h,b),paint,clip,edge,axes)
    pad(0.,0.,.019,.379,.236,.060,"Keel",.023,.006)
    pad(0.,0.,.049,.347,.211,.012,"Slate",.014,.003)
    pad(0.,0.,.055,.334,.196,.014,"Carbon",.011,.003)
    for sign in (-1.,1.):
        for corner in (-1.,1.):
            m.keeper(at(.177*sign,.089*corner,.0495),n,.0064,"Steel")
    if s>0:
        # Faded courier postcard. The original image is a small construction
        # of cut coloured faces under a separate pair of spring clips.
        pad(-.017,.009,.063,.273,.181,.005,"Bronze",.003,.0004)
        pad(-.012,.003,.066,.274,.182,.005,"Ceramic",.003,.0004)
        pad(-.012,.019,.0686,.251,.124,.0012,"Wave",.001,.0003)
        m.face(disc(at(-.077,.044,.0694),n,.025,24),"Copper",n)
        m.face(disc(at(.051,.052,.0694),n,.010,16),"Ceramic",n)
        # Each mountain segment is convex even at a trough in the ridge.
        for j,(color,ridge) in enumerate((
                ("Steel",[.020,.029,.003,.021,.047,.032,.053,.016,.037,.029,.021,.027,.011]),
                ("Slate",[.014,.007,.027,.011,.008,.0,.018,.031,.021,.018,.003,.009,.031]),
                ("Keel",[.019,.002,-.013,-.019,-.007,.011,.001,-.018,-.013,-.005,.008,-.006,.0]))):
            points=[at(u,r,.0697+j*.00024) for u,r in zip(np.linspace(-.137,.113,len(ridge)),ridge)]
            for first,last in zip(points,points[1:]):
                m.face([first,last,last-z*(np.dot(last-origin,z)+.042),
                        first-z*(np.dot(first-origin,z)+.042)],color,n)
        for j in range(6):
            u=-.092+j*.039
            pad(u,-.026+.003*math.sin(j),.0706,.017,.001,.0004,"Bronze",.0002,.0001)
        mark(m,"ARDEN",at(.054,-.063,.0688),x,z,.018,"Keel",.13,.23)
        crest(m,at(-.086,-.063,.0688),x,z,.054,"Slate","Copper")
        for sign in (-1.,1.):
            d=.112*sign-.012
            pad(d,.091,.063,.023,.040,.018,"Keel",.004)
            pad(d,.081,.075,.017,.041,.007,"Steel",.003)
            pad(d,.076,.079,.013,.022,.003,"Slate",.003)
            m.keeper(at(d,.094,.079),n,.004,"Bronze")
        # Case tape trapped behind the photograph, folded at the end.
        pad(.146,.0,.067,.026,.167,.011,"Copper",.003)
        pad(.146,.015,.071,.022,.099,.008,"Ceramic",.003)
        for j in range(10):
            m.box(at(.146,.021+j*.004,.0754),(.017,.002 if j%3 else .0007,.0004),"Keel",basis=axes)
        mark(m,"07",at(.146,-.012,.0754),x,z,.009,"Keel",.13)
    else:
        # The cabin intercom and its stowed coiled line. Keep the cord
        # tight against the side and clear of the pilot animation.
        pad(-.078,.0,.063,.154,.159,.021,"Keel",.019,.003)
        pad(-.078,.004,.074,.143,.133,.011,"Seal",.014,.003)
        for j in range(11):
            width=.115-.003*(j-5)**2
            pad(-.078,.005+.009*(j-5),.080,width,.005,.005,"Slate",.002,.0007)
        for k in (-1.,1.):
            pad(-.078+.056*k,-.063,.079,.017,.009,.009,"Bronze",.003)
        mark(m,"COM",at(-.078,.085,.063),x,z,.013,"Steel",.16,.24)
        for sign in (-1.,1.):
            anchor=at(.032,.058*sign,.066)
            m.pipe(anchor-n*.007,anchor+n*.008,.034,"Slate",16)
            m.pipe(anchor+n*.008,anchor+n*.019,.027,"Steel",10)
            m.pipe(anchor+n*.018,anchor+n*.031,.023,"Seal",16)
            m.pipe(anchor+n*.03,anchor+n*.052,.018,"Copper",16)
            m.pipe(anchor+n*.051,anchor+n*.069,.014,"Carbon",16)
        steps=[at(.032,-.058,.13),at(.044,-.069,.148),at(.076,-.090,.143),
               at(.111,-.083,.119)]
        for k in range(111):
            angle=k*math.pi/5.
            steps.append(at(.121+.021*math.sin(angle),-.073+.146*k/110.,.099+.021*math.cos(angle)))
        steps+=[at(.096,.085,.135),at(.055,.078,.152),at(.033,.058,.132)]
        # Constant rail reference avoids twisting adjacent cross-sections.
        circles=[]
        for k,p in enumerate(steps):
            t=norm(steps[min(k+1,len(steps)-1)]-steps[max(k-1,0)])
            w=norm(np.cross(t,z))
            a=np.cross(t,w)
            circles.append([p+.00575*(math.cos(phi)*w+math.sin(phi)*a)
                            for phi in np.arange(8)*.25*math.pi])
        m.loft(circles,"Seal")
        for k in (-1.,1.):
            pad(.121,k*.043,.075,.054,.018,.025,"Slate",.004)
            pad(.121,k*.043,.128,.065,.012,.009,"Bronze",.003)
            for l in (-1.,1.):
                pad(.121+l*.031,k*.043,.101,.008,.012,.061,"Steel",.002)


def _duct(m, s):
    """Ram-air demister manifold on the forward face of the console."""
    # Pitch and break widths follow the two broad unswept facets on
    # the back of the optical cradle. All dimensions are in metres.
    edge = np.array((8.279,0.,.8635))
    pitch = (.8635-1.036)/(8.279-7.925)
    rake = norm(X+Z*pitch)
    crown = np.cross(rake,Y)

    def roof(x,y,z):
        return edge+(x-8.279)*(X+Z*pitch)+s*Y*y+crown*z

    # Cover and fluted outlet. The lower pair are folded flush over the
    # leading lip, where the duct fans out over the broadest pane.
    perimeter = ((7.941,.033),(7.941,.192),(7.963,.239),(8.211,.494),
                 (8.25,.494),(8.25,.066),(8.223,.033))
    m.plate([roof(x,y,.014) for x,y in perimeter],crown,.016,"Keel",.004)
    perimeter = ((7.975,.062),(7.975,.203),(8.205,.44),
                 (8.221,.44),(8.221,.087),(8.195,.062))
    m.plate([roof(x,y,.017) for x,y in perimeter],crown,.006,"Seal")
    for i in range(8):
        x=8.002+i*.027
        limit=.193+.027*i
        m.beam(roof(x,.085,.022),roof(x,limit,.022),.014,.012,
               "Slate" if i%3 else "Carbon",crown)
        m.face([roof(x+dx,y,.0287) for dx,y in
                ((-.004,.095),(.0,.095),(.0,limit),(-.004,limit))],"Steel",crown)
    a=roof(7.983,.239,.015)
    b=roof(8.193,.455,.015)
    m.beam(a,b,.012,.005,"Steel",crown)
    for f in (.08,.92):
        c=a+(b-a)*f
        m.box(c+crown*.002,(.028,.002,.005),"Bronze",basis=(Y,-rake,crown))
    # Ventilation grille and braided return on the near-vertical face.
    front = np.array((8.281,0.,.785))
    basis=(Y,Z,X)
    def at(y,z,d):
        return front+s*y*Y+z*Z+d*X
    m.box(at(.31,0.,.006),(.522,.132,.024),"Keel",.026,.004,basis)
    m.box(at(.315,0.,.018),(.431,.094,.012),"Carbon",.014,basis=basis)
    m.box(at(.316,.0,.025),(.405,.073,.003),"Seal",.011,basis=basis)
    for i in range(13):
        c=.13+.031*i
        p=at(c,.0,.029)
        m.beam(p-Z*.036,p+Z*.036+s*Y*.009,.013,.009,"Slate",X)
    m.beam(at(.122,.049,.023),at(.49,.049,.023),.008,.006,"Steel",X)
    m.beam(at(.151,-.051,.023),at(.28,-.051,.023),.006,.007,"Copper",X)
    for y in (.535,.084):
        m.face(disc(at(y,0.,.021),X,.011,8),"Steel",X)
        m.face(disc(at(y,0.,.0214),X,.0068,6),"Seal",X)

    # Return duct curves out to the upper deflector and secures the
    # airframe wiring. Its rubber end is captured beneath the outer cap.
    m.box(at(.739,.026,-.092),(.33,.165,.043),"Carbon",.026,.005,basis)
    m.box(at(.737,.044,-.069),(.268,.096,.014),"Keel",.021,basis=basis)
    for i in range(3):
        m.box(at(.756,.071-.024*i,-.058),(.161,.011,.015),"Slate",basis=basis)
    route=np.array([at(.521,-.019,.025),at(.538,-.034,.053),at(.577,-.037,.056),
                    at(.61,-.03,.032),at(.619,-.019,-.042),at(.628,.0,-.078)])
    m.loft([disc(v,route[min(i+1,5)]-route[max(i-1,0)],.0125,8)
            for i,v in enumerate(route)],"Bronze")
    for idx in (0,3):
        m.pipe(route[idx],route[idx]*.47+route[idx+1]*.53,.016,"Steel",8)


def _laminate(m):
    """Retaining strips at the sill and lower edge of the pressure glass."""
    # The transparent join between the front and shoulder panes crosses
    # the pilot's sight line. Keep hardware on the fixed jamb instead.
    for s in (-1.,1.):
        a=np.array((9.146,s*.62,.806))
        b=np.array((9.2,s*1.124,.754))
        up=norm(.49*X+Z)
        m.beam(a,b,.044,.033,"Seal",up,.005)
        m.beam(a+up*.016,b+up*.016,.026,.007,"Steel",up)
        m.beam(a+up*.019,a*.72+b*.28+up*.019,.022,.004,"Copper",up)
        for t in (.06,.95):
            m.keeper(a*(1.-t)+b*t+up*.021,up,.008,"Bronze")
    normal=norm(.7*X+Z)
    m.beam((9.138,-.64,.809),(9.138,.64,.809),.036,.028,"Seal",normal)
    m.beam((9.154,-.60,.818),(9.154,.60,.818),.012,.007,"Steel",normal)
    # Central receiver with a captive, inset serial plate.
    p=np.array((8.305,0.,.785))
    m.box(p,(.122,.136,.034),"Slate",.018,.006,(Y,Z,X))
    m.box(p+X*.018,(.099,.11,.006),"Carbon",.013,basis=(Y,Z,X))
    mark(m,"W7",p+X*.0213,Y,Z,.037,"Ceramic",.13,.181)
    m.box(p+X*.0213-Z*.032,(.069,.006,.003),"Copper",basis=(Y,Z,X))


def bridge():
    m=Mesh()
    _flow(m)
    _laminate(m)
    for s in (-1.,1.):
        _duct(m,s)
        _pocket(m,s)
    return m

