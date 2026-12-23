"""A retained door can have an unserved raised kerb inside the old envelope."""

from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import door_steps as steps, thresholds
from Tools.sites.city_gen_v2.quarters.envelopes import Door, SITE
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import measure
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import scene
from Tools.tests.test_quarter_envelopes import atlas,panel


def landing(*, x=5.70, height=.26, extra=(), static=(), reserved=True):
    floor = panel(0.,20.,0.,12.,31.)+panel(x,8.,3.,9.,31.+height)
    t = atlas(faces=[*floor,*extra],static=static).block(74,SITE)
    if reserved:
        # The old expansive lobby hull prevents ordinary paving here.
        t.ground = s.Polygon()
    door = Door("42","legacy",4.,6.,.03,1.,0.,((4.,6.,.03),(7.,6.,0.)))
    site = SimpleNamespace(axis=SITE,doors=(door,),z=t.z,main=s.box(6.45,4.,10.,8.),
                           xyz=lambda x,y,h:(x,y,t.z+h),point=lambda p:p)
    return t,steps.propose(t,site)


class ExitStep(unittest.TestCase):
    def test_single_level_tread_and_both_original_endpoints(self):
        block,parts = landing()
        self.assertEqual(len(parts),1)
        part = parts[0]
        self.assertAlmostEqual(part.height,.13)
        self.assertAlmostEqual(part.axis.x,5.70-steps.RUN,places=4)
        self.assertGreaterEqual(part.axis.x-4.,1.20)
        mesh = studio()
        steps.cast(mesh,parts,0.)
        solids = [tri for (_,solid),tri in mesh.mesh.triangles().items() if solid]
        stair = np.concatenate(solids)+[0.,0.,block.z]
        self.assertAlmostEqual(stair[:,:,2].max(),31.13)
        old = block._window.faces
        geometry = scene(np.concatenate((stair,old)))
        path = np.asarray([(3.18,6.,31.064),(4.,6.,31.064),(6.,6.,31.064),(6.8,6.,31.294)])
        old_walk = Walk(0,15,path,None)
        self.assertTrue(measure(scene(old),[old_walk])['failures'])
        fitted = thresholds._roll(geometry,path).round(5)
        self.assertTrue(thresholds._continuous(geometry,fitted))
        np.testing.assert_array_equal(fitted[[0,-1]],path[[0,-1]])
        self.assertEqual(measure(geometry,[Walk(0,15,fitted,None)])['failures'],[])

    def test_retained_kerbs_split_into_two_supported_rises(self):
        for rise in (.2387,.2426):
            _,parts = landing(height=rise)
            self.assertEqual(len(parts),1)
            self.assertAlmostEqual(parts[0].height,rise*.5)
            self.assertFalse(landing(height=rise,reserved=False)[1])
            self.assertFalse(landing(height=rise,x=5.47)[1])
        self.assertFalse(landing(height=.22)[1])

    def test_keep_a_working_step_and_leave_short_landings_empty(self):
        self.assertFalse(landing(extra=panel(5.265,5.70,3.,9.,31.13))[1])
        self.assertFalse(landing(x=5.47)[1])
        self.assertFalse(landing(height=.18)[1])
        self.assertFalse(landing(height=.44)[1])
        self.assertFalse(landing(reserved=False)[1])

    def test_small_side_fitting_and_fixed_reservation_both_block_new_work(self):
        self.assertFalse(landing(extra=panel(5.43,5.48,6.51,6.54,31.31))[1])
        post = ("pier",s.box(5.43,6.51,5.48,6.54),31.12,31.50)
        self.assertFalse(landing(static=[post])[1])
