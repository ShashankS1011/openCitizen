"""The rebuilt Kestrel: her files, her place in the report, and what the new hull must leave room for. (She rests: the game flies the first hull, so her report lies beside her.)"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Tools/blender/ships_v7"), str(ROOT/"Tools/unreal")]
import build_kestrel_refit as build      # noqa: E402
import kestrel_hull as hull      # noqa: E402
import kestrel_report as report      # noqa: E402
import shrike_cockpit as cockpit      # noqa: E402

SOURCE = ROOT/"SourceAssets/generated/ships_v7/kestrel_refit"
REPORT = json.loads((ROOT/"SourceAssets/generated/ships_v7/kestrel_refit/report.json").read_text(encoding="utf-8"))


class KestrelRefit(unittest.TestCase):
    def test_eyes_are_those_of_the_report(self):
        eye = REPORT["pilot_eye"]
        np.testing.assert_allclose(build.PILOT, (eye["f"], -eye["r"], eye["u"]))
        seat = next(s for s in REPORT["stations"] if s["name"] == "wso_recon")["seat"]
        np.testing.assert_allclose(build.SECOND, (seat[0]-.06, -seat[1], seat[2]+1.32))

    def test_noses_are_short_and_blunt(self):
        for body, length, width in ((hull.CREW, 15.2, .45), (hull.GUNS, 13.5, .55), (hull.SPINE, 10.3, 1.2)):
            self.assertLess(body.bow, length)
            self.assertGreater(body.rows[-1, 3], width)

    def test_report_bounds_hold_the_hull(self):
        low, high = report.hull_corners()
        for i, k in enumerate("fru"):
            self.assertAlmostEqual(REPORT["bounds"][k][1], high[i], delta=.01)
        self.assertAlmostEqual(REPORT["bounds"]["f"][0], low[0], delta=.01)
        self.assertLess(high[0], 16.1)

    def test_muzzles_and_nozzles_are_where_the_game_fires_from_them(self):
        guns = {g["name"]: g["point"] for g in REPORT["guns"]}
        self.assertEqual({(p[1], p[2]) for k, p in guns.items() if "rail" in k}, {(-y, z) for y, z in hull.RAILS})
        self.assertEqual({tuple(p) for k, p in guns.items() if "cheek" in k}, {(x, -y, z) for x, y, z in hull.CHEEKS})
        for nozzle, (x, (y, z), r) in zip(REPORT["engine_nozzles"], hull.NOZZLES.values()):
            np.testing.assert_allclose((*nozzle["point"], nozzle["radius"]), (x, -y, z, r))

    def test_cabin_stays_clear_of_the_new_back(self):
        # The walls and the ceiling of the cabin end at 1.86 to starboard, 2.06 to port and 2.80 up.
        x = np.linspace(-7.3, 5.3, 60)
        for y, z in ((2.06, 2.76), (1.86, 2.76), (0., 2.80)):
            s = np.linspace(3., 5., 200)
            for at in x:
                p = hull.SPINE.section(np.full(200, at), s)[1]
                self.assertGreater(np.interp(y, p[::-1, 0], p[::-1, 1]), z+.02, (at, y))

    def test_pilot_looks_out_over_the_shelf(self):
        # Ten degrees down over the bow nothing but the nose itself may stand in the way.
        site, off = build._site(build.PILOT, wall=1.02)
        cockpit.SITE = site
        try:
            x = np.linspace(1.96, 4.0, 60)
            p = cockpit._shelf(x, np.zeros(60))
        finally:
            cockpit.SITE = cockpit.SHRIKE
        self.assertLess(np.degrees(np.arctan2(p[:, 2]-cockpit.EYE[2], p[:, 0]-cockpit.EYE[0])).max(), -9.)

    def test_no_lettering_outside(self):
        skin = json.loads((SOURCE/"manifest.json").read_text())["meshes"]["hull_static"]["skin"]
        self.assertNotIn("Ink", skin)


if __name__ == "__main__":
    unittest.main()
