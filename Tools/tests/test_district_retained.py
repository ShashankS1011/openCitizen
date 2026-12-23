"""Measured terraces beside the original Meridian wall sections."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import retained
from Tools.sites.city_gen_v2.districts.casings import Shell
from Tools.sites.city_gen_v2.quarters.plan import Axis


class RetainedFloors(unittest.TestCase):
    def test_only_exposed_attached_supported_floors(self):
        section = s.box(0, 0, 2, 6)
        hole = s.box(5, 2, 6, 3)
        floor = s.box(0, 0, 10, 6).difference(hole)
        other = s.box(0, 0, 12, 6)
        trim = s.box(0, 0, 12, .6)
        island = s.box(12, 0, 18, 4)
        # Visible floor, buried slab, roof, unpaired face, trim, detached pad.
        levels = np.array([0., -.03, 4., .10, .13, .15])
        render = levels, np.array([floor, other, other, other, trim, island])
        heights = levels.copy()
        heights[3] += .01
        proxy = heights, np.array([s.box(0, 0, 8, 6), other, other, other, trim, island])
        measured = s.union_all(list(retained._supported(render, proxy, section, .03)))
        self.assertTrue(measured.equals(s.box(2, 0, 8, 6).difference(hole)))
        self.assertFalse(list(retained._supported(render, proxy, section, -3.97)))

    def test_retirement_unfitted_hosts_local_rotation_and_plot_clip(self):
        site = SimpleNamespace(axis=Axis(72., -52., 37.), z=12.,
                               plot=s.box(-1, 0, 10, 4))
        keep = s.box(0, 0, 1, 2)
        district = SimpleNamespace(site=site, parcel=SimpleNamespace(keep=keep, removed=(8,)))
        g = SimpleNamespace(d=district, block=SimpleNamespace(id=5, district=district))
        pose = (*site.axis.xy(2., 1.), 12.03, 127.)
        rows = [Shell(i, "room", pose) for i in (7, 8, 9, 10)]
        with (patch.object(retained.casings, "plots", return_value={5: rows}),
              patch.object(retained, "_hosts", return_value={7: "room", 8: "room", 9: "other"}),
              patch.object(retained, "_extension", return_value=s.box(0, 0, 4, 2)) as floor):
            result = retained.terraces(g)
            floor.assert_called_once_with("room", .03)
        self.assertTrue(result.equals(s.box(0, 1, 2, 4).difference(keep)))

    def test_installed_ground_triangles(self):
        # These are material-level survey checks in metres, independent of
        # placement, wall thickness and drawing simplification.
        examples = (("ms01_arcade", -.14, .22, 72.78),
                    ("cdi2_artdeco_residential_crescent_32m", .03, 0., 390.24),
                    ("ap01_markethall", .03, 0., 55.76))
        for key, offset, height, expected in examples:
            with self.subTest(key=key):
                meta = retained._catalogue()[key]
                path = retained.survey.ROOT / meta["path"]
                pair = (path, path.with_name(key + "_c.glb"))
                if not all(p.is_file() for p in pair):
                    self.skipTest("Requires matching generated Meridian GLBs")
                face = retained._extension(key, offset)
                self.assertTrue(face.is_valid)
                self.assertAlmostEqual(face.area, expected, delta=.01)
                self.assertLess(face.intersection(s.Polygon(meta["1.75"])).area, .001)
                for p in pair:
                    z, triangles = retained.existing.floors(p, retained.survey.digest(p))
                    plate = s.union_all(triangles[np.abs(z - height) < .002])
                    self.assertLess(face.difference(plate).area, .001)
