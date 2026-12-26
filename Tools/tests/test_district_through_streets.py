"""Signed second routes over existing streets, including the failure cases."""

from __future__ import annotations

import unittest
from collections import defaultdict
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import shapely as s
from Tools.sites.city_gen_v2.districts import through_streets as through
from Tools.sites.city_gen_v2.street_surface import HalfRoad
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import (
    floor,
    quad,
    scene,
)

PAIR = ((11, 3), (16, 7))


def halves(x=0.0):
    for side in (-1, 1):
        arm = HalfRoad((x, side * 12.0, 0.0), (x, -side * 12.0, 0.0), 3.0, 4.0)
        arm.start = ((x + side * 3.0, side * 12.0, 0.0), (x + side * 7.0, side * 12.0, 0.0))
        arm.end = ((x + side * 3.0, -side * 12.0, 0.0), (x + side * 7.0, -side * 12.0, 0.0))
        yield arm, [0.5]


def jobs():
    return [
        dict(
            bid=block,
            walks=[[block, 15, x, 0.0, 0.006, x * 1.42, 0.0, 0.006]],
            labels=[f"entrance {gate}"],
        )
        for (block, gate), x in zip(PAIR, (-6.0, 6.0))
    ]


def fitted(batch, links, *, features=None, occupied=False, marks=True, pairs=(PAIR,)):
    # Use the shipping half-road network, shortest path, support tests and
    # player sweeps. Only context loading and the tiny scene are fixtures.
    plan = through.street.Pavements.__new__(through.street.Pavements)
    plan.strips = list(halves())
    if not marks:
        plan.strips[1] = (plan.strips[1][0], [])
    plan.by_strip = defaultdict(list, {i: [(k, 0.5)] for i, k in enumerate(PAIR)})
    mesh = scene(floor(-10, 10) if features is None else features)
    objects = SimpleNamespace(
        tree=s.STRtree([]),
        scene=lambda walks: mesh,
        assets=SimpleNamespace(city=lambda: {}, changed=lambda: ()),
    )
    people = SimpleNamespace(tree=s.STRtree([]), intersects=lambda line: occupied)
    with (
        patch.object(through, "read", return_value=dict(chunks=[{}])),
        patch.object(through.street, "Pavements", return_value=plan),
        patch.object(through.podia, "scene", return_value=objects),
        patch.object(through, "Occupancy", return_value=people),
    ):
        return through.connect({}, batch, links, corridors=pairs)


class ThroughStreets(unittest.TestCase):
    def test_appends_full_entrances_and_keeps_previous_links(self):
        batch = jobs()
        batch[0]["walks"].append([11, 18, 1.0, 0.0, 1.0, 2.0, 0.0, 1.0])
        batch[0]["labels"].append("crossing 11/3 to 15/2")
        before = deepcopy(batch)
        links = [dict(a=11, b=15, start=3, end=2, walk=1)]
        previous = deepcopy(links)
        (row,) = fitted(batch, links)
        self.assertEqual(links[:-1], previous)
        self.assertEqual(links[-1], row)
        self.assertEqual((row["walk"], row["start"], row["end"]), (2, 3, 7))
        self.assertEqual(row["road_length_m"], 0.0)
        self.assertEqual(row["centres"], [(0.0, 0.0, 0.0)])
        self.assertEqual(batch[0]["walks"][:-1], before[0]["walks"])
        self.assertEqual(batch[0]["labels"][-1], "crossing 11/3 to 16/7")
        self.assertEqual(batch[1], before[1])
        added = batch[0]["walks"][-1]
        self.assertEqual(added[:2], [11, 18])
        path = np.reshape(added[2:], (-1, 3))
        gates = through._gates(before)
        np.testing.assert_array_equal(path[:2], gates[PAIR[0]][::-1])
        np.testing.assert_array_equal(path[-2:], gates[PAIR[1]])
        self.assertAlmostEqual(s.LineString(path).distance(s.Point(0.0, 0.0)), 0.0, places=5)
        self.assertEqual(through.connect({}, batch, links, corridors=(PAIR, PAIR[::-1])), [])

    def test_missing_neighbour_is_outside_this_batch(self):
        self.assertEqual(through.connect({}, jobs()[:1], [], corridors=(PAIR,)), [])

    def test_cannot_cross_a_break_wall_or_busy_position(self):
        wall = quad((0.15, -3.0, 0.0), (0.15, 3.0, 0.0), (0.15, 3.0, 2.0), (0.15, -3.0, 2.0))
        options = [
            dict(features=floor(-10.0, 0.211) + floor(0.217, 10.0)),
            dict(features=floor(-10.0, 10.0) + wall),
            dict(occupied=True),
            dict(marks=False),
        ]
        for kwargs in options:
            with self.subTest(case=list(kwargs)):
                batch = jobs()
                links = []
                with self.assertRaisesRegex(ValueError, "through.street|through street"):
                    fitted(batch, links, **kwargs)
                self.assertEqual(batch, jobs())
                self.assertFalse(links)

    def test_failure_of_the_next_corridor_is_atomic(self):
        batch = jobs() + [dict(bid=17, walks=[], labels=[])]
        before = deepcopy(batch)
        links = []
        with self.assertRaisesRegex(ValueError, "entrances or marked route"):
            fitted(batch, links, pairs=(PAIR, ((11, 3), (17, 0))))
        self.assertEqual(batch, before)
        self.assertFalse(links)

    def test_a_diagonal_road_shortcut_between_real_paint_marks_is_not_a_walk(self):
        marks = [(0.0, 0.0, 0.0), (12.0, 0.0, 0.0)]
        bands = s.union_all([through._drops(arm, 0.5) for x in (0.0, 12.0) for arm, _ in halves(x)])
        room = bands.union(s.box(3.0, -12.0, 9.0, 12.0))
        # In a real job the second mark can also come after a turn. Both
        # must appear in route order and the intervening pavement is required.
        good = np.array([[0.0, 0.0], [3.2, 0.0], [5.0, 4.0], [8.7, 3.0], [9.0, 0.0], [12.0, 0.0]])
        self.assertTrue(through._admissible(good, room, marks))
        self.assertFalse(through._admissible(good[::-1], room, marks))
        bad = good.copy()
        bad[1] = [2.6, 2.4]
        self.assertFalse(through._admissible(bad, room, marks))
        self.assertFalse(through._admissible(good[:-1], room, marks))

    def test_ambiguous_gate_is_not_silently_reassigned(self):
        with self.assertRaisesRegex(ValueError, "Invalid street entrance"):
            through._gates(jobs() * 2)
