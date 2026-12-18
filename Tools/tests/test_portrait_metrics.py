import csv
import io
import unittest
from contextlib import redirect_stdout

try:
    import numpy as np
    from Tools.qa.portrait_metrics import Tracker, compare
except ModuleNotFoundError as missing:
    if missing.name not in {"numpy", "PIL", "scipy"}:
        raise
    Tracker = None


@unittest.skipUnless(Tracker, "requires numpy, Pillow and scipy")
class TestPortraitMetrics(unittest.TestCase):
    def setUp(self):
        self.ref = np.full((260, 360, 3), 32, np.uint8)
        rng = np.random.default_rng(155)
        self.ref[117:177, 134:226] = rng.integers(20, 100, (60, 92, 3), np.uint8)
        self.anchors = ((114, 92), (241, 92), (180, 147))
        self.tracker = Tracker(self.ref, *self.anchors)

    def test_shift_and_exposure(self):
        self.assertEqual(self.tracker.match(self.ref), (0, 0, 1.))
        for dx, dy in ((-25, 25), (17, -3), (0, 0)):
            with self.subTest(dx=dx, dy=dy):
                frame = np.roll(2*self.ref + 15, (dy, dx), (0, 1))
                x, y, score = self.tracker.match(frame)
                self.assertEqual((x, y), (dx, dy))
                self.assertAlmostEqual(score, 1., places=6)

    def test_eyes_do_not_drive_tracking(self):
        frame = self.ref.copy()
        frame[90, 241] = 240
        frame[95, 114] = 255  # Below the upper iris mask.
        dx, dy, score = self.tracker.match(frame)
        self.assertAlmostEqual(score, 1., places=6)
        values = self.tracker.measure(frame, dx, dy)
        self.assertAlmostEqual(values[1], 32.)
        self.assertAlmostEqual(values[6], 240.)
        self.assertGreater(values[7], 100.)
        self.assertEqual(values[4], values[9])

    def test_cut_and_csv(self):
        cut = np.zeros_like(self.ref)
        out = io.StringIO()
        with redirect_stdout(io.StringIO()):
            self.assertFalse(compare("cut", [cut], self.tracker, .81))
            self.assertTrue(compare("mixed", [cut, self.ref], self.tracker, .81, csv.writer(out)))
        rejected, accepted = csv.reader(io.StringIO(out.getvalue()))
        self.assertEqual(rejected[5:], ["0"] + [""]*10)
        self.assertEqual(accepted[1:4], ["1", "0", "0"])
        self.assertEqual(accepted[5], "1")
        self.assertEqual(len(rejected), len(accepted))

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            self.tracker.match(self.ref[1:])
        with self.assertRaises(ValueError):
            Tracker(np.zeros_like(self.ref), *self.anchors)
        left, right, nose = self.anchors
        for anchors in ((right, left, nose), ((25, 92), right, nose),
                        (left, right, (180, 108)), (left, (135, 92), nose)):
            with self.assertRaises(ValueError):
                Tracker(self.ref, *anchors)
