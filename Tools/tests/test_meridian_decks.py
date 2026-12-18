"""Check nine flight surfaces from original collision and bevelled geometry."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import unittest

import numpy as np

from Tools.sites.city_gen_v2 import harbour_deck as art, build_meridian_next_chunks as street
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal.import_meridian_decks import check

ROOT=Path(__file__).resolve().parents[2]


def triangulate(b):
    mesh=street.ChunkMesh(street.SLOTS)
    art.build(mesh,street.SLOT_IDX,lambda *p:p,b)
    groups=mesh.triangles()
    if any(c for _,c in groups):
        raise ValueError("A trim surface created new collision")
    return np.concatenate(list(groups.values())).astype(np.float64)


def slices(faces):
    # Intersect non-axis-aligned scans across every course. The intervals must
    # meet end to end. A double layer can hide a gap from the area check.
    half=faces[:,:,0].max()
    for axis in (0,1):
        x=faces[:,:,axis]
        y=faces[:,:,1-axis]
        x1=np.roll(x,-1,axis=1)
        y1=np.roll(y,-1,axis=1)
        for u in (.04181,1.21289,half*.1279,half*.26873,half*.57398,half*.81033,
                  half-7.3922,half-6.715,half-5.321,half-4.106,half-1.315):
            for line in (u,-u):
                mask=(x<line)!=(x1<line)
                ys=y[mask]+(line-x[mask])*(y1[mask]-y[mask])/(x1[mask]-x[mask])
                rows=np.sort(ys.reshape(-1,2),axis=1)
                rows=rows[rows[:,0].argsort()]
                cap=min(half,2*half-8-abs(line))
                np.testing.assert_allclose(np.r_[-cap,rows[:,1]],np.r_[rows[:,0],cap],rtol=0,atol=8e-6)


class ApronTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chunks=json.loads(street.DEFAULT_SPEC.read_text())["chunks"]
        cls.pads={b["number"]:(c,b) for c in chunks for b in c.get("berths",[])}
        assert set(cls.pads)==set(range(1,10))

    def test_coverage(self):
        for _,b in self.pads.values():
            with self.subTest(berth=b["number"]):
                p=triangulate(b)
                area=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])[:,2]/2
                self.assertGreater(area.min(),1e-5)
                self.assertLess(len(p),54000)
                self.assertAlmostEqual(area.sum(),(b["size"]+20)**2-128,places=3)
                self.assertLessEqual(p[:,:,2].max(),0.)
                self.assertGreaterEqual(p[:,:,2].min(),-.018001)
                slices(p)

    def test_inlaid_digits_share_their_surface(self):
        from collections import Counter
        from Tools.sites.city_gen_v2.landing_marks import registration
        from Tools.site_letters import outline

        def area(t):
            points = np.asarray(t)
            x, y = (points[:,1:] - points[:,0:1]).transpose(2,0,1)
            return .5 * (x[:,0]*y[:,1] - x[:,1]*y[:,0])

        for i, (_, b) in self.pads.items():
            rim, patches = registration(i)
            edges = Counter((pts[j-1],p) for pts,_ in patches for j,p in enumerate(pts))
            exterior = {(rim[j-1],p) for j,p in enumerate(rim)}
            self.assertEqual({(a,z) for a,z in edges if (z,a) not in edges}, exterior)
            self.assertEqual(max(edges.values()),1)
            self.assertGreater(area([t for t,_ in patches]).min(),0.)
            vertices, faces = outline(f"{i:02d}", .63, .32)
            ink = area(np.asarray(vertices)[np.asarray(faces)]).sum()
            self.assertAlmostEqual(area([t for t,paint in patches if paint]).sum(),ink,places=12)
            # The actual exported triangles are at flight height, even for
            # numerals with counters and on the smaller service berths.
            mesh = street.ChunkMesh(street.SLOTS)
            art.build(mesh,street.SLOT_IDX,lambda *p:p,b)
            inlay = mesh.triangles()[street.SLOT_IDX["mn_stair_stone"],False]
            self.assertTrue(np.all(inlay[:,:,2] == 0.))
            self.assertAlmostEqual(area(inlay[:,:,:2].astype(float)).sum(),
                                   ink*(b["size"]/2)**2, places=4)

    def test_control_visuals(self):
        rows=check(receipt_only=True)
        self.assertEqual(len(rows),9)
        for row in rows:
            self.assertNotEqual(row["base"],row["signature"])

    def test_actual_collider_under_queries(self):
        source=(ROOT/"Source/SpaceGame/Private/SpaceDockSurvey.h").read_text()
        for n,(c,b) in self.pads.items():
            h=b["size"]*.5
            key=c["chunk_id"]
            block=(street.DEFAULT_OUT/(key+"_c.glb")).read_bytes()
            q=read_triangles(block).astype(float)
            q+=np.asarray(c["origin"])-b["centre"]
            # Select only faces at actual flight height, with upward winding.
            face=np.max(np.abs(q[:,:,2]),axis=1)<.0005
            q=q[face,:,:2]
            yaw=math.radians(b["yaw_deg"])
            u,v=math.cos(yaw),math.sin(yaw)
            local=q@np.array([[u,-v],[v,u]])
            for point in [[1.67,.51],[-h*.6,-.8],[3.25,h-2.25],[-6.24,h+3.29],[h+4.64,-2.13]]:
                ab=np.roll(local,-1,axis=1)-local
                ao=np.array(point)-local
                inside=ab[:,:,0]*ao[:,:,1]-ao[:,:,0]*ab[:,:,1]
                self.assertTrue(np.any(np.min(inside,axis=1)>-1.e-6),(n,point))
            tile=int(key[-2:])
            self.assertIn("{"+str(tile)+",{"+format(b["centre"][0],".3f"),source)

    def test_cameras_and_surfaces(self):
        from Tools.qa import auto_qa_runner as runner
        private=ROOT/"Source/SpaceGame/Private"
        src=(private/"SpaceAutoQA.cpp").read_text()
        ids=re.findall(r'\{(\d+), TEXT\("dock_survey"\)',src)
        self.assertEqual(ids,["456","457","458","459"])
        self.assertEqual(runner.ARRIVAL_PROBES["dock_survey"],
                         {i: "dock_ok=1" for i in range(456,460)})
