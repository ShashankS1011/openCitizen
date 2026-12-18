"""Offline geometry and hand-attachment contracts for the single-section item pack."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from Tools.assets.build_fieldware import Glb, SURFACES, TARGET, build
from Tools.unreal.import_fieldware import shade

ROOT = Path(__file__).resolve().parents[2]


class TestFieldware(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = TemporaryDirectory()
        cls.addClassCleanup(cls.workspace.cleanup)
        cls.dest = Path(cls.workspace.name)
        cls.plan = build(cls.dest)
        cls.catalog = (ROOT/"Source/SpaceGame/Private/SpaceMetaHuman.cpp").read_text()

    def test_install_inventory(self):
        self.assertEqual(len(self.plan["items"]), 11)
        self.assertLessEqual(len(SURFACES), 32)
        generated = json.loads((TARGET/"manifest.json").read_text())
        self.assertEqual(list(SURFACES), list(generated["surfaces"]))
        self.assertEqual(generated["items"], self.plan["items"])
        code = shade(SURFACES)
        self.assertNotIn("_ID", code)
        self.assertIn("ddx(mm)", code)
        for i in range(len(SURFACES)):
            self.assertIn(f"cell == {i})", code)

    def test_vertex_attributes_and_palette(self):
        for rec in self.plan["items"]:
            with self.subTest(name=rec["item"]):
                glb = Glb(self.dest/(rec["item"]+".glb"))
                self.assertLess(glb.triangles(), 5400)
                self.assertEqual(len(glb.doc["meshes"]), 1)
                prim, = glb.doc["meshes"][0]["primitives"]
                p, n, uv = [glb.read(prim["attributes"][k]) for k in ("POSITION","NORMAL","TEXCOORD_0")]
                ix = glb.read(prim["indices"]).reshape(-1,3)
                self.assertTrue(np.isfinite(np.column_stack((p, n, uv))).all())
                self.assertLess(ix.max(), len(p))
                np.testing.assert_allclose(np.linalg.norm(n,axis=1), 1., atol=1.e-5)
                edges = p[ix[:,1:]] - p[ix[:,0:1]]
                normals = np.cross(edges[:,0],edges[:,1])
                self.assertGreater(np.min(np.sum(n[ix] * normals[:,None,:],axis=2)), 0.)
                # Test quantized runtime UV interpolation, including every facet edge.
                slots = np.floor(uv[:,0].astype("f2").astype("f4")*32).astype(int)
                self.assertEqual(np.ptp(slots[ix],axis=1).max(),0)
                self.assertEqual({list(SURFACES)[i] for i in slots},set(rec["surfaces"]))
                dims = np.ptp(p,axis=0)[[0,2,1]] * 1000.
                np.testing.assert_allclose(dims, rec["size_mm"], atol=.015)
                self.assertLessEqual(dims.max(),370.05)

    def test_grip_origins(self):
        for rec in self.plan["items"]:
            item = rec["item"]
            grip = "prop_" + item[6:]
            key = f'{{TEXT("{grip}"), TEXT("/Game/Art/Fieldware/SM_{item}.SM_{item}"), {max(rec["size_mm"])*.001:.5f}f}}'
            self.assertIn(key,self.catalog)
            if grip.endswith(("_cup","_glass","_mug")):
                self.assertEqual(rec["bottom_mm"],0.)
                self.assertTrue(75 < rec["size_mm"][1] < 95)
        self.assertIn('{TEXT("prop_wrench"), TEXT("/Game/Art/Fieldware/SM_field_wrench_tool.',self.catalog)
        self.assertIn("Mount->RelativeScale = FVector::OneVector",self.catalog)


if __name__ == "__main__":
    unittest.main()
