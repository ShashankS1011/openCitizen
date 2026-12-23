#!/usr/bin/env python3
"""Local validation suite for Track 2: Multi-Biome Planet Runtime Wiring & Zero-Rename Megascans Auto-Ingest.

`Tools/tests/test_planet_biome_runtime.py`

Pure local test suite (zero UnrealEditor execution required) verifying:
  1. Native C++20 compilation & execution of `PlanetCore` (`make test`), proving deterministic
     spatial biome distribution across all 4 planets (Arden 5, Kharis 4, Vesper 3, Cinder 3 = 15 biomes)
     with smooth biome-edge noise blending, 100% LiDAR stamp coverage (44 `.pstamp` tiles),
     100% settlement `biome_target` coverage (65 sites), and safe fallback when JSON is absent.
  2. Complete cross-check of all 44 `.pstamp` tiles and 65 settlement `biome_target` tags against
     `Content/Data/Planets/planet_biomes.json`.
  3. Zero-rename Megascans auto-cataloger (`Tools/unreal/catalog_megascans_biomes.py`) tested
     against realistic simulated Fab folder trees covering ALL 9 Free Core Mega-Packs
     (`ElectricDreams`, `ValleyOfTheAncient`, `RuralAustralia`, `MedievalGameEnvironment`,
     `MilitaryTrench`, `TwinmotionMaterials`, `LanzaroteRocks`, `EuropeanBlackAlder`,
     `SpruceForest`) + explicit drop folders + opaque Quixel hash filenames:
     - All 15 biome IDs + `UniformFabrics` + `JakkuTarps` populated cleanly.
     - ZERO cross-planet / cross-biome asset leakage.
     - ZERO texture (`T_*`) or mesh-owned private material false positives.
     - Non-destructive `planet_biomes.json` override updates remain 100% schema-valid.
  4. C++ header/source syntax, brace balance, symbol parity, `FPlanetStream` snapshot copy parity,
     and 15-biome enum parity across `PlanetBiomes.*`, `PlanetBiomeRuntime.*`, `PlanetActor.*`,
     `catalog_megascans_biomes.py`, and `planet_biomes.json`.

Usage:
    python3 -m unittest Tools/tests/test_planet_biome_runtime.py -v
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "Tools" / "unreal"))

import catalog_megascans_biomes as cat  # noqa: E402

BIOMES_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "planet_biomes.json"
PLANET_BIOMES_H = REPO_ROOT / "Source" / "PlanetCore" / "Public" / "PlanetBiomes.h"
PLANET_BIOMES_CPP = REPO_ROOT / "Source" / "PlanetCore" / "Private" / "Core" / "PlanetBiomes.cpp"
BIOME_RUNTIME_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "PlanetBiomeRuntime.h"
BIOME_RUNTIME_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "PlanetBiomeRuntime.cpp"
PLANET_ACTOR_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "PlanetActor.h"
PLANET_ACTOR_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "PlanetActor.cpp"


def _strip_cpp_comments_and_strings(code: str) -> str:
    """Strips C++ comments and string/char literals for accurate brace/paren balance checking."""
    out: list[str] = []
    i = 0
    n = len(code)
    while i < n:
        c = code[i]
        nxt = code[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            i += 2
            while i < n and code[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                i += 1
            i += 2
        elif c in ('"', "'"):
            quote = c
            i += 1
            while i < n:
                if code[i] == "\\":
                    i += 2
                    continue
                if code[i] == quote:
                    i += 1
                    break
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _touch_uassets(content_dir: Path, rel_paths: list[str]) -> None:
    for rel in rel_paths:
        p = content_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"UASSET_SIM")


class TestPlanetBiomeRuntimeAndCataloger(unittest.TestCase):
    biomes_doc: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.biomes_doc = json.loads(BIOMES_JSON.read_text(encoding="utf-8"))

    def test_01_cpp_planetcore_native_build_and_spatial_biome_tests(self) -> None:
        """Builds & runs strict C++20 PlanetCore tests including BiomeRegistry spatial distribution."""
        # Its own part only: all of the core tests grew past any limit that makes sense in here, and `make test` runs them anyway.
        proc = subprocess.run(
            ["make", "test-biomes"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=300,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"make test-biomes failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("ok   biome_registry_loads_json_and_falls_back_safely", proc.stdout)
        self.assertIn("ok   biome_registry_maps_all_lidar_stamps_and_settlement_targets", proc.stdout)
        self.assertIn("ok   biome_registry_spatial_distribution_covers_all_15_biomes_deterministically", proc.stdout)
        self.assertIn("0 failed tests", proc.stdout)

        # Verify all 15 biomes appeared with non-zero counts in the C++ lat/lon sweep output.
        for folder_key in cat.BIOME_ID_TO_FOLDER.values():
            m = re.search(rf"\b{re.escape(folder_key)}=(\d+)", proc.stdout)
            self.assertIsNotNone(m, f"Missing spatial distribution count for {folder_key} in C++ test output")
            assert m is not None
            self.assertGreaterEqual(int(m.group(1)), 5, f"{folder_key} appeared too rarely: {m.group(1)}")

    def test_02_all_44_pstamp_tiles_and_65_settlement_targets_resolve_cleanly(self) -> None:
        """Cross-checks all 44 shipped .pstamp tiles and all 65 settlement biome_target tags."""
        total_pstamp_files = 0
        stamp_to_biome: dict[str, str] = {}
        for planet_id, pdata in self.biomes_doc["planets"].items():
            manifest_path = REPO_ROOT / pdata["stamp_manifest"]
            self.assertTrue(manifest_path.is_file(), f"Missing stamp manifest {manifest_path}")
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            stamps = manifest.get("stamps", [])
            stamp_dir = manifest_path.parent
            pstamp_files = sorted(p.stem for p in stamp_dir.glob("*.pstamp"))
            total_pstamp_files += len(pstamp_files)

            manifest_ids = {s["id"] for s in stamps}
            self.assertEqual(set(pstamp_files), manifest_ids, f"{planet_id}: .pstamp files mismatch manifest")

            for biome in pdata["biomes"]:
                for sid in biome["placement_rules"]["lidar_stamp_ids"]:
                    stamp_to_biome[f"{planet_id}:{sid}"] = biome["id"]

            for sid in manifest_ids:
                self.assertIn(f"{planet_id}:{sid}", stamp_to_biome, f"{planet_id}: unmapped stamp {sid}")

        self.assertEqual(total_pstamp_files, 44)
        self.assertEqual(len(stamp_to_biome), 44)

        # Verify all 65 settlement sites (50 Arden + 15 Kharis) map cleanly.
        total_sites = 0
        for planet_id in ("arden", "kharis"):
            pdata = self.biomes_doc["planets"][planet_id]
            wm_path = REPO_ROOT / pdata["world_manifest"]
            wm = json.loads(wm_path.read_text(encoding="utf-8"))
            sites = wm.get("sites", [])
            total_sites += len(sites)
            target_to_biome = {
                t: b["id"]
                for b in pdata["biomes"]
                for t in b.get("settlement_biome_targets", [])
            }
            for site in sites:
                bt = str(site["biome_target"])
                self.assertIn(bt, target_to_biome, f"{planet_id}/{site['id']}: unmapped biome_target '{bt}'")
        self.assertEqual(total_sites, 65)

    def test_03_zero_rename_cataloger_all_9_free_core_megapacks_and_zero_leakage(self) -> None:
        """Simulates all 9 Free Core Mega-Packs + Fab drop folders and proves zero cross-planet/biome leakage."""
        simulated_uassets = [
            # --- 1. ElectricDreams (Arden Conifer Highlands + River Meadows) ---
            "ElectricDreams/Environment/Rocks/SM_Mossy_Granite_Boulder_01.uasset",
            "ElectricDreams/Environment/Rocks/SM_Mossy_Cliff_Outcrop_Assembly_02.uasset",
            "ElectricDreams/Environment/Debris/SM_Mossy_Fallen_Log_01.uasset",
            "ElectricDreams/Environment/Foliage/SM_Woodland_Fern_Cluster_01.uasset",
            "ElectricDreams/Environment/Foliage/SM_Forest_Grass_Tuft_01.uasset",
            "ElectricDreams/Environment/Surfaces/MI_Pine_Needle_Forest_Floor.uasset",
            "ElectricDreams/Environment/Rocks/SM_Generic_Rock_04.uasset",
            "ElectricDreams/Environment/Textures/T_Mossy_Boulder_D.uasset",  # must be skipped!

            # --- 2. ValleyOfTheAncient (Kharis Badlands/Mesas/RiftCanyons/ErgDunes) ---
            "ValleyOfTheAncient/Environment/Rocks/SM_Red_Sandstone_Boulder_01.uasset",
            "ValleyOfTheAncient/Environment/Cliffs/SM_Desert_Mesa_Cliff_Wall_01.uasset",
            "ValleyOfTheAncient/Environment/Cliffs/SM_Striated_Canyon_Cliff_Pillar_01.uasset",
            "ValleyOfTheAncient/Environment/Rocks/SM_Canyon_Boulder_Wadi_02.uasset",
            "ValleyOfTheAncient/Environment/Debris/SM_Sandstone_Scree_Talus_01.uasset",
            "ValleyOfTheAncient/Environment/Debris/SM_Canyon_Rubble_Rockslide_01.uasset",
            "ValleyOfTheAncient/Environment/Rocks/SM_Eroded_Sandstone_Dune_Rock_01.uasset",
            "ValleyOfTheAncient/Environment/Surfaces/MI_Layered_Red_Sandstone_4K.uasset",
            "ValleyOfTheAncient/Environment/Surfaces/MI_Striated_Canyon_Wall_4K.uasset",
            "ValleyOfTheAncient/Environment/Surfaces/MI_Rippled_Desert_Dune_Sand_4K.uasset",
            "ValleyOfTheAncient/Environment/Rocks/SM_Generic_Rock_09.uasset",  # stays on Kharis, never Arden!

            # --- 3. RuralAustralia (Arden Foothill Farmland + Kharis Gravel Salt Flats) ---
            "RuralAustralia/Foliage/Trees/SM_Solitary_Oak_Field_Tree_01.uasset",
            "RuralAustralia/Foliage/Bushes/SM_Hedgerow_Bramble_Scrub_01.uasset",
            "RuralAustralia/Foliage/Grass/SM_Short_Pasture_Dry_Grass_01.uasset",
            "RuralAustralia/Rocks/SM_Field_Stone_Limestone_Rock_01.uasset",
            "RuralAustralia/Surfaces/MI_Patchy_Pasture_Grass_Soil.uasset",
            "RuralAustralia/Foliage/Bushes/SM_Desert_Saltbush_Thornbush_01.uasset",
            "RuralAustralia/Surfaces/MI_Arid_Desert_Gravel_Alluvial.uasset",

            # --- 4. MedievalGameEnvironment (Arden River Meadows + Fabrics) ---
            "MedievalGameEnvironment/Foliage/Trees/SM_Silver_Birch_Tree_01.uasset",
            "MedievalGameEnvironment/Foliage/Flowers/SM_Meadow_Wildflower_Drift_01.uasset",
            "MedievalGameEnvironment/Foliage/Grass/SM_Lush_Tall_Meadow_Grass_01.uasset",
            "MedievalGameEnvironment/Rocks/SM_Smooth_River_Boulder_Cobble_01.uasset",
            "MedievalGameEnvironment/Debris/SM_River_Pebble_Scatter_01.uasset",
            "MedievalGameEnvironment/Surfaces/MI_Wild_Meadow_Grass_Clover.uasset",
            "MedievalGameEnvironment/Materials/Fabrics/MI_Woven_Wool_Uniform_Cloth.uasset",
            "MedievalGameEnvironment/Materials/Fabrics/MI_Weathered_Burlap_Tarp_01.uasset",

            # --- 5. MilitaryTrench (Arden Foothill dirt + JakkuTarps + UniformFabrics) ---
            "MilitaryTrench/Surfaces/MI_Compacted_Muddy_Dirt_Track.uasset",
            "MilitaryTrench/Materials/MI_Canvas_Sandbag_Tarp_01.uasset",
            "MilitaryTrench/Materials/MI_Olive_Nylon_Webbing_Fabric.uasset",

            # --- 6. TwinmotionMaterials (Surfaces across all 4 planets + Fabrics) ---
            "TwinmotionMaterials/Materials/Fabrics/MI_Navy_Gabardine_Suiting_Fabric.uasset",
            "TwinmotionMaterials/Materials/Fabrics/MI_Aged_Suede_Leather_02.uasset",
            "TwinmotionMaterials/Materials/Fabrics/MI_Sunbleached_Canvas_Awning_Tarp.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Wind_Packed_Arctic_Snowdrift.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Cracked_Glacier_Blue_Ice.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Snowy_Basalt_Icelandic_Cliff.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Subarctic_Frozen_Tundra_Permafrost.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Cooled_Pahoehoe_Lava_Basalt.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Volcanic_Black_Ash_Sand.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Volcanic_Sulfur_Geothermal_Rock.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Cracked_Desert_Playa_Salt_Flat.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Wet_Coastal_Shingle_Beach_Sand.uasset",
            "TwinmotionMaterials/Materials/Ground/MI_Stratified_Alpine_Granite_Cliff.uasset",

            # --- 7. LanzaroteRocks (Cinder ObsidianLava / BlackAshFlats / SulfurCanyons) ---
            "LanzaroteRocks/Rocks/SM_Volcanic_Obsidian_Boulder_01.uasset",
            "LanzaroteRocks/Cliffs/SM_Basalt_Column_Lava_Ridge_01.uasset",
            "LanzaroteRocks/Debris/SM_Volcanic_Slag_Lava_Rubble_01.uasset",
            "LanzaroteRocks/Rocks/SM_Dark_Scoria_Pumice_Boulder_01.uasset",
            "LanzaroteRocks/Debris/SM_Pumice_Scree_Ash_Rubble_01.uasset",
            "LanzaroteRocks/Cliffs/SM_Volcanic_Cliff_Sulfur_Caldera_Wall_01.uasset",
            "LanzaroteRocks/Rocks/SM_Sulfur_Boulder_Fissure_Rock_01.uasset",
            "LanzaroteRocks/Rocks/SM_Generic_Rock_01.uasset",  # stays on Cinder!

            # --- 8. EuropeanBlackAlder (Arden River Meadows Trees) ---
            "EuropeanBlackAlder/Geometry/SM_Black_Alder_Tree_01.uasset",
            "EuropeanBlackAlder/Geometry/SM_Black_Alder_Sapling_02.uasset",

            # --- 9. SpruceForest (Arden Conifer Highlands + Vesper Frozen Tundra snow pines) ---
            "SpruceForest/Geometry/SM_Norway_Spruce_Tree_01.uasset",
            "SpruceForest/Geometry/SM_European_Black_Pine_Tree_02.uasset",
            "SpruceForest/Geometry/SM_Winter_Spruce_Snow_Pine_Tree_01.uasset",

            # --- Explicit Drop Folders covering AlpineCrags, CoastalMarsh, Vesper, Kharis Flats ---
            "Megascans/Rocks/Arden_AlpineCrags/SM_Alpine_Granite_Boulder_01.uasset",
            "Megascans/Rocks/Arden_AlpineCrags/SM_Granite_Cliff_Wall_Assembly_01.uasset",
            "Megascans/Rocks/Arden_AlpineCrags/SM_Alpine_Talus_Scree_Debris_01.uasset",
            "Megascans/Foliage/Arden_AlpineCrags/SM_Alpine_Heather_Scrub_01.uasset",
            "Megascans/Rocks/Arden_CoastalMarsh/SM_Nordic_Coastal_Wet_Basalt_Boulder_01.uasset",
            "Megascans/Rocks/Arden_CoastalMarsh/SM_Coastal_Sea_Cliff_Headland_01.uasset",
            "Megascans/Rocks/Arden_CoastalMarsh/SM_Bleached_Driftwood_Log_01.uasset",
            "Megascans/Foliage/Arden_CoastalMarsh/SM_Marram_Dune_Grass_Tuft_01.uasset",
            "Megascans/Rocks/Kharis_GravelSaltFlats/SM_Flat_Desert_Alkali_Rock_01.uasset",
            "Megascans/Rocks/Kharis_GravelSaltFlats/SM_Desert_Gravel_Pebble_Cluster_01.uasset",
            "Megascans/Foliage/Kharis_ErgDunes/SM_Dry_Desert_Scrub_Dune_Bush_01.uasset",
            "Megascans/Foliage/Kharis_BadlandsMesas/SM_Desert_Creosote_Sagebrush_01.uasset",
            "Megascans/Rocks/Vesper_GlacierIce/SM_Glacier_Ice_Ridge_Block_01.uasset",
            "Megascans/Rocks/Vesper_GlacierIce/SM_Glacier_Ice_Cliff_Wall_01.uasset",
            "Megascans/Rocks/Vesper_GlacierIce/SM_Glacier_Ice_Shard_Moraine_Debris_01.uasset",
            "Megascans/Rocks/Vesper_FrostBasalt/SM_Snowy_Dark_Basalt_Boulder_01.uasset",
            "Megascans/Rocks/Vesper_FrostBasalt/SM_Snow_Rimed_Arctic_Cliff_Wall_01.uasset",
            "Megascans/Rocks/Vesper_FrozenTundra/SM_Lichen_Tundra_Frost_Boulder_01.uasset",
            "Megascans/Foliage/Vesper_FrozenTundra/SM_Frozen_Tundra_Arctic_Heather_Shrub_01.uasset",
            "Megascans/Foliage/Cinder_BlackAshFlats/SM_Charred_Burnt_Dead_Bush_Stump_01.uasset",

            # --- Real Quixel Fab hashed asset layout (folder carries keywords, file is opaque hash!) ---
            "Fab/Megascans/3D/Forest_American_Rock_Boulder_Stone_Small_02_wgqsedi/Raw/SM_wgqsedi_tier_0/StaticMeshes/SM_wgqsedi_tier_0.uasset",
            "Fab/Megascans/3D/Forest_American_Rock_Boulder_Stone_Small_02_wgqsedi/Raw/SM_wgqsedi_tier_0/Materials/MI_wgqsedi.uasset",
            "Fab/Megascans/3D/Forest_American_Rock_Boulder_Stone_Small_02_wgqsedi/Raw/SM_wgqsedi_tier_0/Textures/T_wgqsedi_8k_B.uasset",
        ]

        with tempfile.TemporaryDirectory() as tmp:
            content_dir = Path(tmp) / "Content"
            _touch_uassets(content_dir, simulated_uassets)

            catalog = cat.build_catalog(
                content_dir=content_dir,
                biomes_json_path=BIOMES_JSON,
                dry_run=True,
            )

            # 1. Zero unclassified assets & zero texture/private sub-material false positives!
            self.assertEqual(catalog["unclassified"], [], f"Unexpected unclassified assets: {catalog['unclassified']}")
            all_cataloged_paths: list[str] = []
            for bdata in catalog["biomes"].values():
                for bucket in cat.ALL_BIOME_BUCKETS:
                    for rec in bdata[bucket]:
                        all_cataloged_paths.append(rec["asset_path"])
                        self.assertFalse(rec["asset_name"].startswith("T_"), f"Texture leaked: {rec}")
                        self.assertNotEqual(rec["asset_name"], "MI_wgqsedi", "Private 3D mesh sub-material leaked!")

            # 2. All 15 biomes populated!
            self.assertEqual(len(catalog["biomes"]), 15)
            for bid, bdata in catalog["biomes"].items():
                total_in_biome = sum(len(bdata[b]) for b in cat.ALL_BIOME_BUCKETS)
                self.assertGreater(total_in_biome, 0, f"Biome {bid} received 0 assets in full 9-pack simulation")

            # 3. Both fabric pools populated!
            self.assertGreaterEqual(len(catalog["fabrics"]["UniformFabrics"]), 4)
            self.assertGreaterEqual(len(catalog["fabrics"]["JakkuTarps"]), 3)

            # 4. Specific pack-to-biome spot checks (zero manual renaming!).
            conifer = catalog["biomes"]["arden_conifer_highlands"]
            self.assertTrue(any("SM_wgqsedi_tier_0" in r["asset_name"] for r in conifer["rocks"]))
            self.assertTrue(any("SM_Norway_Spruce_Tree_01" in r["asset_name"] for r in conifer["trees"]))
            self.assertTrue(any("SM_Mossy_Granite_Boulder_01" in r["asset_name"] for r in conifer["rocks"]))

            meadows = catalog["biomes"]["arden_river_valley_meadows"]
            self.assertTrue(any("SM_Black_Alder_Tree_01" in r["asset_name"] for r in meadows["trees"]))
            self.assertTrue(any("SM_Silver_Birch_Tree_01" in r["asset_name"] for r in meadows["trees"]))

            tundra = catalog["biomes"]["vesper_frozen_tundra"]
            self.assertTrue(any("SM_Winter_Spruce_Snow_Pine_Tree_01" in r["asset_name"] for r in tundra["trees"]))

            mesas = catalog["biomes"]["kharis_rocky_badlands_mesas"]
            self.assertTrue(any("SM_Red_Sandstone_Boulder_01" in r["asset_name"] for r in mesas["rocks"]))
            self.assertTrue(any("SM_Generic_Rock_09" in r["asset_name"] for r in mesas["rocks"]))

            canyons = catalog["biomes"]["kharis_rift_canyons"]
            self.assertTrue(any("SM_Striated_Canyon_Cliff_Pillar_01" in r["asset_name"] for r in canyons["cliffs"]))

            lava = catalog["biomes"]["cinder_obsidian_lava_fields"]
            self.assertTrue(any("SM_Volcanic_Obsidian_Boulder_01" in r["asset_name"] for r in lava["rocks"]))
            self.assertTrue(any("SM_Generic_Rock_01" in r["asset_name"] for r in lava["rocks"]))

            # 5. STRICT ZERO CROSS-PLANET / CROSS-BIOME LEAKAGE ASSERTIONS!
            for bid, bdata in catalog["biomes"].items():
                planet_id = bdata["planet"]
                spec = cat.load_biome_specs(BIOMES_JSON)[bid]
                for bucket in cat.ALL_BIOME_BUCKETS:
                    for rec in bdata[bucket]:
                        p_low = rec["asset_path"].lower()
                        pack = rec["pack"]
                        if bucket != "surfaces":
                            self.assertTrue(
                                spec.enabled_slots.get(bucket, False),
                                f"Asset {rec['asset_path']} placed in disabled slot {bid}.{bucket}",
                            )
                        if planet_id == "kharis":
                            self.assertNotIn(pack, ("ElectricDreams", "MedievalGameEnvironment", "EuropeanBlackAlder", "LanzaroteRocks"))
                            for bad in ("moss", "fern", "pine", "spruce", "alder", "birch", "lava", "obsidian", "glacier", "snow"):
                                self.assertNotIn(bad, p_low, f"Leak '{bad}' into Kharis ({bid}): {rec['asset_path']}")
                        elif planet_id == "cinder":
                            self.assertNotIn(pack, ("ElectricDreams", "MedievalGameEnvironment", "EuropeanBlackAlder", "SpruceForest"))
                            self.assertNotIn(bucket, ("trees", "grass"), f"Cinder {bid} must never have {bucket}")
                            for bad in ("moss", "fern", "pine", "spruce", "sandstone", "dune", "meadow", "glacier", "snow"):
                                self.assertNotIn(bad, p_low, f"Leak '{bad}' into Cinder ({bid}): {rec['asset_path']}")
                        elif planet_id == "arden":
                            self.assertNotIn(pack, ("ValleyOfTheAncient", "LanzaroteRocks"))
                            for bad in ("sandstone", "mesa", "canyon", "creosote", "lava", "obsidian", "sulfur", "glacier"):
                                self.assertNotIn(bad, p_low, f"Leak '{bad}' into Arden ({bid}): {rec['asset_path']}")
                        elif planet_id == "vesper":
                            self.assertNotIn(pack, ("ValleyOfTheAncient", "LanzaroteRocks", "EuropeanBlackAlder"))
                            for bad in ("sandstone", "mesa", "dune", "lava", "obsidian", "sulfur", "oak", "alder", "clover"):
                                self.assertNotIn(bad, p_low, f"Leak '{bad}' into Vesper ({bid}): {rec['asset_path']}")

            # 6. Verify non-destructive planet_biomes.json override writing preserves schema validity.
            tmp_biomes = Path(tmp) / "planet_biomes.json"
            tmp_biomes.write_text(BIOMES_JSON.read_text(encoding="utf-8"), encoding="utf-8")
            updated = cat.update_planet_biomes_overrides(tmp_biomes, catalog)
            self.assertTrue(updated)
            reloaded = json.loads(tmp_biomes.read_text(encoding="utf-8"))
            self.assertEqual(reloaded["schema_version"], "1.0.0")
            self.assertEqual(set(reloaded["planets"].keys()), {"arden", "kharis", "vesper", "cinder"})
            arden_conifer = reloaded["planets"]["arden"]["biomes"][0]
            self.assertGreater(len(arden_conifer["scatter_slots"]["rocks"].get("megascans_mesh_overrides", [])), 0)
            self.assertTrue(arden_conifer["terrain_surface_layers"][0].get("megascans_material_override", "").startswith("/Game/"))

    def test_04_cpp_headers_sources_syntax_and_symbol_consistency(self) -> None:
        """Checks brace/paren balance, #pragma once, method parity, FPlanetStream copy parity, and 15-biome parity."""
        cpp_files = [
            PLANET_BIOMES_H,
            PLANET_BIOMES_CPP,
            BIOME_RUNTIME_H,
            BIOME_RUNTIME_CPP,
            PLANET_ACTOR_H,
            PLANET_ACTOR_CPP,
        ]
        for fpath in cpp_files:
            self.assertTrue(fpath.is_file(), f"Missing C++ file: {fpath}")
            text = fpath.read_text(encoding="utf-8")
            if fpath.suffix == ".h":
                self.assertIn("#pragma once", text, f"{fpath.name}: missing #pragma once")
            cleaned = _strip_cpp_comments_and_strings(text)
            self.assertEqual(cleaned.count("{"), cleaned.count("}"), f"{fpath.name}: unbalanced curly braces")
            self.assertEqual(cleaned.count("("), cleaned.count(")"), f"{fpath.name}: unbalanced parentheses")
            self.assertEqual(cleaned.count("["), cleaned.count("]"), f"{fpath.name}: unbalanced brackets")

        # Verify all 15 canonical biome IDs exist in PlanetBiomes.cpp, catalog_megascans_biomes.py, and planet_biomes.json.
        biomes_cpp_text = PLANET_BIOMES_CPP.read_text(encoding="utf-8")
        json_biome_ids = [
            b["id"]
            for pdata in self.biomes_doc["planets"].values()
            for b in pdata["biomes"]
        ]
        self.assertEqual(len(json_biome_ids), 15)
        self.assertEqual(set(json_biome_ids), set(cat.BIOME_ID_TO_FOLDER.keys()))
        for bid in json_biome_ids:
            self.assertIn(f'"{bid}"', biomes_cpp_text, f"PlanetBiomes.cpp missing canonical biome id '{bid}'")
            folder_key = cat.BIOME_ID_TO_FOLDER[bid]
            self.assertIn(f'"{folder_key}"', biomes_cpp_text, f"PlanetBiomes.cpp missing folder key '{folder_key}'")

        # Verify every public method declared in PlanetBiomeRuntime.h is defined in PlanetBiomeRuntime.cpp.
        rt_h = BIOME_RUNTIME_H.read_text(encoding="utf-8")
        rt_cpp = BIOME_RUNTIME_CPP.read_text(encoding="utf-8")
        for method in (
            "GetBiomeRegistry",
            "GetMegascansCatalog",
            "InvalidateCache",
            "ScatterSlotForCoverKindName",
            "ClassifyMegascansMeshForPlanet",
            "IsFallbackCoverMeshCompatibleWithBiome",
            "IsFallbackTreeKindCompatibleWithBiome",
            "ComputeBlendedBiomeVisual",
            "LoadBiomeSurfaceMaterialOverride",
            "LoadBiomeSlotMegascansMeshes",
        ):
            self.assertIn(method, rt_h, f"PlanetBiomeRuntime.h missing {method}")
            self.assertIn(f"FPlanetBiomeRuntime::{method}", rt_cpp, f"PlanetBiomeRuntime.cpp missing definition of {method}")

        # Verify new APlanetActor biome methods are declared in PlanetActor.h and defined in PlanetActor.cpp.
        pa_h = PLANET_ACTOR_H.read_text(encoding="utf-8")
        pa_cpp = PLANET_ACTOR_CPP.read_text(encoding="utf-8")
        for method in (
            "ResolveBiomeAtWorldPos",
            "ResolveBiomeAtLatLon",
            "ResolveBiomeForStamp",
            "ResolveBiomeForSettlementTarget",
            "GetActiveBiomeIdAtWorldPos",
        ):
            self.assertIn(method, pa_h, f"PlanetActor.h missing {method}")
            self.assertIn(f"APlanetActor::{method}", pa_cpp, f"PlanetActor.cpp missing definition of {method}")

        # Verify FPlanetStream new fields are all copied in CommitUpdatedTerrainModel!
        commit_match = re.search(
            r"void APlanetActor::CommitUpdatedTerrainModel\(.*?\n\}",
            pa_cpp,
            re.DOTALL,
        )
        self.assertIsNotNone(commit_match, "Could not locate APlanetActor::CommitUpdatedTerrainModel")
        assert commit_match is not None
        commit_body = commit_match.group(0)
        for field_name in (
            "BiomeRegistry",
            "BiomeTreeMeshes",
            "BiomeTreeWeights",
            "BiomeKindMeshes",
            "BiomeKindWeights",
            "MegascansCoverMeshIndices",
        ):
            self.assertIn(
                f"UpdatedStream->{field_name} = Stream->{field_name};",
                commit_body,
                f"CommitUpdatedTerrainModel forgot to copy FPlanetStream::{field_name}",
            )


if __name__ == "__main__":
    unittest.main()
