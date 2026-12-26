"""Upper occupied factory strips, pipe seats and reversible Works registration."""

from __future__ import annotations

import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import shiftworks
from Tools.sites.city_gen_v2.districts.lookouts import layout
from Tools.sites.city_gen_v2.districts.shiftworks import survey
from Tools.sites.city_gen_v2.districts.uppers import clearance
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.tests.source_models import needs_models


@needs_models("districts/meridian_survey")
class FactoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = Sources(())
        rows = [
            (k, r, f"base[{i}]")
            for i, (k, r) in enumerate(cls.assets.active())
            if k in survey.FAMILIES
        ]
        cls.slots = survey.candidates(cls.assets, rows)
        cls.parts = {a.part.name: a for a in cls.slots}
        cls.rows = rows

    def test_only_real_anchors_and_no_repeats_between_neighbours(self):
        self.assertEqual(len(self.rows), len(self.slots))
        self.assertEqual(len(self.parts), sum(map(len, survey.FAMILIES.values())))
        self.assertEqual(
            {(f.key, f.pose) for f in self.slots}, {(k, tuple(r[2:])) for k, r, _ in self.rows}
        )
        for key in survey.FAMILIES:
            selected = [s for s in self.slots if s.key == key]
            for s in selected:
                adjacent = min(
                    (f for f in selected if f.row != s.row),
                    key=lambda f: np.linalg.norm(np.subtract(s.pose[:2], f.pose[:2])),
                )
                self.assertNotEqual(s.part.name, adjacent.part.name)
        fresh = survey.candidates(self.assets, reversed(self.rows))
        self.assertEqual([q.report() for q in self.slots], [q.report() for q in fresh])
        self.assertEqual(survey.candidates(self.assets, []), [])

    def test_changed_surfaces_and_unknown_scales_do_not_inherit_an_assembly(self):
        for key in survey.FAMILIES:
            t = self.assets.triangles(self.assets.files[key])
            survey.inspect(key, t)
            # A cut in a bearing must fail even if the outer dimensions match.
            high = np.flatnonzero(t[:, :, 2].min(1) > 70)
            with self.assertRaisesRegex(ValueError, "bearing"):
                survey.inspect(key, np.delete(t, high[len(high) // 2], axis=0))
        k, r, label = self.rows[0]
        with self.assertRaisesRegex(ValueError, "transform"):
            survey.candidates(self.assets, [(k, [*r, 0.0, 0.0, 0.7], label)])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            survey.candidates(self.assets, [self.rows[0], self.rows[0]])

    def test_old_armoured_bridge_below_works_and_new_overhead_clearance(self):
        slots = [copy.copy(a) for a in self.slots if a.key == shiftworks.WORKERS]

        def path(f, z):
            return np.asarray([[-7.0, 26.0, z], [-7.0, 32.0, z]]) @ f.turn + f.pose[:3]

        clearance.walks(slots, [path(f, 13.6) for f in slots])
        self.assertFalse(any(f.blocked for f in slots))
        clearance.walks(slots, [path(f, 23.1) for f in slots])
        self.assertTrue(all(f.blocked == "walk" for f in slots))

    def test_all_real_exports_root_to_the_shell_and_strip_exactly(self):
        records = []
        for name, f in sorted(self.parts.items()):
            with self.subTest(name=name), TemporaryDirectory() as where:
                m = f.part.body
                root = Path(where)
                original = self.assets.triangles(self.assets.files[f.key])
                high = survey.inspect(f.key, original)
                lower = original.min((0, 1))
                upper = original.max((0, 1))
                rec = kit.export(m, name, root, window_bays=m.mesh.bays)
                self.assertEqual(rec["materials"].count("MI_PBR_ArchGlass_CurtainWall"), 1)
                self.assertGreater(len(m.mesh.bays), 50)
                self.assertFalse(rec["lights"])
                self.assertFalse(rec["glass"])
                self.assertLess(rec["triangles"], 98000)
                self.assertLess(rec["collision_triangles"], 22000)
                for suffix, k in ((".glb", "triangles"), ("_c.glb", "collision_triangles")):
                    t = read_triangles((root / (name + suffix)).read_bytes())
                    self.assertEqual(len(t), rec[k])
                    self.assertTrue(np.isfinite(t).all())
                    self.assertTrue(((lower <= t) & (t <= upper)).all())
                    self.assertGreater(t[:, :, 2].min(), 16.30)
                    # Containment within the AABB alone is insufficient on a
                    # tapered wall. Every connected island needs a real seat.
                    label = groups(t, 0.00025)
                    for n in np.unique(label):
                        self.assertTrue(clearance.overlaps(t[label == n], high, 0.00032), (suffix, n))
                records.append(rec)
        prior = dict(parts=[], placements=[["ub49_span_test", [0.0, 0.0, 0.0, 0.0]]], assemblies=[])
        assembly = copy.deepcopy(prior)
        layout._place(assembly, records, [[f.part.name, list(f.pose)] for f in self.slots])
        layout.strip(assembly)
        self.assertEqual(assembly, prior)


if __name__ == "__main__":
    unittest.main()
