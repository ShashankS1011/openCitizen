"""Analytic CPU projections for the flight-distance canopy bake."""
import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import bake_grass_canopy as canopy


class CanopyTests(unittest.TestCase):
    @staticmethod
    def quad(corners, shear=0., centre=(0., 0.)):
        span = canopy.SPAN
        vertices = np.array([(x/span, h + canopy.SINK_M, z/span) for x, h, z in corners], dtype=np.float32)
        faces = np.array([[0, 1, 2], [2, 3, 0]], dtype=np.uint32)
        # All vertices have the same upward normal, tip colour and UV.
        attributes = np.tile(np.array([0., 1., 0., 1., .25, .25], dtype=np.float32), (4, 1))
        atlas = np.array([[.2, .4], [.7, .8]], dtype=np.float32)
        patch = np.array([[*centre, 1., 0., 1.]])
        return canopy.project(vertices, faces, attributes, atlas, patch, 64, shear, 0., True)

    def test_corner_wrap_and_atlas_orientation(self):
        pixel = canopy.SIDE_M / 64
        corners = [(x*pixel, .25, z*pixel) for x, z in [(-8, -4), (8, -4), (8, 4), (-8, 4)]]
        height, detail = self.quad(corners)
        self.assertEqual(np.count_nonzero(height), 16*8)
        self.assertTrue((height[::63, ::63] > 0.).all())
        self.assertTrue((detail[:, :, 4][height > 0.] == 51).all())
        shifted, _ = self.quad(corners, centre=(11*pixel, -7*pixel))
        np.testing.assert_array_equal(shifted, np.roll(height, (-7, 11), axis=(0, 1)))
        self.assertEqual(np.count_nonzero(self.quad(corners, shear=7.)[0]), 16*8)

    def test_vertical_blades_and_soil_clip(self):
        pixel = canopy.SIDE_M / 64
        # A vertical face hides zero ground from directly above and projects
        # three times its exposed height at a 3:1 horizontal-to-vertical slope.
        corners = [(0., y*pixel, z*pixel) for y, z in [(-2, -4), (2, -4), (2, 4), (-2, 4)]]
        self.assertEqual(np.count_nonzero(self.quad(corners)[0]), 0)
        oblique, _ = self.quad(corners, shear=3.)
        self.assertEqual(np.count_nonzero(oblique), 6*8)
        self.assertTrue((oblique >= 0.).all())

    def test_sky_visibility_and_linear_mips(self):
        h = np.zeros((8, 8), np.float32)
        h[:3, :5] = .3
        detail = np.zeros((8, 8, 5), np.uint8)
        detail[:] = (128, 255, 128, 255, 51)
        sky = np.zeros((4, 4, 2), np.float32)
        # Equal normal weights. One open ray and one blocked ray.
        canopy.sky_ray(h, detail, h, (0., 1., 0.), sky)
        roof = np.full((128, 128), .8, dtype=np.float32)
        canopy.sky_ray(h, detail, roof, (0., 1., 0.), sky)
        data = canopy.resolve(h, detail, sky, .6)
        self.assertTrue((data[:, :, 1:] <= data[:, :, :1]).all())
        self.assertTrue((data[data[:, :, 0] == 0.] == 0.).all())
        mip = data.mean(axis=(0, 1))
        self.assertAlmostEqual(mip[0], 15/64)
        np.testing.assert_allclose(mip[1:]/mip[0], [.5, .5, .2], atol=1.e-6)

    def test_extinction_fit(self):
        factor = .724
        observations = [(mu, 1. - .57**math.sqrt(1. + factor**2 * (1./mu**2 - 1.)))
                        for mu in (1., .8, .5, .3, .1)]
        fit = canopy.fit_coverage(observations)
        self.assertAlmostEqual(fit["factor"], factor, places=3)
        self.assertLess(fit["max_error"], .0001)


if __name__ == "__main__":
    unittest.main()
