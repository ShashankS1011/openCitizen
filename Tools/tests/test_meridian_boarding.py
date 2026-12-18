"""Exercise both Tidehouse variations against the exported body and visible meshes."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest

import numpy as np
from Tools.sites.city_gen_v2 import boarding
from Tools.sites.city_gen_v2.boarding import plan, verify
from Tools.sites.city_gen_v2.nightlane import verify as nv
from Tools.sites.city_gen_v2.soundhall import verify as survey
from Tools.sites.city_gen_v2.urban_blocks import fabrication, kit


class Boarding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {}
        if source := os.environ.get("BOARDING_SOURCE"):
            cls.folder = Path(source)
            for key in boarding.KEYS:
                cls.rows[key] = verify.read(cls.folder, key)
        else:
            scratch = tempfile.TemporaryDirectory()
            cls.addClassCleanup(scratch.cleanup)
            cls.folder = Path(scratch.name)
            for name, builder in boarding.fittings():
                mesh = fabrication.studio()
                builder(mesh)
                key = "ub49_" + name
                cls.rows[key] = kit.export(mesh, key, cls.folder)
        cls.body = nv.faces(cls.folder, boarding.KEY, True)

    def test_district_contract(self):
        self.assertEqual(boarding.FOOTPRINT, (-6.0, 0.0, 6.0, 10.0))
        self.assertEqual(boarding.ROOF, 10.48)
        self.assertEqual(
            [(d["point"], d["facing"], d["width_m"]) for d in boarding.DOORS],
            [([-2.8, 0.0, 0.0], [0.0, -1.0], 2.0), ([2.8, 0.0, 5.24], [0.0, -1.0], 2.0)],
        )
        self.assertEqual(boarding.through()[0], tuple(boarding.DOORS[0]["point"]))
        self.assertEqual(boarding.through()[-1], tuple(boarding.DOORS[1]["point"]))
        self.assertEqual(len({r["role"] for r in boarding.ROUTES}), len(boarding.ROUTES))
        self.assertGreaterEqual(survey.links(boarding.DOORS, boarding.ROUTES), 90)
        self.assertEqual(set(self.rows), set(boarding.KEYS))
        # Distinct interior layouts also differ in their collision.
        self.assertNotEqual(
            (self.folder / (boarding.KEY + "_c.glb")).read_bytes(),
            (self.folder / (boarding.NIGHT + "_c.glb")).read_bytes(),
        )

    def test_switchback_and_two_real_circuits(self):
        pts = np.asarray(boarding.walk("stairs"))
        delta = np.diff(pts, axis=0)
        steps = delta[delta[:, 2] > 0.1]
        self.assertEqual(len(steps), 32)
        self.assertTrue(np.allclose(steps[:, 2], 0.1625))
        self.assertTrue(np.allclose(steps[:, 0], 0.0))
        self.assertTrue(np.allclose(steps[:16, 1], 0.295))
        self.assertTrue(np.allclose(steps[16:, 1], -0.295))
        self.assertEqual(boarding.walk("stairs")[0], boarding.walk("entry")[-1])
        self.assertEqual(boarding.walk("stairs")[-1], boarding.walk("gallery")[0])
        self.assertIn((0.0, 8.899, plan.MID), boarding.walk("stairs"))
        for route, z in (("court", 0.04), ("loft", 5.24)):
            loop = boarding.walk(route)
            self.assertEqual(loop[0], loop[-1])
            self.assertTrue(all(p[2] == z for p in loop))
            self.assertIn((0.0, plan.REAR, z), loop)
            self.assertIn((0.0, plan.FRONT, z), loop)

    def test_finished_pairs_and_clearance(self):
        for key, row in self.rows.items():
            with self.subTest(key=key):
                stats = verify.audit(self.folder, key, row)
                self.assertEqual(stats["body_bearing_m2"], 120.0)
                self.assertEqual(stats["visual_bearing_m2"], 120.0)
                self.assertLess(stats["visual_triangles"], 150000)
                self.assertLess(stats["body_triangles"], 7000)
                self.assertEqual(stats["body_floor_probes"], stats["visual_floor_probes"])
                self.assertGreater(stats["body_floor_probes"], 1500)
                self.assertEqual(stats["seam_probes"], 60)
                self.assertGreater(stats["capsule_samples"], 2500)
                self.assertGreaterEqual(stats["wear_surfaces"], 12)
                self.assertEqual(stats["lights"], 6)
                self.assertGreaterEqual(stats["emissives"], 4)

    def test_rotate_reverse_and_stack(self):
        reverse = [dict(row, points=list(reversed(row["points"]))) for row in boarding.ROUTES]
        self.assertGreater(verify.walkers(self.folder, boarding.NIGHT, reverse, angle=90.0), 2500)
        a = self.body
        b = nv.faces(self.folder, boarding.NIGHT, True)
        cap = a[a[:, :, 2].min(1) > 10.479]
        base = b[b[:, :, 2].max(1) < 0.001]
        self.assertTrue(nv.meets(cap, base + [0.0, 0.0, boarding.ROOF]))

    def test_reject_blocked_door_and_daylight(self):
        lip = np.array([[[-3.65, 0.728, 2.74], [-3.498, 0.742, 2.73], [-3.48, 0.833, 2.81]]])
        with self.assertRaisesRegex(ValueError, "court obstructed opening"):
            verify.portals(np.concatenate((self.body, lip)), boarding.KEY)
        pane = np.array([[[1.8, 0.841, 1.66], [2.33, 0.841, 1.81], [2.38, 0.841, 2.1]]])
        with self.assertRaisesRegex(ValueError, "daylight opening"):
            verify.portals(np.concatenate((self.body, pane)), boarding.KEY)
        with self.assertRaisesRegex(ValueError, "no route"):
            survey.links((*boarding.DOORS, dict(role="extra", point=[0.0, 0.0, 5.24])), boarding.ROUTES)

    def test_reject_incomplete_roof_and_landing(self):
        with self.assertRaisesRegex(ValueError, "gap at wall or bearing"):
            verify.shell(self.body[self.body[:, :, 2].min(1) < 10.47], boarding.KEY)
        p = np.array([-plan.AXIS, plan.END, plan.MID])
        mask = ((self.body.min(1) < p + 0.02) & (self.body.max(1) > p - 0.02)).all(1)
        with self.assertRaisesRegex(ValueError, "stair seam"):
            verify.seams(self.body[~mask], boarding.KEY)

    def test_reject_obstacle_on_stair(self):
        p = np.array(boarding.walk("stairs")[9])
        cap = np.array([p + [[-0.16, -0.12, 1.41], [-0.11, 0.04, 1.42], [0.14, 0.18, 1.52]]])
        stairs = next(row for row in boarding.ROUTES if row["role"] == "stairs")
        with self.assertRaisesRegex(ValueError, "obstructed"):
            survey.sweep(np.concatenate((self.body, cap)), True, [stairs])


if __name__ == "__main__":
    unittest.main()
