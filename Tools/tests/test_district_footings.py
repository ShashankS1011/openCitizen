"""A host must support every corner and keep every public approach clear."""
from __future__ import annotations

import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import casings, footings
from Tools.sites.city_gen_v2.districts.footings import faces, clearance, relief
from Tools.sites.city_gen_v2.urban_blocks import kit


SLOPE = faces.Plane((0., -math.sqrt(1-.08**2), .08), 4.4)


def plate(x0,y0,x1,y1,d=0.):
    corners = SLOPE.host(np.array([[x0,y0,d],[x1,y0,d],[x1,y1,d],[x0,y1,d]]))
    return corners[[[0,1,2],[0,2,3]]]


class Survey(unittest.TestCase):
    def test_measure_taper_keep_holes_flush_glass_and_projecting_services_open(self):
        triangles = np.concatenate([
            plate(-11.,0.,-1.,12.), plate(1.,0.,11.,12.), plate(-1.,4.,1.,12.),
            plate(2.,5.,5.,10.), plate(-9.,1.,-6.,8.,.092),
        ])
        opaque = np.arange(len(triangles))<6
        key = 'mc6_example'
        path = Path('example.glb')
        faces.survey.cache_clear()
        self.addCleanup(faces.survey.cache_clear)
        with patch.object(faces,'load',return_value=(triangles,opaque)), \
                patch.object(casings,'carrier',return_value=path):
            (wall,back,obstacles), = faces.planes(path)
            bays = faces.survey(key)
            self.assertGreater(len(bays),3)
            self.assertEqual(len(obstacles),4)
            np.testing.assert_allclose(wall.rotation,SLOPE.rotation,atol=1e-7)
            np.testing.assert_allclose(wall.host(wall.local(triangles)),triangles,atol=1e-7)
            exclusions = s.union_all([s.box(-1.,0.,1.,4.),s.box(2.,5.,5.,10.),s.box(-9.,1.,-6.,8.)])
            shapes = []
            for bay in bays:
                shape = s.box(bay.mid-.5*bay.span,bay.sill,bay.mid+.5*bay.span,bay.sill+bay.rise)
                self.assertTrue(back.covers(shape))
                self.assertTrue(exclusions.disjoint(shape))
                self.assertTrue(all(shape.disjoint(other) for other in shapes))
                shapes.append(shape)
            self.assertGreater(sum(q.area for q in shapes),100.)
            self.assertFalse(faces.survey('shop_example'))
        with patch.object(faces,'load',return_value=(triangles,np.zeros_like(opaque))):
            self.assertFalse(list(faces.planes(path)))

    def test_tapered_shaft_occludes_only_the_exposed_region(self):
        triangle = np.array([[[0.,0.,-.42],[4.,0.,.38],[4.,3.,.38]]])
        # At the attachment depth the leading edge of the shaft is x=2.
        projected = faces.shadow(triangle)
        np.testing.assert_allclose(projected,[[1.925,-.085,4.075,3.085]])

    def test_layered_walks_and_retained_geometry(self):
        tree = s.STRtree([s.box(-1.,-.2,1.,.2)]*2)
        lo = np.array([.3,4.5])
        hi = lo+2.
        def rejects(y,z):
            line = np.array([[-2.,y,z],[2.,y,z]])
            return clearance.pedestrians(tree,lo,hi,[line])
        self.assertEqual(rejects(.69,0.),{0})
        self.assertEqual(rejects(.69,3.94),{1})
        self.assertFalse(rejects(.74,0.))
        shell = casings.Shell(1,'mc6_example',(71.,10.,4.,63.))
        bay = faces.Bay(SLOPE,3.,.9,2.9,5.2,'blade',1)
        slot = clearance.Slot.at(shell,1,0,bay)
        self.assertEqual(slot.corners.shape,(8,3))
        point = np.array([[[-.3,1.,0.],[.24,1.,0.],[.15,2.,0.]]])
        self.assertTrue(slot.intersects(point@slot.axes+slot.origin))
        self.assertFalse(slot.intersects((point+[0.,0.,1.])@slot.axes+slot.origin))


class Relief(unittest.TestCase):
    def test_visual_and_collision_envelopes(self):
        examples = [('pier',7.5,11.3,.61),('pier',3.81,5.25,.63),('blade',1.65,4.3,.47),
                    ('condenser',5.4,1.03,3.2),('condenser',5.4,1.34,9.1),
                    ('condenser',5.3,1.92,6.2),('grate',.97,2.22,.49),('grate',3.5,2.8,.73),
                    ('shoe',2.18,1.35,.64)]
        for style,width,height,base in examples:
            for phase in range(3):
                with self.subTest(style=style,w=width,h=height,k=phase):
                    m = kit.studio()
                    b = faces.Bay(SLOPE,6.14,base,width,height,style,phase)
                    relief.build(m,b)
                    groups = m.mesh.triangles()
                    self.assertFalse(m.lights)
                    self.assertTrue(any(slot>=0 for slot,_ in groups))
                    self.assertTrue(any(solid for _,solid in groups))
                    v = b.plane.local(np.concatenate(list(groups.values())))
                    v -= [b.mid-width*.5,base,0.]
                    self.assertTrue(np.isfinite(v).all())
                    lo,hi = v.min((0,1)),v.max((0,1))
                    self.assertTrue((lo>=[-.0001,-.0001,-.0161]).all(),lo)
                    self.assertTrue((hi<=[width+.0001,height+.0001,b.depth+.0001]).all(),hi)
                    self.assertLess(lo[2],.001)

    def test_keep_a_masked_bay_separate_and_export_identical_paired_meshes(self):
        a = casings.Shell(23,'mc6_example',(41.,9.,.78,35.))
        b = casings.Shell(34,a.key,(-3.,72.,.81,58.))
        common = faces.Bay(SLOPE,-2.,.6,2.4,5.3,'blade',1)
        end = faces.Bay(SLOPE,2.,3.7,2.9,1.65,'grate',0)
        slots = [clearance.Slot.at(a,4,0,common),clearance.Slot.at(b,5,0,common),
                 clearance.Slot.at(b,5,1,end)]
        jobs = [dict(bid=4,placements=[]),dict(bid=5,placements=[])]
        with tempfile.TemporaryDirectory() as folder:
            update = footings.export(folder,jobs,slots)
            self.assertEqual(update,footings.export(folder,jobs,list(reversed(slots))))
            self.assertFalse(jobs[0]['placements'])
            p,q = [j['placements'] for j in update['jobs']]
            self.assertEqual((len(p),len(q)),(1,2))
            self.assertIn([p[0][0],list(b.pose)],q)
            self.assertEqual(len(update['parts']),2)
            for item in update['parts']:
                self.assertGreater(item['collision_triangles'],0)
                for suffix in ('.glb','_c.glb'):
                    path = Path(folder)/'meridian_works'/(item['id']+suffix)
                    self.assertEqual(path.read_bytes()[:4],b'glTF')
            with self.assertRaisesRegex(ValueError,'original block'):
                footings.stage(folder,{},update['jobs'])
