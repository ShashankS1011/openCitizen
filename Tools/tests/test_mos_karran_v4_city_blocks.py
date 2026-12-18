#!/usr/bin/env python3
"""Unit tests for Mos Karran V4 Dense Walled Medina Packing, Zero Bare Collars & Living Gate Outskirts.

Verifies every structural & visual realism invariant of `Content/Places/mos_karran_v2.json` (`mos_karran_v4`):
  1. Schema & strict QA pass (`version == "mos_karran_v4"`, `passed == True`, `NaNs == 0`, `100%` GLB res).
  2. Dense inside-wall city-block packing (`>= 91%` 10 m-cell built/wall coverage, empty non-dock cells `< 1.5%`,
     largest completely empty non-dock pocket `<= 400 m²` — eliminating V3's 8,100 m² freight sprawl & bare collars!).
  3. All-24-edge interior Wall-Ring facing rows (`>= 100` facing buildings) + organic void infill (`>= 300` buildings).
  4. Living outer-gate caravan encampments & smuggler outskirts outside ALL 6 city gates (`>= 50` outskirt props/structures).
  5. Strict Kharis Frontier Laws: ZERO trams, rail viaducts, glass skyscrapers, road cars, or Arden glass meshes!
  6. 100% single-component BFS walkability across all streets, alleys, pads, NPC spots, and all 6 gates (outside -> inside).
  7. 36-cell seamless wealth/seediness micro-neighborhood field spanning merchant, working & seedy warren tiers.
  8. `preview_kharis_mos_karran.py` syntax validity & 16-view audit spec completeness.

Usage:
    python3 -m unittest Tools/tests/test_mos_karran_v4_city_blocks.py -v
"""

from __future__ import annotations

import ast
import json
import math
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SITE_JSON = REPO_ROOT / "Content" / "Places" / "mos_karran_v2.json"
PREVIEW_PY = REPO_ROOT / "Tools" / "blender" / "loc_kit" / "preview_kharis_mos_karran.py"

FORBIDDEN_MODERN_TOKENS = (
    "tram",
    "viaduct",
    "skyscraper",
    "monorail",
    "maglev",
    "magrail",
    "subway",
    "skybridge",
    "skywalk",
    "escalator",
    "glass_tower",
    "glass_lift",
    "glass_turbolift",
    "hovercar",
    "road_car",
    "arden_",
)


class TestMosKarranV4CityBlocks(unittest.TestCase):
    doc: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = json.loads(SITE_JSON.read_text(encoding="utf-8"))

    def test_01_schema_version_and_validation_gate(self) -> None:
        self.assertEqual(self.doc.get("version"), "mos_karran_v4")
        v = self.doc["validation"]
        self.assertTrue(v["passed"], f"Mos Karran V4 validation failed: {v}")
        self.assertEqual(v["nan_or_inf_values"], 0)
        self.assertEqual(v["missing_glbs"], [])
        self.assertEqual(v["forbidden_assets_used"], [])
        self.assertAlmostEqual(v["mesh_resolution_pct"], 100.0, places=2)

    def test_02_dense_inside_wall_block_packing_and_zero_giant_voids(self) -> None:
        c = self.doc["counts"]
        self.assertGreaterEqual(c["total_buildings"], 2300)
        self.assertGreaterEqual(c["wall_ring_facing_buildings"], 100)
        self.assertGreaterEqual(c["void_infill_buildings"], 300)
        self.assertGreaterEqual(c["interior_built_density_pct"], 90.0)
        self.assertLessEqual(c["largest_empty_non_dock_void_m2"], 600)

        # Independent 10 m-cell spatial verification directly from raw HISM instances!
        part_ids = self.doc["block_part_ids"]
        insts = self.doc["instances"]
        cell = 10.0
        wall_pts: list[tuple[float, float]] = []
        bldg_or_wall: set[tuple[int, int]] = set()
        any_occ: set[tuple[int, int]] = set()

        for row in insts:
            bn = part_ids[row[0]].lower()
            x, y = float(row[2]), float(row[3])
            cc = (int(math.floor(x / cell)), int(math.floor(y / cell)))
            any_occ.add(cc)
            if "kwg_" in bn or "bastion" in bn:
                wall_pts.append((x, y))
                bldg_or_wall.add(cc)
            elif any(
                k in bn
                for k in (
                    "dome", "house", "shanty", "adobe", "tower", "cantina",
                    "cdi", "sh2_", "sh3_", "fs_wall", "fs_roof", "fs_curved",
                    "fs_foundation", "fs_corner",
                )
            ):
                bldg_or_wall.add(cc)

        wcx = sum(p[0] for p in wall_pts) / len(wall_pts)
        wcy = sum(p[1] for p in wall_pts) / len(wall_pts)
        bins = 72
        bin_r = [9999.0] * bins
        for x, y in wall_pts:
            bi = int(((math.atan2(y - wcy, x - wcx) + math.pi) / math.tau) * bins) % bins
            bin_r[bi] = min(bin_r[bi], math.hypot(x - wcx, y - wcy))

        docks = [(p["centre"][0], p["centre"][1], p["radius_m"]) for p in self.doc["pads"]]
        total_in = 0
        built_in = 0
        empty_non_dock: set[tuple[int, int]] = set()
        for cx in range(-50, 52):
            for cy in range(-45, 45):
                px, py = (cx + 0.5) * cell, (cy + 0.5) * cell
                bi = int(((math.atan2(py - wcy, px - wcx) + math.pi) / math.tau) * bins) % bins
                if math.hypot(px - wcx, py - wcy) >= bin_r[bi] - 8.0:
                    continue
                total_in += 1
                if (cx, cy) in bldg_or_wall:
                    built_in += 1
                    continue
                if any(math.hypot(px - dx, py - dy) < dr + 4.0 for dx, dy, dr in docks):
                    continue
                if (cx, cy) not in any_occ:
                    empty_non_dock.add((cx, cy))

        built_pct = 100.0 * built_in / max(1, total_in)
        empty_pct = 100.0 * len(empty_non_dock) / max(1, total_in)
        self.assertGreaterEqual(built_pct, 91.0, f"Built coverage {built_pct:.1f}% below 91%!")
        self.assertLessEqual(empty_pct, 1.5, f"Empty non-dock coverage {empty_pct:.1f}% above 1.5%!")

        # Largest connected completely-empty non-dock pocket must be <= 400 m²
        vis: set[tuple[int, int]] = set()
        max_blob = 0
        for c0 in empty_non_dock:
            if c0 in vis:
                continue
            st = [c0]
            vis.add(c0)
            sz = 0
            while st:
                u = st.pop()
                sz += 1
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nc = (u[0] + dx, u[1] + dy)
                    if nc in empty_non_dock and nc not in vis:
                        vis.add(nc)
                        st.append(nc)
            max_blob = max(max_blob, sz)
        self.assertLessEqual(max_blob * 100, 400, f"Largest empty non-dock void {max_blob * 100} m² > 400 m²!")

    def test_03_living_gate_outskirts_and_24_bastion_wall(self) -> None:
        w = self.doc["fortified_perimeter_wall"]
        self.assertTrue(w["continuous_ring"])
        self.assertEqual(w["gates_count"], 6)
        self.assertEqual(w["corner_bastions"], 24)
        self.assertGreaterEqual(w["wall_attached_buildings_total"], 70)
        self.assertGreaterEqual(self.doc["counts"]["outer_gate_outskirt_props"], 55)

    def test_04_strict_kharis_zero_modern_laws(self) -> None:
        tn = self.doc["transit_network"]
        self.assertFalse(tn["enabled"])
        self.assertEqual(tn["trams"], 0)
        self.assertEqual(tn["viaducts"], 0)
        self.assertEqual(tn["modern_glass_towers"], 0)
        self.assertEqual(tn["road_cars"], 0)
        for pid in self.doc["block_part_ids"]:
            pl = pid.lower()
            for tok in FORBIDDEN_MODERN_TOKENS:
                self.assertNotIn(tok, pl, f"Forbidden modern token '{tok}' found in Mos Karran part '{pid}'!")

    def test_05_100_percent_bfs_walkability_including_all_6_gates(self) -> None:
        wd = self.doc["validation"]["walk_graph_details"]
        self.assertTrue(wd["all_walks_in_one_net"])
        self.assertAlmostEqual(wd["walkability_pct"], 100.0, places=1)
        self.assertTrue(wd["all_spots_reachable"])
        self.assertTrue(wd["all_pads_reachable"])
        self.assertTrue(wd["all_gates_reachable"])
        self.assertEqual(wd["gates_outside_to_inside_reached"], 6)

    def test_06_micro_neighborhood_36_cells_and_three_tiers(self) -> None:
        mf = self.doc["micro_neighborhood_field"]
        self.assertEqual(mf["cell_count"], 36)
        tiers = mf["building_wealth_tier_breakdown"]
        self.assertGreaterEqual(tiers["merchant_prosperous"], 350)
        self.assertGreaterEqual(tiers["working_frontier"], 800)
        self.assertGreaterEqual(tiers["seedy_warren"], 350)

    def test_07_enterables_cover_all_7_districts(self) -> None:
        self.assertEqual(len(self.doc["districts"]), 7)
        for d in self.doc["districts"]:
            self.assertGreater(d["enterables"], 0, f"District {d['id']} has 0 enterables!")
            self.assertGreater(d["buildings"], 80, f"District {d['id']} too sparse ({d['buildings']} bldgs)!")

    def test_08_preview_script_ast_and_audit16_support(self) -> None:
        src = PREVIEW_PY.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(PREVIEW_PY))
        fn_names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        self.assertIn("build_v4_audit_16_shot_specs", fn_names)
        self.assertIn("build_v4_alleys_4up_shot_specs", fn_names)
        self.assertIn("compose_v4_grid_sheet", fn_names)
        self.assertIn("--audit-16", src)
        self.assertIn("--mode", src)
        self.assertIn("mk_v4_sheet_alleys_4up.jpg", src)

    def test_09_rooftop_trails_dogleg_alleys_courtyards_and_dune_skirts(self) -> None:
        c = self.doc["counts"]
        rt = self.doc["rooftop_trails"]
        self.assertGreaterEqual(rt["total_trails"], 6)
        self.assertGreaterEqual(rt["total_length_m"], 450.0)
        self.assertGreaterEqual(rt["mudbrick_arch_bridges"], 4)
        self.assertEqual(rt["steel_skybridges"], 0)
        self.assertGreaterEqual(c["exterior_rooftop_stairs"], 85)

        # Verify elevated rooftop_trail, rooftop_stair, and multi-waypoint dogleg_alley paths exist in walk_paths
        rt_walks = [w for w in self.doc["walk_paths"] if w.get("layer") == "rooftop_trail"]
        st_walks = [w for w in self.doc["walk_paths"] if w.get("layer") == "rooftop_stair"]
        dl_walks = [w for w in self.doc["walk_paths"] if w.get("layer") == "dogleg_alley"]
        self.assertGreaterEqual(len(rt_walks), 10)
        self.assertGreaterEqual(len(st_walks), 10)
        self.assertGreaterEqual(len(dl_walks), 12)
        for dl in dl_walks:
            self.assertGreaterEqual(len(dl["points"]), 3, f"Dog-leg alley {dl['name']} must bend (>=3 waypoints)!")

        # Verify Shaded Oasis Cistern Courtyards + Hidden Smuggler Courtyard + Sunlit Cantina
        courts = self.doc["oasis_and_smuggler_courtyards"]
        oasis_c = [x for x in courts if x["kind"] == "shaded_oasis_cistern_courtyard"]
        smug_c = [x for x in courts if x["kind"] == "hidden_smuggler_courtyard"]
        self.assertGreaterEqual(len(oasis_c), 3)
        self.assertGreaterEqual(len(smug_c), 1)
        self.assertTrue(any(x.get("has_sunlit_cantina") for x in oasis_c))

        # Verify seamless desert dune glacis skirts wrap the fortified perimeter wall
        self.assertGreaterEqual(self.doc["fortified_perimeter_wall"]["outer_dune_glacis_berms"], 90)

    def test_10_alleys_camera_anchors_valid_and_clear(self) -> None:
        anchors = self.doc.get("alleys_camera_anchors") or {}
        required_keys = (
            "shaded_souk_lane",
            "rooftop_terrace_trail",
            "hidden_smuggler_courtyard",
            "sunlit_dome_cantina",
        )
        for key in required_keys:
            self.assertIn(key, anchors, f"Missing alleys camera anchor '{key}'")
            cam = anchors[key]
            eye, tgt = cam["eye"], cam["target"]
            self.assertEqual(len(eye), 3)
            self.assertEqual(len(tgt), 3)
            for v in (*eye, *tgt):
                self.assertFalse(math.isnan(float(v)) or math.isinf(float(v)))
            dist = math.hypot(tgt[0] - eye[0], tgt[1] - eye[1], tgt[2] - eye[2])
            self.assertGreaterEqual(dist, 12.0, f"Camera '{key}' eye-to-target too short ({dist:.1f} m)")
            self.assertLessEqual(dist, 90.0, f"Camera '{key}' eye-to-target too far ({dist:.1f} m)")
        # Rooftop trail camera must actually stand elevated above street ground (Z >= 12.0 m in Old Medina!)
        self.assertGreaterEqual(anchors["rooftop_terrace_trail"]["eye"][2], 12.0)


if __name__ == "__main__":
    unittest.main()
