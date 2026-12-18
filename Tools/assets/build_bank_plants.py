"""Generate the emergent plants of Arden's sheltered banks.

Metres, Z up. Every leaf has a folded keel and a curved centre line.
Per-leaf colour, lengthwise veins and seed heads share one UV chart and
one opaque, two-sided material. No cards, opacity masks or image files.
"""
from __future__ import annotations

import json
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from Tools.blender.ships_v7.wyvern_refit_mesh import Glb, to_y_up

DEST = ROOT / "SourceAssets/generated/bank_plants"
UP = np.array([0., 0., 1.])


def vector(phi):
    return np.array([cos(phi),sin(phi),0.])


def unit(v):
    return v / np.linalg.norm(v,axis=-1,keepdims=True).clip(1.e-10)


class Bunch:
    def __init__(self, seed):
        self.rng = Random(17571+seed)
        self.charts = []
        self.indices = []
        self.offset = 0

    def strip(self, points, slot, round_stem=False):
        rows, cols, _ = points.shape
        # Use chordal normals along the curve, retaining the cross-leaf
        # gradient. Join normals across the longitude seam of a round stem.
        dv, du = np.gradient(points,axis=(0,1))
        if round_stem:
            du[:,0] = du[:,-1] = .5*(points[:,1]-points[:,-2])
        normals = unit(np.cross(du,dv))
        uv = np.zeros((rows,cols,2))
        uv[:,:,0] = (slot+.051+.898*np.linspace(0.,1.,cols))/8.
        uv[:,:,1] = .017+.966*np.linspace(0.,1.,rows)[:,None]
        self.charts.append(np.concatenate((points,normals,uv),axis=2).reshape(-1,8))
        for j in range(rows-1):
            for i in range(cols-1):
                k = self.offset+j*cols+i
                self.indices.extend((k,k+1,k+cols, k+cols,k+1,k+cols+1))
        self.offset += points.shape[0]*cols

    def blade(self, root, phi, height, reach, fall, width, slot):
        rnd = self.rng.uniform
        axis = vector(phi)
        side = vector(phi+tau*.25)
        curl = rnd(-.88,.88)
        kink = rnd(-.13,.13)
        roll = rnd(-.19,.19)
        bend = rnd(1.17,2.4)
        rows = []
        for t in np.linspace(0.,1.,10):
            # Mature leaves sag beyond the middle. Short young leaves
            # hug the sheath. Keep a little width at the tip for a clean UV.
            s = height*t - fall*t**3.45
            mid = root + UP*s + axis*reach*(t**bend) + side*kink*t*t
            tangent = unit(UP*(height-3.45*fall*t**2.45)+axis*(bend*reach*t**(bend-1.))+side*(2.*kink*t))
            edge = unit(np.cross(tangent,axis))
            outward = np.cross(edge,tangent)
            angle = roll + curl*t*t
            cross = edge*cos(angle) + outward*sin(angle)
            ridge = outward*cos(angle) - edge*sin(angle)
            w = width*(.36+.69*min(1.,t*3.4))*(1.-.948*t**3.2)
            rows.append((mid-cross*w,mid+ridge*w*(.42-.21*t),mid+cross*w))
        self.strip(np.array(rows),slot)

    def spike(self, root, phi, height, flowering):
        # A tapered round stem, an ochre female spike with narrower old
        # pollen tuft and a short bare tip. All axes meet at the same stalk.
        axis = vector(phi)
        tilt = self.rng.uniform(.06,.24)
        def centre(z):
            return root+UP*z+axis*((z/height)**1.9*tilt)
        def tube(sections,slot,segments,ruffle):
            rows=[]
            for z,r in sections:
                tangent=unit(UP+axis*(1.9*tilt/height*(z/height)**.9))
                i=unit(np.cross(tangent,axis))
                j=np.cross(tangent,i)
                ring=[]
                for k in range(segments):
                    a=tau*k/segments
                    p=centre(z)+r*(i*cos(a)+j*sin(a))*(1.+self.rng.uniform(-ruffle,ruffle))
                    ring.append(p)
                rows.append(ring + [ring[0]])
            self.strip(np.array(rows),slot,True)
        tube([(height*t,.0073-.0053*t) for t in np.linspace(0.,1.,9)],4,7,0.)
        z0=height-self.rng.uniform(.25,.34)
        r=self.rng.uniform(.012,.017)
        length=self.rng.uniform(.147,.195)
        tube([(z0+t*length, f*r) for t,f in
              [(0.,.14),(.023,.77),(.06,.96),(.20,1.04),(.51,1.),(.88,.94),(.97,.82),(1.,.14)]],5,10,.048)
        if flowering:
            tube([(z0+length+.013+q*.061,r*f) for q,f in
                  [(0.,.21),(.09,.54),(.50,.43),(.91,.34),(1.,.12)]],6,8,.132)

    def build(self, tag, tall):
        rnd=self.rng.uniform
        fans = self.rng.randint(4,6) if tall else self.rng.randint(3,5)
        for j in range(fans):
            phase = tau*j/fans+rnd(-.42,.42)
            root = vector(phase)*rnd(.05,.205) - UP*rnd(.081,.111)
            size = rnd(.74,1.11)
            if tall and (j==0 or self.rng.random()<.46):
                self.spike(root,phase,rnd(1.26,1.65)*size,self.rng.random()>.4)
            count = self.rng.randint(8,12) if tall else self.rng.randint(11,17)
            for i in range(count):
                old = (i+.5)/count
                turn = phase + i*(3.083 if tall else 2.39996)+rnd(-.43,.43)
                colour = self.rng.choices([0,1,2,3,7],[4,3,1+3*old,old**3*3,old**4])[0]
                h=(rnd(.876,1.29) if tall else rnd(.422,.83))*size
                h *= 1.-.20*old
                reach = rnd(.18,.28)*(1.04+old*1.31)*size
                droop = min(h-.14,h*(old**1.38)*rnd(.47,1.13))
                self.blade(root+vector(turn)*(.027*old),turn,h,reach,droop,
                           (.014 if tall else .009)*rnd(.58,1.23),colour)
        return self.mesh(tag)

    def mesh(self, tag):
        data=np.vstack(self.charts)
        xyz=data[:,:3]
        norms=data[:,3:6]
        uv=data[:,6:]
        ix=np.array(self.indices,dtype='<u4')
        tris=xyz[ix].reshape(-1,3,3)
        cross=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        assert np.all(np.linalg.norm(cross,axis=1)>1.e-9)
        assert np.max(abs(np.linalg.norm(norms,axis=1)-1.))<1.e-6 and np.isfinite(data).all()
        slots=np.floor(uv[ix,0].reshape(-1,3)*8.)
        assert np.all(np.ptp(slots,axis=1)==0)
        mesh=Glb()
        mesh.doc['asset']['generator']='Arden bank plants'
        material=mesh.material("WaterMargin")
        mesh.doc["materials"][material]["doubleSided"]=True
        attributes={key:mesh.add(np.ascontiguousarray(value,dtype='<f4'),key)
                    for key,value in [('POSITION',to_y_up(xyz)),('NORMAL',to_y_up(norms)),('TEXCOORD_0',uv)]}
        primitive=dict(indices=mesh.add(ix,"indices"),material=material,attributes=attributes)
        mesh.doc["nodes"].append({"name":tag,"mesh":0})
        mesh.doc["scenes"][0]["nodes"].append(0)
        mesh.doc["meshes"].append({"name":tag,"primitives":[primitive]})
        record=dict(item=tag,triangles=int(len(ix)//3),size_cm=np.round(100*np.ptp(xyz,axis=0),3).tolist(),
                    bottom_cm=round(100*float(xyz[:,2].min()),3))
        return mesh,record


def models():
    for i,tag in enumerate(("rush_01","rush_02","sedge_01","sedge_02","sedge_03")):
        yield Bunch(i).build(tag,i<2)


if __name__=="__main__":
    DEST.mkdir(parents=True,exist_ok=True)
    records=[]
    for mesh,record in models():
        mesh.write(DEST/(record["item"]+".glb"))
        print(record)
        records.append(record)
    (DEST/"manifest.json").write_text(json.dumps(records,indent=2)+"\n")

