"""A mapped crossing may be physically unreachable from one sidewalk."""

from collections import defaultdict
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import crossings as c, crossings_endcaps as endcaps
from Tools.sites.city_gen_v2.districts.crossings_graph import Graph, Pavements
from Tools.sites.city_gen_v2.street_surface import HalfRoad
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import scene, quad


class ProtectedWalk(unittest.TestCase):
    def test_marked_order_and_unpainted_return(self):
        road = s.LineString([(0.0, 0.0), (20.0, 0.0)])
        old = [(4.0, 0.0, 0.0), (12.0, 0.0, 0.0)]
        footway = s.box(-1.0, -1.0, 21.0, 1.0)
        traffic = SimpleNamespace(reserve=lambda _: s.box(7.0, -1.0, 10.0, 1.0))
        self.assertEqual(endcaps._clear(road, old, footway, traffic), (0.0, 0.0))
        self.assertIsNone(endcaps._clear(road, old[::-1], footway, traffic))
        self.assertIsNone(endcaps._clear(road, [], footway, traffic))
        self.assertIsNone(endcaps._clear(road, [(2.0, 2.0, 0.0)], footway, traffic))
        gap = footway.difference(s.box(8.0, -0.2, 9.0, 1.0))
        self.assertIsNone(endcaps._clear(road, old, gap, traffic))
        traffic.reserve = lambda _: s.box(7.0, 1.2, 10.0, 3.0)
        length, depth = endcaps._clear(road, old, gap, traffic)
        self.assertAlmostEqual(length, 1.0 - 2.0 * 0.0004, places=7)
        self.assertAlmostEqual(depth, 0.2, places=3)

    def test_existing_connected_two_crossing_route_first(self):
        g = Graph()
        start, mid, finish = (0.0, 0.0, 0.0), (12.0, 0.0, 0.0), (24.0, 0.0, 0.0)
        stations = [(6.0, 0.0, 0.0), (18.0, 0.0, 0.0)]
        g.gates = {(12, 0): start, (15, 2): finish}
        g.zebra.update(stations)
        for a, b in ((start, stations[0]), (stations[0], mid), (mid, stations[1]), (stations[1], finish)):
            g.join(a, b)
        (row,) = endcaps._alternatives(None, None, g, None, [], 12, 15)
        self.assertEqual(row[3:], (stations, None, None))
        g.gates[15, 2] = (24.0, 0.0, 3.0)
        self.assertFalse(list(endcaps._alternatives(None, None, g, None, [], 12, 15)))


class NewMark(unittest.TestCase):
    def setUp(self):
        a, b = (0.0, 0.0, 0.0), (30.0, 0.0, 0.0)
        self.plan = Pavements.__new__(Pavements)
        self.plan.strips = [
            (
                HalfRoad(
                    a,
                    b,
                    6.0,
                    2.6,
                    ((0.0, 6.0, 0.0), (0.0, 8.6, 0.0)),
                    ((30.0, 6.0, 0.0), (30.0, 8.6, 0.0)),
                ),
                [],
            ),
            (
                HalfRoad(
                    b,
                    a,
                    6.0,
                    2.6,
                    ((30.0, -6.0, 0.0), (30.0, -8.6, 0.0)),
                    ((0.0, -6.0, 0.0), (0.0, -8.6, 0.0)),
                ),
                [],
            ),
        ]
        self.start, self.end = (11, 0), (12, 0)
        self.plan.by_strip = defaultdict(list, {0: [(self.start, 0.25)], 1: [(self.end, 0.75)]})
        self.graph = self.plan.network(0.255)
        self.world = dict(
            chunks=[dict(streets=[dict(p0=a, p1=b, width_m=12.0, is_stair=False, is_bridge=False)])]
        )
        self.gates = {
            self.start: np.array([[7.5, 7.8, 0.0], [7.5, 9.2, 0.0]]),
            self.end: np.array([[7.5, -7.8, 0.0], [7.5, -9.2, 0.0]]),
        }
        self.lanes = {margin: c._Pavement(self.plan, margin) for margin in (0.0, *c.EDGES)}
        self.decks = SimpleNamespace(blocked=lambda _: False, raised=lambda *args: ())

    def route(self, missing=0.0, wall=False):
        bed = quad((-2.0, -12.0, 0.0), (32.0, -12.0, 0.0), (32.0, 0.012, 0.0), (-2.0, 0.012, 0.0))
        above = 0.012 + missing
        bed.extend(quad((-2.0, above, 0.0), (32.0, above, 0.0), (32.0, 12.0, 0.0), (-2.0, 12.0, 0.0)))
        if wall:
            bed.extend(quad((-2.0, 0.0, 0.0), (32.0, 0.0, 0.0), (32.0, 0.0, 2.0), (-2.0, 0.0, 2.0)))
        surface = scene(bed)
        district = SimpleNamespace(tree=s.STRtree([]), scene=lambda checks: surface)
        with patch.object(endcaps.survey, "load", return_value={"lanes": []}):
            return endcaps.repair(
                self.world,
                self.plan,
                self.graph,
                self.gates,
                s.STRtree([]),
                district,
                self.decks,
                self.lanes,
                [(32.0, False, self.start, self.end, [])],
                11,
                12,
            )

    def test_real_crossing_has_two_plates_and_exact_gate_walks(self):
        entry = self.route()
        self.assertIsNotNone(entry)
        self.assertEqual(entry["centre"], [7.5, 0.0, 0.0])
        self.assertEqual(len(entry["marking"]["plates"]), 2)
        self.assertAlmostEqual(s.LineString(entry["marking"]["edges"]).length, 12.0)
        path = np.array(entry["points"]).reshape(-1, 3)
        np.testing.assert_array_equal(path[:2], self.gates[self.start][::-1])
        np.testing.assert_array_equal(path[-2:], self.gates[self.end])
        self.assertEqual(entry["road_length_m"], 0.0)

    def test_reject_a_between_sample_gap_or_wall(self):
        self.assertIsNone(self.route(missing=0.008))
        self.assertIsNone(self.route(wall=True))
