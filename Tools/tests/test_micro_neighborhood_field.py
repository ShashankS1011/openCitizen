#!/usr/bin/env python3
"""Comprehensive unit tests for `Tools/sites/city_gen/micro_neighborhood_field.py`.

Verifies:
  - Smooth C¹/C² gradient continuity across cell transitions & support cutoffs
  - Hybrid designer anchor fidelity & seamless outward blending
  - Hard invariant: ZERO luxury corporate towers in seedy/poor zones (`wealth < 0.38`)
  - Hard invariant: ZERO rusty industrial catwalks or grunge props in rich civic plazas (`wealth > 0.70`)
  - Industrial sparse yards & hidden catwalk behavior (`industrial_density > 0.65`)
  - Interior profile matching across wealth, seediness & footprint classes
  - Universal scalability from 25-cell 500 m frontier towns to 140-cell 10 km metropolises
  - Performance (`< 0.5 s` for 140 neighborhoods + 10,000 spatial queries)
  - Determinism and 100% registry part-ID validity

Run:
    python3 -m unittest Tools/tests/test_micro_neighborhood_field.py -v
"""

from __future__ import annotations

import json
import math
import sys
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from Tools.sites.city_gen.micro_neighborhood_field import (  # noqa: E402
    GRUNGE_PROP_PREFIXES,
    LUXURY_CORPORATE_TOWER_PARTS,
    MACRO_ROLES,
    RUSTY_INDUSTRIAL_CATWALK_PARTS,
    DesignerAnchor,
    MicroNeighborhoodField,
)

REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"


class TestMicroNeighborhoodField(unittest.TestCase):
    """End-to-end verification of the Continuous Multi-Tier Micro-Neighborhood Gradient Field Engine."""

    def _build_metropolis_field(self, target_count: int = 140) -> MicroNeighborhoodField:
        anchors = [
            DesignerAnchor(
                name="Capitol Crescent",
                x=0.0, y=400.0, radius_m=320.0,
                macro_role="civic_plaza",
                wealth=0.95, seediness=0.03, industrial_density=0.05,
                foot_traffic=0.90, civic_openness=0.95, architectural_age=0.22,
            ),
            DesignerAnchor(
                name="Silverline Luxury Promenade",
                x=-450.0, y=500.0, radius_m=260.0,
                macro_role="luxury_shopping",
                wealth=0.92, seediness=0.04, industrial_density=0.06,
                foot_traffic=0.94, civic_openness=0.84, architectural_age=0.16,
            ),
            DesignerAnchor(
                name="Old Foundry Dock-Slums",
                x=2000.0, y=-150.0, radius_m=280.0,
                macro_role="underworld_warren",
                wealth=0.14, seediness=0.91, industrial_density=0.58,
                foot_traffic=0.72, civic_openness=0.10, architectural_age=0.86,
            ),
            DesignerAnchor(
                name="Iron-Basin Freight Yards",
                x=3600.0, y=-500.0, radius_m=300.0,
                macro_role="industrial_cargo",
                wealth=0.22, seediness=0.56, industrial_density=0.93,
                foot_traffic=0.34, civic_openness=0.30, architectural_age=0.70,
            ),
            DesignerAnchor(
                name="Under-Viaduct Night Market",
                x=1150.0, y=260.0, radius_m=220.0,
                macro_role="market_bazaar",
                wealth=0.46, seediness=0.44, industrial_density=0.28,
                foot_traffic=0.92, civic_openness=0.42, architectural_age=0.62,
            ),
        ]
        return MicroNeighborhoodField.generate(
            bounds=(-4400.0, 4400.0, -900.0, 2600.0),
            target_count=target_count,
            designer_anchors=anchors,
            seed=202610,
            planet_style="temperate_metropolis",
        )

    def test_smooth_c1_gradient_continuity_and_variance(self) -> None:
        field = self._build_metropolis_field(target_count=130)
        self.assertGreaterEqual(len(field.cells), 120)

        # 1. Verify smooth C1 derivative convergence along a dense 2400 m transect from rich Capitol -> seedy Foundry!
        x0, y0 = 0.0, 400.0
        x1, y1 = 2000.0, -150.0
        n_steps = 240
        prev = None
        max_10m_delta = 0.0
        for i in range(n_steps + 1):
            t = i / n_steps
            px = x0 + (x1 - x0) * t
            py = y0 + (y1 - y0) * t
            s = field.sample(px, py)
            for k in ("wealth", "seediness", "industrial_density", "foot_traffic", "civic_openness", "architectural_age"):
                v = getattr(s, k)
                self.assertGreaterEqual(v, 0.0)
                self.assertLessEqual(v, 1.0)
            if prev is not None:
                for k in ("wealth", "seediness", "industrial_density", "foot_traffic", "civic_openness"):
                    max_10m_delta = max(max_10m_delta, abs(getattr(s, k) - getattr(prev, k)))
            prev = s
        # Over ~8.6 m step, C2 smooth field must change gently (zero abrupt seam jump!)
        self.assertLess(max_10m_delta, 0.05, f"Abrupt jump detected along transect: {max_10m_delta:.4f}")

        # 2. Verify finite-difference 1st derivative continuity (left vs right derivative agree closely!)
        max_slope_disc = 0.0
        h = 2.0
        for px in range(-2000, 2400, 180):
            for py in range(-400, 1800, 220):
                w_m = field.sample(px - h, py).wealth
                w_0 = field.sample(px, py).wealth
                w_p = field.sample(px + h, py).wealth
                slope_l = (w_0 - w_m) / h
                slope_r = (w_p - w_0) / h
                max_slope_disc = max(max_slope_disc, abs(slope_r - slope_l))
        self.assertLess(max_slope_disc, 1e-4, f"C1 slope discontinuity found: {max_slope_disc}")

        # 3. Full spatial audit over 40 m steps across city grid
        probes = [
            (float(x), float(y))
            for x in range(-3800, 3900, 320)
            for y in range(-600, 2300, 280)
        ]
        audit = field.audit_spatial_smoothness(probes, step_m=40.0)
        self.assertLess(audit["max_step_delta"], 0.18, f"40m max_step_delta too sharp: {audit['max_step_delta']}")
        self.assertLessEqual(audit["knob_stats"]["wealth"]["min"], 0.20)
        self.assertGreaterEqual(audit["knob_stats"]["wealth"]["max"], 0.90)
        self.assertGreaterEqual(audit["knob_stats"]["wealth"]["std"], 0.18)

    def test_designer_anchor_fidelity_and_seamless_blend(self) -> None:
        field = self._build_metropolis_field(target_count=125)

        # At exact Capitol Crescent anchor center -> high wealth, low seediness, civic_plaza
        s_cap = field.sample(0.0, 400.0)
        self.assertEqual(s_cap.neighborhood_name, "Capitol Crescent")
        self.assertEqual(s_cap.macro_role, "civic_plaza")
        self.assertGreaterEqual(s_cap.wealth, 0.88)
        self.assertLessEqual(s_cap.seediness, 0.09)

        # At exact Old Foundry Dock-Slums anchor center -> poor, very seedy, underworld_warren
        s_slum = field.sample(2000.0, -150.0)
        self.assertEqual(s_slum.neighborhood_name, "Old Foundry Dock-Slums")
        self.assertEqual(s_slum.macro_role, "underworld_warren")
        self.assertLessEqual(s_slum.wealth, 0.22)
        self.assertGreaterEqual(s_slum.seediness, 0.82)

        # At exact Iron-Basin Freight Yards -> heavy industrial_density
        s_ind = field.sample(3600.0, -500.0)
        self.assertEqual(s_ind.neighborhood_name, "Iron-Basin Freight Yards")
        self.assertEqual(s_ind.macro_role, "industrial_cargo")
        self.assertGreaterEqual(s_ind.industrial_density, 0.84)

        # Midpoint between Capitol (0, 400) and Night Market (1150, 260) blends smoothly between both
        s_mid = field.sample(575.0, 330.0)
        self.assertGreater(s_mid.wealth, s_slum.wealth)
        self.assertLess(s_mid.wealth, s_cap.wealth)
        self.assertGreaterEqual(s_mid.contributing_cells, 2)

    def test_hard_invariant_zero_luxury_towers_in_seedy_slums(self) -> None:
        field = self._build_metropolis_field(target_count=130)
        checked = 0
        for x in range(-3600, 4000, 160):
            for y in range(-700, 2200, 160):
                s = field.sample(float(x), float(y))
                bprof = field.building_profile(s)
                iprof = field.interior_profile(s, 22.0, 22.0)
                if s.wealth < 0.38 or s.seediness > 0.60:
                    checked += 1
                    self.assertFalse(bprof.allow_luxury_towers, f"Luxury tower allowed in poor/seedy zone: {s}")
                    self.assertFalse(bprof.allow_corporate_megatowers)
                    self.assertEqual(bprof.tower_part_ids, ())
                    for pid in bprof.part_ids:
                        self.assertNotIn(pid, LUXURY_CORPORATE_TOWER_PARTS, f"Luxury part {pid} leaked into seedy zone!")
                    self.assertNotIn("cdi2_interior_luxury_hotel_lobby_20m", iprof.candidate_archetype_ids)
        self.assertGreater(checked, 40, "Expected plenty of poor/seedy zones to audit")

    def test_hard_invariant_zero_rusty_catwalks_in_rich_plazas(self) -> None:
        field = self._build_metropolis_field(target_count=130)
        checked_rich = 0
        checked_ind = 0
        for x in range(-3600, 4000, 160):
            for y in range(-700, 2200, 160):
                s = field.sample(float(x), float(y))
                pprof = field.pathway_profile(s)
                lprof = field.prop_and_lighting_profile(s)
                if s.wealth > 0.70:
                    checked_rich += 1
                    self.assertFalse(pprof.allow_steel_catwalk, f"Steel catwalk allowed in rich plaza: {s}")
                    self.assertNotIn(pprof.walkway_part_id, RUSTY_INDUSTRIAL_CATWALK_PARTS)
                    self.assertEqual(pprof.elevated_walkway_style, "sleek_glass_skybridge")
                    if s.seediness < 0.25:
                        self.assertIn("mku_", lprof.forbidden_prop_prefixes)
                        for pp in lprof.street_props + lprof.overhead_props:
                            self.assertFalse(pp.startswith(GRUNGE_PROP_PREFIXES), f"Grunge prop {pp} leaked into rich plaza!")
                if s.industrial_density >= 0.72 and s.wealth < 0.45:
                    checked_ind += 1
                    bprof = field.building_profile(s)
                    self.assertTrue(pprof.allow_steel_catwalk)
                    self.assertTrue(pprof.catwalk_hidden_offset)
                    self.assertGreaterEqual(bprof.lot_open_yard_ratio, 0.20)
        self.assertGreater(checked_rich, 20)
        self.assertGreater(checked_ind, 20)

    def test_scalability_frontier_town_25_to_metropolis_140_and_performance(self) -> None:
        # 1. Compact 500 m frontier desert town (25 micro-neighborhoods, e.g. Kharis / Mos Karran scale)
        town_anchors = [
            DesignerAnchor("Oasis Souk", 0.0, 0.0, 90.0, "market_bazaar", 0.52, 0.34, 0.20, 0.88, 0.56),
            DesignerAnchor("Smuggler Dust-Alley", 180.0, -140.0, 80.0, "underworld_warren", 0.14, 0.88, 0.44, 0.62, 0.12),
            DesignerAnchor("Salvage Yards", -190.0, 120.0, 85.0, "industrial_cargo", 0.20, 0.58, 0.86, 0.32, 0.36),
        ]
        town = MicroNeighborhoodField.generate(
            bounds=(-250.0, 250.0, -250.0, 250.0),
            target_count=25,
            designer_anchors=town_anchors,
            seed=777,
            wealth_range=(0.08, 0.68),
            planet_style="arid_frontier",
        )
        self.assertEqual(len(town.cells), 25)
        self.assertEqual(len({c.name for c in town.cells}), 25, "Every neighborhood must have a unique name")
        # Arid frontier mode must NEVER emit skyscrapers regardless of wealth
        for c in town.cells:
            bp = town.building_profile(town.sample(c.x, c.y), planet_kit_mode="arid_frontier")
            self.assertFalse(bp.allow_luxury_towers)
            self.assertEqual(bp.tower_part_ids, ())

        # 2. Full 140-cell 10 km metropolis + 10,000 queries MUST run strictly in < 0.5 s!
        t0 = time.perf_counter()
        metro = self._build_metropolis_field(target_count=140)
        t_gen = time.perf_counter() - t0
        self.assertGreaterEqual(len(metro.cells), 130)
        self.assertEqual(len({c.name for c in metro.cells}), len(metro.cells))

        t1 = time.perf_counter()
        acc = 0.0
        for i in range(10_000):
            qx = -4200.0 + ((i * 73) % 8400)
            qy = -800.0 + ((i * 137) % 3300)
            acc += metro.sample(qx, qy).wealth
        t_q = time.perf_counter() - t1
        total_s = t_gen + t_q
        self.assertGreater(acc, 0.0)
        self.assertLess(total_s, 0.50, f"Too slow: gen={t_gen:.3f}s + 10k queries={t_q:.3f}s = {total_s:.3f}s (budget <0.50s)")

        # 3. Exact determinism with identical seed
        metro2 = self._build_metropolis_field(target_count=140)
        self.assertEqual(json.dumps(metro.to_dict(), sort_keys=True), json.dumps(metro2.to_dict(), sort_keys=True))

    def test_placement_audit_catches_and_clears_violations(self) -> None:
        field = self._build_metropolis_field(target_count=120)
        # Clean placements obeying field rules -> 0 violations
        clean = [
            ("mc6_corporate_ziggurat_440m", 0.0, 400.0, "arden_civic_limestone"),
            ("mkvm_enclosed_glass_skybridge_8m", -450.0, 500.0, "arden_civic_slate_tower"),
            ("cdi3_underworld_noodle_alley_block_24m", 2000.0, -150.0, "arden_shanty_working"),
            ("mkvm_open_mezzanine_catwalk_6m", 3600.0, -500.0, "arden_industrial_gritty"),
        ]
        rep_clean = field.audit_placements(clean)
        self.assertTrue(rep_clean["passed_all_hard_gates"])
        self.assertEqual(rep_clean["luxury_towers_in_seedy_zones"], 0)
        self.assertEqual(rep_clean["rusty_catwalks_in_rich_plazas"], 0)
        self.assertEqual(rep_clean["grunge_props_in_luxury_plazas"], 0)

        # Deliberately injected violations -> caught cleanly!
        dirty = [
            ("mc6_corporate_ziggurat_440m", 2000.0, -150.0, "arden_civic_limestone"),
            ("mku_rusted_fire_escape_landing_4m", 0.0, 400.0, "arden_industrial_gritty"),
            ("mku_alley_dumpster_compactor_3m", -450.0, 500.0, "arden_shanty_working"),
        ]
        rep_dirty = field.audit_placements(dirty)
        self.assertFalse(rep_dirty["passed_all_hard_gates"])
        self.assertEqual(rep_dirty["luxury_towers_in_seedy_zones"], 1)
        self.assertEqual(rep_dirty["rusty_catwalks_in_rich_plazas"], 1)
        self.assertEqual(rep_dirty["grunge_props_in_luxury_plazas"], 2)

    def test_all_profile_part_ids_exist_in_master_registry(self) -> None:
        if not REGISTRY_PATH.exists():
            self.skipTest("Registry file not present")
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        valid_ids = {p["id"] for k in reg.get("modular_kits", []) for p in k.get("parts", [])}
        field = self._build_metropolis_field(target_count=125)
        referenced: set[str] = set()
        for c in field.cells:
            s = field.sample(c.x, c.y)
            bp = field.building_profile(s)
            pp = field.pathway_profile(s)
            lp = field.prop_and_lighting_profile(s)
            ip_sm = field.interior_profile(s, 16.0, 16.0)
            ip_lg = field.interior_profile(s, 24.0, 24.0)
            referenced.update(bp.part_ids)
            referenced.update(bp.tower_part_ids)
            referenced.add(pp.walkway_part_id)
            referenced.add(pp.pavement_part_id)
            referenced.add(pp.stair_part_id)
            referenced.update(lp.street_props)
            referenced.update(lp.overhead_props)
            referenced.add(lp.lamp_part_id)
            referenced.update(ip_sm.candidate_archetype_ids)
            referenced.update(ip_lg.candidate_archetype_ids)
        missing = sorted(pid for pid in referenced if pid not in valid_ids)
        self.assertEqual(missing, [], f"MicroNeighborhoodField referenced unknown registry part IDs: {missing}")

    def test_valid_land_mask_and_far_field_stability(self) -> None:
        # Coastal peninsula mask: only land where y > 0 and inside radius 1200 m
        def _land(x: float, y: float) -> bool:
            return y > 0.0 and math.hypot(x, y - 500.0) <= 1000.0

        field = MicroNeighborhoodField.generate(
            bounds=(-1200.0, 1200.0, -400.0, 1600.0),
            target_count=40,
            seed=909,
            is_valid_land_fn=_land,
        )
        self.assertGreaterEqual(len(field.cells), 32)
        for c in field.cells:
            self.assertTrue(_land(c.x, c.y), f"Procedural cell spawned in water: {c}")

        # Far-field query well outside city perimeter must still return smooth valid [0, 1] knobs
        far = field.sample(5000.0, 5000.0)
        self.assertIn(far.macro_role, MACRO_ROLES)
        self.assertGreaterEqual(far.wealth, 0.0)
        self.assertLessEqual(far.wealth, 1.0)
        self.assertGreaterEqual(far.contributing_cells, 1)

    def test_interior_profile_matches_wealth_seediness_and_footprint(self) -> None:
        field = self._build_metropolis_field(target_count=120)
        s_rich = field.sample(0.0, 400.0)
        s_seedy = field.sample(2000.0, -150.0)
        s_ind = field.sample(3600.0, -500.0)

        ip_rich_lg = field.interior_profile(s_rich, 24.0, 22.0)
        ip_rich_sm = field.interior_profile(s_rich, 16.0, 14.0)
        ip_seedy = field.interior_profile(s_seedy, 18.0, 16.0)
        ip_ind = field.interior_profile(s_ind, 22.0, 20.0)

        self.assertEqual(ip_rich_lg.furnishing_wealth_tier, 3)
        self.assertEqual(ip_rich_lg.theme, "concord_pristine")
        self.assertIn("cdi2_interior_luxury_hotel_lobby_20m", ip_rich_lg.candidate_archetype_ids)
        self.assertEqual(ip_rich_sm.footprint_class, "medium")

        self.assertEqual(ip_seedy.furnishing_wealth_tier, 1)
        self.assertEqual(ip_seedy.theme, "underworld_grunge")
        self.assertIn("cdi3_interior_blackmarket_smuggler_den_18m", ip_seedy.candidate_archetype_ids)
        self.assertGreater(ip_seedy.grunge_overlay_ratio, ip_rich_lg.grunge_overlay_ratio + 0.40)

        self.assertEqual(ip_ind.theme, "foundry_industrial")
        self.assertIn("cdi2_interior_ship_parts_garage_20m", ip_ind.candidate_archetype_ids)
        self.assertGreater(ip_rich_lg.lighting_kelvin, ip_seedy.lighting_kelvin + 900)


if __name__ == "__main__":
    unittest.main()
