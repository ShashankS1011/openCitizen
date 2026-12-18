"""Eyewear and comms for the port residents, measured in mm.

The front origin is on the bridge, 4 mm ahead of the nose landmark.
+X is the wearer's left, +Z up, -Y forward before the glTF conversion.
A single section uses the existing Fieldware surface keys. A second,
lightly curved optical surface catches the environment on oblique views.
"""
from __future__ import annotations

import json
from math import cos, sin, pi, tau, copysign
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Tools.assets.build_fieldware import Mesh, pack, path, X, Y, Z
from Tools.blender.ships_v7.wyvern_refit_mesh import Glb, to_y_up

OUTPUT = Path(__file__).resolve().parents[2]/"SourceAssets/generated/optics"
STEPS = 56


def outline(t, side, wire):
    # Slight pantoscopic tilt with an upswept temple. The rim recedes
    # toward the ears, following the cheek. Keep the bridge open.
    def shape(q, power):
        return copysign(abs(q)**power, q)
    x = shape(cos(t), .89 if wire else .57)
    z = shape(sin(t), .92 if wire else .56)
    u = (24.5 if wire else 26.4)*x*(1.+.055*z)
    h = (21.1 if wire else 17.3)*z
    return np.array([(33.9+u)*side, .127*(u+21.)-.059*h, h+1.32*x-1.4])


def pane(side, wire):
    # Crown sag 1.6 mm over the clear aperture. The outer ring ends
    # inside the retaining channel. Use a shared vertex per radial spoke.
    band = [outline(i*tau/STEPS,side,wire) for i in range(STEPS)]
    centre = np.mean(band, axis=0)
    points = [centre - 1.6*Y]
    uvs = [(.5,.5)]
    triangles = []
    for layer in range(1,6):
        r = layer/5.
        first = len(points)
        for i, p in enumerate(band):
            p = centre + r*(p-centre) - 1.6*(1.-r*r)*Y
            points.append(p)
            uvs.append((.5+.5*r*cos(i*tau/STEPS),.5+.5*r*sin(i*tau/STEPS)))
            a, b = first+i, first+(i+1)%STEPS
            if layer==1:
                triangles.append([0,a,b])
            else:
                triangles.extend([[a-STEPS,a,b],[a-STEPS,b,b-STEPS]])
    p, t = np.array(points), np.array(triangles)
    if side<0:
        t = t[:,::-1]
    a,b,c = p[t].transpose(1,0,2)
    normal = np.cross(b-a,c-a)
    assert (normal[:,1] < 0.).all()
    n = np.zeros_like(p)
    for i in range(3):
        np.add.at(n,t[:,i],normal)
    n /= np.linalg.norm(n,axis=1)[:,None]
    return to_y_up(p*.001), to_y_up(n), np.array(uvs), t


def temple(m, side, wire):
    # Nominal ear location 76 mm outboard, 112 mm behind the bridge.
    # Pin joint, enamel bezel, inlaid temple conductor and soft ear tip.
    s = float(side)
    tone = "Copper" if wire else "Gunmetal"
    x = 64.0*s
    a = np.array([x,6.6,7.3])
    m.beam(a-6.4*s*X,a+1.4*s*X,3.2,4.1,tone,cut=.44)
    m.pipe(a-2.61*Z,a+2.61*Z,1.95,"Seal",14)
    m.keeper(a+2.59*Z,Z,1.22,"Brass" if wire else "Steel",10)
    v = np.array([s*76.,32.,8.1])
    m.beam(a,v,2.75,5.2 if wire else 8.4,"Ink",cut=.59)
    v2 = np.array([s*84.75,100.,11.9])
    m.beam(v-.4*Y,v2,2.32,3.9 if wire else 5.75,tone,cut=.45)
    m.beam(v+1.15*s*X+.6*Y,v2+1.05*s*X-3.*Y,.37,1.88,"Ink",cut=.08)
    strip = 1.38*s*X
    m.beam(np.array([s*66.,12.,7.4])+strip, v-4.*Y+strip, .43,1.36,
           "Brass" if wire else "Jade",cut=.1)
    m.keeper(np.array([s*68.2,12.4,7.4]),X*s,1.2,"Brass" if wire else "Steel")
    if not wire:
        m.beam(np.array([s*68.4,12.8,9.45]),np.array([s*71.0,18.2,9.55]),.6,.66,"Cyan",cut=.12)
        for k in range(4):
            o = np.array([s*(71.94+k*.94),20.4+k*2.,6.78])
            m.pipe(o-Z,o+1.63*Z,.32,"Steel",6)
    path(m,[v2-7.*Y-.81*s*X,v2,[s*85.2,106.,12.3],[s*83.7,114.,11.2],
            [s*81.4,121.,6.4],[s*78.,131.,-7.]],
         2.16 if wire else 2.65,"Rubber",10)



def frame(wire):
    m = Mesh()
    for side in (1,-1):
        p = [outline(i*tau/STEPS,side,wire) for i in range(STEPS+1)]
        path(m,p,1.29 if wire else 1.83,"Copper" if wire else "Ink",10)
        lower = [outline(i*tau/STEPS,side,wire)-1.18*Y for i in range(28,56)]
        path(m,lower,.33 if wire else .61,"Brass" if wire else "Steel",6)
        brow = [outline(i*tau/STEPS,side,wire)+.66*Z for i in range(1,27)]
        path(m,brow,1.14 if wire else 1.88,"Ink",9)
        if not wire:
            path(m,np.array(brow[1:10])-1.79*Y,.33,"Jade",6)
        # Rivets and articulated rubber pads at the inner rims.
        t = 2.99
        root = outline(t,side,wire)
        path(m,[root,root+2.*Y,[side*8.6,4.6,1.3],[side*9.77,8.63,-2.4]],.74,"Steel",8)
        m.box([side*9.77,8.64,-2.37],[3.2,5.8,8.8],"Seal",1.46,.93,
              basis=(.95*X+side*.312*Z,Y,.95*Z-side*.312*X))
        temple(m,side,wire)
        pin = outline(.38,side,wire)-1.19*Y
        m.keeper(pin,-Y,.96,"Brass" if wire else "Steel",10)
    # A high, swept bridge clears the nose. Terminate the bars well
    # inside the retaining channel, even at the narrow frame size.
    band = 2.79 if wire else 2.67
    edges = outline(band,1,wire)
    bar = []
    for x in np.linspace(-1,1,14):
        bar.append([x*edges[0],edges[1]-(1.-x*x)*2.85,edges[2]+(1.-x*x)*3.55])
    path(m,bar,1.54 if wire else 1.95,"Copper" if wire else "Ink",10)
    if not wire:
        rim = outline(2.42,1,wire)
        path(m,[[-rim[0],rim[1],rim[2]],[0.,-1.6,15.4],rim],1.12,"Gunmetal",8)
    return m


def add_glass(target, spec, wire):
    dst = target/(spec["item"]+".glb")
    glb = Glb(dst)
    p,n,uv,t = pane(1,wire)
    q,m,st,u = pane(-1,wire)
    indices = np.vstack((t,u+len(p))).astype("<u4")
    attr = {k:glb.add(np.vstack(a).astype("<f4"),k) for k,a in
            (("POSITION",(p,q)),("NORMAL",(n,m)),("TEXCOORD_0",(uv,st)))}
    glass = {"material":glb.material("ClearOptic"),"indices":glb.add(indices.ravel(),"indices"),
             "attributes":attr}
    glb.doc["meshes"][0]["primitives"].append(glass)
    glb.doc["asset"]["generator"] = "SpaceGame / Optics"
    glb.write(dst)
    spec["triangles"] += len(indices)
    spec["lenses"] = True


def build(target=OUTPUT):
    target.mkdir(exist_ok=True,parents=True)
    records = []
    for name, wire in (("ledger",False),("filigree",True)):
        record = pack(name, frame(wire), target)
        add_glass(target,record,wire)
        records.append(record)
    (target/"manifest.json").write_text(json.dumps(records, indent=2)+"\n",encoding="utf-8")
    return records


if __name__=="__main__":
    for row in build():
        print(row)

