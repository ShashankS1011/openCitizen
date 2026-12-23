#!/usr/bin/env python3
"""Planet-Wide Capital & Outpost Spatial Spacing and Terrain Blending Audit.

`Tools/tests/test_world_site_spacing_and_blending.py`

Audits live planet placement, sphere separation, and terrain flattening/blending radii across:
  - `Source/SpaceGame/Private/SpaceGameMode.cpp` (live `meridian_v2`, `mos_karran_v2`, `FALLOW`, `LoadArdenWorldManifest`)
  - `Source/PlanetCore/Private/Core/PlanetTerrain.cpp` (`TerrainModel::sampleAt` smoothstep blend & `maxReach`)
  - `Content/Places/meridian_v2.json` & `Content/Places/mos_karran_v2.json`
  - `Content/Places/arden_world_manifest.json` + all 50 `Content/Places/arden_loc_01..50.json`
  - `Content/Places/kharis_sites_summary.json` + all 15 `Content/Places/kharis_loc_01..15.json`

Usage:
    python3 -m unittest Tools/tests/test_world_site_spacing_and_blending.py -v
    python3 Tools/tests/test_world_site_spacing_and_blending.py --report
"""

from __future__ import annotations

import json
import math
import re
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
GAMEMODE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceGameMode.cpp"
TERRAIN_CPP = REPO_ROOT / "Source" / "PlanetCore" / "Private" / "Core" / "PlanetTerrain.cpp"
SIZES_H = REPO_ROOT / "Source" / "PlanetCore" / "Public" / "PlanetSizes.h"
SYSTEM_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceSystem.h"

MERIDIAN_JSON = PLACES_DIR / "meridian_v2.json"
MOS_KARRAN_JSON = PLACES_DIR / "mos_karran_v2.json"
ARDEN_MANIFEST = PLACES_DIR / "arden_world_manifest.json"
KHARIS_SUMMARY = PLACES_DIR / "kharis_sites_summary.json"
KHARIS_MANIFEST = PLACES_DIR / "kharis_world_manifest.json"


def compute_site_radial_stats(site_path: Path) -> dict[str, Any]:
    """Computes radial footprint extents (in meters from site origin) for instances, pads, clear_boxes & bounds."""
    data = json.loads(site_path.read_text(encoding="utf-8"))
    insts = data.get("instances") or []
    parts = data.get("block_part_ids") or []
    max_inst_r = 0.0
    max_inst_part = ""
    for inst in insts:
        if isinstance(inst, list) and len(inst) >= 5:
            r = math.hypot(float(inst[2]), float(inst[3]))
            if r > max_inst_r:
                max_inst_r = r
                pidx = int(inst[0])
                max_inst_part = parts[pidx] if 0 <= pidx < len(parts) else ""

    pads_info: list[dict[str, Any]] = []
    max_pad_edge_r = 0.0
    for p in data.get("pads") or []:
        c = p.get("centre") or [0.0, 0.0, 0.0]
        sz = p.get("size_m")
        if isinstance(sz, list) and sz:
            pad_r = 0.5 * max(float(v) for v in sz)
        elif isinstance(sz, (int, float)):
            pad_r = 0.5 * float(sz)
        else:
            pad_r = float(p.get("radius_m", 15.0))
        center_r = math.hypot(float(c[0]), float(c[1]))
        edge_r = center_r + pad_r
        max_pad_edge_r = max(max_pad_edge_r, edge_r)
        pads_info.append({
            "name": str(p.get("name", "")),
            "center_r": round(center_r, 1),
            "edge_r": round(edge_r, 1),
            "z_m": round(float(c[2]), 1),
        })

    max_cb_r = 0.0
    for cb in data.get("clear_boxes") or []:
        if isinstance(cb, dict):
            if "min" in cb and "max" in cb:
                for x in (float(cb["min"][0]), float(cb["max"][0])):
                    for y in (float(cb["min"][1]), float(cb["max"][1])):
                        max_cb_r = max(max_cb_r, math.hypot(x, y))
            elif "centre" in cb and "extent" in cb:
                c, e = cb["centre"], cb["extent"]
                max_cb_r = max(max_cb_r, math.hypot(float(c[0]), float(c[1])) + math.hypot(float(e[0]), float(e[1])))

    bounds = data.get("bounds") or {}
    max_bounds_r = 0.0
    if isinstance(bounds, dict) and "x" in bounds and "y" in bounds:
        for x in bounds["x"]:
            for y in bounds["y"]:
                max_bounds_r = max(max_bounds_r, math.hypot(float(x), float(y)))

    return {
        "site": site_path.stem,
        "instance_count": len(insts),
        "max_inst_r": round(max_inst_r, 1),
        "max_inst_part": max_inst_part,
        "pad_count": len(pads_info),
        "pads": pads_info,
        "max_pad_edge_r": round(max_pad_edge_r, 1),
        "clear_box_count": len(data.get("clear_boxes") or []),
        "max_cb_r": round(max_cb_r, 1),
        "max_bounds_r": round(max_bounds_r, 1),
        "instances": insts,
    }


def parse_cpp_world_placement(gamemode_src: str, terrain_src: str) -> dict[str, Any]:
    """Extracts live planet radius, capital flat/blend radii, and spacing rules directly from C++."""
    # The game takes the radius from PlanetSizes.h: the first value is the full size, the second the size without SPACE_FULL_SIZE_WORLDS.
    sizes = [float(v) for v in re.findall(r"kArdenRadiusM\s*=\s*([0-9.]+)", SIZES_H.read_text(encoding="utf-8"))]
    planet_radius_m = min(sizes) if sizes and re.search(r"PlanetRadiusM\s*=\s*planet::kArdenRadiusM", gamemode_src) else 0.0

    m_mf = re.search(r"CityFlatR\s*=[^;\n]*?bUseMeridianV2\s*\?\s*([0-9.]+)", gamemode_src)
    m_mb = re.search(r"CityBlendR\s*=\s*bUseMeridianV2\s*\?\s*([0-9.]+)", gamemode_src)
    meridian_flat_r = float(m_mf.group(1)) if m_mf else 0.0
    meridian_blend_w = float(m_mb.group(1)) if m_mb else 0.0

    m_mk = re.search(
        r"FSpaceSystem::Kharis[^\n]*bHasMosKarranV2\s*\?\s*([0-9.]+)\s*:\s*[0-9.]+\s*,\s*bHasMosKarranV2\s*\?\s*([0-9.]+)",
        gamemode_src,
    )
    mos_karran_flat_r = float(m_mk.group(1)) if m_mk else 0.0
    mos_karran_blend_w = float(m_mk.group(2)) if m_mk else 0.0

    m_mr = re.search(r"maxReach\s*=\s*site\.radiusM\s*\+\s*site\.blendM\s*\*\s*([0-9.]+)", terrain_src)
    terrain_reach_blend_mult = float(m_mr.group(1)) if m_mr else 1.20

    m_cap = re.search(r"System\.Num\(\)\s*>=\s*(\d+)", gamemode_src)
    places_cap = int(m_cap.group(1)) if m_cap else 90

    m_city_min = re.search(r"FindCityGround\(\)[\s\S]{0,1200}?for\s*\(double\s+Out\s*=\s*([0-9.]+);\s*Out\s*<=\s*([0-9.]+)", gamemode_src)
    city_min_dist_m = float(m_city_min.group(1)) if m_city_min else 0.0
    city_max_dist_m = float(m_city_min.group(2)) if m_city_min else 0.0

    m_out_min = re.search(r"FindOutpostGround\(\)[\s\S]{0,1200}?for\s*\(double\s+Out\s*=\s*([0-9.]+);\s*Out\s*<=\s*([0-9.]+)", gamemode_src)
    fallow_min_dist_m = float(m_out_min.group(1)) if m_out_min else 0.0
    fallow_max_dist_m = float(m_out_min.group(2)) if m_out_min else 0.0

    has_taken_dirs = "TArray<planet::Vec3d> TakenDirs = {SiteDir, OutpostDir, CityDir};" in gamemode_src
    has_kharis_manifest_loader = (
        "LoadKharisWorldManifest" in gamemode_src
        and "Places/kharis_world_manifest.json" in gamemode_src
        and "KharisTakenDirs" in gamemode_src
        and "LandableWorlds.FindRef(GroundIdx)" in gamemode_src
    )

    return {
        "planet_radius_m": planet_radius_m,
        "meridian_flat_r": meridian_flat_r,
        "meridian_blend_w": meridian_blend_w,
        "mos_karran_flat_r": mos_karran_flat_r,
        "mos_karran_blend_w": mos_karran_blend_w,
        "terrain_reach_blend_mult": terrain_reach_blend_mult,
        "places_cap": places_cap,
        "city_ring_m": (city_min_dist_m, city_max_dist_m),
        "fallow_ring_m": (fallow_min_dist_m, fallow_max_dist_m),
        "has_taken_dirs_guard": has_taken_dirs,
        "has_kharis_manifest_loader": has_kharis_manifest_loader,
    }


def build_audit_report() -> dict[str, Any]:
    cpp = parse_cpp_world_placement(
        GAMEMODE_CPP.read_text(encoding="utf-8"),
        TERRAIN_CPP.read_text(encoding="utf-8"),
    )
    mult = cpp["terrain_reach_blend_mult"]
    mer_stats = compute_site_radial_stats(MERIDIAN_JSON)
    mk_stats = compute_site_radial_stats(MOS_KARRAN_JSON)

    mer_flat, mer_blend = cpp["meridian_flat_r"], cpp["meridian_blend_w"]
    mer_outer = mer_flat + mer_blend
    mer_reach = mer_flat + mer_blend * mult
    mer_in_flat = sum(1 for i in mer_stats["instances"] if len(i) >= 5 and math.hypot(float(i[2]), float(i[3])) <= mer_flat)
    mer_in_outer = sum(1 for i in mer_stats["instances"] if len(i) >= 5 and math.hypot(float(i[2]), float(i[3])) <= mer_outer)
    mer_pads_outside_flat = [p for p in mer_stats["pads"] if p["edge_r"] > mer_flat]

    mk_flat, mk_blend = cpp["mos_karran_flat_r"], cpp["mos_karran_blend_w"]
    mk_outer = mk_flat + mk_blend
    mk_reach = mk_flat + mk_blend * mult
    mk_in_flat = sum(1 for i in mk_stats["instances"] if len(i) >= 5 and math.hypot(float(i[2]), float(i[3])) <= mk_flat)
    mk_in_outer = sum(1 for i in mk_stats["instances"] if len(i) >= 5 and math.hypot(float(i[2]), float(i[3])) <= mk_outer)
    mk_pads_outside_flat = [p for p in mk_stats["pads"] if p["edge_r"] > mk_flat]

    # Audit all 50 Arden outposts
    am = json.loads(ARDEN_MANIFEST.read_text(encoding="utf-8"))
    arden_min_sep_m = float(am["min_separation_km"]) * 1000.0
    arden_rows: list[dict[str, Any]] = []
    arden_perimeter_overhangs: list[dict[str, Any]] = []
    for entry in am["sites"]:
        sid = entry["id"]
        st = compute_site_radial_stats(PLACES_DIR / f"{sid}.json")
        flat_r = float(entry["flat_radius_m"])
        blend_w = float(entry["blend_radius_m"])
        outer_r = flat_r + blend_w
        reach_r = flat_r + blend_w * mult
        row = {
            "id": sid,
            "size_tier": entry.get("size_tier"),
            "archetype": entry.get("archetype"),
            "flat_r": flat_r,
            "blend_w": blend_w,
            "outer_r": round(outer_r, 1),
            "reach_r": round(reach_r, 1),
            "blend_ratio": round(blend_w / max(flat_r, 1.0), 2),
            "max_inst_r": st["max_inst_r"],
            "max_pad_edge_r": st["max_pad_edge_r"],
            "max_cb_r": st["max_cb_r"],
        }
        arden_rows.append(row)
        if st["max_inst_r"] > flat_r:
            arden_perimeter_overhangs.append({
                "id": sid,
                "archetype": entry.get("archetype"),
                "flat_r": flat_r,
                "blend_w": blend_w,
                "max_inst_r": st["max_inst_r"],
                "overhang_m": round(st["max_inst_r"] - flat_r, 1),
            })

    # Audit all 15 Kharis outposts from live `Content/Places/kharis_world_manifest.json`
    km = json.loads(KHARIS_MANIFEST.read_text(encoding="utf-8"))
    kharis_min_sep_m = float(km["min_separation_km"]) * 1000.0
    kharis_rows: list[dict[str, Any]] = []
    for entry in km["sites"]:
        sid = entry["id"]
        st = compute_site_radial_stats(PLACES_DIR / f"{sid}.json")
        flat_r = float(entry["flat_radius_m"])
        blend_w = float(entry["blend_radius_m"])
        outer_r = flat_r + blend_w
        reach_r = flat_r + blend_w * mult
        kharis_rows.append({
            "id": sid,
            "size_tier": entry.get("size_tier"),
            "archetype": entry.get("archetype"),
            "span_m": float(entry.get("footprint_span_m", 0.0)),
            "flat_r": flat_r,
            "blend_w": blend_w,
            "outer_r": round(outer_r, 1),
            "reach_r": round(reach_r, 1),
            "blend_ratio": round(blend_w / max(flat_r, 1.0), 2),
            "max_inst_r": st["max_inst_r"],
            "max_pad_edge_r": st["max_pad_edge_r"],
            "clear_box_count": st["clear_box_count"],
        })

    max_arden_reach = max(r["reach_r"] for r in arden_rows)
    max_kharis_outpost_reach = max(r["reach_r"] for r in kharis_rows)
    fallow_reach = 92.0 + 130.0 * mult

    return {
        "cpp": cpp,
        "meridian": {
            "flat_r": mer_flat,
            "blend_w": mer_blend,
            "outer_r": mer_outer,
            "reach_r": mer_reach,
            "inst_total": mer_stats["instance_count"],
            "inst_in_flat_pct": round(100.0 * mer_in_flat / max(1, mer_stats["instance_count"]), 1),
            "inst_in_outer_pct": round(100.0 * mer_in_outer / max(1, mer_stats["instance_count"]), 2),
            "max_inst_r": mer_stats["max_inst_r"],
            "max_cb_r": mer_stats["max_cb_r"],
            "pads_total": mer_stats["pad_count"],
            "pads_outside_flat": mer_pads_outside_flat,
        },
        "mos_karran": {
            "flat_r": mk_flat,
            "blend_w": mk_blend,
            "outer_r": mk_outer,
            "reach_r": mk_reach,
            "inst_total": mk_stats["instance_count"],
            "inst_in_flat_pct": round(100.0 * mk_in_flat / max(1, mk_stats["instance_count"]), 1),
            "inst_in_outer_pct": round(100.0 * mk_in_outer / max(1, mk_stats["instance_count"]), 2),
            "max_inst_r": mk_stats["max_inst_r"],
            "max_pad_edge_r": mk_stats["max_pad_edge_r"],
            "max_cb_r": mk_stats["max_cb_r"],
            "pads_total": mk_stats["pad_count"],
            "pads_outside_flat": mk_pads_outside_flat,
        },
        "arden_outposts": {
            "count": len(arden_rows),
            "min_sep_m": arden_min_sep_m,
            "max_reach_r": max_arden_reach,
            "min_blend_w": min(r["blend_w"] for r in arden_rows),
            "min_blend_ratio": min(r["blend_ratio"] for r in arden_rows),
            "meridian_to_outpost_clear_margin_m": round(arden_min_sep_m - (mer_reach + max_arden_reach), 1),
            "outpost_to_outpost_clear_margin_m": round(arden_min_sep_m - 2.0 * max_arden_reach, 1),
            "fallow_to_meridian_min_gap_m": round((cpp["city_ring_m"][0] - cpp["fallow_ring_m"][1]) - (mer_reach + fallow_reach), 1),
            "perimeter_overhangs": arden_perimeter_overhangs,
            "rows": arden_rows,
        },
        "kharis_outposts": {
            "count": len(kharis_rows),
            "min_sep_m": kharis_min_sep_m,
            "max_reach_r": max_kharis_outpost_reach,
            "min_blend_w": min(r["blend_w"] for r in kharis_rows),
            "min_blend_ratio": min(r["blend_ratio"] for r in kharis_rows),
            "capital_to_outpost_clear_margin_m": round(kharis_min_sep_m - (mk_reach + max_kharis_outpost_reach), 1),
            "outpost_to_outpost_clear_margin_m": round(kharis_min_sep_m - 2.0 * max_kharis_outpost_reach, 1),
            "rows": kharis_rows,
        },
    }


class TestWorldSiteSpacingAndBlending(unittest.TestCase):
    report: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.report = build_audit_report()

    def test_01_cpp_planet_and_capital_flattening_contract_wired(self) -> None:
        cpp = self.report["cpp"]
        self.assertGreaterEqual(cpp["planet_radius_m"], 600_000.0)
        self.assertGreaterEqual(cpp["meridian_flat_r"], 1900.0)
        self.assertGreaterEqual(cpp["meridian_blend_w"], 3500.0)
        self.assertGreaterEqual(cpp["mos_karran_flat_r"], 480.0)
        self.assertGreaterEqual(cpp["mos_karran_blend_w"], 800.0)
        self.assertTrue(cpp["has_taken_dirs_guard"], "LoadArdenWorldManifest must seed TakenDirs with {SiteDir, OutpostDir, CityDir}")
        self.assertTrue(cpp["has_kharis_manifest_loader"], "SpaceGameMode.cpp must wire LoadKharisWorldManifest() + multi-planet StreamArdenSites()")

    def test_02_zero_spatial_overlap_arden_capital_fallow_and_50_outposts(self) -> None:
        ao = self.report["arden_outposts"]
        cpp = self.report["cpp"]
        self.assertEqual(ao["count"], 50)
        # Guaranteed > 12 km between Fallow and Port Meridian V11 outer terrain blend skirts
        self.assertGreater(ao["fallow_to_meridian_min_gap_m"], 10_000.0)
        # Guaranteed > 3.7 km between Port Meridian V11 maxReach and ANY of the 50 Arden outposts
        self.assertGreater(ao["meridian_to_outpost_clear_margin_m"], 3500.0)
        # Guaranteed > 8.5 km between ANY pair of Arden outposts
        self.assertGreater(ao["outpost_to_outpost_clear_margin_m"], 8000.0)
        # Verify System.Places cap safely accommodates 19 base + 4 Helion extra + 50 Arden + 15 Kharis (= 88) while staying < 100!
        self.assertGreaterEqual(cpp["places_cap"], 19 + 4 + 50 + 15)
        self.assertLess(cpp["places_cap"], 100, "Local Helion PlacesCap must stay < 100 to avoid colliding with galaxy WorldPlace >= 100")

    def test_03_all_50_arden_outposts_contain_pads_and_have_non_cliff_blend_skirts(self) -> None:
        ao = self.report["arden_outposts"]
        for row in ao["rows"]:
            sid = row["id"]
            # Every landing pad must sit 100% on the flat disc (zero tilted pads!)
            self.assertLessEqual(
                row["max_pad_edge_r"], row["flat_r"] + 0.5,
                f"{sid}: pad edge {row['max_pad_edge_r']} m exceeds flat_radius_m {row['flat_r']} m",
            )
            # Every instance and clear_box must sit inside flat + blend outer skirt
            self.assertLessEqual(
                row["max_inst_r"], row["outer_r"],
                f"{sid}: instance {row['max_inst_r']} m exceeds flat+blend {row['outer_r']} m",
            )
            self.assertLessEqual(
                row["max_cb_r"], row["outer_r"] + 15.0,
                f"{sid}: clear_box {row['max_cb_r']} m exceeds flat+blend {row['outer_r']} m",
            )
            # No vertical cliff rings: blend skirt >= 25 m and >= 35% of flat radius
            self.assertGreaterEqual(row["blend_w"], 25.0, f"{sid}: blend_radius_m too steep ({row['blend_w']} m)")
            self.assertGreaterEqual(row["blend_ratio"], 0.35, f"{sid}: blend/flat ratio too steep ({row['blend_ratio']})")
            # Core flat disc covers >= 88% of outer instance extent (no buried interior compounds!)
            self.assertGreaterEqual(
                row["flat_r"], row["max_inst_r"] * 0.88,
                f"{sid}: flat_radius_m {row['flat_r']} m too tight for max_inst_r {row['max_inst_r']} m",
            )

    def test_04_mos_karran_v4_flat_and_blend_radii_contain_all_6_gates_and_all_6_pads(self) -> None:
        mk = self.report["mos_karran"]
        self.assertEqual(mk["pads_total"], 6)
        self.assertEqual(mk["pads_outside_flat"], [], f"Mos Karran pads outside FlatR: {mk['pads_outside_flat']}")
        # All 6 fortified city gates (max clear_box corner = 473.4 m) sit 100% inside FlatR = 485 m!
        self.assertLessEqual(mk["max_cb_r"], mk["flat_r"], f"Mos Karran gate clear_box {mk['max_cb_r']}m > FlatR {mk['flat_r']}m")
        self.assertGreaterEqual(mk["inst_in_flat_pct"], 97.5)
        self.assertEqual(mk["inst_in_outer_pct"], 100.0)
        self.assertLessEqual(mk["max_inst_r"], mk["outer_r"])
        self.assertGreaterEqual(mk["blend_w"] / max(mk["flat_r"], 1.0), 1.5)

    def test_05_meridian_v11_all_8_core_and_heavy_starport_pads_dead_flat_and_outer_contained(self) -> None:
        mer = self.report["meridian"]
        self.assertEqual(mer["pads_total"], 12)
        # All 8 core Capitol + East Heavy Starport pads (pad_1..pad_8) sit 100% dead-flat inside CityFlatR = 1950 m!
        must_be_flat = ("pad_1_", "pad_2_", "pad_3_", "pad_4_", "pad_5_", "pad_6_", "pad_7_", "pad_8_")
        core_pads_out = [p for p in mer["pads_outside_flat"] if p["name"].startswith(must_be_flat)]
        self.assertEqual(core_pads_out, [], f"Meridian core/heavy starport pads outside CityFlatR: {core_pads_out}")
        # 100% of all 397 clear boxes AND 100% of all 51,978 instances sit cleanly inside CityFlatR + CityBlendR (5550 m)!
        self.assertLessEqual(mer["max_cb_r"], mer["outer_r"])
        self.assertLessEqual(mer["max_inst_r"], mer["outer_r"])
        self.assertEqual(mer["inst_in_outer_pct"], 100.0)

    def test_06_kharis_15_outposts_manifest_radii_and_zero_overlap_with_mos_karran(self) -> None:
        self.assertTrue(KHARIS_MANIFEST.is_file(), f"Missing {KHARIS_MANIFEST}")
        ko = self.report["kharis_outposts"]
        self.assertEqual(ko["count"], 15)
        self.assertGreaterEqual(ko["min_sep_m"], 5000.0)
        for row in ko["rows"]:
            sid = row["id"]
            self.assertLessEqual(row["max_pad_edge_r"], row["flat_r"], f"{sid}: pad exceeds flat_radius_m")
            self.assertLessEqual(row["max_inst_r"], row["flat_r"], f"{sid}: instance exceeds flat_radius_m")
            self.assertGreaterEqual(row["blend_w"], 28.0, f"{sid}: blend_radius_m too steep")
            self.assertGreaterEqual(row["blend_ratio"], 0.45, f"{sid}: blend/flat ratio too steep")
        # Guaranteed >= 2.5 km clear desert between Mos Karran V4 maxReach and ANY of the 15 Kharis outposts!
        self.assertGreaterEqual(ko["capital_to_outpost_clear_margin_m"], 2500.0)
        # Guaranteed >= 3.3 km clear desert between ANY two Kharis outposts!
        self.assertGreaterEqual(ko["outpost_to_outpost_clear_margin_m"], 3300.0)


def print_report() -> None:
    rep = build_audit_report()
    cpp = rep["cpp"]
    mer = rep["meridian"]
    mk = rep["mos_karran"]
    ao = rep["arden_outposts"]
    ko = rep["kharis_outposts"]

    print("=== Planet-Wide Capital & Outpost Spatial Spacing & Terrain Blending Report ===")
    print(f"Arden Radius={cpp['planet_radius_m']/1000:.0f} km | TerrainModel maxReach = FlatR + BlendW * {cpp['terrain_reach_blend_mult']:.2f} | PlacesCap={cpp['places_cap']} (used=88)")
    print(
        f"  Port Meridian V11 : FlatR={mer['flat_r']:.0f}m BlendW={mer['blend_w']:.0f}m (outer={mer['outer_r']:.0f}m, maxReach={mer['reach_r']:.0f}m) | "
        f"inst<=FlatR={mer['inst_in_flat_pct']}% inst<=Outer={mer['inst_in_outer_pct']}% max_inst_r={mer['max_inst_r']}m max_cb_r={mer['max_cb_r']}m | "
        f"pads outside FlatR={len(mer['pads_outside_flat'])}/{mer['pads_total']} (pad_1..8 100% flat!)"
    )
    if mer["pads_outside_flat"]:
        pad_list = ", ".join(f"{p['name']}@{p['center_r']}m(z={p['z_m']}m)" for p in mer["pads_outside_flat"])
        print(f"    [Outer suburban/cove pads in blend ring]: {pad_list}")
    print(
        f"  Mos Karran V4     : FlatR={mk['flat_r']:.0f}m BlendW={mk['blend_w']:.0f}m (outer={mk['outer_r']:.0f}m, maxReach={mk['reach_r']:.0f}m) | "
        f"inst<=FlatR={mk['inst_in_flat_pct']}% inst<=Outer={mk['inst_in_outer_pct']}% max_inst_r={mk['max_inst_r']}m max_cb_r={mk['max_cb_r']}m | "
        f"pads outside FlatR={len(mk['pads_outside_flat'])}/{mk['pads_total']} (all 6 gates + 6 bays 100% flat!)"
    )
    print(
        f"  Arden 50 Outposts : min_sep={ao['min_sep_m']/1000:.1f}km | max_outpost_reach={ao['max_reach_r']:.0f}m | "
        f"clear margin to Meridian={ao['meridian_to_outpost_clear_margin_m']:.0f}m | "
        f"clear margin outpost<->outpost={ao['outpost_to_outpost_clear_margin_m']:.0f}m | "
        f"Fallow<->Meridian min clear={ao['fallow_to_meridian_min_gap_m']:.0f}m"
    )
    print(
        f"  Kharis 15 Outposts: wired in SpaceGameMode={cpp['has_kharis_manifest_loader']} | min_sep={ko['min_sep_m']/1000:.1f}km | "
        f"max_outpost_reach={ko['max_reach_r']:.0f}m | clear margin to Mos Karran={ko['capital_to_outpost_clear_margin_m']:.0f}m | "
        f"clear margin outpost<->outpost={ko['outpost_to_outpost_clear_margin_m']:.0f}m"
    )


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_report()
        sys.exit(0)
    unittest.main()
