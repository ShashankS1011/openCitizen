"""An approach must stay supported and clear between the exported knots."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from Tools.sites.city_gen_v2.districts import thresholds
from Tools.sites.city_gen_v2.urban_blocks.verify.layout import Walk
from Tools.sites.city_gen_v2.urban_blocks.verify.replay import measure
from Tools.sites.city_gen_v2.urban_blocks.verify.tests.test_geometry import floor, quad, scene


def fit(geometry, points, label="entrance 0"):
    job = dict(bid=3,walks=[[3,15,*points.ravel().tolist()]],labels=[label],placements=[])
    district = SimpleNamespace(scene=lambda walks:geometry)
    with patch.object(thresholds,"District",return_value=district):
        edits = thresholds.fit([job])
    return edits,np.reshape(job["walks"][0][2:],(-1,3))


class Approaches(unittest.TestCase):
    def check(self,geometry,path):
        self.assertTrue(thresholds._continuous(geometry,path))
        self.assertEqual(measure(geometry,[Walk(0,15,path,None)])["failures"],[])

    def test_transfer_seams_that_pass_exact_hits_but_lose_support_after_transform(self):
        # Round a retained GLB flight and its two neighbouring slabs
        # independently, as in the native station approach failures.
        faces = (floor(-1., -.0002, .05, .05) + floor(0., .84, .05, .19)
                 + floor(.8402, 2., .19, .19))
        route = np.array([(-.5, 0., .084), (0., 0., .084), (.42, 0., .154),
                          (.84, 0., .224), (1.4, 0., .224)])
        turn = np.array([[.8, .6, 0.], [-.6, .8, 0.], [0., 0., 1.]])
        site = [-2108.221, 267.371, 18.64]
        geometry = scene(np.asarray(faces) @ turn + site)
        path = (route @ turn + site).round(5)
        self.check(geometry, path)
        self.assertTrue(np.isneginf(thresholds.contact(
            geometry, path[[1, 3]] + np.array([[-.0001], [.0001]]) * turn[0])).all())
        for line in (path, path[::-1]):
            edits, corrected = fit(geometry, line, "existing door12")
            self.assertEqual(edits, [[3, "existing door12", 0]])
            np.testing.assert_array_equal(corrected[::2], line[::2])
            expected = line[1::2] + (line[2] - line[1::2]) * (.018/.42)
            np.testing.assert_allclose(corrected[1::2], expected, atol=.00001, rtol=0.)
            self.check(geometry, corrected)
            edits, unchanged = fit(geometry, corrected, "existing door12")
            self.assertEqual(edits, [])
            np.testing.assert_array_equal(unchanged, corrected)

    def test_transfer_rechecks_the_other_end_after_fixing_a_missing_tread(self):
        geometry = scene(floor(-1., -.0002) + floor(0., .8399) + floor(.8402, 2.))
        path = np.array([(-.5, 0., 0.), (0., 0., 0.), (.42, 0., 0.),
                         (.84, 0., 0.), (1.4, 0., 0.)])
        self.assertTrue(measure(geometry, [Walk(0, 15, path, None)])["failures"])
        edits, corrected = fit(geometry, path, "existing door12")
        self.assertEqual(edits, [[3, "existing door12", 0]])
        np.testing.assert_array_equal(corrected[::2], path[::2])
        self.assertGreater(corrected[1, 0], .008)
        self.assertGreater(corrected[3, 0], .8402)
        self.check(geometry, corrected)

    def test_transfer_cannot_hide_a_void_move_a_door_or_cut_a_corner(self):
        path = np.array([(-.5, 0., 0.), (0., 0., 0.), (.5, 0., 0.)])
        for surfaces, line in (
            (floor(-1., 0.) + floor(.004, 1.), path),
            (floor(-1., 0.) + floor(.0002, 1.), path[1:]),
            (floor(-1., 0.) + floor(.0002, 1.), np.array([(0., -.5, 0.), *path[1:]])),
            (floor(-1., -.0261) + floor(-.0259, 0.) + floor(.0002, 1.), path),
        ):
            geometry = scene(surfaces)
            edits, same = fit(geometry, line, "existing door12")
            self.assertEqual(edits, [])
            np.testing.assert_array_equal(same, line)

    def test_recheck_the_corrected_transfer_against_the_complete_neighbourhood(self):
        # An object just outside the original search can block the revised sweep.
        paving = floor(-1., 0.) + floor(.0002, 1.)
        wall = quad((-.15, -1., 0.), (-.15, 1., 0.), (-.15, 1., 2.), (-.15, -1., 2.))
        path = np.array([(-.5, 0., 0.), (0., 0., 0.), (.5, 0., 0.)])
        self.assertTrue(fit(scene(paving), path, "existing door12")[0])
        job = dict(bid=3, walks=[[3, 15, *path.ravel().tolist()]],
                   labels=["existing door12"], placements=[])
        with patch.object(thresholds, "District") as district:
            district.return_value.scene.side_effect = [scene(paving), scene(paving + wall)]
            self.assertEqual(thresholds.fit([job]), [])
            self.assertEqual(district.return_value.scene.call_count, 2)
        np.testing.assert_array_equal(job["walks"][0][2:], path.ravel())

    def test_stair_edges_registered_together_and_grade_checked_between_them(self):
        # Both knots landed just outside the upper tread in the exported mesh.
        geometry = scene(floor(-1.,.00005)+floor(.00005,.37205,.17,.17)+
                         floor(.37205,2.738,.352,1.582)+floor(2.738,4.,1.582,1.582))
        path = np.array([(0.,0.,.17),(.372,0.,.352),(2.738,0.,1.582),(3.418,0.,1.582)])
        self.assertTrue(measure(geometry,[Walk(0,15,path,None)])["failures"])
        edits,corrected = fit(geometry,path)
        self.assertEqual(len(edits),1)
        self.assertAlmostEqual(corrected[0,0],.001,places=5)
        np.testing.assert_equal(corrected[-1],path[-1])
        self.check(geometry,corrected)
        edits,same = fit(geometry,corrected)
        self.assertEqual(edits,[])
        np.testing.assert_equal(same,corrected)

    def test_shifted_tread_cannot_hide_an_unsupported_lead_in(self):
        # Moving an interior vertex onto the upper edge clears the probe at
        # that vertex but can leave the previous stride above the floor.
        geometry = scene(floor(-1.,.44405)+floor(.44405,1.129,.17,.549)
                         + floor(1.129,3.,.549,.549))
        path = np.array([(0.,0.,0.),(.444,0.,.17),(1.129,0.,.549),(1.809,0.,.549)])
        earlier = next(thresholds.candidates(geometry,path,False))
        self.assertEqual(measure(geometry,[Walk(0,15,earlier,None)])["failures"],[])
        self.assertFalse(thresholds._continuous(geometry,earlier))
        edits,corrected = fit(geometry,path)
        self.assertEqual(len(edits),1)
        np.testing.assert_equal(corrected[[0,-1]],path[[0,-1]])
        self.check(geometry,corrected)

    def test_misaligned_gate_cannot_skip_a_missing_tread(self):
        geometry = scene(floor(-1.,.04)+floor(.04,1.5,.18,.18))
        path = np.array([(0.,0.,.18),(.8,0.,.18),(1.4,0.,.18)])
        edits,same = fit(geometry,path)
        self.assertEqual(edits,[])
        np.testing.assert_equal(same,path)

    def test_retaining_wall_needs_one_turn_around_several_blocked_segments(self):
        wall = quad((-1.,0.,0.),(4.,0.,0.),(4.,0.,2.),(-1.,0.,2.))
        geometry = scene(floor(-1.,4.)+wall)
        path = np.array([(0.,-1.8,0.),(0.,-1.2,0.),(0.,-.68,0.),(0.,-.25,0.),
                         (.6,-.25,0.),(1.2,-.25,0.),(1.8,-.25,0.),(2.3,-.69,0.),(2.5,-1.4,0.)])
        edits,corrected = fit(geometry,path,"existing door12")
        self.assertEqual(len(edits),1)
        np.testing.assert_equal(corrected[[0,1,-1]],path[[0,1,-1]])
        self.assertTrue(np.all(corrected[:,1]<-.34))
        self.check(geometry,corrected)

    def test_buried_lobby_keeps_xy_and_rejoins_the_street(self):
        geometry = scene(floor(-1.,3.,.156,.156))
        host = SimpleNamespace(key="meridian_next_chunk_05",label=lambda:"retained plaza")
        path = np.array([(0.,0.,0.),(.82,0.,0.),(2.4,0.,.19)])
        with patch.object(geometry,"owner",return_value=host):
            edits,corrected = fit(geometry,path,"existing door14")
            self.assertEqual(len(edits),1)
            self.assertEqual(corrected[0,2],.156)
            np.testing.assert_equal(corrected[0,:2],path[0,:2])
            np.testing.assert_equal(corrected[-1],path[-1])
            self.assertTrue((corrected[:,0]==.82).any())
            self.check(geometry,corrected)

    def test_raised_lobby_must_be_on_a_complete_clear_plaza(self):
        path = np.array([(0.,0.,0.),(.82,0.,0.),(2.4,0.,.19)])
        wall = quad((-.45,-1.,0.),(-.45,1.,0.),(-.45,1.,2.),(-.45,-1.,2.))
        clear = floor(-1.,3.,.156,.156)
        for surfaces,owner in ((clear,"base_asset"),(floor(-.2,3.,.156,.156),"meridian_next_chunk_05"),
                               (clear+wall,"meridian_next_chunk_05")):
            geometry = scene(surfaces)
            host = SimpleNamespace(key=owner,label=lambda:"retained obstacle")
            with patch.object(geometry,"owner",return_value=host):
                edits,same = fit(geometry,path,"existing door14")
                self.assertEqual(edits,[])
                np.testing.assert_equal(same,path)

    def test_reject_an_uncovered_seam_between_the_usual_probes(self):
        geometry = scene(floor(-1.,.211)+floor(.214,1.))
        path = np.array([(-.8,0.,0.),(.8,0.,0.)])
        self.assertEqual(measure(geometry,[Walk(0,15,path,None)])["failures"],[])
        self.assertFalse(thresholds._continuous(geometry,path))


if __name__ == "__main__":
    unittest.main()
