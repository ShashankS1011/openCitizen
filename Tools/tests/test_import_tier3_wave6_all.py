#!/usr/bin/env python3
"""Offline unit & contract test suite for the unified Wave 6 Full-Game UE 5.8 Nanite Importer
`Tools/unreal/import_tier3_wave6_all.py` (Waves 6A-6I = 510 parts across 34 kits + auto-discovered Wave 6J).

Verifies:
  1. `py_compile` syntax check and canonical contract sentinels (`[script] done`,
     `_import_kit_ue(..., force=True)`, `write_kit_manifest_file`, `MI_PBR_ArchGlass_CurtainWall`).
  2. Exact per-wave & per-kit part counts across all 9 core Wave 6A-6I exporters (510 unique parts,
     34 kits, pairwise-disjoint) + automatic Wave 6J discovery (both when present AND when absent).
  3. Exact kit key parity against `import_modular_kits` canonical registry (`load_registry()` +
     `_load_shanty_modular_kit()` + synthesized `cinder_foundry_city_kit`) and
     `build_master_registry` kit specs.
  4. CLI `--wave 6a|...|6j|all`, comma-separated `--wave 6a,6b`, `SPACEGAME_IMPORT_WAVE` env var
     routing, UnrealEditor-Cmd extra-flag tolerance, and invalid-wave rejection.
  5. End-to-end offline `--wave all --dry-run`, per-wave dry-runs, comma-separated dry-runs, and
     standalone CLI subprocess execution.
  6. Glass-remap safety (`MI_PBR_Glass_Tinted`, `MI_PBR_Glass_Clear`, `MI_Glass_Clear`,
     `MI_Glass_Architectural`, `MI_PBR_WaterBasin`, etc. -> `MI_PBR_ArchGlass_CurtainWall`, while
     never touching opaque `MI_PBR_ArchGlass_*`) + full mocked UE 5.8 runtime verification
     (canonical `_import_kit_ue(..., force=True)`, paired `_c.glb` preservation, full manifest
     restore, graceful missing-GLB skip, `[script] done` final sentinel).

Usage:
  python3 -m unittest Tools/tests/test_import_tier3_wave6_all.py -v
"""

from __future__ import annotations

import contextlib
import io
import os
import py_compile
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_UNREAL = REPO_ROOT / "Tools" / "unreal"
TOOLS_ASSETS = REPO_ROOT / "Tools" / "assets"

for _p in (str(TOOLS_UNREAL), str(TOOLS_ASSETS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import import_modular_kits as imk  # noqa: E402
import import_tier3_wave6_all as imp  # noqa: E402

IMPORTER_PATH = TOOLS_UNREAL / "import_tier3_wave6_all.py"

EXPECTED_CORE_WAVE_COUNTS: dict[str, dict[str, int]] = {
    "6a": {
        "shanty_v3": 12,
        "kharis_wall_gate_kit": 14,
        "outpost_interior_frontier_kit": 12,
    },
    "6b": {
        "refinery_v3": 6,
        "cargo_hub_v1": 4,
        "arden_outpost_v1": 4,
        "starport_town_v2": 4,
    },
    "6c": {
        "city_diversity_interiors_kit": 8,
        "city_diversity_interiors_kit_w2": 8,
        "city_diversity_interiors_kit_w3": 8,
    },
    "6d": {
        "outpost_interior_military_kit": 23,
        "outpost_interior_industrial_kit": 18,
        "homestead_v3": 14,
    },
    "6e": {
        "megacity_v6": 13,
        "megacity_industrial_v1": 10,
        "vesper_glacier_city_kit": 16,
        "cinder_foundry_city_kit": 16,
    },
    "6f": {
        "urban_street_kit": 10,
        "groundworks_kit": 9,
        "macro_arch_kit": 18,
        "orbital_v3": 12,
        "mine_v3": 10,
        "mine_pit_kit": 6,
    },
    "6g": {
        "micro_kit": 47,
        "micro_kit_living_civic": 22,
        "micro_kit_frontier": 23,
    },
    "6h": {
        "micro_kit_urban_streetscape": 17,
        "micro_kit_high_society": 20,
        "micro_kit_underworld_grunge": 20,
        "micro_kit_hangar_armory": 18,
    },
    "6i": {
        "micro_kit_transit_systems": 18,
        "micro_kit_vertical_and_maritime": 18,
        "micro_kit_variants": 26,
        "micro_kit_variants_w2": 26,
    },
}

EXPECTED_CORE_WAVE_TOTALS: dict[str, int] = {
    w: sum(kits.values()) for w, kits in EXPECTED_CORE_WAVE_COUNTS.items()
}

EXPECTED_WAVE6J_KITS: tuple[str, ...] = (
    "shanty_modular",
    "shanty_v2",
    "military_v3",
    "military_v4_5",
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


class TestImportTier3Wave6All(unittest.TestCase):
    """Contract, parity, CLI routing & mocked-UE tests for Tools/unreal/import_tier3_wave6_all.py."""

    def test_01_py_compile_syntax_and_sentinels(self) -> None:
        self.assertTrue(IMPORTER_PATH.is_file(), f"Missing importer: {IMPORTER_PATH}")
        py_compile.compile(str(IMPORTER_PATH), doraise=True)

        src = IMPORTER_PATH.read_text(encoding="utf-8")
        self.assertIn("[script] done", src, "Importer must emit '[script] done' sentinel")
        self.assertIn("_import_kit_ue(", src, "Importer must call canonical import_modular_kits._import_kit_ue")
        self.assertIn("force=True", src, "Importer must force re-import upgraded Wave 6 GLBs")
        self.assertIn("write_kit_manifest_file(", src, "Importer must restore full kit UE manifests")
        self.assertIn("MI_PBR_ArchGlass_CurtainWall", src, "Importer must enforce opaque ArchGlass remap")
        self.assertIn("SPACEGAME_IMPORT_WAVE", src, "Importer must read SPACEGAME_IMPORT_WAVE env var")

    def test_02_exact_wave6a_to_6i_counts_disjointness_and_wave6j_autodiscovery(self) -> None:
        seen_core_parts: set[str] = set()
        seen_core_kits: list[str] = []

        for wave_id, expected_kits in EXPECTED_CORE_WAVE_COUNTS.items():
            kit_parts = imp.discover_wave_kit_parts(wave_id)
            actual_counts = {k: len(v) for k, v in kit_parts.items()}
            self.assertEqual(
                actual_counts,
                expected_kits,
                f"Wave {wave_id.upper()} kit/part counts diverged: got {actual_counts}, expected {expected_kits}",
            )
            self.assertEqual(tuple(kit_parts.keys()), tuple(expected_kits.keys()))
            self.assertEqual(sum(actual_counts.values()), EXPECTED_CORE_WAVE_TOTALS[wave_id])

            wave_pids = [pid for pids in kit_parts.values() for pid in pids]
            self.assertEqual(len(wave_pids), len(set(wave_pids)), f"Duplicate part IDs inside Wave {wave_id}")
            overlap = seen_core_parts & set(wave_pids)
            self.assertEqual(overlap, set(), f"Wave {wave_id} overlapped previous wave parts: {overlap}")
            seen_core_parts.update(wave_pids)
            seen_core_kits.extend(kit_parts.keys())

        self.assertEqual(len(seen_core_kits), 34, "Waves 6A-6I must cover exactly 34 kits")
        self.assertEqual(len(set(seen_core_kits)), 34, "Waves 6A-6I kit keys must be pairwise distinct")
        self.assertEqual(len(seen_core_parts), 510, "Waves 6A-6I must total exactly 510 unique parts")

        # Auto-discovery of Wave 6J when present
        self.assertEqual(imp.WAVE_KIT_KEYS["6j"], EXPECTED_WAVE6J_KITS)
        if imp.is_wave6j_available():
            w6j_map = imp.discover_wave_kit_parts("6j")
            self.assertEqual(tuple(w6j_map.keys()), EXPECTED_WAVE6J_KITS)
            w6j_pids = [pid for pids in w6j_map.values() for pid in pids]
            self.assertGreater(len(w6j_pids), 0)
            self.assertEqual(len(w6j_pids), len(set(w6j_pids)))
            self.assertEqual(seen_core_parts & set(w6j_pids), set())

        # Graceful auto-discovery when Wave 6J exporter is NOT present
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            self.assertFalse(imp.is_wave6j_available(project_root=tmp_root))
            self.assertEqual(imp.parse_wave_selection("all", project_root=tmp_root), imp.CORE_WAVE_ORDER)
            self.assertEqual(imp.discover_wave_kit_parts("6j", project_root=tmp_root), {})

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                res_6j = imp.run_import(wave="6j", dry_run=True, project_root=tmp_root)
            self.assertEqual(res_6j["imported"], 0)
            self.assertEqual(res_6j["target_count"], 0)
            self.assertFalse(res_6j["wave6j_available"])
            self.assertFalse(res_6j["waves"]["6j"]["available"])
            self.assertIn("[script] done", buf.getvalue())

    def test_03_exact_kit_key_parity_with_import_modular_kits_registry(self) -> None:
        kit_lookup = imp._build_kit_lookup(imk, project_root=REPO_ROOT)

        # Every kit key across Waves 6A-6I + 6J must exist in the canonical lookup
        all_expected_kits = [k for kits in EXPECTED_CORE_WAVE_COUNTS.values() for k in kits] + list(
            EXPECTED_WAVE6J_KITS
        )
        for kit_key in all_expected_kits:
            self.assertIn(kit_key, kit_lookup, f"Wave 6 kit '{kit_key}' missing from canonical kit lookup")
            kit = kit_lookup[kit_key]
            self.assertTrue(
                str(kit.get("ue_content_folder", "")).startswith("/Game/Art/Modular/"),
                f"Invalid UE content folder for {kit_key}: {kit.get('ue_content_folder')}",
            )

        # Verify parity against Tools/assets/build_master_registry.py for all standard registry kits
        import build_master_registry as bmr

        bmr_kits = {
            spec["culture"]
            for spec in (
                bmr.TIER1_MICRO_KIT_SPECS
                + bmr.OPTIONAL_TIER1_MICRO_KITS
                + bmr.FLAGSHIP_KIT_SPECS
            )
        }
        synthesized_special_kits = {"shanty_modular", "cinder_foundry_city_kit"}
        for kit_key in all_expected_kits:
            if kit_key in synthesized_special_kits:
                continue
            self.assertIn(
                kit_key,
                bmr_kits,
                f"Wave 6 kit '{kit_key}' missing from build_master_registry specs",
            )

        # Verify synthesized cinder_foundry_city_kit is 100% compatible with import_modular_kits.build_kit_ue_manifest
        cf_kit = imp._synthesize_cinder_foundry_city_kit(REPO_ROOT)
        self.assertEqual(cf_kit["culture"], "cinder_foundry_city_kit")
        self.assertEqual(cf_kit["ue_content_folder"], "/Game/Art/Modular/CinderFoundryCity")
        self.assertEqual(len(cf_kit["parts"]), 16)
        cf_manifest = imk.build_kit_ue_manifest(cf_kit)
        self.assertEqual(cf_manifest["part_count"], 16)
        self.assertEqual(cf_manifest["ue_content_folder"], "/Game/Art/Modular/CinderFoundryCity")

    def test_04_cli_and_env_var_wave_routing(self) -> None:
        # Default without env var -> all
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SPACEGAME_IMPORT_WAVE", None)
            args = imp.parse_args([])
            self.assertEqual(args.wave, "all")
            self.assertFalse(args.dry_run)

        # Single wave via SPACEGAME_IMPORT_WAVE
        with mock.patch.dict(os.environ, {"SPACEGAME_IMPORT_WAVE": "6D"}, clear=False):
            args = imp.parse_args([])
            self.assertEqual(args.wave, "6d")
            self.assertEqual(imp.parse_wave_selection(args.wave), ("6d",))

        # Comma-separated waves via SPACEGAME_IMPORT_WAVE
        with mock.patch.dict(os.environ, {"SPACEGAME_IMPORT_WAVE": "6a, 6b, 6a"}, clear=False):
            args = imp.parse_args([])
            self.assertEqual(imp.parse_wave_selection(args.wave), ("6a", "6b"))

        # Explicit CLI --wave overrides SPACEGAME_IMPORT_WAVE and tolerates UnrealEditor-Cmd flags
        with mock.patch.dict(os.environ, {"SPACEGAME_IMPORT_WAVE": "6g"}, clear=False):
            ue_args = imp.parse_args(["-Unattended", "-NullRHI", "--wave", "6E,6F", "--dry-run"])
            self.assertEqual(ue_args.wave, "6e,6f")
            self.assertTrue(ue_args.dry_run)
            self.assertEqual(imp.parse_wave_selection(ue_args.wave), ("6e", "6f"))

        # Empty SPACEGAME_IMPORT_WAVE falls back cleanly to all
        with mock.patch.dict(os.environ, {"SPACEGAME_IMPORT_WAVE": "   "}, clear=False):
            args = imp.parse_args([])
            self.assertEqual(args.wave, "all")

        # Invalid wave tokens raise ValueError
        for bad in ("", "   ", "invalid", "6z", "6a,6z", "5b"):
            with self.assertRaises(ValueError, msg=f"Expected ValueError for bad wave spec {bad!r}"):
                imp.parse_wave_selection(bad)

    def test_05_dry_run_all_per_wave_comma_and_subprocess(self) -> None:
        # Full --wave all dry-run
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            summary = imp.run_import(wave="all", dry_run=True)
        out = buf.getvalue()

        self.assertIn("[script] done", out)
        self.assertEqual(summary["wave"], "all")
        self.assertEqual(summary["unmatched_in_registry"], [])

        expected_total = 510
        expected_kit_count = 34
        if imp.is_wave6j_available():
            w6j_count = sum(len(v) for v in imp.discover_wave_kit_parts("6j").values())
            expected_total += w6j_count
            expected_kit_count += 4
            self.assertEqual(summary["selected_waves"], list(imp.ALL_WAVE_ORDER))
        else:
            self.assertEqual(summary["selected_waves"], list(imp.CORE_WAVE_ORDER))

        self.assertEqual(summary["target_count"], expected_total)
        self.assertEqual(len(summary["kits"]), expected_kit_count)
        self.assertEqual(summary["imported"] + summary["skipped_missing_count"], expected_total)

        # Every individual core wave 6A..6I
        for wave_id, expected_n in EXPECTED_CORE_WAVE_TOTALS.items():
            buf_w = io.StringIO()
            with contextlib.redirect_stdout(buf_w):
                res_w = imp.run_import(wave=wave_id, dry_run=True)
            self.assertEqual(res_w["selected_waves"], [wave_id])
            self.assertEqual(res_w["target_count"], expected_n)
            self.assertEqual(res_w["unmatched_in_registry"], [])
            self.assertEqual(res_w["imported"] + res_w["skipped_missing_count"], expected_n)
            self.assertIn("[script] done", buf_w.getvalue())

        # Comma-separated multi-wave batch: 6a,6b -> 38 + 18 = 56 parts across 7 kits
        buf_ab = io.StringIO()
        with contextlib.redirect_stdout(buf_ab):
            res_ab = imp.run_import(wave="6a,6b", dry_run=True)
        self.assertEqual(res_ab["selected_waves"], ["6a", "6b"])
        self.assertEqual(res_ab["target_count"], 56)
        self.assertEqual(res_ab["unmatched_in_registry"], [])
        self.assertEqual(res_ab["imported"], 56)
        self.assertEqual(len(res_ab["kits"]), 7)
        self.assertIn("[script] done", buf_ab.getvalue())

        # Standalone CLI execution via subprocess (`--wave all --dry-run`)
        proc = subprocess.run(
            [sys.executable, str(IMPORTER_PATH), "--wave", "all", "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"CLI dry-run failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertIn("[script] done", proc.stdout)

    def test_06_glass_remap_safety_and_mocked_ue_pipeline(self) -> None:
        # 1. Direct predicate unit checks
        for translucent in (
            "MI_PBR_Glass_Tinted",
            "MI_PBR_Glass_Clear",
            "MI_Glass_Clear",
            "MI_Glass_Architectural",
            "MI_PBR_WaterBasin",
            "MI_Glass_Frosted",
            "MI_PBR_Glass_Canopy",
        ):
            self.assertTrue(
                imp.is_translucent_glass_mi_name(translucent),
                f"Expected translucent glass MI '{translucent}' to be flagged for remap",
            )
        for opaque in (
            "MI_PBR_ArchGlass_CurtainWall",
            "MI_PBR_ArchGlass_WarmDesert",
            "MI_PBR_BrushedTitanium",
            "MI_PBR_ConcreteBrutalist",
            "MI_Emissive_Cyan",
            "",
        ):
            self.assertFalse(
                imp.is_translucent_glass_mi_name(opaque),
                f"Opaque material '{opaque}' must NOT be remapped",
            )

        # 2. Full mocked UE 5.8 import run with:
        #    - 2 present GLBs (one with an auto-discovered paired `_c.glb` collider!)
        #    - 1 missing-on-disk GLB (gracefully skipped with warning)
        #    - All translucent glass MI variants remapped to MI_PBR_ArchGlass_CurtainWall
        #    - Full kit UE manifest restored after subset re-import
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            glb_a = tmp_root / "SourceAssets/generated/loc_kit/shanty_v3/sh3_hull_rib_arch_24m.glb"
            col_a = tmp_root / "SourceAssets/generated/loc_kit/shanty_v3/sh3_hull_rib_arch_24m_c.glb"
            glb_b = tmp_root / "SourceAssets/generated/loc_kit/refinery_v3/rf3_cracker_monolith_150m.glb"
            glb_a.parent.mkdir(parents=True, exist_ok=True)
            glb_b.parent.mkdir(parents=True, exist_ok=True)
            glb_a.write_bytes(b"glTF")
            col_a.write_bytes(b"glTF")
            glb_b.write_bytes(b"glTF")

            logs: list[str] = []
            warnings: list[str] = []
            saved_assets: list[str] = []

            curtain_mi = _FakeMaterial("MI_PBR_ArchGlass_CurtainWall")
            mesh_with_glass = _FakeStaticMesh(
                [
                    "MI_PBR_BrushedTitanium",
                    "MI_PBR_Glass_Tinted",
                    "MI_PBR_Glass_Clear",
                    "MI_Glass_Clear",
                    "MI_PBR_ArchGlass_CurtainWall",
                ]
            )
            mesh_clean = _FakeStaticMesh(["MI_PBR_ConcreteBrutalist", "MI_PBR_DarkSlateMetal"])

            asset_store = {
                "/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall": curtain_mi,
                "/Game/Art/Modular/shanty_v3/SM_sh3_hull_rib_arch_24m": mesh_with_glass,
                "/Game/Art/Modular/refinery_v3/SM_rf3_cracker_monolith_150m": mesh_clean,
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

            fake_reg = {
                "modular_kits": [
                    {
                        "id": "shanty_v3",
                        "culture": "shanty_v3",
                        "dir_name": "shanty_v3",
                        "ue_content_folder": "/Game/Art/Modular/shanty_v3",
                        "parts": [
                            {
                                "id": "sh3_hull_rib_arch_24m",
                                "visual_glb": "SourceAssets/generated/loc_kit/shanty_v3/sh3_hull_rib_arch_24m.glb",
                                "collision_glb": None,
                                "collision_valid": False,
                            },
                            {
                                "id": "sh3_cantilever_salvage_pad_24m",
                                "visual_glb": "SourceAssets/generated/loc_kit/shanty_v3/__missing_test__.glb",
                                "collision_glb": None,
                                "collision_valid": False,
                            },
                            {
                                "id": "sh3_untouched_sibling_part",
                                "visual_glb": "SourceAssets/generated/loc_kit/shanty_v3/sh3_untouched_sibling_part.glb",
                            },
                        ],
                    },
                    {
                        "id": "refinery_v3",
                        "culture": "refinery_v3",
                        "dir_name": "refinery_v3",
                        "ue_content_folder": "/Game/Art/Modular/refinery_v3",
                        "parts": [
                            {
                                "id": "rf3_cracker_monolith_150m",
                                "visual_glb": "SourceAssets/generated/loc_kit/refinery_v3/rf3_cracker_monolith_150m.glb",
                                "collision_glb": None,
                                "collision_valid": False,
                            },
                        ],
                    },
                ]
            }

            import_calls: list[tuple[str, list[str], bool, list[bool]]] = []
            manifest_restore_calls: list[tuple[str, int]] = []

            def fake_import_kit_ue(sub_kit, fallback_pct, force):
                pids = [p["id"] for p in sub_kit["parts"]]
                col_flags = [bool(p.get("collision_valid")) for p in sub_kit["parts"]]
                import_calls.append((sub_kit["culture"], pids, force, col_flags))
                return {"imported": len(pids), "skipped": 0}

            fake_imk = types.SimpleNamespace(
                PROJECT=tmp_root,
                DEFAULT_NANITE_FALLBACK_PCT=0.15,
                load_registry=lambda: fake_reg,
                _import_kit_ue=fake_import_kit_ue,
                write_kit_manifest_file=lambda kit, fallback_pct=0.15: manifest_restore_calls.append(
                    (kit["culture"], len(kit["parts"]))
                ),
            )
            fake_pcpm = types.SimpleNamespace(
                MI_ARCH_GLASS_CURTAINWALL="/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall",
                TRANSLUCENT_GLASS_MI_NAMES=frozenset({"MI_Glass_Clear", "MI_PBR_Glass_Tinted"}),
            )

            fake_wave_manifests = {
                "6a": {"shanty_v3": ("sh3_hull_rib_arch_24m", "sh3_cantilever_salvage_pad_24m")},
                "6b": {"refinery_v3": ("rf3_cracker_monolith_150m",)},
            }

            with (
                mock.patch.object(imp, "unreal", fake_unreal),
                mock.patch.object(
                    imp,
                    "discover_wave_kit_parts",
                    side_effect=lambda w, project_root=None: fake_wave_manifests[w],
                ),
                mock.patch.dict(
                    sys.modules,
                    {"import_modular_kits": fake_imk, "polish_city_pbr_materials": fake_pcpm},
                ),
            ):
                summary = imp.run_import(wave="6a,6b", dry_run=False, project_root=tmp_root)

            # Missing GLB skipped cleanly with warning instead of crashing
            self.assertEqual(summary["imported"], 2)
            self.assertEqual(summary["skipped_missing_count"], 1)
            self.assertEqual(summary["skipped_missing"][0]["part_id"], "sh3_cantilever_salvage_pad_24m")
            self.assertTrue(
                any("sh3_cantilever_salvage_pad_24m" in w for w in warnings),
                f"Expected warning for missing GLB, got warnings={warnings}",
            )

            # Canonical _import_kit_ue(..., force=True) invoked with paired `_c.glb` auto-preserved
            self.assertEqual(
                import_calls,
                [
                    ("shanty_v3", ["sh3_hull_rib_arch_24m"], True, [True]),
                    ("refinery_v3", ["rf3_cracker_monolith_150m"], True, [False]),
                ],
            )

            # Full kit UE manifest restored (including untouched sibling parts!)
            self.assertEqual(
                manifest_restore_calls,
                [("shanty_v3", 3), ("refinery_v3", 1)],
            )

            # All 3 translucent glass slots remapped to MI_PBR_ArchGlass_CurtainWall; opaque slot untouched
            self.assertEqual(summary["remapped_glass"], 3)
            self.assertEqual(
                mesh_with_glass.set_calls,
                [
                    (1, "MI_PBR_ArchGlass_CurtainWall"),
                    (2, "MI_PBR_ArchGlass_CurtainWall"),
                    (3, "MI_PBR_ArchGlass_CurtainWall"),
                ],
            )
            self.assertEqual(mesh_clean.set_calls, [])
            self.assertEqual(saved_assets, ["/Game/Art/Modular/shanty_v3/SM_sh3_hull_rib_arch_24m"])

            # Final sentinel emitted
            self.assertEqual(logs[-1], "[script] done")

    def test_07_every_kit_resolves_to_actual_exporter_glb_folder_and_jakku_and_kits_filter(self) -> None:
        # 1. Verify EVERY kit across Waves 6A-6J + jakku (39 kits, 626 parts) resolves every
        #    part's `visual_glb` path to the exact canonical `SourceAssets/generated/loc_kit/<kit>/<part_id>.glb`
        #    folder where its Blender exporter writes `.glb` files.
        kit_lookup = imp._build_kit_lookup(imk, project_root=REPO_ROOT)
        all_waves = tuple(imp.ALL_WAVE_ORDER) + tuple(imp.EXTRA_WAVE_ORDER)
        checked_kits = 0
        checked_parts = 0

        for wave_id in all_waves:
            kit_parts = imp.discover_wave_kit_parts(wave_id, project_root=REPO_ROOT)
            self.assertGreater(len(kit_parts), 0, f"Wave '{wave_id}' discovered 0 kits")
            for kit_key, pids in kit_parts.items():
                self.assertIn(kit_key, kit_lookup, f"Kit '{kit_key}' missing from kit lookup")
                kit = kit_lookup[kit_key]
                parts_by_id = {str(p.get("id", "")): p for p in kit.get("parts", [])}
                expected_folder = f"SourceAssets/generated/loc_kit/{kit_key}"
                for pid in pids:
                    self.assertIn(pid, parts_by_id, f"Part '{pid}' missing from registry kit '{kit_key}'")
                    vis_glb = str(parts_by_id[pid].get("visual_glb") or "")
                    self.assertEqual(
                        vis_glb,
                        f"{expected_folder}/{pid}.glb",
                        f"Path mismatch for {kit_key}/{pid}: got {vis_glb!r}, expected {expected_folder}/{pid}.glb",
                    )
                    checked_parts += 1
                checked_kits += 1

        self.assertEqual(checked_kits, 39, "Expected 38 Wave 6A-6J kits + 1 jakku_village_kit = 39 kits")
        self.assertEqual(checked_parts, 626, "Expected 510 (6A-6I) + 102 (6J) + 14 (jakku) = 626 parts")

        # 2. Verify jakku wave standalone discovery, UE folder & paired `_c.glb` colliders
        jv_kit = kit_lookup["jakku_village_kit"]
        self.assertEqual(jv_kit["ue_content_folder"], "/Game/Art/Modular/jakku_village_kit")
        self.assertEqual(len(jv_kit["parts"]), 14)

        buf_jv = io.StringIO()
        with contextlib.redirect_stdout(buf_jv):
            res_jv = imp.run_import(wave="jakku", dry_run=True, project_root=REPO_ROOT)
        self.assertEqual(res_jv["selected_waves"], ["jakku"])
        self.assertEqual(res_jv["target_count"], 14)
        self.assertEqual(res_jv["unmatched_in_registry"], [])
        self.assertEqual(res_jv["imported"], 14)
        self.assertIn("[script] done", buf_jv.getvalue())

        # 3. Verify --kits / SPACEGAME_IMPORT_KITS filtering for the exact 7-kit final batch (99 + 14 = 113)
        final_seven = (
            "kharis_wall_gate_kit",
            "outpost_interior_frontier_kit",
            "outpost_interior_military_kit",
            "outpost_interior_industrial_kit",
            "vesper_glacier_city_kit",
            "cinder_foundry_city_kit",
            "jakku_village_kit",
        )
        with mock.patch.dict(
            os.environ,
            {
                "SPACEGAME_IMPORT_WAVE": "6a,6d,6e,jakku",
                "SPACEGAME_IMPORT_KITS": ",".join(final_seven),
            },
            clear=False,
        ):
            args = imp.parse_args([])
            self.assertEqual(args.wave, "6a,6d,6e,jakku")
            self.assertEqual(imp.parse_kit_filter(args.kits), final_seven)

        buf_seven = io.StringIO()
        with contextlib.redirect_stdout(buf_seven):
            res_seven = imp.run_import(
                wave="6a,6d,6e,jakku",
                kits=final_seven,
                dry_run=True,
                project_root=REPO_ROOT,
            )
        self.assertEqual(res_seven["target_count"], 113)
        self.assertEqual(len(res_seven["kits"]), 7)
        self.assertEqual([k["kit"] for k in res_seven["kits"]], list(final_seven))
        self.assertEqual(res_seven["unmatched_in_registry"], [])
        self.assertIn("[script] done", buf_seven.getvalue())

        # Invalid kit filter must raise ValueError cleanly
        with self.assertRaises(ValueError):
            imp.run_import(wave="6a", kits="nonexistent_kit", dry_run=True, project_root=REPO_ROOT)


if __name__ == "__main__":
    unittest.main()
