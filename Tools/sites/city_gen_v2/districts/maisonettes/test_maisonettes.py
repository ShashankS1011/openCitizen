"""Exercise real Works exports, public group-15 visits and occupied contacts."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

from Tools.qa.mesh_uv_report import measure as material_audit
from Tools.unreal import import_meridian_works as importer
from ...mesh_contacts import groups
from ...urban_blocks import kit
from ...urban_blocks.plans import Axis
from ...urban_blocks.verify import layout
from ...urban_blocks.verify.replay import contact, measure
from ...urban_blocks.verify.scene import Part, Scene
from ...walkin_survey import read_triangles
from ...windward.panes import BASE_GLASS
from .. import maisonettes as homes, vendors
from ..thresholds import _continuous


class Maisonettes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.records = [homes.export(cls.folder, s) for s in homes.STYLES]
        cls.sites = [SimpleNamespace(bid=i, basis=Axis(78.17, round(i * 19.3, 5), 21.65 + i * 77.), ground=12.21)
                     for i in range(len(cls.records))]
        assemblies = [dict(block=t.bid, placements=[
            [row["id"], [t.basis.x, t.basis.y, t.ground, round((t.basis.angle + 180.) % 360. - 180., 5)]]
        ]) for t, row in zip(cls.sites, cls.records)]
        cls.manifest = dict(schema=kit.SCHEMA, folder=kit.FOLDER, study=False, parts=cls.records,
                            assemblies=assemblies, placements=[a["placements"][0] for a in assemblies])
        (cls.folder / kit.MANIFEST).write_text(json.dumps(cls.manifest))

    def test_signed_export(self):
        keys = {homes.name(style) for style in homes.STYLES}
        self.assertEqual(len(keys), 4)
        self.assertEqual(self.records, importer.validate_kit(
            self.folder, importer.MANIFEST, importer.SCHEMA, importer.FOLDER, r"ub49_[a-z0-9_]+", keys))
        for style, row in zip(homes.STYLES, self.records):
            with self.subTest(style=style):
                # Hash covers both the visual and its companion. A rebuild
                # must keep the same paths, materials, charts and bytes.
                self.assertEqual(row, homes.export(self.folder / "replay", style))
                self.assertEqual(row["id"], homes.name(style))
                self.assertEqual(row["path"], f"{kit.FOLDER}/SM_{row['id']}.SM_{row['id']}")
                self.assertFalse(row["lights"] or row["moving"] or row["glass"])
                self.assertEqual(len(set(row["materials"])), len(row["materials"]))
                self.assertEqual(row["materials"][-1], BASE_GLASS)
                self.assertLess(row["triangles"], 40000)
                self.assertLess(row["collision_triangles"], 7000)
        with self.assertRaises(ValueError):
            homes.export(self.folder, "house/unknown")

    def test_real_mesh_envelopes_and_anchoring(self):
        for row in self.records:
            key = row["id"]
            for suffix, label in (("", ""), ("_c", "collision_")):
                with self.subTest(key=key, suffix=suffix):
                    source = self.folder / (key + suffix + ".glb")
                    faces = read_triangles(source.read_bytes())
                    self.assertGreater(len(faces), 0)
                    self.assertEqual(len(faces), row[label + "triangles"])
                    low, high = faces.min((0, 1)), faces.max((0, 1))
                    self.assertTrue((low >= homes.LOWER).all() and (high <= homes.UPPER).all())
                    np.testing.assert_allclose(low, row[label + "bounds_min"], atol=1e-5)
                    np.testing.assert_allclose(high, row[label + "bounds_max"], atol=1e-5)
                    self.assertLess(low[2], 0.)
                    if not suffix:
                        self.assertEqual(1, len(np.unique(groups(faces))))
                        for slot, metrics in material_audit(source).items():
                            issues = {k: v for k, v in metrics.items()
                                      if v and k not in ("triangles", "area_m2")}
                            self.assertFalse(issues, (slot, issues))

    def test_public_paths_and_work_surfaces(self):
        for t, row in zip(self.sites, self.records):
            host = Part(row["id"], "residence", (0., 0., 0., 0.), "structure")
            scene = Scene(t, [host], folders=(self.folder,), ground=False)
            self.assertFalse(scene.notes)
            self.assertEqual(scene.spec[row["id"]]["signature"], row["signature"])
            self.assertEqual(len(scene.tri), row["collision_triangles"])
            for visual in (False, True):
                with self.subTest(key=host.key, visual=visual):
                    if visual:
                        source = self.folder / (host.key + ".glb")
                        scene.index_faces(read_triangles(source.read_bytes()))
                        scene.ix = np.zeros(len(scene.tri), int)
                    self._replay(scene)
                    self._activity(scene)

    def _replay(self, scene):
        seat, work = homes.SLOTS
        self.assertEqual(homes.PATHS[1][0], homes.PATHS[2][0])
        self.assertIn(homes.PATHS[1][0], homes.PATHS[0])
        self.assertEqual(homes.PATHS[1][-1], seat["approach"])
        self.assertEqual(homes.PATHS[2][-1], work["approach"])
        routes = (*homes.PATHS, (work["approach"], work["point"]))
        # Round at the actual site yaw and elevation before group selection.
        rows = [[scene.block, 15, *scene.frame.site(knots[::s]).round(5).ravel().tolist()]
                for knots in routes for s in (-1, 1)]
        walks = layout.walks(scene, dict(walks=rows), 15)
        self.assertEqual(len(walks), 8)
        for walk in walks:
            self.assertTrue(_continuous(scene, walk.points))
            self.assertLess(abs(contact(scene, walk.points)).max(), .007)
        self.assertFalse(measure(scene, walks)["failures"])
        # Controls. The rear hatch is private and the apron has a real end.
        illegal = np.array([(0., 4.04, homes.FLOOR), (0., 5.04, homes.FLOOR)])
        self.assertTrue(measure(scene, [layout.Walk(0, 15, illegal, None)])["failures"])
        self.assertFalse(_continuous(scene, np.array([(0., -1.3, .004), homes.PATHS[0][0]])))

    def _activity(self, scene):
        place = dict(id="residence", kind="waiting", block=scene.block, district="maritime_harbor",
                     trade="pier", wealth=.5, seediness=.4, day=.34, night=.42, walk=1, slots=homes.SLOTS)
        self.assertFalse(vendors.validate(SimpleNamespace(scene=lambda bid: scene), [place]))
        seat, work = homes.SLOTS
        self.assertEqual((seat["use"], work["use"]), ("seat", "stand"))
        cushion = np.array([seat["point"]]) + (0., 0., seat["seat_height"])
        self.assertAlmostEqual(float(contact(scene, cushion)[0]), 0., places=4)
        for height, reach in ((.70, .55), (1.05, .483)):
            start = np.add(work["point"], (0., 0., height))
            distance, _ = scene.ray(start, work["facing"], .76)
            self.assertAlmostEqual(distance, reach, delta=.013)


if __name__ == "__main__":
    unittest.main()
