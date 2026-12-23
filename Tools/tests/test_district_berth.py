"""Keep district collision probes in the same layout as Meridian's loaded kits."""
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts import berth
from Tools.sites.city_gen_v2.districts._walk_scene import District
from Tools.sites.city_gen_v2.galleries import exchange
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import body_hits
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import HEIGHT, RADIUS, SHOE, contact


class CrownQuay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.city = survey.load()
        cls.active, cls.alternatives = survey.instances(cls.city)

    def test_rail_transfer_rounds_the_berth_outside_the_landing_square(self):
        _, guides = berth._guides(self.city, [-112.735,340.243,4.117])
        main = np.round(guides,5)
        main[1,2] += .006
        path = berth._rail(self.city,guides[1],main)
        np.testing.assert_array_equal(path[0], [191.729,246.342,6.36])
        np.testing.assert_array_equal(path[-1], main[1])
        local = path-np.asarray(self.city['pads'][0]['centre'])
        u = np.asarray(self.city['pads'][0]['nose'])
        v = [u[1],-u[0],0.]
        xy = local @ np.column_stack((u,v))
        samples = np.linspace(xy[:-1],xy[1:],101)
        gap = np.linalg.norm(np.maximum(0.,abs(samples)-32.),axis=-1)
        self.assertGreater(np.min(gap),1.9)
        with self.assertRaisesRegex(ValueError,'Missing west dock'):
            berth._rail(self.city,guides[1],main[2:])
        pad = dict(self.city['pads'][0],size_m=[67.,67.])
        with self.assertRaisesRegex(ValueError,'landing pad'):
            berth._rail(dict(self.city,pads=[pad]),guides[1],main)
        with self.assertRaisesRegex(ValueError,'rail transfer'):
            berth._rail(dict(self.city,high_line=dict(transfers=[])),guides[1],main)

    def test_galleries_refits_match_the_runtime_without_mutating_the_base(self):
        for anchor in survey.load('galleries')['survey']:
            i = anchor['host']
            base = self.city['instances'][i]
            self.assertEqual(base[2:], anchor['before'])
            if anchor['after']:
                self.assertEqual(self.active[i][1][2:], anchor['after'])
                self.assertIn((anchor['part'], base), self.alternatives)
        crowns = [tuple(row[2:6]) for key, row in self.active if key == exchange.CROWN]
        self.assertNotIn(exchange.CROWN_FROM, crowns)
        self.assertEqual(crowns.count(exchange.WEST_BED), 1)

    def test_walk_passes_the_real_pergola_bench_in_both_layouts(self):
        key, after = self.active[13320]
        before = self.city['instances'][13320]
        _, guide = berth._guides(self.city, [-112.735, 340.243, 4.117])
        # Check just the fixture against the horizontal paved apron. The
        # district publisher separately drapes and sweeps the entire walk.
        points = guide.copy()
        points[:, 2] = exchange.SOUTH[2] + .006
        for pose in (before, after):
            with self.subTest(pose=pose):
                district = District((), [(key, pose, 'shelter')], set(), (), False)
                scene = district.scene([Walk(0, 18, points, None)])
                if pose == after:
                    # Positive control for the shipped complex collision.
                    gap, = contact(scene, np.array([[-58.8, 272.3, 3.866]]))
                    self.assertAlmostEqual(gap, .384, places=3)
                feet = points + [0., 0., SHOE]
                sweeps = list(zip(feet, feet[1:]))
                self.assertIsNone(next(body_hits(scene, sweeps, RADIUS, HEIGHT, tolerance=0.), None))


if __name__ == '__main__':
    unittest.main()
