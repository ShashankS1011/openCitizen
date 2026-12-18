"""Source, solid, transfer and previous-package checks for the cliff sidecar."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from Tools.assets import fracture_bedrock as build
from Tools.unreal import import_fractured_bedrock as publish


def assert_manifold(test, positions, triangles, count):
    """Independently weld across UV and normal seams and check every edge."""
    unique, indices = np.unique(positions, axis=0, return_inverse=True)
    test.assertEqual(len(unique), count)
    verts = indices.reshape(-1)[triangles].astype(np.int64)
    nxt = np.roll(verts, -1, axis=1)
    test.assertFalse((verts == nxt).any())
    half = (verts * count + nxt).ravel()
    back = (nxt * count + verts).ravel()
    half.sort()
    back.sort()
    test.assertTrue(np.array_equal(half, back))
    test.assertFalse((half[:-1] == half[1:]).any())
    # Parallel component labelling. Hook every component into its lowest
    # neighbour until no edge connects two distinct roots.
    root = np.arange(count, dtype=np.int64)
    for _ in range(40):
        a = root[verts]
        b = root[nxt]
        if np.array_equal(a, b):
            break
        np.minimum.at(root, np.maximum(a, b), np.minimum(a, b))
        while np.any(root != root[root]):
            root = root[root]
    test.assertTrue(np.all(root == 0), "Disconnected material island")


class TestCliffSurvey(unittest.TestCase):
    def test_names_sources_and_packages_stay_distinct(self):
        self.assertEqual(set(build.PARTS), publish.prior.EXPECTED)
        self.assertEqual(len(build.PARTS), 8)
        self.assertNotEqual(publish.REVISION, publish.prior.REVISION)
        self.assertNotIn(build.OUTPUT, (build.SOURCE, build.PRIOR))
        self.assertEqual(build.OUTPUT, publish.SOURCE)
        for name in build.PARTS:
            self.assertEqual(publish.path({"name": name}), "/Game/Planet/Bedrock/SM_" + name)
        for path in (build.SOURCE, build.PRIOR):
            with self.assertRaises(ValueError):
                build.build(build.SOURCE, build.PRIOR, path)

    def test_reject_open_or_disconnected_solid(self):
        p = np.array(((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), dtype="f")
        f = np.array(((1, 2, 3), (0, 3, 2), (0, 1, 3), (2, 1, 0)), dtype=np.uint32)
        assert_manifold(self, p, f, len(p))
        for bad in (f[1:], np.vstack((f, f[0]))):
            with self.assertRaises(AssertionError):
                assert_manifold(self, p, bad, len(p))
        with self.assertRaisesRegex(AssertionError, "Disconnected"):
            assert_manifold(self, np.vstack((p, p + 3.0)), np.vstack((f, f + 4)), 8)

    @unittest.skipUnless((build.PRIOR / "manifest.json").is_file(), "Generate bedrock v1 first")
    def test_previous_catalogue_and_source_identity(self):
        _, records = build.prior_index(build.PRIOR)
        for name in build.PARTS:
            row = records[name]
            self.assertEqual(row["file"], name + ".glb")
            self.assertEqual(row["original"], build.digest((build.SOURCE / row["file"]).read_bytes()))

    @unittest.skipUnless((build.SOURCE / "megacliff_wall_b.glb").is_file(), "Source kit unavailable")
    def test_reproducible_solid_and_material_transfer(self):
        name = "megacliff_wall_b"
        old = (build.SOURCE / (name + ".glb")).read_bytes()
        with TemporaryDirectory(prefix="cliff_test_") as tmp:
            folder = Path(tmp)
            exe = build.helper(folder / "field")

            def run():
                return build.sculpt(exe, name, old, step=0.56)

            attrs, faces, welded, source = run()
            report = build.inspect(attrs, faces, welded, source)
            self.assertLess(report["bounds_min"][2], -25.2)
            self.assertGreater(report["triangles"], 20 * len(source))
            self.assertLessEqual(report["euler"], 2)
            target = folder / (name + ".glb")
            digest = build.write(target, name, attrs, faces)
            raw = target.read_bytes()
            self.assertEqual(digest, hashlib.sha256(raw).hexdigest())
            fields, index = build.decode(raw)
            self.assertEqual(set(fields), {"POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"})
            self.assertTrue(np.array_equal(build.local(fields["POSITION"]), attrs[:, :3]))
            self.assertTrue(np.array_equal(build.local(fields["NORMAL"]), attrs[:, 3:6]))
            self.assertTrue(np.array_equal(index, faces))
            assert_manifold(self, fields["POSITION"], index, welded)
            replay, ids, n, _ = run()
            self.assertEqual(n, welded)
            self.assertTrue(np.array_equal(attrs, replay))
            self.assertTrue(np.array_equal(faces, ids))
            replay[faces[0, 0], 3:6] *= -1.0
            with self.assertRaisesRegex(ValueError, "inward"):
                build.inspect(replay, ids, n, source)

    @unittest.skipUnless(
        (build.OUTPUT / "manifest.json").is_file(), "Run the full fracture bake to verify all shells"
    )
    def test_published_kit(self):
        records = publish.validate()
        self.assertEqual(len(records), 8)
        for r in records:
            with self.subTest(part=r["name"]):
                old, indices = build.decode((build.SOURCE / r["file"]).read_bytes())
                attrs, faces = build.decode((build.OUTPUT / r["file"]).read_bytes())
                vertices = np.concatenate(
                    (build.local(attrs["POSITION"]), build.local(attrs["NORMAL"]), attrs["TEXCOORD_0"]), axis=1
                )
                self.assertEqual(len(vertices), r["render_vertices"])
                original = build.local(old["POSITION"])[indices]
                actual = build.inspect(vertices, faces, r["vertices"], original)
                for name, value in actual.items():
                    if name == "volume_m3":
                        self.assertAlmostEqual(value, r[name], places=4)
                    else:
                        self.assertEqual(value, r[name])
                assert_manifold(self, vertices[:, :3], faces, r["vertices"])


class TestCliffInstall(unittest.TestCase):
    def test_matching_survey_required(self):
        with TemporaryDirectory() as tmp:
            old = Path(tmp) / "bedrock"
            new = Path(tmp) / "bedrock_fractures"
            old.mkdir()
            new.mkdir()
            before = b'{"step":0.435}'
            (old / "manifest.json").write_bytes(before)
            doc = dict(
                recipe=build.RECIPE,
                step=build.STEP,
                crease_degrees=build.SHARP,
                prior_manifest_sha256=build.digest(before),
            )
            (new / "manifest.json").write_text(json.dumps(doc))
            v1 = dict(name=build.PARTS[0], original="cliff", sha256="prior")
            v2 = dict(v1, sha256="current", previous="prior", vertices=4, render_vertices=6, euler=2)
            with patch.object(publish.prior, "validate", side_effect=lambda root: [v1 if root == old else v2]):
                self.assertEqual(publish.validate(new, old), [v2])
                v2["previous"] = "different"
                with self.assertRaisesRegex(ValueError, "predecessor"):
                    publish.validate(new, old)
                v2["previous"] = "prior"
                (old / "manifest.json").write_bytes(before + b" ")
                with self.assertRaisesRegex(ValueError, "matched"):
                    publish.validate(new, old)

    def test_mixed_revisions_and_preflight(self):
        rows = [dict(name=name, previous="old" + name, sha256="new" + name) for name in build.PARTS]

        class Model:
            def __init__(self, stamp):
                self.stamp = stamp

        db = {publish.path(r): Model(publish.prior.REVISION + r["previous"]) for r in rows}
        api = SimpleNamespace(
            StaticMesh=Model,
            EditorAssetLibrary=SimpleNamespace(
                does_asset_exist=db.__contains__, load_asset=db.get, get_metadata_tag=lambda obj, k: obj.stamp
            ),
        )
        self.assertEqual(publish.pending(api, rows), list(db))
        first, second, *_rest = rows
        db[publish.path(first)].stamp = publish.REVISION + first["sha256"]
        del db[publish.path(second)]
        self.assertEqual(publish.pending(api, rows), [publish.path(r) for r in rows[2:]])
        db[publish.path(rows[-1])].stamp = publish.prior.REVISION + first["previous"]
        with self.assertRaisesRegex(ValueError, "unrecognised"):
            publish.pending(api, rows)


if __name__ == "__main__":
    unittest.main()
