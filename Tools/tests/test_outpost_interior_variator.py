#!/usr/bin/env python3
"""Unit Test Suite for Parametric Non-Copy-Paste Outpost Interior Variator (Track Q2).

`Tools/tests/test_outpost_interior_variator.py`

Verifies:
  1. All 4 Military Bases (`Fort Halcyon`, `Camp Valiant`, `Highguard Garrison`, `Fort Dust-7`),
     all 3 Refineries (`Tideforge`, `Cascade Alloy`, `Red-Slag`), Mines (`Deepvein Gorge`,
     `Crimson Maw`), and Cargo Ports (`Amberfield`, `Port Solace`) pass 100% of
     `outpost_interiors_composer.validate_outpost_interior_layout(...)` checks:
       - `0` module 3D AABB overlaps
       - `0` unplugged interior portals
       - `100.0%` 3D BFS walkability across EVERY room & EVERY node on EVERY floor!
       - `0.000 m` flush exterior doorways aligned with module exterior portals!
       - Canonical Track E1 / M4 `elevators[]` contract parity!
  2. Structural Non-Copy-Paste Diversity:
       - Distinct wing topology IDs across every military base (`L_WING_HANGAR_NORTH`,
         `U_COURT_TWIN_HANGAR`, `SPLIT_LEVEL_MEZZANINE`, `LINEAR_BUNKER_COMMAND`), every
         refinery, every mine, and every cargo port!
       - Pairwise Jaccard similarity strictly **`< 0.55`** (spatial, sector & combined) between
         ANY two military bases, ANY two refineries, ANY two mines, and ANY two cargo hubs!
  3. Arbitrary World-Space Placement & Rotation (37° / 135° / 270°) + Seeded Procedural Outpost
     Generation + Deterministic Reproducibility + Varied Lighting Moods & Prop Ensembles!

Usage:
    python3 -m unittest Tools/tests/test_outpost_interior_variator.py -v
"""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from Tools.sites import outpost_interior_variator as oiv  # noqa: E402
from Tools.sites import outpost_interiors_composer as oic  # noqa: E402


class TestOutpostInteriorVariator(unittest.TestCase):
    """End-to-end verification of non-copy-paste parametric outpost interiors."""

    audit_result: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.audit_result = oiv.audit_all_outpost_variants()

    def test_01_all_11_hero_outposts_pass_bfs_overlap_portal_and_flush_audits(self) -> None:
        self.assertTrue(self.audit_result["all_passed"])
        self.assertEqual(self.audit_result["site_count"], 11)
        for sid, lay in self.audit_result["layouts"].items():
            v = lay["validation"]
            self.assertTrue(v["passed"], f"{sid} failed validation: {v}")
            self.assertEqual(v["overlap_count"], 0, f"{sid} had module overlaps: {v['overlaps']}")
            self.assertEqual(v["unplugged_portal_count"], 0, f"{sid} had unplugged portals: {v['unplugged_portals']}")
            self.assertEqual(v["bfs_room_pct"], 100.0, f"{sid} BFS room pct < 100%: {v['unreachable_rooms']}")
            self.assertEqual(v["bfs_node_pct"], 100.0, f"{sid} BFS node pct < 100%")
            self.assertTrue(v["flush_doorways_ok"], f"{sid} flush doorways misaligned")
            self.assertEqual(v["max_flush_doorway_err_m"], 0.0, f"{sid} flush doorway err != 0")
            self.assertGreaterEqual(v["elevator_count"], 1, f"{sid} must include physicalized elevator")
            self.assertGreaterEqual(len(lay["interior_props"]), 10, f"{sid} should emit rich prop ensembles")

    def test_02_military_bases_have_four_distinct_wing_topologies_and_jaccard_under_055(self) -> None:
        mil_sites = ("fort_halcyon", "camp_valiant", "highguard_garrison", "fort_dust_7")
        topos = {self.audit_result["layouts"][s]["topology_id"] for s in mil_sites}
        self.assertEqual(
            topos,
            {"L_WING_HANGAR_NORTH", "U_COURT_TWIN_HANGAR", "SPLIT_LEVEL_MEZZANINE", "LINEAR_BUNKER_COMMAND"},
        )
        moods = {self.audit_result["layouts"][s]["lighting_mood"]["name"] for s in mil_sites}
        self.assertEqual(len(moods), 4, "Each military base must have a distinct lighting mood!")

        mil_pairs = self.audit_result["pairwise_jaccard"]["military_base"]
        self.assertEqual(len(mil_pairs), 6)  # C(4, 2) = 6 pairs
        for pair in mil_pairs:
            self.assertLess(pair["spatial_jaccard"], 0.55, f"Military spatial Jaccard too high: {pair}")
            self.assertLess(pair["room_sector_jaccard"], 0.55, f"Military sector Jaccard too high: {pair}")
            self.assertLess(pair["combined_jaccard"], 0.55, f"Military combined Jaccard too high: {pair}")

    def test_03_refineries_mines_and_cargo_ports_structural_uniqueness(self) -> None:
        for cat, expected_pairs in (("refinery", 3), ("mine", 1), ("cargo_port", 1)):
            pairs = self.audit_result["pairwise_jaccard"][cat]
            self.assertEqual(len(pairs), expected_pairs)
            for pair in pairs:
                self.assertLess(pair["spatial_jaccard"], 0.55, f"{cat} spatial Jaccard too high: {pair}")
                self.assertLess(pair["room_sector_jaccard"], 0.55, f"{cat} sector Jaccard too high: {pair}")
                self.assertLess(pair["combined_jaccard"], 0.55, f"{cat} combined Jaccard too high: {pair}")

        # Verify Tideforge, Cascade Alloy & Red-Slag all have distinct wing topologies
        ref_topos = {self.audit_result["layouts"][s]["topology_id"] for s in ("tideforge", "cascade_alloy", "red_slag")}
        self.assertEqual(len(ref_topos), 3)
        # Verify Amberfield & Port Solace have distinct topologies
        cargo_topos = {self.audit_result["layouts"][s]["topology_id"] for s in ("amberfield", "port_solace")}
        self.assertEqual(len(cargo_topos), 2)

    def test_04_canonical_elevator_contract_parity_on_all_variants(self) -> None:
        for sid, lay in self.audit_result["layouts"].items():
            for ev in lay["elevators"]:
                self.assertEqual(ev["domain"], "building", f"{sid} bad elevator domain")
                self.assertTrue(ev["cab_ue_static_mesh"].startswith("/Game/"))
                stops = ev["stops"]
                panels = ev["call_panels"]
                self.assertGreaterEqual(len(stops), 2)
                self.assertEqual(len(stops), len(ev["stops_z_m"]))
                self.assertEqual(len(stops), len(panels))
                self.assertGreaterEqual(len(ev["walk_links"]), len(stops) + len(stops) - 1)
                for st, cp in zip(stops, panels):
                    self.assertAlmostEqual(float(cp["pos"][2]) - 1.38, float(st["z_m"]), places=2)
                df0 = stops[0]["door_facing"]
                expected_yaw = math.degrees(math.atan2(df0[0], -df0[1])) % 360.0
                actual_yaw = float(ev["cab_yaw_deg"]) % 360.0
                ang_diff = abs(((actual_yaw - expected_yaw + 180.0) % 360.0) - 180.0)
                self.assertLess(ang_diff, 0.25, f"{sid} cab_yaw_deg mismatch")

    def test_05_arbitrary_world_rotation_and_seeded_procedural_sites(self) -> None:
        # Test rotated placement of named sites AND arbitrary brand-new procedural outpost sites!
        for site_id, cat, origin, yaw in (
            ("fort_halcyon", "military_base", (120.5, -85.0, 14.2), 37.0),
            ("camp_valiant", "military_base", (-310.0, 420.0, 22.0), 135.0),
            ("port_solace", "cargo_port", (540.0, -210.0, 6.0), 270.0),
            ("outpost_vanguard_9", "military_base", (0.0, 0.0, 0.0), 90.0),
            ("outpost_ironclad_4", "refinery", (-50.0, 75.0, 3.5), 180.0),
        ):
            lay = oiv.generate_varied_outpost_interior(site_id, category=cat, origin=origin, yaw_deg=yaw)
            v = lay["validation"]
            self.assertTrue(v["passed"], f"Rotated/seeded {site_id} (yaw={yaw}) failed: {v}")
            self.assertEqual(v["bfs_room_pct"], 100.0)
            self.assertEqual(v["overlap_count"], 0)
            self.assertEqual(v["unplugged_portal_count"], 0)
            self.assertTrue(v["flush_doorways_ok"])

        # Determinism check
        lay_a = oiv.generate_varied_outpost_interior("outpost_vanguard_9", category="military_base", seed=777)
        lay_b = oiv.generate_varied_outpost_interior("outpost_vanguard_9", category="military_base", seed=777)
        self.assertEqual(lay_a["topology_id"], lay_b["topology_id"])
        self.assertEqual(len(lay_a["modules"]), len(lay_b["modules"]))
        self.assertEqual(lay_a["interior_props"], lay_b["interior_props"])


if __name__ == "__main__":
    unittest.main()
