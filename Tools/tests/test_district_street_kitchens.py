"""Exercise real Works exports, public group-15 visits and occupied counters."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure as material_audit
from Tools.sites.city_gen_v2.districts import aisle_clearance as clearance
from Tools.sites.city_gen_v2.districts import aisles, street_kitchens as kitchens, vendors
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import matrix
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import contact
from Tools.sites.city_gen_v2.urban_blocks.verify.scene import Host, Part, Scene
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.unreal import import_meridian_works as importer

BUDGET, SLOTS = 28500, 13
# Level and turned sites. The second is a real city offset, far from origin.
SITES = ((0., 0., 0., 0.), (748.168, -147.208, 28.625, 28.175))
APRON = np.array([[(-2.28, -2.1, 0.), (2.28, -2.1, 0.), (2.28, 2.28, 0.)],
                  [(-2.28, -2.1, 0.), (2.28, 2.28, 0.), (-2.28, 2.28, 0.)]])


class StreetKitchens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.records = [kitchens.export(cls.folder, s) for s in kitchens.STYLES]
        placements = [[row["id"], [78.17, round(i * 19.3, 5), 12.21, round((201.65 + i * 77.) % 360. - 180., 5)]]
                      for i, row in enumerate(cls.records)]
        assemblies = [dict(block=i, placements=[pose]) for i, pose in enumerate(placements)]
        (cls.folder / kit.MANIFEST).write_text(json.dumps(dict(
            schema=kit.SCHEMA, folder=kit.FOLDER, study=False, parts=cls.records,
            assemblies=assemblies, placements=placements)))

    def test_signed_export(self):
        keys = {kitchens.name(style) for style in kitchens.STYLES}
        self.assertEqual(len(keys), 6)
        self.assertEqual(self.records, importer.validate_kit(
            self.folder, importer.MANIFEST, importer.SCHEMA, importer.FOLDER, r"ub49_[a-z0-9_]+", keys))
        for style, row in zip(kitchens.STYLES, self.records):
            with self.subTest(style=style):
                # The signature covers both meshes. A rebuild keeps every byte.
                self.assertEqual(row, kitchens.export(self.folder / "replay", style))
                self.assertEqual(row["id"], kitchens.name(style))
                self.assertEqual(row["path"], f"{kit.FOLDER}/SM_{row['id']}.SM_{row['id']}")
                self.assertFalse(row["lights"] or row["moving"] or row["glass"])
                self.assertEqual(len(set(row["materials"])), len(row["materials"]))
                self.assertLessEqual(len(row["materials"]), SLOTS)
                self.assertLess(row["triangles"], BUDGET)
                self.assertLess(row["collision_triangles"], 3000)
        with self.assertRaises(ValueError):
            kitchens.export(self.folder, "kitchen/unknown")

    def test_envelopes_and_anchoring(self):
        for row in self.records:
            for suffix, label in (("", ""), ("_c", "collision_")):
                with self.subTest(key=row["id"], suffix=suffix):
                    source = self.folder / (row["id"] + suffix + ".glb")
                    faces = read_triangles(source.read_bytes())
                    self.assertEqual(len(faces), row[label + "triangles"])
                    low, high = faces.min((0, 1)), faces.max((0, 1))
                    self.assertTrue((low >= kitchens.LOWER).all() and (high <= kitchens.UPPER).all(), (low, high))
                    np.testing.assert_allclose(low, row[label + "bounds_min"], atol=1e-5)
                    np.testing.assert_allclose(high, row[label + "bounds_max"], atol=1e-5)
                    self.assertLess(low[2], 0.)
                    if suffix:
                        continue
                    # Nothing floats: every part touches the rest of the stall.
                    self.assertEqual(1, len(np.unique(groups(faces))))
                    for slot, metrics in material_audit(source).items():
                        issues = {k: v for k, v in metrics.items() if v and k not in ("triangles", "area_m2")}
                        self.assertFalse(issues, (slot, issues))

    def test_occupied_service(self):
        """Walk every lane both ways with all other slots taken, on both meshes."""
        for style in kitchens.STYLES:
            for pose in SITES:
                self._serve(style, pose)

    def _serve(self, style, pose):
        key, pos, turn = kitchens.name(style), np.array(pose[:3]), matrix(pose[3])

        def world(points):
            return (np.asarray(points) @ turn + pos).round(5)

        site = SimpleNamespace(bid=721, ground=0., basis=Axis(0., 0., 0.))
        scene = Scene(site, [Part(key, "shop", pose, "structure")], folders=(self.folder,), ground=False)
        scene.host.append(Host(Part("ledge", "street", pose, "ground"), self.folder))
        slots = [dict(u, point=world(u["point"]).tolist(), approach=world(u["approach"]).tolist(),
                      facing=(np.asarray(u["facing"]) @ turn).round(6).tolist()) for u in kitchens.SLOTS]
        place = dict(id="stall", kind=style, block=721, district="maritime_harbor", trade="pier", wealth=.5,
                     seediness=.4, day=.34, night=.42, walk=0, slots=slots)
        district = SimpleNamespace(assets=scene.sources, scene=lambda _: scene)
        job = dict(placements=[(key, pose)], activity=[place])
        visitors, fixtures = clearance.Occupants([job]), clearance.Furnishings(district, [job])
        apron = APRON @ turn + pos
        for suffix in ("_c.glb", ".glb"):
            with self.subTest(style=style, pose=pose, mesh=suffix):
                faces = read_triangles((self.folder / (key + suffix)).read_bytes()) @ turn + pos
                scene.index_faces(np.concatenate((faces, apron)))
                scene.ix = np.r_[np.zeros(len(faces), int), np.ones(len(apron), int)]
                self.assertFalse(vendors.validate(district, [place]))
                for i, (path, slot) in enumerate(zip(kitchens.PATHS, slots, strict=True)):
                    points = aisles._sweep(slot, world(path[::-1]))
                    for line in (points, points[::-1]):
                        self.assertFalse(clearance.assess(scene, fixtures, visitors, ("stall", i), line), slot["use"])
                self._contacts(scene, slots, turn)

    def _contacts(self, scene, slots, turn):
        for slot in slots:
            if slot["use"] == "seat":
                top = np.array(slot["point"]) + [0., 0., slot["seat_height"]]
                feet = np.array([slot["approach"], slot["point"]]) + [0., 0., slot["seat_height"] + .03]
                self.assertFalse(list(clearance.body_hits(scene, [feet], clearance.RADIUS, 1.24, tolerance=0.)))
                pad = np.array([(0., 0., 0.), (.08, 0., 0.), (-.08, 0., 0.), (0., .122, 0.), (0., -.122, 0.)])
                self.assertLess(abs(contact(scene, top + pad @ turn)).max(), .001)
            elif slot["use"] in ("customer", "staff"):
                # Waist-high latch and the raised hand-over board, both within reach.
                for height, reach in ((.70, .595 if slot["use"] == "customer" else .662), (1.05, .645)):
                    distance, _ = scene.ray(np.add(slot["point"], (0., 0., height)), slot["facing"], .76)
                    self.assertAlmostEqual(distance, reach, delta=.02)

    def test_vendor_registry(self):
        for key, style in kitchens.WORKTOPS.items():
            self.assertEqual(vendors.WORKTOPS.get(key), style)


if __name__ == "__main__":
    unittest.main()
