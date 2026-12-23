"""Street-connected building rows and physical passage cuts in dense briefs."""
from dataclasses import replace
from types import SimpleNamespace as Bag
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import alleys, commons, islands, shop_streets, crossings_shoulder
from Tools.sites.city_gen_v2.districts.promenade import Lane, Street
from Tools.sites.city_gen_v2.quarters.plan import Axis


def town(axis, kind="stack", retained=None):
    floor = axis.box(-27., -20., 33., 29.)
    line = Lane("south", "north", (axis.xy(-21., 0.), axis.xy(29., 0.)), 3.4, "lane")
    street = Street(floor, {}, [line], {}, {})
    site = Bag(bid=432, main=floor)
    parcel = Bag(keep=s.Polygon() if retained is None else retained, site=site)
    return commons.District(parcel, {"form":kind}, street, axis, None, (), (), ())


def wing(shape, rank=1.):
    return islands.Island(shape, shape.buffer(1.4), rank)


class Pairs(unittest.TestCase):
    def test_priority_follows_the_same_real_street_at_any_bearing(self):
        for angle in (0., 17., 56.5, 90., 156., 257., 312.):
            with self.subTest(angle=angle):
                axis = Axis(23., -76., angle)
                homes = [wing(axis.box(-3., 2., 21., 11.)), wing(axis.box(-3., -9., 14., -2.))]
                homes.append(wing(axis.box(-22., 2., -8., 11.), 999.))
                layout = town(axis)
                pairs = shop_streets.fronts(layout, homes)
                self.assertEqual(set(pairs), {0,1})
                for surveyed in pairs.values():
                    self.assertAlmostEqual(surveyed,17.)
                order = shop_streets.priority(layout, homes)
                self.assertIs(order[0][0], homes[0])
                self.assertIs(order[1][0], homes[1])
                self.assertIs(order[2][0], homes[2])

    def test_face_across_from_a_retained_building(self):
        axis = Axis(0., 0., 113.)
        d = town(axis, retained=axis.box(-7., -11., 13., -1.96))
        self.assertEqual(shop_streets.fronts(d,[wing(axis.box(-2., 2., 18., 11.))]), {0:15.})

    def test_last_half_footprint_and_single_wall_are_not_leases(self):
        axis = Axis(0., 0., 0.)
        d = town(axis)
        home = wing(axis.box(-8., 2., 19., 8.))
        for other in (axis.box(0., -3.7, 12., -1.9), axis.box(0., -12., 4., -2.)):
            self.assertFalse(shop_streets.fronts(d,[home,wing(other)]))
        self.assertFalse(shop_streets.fronts(d,[wing(axis.box(-5., -9., 21., 9.))]))

    def test_party_wall_does_not_make_a_shopfront(self):
        axis = Axis(5., 11., 214.)
        solid = axis.box(-6., -10., 6., -4.27)
        lane = axis.box(-9., -3.6, 9., -.36)
        self.assertTrue(shop_streets.facing(axis, 9., solid, lane))
        self.assertFalse(shop_streets.facing(axis, 3., solid, lane))
        self.assertFalse(shop_streets.facing(axis, 9., solid, s.Polygon()))
        self.assertFalse(shop_streets.facing(axis, 6., axis.box(-5., .2, 5., 9.), lane))


class Cut(unittest.TestCase):
    def test_bend_removes_a_real_shaft_and_keeps_both_buildings(self):
        for angle in (0., 33., 106., 239.):
            with self.subTest(angle=angle):
                axis = Axis(1., 3., angle)
                d = town(axis)
                site = wing(axis.box(-14., 2.2, 18., 23.))
                new, bodies = alleys.open_corners(d, [site])
                self.assertEqual(len(d.lanes.links), 1)
                self.assertEqual(len(new.lanes.links), 2)
                alley = new.lanes.links[-1]
                self.assertIsInstance(alley, alleys.Alley)
                self.assertNotEqual(alley.source,alley.finish)
                self.assertEqual(len(bodies),2)
                self.assertGreaterEqual(min(h.area for h in bodies),55.)
                self.assertGreaterEqual(bodies[0].shape.distance(bodies[1].shape),alley.width-.005)
                self.assertGreater(bodies[0].shade.distance(bodies[1].shade),1.)
                for end in (alley.path[0],alley.path[-1]):
                    self.assertFalse(site.shape.contains(s.Point(end)))
                self.assertTrue(new.lanes.verify([b.shape for b in bodies]))
                cut = site.shape.difference(s.union_all([b.shape for b in bodies]))
                self.assertGreater(cut.area, 43.)
                self.assertLessEqual(cut.area,site.area*.22+.25)

    def test_constrained_sites_only_cut_backs_with_two_possible_mouths(self):
        axis = Axis(0., 0., 0.)
        d = town(axis)
        site = wing(axis.box(-14., 2.2, 18., 23.))
        public = axis.box(-17., -7., 20., 1.05)
        self.assertFalse(list(alleys.options(d,site,public)))
        bends = list(alleys.parallel(d,site,public))
        self.assertTrue(bends)
        for turn in bends:
            self.assertEqual(len(turn.path),4)
            self.assertTrue(public.contains(s.Point(turn.path[0])))
            self.assertTrue(public.contains(s.Point(turn.path[-1])))
        self.assertIsNone(alleys.split(d,site,s.Polygon()))

    def test_open_forms_keep_their_planned_space(self):
        axis = Axis(0., 0., 0.)
        sites = [wing(axis.box(-14., 2.2, 18., 23.)), wing(axis.box(-14., -13., 18., -2.2))]
        for kind in ("park", "yard", "plaza", "water"):
            d = town(axis,kind)
            self.assertEqual(shop_streets.fronts(d,sites),{})
            new, result = alleys.open_corners(d,sites)
            self.assertIs(d,new)
            self.assertIs(result,sites)

    def test_small_building_keeps_its_rooms(self):
        d = town(Axis(0.,0.,0.))
        d = replace(d,brief={"form":"court"})
        site = wing(s.box(-8.,3.,9.,11.))
        self.assertIsNone(alleys.split(d,site,d.site.main))
        self.assertIs(alleys.open_corners(d,[site])[0],d)


class StreetLanding(unittest.TestCase):
    def test_compact_turn_leaves_the_bottom_step_intact(self):
        gate = np.array([[4.,3.,21.],[4.,4.,21.32]])
        before = gate.copy()
        self.assertTrue(np.allclose(crossings_shoulder._foot(gate,.29),[4.,2.71]))
        self.assertTrue(np.allclose(crossings_shoulder._foot(gate,.31,-.23),[3.77,2.69]))
        np.testing.assert_array_equal(gate,before)

    def test_steer_at_the_far_lip_only(self):
        points=np.array([[11.,-5.,1.],[11.75,-10.,1.3],[11.86,-20.,1.5],[19.,-31.,2.]])
        before=points.copy()
        drop=crossings_shoulder._drop(points,np.zeros(2),np.eye(2),12.94)
        self.assertAlmostEqual(drop[2,0],12.94)
        np.testing.assert_array_equal(points,before)
        np.testing.assert_array_equal(drop[[0,1,3]],before[[0,1,3]])
        np.testing.assert_array_equal(drop[:,1:],before[:,1:])

