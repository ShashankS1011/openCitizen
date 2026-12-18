"""Calyx door, route and support tests against the finished pair of GLBs."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest

import numpy as np
from Tools.sites.city_gen_v2 import soundhall as hall
from Tools.sites.city_gen_v2.soundhall import plan, verify
from Tools.sites.city_gen_v2.nightlane import verify as survey
from Tools.sites.city_gen_v2.urban_blocks import fabrication, kit


class Soundhall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # For packaged releases verify a selected folder as-is. In normal
        # unit tests build the pair from scratch, without modifying the kit.
        if source := os.environ.get("SOUNDHALL_SOURCE"):
            cls.folder = Path(source)
            cls.row = None
        else:
            scratch = tempfile.TemporaryDirectory()
            cls.addClassCleanup(scratch.cleanup)
            cls.folder = Path(scratch.name)
            m = fabrication.studio()
            hall.build(m)
            cls.row = kit.export(m, hall.KEY, cls.folder)
        cls.body = survey.faces(cls.folder, hall.KEY, True)

    def test_district_contract(self):
        self.assertEqual(hall.FOOTPRINT, (-12.0, 0.0, 12.0, 22.0))
        self.assertEqual(hall.ROOF, 10.48)
        self.assertEqual(
            [(d["point"], d["facing"], d["width_m"]) for d in hall.DOORS],
            [
                ([0.0, 0.0, 0.0], [0.0, -1.0], 3.8),
                ([-8.0, 22.0, 0.0], [0.0, 1.0], 2.8),
                ([12.0, 10.0, 5.24], [1.0, 0.0], 3.2),
            ],
        )
        for i, role in enumerate(("floor", "backstage", "balcony")):
            self.assertIn(tuple(hall.DOORS[i]["point"]), hall.walk(role))
        self.assertEqual(hall.walk("balcony")[0], hall.walk("floor")[-2])
        self.assertEqual(hall.walk("backstage")[0], hall.walk("floor")[-1])
        self.assertEqual(len(set(r["role"] for r in hall.ROUTES)), len(hall.ROUTES))
        self.assertGreater(verify.links(), 150)

    def test_switchback(self):
        pts = np.asarray(hall.walk("balcony"))
        delta = np.diff(pts, axis=0)
        steps = delta[delta[:, 2] > 0.0]
        self.assertEqual(len(steps), 32)
        self.assertTrue(np.allclose(steps[:, 2], 0.1625))
        self.assertTrue((np.linalg.norm(steps[:, :2], axis=1) > 0.29).all())
        landing = pts[np.isclose(pts[:, 2], plan.MID)]
        self.assertGreater(np.linalg.norm(landing[-1] - landing[0]), 2.0)
        self.assertLess(np.dot(steps[0, :2], steps[-1, :2]), 0.0)

    def test_exported_surfaces_and_walks(self):
        summary = verify.audit(self.folder, self.row)
        self.assertEqual(summary["body_bearing_m2"], 528.0)
        self.assertEqual(summary["visual_bearing_m2"], 528.0)
        self.assertEqual(summary["body_foot_probes"], summary["visual_foot_probes"])
        self.assertGreater(summary["body_foot_probes"], 3500)
        self.assertLess(summary["body_triangles"], summary["visual_triangles"] * 0.03)
        self.assertEqual(summary["lamps"], 32)
        self.assertEqual(summary["emissives"], 5)
        self.assertGreaterEqual(summary["wear_surfaces"], 11)

    def test_reject_short_lintel_and_disconnected_door(self):
        # Intrusion at the far right of the wide door, beyond the first walk.
        lip = np.array([[[1.62, 0.738, 2.91], [1.881, 0.739, 2.905], [1.872, 0.91, 2.937]]])
        with self.assertRaisesRegex(ValueError, "foyer door obstructed"):
            verify.thresholds(np.concatenate((lip, self.body)))
        with self.assertRaisesRegex(ValueError, "no route"):
            verify.links((*hall.DOORS, dict(point=[0.0, 0.0, 5.24], role="unlinked")))

    def test_guest_must_fit_beyond_the_last_point(self):
        p = np.asarray(hall.walk("stage")[-1])
        chair = np.array([p + [[-0.11, 0.32, 0.32], [0.11, 0.32, 0.32], [0.11, 0.34, 0.71]]])
        with self.assertRaisesRegex(ValueError, "stage blocked stop"):
            verify.stops(np.concatenate((self.body, chair)), True)

    def test_reject_obstruction_and_unbacked_step(self):
        a = np.asarray(plan.tread(False, 6))
        cap = np.array([a + [[-0.13, -0.17, 1.1], [0.13, 0.06, 1.1], [0.21, 0.11, 1.2]]])
        stair = next(r for r in hall.ROUTES if r["role"] == "balcony")
        with self.assertRaisesRegex(ValueError, "obstructed"):
            verify.sweep(np.concatenate((cap, self.body)), True, [stair])
        # Remove the collision ribbon at one point in the first flight.
        near = ((self.body.max(1) >= a - 0.196) & (self.body.min(1) <= a + 0.196)).all(1)
        with self.assertRaisesRegex(ValueError, "no floor"):
            verify.sweep(self.body[~near], True, [stair])


if __name__ == "__main__":
    unittest.main()
