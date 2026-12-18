"""Portable service items. Build with Python and NumPy, no editor required.

All design dimensions are millimetres. The grip origin, orientation and extent
match the existing MetaHuman hand sockets. The single section carries a surface
index and local coordinates on UV0 so the moving props cost one draw each.
"""
from __future__ import annotations

import json
from math import cos, sin, pi, tau
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from Tools.blender.ships_v7.wyvern_refit_mesh import Glb, Mesh, disc, to_y_up

TARGET = ROOT / "SourceAssets" / "generated" / "fieldware"
X, Y, Z = np.eye(3)
# sRGB, roughness, metallic, linear emission
SURFACES = {
    "Enamel":    ("dfd6bd", .28, .04, 0.),
    "Jade":      ("256165", .32, .15, 0.),
    "Ink":       ("18272b", .46, .04, 0.),
    "Glaze":     ("b85832", .25, .04, 0.),
    "Steel":     ("aaafb1", .31, .91, 0.),
    "Gunmetal":  ("525d63", .36, .74, 0.),
    "Copper":    ("c88046", .33, .84, 0.),
    "Rubber":    ("282925", .68, .01, 0.),
    "Coffee":    ("331707", .17, .00, 0.),
    "Tea":       ("803805", .16, .00, 0.),
    "Saffron":   ("d38b21", .47, .02, 0.),
    "Porcelain": ("ede8d9", .20, .01, 0.),
    "Glass":     ("0c232c", .14, .37, 0.),
    "Cyan":      ("45c3df", .27, .03, 1.45),
    "Wheat":     ("ffb655", .31, .02, 1.17),
    "Linen":     ("87958e", .86, .00, 0.),
    "Noodles":   ("dfae5a", .50, .02, 0.),
    "Chives":    ("5d852d", .42, .00, 0.),
    "Rice":      ("eed59d", .44, .00, 0.),
    "Paper":     ("c8bea7", .81, .00, 0.),
    "Cork":      ("92512f", .72, .01, 0.),
    "Ember":     ("c53825", .36, .11, 0.),
    "Brass":     ("e4b369", .24, .84, 0.),
    "Velvet":    ("4c3943", .75, .00, 0.),
    "Seal":      ("181b1e", .58, .10, 0.),
}


def pack(name, mesh, target):
    out = Glb()
    out.doc["asset"]["generator"] = "SpaceGame / Fieldware"
    rows = []
    used = []
    for material, triangles in mesh.groups.items():
        slot = list(SURFACES).index(material)
        pos = np.array(triangles) * .001
        normal = np.cross(pos[:, 1]-pos[:, 0], pos[:, 2]-pos[:, 0])
        length = np.linalg.norm(normal, axis=1)
        if (length < 1.e-11).any():
            raise ValueError(f"{name} degenerate triangles in {material}")
        normal /= length[:, None]
        # Each planar chart stays inside one material cell. Adjacent UVs
        # never cross a boundary, even when static meshes store half floats.
        axis = abs(normal).argmax(axis=1)
        u = np.where((axis == 0)[:, None], pos[:, :, 1], pos[:, :, 0])
        v = np.where((axis == 2)[:, None], pos[:, :, 1], pos[:, :, 2])
        uv = np.stack(((slot+.5+u*1.8)/32., .5+v*1.8), axis=2)
        if not (np.floor(uv[...,0]*32.) == slot).all():
            raise ValueError(f"{name} material chart too wide")
        # Blend the normals on rolled rims, turned pots and grips. A corner
        # between unlike surfaces or over 32 degrees stays crisp.
        p = pos.reshape(-1,3)
        n = np.repeat(normal,3,axis=0)
        if material not in ("Paper","Cyan","Wheat"):
            _, inv = np.unique(np.round(p,7),axis=0,return_inverse=True)
            sums = np.zeros_like(n)
            order = inv.ravel().argsort()
            for inds in np.split(order, np.nonzero(np.diff(inv.ravel()[order]))[0]+1):
                nearby = n[inds]
                sums[inds] = (nearby @ nearby.T > .848) @ nearby
            n = sums/np.linalg.norm(sums,axis=1)[:,None]
        rows.append(np.column_stack((to_y_up(p),to_y_up(n),uv.reshape(-1,2))))
        used.append(material)
    vertices, indices = np.unique(np.round(np.vstack(rows),8).astype("<f4"),axis=0,return_inverse=True)
    prim = {"material":out.material("Fieldware"),"indices":out.add(indices.ravel().astype("<u4"),"indices"),
            "attributes":{k:out.add(vertices[:,a:b],k) for k,a,b in
                          [("POSITION",0,3),("NORMAL",3,6),("TEXCOORD_0",6,8)]}}
    out.doc["nodes"].append({"name":name,"mesh":0})
    out.doc["scenes"][0]["nodes"].append(0)
    out.doc["meshes"].append({"name":name,"primitives":[prim]})
    out.write(target / (name + ".glb"))
    zup = vertices[:,[0,2,1]] * [1.,-1.,1.]
    return dict(item=name,triangles=len(indices.ravel())//3,surfaces=used,
                size_mm=np.round(np.ptp(zup,axis=0)*1000.,2).tolist(),
                bottom_mm=round(float(zup[:,2].min())*1000.,2))


def turn(m, material, profile, segments=36, center=(0.,0.), cap=True):
    m.loft([disc((*center,h),Z,r,segments) for h,r in profile], material, cap=cap)


def path(m, points, r, paint, n=8):
    p = np.array(points)
    tangent = np.gradient(p, axis=0)
    rings = []
    along = X if abs(tangent[0,0]) < abs(tangent[0,2]) else Z
    for point, axis in zip(p,tangent):
        axis = axis / np.linalg.norm(axis)
        along = along - axis * np.dot(axis, along)
        if np.linalg.norm(along) < 1.e-5:
            along = np.cross(axis, Y if abs(axis[1]) < .8 else X)
        along /= np.linalg.norm(along)
        second = np.cross(axis,along)
        rings.append([point + r*(along*cos(j*tau/n)+second*sin(j*tau/n)) for j in range(n)])
    m.loft(rings,paint)


def drink(kind):
    m = Mesh()
    # Three variations on a stackable, double-walled porcelain travel cup.
    if kind in ("coffee_cup","tea_cup","spice_tea_cup","tin_mug"):
        height, rad, body, band, trim = {
            "coffee_cup":(122.,41.1,"Jade","Cork","Steel"),
            "tea_cup":(108.,42.,"Porcelain","Jade","Copper"),
            "spice_tea_cup":(118.,40.,"Glaze","Ink","Brass"),
            "tin_mug":(121.,45.,"Steel","Ink","Steel"),
        }[kind]
        def p(h,r):
            return h*height,r*rad
        turn(m,"Rubber",[p(0,.76),p(.012,.79),p(.038,.79)])
        hollow = [disc((0.,0.,z*height),Z,r*rad,48) for z,r in
                  ((.039,.85),(.122,.87),(.81,.96),(.94,.982),(.982,.969),(.995,.964))]
        inside = [disc((0.,0.,z*height),Z,r*rad,48) for z,r in
                  ((.09,.68),(.12,.76),(.81,.865),(.94,.90),(.985,.905),(.995,.916))]
        m.sleeve(hollow,inside,body, "Enamel" if body!="Steel" else body)
        turn(m,trim,[p(.021,.78),p(.028,.862),p(.055,.862),p(.062,.844)])
        # Recessed drink, meniscus around the inner glaze.
        beverage = "Coffee" if kind in ("coffee_cup", "tin_mug") else "Tea"
        turn(m,beverage,[p(.774,.82),p(.859,.893),p(.871,.89),p(.872,.86),p(.873,.84)],48)
        for start,stop in ((.166,.191),(.737,.759)):
            rr=.883 + .12*start
            turn(m,trim,[p(start,rr-.01),p(start+.004,rr+.008),p(stop,rr+.008)])
        turn(m,band,[p(.218,.895),p(.24,.93),p(.697,.986),p(.721,.963)])
        # Knurled insulated grip and an inset maker's mark.
        for i in range(22):
            angle = .48+(tau-.96)*i/21.
            ray = np.array((sin(angle),-cos(angle),0.))
            m.pipe(ray*(rad*.932)+Z*(height*.288),ray*(rad*.978)+Z*(height*.66),.76,band,6)
        at = -rad*.956
        m.box((0.,at,height*.48),(24.,24.,3.4),trim,4.5,.65,basis=(X,Z,-Y))
        m.box((0.,at-1.6,height*.48),(20.,20.,1.1),"Ink",3.5,.32,basis=(X,Z,-Y))
        for i,h in enumerate([9.,14.,6.]):
            m.box(((i-1)*4.35,at-2.26,height*.435+h*.5),(2.16,h,.42),"Enamel",.41,basis=(X,Z,-Y))
        m.sleeve([disc((0,0,height*h),Z,r*rad,48) for h,r in ((.957,.975),(.969,1.),(.99,1.),(1.,.974))],
                 [disc((0,0,height*h),Z,r*rad,48) for h,r in ((.957,.925),(.986,.91),(1.,.928))],trim)
        if kind == "tin_mug":
            points=[(r,0.,z) for r,z in [(38.,97.),(64.,99.),(76.,96.),(80.,86.),(79.,57.),(74.,44.),(63.,36.),(41.,31.)]]
            path(m,points,5.,"Steel",10)
            for h in (32.,97.):
                m.box((43.,0.,h),(8.,21.,19.),"Gunmetal",3.,1.)
        if kind == "coffee_cup":
            turn(m,"Seal",[p(.985,1.006),p(1.,1.01),p(1.018,.988),p(1.025,.94)],48)
            turn(m,"Jade",[p(1.007,.9),p(1.048,.855),p(1.05,.704)])
            m.box((0.,-26.,129.),(25.,9.,3.1),"Ink",3.,.74)
            m.box((0.,-26.,130.6),(14.,4.,.3),"Coffee",1.5)
            m.box((0.,0.,129.),(16.,19.,2.45),"Steel",2.5,.48)
            m.box((0.,0.,130.3),(11.,14.,1.1),"Glaze",1.94)
    else:
        turn(m,"Steel",[(0,36),(1.5,41),(4,40),(6,23),(11,14),(18,10),(68,9),(79,17),(81,21)])
        turn(m,"Brass",[(16,10.8),(18,11.4),(54,11.4),(57,10.1)])
        turn(m,"Jade",[(59,11.6),(61,12.),(68,12.),(71,11.)])
        m.sleeve([disc((0,0,h),Z,r,40) for h,r in [(71,10),(88,32),(99,39),(111,41),(181,39),(187,40)]],
                 [disc((0,0,h),Z,r,40) for h,r in [(79,10),(99,32),(105,35),(181,36),(187,37)]],"Glaze","Enamel")
        turn(m,"Tea",[(149,35),(163,38),(165,35.9)])
        for h in (103,108,184):
            r = 39 if h>120 else 40.8
            turn(m,"Brass",[(h-1,r),(h,r+1),(h+1,r)],40,cap=False)
    return m


def meal():
    m = Mesh()
    # Hand-thrown foot and a turned-in rim. The origin is at the palm shelf.
    turn(m,"Jade",[(-45,38),(-43,41),(-36,42),(-31,49)])
    exterior = [disc((0,0,h),Z,r,48) for h,r in [(-37,37),(-36,49),(-22,68),(12,83),(39,90),(43,91),(45,89)]]
    interior = [disc((0,0,h),Z,r,48) for h,r in [(-31,42),(-17,60),(14,78),(39,85),(45,86)]]
    m.sleeve(exterior,interior,"Jade","Enamel")
    for h,r in [(29,88),(35,90)]:
        turn(m,"Copper",[(h-1,r-.7),(h,r+.3),(h+1,r)],48,cap=False)
    turn(m,"Tea",[(14.,77.),(23.,82.),(26.,81.)],48)
    # Spiral noodles, wilted chives and a halved egg, all kept below the lip.
    for j in range(8):
        theta=np.linspace(j*.9,j*.9+3.60,21)
        rr = 20.+j*6.7+3.1*np.sin(theta*4.5)
        path(m,np.column_stack((rr*np.cos(theta),rr*np.sin(theta),27.+2.3*np.sin(theta*6.))),1.72,"Noodles",5)
    rng = np.random.default_rng(142)
    for _ in range(24):
        a,r = rng.uniform(0,tau),rng.uniform(12,66)
        p = np.array((r*cos(a),r*sin(a),30.))
        m.beam(p,p+X*rng.uniform(-8.,8.)+Y*6.,3.,2.5,"Chives")
    turn(m,"Rice",[(25,20),(32,22),(37,18),(39,9)],26,(-34.,19.))
    turn(m,"Saffron",[(37,11),(39,9),(41,6)],18,(-35.,19.))
    return m


def linen():
    m = Mesh()
    for i in range(4):
        m.box((1.5*i,2.*cos(i*1.9),-10.5+7*i),(235.-2*i,138.,8.),
              "Linen" if i!=2 else "Jade",5.,3.)
    for x in (-98,98):
        for dx in (0.,6.,8.):
            m.box((x+dx,0.,14.51),(2.1,133.,.69),"Enamel" if dx==0. else "Jade")
    for i in range(32):
        m.box((-101.+6.5*i,-68.,14.46),(4.,.92,.61),"Paper")
    return m


def screen(m, center, w, h, mount, side, top):
    # A vector instrument panel with orbital arcs, a dock marker, cargo trace
    # and a vertical charge meter. No texture atlas or alpha material required.
    c=np.asarray(center)
    def at(x,y,z=0.):
        return c+side*(w*x)+top*(h*y)+mount*z
    def chip(x,y,dx,dy,colour,z=.62):
        m.box(at(x,y,z),(dx*w,dy*h,.32),colour,basis=(side,top,mount))
    m.box(c,(w,h,1.3),"Glass",5.,.38,basis=(side,top,mount))
    chip(0,.398,.899,.004,"Gunmetal",.83)
    chip(-.312,.445,.243,.021,"Cyan",.82)
    for j in range(5):
        chip(.426-j*.047,.443,.032,.029,"Wheat" if j<4 else "Jade",.82)
    for i in range(32):
        a = tau*i/32
        p = at(-.080,.108,.91)
        ray = top*sin(a)+side*cos(a)
        m.box(p + ray*w*.316,(.95,3.9 if i%4==0 else 1.96,.42),"Cyan" if i%4==0 else "Jade",
              basis=(side*sin(a)-top*cos(a),ray,mount))
    for r,n,paint in [(w*.17,27,"Jade"),(w*.264,45,"Cyan")]:
        for j in range(n):
            a,b = .67+5.36*j/n,.67+5.36*(j+.997)/n
            p=at(-.08,.108,.89)
            m.face([p+(side*cos(t)+top*sin(t))*(r+e) for t,e in ((a,0),(a,1.2),(b,1.2),(b,0))],paint,mount)
    for i in range(3):
        chip(-.08+.048*(i-1),.09+.017*(i%2),.013,.109 if i==1 else .046,"Wheat",.81)
    for j in range(14):
        chip(.39,.327-j*.037,.04 if j%4 else .09,.017,"Jade" if j>6 else "Cyan",.88)
    for i in range(5):
        t = -.209 - .055*i
        chip(-.405,t,.036,.019,"Copper" if i==2 else "Cyan",.81)
        chip(-.145,t,.36,.007,"Steel",.81)
        chip(.31,t,.12+.026*(i%3),.016,"Wheat" if i==2 else "Jade",.81)


def records(kind):
    m = Mesh()
    if kind == "datapad":
        m.box((0,0,0),(180,256,18),"Rubber",13.,2.)
        m.box((0,0,5),(174,249,12),"Gunmetal",11.,1.)
        m.box((0,0,10),(146,192,3.5),"Ink",9.,.93)
        for i in range(7):
            m.box((-40+12*i,-109,11.),(8.,11.,3.),"Seal" if i!=4 else "Saffron",1.5,.81)
        m.box((0,0,-7),(173,249,7),"Steel",13.,1.,basis=(X,-Y,-Z))
        # The old tablet mount rolls -Z up towards the reader.
        screen(m,(0,-4,-10.73),152.,207.,-Z,-X,Y)
        for i in range(3):
            m.box((-26.+26.*i,-117.,-10.8),(17.,9.,3.),"Ink" if i!=1 else "Glaze",1.7)
        for sx in (-1,1):
            for sy in (-1,1):
                m.keeper(np.array((sx*74.,sy*115.,-11.1)),-Z,2.8)
            for i in range(11):
                m.box((sx*84.,-62.+12.*i,2.),(12.,6.,11.),"Rubber",2.,.91)
    elif kind == "clipboard":
        m.box((0.,0.,-2.),(299.,220.,9.),"Gunmetal",10.,2.)
        m.box((3.,0.,2.),(275.,199.,4.5),"Paper",2.,.52)
        m.box((-119.,0.,7.),(31.,134.,8.),"Steel",4.,1.)
        m.pipe((-129.,-62.,10.),(-129.,62.,10.),5.,"Gunmetal",16)
        for y in (-55.,55.):
            m.keeper(np.array((-112.,y,11.)),Z,2.9)
        m.box((-71.,-10.,4.44),(9.,131.,.5),"Glaze")
        for i in range(13):
            x=-48.+i*12.
            for j,y in enumerate([-58.,0.,58.]):
                m.box((x,y,4.37),(2.5,20.+3.*((i+j*4)%9),.29),"Ink")
        for y in (51.,21.,-9.,-39.):
            m.box((121.,y,4.55),(8.,9.,.59),"Ember" if y==21. else "Ink")
    else:
        m.box((0,0,22),(227.,130.,49.),"Jade",18.,5.)
        m.box((0,0,45),(213.,119.,18.),"Gunmetal",13.,3.)
        screen(m,(-11,0,54.),138.,102.,Z,X,Y)
        for x in (-97.,93.):
            m.box((x,0,32.),(28.,140.,68.),"Rubber",6.,4.)
            for y in (-51.,-32.,-13.,6.,25.,44.):
                m.box((x,y,60.),(23.,7.,14.),"Ink",2.,1.)
        for x in (-53.,0.,53.):
            m.pipe((x,55.,33.),(x,72.,33.),19.,"Steel",20)
            m.pipe((x,70.,33.),(x,73.,33.),15.,"Ink",20)
            m.pipe((x,72.,33.),(x,74.,33.),11.,"Glass",16)
            m.pipe((x,73.,33.),(x,75.,33.),6.,"Cyan",16)
        m.box((67.,6.,55.),(14.,46.,4.),"Saffron",2.,1.)
    return m


def spanner():
    """A reversible, ratcheting combination spanner with a moulded grip."""
    m = Mesh()
    m.box((0,0,0),(302,28,11),"Steel",10.,2.)
    m.box((-31,0,0),(198,35,21),"Seal",10.,3.)
    for sign in (1.,-1.):
        m.box((-31,0,sign*9.8),(166,31,5.),"Jade",7.5,1.)
        m.box((26,0,sign*11.5),(29,18,2.9),"Saffron",3.,.72)
        m.box((25,0,sign*12.93),(19,3,1.1),"Ink",1.)
        for i in range(9):
            x = -103.+i*11.
            m.beam((x-4.,-12.,sign*12.),(x+4.,12.,sign*12.),4.,1.9,"Ink",cut=.65)
        m.box((102.,0.,sign*5.6),(67.,17.,2.1),"Gunmetal",4.,.84)
    def section(profile):
        return [disc((-159.,0.,h),Z,r,36) for h,r in profile]
    m.sleeve(section([(-10.,23.),(-8.,26.),(8.,26.),(10.,23.)]),
             section([(-10.,16.),(10.,16.)]),"Steel","Seal")
    m.sleeve(section([(-12.,16.),(-8.,18.),(8.,18.),(12.,16.)]),
             section([(-12.,13.),(12.,13.)]),"Gunmetal")
    for sy in (-1.,1.):
        def ring(x,inside,outside,thickness):
            return [np.array((x,sy*y,z*thickness)) for y,z in
                    [(inside,-.78),(inside+2.,-1.),(outside-2.,-1.),(outside,-.78),
                     (outside,.78),(outside-2.,1.),(inside+2.,1.),(inside,.78)]]
        m.loft([ring(*key) for key in [(121.,-2.,14.,6.),(137.,-5.,26.,9.),(147.,5.,32.,11.),
                (154.,13.,32.,11.),(171.,13.,29.,11.),(184.,13.,20.,9.),(185.,14.,19.,8.)]],"Steel")
        m.keeper(np.array((142.,sy*17.,10.1)),Z,3.5,"Copper")
    return m


def build(target=TARGET):
    parts = {k: drink(k) for k in ("coffee_cup","tea_cup","spice_tea_cup","tin_mug","cocktail_glass")}
    parts.update(noodle_bowl=meal(), serving_cloth=linen(), wrench_tool=spanner())
    parts.update({k: records(k) for k in ("datapad","clipboard","scanner")})
    manifest = dict(surfaces=SURFACES, items=[pack("field_"+k,m,target) for k,m in parts.items()])
    (target/"manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    for item in build()["items"]:
        print(f"{item['item']:26} {item['triangles']:6} tris    {item['size_mm']} mm")

