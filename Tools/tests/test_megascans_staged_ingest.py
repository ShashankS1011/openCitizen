#!/usr/bin/env python3
"""Offline verification suite for staged Quixel Megascans assets, biome wiring, and UE 5.8 batch importer.

`Tools/tests/test_megascans_staged_ingest.py`

Verifies:
  1. `Content/Data/Planets/megascans_staged_inventory.json` is valid, complete, and records
     all 4 staged categories (`surfaces`, `3d_assets`, `plants`, `cloth`) plus the
     `GameAnimationSample` UE 5.8 packs (`BlackAlder`, `Megaplant_Library`, `MSPresets`).
  2. Every unpacked asset in `SourceAssets/megascans_downloaded/` exists on disk with valid
     `.gltf`/`.glb`/`.fbx`/`.usd` mesh files (including JSON parse verification on `.gltf`!)
     and non-empty PBR texture maps (`albedo`/`albedo_opacity`, `normal`, `orm`/`ort`/`roughness`).
  3. All cohesive rock/cliff families keep all sibling variants grouped cleanly under
     `SourceAssets/megascans_downloaded/3d_assets/<family>/`.
  4. `Content/Data/Planets/megascans_catalog.json` and `Content/Data/Planets/planet_biomes.json`
     populate all 15 canonical biomes and both cloth pools (`UniformFabrics`, `JakkuTarps`)
     with strict zero cross-planet leakage and zero disabled-slot violations.
  5. `Tools/unreal/import_downloaded_megascans.py` compiles cleanly, passes `--dry-run` with
     0 missing directories, uses native `max_texture_size=0` and `FallbackPercentTriangles=0.15`,
     and preserves `/Game/BlackAlder`, `/Game/Megaplant_Library`, `/Game/MSPresets` roots.

Usage:
    python3 -m unittest Tools/tests/test_megascans_staged_ingest.py -v
"""

from __future__ import annotations

import json
import py_compile
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
INVENTORY_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "megascans_staged_inventory.json"
CATALOG_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "megascans_catalog.json"
BIOMES_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "planet_biomes.json"
IMPORTER_PY = REPO_ROOT / "Tools" / "unreal" / "import_downloaded_megascans.py"
STAGER_PY = REPO_ROOT / "Tools" / "assets" / "stage_downloaded_megascans.py"

sys.path.insert(0, str(REPO_ROOT / "Tools" / "unreal"))
import import_downloaded_megascans as importer  # noqa: E402


class TestMegascansStagedIngest(unittest.TestCase):
    inventory: dict[str, Any]
    catalog: dict[str, Any]
    biomes_doc: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.assertTrue(INVENTORY_JSON.is_file(), f"Missing {INVENTORY_JSON}")
        cls.assertTrue(CATALOG_JSON.is_file(), f"Missing {CATALOG_JSON}")
        cls.assertTrue(BIOMES_JSON.is_file(), f"Missing {BIOMES_JSON}")
        cls.inventory = json.loads(INVENTORY_JSON.read_text(encoding="utf-8"))
        cls.catalog = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
        cls.biomes_doc = json.loads(BIOMES_JSON.read_text(encoding="utf-8"))

    def test_01_inventory_schema_and_category_counts(self) -> None:
        self.assertEqual(self.inventory.get("schema_version"), "1.0.0")
        summary = self.inventory.get("summary", {})
        by_cat = summary.get("by_category", {})
        self.assertEqual(set(by_cat.keys()), {"surfaces", "3d_assets", "plants", "cloth"})
        self.assertEqual(summary.get("unrecognized_zip_count"), 0)

        self.assertGreaterEqual(by_cat["surfaces"]["count"], 20)
        self.assertGreaterEqual(by_cat["3d_assets"]["count"], 69)
        self.assertGreaterEqual(by_cat["plants"]["count"], 12)
        self.assertGreaterEqual(by_cat["cloth"]["count"], 11)
        self.assertEqual(
            summary["total_staged_assets"],
            sum(by_cat[k]["count"] for k in ("surfaces", "3d_assets", "plants", "cloth")),
        )

        # Verify GameAnimationSample pack inventory & /Game/ root preservation
        gasp = self.inventory.get("game_animation_sample", {})
        self.assertEqual(gasp.get("engine_version"), "5.8")
        self.assertTrue(gasp.get("preserves_exact_game_root_paths"))
        packs = gasp.get("packs", {})
        for req in ("BlackAlder", "Megaplant_Library", "MSPresets"):
            self.assertIn(req, packs, f"Missing GameAnimationSample pack '{req}'")
            self.assertEqual(packs[req]["target_game_root"], f"/Game/{req}")
            self.assertGreater(packs[req]["uasset_count"], 0)
        self.assertIn("/Game/MSPresets", packs["BlackAlder"]["internal_game_ref_roots"])
        self.assertGreaterEqual(len(packs["Megaplant_Library"]["species"]), 10)

    def test_02_unpacked_meshes_and_pbr_textures_valid_on_disk(self) -> None:
        assets = self.inventory.get("assets", [])
        self.assertGreaterEqual(len(assets), 112)

        gltf_checked = 0
        pbr_checked = 0
        for asset in assets:
            staged_dir = REPO_ROOT / asset["staged_dir"]
            self.assertTrue(staged_dir.is_dir(), f"Missing staged dir: {staged_dir}")
            cat = asset["category"]
            tmaps = asset.get("texture_maps", {})

            if cat in ("surfaces", "cloth"):
                self.assertIn("albedo", tmaps, f"{asset['asset_id']} missing albedo map")
                self.assertIn("normal", tmaps, f"{asset['asset_id']} missing normal map")
                self.assertTrue(
                    any(k in tmaps for k in ("orm", "roughness", "ao")),
                    f"{asset['asset_id']} missing ORM/roughness/AO map",
                )
                for role, rel in tmaps.items():
                    fpath = REPO_ROOT / rel
                    self.assertTrue(fpath.is_file() and fpath.stat().st_size > 1024, f"Bad texture ({role}): {fpath}")
                pbr_checked += 1
            elif asset.get("source_format") == "usd":
                mesh_files = asset.get("mesh_files", [])
                self.assertGreater(len(mesh_files), 0, f"{asset['asset_id']} missing USD files")
                for rel in mesh_files:
                    fpath = REPO_ROOT / rel
                    self.assertTrue(fpath.is_file() and fpath.stat().st_size > 1024, f"Bad USD: {fpath}")
            else:
                primary = asset.get("primary_mesh")
                self.assertTrue(primary, f"{asset['asset_id']} missing primary_mesh")
                mpath = REPO_ROOT / primary
                self.assertTrue(mpath.is_file() and mpath.stat().st_size > 256, f"Bad mesh file: {mpath}")
                if mpath.suffix.lower() == ".gltf":
                    gltf_doc = json.loads(mpath.read_text(encoding="utf-8"))
                    self.assertIn("asset", gltf_doc, f"Invalid glTF JSON: {mpath}")
                    self.assertGreater(len(gltf_doc.get("meshes", [])), 0, f"Empty glTF meshes: {mpath}")
                    for buf in gltf_doc.get("buffers", []):
                        uri = buf.get("uri", "")
                        if uri and not uri.startswith("data:"):
                            bin_path = mpath.parent / uri
                            self.assertTrue(bin_path.is_file() and bin_path.stat().st_size > 0, f"Missing glTF bin: {bin_path}")
                    gltf_checked += 1

                self.assertTrue(
                    "albedo" in tmaps or "albedo_opacity" in tmaps,
                    f"{asset['asset_id']} missing albedo/albedo_opacity map",
                )
                self.assertIn("normal", tmaps, f"{asset['asset_id']} missing normal map")
                for role, rel in tmaps.items():
                    fpath = REPO_ROOT / rel
                    self.assertTrue(fpath.is_file() and fpath.stat().st_size > 256, f"Bad texture ({role}): {fpath}")
                pbr_checked += 1

        self.assertGreaterEqual(gltf_checked, 78)
        self.assertGreaterEqual(pbr_checked, 109)

    def test_03_cohesive_rock_families_grouped_cleanly(self) -> None:
        family_counts: dict[str, int] = {}
        for asset in self.inventory["assets"]:
            if asset["category"] == "3d_assets":
                fam = asset["family"]
                family_counts[fam] = family_counts.get(fam, 0) + 1
                self.assertTrue(
                    asset["staged_dir"].startswith(f"SourceAssets/megascans_downloaded/3d_assets/{fam}/"),
                    f"Asset not grouped under its family folder: {asset['staged_dir']}",
                )
        # Verify key complete sibling families
        self.assertEqual(family_counts.get("arden_mossy_forest_boulder"), 6)
        self.assertEqual(family_counts.get("arden_nordic_forest_cliff"), 3)
        self.assertEqual(family_counts.get("arden_nordic_forest_ledge"), 4)
        self.assertEqual(family_counts.get("arden_nordic_coastal_cliff"), 3)
        self.assertEqual(family_counts.get("vesper_ice_cliff"), 5)
        self.assertEqual(family_counts.get("vesper_snow_pile"), 4)
        self.assertEqual(family_counts.get("vesper_tundra_formation"), 4)
        self.assertEqual(family_counts.get("vesper_tundra_boulder"), 4)
        self.assertEqual(family_counts.get("cinder_icelandic_lava_cliff"), 5)
        self.assertEqual(family_counts.get("cinder_sulfur_volcanic"), 4)

    def test_04_all_15_biomes_and_starred_cloth_wired_with_zero_leakage(self) -> None:
        cat_biomes = self.catalog.get("biomes", {})
        self.assertEqual(len(cat_biomes), 15)

        # Build enabled_slots map from planet_biomes.json
        enabled_by_biome: dict[str, dict[str, bool]] = {}
        for pdata in self.biomes_doc["planets"].values():
            for b in pdata["biomes"]:
                enabled_by_biome[b["id"]] = {
                    slot_name: bool(sdata["enabled"])
                    for slot_name, sdata in b["scatter_slots"].items()
                }
                # Check overrides written cleanly
                self.assertTrue(
                    b["terrain_surface_layers"][0].get("megascans_material_override", "").startswith("/Game/Materials/Megascans/Surfaces/"),
                    f"{b['id']} missing staged surface override in planet_biomes.json",
                )

        for bid, bdata in cat_biomes.items():
            planet = bdata["planet"]
            self.assertGreater(len(bdata["surfaces"]), 0, f"{bid}: 0 surfaces wired")
            self.assertGreater(len(bdata["rocks"]) + len(bdata["cliffs"]), 0, f"{bid}: 0 rock/cliff assets wired")

            for slot in ("rocks", "cliffs", "debris", "trees", "bushes", "grass"):
                entries = bdata[slot]
                if entries:
                    self.assertTrue(
                        enabled_by_biome[bid][slot],
                        f"{bid}.{slot} is disabled in planet_biomes.json but has {len(entries)} catalog entries",
                    )
                for rec in entries:
                    low = rec["asset_path"].lower()
                    if planet == "kharis":
                        for bad in ("moss", "fern", "alder", "spruce", "lava", "obsidian", "ice_cliff", "snow_pile"):
                            self.assertNotIn(bad, low, f"Ecological leak '{bad}' in Kharis {bid}: {rec['asset_path']}")
                    elif planet == "cinder":
                        self.assertNotIn(slot, ("trees", "grass"))
                        for bad in ("moss", "fern", "alder", "spruce", "desert_western", "sand", "snow_pile", "ice_cliff"):
                            self.assertNotIn(bad, low, f"Ecological leak '{bad}' in Cinder {bid}: {rec['asset_path']}")
                    elif planet == "arden":
                        for bad in ("desert_western", "lava", "obsidian", "sulfur", "ice_cliff", "snow_pile"):
                            self.assertNotIn(bad, low, f"Ecological leak '{bad}' in Arden {bid}: {rec['asset_path']}")
                    elif planet == "vesper":
                        for bad in ("desert_western", "lava", "obsidian", "sulfur", "alder", "fern"):
                            self.assertNotIn(bad, low, f"Ecological leak '{bad}' in Vesper {bid}: {rec['asset_path']}")

        # Cloth pools: all 11 starred picks!
        fabrics = self.catalog.get("fabrics", {})
        self.assertEqual(len(fabrics.get("UniformFabrics", [])), 8)
        self.assertEqual(len(fabrics.get("JakkuTarps", [])), 3)
        for pool in ("UniformFabrics", "JakkuTarps"):
            for rec in fabrics[pool]:
                self.assertTrue(rec["asset_path"].startswith(f"/Game/Materials/Megascans/Cloth/{pool}/"))

    def test_05_ue58_batch_importer_syntax_and_dry_run(self) -> None:
        py_compile.compile(str(IMPORTER_PY), doraise=True)
        py_compile.compile(str(STAGER_PY), doraise=True)

        plan = importer.build_import_plan(self.inventory)
        self.assertEqual(plan["missing_staged_dirs"], [])
        self.assertEqual(plan["max_texture_size"], 0)
        self.assertAlmostEqual(plan["fallback_percent_triangles"], 0.15, places=4)
        self.assertGreaterEqual(plan["selected_count"], 111)
        self.assertEqual(plan["counts_by_category"]["surfaces"], 20)
        self.assertEqual(plan["counts_by_category"]["3d_assets"], 69)
        self.assertEqual(plan["counts_by_category"]["cloth"], 11)
        self.assertEqual(
            plan["game_animation_sample"]["required_game_roots"],
            ["/Game/MSPresets", "/Game/BlackAlder", "/Game/Megaplant_Library"],
        )

        # Grass now has contoured Nanite variants. Without an opaque override
        # the source inventory decides the flag, including for masked cards.
        assets_by_id = {item["asset_id"]: item for item in self.inventory["assets"]}
        for item in plan["items"]:
            if item["category"] == "3d_assets":
                self.assertTrue(item["nanite_enabled"], f"3D asset should have Nanite enabled: {item['asset_id']}")
            if item["category"] == "plants" and "grass" in item["asset_id"]:
                self.assertEqual(item["nanite_enabled"], assets_by_id[item["asset_id"]]["nanite_enabled"])
                self.assertTrue(item["preserve_area"])
        grass = next(a for a in self.inventory["assets"] if a["category"] == "plants" and "grass" in a["asset_id"])
        no_nanite = dict(self.inventory, assets=[dict(grass, nanite_enabled=False)])
        self.assertFalse(importer.build_import_plan(no_nanite)["items"][0]["nanite_enabled"])

        proc = subprocess.run(
            [sys.executable, str(IMPORTER_PY), "--dry-run"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, f"--dry-run failed:\n{proc.stdout}\n{proc.stderr}")
        self.assertIn("DRY-RUN plan:", proc.stdout)
        self.assertIn("missing_dirs=0", proc.stdout)


if __name__ == "__main__":
    unittest.main()
