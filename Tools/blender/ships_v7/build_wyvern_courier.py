"""Portable ship's kit with two recessed grips and a roller carriage.

The box is centred on its collision solid. The carriage local origin
is the centre of its feet, on the top rail. All dimensions are metres.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

if __package__:
    from . import wyvern_panelwork as pw
    from .build_wyvern_cabin import _panel, _serial
    from .build_wyvern_refit import PALETTE, YARD, crest, mark
    from .wyvern_refit_mesh import Glb, Mesh, disc, ring
else:
    import wyvern_panelwork as pw
    from build_wyvern_cabin import _panel, _serial
    from build_wyvern_refit import PALETTE, YARD, crest, mark
    from wyvern_refit_mesh import Glb, Mesh, disc, ring

X, Y, Z = np.eye(3)
OUTPUT = YARD / "wyvern_courier"
SIDES = (-1., 1.)
WIDTH = .574
DEPTH = .424
HEIGHT = .384
GRIP = .260
GRIP_Z = .080
DOCK = (-3.178, .882, 1.258)
TRAY_Y = .793
BASE_HEIGHT = .023
CARRIAGE_HEIGHT = .024
STROKE = .245


def _carry_rails(m):
    """The straight part in the middle of each bow is the IK anchor."""
    for s in SIDES:
        out = s * Y
        hand = out * GRIP + Z * GRIP_Z
        for t in SIDES:
            p = hand + X * (.107 * t)
            heel = p - out * .064
            _panel(m, heel, .086, .128, .018, "Keel", .012, .004, -s*X)
            for dz in (-.043, .043):
                m.keeper(heel+Z*dz, out, .007, "Bronze")
            m.pipe(heel-out*.005, heel+out*.015, .029, "Steel", 14)
            m.pipe(heel+out*.014, p, .021, "Slate", 14)
            m.pipe(heel+out*.018, heel+out*.031, .022, "Copper", 14)
            m.pipe(p-X*(.024*t), p+X*(.016*t), .027, "Keel", 16)
            m.pipe(p+X*(.015*t), p+X*(.018*t), .020, "Steel", 16)
            m.keeper(p+X*(.018*t), X*t, .011, "Bronze")
            m.pipe(p-X*(.024*t), p-X*(.014*t), .024, "Copper", 16)
        m.pipe(hand-X*.092, hand+X*.092, .016, "Steel", 18)
        m.pipe(hand-X*.083, hand+X*.083, .018, "Seal", 18)
        for i in range(-7,8):
            a = hand + X * (i*.0106)
            m.pipe(a-X*.002, a+X*.002, .0187, "Keel", 14)
        # Bottom ribs and vent cover, a full finger's depth below the grip.
        p = out*.19-Z*.075
        _panel(m, p, .282,.122,.015,"Copper",.016,.004,-s*X)
        _panel(m, p+out*.002,.244,.086,.007,"Slate",.009,.002,-s*X)
        for j in range(8):
            a = p+out*.003+X*(j-3.5)*.025
            _panel(m,a,.016,.065,.005,"Seal",.004,.001,-s*X)
            for h in (-.012,.012):
                _panel(m,a+Z*h+out*.001,.018,.004,.002,"Steel",.001,.0,-s*X)
        for t in SIDES:
            m.keeper(p+out*.002+X*(.131*t),out,.0065,"Steel")


def _latches(m):
    for s in SIDES:
        n, u = s*X, s*Y
        front = n*.187
        for t in SIDES:
            p = front+u*(t*.121)+Z*.07
            _panel(m,p+n*.005,.071,.154,.019,"Keel",.008,.002,u)
            _panel(m,p+n*.009,.057,.115,.012,"Seal",.006,.001,u)
            for dz in (-.040,.040):
                a = p+Z*dz+n*.011
                m.pipe(a-u*.029,a+u*.029,.009,"Steel")
                for v in SIDES:
                    m.pipe(a+u*(v*.019),a+u*(v*.026),.012,"Bronze")
            _panel(m,p+n*.014,.038,.091,.011,"Slate",.005,.001,u)
            _panel(m,p+n*.018-Z*.006,.052,.051,.009,"Copper",.006,.002,u)
            _panel(m,p+n*.020-Z*.014,.025,.011,.004,"Seal",.002,.001,u)
            for j in range(3):
                _panel(m,p+n*.019+Z*(j*.005),.032,.002,.003,"Steel",.0006,.0004,u)
            _panel(m,p+n*.006+Z*.066,.027,.007,.005,"Ceramic",.002,.001,u)
        p = front+Z*.018
        _panel(m,p,.177,.170,.012,"Slate",.016,.003,u)
        _panel(m,p+n*.003,.162,.156,.008,"Wave",.012,.002,u)
        crest(m,p+n*.004+Z*.025,u,Z,.129,"Ceramic","Copper")
        _serial(m,p+n*.005-Z*.041,u,"KIT 25",.81)
        for t in SIDES:
            # Low steel strap and its square sockets sit inside the crash feet.
            a = front+u*(t*.137)-Z*.111
            _panel(m,a,.061,.078,.014,"Steel",.01,.003,u)
            _panel(m,a+n*.001,.041,.056,.011,"Seal",.005,.002,u)
            m.pipe(a-u*.022+n*.009,a+u*.022+n*.009,.006,"Bronze")
        _panel(m,front-Z*.124,.188,.043,.008,"Keel",.005,.002,u)
        pw.sign(m,"weight",front+n*.001-Z*.124,u,Z,.034,"Ceramic",.08)

def kit():
    m = Mesh()
    m.loft([ring((0.,0.,z),X,Y,w,d,r) for z,w,d,r in (
        (-.180,.307,.337,.039),(-.165,.351,.369,.031),(.104,.351,.369,.031),
        (.124,.363,.38,.038),(.148,.363,.38,.038),(.152,.346,.366,.03))],"Copper")
    # Interlocking stack boots, dark elastomer isolated from the orange shell.
    for s in SIDES:
        for t in SIDES:
            c=X*(.159*s)+Y*(.165*t)
            m.box(c-Z*.004,(.085,.084,.282),"Keel",.012,.004)
            m.box(c+X*(s*.033)-Z*.022,(.030,.061,.238),"Slate",.009,.005)
            m.box(c+Y*(t*.037)-Z*.016,(.052,.019,.246),"Slate",.006,.004)
            for z in (-.089,-.057,-.025):
                m.box(c+X*(s*.046)+Z*z,(.008,.046,.011),"Seal",.003,.002)
            for sign in SIDES:
                cap = c+Z*(.153*sign)
                m.box(cap,(.10,.116,.052),"Seal",.018,.007)
                m.box(cap+Z*(.025*sign),(.087,.097,.028),"Keel",.012,.004)
                m.box(cap+Y*(t*.044),(.061,.025,.034),"Slate",.007,.002)
                m.keeper(cap+Y*(t*.057),t*Y,.009,"Steel")
                m.keeper(cap+X*(s*.05),s*X,.009,"Steel")
                for i in (-.024,0.,.024):
                    m.box(cap+Z*(.037*sign)+X*i,(.011,.065,.004),"Seal",.002,.001)
    for z,w,d,h,paint in ((-.154,.366,.384,.021,"Keel"),(.111,.365,.392,.009,"Seal"),
                           (.121,.367,.394,.009,"Steel"),(.128,.367,.394,.007,"Keel"),
                           (.157,.363,.376,.04,"Copper"),(.171,.330,.350,.019,"Seal")):
        m.box((.0,.0,z),(w,d,h),paint,.039,.004)
    # Removable top hatch with two recessed hinge pins and a high visibility band.
    m.box((.0,.0,.179),(.304,.287,.014),"Slate",.035,.004)
    m.box((.0,.0,.185),(.291,.269,.007),"Wave",.031,.002)
    for t in SIDES:
        a = Y*(.114*t)+Z*.189
        for j in range(5):
            m.box(a+X*((j-2)*.026),(.018,.016,.002),"Ceramic",.002)
        for s in SIDES:
            m.keeper(a+X*(s*.095),Z,.007,"Steel",10)
        for i in range(3):
            q = X*(t*(.114+i*.014))+Z*.186
            m.box(q,(.008,.135,.009),"Keel",.002,.002)
    crest(m,np.array((.0,.0,.190)),-Y,X,.150,"Ceramic","Copper")
    m.box((.0,.0,-.181),(.287,.318,.018),"Seal",.024)
    for j in range(7):
        m.box((.0,(j-3)*.036,-.19),(.258,.016,.004),"Keel",.004)
    _carry_rails(m)
    _latches(m)
    return m


def runners():
    m = Mesh()
    m.box((0.,0.,.007),(.691,.482,.014),"Keel",.024,.004)
    for s in SIDES:
        # The saddle stays bolted to the rack when the drawer moves out.
        p=X*(s*.328)+Z*.015
        m.box(p,(.031,.464,.016),"Slate",.007,.003)
        for j in (-.193,-.044,.044,.193):
            m.keeper(p+Y*j+Z*.008,Z,.007,"Bronze")
        q=X*(s*.167)+Z*.015
        m.box(q,(.076,.457,.016),"Seal",.009,.003)
        for t in SIDES:
            m.box(q+X*(t*.024),(.015,.438,.015),"Steel",.002,.003)
        for i in range(15):
            a=q+Y*((i-7)*.029)
            m.pipe(a-X*.019,a+X*.019,.007,"Slate" if i%4 else "Copper",10)
    m.box((.0,.0,.016),(.147,.455,.007),"Wave",.009,.002)
    pw.arrows(m,(.0,.16,.020),Y,-X,.030,2,"Ceramic")
    for j in range(6):
        a=Y*(-.16+.039*j)+Z*.020
        for s in SIDES:
            m.beam(a,a+Y*.022+X*(s*.043),.008,.002,"Slate")
    return m


def carriage():
    m = Mesh()
    m.box((.0,.0,.0105),(.621,.453,.021),"Slate",.031,.004)
    for s in SIDES:
        # Slightly raised steel stops at the outboard corners. The rails
        # finish below both handles, leaving a gloved hand's width clear.
        for t in SIDES:
            p = X*(s*.268)+Y*(t*.171)
            m.box(p+Z*.037,(.074,.104,.061),"Keel",.013,.004)
            m.box(p+X*(s*.005)+Z*.048,(.070,.091,.042),"Copper",.014,.005)
            m.box(p+X*(s*.006)+Z*.068,(.054,.061,.006),"Seal",.008,.002)
            m.keeper(p+X*(s*.009)+Z*.072,Z,.008,"Steel")
            m.box(p-X*(s*.018)-Y*(t*.008)+Z*.039,(.012,.067,.026),"Steel",.005,.001)
        m.box((s*.289,.0,.026),(.025,.229,.014),"Keel",.008,.002)
        for i in range(9):
            m.box((s*.289,(i-4)*.023,.033),(.016,.009,.002),"Steel" if i<5 else "Slate",.002)
        m.box((s*.139,.0,.022),(.123,.397,.003),"Seal",.018)
        for i in range(9):
            m.box((s*.139,(i-4)*.037,.0235),(.091,.016,.001),"Keel",.004)
    a = Z*.023
    m.box(a-Z*.001,(.143,.397,.002),"Wave",.008)
    pw.sign(m,"weight",a-Y*.122+Z*.001,X,Y,.036,"Ceramic")
    pw.arrows(m,a+Y*.139+Z*.001,Y,-X,.034,2,"Ceramic")
    crest(m,a+Z*.0015,X,Y,.098,"Ceramic","Copper")
    # Tall front edge, toe label and recessed signal strip for the latch.
    m.box((0.,-.246,.015),(.531,.056,.021),"Keel",.008,.002)
    a = -Y*.274 + Z*.006
    _panel(m,a,.584,.088,.03,"Keel",.011,.003)
    _panel(m,a-Y*.003,.548,.073,.011,"Slate",.009,.003)
    _panel(m,a-Y*.006,.504,.057,.011,"Seal",.005,.001)
    pw.sign(m,"lock",a-Y*.007+X*.117,X,Z,.034,"Ceramic",.08)
    pw.sign(m,"case",a-Y*.007-X*.116,X,Z,.036,"Ceramic",.08)
    _panel(m,a-Y*.008,.111,.034,.006,"Steel",.006,.002)
    _panel(m,a-Y*.009,.103,.028,.004,"Seal",.005,.002)
    _panel(m,a-Y*.010,.085,.011,.003,"Lock",.003,.001)
    for sign in SIDES:
        p = a+X*(sign*.215)-Y*.007
        _panel(m,p,.053,.022,.006,"Copper",.004,.001)
        for i in range(-1,2):
            _panel(m,p+X*(.011*i)-Y*.001,.006,.015,.002,"Seal",.0015,.0003)
        m.keeper(a+X*(sign*.268)-Y*.003,-Y,.007,"Steel")
    return m


def build(output=OUTPUT):
    report={"palette": PALETTE, "meshes": {}, "size_m": [DEPTH, WIDTH, HEIGHT],
            "grip_local_m": [0., GRIP, GRIP_Z], "rail_centre_bl": DOCK, "tray_y_bl": TRAY_Y, "stroke_m": STROKE,
            "case_z_m": DOCK[2]+BASE_HEIGHT+CARRIAGE_HEIGHT+HEIGHT*.5}
    for suffix, make in (("courier",kit),("saddle",runners),("carriage",carriage)):
        doc=Glb()
        name="wyvern_"+suffix
        stats=make().add_to(doc,name,PALETTE)
        filename=name+".glb"
        doc.write(output/filename)
        stats.update(filename=filename,triangles=doc.triangles(),slots=len(doc.slots))
        report["meshes"][suffix]=stats
        print(f"{filename}  {stats['triangles']:,} triangles  {stats['slots']} slots")
    (output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    build(parser.parse_args().output)
