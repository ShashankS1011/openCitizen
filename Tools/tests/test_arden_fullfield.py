"""CPU-only handoff checks. The real GLB test writes one 2.7 MiB transient file at most."""
import json
import math
from pathlib import Path
import tempfile
from unittest.mock import patch
import unittest
import numpy as np

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"assets"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"unreal"))
import arden_fullfield as c
import build_arden_fullfield as bake
import import_arden_fullfield as load


HERE=Path(__file__).resolve().parent
GLBS=c.ROOT/"Saved/Review/independent23"
FLAT=GLBS.is_dir()
if not FLAT:GLBS=c.INPUT


class Layout(unittest.TestCase):
    def test_density(self):
        layers=np.asarray([c.counts(d) for d in range(1,9)])
        np.testing.assert_array_equal(layers.sum(axis=1),c.COUNTS)
        np.testing.assert_array_equal(layers[-1],[64,25,8])
        self.assertLess(abs(c.plan()["actual_roots_m2"]/c.plan()["nominal_roots_m2"]-1.),.0003)
        # Every prefix increases the density of every layer.
        self.assertGreater(np.diff(layers,axis=0).min(),0)
        for d in [-1,0,9,1.1,True]:
            with self.assertRaises(ValueError):c.counts(d)

    def test_domain(self):
        occupied={}
        for key in c.SCANS:
            previous=[]
            for level in range(1,9):
                rows=c.placements(key,level,.40)
                self.assertEqual(len(rows),c.COUNTS[level-1])
                self.assertTrue(all(q in rows for q in previous))
                previous=rows
                for p in rows:
                    x,y,z=p['anchor_m']
                    self.assertTrue(-1.20<=x<1.20 and -1.20<=z<1.20)
                    self.assertEqual(y,-.02)
                    self.assertTrue(0.<=p['yaw_rad']<2.*math.pi)
                    self.assertTrue(0.<p['upright']<=1.18*1.12)
                if level<8:continue
                for layer in c.LAYERS:
                    pts=np.array([a["anchor_m"][::2] for a in rows if a["layer"]==layer])
                    occupied[(key,layer)]=pts
                    if layer!=12:
                        cell=(pts+1.2)/c.BANDS[layer][0]
                        offsets=np.abs((cell%1.)-.5)
                        self.assertLessEqual(offsets.max(),.40+1.e-8)
                        self.assertEqual(len(set(map(tuple,np.floor(cell)))),len(pts))
                    else:
                        # Signed displacement resolved in the diagonal basis.
                        pt=(pts+1.2)/.6-.5
                        expected=np.array([(i,j) for j in range(4) for i in range(j%2,4,2)])
                        offsets=(pt[:,None,:]-expected[None,:,:]+2.)%4.-2.
                        uv=offsets@np.array([[.5,-.5],[.5,.5]])
                        ok=np.max(np.abs(uv),axis=2)<=.40+1.e-8
                        self.assertTrue((ok.sum(axis=0)==1).all() and (ok.sum(axis=1)==1).all())
        self.assertEqual(len({arr.tobytes() for arr in occupied.values()}),9)

    def test_catalog(self):
        doc=json.loads((c.ROOT/'Content/Data/Planets/megascans_opaque_nanite_manifest.json').read_text())
        for key,(name,suffix,*_) in c.SCANS.items():
            native=doc["packs"][name]
            self.assertEqual(native["primary_variant"],"SM_"+suffix+"_VarA")
            self.assertEqual(Path(native["primary_glb"]).name,c.routes(key,1)[0].name)


class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not GLBS.exists():raise unittest.SkipTest('Need the 3 native VarA GLBs')
        cls.sources={k:bake.read_native(k,GLBS,FLAT) for k in c.SCANS}

    def test_every_patch(self):
        triangles=0;vertices=0
        for k,s in self.sources.items():
            attr,idx=s
            p=attr["POSITION"]
            v=len(p)
            for d in range(1,9):
                rec=bake.make_records(k,d,s)
                vertices+=rec['vertices']
                triangles+=rec['triangles']
                # The expensive 2.2M-vertex mesh is tested as separate plants.
                for i in [0,len(rec["placements"])//2,-1]:
                    q=rec["placements"][i]
                    out,j=bake.combine(s,dict(roots=1,placements=[q]))
                    np.testing.assert_array_equal(idx,j)
                    for a in ["TEXCOORD_0","COLOR_0"]:np.testing.assert_array_equal(out[a],attr[a])
                    norm=np.linalg.norm(out["NORMAL"],axis=1)
                    self.assertLess(np.max(np.abs(norm-1)),2.e-6)
                    self.assertLessEqual(out['POSITION'][:,1].min(),-.02)
                    c0,s0=math.cos(q['yaw_rad']),math.sin(q['yaw_rad'])
                    M=np.diag([q["lateral"],q["upright"],q["lateral"]])@np.array([[c0,0.,-s0],[0.,1.,0.],[s0,0.,c0]])
                    self.assertGreater(np.linalg.det(M),0.)
                    np.testing.assert_allclose((out["POSITION"]-q["anchor_m"])@np.linalg.inv(M),p,atol=4.e-7)
                    recovered=out["NORMAL"]@M.T
                    recovered/=np.linalg.norm(recovered,axis=1,keepdims=True)
                    ideal=attr["NORMAL"]/np.linalg.norm(attr["NORMAL"],axis=1,keepdims=True)
                    np.testing.assert_allclose(recovered,ideal,atol=4.e-7)
        self.assertEqual(vertices,13623692);self.assertEqual(triangles,10494084)

    def test_d1_reimport(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            root=Path(temp)
            order=[]
            for key in c.SCANS:
                order.append(bake.make_records(key,1,self.sources[key]))
            r=order[0];src=self.sources[r['key']]
            bake.write(root,src,r)
            filename=root/r["file"]
            load.check_geometry(r,filename)
            attrs,idx=bake.read_glb(filename)
            aa,jj=bake.combine(src,r)
            for k in attrs:np.testing.assert_array_equal(attrs[k],aa[k])
            np.testing.assert_array_equal(idx,jj)
            self.assertEqual(int(idx.max()),r['vertices']-1)
            raw=filename.read_bytes()
            digest=r["sha256"]
            bake.write(root,src,r)
            self.assertEqual(filename.read_bytes(),raw)
            self.assertEqual(r["sha256"],digest)
            filename.write_bytes(raw[:-1])
            with self.assertRaises(ValueError):load.check_geometry(r,filename)

    def test_metadata(self):
        all_rows=[bake.make_records(k,d,self.sources[k]) for d in range(1,9) for k in self.sources]
        with tempfile.TemporaryDirectory(dir=HERE) as temp,patch.object(load,"check_geometry") as mocked:
            root=Path(temp)
            def verify(rows,levels=None):
                (root/"manifest.json").write_text(json.dumps(dict(plan=c.plan(),version=1,patches=rows,levels=list(range(1,9)))))
                return load.records(root,levels=levels)
            self.assertEqual(len(verify(all_rows)),24)
            self.assertEqual(len(verify(all_rows,[1,4,8])),9)
            self.assertEqual(mocked.call_count,33)
            with self.assertRaises(ValueError):verify(all_rows[1:])
            with self.assertRaises(ValueError):verify(all_rows[:-1]+all_rows[:1])
            for field,value in [("file","../anything.glb"),("source","/Game/Different"),("target","/Game/Wrong"),("level",3),("roots",43),("triangles",1)]:
                with self.assertRaises(ValueError):verify([dict(all_rows[0],**{field:value})]+all_rows[1:])
            all_rows[-1]["placements"][0]["anchor_m"][0]+=.0001
            with self.assertRaises(ValueError):verify(all_rows)


if __name__=='__main__':unittest.main()

