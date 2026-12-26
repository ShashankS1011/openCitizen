"""The armoured Wyvern's hold (wyvern3_hold.py): it stays inside the room people and cases already have, and it has no colours."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"Tools/blender/ships_v7"))
import wyvern2_hull
import wyvern3_hold as hold
import wyvern3_lines as lines
import wyvern3_stow as stow


class Hold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skin = hold.build()
        cls.points = np.concatenate([np.concatenate(k).reshape(-1, 3) for k in cls.skin.p.values()])

    def inside(self, x0, x1):
        p = self.points
        return p[(p[:, 0] > x0) & (p[:, 0] < x1)]

    def test_the_aisle_stays_free(self):
        p = self.inside(-4.70, -1.15)
        body = p[(p[:, 2] > .05) & (p[:, 2] < 1.85)]
        box = np.zeros(len(body), bool)
        for s, x, z in hold.BREAKERS:         # (They stand out as the old fuse boxes did, only less: those reached .78.)
            box |= (np.abs(body[:, 0]-x) < .35) & (np.abs(body[:, 2]-z) < .34) & (body[:, 1]*s > 0.)
        self.assertGreater(float(np.abs(body[~box][:, 1]).min()), 1.155)
        self.assertGreater(float(np.abs(body[box][:, 1]).min()), .96)
        self.assertGreater(float(p[(np.abs(p[:, 1]) < .70) & (p[:, 2] > 1.)][:, 2].min()), 2.33)

    def test_nobody_stumbles(self):
        p = self.inside(-4.80, -.80)
        floor = p[(np.abs(p[:, 1]) < .90) & (p[:, 2] < 1.)]
        self.assertLess(float(floor[:, 2].max()), .006)

    def test_nothing_solid_stands_in_the_way_aboard(self):
        """From a step outside the ramp's hinge to the hold nothing one walks against: a lip of 6 cm there once kept people outside."""
        with lines.laid():
            solid = wyvern2_hull.solid()
        t = np.concatenate([np.concatenate(k) for k in solid.p.values()])
        low, high = t.min(1), t.max(1)
        way = (low[:, 0] < -4.9) & (high[:, 0] > -7.6) & (low[:, 1] < .9) & (high[:, 1] > -.9) & (low[:, 2] < 1.9) & (high[:, 2] > .004)
        self.assertEqual(t[way].round(2).tolist(), [])

    def test_the_catches_lie_in_the_wells(self):
        text = (ROOT/"Source/SpaceGame/Private/SpaceWyvernCabin.cpp").read_text()
        for s, x, z in hold.BREAKERS:         # (The game counts starboard as +Y.)
            self.assertRegex(text, rf"FVector\({x:g},{'-' if s > 0 else ''}\.\d+,{z:g}\)")
        self.assertIn("Cell%2 ? .112 : -.112,0.,.102-(Cell/2)*.102", text)

    def test_what_people_keep_stays_out_of_the_way(self):
        p = np.concatenate([np.concatenate(k).reshape(-1, 3) for k in stow.build().p.values()])
        rack = (p[:, 0] > -4.78) & (p[:, 0] < -1.95) & (p[:, 2] > .3) & (p[:, 1] > 0.)
        door = (p[:, 0] > -1.02) & (np.abs(p[:, 1]) < .75)
        self.assertGreater(float(p[rack][:, 1].min()), .624)              # the edge of the rack itself is at .630
        self.assertGreater(float(np.abs(p[door & (p[:, 2] > .06)][:, 1]).min()), .69)      # the door's clear width
        self.assertLess(float(p[door & (np.abs(p[:, 1]) < .60)][:, 2].max()), .047)        # its sill was .040 high
        drive = (p[:, 0] > -2.80) & (p[:, 0] < -1.70) & (p[:, 1] < -.9)
        self.assertLess(float(p[drive][:, 1].max()), -.978)               # (the jump drive's own frame comes out to -.95)
        rest = p[~rack & ~door & ~drive]
        beside, lock = rest[rest[:, 0] > -1.4], rest[rest[:, 0] < -4.8]
        self.assertEqual(len(rest), len(beside)+len(lock))
        self.assertGreater(float(beside[:, 0].min()), -1.23)              # (the wheels there before stood out to -1.10)
        self.assertGreater(float(np.abs(beside[:, 1]).min()), .78)
        self.assertGreater(float(np.abs(lock[:, 1]).min()), .90)          # (the suit rack's frame reaches .94, the old fuse boxes .78)

    def test_loose_things_fit_a_place_of_the_rack(self):
        for kind in range(3):
            p = np.concatenate([np.concatenate(k).reshape(-1, 3) for k in stow.sundries(kind).p.values()])
            self.assertTrue((np.abs(p[:, 0]) < .40).all() and (np.abs(p[:, 1]) < .21).all(), kind)
            self.assertTrue(-.22 < p[:, 2].min() < -.20 and p[:, 2].max() < .24, kind)

    def test_no_colours(self):
        import build_wyvern3 as ship
        skin = set(self.skin.p) | set(stow.build().p)
        self.assertFalse({"Ember", "Amber", "Bronze", "Copper"} & skin)
        self.assertNotIn("Cool", self.skin.p)
        for name in skin-{"Guard", "Cool"}:     # (Red says danger: the cage over a main switch. Blue is what the small screen on the drive shows.)
            rgb = [int(ship.PALETTE[name][0][k:k+2], 16) for k in (0, 2, 4)]
            self.assertLess(max(rgb)-min(rgb), 70, name)      # (the lamps are a warm white; an orange has well over 100)


if __name__ == "__main__":
    unittest.main()
