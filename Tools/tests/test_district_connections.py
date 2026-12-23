"""Measured entrance, ramp and neighborhood regressions on the two banks."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import (
    crossings_grade, crossings_kerbs, crossings_missing, formation, precincts, views,
)
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, scene


class Apertures(unittest.TestCase):
    def setUp(self):
        # The foot of a stair sits above the crossfall at a steep junction.
        self.entrance = np.array([[0.,0.,0.], [1.,0.,.47], [1.5,0.,.47]])

    def proposals(self, height, occupied):
        surface = scene(floor(-1.,1.,height,height))
        site = SimpleNamespace(scene=lambda _: surface)
        traffic = SimpleNamespace(reserve=lambda _: occupied)
        return [apron for _,apron in crossings_missing._landings(site,self.entrance,traffic)]

    def test_one_taper_preserves_the_vehicle_sweep(self):
        traffic = s.box(-.64,.55,.18,1.2)
        (apron,) = self.proposals(-.17, traffic)
        panel = np.asarray(apron['ramp'])
        self.assertGreaterEqual(s.Polygon(panel).distance(traffic),.045)
        np.testing.assert_allclose(panel[[1,2],2],-.154)
        self.assertTrue(s.Polygon(panel).covers(s.LineString([(0.,0.),(-.5,0.)])))
        self.assertGreater(np.linalg.norm(panel[2]-panel[1]),1.15)
        self.assertEqual(self.proposals(-.17,s.box(-.6,-.2,0.,.2)),[])

    def test_dont_span_a_void_or_build_a_plate_over_a_flush_step(self):
        for z in (-.68, -.035, .30):
            self.assertEqual(self.proposals(z, s.Polygon()),[])
        self.entrance[1,:2] = 0.
        self.assertEqual(self.proposals(-.17,s.Polygon()),[])

    def test_sidewalk_adjustment_never_resamples_a_shared_flight(self):
        first = np.array([[-2.,0.,0.],[-2.6,0.,.18]])
        last = self.entrance
        feet = np.vstack((first[::-1], [-1.,0.,0.], last))
        walk = SimpleNamespace(points=feet)
        base = scene(floor(-3.,0.)+floor(0.,1.,0.,.47)+floor(1.,2.,.47,.47))
        deck = scene(floor(-.56,0.,-.12,0.))
        result = crossings_kerbs._adjust_between_gates(deck,walk,base,first,last)
        np.testing.assert_equal(result[:2],first[::-1])
        np.testing.assert_equal(result[-3:],last)
        self.assertGreaterEqual(len(result),len(feet))
        with self.assertRaises(ValueError):
            crossings_grade.seat(base,result[:-1],first,last)

    def test_concourse_approaches_follow_the_survey_frame(self):
        frame = formation.Axis(-1050.,640.,71.)
        hall = formation.Axis(-1049.,640.,-36.)
        site = SimpleNamespace(axis=frame,point=lambda xy:frame.local_geometry(s.Point(xy)).coords[0])
        for flights,count in ((17,1),(0,2)):
            cuts = list(formation.concourse_lips(site,(hall,flights)))
            self.assertEqual(len(cuts),count)
            for cut,side in zip(cuts,(-1.,1.)):
                # The three shared routes need a flat, capsule-wide threshold.
                for width in (-2.28,0.,2.28):
                    toe = site.point(hall.xy(width,side*26.))
                    self.assertTrue(s.union_all(list(cut.panels())).covers(s.Point(toe)))
                    self.assertAlmostEqual(cut.height(*toe),.035)
                    high = site.point(hall.xy(width,side*28.5))
                    self.assertAlmostEqual(cut.height(*high),formation.LIFT)

    def test_retained_step_uses_the_shifted_walking_axis(self):
        gate=SimpleNamespace(course=[(2.,.2,.1),(2.46,.2,.26),(2.9,0.,.42)],
                             toe=(2.,0.),u=1.,v=0.,width=1.65,index=2)
        with patch.object(formation,'_track') as record:
            formation.first_step(None,gate)
        args=record.call_args.args
        self.assertEqual(args[1:3],tuple(gate.course[:2]))
        self.assertLess(args[4]+.2, gate.width*.5)
        # Only the high end can lap the flight. The low end stays
        # exactly on the pavement side of the original toe.
        self.assertEqual(args[-2:], (0.,.032))
        gate.width=.9
        with self.assertRaises(ValueError):
            formation.first_step(None,gate)


class StreetChains(unittest.TestCase):
    def test_cheap_chain_favors_the_level_frontage_even_when_longer(self):
        rows={i:dict(centre=centre, z=z, area=area) for i,centre,z,area in
              [(1,(0,0),0,20),(2,(10,0),18,100),(3,(10,5),0,65),
               (4,(20,0),0,70),(5,(10,0),0,15000),(6,(0,0),0,10)]}
        links={1:{2,3,5},2:{4},3:{4},4:set(),5:{4},6:set()}
        self.assertEqual(precincts.corridor(rows,links,[1],[4]),(1,3,4))
        with self.assertRaises(ValueError):
            precincts.corridor(rows,links,[1],[6])

    def test_both_banks_keep_zone_views_with_contiguous_ids(self):
        rows={87:dict(zone='grand_starport'),112:dict(zone='east_foundry'),
              115:dict(zone='grand_starport'),120:dict(zone='future')}
        self.assertEqual(views.chapters(rows,rows),[
            ('east_foundry',[112]),('grand_starport',[87,115]),('future',[120])])


if __name__ == '__main__':
    unittest.main()
