"""Geometry and mechanism contracts for the Meridian NEXT lift vehicles."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

from Tools.sites.city_gen_v2.streets import fleet, lift_fleet as lift, plan
from Tools.sites.city_gen_v2.chunk_mesh import _GLB
from Tools.unreal.import_meridian_lift import validate


def geometry(draw):
    body = lift.Part()
    draw(body)
    parts = body.mesh.triangles()
    visible = np.concatenate([q for (idx,_),q in parts.items() if idx>=0])
    contacts = [q for (_,solid),q in parts.items() if solid]
    return visible, np.concatenate(contacts) if contacts else None


def min_radius(points):
    """Exact shortest horizontal distance to the projection of a clipped triangle."""
    pts = np.asarray(points)[:,:2]
    rays = np.roll(pts,-1,axis=0) - pts
    side = rays[:,0]*pts[:,1]-rays[:,1]*pts[:,0]
    if (side>0).all() or (side<0).all():
        return 0.
    s = np.clip(-(pts*rays).sum(1) / np.maximum((rays*rays).sum(1),1.e-15),0.,1.)
    return np.linalg.norm(pts+s[:,None]*rays,axis=1).min()


def trim(points, height, sign):
    out = []
    a = points[-1]
    for b in points:
        aa,bb = (a[2]-height)*sign,(b[2]-height)*sign
        if (aa<0) != (bb<0):
            out.append(a+(b-a)*(aa/(aa-bb)))
        if bb>=0:
            out.append(b)
        a = b
    return out


class TestChannel(unittest.TestCase):
    def test_service_contacts(self):
        service = {"freight":fleet.freight,"fresh":fleet.produce,"press":fleet.express,
                   "civic":lambda mesh:fleet.express(mesh,mail=True)}
        for name,draw in lift.BODIES.items():
            with self.subTest(name):
                vehicle,collider = geometry(draw)
                self.assertTrue(np.isfinite(vehicle).all())
                points = vehicle.reshape(-1,3)
                self.assertGreater(points[:,2].min(),.192)
                self.assertLess(np.abs(points[:,0]).max(),plan.LENGTH/2)
                self.assertLess(np.abs(points[:,1]).max(),plan.WIDTH/2)
                self.assertLess(points[:,2].max(),plan.HEIGHT)
                _,old = geometry(service.get(name,fleet.commuter))
                np.testing.assert_array_equal(collider,old)

    def test_all_rotors_sweep_clear(self):
        blades,collision = geometry(lift.impeller)
        self.assertIsNone(collision)
        r = np.linalg.norm(blades[:,:,:2],axis=2).max()
        bracket = np.array([r,r,abs(blades[:,:,2]).max()])+.006
        low,high = -bracket[2],bracket[2]
        for name,draw in lift.BODIES.items():
            triangles,_ = geometry(draw)
            for x in (plan.AXLE,-plan.AXLE):
                for y in (lift.GAUGE,-lift.GAUGE):
                    cloud = triangles - [x,y,lift.HUB]
                    near = ((cloud.min(1)<bracket) & (cloud.max(1)>-bracket)).all(1)
                    for tri in cloud[near]:
                        section = trim(trim(tri,low,1),high,-1)
                        if section:
                            self.assertGreater(min_radius(section),r+.006,(name,x,y,tri))

    def test_curvature_preserves_caps(self):
        normals = np.asarray([(0,0,1),(0,.5,.86602540),(1,0,0)])
        triangles = np.asarray([[[0,0,0],[1,0,0],[0,1,0]],
                                [[0,0,0],[0,-.86602540,.5],[1,0,0]],
                                [[0,0,0],[0,1,0],[0,0,1]]],dtype=float)
        n = _GLB._corner_normals(triangles,normals,.52).reshape(-1,3,3)
        np.testing.assert_allclose(np.linalg.norm(n,axis=2),1.)
        np.testing.assert_array_equal(n[2,0],normals[2])
        np.testing.assert_allclose(n[0,0],n[1,0])
        self.assertGreater(n[0,0,1],.2)
        self.assertLess(n[0,0,1],.3)

    def test_cooked_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            parts = lift.build(Path(tmp))
            self.assertEqual(len(parts),8)
            self.assertEqual(parts,validate(Path(tmp)))
            for entry in parts:
                self.assertLess(entry["triangles"],17000)
                if entry["id"]!="lf01_fan":
                    self.assertIn("MI_MeridianLiftCanopy",entry["materials"])
                    self.assertNotIn("MI_PBR_Glass_Tinted",entry["materials"])


if __name__ == "__main__":
    unittest.main()
