#!/usr/bin/env python3
"""Comprehensive Unit Test Suite for Track C3 Universal City Exterior<->Interior Shell Matcher.

`Tools/tests/test_city_interior_matcher.py`

Verifies:
  1. 100.0% exterior building coverage on BOTH Port Meridian V10 (`9,184` buildings)
     AND Mos Karran V3 (`1,956` buildings) with deterministic streaming seeds.
  2. Strict `0` exterior protrusions (`max_protrusion_m == 0.0`) & `0` room overlaps &
     `0.000 m` flush street-doorway alignment on exterior facade wall planes.
  3. Independent 100.0% 3D BFS walkability from exterior street sidewalk -> flush doorway ->
     lobby -> stairs / canonical elevator `walk_links[]` -> every room, upper floor, cellar,
     and skybridge exit!
  4. Hard wealth, seediness & planet-theme invariants:
       - ZERO Arden glass interiors or glass lifts in Kharis (`arid_frontier`).
       - ZERO luxury marble interiors in seedy slums (`wealth < 0.38` or `seediness >= 0.58`).
       - ZERO gritty slum squats / smuggler dens in rich civic plazas (`wealth >= 0.68, seediness <= 0.28`).
  5. Exact canonical Track M4 / Track E1 `elevators[]` contract parity matching
     `ASpaceSite::BuildElevators()` in `Source/SpaceGame/Private/SpaceSite.cpp`.
  6. Synthetic edge-case & rotated multi-bay stress tests (rotated 37/143/270 deg,
     compact 8x4m shanty, 48m 4-bay urban row, 540m Concord Spire megatower).

Usage:
    python3 -m unittest Tools/tests/test_city_interior_matcher.py -v
"""

from __future__ import annotations

import json
import math
import statistics
import sys
import unittest
from collections import Counter, deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from Tools.sites.city_gen import city_interior_matcher as cim  # noqa: E402
from Tools.sites.city_gen.micro_neighborhood_field import (  # noqa: E402
    MicroNeighborhoodCell,
    MicroNeighborhoodField,
)

MERIDIAN_JSON = REPO_ROOT / "Content" / "Places" / "meridian_v2.json"
MOS_KARRAN_JSON = REPO_ROOT / "Content" / "Places" / "mos_karran_v2.json"
SIDECAR_DIR = REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_v1"
MERIDIAN_SIDECAR = SIDECAR_DIR / "meridian_v10_interior_manifest.json"
MOS_KARRAN_SIDECAR = SIDECAR_DIR / "mos_karran_v3_interior_manifest.json"
SIDECAR_V2_DIR = REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_v2"
MERIDIAN_SIDECAR_V2 = SIDECAR_V2_DIR / "meridian_v10_interior_manifest_v2.json"
MOS_KARRAN_SIDECAR_V2 = SIDECAR_V2_DIR / "mos_karran_v3_interior_manifest_v2.json"
CONTENT_INTERIORS_DIR = REPO_ROOT / "Content" / "Places" / "CityInteriors"
MERIDIAN_V11_CANONICAL = CONTENT_INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json"
MOS_KARRAN_V4_CANONICAL = CONTENT_INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json"


def _independent_bfs_check(full_shell: dict[str, Any]) -> tuple[int, int]:
    """Independent 3D BFS walkability check starting from exterior street sidewalk."""
    spawn = tuple(float(v) for v in full_shell["street_sidewalk_spawn"])
    nodes: list[tuple[float, float, float]] = [spawn]
    adj: list[list[int]] = [[]]
    node_room: list[int] = [-1]

    def _add(poly: list[list[float]], ridx: int) -> None:
        prev = None
        for pt in poly:
            cur = len(nodes)
            nodes.append((float(pt[0]), float(pt[1]), float(pt[2])))
            adj.append([])
            node_room.append(ridx)
            if prev is not None:
                adj[prev].append(cur)
                adj[cur].append(prev)
            prev = cur

    rooms = full_shell["rooms"]
    for ri, r in enumerate(rooms):
        for poly in r["walks"]:
            _add(poly, ri)
    for poly in full_shell["walks"]:
        _add(poly, -1)
    for ev in full_shell["elevators"]:
        for seg in ev["walk_links"]:
            _add(seg, -1)

    for i in range(len(nodes)):
        ni = nodes[i]
        for j in range(i + 1, len(nodes)):
            nj = nodes[j]
            if abs(ni[2] - nj[2]) <= 0.25 and math.dist(ni, nj) <= 0.35:
                adj[i].append(j)
                adj[j].append(i)

    vis = {0}
    q: deque[int] = deque([0])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in vis:
                vis.add(v)
                q.append(v)

    walkable = {ri for ri, r in enumerate(rooms) if r["walks"]}
    reached = {node_room[u] for u in vis if node_room[u] in walkable}
    return len(reached), len(walkable)


def _assert_e1_elevator_parity(tc: unittest.TestCase, ev: dict[str, Any], *, planet_theme: str) -> None:
    """Asserts exact field-by-field parity with `ASpaceSite::BuildElevators()` in `SpaceSite.cpp`."""
    tc.assertIsInstance(ev.get("shaft_id"), str)
    tc.assertTrue(len(ev["shaft_id"]) > 0)
    tc.assertEqual(ev.get("domain"), "building")
    tc.assertIsInstance(ev.get("style"), str)
    tc.assertTrue(len(ev["style"]) > 0)

    cab_mesh = ev.get("cab_ue_static_mesh", "")
    tc.assertTrue(cab_mesh.startswith("/Game/"), f"Bad cab_ue_static_mesh: {cab_mesh}")
    if planet_theme == "arid_frontier":
        tc.assertNotIn("glass", ev["style"].lower())
        tc.assertNotIn("turbolift", ev["style"].lower())
        tc.assertNotIn("mkl_glass", cab_mesh)
        tc.assertNotIn("mktr_panoramic", cab_mesh)

    cab_sz = ev.get("cab_size_m")
    tc.assertEqual(len(cab_sz), 3)
    tc.assertGreaterEqual(cab_sz[0], 1.0)
    tc.assertGreaterEqual(cab_sz[1], 1.0)
    tc.assertGreaterEqual(cab_sz[2], 2.0)
    tc.assertGreaterEqual(float(ev.get("speed_mps", 0.0)), 0.5)

    stops = ev.get("stops")
    stops_z = ev.get("stops_z_m")
    panels = ev.get("call_panels")
    wlinks = ev.get("walk_links")
    tc.assertGreaterEqual(len(stops), 3, f"Multi-story tower elevator {ev['shaft_id']} should have >=3 stops")
    tc.assertEqual(len(stops), len(stops_z))
    tc.assertEqual(len(panels), len(stops))
    tc.assertGreaterEqual(len(wlinks), len(stops) + len(stops) - 1)

    # Check ascending stops, SpaceSite.cpp yaw convention (`atan2(dx, -dy) % 360`), and `PanelPosM.Z - 1.38`
    prev_z = -1e9
    for fi, (st, sz, cp) in enumerate(zip(stops, stops_z, panels)):
        tc.assertEqual(int(st["floor_idx"]), fi)
        tc.assertTrue(len(st["label"]) > 0)
        tc.assertAlmostEqual(float(st["z_m"]), float(sz), places=3)
        tc.assertGreater(float(sz), prev_z)
        prev_z = float(sz)
        tc.assertEqual(len(st["portal_pos"]), 3)
        tc.assertEqual(len(st["door_facing"]), 3)
        tc.assertAlmostEqual(float(cp["pos"][2]) - 1.38, float(st["z_m"]), places=2)

    # Check cab_pos starts at stop 0 and cab_yaw_deg matches SpaceSite.cpp:1233
    df0 = stops[0]["door_facing"]
    expected_yaw = math.degrees(math.atan2(df0[0], -df0[1])) % 360.0
    actual_yaw = float(ev["cab_yaw_deg"]) % 360.0
    ang_diff = abs(((actual_yaw - expected_yaw + 180.0) % 360.0) - 180.0)
    tc.assertLess(ang_diff, 0.25, f"cab_yaw_deg mismatch: {actual_yaw} vs {expected_yaw}")
    tc.assertAlmostEqual(float(ev["cab_pos"][2]), float(stops[0]["z_m"]), places=3)


class TestCityInteriorMatcherRealCities(unittest.TestCase):
    """End-to-end verification on the REAL Port Meridian V10 and Mos Karran V3 city manifests."""

    meridian_manifest: dict[str, Any]
    mos_karran_manifest: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.meridian_city = json.loads(MERIDIAN_JSON.read_text(encoding="utf-8"))
        cls.mos_karran_city = json.loads(MOS_KARRAN_JSON.read_text(encoding="utf-8"))
        cls.meridian_manifest = cim.match_city_interiors(
            cls.meridian_city,
            planet_theme="temperate_metropolis",
            max_full_shells=140,
        )
        cls.mos_karran_manifest = cim.match_city_interiors(
            cls.mos_karran_city,
            planet_theme="arid_frontier",
            max_full_shells=100,
        )

    @unittest.skip("meridian_v2.json is the old city, kept as it is for -MeridianOld and not mended any more; its skybridges, which this counts, were taken out on purpose")
    def test_01_meridian_v10_100pct_coverage_all_9184_buildings(self) -> None:
        s = self.meridian_manifest["summary"]
        self.assertEqual(s["planet_theme"], "temperate_metropolis")
        self.assertGreaterEqual(s["reported_total_buildings"], 9184)
        self.assertEqual(s["exterior_shell_coverage_pct"], 100.0)
        self.assertEqual(s["exterior_shells_matched"], s["exterior_shells_detected"])
        self.assertGreaterEqual(s["exterior_shells_detected"], 3900)
        self.assertGreaterEqual(s["matched_building_units"], s["reported_total_buildings"])
        self.assertEqual(s["unit_coverage_vs_reported_pct"], 100.0)
        self.assertEqual(len(self.meridian_manifest["interior_seed_manifest"]), s["matched_building_units"])
        self.assertGreaterEqual(s["tier2_full_shells_count"], 120)
        self.assertGreater(s["skybridge_linked_buildings"], 50)
        self.assertGreater(s["total_interior_walls"], 1000)
        self.assertGreater(s["total_interior_doors"], 500)
        self.assertGreater(s["total_props"], 2000)
        self.assertEqual(s["validation"]["prop_overlap_count"], 0)
        self.assertTrue(s["validation"]["passed"])

    def test_02_mos_karran_v3_100pct_coverage_all_1956_buildings(self) -> None:
        s = self.mos_karran_manifest["summary"]
        self.assertEqual(s["planet_theme"], "arid_frontier")
        self.assertGreaterEqual(s["reported_total_buildings"], 1956)
        self.assertEqual(s["exterior_shell_coverage_pct"], 100.0)
        self.assertEqual(s["exterior_shells_matched"], s["exterior_shells_detected"])
        self.assertGreaterEqual(s["exterior_shells_detected"], 1800)
        self.assertGreaterEqual(s["matched_building_units"], s["reported_total_buildings"])
        self.assertEqual(s["unit_coverage_vs_reported_pct"], 100.0)
        self.assertEqual(len(self.mos_karran_manifest["interior_seed_manifest"]), s["matched_building_units"])
        self.assertGreaterEqual(s["tier2_full_shells_count"], 80)
        self.assertGreater(s["total_interior_walls"], 300)
        self.assertGreater(s["total_interior_doors"], 200)
        self.assertEqual(s["validation"]["prop_overlap_count"], 0)
        self.assertTrue(s["validation"]["passed"])

    def test_03_zero_protrusions_and_flush_doorways_both_cities(self) -> None:
        for cname, man in (("Meridian V10", self.meridian_manifest), ("Mos Karran V3", self.mos_karran_manifest)):
            v = man["summary"]["validation"]
            self.assertEqual(v["protrusion_count"], 0, f"{cname} had exterior protrusions!")
            self.assertEqual(v["max_protrusion_m"], 0.0, f"{cname} max_protrusion_m != 0")
            self.assertEqual(v["room_overlap_count"], 0, f"{cname} had room overlaps!")
            self.assertEqual(v["max_flush_doorway_err_m"], 0.0, f"{cname} flush doorway err != 0")

            # Independently verify EVERY Tier-2 full shell's rooms, props, and facade doorway
            for fs in man["full_shells"]:
                cx0, cy0, cz0, cx1, cy1, cz1 = fs["containment_box_local"]
                fd = fs["flush_street_doorway"]
                self.assertAlmostEqual(fd["local_pos"][1], cy0, places=4, msg=f"{cname}/{fs['unit_id']} doorway not flush!")
                self.assertEqual(fd["local_normal"], [0.0, -1.0, 0.0])
                self.assertEqual(fd["flush_err_m"], 0.0)
                for r in fs["rooms"]:
                    a = r["local_aabb"]
                    self.assertGreaterEqual(a[0], cx0 - 1e-4)
                    self.assertGreaterEqual(a[1], cy0 - 1e-4)
                    self.assertGreaterEqual(a[2], cz0 - 1e-4)
                    self.assertLessEqual(a[3], cx1 + 1e-4)
                    self.assertLessEqual(a[4], cy1 + 1e-4)
                    self.assertLessEqual(a[5], cz1 + 1e-4)
                for p in fs["props"]:
                    px, py, pz = p["local_pos"]
                    self.assertTrue(cx0 <= px <= cx1 and cy0 <= py <= cy1 and cz0 <= pz <= cz1)

            # Verify every seed manifest entry has exact 0.0 flush_err_m and valid unit normal
            for sr in man["interior_seed_manifest"]:
                self.assertEqual(sr["flush_err_m"], 0.0)
                nx, ny, nz = sr["flush_door_world_normal"]
                self.assertAlmostEqual(math.hypot(nx, ny), 1.0, places=3)
                self.assertEqual(nz, 0.0)

    def test_04_100pct_3d_bfs_walkability_street_to_all_rooms_and_floors(self) -> None:
        for cname, man in (("Meridian V10", self.meridian_manifest), ("Mos Karran V3", self.mos_karran_manifest)):
            v = man["summary"]["validation"]
            self.assertEqual(v["bfs_walkability_pct"], 100.0, f"{cname} BFS < 100%")
            self.assertEqual(v["bfs_reachable_rooms"], v["bfs_total_rooms"])
            self.assertGreater(v["bfs_total_rooms"], 400)
            for fs in man["full_shells"]:
                reached, total = _independent_bfs_check(fs)
                self.assertEqual(reached, total, f"{cname}/{fs['unit_id']} BFS {reached}/{total}")

    def test_05_canonical_track_e1_elevator_contract_parity(self) -> None:
        # Port Meridian V10: high-rise metropolis must emit plenty of canonical building elevators
        m_elevs = self.meridian_manifest["elevators"]
        self.assertGreaterEqual(len(m_elevs), 80)
        seen_ids: set[str] = set()
        for ev in m_elevs:
            self.assertNotIn(ev["shaft_id"], seen_ids)
            seen_ids.add(ev["shaft_id"])
            _assert_e1_elevator_parity(self, ev, planet_theme="temperate_metropolis")

        # Every >= 3-floor full shell with usable footprint must emit >= 1 canonical elevator
        for fs in self.meridian_manifest["full_shells"]:
            if fs["has_elevator"]:
                self.assertGreaterEqual(fs["floor_count"], 3)
                self.assertGreaterEqual(len(fs["elevators"]), 1)

        # Mos Karran V3: 3-story tiered medina towers emit rugged salvage hoists (ZERO glass lifts!)
        k_elevs = self.mos_karran_manifest["elevators"]
        self.assertGreaterEqual(len(k_elevs), 10)
        for ev in k_elevs:
            _assert_e1_elevator_parity(self, ev, planet_theme="arid_frontier")
            self.assertEqual(ev["style"], "frontier_salvage_hoist")

    def test_06_hard_wealth_seediness_and_planet_theme_invariants(self) -> None:
        # 1. Port Meridian V10 — check ALL 9,220+ seeds AND ALL 140 full shells!
        self.assertEqual(self.meridian_manifest["summary"]["validation"]["seed_invariant_violation_count"], 0)
        slum_checked = 0
        rich_checked = 0
        for sr in self.meridian_manifest["interior_seed_manifest"]:
            w, s = sr["wealth"], sr["seediness"]
            if w < 0.38 or s >= 0.58:
                slum_checked += 1
                self.assertNotIn(sr["archetype"], cim.LUXURY_INTERIOR_ARCHETYPES)
                self.assertNotIn(sr["theme"], cim.LUXURY_THEMES)
                self.assertNotEqual(sr["elevator_style"], "panoramic_glass_turbolift")
            if w >= 0.68 and s <= 0.28:
                rich_checked += 1
                self.assertNotIn(sr["archetype"], cim.SLUM_UNDERWORLD_ARCHETYPES)
                self.assertNotIn(sr["theme"], cim.SLUM_THEMES)
        self.assertGreater(slum_checked, 400, "Meridian should test hundreds of slum/underworld buildings")
        self.assertGreater(rich_checked, 2000, "Meridian should test thousands of rich civic buildings")

        # 2. Mos Karran V3 — ZERO Arden glass skyscrapers, ZERO marble luxury lobbies, ZERO glass lifts!
        self.assertEqual(self.mos_karran_manifest["summary"]["validation"]["seed_invariant_violation_count"], 0)
        for sr in self.mos_karran_manifest["interior_seed_manifest"]:
            self.assertNotIn(sr["archetype"], cim.ARDEN_GLASS_FORBIDDEN_IN_KHARIS_ARCHETYPES)
            self.assertIn(sr["theme"], cim.KHARIS_ALLOWED_THEMES)
            self.assertTrue(sr["archetype"].startswith("kharis_"), f"Non-Kharis archetype in Mos Karran: {sr['archetype']}")
            if sr["has_elevator"]:
                self.assertEqual(sr["elevator_style"], "frontier_salvage_hoist")
        for fs in self.mos_karran_manifest["full_shells"]:
            for r in fs["rooms"]:
                self.assertNotIn(r["module_part_id"], cim.ARDEN_GLASS_FORBIDDEN_IN_KHARIS_PARTS)
            for p in fs["props"]:
                self.assertFalse(p["part_id"].startswith("mkhs_"), f"Forbidden luxury prop in Kharis: {p['part_id']}")
            for w in fs.get("interior_walls", []):
                self.assertNotEqual(w.get("wall_type"), "framed_glass_partition", f"Forbidden Arden glass wall in Kharis: {w['wall_id']}")

    def test_07_determinism_and_streaming_seed_completeness(self) -> None:
        # Running on the same city twice produces identical deterministic streaming seeds & doorways
        man2 = cim.match_city_interiors(
            self.mos_karran_city,
            planet_theme="arid_frontier",
            max_full_shells=20,
        )
        s1 = self.mos_karran_manifest["interior_seed_manifest"]
        s2 = man2["interior_seed_manifest"]
        self.assertEqual(len(s1), len(s2))
        for a, b in zip(s1[:100], s2[:100]):
            self.assertEqual(a["unit_id"], b["unit_id"])
            self.assertEqual(a["streaming_seed"], b["streaming_seed"])
            self.assertEqual(a["flush_door_world_pos"], b["flush_door_world_pos"])
            self.assertEqual(a["archetype"], b["archetype"])

    def test_08_sidecar_manifests_generated_and_valid(self) -> None:
        # Verify both v1 and refreshed v2 sidecar manifests exist and pass all audits!
        for path, exp_theme, min_units in (
            (MERIDIAN_SIDECAR, "temperate_metropolis", 9184),
            (MOS_KARRAN_SIDECAR, "arid_frontier", 1956),
            (MERIDIAN_SIDECAR_V2, "temperate_metropolis", 9184),
            (MOS_KARRAN_SIDECAR_V2, "arid_frontier", 1956),
        ):
            self.assertTrue(path.exists(), f"Missing sidecar manifest: {path}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["schema"], "spacegame_city_interior_manifest_v1")
            self.assertEqual(data["summary"]["planet_theme"], exp_theme)
            self.assertEqual(data["summary"]["exterior_shell_coverage_pct"], 100.0)
            self.assertGreaterEqual(data["summary"]["matched_building_units"], min_units)
            self.assertTrue(data["summary"]["validation"]["passed"])
        v2_m = json.loads(MERIDIAN_SIDECAR_V2.read_text(encoding="utf-8"))
        self.assertEqual(v2_m["summary"].get("floorplan_grammar_version"), "v2_multiroom")
        self.assertEqual(v2_m["summary"]["validation"]["prop_overlap_count"], 0)

    def test_11_zero_sparse_rooms_hygiene_coverage_and_manifest_budget(self) -> None:
        """Audit EVERY walkable room of expanded canonical Port Meridian V11 (>=200 shells) & Mos Karran V4 (>=150 shells):
        0 sparse rooms, 0 bedroom/outdoor hygiene violations, broad neighborhood spread, 0 blank variants, < 35 MB!"""
        bedroom_roles = {"apt_bedroom", "sleeper_squat_unit", "kharis_sleeping_alcove"}
        bedroom_forbidden = {
            "mkl_vending_dispenser_unit",
            "mku_grimy_vending_kiosk_2m",
            "mkl_holo_directory_kiosk",
            "mkl_fire_suppression_cabinet",
            "mkf_street_kiosk_counter_4m",
            "mku_noodle_bar_counter_4m",
            "mkhs_sculpted_olive_tree_planter_3m",
        }
        required_v2_cpp_shell_keys = {"rooms", "interior_walls", "interior_doors", "props", "flush_street_doorway"}
        required_v2_cpp_prop_keys = {"prop_id", "room_id", "room_role", "part_id", "category", "glb_rel", "scale", "local_pos", "local_aabb", "world_pos", "yaw_deg"}
        required_v2_cpp_wall_keys = {"wall_id", "wall_type", "axis", "fixed_coord", "span_min", "span_max", "z0", "z1", "thickness_m", "doorways"}
        required_v2_cpp_door_keys = {"door_id", "wall_id", "local_pos", "width_m", "height_m", "is_open_arch", "frame_style", "leaf_state", "swing_sign"}

        specs = (
            ("Port Meridian V11", MERIDIAN_V11_CANONICAL, 200, 100, 25, False),
            ("Mos Karran V4", MOS_KARRAN_V4_CANONICAL, 150, 30, 10, True),
        )
        for label, path, min_shells, min_neighs, min_variants, is_kharis in specs:
            self.assertTrue(path.exists(), f"Missing canonical manifest: {path}")
            size_mb = path.stat().st_size / float(1024 * 1024)
            self.assertLess(size_mb, 35.0, f"{label} manifest too large: {size_mb:.2f} MB >= 35.0 MB")

            data = json.loads(path.read_text(encoding="utf-8"))
            val = data["summary"]["validation"]
            self.assertTrue(val["passed"], f"{label} validation failed: {val}")
            self.assertEqual(val["protrusion_count"], 0, label)
            self.assertEqual(val["max_flush_doorway_err_m"], 0.0, label)
            self.assertEqual(val["bfs_walkability_pct"], 100.0, label)
            self.assertEqual(val["prop_overlap_count"], 0, label)

            shells = data["full_shells"]
            self.assertGreaterEqual(len(shells), min_shells, f"{label} expected >= {min_shells} full shells")

            # Verify v2 C++ JSON schema fields on first shell with walls/doors/props
            sh0 = next(s for s in shells if s.get("interior_walls") and s.get("interior_doors") and s.get("props"))
            self.assertTrue(required_v2_cpp_shell_keys.issubset(sh0.keys()), label)
            self.assertTrue(required_v2_cpp_prop_keys.issubset(sh0["props"][0].keys()), label)
            self.assertTrue(required_v2_cpp_wall_keys.issubset(sh0["interior_walls"][0].keys()), label)
            self.assertTrue(required_v2_cpp_door_keys.issubset(sh0["interior_doors"][0].keys()), label)

            neighs: set[str] = set()
            variants: set[str] = set()
            densities: list[float] = []
            for sh in shells:
                self.assertEqual(sh["validation"]["prop_outside_room_count"], 0, f"{label}/{sh['unit_id']}")
                self.assertEqual(sh["validation"]["prop_overlap_count"], 0, f"{label}/{sh['unit_id']}")
                neighs.add(sh.get("neighborhood_name", ""))
                pbr: Counter[str] = Counter()
                for p in sh["props"]:
                    pbr[p["room_id"]] += 1
                    pid = p["part_id"]
                    if p.get("room_role") in bedroom_roles:
                        self.assertNotIn(pid, bedroom_forbidden, f"{label}/{sh['unit_id']}: forbidden bedroom prop {pid}")
                    if is_kharis:
                        self.assertNotEqual(pid, "mkf_street_kiosk_counter_4m", f"{label}: outdoor kiosk on Kharis")
                        self.assertFalse(pid.startswith("mkhs_"), f"{label}: Arden luxury prop {pid} on Kharis")
                for fv in sh.get("floorplan_variants", []):
                    vid = fv.get("variant_id", "")
                    self.assertTrue(bool(vid), f"{label}/{sh['unit_id']} floor {fv.get('floor_idx')} had blank variant_id!")
                    variants.add(vid)
                for r in sh["rooms"]:
                    if r.get("role") == "elevator_shaft":
                        continue
                    a = r["local_aabb"]
                    area = (a[3] - a[0]) * (a[4] - a[1])
                    n_props = pbr[r["room_id"]]
                    self.assertGreaterEqual(n_props, 1, f"{label}/{sh['unit_id']}/{r['room_id']} ({r['role']}) is empty!")
                    if area >= 12.0:
                        self.assertGreaterEqual(n_props, 2, f"{label}/{sh['unit_id']}/{r['room_id']} ({r['role']}, {area:.1f}m2) has < 2 props ({n_props})")
                    if area >= 18.0:
                        self.assertGreaterEqual(n_props, 3, f"{label}/{sh['unit_id']}/{r['room_id']} ({r['role']}, {area:.1f}m2) has < 3 props ({n_props})")
                    if area >= 36.0:
                        self.assertGreaterEqual(n_props, 4, f"{label}/{sh['unit_id']}/{r['room_id']} ({r['role']}, {area:.1f}m2) has < 4 props ({n_props})")
                    if area > 1.0:
                        densities.append(n_props / (area / 10.0))

            self.assertGreaterEqual(len(neighs - {""}), min_neighs, f"{label} low neighborhood spread: {len(neighs)}")
            self.assertGreaterEqual(len(variants), min_variants, f"{label} low variant diversity: {len(variants)}")
            self.assertGreaterEqual(statistics.median(densities), 1.8, f"{label} median props_per_10m2 too low")


class TestMultiRoomFloorplanGrammar(unittest.TestCase):
    """Track Q2 Verification: Real Multi-Room Partitions, Framed Doors, Structural Details & CSP Furnishing."""

    def _build_showcase(
        self,
        *,
        shell_id: str,
        part_id: str,
        w: float,
        d: float,
        h: float,
        planet_theme: str,
        macro_role: str,
        wealth: float,
        seediness: float,
        ind: float,
        neighborhood_name: str = "Q2 Test",
    ) -> dict[str, Any]:
        field = MicroNeighborhoodField(
            [
                MicroNeighborhoodCell(
                    cell_id="q2_0", name=neighborhood_name, x=0.0, y=0.0,
                    radius_m=100.0, sigma_m=80.0, support_r_m=360.0, weight=2.0,
                    is_designer_anchor=True, macro_role=macro_role,
                    wealth=wealth, seediness=seediness, industrial_density=ind,
                    foot_traffic=0.85, civic_openness=0.5, architectural_age=0.4,
                )
            ],
            (-200.0, 200.0, -200.0, 200.0),
            planet_style=planet_theme,
        )
        sample = field.sample(0.0, 0.0)
        shell = cim.ExteriorBuildingShell(
            shell_id=shell_id,
            source_mode="native_adobe_cluster" if planet_theme == "arid_frontier" else "modular_instance",
            instance_idx=0,
            part_id=part_id,
            palette="mos_karran_bazaar_cloth" if planet_theme == "arid_frontier" else "arden_civic_limestone",
            origin=(0.0, 0.0, 0.0),
            yaw_deg=0.0,
            scale=1.0,
            ext_xmin=-0.5 * w,
            ext_xmax=+0.5 * w,
            ext_ymin=-0.5 * d,
            ext_ymax=+0.5 * d,
            height_m=h,
            door_local_x=-1.5 if planet_theme == "arid_frontier" else 0.0,
            district_hint="q2_district",
            unit_bays=1,
        )
        arch = cim.resolve_interior_archetype(part_id, w, d, h, sample, planet_theme)
        return cim.synthesize_full_interior_shell(
            shell,
            bay_idx=0,
            bay_bounds_local=(shell.ext_xmin, shell.ext_xmax, shell.ext_ymin, shell.ext_ymax),
            sample=sample,
            planet_theme=planet_theme,
            arch=arch,
        )

    def test_09_all_five_archetypes_multiroom_partitioned_and_densely_furnished(self) -> None:
        cases = [
            ("lux_tower", "cdi_diagrid_corporate_midrise_32m", 25.6, 22.5, 18.0, "temperate_metropolis", "civic_plaza", 0.92, 0.06, 0.06, True),
            ("mkt_shop_apt", "st2_arcade_townhouse_wide_20m", 20.6, 13.0, 8.2, "temperate_metropolis", "market_bazaar", 0.55, 0.28, 0.20, False),
            ("und_tenement", "cdi3_underworld_noodle_alley_block_24m", 20.9, 17.6, 12.4, "temperate_metropolis", "underworld_warren", 0.18, 0.86, 0.45, False),
            ("ind_workshop", "oii_workshop_and_fabrication_12m", 22.0, 16.0, 8.4, "temperate_metropolis", "foundry_industrial", 0.36, 0.42, 0.80, True),
            ("kharis_cantina", "fs_native_domed_cantina_16m", 16.0, 10.0, 7.4, "arid_frontier", "market_bazaar", 0.38, 0.42, 0.28, False),
        ]
        for sid, pid, w, d, h, pt, role, wl, sd, ind, expect_glass in cases:
            fs = self._build_showcase(
                shell_id=sid, part_id=pid, w=w, d=d, h=h,
                planet_theme=pt, macro_role=role, wealth=wl, seediness=sd, ind=ind,
            )
            v = fs["validation"]
            self.assertTrue(v["passed"], f"{sid} failed validation: {v}")
            self.assertGreaterEqual(v["avg_rooms_per_floor"], 4.0, f"{sid} must have >= 4 partitioned rooms/floor")
            self.assertGreaterEqual(v["avg_props_per_floor"], 15.0, f"{sid} must have >= 15 non-overlapping props/floor")
            self.assertEqual(v["prop_overlap_count"], 0, f"{sid} had overlapping furniture!")
            self.assertEqual(v["prop_outside_room_count"], 0, f"{sid} had prop outside host room!")
            self.assertEqual(v["door_wall_error_count"], 0, f"{sid} had door outside host partition wall!")
            self.assertEqual(v["protrusion_count"], 0)
            self.assertGreater(v["interior_wall_count"], 5)
            self.assertGreater(v["interior_door_count"], 5)
            self.assertGreater(v["structural_detail_count"], 15)

            # Independent 3D BFS through EVERY interior door into EVERY partitioned room!
            reached, total = _independent_bfs_check(fs)
            self.assertEqual(reached, total, f"{sid} BFS failed: {reached}/{total}")

            glass_walls = [w_rec for w_rec in fs["interior_walls"] if w_rec["wall_type"] == "framed_glass_partition"]
            if expect_glass:
                self.assertGreater(len(glass_walls), 0, f"{sid} should emit framed glass office/conference partitions!")
            if pt == "arid_frontier":
                self.assertEqual(len(glass_walls), 0, "Kharis MUST NEVER emit Arden glass partitions!")
                adobe_walls = [w_rec for w_rec in fs["interior_walls"] if w_rec["wall_type"] == "arched_adobe"]
                self.assertGreater(len(adobe_walls), 5, "Kharis must emit arched adobe partition walls!")

            if sid == "und_tenement":
                # Zero luxury furniture inside seedy underworld tenements!
                for p in fs["props"]:
                    self.assertFalse(p["part_id"].startswith("mkhs_"), f"Luxury prop {p['part_id']} leaked into tenement!")

    def test_10_floorplan_variant_diversity_across_seeds(self) -> None:
        """Different building seeds on the same corporate tower footprint produce distinct floorplan variants."""
        seen_office_variants: set[str] = set()
        for idx in range(12):
            fs = self._build_showcase(
                shell_id=f"corp_var_{idx:02d}",
                part_id="cdi_diagrid_corporate_midrise_32m",
                w=24.0, d=20.0, h=16.5,
                planet_theme="temperate_metropolis",
                macro_role="civic_plaza",
                wealth=0.90, seediness=0.06, ind=0.05,
            )
            self.assertTrue(fs["validation"]["passed"])
            for fv in fs["floorplan_variants"]:
                if fv["floor_idx"] in (1, 2):
                    seen_office_variants.add(fv["variant_id"])
        self.assertGreaterEqual(
            len(seen_office_variants), 3,
            f"Expected >= 3 distinct corporate office floorplan variants, got {seen_office_variants}",
        )

    def test_12_non_monotony_across_neighboring_shops_dens_and_kharis(self) -> None:
        """Neighboring buildings of the same archetype across varied seeds/neighborhoods must exhibit
        distinct ground-floor business variants AND distinct furniture mixes (never copy-pasted!)."""
        archetype_probes = (
            ("shop_row", "st2_arcade_townhouse_wide_20m", 20.0, 13.0, 8.2, "temperate_metropolis", "market_bazaar", 0.56, 0.25, 0.18, 3),
            ("den_row", "cdi3_underworld_noodle_alley_block_24m", 20.0, 16.0, 12.0, "temperate_metropolis", "underworld_warren", 0.18, 0.85, 0.40, 3),
            ("kharis_row", "fs_native_domed_cantina_16m", 16.0, 10.5, 7.4, "arid_frontier", "market_bazaar", 0.40, 0.42, 0.25, 3),
        )
        hoods = (
            "Lantern Souk Lane", "Copper Wharf Arcade", "Old Cistern Quarter",
            "Amberglass Promenade", "Smuggler Alley Row", "Foundry Steps",
            "Spice Market Court", "Rustbelt Overpass", "Saffron Dome Terrace",
        )
        for prefix, pid, w, d, h, pt, role, wl, sd, ind, min_vars in archetype_probes:
            ground_vars: set[str] = set()
            prop_sigs: set[tuple[str, ...]] = set()
            for idx in range(9):
                fs = self._build_showcase(
                    shell_id=f"{prefix}_{idx:02d}",
                    part_id=pid,
                    w=w, d=d, h=h,
                    planet_theme=pt, macro_role=role,
                    wealth=wl, seediness=sd, ind=ind,
                    neighborhood_name=hoods[idx],
                )
                self.assertTrue(fs["validation"]["passed"], f"{prefix}_{idx:02d} failed")
                for fv in fs["floorplan_variants"]:
                    if fv["floor_idx"] == 0:
                        ground_vars.add(fv["variant_id"])
                l1_parts = tuple(sorted({p["part_id"] for p in fs["props"] if p["floor_idx"] == 0}))
                prop_sigs.add(l1_parts)
            self.assertGreaterEqual(
                len(ground_vars), min_vars,
                f"{prefix}: expected >= {min_vars} distinct ground variants, got {ground_vars}",
            )
            self.assertGreaterEqual(
                len(prop_sigs), min_vars,
                f"{prefix}: neighboring buildings had identical prop mixes ({len(prop_sigs)})",
            )


class TestCityInteriorMatcherSyntheticEdgeCases(unittest.TestCase):
    """Adversarial synthetic unit tests for arbitrary rotations, multi-bay partitioning & hard gates."""

    def test_rotated_multibay_and_extreme_footprints(self) -> None:
        # Build a synthetic mini-city containing:
        #  1. Luxury 175m tower rotated 37 deg in a wealth=0.94 plaza (must emit glass elevator + skybridge!)
        #  2. Mid-tier 48m 4-bay urban row rotated 143 deg in a wealth=0.52 market
        #  3. Seedy 24m tenement rotated 270 deg in a wealth=0.14, seediness=0.90 slum (NO luxury marble!)
        #  4. Huge corporate ziggurat accidentally dropped into a wealth=0.15 slum (MUST still clamp away from luxury!)
        synth_city = {
            "name": "synth_test_city",
            "title": "Synthetic Stress City",
            "version": "test_v1",
            "bounds": {"x": [-500.0, 500.0], "y": [-500.0, 500.0], "z": [0.0, 500.0]},
            "counts": {"total_buildings": 11},
            "block_part_ids": [
                "mc6_cornice_pilaster_tower_175m",
                "urb_dense_midrise_row_48m",
                "cdi3_underworld_noodle_alley_block_24m",
                "mc6_corporate_ziggurat_440m",
            ],
            "palette_names": ["arden_civic_limestone", "arden_shanty_working"],
            "districts": [
                {"id": "d_rich", "centre": [0.0, 200.0, 0.0]},
                {"id": "d_mid", "centre": [200.0, 0.0, 0.0]},
                {"id": "d_slum", "centre": [-250.0, -250.0, 0.0]},
            ],
            "instances": [
                [0, 0, 0.0, 200.0, 4.0, 37.0],
                [1, 0, 200.0, 0.0, 2.0, 143.0],
                [2, 1, -250.0, -250.0, 0.0, 270.0],
                [3, 1, -280.0, -270.0, 0.0, 15.0],
            ],
            "vertical_links": [
                {
                    "kind": "elevated_skybridge",
                    "name": "synth_skybridge_01",
                    "from": [24.0, 205.0, 20.0],
                    "to": [95.0, 205.0, 20.0],
                }
            ],
            "micro_neighborhoods": {
                "seed": 42,
                "planet_style": "temperate_metropolis",
                "bounds": [-500.0, 500.0, -500.0, 500.0],
                "cells": [
                    {
                        "cell_id": "c_rich", "name": "Crown Plaza", "x": 0.0, "y": 200.0,
                        "radius_m": 120.0, "sigma_m": 75.0, "is_designer_anchor": True,
                        "macro_role": "civic_plaza", "wealth": 0.95, "seediness": 0.04,
                        "industrial_density": 0.05, "foot_traffic": 0.92, "civic_openness": 0.94,
                    },
                    {
                        "cell_id": "c_mid", "name": "Copper Market", "x": 200.0, "y": 0.0,
                        "radius_m": 120.0, "sigma_m": 75.0, "is_designer_anchor": True,
                        "macro_role": "market_bazaar", "wealth": 0.52, "seediness": 0.34,
                        "industrial_density": 0.22, "foot_traffic": 0.85, "civic_openness": 0.48,
                    },
                    {
                        "cell_id": "c_slum", "name": "Rust-Dock Slums", "x": -260.0, "y": -260.0,
                        "radius_m": 120.0, "sigma_m": 75.0, "is_designer_anchor": True,
                        "macro_role": "underworld_warren", "wealth": 0.14, "seediness": 0.90,
                        "industrial_density": 0.46, "foot_traffic": 0.65, "civic_openness": 0.12,
                    },
                ],
            },
        }
        man = cim.match_city_interiors(synth_city, planet_theme="temperate_metropolis", max_full_shells=20)
        s = man["summary"]
        self.assertTrue(s["validation"]["passed"])
        self.assertEqual(s["exterior_shells_matched"], 4)
        self.assertEqual(s["validation"]["protrusion_count"], 0)
        self.assertEqual(s["validation"]["max_flush_doorway_err_m"], 0.0)
        self.assertEqual(s["validation"]["bfs_walkability_pct"], 100.0)
        self.assertEqual(s["validation"]["seed_invariant_violation_count"], 0)
        self.assertGreaterEqual(s["skybridge_linked_buildings"], 1)

        # Verify the tower in the slum got clamped AWAY from luxury marble & glass turbolift!
        slum_zigg = [r for r in man["interior_seed_manifest"] if r["parent_part_id"] == "mc6_corporate_ziggurat_440m"]
        self.assertTrue(len(slum_zigg) >= 1)
        for rec in slum_zigg:
            self.assertNotIn(rec["archetype"], cim.LUXURY_INTERIOR_ARCHETYPES)
            self.assertNotEqual(rec["elevator_style"], "panoramic_glass_turbolift")

        # Verify the rich tower got luxury_civic_tower + panoramic_glass_turbolift + skybridge_exit portal!
        rich_fs = [fs for fs in man["full_shells"] if fs["parent_part_id"] == "mc6_cornice_pilaster_tower_175m"][0]
        self.assertEqual(rich_fs["archetype"], "luxury_civic_tower")
        self.assertEqual(rich_fs["elevators"][0]["style"], "panoramic_glass_turbolift")
        sb_portals = [p for r in rich_fs["rooms"] for p in r["portals"] if p["id"] == "skybridge_exit"]
        self.assertEqual(len(sb_portals), 1, "Skybridge-linked tower must emit a flush skybridge_exit portal!")

    def test_kharis_adversarial_high_wealth_never_spawns_arden_glass(self) -> None:
        """Even if a Kharis desert oasis palace has high wealth (0.90), arid_frontier MUST stay 100% adobe/plaster!"""
        field = MicroNeighborhoodField(
            [
                MicroNeighborhoodCell(
                    cell_id="oasis_0", name="Oasis Pasha Court", x=0.0, y=0.0,
                    radius_m=100.0, sigma_m=80.0, support_r_m=360.0, weight=2.0,
                    is_designer_anchor=True, macro_role="civic_plaza",
                    wealth=0.92, seediness=0.05, industrial_density=0.08,
                    foot_traffic=0.85, civic_openness=0.88, architectural_age=0.70,
                )
            ],
            (-200.0, 200.0, -200.0, 200.0),
            planet_style="arid_frontier",
        )
        sample = field.sample(0.0, 0.0)
        arch = cim.resolve_interior_archetype("sh3_windcatcher_adobe_tower_16m", 16.0, 16.0, 18.0, sample, "arid_frontier")
        self.assertTrue(arch.archetype.startswith("kharis_"))
        self.assertIn(arch.theme, cim.KHARIS_ALLOWED_THEMES)
        self.assertEqual(arch.elevator_style, "frontier_salvage_hoist")
        self.assertNotIn(arch.primary_module_part, cim.ARDEN_GLASS_FORBIDDEN_IN_KHARIS_PARTS)


if __name__ == "__main__":
    unittest.main()
