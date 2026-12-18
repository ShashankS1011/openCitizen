from pathlib import Path
import math
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/qa"))

try:
    import numpy as np
    import surface_stereo as pair
except ImportError:
    pair = None


@unittest.skipIf(pair is None, "Optional parallax audit uses NumPy, Pillow and SciPy")
class StereoTests(unittest.TestCase):
    def test_autoqa_calibration_matches(self):
        code = (ROOT / "Source/SpaceGame/Private/SpaceSurfaceDetail.h").read_text()
        baseline = re.search(r"double BaselineM = ([0-9.]+);", code)
        lens = re.search(r"\b170\.2492, 0\.26, -11\.5, ([0-9.]+)f", code)
        self.assertEqual(float(baseline.group(1)), pair.BASELINE_M)
        self.assertEqual(float(lens.group(1)), pair.HORIZONTAL_FOV)

    @staticmethod
    def grid():
        x, y = np.meshgrid(np.linspace(-375,890,60),np.linspace(-125,520,21))
        f = 960./math.tan(math.radians(pair.HORIZONTAL_FOV*.5))
        theta = math.radians(11.5)
        distance = .257 * f / (f*math.sin(theta)+y*math.cos(theta))
        p = np.column_stack((x.ravel(), y.ravel(), (f*pair.BASELINE_M/distance).ravel(),
                             np.full(x.size, .93)))
        return p

    def test_plane_and_displacement(self):
        grid = self.grid()
        flat = pair.measure(grid, 1920)
        self.assertAlmostEqual(flat["eye_m"], .257, places=6)
        self.assertLess(flat["median_abs_disparity_error_px"], .001)
        # 3 mm corrugations repeated across a calibrated slope.
        grid[:,2] *= .257 / (.257 - .003 * np.sin(grid[:,0]*.04))
        wave = pair.measure(grid, 1920)
        self.assertAlmostEqual(wave["eye_m"], .257, places=3)
        self.assertTrue(5.2 < wave["bands"][0]["span_mm"] < 6.2)
        result = pair.compare(flat, wave)
        self.assertGreater(result["changes"][0]["span_change_mm"], 5.2)
        with self.assertRaises(ValueError):
            pair.compare(flat, dict(wave, width=1280))

    def test_disparity_sign_and_rejection(self):
        rng = np.random.default_rng(34812)
        left = rng.normal(0., 10., (40, 300)).astype(np.float32)
        right = np.roll(left, -61, axis=1)
        shift, corr = pair.correspondence(left, right, 200, 20, 28, 130)
        self.assertAlmostEqual(shift, 61., places=2)
        self.assertGreater(corr, .99)
        self.assertIsNone(pair.correspondence(left*0., right, 200, 20, 28, 130))
        with self.assertRaises(ValueError):
            pair.matches(left, right)

    def test_inconsistent_scale(self):
        data = self.grid()
        data[:,2] *= .5
        with self.assertRaises(ValueError):
            pair.measure(data, 1920)


if __name__ == "__main__":
    unittest.main()

