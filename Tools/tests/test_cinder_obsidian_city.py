#!/usr/bin/env python3
"""Comprehensive Unit Test Suite for Cinder Volcanic Foundry City (`Obsidian Forge`, Track C5-Prep).

`Tools/tests/test_cinder_obsidian_city.py`

Verifies 100% of CPU-side city generation, 3-tier procedural stack integration,
canonical Track E1 elevators, zero missing GLB fallbacks, and Blender 5.2 AST hygiene
without invoking Blender or cloud GPU:
  1. Blender 5.2 AST & syntax audit (`cinder_foundry_city_kit.py`, `preview_cinder_obsidian_city.py`,
     `build_cinder_obsidian_city.py`): py_compile clean, zero `BLENDER_EEVEE_NEXT`, zero `Coat Weight > 0`,
     all 16 custom `cf_*` modules with exact builder functions & bounds, `< 380 KB` & `<= 1360x920` limits.
  2. City JSON schema, zero NaN/Inf, all 3 volcanic basalt caldera tiers (`Z = 0, +16, +34 m`),
     all 16 bespoke `cf_*` parts actively placed, 3 cleared Orbital Ore-Launch Starport pads with ZERO `'H'`,
     ZERO 2024 road cars/crosswalks/boats.
  3. Tier 1 (`micro_neighborhood_field.py`): 64 unique named micro-neighborhoods (10 anchors + 54 proc),
     smooth C∞ Rational-Cauchy blending (`40 m max_step_delta < 0.18`), wide socioeconomic variance,
     and strict hard exclusions (0 luxury command spires in poor soot-warren slums; 0 scrap shanties in
     Obsidian Command Crown; 0 rusty catwalks or grunge props in wealthy zones).
  4. Tier 2 (`pathway_graph_engine.py`): balanced walkable multi-tier network (`giant_component_pct == 100%`,
     `35 <= mean_decision_spacing_m <= 65`, `2.5 <= avg_branching_factor <= 3.5`, `forbidden == []`),
     plus independent 3D BFS confirming 100% reachability across all 3 volcanic tiers, all 3 pads & all spots.
  5. Canonical Track E1 `elevators[]` parity (`ASpaceSite::BuildElevators()`) across BOTH
     `domain="foundry_hoist"` (connecting `Z = 0 -> 16 -> 34 m`) and `domain="building"`.
  6. Tier 3 (`city_interior_matcher.py`): 100.0% exterior-to-interior matching, `0.0000 m` flush
     doorway error, `0` exterior protrusions, `0` room overlaps, `100.0%` independent 3D BFS across
     every room & floor of all full shells, and `0` wealth/seediness invariant violations.
  7. Zero missing GLB fallbacks (100% real on-disk GLBs for all shared kits + 100% live Blender builders
     for all 16 `cf_*` parts, 0 grey cube proxy fallbacks, multi-sphere billowing plumes, zero Voronoi lava).
  8. Curved basalt caldera amphitheater, arched magma-canal baffle bridges, steep basalt cliffs (`> 42 deg`),
     jagged ridged caldera peaks (`> 600 m`), and unobstructed Ash-Veil Market Arcade street dressing.

Usage:
    python3 -m unittest Tools/tests/test_cinder_obsidian_city.py -v
"""

from __future__ import annotations

import ast
import importlib.util
import json
import math
import py_compile
import sys
import unittest
from collections import deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from Tools.sites.city_gen import build_cinder_obsidian_city as bco  # noqa: E402
from Tools.sites.city_gen import city_interior_matcher as cim  # noqa: E402
from Tools.sites.city_gen.micro_neighborhood_field import (  # noqa: E402
    GRUNGE_PROP_PREFIXES,
    LUXURY_PROP_PREFIXES,
)
from Tools.sites.city_gen.pathway_graph_engine import (  # noqa: E402
    FORBIDDEN_ASSET_KEYWORDS,
    analyze_pathway_graph,
    pathway_graph_from_city_json,
)

KIT_SCRIPT = REPO_ROOT / "Tools" / "blender" / "loc_kit" / "cinder_foundry_city_kit.py"
PREVIEW_SCRIPT = REPO_ROOT / "Tools" / "blender" / "loc_kit" / "preview_cinder_obsidian_city.py"
BUILDER_SCRIPT = REPO_ROOT / "Tools" / "sites" / "city_gen" / "build_cinder_obsidian_city.py"
CITY_JSON = REPO_ROOT / "Content" / "Places" / "cinder_obsidian_v1.json"
INTERIOR_JSON = REPO_ROOT / "SourceAssets" / "generated" / "cities" / "cinder_obsidian" / "obsidian_v1_interior_manifest.json"
BOUNDS_REG_JSON = REPO_ROOT / "SourceAssets" / "generated" / "cities" / "cinder_obsidian" / "cinder_foundry_bounds_registry.json"
LOC_KIT_ROOT = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit"
MASTER_REG_JSON = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"


def _independent_shell_bfs(full_shell: dict[str, Any]) -> tuple[int, int]:
    """Independent 3D BFS walkability check from exterior street sidewalk -> every walkable room."""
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


def _walk_json_for_nan_inf(obj: Any) -> int:
    bad = 0
    if isinstance(obj, float):
        return 1 if (math.isnan(obj) or math.isinf(obj)) else 0
    if isinstance(obj, dict):
        for v in obj.values():
            bad += _walk_json_for_nan_inf(v)
    elif isinstance(obj, list):
        for v in obj:
            bad += _walk_json_for_nan_inf(v)
    return bad


class TestCinderObsidianCity(unittest.TestCase):
    """End-to-end verification of Obsidian Forge (Cinder Volcanic Foundry City)."""

    city: dict[str, Any]
    interiors: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        if not CITY_JSON.exists() or not INTERIOR_JSON.exists() or not BOUNDS_REG_JSON.exists():
            architect = bco.ObsidianForgeArchitect(seed=202658)
            architect.build(city_out=CITY_JSON, interior_out=INTERIOR_JSON, bounds_reg_out=BOUNDS_REG_JSON)
        cls.city = json.loads(CITY_JSON.read_text(encoding="utf-8"))
        cls.interiors = json.loads(INTERIOR_JSON.read_text(encoding="utf-8"))

    # -----------------------------------------------------------------------
    # 1. Blender 5.2 Script Syntax, AST & Permanent Law #7 Compliance Audit
    # -----------------------------------------------------------------------
    def test_01_blender_scripts_syntax_ast_and_blender52_compliance(self) -> None:
        for script_path in (KIT_SCRIPT, PREVIEW_SCRIPT, BUILDER_SCRIPT, Path(__file__)):
            self.assertTrue(script_path.exists(), f"Missing script: {script_path}")
            py_compile.compile(str(script_path), doraise=True)
            src = script_path.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(script_path))
            self.assertIsInstance(tree, ast.Module)

            # Blender 5.2 API contract: NEVER reference removed BLENDER_EEVEE_NEXT!
            if script_path != Path(__file__):
                self.assertNotIn("BLENDER_EEVEE_NEXT", src, f"Forbidden Blender 4.x EEVEE_NEXT token in {script_path.name}")

        # Audit Coat Weight == 0.0 across kit & preview scripts (Permanent Law #7: zero glossy plastic!)
        for script_path in (KIT_SCRIPT, PREVIEW_SCRIPT):
            tree = ast.parse(script_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and len(node.args) >= 3:
                    arg1 = node.args[1]
                    arg2 = node.args[2]
                    if isinstance(arg1, ast.Constant) and arg1.value == "Coat Weight":
                        self.assertIsInstance(arg2, ast.Constant)
                        self.assertEqual(float(arg2.value), 0.0, f"Non-zero Coat Weight in {script_path.name}!")
                if isinstance(node, ast.Assign):
                    for tgt in node.targets:
                        if isinstance(tgt, ast.Attribute) and tgt.attr == "default_value":
                            val_src = ast.unparse(tgt)
                            if "Coat Weight" in val_src:
                                self.assertIsInstance(node.value, ast.Constant)
                                self.assertEqual(float(node.value.value), 0.0)

        # Verify 16 exact `cf_*` kit parts + builder functions exist in cinder_foundry_city_kit.py
        spec = importlib.util.spec_from_file_location("cf_kit_test_load", KIT_SCRIPT)
        assert spec is not None and spec.loader is not None
        kit_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kit_mod)

        self.assertEqual(len(kit_mod.CF_PART_SPECS), 16)
        part_ids = [p["id"] for p in kit_mod.CF_PART_SPECS]
        self.assertEqual(len(set(part_ids)), 16)
        bldg_specs = [p for p in kit_mod.CF_PART_SPECS if p["is_building"]]
        infra_specs = [p for p in kit_mod.CF_PART_SPECS if not p["is_building"]]
        self.assertEqual(len(bldg_specs), 10)
        self.assertEqual(len(infra_specs), 6)

        for req_custom in (
            "cf_lava_baffle_bridge",
            "cf_heat_radiator_fin_tower",
            "cf_ash_shield_gallery",
            "cf_slag_crucible_bastion",
            "cf_heavy_foundry_hoist_tower",
            "cf_basalt_heat_wall",
            "cf_ore_pipeline_conduit",
            "cf_obsidian_command_spire",
            "cf_soot_warren_shanty",
        ):
            self.assertIn(req_custom, part_ids)

        kit_tree = ast.parse(KIT_SCRIPT.read_text(encoding="utf-8"))
        fn_names = {n.name for n in ast.walk(kit_tree) if isinstance(n, ast.FunctionDef)}
        for pid in part_ids:
            self.assertIn(f"build_{pid}", fn_names, f"Missing Blender geometry builder function build_{pid}!")

        # Verify preview script JPEG size (< 380 KB) & 3x2 sheet dimensions (<= 1360x920)
        prev_src = PREVIEW_SCRIPT.read_text(encoding="utf-8")
        prev_tree = ast.parse(prev_src)
        consts: dict[str, Any] = {}
        for node in prev_tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                if isinstance(node.value, ast.Constant):
                    consts[node.targets[0].id] = node.value.value
        self.assertLessEqual(consts["MAX_JPEG_BYTES"], 380_000)
        self.assertLessEqual(consts["SHEET_W"], 1360)
        self.assertLessEqual(consts["SHEET_H"], 920)
        self.assertIn("co_v1_sheet_6up.jpg", prev_src)
        for idx_s in range(1, 7):
            self.assertIn(f"co_v1_{idx_s}_", prev_src)

    # -----------------------------------------------------------------------
    # 2. City JSON Schema, 3 Volcanic Tiers, All 16 Kit Parts & Zero Forbidden
    # -----------------------------------------------------------------------
    def test_02_city_schema_three_tiers_all_16_parts_and_zero_forbidden(self) -> None:
        self.assertEqual(self.city["schema"], "spacegame_modular_site_v2")
        self.assertEqual(self.city["version"], "cinder_obsidian_v1")
        self.assertEqual(self.city["planet"], "Cinder")
        self.assertEqual(self.city["title"], "Obsidian Forge")
        self.assertEqual(_walk_json_for_nan_inf(self.city), 0, "City JSON contains NaN or Inf!")
        self.assertTrue(self.city["validation"]["passed"])

        # All 3 volcanic caldera tiers defined at exact Z = 0, +16, +34 m
        terraces = self.city["volcanic_terraces"]
        self.assertEqual([t["z_m"] for t in terraces], [0.0, 16.0, 34.0])

        # Verify all 16 bespoke `cf_*` kit parts are actively placed in the city
        p_counts = self.city["counts"]["part_counts"]
        self.assertEqual(self.city["counts"]["custom_cf_parts_used"], 16)
        for sp in bco.CF_PART_SPECS:
            pid = sp["id"]
            self.assertGreaterEqual(p_counts.get(pid, 0), 1, f"Custom Cinder kit part {pid} was never placed!")

        # Verify buildings populate all 3 volcanic elevation tiers (Z = 0, +16, +34 m)
        b_ids = self.city["block_part_ids"]
        tier_z_hits = {0: 0, 16: 0, 34: 0}
        for row in self.city["instances"]:
            pid = b_ids[int(row[0])]
            sp = bco.CF_PART_SPECS_BY_ID.get(pid)
            if sp and sp["is_building"]:
                z_round = int(round(float(row[4])))
                if z_round in tier_z_hits:
                    tier_z_hits[z_round] += 1
        for tz, cnt in tier_z_hits.items():
            self.assertGreaterEqual(cnt, 20, f"Volcanic tier Z={tz}m has too few buildings ({cnt})!")

        # Verify 3 cleared Orbital Ore-Launch Starport Pads at Z = +34 m with ZERO 'H' & ZERO intruding buildings
        pads = self.city["pads"]
        self.assertEqual(len(pads), 3)
        for p in pads:
            self.assertTrue(p["checked_clear"])
            self.assertFalse(p["has_helicopter_h"])
            self.assertEqual(float(p["centre"][2]), 34.0)
            px, py, _pz = p["centre"]
            hw, hd = 0.5 * p["size_m"][0], 0.5 * p["size_m"][1]
            for row in self.city["instances"]:
                pid = b_ids[int(row[0])]
                sp = bco.CF_PART_SPECS_BY_ID.get(pid)
                if sp and sp["is_building"]:
                    ix, iy, iz = float(row[2]), float(row[3]), float(row[4])
                    if abs(iz - 34.0) < 4.0:
                        self.assertFalse(
                            abs(ix - px) < hw and abs(iy - py) < hd,
                            f"Building {pid} clips Orbital Starport Pad {p['name']}!",
                        )

        # Verify ZERO 2024 road cars / crosswalks / maritime boats anywhere in block_part_ids
        for pid in b_ids:
            low = pid.lower()
            for bad in FORBIDDEN_ASSET_KEYWORDS:
                self.assertNotIn(bad, low, f"Forbidden asset keyword '{bad}' found in part '{pid}'!")

    # -----------------------------------------------------------------------
    # 3. Tier 1 (`micro_neighborhood_field.py`): 64 Cells, Smooth C∞ & Hard Gates
    # -----------------------------------------------------------------------
    def test_03_tier1_micro_neighborhood_64_cells_smooth_gradients_and_exclusions(self) -> None:
        mn = self.city["micro_neighborhoods"]
        cells = mn["cells"]
        self.assertEqual(len(cells), 64)
        cell_names = {c["name"] for c in cells}
        self.assertEqual(len(cell_names), 64, "All 64 micro-neighborhoods must have unique names!")
        anchors = [c for c in cells if c["is_designer_anchor"]]
        procs = [c for c in cells if not c["is_designer_anchor"]]
        self.assertEqual(len(anchors), 10)
        self.assertEqual(len(procs), 54)

        for req_anchor in (
            "Caldera Magma Quay",
            "Slag-Pour Smelter Row",
            "Cinder-Soot Workers' Warren",
            "Ash-Veil Market Arcade",
            "Obsidian Command Crown",
        ):
            self.assertIn(req_anchor, cell_names, f"Missing required Cinder anchor '{req_anchor}'!")

        # Reconstruct live MicroNeighborhoodField and verify smooth C∞ 40 m gradients + wide variance
        field = cim.load_or_build_neighborhood_field(self.city, "temperate_metropolis")
        probes = [
            (float(x), float(y))
            for x in range(-540, 541, 60)
            for y in range(-220, 441, 55)
            if bco.cinder_valid_land(float(x), float(y))
        ]
        audit = field.audit_spatial_smoothness(probes, step_m=40.0)
        self.assertLess(audit["max_step_delta"], 0.18, f"40m max_step_delta too sharp: {audit['max_step_delta']}")
        self.assertLessEqual(audit["knob_stats"]["wealth"]["min"], 0.18)
        self.assertGreaterEqual(audit["knob_stats"]["wealth"]["max"], 0.90)
        self.assertGreaterEqual(audit["knob_stats"]["wealth"]["std"], 0.20)

        # Independent hard-exclusion audit over EVERY placed instance in `cinder_obsidian_v1.json`!
        b_ids = self.city["block_part_ids"]
        checked_lux = 0
        checked_shanty = 0
        for row in self.city["instances"]:
            pid = b_ids[int(row[0])]
            x, y, z = float(row[2]), float(row[3]), float(row[4])
            s = field.sample(x, y)
            if pid in bco.CF_LUXURY_PARTS:
                checked_lux += 1
                self.assertGreaterEqual(s.wealth, 0.50, f"Luxury {pid} placed in poor soot-warren (w={s.wealth:.2f})!")
                self.assertLessEqual(s.seediness, 0.40, f"Luxury {pid} placed in seedy slum (s={s.seediness:.2f})!")
            if pid in bco.CF_SHANTY_PARTS:
                checked_shanty += 1
                self.assertLess(s.wealth, 0.48, f"Scrap shanty {pid} placed in wealthy zone (w={s.wealth:.2f})!")
                self.assertLess(z, 32.0, f"Scrap shanty {pid} leaked into Obsidian Command Crown (z={z})!")
            if s.wealth > 0.68:
                self.assertFalse(pid.lower().startswith(GRUNGE_PROP_PREFIXES), f"Grunge prop {pid} in rich Command Crown!")
                self.assertNotIn("catwalk", pid.lower(), f"Rusty catwalk {pid} in rich Command Crown!")
            if s.wealth < 0.38 or s.seediness >= 0.58:
                self.assertFalse(pid.lower().startswith(LUXURY_PROP_PREFIXES), f"Luxury prop {pid} in poor soot-warren!")

        self.assertGreaterEqual(checked_lux, 8, "Expected >=8 luxury command spires/citadels audited")
        self.assertGreaterEqual(checked_shanty, 80, "Expected >=80 poor soot-warren scrap shanties audited")

    # -----------------------------------------------------------------------
    # 4. Tier 2 (`pathway_graph_engine.py`): Balanced Network & 100% 3D BFS
    # -----------------------------------------------------------------------
    def test_04_tier2_balanced_pathway_graph_and_100pct_3d_bfs_all_tiers(self) -> None:
        graph = pathway_graph_from_city_json(CITY_JSON, snap_xy=12.0, snap_z=3.0)
        rep = analyze_pathway_graph(graph)

        self.assertEqual(rep.giant_component_pct, 100.0)
        self.assertGreaterEqual(rep.mean_decision_spacing_m, 35.0)
        self.assertLessEqual(rep.mean_decision_spacing_m, 65.0)
        self.assertGreaterEqual(rep.avg_branching_factor, 2.5)
        self.assertLessEqual(rep.avg_branching_factor, 3.5)
        self.assertEqual(rep.forbidden_asset_violations, [])

        # Independent 3D BFS from Tier 1 Magma Quay confirming 100% reachability across Z = 0, +16, +34 m!
        adj = graph.adjacency()
        nodes = graph.nodes
        t1_nodes = [nid for nid, n in nodes.items() if n.z < 5.0]
        self.assertGreater(len(t1_nodes), 20)
        vis = {t1_nodes[0]}
        q: deque[str] = deque([t1_nodes[0]])
        while q:
            u = q.popleft()
            for v, _e in adj[u]:
                if v not in vis:
                    vis.add(v)
                    q.append(v)
        self.assertEqual(len(vis), len(nodes), f"3D BFS reached {len(vis)}/{len(nodes)} nodes!")

        tiers_reached = {1 if nodes[nid].z < 6.0 else (2 if nodes[nid].z < 24.0 else 3) for nid in vis}
        self.assertEqual(tiers_reached, {1, 2, 3}, "3D BFS failed to reach all 3 volcanic elevation tiers!")

        # Confirm every Orbital Starport Pad & Player Spot sits within <= 14/18 m of a reachable 3D graph node
        for pad in self.city["pads"]:
            pc = pad["centre"]
            min_d = min(math.dist((nodes[nid].x, nodes[nid].y, nodes[nid].z), tuple(pc)) for nid in vis)
            self.assertLessEqual(min_d, 14.0, f"Pad {pad['name']} disconnected from 3D walk graph (min_d={min_d:.1f}m)")
        for sname, sp in self.city["player_spots"].items():
            pt = sp["point"]
            min_d = min(math.dist((nodes[nid].x, nodes[nid].y, nodes[nid].z), tuple(pt)) for nid in vis)
            self.assertLessEqual(min_d, 18.0, f"Player spot {sname} disconnected from 3D walk graph (min_d={min_d:.1f}m)")

    # -----------------------------------------------------------------------
    # 5. Canonical Track E1 `elevators[]` Contract Parity (`foundry_hoist` + `building`)
    # -----------------------------------------------------------------------
    def test_05_canonical_track_e1_elevators_foundry_hoist_and_building_parity(self) -> None:
        elevs = self.city["elevators"]
        hoists = [e for e in elevs if e.get("domain") == "foundry_hoist"]
        bldgs = [e for e in elevs if e.get("domain") == "building"]
        self.assertEqual(len(hoists), 4)
        self.assertGreaterEqual(len(bldgs), 50)

        # At least 3 heavy cliffside freight hoists span ALL 3 volcanic cliff tiers [0.0, 16.0, 34.0]!
        full_3tier_hoists = [e for e in hoists if e["stops_z_m"] == [0.0, 16.0, 34.0]]
        self.assertGreaterEqual(len(full_3tier_hoists), 3)

        seen_ids: set[str] = set()
        for ev in elevs:
            sid = ev["shaft_id"]
            self.assertNotIn(sid, seen_ids, f"Duplicate elevator shaft_id: {sid}")
            seen_ids.add(sid)
            self.assertIn(ev["domain"], ("foundry_hoist", "building"))
            self.assertTrue(ev["cab_ue_static_mesh"].startswith("/Game/"))
            self.assertEqual(len(ev["cab_size_m"]), 3)
            self.assertGreaterEqual(float(ev["speed_mps"]), 0.5)

            stops = ev["stops"]
            stops_z = ev["stops_z_m"]
            panels = ev["call_panels"]
            wlinks = ev["walk_links"]
            self.assertEqual(len(stops), len(stops_z))
            self.assertEqual(len(panels), len(stops))
            self.assertGreaterEqual(len(wlinks), len(stops) + len(stops) - 1)

            prev_z = -1e9
            for fi, (st, sz, cp) in enumerate(zip(stops, stops_z, panels)):
                self.assertEqual(int(st["floor_idx"]), fi)
                self.assertAlmostEqual(float(st["z_m"]), float(sz), places=3)
                self.assertGreater(float(sz), prev_z)
                prev_z = float(sz)
                self.assertAlmostEqual(float(cp["pos"][2]) - 1.38, float(st["z_m"]), places=2)

            df0 = stops[0]["door_facing"]
            exp_yaw = math.degrees(math.atan2(df0[0], -df0[1])) % 360.0
            act_yaw = float(ev["cab_yaw_deg"]) % 360.0
            ang_diff = abs(((act_yaw - exp_yaw + 180.0) % 360.0) - 180.0)
            self.assertLess(ang_diff, 0.25)
            self.assertAlmostEqual(float(ev["cab_pos"][2]), float(stops[0]["z_m"]), places=3)

    # -----------------------------------------------------------------------
    # 6. Tier 3 (`city_interior_matcher.py`): 100% Match, 0 Protrusion, 100% BFS
    # -----------------------------------------------------------------------
    def test_06_tier3_100pct_interior_matching_flush_doorways_and_bfs(self) -> None:
        self.assertEqual(self.interiors["schema"], "spacegame_city_interior_manifest_v1")
        s = self.interiors["summary"]
        v = s["validation"]

        self.assertTrue(v["passed"])
        self.assertEqual(s["exterior_shell_coverage_pct"], 100.0)
        self.assertEqual(s["exterior_shells_matched"], s["exterior_shells_detected"])
        self.assertGreaterEqual(s["exterior_shells_detected"], 250)
        self.assertEqual(v["protrusion_count"], 0)
        self.assertEqual(v["max_protrusion_m"], 0.0)
        self.assertEqual(v["room_overlap_count"], 0)
        self.assertEqual(v["max_flush_doorway_err_m"], 0.0)
        self.assertEqual(v["bfs_walkability_pct"], 100.0)
        self.assertEqual(v["bfs_reachable_rooms"], v["bfs_total_rooms"])
        self.assertEqual(v["seed_invariant_violation_count"], 0)

        full_shells = self.interiors["full_shells"]
        self.assertGreaterEqual(len(full_shells), 100)
        for fs in full_shells:
            cx0, cy0, cz0, cx1, cy1, cz1 = fs["containment_box_local"]
            fd = fs["flush_street_doorway"]
            self.assertAlmostEqual(fd["local_pos"][1], cy0, places=4)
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
            reached, total = _independent_shell_bfs(fs)
            self.assertEqual(reached, total, f"Interior BFS failed on {fs['unit_id']}: {reached}/{total}")

        # Determinism check
        man2 = cim.match_city_interiors(
            self.city,
            planet_theme="temperate_metropolis",
            max_full_shells=20,
            registry_path=BOUNDS_REG_JSON,
        )
        self.assertEqual(len(man2["interior_seed_manifest"]), len(self.interiors["interior_seed_manifest"]))
        for a, b in zip(self.interiors["interior_seed_manifest"][:80], man2["interior_seed_manifest"][:80]):
            self.assertEqual(a["unit_id"], b["unit_id"])
            self.assertEqual(a["streaming_seed"], b["streaming_seed"])
            # The saved list is rounded to whole centimetres, the matcher now gives millimetres.
            for p, q in zip(a["flush_door_world_pos"], b["flush_door_world_pos"], strict=True):
                self.assertAlmostEqual(p, q, delta=0.0051)

    # -----------------------------------------------------------------------
    # 7. Zero Missing GLB Fallbacks (100% Real On-Disk GLBs + 16 Live `cf_*` Builders!)
    # -----------------------------------------------------------------------
    def test_07_zero_missing_glb_fallbacks_and_real_glb_loader(self) -> None:
        self.assertTrue(LOC_KIT_ROOT.is_dir(), f"Missing loc_kit root: {LOC_KIT_ROOT}")
        glb_by_stem: dict[str, Path] = {p.stem: p for p in LOC_KIT_ROOT.rglob("*.glb")}
        self.assertGreater(len(glb_by_stem), 100, "Expected populated loc_kit GLB library on disk!")

        reg_paths: dict[str, Path] = {}
        if MASTER_REG_JSON.exists():
            reg = json.loads(MASTER_REG_JSON.read_text(encoding="utf-8"))
            for kit in reg.get("modular_kits", []):
                dn = str(kit.get("dir_name", "")).strip()
                if not dn:
                    continue
                for p in kit.get("parts", []):
                    pid = str(p.get("id") or p.get("part_id") or "").strip()
                    if pid:
                        cand = LOC_KIT_ROOT / dn / f"{pid}.glb"
                        if cand.is_file():
                            reg_paths[pid] = cand

        kit_tree = ast.parse(KIT_SCRIPT.read_text(encoding="utf-8"))
        kit_fn_names = {n.name for n in ast.walk(kit_tree) if isinstance(n, ast.FunctionDef)}

        missing_glbs: list[str] = []
        tiny_glbs: list[str] = []
        missing_cf_builders: list[str] = []
        for pid in self.city["block_part_ids"]:
            if pid in bco.CF_PART_SPECS_BY_ID:
                if f"build_{pid}" not in kit_fn_names:
                    missing_cf_builders.append(pid)
                # Also verify size if GLB has already been exported on cloud GPU
                cf_glb = LOC_KIT_ROOT / "cinder_foundry_city_kit" / f"{pid}.glb"
                if cf_glb.is_file() and cf_glb.stat().st_size < 1024:
                    tiny_glbs.append(f"{pid}({cf_glb.stat().st_size}B)")
                continue
            resolved = reg_paths.get(pid) or glb_by_stem.get(pid)
            if resolved is None or not resolved.is_file():
                missing_glbs.append(pid)
            elif resolved.stat().st_size < 1024:
                tiny_glbs.append(f"{pid}({resolved.stat().st_size}B)")

        self.assertEqual(missing_cf_builders, [], f"Missing live cf_* builders: {missing_cf_builders}")
        self.assertEqual(missing_glbs, [], f"Placed non-cf_* part_ids missing real GLB on disk: {missing_glbs}")
        self.assertEqual(tiny_glbs, [], f"Suspiciously tiny/empty GLB files: {tiny_glbs}")

        # Verify ALL elevator cab_part_ids resolve to REAL on-disk GLBs too!
        missing_elev_cabs = []
        for ev in self.city["elevators"]:
            cpid = str(ev.get("cab_part_id", ""))
            if cpid and not (reg_paths.get(cpid) or glb_by_stem.get(cpid)):
                missing_elev_cabs.append(cpid)
        self.assertEqual(missing_elev_cabs, [], f"Elevator cab part_ids missing real GLBs: {missing_elev_cabs}")

        # Verify preview script has ZERO grey-cube proxy fallback, loads real GLBs, uses billowing plumes & no Voronoi lava!
        prev_src = PREVIEW_SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("build_shared_proxy_mesh", prev_src, "Legacy grey-cube proxy fallback must not exist!")
        self.assertIn("bpy.ops.import_scene.gltf", prev_src, "Preview script must import real GLB meshes!")
        self.assertIn("build_cinder_foundry_cache", prev_src, "Preview script must build all 16 cf_* meshes live!")
        self.assertIn("modular_master_registry.json", prev_src, "Preview script must consult modular_master_registry.json!")
        self.assertIn("build_billowing_plume_variants", prev_src, "Volcanic plumes must use multi-sphere billowing clouds, not sharp cones!")
        self.assertIn("create_icosphere", prev_src)
        self.assertIn("build_cliffside_hoist_and_slag_systems", prev_src)
        self.assertNotIn("ShaderNodeTexVoronoi", prev_src, "Molten magma canal must not use uniform geometric Voronoi tiles!")

    # -----------------------------------------------------------------------
    # 8. Curved Caldera Amphitheater, Magma Canal Bridges, Cliffs & Market Dressing
    # -----------------------------------------------------------------------
    def test_08_curved_caldera_magma_bridges_steep_cliffs_and_market_dressing(self) -> None:
        b_ids = self.city["block_part_ids"]

        # 1. Verify arched heat-baffle bridges & basalt heat walls follow the curved caldera (NOT straight rulers!)
        bridge_rows = [
            row for row in self.city["instances"]
            if b_ids[int(row[0])] == "cf_lava_baffle_bridge"
        ]
        self.assertEqual(len(bridge_rows), 10, "Expected 5 twin-span arched magma-canal baffle bridges (10 spans)!")
        bridge_ys = [float(r[3]) for r in bridge_rows]
        self.assertGreaterEqual(max(bridge_ys) - min(bridge_ys), 55.0, "Magma canal bridges do not follow curved caldera!")

        wall_ys = [
            float(row[3])
            for row in self.city["instances"]
            if b_ids[int(row[0])] == "cf_basalt_heat_wall"
        ]
        self.assertGreaterEqual(len(wall_ys), 40)
        self.assertGreaterEqual(max(wall_ys) - min(wall_ys), 95.0, "Basalt heat walls look too straight!")

        # Verify organic building orientation diversity along the curved caldera amphitheater
        bldg_yaws = {
            round(float(row[5]), 0)
            for row in self.city["instances"]
            if bco.CF_PART_SPECS_BY_ID.get(b_ids[int(row[0])], {}).get("is_building")
        }
        self.assertGreaterEqual(len(bldg_yaws), 12, f"Too few curved building orientations ({len(bldg_yaws)})!")

        # 2. Verify steep basalt retaining cliff scarps (> 42 deg slope) & soaring ridged caldera rim peaks!
        max_scarp1_deg = max(
            math.degrees(math.atan2(
                bco.cinder_terrain_z(0.0, bco.tier_y_at(0.0, yr + 1)) - bco.cinder_terrain_z(0.0, bco.tier_y_at(0.0, yr)),
                1.0,
            ))
            for yr in range(-43, -22)
        )
        max_scarp2_deg = max(
            math.degrees(math.atan2(
                bco.cinder_terrain_z(0.0, bco.tier_y_at(0.0, yr + 1)) - bco.cinder_terrain_z(0.0, bco.tier_y_at(0.0, yr)),
                1.0,
            ))
            for yr in range(189, 212)
        )
        self.assertGreaterEqual(max_scarp1_deg, 42.0, f"Scarp 1 too shallow ({max_scarp1_deg:.1f} deg)")
        self.assertGreaterEqual(max_scarp2_deg, 42.0, f"Scarp 2 too shallow ({max_scarp2_deg:.1f} deg)")

        # Verify carved curved Molten Magma Canal trough dips cleanly below MAGMA_CANAL_Z!
        for bx in bco.MAGMA_BRIDGE_XS:
            canal_bed_z = bco.cinder_terrain_z(bx, bco.tier_y_at(bx, -267.0))
            self.assertLess(canal_bed_z, bco.MAGMA_CANAL_Z - 1.5, f"Magma canal bed not carved at x={bx}!")

        peak_zs = [
            bco.cinder_terrain_z(float(x), float(y))
            for x in range(-1200, 1201, 80)
            for y in range(620, 1450, 80)
        ]
        self.assertGreater(max(peak_zs), 600.0, f"Volcanic caldera rim peaks too low ({max(peak_zs):.1f}m)!")

        # 3. Verify Ash-Veil Market Arcade has rich real micro_kit street props & ZERO blocking skybridges!
        arcade_props = 0
        arcade_blockers = []
        for row in self.city["instances"]:
            pid = b_ids[int(row[0])]
            x, y, z = float(row[2]), float(row[3]), float(row[4])
            if abs(z - bco.TIER2_Z) <= 8.0 and abs(x) <= 155.0:
                y_rel = y - bco.caldera_curve_y(x)
                if abs(y_rel - bco.TIER2_AVE_YREL) <= 10.0:
                    if pid.startswith(("mkst_", "mkvm_")) and "skybridge" not in pid:
                        arcade_props += 1
                    if "skybridge" in pid or "transfer_hub" in pid or "magrail" in pid:
                        arcade_blockers.append((pid, x, y, z))
        self.assertGreaterEqual(arcade_props, 50, f"Ash-Veil Market Arcade under-dressed ({arcade_props} props)!")
        self.assertEqual(arcade_blockers, [], f"Overhead skybridges/hubs clip Ash-Veil Market: {arcade_blockers}")

        # 4. Verify every foundry_hoist defines physicalized ascending cliff_spans!
        hoists = [e for e in self.city["elevators"] if e.get("domain") == "foundry_hoist"]
        self.assertEqual(len(hoists), 4)
        for he in hoists:
            spans = he.get("cliff_spans", [])
            self.assertGreaterEqual(len(spans), 1, f"Foundry hoist {he['shaft_id']} missing cliff_spans!")
            for sp in spans:
                self.assertGreater(float(sp["to"][2]), float(sp["from"][2]) + 14.0)


if __name__ == "__main__":
    unittest.main()
