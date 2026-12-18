"""The route presentation and vegetation clearance must describe the same bends."""

import json
import unittest

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from Tools.sites.karris_caravans import (INPUT, LAYOUT, TEX, WIDTH, lane_segments, layout,
                                         strokes, track_bed)


class CaravanTracks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = layout(json.loads(INPUT.read_text()))
        cls.road = json.loads(LAYOUT.read_text())
        cls.tex = np.array(Image.open(TEX.with_name("Wayfield_bed.png")))

    def sample(self, xy):
        uv = (xy[:, ::-1] / WIDTH + .5).T * len(self.tex) - .5
        linear = self.tex.astype(float)/255.
        c = np.stack([map_coordinates(channel, uv, order=1)
                      for channel in linear.transpose(2, 0, 1)], axis=-1)
        return np.linalg.norm(c[:, :2]*2-1, axis=1)**2, c[:, 2]*2., (c[:, 3]-.5)*18.

    def test_routes_follow_original_gate_brush(self):
        lanes = lane_segments(self.routes)
        self.assertEqual(self.road["routes"], 16)
        self.assertEqual(lanes, self.road["lanes"])
        self.assertTrue(0 < len(lanes) < 6000)
        data = np.array(lanes)
        lengths = np.linalg.norm(data[:, :2] - data[:, 2:4], axis=1)
        self.assertGreater(lengths.min(), .1)
        self.assertLess(lengths.max(), 16.)
        self.assertLess(np.abs(data[:, :4]).max(), 1750.)
        self.assertGreater(data[:, -1].min(), 0.)
        self.assertLessEqual(data[:, -1].max(), 12.)

    def test_bake(self):
        self.assertEqual(self.tex.shape, (1024, 1024, 4))
        self.assertTrue(np.array_equal(track_bed(self.routes), self.tex))

    def test_signed_distance_resolves_both_wheels(self):
        for wheel in [-1, 0, 1]:
            xy, lateral = [], []
            for _, idx, a, b, r, _ in strokes(self.routes):
                heading = (b-a)/np.linalg.norm(b-a)
                offset = wheel*(min(r*.53, 1.54)+.25*np.sin(.019*idx))
                xy.append((a+b)*.5+offset*np.array([-heading[1], heading[0]]))
                lateral.append(offset)
            weight, gauge, dist = self.sample(np.stack(xy))
            ok = weight > .92
            # Damping near junctions avoids invented marks between roads.
            self.assertGreater(np.mean(ok), .94)
            self.assertLess(np.max(np.abs(dist[ok]-np.asarray(lateral)[ok])), .05)
            self.assertLess(np.max(np.abs(dist[ok]-wheel*gauge[ok])), .05)

    def test_junctions(self):
        # Intersect a through route with a genuine side road.
        strength, _, _ = self.sample(np.array([[642., 247.], [227., -545.],
                                              [-180., -460.], [551.8, 55.8]]))
        self.assertTrue(np.all(strength[:3] < .7))
        self.assertGreater(strength[3], .96)


if __name__ == "__main__":
    unittest.main()
