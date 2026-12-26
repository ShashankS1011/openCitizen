"""Mechanical, access and optical checks of the additive Arden Library exhibit."""
from __future__ import annotations

from itertools import product
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.sites.city_gen_v2.conservation.detail import piece
from Tools.sites.city_gen_v2.guesthouse.layout import at
from Tools.sites.city_gen_v2.reading import publish as kit
from Tools.sites.city_gen_v2.streets import clearance,plan,survey,terraces
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal import import_meridian_archive as importer
from Tools.world.orbital_decks import clearance as cc
from Tools.tests.source_models import needs_models


def _load():
    directory=kit.KIT
    places=kit.PLACES
    if not directory.exists():
        # Archive art is optional. A clean source checkout can run all
        # tests without publishing the kit into the project: it is built
        # for the test, and the plan of the checkout is held against it.
        temp=tempfile.TemporaryDirectory()
        unittest.addModuleCleanup(temp.cleanup)
        directory=Path(temp.name)/"kit"
        built=directory.parent/places.name
        kit.compile_kit(directory,built)
        places=places if places.exists() else built
    return directory,json.loads(places.read_text()),importer.validate(directory)


def _faces(directory,pid):
    return read_triangles((directory/(pid+".glb")).read_bytes())


def _real_rows(m,pane):
    groups=m.mesh.triangles()
    return np.concatenate([q for (slot,solid),q in sorted(groups.items())
                           if slot>=0 and bool(slot==m.glass)==pane and not solid])


class Artwork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root,cls.plan,cls.rows=_load()
        cls.art={item["id"]:_faces(cls.root,item["id"]) for item in cls.rows}

    def test_permitted_layer(self):
        self.assertEqual(self.plan,json.loads(json.dumps(kit.layer(),allow_nan=False)))
        self.assertEqual(set(self.plan),{"schema","site","instances","blocks","block_part_ids","lights","required"})
        self.assertEqual(tuple(self.plan["block_part_ids"]),importer.IDS)
        self.assertEqual(len(importer.IDS),9)
        self.assertEqual(sum(p["glass"] for p in self.rows),3)
        self.assertLessEqual(sum(p["triangles"] for p in self.rows),165_000)
        self.assertEqual(self.plan["instances"],[[k,0,*plan.LIBRARY] for k in range(9)])
        for k,pid in enumerate(importer.IDS):
            package=importer.FOLDER+"/SM_"+pid
            self.assertEqual(self.plan["required"][k],package)
            self.assertEqual(self.plan["blocks"][k],package+".SM_"+pid)
            self.assertTrue(self.rows[k]["bounds_min"][2]>1.)
        self.assertFalse(any(self.root.glob("*_c.glb")))

    def test_same_mesh_as_source(self):
        # Check the actual bytes the editor would read against the current
        # generator. A stale but internally consistent manifest must fail.
        for name,draw in kit.PIECES:
            m=piece()
            draw(m)
            self.assertFalse(any(solid or slot<0 for slot,solid in m.mesh.triangles()))
            for pane in (False,True):
                pid="ma01_"+name+("_glass" if pane else "")
                if pid not in self.art:
                    self.assertFalse(any(slot==m.glass for slot,_ in m.mesh.triangles()))
                    continue
                faces=self.art[pid]
                with self.subTest(pid=pid):
                    np.testing.assert_allclose(faces,_real_rows(m,pane),rtol=0.,atol=.00001)
                    self.assertTrue(np.isfinite(faces).all())
                    area=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
                    self.assertGreater(np.min(np.linalg.norm(area,axis=1)),1.e-6)
                    q=np.rint(faces*100000).astype(np.int32)
                    order=np.lexsort((q[:,:,2],q[:,:,1],q[:,:,0]),axis=-1)
                    q=q[np.arange(len(q))[:,None],order].reshape(len(q),9)
                    self.assertEqual(len(np.unique(q,axis=0)),len(q))

    def test_fitted_emitters(self):
        self.assertEqual(len(self.plan["lights"]),4)
        for fixture in self.plan["lights"]:
            self.assertEqual(fixture["kind"],"meridian_fixture")
            self.assertEqual(len(fixture["panels"]),1)
            panel=fixture["panels"][0]
            self.assertEqual(fixture["point"],panel["point"])
            self.assertAlmostEqual(np.linalg.norm(panel["aim"]),1.,places=5)
            self.assertAlmostEqual(np.linalg.norm(panel["axis"]),1.,places=5)
            self.assertAlmostEqual(np.dot(panel["axis"],panel["aim"]),0.,places=5)
            self.assertTrue(0.<panel["lumens"]<1400.)
            self.assertTrue(.5<panel["reach_m"]<5.)
            self.assertFalse(panel.get("shadow",False))
            self.assertLess(math.dist(fixture["point"],plan.LIBRARY[:3]),18.)

    @needs_models("loc_kit/meridian_streets")
    def test_headroom_and_swept_press(self):
        # The public stairs, entry and both side passages retain full
        # headroom. A caption is the only element within standing height
        # on the sides. It lies flush behind the old external sill.
        for name in ("ma01_packet","ma01_packet_glass","ma01_register"):
            self.assertGreater(self.art[name][:,:,2].min(),1.23+2.24)
        t=self.art["ma01_tide"]
        self.assertLess(np.abs(t[t[:,:,2]<3.48][:,0]).max(),14.78)
        self.assertGreater(np.min(self.art["ma01_cornice"][:,:,2]),5.1)
        self.assertFalse(cc.intersects(np.concatenate(list(self.art.values())),
                                       np.array([-2.28,-15.62,.18]),np.array([2.28,-6.3,3.44])))
        # SpaceStreetLife mounts the carriage at 432.677,919.362,19.565.
        # SpaceStreetVisit sweeps 27 cm. Include the handles and motion
        # between discrete ticks with 10 mm spare on all six sides.
        platen=_faces(plan.KIT,"sl01_platen")+[1.837,10.832,7.065]
        lo=platen.min((0,1))-[.01,.01,.28]
        hi=platen.max((0,1))+.01
        for pid,t in self.art.items():
            self.assertFalse(cc.intersects(t,lo,hi),pid)

    def test_new_art_clears_original_contact_sight_lines(self):
        checked=0
        art=np.concatenate(list(self.art.values()))
        for name,foot,target,limit in survey.doors():
            if name not in {"archive","press","bell"}:
                continue
            feet=np.subtract(foot,plan.LIBRARY[:3])
            aim=np.subtract(target,plan.LIBRARY[:3])
            lo=np.minimum(feet,aim)-.09
            hi=np.maximum(feet+[.0,.0,1.74],aim)+.09
            subset=art[((art.max(1)>=lo)&(art.min(1)<=hi)).all(1)]
            for offset,h in product(((.0,.0),(.061,.0),(-.061,.0),(.0,.061),(.0,-.061)),
                                    (1.476,1.623,1.734)):
                eye=feet+[*offset,h]
                self.assertLess(np.linalg.norm(eye-aim),limit)
                self.assertEqual(len(survey.rays(subset,eye,aim)),0,name)
                checked+=1
        self.assertEqual(checked,45)

    def test_seat_sweeps(self):
        # Sweep each original approach through sitting and standing up.
        # A conservative prism contains the hip and entire moving torso,
        # including the nearest edge of the actual stand-up clearance.
        registry=json.loads((plan.ROOT/"Content/Animation/SmartObjects/prop_interaction_registry.json").read_text())
        slot=next(p["slots"][0]for p in registry["props"] if p["part_id"]==terraces.CHAIR)
        self.assertTrue(slot["allow_npc"] and slot["allow_player"])
        host=json.loads(plan.OUT.read_text())
        checked=0
        art=np.concatenate(list(self.art.values()))
        for index,_,*frame in host["instances"]:
            if host["block_part_ids"][index]!=terraces.CHAIR or math.dist(frame[:3],plan.LIBRARY[:3])>16.:
                continue
            stand,hip=[np.subtract(at(frame,slot[key]),plan.LIBRARY[:3]) for key in
                       ("entry_stand_local_m","seat_hip_local_m")]
            lo=np.minimum(stand,hip)-[.383,.383,-.078]
            hi=np.maximum(stand+[.383,.383,1.991],hip+[.383,.383,1.141])
            self.assertFalse(cc.intersects(art,lo,hi),str(frame))
            checked+=1
        self.assertEqual(checked,6)


@needs_models("modular_master_registry.json", "loc_kit/meridian_next_chunks_kit")
class RealStreets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root,cls.plan,_=_load()
        cls.city=kit.compose(cls.root,cls.plan)
        cls.host=json.loads(plan.OUT.read_text())

    def test_walks_residents_and_seats(self):
        for solid in (False,True):
            with self.subTest(solid=solid):
                count,step=survey.circulation(self.city,solid)
                self.assertGreaterEqual(count,25_971)
                self.assertLessEqual(step,.216)
                probes,marks=survey.residents(self.city,self.host,solid)
                self.assertGreaterEqual(probes,16_926)
                self.assertEqual(marks,35)
                self.assertGreaterEqual(survey.seats(self.city,self.host,solid),17)
        self.assertGreaterEqual(survey.clear(self.city,self.host),390)

    def test_working_streets(self):
        total=0
        for lane in self.host["lanes"]:
            stats=clearance.probe(self.city,lane,False)
            self.assertFalse(stats["faults"],lane["id"])
            total+=stats["positions"]
        self.assertGreater(total,11_500)


if __name__=="__main__":
    unittest.main()
