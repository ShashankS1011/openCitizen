"""The armoured Kestrel: planes that stay planes under a deeper keel, a view for the crew, files the editor can take."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Tools/blender/ships_v7"), str(ROOT/"Tools/unreal")]
import build_kestrel_refit as yard      # noqa: E402
import kestrel3_hull as hull      # noqa: E402
import kestrel_square_hull as square      # noqa: E402

SOURCE = ROOT/"SourceAssets/generated/ships_v7/kestrel_mk3"


class Lines(unittest.TestCase):
    def test_the_deeper_bows_are_still_flat_and_only_deeper(self):
        for body, was in ((hull.CREW, square.CREW), (hull.GUNS, square.GUNS)):
            self.assertLess(body.twist(), .004)
            np.testing.assert_allclose(body.rows[:, 3:], was.rows[:, 3:])      # (what the glass and the pilot's view rest on)
            self.assertTrue((body.rows[:, 2] <= was.rows[:, 2]+1e-9).all())
            self.assertGreater(body.rows[:, 1].min(), .35)

    def test_nothing_stands_in_the_pilots_way(self):
        # Ahead of the eye, 15 degrees to each side and from the horizon to 8 degrees down, there is neither hull nor frame.
        skin = hull.outside().add(hull.canopy_frame())
        for paint, groups in skin.p.items():
            p = np.concatenate(groups).reshape(-1, 3)-yard.PILOT
            p = p[p[:, 0] > .25]
            side, up = np.degrees(np.arctan2(p[:, 1], p[:, 0])), np.degrees(np.arctan2(p[:, 2], np.hypot(p[:, 0], p[:, 1])))
            self.assertFalse(((abs(side) < 15.) & (up > -8.) & (up < 12.)).any(), paint)


@unittest.skipUnless((SOURCE/"manifest.json").exists(), "the ship is not built here")
class Files(unittest.TestCase):
    def test_the_import_would_take_her(self):
        import import_kestrel3 as job
        import import_shrike_refit as shop
        kept = dict(vars(shop))
        try:
            job.take()
            items = {rec["suffix"]: rec for rec in shop.prepare()}
        finally:
            vars(shop).update(kept)
        self.assertTrue({"glass", "hull_static"} <= set(items))
        paints = set(items["hull_static"]["materials"].values())
        self.assertIn(f"{job.FOLDER}/MI_Ks3_Ash", paints)
        self.assertIn(f"{job.FOLDER}/MI_Kes_Drive", paints)
        self.assertNotIn(f"{job.FOLDER}/MI_Ks3_Drive", paints)


if __name__ == "__main__":
    unittest.main()
