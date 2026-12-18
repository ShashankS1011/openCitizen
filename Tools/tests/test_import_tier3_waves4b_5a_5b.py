#!/usr/bin/env python3
"""Offline unit & contract test suite for the unified UE 5.8 Nanite importer
`Tools/unreal/import_tier3_waves4b_5a_5b.py` (Waves 4B + 5A + 5B = 84 Tier-3 assets).

Verifies:
  1. `py_compile` syntax check on `import_tier3_waves4b_5a_5b.py`.
  2. Exact 100% part-ID parity with all 3 Wave exporters:
       - `export_wave4b_kits.py`              (24 parts)
       - `export_wave5a_outpost_kits.py`      (24 parts)
       - `export_wave5b_interior_and_paneling.py` (36 parts)
       - Total: 24 + 24 + 36 = 84 unique pairwise-disjoint parts.
  3. CLI `--wave 4b|5a|5b|all` argument parsing (default `all`, tolerates UE flags).
  4. Registry parity across all 12 kits (`modular_master_registry.json`) via `--dry-run`.
  5. Mocked UE 5.8 runtime verification:
       - Invokes canonical `import_modular_kits._import_kit_ue(..., force=True)`.
       - Cleanly skips GLBs missing on disk with a warning instead of crashing.
       - Remaps translucent glass slots (`MI_Glass_Clear`, `MI_PBR_Glass_Tinted`) on imported
         Nanite meshes to `MI_PBR_ArchGlass_CurtainWall` and saves dirty meshes.
       - Emits `[script] done` sentinel at completion.

Usage:
  python3 -m unittest Tools/tests/test_import_tier3_waves4b_5a_5b.py -v
"""

from __future__ import annotations

import contextlib
import io
import os
import py_compile
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_BLENDER = REPO_ROOT / "Tools" / "blender"
TOOLS_UNREAL = REPO_ROOT / "Tools" / "unreal"

for _p in (str(TOOLS_BLENDER), str(TOOLS_UNREAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import export_wave4b_kits as exp4b  # noqa: E402
import export_wave5a_outpost_kits as exp5a  # noqa: E402
import export_wave5b_interior_and_paneling as exp5b  # noqa: E402
import import_tier3_waves4b_5a_5b as imp  # noqa: E402

IMPORTER_PATH = TOOLS_UNREAL / "import_tier3_waves4b_5a_5b.py"

EXPECTED_12_KITS: frozenset[str] = frozenset(
    {
        # Wave 4B (4 kits)
        "micro_kit_variants",
        "micro_kit_variants_w2",
        "urban_street_kit",
        "groundworks_kit",
        # Wave 5A (4 kits)
        "arden_outpost_v1",
        "cargo_hub_v1",
        "refinery_v3",
        "starport_town_v2",
        # Wave 5B (4 kits)
        "city_diversity_interiors_kit",
        "city_diversity_interiors_kit_w2",
        "city_diversity_interiors_kit_w3",
        "ship_kit_exterior_paneling",
    }
)


class _FakeMaterial:
    def __init__(self, name: str) -> None:
        self._name = name

    def get_name(self) -> str:
        return self._name


class _FakeStaticMaterialSlot:
    def __init__(self, mat: _FakeMaterial | None) -> None:
        self._mat = mat

    def get_editor_property(self, prop: str):
        if prop == "material_interface":
            return self._mat
        raise KeyError(prop)


class _FakeStaticMesh:
    def __init__(self, mat_names: list[str]) -> None:
        self.slots = [_FakeStaticMaterialSlot(_FakeMaterial(n)) for n in mat_names]
        self.set_calls: list[tuple[int, str]] = []

    def get_editor_property(self, prop: str):
        if prop == "static_materials":
            return self.slots
        raise KeyError(prop)

    def set_material(self, idx: int, mat: _FakeMaterial) -> None:
        self.slots[idx]._mat = mat
        self.set_calls.append((idx, mat.get_name()))


class TestImportTier3Waves4B5A5B(unittest.TestCase):
    """Contract & mocked-UE tests for Tools/unreal/import_tier3_waves4b_5a_5b.py."""

    def test_01_py_compile_syntax_and_sentinels(self) -> None:
        self.assertTrue(IMPORTER_PATH.is_file(), f"Missing importer: {IMPORTER_PATH}")
        py_compile.compile(str(IMPORTER_PATH), doraise=True)

        src = IMPORTER_PATH.read_text(encoding="utf-8")
        self.assertIn("[script] done", src, "Importer must emit '[script] done' sentinel")
        self.assertIn("_import_kit_ue(", src, "Importer must call canonical import_modular_kits._import_kit_ue")
        self.assertIn("force=True", src, "Importer must force re-import upgraded GLBs")
        self.assertIn("MI_PBR_ArchGlass_CurtainWall", src, "Importer must enforce MI_PBR_ArchGlass_CurtainWall remap")

    def test_02_exact_part_id_parity_with_all_3_exporters(self) -> None:
        exp4b_ids = set(exp4b.WAVE4B_PART_IDS)
        exp5a_ids = set(exp5a.WAVE5A_PART_IDS)
        exp5b_ids = set(exp5b.WAVE5B_ALL_PART_IDS)

        self.assertEqual(len(exp4b_ids), 24, "Wave 4B exporter must declare 24 unique parts")
        self.assertEqual(len(exp5a_ids), 24, "Wave 5A exporter must declare 24 unique parts")
        self.assertEqual(len(exp5b_ids), 36, "Wave 5B exporter must declare 36 unique parts")

        self.assertEqual(imp.WAVE4B_PART_IDS, exp4b_ids, "Importer WAVE4B_PART_IDS diverged from export_wave4b_kits.py")
        self.assertEqual(imp.WAVE5A_PART_IDS, exp5a_ids, "Importer WAVE5A_PART_IDS diverged from export_wave5a_outpost_kits.py")
        self.assertEqual(
            imp.WAVE5B_PART_IDS,
            exp5b_ids,
            "Importer WAVE5B_PART_IDS diverged from export_wave5b_interior_and_paneling.py",
        )

        # Pairwise disjoint and exact sum 24 + 24 + 36 = 84
        self.assertEqual(imp.WAVE4B_PART_IDS & imp.WAVE5A_PART_IDS, frozenset())
        self.assertEqual(imp.WAVE4B_PART_IDS & imp.WAVE5B_PART_IDS, frozenset())
        self.assertEqual(imp.WAVE5A_PART_IDS & imp.WAVE5B_PART_IDS, frozenset())
        self.assertEqual(len(imp.ALL_TARGET_PART_IDS), 84)
        self.assertEqual(imp.ALL_TARGET_PART_IDS, exp4b_ids | exp5a_ids | exp5b_ids)

    def test_03_wave_cli_flag_and_resolution(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SPACEGAME_IMPORT_WAVE", None)
            default_args = imp.parse_args([])
            self.assertEqual(default_args.wave, "all")
            self.assertFalse(default_args.dry_run)

        # Tolerates UnrealEditor-Cmd flags via parse_known_args
        ue_args = imp.parse_args(["-Unattended", "-NullRHI", "--wave", "4B", "--dry-run"])
        self.assertEqual(ue_args.wave, "4b")
        self.assertTrue(ue_args.dry_run)

        self.assertEqual(len(imp.resolve_target_part_ids("4b")), 24)
        self.assertEqual(len(imp.resolve_target_part_ids("5a")), 24)
        self.assertEqual(len(imp.resolve_target_part_ids("5b")), 36)
        self.assertEqual(len(imp.resolve_target_part_ids("all")), 84)

        with self.assertRaises(ValueError):
            imp.resolve_target_part_ids("invalid_wave")

    def test_04_dry_run_registry_parity_and_sentinel(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            summary = imp.run_import(wave="all", dry_run=True)
        out = buf.getvalue()

        self.assertIn("[script] done", out)
        self.assertEqual(summary["wave"], "all")
        self.assertEqual(summary["target_count"], 84)
        self.assertEqual(summary["unmatched_in_registry"], [])
        self.assertEqual(summary["skipped_missing_count"], 0)
        self.assertEqual(summary["imported"], 84)
        self.assertEqual({k["kit"] for k in summary["kits"]}, EXPECTED_12_KITS)

        for w, expected_n in (("4b", 24), ("5a", 24), ("5b", 36)):
            buf_w = io.StringIO()
            with contextlib.redirect_stdout(buf_w):
                res_w = imp.run_import(wave=w, dry_run=True)
            self.assertEqual(res_w["target_count"], expected_n)
            self.assertEqual(res_w["unmatched_in_registry"], [])
            self.assertEqual(res_w["imported"], expected_n)
            self.assertIn("[script] done", buf_w.getvalue())

    def test_05_mocked_ue_missing_glb_skip_and_translucent_glass_remap(self) -> None:
        logs: list[str] = []
        warnings: list[str] = []
        saved_assets: list[str] = []

        curtain_mi = _FakeMaterial("MI_PBR_ArchGlass_CurtainWall")
        mesh_with_glass = _FakeStaticMesh(["MI_PBR_BrushedTitanium", "MI_Glass_Clear", "MI_PBR_Glass_Tinted"])
        mesh_clean = _FakeStaticMesh(["MI_PBR_BrushedTitanium", "MI_PBR_PaintedSteel"])

        asset_store = {
            "/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall": curtain_mi,
            "/Game/Art/Modular/urban_street_kit/SM_urb_side_street_24m": mesh_with_glass,
            "/Game/Art/Modular/groundworks_kit/SM_gw_access_ramp_12m": mesh_clean,
        }

        fake_eal = types.SimpleNamespace(
            load_asset=lambda path: asset_store.get(path),
            save_asset=lambda path, only_if_is_dirty=False: saved_assets.append(path),
        )
        fake_unreal = types.SimpleNamespace(
            StaticMesh=_FakeStaticMesh,
            EditorAssetLibrary=fake_eal,
            log=lambda m: logs.append(str(m)),
            log_warning=lambda m: warnings.append(str(m)),
        )

        # Fake registry with 2 present GLBs + 1 missing-on-disk GLB to verify graceful skip
        fake_reg = {
            "modular_kits": [
                {
                    "id": "urban_street_kit",
                    "culture": "urban_street_kit",
                    "ue_content_folder": "/Game/Art/Modular/urban_street_kit",
                    "parts": [
                        {
                            "id": "urb_side_street_24m",
                            "visual_glb": "SourceAssets/generated/loc_kit/urban_street_kit/urb_side_street_24m.glb",
                        },
                        {
                            "id": "urb_back_alley_16m",
                            "visual_glb": "SourceAssets/generated/loc_kit/urban_street_kit/__nonexistent_test__.glb",
                        },
                    ],
                },
                {
                    "id": "groundworks_kit",
                    "culture": "groundworks_kit",
                    "ue_content_folder": "/Game/Art/Modular/groundworks_kit",
                    "parts": [
                        {
                            "id": "gw_access_ramp_12m",
                            "visual_glb": "SourceAssets/generated/loc_kit/groundworks_kit/gw_access_ramp_12m.glb",
                        },
                    ],
                },
            ]
        }

        import_calls: list[tuple[list[str], bool]] = []
        manifest_restore_calls: list[str] = []

        def fake_import_kit_ue(sub_kit, fallback_pct, force):
            pids = [p["id"] for p in sub_kit["parts"]]
            import_calls.append((pids, force))
            return {"imported": len(pids), "skipped": 0}

        fake_imk = types.SimpleNamespace(
            PROJECT=REPO_ROOT,
            DEFAULT_NANITE_FALLBACK_PCT=0.15,
            load_registry=lambda: fake_reg,
            _import_kit_ue=fake_import_kit_ue,
            write_kit_manifest_file=lambda kit, fallback_pct=0.15: manifest_restore_calls.append(kit["culture"]),
        )
        fake_pcpm = types.SimpleNamespace(
            MI_ARCH_GLASS_CURTAINWALL="/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall",
            TRANSLUCENT_GLASS_MI_NAMES=frozenset({"MI_Glass_Clear", "MI_PBR_Glass_Tinted"}),
        )

        with (
            mock.patch.object(imp, "unreal", fake_unreal),
            mock.patch.dict(
                sys.modules,
                {"import_modular_kits": fake_imk, "polish_city_pbr_materials": fake_pcpm},
            ),
        ):
            summary = imp.run_import(wave="4b", dry_run=False)

        # Missing GLB skipped cleanly with warning instead of crashing
        self.assertEqual(summary["imported"], 2)
        self.assertEqual(summary["skipped_missing_count"], 1)
        self.assertEqual(summary["skipped_missing"][0]["part_id"], "urb_back_alley_16m")
        self.assertTrue(
            any("urb_back_alley_16m" in w for w in warnings),
            f"Expected warning for missing GLB, got warnings={warnings}",
        )

        # Canonical _import_kit_ue(..., force=True) called only for on-disk parts + full manifest restored
        self.assertEqual(
            import_calls,
            [(["urb_side_street_24m"], True), (["gw_access_ramp_12m"], True)],
        )
        self.assertEqual(manifest_restore_calls, ["urban_street_kit", "groundworks_kit"])

        # Translucent glass slots remapped to MI_PBR_ArchGlass_CurtainWall & saved
        self.assertEqual(summary["remapped_glass"], 2)
        self.assertEqual(
            mesh_with_glass.set_calls,
            [(1, "MI_PBR_ArchGlass_CurtainWall"), (2, "MI_PBR_ArchGlass_CurtainWall")],
        )
        self.assertEqual(mesh_clean.set_calls, [])
        self.assertEqual(saved_assets, ["/Game/Art/Modular/urban_street_kit/SM_urb_side_street_24m"])

        # Final sentinel emitted
        self.assertEqual(logs[-1], "[script] done")


if __name__ == "__main__":
    unittest.main()
