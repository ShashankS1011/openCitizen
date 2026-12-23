"""The rebuilt Shrike: her files, her place in the report, and the numbers she shares with the game."""
import json
import re
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Tools/blender/ships_v7"), str(ROOT/"Tools/unreal")]
import shrike_cockpit as cockpit      # noqa: E402
import shrike_hull as hull      # noqa: E402

SOURCE = ROOT/"SourceAssets/generated/ships_v7/shrike_refit"
REPORT = json.loads((ROOT/"Content/Ships/V7/shrike_v7_report.json").read_text(encoding="utf-8"))
HEADER = (ROOT/"Source/SpaceGame/Private/SpaceShrike.h").read_text(encoding="utf-8")


def bounds(name):
    import import_v7_articulated_ships as v7
    import import_shrike_refit as refit
    b = v7.inspect_glb_zup_bounds(refit.imk.prepare_multimat_glb(SOURCE/name, "test_"+name[:-4], None))
    return np.array(b["min_m"]), np.array(b["max_m"])


class ShrikeRefit(unittest.TestCase):
    def test_screens_stand_where_the_game_puts_them(self):
        point = lambda n: np.array([float(x) for x in re.search(n+r"\(([^)]+)\)", HEADER).group(1).replace("f", "").split(",")])/100.
        self.assertAlmostEqual(float(re.search(r"ScreenScale = ([.\d]+)", HEADER).group(1)), cockpit.SCALE)
        np.testing.assert_allclose(cockpit.FROM-cockpit.EYE, point("ScreensFrom"), atol=1e-6)
        np.testing.assert_allclose(cockpit.TO-cockpit.EYE, point("ScreensTo"), atol=1e-6)

    def test_screens_are_whole_in_view_and_below_the_horizon(self):
        for side in (1., -1.):
            c, right, up, _ = cockpit.screen(side)
            for a in (-1., 1.):
                for b in (-1., 1.):
                    d = c+right*a*.17*cockpit.SCALE+up*b*.11*cockpit.SCALE-cockpit.EYE
                    pitch = np.degrees(np.arctan2(d[2], np.hypot(d[0], d[1])))
                    self.assertTrue(-32. < pitch < -12., pitch)
                    self.assertLess(abs(np.degrees(np.arctan2(d[1], d[0]))), 26.)

    def test_nose_is_short_and_blunt(self):
        x, wide = hull.BODY[-1, 0], hull.BODY[-1, 3]
        self.assertLess(x, 6.1)
        self.assertGreater(wide, .45)

    def test_muzzles_lie_in_the_mouths_of_the_troughs(self):
        guns = {g["name"]: g["point"] for g in REPORT["guns"]}
        self.assertEqual(guns["chin_rotary_port"], [hull.GUN[0], -hull.GUN[1], hull.GUN[2]])
        self.assertEqual(guns["chin_rotary_stbd"], list(hull.GUN))
        self.assertEqual(guns["wing_plasma_stbd"], [.65, 3.12, .48])

    def test_report_bounds_hold_the_hull(self):
        low, high = bounds("shrike_refit.glb")
        b = REPORT["bounds"]
        np.testing.assert_allclose((low[0], high[0], high[1], high[2]), (b["f"][0], b["f"][1], b["r"][1], b["u"][1]), atol=.01)

    def test_struts_reach_from_the_bay_to_the_open_lid(self):
        parts = {p["name"]: p for p in REPORT["parts"]}
        for name in ("aft", "fwd"):
            part = parts["service_hatch_piston_"+name]
            a, b = (np.array(part["aim"][k]) for k in ("from", "to"))
            low, high = bounds(f"shrike_service_hatch_piston_{name}.glb")
            self.assertAlmostEqual(high[0]-low[0], np.linalg.norm(b-a), delta=.005)
            np.testing.assert_allclose(np.array(part["frame"]["x"]), (b-a)/np.linalg.norm(b-a), atol=1e-3)

    def test_ladder_still_folds_into_the_hull(self):
        ladder = next(p for p in REPORT["parts"] if p["name"] == "ladder")
        self.assertEqual(ladder["stow_scale"], [.55, .1, .08])

    def test_no_lettering_outside(self):
        import import_shrike_refit as refit
        self.assertNotIn("Ink", json.loads((SOURCE/"manifest.json").read_text())["meshes"]["hull_static"]["skin"])
        self.assertEqual(refit.REPAINT["decal_stencil"], "Carbon")


if __name__ == "__main__":
    unittest.main()
