"""Replay the roof revision from the untouched Kharis recipe."""
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.spatial import cKDTree

from Tools.sites.city_gen_v2 import mesh_contacts
from Tools.sites.city_gen_v2.kharis_roofs import bay, build, eave_layout, eaves, headers, layout
from Tools.sites.city_gen_v2.kharis_craft import homes
from Tools.sites.city_gen_v2.kharis_windows import shell
from Tools.sites.city_gen_v2.kharis_windworks.clearance import turn


def rays(triangles,x,y,up):
    """Cast a lattice of independent vertical rays onto actual GLB faces."""
    grid = np.stack(np.meshgrid(x,y),axis=-1)
    hits = np.zeros(grid.shape[:2],bool)
    q = triangles[:,:,:2].astype(float)
    a,b = q[:,1]-q[:,0], q[:,2]-q[:,0]
    det=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    for k in np.flatnonzero(det*up>1.e-11):
        lo,hi=q[k].min(0)-1.e-7,q[k].max(0)+1.e-7
        i,j=x.searchsorted((lo[0],hi[0]))
        l,m=y.searchsorted((lo[1],hi[1]))
        if i==j or l==m:
            continue
        d=grid[l:m,i:j]-q[k,0]
        u=(d[:,:,0]*b[k,1]-d[:,:,1]*b[k,0])/det[k]
        v=(a[k,0]*d[:,:,1]-a[k,1]*d[:,:,0])/det[k]
        hits[l:m,i:j] |= (u>=-1.e-6)&(v>=-1.e-6)&(u+v<=1.000001)
    return hits


class DistrictRoofs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=json.loads(build.OUT.read_bytes())
        cls.installed=build.installed(build.KIT)
        cls.source=homes.catalog()[0]

    def test_placed_in_original_frame(self):
        rows=self.source["instances"]
        _,protected=layout.street_with_fittings()
        seats=self.plan["anchors"]
        self.assertEqual(len(seats),2644)
        self.assertEqual(sorted({a[0] for a in seats}),[a[0] for a in seats])
        self.assertFalse(protected.intersection(a[0] for a in seats))
        self.assertTrue(any(len(a)==9 and a[8]!=1 for a in seats))
        for anchor,r in zip(seats,self.plan["instances"],strict=True):
            src=rows[anchor[0]]
            self.assertEqual(self.source["block_part_ids"][src[0]],bay.HOST)
            self.assertEqual(anchor[1:],[bay.HOST,*src[2:]])
            self.assertEqual(r[1:],src[1:6])

    def test_districts_and_clear_sky(self):
        names=[n.removeprefix("krf_roof_") for n in self.plan["block_part_ids"]]
        districts=self.plan["survey"]["districts"]
        self.assertEqual(districts.keys(),layout.DISTRICTS.keys())
        rows=self.plan["instances"]
        for k,h in districts.items():
            self.assertLessEqual(h.keys(),layout.DISTRICTS[k].keys())
            self.assertGreaterEqual(len(h),8)
        self.assertEqual(sum((Counter(c)for c in districts.values()),Counter()),
                         Counter(names[r[0]] for r in rows))
        for a,b in cKDTree([r[2:4]for r in rows]).query_pairs(19.):
            u,v=names[rows[a][0]],names[rows[b][0]]
            d=np.linalg.norm(np.subtract(rows[a][2:4],rows[b][2:4]))
            if u==v:self.assertGreaterEqual(d,layout.SEPARATION.get(u,6.05))
            if u in layout.CHIMNEYS and v in layout.CHIMNEYS:self.assertGreaterEqual(d,7.3)

    def test_coping_is_original_and_centre_closed(self):
        x=np.linspace(-1.54,1.54,75)
        for rec in self.installed:
            model=rec["id"]
            with self.subTest(model=model):
                b=(build.KIT/(model+".glb")).read_bytes()
                parts={n:(f,i) for n,f,i in shell._read(b)}
                for coat,streams,ids in bay.original():
                    kept,order=parts[coat]
                    np.testing.assert_array_equal(ids,order[:len(ids)])
                    for k,src in streams.items():
                        np.testing.assert_array_equal(src,kept[k][:len(src)])
                tri=shell.read_triangles(b)
                self.assertTrue(rays(tri[tri[:,:,2].max(1)<.71],x,x,-1).all())
                solid=shell.read_triangles((build.KIT/(model+"_c.glb")).read_bytes())
                self.assertTrue(rays(solid,x,x,1).all())
                self.assertEqual(len(np.unique(mesh_contacts.groups(tri))),1)

    def test_weather_deck_pockets_and_frame(self):
        plans,stats=eave_layout.survey()
        doc=headers.layer(plans,stats)
        self.assertEqual(doc,json.loads(headers.OUT.read_bytes()))
        self.assertEqual(len(doc["anchors"]),1918)
        self.assertEqual(len(doc["instances"]),2797)
        self.assertEqual(stats["kept"]["full_interior"],47)
        for plan,seats in plans.items():
            self.assertTrue(seats)
            for seat in seats:
                row=self.source["instances"][seat.anchor]
                self.assertEqual(row[5],seat.pose[3])
                self.assertIn(round(seat.pose[2]-row[4],3),(3.6,7.2,10.8))
            cells=list(eaves.cells(plan))
            for a,b in plan.terraces:
                self.assertFalse(any(abs(i-a)<2 and abs(j-b)<2 for i,j in cells))
            for suffix in ["","_c"]:
                tri=shell.read_triangles((headers.SOURCE/(plan.name+suffix+".glb")).read_bytes())
                x=np.linspace(-plan.width/2+.10,plan.width/2-.10,87)
                y=np.linspace(-plan.depth/2+.10,plan.depth/2-.10,63)
                self.assertTrue(rays(tri,x,y,1).all(),plan.name+suffix)
                if not suffix:
                    self.assertEqual(len(np.unique(mesh_contacts.groups(tri))),1,plan.name)
                    for a,b in plan.terraces:
                        # Above the substrate the original terrace is still the walking surface.
                        mid=tri.mean(axis=1)
                        self.assertFalse(np.any((np.abs(mid[:,0]-a)<1.95)&(np.abs(mid[:,1]-b)<1.95)
                                                &(mid[:,2]>eaves.BED+.004)))

    def test_approve_checked_exports(self):
        with TemporaryDirectory() as tmp:
            env=build.compile_kit(Path(tmp))
            self.assertEqual(build.installed(Path(tmp)),self.installed)
            self.assertEqual(build.layer(Path(tmp),env),self.plan)

