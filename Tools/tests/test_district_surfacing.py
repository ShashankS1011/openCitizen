"""Clipped public paving is still rendered when a block has no wings."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import surfacing
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


class GardenPaving(unittest.TestCase):
    def test_export_grade_with_touching_edges_and_no_wings(self):
        # A terrace can meet a second piece of public ground along its rim.
        # The resulting mixed collection used to abort export on lot 628.
        plane = s.box(0, 0, 16, 9)
        floor = s.box(1, 1, 7, 6)
        estate = s.MultiPolygon([floor, s.box(9, 9, 11, 10)])
        self.assertEqual(plane.intersection(estate).geom_type, "GeometryCollection")
        town = SimpleNamespace(stairs=[], fronts=[], seed_at=lambda *args: .4)
        block = SimpleNamespace(street=SimpleNamespace(plane=plane), town=town)
        ground = SimpleNamespace(block=block, estate=estate, street_wall=s.GeometryCollection(),
                                 high=s.GeometryCollection(), d=SimpleNamespace(hub=s.box(2, 2, 5, 5)))
        for width in (4., 14.):
            with self.subTest(width=width), TemporaryDirectory() as tmp:
                out = SimpleNamespace(ground=ground, town=town, network=s.box(1, 1, width, 12),
                                      planters=s.Polygon(), collectors=s.Polygon(), profile="park", margins=[])
                mesh = kit.studio()
                surfacing.grid(mesh, out)
                record = kit.export(mesh, "ub49_lot0_grade", Path(tmp))
                tri = read_triangles((Path(tmp) / "ub49_lot0_grade.glb").read_bytes())
                self.assertTrue(len(tri) and np.isfinite(tri).all())
                self.assertEqual(record["collision_triangles"], 0)
                visible = s.union_all(s.polygons(tri[:, :, :2]))
                self.assertLess(visible.symmetric_difference(floor).area, .001)
