"""Constrain stair restoration to existing ground clear of moving traffic."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import approaches, walkways
from Tools.sites.city_gen_v2.districts.crossings_grade import floor_gaps
from Tools.sites.city_gen_v2.districts.crossings_repairs import _Trial
from Tools.sites.city_gen_v2.districts.crossings_traffic import Traffic
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, scene


def road(a, b, width=20.):
    return dict(p0=(*a, 0.), p1=(*b, 0.), width_m=width, is_stair=False)


def network(links, services=()):
    return Traffic(dict(chunks=[dict(streets=links)]), services)


def fixture():
    stair = dict(terrace=[0., 0., 0.], pavement=[3.9, 0., -1.73], width_m=2.25, block_id=13)
    plot = s.box(-5., -5., .42, 5.)
    faces = floor(-2., .42, .192, .192) + floor(.42, .61, .022, .022)
    for i in range(1, 10):
        z = -(i+.5)*.173+.026
        faces += floor(max(.61, i*.39), (i+1)*.39, z, z)
    model = scene(faces + floor(3.9, 5., -1.73, -1.73))
    model.who = lambda i: 'block[13]/ub49_lot13_base at (0,0,0)' if i < 2 else 'ground[0]/tile'
    traffic = network([road((-21., 12.), (12., 12.)), road((12., 12.), (20., 30.))])
    return stair, plot, model, traffic


class StairTurns(unittest.TestCase):
    def test_repair_covers_real_treads_without_extending_onto_the_sidewalk(self):
        stair, plot, model, traffic = fixture()
        proposal, _ = approaches.plate(stair, plot, [])
        region = s.Polygon(proposal)
        self.assertTrue(traffic.reserve(region).intersects(region))
        world = dict(chunks=[dict(terrace_access=[stair], alleys=[])])
        plans = [dict(bid=13, layers=dict(plot=s.geometry.mapping(plot)))]
        district = SimpleNamespace(scene=lambda _:model)
        points = [stair['terrace'], stair['pavement']]
        tape = dict(walk_paths=[dict(name='door', points=points, closed=False)])
        with patch.object(approaches.survey, 'LAYERS', ()), \
                patch.object(approaches.survey, 'load', return_value=tape):
            plates, bends = approaches.propose(district, world, plans, traffic, {})
        self.assertEqual(list(bends.values()), [()])
        (quad, label), = plates[13]
        self.assertEqual(label, 'door')
        np.testing.assert_allclose(quad[[1,2],0], 3.84)
        self.assertTrue(region.covers(s.Polygon(quad)))
        self.assertTrue(traffic.reserve(region).intersects(region))
        self.assertIsNone(walkways._drape(model, np.array(points), False))
        fitted = _Trial(district, quad).scene([])
        path = walkways._drape(fitted, np.array(points), False)
        self.assertIsNotNone(path)
        self.assertFalse(list(floor_gaps(fitted, path)))

    def test_no_deck_on_a_missing_tread_or_an_occupied_lane(self):
        stair, plot, model, traffic = fixture()
        proposal, _ = approaches.plate(stair, plot, [])
        # A triangle supplied by a different building cannot certify
        # the full footprint of the original stair, even at the same Z.
        original = model.who
        model.who = lambda i: 'building[0]/tile' if i == 9 else original(i)
        self.assertIsNone(approaches._restore(model, traffic, stair, proposal))
        model.who = original
        busy = network([road((-20., 1.), (20., 1.))])
        self.assertIsNone(approaches._restore(model, busy, stair, proposal))
        # Only the closing edge of this actual service loop passes the flight.
        lanes = [dict(samples=[[-8.,2.,0.,1.,0.], [3.,20.,0.,1.,0.], [18.,2.,0.,1.,0.]])]
        self.assertIsNone(approaches._restore(model, network([], lanes), stair, proposal))

    def test_vehicle_sweeping_through_an_oblique_turn(self):
        traffic = network([road((-35., 0.), (0., 0.), 12.), road((0., 0.), (-35., 50.), 12.)])
        near = s.Point(-16., 7.)
        self.assertTrue(all(line.distance(near) > 6.25 for line in traffic.axes.geometries))
        self.assertFalse(traffic.clear_stair(near))
        self.assertTrue(traffic.clear_stair(s.Point(8., -18.)))


if __name__ == '__main__':
    unittest.main()
