"""Real fixture support and light direction in both halves of the Capitol."""

import unittest

import numpy as np

from ..sites.city_gen_v2.civic import kit
from ..sites.city_gen_v2.streets.survey import rays


class FittedLights(unittest.TestCase):
    def test_survey_installed_sources(self):
        lamps = kit.layer()["lights"]
        self.assertEqual(len(lamps), 19)
        self.assertEqual(len({tuple(lamp["point"]) for lamp in lamps}), 19)
        self.assertEqual(sum(lamp["panels"][0]["shadow"] for lamp in lamps), 1)
        for name in ("room", "portal"):
            part = kit.model(name)
            groups = part.mesh.triangles()
            all_faces = np.vstack(list(groups.values()))
            underside = groups[part.lit, False]
            for lamp in lamps:
                self.assertEqual(len(lamp["panels"]), 1)
                p, = lamp["panels"]
                self.assertEqual(lamp["point"], p["point"])
                pt = np.array(p["point"]) - kit.CAPITOL[:3]
                if (pt[1] < 3) != (name == "portal"):
                    continue
                with self.subTest(name=name, pos=pt):
                    direction = np.array(p["aim"])
                    self.assertAlmostEqual(np.linalg.norm(direction), 1)
                    self.assertAlmostEqual(direction @ p["axis"], 0)
                    self.assertTrue(0 < p["lumens"] <= 50000)
                    self.assertTrue(0.5 <= p["reach_m"] <= 16)
                    self.assertTrue(0.02 <= p["height_m"] <= 3)
                    self.assertTrue(0.02 <= p["width_m"] <= 11)
                    # Trace backwards just 17 cm. A nearby stone post, the
                    # opposite wall or a screen behind the sun won't qualify.
                    self.assertTrue(len(rays(underside, pt, pt - direction * 0.17)))
                    self.assertFalse(len(rays(all_faces, pt, pt + 0.8 * direction)))


if __name__ == "__main__":
    unittest.main()
