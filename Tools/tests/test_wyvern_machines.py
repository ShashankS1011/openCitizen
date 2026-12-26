"""The five machines of the armoured Wyvern's cabin (wyvern3_machines.py): they stay in their recesses, look into the room, and their cores differ."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"Tools/blender/ships_v7"))
import build_wyvern3 as ship
import wyvern3_machines as machines


class Machines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skin = machines.build()
        cls.points = np.concatenate([np.concatenate(k).reshape(-1, 3) for k in cls.skin.p.values()])

    def test_the_passage_stays_free(self):
        self.assertGreater(float(np.abs(self.points[:, 1]).min()), 1.10)

    def test_they_fit_where_the_old_ones_stood(self):
        self.assertLess(float(np.abs(self.points[:, 1]).max()), 1.84)
        self.assertGreater(float(self.points[:, 2].min()), -.001)
        self.assertLess(float(self.points[:, 2].max()), 1.843)
        for s, x, k in machines.PLACES.values():
            mine = self.points[(self.points[:, 1]*s > 0.) & (np.abs(self.points[:, 0]-x) < .60)]
            self.assertLess(float(np.abs(mine[:, 0]-x).max()), .592*k+.001)

    def test_faces_and_normals_agree(self):
        for paint in self.skin.p:
            p, n = (np.concatenate(k[paint]).reshape(-1, 3, 3) for k in (self.skin.p, self.skin.n))
            self.assertGreater(float((np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])*n.mean(1)).sum(1).min()), 0., paint)

    def test_three_cores_that_differ(self):
        for paint in ("Power", "Shield", "Coolant"):
            self.assertIn(paint, self.skin.p)
        self.assertEqual(len({ship.PALETTE[k][0] for k in ("Power", "Shield", "Coolant")}), 3)
        source = (ROOT/"Source/SpaceGame/Private/SpaceWyvernCores.h").read_text(encoding="utf-8")
        for paint in ("Power", "Shield", "Coolant"):
            self.assertIn(f"MI_Wy3_{paint}", source)

    def test_no_colours_and_not_too_heavy(self):
        self.assertFalse({"Ember", "Amber", "Bronze", "Copper", "Guard", "Dusk"} & set(self.skin.p))
        self.assertLess(sum(len(k) for v in self.skin.p.values() for k in v), 120_000)


if __name__ == "__main__":
    unittest.main()
