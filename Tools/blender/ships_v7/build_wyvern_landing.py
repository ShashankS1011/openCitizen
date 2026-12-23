"""The Wyvern's three independent landing assemblies.

The same six meshes fit the nose and the two main wells. The origin
is the neutral ground contact in metres. The shoe rocks about ANKLE_Z,
the bellows covers the moving seal, and two constant-length links share
one knee pin. Pivot dimensions are shared with SpaceLandingLeg.h.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .build_wyvern_refit import PALETTE, YARD, mark
    from .wyvern_refit_mesh import Glb, Mesh, disc, norm, ring
else:
    import wyvern_panelwork as pw
    from build_wyvern_refit import PALETTE, YARD, mark
    from wyvern_refit_mesh import Glb, Mesh, disc, norm, ring

OUTPUT = YARD / "wyvern_landing"
X, Y, Z = np.eye(3)
ANKLE_Z = .222
TOP_PIN_Z = .797
BASE_PIN_Z = .318
PIN_X = .148
LINK = .353
LOWER_SEAL = .366
UPPER_SEAL = .680
PIVOTS = {"ankle_z": ANKLE_Z, "top_pin_z": TOP_PIN_Z, "base_pin_z": BASE_PIN_Z,
          "pin_x": PIN_X, "link": LINK, "lower_seal": LOWER_SEAL, "upper_seal": UPPER_SEAL}


def race(m, c, axis, profile, paint, count=28):
    m.loft([disc(c+axis*z,axis,r,count) for z,r in profile],paint)


def axle(m, p, width, radius, paint="Steel", pin=True):
    w = width*.5
    r = radius
    race(m,p,Y,[(-w,.86*r),(-w+.004,r),(w-.004,r),(w,.86*r)],paint,18)
    if pin:
        for s in (-1,1):
            m.pipe(p+Y*(s*w),p+Y*(s*(w+.003)),r*.73,"Seal",12)
            m.keeper(p+Y*(s*(w+.003)),Y*s,r*.46,"Bronze",6)


def elbow(m, path, gauge, paint="Seal"):
    path=np.asarray(path)
    for a,b in zip(path[:-1],path[1:]):
        m.pipe(a,b,gauge,paint,10)
    for j,p in enumerate(path[1:-1],1):
        axis=norm(path[j+1]-path[j-1])
        m.pipe(p-axis*(gauge*.55),p+axis*(gauge*.55),gauge*1.11,paint,10)


def shoe():
    """Floating shoe with four sacrificial sole blocks and a double trunnion."""
    m=Mesh()
    for sx in (-1,1):
        for sy in (-1,1):
            # Inboard tread channels are recessed rather than painted on.
            p=X*(sx*.226)+Y*(sy*.182)
            m.loft([ring(p+Z*z,X,Y,w,h,cut) for z,w,h,cut in
                    ((.008,.386,.306,.054),(.024,.407,.325,.051),(.05,.407,.325,.062))],"Carbon")
            for j in range(7):
                t=p+X*((j-3)*.048)
                m.loft([ring(t+Z*z,X,Y,w,h,.012) for z,w,h in
                        ((0.,.033,.26),(.007,.041,.268),(.014,.041,.268))],"Seal")
    m.loft([ring(Z*z,X,Y,w,h,cut) for z,w,h,cut in
           ((.038,.841,.666,.083),(.057,.912,.745,.092),(.108,.912,.745,.092),(.122,.887,.722,.085))],"Keel")
    m.loft([ring(Z*z,X,Y,w,h,cut) for z,w,h,cut in
           ((.105,.877,.711,.068),(.125,.835,.671,.075),(.141,.754,.596,.066))],"Slate")
    m.box(Z*.145,(.667,.511,.013),"Carbon",.061,.004)
    race(m,Z*0.,Z,[(.145,.227),(.159,.211),(.166,.173)],"Steel")
    for s in (-1,1):
        q=Y*s
        d=-X*s
        p=q*.373+Z*.082
        m.plate(ring(p,d,Z,.671,.044,.009),q,.022,"Seal",.004)
        m.plate(ring(p+q*.003,d,Z,.630,.024,.006),q,.006,"Copper",.0015)
        for i in range(5):
            c=p+q*.004+d*((i-2)*.038-.19)
            m.face([c-d*.012-Z*.012,c-Z*.012,c+d*.021+Z*.012,c+d*.009+Z*.012],"Ceramic",q)
        pw.sign(m,"lift",p+q*.006+d*.187,d,Z,.026,"Ceramic",.09)
        # Rising cheeks and a dark elastomer shock ring under each bearing.
        a=q*.116+Z*ANKLE_Z
        cheek=[a+X*x+Z*z for x,z in [(-.174,-.071),(-.078,.036),(-.047,.062),
            (.047,.062),(.078,.036),(.174,-.071)]]
        m.plate(cheek,q,.046,"Keel",.006)
        m.plate(ring(a+q*.004,X,Z,.162,.096,.032),q,.012,"Slate",.004)
        m.pipe(a,a+q*.015,.055,"Seal",20)
        m.pipe(a+q*.015,a+q*.02,.048,"Bronze",20)
        m.keeper(a+q*.02,q,.024,"Steel",8)
        # Removable rail protecting the pressure indication.
        c=X*(s*.456)+Z*.083
        m.plate(ring(c+X*(s*.002),Y,Z,.46,.038,.008),X*s,.017,"Seal",.003)
        m.plate(ring(c+X*(s*.003),Y,Z,.173,.019,.005),X*s,.004,"Lock",.001)
        for sy in (-1,1):
            base=X*(s*.29)+Y*(sy*.215)
            m.box(base+Z*.151,(.146,.119,.029),"Wave",.021,.004)
            m.keeper(base+Z*.166,Z,.022,"Steel",6)
            for h in (-1,1):
                m.keeper(c+Y*(sy*(.157+.035*h))+X*(s*.003),s*X,.008,"Steel",6)
            ribs=ring(X*(s*.364)+Y*(sy*.112)+Z*.143,X,Y,.034,.107,.008)
            m.plate(ribs,Z,.034,"Bronze",.004)
            m.beam(X*(s*.107)+Y*(sy*.102)+Z*.174,
                   X*(s*.299)+Y*(sy*.196)+Z*.158,.029,.034,"Keel",cut=.007)
            for j in range(3):
                m.box(X*(s*(.184+.037*j))+Y*(sy*.282)+Z*.145,(.025,.035,.014),
                      "Copper" if j<2 else "Ceramic",.004,.003)
    axle(m,Z*ANKLE_Z,.246,.031,pin=False)
    return m


def piston():
    """The sliding leg, polished track and moving pressure collar."""
    m=Mesh()
    axle(m,Z*ANKLE_Z,.143,.066,"Slate",False)
    race(m,Z*0.,Z,[(.216,.055),(.275,.079),(.307,.102),(.345,.102),(.37,.083)],"Keel")
    race(m,Z*0.,Z,[(.345,.102),(.359,.116),(.365,.116),(.376,.111)],"Bronze")
    m.pipe(Z*.355,Z*.98,.064,"Steel",28)
    m.pipe(Z*.38,Z*.39,.068,"Carbon",28)
    for s in (-1,1):
        p=Y*(s*.101)+Z*.319
        m.plate(ring(p,X,Z,.085,.04,.005),Y*s,.012,"Copper",.002)
        for j in (-1,1):
            m.keeper(p+X*(j*.029),s*Y,.007,"Steel",6)
    # A fixed fork engages these ears through the pin on the lower link.
    a=X*PIN_X+Z*BASE_PIN_Z
    m.box(a-X*.052,(.122,.057,.068),"Slate",.012,.004)
    axle(m,a,.062,.04,"Keel",False)
    return m


def seal():
    """Thin folded boot at the bottom of the fixed hydraulic housing."""
    m=Mesh()
    h=UPPER_SEAL-LOWER_SEAL
    # The bottom third of the polished piston remains visible.
    profile=[(.088,.079),(.097,.09),(.105,.099)]
    for j in range(6):
        z=.11+j*(h-.112)/6.
        profile.extend([(z,.093),(z+.011,.11),(z+.018,.111),(z+.027,.093)])
    profile.extend([(h-.004,.1),(h+.008,.1)])
    race(m,Z*0.,Z,profile,"Seal",24)
    race(m,Z*0.,Z,[(.081,.076),(.088,.089),(.103,.089)],"Steel",24)
    race(m,Z*0.,Z,[(.098,.089),(.104,.091),(.108,.091)],"Copper",24)
    return m


def link():
    """One end fits between the ears of its twin on the common pin."""
    m=Mesh()
    axle(m,X*0.,.061,.043,"Keel",False)
    m.box(X*.056,(.113,.059,.066),"Slate",.012,.005)
    m.box(X*.068+Z*.034,(.06,.036,.012),"Copper",.006,.002)
    for s in (-1,1):
        q=Y*s
        # Leave a view through the link between load webs.
        a=X*.072+q*.013
        b=X*.158+q*.049
        m.beam(a,b,.031,.059,"Slate",cut=.006)
        m.plate([X*x+q*.067+Z*z for x,z in
                 ((.136,-.031),(.344,-.04),(.376,-.018),(.376,.018),(.344,.04),(.136,.031))],
                q,.031,"Keel",.004)
        m.plate(ring(q*.068+X*.229,X,Z,.132,.039,.012),q,.009,"Wave",.003)
        m.plate(ring(q*.069+X*.229,X,Z,.102,.014,.004),q,.003,"Bronze",.001)
        axle(m,X*LINK+q*.052,.038,.045,"Slate",False)
        m.keeper(X*LINK+q*.074,q,.019,"Steel",8)
    axle(m,X*LINK,.143,.023,"Steel",False)
    return m


def yoke():
    """Upper casing, oil return, cautions and fixed hull pivot."""
    m=Mesh()
    race(m,Z*0.,Z,[(.664,.125),(.683,.149),(.741,.149),(.837,.153),
                    (1.123,.189),(1.212,.201),(1.288,.169)],"Keel")
    race(m,Z*0.,Z,[(.673,.129),(.685,.155),(.707,.155),(.712,.151)],"Steel")
    race(m,Z*0.,Z,[(.731,.156),(.753,.156),(.759,.151)],"Copper")
    race(m,Z*0.,Z,[(.891,.166),(.907,.18),(.955,.181),(.969,.173)],"Bronze")
    # Chassis bearing and load-carrying cradles. Keep the width inside the
    # nose well all the way from the exposed foot to the top spindle.
    axle(m,Z*1.226,.397,.146,"Slate")
    m.box(Z*1.307,(.333,.493,.096),"Keel",.056,.008)
    for s in (-1,1):
        q=Y*s
        d=-X*s
        n=Z*TOP_PIN_Z+X*PIN_X+q*.053
        axle(m,n,.04,.047,"Slate",False)
        m.keeper(n+q*.023,q,.019,"Steel",8)
        m.box(n-X*.042,(.109,.04,.078),"Keel",.011,.007)
        # External bracing passes just clear of the knee linkage.
        m.beam(X*.052+q*.123+Z*.806,X*.113+q*.196+Z*1.26,.064,.083,"Slate",cut=.012)
        m.beam(X*(-.069)+q*.124+Z*.822,X*(-.146)+q*.195+Z*1.26,.079,.069,"Keel",cut=.01)
        c=q*.187+Z*.997
        shape=[c+d*x+Z*z for x,z in [(-.137,.084),(-.081,.141),(.091,.141),
            (.125,.105),(.093,-.136),(.071,-.158),(-.073,-.158),(-.104,-.117)]]
        m.plate(shape,q,.047,"Wave",.007)
        m.plate(ring(c+q*.007+Z*.036,d,Z,.169,.148,.021),q,.014,"Keel",.004)
        m.plate(ring(c+q*.012+Z*.045,d,Z,.132,.089,.012),q,.016,"Slate",.003)
        pw.latch(m,c+q*.012+Z*.045,d,Z,.092)
        m.plate(ring(c+q*.004-Z*.086,d,Z,.159,.055,.012),q,.016,"Copper",.002)
        for a in (-1,1):
            m.keeper(c+q*.005-Z*.086+X*(a*.06),q,.011,"Steel",6)
        a=q*.229+Z*1.227
        m.pipe(a-q*.065,a,.113,"Keel",24)
        m.pipe(a,a+q*.012,.091,"Steel",20)
        m.pipe(a+q*.012,a+q*.022,.072,"Seal",20)
        m.keeper(a+q*.023,q,.042,"Bronze",8)
        for j in range(5):
            t=j*math.tau/5.
            m.keeper(a+q*.001+(math.sin(t)*X+math.cos(t)*Z)*.101,q,.009,"Steel",6)
        # A supply line snakes out from behind the clevis and steps into
        # the spring chamber. Rigid fittings remain with the casing.
        for i in range(2):
            sy=(.088+.046*i)*s
            path=[(-.12,sy,1.16),(-.218,sy,1.114),(-.268-.023*i,sy,1.036),
                  (-.27-.023*i,sy,.841),(-.227-.019*i,sy,.769),(-.116,sy*.64,.736)]
            elbow(m,path,.014 if i else .018,"Carbon" if i else "Seal")
            for b in (0,5):
                start=np.asarray(path[b])
                vector=norm(np.asarray(path[1 if b==0 else 4])-start)
                radius=.021 if i else .026
                race(m,start,vector,[(.0,radius*.83),(.008,radius),(.042,radius)],"Bronze",8)
                m.pipe(start+vector*.028,start+vector*.035,radius*1.075,"Steel",10)
        m.box(X*(-.26)+q*.106+Z*.939,(.113,.106,.029),"Steel",.015,.002)
        p=X*(-.32)+q*.106+Z*.938
        m.keeper(p,-X,.011,"Bronze",6)
        for j in (-1,1):
            m.keeper(X*(j*.134)+q*.2+Z*1.357,Z,.017,"Steel",6)
    # A real, protected work light faces along the flight line.
    p=X*.208+Z*1.069
    m.box(p-X*.036,(.102,.282,.147),"Keel",.019,.005)
    m.plate(ring(p+X*.023,Y,Z,.237,.11,.032),X,.021,"Slate",.008)
    for s in (-1,1):
        base=p+X*.026+Y*(s*.052)
        m.pipe(base-X*.011,base+X*.01,.044,"Seal",24)
        m.pipe(base+X*.01,base+X*.017,.036,"Steel",24)
        m.pipe(base+X*.017,base+X*.018,.029,"Lamp",20)
    return m


def door():
    """A flush port leaf. The opposite leaf turns around its vertical.

    The original position and axle of each trunnion are unchanged. The
    inner surface stays below the shoe after the oleo has folded home.
    """
    m=Mesh()
    c=Y*(-.269)
    m.box(c-Z*.02,(1.184,.534,.046),"Carbon",.024,.004)
    m.box(c-Z*.046,(1.16,.499,.043),"Keel",.034,.005)
    m.box(c-Y*.26-Z*.016,(1.122,.019,.026),"Seal",.005,.003)
    # Sun-facing belly and recessed maintenance cartridge.
    w=c-Z*.071+Y*.02
    m.plate(ring(w,X,Y,1.098,.389,.044),-Z,.026,"Slate",.007)
    m.plate(ring(w-Z*.007,X,Y,1.068,.362,.046),-Z,.021,"Keel",.006)
    m.plate(ring(w-Z*.014+X*.102,X,Y,.773,.314,.042),-Z,.019,"Wave",.007)
    for s in (-1,1):
        cap=w-Z*.019+Y*(s*.108)+X*.166
        m.plate(ring(cap,X,Y,.567,.018,.005),-Z,.009,"Steel",.001)
        for t in (-1,1):
            m.keeper(w-Z*.015+X*(s*.499)+Y*(t*.139),-Z,.013,"Steel",6)
    m.plate(ring(w-Z*.024+X*.228,X,Y,.325,.152,.019),-Z,.019,"Seal",.003)
    m.plate(ring(w-Z*.027+X*.228,X,Y,.298,.13,.016),-Z,.012,"Slate",.003)
    pw.latch(m,w-Z*.029+X*.228,-X,Y,.128)
    pw.port(m,w-Z*.016-X*.145,-X,Y,.030)
    # Directional chevrons straddle the lighter removable hatch.
    for u in range(3):
        p=w-Z*.011-X*(.456-u*.051)
        for s in (-1,1):
            m.face([p-X*.013,p+X*.016,p+X*.065+Y*(s*.139),p+X*.036+Y*(s*.139)],
                   "Ceramic" if u==2 else "Copper",-Z)
    for i in range(13):
        p=c+X*((i-6)*.08)-Y*.22-Z*.069
        m.plate(ring(p,X,Y,.072,.015,.004),-Z,.015,"Copper" if i%4!=2 else "Bronze",.002)
    # Three hinge knuckles and a visible torsion rail, exposed when open.
    a=Y*(-.033)-Z*.021
    m.pipe(a-X*.575,a+X*.575,.023,"Steel",12)
    for j in (-1,0,1):
        t=a+X*(j*.418)
        m.pipe(t-X*.078,t+X*.078,.036,"Keel",16)
        for s in (-1,1):
            m.pipe(t+X*(s*.071),t+X*(s*.087),.037,"Bronze",14)
        p=c+X*(j*.416)
        m.box(p+Z*.008,(.103,.419,.027),"Slate",.021,.004)
        for s in (-1,1):
            m.keeper(p+Y*(s*.149)+Z*.022,Z,.014,"Steel",6)
    for s in (-1,1):
        p=c+X*(s*.209)
        m.plate(ring(p+Z*.007,X,Y,.254,.316,.042),Z,.015,"Seal",.002)
        m.plate(ring(p+Z*.015,X,Y,.215,.278,.038),Z,.013,"Keel",.004)
        for i in range(4):
            m.box(p+X*((i-1.5)*.038)+Z*.017,(.016,.17,.012),"Carbon",.005,.002)
    return m


def build(output=OUTPUT):
    report={"palette":PALETTE,"pivots_m":PIVOTS,"meshes":{}}
    output=Path(output)
    output.mkdir(exist_ok=True,parents=True)
    for part in (yoke,piston,shoe,seal,link,door):
        index="landing_"+part.__name__
        name="wyvern_"+index
        doc=Glb()
        stats=part().add_to(doc,name,PALETTE)
        if len(doc.slots)>12:
            raise ValueError(f"{name} exceeds the material budget")
        filename=name+".glb"
        doc.write(output/filename)
        stats.update(filename=filename,triangles=doc.triangles(),slots=len(doc.slots))
        report["meshes"][index]=stats
        print(f"{filename}  {stats['triangles']:,} triangles  {len(doc.slots)} slots")
    (output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    build(parser.parse_args().output)
