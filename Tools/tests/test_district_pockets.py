"""An optional recess must stay on its own level and join a measured street."""

from types import SimpleNamespace as Row
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import journeys, pockets, walkways
from Tools.sites.city_gen_v2.districts.promenade import Lane
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis


def bay():
    route = Lane('gate2','square',((-13.,-6.),(-13.,6.)),3.8,'avenue')
    floor = s.box(-22.,-9.,22.,9.).difference(s.box(-3.,-9.,6.,2.))
    seat = s.box(11.,-1.,16.,2.)
    return route,floor,seat


class ReadingSeat(unittest.TestCase):
    def test_visible_and_solid_geometry_stay_within_the_bearing_slab(self):
        road = Lane('gate','square',((-6.,-3.),(6.,-3.)),3.8,'avenue')
        for seed in (0,1,5,611951,850768):
            with self.subTest(seed=seed):
                mesh = kit.studio()
                berth = pockets._perch(s.box(-10.,-10.,10.,10.),Axis(0.,0.,0.),
                                       road,((0.,-.85),(0.,-3.)),seed)
                pockets.build(mesh,berth)
                groups = mesh.mesh.triangles()
                solid = np.concatenate([p for (_,hit),p in groups.items() if hit])
                art = np.concatenate([p for (slot,_),p in groups.items() if slot>=0])
                for faces,zone in ((solid,berth.base),(art,berth.base.union(berth.apron))):
                    pts = faces.reshape(-1,3)
                    self.assertTrue(np.isfinite(pts).all())
                    self.assertTrue(zone.buffer(.001).covers(s.MultiPoint(pts[:,:2])))
                    self.assertLess(pts[:,2].min(),0.)
                    self.assertLess(pts[:,2].max(),2.8)
                self.assertTrue(mesh.lights)
                self.assertLess(len(solid),400)

    def test_route_around_an_occupied_court_joins_the_through_street(self):
        street,floor,spot = bay()
        empty = s.Polygon()
        choices = list(pockets._ends(floor,floor.buffer(-.598),spot,[street],empty,empty,23))
        self.assertTrue(choices)
        _,p = choices[0]
        self.assertTrue(spot.covers(p.base))
        self.assertTrue(floor.covers(p.lane.pavement))
        self.assertGreater(len(p.lane.path),2)
        self.assertTrue(p.lane.pavement.disjoint(p.base))
        blocked = floor.difference(s.box(-1.,-10.,1.,10.))
        self.assertFalse(list(pockets._ends(blocked,blocked.buffer(-.598),spot,
                                            [street],empty,empty,23)))
        points = dict(enumerate(row for _,row in journeys._graded_routes([street,p.lane])))
        self.assertIn(points[1][-1],points[0])
        self.assertIn(points[1][0],walkways._flood(points,points[0][0]))

    def test_tiny_margin_preserves_existing_plants_and_passenger_clearance(self):
        floor = s.box(-8.,-8.,8.,8.)
        margin = s.box(-2.3,1.8,2.3,3.4)
        street = Lane('a','b',((-4.,0.),(4.,0.)),3.8,'avenue')
        way = floor.buffer(-.598)
        def options(furniture,plants):
            return list(pockets._close(floor,way,margin,[street],furniture,plants,margin,13))
        empty = s.Polygon()
        self.assertTrue(options(empty,empty))
        self.assertFalse(options(margin,empty))
        self.assertFalse(options(empty,margin))

    def test_an_existing_unreachable_door_rejects_the_proposal(self):
        o = Row(ground=Row(block=None),stands=[],perch=Row(lane=Row(path=[(0.,0.)])))
        node = Row(node=1)
        nav = Row(issues=[],orphans=[],entrances=[node],identify=lambda *args:node)
        with patch.object(pockets.gardens,'reserve',return_value={}), \
             patch.object(pockets.pavements,'navigate',return_value=nav):
            self.assertTrue(pockets._open(o))
            nav.issues.append('shop0')
            self.assertFalse(pockets._open(o))
            nav.issues.clear()
            nav.entrances.append(Row(node=2))
            self.assertFalse(pockets._open(o))
