#!/usr/bin/env python3
"""Comprehensive Automated Tests for Port Meridian V4 Generalizable Multi-Layer City Generator.

`Tools/tests/test_meridian_citygen_v4.py`

Independently verifies every V4 architectural invariant:
  1. Bug #1 Fix: ZERO protruding giant beige building slabs (`urb_city_block_plinth_48m`,
     `gw_concrete_terrace_pad_24m/12m`) in dense urban cores.
  2. Bug #2 Fix: ZERO misaligned covered bus-stop benches, shelters, or street furniture
     (`yaw_err <= 1.0 deg` across all 6,400+ curb-adjacent props).
  3. Upgrade #1: 100% graph-connected L_-1 Below-Floor Subway/Metro network (S1 Ring + S2 Express),
     street entrance portals, L_-1 <-> L_0 <-> L_1 vertical transfer cores, 0 orphaned stations/portals,
     0 elevated rail stubs, and 0 unmapped `sub_*` UE material slots.
  4. Upgrade #2: Connected multi-hop L_1/L_2 Elevated Skypath network (`>= 30` multi-hop clusters,
     `>= 10` sky-loops/cycles, `0` unanchored bridges).
  5. Upgrade #3: Non-uniform organic alleys (`>= 5` distinct topologies, `>= 4` vibe variants,
     varied lengths from <= 24 m short cuts to >= 50 m dog-legs).
  6. Strict UE 5.8 budgets, 0 bare voids, 0 cliff dead ends, and Mos Karran 100% untouched.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MERIDIAN_JSON = REPO_ROOT / "Content" / "Places" / "meridian_v2.json"
SUBWAY_MANIFEST = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "urban_subway_network_kit" / "urban_subway_network_kit_manifest.json"

for p in (str(REPO_ROOT / "Tools" / "sites"), str(REPO_ROOT / "Tools" / "sites" / "city_gen"), str(REPO_ROOT / "Tools" / "unreal")):
    if p not in sys.path:
        sys.path.insert(0, p)

import arden_meridian_city_builder as am  # noqa: E402
from street_curb_aligner import audit_street_furniture_alignment  # noqa: E402
import import_modular_kits as imk  # noqa: E402


class TestMeridianCityGenV4(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = json.loads(MERIDIAN_JSON.read_text(encoding="utf-8"))
        cls.pt = cls.doc["block_part_ids"]
        cls.insts = cls.doc["instances"]

    def test_01_zero_protruding_beige_slabs_in_urban_core(self) -> None:
        protruding = []
        for r in self.insts:
            pid = self.pt[int(r[0])]
            if pid not in ("urb_city_block_plinth_48m", "gw_concrete_terrace_pad_24m", "gw_concrete_terrace_pad_12m"):
                continue
            x, y, z = float(r[2]), float(r[3]), float(r[4])
            sc = float(r[8]) if len(r) >= 9 else 1.0
            tz = am.meridian_terrace_z(x, y)
            is_rooftop = (z > tz + 5.0) or (sc < 0.72)
            if (
                (not is_rooftop)
                and am.urban_density(x, y) >= 0.48
                and (not am.in_capitol_hero_zone(x, y))
                and (not am.in_east_starport_apron(x, y))
                and (not am.is_water(x, y, shore_margin=10.0, river_margin=10.0))
            ):
                protruding.append((pid, round(x, 1), round(y, 1), round(z, 1)))
        self.assertEqual(len(protruding), 0, f"Found protruding beige slabs in urban core: {protruding[:8]}")

    def test_02_zero_misaligned_bus_stops_and_street_furniture(self) -> None:
        audit = audit_street_furniture_alignment(self.insts, self.pt, max_yaw_err_deg=1.0)
        self.assertGreaterEqual(audit["total_bus_stops_audited"], 500)
        self.assertEqual(
            audit["misaligned_bus_stops"], 0,
            f"Found misaligned bus stops (>1 deg): {audit['bad_samples']}",
        )
        self.assertLessEqual(audit["max_bus_stop_yaw_err_deg"], 1.0)
        self.assertEqual(
            audit["misaligned_street_furniture"], 0,
            f"Found misaligned roadside furniture (>1 deg): {audit['bad_samples']}",
        )
        self.assertTrue(audit["passed"])

    def test_03_connected_below_floor_subway_and_multilayer_transit(self) -> None:
        tr = self.doc["transit_network"]
        sa = tr.get("subway_audit") or {}
        self.assertGreaterEqual(sa.get("total_lines", 0), 2)
        self.assertGreaterEqual(sa.get("total_stations", 0), 10)
        self.assertGreaterEqual(sa.get("total_tunnel_segments", 0), 400)
        self.assertGreaterEqual(sa.get("total_entrance_portals", 0), 10)
        self.assertGreaterEqual(sa.get("total_vertical_transfer_cores", 0), 5)
        self.assertEqual(sa.get("global_connected_components"), 1)
        self.assertEqual(sa.get("orphaned_stations"), 0)
        self.assertEqual(sa.get("orphaned_portals"), 0)
        self.assertTrue(sa.get("all_lines_single_component"))
        for lid, linfo in (sa.get("lines") or {}).items():
            self.assertEqual(linfo["connected_components"], 1, f"Subway line {lid} fragmented!")

        # Independently verify physical subway meshes exist in instances & all sub_* material slots map cleanly
        sub_tunnels = sum(1 for r in self.insts if self.pt[int(r[0])] == "sub_tunnel_tube_32m")
        sub_stations = sum(1 for r in self.insts if self.pt[int(r[0])] == "sub_station_concourse_32m")
        sub_portals = sum(1 for r in self.insts if self.pt[int(r[0])] == "sub_entrance_portal_12m")
        sub_cores = sum(1 for r in self.insts if self.pt[int(r[0])] == "sub_vertical_transfer_core_12m")
        self.assertGreaterEqual(sub_tunnels, 400)
        self.assertGreaterEqual(sub_stations, 10)
        self.assertGreaterEqual(sub_portals, 10)
        self.assertGreaterEqual(sub_cores, 5)

        self.assertTrue(SUBWAY_MANIFEST.is_file())
        mf = json.loads(SUBWAY_MANIFEST.read_text(encoding="utf-8"))
        for part in mf["parts"]:
            for slot in part["material_slots"]:
                mi = imk.resolve_material_instance_path(slot, culture="urban_subway_network_kit", default_mi=imk.UNMAPPED_SENTINEL)
                self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"Subway slot '{slot}' fell back to unmapped!")
                self.assertTrue(mi.startswith("/Game/Materials/"), f"Unmapped subway slot {slot} -> {mi}")

    def test_04_connected_multi_hop_elevated_skypath_network(self) -> None:
        sk = self.doc.get("skypath_network_report") or {}
        self.assertGreaterEqual(sk.get("total_skypath_spans", 0), 200)
        self.assertGreaterEqual(sk.get("l1_spans", 0), 180)
        self.assertGreaterEqual(sk.get("l2_spans", 0), 10)
        self.assertGreaterEqual(sk.get("multi_hop_clusters_ge3", 0), 30)
        self.assertGreaterEqual(sk.get("largest_cluster_buildings", 0), 10)
        self.assertGreaterEqual(sk.get("sky_loops_cycles_formed", 0), 10)
        self.assertEqual(self.doc["v11_skybridge_audit"]["unanchored_skybridges"], 0)

    def test_05_nonuniform_organic_alley_diversity_and_vibes(self) -> None:
        pa = self.doc.get("procedural_alleys_summary") or {}
        topos = pa.get("topology_counts") or {}
        vibes = pa.get("vibe_counts") or {}
        samps = pa.get("topology_samples") or {}
        self.assertGreaterEqual(len(topos), 5, f"Expected >=5 distinct alley topologies, got {topos}")
        for req in ("dogleg_z", "l_corner", "t_junction_branch", "micro_courtyard_pass", "short_cut"):
            self.assertGreater(topos.get(req, 0), 10, f"Too few '{req}' alleys: {topos}")
        self.assertGreaterEqual(len(vibes), 4, f"Expected >=4 alley vibes, got {vibes}")
        lengths = [s["length_m"] for arr in samps.values() for s in arr]
        self.assertLessEqual(min(lengths), 24.0, "Missing short cut alleys <= 24 m!")
        self.assertGreaterEqual(max(lengths), 50.0, "Missing long dog-leg alleys >= 50 m!")

    def test_06_ue58_budgets_zero_voids_and_mos_karran_untouched(self) -> None:
        self.assertLessEqual(len(self.insts), 65000)
        self.assertLessEqual(MERIDIAN_JSON.stat().st_size, 15 * 1024 * 1024)
        sr = self.doc["meridian_seam_solver_report"]
        self.assertEqual(sr["bare_void_audit"]["after_conforming_seam_bare_m2"], 0.0)
        self.assertEqual(sr["road_network_audit"]["after_unresolved_cliff_stubs"], 0)
        self.assertEqual(sr["flat_terrace_audit"]["tilted_plaza_deck_tris"], 0)

        res = subprocess.run(
            ["git", "diff", "Tools/sites/kharis_mos_karran_builder.py"],
            cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
        )
        self.assertEqual(res.stdout.strip(), "", "Mos Karran builder must remain 100% untouched!")

    def test_07_zero_dangling_side_street_ends_citywide(self) -> None:
        from city_gen.urban_lot_and_road_validator import audit_dangling_streets_standalone
        rep = audit_dangling_streets_standalone(self.insts, self.pt)
        self.assertEqual(
            rep["dangling_ends"], 0,
            f"Found raw dangling urb_side_street_24m ends leading to nothing: {rep['samples']}"
        )
        dsa = self.doc.get("dangling_street_audit") or {}
        self.assertTrue(dsa.get("passed", False), f"dangling_street_audit failed: {dsa}")
        self.assertEqual(dsa.get("after_dangling_ends", -1), 0)

    def test_08_minimal_empty_urban_core_48m_voids(self) -> None:
        ev = self.doc.get("empty_urban_void_audit") or {}
        self.assertEqual(
            ev.get("panel1_downtown_empty_cells", 999), 0,
            f"Panel 1 Downtown still has empty 48m grey voids: {ev}"
        )
        self.assertLessEqual(
            ev.get("empty_48m_urban_cells", 999), 10,
            f"Too many empty 48m urban-core dead zones remaining (baseline was 314): {ev}"
        )
        vl = self.doc.get("vacant_lot_infill_report") or {}
        self.assertGreaterEqual(vl.get("new_vacant_lot_buildings", 0), 250)

    def test_09_zero_dangling_midair_viaduct_ends(self) -> None:
        from city_gen.urban_lot_and_road_validator import audit_dangling_viaducts_standalone
        rep = audit_dangling_viaducts_standalone(self.insts, self.pt)
        self.assertEqual(
            rep["dangling_viaduct_ends"], 0,
            f"Found elevated highway/maglev viaduct ends hanging in mid-air: {rep['samples']}"
        )
        dva = self.doc.get("dangling_viaduct_audit") or {}
        self.assertTrue(dva.get("passed", False), f"dangling_viaduct_audit failed: {dva}")
        self.assertEqual(dva.get("after_dangling_viaduct_ends", -1), 0)

    def test_10_zero_alley_on_alley_overlaps(self) -> None:
        from city_gen.urban_lot_and_road_validator import _make_obb, _obbs_overlap_2d
        # 1) Assert ZERO overlapping `urb_back_alley_16m` prefab pairs city-wide
        alleys = []
        for row in self.insts:
            if self.pt[int(row[0])] == "urb_back_alley_16m":
                sc = float(row[8]) if len(row) >= 9 else 1.0
                alleys.append((float(row[2]), float(row[3]), float(row[4]), _make_obb(float(row[2]), float(row[3]), 7.8 * sc, 2.9 * sc, float(row[5]), float(row[4]), "alley")))
        aa_overlaps = 0
        for i in range(len(alleys)):
            xi, yi, zi, oi = alleys[i]
            for j in range(i + 1, len(alleys)):
                xj, yj, zj, oj = alleys[j]
                if abs(zi - zj) > 3.5 or (xi - xj) ** 2 + (yi - yj) ** 2 > 22.0 ** 2:
                    continue
                if _obbs_overlap_2d(oi, oj, pad=-0.35):
                    aa_overlaps += 1
        self.assertEqual(aa_overlaps, 0, f"Found {aa_overlaps} overlapping urb_back_alley_16m prefabs!")

        # 2) Assert ZERO seam-solver curved road connectors overlapping ANY urb_back_alley_16m prefab!
        seam_spec_path = REPO_ROOT / "Content" / "Data" / "World" / "meridian_seam_geometry.json"
        self.assertTrue(seam_spec_path.exists(), "Missing meridian_seam_geometry.json")
        sg = json.loads(seam_spec_path.read_text(encoding="utf-8"))
        conn_overlaps = []
        for ch in sg.get("chunks", []):
            ox, oy, oz = ch["origin"]
            for c in ch.get("connectors", []):
                samps = c.get("samples") or []
                hit = False
                for k in range(len(samps) - 1):
                    p0, p1 = samps[k], samps[k + 1]
                    mx = 0.5 * (p0[0] + p1[0]) + ox
                    my = 0.5 * (p0[1] + p1[1]) + oy
                    mz = 0.5 * (p0[2] + p1[2]) + oz
                    slen = max(0.4, math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
                    sw = max(1.0, 0.5 * (p0[3] + p1[3]))
                    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
                    cobb = _make_obb(mx, my, 0.5 * slen, sw, ang, mz, "conn")
                    for xi, yi, zi, oi in alleys:
                        if abs(zi - mz) > 3.5 or (xi - mx) ** 2 + (yi - my) ** 2 > 24.0 ** 2:
                            continue
                        if _obbs_overlap_2d(cobb, oi, pad=-0.40):
                            hit = True
                            break
                    if hit:
                        break
                if hit:
                    conn_overlaps.append((ch["chunk_id"], c["id"], c["kind"]))
        self.assertEqual(len(conn_overlaps), 0, f"Found {len(conn_overlaps)} seam connectors overlapping alleys: {conn_overlaps[:8]}")

    def test_11_residual_lot_plazas_covered(self) -> None:
        sr = self.doc.get("meridian_seam_solver_report") or {}
        rla = sr.get("residual_lot_plaza_audit") or {}
        self.assertEqual(rla.get("unstyled_bare_dark_grey_residual_area_m2", 999.0), 0.0, f"Residual bare dark grey area remains: {rla}")
        self.assertGreaterEqual(rla.get("limestone_border_edges", 0), 2000, f"Too few limestone residual borders: {rla}")
        self.assertGreaterEqual(rla.get("linear_planter_troughs", 0), 400, f"Too few linear planter troughs: {rla}")
        self.assertGreaterEqual(rla.get("integrated_benches", 0), 300, f"Too few integrated benches: {rla}")
        self.assertGreaterEqual(rla.get("illuminated_bollards", 0), 800, f"Too few illuminated bollards: {rla}")
        self.assertGreaterEqual(rla.get("panel1_downtown_troughs", 0), 1, f"Panel 1 Downtown residual lots missing planter troughs: {rla}")
        self.assertGreaterEqual(rla.get("panel3_highway_flank_troughs", 0) + rla.get("panel3_highway_flank_benches", 0), 1, f"Panel 3 highway flank missing residual courtyard dressing: {rla}")


if __name__ == "__main__":
    unittest.main()
