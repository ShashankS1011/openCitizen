"""Exercise visits using the same indexed routes that the game reads."""
from collections import Counter
from itertools import pairwise
from unittest import TestCase

from Tools.sites.city_gen_v2.districts import pedestrian, visits


class Visits(TestCase):
    def test_stall_and_door_meet_only_at_the_signed_split(self):
        layout = dict(walks=[
            [0, 15, 0, 0, 0, 20, 0, 0],
            [0, 14, 20, 0, 0, 20, 10, 0],
            [0, 14, 10, 0, 0, 10, -10, 0],
            [0, 14, 10, -10, 0, 10, 0, 0],
        ])
        index = dict(version=1, paths=[0, 1, 2, 3], doors=[1], market=[2],
                     gates=[0], retained=[], splits=[[0, 0, 3]])
        result = pedestrian.graph(layout, index)
        self.assertEqual([4], result['market'])
        self.assertEqual([2], result['doors'])
        self.assertEqual([[2, 1, 3, 4]], result['trips'])
        self.assertEqual([0], result['portals'])

    def test_no_vertical_shortcut_or_visit_across_an_unconnected_lane(self):
        p = [(0, 0, 0), (0, 0, 4), (12, 0, 4), (18, 0, 0), (1, 0, 0)]
        self.assertEqual([], visits.trips(p, [(0, 1), (1, 2), (3, 4)], [0], [2, 3]))

    def test_bounded_distances_and_no_closed_circuits(self):
        for length, expected in [(0, []), (11, []), (12, [[0, 1]]),
                                 (83, [[0, 1]]), (84, []), (1000, [])]:
            p = [(0, 0, 0), (length, 0, 0)]
            self.assertEqual(expected, visits.trips(p, [(0, 1)], [0, 1], set()))
        p = [(0, 0, 0), (18, 0, 0), (0, 1, 0)]
        self.assertEqual([], visits.trips(p, [(0, 1), (1, 2)], [0, 2], set()))

    def test_reproducible_bidirectional_itineraries_on_a_busy_market(self):
        p = [(x*6, y*6, 0) for x in range(8) for y in range(8)]
        edges = [(a, b) for a in range(64) for b in range(a+1, 64)
                 if b-a == 8 or (b-a == 1 and b % 8)]
        doors = list(range(0, 64, 2))
        market = set(range(1, 64, 4))
        result = visits.trips(p, edges, doors, market)
        self.assertEqual(result, visits.trips(p, edges[::-1], doors[::-1], market))
        degree = Counter()
        for path in result:
            self.assertLess(path[0], path[-1])
            self.assertEqual(len(path), len(set(path)))
            self.assertTrue(all(tuple(sorted(pair)) in edges for pair in pairwise(path)))
            degree.update((path[0], path[-1]))
        self.assertTrue(market <= degree.keys())
        self.assertLessEqual(max(degree.values()), 4)
