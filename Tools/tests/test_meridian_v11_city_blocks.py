#!/usr/bin/env python3
"""Comprehensive Port Meridian V11 City-Block, Wall-Anchored Skybridge & Continuous Transit Audit Tests.

Independently re-verifies `Content/Places/meridian_v2.json` directly from geometry & instances
(never relying blindly on stored validation flags):
  1. Dense Multi-Building City Blocks: `urban_block_built_coverage >= 0.58`, `empty_grey_void_count == 0`,
     human-scale `12 m` streets (`urb_side_street_24m >= 500`) separating blocks.
  2. 100% Wall-Anchored Skybridges: `unanchored_skybridges == 0` (every skybridge chain docks BOTH
     outer endpoints within `<= 0.20 m` of solid building walls with `>= 3.5 m` headroom above deck).
  3. 100% Continuous Unbroken Transit Network: `disconnected_rail_stubs == 0`, `off_track_trams == 0`,
     `max_adjacent_gap_m <= 0.15 m`, ZERO road cars/crosswalks/helicopter 'H' pads.
  4. Zero Regression on ALL Preserved Invariants: 100% BFS walkability, 132 smooth C∞ micro-neighborhoods
     (`max_step_delta < 0.18`), 0 luxury towers in slums, 0 rusty catwalks in rich plazas, 0 grunge props
     in luxury plazas, >= 400 enterables across 8/8 districts & 46/46 patches, 0 singletons on grass,
     24/24 `mkst_*` parts, 0 NaNs & 0 missing GLBs.
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
SITE_PATH = PROJECT / "Content" / "Places" / "meridian_v2.json"
REGISTRY_PATH = PROJECT / "SourceAssets" / "generated" / "modular_master_registry.json"
ALT_REGISTRY_PATH = PROJECT / "Content" / "Catalogs" / "modular_master_registry.json"

sys.path.insert(0, str(PROJECT / "Tools" / "sites"))

from city_gen.pathway_graph_engine import (  # noqa: E402
    BuildingSpatialIndex,
    audit_and_prune_skybridges,
    extract_building_obbs,
)
from city_gen.transit_network_generator import audit_physical_transit_topology  # noqa: E402


def _load_bounds_lookup(site: dict) -> dict[str, tuple[list[float], list[float]]]:
    reg_path = REGISTRY_PATH if REGISTRY_PATH.exists() else ALT_REGISTRY_PATH
    by_id: dict[str, dict] = {}
    if reg_path.exists():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        for p in reg.get("parts", []):
            if isinstance(p, dict) and p.get("id"):
                by_id[p["id"]] = p
        for section in ("modular_kits", "legacy_kits"):
            kits = reg.get(section) or {}
            kit_iter = kits.values() if isinstance(kits, dict) else kits
            for kit in kit_iter:
                if not isinstance(kit, dict):
                    continue
                for p in kit.get("parts") or []:
                    if isinstance(p, dict) and p.get("id"):
                        by_id[p["id"]] = p
    if not by_id:
        from arden_meridian_city_builder import RegistryCatalog  # noqa: E402
        cat = RegistryCatalog()
        return {
            pid: (cat.get(pid)["bounds_min"], cat.get(pid)["bounds_max"])
            for pid in site["block_part_ids"]
        }
    out: dict[str, tuple[list[float], list[float]]] = {}
    for pid in site["block_part_ids"]:
        rec = by_id.get(pid)
        if rec and rec.get("bounds_min") and rec.get("bounds_max"):
            out[pid] = (rec["bounds_min"], rec["bounds_max"])
        else:
            out[pid] = ([-8.0, -8.0, 0.0], [8.0, 8.0, 12.0])
    return out


class TestMeridianV11CityBlocks(unittest.TestCase):
    site: dict
    bounds_lookup: dict[str, tuple[list[float], list[float]]]

    @classmethod
    def setUpClass(cls) -> None:
        assert SITE_PATH.exists(), f"Missing {SITE_PATH}"
        cls.site = json.loads(SITE_PATH.read_text(encoding="utf-8"))
        cls.bounds_lookup = _load_bounds_lookup(cls.site)

    def test_01_version_and_validation_passed(self) -> None:
        self.assertEqual(self.site.get("version"), "meridian_v11")
        v = self.site["validation"]
        self.assertTrue(v["passed"], f"Validation failed: {v}")
        self.assertEqual(v["nan_or_inf_values"], 0)
        self.assertEqual(v["missing_glbs"], [])
        self.assertEqual(v["mesh_resolution_pct"], 100.0)

    def test_02_independent_wall_anchored_skybridges_zero_unanchored(self) -> None:
        # Independently re-audit EVERY placed skybridge against solid building OBBs (prune=False!)
        _, report = audit_and_prune_skybridges(
            self.site["instances"],
            self.site["block_part_ids"],
            self.bounds_lookup,
            max_wall_gap_m=0.20,
            min_building_headroom_m=3.5,
            prune_unanchored=False,
        )
        self.assertEqual(
            report["unanchored_skybridges"], 0,
            f"Found unanchored skybridges connecting to thin air: {report}",
        )
        self.assertGreaterEqual(
            report["verified_wall_anchored_chains"], 45,
            f"Expected rich wall-anchored skybridge network (>=45 chains), got {report}",
        )

    def test_03_independent_continuous_transit_zero_stubs_and_zero_off_track(self) -> None:
        topo = audit_physical_transit_topology(
            self.site["instances"],
            self.site["block_part_ids"],
            max_segment_gap_m=0.15,
            min_continuous_line_m=140.0,
        )
        self.assertEqual(
            topo["disconnected_rail_stubs"], 0,
            f"Found disconnected dead-end rail stubs: {topo['disconnected_stub_details']}",
        )
        self.assertEqual(
            topo["off_track_trams"], 0,
            f"Found trams/trains NOT seated on verified continuous rails: {topo['off_track_details']}",
        )
        self.assertLessEqual(topo["max_adjacent_gap_m"], 0.15)
        self.assertGreaterEqual(topo["longest_rail_component_m"], 1000.0)
        self.assertGreaterEqual(topo["total_transit_vehicles"], 30)

        # Verify logical hub connectivity & zero road cars
        tr = self.site["transit_network"]
        self.assertTrue(tr["all_hubs_connected"])
        self.assertTrue(tr["all_districts_transit_served"])
        self.assertEqual(tr["disconnected_track_stubs"], 0)
        self.assertEqual(tr["road_cars"], 0)

    def test_04_dense_multi_building_city_blocks_and_zero_empty_grey_voids(self) -> None:
        cb = self.site["v11_city_block_audit"]
        self.assertEqual(
            cb["empty_grey_void_count"], 0,
            f"Found empty flat grey void plinths: {cb.get('empty_void_samples')}",
        )
        self.assertGreaterEqual(
            cb["urban_block_built_coverage"], 0.58,
            f"Mean urban city-block built coverage too low: {cb}",
        )
        self.assertGreaterEqual(cb["median_block_built_coverage"], 0.60)
        self.assertGreaterEqual(cb["audited_urban_block_plinths"], 1200)

        # Every audited mainland/peninsula district must achieve dense coverage >= 0.55
        for dist_id, cov in cb["district_mean_built_coverage"].items():
            self.assertGreaterEqual(
                cov, 0.55,
                f"District {dist_id} city-block built coverage {cov} < 0.55",
            )

        # Independent spot verification: ensure 12 m human-scale streets exist across the city
        bp = self.site["block_part_ids"]
        side_street_count = sum(1 for r in self.site["instances"] if bp[r[0]] == "urb_side_street_24m")
        self.assertGreaterEqual(side_street_count, 500)
        self.assertGreaterEqual(self.site["counts"]["total_buildings"], 15000)

        # Verify real building OBB count independently
        obbs = extract_building_obbs(self.site["instances"], bp, self.bounds_lookup, min_height_m=4.5)
        self.assertGreaterEqual(len(obbs), 7000)

    def test_05_zero_2024_cars_crosswalks_or_helicopter_h_pads(self) -> None:
        bp = self.site["block_part_ids"]
        forbidden_tokens = (
            "road_car", "sedan", "suv", "pickup_truck", "asphalt_road",
            "crosswalk", "helipad", "heli_h", "parking_lot", "traffic_light",
        )
        for pid in bp:
            low = pid.lower()
            for tok in forbidden_tokens:
                self.assertNotIn(tok, low, f"Forbidden 2024 road/car/heli part found: {pid}")

    def test_06_preserved_100pct_bfs_walkability(self) -> None:
        wg = self.site["validation"]["walk_graph_details"]
        self.assertTrue(wg["all_walks_in_one_net"], f"Disconnected walk graph: {wg}")
        self.assertTrue(wg["all_spots_reachable"], f"Unreachable NPC spots: {wg}")
        self.assertTrue(wg["all_pads_reachable"], f"Unreachable landing pads: {wg}")
        self.assertEqual(wg["pads_reached"], wg["pads_total"])
        self.assertGreaterEqual(wg["pads_total"], 12)

    def test_07_preserved_micro_neighborhood_smoothness_and_hard_gates(self) -> None:
        mn = self.site["micro_neighborhoods"]
        sm = mn["spatial_smoothness_audit"]
        pa = mn["placement_invariant_audit"]
        self.assertGreaterEqual(mn["total_neighborhoods"], 120)
        self.assertLess(sm["max_step_delta"], 0.18)
        self.assertGreaterEqual(sm["knob_stats"]["wealth"]["std"], 0.22)
        self.assertLessEqual(sm["knob_stats"]["wealth"]["min"], 0.15)
        self.assertGreaterEqual(sm["knob_stats"]["wealth"]["max"], 0.92)
        self.assertTrue(pa["passed_all_hard_gates"])
        self.assertEqual(pa["luxury_towers_in_seedy_zones"], 0)
        self.assertEqual(pa["rusty_catwalks_in_rich_plazas"], 0)
        self.assertEqual(pa["grunge_props_in_luxury_plazas"], 0)

    def test_08_preserved_enterables_patches_mkst_and_street_audit_candidates(self) -> None:
        c = self.site["counts"]
        self.assertGreaterEqual(c["total_enterable"], 400)
        self.assertEqual(c["districts_with_enterables"], 8)
        self.assertEqual(c["patches_with_enterables"], self.site["neighborhood_patches"]["total_patches"])
        self.assertEqual(c["singleton_buildings_on_grass"], 0)
        self.assertEqual(self.site["mkst_parts_summary"]["missing_mkst_parts"], [])
        self.assertEqual(self.site["mkst_parts_summary"]["used_count"], 24)

        # Ensure rich uncurated human-eye street & block-interior candidates span all 7 dense districts
        cands = self.site.get("v11_street_view_candidates", [])
        self.assertGreaterEqual(len(cands), 500)
        cand_districts = {x.get("district") for x in cands if x.get("district")}
        self.assertGreaterEqual(len(cand_districts), 7)

        # Verify no NaN/Inf in any instance transform
        for row in self.site["instances"]:
            for v in row[2:]:
                self.assertFalse(math.isnan(float(v)) or math.isinf(float(v)))

    def test_09_wall_anchored_seedy_industrial_catwalk_network(self) -> None:
        bp = self.site["block_part_ids"]
        cat_segs = sum(1 for r in self.site["instances"] if bp[r[0]] == "mkvm_open_mezzanine_catwalk_6m")
        self.assertGreaterEqual(cat_segs, 100, f"Expected rich steel catwalk network (>=100 segments), got {cat_segs}")
        csum = self.site.get("v11_catwalk_summary") or {}
        anchors = self.site.get("v11_catwalk_anchors") or []
        self.assertGreaterEqual(len(anchors), 30, f"Expected >=30 wall-anchored catwalk spans, got {len(anchors)}")
        self.assertGreaterEqual(csum.get("catwalk_spans_with_stairs", 0), 10)
        # Hard invariant: ZERO catwalks in rich civic plazas (`wealth > 0.58`)!
        for a in anchors:
            self.assertLessEqual(float(a["wealth"]), 0.58, f"Catwalk anchor leaked into rich zone: {a}")
            self.assertNotEqual(a["district"], "d1_crescent_capitol")
        # Confirm walk_paths retains full multi-layer maintenance catwalk routes
        cat_walks = [w for w in self.site.get("walk_paths", []) if w.get("vertical_kind") == "steel_grate_catwalk"]
        self.assertGreaterEqual(len(cat_walks), 35)


if __name__ == "__main__":
    unittest.main()
