"""Check assets as they are delivered to the Unreal importer, in glTF axes."""
import unittest

import numpy as np

from Tools.assets.build_woodland import models


class WoodlandTest(unittest.TestCase):
    parts = {
        "floor_needles": {0},
        "floor_cone": {0, 1},
        "floor_oak": {2},
        "floor_maple": {3},
        "floor_sorrel": {4, 5},
    }

    def test_meshes(self):
        names = []
        for mesh, record in models():
            name = record["item"]
            names.append(name)
            with self.subTest(name=name):
                primitive, = mesh.doc["meshes"][0]["primitives"]
                material = mesh.doc["materials"][primitive["material"]]
                self.assertTrue(material["doubleSided"])
                self.assertEqual(material["name"], "Woodland")
                xyz, normal, st = [mesh.read(primitive["attributes"][key])
                                   for key in ("POSITION", "NORMAL", "TEXCOORD_0")]
                index = mesh.read(primitive["indices"]).reshape(-1, 3)
                self.assertEqual(len(index), record["triangles"])
                self.assertLessEqual(len(index), 2000)
                self.assertLess(index.max(), len(xyz))
                self.assertLess(xyz[:, 1].min(), .001)
                self.assertGreater(xyz[:, 1].min(), -.015)
                self.assertAlmostEqual(100 * xyz[:, 1].min(), record["bottom_cm"], delta=.001)
                self.assertGreater(xyz[:, 1].max(), .01)
                self.assertLess(xyz[:, 1].max(), .16)
                self.assertLess(np.ptp(xyz, axis=0).max(), .35)
                np.testing.assert_allclose(np.linalg.norm(normal, axis=1), 1., atol=1.e-6)
                a, b, c = xyz[index].transpose(1, 0, 2)
                area2 = np.linalg.norm(np.cross(b-a, c-a), axis=1)
                self.assertGreater(area2.min(), 2.e-7)
                # A triangle spanning two tissue strips would interpolate across materials.
                half = st.astype(np.float16)
                self.assertTrue(np.all((half > 0) & (half < 1)))
                chart = (half[:, 0]*8).astype(int)
                self.assertEqual(set(chart), self.parts[name])
                self.assertTrue(np.all(np.ptp(chart[index], axis=1) == 0))
        self.assertEqual(names, list(self.parts))

    def test_reproducible_generation(self):
        first = [(bytes(mesh.extra), record) for mesh, record in models()]
        self.assertEqual(first, [(bytes(mesh.extra), record) for mesh, record in models()])
        self.assertEqual(len({buf for buf, _ in first}), len(self.parts))
