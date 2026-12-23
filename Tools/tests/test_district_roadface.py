"""The back of the sidewalk can also be a wall of the lower plaza."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np
import shapely as s

from Tools.sites.city_gen_v2.districts.footings import roadface
from Tools.sites.city_gen_v2.urban_blocks import kit


def apron():
    a = np.array([6.,0.,3.72])
    b = np.array([-6.,0.,3.24])
    c,d = b-[0.,0.,3.5],a-[0.,0.,3.5]
    return np.array([[a,b,c],[a,c,d]])


def mounted(*, visual=None, collision=None, z=.23, south=True):
    if visual is None:
        visual = apron()
    if collision is None:
        collision = apron()
    shape = s.box(30.,34. if south else 40.,50.,40. if south else 46.)
    plots = [dict(bid=3,z=z,layers=dict(plot=s.geometry.mapping(shape)))]
    assets = SimpleNamespace(files={'tile':Path('a'),'tile_c':Path('b')},
                             bounds=lambda _:np.array([[-8.,-1.,-1.],[9.,1.,4.]]),
                             proxy=lambda p:visual if p.name=='a' else collision)
    host = ('tile',[0,0,40.,40.,0.,0.],'ground[2]')
    return list(roadface.lots(assets,[host],plots))


class Returns(unittest.TestCase):
    def test_pair_and_low_terrace_required(self):
        self.assertEqual(len(mounted()),3)
        self.assertFalse(mounted(visual=apron()[:1]))
        self.assertFalse(mounted(collision=apron()[:1]))
        self.assertFalse(mounted(collision=apron()+[0.,-.09,0.]))
        shifted = apron()
        shifted[1][1][2]-=.3
        self.assertFalse(mounted(collision=shifted))
        self.assertFalse(mounted(z=3.01))
        self.assertFalse(mounted(south=False))

    def test_existing_terrain_attachments_still_occupy_the_tile(self):
        slot = mounted()[1]
        backing = apron()+[40.,40.,0.]
        self.assertTrue(slot.intersects(backing))
        self.assertFalse(slot.intersects(backing,on_backing=True))
        self.assertTrue(slot.intersects(backing-[0.,.1,0.],on_backing=True))

    def test_every_bay_fits_the_sloping_skirt_with_no_added_lights(self):
        for slot in mounted():
            bay = slot.bay
            points = slot.corners
            top = 3.48+.04*(points[:,0]-40.)
            self.assertTrue((points[:,2]<top-.06).all())
            self.assertTrue((points[:,2]>top-3.46).all())
            for zone in ('east_foundry','maritime_harbor','neon_underworld'):
                m = kit.studio()
                origin = np.array([41.,35.,.65])
                roadface.draw(m,slot,origin,zone)
                self.assertFalse(m.lights)
                groups = m.mesh.triangles()
                self.assertTrue(any(solid for _,solid in groups))
                points = (np.concatenate(list(groups.values()))+origin-slot.origin)@slot.axes.T
                self.assertGreaterEqual(points[:,:,1].min(),-.0001)
                self.assertLessEqual(points[:,:,1].max(),bay.rise+.0001)
                self.assertLessEqual(abs(points[:,:,0]).max(),bay.span*.5+.0001)
                self.assertGreaterEqual(points[:,:,2].min(),-.0161)
                self.assertLessEqual(points[:,:,2].max(),bay.depth+.0001)
