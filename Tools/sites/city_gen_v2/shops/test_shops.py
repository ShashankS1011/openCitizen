"""CPU tests that need neither editor packages nor the original GLB library."""
from __future__ import annotations

from collections import Counter
import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from . import assembly,carve,fountain,layout,marks,publish,verify


class FittedShops(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.city=json.loads(layout.BASE.read_bytes())
        cls.rows=list(layout.assign(cls.city))

    def test_neighbours(self):
        self.assertEqual(len(self.rows),1001)
        self.assertEqual({p.host for p in self.rows if p.closed},layout.SHUT)
        self.assertEqual(len({p.trades for p in self.rows}),len(self.rows))
        self.assertEqual(self.rows,list(layout.assign(self.city)))
        distribution=Counter(i for row in self.rows for i in row.trades)
        self.assertEqual(set(distribution),set(range(16)))
        self.assertLess(max(distribution.values())-min(distribution.values()),25)
        close=0
        for j,row in enumerate(self.rows):
            self.assertEqual(len(set(row.trades)),4)
            for other in self.rows[:j]:
                if math.dist(row.frame[:2],other.frame[:2])<60.:
                    close+=1
                    self.assertFalse(set(row.trades).intersection(other.trades))
                    if not (row.closed or other.closed):
                        self.assertNotEqual(row.run,other.run)
        self.assertEqual(close,351)

    def test_guards(self):
        parts=[{"id":layout.PREFIX+n}for n in ("arcade",*assembly.catalogue(),"pool","pool_glass")]
        plan=publish.sidecar(self.city,parts)
        verify.check_sidecar(plan,self.city)
        plan["instances"][-1][2]+=.01
        with self.assertRaises(ValueError):
            verify.check_sidecar(plan,self.city)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            folder=root/"urban_street_kit"
            folder.mkdir()
            (folder/(layout.ARCADE+".glb")).write_bytes(b"stale geometry")
            with self.assertRaises(ValueError):
                carve.load(root)

    def test_contacts(self):
        for key in assembly.catalogue():
            part=assembly.piece(key)
            groups=part.mesh.triangles()
            self.assertLessEqual(len({a for a,_ in groups if a>=0}),64)
            self.assertEqual(any(solid for _,solid in groups),key in (*layout.RUNS,"shut"))
            for faces in groups.values():
                self.assertTrue(np.isfinite(faces).all())
            if key in (*layout.RUNS,"shut"):
                t=np.concatenate([tri for (_,solid),tri in groups.items() if solid])
                all_faces=np.concatenate((carve.proxy(),t+[0.,0.,layout.FLOOR]))
                deck=verify.Deck(all_faces,layout.FLOOR,.02)
                verify.check_walkway(deck,key=="shut")

    def test_complete_letterplate_caps(self):
        for style in layout.HALLS:
            part=assembly.piece("hall_"+style)
            t=np.concatenate(list(part.mesh.triangles().values()))
            for x,y,z,angle,w,h in marks.TARGETS:
                a=math.radians(angle)
                frame=np.array([[math.cos(a),math.sin(a),0.],
                                [math.sin(a),-math.cos(a),0.],
                                [0.,0.,1.]])
                v=(t-[x,y,z])@frame.T
                # Select the front face of the bronze bezel. The old face
                # is now entirely inside a closed solid, even at its corners.
                face=v[np.max(abs(v[:,:,1]-.0395),axis=1)<.0001]
                self.assertGreater(len(face),0)
                p=face[:,:,[0,2]]
                a,b,c=np.moveaxis(p,1,0)
                def area(u,v):
                    return u[:,0]*v[:,1]-u[:,1]*v[:,0]
                for i in (-1,1):
                    for j in (-1,1):
                        q=np.asarray((i*w*.5,j*h*.5))
                        cross=np.stack((area(b-a,q-a),area(c-b,q-b),area(a-c,q-c)))
                        self.assertTrue(np.any((cross.min(0)>-1.e-8)|(cross.max(0)<1.e-8)),
                                        (style,x,y,z,i,j))

    def test_water_contact(self):
        pts,t,uv=fountain.pools()
        self.assertTrue(np.allclose(pts[:,:2],4.4*(uv-.5)))
        self.assertTrue((np.cross(pts[t[:,1]]-pts[t[:,0]],pts[t[:,2]]-pts[t[:,0]])[:,2]>.0).all())
        p,f,coords=fountain.sheets()
        self.assertTrue(np.isfinite(p).all())
        self.assertTrue(np.all((coords>=0.)&(coords<=1.)))
        a,b,c=np.moveaxis(p[f],1,0)
        normals=np.cross(b-a,c-a)
        self.assertGreater(np.linalg.norm(normals,axis=1).min(),.00001)
        profile=p[coords[:,1]==.5].reshape(4,-1,3)
        for drop in profile:
            self.assertTrue((np.diff(drop[:,2])<.0).all())
            self.assertLess(drop[-1,2],fountain.LOW-.02)
            hit=np.where(drop[:,2]<fountain.LOW)[0][0]
            self.assertLess(abs(np.linalg.norm(drop[hit,:2])-1.719),.016)
            self.assertGreater(drop[0,2],fountain.HIGH)
            self.assertLess(np.linalg.norm(drop[0,:2]),1.30)


if __name__=="__main__":
    unittest.main()
