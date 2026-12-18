"""Wyvern port navigator. Hull metres, nose +X, port +Y, up +Z.
The station uses another instance of the captain's swivel chair. Relocate
the wrap-around console and original floor pedestal above the knee space,
then support the console on the port wall. The lower screen hinge travels
from upright at 8 degrees to flat at 90 degrees about the local Y axis.
"""
from __future__ import annotations

import math
import numpy as np

if __package__:
    from .wyvern_refit_mesh import Glb, Mesh, norm, ring
else:
    from wyvern_refit_mesh import Glb, Mesh, norm, ring

X, Y, Z = np.eye(3)
CHAIR = np.array((5.55, .76, 0.))
HINGE = np.array((6.116, .895, 1.122))
GLASS = np.array((-.0242, 0., .168))
SIZE = (.418, .236)
OPEN = 8.
CLOSED = 90.


def _plinth(hull: Glb, primitive: dict, low, high, origin, centre, scale, count: int):
    ids = primitive["attributes"]
    points = hull.read(ids["POSITION"])
    # The airframe is one level above the station nodes in the old
    # blueprint. Preserve its orientation and every shared material ID.
    at = (points[:, (0, 2, 1)]*(1., -1., 1.)).astype(float)
    take = ((at>=low) & (at<=high)).all(axis=1)
    tris = take[hull.read(primitive["indices"]).reshape(-1, 3)]
    if tris.all(axis=1).sum()!=count or (tris.any(axis=1)!=tris.all(axis=1)).any():
        raise ValueError("Check the original navigator plinth against the V7 cockpit")
    for name in ("POSITION","NORMAL","TANGENT"):
        if name not in ids:
            continue
        data = hull.read(ids[name]).copy()
        if name=="POSITION":
            p = (at[take]-origin)*scale+centre
            data[take,:3] = p[:, (0, 2, 1)]*(1.,1.,-1.)
        else:
            a = np.asarray(scale)[[0,2,1]]
            rotated = data[take,:3]*(1./a if name=="NORMAL" else a)
            data[take,:3] = rotated/np.linalg.norm(rotated,axis=1)[:,None]
        ids[name] = hull.add(data,name)


def install(hull: Glb, chair: Glb):
    nodes = {n["name"]:n for n in hull.doc["nodes"]}
    seat = nodes["wyv7_copilot_seat"]
    panel = nodes["wyv7_copilot_mfd"]
    top = nodes["wyvern_v7_airframe"]
    if (not np.allclose(seat["translation"],(CHAIR[0],0.,-CHAIR[1]))
            or not np.allclose(seat["rotation"],(0.,-math.sqrt(.5),0.,math.sqrt(.5)))
            or not np.allclose(panel["scale"],(.523,.76,.72))
            or not np.allclose(panel["translation"],(6.12,-.08,-.906))
            or "mesh" in nodes["wyv7_pilot_seat"]):
        raise ValueError("Expected the split Wyvern pilot chair and its unmodified navigator counterpart")
    before = hull.triangles()
    del seat["mesh"]
    if before!=hull.triangles()+chair.triangles():
        raise ValueError("Navigator and pilot no longer use the same source geometry")
    panel.update(translation=[6.352,.721,-.837],rotation=[0.,-math.sqrt(.5),0.,math.sqrt(.5)],
                 scale=[.375,.261,.354])
    meshes = hull.doc["meshes"][top["mesh"]]["primitives"]
    prim = {hull.doc["materials"][p["material"]]["name"]:p for p in meshes}
    _plinth(hull,prim["WYV7_ty_int_frame_dark"],
            (5.959,.599,-.001),(6.541,1.041,.881),
            (6.25,.82,.44),(6.353,.837,.708),(.641,1.6,.044),380)
    _plinth(hull,prim["WYV7_ty_ui_mfd"],
            (5.935,.649,.632),(5.985,.991,.848),
            (5.96,.82,.74),(6.125,.837,.794),(.31,.85,.47),2)
    return {"floor_m":CHAIR.tolist(),"hinge_m":HINGE.tolist(),"screen_centre_m":GLASS.tolist(),
            "size_m":list(SIZE),"open_deg":OPEN,"park_deg":CLOSED,
            "reused_triangles":chair.triangles()}


def _plate(m,p,w,h,d,paint,cut=.007,edge=.002,right=-Y,up=Z):
    m.plate(ring(p,right,up,w,h,cut),np.cross(right,up),d,paint,edge)


def _pipe(m,points,r,paint):
    for a,b in zip(points[:-1],points[1:]):
        m.pipe(a,b,r,paint,12)
        v = norm(np.array(b)-a)
        m.pipe(np.array(a)-v*.005,np.array(a)+v*.009,r*1.33,"Bronze",10)


def _map_light(m,mark):
    # A narrow cantilever under the port arch, high and outboard of
    # the turning head. The louvres shade the lamp from the pilot while
    # its inclined face illuminates the reader, sleeves and navigator.
    pivot=np.array((6.029,1.324,1.554))
    _plate(m,pivot,.137,.153,.144,"Keel",.017,.004,X)
    _plate(m,pivot-.008*Y,.108,.122,.037,"Slate",.012,.003,X)
    for side in (-1.,1.):
        for t in (-1.,1.):
            m.keeper(pivot-.009*Y+.039*X*side+.045*Z*t,-Y,.008,"Steel",8)
    outer=pivot-.016*X-.031*Y
    inner=np.array((5.979,.794,1.589))
    m.pipe(outer-.036*X,outer+.036*X,.039,"Bronze",16)
    m.keeper(outer+.038*X,X,.023,"Steel",10)
    m.beam(outer,inner,.039,.049,"Carbon",Z,.007)
    m.beam(outer+.019*Z,inner+.019*Z,.043,.021,"Slate",Z,.004)
    m.pipe(outer+.016*X,inner+.016*X,.008,"Steel",10)
    for t in (.15,.78):
        p=outer*(1.-t)+inner*t
        m.box(p,(.054,.031,.068),"Keel",.009,.002)
        m.keeper(p+.027*X,X,.008,"Bronze",8)
    c=np.array((5.986,.723,1.572))
    n=norm(-.64*X-Z)
    up=np.cross(n,Y)
    m.box(c,(.252,.095,.054),"Keel",.019,.006,(Y,up,n))
    for s in (-1.,1.):
        m.box(c+.118*Y*s,(.024,.098,.062),"Slate",.009,.003,(Y,up,n))
        m.keeper(c+.131*Y*s,Y*s,.013,"Steel",10)
    _plate(m,c+.032*n,.218,.068,.018,"Seal",.011,.003,Y,up)
    _plate(m,c+.034*n,.197,.043,.009,"Lamp",.008,.001,Y,up)
    for i in range(6):
        p=c+.042*n+Y*(i-2.5)*.032
        m.beam(p-.027*up, p+.027*up, .004,.018,"Carbon",n)
    # The pilot sees the inboard lip of this lamp. Put the number on
    # that face, with its baseline above the louvers. A thin edge of the
    # same diffuser carries light around the bend of the housing.
    q=c+.049*up
    _plate(m,q,.204,.045,.005,"Slate",.009,.001,Y,-n)
    _plate(m,q+.0016*up,.181,.032,.004,"Seal",.005,.001,Y,-n)
    mark(m,"P02",q+.0023*up-.048*Y,Y,-n,.022,"Ceramic",.155,.18)
    for i in range(8):
        e=q+(.002+.0107*i)*Y+.0032*up
        _plate(m,e,.008,.008,.003,"Lamp",.001,.0007,Y,-n)
    for side in (-1.,1.):
        m.keeper(q+.096*side*Y+.0008*up,up,.0048,"Steel",8)
        a=c+.074*side*Y-.0273*n
        _plate(m,a,.052,.067,.006,"Slate",.008,.0016,Y,-up)
        m.keeper(a-.0005*n,-n,.007,"Bronze",10)
    # Axially adjustable field stop, with ticks on the metal barrel.
    a=c-.128*Y-.002*n
    m.pipe(a-.011*Y,a-.002*Y,.021,"Seal",18)
    m.pipe(a-.015*Y,a-.009*Y,.0154,"Copper",18)
    m.pipe(a-.018*Y,a-.014*Y,.0144,"Keel",18)
    for i in range(12):
        u=math.tau*i/12.
        b=(math.cos(u)*n+math.sin(u)*up)
        m.face(ring(a-.0183*Y+b*.0116,b,np.cross(Y,b),.004,.0018),"Lamp" if i==7 else "Steel",-Y)
    m.keeper(a-.0184*Y,-Y,.007,"Steel",10)


def base(mark):
    m=Mesh()
    _map_light(m,mark)
    # Bolted swivel bearing. The second instance of the flight chair has
    # the same bearing height and a separate sweep, clear of both aisles.
    for r,z0,z1,finish in ((.186,.004,.018,"Carbon"),(.175,.014,.032,"Slate"),
                            (.129,.021,.046,"Seal"),(.097,.041,.067,"Bronze"),
                            (.081,.059,.107,"Steel")):
        m.pipe(CHAIR+Z*z0,CHAIR+Z*z1,r,finish,32)
    for i in range(12):
        phi=i*math.pi/6
        v=math.cos(phi)*X+math.sin(phi)*Y
        m.keeper(CHAIR+v*.152+Z*.032,Z,.012,"Steel",8)
    for i in range(5):
        phi=(-.5+i/4)*math.pi*.53
        v=math.cos(phi)*X+math.sin(phi)*Y
        m.beam(CHAIR+Z*.018+v*.187,CHAIR+Z*.018+v*.211,.006,.008,
               "Copper" if i%2==0 else "Steel",Z,.002)

    for side in (-1.,1.):
        o=CHAIR+X*(side*.125)-Y*.0545
        m.box(o+Z*.018,(.069,.397,.028),"Carbon",.012,.003)
        m.box(o+Z*.033,(.041,.358,.017),"Slate",.006,.002)
        m.box(o+Z*.044,(.014,.331,.012),"Bronze",.002,.001)
        for d in (-1.,1.):
            m.keeper(o+Z*.033+Y*.184*d,Z,.008,"Steel",8)
    # Paired wall cleats carry the underside of the original console.
    for x in (6.245,6.476):
        p=np.array((x,1.139,.544))
        _plate(m,p,.119,.407,.087,"Slate",.024,.003,X)
        _plate(m,p-.006*Y,.082,.365,.016,"Keel",.012,.002,X)
        for s in (-1.,1.):
            m.keeper(p-.006*Y+s*.152*Z,-Y,.013,"Steel",10)
        m.beam((x,1.153,.635),(x,.558,.635),.081,.082,"Keel",Z,.008)
        m.beam((x,1.125,.442),(x,.777,.607),.049,.067,"Slate",Z,.008)
        m.pipe((x,1.098,.509),(x,.819,.618),.012,"Steel",10)
        for y,z in ((1.111,.444),(.754,.615),(.572,.635)):
            q=np.array((x,y,z))
            m.pipe(q-.052*X,q+.052*X,.025,"Bronze",14)
            m.keeper(q-.054*X,-X,.017,"Keel",8)
    m.box((6.371,.835,.683),(.377,.722,.044),"Seal",.036,.004)
    m.box((6.351,.837,.710),(.395,.713,.026),"Slate",.028,.004)
    for s in (-1.,1.):
        y=.837+s*.333
        m.box((6.301,y,.719),(.405,.032,.037),"Steel",.009,.003)
        q=np.array((6.326,y,.926))
        m.box(q,(.176,.056,.091),"Carbon",.013,.005)
        m.beam(q+.024*X,q-.17*X+.106*Z,.045,.067,"Slate",Z,.009)
        m.beam(q+.032*X,q-.113*X+.106*Z,.018,.02,"Bronze",Z,.004)

    # Floating dash. Inboard cheek is kept above thigh level.
    p=np.array((6.344,.837,1.036))
    m.box(p,(.429,.618,.03),"Carbon",.029,.005)
    m.box(p+.015*Z,(.422,.594,.021),"Slate",.027,.003)
    m.box(p+.026*Z,(.327,.437,.017),"Seal",.014,.002)
    # Offset the tablet toward its operator's port side. Both faces of
    # the reader clear the folded footwell and the pilot's rear sightline.
    m.box(p+.283*Y,(.426,.113,.045),"Keel",.011,.003)
    m.box(p+.313*Y+.022*Z,(.395,.055,.012),"Slate",.009,.002)
    for s in (-1.,1.):
        q=p+Y*.264*s
        m.box(q+.027*Z,(.269,.028,.021),"Keel",.011,.003)
        m.box(q+.039*Z,(.216,.017,.007),"Bronze",.007,.002)
        for sx in (-1.,1.):
            m.keeper(q+X*.165*sx+.026*Z,Z,.016,"Steel",10)
        a=HINGE+Y*.269*s
        # Narrow outboard fork leaves the tablet's projecting hinge ear
        # clear of the brace for the last few degrees before stowage.
        joint=a+Y*.019*s
        m.beam(joint-X*.008,joint+X*.076-.079*Z,.04,.069,"Keel",Z,.008)
        m.pipe(a-Y*.039,a+Y*.039,.035,"Slate",22)
        m.pipe(a-Y*.044,a+Y*.044,.022,"Bronze",18)
        m.keeper(a+Y*.045*s,Y*s,.017,"Steel",8)
        m.box(a-.035*X,(.01,.035,.007),"Lock",.001,.001)
    # Angled text window and bottom edge of the thermal screen.
    q=np.array((6.126,.837,.794))
    _plate(m,q,.343,.141,.022,"Slate",.015,.004)
    _plate(m,q-.001*X,.311,.115,.005,"Seal",.008,.001)
    for s in (-1.,1.):
        a=HINGE+Y*.177*s
        _pipe(m,[a-.031*Z,a+.071*X-.071*Z,a+.221*X-.071*Z],.011,"Seal")
    # Low foot cups beneath the worktop with a centre drainage channel.
    for s in (-1.,1.):
        q=np.array((6.111,.759+s*.132,.017))
        m.box(q,(.31,.187,.027),"Carbon",.027,.005)
        m.box(q+.013*Z,(.294,.171,.027),"Slate",.022,.004)
        for i in range(6):
            a=q+X*((i-2.5)*.041)+Z*.03
            m.box(a,(.023,.143,.012),"Seal",.007,.003)
        for d in (-1.,1.):
            m.keeper(q+X*.115*d+.027*Z+Y*.077*s,Z,.007,"Steel",8)
    q=np.array((6.314,.492,.789))
    _plate(m,q,.339,.156,.021,"Keel",.017,.003,X)
    _plate(m,q-.002*Y,.298,.121,.01,"Carbon",.011,.003,X)
    mark(m,"NAV / P02",q-.003*Y+Z*.022,X,Z,.029,"Ceramic")
    for i in range(6):
        u=q+X*((i-2.5)*.041)-Z*.027
        m.box(u-Y*.004,(.027,.013,.023),"Slate",.003,.001)
        m.box(u-Y*.011,(.018,.012,.011),"Lock" if i==0 else "Cool",.002,.001)
    for s in (-1.,1.):
        m.keeper(q+X*.157*s-Y*.002,-Y,.008,"Bronze",8)
    return m


def screen(mark, crest):
    m=Mesh()
    # A carry-case profile with mountable screen, a sealed edge gasket,
    # cooling fins at rear, separate journal ears and an over-centre catch.
    c=GLASS
    _plate(m,c+.032*X,.519,.315,.018,"Slate",.035,.005)
    _plate(m,c+.011*X,.511,.304,.029,"Keel",.031,.005)
    _plate(m,c+.006*X,.494,.289,.014,"Seal",.028,.003)
    _plate(m,c+.003*X,.45,.258,.008,"Bronze",.014,.002)
    _plate(m,c+.001*X,.442,.251,.009,"Keel",.011,.002)
    _plate(m,c+.0005*X,.42,.238,.007,"Carbon",.005,.002)
    # Raised soft gasket around the active surface. Keep two millimetres
    # to the live reader at the lip, even beside the side keys.
    m.sleeve([ring(c+X*x,-Y,Z,w,h,.008) for x,w,h in (
                 (.002,.438,.248), (-.003,.438,.248), (-.004,.436,.246))],
             [ring(c+X*x,-Y,Z,w,h,.005) for x,w,h in (
                 (.002,.423,.240), (-.003,.423,.240), (-.004,.425,.242))], "Seal")
    for s in (-1.,1.):
        p=c+Y*.238*s
        for t in (-1.,1.):
            q=p+Z*.119*t
            m.keeper(q+.004*X,-X,.008,"Steel",10)
            m.keeper(c+X*.05+Y*.19*s+Z*.123*t,X,.008,"Bronze",8)
        for i in range(4):
            q=p+Z*((i-1.5)*.052)
            _plate(m,q,.026,.041,.009,"Slate",.006,.002)
            _plate(m,q-X*.002,.022,.035,.003,"Carbon",.005,0.)
            if s>0.:
                m.face(ring(q-X*.0027,-Y,Z,.013,.015,.003),"Cool" if i==2 else "Steel",-X)
            else:
                mark(m,str(i+1),q-X*.0028,-Y,Z,.017,"Ceramic",.167)
        m.box(p+X*.014,(.031,.039,.056),"Slate",.004,.001)
        a=Y*.187*s
        m.pipe(a-Y*.052,a+Y*.052,.025,"Keel",20)
        m.pipe(a-Y*.041,a+Y*.041,.0265,"Slate",18)
        m.box(a+Z*.028,(.035,.067,.049),"Slate",.009,.003)
        m.keeper(a-X*.018+Z*.027,-X,.007,"Bronze",8)
        for t in (-1.,1.):
            q=Y*(.168*s)+Z*(.301 if t>0. else .035)
            _plate(m,q-.019*X,.065,.007,.005,"Copper" if t>0. else "Cool",.002,.001)
    p=c+Z*.133+.001*X
    mark(m,"NAVIGATOR",p,-Y,Z,.013,"Ceramic",.124)
    _plate(m,c+.053*X,.352,.204,.011,"Keel",.021,.002,Y)
    def patch(y,z,x,w,h,paint,cut=0.):
        m.face(ring(c+Y*y+Z*z+X*x,Y,Z,w,h,cut),paint,X)
    # Grilles share a black recess. Each louver has a folded lip, a
    # bright bevel and a dark return. Leave the individual slots open.
    for s in (-1.,1.):
        patch(.135*s,.002,.0534,.059,.172,"Seal",.006)
        patch(.102*s,.001,.0536,.003,.148,"Bronze")
        for k in range(9):
            a=c+X*.053+Y*s*.135+Z*((k-4)*.018+.002)
            v=a+.0068*X-.003*Z
            for lo,hi,key in ((v+.002*Z,a+.006*Z,"Steel"),(v,v+.002*Z,"Slate"),(a-.005*Z,v,"Carbon")):
                m.face([lo-.024*Y,lo+.024*Y,hi+.024*Y,hi-.024*Y],key,X)
            for hand in (-Y,Y):
                m.face([q+hand*.024 for q in (v,v+.002*Z,a+.006*Z,a-.005*Z)],"Carbon",hand)
    # Centre boss conceals the reader's electronics. Registration is
    # engraved on a separate brass service tag screwed over the lower lip.
    _plate(m,c+.055*X+.028*Z,.174,.115,.006,"Carbon",.019,.0016,Y)
    _plate(m,c+.056*X+.028*Z,.159,.103,.003,"Wave",.015,.0005,Y)
    _plate(m,c+.0567*X+.028*Z,.133,.082,.002,"Keel",.017,.00045,Y)
    crest(m,c+.057*X+.026*Z,Y,Z,.114,"Ceramic","Copper")
    for s in (-1.,1.):
        patch(s*.055,.070,.0562,.022,.002,"Copper")
        patch(s*.055,-.014,.0562,.022,.002,"Copper")
        for side in (-1.,1.):
            a=c+.055*X+s*.077*Y+(.029+side*.040)*Z
            m.keeper(a,X,.004,"Steel",6)
    _plate(m,c+.0539*X-.064*Z,.171,.049,.0021,"Seal",.006,.0007,Y)
    _plate(m,c+.0548*X-.063*Z,.164,.043,.002,"Bronze",.005,.0006,Y)
    patch(-.024,-.063,.0553,.106,.035,"Keel",.002)
    mark(m,"TY / 07",c+X*.0565-Z*.063-.024*Y,Y,Z,.016,"Ceramic",.143,.15)
    for i,w in enumerate((1,3,2,1,3,1,1,2,3,1)):
        patch(.037+i*.004,-.063,.0554,w*.0009,.021,"Seal")
    for s in (-1.,1.):
        m.keeper(c+.053*X+s*.091*Y-.063*Z,X,.005,"Bronze",8)
    # The pilot sees the *back* of this instrument. Expose its lock
    # colour, cable grip, twin heat sinks and the case's serial plate.
    t=c+X*.053+Z*.122
    _plate(m,t,.305,.036,.011,"Keel",.009,.003,Y)
    _plate(m,t+.003*X,.233,.024,.006,"Seal",.006,.001,Y)
    mark(m,"P02",t+.004*X-.072*Y,Y,Z,.016,"Ceramic")
    _plate(m,t+.005*X+.037*Y,.122,.009,.004,"Lock",.002,.001,Y)
    for s in (-1.,1.):
        edge=s*Y
        patch(.195*s,.0,.051,.005,.206,"Carbon")
        for k in range(4):
            # Index the cover at the cable end. Opposing teeth meet
            # when the chassis and gland both sit flush.
            h=-.021+k*.014
            for sign in (-1.,1.):
                a=c+.0537*X+edge*(.195+.008*sign)+Z*h
                m.face([a+Y*u+Z*(v+s*sign*.58*u) for u,v in (
                    (-.006,-.003),(.006,-.003),(.006,.003),(-.006,.003))],"Copper",X)
        for h in (-.068,.068):
            a=c+.053*X+edge*.212+h*Z
            _plate(m,a,.041,.103,.012,"Keel",.007,.002,Y)
            m.keeper(a+.001*X+.027*Z,X,.01,"Steel",10)
            patch(.212*s,h-.015,.056,.014,.034,"Seal",.003)
            patch(.212*s,h-.015,.057,.005,.019,"Bronze",.001)
        a=c+.051*X+edge*.239
        for n in (-1.,1.):
            r=a+n*.053*Z
            m.box(r,(.017,.013,.023),"Seal",.003,.002)
            m.keeper(r+.009*X,X,.005,"Steel",8)
        m.pipe(a-.055*Z,a+.055*Z,.006,"Copper",12)
        m.pipe(a-.04*Z,a+.04*Z,.007,"Seal",14)
        a=c+.053*X+edge*.114-.118*Z
        _plate(m,a,.113,.022,.007,"Carbon",.004,.001,Y)
        for j in range(5):
            patch(.114*s+(j-2)*.018,-.118,.0554,.008,.011,"Slate" if j!=3 else "Steel",.001)
    # Knurled hinge catch. Keep everything within the original 37.4 mm
    # operating envelope when the unit swings down onto the writing pad.
    a=c+.053*X-.118*Z
    _plate(m,a,.079,.032,.009,"Seal",.006,.001,Y)
    _plate(m,a+.003*X,.053,.022,.006,"Bronze",.005,.001,Y)
    for j in range(7):
        patch((j-3)*.006,-.118,.057,.002,.017,"Keel")
    for s in (-1.,1.):
        m.keeper(a+.033*Y*s,X,.004,"Steel",6)
    m.pipe((0.,-.259,0.),(0.,.259,0.),.017,"Steel",20)
    return m
