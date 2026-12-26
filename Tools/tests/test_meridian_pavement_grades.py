"""Double-back curb geometry and pavement routing across measured grades."""

import json
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import crossings_levels as levels
from Tools.sites.city_gen_v2.districts.crossings_grade import floor_gaps, seat
from Tools.sites.city_gen_v2.quarters import survey
from Tools.sites.city_gen_v2.street_surface import REFITTED_STREETS, StreetNetwork
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, scene


class CornerTests(unittest.TestCase):
    def test_unchanged_curbs_and_shared_back_edges_across_tile_seams(self):
        blocks = json.loads(survey.GEOMETRY.read_bytes())["chunks"]
        raw = StreetNetwork(blocks)
        fitted = StreetNetwork(blocks, district_bridges=True)
        ends = [edge.end for edge in fitted.edges.values()]
        moved = 0
        for a, b in REFITTED_STREETS:
            for key in ((a, b), (b, a)):
                old, arm = raw.edges[key], fitted.edges[key]
                self.assertEqual(arm.start[0], old.start[0])
                self.assertEqual(arm.end[0], old.end[0])
                for corner, original in zip((arm.start, arm.end), (old.start, old.end)):
                    self.assertEqual(corner[1][2], original[1][2])
                length = arm.chainage(arm.end[0]) - arm.chainage(arm.start[0])
                if arm.chainage(old.end[1]) >= arm.chainage(old.start[1]):
                    continue
                self.assertGreaterEqual(length, 0.75)
                moved += 1
                self.assertAlmostEqual(
                    arm.chainage(arm.end[1]) - arm.chainage(arm.start[1]), 0.66 * length
                )
                self.assertIn(arm.start, ends)
                self.assertIs(arm.start, ends[ends.index(arm.start)])
        self.assertEqual(moved, 7)

    def test_short_kerb_beside_a_fixed_door_does_not_exceed_grade(self):
        road = scene(floor(-2, -0.043) + floor(-0.043, 2, 0.172, 0.172))
        pts = np.array(
            [
                (-1.0, 0.0, 0.0),
                (-0.6, 0.0, 0.0),
                (-0.164, 0.0, 0.112),
                (-0.082, 0.0, 0.11788),
                (0.0, 0.0, 0.172),
                (0.75, 0.0, 0.172),
            ]
        )
        for p in (pts, pts[::-1]):
            first, last = p[1::-1], p[-2:]
            self.assertTrue(list(floor_gaps(road, p)))
            q = seat(road, p, first, last)
            self.assertFalse(list(floor_gaps(road, q)))
            self.assertTrue(
                (abs(np.diff(q[:, 2])) <= 0.74 * abs(np.diff(q[:, 0])) + 0.00001).all()
            )
            np.testing.assert_array_equal(q[1::-1], first)
            np.testing.assert_array_equal(q[-2:], last)
            np.testing.assert_array_equal(seat(road, q, first, last), q)

    def test_new_paving_alongside_an_older_riser(self):
        """A sole on a new deck can still clip an old corner to one side."""
        from Tools.sites.city_gen_v2.districts import crossings_kerbs as kerbs
        from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
        from Tools.sites.city_gen_v2.urban_blocks.verify.replay import measure
        from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import quad

        obstacle = quad(
            (-0.089, 0.12, 0.256),
            (0.073, 0.12, 0.256),
            (0.073, 0.699, 0.256),
            (-0.089, 0.699, 0.256),
        )
        base = scene(floor(-2.0, 2.0) + obstacle)
        deck = scene(floor(-2.0, 2.0, 0.163, 0.163))
        combined = kerbs._Joined(base, deck)
        line = np.array([[-1.0, 0.0, 0.17], [1.0, 0.0, 0.17]])
        self.assertTrue(measure(combined, [Walk(0, 18, line, None)])["failures"])
        for path in (line, line[::-1]):
            fitted = kerbs._adjust(deck, path, base)
            np.testing.assert_array_equal(fitted[[0, -1]], path)
            np.testing.assert_array_equal(fitted[:, 1], 0.0)
            self.assertFalse(list(floor_gaps(combined, fitted)))
            self.assertLess(fitted[:, 2].max(), 0.20)
            self.assertGreater(fitted[:, 2].max(), 0.17)
            self.assertFalse(measure(combined, [Walk(0, 18, fitted, None)])["failures"])

    def test_surface_search_rejects_lower_level_and_disconnected_platforms(self):
        tiles = scene(floor(-5, -0.70) + floor(0.70, 5) + floor(-5, 5, -2.0, -2.0))
        ramp = scene(floor(-5, 5, -0.15, 0.15) + floor(-5, 5, -2.0, -2.0))
        area = s.box(-4.2, -1.8, 4.2, 1.8)
        planter = s.box(-2.36, -0.66, -1.58, 0.41)
        route = SimpleNamespace(
            line=s.LineString([(-4.0, 0.0, -0.12), (4.0, 0.0, 0.12)]),
            first=(-3.75, 0.0),
            last=(3.75, 0.0),
            a=np.array([[-4.0, 0.0, -0.12]]),
            b=np.array([[4.0, 0.0, 0.12]]),
            near=area,
            hard=planter,
        )
        paving = SimpleNamespace(available=lambda near, hard: area)

        def options(surface):
            data = levels.Survey.sample(surface, route, paving)
            return list(
                data.trace(
                    route, area.difference(planter.buffer(0.05)), (0.0, 0.0, 0.0)
                )
            )

        self.assertEqual(options(tiles), [])
        paths = options(ramp)
        self.assertTrue(paths)
        for points in paths:
            self.assertFalse(s.LineString(points).intersects(planter))
            self.assertLess(np.max(np.abs(points[:, 2])), 0.2)
            np.testing.assert_array_equal(
                points[[0, -1], :2], [route.first, route.last]
            )


if __name__ == "__main__":
    unittest.main()
