"""Check source-normal restoration of the original seven grass_medium_01 meshes."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import restore_vesper_near as near


SOURCE = near.default_source()
PREPARED = SOURCE.parents[2] / "prepared/grass"


@unittest.skipUnless(SOURCE.is_file() and PREPARED.is_dir(), "Requires the source and original seven near GLBs")
class NearTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.out = Path(folder.name)
        cls.report = near.build(SOURCE, PREPARED, cls.out)
        doc = json.loads(SOURCE.read_text())
        raw = (SOURCE.parent / doc["buffers"][0]["uri"]).read_bytes()
        cls.scans = {node["name"]: near.mesh(doc, raw, node) for node in doc["nodes"]}

    def test_only_the_normals_change(self):
        self.assertEqual(len(self.report["variants"]), 7)
        self.assertEqual(sum(v["triangles"] for v in self.report["variants"]), 5149)
        self.assertEqual({p.name for p in self.out.glob("*.glb")}, {p.name for p in PREPARED.glob("grass_near_*.glb")})
        for row in self.report["variants"]:
            with self.subTest(mesh=row["mesh"]):
                old = (PREPARED / row["file"]).read_bytes()
                new = (self.out / row["file"]).read_bytes()
                size = struct.unpack_from("<I", old, 12)[0]
                doc = json.loads(old[20:20+size])
                i = doc["meshes"][0]["primitives"][0]["attributes"]["NORMAL"]
                view = doc["bufferViews"][doc["accessors"][i]["bufferView"]]
                start = 28 + size + view["byteOffset"]
                end = start + view["byteLength"]
                self.assertEqual(len(old), len(new))
                self.assertEqual(old[:start], new[:start])
                self.assertEqual(old[end:], new[end:])
                self.assertNotEqual(old[start:end], new[start:end])

    def test_source_normals_per_corner_and_stable_output(self):
        for key in near.NAMES:
            name = "grass_near_" + key
            scan = self.scans["grass_medium_01_" + key + "_LOD0"]
            _, raw_n, raw_uv, raw_tri = scan
            old = (PREPARED / (name+".glb")).read_bytes()
            new = (self.out / (name+".glb")).read_bytes()
            xyz, normals, uv, tri = near.decode(new, name)
            np.testing.assert_array_equal(normals[tri], raw_n[raw_tri])
            np.testing.assert_array_equal(uv[tri], raw_uv[raw_tri])
            np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1., atol=2.e-6)
            self.assertLess(abs(xyz[:, 1].min()), 5.e-7)
            self.assertLess(normals[:, 1].mean(), .70)
            self.assertEqual(near.restore(old, name, scan)[0], new)

    def test_changed_vertex_or_uv_rejected(self):
        name = "grass_near_mid_c"
        scan = self.scans["grass_medium_01_mid_c_LOD0"]
        old = (PREPARED / (name+".glb")).read_bytes()
        for index in (0, 2):
            corrupt = bytearray(old)
            near.decode(corrupt, name)[index][0, 0] += .01
            with self.assertRaises(ValueError):
                near.restore(corrupt, name, scan)


if __name__ == "__main__":
    unittest.main()
