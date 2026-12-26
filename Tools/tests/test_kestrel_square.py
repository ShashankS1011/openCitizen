"""The square Kestrel: flat planes, her files, and what the hull must leave room for."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Tools/blender/ships_v7")]
import build_kestrel_refit as build      # noqa: E402
import build_kestrel_square      # noqa: E402,F401
import kestrel_square_hull as hull      # noqa: E402
import kestrel_square_report as report      # noqa: E402
import shrike_cockpit as cockpit      # noqa: E402

SOURCE = report.FOLDER
REPORT = json.loads((SOURCE/"report.json").read_text(encoding="utf-8"))


class KestrelSquare(unittest.TestCase):
    def test_every_field_is_a_plane(self):
        for body in hull.BODIES:
            self.assertLess(body.twist(), .004)

    def test_doors_of_the_legs_have_straight_edges_and_are_solid(self):
        from bigger_wheels import _labels
        from kestrel_doors import _belongs
        from wyvern_refit_mesh import Glb
        legs = sorted((SOURCE/"parts").glob("kestrel_v7_gear_*.glb"))
        self.assertEqual(len(legs), 4)
        for leg in legs:
            doc, plates = Glb(leg), []
            for part in doc.doc["meshes"][0]["primitives"]:
                p, f = np.array(doc.read(part["attributes"]["POSITION"]), float), np.asarray(doc.read(part["indices"])).reshape(-1, 3).astype(int)
                of = _labels(p, f)
                plates += [np.ptp(p[of == k], 0) for k in np.unique(of) if _belongs(p[of == k].min(0), p[of == k].max(0))]
            self.assertFalse([s for s in plates if s[2] < .05 and s[1] > .1], leg.name)      # (the teeth of the old rear edge)

    def test_noses_are_broad_and_cut_off(self):
        for body, length, width in ((hull.CREW, 15.6, .65), (hull.GUNS, 13.5, .75), (hull.SPINE, 10.3, 1.5)):
            self.assertLess(body.bow, length)
            self.assertGreater(body.rows[-1, 3], width)

    def test_eyes_are_those_of_the_report(self):
        eye = REPORT["pilot_eye"]
        np.testing.assert_allclose(build.PILOT, (eye["f"], -eye["r"], eye["u"]))

    def test_report_bounds_hold_the_hull(self):
        low, high = report.hull_corners()
        for i, k in enumerate("fru"):
            self.assertAlmostEqual(REPORT["bounds"][k][1], high[i], delta=.01)
        self.assertLess(high[0], 16.1)

    def test_muzzles_and_nozzles_are_where_the_game_fires_from_them(self):
        guns = {g["name"]: g["point"] for g in REPORT["guns"]}
        self.assertEqual({(p[1], p[2]) for k, p in guns.items() if "rail" in k}, {(-y, z) for y, z in hull.RAILS})
        self.assertEqual({tuple(p) for k, p in guns.items() if "cheek" in k}, {(x, -y, z) for x, y, z in hull.CHEEKS})
        for nozzle, (x, (y, z), r) in zip(REPORT["engine_nozzles"], hull.NOZZLES.values()):
            np.testing.assert_allclose((*nozzle["point"], nozzle["radius"]), (x, -y, z, r))

    def test_cabin_stays_clear_of_the_back(self):
        x = np.linspace(-7.3, 5.3, 60)
        for y, z in ((2.06, 2.76), (1.86, 2.76), (0., 2.80)):
            s = np.linspace(3., 5., 200)
            for at in x:
                p = hull.SPINE.section(np.full(200, at), s)[1]
                self.assertGreater(np.interp(y, p[::-1, 0], p[::-1, 1]), z+.02, (at, y))

    def test_pilot_sees_past_the_shelf_and_the_frames(self):
        site, _ = build._site(build.PILOT, hull, wall=1.02)
        cockpit.SITE = site
        try:
            x = np.linspace(1.96, 4., 60)
            p = cockpit._shelf(x, np.zeros(60))
        finally:
            cockpit.SITE = cockpit.SHRIKE
        self.assertLess(np.degrees(np.arctan2(p[:, 2]-cockpit.EYE[2], p[:, 0]-cockpit.EYE[0])).max(), -9.)
        # No part of a frame crosses the horizon within 15 degrees of straight ahead.
        for paint, groups in hull.canopy_frame().p.items():
            t = np.concatenate(groups)
            d = np.concatenate([t[:, i]+(t[:, j]-t[:, i])*k for i, j in ((0, 1), (1, 2), (2, 0)) for k in np.linspace(0., 1., 40)])-build.PILOT
            d = d[d[:, 0] > .3]
            level = np.abs(np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))) < 4.
            self.assertFalse((np.abs(np.degrees(np.arctan2(d[level][:, 1], d[level][:, 0]))) < 15.).any(), paint)

    def test_shares_her_cabin_with_the_first(self):
        skin = json.loads((SOURCE/"manifest.json").read_text())["meshes"]["hull_static"]["skin"]
        self.assertNotIn("Ink", skin)


if __name__ == "__main__":
    unittest.main()
