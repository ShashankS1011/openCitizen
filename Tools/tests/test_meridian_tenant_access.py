"""The two wells are reached from the visible aisle, never across a counter."""

import unittest
import numpy as np

from Tools.sites.city_gen_v2.nightlane import verify
from Tools.sites.city_gen_v2.urban_blocks.verify.geometry import Triangles, body_hits
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import HEIGHT, RADIUS, SHOE
from Tools.unreal import import_meridian_tenants as tenants


class StaffWells(unittest.TestCase):
    def test_staff_aisles_in_both_hands(self):
        for name, side in (("tn50_dive", 1.0), ("tn50_chandler", -1.0)):
            for proxy in (False, True):
                with self.subTest(name=name, proxy=proxy):
                    scene = Triangles()
                    scene.index_faces(verify.faces(tenants.SOURCE, name, proxy))
                    route = np.array(
                        [
                            [-2.33, 1.21],
                            [-1.53, 1.28],
                            [-0.79, 1.28],
                            [-0.79, 4.46],
                            [-1.75, 4.46],
                            [-2.33, 4.46],
                        ]
                    )
                    path = np.column_stack(
                        (route[:, 0] * side, route[:, 1], np.full(len(route), 0.04 + SHOE))
                    )
                    hits = body_hits(scene, list(zip(path, path[1:])), RADIUS, HEIGHT, tolerance=0.0)
                    self.assertIsNone(next(hits, None))
                    through_bar = [(np.array([-2.33 * side, 2.93, 0.04 + SHOE]), path[-1])]
                    self.assertIsNotNone(next(body_hits(scene, through_bar, RADIUS, HEIGHT), None))
