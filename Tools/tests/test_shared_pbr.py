"""CPU checks for the non-terrain graph upgrade and architectural source guard."""
from __future__ import annotations

import ast
from collections import Counter
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "Tools/unreal"
sys.path.insert(0, str(SCRIPTS))
import pbr_snapshot
import refresh_arch_textures as arch
import refresh_shared_pbr as refresh
import shared_pbr_detail as detail
import tiered_materials as tier
import wyvern_finish_material as finish


def architecture():
    # Exercise the actual fresh import code without executing the much
    # larger editor script or depending on an installed editor.
    path = SCRIPTS / "build_content.py"
    module = ast.parse(path.read_text())
    module.body = [s for s in module.body if (
        isinstance(s, ast.FunctionDef) and s.name in ("_arch_texture_plan", "arch_texture_set")) or (
        isinstance(s, ast.Assign) and getattr(s.targets[0], "id", "") in ("ARCH_TEXTURES", "ARCH_TEX_CACHE"))]
    ns = {"os": os, "PROJECT": "", "ASSETS": SimpleNamespace(does_asset_exist=lambda _: False)}
    exec(compile(module, str(path), "exec"), ns)
    return ns


class TextureTests(unittest.TestCase):
    def test_fresh_build_fails_before_changing_any_asset(self):
        code = architecture()
        self.assertEqual(arch.NAMES, code["ARCH_TEXTURES"])
        calls = []
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"SPACEGAME_ARCH_PREVIEW": "0"}):
            code.update(PROJECT=tmp, import_texture=lambda *args: calls.append(args))
            with self.assertRaisesRegex(RuntimeError, "generate_arch_textures"):
                code["arch_texture_set"]("deck_grate")
            self.assertIsNone(code["ARCH_TEX_CACHE"])
            self.assertEqual(calls, [])
            installed = SimpleNamespace(blueprint_get_size_x=lambda: 1024, blueprint_get_size_y=lambda: 1024)
            code.update(ASSETS=SimpleNamespace(does_asset_exist=lambda _: True, load_asset=lambda _: installed))
            self.assertEqual(code["arch_texture_set"]("concrete_slab"), (installed,) * 3)
            self.assertEqual(calls, [])

    def test_explicit_preview_keeps_existing_targets(self):
        code = architecture()
        touched = []
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"SPACEGAME_ARCH_PREVIEW": "1"}):
            texture = SimpleNamespace(blueprint_get_size_x=lambda: 2048, blueprint_get_size_y=lambda: 2048)
            code.update(PROJECT=tmp, write_png=lambda *args: None,
                        import_texture=lambda path, folder, key, kind: touched.append(key),
                        ASSETS=SimpleNamespace(does_asset_exist=lambda path: path.endswith("_D"),
                                               load_asset=lambda _: texture))
            self.assertIs(code["arch_texture_set"]("armor_plate")[0], texture)
            self.assertEqual(len(touched), 16)
            self.assertFalse(any(k.endswith("_D") for k in touched))

    def test_repair_only_known_stand_ins(self):
        expected = dict(filename="/src/armor_plate_nor.png", fallback="neutral_nor.png",
                        size=[1024, 1024], srgb=False, compression="TC_NORMALMAP")
        row = dict(src="neutral_nor.png", size=[4, 4])
        self.assertEqual(arch.action(expected, row), "replace")
        with self.assertRaises(ValueError):
            arch.action(expected, dict(row, src="ArtistsOriginal.png"))
        real = dict(src="/new/armor_plate_nor.png", size=[1024, 1024], srgb=False,
                    compression="TC_NORMALMAP", vt=False, bias=0, cap=0, resident=True, flip=False)
        self.assertEqual(arch.action(expected, real), "keep")
        self.assertEqual(arch.action(expected, dict(real, flip=True)), "settings")
        with self.assertRaises(ValueError):
            arch.action(expected, dict(real, size=[4096, 4096]))

    def test_immutable_package_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = Path(tmp) / "Content"
            content.mkdir()
            asset = content / "A.uasset"
            asset.write_bytes(b"before")
            asset.with_suffix(".ubulk").write_bytes(b"bulk")
            old = pbr_snapshot.snapshot(content, Path(tmp), ["/Game/A"], "a")
            asset.write_bytes(b"after")
            new = pbr_snapshot.snapshot(content, Path(tmp), ["/Game/A"], "a")
            self.assertNotEqual(old, new)
            self.assertEqual((old / "Content/A.uasset").read_bytes(), b"before")
            self.assertEqual((old / "Content/A.ubulk").read_bytes(), b"bulk")
            self.assertEqual(json.loads((old / "snapshot.json").read_text())["packages"], ["/Game/A"])
            for bad in ("/Game/../outside", "/Engine/BasicShapes/X", "/Game/X.uasset", "/Game//root"):
                with self.assertRaises(ValueError):
                    pbr_snapshot.snapshot(content, Path(tmp), [bad], "a")

    @unittest.skipUnless((arch.ROOT / "deck_grate/deck_grate_arm.png").exists(), "generate_arch_textures first")
    def test_real_generated_files(self):
        items = arch.sources()
        self.assertEqual(len(items), 24)
        self.assertFalse(any("_fallback" in v["filename"] for v in items.values()))
        self.assertTrue(all(min(v["size"]) >= 1024 for v in items.values()))
        code = architecture()
        entries = code["_arch_texture_plan"](arch.FOLDER, arch.ROOT)
        for triplet in entries.values():
            self.assertEqual([v[2] for v in triplet], ["color", "normal", "data"])
            for source, name, _ in triplet:
                self.assertEqual(str(Path(source).resolve()), items[arch.FOLDER + "/" + name]["filename"])


class ShaderTests(unittest.TestCase):
    def test_confirm_saved_hashes_and_reject_unknown(self):
        self.assertEqual(detail.sha(tier.TIERED_MASTER_HLSL), detail.OLD_HIGH)
        self.assertEqual(detail.sha(tier.TIERED_MASTER_SM5_HLSL), detail.OLD_LOW)
        self.assertEqual(detail.sha(finish.COAT), detail.OLD_COAT)
        with self.assertRaises(ValueError):
            detail.high_shader(tier.TIERED_MASTER_SM5_HLSL)
        with self.assertRaises(ValueError):
            detail.finish_shader(finish.COAT + "pending")

    def test_full_and_coat_response(self):
        code = detail.high_shader(tier.TIERED_MASTER_HLSL)
        coat = detail.finish_shader(finish.COAT)
        for text in (code, coat):
            self.assertIn("sign(pbrDet)/max(abs(pbrDet)", text)
            self.assertIn("ddx(pbrHeight)", text)
            self.assertIn("ddy(pbrHeight)", text)
            self.assertEqual(text.count("{"), text.count("}"))
            self.assertNotIn("PixelDepthOffset", text)
        self.assertEqual(code.count("SG.ProjectRise("), 3)
        self.assertEqual(code.count("TPackedSampler"), 4)
        for assignment in ("aoTex = fabric.r", "roughTex = fabric.g", "metalTex = fabric.b", "dispTex = fabric.a"):
            self.assertEqual(code.count(assignment), 2)
        self.assertIn("Parameters.TangentToWorld[1]", code)
        self.assertIn("UV * UVScale", code)
        self.assertIn("float reliefFade", code)
        self.assertIn("puddleCore * 0.98", code)
        self.assertIn("snowMask * 0.78", code)
        self.assertEqual(coat.count("TDispSampler"), 3)
        self.assertEqual(coat.count("TMetalSampler"), 3)
        self.assertIn("cam < 23. && SurfaceDetail > .001 && Rubber < .5", coat)
        for line in finish.COAT.splitlines():
            if line.startswith(("float2 uv", "colour ", "float4 caps", "float4 side", "float4 nose")):
                self.assertIn(line, coat)

    def test_signed_height_and_projected_normal(self):
        # Derivative of h(u,v) = .06u - .02v. Rotations and mirrored faces
        # must yield the same downhill rise as a DirectX normal texture.
        def cross(a, b):
            return tuple(a[i-2]*b[i-1] - a[i-1]*b[i-2] for i in range(3))

        def dot(a, b):
            return sum(x*y for x, y in zip(a, b))

        for axis in range(3):
            u, v = [i for i in range(3) if i != axis]
            for sign in (-1., 1.):
                n = [0.] * 3
                n[axis] = sign
                derivative = [0.] * 3
                derivative[u], derivative[v] = .06, -.02
                for handedness in (-1., 1.):
                    dx, dy = [0.] * 3, [0.] * 3
                    dx[u], dx[v], dy[u], dy[v] = .004, .001, -.0003, .003*handedness
                    rx, ry = cross(dy, n), cross(n, dx)
                    det = dot(dx, rx)
                    for j in range(3):
                        rise = -(rx[j]*dot(dx, derivative) + ry[j]*dot(dy, derivative)) / det
                        self.assertAlmostEqual(rise, -derivative[j], 7)

    def test_genuine_height_and_metal_gates(self):
        base = "/Game/Materials/PBR/Textures/ShipPaneling/T_ScHullPanelLight4k"
        maps = {key+"Tex": base + "_" + key for key in ("Col", "Nor", "Rough", "AO", "Metal", "Disp")}
        path = "/Game/Art/Ships/V7/Wyvern/Refit/MI_Wyv_Wave"
        self.assertEqual(detail.response(path, maps, {}, {})[0], (1.65, .27782, 0.))
        trim = detail.response(path, maps, {"PhysicalSizeM": 1.}, {})[0]
        self.assertAlmostEqual(trim[0], 1.65 / 4.)
        alias = dict(maps, DispTex=maps["AOTex"], MetalTex="/Game/DarkMetal_Metal")
        self.assertEqual(detail.response(path, alias, {}, {})[0], (0., 0., 0.))
        self.assertEqual(detail.response("/Game/Elsewhere", maps, {}, {})[0], (0., 0., 0.))
        self.assertEqual(detail.response(path, dict(maps, NorTex="/Game/Other_Nor"), {}, {})[0], (0., 0., 0.))
        self.assertEqual(detail.response(path[:-4] + "Seal", maps, {}, {})[0][1], 0.)

    def test_calibrated_uniform_bounds(self):
        scans = {"/Game/Cloth/Weave": {"scale_m": .0003}}
        path = detail.OUTFITS[0] + "WoolTrimDark"
        maps = {"ColTex": "/Game/Cloth/Weave_BC", "NorTex": "/Game/Cloth/Weave_N",
                "DispTex": "/Game/Plaster_Disp"}
        values, packed, reason = detail.response(path, maps, {}, scans)
        self.assertAlmostEqual(values[0], .114)
        self.assertEqual(values[2], 1.)
        self.assertEqual((packed, reason), ("/Game/Cloth/Weave_ORM", "packed"))
        self.assertIsNone(detail.response("/Game/MetaHumans/CustomOutfits/Orbital", maps, {}, scans)[1])
        with self.assertRaises(ValueError):
            detail.response(path, maps, {}, {})

    def test_inheritance_rechecks_after_parent_update(self):
        parent = SimpleNamespace(response=(0., 0., 0.), parent=None)
        child = SimpleNamespace(response=None, parent=parent)
        objects = {"parent": parent, "child": child}

        def read(mi, name):
            self.assertEqual(name, "ScanResponse")
            rgb = mi.response if mi.response is not None else mi.parent.response
            return SimpleNamespace(r=rgb[0], g=rgb[1], b=rgb[2])

        def set_value(mi, name, value):
            mi.response = value[:3]
            return False  # UE 5.8 setters return false even on success

        edit = SimpleNamespace(get_material_instance_vector_parameter_value=read,
                               set_material_instance_vector_parameter_value=set_value,
                               update_material_instance=lambda mi: None)
        store = SimpleNamespace(load_asset=objects.__getitem__, save_loaded_asset=lambda *a, **kw: True)
        fake = SimpleNamespace(MaterialEditingLibrary=edit, EditorAssetLibrary=store, LinearColor=lambda *v: v)
        rows = {"child": dict(response=(0., 0., 0.), packed=None, depth=2),
                "parent": dict(response=(1.65, .27782, 0.), packed=None, depth=1)}
        self.assertEqual(refresh.bind_instances(fake, rows), ["parent", "child"])
        self.assertEqual(child.response, (0., 0., 0.))
        self.assertEqual(refresh.bind_instances(fake, rows), [])
        edit.set_material_instance_vector_parameter_value = lambda *a: True
        rows["child"]["response"] = (1., 0., 0.)
        with self.assertRaisesRegex(RuntimeError, "Verification failed"):
            refresh.bind_instances(fake, rows)

    def test_both_mi_setters_report_false_in_ue58(self):
        path = "/Game/Outfit"
        target = "/Game/Cloth_ORM"
        fake_mi = SimpleNamespace(mask=None, rgb=(0., 0., 0.))
        mask = SimpleNamespace(get_path_name=lambda: target + ".Cloth_ORM")
        objects = {path: fake_mi, target: mask}
        writes = []

        def assign(mi, field, value):
            setattr(mi, field, value)
            return False

        edit = SimpleNamespace(
            get_material_instance_vector_parameter_value=lambda mi, k: SimpleNamespace(**dict(zip("rgb", mi.rgb))),
            set_material_instance_vector_parameter_value=lambda mi, k, v: assign(mi, "rgb", v[:3]),
            get_material_instance_texture_parameter_value=lambda mi, k: mi.mask,
            set_material_instance_texture_parameter_value=lambda mi, k, v: assign(mi, "mask", v))
        store = SimpleNamespace(load_asset=objects.__getitem__,
                                save_loaded_asset=lambda mi, **kw: writes.append(mi) is None)
        fake = SimpleNamespace(MaterialEditingLibrary=edit, EditorAssetLibrary=store, LinearColor=lambda *v: v)
        rows = {path: dict(response=(.125, 0., 1.), packed=target, depth=1)}
        self.assertEqual(refresh.bind_instances(fake, rows), [path])
        self.assertIs(fake_mi.mask, mask)
        self.assertEqual(refresh.bind_instances(fake, rows), [])
        self.assertEqual(writes, [fake_mi])
        fake_mi.mask = None
        edit.set_material_instance_texture_parameter_value = lambda *args: True
        with self.assertRaisesRegex(RuntimeError, "Verification failed"):
            refresh.bind_instances(fake, rows)
        self.assertEqual(writes, [fake_mi])

    def test_real_normal_and_height_conventions(self):
        try:
            import numpy as np
            from PIL import Image
        except ImportError:
            self.skipTest("The optional source audit needs Pillow and NumPy")
        if not tier.MANIFEST_PATH.exists():
            self.skipTest("Requires the local PBR scan library")
        stock = json.loads(tier.MANIFEST_PATH.read_text())["materials"]
        sources = []
        for key, item in stock.items():
            label = "T_PBR_" + "".join(w.capitalize() for w in key.split("_"))
            if label in detail.STOCK and item["maps"].get("disp"):
                self.assertEqual(detail.STOCK[label][0], item["physical_size_m"])
                sources.append((label, tier.PBR_LIB_DIR / item["maps"]["nor_gl"],
                                tier.PBR_LIB_DIR / item["maps"]["disp"], True))
        for kind in ("panel_light", "panel_dark", "greeble_trim"):
            label = "T_ScHull" + "".join(w.capitalize() for w in kind.split("_")) + "4k"
            stem = "sc_hull_" + kind + "_4k"
            sources.append((label, tier.SHIP_TEX_DIR / (stem + "_nor.png"),
                            tier.SHIP_TEX_DIR / (stem + "_height.png"), False))
        if not all(n.is_file() and h.is_file() for _, n, h, _ in sources):
            self.skipTest("Requires the generated panel and scanned PBR sources")
        self.assertEqual(len(sources), 17)
        for family, nor, height, flip in sources:
            with self.subTest(family=family):
                with Image.open(height) as texture:
                    width = texture.width
                    region = (0, 0, 1024, 1024)
                    h = np.asarray(texture.crop(region).convert("L"), dtype=np.float32) / 255.
                with Image.open(nor) as texture:
                    self.assertEqual(texture.width, width)
                    n = np.asarray(texture.crop(region).convert("RGB"), dtype=np.float32) / 127.5 - 1.
                if flip:
                    n[:, :, 1] *= -1.
                dv, du = np.gradient(h)
                self.assertGreater(float(h.std()), .007)
                for axis, slope in enumerate((du, dv)):
                    xy = n[:, :, axis]
                    # Near-flat channels on a one-axis corrugation are
                    # below scan/compression noise. Never flip from those.
                    if xy.std() >= .04:
                        corr = np.corrcoef(xy.ravel(), -slope.ravel())[0, 1]
                        self.assertGreater(corr, .20)
                physical, mm, _ = detail.STOCK[family]
                raw = np.hypot(du, dv) * mm * .001 * width / physical
                rise = raw / np.sqrt(1. + 30.8642 * raw * raw)
                self.assertGreater(float(rise.mean()), .0005)
                self.assertLessEqual(float(rise.max()), .181)

    @unittest.skipUnless((ROOT / "Saved/Review/graph19.json").is_file() and detail.SCAN_MANIFEST.is_file(),
                         "requires saved editor census and calibrated cloth manifest")
    def test_baseline_editor_census(self):
        census = json.loads((ROOT / "Saved/Review/graph19.json").read_text())
        scans = detail.cloth_scans(json.loads(detail.SCAN_MANIFEST.read_text()))
        rows = [detail.response(key, row["textures"], {}, scans) for key, row in census["materials"].items()
                if row.get("master") == detail.TIER and row.get("textures")]
        self.assertEqual(len(rows), 203)
        self.assertEqual(Counter(reason for _, _, reason in rows),
                         {"packed": 10, "matched": 146, "unmatched set": 2,
                          "outfit coating": 6, "no matching height": 39})
        self.assertEqual(len({packed for _, packed, _ in rows if packed}), 8)
        for _, packed, _ in rows:
            if packed:
                self.assertIn(packed, census["textures"])
        for path, _ in refresh.TEXTURES.values():
            self.assertIn(path, census["textures"])
        refs = sum(any(n.get("texture", "").startswith(arch.FOLDER + "/") for n in m["graph"].values())
                   for m in census["masters"].values())
        self.assertEqual(refs, 181)


if __name__ == "__main__":
    unittest.main()

