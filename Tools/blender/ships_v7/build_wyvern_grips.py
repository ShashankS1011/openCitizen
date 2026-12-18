"""Matched flight controls for the Wyvern.

Millimetres in the hull frame, X ahead, Y port, Z up. Only the last
step converts to metres. This keeps the hand-fitting surfaces, thumb
travels and pedestal centres legible at workshop scale.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

if __package__:
    from .build_wyvern_refit import PALETTE, YARD, crest, mark
    from .wyvern_refit_mesh import Glb, Mesh, disc, ring
else:
    from build_wyvern_refit import PALETTE, YARD, crest, mark
    from wyvern_refit_mesh import Glb, Mesh, disc, ring

OUTPUT = YARD / "wyvern_grips"
X, Y, Z = np.eye(3)
PIVOT = np.array([7040., -340., 698.])
HOLD = np.array([7028., -326., 892.4])
BURN = np.array([7073., 284., 803.7])


def _round(m, origin, axis, layers, paint, count=28):
    m.loft([disc(origin+axis*depth, axis, radius, count) for depth, radius in layers], paint)


def _button(p, paint, lens):
    m = Mesh()
    _round(m, p, Z, [(-8.,6.),(-2.3,6.),(-2.1,7.7),(-.7,7.7),(-.15,7.15)],paint)
    _round(m, p, Z, [(-.22,5.4),(.02,5.2)],"Seal")
    for x in (-2.65,0.,2.65):
        m.box(p+x*X+Z*.11,(1.24,5.8 if x else 7.3,.31),lens,.44,.07)
    return m


def _collar(m,p,travel,lens):
    # Three concentric bands leave a visible gap around the plunger.
    q = p-travel*Z
    m.sleeve([disc(q+Z*z, Z,r,28) for z,r in ((-7.,11.3),(-1.8,11.3),(-1.3,10.8))],
             [disc(q+Z*z, Z,7.96,28) for z in (-7.,-1.8,-1.3)],"Steel","Seal")
    m.sleeve([disc(q+Z*z,Z,9.67,28) for z in (-1.4,-1.18)],
             [disc(q+Z*z,Z,8.65,28) for z in (-1.4,-1.18)],lens)


def _column_ring(z, inset=0., count=40):
    # Palm eccentricity changes from heel to index. The inner edge
    # follows the middle and ring fingertips with a small reverse taper.
    u = np.clip((z-840.)/44.,-1.,1.)
    centre = np.array([7017.5+12.2*u, -335.5+5.*u, z])
    theta = np.arange(count)*math.tau/count
    return centre + np.outer(np.cos(theta)*(18.5-inset),X) + np.outer(np.sin(theta)*(16.5-inset),Y)


def column():
    m = Mesh()
    # The lower space inside the fixed boot accommodates the small
    # extension of the shaft below the spherical pivot at full lean.
    _round(m,PIVOT,Z,[(0.,15.),(41.,15.),(52.,12.),(76.,10.)],"Steel")
    for k in range(5):
        z = 35.+7.*k
        radius = 27.6-1.6*k
        _round(m,PIVOT,Z,[(z-3.,radius-7.5),(z-.25,radius),(z+1.6,radius),
                          (z+4.5,radius-7.5)],"Seal",32)
    _round(m,PIVOT,Z,[(67.,16.),(69.,19.),(72.,19.),(73.,18.)],"Bronze")
    _round(m,PIVOT,Z,[(72.,15.),(77.,15.),(82.,12.)],"Slate")
    # An offset casting carries the heel over the base pivot.
    profiles = [
        (768.,7039.,-340.,31.,29.), (773.,7038.,-340.,41.,34.),
        (781.,7024.,-340.,71.,41.), (785.,7019.,-339.,77.,43.),
        (788.,7018.,-339.,73.,39.)]
    m.loft([ring((x,y,z),X,Y,w,d,8.) for z,x,y,w,d in profiles],"Keel")
    m.box((7017.,-339.,789.),(74.,42.,4.5),"Bronze",9.,.72)
    m.box((7016.,-339.,792.1),(72.,39.6,4.1),"Carbon",9.,1.05)
    # Swept cuff guard. The lamp stays readable under the heel of
    # a gloved hand, between the two outside screws.
    m.loft([ring((7017.,y,z),X,Z,w,d,3.) for y,z,w,d in
            ((-327.,784.,58.,14.),(-312.,784.,58.,14.),(-307.,783.,49.,12.))],"Keel")
    m.box((7017.,-309.,783.),(47.,5.,10.),"Copper",1.8,.85)
    m.box((7017.,-307.,783.),(32.,2.,8.),"Seal",.84,.3)
    mark(m,"HOLD",(7017.,-305.72,783.),-X,Z,5.6,"Cool",.137,.198)
    for x in (-19.,19.):
        m.keeper(np.array([7017.+x,-306.52,783.]),Y,2.06,"Steel")
    _round(m,PIVOT,Z,[(64.,15.),(65.5,21.),(68.,21.),(69.,15.)],"Copper")
    for i in range(14):
        t = i*math.tau/14.
        d = X*math.cos(t)+Y*math.sin(t)
        m.box(PIVOT+20.8*d+66.9*Z,(1.,3.6,2.1),"Keel",.25,.17,(d,np.cross(Z,d),Z))
    for side in (-1.,1.):
        c = np.array([7044.,-339.+20.*side,783.])
        m.keeper(c,Y*side,3.3,"Steel",12)
    m.keeper(np.array([6983.,-339.,794.]),Z,2.1,"Bronze",10)
    # Moulded sleeve and a shallow circumferential grip at each knuckle.
    m.loft([_column_ring(z,d) for z,d in ((790.,4.),(794.,1.1),(797.,.55),(815.,.55),
                                          (842.,.55),(865.,.55),(883.,.55),(887.,1.2),(889.,3.))],"Seal")
    for i in range(20):
        z = 798.+4.26*i
        m.loft([_column_ring(z+a,b,32) for a,b in ((-.45,.83),(.1,.0),(1.9,.0),(2.37,.84))],
               "Carbon", cap=False)
    for z in (796.,884.):
        m.loft([_column_ring(z+a,b) for a,b in ((-.85,.88),(-.54,.1),(.44,.1),(.84,.9))],
               "Copper",cap=False)
    _collar(m,HOLD,1.7,"Cool")
    return m


def _crossbar_ring(y,inset=0.,count=36):
    u = np.clip((347.-y)/47.,-1.,1.)
    centre = np.array([7058.5+6.5*u, y,816.-5.*u])
    theta = np.arange(count)*math.tau/count
    return centre + np.outer(np.cos(theta)*(22.5-inset),X) + np.outer(np.sin(theta)*(20.8-inset),Z)


def quadrant():
    m = Mesh()
    # The sliding carriage drops 12 mm on its arc at either end. Each
    # arm disappears into a closed rail so the carriage stays captive.
    m.box((7000.,340.,663.),(52.,88.,20.),"Seal",7.,1.3)
    for side in (-1.,1.):
        y = 340.+side*24.
        m.box((7000.,y,675.),(47.,29.,34.),"Keel",6.,1.6)
        m.box((7000.,y,691.),(43.,26.,4.),"Steel",4.,.6)
        m.box((7000.,y,692.),(32.,21.,5.),"Seal",4.,.9)
        # Pair of forged links with a ventilated web, covered pivot and
        # bright wear strips on the two bearing edges.
        m.loft([ring((x,y,z),X,Y,w,d,3.4) for x,z,w,d in
                ((7000.,689.,29.,18.),(7002.,706.,29.,18.),(7012.,739.,24.,17.),
                 (7034.,785.,22.,15.),(7043.,802.,28.,16.),(7047.,812.,28.,16.))],"Slate")
        for sx in (-1.,1.):
            m.loft([ring((x+sx*w,y,z),X,Y,3.4,14.,1.) for x,z,w in
                    ((7000.,692.,13.),(7002.,706.,13.),(7012.,739.,11.),
                     (7034.,785.,10.),(7043.,802.,13.))],"Steel")
        for off in (-1.,1.):
            norm_out = off*Y
            a = np.array([7009.,y+8.4*off,730.])
            b = np.array([7030.,y+7.64*off,777.])
            m.beam(a,b,12.3,2.3,"Keel",norm_out,1.)
            for i in range(4):
                m.beam(a+(b-a)*(.18+.175*i)-X*2.4+norm_out*1.4,
                       a+(b-a)*(.18+.175*i)+X*2.4+Z*2.1+norm_out*1.4,3.1,1.3,
                       "Copper" if i==0 else "Seal",norm_out,.4)
            m.keeper(a+norm_out*1.3,norm_out,2.3,"Bronze")
            m.keeper(b+norm_out*1.3,norm_out,2.3,"Bronze")
        # Moving index sits inside its rail. The descending point
        # clears the stops even at the low ends of the quadrant arc.
        c = np.array([7000.,y+side*19.,719.])
        m.box(c-8.*side*Y,(16.,19.,12.),"Keel",3.,.96)
        m.box(c,(19.,3.,16.),"Copper",1.3,.64)
        for face in (-1.,1.):
            d = face*Y
            m.face(c+d*1.7+np.array([[-6.,0.,5.],[6.,0.,5.],[0.,0.,-5.7]]),"Cool",d)
        # Anodised end block on the back of the throttle forks.
        e = np.array([6996.,y,706.])
        m.box(e-8.8*X,(5.,17.,16.),"Keel",2.,.9)
        m.box(e-11.3*X,(1.9,14.,12.),"Wave",.73,.34)
        crest(m,e-12.5*X,-Y,Z,11.,"Ceramic","Copper")
    # Narrow thumb bridge, outside the swept fingertips.
    m.box((7048.,307.,797.),(21.,31.,15.),"Keel",4.,.9)
    m.loft([ring((x,y,z),Y,Z,w,h,4.) for x,y,z,w,h in
            ((7042.,302.,799.,21.,15.),(7051.,290.,793.,26.,18.),
             (7064.,284.,791.,27.,16.),(7081.,284.,791.,27.,16.),
             (7086.,284.,791.,19.,12.))],"Keel")
    c = np.array([7071.,270.4,791.])
    m.box(c,(22.,2.,9.),"Copper",.75,.43)
    mark(m,"BST",c-1.11*Y,X,Z,5.3,"Seal",.133,.24)
    for x in (-9.,9.):
        m.keeper(c+X*x-Y*1.04,-Y,1.16,"Bronze")
    _collar(m,BURN,2.1,"Amber")
    # Rubber overmould split down the centre, with a detachable end cap.
    profile = [(299.,3.3),(301.,1.2),(304.,.52),(324.,.52),(359.,.52),(391.,.52),(394.,1.2),(396.,3.2)]
    m.loft([_crossbar_ring(y,d) for y,d in profile],"Seal")
    for i in range(21):
        y = 304.+4.17*i
        m.loft([_crossbar_ring(y+a,b) for a,b in ((-.6,.76),(-.1,.02),(2.,.02),(2.42,.76))],
               "Carbon",cap=False)
    for y in (302.,393.):
        m.loft([_crossbar_ring(y+a,b) for a,b in ((-.87,1.),(-.54,.15),(.49,.15),(.89,1.))],
               "Copper",cap=False)
    for s in (-1.,1.):
        c = _crossbar_ring(347.5+s*48.1).mean(axis=0)
        _round(m,c,s*Y,[(-.3,14.),(.43,14.),(.79,13.5)],"Steel")
        _round(m,c,s*Y,[(.7,10.5),(.93,10.)],"Keel")
        m.keeper(c+s*Y,s*Y,5.9,"Bronze",12)
    return m


def stops():
    m = Mesh()
    for s in (-1.,1.):
        y = 340.+58.*s
        # Match the original pedestal's four proud end stops.
        for xa,xb in ((6884.,6924.),(6936.,6994.),(7006.,7064.),(7076.,7124.),(7136.,7156.)):
            m.box(((xa+xb)*.5,y,704.85),(xb-xa,16.,2.4),"Keel",2.,.41)
        for i in range(21):
            if i%10==0:
                continue
            height = 11.2 if i%5==0 else 6.4
            m.box((6930.+7.*i,y-s*(6.-height*.5),706.23),(2.3 if i%5==0 else 1.3,height,.58),
                  "Ceramic" if i%5==0 else "Slate",.25,.12)
        for x in (6891.,6918.,7085.,7120.,7148.):
            m.keeper(np.array((x,y,705.93)),Z,2.1,"Steel",10)
        for i in range(4):
            p = np.array((7090.+7.*i,y,706.43))
            m.beam(p-Y*4.-X*1.6,p+Y*4.+X*1.6,3.6,.72,"Copper",Z,.34)
        for x,c in ((6930.,"Seal"),(7000.,"Keel"),(7070.,"Copper")):
            m.box((x,y,711.22),(6.7,16.8,1.1),c,1.2,.28)
        # The three distinctive fixed marks can be read even when the
        # player cuts ship power and the cockpit instruments go dark.
        for x,txt in ((6930.,"IDLE"),(7000.,"50"),(7070.,"MAX")):
            p = np.array([x,y+10.4*s,695.4])
            m.box(p,(32.,1.6,12.4),"Seal",.51,.32)
            mark(m,txt,p+s*Y*1.03,-X*s,Z,6.6,"Ceramic",.154,.196)
    # Fixed gaiter clamp with quarter marks around the original gimbal.
    centre = np.array([7040.,-340.,667.8])
    for theta in np.arange(24)*math.tau/24.:
        radial = X*math.cos(theta)+Y*math.sin(theta)
        tangent = np.cross(Z,radial)
        c = centre+radial*61.
        if abs(math.sin(theta*2.))<.001:
            m.box(c,(6.5,7.,1.8),"Copper",.62,.43,(radial,tangent,Z))
        elif abs(math.cos(theta*2.))>.1:
            m.box(c,(4.7,2.35,1.52),"Steel",.45,.34,(radial,tangent,Z))
    return m


def build(output=OUTPUT):
    report = {"palette": PALETTE, "meshes": {}, "gimbal_mm": PIVOT.tolist(),
              "stroke_mm": 140., "boost_mm": BURN.tolist(), "hold_mm": HOLD.tolist()}
    parts = (("column",column()), ("quadrant",quadrant()), ("grip_stops",stops()),
             ("burn_gate",_button(BURN,"Copper","Amber")), ("hold_key",_button(HOLD,"Wave","Cool")))
    for suffix, geo in parts:
        doc = Glb()
        name = "wyvern_"+suffix
        for key, triangles in geo.groups.items():
            geo.groups[key] = list(np.asarray(triangles)*.001)
        stats = geo.add_to(doc,name,PALETTE)
        filename = name+".glb"
        doc.write(output/filename)
        stats.update(filename=filename,triangles=doc.triangles(),slots=len(doc.slots))
        report["meshes"][suffix] = stats
        print(f"{filename}  {stats['triangles']:,} triangles  {stats['slots']} slots")
    (output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    build(parser.parse_args().output)

