"""Geometry under the old coping, on the far side of the parcel outline."""
from types import SimpleNamespace as Box
from unittest import TestCase

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import quaysides as q, tidelocks
from Tools.sites.city_gen_v2.urban_blocks.fabrication import studio
from Tools.sites.city_gen_v2.urban_blocks.kit import validate_fixture


def quad(a,b,c,d):
    return [[a,b,c],[c,d,a]]


def shell(w=21.,fall=.04):
    a,b = w*-.5,w*.5
    wall = quad((a,0,0),(a,0,-8),(b,0,-8),(b,0,0))
    road = quad((a,-2.8,-3.+fall*a),(b,-2.8,-3.+fall*b),
                (b,0.,-3.+fall*b),(a,0.,-3.+fall*a))
    return wall,road


class Quays(TestCase):
    def test_corner_lights_keep_their_world_coordinates(self):
        run=q.Run(q.Axis(105.,103.,-90.),34.,(3.,)*10)
        whole=studio()
        tidelocks.build(whole,[run],711,'maritime_harbor')
        broken=whole.lights[0]
        with self.assertRaisesRegex(ValueError,'envelope'):
            validate_fixture('corner', broken['point'],broken['aim'],broken['axis'])
        [(o,pieces)]=q.sections([run])
        local=studio()
        tidelocks.build(local.moved(-o.x,-o.y),pieces,711,'maritime_harbor')
        self.assertEqual(len(local.lights),len(whole.lights))
        for a,b in zip(whole.lights,local.lights,strict=True):
            validate_fixture('corner',b['point'],b['aim'],b['axis'])
            np.testing.assert_allclose(a['point'], np.array(b['point'])+[o.x,o.y,0.],atol=1e-6)
        for key,triangles in whole.mesh.triangles().items():
            np.testing.assert_allclose(triangles,local.mesh.triangles()[key]+[o.x,o.y,0.],atol=1e-5)

    def test_long_sloped_run_preserves_seams_and_every_joint(self):
        run=q.Run(q.Axis(640.,13.,-28.),512.,tuple(np.linspace(1.9,4.,129)))
        x=-256.
        joints=[]
        sections=list(q.sections([run]))
        self.assertGreater(len(sections),1)
        for o,pieces in sections:
            for piece in pieces:
                for t in (-.5,.5):
                    a,b=piece.axis.xy(t*piece.length,0.)
                    self.assertLess((a-o.x)**2+(b-o.y)**2,20000)
                np.testing.assert_allclose(piece.axis.xy(-piece.length/2,0.),run.axis.xy(x,0.))
                x+=piece.length
                if joints:
                    self.assertEqual(joints.pop(),piece.drops[0])
                joints.extend(piece.drops)
        self.assertEqual(x,256.)
        self.assertEqual(tuple(joints),run.drops)

    def test_follow_the_lower_street_and_leave_an_air_gap(self):
        wall,road = shell()
        [(x,w,depth)] = q.panels(np.array(wall+road),21.)
        self.assertAlmostEqual(x,0.)
        self.assertGreater(w,20.)
        xs = np.linspace(-w/2,w/2,len(depth))
        np.testing.assert_allclose(depth, 3.-.04*xs-.12)
        self.assertEqual(list(q.panels(np.array(wall),21.)),[])
        self.assertEqual(list(q.panels(np.array(road),21.)),[])

    def test_steps_and_cutaways_are_not_bridged(self):
        wall,road = shell()
        approach = quad((-2.,-2.,0.),(2.,-2.,0.),(2.,0.,0.),(-2.,0.,0.))
        sides = list(q.panels(np.array(wall+road+approach),21.))
        self.assertEqual(len(sides),2)
        for x,w,_ in sides:
            self.assertGreater(abs(x)-w/2,2.)
        self.assertEqual(list(q.panels(np.array(wall[:1]+road),21.)),[])

    def test_no_unsupported_wall_and_no_treatment_above_busy_grade(self):
        wall,road = shell()
        for z in (3.,-9.):
            flap=np.array(road)+[0.,0.,z]
            self.assertEqual(list(q.panels(np.concatenate([np.array(wall),flap]),21.)),[])
        self.assertEqual(list(q.panels(np.array(wall+road)[:,::-1],21.)),[])

    def test_wall_segments_rotate_with_their_terrace(self):
        wall,road = shell()
        basis=q.Axis(857.,-459.,-57.)
        u,v=basis.rotation
        t=np.array(wall+road)@np.array([[u,v,0.],[-v,u,0.],[0.,0.,1.]])+[basis.x,basis.y,21.]
        block=Box(z=21., site_plot=basis.box(-10.5,0.,10.5,14.),
                  local=basis.local_geometry,axis=basis,atlas=Box(chunks=Box(faces=lambda zone:t)))
        [r]=q.assess(block)
        np.testing.assert_allclose([r.axis.x,r.axis.y,r.axis.angle],[0.,0.,0.],atol=1.e-6)

    def test_fittings_fit_the_actual_coping_and_include_backing_collision(self):
        for zone in ('neon_underworld','east_foundry','maritime_harbor','capitol_civic'):
            with self.subTest(zone=zone):
                m=studio()
                runs=[q.Run(q.Axis(0.,0.,0.),35.,tuple(np.linspace(4.,2.9,10)))]
                tidelocks.build(m,runs,42,zone)
                groups=m.mesh.triangles()
                self.assertTrue(any(solid for _,solid in groups))
                p=np.concatenate(list(groups.values())).reshape(-1,3)
                self.assertTrue(np.isfinite(p).all())
                self.assertLessEqual(abs(p[:,0]).max(),17.52)
                self.assertGreaterEqual(p[:,1].min(),-.186)
                self.assertLess(p[:,1].max(),.005)
                self.assertTrue((p[:,2]<0.).all())
                self.assertGreaterEqual(p[:,2].min(),-4.02)
                self.assertEqual(len(m.lights),3)
