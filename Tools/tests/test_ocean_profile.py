"""Use a calibrated marine camera to distinguish a cloud seam from glitter."""
import unittest

import numpy as np

from Tools.qa.ocean_profile import metrics


class OceanProfileTest(unittest.TestCase):
    def test_moving_wave_highlights_are_local(self):
        rng = np.random.default_rng(110)
        sea = rng.integers(50, 78, size=(1080,1920,3), dtype='uint8')
        sea[:580] = 255
        sea[620:738,::11] = 235
        sea[643:647,344:556] = 255
        result = metrics(sea)
        self.assertLess(result["median_contrast"], 10.)
        self.assertLess(result["bright_percent"], 20.)

    def test_curved_cloud_edge_survives_partial_occlusion(self):
        sea = np.full((1080,1920,3), 75, dtype='uint8')
        x = np.arange(280,1900)
        edge = (592 + np.hypot(1.,(x-960)/1185.5)*69.5).round().astype(int)
        sea[edge,x] = 190
        sea[edge-1,x] = 155
        sea[edge+1,x] = 145
        result = metrics(sea)
        self.assertAlmostEqual(result["centre_y"], 661.5, delta=.5)
        self.assertGreater(result["median_contrast"], 90.)
        self.assertGreater(result["bright_percent"], 80.)

    def test_refuse_a_resized_preview(self):
        with self.assertRaises(ValueError):
            metrics(np.zeros((540,960,3), dtype='uint8'))

