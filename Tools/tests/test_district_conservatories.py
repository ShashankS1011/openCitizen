"""Galleries must bridge to the opaque core, never the solar roof or a street."""

from __future__ import annotations

import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import conservatories
from Tools.sites.city_gen_v2.districts.conservatories import survey
from Tools.sites.city_gen_v2.districts.lookouts import layout
from Tools.sites.city_gen_v2.districts.uppers import clearance
from Tools.sites.city_gen_v2.mesh_contacts import groups
from Tools.sites.city_gen_v2.quarters import wards
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.verify.sources import Sources
from Tools.sites.city_gen_v2.walkin_survey import read_triangles
from Tools.tests.source_models import needs_models


def lift_core():
    m = kit.studio()
    m.box(0.0, 9.0, 24.0, 19.6, 8.8, 48.0, m.hull, True, cut=0.55)
    return m.mesh.triangles()[m.hull, True]


class GardenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = [survey.Part.make(k) for k in conservatories.galleries.DESIGNS]

    def test_host_opening_or_obstruction_refuses_the_fit(self):
        core = lift_core()
        survey.certify(core, self.parts)
        with self.assertRaisesRegex(ValueError, "bearing"):
            survey.certify(core[core[:, :, 1].min(1) < 13.39], self.parts)
        m = kit.studio()
        m.box(0.0, 13.74, 30.0, 22.0, 0.38, 0.36, m.slate, True)
        obstruction = m.mesh.triangles()[m.slate, True]
        with self.assertRaisesRegex(ValueError, "clashes"):
            survey.certify(np.concatenate([core, obstruction]), self.parts)

    @needs_models("modular_master_registry.json")
    def test_actual_host_behind_each_gallery(self):
        assets = Sources(())
        survey.certify(assets.triangles(assets.files[survey.HOST]), self.parts)
        self.assertRaisesRegex(
            ValueError,
            "transform",
            survey.candidates,
            assets,
            [(survey.HOST, [0, 0, 8.0, 9.0, 12.0, 45.0, 0.0, 0.0, 0.5], "base[51]")],
        )

    def test_rotated_host_protects_the_street_and_occupied_air(self):
        pose = (362.0, 661.0, 33.0, 76.0)
        slots = [clearance.Fit.mount(52, 71, survey.HOST, pose, q) for q in self.parts]

        def walk(y, z):
            return np.array([[-11.0, y, z], [11.0, y, z]]) @ slots[0].turn + pose[:3]

        clearance.walks(slots, [walk(13.6, 0.0), walk(-13.0, 1.0), walk(9.0, 48.0)])
        self.assertFalse(any(s.blocked for s in slots))
        clearance.walks(slots, [walk(13.64, 31.0)])
        self.assertTrue(all(s.blocked == "walk" for s in slots))

    def test_neighbouring_hosts_choose_distinct_designs(self):
        ward = wards.local("hillside_oldtown", 510, 505.0, -170.0)
        selected = []
        for i in range(4):
            at = (i * 38.0, 50.0)
            k = survey.choose(i, at, ward, selected)
            self.assertEqual(k, survey.choose(i, at, ward, selected))
            selected.append((k, at))
        self.assertEqual({k for k, _ in selected}, set(conservatories.galleries.DESIGNS))

    def test_complete_visible_and_solid_bearings_on_export(self):
        core = lift_core()
        with TemporaryDirectory() as folder:
            root = Path(folder)
            records = []
            for part in self.parts:
                with self.subTest(part=part.name):
                    rec = kit.export(part.body, part.name, root)
                    records.append(rec)
                    self.assertFalse(rec["lights"])
                    self.assertFalse(rec["glass"])
                    self.assertIn("MI_PBR_FoliageGreen", rec["materials"])
                    self.assertIn("MI_PBR_ArchGlass_CurtainWall", rec["materials"])
                    self.assertNotIn("MI_Glass_CanopyClear", rec["materials"])
                    self.assertLess(rec["triangles"], 55000)
                    self.assertLess(rec["collision_triangles"], 4500)
                    for suffix, k in ((".glb", "triangles"), ("_c.glb", "collision_triangles")):
                        t = read_triangles((root / (part.name + suffix)).read_bytes())
                        self.assertEqual(len(t), rec[k])
                        self.assertTrue(np.isfinite(t).all())
                        self.assertGreater(t[:, :, 2].min(), 15.4)
                        self.assertLess(t[:, :, 2].max(), 47.56)
                        # Every rail, frond, fixture and brace must touch the building.
                        connected = groups(np.concatenate([core, t]), gap=0.0012)
                        self.assertTrue((connected == connected[0]).all(), suffix)

        # The stage is reversible without sanding off other Works or a bridge support.
        origin = dict(parts=[], placements=[["ub49_span_test", [0.0, 0.0, 0.0, 0.0]]], assemblies=[])
        assembly = copy.deepcopy(origin)
        poses = [[p.name, [float(i), 0.0, 0.0, 0.0]] for i, p in enumerate(self.parts)]
        self.assertEqual(layout._place(assembly, records, poses), 0)
        layout.strip(assembly)
        self.assertEqual(assembly, origin)


if __name__ == "__main__":
    unittest.main()
