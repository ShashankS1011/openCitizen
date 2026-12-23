"""Structural bearing and clearance of the suspended street fittings."""
from __future__ import annotations

from dataclasses import replace
from math import dist
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import rigging, pendants
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.urban_blocks.plans import Axis


def seed(*args):
    return .42


class HangingStreetLights(unittest.TestCase):
    def setUp(self):
        self.walls = s.union_all([s.box(-9., 6., 9., 12.), s.box(-9., -10., 9., -6.)])
        self.over = s.box(-12., -16., 12., 16.)
        self.walk = s.box(-7., -2., 7., 2.)
        self.faces = tuple(rigging.brackets(self.walls))

    def choose(self, sockets=None, sky=None, walks=None):
        return rigging.select(self.faces if sockets is None else sockets,
                              self.over if sky is None else sky, self.walls,
                              self.walk if walks is None else walks,
                              s.Polygon(), seed, 'dock', 6)

    def test_two_rims_facing_each_other(self):
        spans = self.choose()
        self.assertGreaterEqual(len(spans), 2)
        self.assertEqual(spans, self.choose())
        for i, run in enumerate(spans):
            self.assertTrue(self.walk.intersects(run.line))
            for pt in run.a, run.b:
                self.assertAlmostEqual(self.walls.boundary.distance(s.Point(pt.xy)), 0., places=4)
                self.assertTrue(self.walls.contains(s.Point(*pt.frame.xy(0., .1))))
            self.assertTrue(all(run.line.distance(other.line)>=4.85 for other in spans[:i]))

    def test_no_poles_in_an_empty_plaza(self):
        self.assertFalse(self.choose(sockets=[]))
        self.assertFalse(self.choose(walks=s.Polygon()))
        self.assertFalse(self.choose(sky=self.over.difference(self.walk.buffer(2.))))
        one = self.choose()[0]
        self.assertFalse(self.choose([one.a, replace(one.b, row=one.a.row)]))
        face_away = replace(one.a,frame=one.a.frame.subframe(0.,0.,180.))
        self.assertFalse(self.choose([face_away, one.b]))

    def test_endpoints_are_real_and_lowest_fixture_clears_people(self):
        a = rigging.Socket(Axis(-2.1,2.5,16.), 2.39, 0)
        samples = []
        for distance in (4.201,9.7,22.999):
            b = rigging.Socket(a.frame.subframe(distance,0.),3.75,1)
            for mode in ('dock','night','glass'):
                for value in (0.,.8):
                    run = rigging.Span(a,b,mode,value)
                    length, line = pendants.feed(run)
                    self.assertAlmostEqual(length,distance)
                    self.assertAlmostEqual(dist(a.xy,line(0.)[:2]),0.)
                    self.assertAlmostEqual(dist(b.xy,line(1.)[:2]),0.)
                    self.assertAlmostEqual(line(1.)[2],pendants.HEIGHT)
                    self.assertLess(line(.5)[2],line(.25)[2])
                    self.assertAlmostEqual(line(.15)[2],line(.85)[2])
                    samples.append(run)
        for i, run in enumerate(samples):
            with self.subTest(i=i, mode=run.style):
                m = kit.studio()
                pendants.hang(m,run)
                self.assertEqual(len(m.lights), 1)
                parts = m.mesh.triangles()
                self.assertFalse(any(collision for _,collision in parts))
                tri = np.concatenate(list(parts.values()))
                self.assertTrue(np.isfinite(tri).all())
                a = np.array(run.a.xy)
                delta = np.array(run.b.xy)-a
                fraction = (tri[:,:,:2] - a) @ delta/(delta @ delta)
                # Vertical sleeves overlap the real posts only at the ends.
                for i in range(len(fraction)):
                    if fraction[i].max() > .32 and fraction[i].min() < .68:
                        self.assertGreater(tri[i,:,2].min(),3.16)
                self.assertLess(tri[:,:,2].max(),5.3)
