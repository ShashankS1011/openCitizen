"""Public furniture must fit upstairs and down, including the approach to a seat."""
from __future__ import annotations

from types import SimpleNamespace as Row
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import gardens, pavilions, squares, views
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis


class PublicSquare(unittest.TestCase):
    def test_mesh_within_both_reservations(self):
        self.assertEqual(pavilions.MODELS.keys(), squares.SIZES.keys())
        for key, build in pavilions.MODELS.items():
            with self.subTest(kit=key):
                mesh = kit.studio()
                build(mesh)
                size = squares.SIZES[key]
                shape = size.place(key, Axis(0., 0., 0.))
                pts = np.concatenate(list(mesh.mesh.triangles().values())).reshape(-1, 3)
                self.assertTrue(np.isfinite(pts).all())
                self.assertLess(pts[:, 2].max(), size.height)
                self.assertLessEqual(pts[:, 2].min(), 0.)
                self.assertTrue(shape.canopy.covers(s.MultiPoint(pts[:, :2])))
                # Include straddling triangle edges at the clearance plane.
                xyz = pts.reshape(-1, 3, 3)
                a, b = pts, np.roll(xyz, 1, axis=1).reshape(-1, 3)
                cut = (a[:, 2] < 2.2) & (b[:, 2] >= 2.2)
                delta = b[cut] - a[cut]
                low = a[cut] + delta * ((2.2 - a[cut, 2])/delta[:, 2])[:, None]
                footprint = np.concatenate((a[a[:, 2] < 2.2], low))
                self.assertTrue(shape.base.covers(s.MultiPoint(footprint[:, :2])))
                self.assertFalse(shape.base.overlaps(shape.queue))
                self.assertTrue(mesh.lights)

    def test_keep_turning_radius_at_end_of_signed_seat_approach(self):
        empty, paved = s.Polygon(), s.box(-24., -24., 24., 24.)
        out = Row(seats=[('ub49_verge_seat', Axis(6., 6., 39.), empty)], courts=[],
                  shelters=[], planters=empty, spaces=empty, shade=empty, town=None)
        site = Row(keep_clear=empty, space=lambda h: paved)
        d = Row(site=site, heart=s.Point(0., 0.), original=[], span=(19., 19.), hub=paved)
        block = Row(street=Row(plane=paved), outside=out)
        job = Row(d=d, block=block, estate=paved, street=Row(links=[]),
                  high=empty, street_wall=empty, clear=empty)
        with patch.object(squares.pavements, 'vestibules', return_value=[]):
            ground, surface, sky = squares.allowances(job)
        _, route = next(gardens.promenades(out))
        for x, y, _ in route:
            self.assertGreater(s.Point(x, y).distance(ground), .99)
            self.assertTrue(surface.covers(s.Point(x, y)))
            self.assertTrue(sky.covers(s.Point(x, y)))

    def test_rounding_never_returns_a_broken_or_expanded_footprint(self):
        site = s.set_precision(s.box(-15., -15., 15., 15.), .001)
        walls = s.set_precision(s.union_all([s.box(0., -4., 1., 2.),
                                           s.box(1.46, 1.99, 2.48, 8.)]), .001)
        cut = squares.recessed(site, walls, .23)
        self.assertTrue(cut.is_valid and site.covers(cut))
        self.assertGreater(cut.distance(walls), .228)
        self.assertEqual(s.get_precision(cut), s.get_precision(site))

    def test_survey_keeps_clear_axis_and_rotates_away_from_tower(self):
        aim, offset = np.asarray((0., 0., 2.)), np.asarray((100., 20., 74.))
        shape = s.box(40., 2., 63., 17.)
        low = views.Skyline([shape], [0.], [17.])
        self.assertTrue(np.allclose(low.view(aim, offset), aim + offset))
        tower = views.Skyline([shape], [0.], [108.])
        self.assertFalse(tower.clear(aim + offset, aim))
        best = tower.view(aim, offset)
        self.assertTrue(tower.clear(best, aim))
        self.assertEqual(best[2], aim[2] + offset[2])
        self.assertTrue(np.allclose(tower.view(aim, offset), best))

    def test_no_candidate_with_a_blocked_target_can_put_the_lens_in_a_tower(self):
        # The centre and all four sample rays finish inside the podium.
        # Ranking only by visible endpoints gives every position zero.
        aim = np.asarray((0., 0., 3.))
        offset = np.asarray((50., 0., 80.))
        skyline = views.Skyline([s.box(-24.,-24.,24.,24.),s.box(30.,-6.,60.,8.)],
                                [0.,0.], [22.,180.])
        self.assertFalse(skyline.open_eye(aim+offset))
        self.assertTrue(skyline.open_eye(skyline.view(aim,offset)))
        dense = views.Skyline([s.box(-100.,-100.,100.,100.)],[0.],[160.])
        raised = dense.view(aim,offset)
        self.assertTrue(dense.open_eye(raised))
        self.assertGreater(raised[2],160.)
