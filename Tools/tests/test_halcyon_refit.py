"""The rebuilt Halcyon: her files, her place in the report, and what the new hull must leave room for. (She rests: the game flies the first hull, so her report lies beside her.)"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Tools/blender/ships_v7"), str(ROOT/"Tools/unreal")]
import build_halcyon_refit as build      # noqa: E402
import fleet_report as report      # noqa: E402
import halcyon_hull as hull      # noqa: E402

SOURCE = ROOT/"SourceAssets/generated/ships_v7/halcyon_refit"
REPORT = json.loads((ROOT/"SourceAssets/generated/ships_v7/halcyon_refit/report.json").read_text(encoding="utf-8"))


def roof(body, x, y):
    """Height of the skin over y at x."""
    p = body.section(np.full(400, x), np.linspace(2.05, 5., 400))[1]
    return np.interp(y, p[::-1, 0], p[::-1, 1])


def side(body, x):
    """Greatest half-width at x."""
    return body.section(np.full(200, x), np.linspace(0., 5., 200))[1][:, 0].max()


class HalcyonRefit(unittest.TestCase):
    def test_seats_are_those_of_the_report(self):
        eye = REPORT["pilot_eye"]
        np.testing.assert_allclose(build.PILOT, (eye["f"], -eye["r"], eye["u"]))
        seats = {s["name"]: s["seat"] for s in REPORT["stations"]}
        for name, (seat, _, _) in zip(("navigator", "tactical_weapons", "command_ops", "flight_engineer"), build.CREW):
            np.testing.assert_allclose(seat, (seats[name]["f"], -seats[name]["r"], seats[name]["u"]))

    def test_nose_is_blunt(self):
        self.assertLess(hull.SHELL.bow, 25.5)
        self.assertGreater(hull.SHELL.rows[-1, 3], 1.9)
        self.assertGreater(hull.SHELL.rows[-1, 9]-hull.SHELL.rows[-1, 2], 1.1)
        # Nose, glass and back are one line: it only ever falls more steeply towards the bow.
        x, top = np.array(hull.TOP).T
        rise = np.diff(top)/np.diff(x)
        self.assertTrue((np.diff(rise[5:]) < 1.e-6).all(), rise)

    def test_report_bounds_hold_the_hull(self):
        low, high = report.hull_corners("halcyon")
        for i, k in enumerate("fru"):
            self.assertAlmostEqual(REPORT["bounds"][k][1], high[i], delta=.01)
        self.assertAlmostEqual(REPORT["bounds"]["f"][0], low[0], delta=.01)

    def test_muzzles_and_nozzles_are_where_the_game_fires_from_them(self):
        self.assertEqual({(q["point"][0], abs(q["point"][1]), q["point"][2]) for q in REPORT["guns"]}, {(hull.MUZZLE, *hull.GUN)})
        for q in REPORT["engine_nozzles"]:
            x, centre, wide, _ = hull.INNER if "inner" in q["name"] else hull.OUTER
            self.assertEqual((abs(q["point"][1]), q["point"][2]), centre)
            self.assertAlmostEqual(q["point"][0], x, delta=.2)
            self.assertEqual(q["radius"], wide)
            self.assertEqual("port" in q["name"], q["point"][1] < 0.)

    def test_stairs_and_cabinets_stand_where_the_model_has_them(self):
        self.assertEqual(REPORT["stairs"][0]["foot"][1], -2.05)
        for q in REPORT["components"]:
            if q["kind"] in ("power_plant", "cooler"):
                self.assertLess(q["point"][1], 0., q["name"])
            if q["kind"] in ("shield_generator", "life_support"):
                self.assertGreater(q["point"][1], 0., q["name"])

    def test_rooms_stay_clear(self):
        for room in REPORT["rooms"]:
            f, r, u = (room["box"][k] for k in "fru")
            for x in np.linspace(max(f[0], -16.4), min(f[1], 20.), 30):
                if room["name"] == "cockpit":
                    continue
                self.assertGreater(roof(hull.SHELL, x, max(map(abs, r))), u[1]+.1, (room["name"], x))
        for x in np.linspace(-16.4, 8.2, 40):
            self.assertGreater(side(hull.KEEL, x), 4.75, x)

    def test_crew_have_headroom_under_the_glass(self):
        for (x, y, z), over in ((build.PILOT, .4), *(((s[0], s[1], s[2]+1.32), .3) for s, _, _ in build.CREW)):
            self.assertGreater(roof(hull.SHELL, x-.1, abs(y)+.10), z+over)

    def test_locks_stand_out_of_the_keel(self):
        for x in np.linspace(-3., -.6, 9):
            self.assertLess(side(hull.KEEL, x), 5.70, x)

    def test_nothing_of_the_ramp_is_covered(self):
        x = np.linspace(-22., -16.7, 60)
        self.assertGreater((3.85-np.interp(x, hull.POD_IN.rows[:, 0], hull.POD_IN.rows[:, 1])).min(), 2.3)
        self.assertGreater(np.interp(x, hull.SHELL.rows[:, 0], hull.SHELL.rows[:, 2]).min(), 2.9)

    def test_no_lettering_outside(self):
        skin = json.loads((SOURCE/"manifest.json").read_text())["meshes"]["hull_static"]["skin"]
        self.assertNotIn("Ink", skin)


if __name__ == "__main__":
    unittest.main()
