#!/usr/bin/env python3
"""Comprehensive Unit & Dry-Run Integration Tests for the Tier-3 Variant Multiplier.

Covers:
  1. Profile catalog schema completeness across all 4 orthogonal Tier-3 axes.
  2. 100% mesh ID verification against `SourceAssets/generated/modular_master_registry.json`.
  3. 100% real UE `MI_*` / `MI_PBR_*` Material Instance verification on disk.
  4. Zero `scale != 1.0` squashing on architectural shells and emitted Tier-3 variants.
  5. Deterministic reproducibility across repeated runs.
  6. Read-only dry-run quantitative gates on `Content/Places/meridian_v2.json` and
     `Content/Places/mos_karran_v2.json` (>= 3.0x fingerprint multiplication, >= 6 rooftop
     crowns per city, 0 doorway/headroom/floor/prop/biome-lock violations, input files untouched).
  7. Synthetic geometric edge cases (doorway apron guard, short-building headroom guard,
     spire/dome stacking exclusion, in-memory `build_augmented_site=True` scale normalization).
"""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Tools.sites.city_gen.tier3_variant_multiplier import (
    ARCHITECTURAL_SHELL_SCALE,
    CANONICAL_WEALTH_TIERS,
    MIN_DOORWAY_CLEAR_APRON_M,
    MIN_SIDEWALK_HEADROOM_M,
    PBR_INSTANCES_DIR,
    PROFILES_PATH,
    REGISTRY_PATH,
    Tier3Registry,
    apply_tier3_variants,
    collect_profile_mesh_ids,
    dry_run_site_file,
    load_variant_profiles,
    validate_profiles,
)

MERIDIAN_PATH = PROJECT_ROOT / "Content" / "Places" / "meridian_v2.json"
MOS_KARRAN_PATH = PROJECT_ROOT / "Content" / "Places" / "mos_karran_v2.json"


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class TestTier3VariantProfiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = Tier3Registry(REGISTRY_PATH)
        cls.profiles = load_variant_profiles(PROFILES_PATH)

    def test_profile_all_meshes_in_registry_and_tier3_valid(self) -> None:
        audit = validate_profiles(self.profiles, self.registry, PBR_INSTANCES_DIR)
        self.assertTrue(audit["passed"], f"Profile validation failed: {audit}")
        self.assertEqual(audit["missing_meshes"], [])
        self.assertEqual(audit["missing_materials"], [])
        self.assertEqual(audit["biome_conflicts"], [])
        self.assertGreaterEqual(audit["total_mesh_ids"], 50)
        self.assertGreaterEqual(audit["total_material_paths"], 40)

        for pid in collect_profile_mesh_ids(self.profiles):
            rec = self.registry.get(pid)
            self.assertGreater(rec.triangles, 0, f"Mesh {pid} has 0 triangles")
            self.assertTrue(rec.visual_valid, f"Mesh {pid} is not visual_valid")

    def test_four_axes_and_five_wealth_tiers_complete(self) -> None:
        # Scale policy locked to 1.00
        sp = self.profiles["scale_policy"]
        self.assertEqual(sp["architectural_shell_scale"], 1.0)
        self.assertFalse(sp["allow_non_uniform_scale"])
        self.assertFalse(sp["allow_scale_squash"])

        # Axis 1: 4 story stack tiers (1x..4x)
        stacks = self.profiles["axis_1_height_stacks"]
        self.assertEqual({s["stories"] for s in stacks.values()}, {1, 2, 3, 4})

        # Axis 2: >= 6 distinct rooftop crown archetypes for both temperate_urban and arid_frontier
        crowns = self.profiles["axis_2_rooftop_crowns"]
        arden_crowns = [k for k, v in crowns.items() if "temperate_urban" in v.get("allowed_biomes", [])]
        kharis_crowns = [k for k, v in crowns.items() if "arid_frontier" in v.get("allowed_biomes", [])]
        self.assertGreaterEqual(len(arden_crowns), 6, f"Need >=6 Arden crowns, got {arden_crowns}")
        self.assertGreaterEqual(len(kharis_crowns), 6, f"Need >=6 Kharis crowns, got {kharis_crowns}")

        # Axis 3: >= 5 facade attachment archetypes
        facades = self.profiles["axis_3_facade_attachments"]
        self.assertGreaterEqual(len(facades), 5)

        # Axis 4: all 5 canonical wealth/cleanliness/seediness tiers present
        tiers = self.profiles["axis_4_wealth_wear_tiers"]
        for t in CANONICAL_WEALTH_TIERS:
            self.assertIn(t, tiers)
            self.assertTrue(tiers[t]["biome_palettes"].get("temperate_urban"))
            self.assertTrue(tiers[t]["biome_palettes"].get("arid_frontier"))


class TestTier3DryRunCities(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = Tier3Registry(REGISTRY_PATH)
        cls.profiles = load_variant_profiles(PROFILES_PATH)

    def test_meridian_dry_run_multiplication_and_safety(self) -> None:
        self.assertTrue(MERIDIAN_PATH.exists(), "meridian_v2.json missing")
        sha_before = _file_sha256(MERIDIAN_PATH)

        res = dry_run_site_file(MERIDIAN_PATH, registry=self.registry, profiles=self.profiles)
        summary = res.summary_dict()

        self.assertEqual(res.biome, "temperate_urban")
        self.assertGreaterEqual(res.multiplication_factor, 3.0)
        self.assertGreater(res.after_unique_fingerprints, res.before_unique_fingerprints * 3)
        self.assertEqual(summary["distinct_wealth_tiers"], 5)
        self.assertEqual(summary["distinct_stacks_used"], 4)
        self.assertGreaterEqual(summary["distinct_crowns_used"], 6)
        self.assertGreaterEqual(summary["distinct_facades_used"], 5)

        # Strict audit gates
        audit = res.audit
        self.assertTrue(audit["passed"], f"Meridian audit failed: {audit}")
        self.assertEqual(audit["missing_mesh_count"], 0)
        self.assertEqual(audit["scale_violation_count"], 0)
        self.assertEqual(audit["doorway_violation_count"], 0)
        self.assertEqual(audit["headroom_violation_count"], 0)
        self.assertEqual(audit["floor_overlap_count"], 0)
        self.assertEqual(audit["prop_overlap_count"], 0)
        self.assertEqual(audit["biome_lock_violation_count"], 0)

        # Verify zero Kharis mudbrick/shanty meshes in Meridian emitted instances
        for em in res.emitted_instances:
            self.assertTrue(self.registry.has_part(em.part_id))
            self.assertEqual(em.scale, ARCHITECTURAL_SHELL_SCALE)
            self.assertFalse(em.part_id.startswith(("sh2_", "sh3_", "kwg_", "fs_", "jv_")))

        # Verify zero gritty/destitute palettes inside Meridian luxury plazas
        for a in res.assignments:
            if a.is_luxury_plaza:
                self.assertNotIn(a.wealth_tier, ("gritty_underworld", "destitute_frontier"))

        # Verify budget-capped mode still hits >= 3.0x and respects exact cap
        res_cap = dry_run_site_file(
            MERIDIAN_PATH, registry=self.registry, profiles=self.profiles, max_added_instances=4000
        )
        self.assertLessEqual(res_cap.added_instances_count, 4000)
        self.assertGreaterEqual(res_cap.multiplication_factor, 3.0)
        self.assertTrue(res_cap.audit["passed"])

        # Strict read-only check on existing city JSON
        self.assertEqual(_file_sha256(MERIDIAN_PATH), sha_before)

    def test_mos_karran_dry_run_multiplication_and_biome_lock(self) -> None:
        self.assertTrue(MOS_KARRAN_PATH.exists(), "mos_karran_v2.json missing")
        sha_before = _file_sha256(MOS_KARRAN_PATH)

        res = dry_run_site_file(MOS_KARRAN_PATH, registry=self.registry, profiles=self.profiles)
        summary = res.summary_dict()

        self.assertEqual(res.biome, "arid_frontier")
        self.assertGreaterEqual(res.multiplication_factor, 3.0)
        self.assertGreater(res.after_unique_fingerprints, res.before_unique_fingerprints * 3)
        self.assertEqual(summary["distinct_stacks_used"], 4)
        self.assertGreaterEqual(summary["distinct_crowns_used"], 6)
        self.assertGreaterEqual(summary["distinct_facades_used"], 3)

        audit = res.audit
        self.assertTrue(audit["passed"], f"Mos Karran audit failed: {audit}")
        self.assertEqual(audit["missing_mesh_count"], 0)
        self.assertEqual(audit["scale_violation_count"], 0)
        self.assertEqual(audit["doorway_violation_count"], 0)
        self.assertEqual(audit["headroom_violation_count"], 0)
        self.assertEqual(audit["floor_overlap_count"], 0)
        self.assertEqual(audit["prop_overlap_count"], 0)
        self.assertEqual(audit["biome_lock_violation_count"], 0)

        # Strict Kharis biome lock: ZERO Arden neon, ZERO luxury marble/skygarden, ZERO cool cyan/magenta emissives
        forbidden_neon = {
            "mku_vertical_neon_blade_sign_3m",
            "mku_flicker_noodle_sign_2m",
            "mkf_neon_blade_sign_unit",
            "mk_holo_sign_housing",
            "mkvm_rooftop_skygarden_pergola_6m",
        }
        for em in res.emitted_instances:
            self.assertTrue(self.registry.has_part(em.part_id))
            self.assertEqual(em.scale, ARCHITECTURAL_SHELL_SCALE)
            self.assertNotIn(em.part_id, forbidden_neon)
            self.assertFalse(em.part_id.startswith(("mkhs_", "mc6_", "ard_", "jv_arden_")))

        for pal_def in res.injected_palettes.values():
            em_mat = pal_def.get("pbr_slots", {}).get("emissive")
            self.assertNotIn(
                em_mat,
                {
                    "/Game/Materials/PBR/Instances/MI_Emissive_Magenta",
                    "/Game/Materials/PBR/Instances/MI_Emissive_Cyan",
                    "/Game/Materials/PBR/Instances/MI_Emissive_CyanHolo",
                    "/Game/Materials/PBR/Instances/MI_Emissive_BioTeal",
                },
            )

        # Verify budget-capped mode respects exact cap and >= 3.0x
        res_cap = dry_run_site_file(
            MOS_KARRAN_PATH, registry=self.registry, profiles=self.profiles, max_added_instances=2500
        )
        self.assertLessEqual(res_cap.added_instances_count, 2500)
        self.assertGreaterEqual(res_cap.multiplication_factor, 3.0)
        self.assertTrue(res_cap.audit["passed"])

        # Strict read-only check on existing city JSON
        self.assertEqual(_file_sha256(MOS_KARRAN_PATH), sha_before)

    def test_determinism_identical_runs(self) -> None:
        with MOS_KARRAN_PATH.open("r", encoding="utf-8") as fh:
            site_data = json.load(fh)
        r1 = apply_tier3_variants(site_data, registry=self.registry, profiles=self.profiles, seed=777123)
        r2 = apply_tier3_variants(site_data, registry=self.registry, profiles=self.profiles, seed=777123)
        self.assertEqual(r1.after_unique_fingerprints, r2.after_unique_fingerprints)
        self.assertEqual(len(r1.emitted_instances), len(r2.emitted_instances))
        for a, b in zip(r1.emitted_instances, r2.emitted_instances):
            self.assertEqual(a, b)


class TestTier3SyntheticEdgeCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = Tier3Registry(REGISTRY_PATH)
        cls.profiles = load_variant_profiles(PROFILES_PATH)

    def _make_synthetic_site(self, instances: list[list], enterable: dict | None = None, biome_target: str = "temperate") -> dict:
        return {
            "schema": "spacegame_modular_site_v2",
            "name": "synthetic_test_site",
            "biome_target": biome_target,
            "wealth": 2,
            "seed": 4242,
            "blocks": [
                "/Game/Art/Modular/arden_outpost_v1/SM_ard_crew_habitat_terrace_18m.SM_ard_crew_habitat_terrace_18m",
                "/Game/Art/Modular/arden_outpost_v1/SM_ard_atmo_sensor_spire_34m.SM_ard_atmo_sensor_spire_34m",
                "/Game/Art/Modular/homestead_v3/SM_hs3_geodesic_agri_dome_14m.SM_hs3_geodesic_agri_dome_14m",
            ],
            "block_part_ids": [
                "ard_crew_habitat_terrace_18m",
                "ard_atmo_sensor_spire_34m",
                "hs3_geodesic_agri_dome_14m",
            ],
            "palette_names": ["arden_civic_limestone"],
            "palettes": {
                "arden_civic_limestone": {"mode": "preserve_native_pbr", "climate": "Temperate", "wealth": "Pristine"}
            },
            "instances": instances,
            "enterable": enterable or {},
            "pads": [],
        }

    def test_doorway_apron_guard_and_headroom(self) -> None:
        # Surround 3 of 4 walls of an ard_crew_habitat_terrace_18m (19.6 x 12.8 m) with portals
        site = self._make_synthetic_site(
            instances=[[0, 0, 0.0, 0.0, 10.0, 0.0]],
            enterable={
                "p_north": {"centre": [0.0, 0.0, 10.0], "portal": [0.0, 7.0, 10.0], "rear_portal": [0.0, -7.0, 10.0]},
                "p_east": {"centre": [0.0, 0.0, 10.0], "portal": [10.5, 0.0, 10.0]},
                "p_west": {"centre": [0.0, 0.0, 10.0], "portal": [-10.5, 0.0, 10.0]},
            },
        )
        res = apply_tier3_variants(site, registry=self.registry, profiles=self.profiles, seed=99)
        self.assertTrue(res.audit["passed"], f"Doorway guard failed: {res.audit}")
        self.assertEqual(res.audit["doorway_violation_count"], 0)
        self.assertEqual(res.audit["headroom_violation_count"], 0)
        for em in res.emitted_instances:
            if em.axis == "axis_3_facade":
                self.assertGreaterEqual(em.mesh_bottom_z - em.building_base_z, MIN_SIDEWALK_HEADROOM_M)
                for px, py in ((0.0, 7.0), (0.0, -7.0), (10.5, 0.0), (-10.5, 0.0)):
                    dist_edge = ((em.x - px) ** 2 + (em.y - py) ** 2) ** 0.5 - em.radius_xy
                    self.assertGreaterEqual(dist_edge, MIN_DOORWAY_CLEAR_APRON_M)

    def test_spire_and_dome_excluded_from_stacking_and_crowns(self) -> None:
        site = self._make_synthetic_site(
            instances=[
                [1, 0, 0.0, 0.0, 0.0, 0.0],     # ard_atmo_sensor_spire_34m
                [2, 0, 60.0, 0.0, 0.0, 0.0],    # hs3_geodesic_agri_dome_14m
            ]
        )
        res = apply_tier3_variants(site, registry=self.registry, profiles=self.profiles, seed=1234)
        self.assertTrue(res.audit["passed"])
        for a in res.assignments:
            self.assertEqual(a.actual_stack, "1x_base")
            self.assertEqual(a.actual_crown, "none")

    def test_augmented_site_normalizes_shell_scales_to_one(self) -> None:
        # Input shell deliberately squashed to scale=0.78 -> must normalize to 1.00!
        site = self._make_synthetic_site(
            instances=[
                [0, 0, 0.0, 0.0, 5.0, 0.0, 0.0, 0.0, 0.78],
                [0, 0, 40.0, 0.0, 5.0, 90.0, 0.0, 0.0, 1.15],
            ]
        )
        res = apply_tier3_variants(
            site,
            registry=self.registry,
            profiles=self.profiles,
            normalize_shell_scales=True,
            build_augmented_site=True,
        )
        self.assertTrue(res.audit["passed"])
        self.assertEqual(res.audit["scale_violation_count"], 0)
        aug = res.augmented_site
        self.assertIsNotNone(aug)
        assert aug is not None
        # Original 2 shells must now have exact scale == 1.0
        self.assertEqual(aug["instances"][0][8], 1.0)
        self.assertEqual(aug["instances"][1][8], 1.0)
        # All newly appended instances must be 6-element tuples (implicit exact scale == 1.0)
        for row in aug["instances"][2:]:
            self.assertEqual(len(row), 6)
            self.assertLess(row[0], len(aug["blocks"]))
            self.assertLess(row[0], len(aug["block_part_ids"]))
            self.assertLess(row[1], len(aug["palette_names"]))
        # Source dict was NOT mutated in place
        self.assertEqual(site["instances"][0][8], 0.78)


if __name__ == "__main__":
    unittest.main(verbosity=2)
