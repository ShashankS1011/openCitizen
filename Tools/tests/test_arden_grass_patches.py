"""CPU checks for the native grass bake and the editor import contract."""
from __future__ import annotations

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS / "assets"), str(TOOLS / "unreal")]
import build_arden_grass_patches as bake
import import_arden_grass_patches as ingest


def tuft(index):
    # An oblique face exposes incorrect normal scaling. Include both a
    # positive root offset and buried roots, plus non-byte-aligned colour.
    bottom = .007 if index % 2 else -.028
    pos = np.array([[0., bottom, 0.], [.15, .48 + index * .02, 0.], [0., bottom, .27]], "<f4")
    normal = np.cross(pos[1] - pos[0], pos[2] - pos[0])
    return {"POSITION": pos,
            "NORMAL": np.tile(normal / np.linalg.norm(normal), (3, 1)),
            "TEXCOORD_0": np.array([[.17, .91], [.42, .72], [.5, .03]], "<f4"),
            "COLOR_0": np.array([[121, index, 0, 65535], [456, 7, 9, 42211], [15, 13591, 77, 1]], "<u2")}


class GrassPatchTests(unittest.TestCase):
    def test_complete_pack_round_trip(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out = root / "patches"
            for pack, (count, _) in bake.PACKS.items():
                folder = root / pack / "variants"
                folder.mkdir(parents=True)
                for i in range(count):
                    stem = f"SM_Test_Var{chr(65+i)}_OpaqueNanite"
                    data = bake.encode_glb(stem, tuft(i), np.array([0, 1, 2], "<u4"))
                    (folder / (stem + ".glb")).write_bytes(data)
            argv = ["bake", "--source-root", td, "--out-dir", str(out)]
            with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()):
                bake.main()
            manifest = out / "manifest.json"
            rows = ingest.validated_records(manifest)
            self.assertEqual(len(rows), 4)
            self.assertAlmostEqual(json.loads(manifest.read_text())["plan"]["tufts_per_m2"], 50 / 3.24)
            for row in rows:
                self.assertEqual(len(row["sources"]), bake.PACKS[row["pack"]][0])
                self.assertEqual(row["triangles"], 50)
                file = out / row["file"]
                mesh, indices = bake.read_glb(file)
                np.testing.assert_array_equal(indices, np.arange(150))
                placements = row["placements"]
                self.assertEqual([sum(p["band"] == key for p in placements) for key in ("near", "mid", "far")],
                                 [33, 13, 4])
                anchors = np.array([p["anchor_m"][::2] for p in placements])
                self.assertLessEqual(np.linalg.norm(anchors, axis=1).max(), bake.ROOT_RADIUS_M)
                self.assertLess(np.linalg.norm(anchors.mean(axis=0)), .1)
                self.assertTrue((np.ptp(anchors, axis=0) > 1.7).all())
                for i, p in enumerate(placements):
                    face = slice(i*3, i*3+3)
                    original = tuft(ord(p["variant"].split("_Var")[1][0]) - 65)
                    points = mesh["POSITION"][face]
                    self.assertLessEqual(points[:, 1].min(), -.00299)
                    self.assertGreater(points[:, 1].max(), .1)
                    np.testing.assert_array_equal(mesh["TEXCOORD_0"][face], original["TEXCOORD_0"])
                    np.testing.assert_array_equal(mesh["COLOR_0"][face], original["COLOR_0"])
                    normal = np.cross(points[1]-points[0], points[2]-points[0])
                    np.testing.assert_allclose(mesh["NORMAL"][face] @ (normal / np.linalg.norm(normal)),
                                               1., atol=2.e-6)
                # Enumeration order must never alter a baked patch.
                files = sorted((root / row["pack"] / "variants").glob("*.glb"), reverse=True)
                self.assertEqual(bake.bake(row["pack"], files, out)["sha256"], row["sha256"])
            # An old manifest paired with a partial transfer must fail preflight.
            file.write_bytes(file.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError, "incomplete bake"):
                ingest.validated_records(manifest)

    def test_indices_beyond_16_bits(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            source = folder / "SM_Test_VarA_OpaqueNanite.glb"
            attributes = {k: np.tile(v, (512, 1)) for k, v in tuft(0).items()}
            source.write_bytes(bake.encode_glb("mesh", attributes, np.arange(1536, dtype="<u4")))
            result = bake.bake("wild_grass_vlkhcbxia", [source], folder)
            mesh, indices = bake.read_glb(folder / result["file"])
            self.assertEqual(len(mesh["POSITION"]), 76800)
            np.testing.assert_array_equal(indices, np.arange(76800))

    def test_editor_contract(self):
        # Exercise the importer without an editor process. This also ensures
        # the source mesh's own material is reused and its settings stay intact.
        class Properties(SimpleNamespace):
            def get_editor_property(self, name):
                return getattr(self, name)

            def set_editor_property(self, name, value):
                setattr(self, name, value)

        class Mesh(Properties):
            def set_material(self, slot, value):
                self.static_materials[slot].material_interface = value

        base = Properties(blend_mode="opaque")
        material = Properties(get_base_material=lambda: base, get_path_name=lambda: "ExistingMaterial")
        source = Mesh(static_materials=[Properties(material_interface=material)],
                      nanite_settings=Properties(enabled=True))
        box = Properties(min=Properties(x=-140., y=-130., z=-5.), max=Properties(x=140., y=130., z=41.))
        mesh = Mesh(static_materials=[Properties(material_interface=None)], nanite_settings=Properties(),
                    build=Properties(use_full_precision_u_vs=False), collision=1, get_bounding_box=lambda: box)
        sub = Properties(get_simple_collision_count=lambda m: m.collision,
                         remove_collisions=lambda m: setattr(m, "collision", 0),
                         get_lod_build_settings=lambda m, _: m.build,
                         set_lod_build_settings=lambda m, _, b: setattr(m, "build", b),
                         set_nanite_settings=lambda m, ns, _: setattr(m, "nanite_settings", ns))
        ue = Properties(EditorAssetLibrary=Properties(load_asset=lambda _: source), StaticMesh=Mesh,
                        StaticMeshEditorSubsystem=object(), get_editor_subsystem=lambda _: sub,
                        BlendMode=Properties(BLEND_OPAQUE="opaque"),
                        NaniteFallbackTarget=Properties(PERCENT_TRIANGLES="percent"),
                        NaniteShapePreservation=Properties(PRESERVE_AREA="area"))
        row = dict(source="Source", target="Patch", size_m=[2.6, .46, 2.8], bottom_m=-.05,
                   triangles=1024, sources=[])
        ingest.configure(ue, mesh, ingest.source_material(ue, row))
        self.assertIs(ingest.material_slot(mesh), material)
        self.assertEqual(vars(source.nanite_settings), {"enabled": True})
        self.assertTrue(mesh.build.use_full_precision_u_vs)
        self.assertFalse(mesh.build.recompute_normals)
        self.assertEqual(mesh.nanite_settings.fallback_percent_triangles, .05)
        ingest.verify(ue, mesh, material, row)
        mesh.nanite_settings.shape_preservation = "none"
        with self.assertRaises(RuntimeError):
            ingest.verify(ue, mesh, material, row)
        mesh.nanite_settings.shape_preservation = "area"
        box.min.z = 2.
        with self.assertRaises(ValueError):
            ingest.verify(ue, mesh, material, row)
        base.blend_mode = "masked"
        with self.assertRaises(ValueError):
            ingest.source_material(ue, row)


if __name__ == "__main__":
    unittest.main()
