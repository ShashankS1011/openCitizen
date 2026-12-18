"""Small botanical meshes for the woodland floor, in metres with Z up.

Sample the existing ambientCG atlases for their silhouettes. Triangles
follow the lobes and folds. The original colour maps stay untouched.
Each group has one material slot for opaque instanced rendering.
"""
from __future__ import annotations

from functools import lru_cache
import json
from math import cos, sin, tau, pi
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import Delaunay

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from Tools.assets.build_bank_plants import Bunch, UP, unit, vector

DEST = ROOT / "SourceAssets/generated/woodland"
AMBIENT = ROOT / "SourceAssets/ambientcg"


@lru_cache()
def atlas(num):
    key = f"LeafSet{num:03d}"
    with Image.open(AMBIENT/key/f"{key}_1K-JPG_Opacity.jpg") as source:
        alpha = np.asarray(source.convert("L"))
    labels, _ = ndimage.label(alpha > 175)
    components = []
    for index, box in enumerate(ndimage.find_objects(labels),1):
        if min(v.stop-v.start for v in box) < 95:
            continue
        rows, cols = box
        inside = labels[box] == index
        # Move in by two texels for filtering near the serrated border.
        mask = ndimage.binary_erosion(inside,iterations=2)
        edge = mask & ~ndimage.binary_erosion(mask)
        y,x = np.nonzero(edge)
        pts = np.stack((x,y),axis=1)
        _, first = np.unique((pts//13),axis=0,return_index=True)
        interior = np.argwhere(mask)[...,::-1]
        anchors = interior[((interior[:,0]+14)%46==0) & ((interior[:,1]+21)%39==0)]
        pts = np.unique(np.concatenate([pts[first],anchors]),axis=0).astype(float)
        faces = Delaunay(pts).simplices
        tri = pts[faces]
        xy = np.concatenate([.5*(tri+np.roll(tri,1,axis=1)),tri.mean(axis=1,keepdims=True)],axis=1)
        ij = np.rint(xy).astype(int)
        select = inside[ij[:,:,1],ij[:,:,0]].all(axis=1)
        a,b,c = tri.transpose(1,0,2)
        area = abs((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])
        faces = faces[select & (area>18)]
        used, ids = np.unique(faces,return_inverse=True)
        pts = pts[used]
        # Make +Z face the camera when the leaf lies on the soil.
        faces = ids.reshape(-1,3)
        uv = (pts+np.array([cols.start+.5,rows.start+.5]))/np.array(alpha.shape[::-1])
        components.append((pts,uv,faces))
    if len(components) != {16:6,27:9}[num]:
        raise ValueError(f"Missing leaves from {key}")
    return components


class Group(Bunch):
    def leaf(self, num, index, position, phi, length, roll):
        pts, uv, faces = atlas(num)[index]
        dims = np.ptp(pts,axis=0)
        center = (np.max(pts,axis=0)+np.min(pts,axis=0))*.5
        x,y = ((pts-center)/dims).T
        axis,side = vector(phi),vector(phi+pi*.5)
        bend = self.rng.uniform(.065,.24)
        cup = (.24+.26*roll)*x*x + bend*y*y
        rib = .066*abs(x) + .026*np.cos(16*y+2.*x)*x
        height = cup + rib + x*roll*.091 + .021*np.cos(x*6.+y*3.)
        height -= height.min()
        # The midrib rests in the duff. Broken hems curl up off it.
        surface = position + length*(-y[:,None]*axis+x[:,None]*side*(dims[0]/dims[1])+
                                     height[:,None]*UP)
        tri = surface[faces]
        cross = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        if np.min(cross[:,2])<=0.:
            raise ValueError("inverted leaf")
        normals = np.zeros_like(surface)
        for side_idx in range(3):
            np.add.at(normals,faces[:,side_idx],cross)
        chart = np.zeros_like(uv)
        chart[:,0] = ((2 if num==16 else 3)+.051+.898*uv[:,0])/8.
        chart[:,1] = .017+.966*uv[:,1]
        self.charts.append(np.hstack((surface,unit(normals),chart)))
        self.indices.extend((faces+self.offset).reshape(-1))
        self.offset+=len(surface)

    def drifts(self,num):
        rnd=self.rng.uniform
        choices=list(range(len(atlas(num))))
        self.rng.shuffle(choices)
        for i in range(5 if num==16 else 4):
            phi = i*2.4+rnd(-.31,.31)
            distance = rnd(.049,.129) if i else 0.
            p = distance*vector(phi)+UP*(.00065+.0009*(i%2))
            self.leaf(num,choices[i],p,rnd(-.85,.85)+(pi if i==1 else 0.),
                      rnd(.075,.128) if num==16 else rnd(.071,.113),rnd(.1,1.))

    def spindle(self,centres,radii,slot,segments,axis0=None,axis1=None,ruffle=0.):
        theta=np.linspace(0.,tau,segments+1)
        ax=vector(0.) if axis0 is None else axis0
        ay=vector(pi*.5) if axis1 is None else axis1
        ring=np.cos(theta)[:,None]*ax+np.sin(theta)[:,None]*ay
        ray=ring*(1.+ruffle*np.cos(theta*5))[:,None]
        self.strip(np.asarray(centres)[:,None,:]+np.asarray(radii)[:,None,None]*ray[None,:,:],slot,True)

    def needles(self,count):
        rnd=self.rng.uniform
        for i in range(count):
            phi=rnd(-.98,.98)+(pi if i%3 else 0.)
            start=vector(rnd(0.,tau))*rnd(.002,.14)
            side=vector(phi+pi*.5)
            n=np.linspace(0.,1.,4)
            width=rnd(.0013,.0023)
            length=rnd(.066,.125)
            z=rnd(.001,.006)+np.square(n-.42)*rnd(.011,.034)
            z-=z.min()-.0004-.00025*(i%5)
            spine=start+np.outer(n-.5,vector(phi))*length+np.outer(n*n,side)*rnd(-.019,.019)+np.outer(z,UP)
            edge=width*(1.-.81*n**4)
            direction=side+UP*rnd(-.56,.56)
            self.strip(spine[:,None,:]+edge[:,None,None]*direction[None,None,:]*np.array([.5,-.5])[None,:,None],0)

    def cone(self):
        # Phyllotaxis around the long axis, overlapping scales with raised tips.
        axis, rim = vector(.24),vector(.24+pi*.5)
        centre=.019*UP
        self.spindle([centre+axis*z for z in [-.046,-.025,.029,.042]],
                     [.003,.011,.009,.001],1,10,rim,UP)
        for i in range(58):
            theta = 2.39996323*i
            radial = rim*cos(theta)+UP*sin(theta)
            tangent = UP*cos(theta)-rim*sin(theta)
            s = (i+.5)/58
            radius=.007+.012*sin(s*pi)**.68
            root=centre+axis*((s-.5)*.073-.007)
            rows=[]
            for f, breadth in [(0.,.001),(.64,.006),(1.,.0048)]:
                from_axis=radius*(.45+.55*f)
                lip=root+axis*(.017*f)+radial*from_axis
                rows.append([lip+tangent*breadth*k + radial*.00135*(1.-abs(k)) for k in (-1.,0.,1.)])
            self.strip(np.array(rows),1)

    def sorrel(self):
        rnd=self.rng.uniform
        for i in range(11):
            phi=i*2.4
            root=vector(phi)*rnd(0.,.088)-UP*.013
            top=root+vector(phi+rnd(-.75,.75))*rnd(.012,.075)+UP*rnd(.045,.129)
            self.spindle([root,.42*root+.58*top+UP*.009,top],[.00105,.00078,.00049],5,4)
            size=rnd(.019,.035)
            tilt=rnd(-.18,.52)
            for j in range(3):
                azimuth=phi+j*tau/3+rnd(-.14,.14)
                axis, across=vector(azimuth),vector(azimuth+pi*.5)
                rows=[]
                for t,w in [(0.,.024),(.42,.34),(.80,.54),(.96,.408),(1.,.24)]:
                    row=[]
                    for k in (-1.,-.5,0.,.5,1.):
                        # Paired heart lobes with an actual fold down the midrib.
                        lobe=t+.20*abs(k)*t**4-.126*(1.-abs(k))*t**6
                        h=t*tilt+.33*w*abs(k)-.17*t*t
                        row.append(top+size*(axis*lobe+across*(w*k)+UP*h))
                    rows.append(row)
                self.strip(np.array(rows)[:,::-1,:],4)


def models():
    for idx, tag in enumerate(("needles","cone","oak","maple","sorrel")):
        group=Group(108+idx)
        if tag=="needles": group.needles(47)
        elif tag=="cone":
            group.needles(14)
            group.cone()
        elif tag=="oak": group.drifts(16)
        elif tag=="maple": group.drifts(27)
        elif tag=="sorrel": group.sorrel()
        mesh, record=group.mesh("floor_"+tag)
        mesh.doc["asset"]["generator"]="Arden forest floor"
        mesh.doc["materials"][0]["name"]="Woodland"
        yield mesh,record


if __name__ == "__main__":
    DEST.mkdir(parents=True,exist_ok=True)
    records=[]
    for mesh,record in models():
        mesh.write(DEST/(record["item"]+".glb"))
        print(record)
        records.append(record)
    (DEST/"manifest.json").write_text(json.dumps(records,indent=2)+"\n")

