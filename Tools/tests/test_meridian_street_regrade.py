"""The new walking line must cover both old treads and the early coping."""
import unittest

import numpy as np

from Tools.sites.city_gen_v2.districts.street_edges import regrade


class StairCovers(unittest.TestCase):
    def survey(self):
        x=np.linspace(.002,2.420,1211)
        z=np.where(x<1.812,.10433+np.floor(x/(2.422/6))*.156665,.953)
        return x, np.array([z,z,z])

    def fit(self,x,levels):
        return regrade._plan(regrade.Axis(0.,0.,180.),33.209,2.25,2.422,.931,x,levels)

    def test_reaches_coping_before_the_old_flight_ends(self):
        x,z=self.survey()
        c=self.fit(x,z)
        self.assertLess(c.finish,1.812)
        self.assertGreaterEqual(c.pitch,.27)
        self.assertLess(c.rise,.176)
        self.assertLess(c.rise/c.pitch,.59)
        p=c.walk()
        self.assertEqual(p[-2],(-2.422,0.,34.14))
        self.assertEqual(p[-1],(-3.062,0.,34.14))
        progress=np.clip((x-c.start)/c.pitch,0,c.count)
        self.assertTrue(np.all(c.bottom+c.rise*progress>z))
        self.assertTrue(np.all(c.bottom+c.rise*np.floor(progress+.5)>z))

    def test_gap_and_one_sided_nose_are_not_flat_landings(self):
        for error in (-np.inf, .39):
            x,z=self.survey()
            z[-1,310]=error
            with self.assertRaises(ValueError):
                self.fit(x,z)
        x,z=self.survey()
        z[:,450:]=.953
        with self.assertRaises(ValueError):
            self.fit(x,z)

    def test_out_and_back_preserves_the_sill_and_visits_the_toe_once(self):
        path=self.fit(*self.survey()).walk()
        a,b,c,d=path[-1],path[-2],(0.,0.,33.209),(1.,2.,33.209)
        links={(b,c):path[-2::-1],(c,b):path[:-1]}
        result=regrade._route([a,b,c,b,a],links)
        self.assertEqual(result,path[:0:-1]+path)
        self.assertEqual(result.count(path[0]),1)
        self.assertEqual(regrade._route([a,b,c,d],links),path[::-1]+[d])
        self.assertEqual(regrade._route([d,c,b,a],links),[d]+path)
        above=(0.,0.,35.1)
        self.assertEqual(regrade._route([b,above,b],links),[b,above,b])
