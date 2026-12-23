"""Off-frontage skyway-independent street routing and real support regressions."""

from __future__ import annotations

from collections import defaultdict
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import crossings_missing as missing
from Tools.sites.city_gen_v2.districts.crossings_graph import Graph, Pavements, _lane
from Tools.sites.city_gen_v2.districts.crossings_kerbs import _bays
from Tools.sites.city_gen_v2.districts.crossings_turns import corners, follow
from Tools.sites.city_gen_v2.street_surface import HalfRoad
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import scene, quad, floor


class LongWalk(unittest.TestCase):
    def test_multiple_dropped_kerbs_are_traversed_in_order(self):
        g = Graph()
        line = [(float(x), 0.0, 0.0) for x in (0, 117, 127, 137, 202, 212, 222, 300)]
        g.gates = {(5, 7): line[0], (8, 3): line[-1]}
        for a, b in zip(line, line[1:]):
            g.join(a, b)
        g.zebra.update((line[2], line[5]))
        self.assertFalse(list(g.routes((5, 7), [(8, 3)], limit=400.0)))
        self.assertEqual(missing._links(g, 5, 8), [(300.0, (5, 7), (8, 3), line, [line[2], line[5]])])
        self.assertEqual(missing._links(g, 8, 5)[0][-1], [line[5], line[2]])
        self.assertNotIn(line[-1], missing._reach(g, line[0], True)[0])

    def test_no_plan_view_transfer_between_separate_decks(self):
        g = Graph()
        g.gates = {(1, 0): (0.0, 0.0, 0.0), (2, 1): (20.0, 0.0, 4.0)}
        g.zebra.add((5.0, 0.0, 0.0))
        g.join((0.0, 0.0, 0.0), (5.0, 0.0, 0.0))
        g.join((5.0, 0.0, 0.0), (10.0, 0.0, 0.0))
        g.join((10.0, 0.0, 4.0), (20.0, 0.0, 4.0))
        self.assertEqual(missing._links(g, 1, 2), [])

    def test_same_footway_does_not_invent_a_crossing(self):
        g = Graph()
        g.gates = {(1, 0): (0.0, 0.0, 0.0), (2, 1): (20.0, 0.0, 0.0)}
        g.join((0.0, 0.0, 0.0), (20.0, 0.0, 0.0))
        g.join((0.0, 0.0, 0.0), (10.0, 5.0, 0.0))
        g.zebra.add((10.0, 5.0, 0.0))
        self.assertEqual(missing._links(g, 1, 2), [])


class SurveyedZebra(unittest.TestCase):
    def setUp(self):
        a, b = (0.0, 0.0, 0.0), (30.0, 0.0, 0.0)
        left = HalfRoad(
            a, b, 6.0, 2.6, ((0.0, 6.0, 0.0), (0.0, 8.6, 0.0)), ((30.0, 6.0, 0.0), (30.0, 8.6, 0.0))
        )
        right = HalfRoad(
            b, a, 6.0, 2.6, ((30.0, -6.0, 0.0), (30.0, -8.6, 0.0)), ((0.0, -6.0, 0.0), (0.0, -8.6, 0.0))
        )
        self.first, self.last = (11, 0), (12, 0)
        self.plan = Pavements.__new__(Pavements)
        self.plan.strips = [(left, []), (right, [])]
        self.plan.by_strip = defaultdict(list, {0: [(self.first, 0.23)], 1: [(self.last, 0.29)]})
        self.graph = self.plan.network(0.255)
        self.road = dict(p0=a, p1=b, width_m=12.0, is_stair=False, is_bridge=False)
        self.world = dict(chunks=[dict(streets=[self.road])])
        self.decks = SimpleNamespace(blocked=lambda _: False)

    def candidates(self):
        with patch.object(missing.survey, "load", return_value={"lanes": []}):
            return list(
                missing._shortcuts(
                    self.world, self.plan, self.graph, self.decks, self.first, self.last, 100.0
                )
            )

    def test_direction_and_tactile_plates_match_the_actual_road(self):
        line, marks, details, band = self.candidates()[0]
        self.assertEqual(len(marks), 1)
        self.assertIn(marks[0], line)
        self.assertTrue(s.LineString(details["edges"]).covers(s.Point(marks[0])))
        self.assertAlmostEqual(s.LineString(details["edges"]).length, 12.0)
        self.assertTrue(band.covers(s.Point(marks[0])))
        for q in details["plates"]:
            self.assertTrue(s.Polygon(q).is_valid)
            self.assertGreater(s.Polygon(q).distance(s.LineString([(0, 0), (30, 0)])), 6.0)
        self.assertFalse(self.graph.zebra)
        self.assertTrue(all(not v for _, v in self.plan.strips))

    def test_existing_traffic_and_stairs_exclude_new_markings(self):
        self.road["is_stair"] = True
        self.assertFalse(self.candidates())
        self.road["is_stair"] = False
        with patch.object(missing.Traffic, "reserve", return_value=s.box(-3.0, -14.0, 33.0, 14.0)):
            self.assertFalse(self.candidates())

    def test_station_cuts_exclude_new_markings(self):
        self.decks.blocked = lambda _: True
        self.assertFalse(self.candidates())


class PhysicalRoute(unittest.TestCase):
    def route(self, faces):
        district = SimpleNamespace(scene=lambda _: scene(faces))
        gates = SimpleNamespace(
            a=np.array([[-2.0, 0.0, 0.0], [-2.5, 0.0, 0.0]]),
            b=np.array([[2.0, 0.0, 0.0], [2.5, 0.0, 0.0]]),
        )
        return missing._fit(district, gates, [(-1.0, 0.0, 0.22), (0.8, 0.0, -0.31)])

    def test_all_original_toes_and_approaches_are_fixed(self):
        points = self.route(floor(-3.0, 3.0))
        self.assertIsNotNone(points)
        np.testing.assert_equal(
            points[[0, 1, -2, -1]],
            [[-2.5, 0.0, 0.0], [-2.0, 0.0, 0.0], [2.0, 0.0, 0.0], [2.5, 0.0, 0.0]],
        )

    def test_narrow_unseen_slot_and_low_obstacle_still_fail(self):
        self.assertIsNone(self.route(floor(-3.0, 0.145) + floor(0.150, 3.0)))
        wall = quad((0.35, -1.0, 0.0), (0.35, 1.0, 0.0), (0.35, 1.0, 1.0), (0.35, -1.0, 1.0))
        self.assertIsNone(self.route(floor(-3.0, 3.0) + wall))

    def test_long_grade_split_uses_full_range_even_if_near_mean(self):
        shape = s.union_all([s.box(x - 1.0, -0.8, x + 1.0, 0.8) for x in (0.0, 50.0, 100.0)])
        visible = s.MultiLineString([[(x - 0.5, 0.0), (x + 0.5, 0.0)] for x in (0.0, 50.0, 100.0)])
        result = _bays(shape, visible, s.Polygon(), s.LineString([(0.0, 0.0, 0.0), (100.0, 0.0, 3.2)]))
        self.assertEqual(sorted(q[-1] for q in result), [0.0, 1.6, 3.2])
        self.assertAlmostEqual(sum(q[1].length for q in result), visible.length)


class FoldedApproach(unittest.TestCase):
    def test_grade_reverses_and_keeps_the_next_marked_kerb(self):
        arm = HalfRoad(
            (0.0, 0.0, 0.0),
            (3.0, 0.0, 0.65),
            2.0,
            3.8,
            ((0.0, 2.0, 0.0), (1.6, 5.8, 0.0)),
            ((3.0, 2.0, 0.65), (1.4, 5.8, 0.65)),
        )
        plan = SimpleNamespace(strips=[(arm, [])])
        low, high = [Graph.node(_lane(arm, t, 0.255)) for t in (0.0, 1.0)]
        mark = (4.5, 3.0, 0.79)
        road = [(-1.0, 3.0, 0.16), low, high, mark, (14.0, 3.0, 0.84)]
        (forward,) = corners(plan, road)
        (reverse,) = corners(plan, road[::-1])
        self.assertEqual(forward[0], reverse[0][::-1])
        self.assertEqual(forward[1], reverse[2])
        self.assertIn(mark, forward[0])
        self.assertIn(_lane(arm, 0.0, 0.04), forward[0])
        conf = follow(plan, road, [(-2.0, 3.0, 0.16), *road, (20.0, 3.0, 0.84)])
        self.assertIn(mark, conf)
        self.assertIn(_lane(arm, 1.0, 0.04), conf)
        projected = [(x, y, z + 4.0) for x, y, z in road]
        self.assertFalse(list(corners(plan, projected)))


class PaintedRoute(unittest.TestCase):
    def test_each_foot_stays_on_the_stripe_and_outside_approach_does_not_move(self):
        edges = [(1.0, 4.0, 2.0), (1.0, 24.0, 2.8)]
        prior = [
            (0.8, 1.0, 2.0),
            (2.33, 4.0, 2.0),
            (2.10, 10.0, 2.4),
            (2.35, 24.0, 2.8),
            (0.2, 26.0, 2.8),
        ]
        after = missing._aim(prior, edges)
        self.assertEqual((after[0], after[-1]), (prior[0], prior[-1]))
        for p, q in zip(prior[1:-1], after[1:-1]):
            self.assertLess(abs(q[0] - 1.0) + 0.34, 1.18)
            np.testing.assert_equal(p[1:], q[1:])
        np.testing.assert_allclose(missing._aim(prior[::-1], edges[::-1])[::-1], after)
