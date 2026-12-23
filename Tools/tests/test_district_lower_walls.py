"""The reserve applies to every vertex of both GLBs and every alternative."""
from pathlib import Path
import math
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts import casings, footings
from Tools.sites.city_gen_v2.districts.footings import clearance, faces, lower, relief
from Tools.sites.city_gen_v2.urban_blocks import kit
from Tools.sites.city_gen_v2.walkin_survey import read_triangles


class LowerWalls(unittest.TestCase):
    slope = faces.Plane((-math.sqrt(1.-.05547**2),0.,.05547),37.83)
    shell = casings.Shell(17,'mc6_slate_example',(44.,2.,.53,123.))

    def test_shallow_fit_preserves_old_piers_and_checks_both_sides_of_a_terrace(self):
        primary = faces.Bay(self.slope,1.28,.465,7.15,15.065,'pier',6)
        original = clearance.Slot.at(self.shell,22,60,primary)
        slots = [original]
        layouts = lower.expand(slots)
        self.assertFalse(lower.decide(slots,layouts,set()))
        self.assertEqual(len(set(q.ordinal for q in slots)),len(slots))
        self.assertFalse(lower.decide(slots,layouts,set(range(len(slots)))))

        def recover(d,y):
            # The same triangle measured in a rotated, leaning wall's frame.
            t = np.array([[[-.8,y,d],[.1,y+.09,d],[.6,y,d]]])@original.axes + original.origin
            blocked = {i for i,q in enumerate(slots) if q.intersects(t)}
            accepted = lower.decide(slots,layouts,blocked)
            self.assertFalse(any(q.intersects(t) for q in accepted))
            return [q.bay for q in accepted]

        (bay,) = recover(.35,1.2)
        self.assertEqual(bay.style,'feed')
        self.assertGreater(bay.rise,14.)
        (over,) = recover(.20,1.2)
        self.assertGreater(over.sill,5.)
        (under,) = recover(.20,11.5)
        self.assertLess(under.sill+under.rise,6.5)

    def test_opaque_high_returns_ignore_opposite_wall_but_mask_trim_and_flush_glazing(self):
        profile = faces.Plane((-1.,0.,0.),-13.)
        def quad(x0,y0,x1,y1,d):
            v = profile.host(np.array([[x0,y0,d],[x1,y0,d],[x1,y1,d],[x0,y1,d]]))
            return v[[[0,1,2],[0,2,3]]]

        triangles = np.concatenate([quad(-14.,0.,14.,15.,0.),quad(-14.,0.,14.,15.,12.),
                                    quad(-5.,4.,-.3,10.,0.),quad(.6,4.,5.,12.,.19)])
        kind = np.arange(len(triangles))<4
        key = lower.HALL
        path = Path(key+'.glb')
        faces.survey.cache_clear()
        self.addCleanup(faces.survey.cache_clear)
        with patch.object(faces,'load',return_value=(triangles,kind)), \
                patch.object(casings,'carrier',return_value=path):
            bays = faces.survey(key)
            self.assertTrue(bays)
            self.assertFalse(faces.survey(key+'_variant'))
            obstacles = s.union_all([s.box(-5.,4.,-.3,10.),s.box(.6,4.,5.,12.)])
            for bay in bays:
                self.assertGreaterEqual(bay.sill,3.45)
                self.assertEqual(bay.plane,profile)
                frame = s.box(bay.mid-bay.span/2,bay.sill,bay.mid+bay.span/2,bay.sill+bay.rise)
                self.assertTrue(obstacles.disjoint(frame))
                self.assertLess(bay.sill+bay.rise,10.8)

    def test_every_envelope_covers_the_geometry_and_collision(self):
        for style in sorted(lower.STYLES):
            for w,h in ((3.025,3.09),(10.215,4.63),(4.37,6.91),(6.968,14.845)):
                for phase in range(4):
                    with self.subTest(style=style,w=w,h=h,k=phase):
                        b = faces.Bay(self.slope,-1.58,.566,w,h,style,phase)
                        p = kit.studio()
                        relief.build(p,b)
                        self.assertFalse(p.lights)
                        chunks = p.mesh.triangles()
                        for collision in (False,True):
                            arrays = [v for (slot,solid),v in chunks.items()
                                      if (solid if collision else slot>=0)]
                            self.check_envelope(b,np.concatenate(arrays))

    def check_envelope(self,bay,triangles):
        self.assertLess(len(triangles),3600)
        self.assertGreater(len(triangles),20)
        v = bay.plane.local(triangles)-[bay.mid-bay.span/2,bay.sill,0.]
        lo,hi = v.min((0,1)),v.max((0,1))
        self.assertTrue((lo>=[-.0001,-.0001,-.0161]).all(),lo)
        self.assertTrue((hi<=[bay.span+.0001,bay.rise+.0001,bay.depth+.0001]).all(),hi)
        self.assertLess(lo[2],.001)
        self.assertGreater(hi[2],.13)
        areas = np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)
        self.assertGreater(float(areas.min()),1.e-10)

    def test_existing_tag_is_stable_and_additions_roundtrip_as_paired_glbs(self):
        old = faces.Bay(self.slope,6.1,.45,7.,14.,'pier',2)
        keep = clearance.Slot.at(self.shell,41,14,old)
        b = faces.Bay(self.slope,-2.1,.61,6.968,14.845,'feed',3)
        screen = clearance.Slot.at(self.shell,41,lower.OFFSET+1,b)
        tags = dict((k,v) for k,hosts,v in footings.grouping([keep,screen]))
        self.assertEqual(len(tags),2)
        key,_,_ = next(footings.grouping([keep]))
        self.assertEqual(tags[key],[old])
        jobs = [dict(bid=41,placements=[])]
        with tempfile.TemporaryDirectory() as folder:
            data = footings.export(folder,jobs,[screen])
            name,pose = data['jobs'][0]['placements'][0]
            self.assertEqual(tuple(pose),self.shell.pose)
            self.assertEqual(tags[name],[b])
            for suffix in ('.glb','_c.glb'):
                path = Path(folder)/'meridian_works'/(name+suffix)
                self.check_envelope(b,read_triangles(path.read_bytes()))
