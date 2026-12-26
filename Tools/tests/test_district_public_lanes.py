"""Regression tests for projected sidewalk links and street-turn safety."""

from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.qa import meridian_annexes, meridian_arcades
from Tools.sites.city_gen_v2.districts import crossings_graph as roads, public_lanes as lanes
from Tools.sites.city_gen_v2.districts.legacy_links import verify
from Tools.sites.city_gen_v2.districts.public_lanes import display, signals
from Tools.sites.city_gen_v2.districts.public_lanes.courses import Course


class PublicLanes(TestCase):
    def setUp(self):
        self.a = (0., 0., 0.)
        self.b = (10., 0., 0.)
        self.line = np.array([self.a, (4., 0., 0.), self.b])
        self.legs = [(Course(self.a, self.b, ()), self.line)]
        self.layout = dict(walks=[[81, 15, *self.a, 0., 2., 0.], [47, 15, *self.b, 10., 2., 0.]],
                           counters=[], activity={'version': 1, 'places': []})
        self.traffic = dict(version=1, paths=[0, 1], gates=[0, 1], live_portals=[0, 1],
                            retained=[], doors=[], market=[], stops=[], upper=[], splits=[])
        self.layout['walkways'] = dict(verify.graph(self.layout, self.traffic), approaches=['old'])
        self.contacts = {p: (i, r, k) for i, (r, k, p) in enumerate(lanes.plan.knots(self.layout))}

    def commit(self):
        return lanes._append(self.layout, self.traffic, self.legs, self.contacts, dict(before=2))

    def test_exact_append_only_connection(self):
        previous = deepcopy(self.layout)
        report = self.commit()
        self.assertEqual(report['summary']['after'], 1)
        self.assertEqual(self.layout['walks'][:2], previous['walks'])
        self.assertEqual(self.layout['walks'][2], [47, 14, *self.line[::-1].ravel()])
        self.assertEqual(self.traffic['paths'], [0, 1, 2])
        self.assertEqual(self.layout['walkways']['edges'], [0, 1, 0, 4, 2, 3, 2, 4])
        self.assertEqual(self.layout['walkways']['points'][-1], [2, 1])
        for key in ('portals', 'trips', 'approaches'):
            self.assertEqual(self.layout['walkways'][key], previous['walkways'][key])
        self.assertEqual(self.layout['activity'], previous['activity'])

    def test_no_nearby_weld_or_unsupported_grade(self):
        original = deepcopy(self.layout)
        self.line[0, 1] = .00001
        with self.assertRaises(ValueError):
            self.commit()
        self.line[0, 1] = 0.
        self.line[1, 2] = 7.
        with self.assertRaises(ValueError):
            self.commit()
        self.assertEqual(self.layout, original)
        self.assertEqual(self.traffic['paths'], [0, 1])

    def test_signed_browseable_promenade(self):
        report = self.commit()
        extra = meridian_arcades.Arcades(2)
        meridian_annexes.footways(extra, self.layout, report)
        self.assertEqual(extra.promenades, {2: (47, 81)})
        self.assertFalse(extra.links)
        changed = deepcopy(report)
        changed['links'][0]['end'] = [0, 1]
        with self.assertRaises(ValueError):
            meridian_annexes.footways(meridian_arcades.Arcades(2), self.layout, changed)
        self.layout['walks'][-1][5] += .00001
        with self.assertRaises(ValueError):
            meridian_annexes.footways(meridian_arcades.Arcades(2), self.layout, report)

    def test_only_declared_crossings(self):
        graph = roads.Graph()
        mark = (5., 0., 0.)
        graph.join(self.a, mark)
        graph.join(mark, self.b)
        graph.zebra.add(mark)
        with self.assertRaises(ValueError):
            lanes.plan._leg(graph, self.a, self.b)
        self.assertEqual(lanes.plan._leg(graph, self.a, mark), [self.a, mark])
        side = (6., 6., 0.)
        graph.join(self.a, side)
        graph.join(self.b, side)
        self.assertEqual(lanes.plan._leg(graph, self.a, self.b), [self.a, side, self.b])

    def test_only_live_signalled_walks(self):
        gate, = signals.stripes([(387.75, 880., 11.42)])
        points = np.array([(387.75, 869.15, 11.4), gate[0], (387.75, 890.85, 11.6)])
        active = s.STRtree([s.LineString([(379., 875.), (396., 875.)])])
        street = SimpleNamespace(active=active, swept={0: s.box(378., 873., 397., 877.)})
        service = dict(axis=0, gates=[dict(signal=0)])
        self.assertTrue(signals.clear(street, [service], points, [gate]))
        self.assertTrue(signals.clear(street, [service], points[::-1], [gate]))
        self.assertFalse(signals.clear(street, [service], points, []))
        self.assertFalse(signals.clear(street, [dict(service, gates=[])], points, [gate]))
        self.assertFalse(signals.clear(street, [dict(service, axis=1)], points, [gate]))
        # Same signal index, but a bend now carries the bumper outside the stripe.
        street.swept[0] = street.swept[0].union(s.box(387., 868., 389., 869.9))
        self.assertFalse(signals.clear(street, [service], points, [gate]))
        points[2, 1] = 890.16
        self.assertFalse(signals.queues(points, gate))

    def test_easements_are_valid_and_pin_the_intended_ends(self):
        regions = list(lanes.reserve())
        self.assertEqual(len(regions), len(lanes.COURSES))
        for r, course in zip(regions, lanes.COURSES, strict=True):
            self.assertTrue(r.is_valid)
            for p in [course.origin, *course.marks, course.destination]:
                self.assertTrue(r.covers(s.Point(p[:2]).buffer(.34)))

    def test_display_only_wall_and_floor_gap_must_fail(self):
        ground = np.array([[[-1., -2., 0.], [12., -2., 0.], [12., 2., 0.]],
                           [[12., 2., 0.], [-1., 2., 0.], [-1., -2., 0.]]])
        wall = np.array([[[2., -1., .8], [2., 1., .8], [2., 0., 1.5]]])
        art = SimpleNamespace(proxy=lambda _: ground, changed=lambda: [])
        stock = SimpleNamespace(assets=art)
        meshes = [(SimpleNamespace(stem='deck'), np.zeros(3), None, np.arange(2))]
        with patch.object(display, 'Stock', return_value=stock), patch.object(display, '_meshes', return_value=meshes):
            self.assertEqual(display.verify({}, (), [self.line])['segments'], 2)
            art.proxy = lambda _: np.vstack((ground, wall))
            with self.assertRaisesRegex(ValueError, 'Blocked by display'):
                display.verify({}, (), [self.line])
            art.proxy = lambda _: ground[:1]
            with self.assertRaisesRegex(ValueError, 'Missing visible'):
                display.verify({}, (), [self.line])
