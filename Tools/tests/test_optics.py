"""Physical fit and UV contracts of the opaque frames and curved clear panes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from Tools.assets.build_fieldware import SURFACES
from Tools.assets.build_optics import Glb, OUTPUT, STEPS, build


class TestOptics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dst = Path(tmp.name)
        cls.specs = build(cls.dst)

    def test_two_sided_pair(self):
        self.assertEqual(self.specs, json.loads((OUTPUT / "manifest.json").read_text()))
        self.assertEqual({r["item"] for r in self.specs}, {"ledger", "filigree"})
        for spec in self.specs:
            with self.subTest(item=spec["item"]):
                f = spec["item"] + ".glb"
                mesh = Glb(OUTPUT / f)
                self.assertEqual(Glb(self.dst / f).triangles(), mesh.triangles())
                self.assertEqual(mesh.triangles(), spec["triangles"])
                self.assertLess(mesh.triangles(), 6900)
                metal, glass = mesh.doc["meshes"][0]["primitives"]
                self.assertEqual(mesh.slots["ClearOptic"], glass["material"])
                self.assertNotEqual(glass["material"], metal["material"])
                for section in (metal, glass):
                    p, n, uv = [mesh.read(section["attributes"][attr]) for attr in
                                ("POSITION", "NORMAL", "TEXCOORD_0")]
                    ids = mesh.read(section["indices"]).reshape(-1, 3)
                    self.assertTrue(np.isfinite(np.column_stack((p, n, uv))).all())
                    np.testing.assert_allclose(np.linalg.norm(n, axis=1), 1., atol=1.e-5)
                    edges = p[ids[:, 1:]] - p[ids[:, :1]]
                    normal = np.cross(edges[:, 0], edges[:, 1])
                    self.assertGreater(np.min(np.sum(n[ids] * normal[:, None, :], axis=2)), 0.)
                    if section is metal:
                        dims = np.ptp(p, axis=0)[[0, 2, 1]] * 1000.
                        np.testing.assert_allclose(dims, spec["size_mm"], atol=.016)
                        slots = np.floor(uv[:, 0].astype("f2").astype("f4") * 32).astype(int)
                        self.assertEqual({list(SURFACES)[s] for s in slots}, set(spec["surfaces"]))
                        self.assertEqual(np.ptp(slots[ids], axis=1).max(), 0)
                        self.assertTrue(129. < -1000. * p[:, 2].min() < 135.)
                        self.assertTrue(84. < 1000. * p[:, 0].max() < 89.)
                        continue
                    # No sheet across the bridge. Normal points out into the scene.
                    self.assertGreater(np.min(n[:, 2]), .9)
                    self.assertEqual(np.ptp(np.sign(p[:, 0])[ids], axis=1).max(), 0.)
                    self.assertEqual(len(p), 2 * (STEPS * 5 + 1))
                    left, right = np.split(p * 1000., 2)
                    np.testing.assert_allclose(left * [-1., 1., 1.], right, atol=.001)
                    self.assertGreater(left[:, 0].min(), 5.)
                    self.assertTrue(32. < left[0, 0] < 36.)
                    self.assertAlmostEqual(left[0, 2] - left[-STEPS:, 2].mean(), 1.6, places=3)
                    np.testing.assert_allclose(np.linalg.norm(uv[-STEPS:] - .5, axis=1), .5, atol=1.e-6)
