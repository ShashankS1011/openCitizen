"""Physical controls for the skew northern street approaches."""
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import crossings_missing, north_walk
from Tools.sites.city_gen_v2.districts.crossings_grade import floor_gaps
from Tools.sites.city_gen_v2.districts.crossings_graph import Graph
from Tools.sites.city_gen_v2.districts.crossings_repairs import _Trial
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, quad, scene


class Bypass(unittest.TestCase):
    def test_more_zebras_do_not_change_the_original_chain(self):
        g = Graph()
        start, end = (0., 0., 0.), (10., 0., 0.)
        g.gates = {(7, 1): start, (9, 2): end}
        short = (5., 0., 0.)
        bypass = [(2., 5., 0.), (5., 5., 0.), (8., 5., 0.)]
        for stations in [[short], bypass]:
            g.zebra.update(stations)
            for a, b in zip([start, *stations], [*stations, end]):
                g.join(a, b)
        self.assertEqual(crossings_missing._links(g, 7, 9)[0][-1], [short])
        self.assertEqual(len(north_walk._chains(g, 7, 9)), 1)
        self.assertEqual(north_walk._chains(g, 7, 9)[0][-1], tuple(bypass))
        self.assertEqual(north_walk._chains(g, 9, 7)[0][-1], tuple(reversed(bypass)))
        self.assertEqual(north_walk._chains(g, 7, 9, limit=12.), [])
        self.assertEqual(crossings_missing._links(g, 7, 9)[0][-1], [short])
        g.gates[(9, 2)] = (10., 0., 4.)
        self.assertFalse(north_walk._chains(g, 7, 9))


class Refuge(unittest.TestCase):
    def setUp(self):
        self.ring = [(-5., 0.), (5., 0.), (0., 8.)]
        self.marks = ((0., -5., 0.), (-4., 2., .5))
        self.top = quad((-5., -.19, .522), (5., -.19, .522),
                        (5., .19, .522), (-5., .19, .522))
        self.island = [[(x, y, .5) for x, y in self.ring]]
        self.road = floor(-8., 8., -.16, .16)
        self.reserve = s.box(-8., -5., 8., -2.1)
        self.hard = s.Polygon()

    def ramps(self):
        base = scene(self.road + self.island + self.top)
        self.district = SimpleNamespace(scene=lambda _: base)
        traffic = SimpleNamespace(reserve=lambda _: self.reserve)
        decks = SimpleNamespace(blocked=lambda _: False)
        return list(north_walk._ramp(self.district, self.ring, .5, self.marks,
                                     traffic, self.hard, decks))

    def test_real_camber_and_cap_are_both_supported(self):
        (ramp, points), = self.ramps()
        self.assertGreater(s.Polygon(ramp).distance(self.reserve), .12)
        self.assertAlmostEqual(ramp[2, 2]-ramp[1, 2], .0324)
        np.testing.assert_allclose(ramp[[0, 3], 2], .542)
        route = SimpleNamespace(
            a=np.array([[0., -1.98, 0.], [0., -2., 0.]]),
            b=np.array([[0., 1.1, .5], [0., 1.5, .5]]))
        self.assertIsNone(crossings_missing._fit(self.district, route, points[1:-1]))
        raised = _Trial(self.district, ramp)
        path = crossings_missing._fit(raised, route, points[1:-1])
        self.assertIsNotNone(path)
        np.testing.assert_equal(path[:2], route.a[::-1])
        np.testing.assert_equal(path[-2:], route.b)
        self.assertFalse(list(floor_gaps(raised.scene([]), path)))

    def test_missing_real_bearing_at_either_end_fails(self):
        self.assertTrue(self.ramps())
        lip, self.top = self.top, []
        self.assertFalse(self.ramps())
        self.top, self.road = lip, []
        self.assertFalse(self.ramps())

    def test_traffic_displaces_then_excludes_the_ramp(self):
        self.reserve = s.box(.2, -4., 6., -.2)
        (ramp, _), = self.ramps()
        self.assertGreaterEqual(s.Polygon(ramp).distance(self.reserve), .12)
        self.assertLess(ramp[2, 0], .1)
        self.reserve = s.box(-6., -4., 6., -.2)
        self.assertFalse(self.ramps())
        self.reserve, self.hard = s.Polygon(), self.reserve
        self.assertFalse(self.ramps())


if __name__ == '__main__':
    unittest.main()
