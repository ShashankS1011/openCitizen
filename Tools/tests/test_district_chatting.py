"""Two people who stop to talk on a slope: each faces the other and stands upright. The game takes a level direction of length 1 only, or it refuses the whole city."""
import unittest
from types import SimpleNamespace

import numpy as np

from Tools.sites.city_gen_v2.districts.boroughs import install


class Chatting(unittest.TestCase):
    def test_directions_are_level(self):
        pair = [np.array(p) for p in ((-3255.10062, -467.76766, 4.15509), (-3254.39845, -466.94707, 4.36491))]
        v = SimpleNamespace(place=dict(block=3, day=0.8, night=0.7, walk=0, slots=[]), item=SimpleNamespace(destination=[-3250.0, -460.0, 4.4]))
        slots = install._chatting(v, pair, 18).place["slots"]
        for i, s in enumerate(slots):
            f = np.array(s["facing"])
            self.assertEqual(f[2], 0.0)
            self.assertLess(abs(f @ f - 1.0), 1e-5)
            self.assertGreater(f[:2] @ (pair[1 - i] - pair[i])[:2], 1.0)
            self.assertEqual(s["point"], pair[i].tolist())


if __name__ == "__main__":
    unittest.main()
