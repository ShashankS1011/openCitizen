"""Validate the ten Vesper fallbacks against the original local glTF. No editor."""
from __future__ import annotations

import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import prepare_vesper_clumps as bake


def unpack(path):
    data = path.read_bytes()
    magic, version, total, size, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, total, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Bad GLB")
    doc = json.loads(data[20:20+size])
    n, kind = struct.unpack_from("<I4s", data, 20+size)
    payload = data[28+size:]
    if kind != b"BIN\0" or n != len(payload) or n != doc["buffers"][0]["byteLength"]:
        raise ValueError("Incorrect GLB length")
    primitive, = doc["meshes"][0]["primitives"]

    def read(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dtype = {5123: "<u2", 5126: "<f4"}[a["componentType"]]
        values = np.frombuffer(payload, dtype=dtype, count=a["count"]*width, offset=v["byteOffset"])
        if v["byteOffset"] % 4 or v["byteLength"] != values.nbytes:
            raise ValueError("Bad buffer view")
        return values.reshape(-1, width)

    attrs = {k: read(v) for k, v in primitive["attributes"].items()}
    return doc, attrs, read(primitive["indices"]).reshape(-1, 3)


class ContactTests(unittest.TestCase):
    def test_exact_split_seams_do_not_weld_unrelated_blades(self):
        p = np.array([[0., 0., 0.], [.5, .5, 0.], [1., 1., 0.],
                      [1., 1., 0.], [1., 1.5, 0.], [2., 2., 0.],
                      [1., 1., .00001], [1., 1.5, .00001], [2., 2., .00001]])
        ids, roots = bake.blade_roots(p, np.arange(len(p)).reshape(-1, 3))
        np.testing.assert_array_equal(roots[ids], [0.]*6 + [1.]*3)


@unittest.skipUnless(bake.default_source().is_file(), "Requires grass_medium_01 source scan")
class RealClumpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.out = Path(folder.name)
        cls.source = bake.default_source()
        cls.scans = bake.read_scans(cls.source)
        cls.report = bake.build(cls.source, cls.out)

    def test_original_slot_contract_and_determinism(self):
        names = {f"grass_{band}_{c}" for band in ("mid", "far") for c in "abcde"}
        self.assertEqual(set(bake.SLOTS), names)
        self.assertEqual({p.stem for p in self.out.glob("*.glb")}, names)
        variants = self.report["variants"]
        self.assertEqual(len(variants), 10)
        self.assertEqual(sum(v["root_count"] for v in variants), 7318)
        original = self.source.parents[2] / "prepared/grass/report.json"
        if original.exists():
            old = json.loads(original.read_text())["variants"]
            self.assertEqual(names, {r["name"] for r in old if r["triangles"] in (4, 6)})
        for row in variants:
            name = row["name"]
            with self.subTest(name=name):
                self.assertEqual(row["mesh"], "SM_" + name)
                doc, attrs, tri = unpack(self.out / row["file"])
                self.assertEqual(doc["nodes"], [dict(name=name, mesh=0)])
                self.assertEqual([m["name"] for m in doc["materials"]], ["grass"])
                self.assertEqual(set(attrs), {"POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"})
                self.assertTrue(doc["accessors"][3]["normalized"])
                self.assertGreater(len(tri), 6000)
                arrays, faces, _ = bake.crown(name, self.scans)
                self.assertEqual(bake.encode(name, arrays, faces), (self.out / row["file"]).read_bytes())

    def test_source_topology_and_uvs_preserved(self):
        for row in self.report["variants"]:
            with self.subTest(name=row["name"]):
                _, attrs, tri = unpack(self.out / row["file"])
                vertex, begin = 0, 0
                for part in row["parts"]:
                    source = next(self.scans[k] for k, v in bake.TUFTS.items() if v[0] == part["scan"])
                    end = vertex + len(source.xyz)
                    np.testing.assert_array_equal(tri[begin:begin+len(source.triangles)], source.triangles + vertex)
                    np.testing.assert_array_equal(attrs["TEXCOORD_0"][vertex:end], source.uv)
                    # The contaminating detached polygon lies inside the D card only.
                    uv_tri = source.uv[source.triangles] * 1024
                    hit = ((uv_tri[:, :, 0].max(1) >= 516) & (uv_tri[:, :, 0].min(1) < 560) &
                           (uv_tri[:, :, 1].max(1) >= 868) & (uv_tri[:, :, 1].min(1) < 924))
                    self.assertFalse(hit.any())
                    scale = np.array(part["scale_xyz"])
                    c, s = np.cos(part["yaw_rad"]), np.sin(part["yaw_rad"])
                    rotation = np.array([[c, 0., -s], [0., 1., 0.], [s, 0., c]])
                    expected = (source.xyz * scale) @ rotation + part["offset_xyz_m"]
                    np.testing.assert_allclose(attrs["POSITION"][vertex:end], expected, atol=1.2e-6)
                    normal = (source.normal / scale) @ rotation
                    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
                    np.testing.assert_allclose(attrs["NORMAL"][vertex:end], normal, atol=1.5e-6)
                    begin += len(source.triangles)
                    vertex = end
                self.assertEqual((begin, vertex), (len(tri), len(attrs["POSITION"])))
                np.testing.assert_array_equal(np.unique(tri), np.arange(vertex))

    def test_roots_are_seated_and_vertex_color_pins_wind(self):
        # v21 #378 20.06-degree face. Placement origin and radial sink are unchanged.
        slope = np.deg2rad(20.06)
        normal = np.array([np.sin(slope), np.cos(slope), 0.])
        rotation = np.array([[np.cos(slope), np.sin(slope), 0.],
                             [-np.sin(slope), np.cos(slope), 0.], [0., 0., 1.]])
        for row in self.report["variants"]:
            with self.subTest(name=row["name"]):
                _, attrs, tri = unpack(self.out / row["file"])
                p, color = attrs["POSITION"], attrs["COLOR_0"]
                ids, bottom = bake.blade_roots(p, tri)
                self.assertEqual(len(bottom), row["root_count"])
                self.assertLessEqual(float(bottom.max()), -.00299)
                self.assertEqual(color[p[:, 1] <= 0., 0].max(), 0)
                self.assertEqual(color[:, 0].max(), 65535)
                np.testing.assert_array_equal(np.unique(color[:, 1:], axis=0), [[32768, 0, 65535]])
                for eff, spread, growth in ((.72, .50, .237), (1., .78, .66), (1.15, .884, .87)):
                    scale = bake.nominal_scale(row["name"], np.ptp(p[:, 1]), spread, growth)
                    world = (p * scale * eff) @ rotation.T - [0., .02, 0.]
                    root = np.full(len(bottom), np.inf)
                    np.minimum.at(root, ids, world @ normal)
                    self.assertLess(root.max(), -.018)
                    self.assertGreater((world @ normal).max(), .035)

    def test_unverified_geometry_refused(self):
        bad = self.out / "grass_medium_01_1k.gltf"
        bad.write_text(self.source.read_text())
        (self.out / "grass_medium_01.bin").write_bytes(b"wrong revision")
        with self.assertRaisesRegex(ValueError, "revision"):
            bake.read_scans(bad)


if __name__ == "__main__":
    unittest.main()
