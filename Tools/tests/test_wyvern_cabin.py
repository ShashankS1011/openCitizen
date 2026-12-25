"""The armoured Wyvern's corridor, cabin and the wall behind the seats (wyvern3_cabin.py): the ways people and chairs have stay as wide as they were."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"Tools/blender/ships_v7"))
import wyvern2_cabin as old
import wyvern3_cabin as cabin


class Cabin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skin = cabin.build()
        cls.points = np.concatenate([np.concatenate(k).reshape(-1, 3) for k in cls.skin.p.values()])

    def test_the_passage_stays_free(self):
        p = self.points[(self.points[:, 0] > -.55) & (self.points[:, 0] < 4.55)]
        body = p[(p[:, 2] > .05) & (p[:, 2] < 1.87)]
        berth = (np.abs(body[:, 0]-1.43) < .02) & (body[:, 1] < 0.)     # (the plates on its side; its casing stands out to .985)
        self.assertGreater(float(np.abs(body[berth][:, 1]).min()), .99)
        self.assertGreater(float(np.abs(body[~berth][:, 1]).min()), 1.095)       # (the second ship's recesses began at 1.10)
        self.assertGreater(float(p[np.abs(p[:, 1]) < .70][:, 2].min()), -.01)
        self.assertGreater(float(p[(np.abs(p[:, 1]) < .70) & (p[:, 2] > 1.)][:, 2].min()), 2.33)

    def test_the_flight_deck_keeps_its_room(self):
        p = self.points[self.points[:, 0] > 4.96]
        door = p[np.abs(p[:, 1]) < .78]
        self.assertGreater(float(door[:, 2].min()), 2.12)
        self.assertLess(float(p[p[:, 2] > 1.06][:, 0].max()), 5.14)      # lockers stand no further out than a hand's width
        side = p[(p[:, 0] > 5.15) & (p[:, 2] < 1.06)]
        room = np.interp(side[:, 0], old.SILL[:, 0], old.SILL[:, 1])
        self.assertGreater(float((np.abs(side[:, 1])-room).min()), -.012)      # (the lip of the sill: chair and desk swing up to it)

    def test_pads_look_into_the_room(self):
        q, n = (np.concatenate(k["Night"]).reshape(-1, 3) for k in (self.skin.p, self.skin.n))
        side = (q[:, 0] > 5.05) & (q[:, 2] < 1.06)
        way = (n[:, 1]*np.sign(q[:, 1]))[side]
        self.assertGreater(float((way < -.9).mean()), .3)
        self.assertEqual(int((way > .5).sum()), 0)

    def test_no_colours(self):
        self.assertFalse({"Ember", "Amber", "Bronze", "Copper", "Guard"} & set(self.skin.p))


if __name__ == "__main__":
    unittest.main()
