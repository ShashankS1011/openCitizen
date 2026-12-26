"""Alternate sides of a four-way crossing, measured with the real kerb and collision code."""

from collections import defaultdict
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import through_corners as corners
from Tools.sites.city_gen_v2.districts.crossings_graph import Pavements
from Tools.sites.city_gen_v2.street_surface import HalfRoad
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import quad, scene


def crossroads(*, open_north=True, open_south=True, cut=False, service=False):
    """Two gates on opposite sides of the north street, four paired zebra marks."""
    plan = Pavements.__new__(Pavements)
    plan.strips = []
    plan.by_strip = defaultdict(list)
    for turn in range(4):

        def xy(x, y):
            for _ in range(turn):
                x, y = -y, x
            return x, y, 0.0

        for outbound in (True, False):
            left = -1 if outbound else 1
            a, b = xy(0.0, 0.0), xy(0.0, 26.0)
            arm = HalfRoad(a, b, 3.0, 4.0) if outbound else HalfRoad(b, a, 3.0, 4.0)
            near = xy(3.0 * left, 3.0), xy(7.0 * left, 7.0)
            far = xy(3.0 * left, 26.0), xy(7.0 * left, 26.0)
            arm.start, arm.end = (near, far) if outbound else (far, near)
            t = (11.0 - 3.0) / 23.0
            point = t if outbound else 1.0 - t
            plan.strips.append((arm, [point]))
    gates = {
        (11, 0): np.array([[-6.0, 18.0, 0.006], [-8.2, 18.0, 0.006]]),
        (13, 1): np.array([[6.0, 18.0, 0.006], [8.2, 18.0, 0.006]]),
    }
    for i, k in enumerate(gates):
        t = (18.0 - 3.0) / 23.0
        plan.by_strip[i].append((k, t if i == 0 else 1.0 - t))
    faces = quad((-30.0, -30.0, 0.0), (30.0, -30.0, 0.0), (30.0, 30.0, 0.0), (-30.0, 30.0, 0.0))
    for y, free in ((11.0, open_north), (-11.0, open_south)):
        if not free:
            faces += quad(
                (0.0, y - 2.0, 0.0), (0.0, y + 2.0, 0.0), (0.0, y + 2.0, 2.0), (0.0, y - 2.0, 2.0)
            )
    region = scene(faces)
    data = SimpleNamespace(tree=s.STRtree([]), scene=lambda walks: region)
    people = SimpleNamespace(tree=s.STRtree([]), intersects=lambda path: False)
    station = [dict(ring=[[-1.0, -12.0], [1.0, -12.0], [1.0, -10.0], [-1.0, -10.0]])] if cut else []
    services = (
        [dict(samples=[[-3.0, -11.0, 0.0, 1.0, 0.0], [3.0, -11.0, 0.0, 1.0, 0.0]])] if service else []
    )
    layout = dict(chunks=[dict(station_cuts=station)])
    return corners.Corners(layout, plan, gates, data, people, services), plan.network(0.255)


class CrossingCorner(unittest.TestCase):
    def test_choose_clear_shorter_crossing(self):
        checks, graph = crossroads()
        leg = checks.detour(graph, 11, 13)
        self.assertEqual(leg["centres"], [(0.0, 11.0, 0.0)])
        self.assertEqual((leg["start"], leg["end"]), (0, 1))
        self.assertIsNone(checks.detour(graph, 11, 88))

    def test_real_alternate_keeps_both_approaches_and_all_three_marked_centres(self):
        checks, graph = crossroads(open_north=False)
        leg = checks.detour(graph, 11, 13)
        self.assertEqual(leg["centres"], [(-11.0, 0.0, 0.0), (0.0, -11.0, 0.0), (11.0, 0.0, 0.0)])
        self.assertEqual(leg["road_length_m"], 0.0)
        shape = np.array(leg["points"]).reshape(-1, 3)
        np.testing.assert_array_equal(shape[:2], checks.gates[11, 0][::-1])
        np.testing.assert_array_equal(shape[-2:], checks.gates[13, 1])
        self.assertGreater(leg["length_m"], 60.0)
        for x, y, _ in leg["centres"]:
            self.assertLess(s.LineString(shape).distance(s.Point(x, y)), 0.025)

    def test_long_way_cannot_cross_a_wall_station_or_service_lane(self):
        for mode in [dict(open_south=False), dict(cut=True), dict(service=True)]:
            with self.subTest(mode=mode):
                checks, graph = crossroads(open_north=False, **mode)
                self.assertIsNone(checks.detour(graph, 11, 13))

    def test_asset_error_cannot_be_reclassified_as_a_candidate_rejection(self):
        checks, graph = crossroads()
        with patch.object(corners.through, "_fit", side_effect=ValueError("stale collision")):
            with self.assertRaisesRegex(ValueError, "stale collision"):
                checks.detour(graph, 11, 13)
