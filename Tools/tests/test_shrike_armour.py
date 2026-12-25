"""The Shrike in fitted plates: a blunt bow that is no longer than before, wings with thickness, a free view, files the editor can take."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Tools/blender/ships_v7"), str(ROOT/"Tools/unreal")]
import shrike3_gear as gear      # noqa: E402
import shrike3_hull as hull      # noqa: E402
import shrike_cockpit as cockpit      # noqa: E402
import shrike_hull as first      # noqa: E402

SOURCE = ROOT/"SourceAssets/generated/ships_v7/shrike_mk3"


class Lines(unittest.TestCase):
    def test_the_ship_that_flies_keeps_her_own_lines(self):
        self.assertIsNot(first, hull.first)
        self.assertGreater(first.TIP, hull.first.TIP)
        self.assertLess(first.WING[0, 4], hull.first.WING[0, 4]+.2)
        self.assertFalse(np.shares_memory(first.WING, hull.first.WING))

    def test_the_bow_is_blunt_and_not_longer(self):
        skin = hull.outside()
        far = max(p[..., 0].max() for groups in skin.p.values() for p in groups)
        self.assertLess(far, first.TIP)
        end = hull.first._across(np.full(81, hull.TIP-.05), np.linspace(0., 10., 81))
        self.assertGreater(np.ptp(end[:, 2]), .33)
        self.assertGreater(np.ptp(end[:, 1]), .8)

    def test_nothing_stands_in_the_pilots_way(self):
        # From the horizon to 7 degrees down, 15 degrees to each side, there is neither hull nor frame.
        skin = hull.outside().add(hull.canopy_frame())
        for paint, groups in skin.p.items():
            p = np.concatenate(groups).reshape(-1, 3)-np.asarray(cockpit.EYE)
            p = p[p[:, 0] > .25]
            side, up = np.degrees(np.arctan2(p[:, 1], p[:, 0])), np.degrees(np.arctan2(p[:, 2], np.hypot(p[:, 0], p[:, 1])))
            self.assertFalse(((abs(side) < 15.) & (up > -7.) & (up < 12.)).any(), paint)


def _turned(p, turn, share=1.):
    """As ASpaceShip::PartPoses does it; points and turn in the report's axes (ahead, starboard, up)."""
    a, n = np.radians(turn["deg"]*share), np.asarray(turn["axis"], float)
    q = p-turn["pivot"]
    return q*np.cos(a)+np.cross(n, q)*np.sin(a)+np.outer(q@n, n)*(1.-np.cos(a))+turn["pivot"]


def _points(skin):
    return np.concatenate([q for groups in skin.p.values() for q in groups]).reshape(-1, 3)*(1., -1., 1.)


class Gear(unittest.TestCase):
    def test_the_report_has_the_moves_of_these_legs(self):
        report = json.loads((ROOT/"Content/Ships/V7/shrike_v7_report.json").read_text(encoding="utf-8"))
        parts = {p["name"]: p.get("fitted") for p in report["parts"]}
        for name, moves in gear.fitted().items():
            self.assertEqual(moves, parts[name])

    def test_a_folded_leg_lies_inside_the_ship(self):
        moves = gear.fitted()
        for name, (x, y, *_) in gear.LEGS.items():
            p = _points(gear.placed(name))
            self.assertAlmostEqual(gear.GROUND, p[:, 2].min(), 3)
            p = _turned(p, moves[name]["turns"][0])
            c, (x0, x1, v0, v1) = hull.doorway(name)
            self.assertGreater(p[:, 0].min(), x0)
            self.assertLess(p[:, 0].max(), x1)
            # Above the door (its shell is 6 cm with the ribs) and under the plates on top.
            mid = np.full(40, (v0+v1)/2.)
            low = c.at(np.linspace(x0, x1, 40), mid)
            self.assertTrue((p[:, 2] > np.interp(p[:, 0], low[:, 0], low[:, 2])+.055).all(), name)
            q = p[::17]
            if y:
                top = np.array([hull.OVER.at(a, abs(b))[..., 2] for a, b in q[:, :2]]).ravel()
                self.assertTrue((q[:, 2] < top-.02).all(), f"{name} {(q[:, 2]-top).max()}")
            else:
                self.assertLess(q[:, 2].max(), .27)

    def test_the_door_closes_the_opening(self):
        moves = gear.fitted()
        for name in gear.LEGS:
            shut = _points(gear.door(name, True))
            np.testing.assert_allclose(_turned(_points(gear.door(name)), moves[name+"_door"]["turns"][0]), shut, atol=2.e-4)


@unittest.skipUnless((SOURCE/"manifest.json").exists(), "the ship is not built here")
class Files(unittest.TestCase):
    def test_the_import_would_take_her(self):
        import import_shrike3 as job
        import import_shrike_refit as shop
        kept = dict(vars(shop))
        try:
            job.take()
            items = {rec["suffix"]: rec for rec in shop.prepare()}
        finally:
            vars(shop).update(kept)
        self.assertTrue({"canopy", "canopy_glass", "hull_static"} <= set(items))
        self.assertEqual("hull_static", list(items)[-1])      # (SpaceShrike.h takes her as whole when the hull is there)
        paints = set(items["hull_static"]["materials"].values())
        self.assertIn(f"{job.FOLDER}/MI_Sh3_Ash", paints)
        self.assertIn(f"{job.FOLDER}/MI_Shr_Drive", paints)
        self.assertNotIn(f"{job.FOLDER}/MI_Sh3_Drive", paints)


if __name__ == "__main__":
    unittest.main()
