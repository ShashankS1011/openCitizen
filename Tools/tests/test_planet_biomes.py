#!/usr/bin/env python3
"""Offline validation suite for the data-driven multi-biome & Megascans planet registry.

`Tools/tests/test_planet_biomes.py`

Pure offline Python unittest suite (zero UE / Blender dependencies) verifying:
  1. `Content/Data/Planets/planet_biomes.json` parses cleanly and conforms to schema v1.
  2. All 4 hero planets (`arden`, `kharis`, `vesper`, `cinder`) define 3-5 unique biomes
     matching C++ `EPlanetArchetype`, `EPlanetTerrainKind`, and `EPlanetBiome` enums.
  3. 100% real-LiDAR stamp coverage: every `lidar_stamp_id` exists in its planet's
     `Content/Terrain/Stamps/<planet>/<planet>_stamps_manifest.json`, and every shipped
     `.pstamp` tile across all 4 planets (44 total) is assigned to at least one biome.
  4. 100% settlement `biome_target` coverage for `arden_world_manifest.json` (50 sites)
     and `kharis_world_manifest.json` (15 sites).
  5. Placement rule numeric bounds, PBR terrain surface layers, and all 6 scatter slots
     (`rocks`, `cliffs`, `debris`, `trees`, `bushes`, `grass`) are well-formed and
     ecologically coherent (e.g., zero temperate trees/grass on Cinder or Kharis dunes).
  6. Megascans drop folder conventions and auto-match keywords are populated for every
     pack-targeted surface and scatter slot.

Usage:
    python3 -m unittest Tools/tests/test_planet_biomes.py -v
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BIOMES_JSON = REPO_ROOT / "Content" / "Data" / "Planets" / "planet_biomes.json"
PLANET_ACTOR_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "PlanetActor.h"
PLANET_TERRAIN_H = REPO_ROOT / "Source" / "PlanetCore" / "Public" / "PlanetTerrain.h"

EXPECTED_PLANETS: dict[str, tuple[int, int]] = {
    "arden": (4, 5),
    "kharis": (4, 5),
    "vesper": (3, 4),
    "cinder": (3, 4),
}

REQUIRED_SCATTER_SLOTS: tuple[str, ...] = (
    "rocks",
    "cliffs",
    "debris",
    "trees",
    "bushes",
    "grass",
)

VALID_GROUND_CHANNELS: set[str] = {
    "Grass",
    "Forest",
    "Rock",
    "Sand",
    "Snow",
    "Dry",
    "Bare",
}


def _parse_cpp_enum_values(header_path: Path, enum_name: str) -> set[str]:
    text = header_path.read_text(encoding="utf-8")
    m = re.search(rf"enum\s+class\s+{re.escape(enum_name)}\s*:\s*\w+\s*\{{(.*?)\}};", text, re.S)
    if not m:
        raise AssertionError(f"Could not find enum class {enum_name} in {header_path}")
    body = re.sub(r"//[^\n]*", "", m.group(1))
    values: set[str] = set()
    for line in body.splitlines():
        token = line.strip().rstrip(",")
        if not token:
            continue
        name = token.split("=")[0].strip()
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
            values.add(name)
    return values


class TestPlanetBiomesRegistry(unittest.TestCase):
    doc: dict[str, Any]
    cpp_archetypes: set[str]
    cpp_terrain_kinds: set[str]
    cpp_biomes: set[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.assertTrue(BIOMES_JSON.is_file(), f"Missing {BIOMES_JSON}")
        cls.doc = json.loads(BIOMES_JSON.read_text(encoding="utf-8"))
        cls.cpp_archetypes = _parse_cpp_enum_values(PLANET_ACTOR_H, "EPlanetArchetype")
        cls.cpp_terrain_kinds = _parse_cpp_enum_values(PLANET_TERRAIN_H, "EPlanetTerrainKind")
        cls.cpp_biomes = _parse_cpp_enum_values(PLANET_TERRAIN_H, "EPlanetBiome")

    def test_01_top_level_schema_and_planet_counts(self) -> None:
        self.assertEqual(self.doc.get("schema_version"), "1.0.0")
        self.assertEqual(self.doc.get("engine_target"), "UE 5.8")

        mega = self.doc.get("megascans_integration", {})
        self.assertEqual(mega.get("content_root"), "/Game/Megascans")
        self.assertEqual(mega.get("metal_sampler_limit"), 16)
        self.assertIn("surfaces", mega.get("drop_folders", {}))
        self.assertIn("rocks", mega.get("drop_folders", {}))
        self.assertIn("foliage", mega.get("drop_folders", {}))

        audit = self.doc.get("existing_engine_audit", {})
        self.assertGreaterEqual(len(audit.get("implemented_today", [])), 4)
        self.assertGreaterEqual(len(audit.get("missing_for_multi_biome_megascans", [])), 3)

        planets = self.doc.get("planets", {})
        self.assertEqual(set(planets.keys()), set(EXPECTED_PLANETS.keys()))

        seen_biome_ids: set[str] = set()
        for planet_key, (min_b, max_b) in EXPECTED_PLANETS.items():
            pdata = planets[planet_key]
            self.assertIn(pdata["archetype"], self.cpp_archetypes)
            self.assertIn(pdata["terrain_kind"], self.cpp_terrain_kinds)
            biomes = pdata.get("biomes", [])
            self.assertTrue(
                min_b <= len(biomes) <= max_b,
                f"{planet_key}: expected {min_b}-{max_b} biomes, got {len(biomes)}",
            )
            for biome in biomes:
                bid = biome["id"]
                self.assertNotIn(bid, seen_biome_ids, f"Duplicate biome id: {bid}")
                seen_biome_ids.add(bid)
                self.assertTrue(biome["display_name"].strip())
                self.assertTrue(biome["description"].strip())
                self.assertGreater(len(biome["legacy_cpp_biomes"]), 0)
                for legacy in biome["legacy_cpp_biomes"]:
                    self.assertIn(legacy, self.cpp_biomes, f"{bid}: unknown EPlanetBiome '{legacy}'")

    def test_02_real_lidar_stamp_manifest_100_percent_coverage(self) -> None:
        total_stamps = 0
        for planet_key, pdata in self.doc["planets"].items():
            manifest_path = REPO_ROOT / pdata["stamp_manifest"]
            self.assertTrue(manifest_path.is_file(), f"{planet_key}: missing stamp manifest {manifest_path}")
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest_ids = {s["id"] for s in manifest.get("stamps", [])}
            self.assertGreater(len(manifest_ids), 0, f"{planet_key}: stamp manifest is empty")
            total_stamps += len(manifest_ids)

            assigned_ids: set[str] = set()
            for biome in pdata["biomes"]:
                bid = biome["id"]
                stamp_ids = biome["placement_rules"].get("lidar_stamp_ids", [])
                self.assertGreater(len(stamp_ids), 0, f"{bid}: must map at least one real LiDAR stamp")
                for sid in stamp_ids:
                    self.assertIn(
                        sid,
                        manifest_ids,
                        f"{bid}: lidar_stamp_id '{sid}' not found in {manifest_path.name}",
                    )
                    assigned_ids.add(sid)

            unassigned = sorted(manifest_ids - assigned_ids)
            self.assertEqual(
                unassigned,
                [],
                f"{planet_key}: LiDAR stamps not mapped to any biome: {unassigned}",
            )

        self.assertEqual(total_stamps, 44, f"Expected 44 total LiDAR stamps across 4 planets, found {total_stamps}")

    def test_03_settlement_world_manifest_biome_target_coverage(self) -> None:
        for planet_key, pdata in self.doc["planets"].items():
            wm_rel = pdata.get("world_manifest")
            if not wm_rel:
                continue
            wm_path = REPO_ROOT / wm_rel
            self.assertTrue(wm_path.is_file(), f"{planet_key}: missing world manifest {wm_path}")
            wm = json.loads(wm_path.read_text(encoding="utf-8"))
            used_targets = {str(site["biome_target"]) for site in wm.get("sites", [])}
            mapped_targets = {
                str(t)
                for biome in pdata["biomes"]
                for t in biome.get("settlement_biome_targets", [])
            }
            missing = sorted(used_targets - mapped_targets)
            self.assertEqual(
                missing,
                [],
                f"{planet_key}: world_manifest biome_targets missing from planet_biomes.json: {missing}",
            )

    def test_04_placement_rules_and_pbr_surface_layers_valid(self) -> None:
        for planet_key, pdata in self.doc["planets"].items():
            expected_surface_prefix = f"Content/Megascans/Surfaces/{pdata['display_name']}"
            self.assertEqual(pdata["surfaces_drop_folder"], expected_surface_prefix)

            for biome in pdata["biomes"]:
                bid = biome["id"]
                rules = biome["placement_rules"]
                elev_lo, elev_hi = rules["elevation_m"]
                self.assertLess(elev_lo, elev_hi, f"{bid}: invalid elevation_m {rules['elevation_m']}")
                slope_lo, slope_hi = rules["slope_deg"]
                self.assertTrue(0.0 <= slope_lo < slope_hi <= 90.0, f"{bid}: invalid slope_deg {rules['slope_deg']}")
                temp_lo, temp_hi = rules["temperature_c"]
                self.assertLess(temp_lo, temp_hi, f"{bid}: invalid temperature_c {rules['temperature_c']}")
                moist_lo, moist_hi = rules["moisture"]
                self.assertTrue(0.0 <= moist_lo < moist_hi <= 1.0, f"{bid}: invalid moisture {rules['moisture']}")

                pnoise = rules["province_noise"]
                self.assertGreater(pnoise["wavelength_m"], 0.0)
                self.assertTrue(-1.0 <= pnoise["range"][0] < pnoise["range"][1] <= 1.0)

                affinity = rules["erosion_mask_affinity"]
                self.assertEqual(set(affinity.keys()), {"flow", "talus", "wear", "strata"})
                for ch, val in affinity.items():
                    self.assertTrue(0.0 <= float(val) <= 1.0, f"{bid}: affinity {ch}={val} out of [0,1]")

                surfaces = biome.get("terrain_surface_layers", [])
                self.assertGreaterEqual(len(surfaces), 1, f"{bid}: needs >= 1 PBR terrain surface layer")
                for surf in surfaces:
                    self.assertIn(surf["ground_channel_hint"], VALID_GROUND_CHANNELS)
                    self.assertIn(surf["fallback_polyhaven_layer"], VALID_GROUND_CHANNELS)
                    self.assertGreater(float(surf["tiling_m"]), 0.0)
                    self.assertIn(surf["target_resolution"], {"2K", "4K"})
                    self.assertEqual(surf["pbr_maps"], ["Albedo", "Normal", "ORM"])
                    self.assertEqual(surf["drop_folder"], expected_surface_prefix)
                    self.assertGreater(len(surf["auto_match_keywords"]), 0)
                    self.assertTrue(surf["recommended_fab_search"].strip())

    def test_05_scatter_slots_drop_folders_and_ecological_coherence(self) -> None:
        for planet_key, pdata in self.doc["planets"].items():
            for biome in pdata["biomes"]:
                bid = biome["id"]
                slots = biome.get("scatter_slots", {})
                self.assertEqual(set(slots.keys()), set(REQUIRED_SCATTER_SLOTS), f"{bid}: missing scatter slots")

                for slot_name, slot in slots.items():
                    self.assertIsInstance(slot["enabled"], bool)
                    self.assertGreater(float(slot["spacing_m"]), 0.0)
                    smin, smax = slot["scale_range"]
                    self.assertTrue(0.0 < smin <= smax, f"{bid}.{slot_name}: invalid scale_range")
                    sl_min, sl_max = slot["slope_range_deg"]
                    self.assertTrue(0.0 <= sl_min < sl_max <= 90.0, f"{bid}.{slot_name}: invalid slope_range_deg")
                    f_start, f_end = slot["cull_fade_m"]
                    self.assertTrue(0.0 < f_start < f_end, f"{bid}.{slot_name}: invalid cull_fade_m")

                    drop = slot["drop_folder"]
                    if slot_name in ("rocks", "cliffs", "debris"):
                        self.assertTrue(
                            drop.startswith("Content/Megascans/Rocks/"),
                            f"{bid}.{slot_name}: expected Rocks drop folder, got {drop}",
                        )
                    else:
                        self.assertTrue(
                            drop.startswith("Content/Megascans/Foliage/"),
                            f"{bid}.{slot_name}: expected Foliage drop folder, got {drop}",
                        )

                    pack_count = int(slot["target_pack_count"])
                    self.assertGreaterEqual(pack_count, 0)
                    if pack_count > 0:
                        self.assertTrue(slot["enabled"], f"{bid}.{slot_name}: target_pack_count > 0 but disabled")
                        self.assertTrue(
                            slot["recommended_fab_search"].strip(),
                            f"{bid}.{slot_name}: missing recommended_fab_search",
                        )
                        self.assertGreater(
                            len(slot["auto_match_keywords"]),
                            0,
                            f"{bid}.{slot_name}: missing auto_match_keywords",
                        )

                # Strict ecological coherence across planets
                if planet_key == "cinder":
                    self.assertFalse(slots["trees"]["enabled"], f"{bid}: volcanic Cinder must not scatter trees")
                    self.assertFalse(slots["grass"]["enabled"], f"{bid}: volcanic Cinder must not scatter grass")
                if planet_key == "kharis":
                    self.assertFalse(slots["trees"]["enabled"], f"{bid}: Kharis arid biomes disable lush trees")
                    for kw in slots["bushes"]["auto_match_keywords"]:
                        self.assertNotIn("fern", kw.lower())
                        self.assertNotIn("pine", kw.lower())

    def test_06_phase_shopping_list_budget_sanity(self) -> None:
        phase_surface_counts = {1: 0, 2: 0}
        phase_mesh_counts = {1: 0, 2: 0}
        for pdata in self.doc["planets"].values():
            phase = int(pdata["phase"])
            self.assertIn(phase, (1, 2))
            for biome in pdata["biomes"]:
                self.assertEqual(int(biome["phase"]), phase)
                phase_surface_counts[phase] += len(biome["terrain_surface_layers"])
                for slot in biome["scatter_slots"].values():
                    phase_mesh_counts[phase] += int(slot["target_pack_count"])

        # Phase 1 (Arden + Kharis): substantial curated essentials; Phase 2 (Vesper + Cinder): focused expansion
        self.assertGreaterEqual(phase_surface_counts[1], 14)
        self.assertGreaterEqual(phase_mesh_counts[1], 30)
        self.assertGreaterEqual(phase_surface_counts[2], 8)
        self.assertGreaterEqual(phase_mesh_counts[2], 14)


if __name__ == "__main__":
    unittest.main()
