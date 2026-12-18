"""Regression checks for Meridian texture precision and assembly contacts."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

from ..qa.mesh_uv_report import det, measure, nanite_uv
from ..sites.city_gen_v2.chunk_mesh import _GLB
from ..sites.city_gen_v2.mesh_contacts import groups


class IslandEncoding(unittest.TestCase):
    def test_nanite_round(self):
        d=2.**-14
        v=np.asarray([0.,d*.4999,d*.5,-.22*d,-d*.5,1.-.499*d,64.+31.*d,64.+32.*d])
        np.testing.assert_array_equal(nanite_uv(v),[0.,0.,d,0.,-d,1.,64.,64.+64.*d])

    def test_shared_edges(self):
        v=np.array([[83.449,.31],[83.487,.31],[83.523,.36],[83.603,.45],
                    [-62.9,-12.],[-62.8,-12.],[-62.8,-12.1]],dtype=np.float32)
        ids=np.array([(0,1,2),(1,3,2),(4,5,6)])
        r=_GLB._tile_origin(v,ids)
        offset=v-r
        np.testing.assert_array_equal(offset,np.rint(offset))
        np.testing.assert_array_equal(offset[ids[:,0]],offset[ids[:,1]])
        np.testing.assert_array_equal(offset[ids[:,1]],offset[ids[:,2]])
        self.assertFalse(np.array_equal(offset[0],offset[-1]))
        np.testing.assert_allclose(det(v[ids].astype(float)),det(r[ids].astype(float)),atol=1.e-9)
        self.assertLess(np.max(np.abs(r)),.61)

    def test_metal_lip(self):
        # A 4 mm lower edge at 435 m is lost in the original large tile.
        model=np.array([[[435.,30.,0.],[435.004,30.,0.],[435.,31.,0.]]],dtype=np.float32)
        result=[]
        with TemporaryDirectory() as d:
            file=Path(d)/"latch.glb"
            for flag in (False,True):
                m=_GLB("latch")
                m.primitive(model,("bronze",(.42,.21,.106)),local_tiles=flag)
                m.write(file)
                result.append(measure(file)["bronze"])
        self.assertEqual(result[0]["area_m2"],result[1]["area_m2"])
        self.assertEqual(result[0]["nanite_flat"],1)
        self.assertEqual(result[1]["nanite_flat"],0)
        self.assertEqual(result[1]["nanite_reversed"],0)
        self.assertEqual(result[1]["half_flat"],0)


class Contacts(unittest.TestCase):
    def test_nested_boxes(self):
        # Overlapping bounds, disconnected coplanar triangles.
        p=np.array([[[0,0,0],[1,0,0],[0,1,0]],
                    [[.6,.6,0],[1,.6,0],[.6,1,0]]])
        self.assertEqual(len(set(groups(p))),2)
        p[1]-=[.28,.28,0.]
        self.assertEqual(len(set(groups(p))),1)
        p[1,:,2]=.004
        self.assertEqual(len(set(groups(p))),2)

    def test_tee(self):
        p=np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]],
                    [[.243,.32,-.1],[.3,.32,.1],[.42,.32,.51]],
                    [[0.,0.,0.],[.3,.42,0.],[.641,.5,1.]]])
        self.assertEqual(len(set(groups(p))),1)
        p[1,:,2]+=.2
        p[1,:,0]+=.565
        self.assertEqual(len(set(groups(p))),2)


if __name__=="__main__":
    unittest.main()
