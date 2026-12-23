"""A staircase straddling two city blocks must match the installed sidewalk."""

import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.urban_blocks import concourse as hub, kit


class TwoLots(unittest.TestCase):
    def test_sill_follows_low_side_only(self):
        original = hub.HALLS[761]
        held = hub.fitted(original, [761, 42, 44])
        fitted = hub.fitted(original, [43])
        self.assertIs(original, held)
        self.assertEqual(fitted.last, held.last)
        self.assertEqual(fitted.steps, held.steps)
        self.assertEqual(list(fitted.courses()), list(held.courses()))
        self.assertEqual(fitted, hub.fitted(original, [43, 761]))
        self.assertEqual(held.cross(1.89), -1.473)
        self.assertEqual(fitted.cross(1.89), -1.302)
        for i, other in hub.HALLS.items():
            if i != 761:
                self.assertIs(hub.fitted(other, [43, 761]), other)

    def test_foyer_visible_sill_supports_the_three_approaches(self):
        hall = hub.fitted(hub.HALLS[761], [43])
        m = kit.studio()
        hub.section(m, hall)
        solids = np.concatenate(
            [f for (_, solid), f in m.mesh.triangles().items() if solid]
        )
        z = hall.cross(0.0)
        t = solids[np.all(np.isclose(solids[:, :, 2], z, atol=1e-5), 1)]
        self.assertGreaterEqual(len(t), 16)
        self.assertTrue(np.all(t[:, :, 1] >= hall.last - 0.001))
        self.assertAlmostEqual(
            float(t[:, :, 1].max()), hall.last + hall.landing, places=4
        )
        self.assertAlmostEqual(float(t[:, :, 0].min()), -7.2, places=4)
        self.assertAlmostEqual(float(t[:, :, 0].max()), 7.2, places=4)
        self.assertAlmostEqual(5.64 + z - 4.334, 0.004, places=5)

    def test_preserves_other_entrances_and_addresses(self):
        jobs = [
            (hall, k, hub.Axis(325.21, 409.85, 166.52), 5.64, 5.28)
            for k, hall in enumerate(hub.HALLS.values())
        ]
        with patch.object(hub, "survey", return_value=jobs):
            a, b, old = hub.set_out(None, None)
            c, d, new = hub.set_out(None, None, sections=iter([43]))
        self.assertEqual((a, b), (c, d))
        self.assertEqual(len(new), len(old))
        edits = []
        for before, after in zip(old, new, strict=True):
            if before != after:
                edits.append(before[0])
                self.assertEqual(before[:-6], after[:-6])
                self.assertEqual(
                    before[-6:-4] + before[-3:-1], after[-6:-4] + after[-3:-1]
                )
                self.assertEqual(after[-4::3], [4.338, 4.338])
        self.assertEqual(edits, [761] * 3)
