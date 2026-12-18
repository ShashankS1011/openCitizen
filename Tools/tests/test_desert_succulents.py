"""CPU regression checks for the Kharis rosette geometry and import contract."""
from __future__ import annotations

import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import prepare_desert_succulents as bake


def decode(path):
    data = path.read_bytes()
    magic, version, total, size, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, total, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("invalid GLB")
    header = json.loads(data[20:20+size])
    length, kind = struct.unpack_from("<I4s", data, 20+size)
    payload = data[28+size:]
    if (length, kind) != (len(payload), b"BIN\0") or header["buffers"] != [{"byteLength": len(payload)}]:
        raise ValueError("invalid GLB payload")
    for v in header["bufferViews"]:
        if v["byteOffset"] % 4 or v["byteOffset"] + v["byteLength"] > length:
            raise ValueError("invalid GLB buffer view")
    return header, payload


def read_parts(doc, data, mesh):
    return [bake.read_part(doc, data, p, i) for i, p in enumerate(doc["meshes"][mesh]["primitives"])]


class GeometryGuards(unittest.TestCase):
    def test_exact_uv_seams_and_near_misses(self):
        xyz = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.],
                        [0., 1., 0.], [1., 1., 0.], [0., 2., 0.],
                        [0., 2., .000001], [1., 2., 0.], [0., 3., 0.]])
        part = bake.Part(xyz, np.zeros_like(xyz), np.arange(18).reshape(9, 2),
                         np.arange(9).reshape(3, 3))
        ids = bake.islands(part)
        self.assertTrue((ids[:6] == ids[0]).all())
        self.assertTrue((ids[6:] == ids[6]).all())
        self.assertNotEqual(ids[0], ids[6])
        with self.assertRaisesRegex(ValueError, "Soil chart"):
            bake.strip_pad(part)

    def test_ambiguous_or_missing_stem(self):
        xyz = np.array([[0., 0., 0.], [.004, 0., 0.]])
        part = bake.Part(xyz, np.zeros_like(xyz), np.zeros((2, 2)), np.empty((0, 3)))
        for x in (.002, .04):
            with self.assertRaisesRegex(ValueError, "flower stem"):
                bake.bloom_stem(part, np.array([0, 1]), np.array([[x, 0., 0.]]))


@unittest.skipUnless(bake.SOURCE.is_file() and bake.SOURCE.with_name(bake.ASSET + ".bin").is_file(),
                     "requires the original Poly Haven Cheiridopsis LOD0 source")
class RealSucculents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.folder = Path(tmp.name)
        cls.report = bake.build(bake.SOURCE, cls.folder)
        cls.source = json.loads(bake.SOURCE.read_text())
        cls.data = (bake.SOURCE.parent / cls.source["buffers"][0]["uri"]).read_bytes()

    def test_repeatable_output_and_slots(self):
        other = self.folder / "repeat"
        bake.build(bake.SOURCE, other)
        for path in other.iterdir():
            self.assertEqual(path.read_bytes(), (self.folder / path.name).read_bytes(), path.name)
        variants = self.report["variants"]
        self.assertEqual([v["triangles"] for v in variants],
                         [1183, 2182, 3552, 8086, 10074, 9744, 12236, 15832, 16093])
        self.assertEqual(sum(v["root_count"] for v in variants), 895)
        self.assertEqual(sum(v["bloom_count"] for v in variants), 11)
        for letter, row in zip("abcdefghi", variants):
            name = "cheiridopsis_succulent_" + letter
            self.assertEqual(row["mesh"], "SM_aridplant_" + name)
            self.assertEqual(row["source_triangles"] - row["triangles"], 384)
            header, _ = decode(self.folder / row["file"])
            self.assertEqual(header["nodes"], [dict(name=name, mesh=0)])
            self.assertNotIn("textures", header)
            modes = ["OPAQUE", "MASK"] if letter in "deghi" else ["OPAQUE"]
            self.assertEqual([m["alphaMode"] for m in header["materials"]], modes)
            self.assertEqual([m["name"] for m in header["materials"]], list(bake.SLOTS[:len(modes)]))
            self.assertTrue(all(m["doubleSided"] for m in header["materials"]))

    def test_chart_guard_rejects_unexpected_topology(self):
        body = read_parts(self.source, self.data, 0)[0]
        body.triangles = body.triangles[1:]
        with self.assertRaisesRegex(ValueError, "soil topology"):
            bake.strip_pad(body)

    def test_full_geometry_and_matched_flowers_survive(self):
        for row in self.report["variants"]:
            with self.subTest(mesh=row["mesh"]):
                mesh = next(n["mesh"] for n in self.source["nodes"] if n["name"] == row["name"] + "_LOD0")
                source = read_parts(self.source, self.data, mesh)
                clean = read_parts(*decode(self.folder / row["file"]), 0)
                self.assertEqual(len(source), len(clean))
                original = np.vstack([p.xyz for p in source]).astype(float)
                center = (original.max(axis=0) + original.min(axis=0)) / 2
                for slot, (part, new) in enumerate(zip(source, clean)):
                    # In the unmodified input the first 384 body triangles form the pad.
                    tri = part.triangles[384:] if slot == 0 else part.triangles
                    indices = np.unique(tri)
                    self.assertEqual(len(indices), len(new.xyz))
                    np.testing.assert_array_equal(indices[new.triangles], tri)
                    np.testing.assert_array_equal(new.uv, part.uv[indices])
                    np.testing.assert_array_equal(new.normal, part.normal[indices])
                    shift = new.xyz - part.xyz[indices].astype(float) * 1.6
                    np.testing.assert_allclose(shift[:, [0, 2]] + center[[0, 2]] * 1.6, 0., atol=5e-8)
                    ids = bake.islands(part)[indices]
                    if slot == 0:
                        before = part.xyz[indices]
                        offset = shift[:, 1]
                        self.assertEqual(len(np.unique(ids)), row["root_count"])
                        for leaf in np.unique(ids):
                            group = ids == leaf
                            correction = -max(0., float(before[group, 1].min())) * 1.6
                            np.testing.assert_allclose(offset[group], correction, atol=5e-8)
                    else:
                        for flower in np.unique(ids):
                            group = ids == flower
                            distances = np.full(len(before), np.inf)
                            for vertex in part.xyz[indices[group]]:
                                dist = np.sum((before - vertex) ** 2, axis=1)
                                distances = np.minimum(distances, dist)
                            # The petals move exactly as far as the nearest stem.
                            np.testing.assert_allclose(shift[group, 1], offset[distances.argmin()], atol=5e-8)

    def test_contact_on_talus_with_normal_alignment(self):
        # #370 terrain probe. Rotation follows the terrain, sink follows planet up.
        angle = np.deg2rad(26.33)
        normal = np.array([np.sin(angle), np.cos(angle), 0.])
        orient = np.array([[np.cos(angle), np.sin(angle), 0.],
                           [-np.sin(angle), np.cos(angle), 0.], [0., 0., 1.]])
        for row in self.report["variants"]:
            body = read_parts(*decode(self.folder / row["file"]), 0)[0]
            labels = bake.islands(body)
            self.assertEqual(int(labels.max()) + 1, row["root_count"])
            for scale in (.8, 1., 1.5):
                world = (body.xyz * scale) @ orient.T - [0., .02, 0.]
                bottom = np.full(row["root_count"], np.inf)
                np.minimum.at(bottom, labels, world @ normal)
                self.assertLessEqual(bottom.max(), -.017, row["mesh"])
                self.assertGreater((world @ normal).max(), .14, row["mesh"])


if __name__ == "__main__":
    unittest.main()
