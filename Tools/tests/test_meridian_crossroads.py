"""Physical fit of the two year-round entrances and the Third Bell pier."""
from __future__ import annotations

import unittest

import numpy as np

from Tools.sites.city_gen_v2.conservation import detail
from Tools.sites.city_gen_v2.crossroads import library,publish,returns,third_bell
from Tools.sites.city_gen_v2.streets import survey
from Tools.world.orbital_decks.clearance import intersects


def faces(*makers):
    q=detail.piece()
    for make in makers:
        make(q)
    parts=q.mesh.triangles()
    if any(solid or slot<0 or slot==q.glass for slot,solid in parts):
        raise ValueError("A decorative part changed glass or collision")
    return np.concatenate(list(parts.values()))


class Frontages(unittest.TestCase):
    def test_overhead_and_service_clearance(self):
        hot=faces(third_bell.exchange, third_bell.fittings)
        self.assertGreater(hot[:,:,2].min(),2.20)
        self.assertFalse(intersects(hot,(-1.22,-1.21,.14),(1.22,1.17,2.4)))
        cup=hot[np.all(hot[:,:,1]<-1.84,axis=1)]
        # Readable faces in both directions, down the street and back to the garden.
        for _,z in third_bell.STACK:
            for side in (-1.,1.):
                p=third_bell.X+side*.134
                self.assertTrue(intersects(cup,(p-.022,third_bell.Y-.227,z-.18),
                                                 (p+.022,third_bell.Y+.227,z+.18)))

    def test_rear_clear_of_shelves_exit_and_approach(self):
        inside=faces(returns.build)
        self.assertGreater(inside[:,:,2].min()-1.23,2.31)
        self.assertFalse(intersects(inside,(-2.572,-9.,1.20),(2.572,-7.,3.68)))
        self.assertFalse(intersects(inside,(-13.1,-6.95,1.2),(13.1,11.9,5.6)))
        for s in (-1.,1.):
            self.assertTrue(intersects(inside,(s*13.71-.14,-6.95,4.6),
                                              (s*13.71+.14,-6.48,6.5)))

    def test_oculus_in_measured_archive_lens(self):
        eye=np.array([-2.296,-15.647,1.7915])
        aim=np.array([.0,-9.916,5.811])
        face=faces(library.oculus,library.crest)
        self.assertGreater(len(survey.rays(face,eye,aim)),0)
        self.assertFalse(intersects(face,(-1.65,-13.55,.0),(1.65,-8.1,4.1)))

    def test_scope_and_silhouette_cost(self):
        generators=publish.generators()
        self.assertEqual(len(generators),8)
        self.assertFalse(any(k.endswith(("_c","_glass")) for k in generators))
        for make in (library.crest,library.facade,library.windows,library.porches,
                     library.oculus,library.tympanum,returns.build,third_bell.exchange,
                     third_bell.fittings):
            with self.subTest(make=make.__name__):
                t=faces(make)
                self.assertTrue(np.isfinite(t).all())
                area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
                self.assertGreater(area.min(),1.e-6)
                self.assertLess(len(t),12500)


if __name__=="__main__":
    unittest.main()
