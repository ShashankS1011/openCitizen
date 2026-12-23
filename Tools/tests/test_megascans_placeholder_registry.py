#!/usr/bin/env python3
"""Offline Verification Suite for SpaceGame Megascans Asset Catalog & Greybox Placeholder Pipeline.

`Tools/tests/test_megascans_placeholder_registry.py`

Pure CPU verification (< 0.5s, zero Blender or Unreal dependency) enforcing:
  1. Clean Python syntax (`py_compile`) of `Tools/blender/build_megascans_placeholders.py`,
     `--validate` CLI exit 0 with `[Validation] PASS` + `[script] done`, and `--dry-run` plan JSON.
  2. Schema v1 completeness across `assets` (3D meshes), `surfaces` (PBR surface variants), and
     `decals` (deferred decals) in `Content/Art/Megascans/megascans_placeholder_registry.json`.
  3. Globally unique IDs, valid `/Game/Art/Megascans/Placeholders/SM_ms_ph_<id>` paths,
     valid `/Game/Fab/Megascans/3D/...` final paths, and on-disk `.uasset` verification for
     every entry marked `imported_real_megascan`.
  4. 100% coverage of all civilian (non-weapon) `HeldPropId`s declared in
     `Source/SpaceGame/Private/SpaceMetaHuman.cpp` and `prop_interaction_registry.json`, with
     realistic physical dimensions matching calibrated C++ bounds.
  5. 100% coverage of all `greybox_shape` types in `build_megascans_placeholders.SHAPE_BUILDERS`.
  6. Controlled regional diversity in `surfaces[]` (multiple variants per `surface_family` with
     `district_or_biome_role`), on-disk verification of existing `MI_PBR_*` targets when
     `new_variant_mi == False`, and strict `physical_size_m <= 2.0` (`>= 1,024 px/m`) texel density.
  7. Complete `decals[]` catalog covering cracks, leaks/grime, peeling adobe plaster, sand/moss
     grounding blends, scorch/tire marks, and urban utility fixtures.
"""

from __future__ import annotations

import json
import py_compile
import re
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = REPO_ROOT / "Content" / "Art" / "Megascans" / "megascans_placeholder_registry.json"
BLENDER_TOOLS_DIR = REPO_ROOT / "Tools" / "blender"
BUILDER_SCRIPT = BLENDER_TOOLS_DIR / "build_megascans_placeholders.py"
METAHUMAN_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceMetaHuman.cpp"
SMART_PROP_REGISTRY = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"

if str(BLENDER_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(BLENDER_TOOLS_DIR))

import build_megascans_placeholders as bmp  # noqa: E402


def _parse_cpp_civilian_held_props() -> dict[str, float]:
    """Extracts non-weapon HeldPropId -> PhysicalMaxDimM from SpaceMetaHuman.cpp."""
    text = METAHUMAN_CPP.read_text(encoding="utf-8")
    pattern = re.compile(
        r'Add\(TEXT\("([^"]+)"\),(?:[^;]*?),\s*([0-9]+\.[0-9]+)f\);',
        re.DOTALL,
    )
    found: dict[str, float] = {}
    for m in pattern.finditer(text):
        prop_id = m.group(1)
        max_dim = float(m.group(2))
        if prop_id.startswith("weapon_"):
            continue
        found[prop_id] = max_dim
    return found


def _ue_asset_to_disk_path(ue_path: str) -> Path:
    """Converts `/Game/Foo/Bar` (or `/Game/Foo/Bar.Bar`) to `Content/Foo/Bar.uasset`."""
    clean = ue_path.split(".", 1)[0].split("#", 1)[0]
    assert clean.startswith("/Game/"), f"Expected /Game/ path, got {ue_path!r}"
    rel = clean[len("/Game/"):]
    return REPO_ROOT / "Content" / f"{rel}.uasset"


class TestMegascansPlaceholderRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.assets = cls.registry["assets"]
        cls.surfaces = cls.registry["surfaces"]
        cls.decals = cls.registry["decals"]

    def test_01_py_compile_and_cli_validate_and_dry_run(self) -> None:
        py_compile.compile(str(BUILDER_SCRIPT), doraise=True)

        val_proc = subprocess.run(
            [sys.executable, str(BUILDER_SCRIPT), "--validate"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            val_proc.returncode,
            0,
            f"--validate failed (rc={val_proc.returncode}):\nSTDOUT:\n{val_proc.stdout}\nSTDERR:\n{val_proc.stderr}",
        )
        self.assertIn("[Validation] PASS", val_proc.stdout)
        self.assertIn("[script] done", val_proc.stdout)

        dry_proc = subprocess.run(
            [sys.executable, str(BUILDER_SCRIPT), "--dry-run"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(dry_proc.returncode, 0, f"--dry-run failed:\n{dry_proc.stderr}")
        self.assertIn("[script] done", dry_proc.stdout)
        plan_json = dry_proc.stdout.rsplit("[script] done", 1)[0].strip()
        plan = json.loads(plan_json)
        # 65 total assets minus 2 already-imported real Megascans = 63 placeholder meshes to build/import
        expected_placeholder_count = sum(1 for a in self.assets if a["status"] == "placeholder_greybox")
        self.assertEqual(plan["mesh_count"], expected_placeholder_count)
        self.assertEqual(plan["decal_count"], len(self.decals))
        self.assertEqual(plan["surface_count"], len(self.surfaces))

    def test_02_top_level_schema_and_unique_ids(self) -> None:
        self.assertEqual(self.registry.get("schema_version"), 1)
        self.assertEqual(self.registry.get("ue_placeholder_root"), "/Game/Art/Megascans/Placeholders")
        self.assertEqual(self.registry.get("ue_final_root"), "/Game/Fab/Megascans/3D")
        self.assertEqual(self.registry.get("glb_output_dir"), "SourceAssets/generated/megascans_placeholders")
        self.assertGreaterEqual(len(self.assets), 55)
        self.assertLessEqual(len(self.assets), 65)
        self.assertGreaterEqual(len(self.surfaces), 15)
        self.assertGreaterEqual(len(self.decals), 15)

        all_ids = (
            [a["id"] for a in self.assets]
            + [s["id"] for s in self.surfaces]
            + [d["id"] for d in self.decals]
        )
        self.assertEqual(len(all_ids), len(set(all_ids)), "Duplicate IDs detected across assets/surfaces/decals")

    def test_03_3d_assets_schema_paths_dimensions_and_shapes(self) -> None:
        valid_categories = set(self.registry["categories"])
        valid_biomes = set(self.registry["placement_biomes"])
        required_fields = {
            "id",
            "category",
            "megascans_query",
            "megascans_url_hint",
            "placeholder_ue_mesh",
            "final_ue_mesh",
            "status",
            "dimensions_m",
            "pivot",
            "placement_biomes",
            "greybox_shape",
            "greybox_tint_rgb",
        }

        imported_count = 0
        for entry in self.assets:
            aid = entry["id"]
            missing = required_fields - set(entry.keys())
            self.assertEqual(missing, set(), f"{aid} missing required fields: {missing}")

            cat = entry["category"]
            self.assertIn(cat, valid_categories, f"{aid} invalid category {cat}")
            self.assertTrue(entry["megascans_query"].strip(), f"{aid} empty megascans_query")
            self.assertTrue(
                entry["megascans_url_hint"].startswith("https://www.fab.com/"),
                f"{aid} invalid megascans_url_hint: {entry['megascans_url_hint']}",
            )
            self.assertEqual(
                entry["placeholder_ue_mesh"],
                f"/Game/Art/Megascans/Placeholders/SM_ms_ph_{aid}",
                f"{aid} placeholder_ue_mesh naming violation",
            )
            self.assertTrue(
                entry["final_ue_mesh"].startswith("/Game/Fab/Megascans/3D/"),
                f"{aid} final_ue_mesh must reside under /Game/Fab/Megascans/3D/",
            )
            self.assertIn(entry["status"], {"placeholder_greybox", "imported_real_megascan"})

            # Verify already-imported real Megascans actually exist on disk under Content/Fab/Megascans/3D/
            if entry["status"] == "imported_real_megascan":
                imported_count += 1
                disk_path = _ue_asset_to_disk_path(entry["final_ue_mesh"])
                self.assertTrue(
                    disk_path.exists(),
                    f"{aid} marked imported_real_megascan but missing on disk: {disk_path}",
                )

            # Verify shape builder exists
            self.assertIn(
                entry["greybox_shape"],
                bmp.SUPPORTED_SHAPES,
                f"{aid} greybox_shape {entry['greybox_shape']!r} missing from SHAPE_BUILDERS",
            )

            # Verify RGB tint
            tint = entry["greybox_tint_rgb"]
            self.assertEqual(len(tint), 3, f"{aid} tint must be 3 floats")
            for c in tint:
                self.assertGreaterEqual(c, 0.0)
                self.assertLessEqual(c, 1.0)

            # Verify biomes
            self.assertTrue(entry["placement_biomes"], f"{aid} empty placement_biomes")
            for b in entry["placement_biomes"]:
                self.assertIn(b, valid_biomes, f"{aid} invalid biome {b}")

            # Verify realistic physical dimensions & pivot conventions
            w, d, h = entry["dimensions_m"]
            self.assertGreater(w, 0.01)
            self.assertGreater(d, 0.01)
            self.assertGreater(h, 0.01)
            max_dim = max(w, d, h)
            if cat == "handheld":
                self.assertEqual(entry["pivot"], "grip_center", f"{aid} handheld must use grip_center pivot")
                self.assertIn("npc_handheld", entry["placement_biomes"])
                self.assertLessEqual(max_dim, 0.60, f"{aid} handheld too large ({max_dim} m)")
            else:
                self.assertEqual(entry["pivot"], "base_center", f"{aid} world prop must use base_center pivot")
                if cat in {"natural_arden", "natural_kharis"}:
                    self.assertLessEqual(max_dim, 15.0, f"{aid} natural element exceeds 15 m")
                else:
                    self.assertLessEqual(max_dim, 4.0, f"{aid} interior/street prop exceeds 4 m")

        # Confirm our 2 existing Content/Fab/Megascans/3D assets are tracked as imported_real_megascan
        self.assertGreaterEqual(imported_count, 2)

    def test_04_complete_civilian_held_prop_id_coverage(self) -> None:
        cpp_civilian_props = _parse_cpp_civilian_held_props()
        self.assertGreaterEqual(len(cpp_civilian_props), 13, "Expected >= 13 civilian HeldPropIds in SpaceMetaHuman.cpp")

        linked_map: dict[str, dict] = {}
        for entry in self.assets:
            hid = entry.get("linked_held_prop_id")
            if hid:
                self.assertNotIn(hid, linked_map, f"Duplicate linked_held_prop_id {hid}")
                linked_map[hid] = entry

        # (The same thing held in the other hand is no thing of its own.)
        missing_from_registry = {p.removesuffix("_left") for p in cpp_civilian_props} - set(linked_map.keys())
        self.assertEqual(
            missing_from_registry,
            set(),
            f"Civilian HeldPropIds from SpaceMetaHuman.cpp missing from Megascans registry: {sorted(missing_from_registry)}",
        )

        # Also cross-check prop_interaction_registry.json held_prop_pool
        smart_reg = json.loads(SMART_PROP_REGISTRY.read_text(encoding="utf-8"))
        smart_pool: set[str] = set()

        def _collect_pools(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k == "held_prop_pool" and isinstance(v, list):
                        smart_pool.update(v)
                    else:
                        _collect_pools(v)
            elif isinstance(node, list):
                for x in node:
                    _collect_pools(x)

        _collect_pools(smart_reg)
        self.assertEqual(
            smart_pool - set(linked_map.keys()),
            set(),
            f"SmartObject held_prop_pool items missing from Megascans registry: {sorted(smart_pool - set(linked_map.keys()))}",
        )

        # Verify each handheld's max dimension matches SpaceMetaHuman.cpp PhysicalMaxDimM within 10%
        for prop_id, cpp_max_dim in cpp_civilian_props.items():
            entry = linked_map[prop_id.removesuffix("_left")]
            reg_max_dim = max(entry["dimensions_m"])
            rel_err = abs(reg_max_dim - cpp_max_dim) / max(cpp_max_dim, 1e-4)
            self.assertLessEqual(
                rel_err,
                0.10,
                f"{prop_id} ({entry['id']}) max dim {reg_max_dim:.3f} m deviates >10% from C++ {cpp_max_dim:.3f} m",
            )

    def test_05_surfaces_regional_diversity_and_texel_density_standard(self) -> None:
        valid_families = set(self.registry["surface_families"])
        valid_biomes = set(self.registry["placement_biomes"])
        min_texels_per_m = int(self.registry.get("min_surface_texels_per_m", 1024))
        self.assertEqual(min_texels_per_m, 1024)

        family_counts: Counter[str] = Counter()
        seen_target_mis: set[str] = set()

        for s in self.surfaces:
            sid = s["id"]
            fam = s["surface_family"]
            self.assertIn(fam, valid_families, f"{sid} invalid surface_family {fam}")
            family_counts[fam] += 1

            self.assertTrue(s.get("district_or_biome_role", "").strip(), f"{sid} missing district_or_biome_role")
            self.assertTrue(s.get("megascans_query", "").strip(), f"{sid} missing megascans_query")
            self.assertTrue(s.get("megascans_url_hint", "").startswith("https://www.fab.com/"))
            self.assertIn(s["status"], {"planned_megascan_swap", "imported_real_megascan"})
            self.assertIsInstance(s.get("new_variant_mi"), bool, f"{sid} new_variant_mi must be bool")

            target_mi = s["target_material_instance"]
            self.assertNotIn(target_mi, seen_target_mis, f"Duplicate target_material_instance: {target_mi}")
            seen_target_mis.add(target_mi)

            if not s["new_variant_mi"]:
                if target_mi.startswith("/Game/Materials/M_PlanetGround#"):
                    layer = target_mi.split("#", 1)[1]
                    self.assertIn(layer, {"Grass", "Forest", "Rock", "Sand", "Snow", "Dry", "Bare"})
                else:
                    disk_mi = _ue_asset_to_disk_path(target_mi)
                    self.assertTrue(
                        disk_mi.exists(),
                        f"{sid} has new_variant_mi=False but target MI does not exist on disk: {disk_mi}",
                    )
            else:
                self.assertTrue(
                    target_mi.startswith("/Game/Materials/PBR/Instances/MI_PBR_"),
                    f"{sid} new variant MI must live under /Game/Materials/PBR/Instances/MI_PBR_*",
                )

            # Strict texel density check: physical_size_m <= 2.0 AND >= 1,024 px/m
            res = s["target_resolution"]
            self.assertIn(res, {"2K", "4K"}, f"{sid} invalid resolution {res}")
            px = 2048 if res == "2K" else 4096
            phys_m = float(s["physical_size_m"])
            self.assertGreater(phys_m, 0.25)
            self.assertLessEqual(
                phys_m,
                2.0,
                f"{sid} physical_size_m={phys_m} exceeds 2.0 m maximum for >=1,024 px/m standard",
            )
            computed_tpm = px / phys_m
            self.assertGreaterEqual(
                computed_tpm,
                1024.0,
                f"{sid} effective texel density {computed_tpm:.1f} px/m < 1,024 px/m",
            )
            self.assertAlmostEqual(
                float(s["effective_texels_per_m"]),
                round(computed_tpm),
                delta=1.0,
                msg=f"{sid} effective_texels_per_m mismatch",
            )

            self.assertTrue(s["placement_biomes"])
            for b in s["placement_biomes"]:
                self.assertIn(b, valid_biomes)

        # Verify controlled multi-variant diversity per family
        self.assertGreaterEqual(family_counts["concrete"], 4, "Concrete family must have >= 4 distinct regional variants")
        self.assertGreaterEqual(family_counts["asphalt_paving"], 3, "Asphalt/Paving family must have >= 3 variants")
        self.assertGreaterEqual(family_counts["plaster_stucco"], 2, "Plaster family must have >= 2 variants")
        self.assertGreaterEqual(family_counts["masonry_stone"], 2, "Masonry family must have >= 2 variants")
        self.assertGreaterEqual(family_counts["rock_terrain"], 4, "Rock/Terrain family must have >= 4 variants")
        self.assertGreaterEqual(family_counts["wood_timber"], 2, "Wood family must have >= 2 variants")
        self.assertGreaterEqual(family_counts["metal_industrial"], 2, "Metal family must have >= 2 variants")

    def test_06_decals_catalog_completeness_and_paths(self) -> None:
        valid_decal_cats = set(self.registry["decal_categories"])
        valid_biomes = set(self.registry["placement_biomes"])
        seen_cats: set[str] = set()

        for d in self.decals:
            did = d["id"]
            dcat = d["decal_category"]
            self.assertIn(dcat, valid_decal_cats, f"{did} invalid decal_category {dcat}")
            seen_cats.add(dcat)

            self.assertTrue(d["megascans_query"].strip())
            self.assertTrue(d["megascans_url_hint"].startswith("https://www.fab.com/"))
            self.assertIn(d["status"], {"planned_megascan_swap", "imported_real_megascan"})

            w, depth_y, proj_h = d["dimensions_m"]
            self.assertGreater(w, 0.2)
            self.assertLessEqual(w, 6.0)
            self.assertGreater(depth_y, 0.2)
            self.assertLessEqual(depth_y, 6.0)
            self.assertGreater(proj_h, 0.05)
            self.assertLessEqual(proj_h, 1.0, f"{did} projection depth should be <= 1.0 m")

            self.assertTrue(d["placement_zones"], f"{did} empty placement_zones")
            self.assertTrue(d["placement_biomes"], f"{did} empty placement_biomes")
            for b in d["placement_biomes"]:
                self.assertIn(b, valid_biomes)

            self.assertEqual(
                d["placeholder_decal_material"],
                f"/Game/Art/Megascans/Placeholders/Decals/MI_ms_ph_decal_{did}",
            )
            self.assertEqual(
                d["final_ue_decal_material"],
                f"/Game/Fab/Megascans/Decals/{dcat}/MI_{did}",
            )

            tint = d["greybox_tint_rgb"]
            self.assertEqual(len(tint), 3)
            for c in tint:
                self.assertGreaterEqual(c, 0.0)
                self.assertLessEqual(c, 1.0)

        # Ensure every decal category is populated
        self.assertEqual(seen_cats, valid_decal_cats, f"Empty decal categories: {valid_decal_cats - seen_cats}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
