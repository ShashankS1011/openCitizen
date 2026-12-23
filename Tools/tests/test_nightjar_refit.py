"""The rebuilt Nightjar: her files, her place in the report, and what the new hull must leave room for. (She rests: the game flies the first hull, so her report lies beside her.)"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Tools/blender/ships_v7"), str(ROOT/"Tools/unreal")]
import build_nightjar_refit as build      # noqa: E402
import nightjar_hull as hull      # noqa: E402
import nightjar_report as report      # noqa: E402

SOURCE = ROOT/"SourceAssets/generated/ships_v7/nightjar_refit"
REPORT = json.loads((ROOT/"SourceAssets/generated/ships_v7/nightjar_refit/report.json").read_text(encoding="utf-8"))


def roof(body, x, y):
    """Height of the skin over y at x."""
    p = body.section(np.full(400, x), np.linspace(2.05, 5., 400))[1]
    return np.interp(y, p[::-1, 0], p[::-1, 1])


class NightjarRefit(unittest.TestCase):
    def test_seats_are_those_of_the_report(self):
        eye = REPORT["pilot_eye"]
        np.testing.assert_allclose(build.PILOT, (eye["f"], -eye["r"], eye["u"]))
        seats = {s["name"]: s["seat"] for s in REPORT["stations"]}
        for name, seat in zip(("ewar_port", "tac_gunner_stbd"), build.CREW):
            np.testing.assert_allclose(seat, (seats[name][0], -seats[name][1], seats[name][2]))

    def test_noses_are_short_and_blunt(self):
        for body, length, width, height in ((hull.BACK, 16., 1.2, .5), (hull.CHEEK, 14.4, .55, .6)):
            self.assertLess(body.bow, length)
            self.assertGreater(body.rows[-1, 3], width)
            self.assertGreater(body.rows[-1, 9]-body.rows[-1, 2], height)

    def test_report_bounds_hold_the_hull(self):
        low, high = report.hull_corners()
        for i, k in enumerate("fru"):
            self.assertAlmostEqual(REPORT["bounds"][k][1], high[i], delta=.01)
        self.assertAlmostEqual(REPORT["bounds"]["f"][0], low[0], delta=.01)

    def test_muzzles_and_nozzles_are_where_the_game_fires_from_them(self):
        guns = {g["name"]: g["point"] for g in REPORT["guns"]}
        self.assertEqual({(p[0], abs(p[1]), p[2]) for k, p in guns.items() if "cheek" in k}, {(hull.MUZZLE, *hull.GUN)})
        self.assertEqual({(p[0], abs(p[1]), p[2]) for k, p in guns.items() if "rail" in k}, {hull.RAIL})
        x, (y, z), wide, _ = hull.NOZZLE
        for q in REPORT["engine_nozzles"]:
            self.assertEqual((abs(q["point"][1]), q["point"][2]), (y, z))
            self.assertAlmostEqual(q["point"][0], x, delta=.2)

    def test_cabin_and_ramp_stay_clear(self):
        for x in np.linspace(-10.1, 2.5, 40):
            self.assertGreater(roof(hull.BACK, x, 2.46), 2.82, x)
        for x in np.linspace(2.7, 5.9, 20):
            self.assertGreater(roof(hull.BACK, x, 1.66), 2.72, x)
        # Beside and over the ramp: the booms and the hood.
        x = np.linspace(-16., -10.6, 60)
        inner = 3.45-np.interp(x, hull.BOOM.rows[:, 0], hull.BOOM.rows[:, 3])
        self.assertGreater(inner.min(), 1.95)
        self.assertGreater(hull.HOOD.rows[:, 2].min(), 2.65)

    def test_crew_have_headroom_under_the_glass(self):
        for (x, y, z), over in ((build.PILOT, .22), *(((s[0], s[1], s[2]+1.32), .22) for s in build.CREW)):
            self.assertGreater(roof(hull.BACK, x-.1, abs(y)+.10), z+over)

    def test_no_lettering_outside(self):
        skin = json.loads((SOURCE/"manifest.json").read_text())["meshes"]["hull_static"]["skin"]
        self.assertNotIn("Ink", skin)


if __name__ == "__main__":
    unittest.main()
