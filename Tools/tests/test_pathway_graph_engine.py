#!/usr/bin/env python3
"""Unit tests for `Tools/sites/city_gen/pathway_graph_engine.py`.

Run:
    python3 -m unittest Tools/tests/test_pathway_graph_engine.py
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from Tools.sites.city_gen.pathway_graph_engine import (  # noqa: E402
    DENSITY_PRESETS,
    LAYER_GROUND,
    LAYER_MAINTENANCE,
    LAYER_SKYPATH,
    LAYER_SKYTRANSIT,
    LAYER_SUBSURFACE,
    LAYER_VERTICAL,
    LOWTECH_FORBIDDEN_KEYWORDS,
    PATHWAY_PROFILES,
    CityBlockSpec,
    PathEdge,
    PathNode,
    PathwayGraph,
    analyze_pathway_graph,
    audit_placements_compliance,
    build_grid_city_inputs,
    emit_pathway_placements,
    generate_city_pathway_graph,
    pathway_graph_from_city_json,
)


class TestPathwayGraphEngine(unittest.TestCase):
    """Comprehensive verification of the Balanced Architectural 5-Layer 3D City Pathways Engine (V3)."""

    def _assert_balanced_sweet_spot(
        self,
        rep,
        *,
        min_diversity: float = 68.0,
        allow_four_way_low: float = 0.18,
    ) -> None:
        self.assertGreaterEqual(rep.giant_component_pct, 98.0)
        self.assertGreaterEqual(rep.avg_branching_factor, 2.75)
        self.assertLessEqual(rep.avg_branching_factor, 3.50)
        self.assertGreaterEqual(rep.mean_decision_spacing_m, 38.0)
        self.assertLessEqual(rep.mean_decision_spacing_m, 62.0)
        self.assertGreaterEqual(rep.four_way_plus_ratio, allow_four_way_low)
        self.assertLessEqual(rep.four_way_plus_ratio, 0.42)
        self.assertLess(rep.dead_end_ratio, 0.06)
        self.assertGreaterEqual(rep.multi_layer_route_diversity_pct, min_diversity)

    def test_metropolis_4layer_full_weaving_and_metrics(self) -> None:
        blocks, avenues, transit_lines = build_grid_city_inputs(
            nx=4, ny=4, block_size_m=48.0, avenue_width_m=16.0,
            profile="metropolis_4layer",
            terrain_fn=lambda x, y: 1.5 * math.sin(x / 90.0) + 1.0 * math.cos(y / 110.0),
        )
        graph = generate_city_pathway_graph(
            blocks, avenues, transit_lines,
            terrain_fn=lambda x, y: 1.5 * math.sin(x / 90.0) + 1.0 * math.cos(y / 110.0),
            profile="metropolis_4layer",
            seed=202612,
        )
        emitted = emit_pathway_placements(graph)
        rep = analyze_pathway_graph(graph, check_placements=emitted["placements"])

        # Default density must be "balanced"
        self.assertEqual(graph.metadata.get("density_preset"), "balanced")

        # All 5 horizontal layers + vertical connectors must be active
        for layer in (LAYER_SUBSURFACE, LAYER_GROUND, LAYER_MAINTENANCE, LAYER_SKYPATH, LAYER_SKYTRANSIT, LAYER_VERTICAL):
            self.assertGreater(rep.length_km_by_layer.get(layer, 0.0), 0.0, f"Missing active layer {layer}")

        # Balanced architectural sweet-spot bands (Hong Kong / Tokyo / Chongqing / Andor Coruscant)
        self.assertEqual(rep.giant_component_pct, 100.0)
        self._assert_balanced_sweet_spot(rep, min_diversity=68.0)
        self.assertGreaterEqual(rep.avg_skypath_chain_length_m, 160.0)
        self.assertGreaterEqual(rep.max_skypath_chain_length_m, 250.0)
        self.assertGreaterEqual(rep.skypath_loop_count, 4)
        self.assertLessEqual(rep.skypath_loop_count, 18)
        self.assertGreater(rep.subsurface_walkway_km, 0.4)
        self.assertGreater(rep.maintenance_route_km, 0.1)
        self.assertGreaterEqual(rep.transit_120m_coverage_pct, 90.0)
        self.assertGreaterEqual(rep.multi_level_interchange_count, 1)

        # Verify zero road cars / zero maritime props
        self.assertEqual(rep.forbidden_asset_violations, [])
        self.assertEqual(emitted["forbidden_asset_violations"], [])
        self.assertGreater(emitted["placement_count"], 200)
        self.assertIn("micro_kit_vertical_and_maritime", emitted["kits_referenced"])
        self.assertIn("micro_kit_transit_systems", emitted["kits_referenced"])

        # Verify determinism with identical seed
        graph_b = generate_city_pathway_graph(
            blocks, avenues, transit_lines,
            terrain_fn=lambda x, y: 1.5 * math.sin(x / 90.0) + 1.0 * math.cos(y / 110.0),
            profile="metropolis_4layer",
            seed=202612,
        )
        self.assertEqual(json.dumps(graph.to_dict(), sort_keys=True), json.dumps(graph_b.to_dict(), sort_keys=True))

    def test_industrial_layered_heavy_maintenance_and_pipe_alleys(self) -> None:
        blocks, avenues, transit_lines = build_grid_city_inputs(
            nx=4, ny=4, profile="industrial_layered",
        )
        graph = generate_city_pathway_graph(
            blocks, avenues, transit_lines, profile="industrial_layered", seed=202615,
        )
        emitted = emit_pathway_placements(graph)
        rep = analyze_pathway_graph(graph, check_placements=emitted["placements"])

        self.assertEqual(rep.giant_component_pct, 100.0)
        self._assert_balanced_sweet_spot(rep, min_diversity=68.0)
        self.assertGreater(rep.maintenance_route_km, 0.4)
        self.assertGreaterEqual(rep.avg_skypath_chain_length_m, 160.0)
        self.assertEqual(rep.forbidden_asset_violations, [])
        # Industrial layered profile disables luxury glass lifts in favor of escalators & industrial stairs
        self.assertFalse(any(c.kind == "glass_lift" for c in graph.connectors.values()))

        # Industrial districts must carry strictly more discreet rear maintenance catwalks than civic midtown
        m_blocks, m_aves, m_lines = build_grid_city_inputs(nx=4, ny=4, profile="metropolis_4layer")
        m_graph = generate_city_pathway_graph(m_blocks, m_aves, m_lines, profile="metropolis_4layer", seed=202615)
        m_rep = analyze_pathway_graph(m_graph)
        self.assertGreater(rep.maintenance_route_km, m_rep.maintenance_route_km)

    def test_civic_capitol_plazas_have_zero_rusty_maintenance_catwalks(self) -> None:
        """District-appropriate layer restraint: bright Civic/Capitol plazas get ZERO rusty maintenance catwalks!"""
        blocks, avenues, transit_lines = build_grid_city_inputs(nx=4, ny=4, profile="high_density_vertical")
        civic_blocks = [
            CityBlockSpec(
                block_id=b.block_id, cx=b.cx, cy=b.cy, width_m=b.width_m, depth_m=b.depth_m,
                yaw_deg=b.yaw_deg, district="d1_crescent_capitol", style="civic_capitol",
                building_height_m=b.building_height_m, base_z=b.base_z,
                has_courtyard=b.has_courtyard, has_rooftop_deck=b.has_rooftop_deck,
                row=b.row, col=b.col, is_plaza=b.is_plaza,
            )
            for b in blocks
        ]
        graph = generate_city_pathway_graph(
            civic_blocks, avenues, transit_lines,
            profile="high_density_vertical", seed=202640, density="balanced",
        )
        emitted = emit_pathway_placements(graph)
        rep = analyze_pathway_graph(graph, check_placements=emitted["placements"])

        self.assertEqual(rep.maintenance_route_km, 0.0)
        self.assertEqual(rep.nodes_by_layer.get(LAYER_MAINTENANCE, 0), 0)
        self.assertFalse(any(p["layer"] == LAYER_MAINTENANCE for p in emitted["placements"]))
        self._assert_balanced_sweet_spot(rep, min_diversity=68.0)

    def test_density_presets_monotonic_spectrum(self) -> None:
        """Verifies sparse < balanced < dense monotonically scales junction density and spacing."""
        self.assertIn("balanced", DENSITY_PRESETS)
        blocks, avenues, transit_lines = build_grid_city_inputs(nx=4, ny=4, profile="metropolis_4layer")
        reps = {}
        for d_name in ("sparse", "balanced", "dense"):
            g = generate_city_pathway_graph(blocks, avenues, transit_lines, profile="metropolis_4layer", seed=202612, density=d_name)
            reps[d_name] = analyze_pathway_graph(g)
        self.assertLess(reps["sparse"].avg_branching_factor, reps["balanced"].avg_branching_factor)
        self.assertLess(reps["balanced"].avg_branching_factor, reps["dense"].avg_branching_factor)
        self.assertGreater(reps["sparse"].mean_decision_spacing_m, reps["balanced"].mean_decision_spacing_m)
        self.assertGreater(reps["balanced"].mean_decision_spacing_m, reps["dense"].mean_decision_spacing_m)

    def test_frontier_lowtech_strict_zero_hightech_rich_alleys_and_rooftops(self) -> None:
        # Deliberately pass high-tech transit lines to prove frontier_lowtech strictly filters them out!
        blocks, avenues, _ = build_grid_city_inputs(nx=4, ny=4, profile="frontier_lowtech")
        _, _, attempted_hightech_lines = build_grid_city_inputs(nx=4, ny=4, profile="metropolis_4layer")

        graph = generate_city_pathway_graph(
            blocks, avenues, attempted_hightech_lines,
            profile="frontier_lowtech", seed=202620,
        )
        emitted = emit_pathway_placements(graph)
        rep = analyze_pathway_graph(graph, check_placements=emitted["placements"])

        # STRICT ZERO subways, skytransit, glass skybridges, escalators, lifts, or steel catwalks!
        self.assertEqual(rep.subsurface_walkway_km, 0.0)
        self.assertEqual(rep.skytransit_km, 0.0)
        self.assertEqual(rep.skypath_km, 0.0)
        self.assertEqual(rep.skypath_chain_count, 0)
        self.assertEqual(rep.maintenance_route_km, 0.0)
        self.assertEqual(rep.transit_hub_count, 0)
        self.assertEqual(rep.forbidden_asset_violations, [])
        self.assertEqual(emitted["forbidden_asset_violations"], [])
        for p in emitted["placements"]:
            pid = p["part_id"].lower()
            for kw in LOWTECH_FORBIDDEN_KEYWORDS:
                self.assertNotIn(kw, pid, f"Low-tech leaked high-tech part {pid}")

        # Yet STILL delivers balanced breathable medina alleys & adobe rooftop trails!
        self.assertEqual(rep.giant_component_pct, 100.0)
        self._assert_balanced_sweet_spot(rep, min_diversity=35.0)
        self.assertGreater(rep.rooftop_trail_km, 0.5)
        self.assertGreaterEqual(rep.vertical_transitions_count, 5)

    def test_high_density_vertical_stacked_skywalks(self) -> None:
        blocks, avenues, transit_lines = build_grid_city_inputs(
            nx=4, ny=4, profile="high_density_vertical",
        )
        graph = generate_city_pathway_graph(
            blocks, avenues, transit_lines, profile="high_density_vertical", seed=202630,
        )
        emitted = emit_pathway_placements(graph)
        rep = analyze_pathway_graph(graph, check_placements=emitted["placements"])

        self.assertEqual(rep.giant_component_pct, 100.0)
        self._assert_balanced_sweet_spot(rep, min_diversity=68.0)
        self.assertGreaterEqual(rep.avg_skypath_chain_length_m, 160.0)
        self.assertGreaterEqual(rep.skypath_loop_count, 4)
        self.assertEqual(rep.forbidden_asset_violations, [])
        # Must include tier-2 stacked upper skypathway edges
        self.assertTrue(any("tier2_skywalk" in e.tags for e in graph.edges.values()))

    def test_decision_spacing_contracts_degree2_chains_honestly(self) -> None:
        """Verifies `mean_decision_spacing_m` contracts intermediate degree-2 bends rather than counting them as forks."""
        g = PathwayGraph(profile=PATHWAY_PROFILES["metropolis_4layer"])
        for i in range(11):
            g.add_node(PathNode(f"n{i}", x=float(i * 10.0), y=0.0, z=0.0, layer=LAYER_GROUND, kind="street"))
        for i in range(10):
            g.add_edge(
                PathEdge(
                    f"e{i}", f"n{i}", f"n{i+1}", layer=LAYER_GROUND, kind="street",
                    width_m=6.0, length_m=10.0,
                    waypoints=((float(i * 10.0), 0.0, 0.0), (float((i + 1) * 10.0), 0.0, 0.0)),
                )
            )
        rep = analyze_pathway_graph(g)
        self.assertAlmostEqual(rep.mean_decision_spacing_m, 100.0, places=1)
        self.assertEqual(rep.branch_nodes_per_ha, 0.0)
        self.assertEqual(rep.four_way_plus_ratio, 0.0)

    @unittest.skip("meridian_v2.json is the old city, kept as it is for -MeridianOld and not mended any more; the walk graph of the new city has its own checks")
    def test_real_city_baseline_vs_pathway_engine_improvement(self) -> None:
        """Audits the real Port Meridian JSON and verifies balanced realistic architectural sweet spot."""
        meridian_path = REPO_ROOT / "Content" / "Places" / "meridian_v2.json"
        self.assertTrue(meridian_path.exists(), "Expected Content/Places/meridian_v2.json")
        city_data = json.loads(meridian_path.read_text(encoding="utf-8"))
        version = str(city_data.get("version", ""))

        real_graph = pathway_graph_from_city_json(meridian_path, snap_xy=12.0, snap_z=3.0)
        real_rep = analyze_pathway_graph(real_graph)
        self.assertGreater(real_rep.total_nodes, 500)
        self.assertGreater(real_rep.total_edges, 500)

        blocks, avenues, transit_lines = build_grid_city_inputs(nx=4, ny=4, profile="metropolis_4layer")
        new_graph = generate_city_pathway_graph(blocks, avenues, transit_lines, profile="metropolis_4layer", seed=202612)
        new_rep = analyze_pathway_graph(new_graph)
        self._assert_balanced_sweet_spot(new_rep, min_diversity=68.0)

        if version == "meridian_v9_5":
            # Upgraded Port Meridian V9.5 must hit the balanced architectural sweet spot citywide!
            self.assertGreaterEqual(real_rep.giant_component_pct, 98.0)
            self.assertGreaterEqual(real_rep.avg_branching_factor, 2.75)
            self.assertLessEqual(real_rep.avg_branching_factor, 3.45)
            self.assertGreaterEqual(real_rep.mean_decision_spacing_m, 52.0)
            self.assertLessEqual(real_rep.mean_decision_spacing_m, 78.0)
            self.assertGreaterEqual(real_rep.four_way_plus_ratio, 0.20)
            self.assertLessEqual(real_rep.four_way_plus_ratio, 0.40)
            self.assertLess(real_rep.dead_end_ratio, 0.06)
            self.assertGreaterEqual(real_rep.multi_layer_route_diversity_pct, 68.0)
            self.assertGreaterEqual(real_rep.avg_skypath_chain_length_m, 160.0)
            self.assertGreaterEqual(real_rep.skypath_loop_count, 60)
            self.assertLessEqual(real_rep.skypath_loop_count, 140)
            self.assertGreaterEqual(real_rep.vertical_transitions_count, 500)
            self.assertLessEqual(real_rep.vertical_transitions_count, 900)
            # Capitol core must have ZERO rusty maintenance catwalks!
            cap_rep = (city_data.get("pathway_graph_summary", {}).get("district_reports", {}) or {}).get("d1_crescent_capitol", {})
            self.assertEqual(cap_rep.get("maintenance_route_km", 0.0), 0.0)
        elif version == "meridian_v9":
            self.assertGreaterEqual(real_rep.avg_branching_factor, 3.8)
            self.assertLessEqual(real_rep.mean_decision_spacing_m, 40.0)
        else:
            self.assertLess(real_rep.avg_skypath_chain_length_m, 120.0)
            self.assertEqual(real_rep.skypath_loop_count, 0)

    def test_compliance_auditor_catches_forbidden_assets(self) -> None:
        bad_placements = [
            {"part_id": "mkvm_coastal_hydrofoil_commuter_boat_12m", "category": "maritime"},
            {"part_id": "modern_sedan_road_car", "category": "traffic"},
            {"part_id": "mkvm_enclosed_glass_skybridge_8m", "category": "skypath"},
        ]
        metro_v = audit_placements_compliance(bad_placements, PATHWAY_PROFILES["metropolis_4layer"])
        self.assertEqual(len(metro_v), 2)  # boat + road_car caught; skybridge allowed in metropolis
        low_v = audit_placements_compliance(bad_placements, PATHWAY_PROFILES["frontier_lowtech"])
        self.assertEqual(len(low_v), 3)  # boat + road_car + glass skybridge ALL caught in frontier_lowtech!


if __name__ == "__main__":
    unittest.main()
