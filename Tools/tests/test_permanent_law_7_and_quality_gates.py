#!/usr/bin/env python3
"""Project-Wide Permanent Law #7 & Cross-Planet Quality Hygiene Gate.

`Tools/tests/test_permanent_law_7_and_quality_gates.py`

Audits ALL 77 canonical shipping JSON artifacts in a single fast CPU gate:
  - 2 Flagship Cities: `Content/Places/meridian_v2.json`, `Content/Places/mos_karran_v2.json`
  - 50 Arden Outposts: `Content/Places/arden_loc_01..50.json`
  - 15 Kharis Outposts: `Content/Places/kharis_loc_01..15.json`
  - 2 V2 Streamed City Interior Manifests: `Content/Places/CityInteriors/*_v2.json`
  - 8 V7 Hero Ship Reports: `Content/Ships/V7/*_report.json`

Hard Gates Enforced:
  1. Permanent Law #7 (Zero Modern-Earth Lookalikes): ZERO wheeled cars/sedans/SUVs/trucks,
     taxis, city buses, painted crosswalks, traffic lights, stop signs, helicopter 'H' pads,
     Earth gas stations, parking meters, fire hydrants, or wooden utility poles.
  2. Mathematical Integrity: ZERO NaNs, ZERO Infs, ZERO out-of-range part/palette indices,
     and ZERO degenerate/negative/exploded instance or prop scales across all 77 files.
  3. 100% Kharis Planet Purity: ZERO Arden glass towers/walls/elevators, ZERO luxury `mkhs_*`
     or `mc6_*` assets, and ZERO trams/maglevs/subways/steel skybridges across `mos_karran_v2.json`,
     `mos_karran_v4_interior_manifest_v2.json`, and all 15 `kharis_loc_01..15.json` outposts.
  4. V7 Hero Ship Quality Law: ZERO clearcoat (`Coat Weight > 0`), ZERO generic `sc_ext_*`
     greeble parts, and ZERO toy orange / olive camo materials across all 8 V7 ship reports.

Usage:
    python3 -m unittest Tools/tests/test_permanent_law_7_and_quality_gates.py -v
"""

from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
INTERIORS_DIR = PLACES_DIR / "CityInteriors"
SHIPS_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"

MERIDIAN_JSON = PLACES_DIR / "meridian_v2.json"
MOS_KARRAN_JSON = PLACES_DIR / "mos_karran_v2.json"
ARDEN_OUTPOSTS = [PLACES_DIR / f"arden_loc_{i:02d}.json" for i in range(1, 51)]
KHARIS_OUTPOSTS = [PLACES_DIR / f"kharis_loc_{i:02d}.json" for i in range(1, 16)]
ALL_PLACE_JSONS = [MERIDIAN_JSON, MOS_KARRAN_JSON, *ARDEN_OUTPOSTS, *KHARIS_OUTPOSTS]

MERIDIAN_INT_V2 = INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json"
MOS_KARRAN_INT_V2 = INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json"
ALL_INTERIOR_MANIFESTS = [MERIDIAN_INT_V2, MOS_KARRAN_INT_V2]

EXPECTED_V7_SHIPS = (
    "bastion",
    "foundry",
    "halcyon",
    "kestrel",
    "nightjar",
    "shrike",
    "sovereign",
    "wyvern",
)
ALL_SHIP_V7_REPORTS = [SHIPS_V7_DIR / f"{name}_v7_report.json" for name in EXPECTED_V7_SHIPS]

# Permanent Law #7: modern-Earth street/vehicle/architecture lookalikes strictly banned.
# Calibrated against our sci-fi registries so sci-fi maglev/tram/turbolift railcars (`mktr_*`)
# and hover/orbital starport pads (`sh2_starport_pad_24m`) do not trigger false positives.
FORBIDDEN_EARTH_LOOKALIKE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(pat, re.IGNORECASE))
    for name, pat in (
        ("wheeled_sedan_or_car", r"(?:^|_)(?:sedan|coupe|hatchback|automobile|motor_car|street_car|parked_car|police_car|patrol_car|wheeled_car|sports_car)(?:$|_|\d)"),
        ("suv_or_minivan", r"(?:^|_)(?:suv|minivan|station_wagon)(?:$|_|\d)"),
        ("earth_truck_or_van", r"(?:^|_)(?:pickup_truck|semi_truck|box_truck|dump_truck|garbage_truck|fire_truck|delivery_van|wheeled_van|panel_van)(?:$|_|\d)"),
        ("taxi_or_city_bus", r"(?:^|_)(?:taxi|yellow_cab|city_bus|school_bus|modern_bus|coach_bus)(?:$|_|\d)"),
        ("crosswalk_or_road_stripe", r"(?:^|_)(?:crosswalk|zebra_crossing|pedestrian_crossing_stripe|asphalt_road_stripe|double_yellow_line)(?:$|_|\d)"),
        ("traffic_light_or_stop_sign", r"(?:^|_)(?:traffic_light|stoplight|stop_sign|yield_sign|speed_limit_sign|parking_meter|traffic_cone)(?:$|_|\d)"),
        ("helicopter_h_pad", r"(?:^|_)(?:helicopter|helipad|heli_pad|chopper_pad|pad_h_marking)(?:$|_|\d)"),
        ("earth_suburban_cliche", r"(?:^|_)(?:gas_station|petrol_station|fire_hydrant|telephone_pole|wood_utility_pole|suburban_house|brick_duplex|strip_mall|billboard_earth)(?:$|_|\d)"),
    )
)

# Kharis (`arid_frontier`) strict planet-purity bans: ZERO Arden glass/luxury/transit/skybridges.
# Note: Kharis adobe fortress curtain walls (`kwg_curtain_wall_*`) are mudbrick bastion ramparts, NOT glass curtain walls!
KHARIS_FORBIDDEN_PREFIXES: tuple[str, ...] = (
    "mkhs_",   # Arden High-Society luxury marble/brass kit
    "mc6_",    # Arden Concord mega-tower / maglev viaduct kit
    "mktr_",   # Arden street tram / maglev / panoramic turbolift kit
    "mkvm_",   # Arden glass skybridge / exterior glass lift / tram catenary kit
    "cdi_diagrid",
)
KHARIS_FORBIDDEN_SUBSTRINGS: tuple[str, ...] = (
    "tram",
    "maglev",
    "subway",
    "metro_station",
    "skybridge",
    "glass_tower",
    "glass_skyscraper",
    "glass_curtain_wall",
    "glass_lobby",
    "glass_lift",
    "panoramic_glass",
    "framed_glass_partition",
    "arden_glass",
    "diagrid",
    "concord_spire",
    "luxury_tower",
    "marble_lobby",
)

# V7 Hero Ship forbidden material tokens (ZERO toy orange / olive camo!)
SHIP_V7_FORBIDDEN_COLOR_TOKENS: tuple[str, ...] = (
    "olive",
    "camo",
    "toy_orange",
    "safety_orange",
    "bright_orange",
    "neon_orange",
    "traffic_orange",
    "hunter_green",
    "army_green",
    "drab_green",
)
SHIP_V7_BESPOKE_PREFIXES: tuple[str, ...] = ("cdv7_", "tyv7_", "vdv7_", "auv7_")


def _find_non_finite_numbers(obj: Any, path: str = "$", out: list[str] | None = None, limit: int = 10) -> list[str]:
    if out is None:
        out = []
    if len(out) >= limit:
        return out
    if isinstance(obj, float):
        if not math.isfinite(obj):
            out.append(f"{path}={obj!r}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            if len(out) >= limit:
                break
            if isinstance(item, float):
                if not math.isfinite(item):
                    out.append(f"{path}[{idx}]={item!r}")
            elif isinstance(item, (list, dict)):
                _find_non_finite_numbers(item, f"{path}[{idx}]", out, limit)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if len(out) >= limit:
                break
            if isinstance(v, float):
                if not math.isfinite(v):
                    out.append(f"{path}.{k}={v!r}")
            elif isinstance(v, (list, dict)):
                _find_non_finite_numbers(v, f"{path}.{k}", out, limit)
    return out


def _check_earth_token(token: str) -> str | None:
    for rule_name, pat in FORBIDDEN_EARTH_LOOKALIKE_PATTERNS:
        if pat.search(token):
            return rule_name
    return None


def _check_kharis_forbidden(token: str) -> str | None:
    tl = token.lower()
    for pfx in KHARIS_FORBIDDEN_PREFIXES:
        if tl.startswith(pfx):
            return f"prefix:{pfx}"
    for sub in KHARIS_FORBIDDEN_SUBSTRINGS:
        if sub in tl:
            return f"substr:{sub}"
    return None


class TestPermanentLaw7AndQualityGates(unittest.TestCase):
    """Project-wide Permanent Law #7, Numeric Integrity, Kharis Purity & V7 Ship Quality Gate."""

    places_data: dict[Path, dict[str, Any]]
    interiors_data: dict[Path, dict[str, Any]]
    ships_data: dict[Path, dict[str, Any]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.places_data = {}
        for p in ALL_PLACE_JSONS:
            if p.is_file():
                cls.places_data[p] = json.loads(p.read_text(encoding="utf-8"))
        cls.interiors_data = {}
        for p in ALL_INTERIOR_MANIFESTS:
            if p.is_file():
                cls.interiors_data[p] = json.loads(p.read_text(encoding="utf-8"))
        cls.ships_data = {}
        for p in ALL_SHIP_V7_REPORTS:
            if p.is_file():
                cls.ships_data[p] = json.loads(p.read_text(encoding="utf-8"))

    def test_01_all_77_canonical_artifacts_present_and_valid_json(self) -> None:
        missing_places = [p.name for p in ALL_PLACE_JSONS if p not in self.places_data]
        missing_ints = [p.name for p in ALL_INTERIOR_MANIFESTS if p not in self.interiors_data]
        missing_ships = [p.name for p in ALL_SHIP_V7_REPORTS if p not in self.ships_data]
        self.assertEqual(missing_places, [], f"Missing place JSONs: {missing_places}")
        self.assertEqual(missing_ints, [], f"Missing V2 interior manifests: {missing_ints}")
        self.assertEqual(missing_ships, [], f"Missing V7 ship reports: {missing_ships}")
        self.assertEqual(len(self.places_data), 67)
        self.assertEqual(len(self.interiors_data), 2)
        self.assertEqual(len(self.ships_data), 8)

    def test_02_permanent_law_7_zero_modern_earth_lookalikes_all_places_and_interiors(self) -> None:
        violations: list[str] = []

        # Audit all 67 place JSONs (2 cities + 50 Arden outposts + 15 Kharis outposts)
        for path, data in self.places_data.items():
            for pid in data.get("block_part_ids") or []:
                hit = _check_earth_token(str(pid))
                if hit:
                    violations.append(f"{path.name}: block_part_id={pid!r} matched {hit}")
            for pal in data.get("palette_names") or []:
                hit = _check_earth_token(str(pal))
                if hit:
                    violations.append(f"{path.name}: palette={pal!r} matched {hit}")

        # Audit both V2 city interior manifests (rooms, props, elevators, seeds)
        for path, data in self.interiors_data.items():
            seen_parts: set[str] = set()
            for fs in data.get("full_shells") or []:
                for r in fs.get("rooms") or []:
                    seen_parts.add(str(r.get("module_part_id", "")))
                for pr in fs.get("props") or []:
                    seen_parts.add(str(pr.get("part_id", "")))
            for el in data.get("elevators") or []:
                seen_parts.add(str(el.get("cab_ue_static_mesh", "")))
            for tok in sorted(seen_parts - {""}):
                hit = _check_earth_token(tok)
                if hit:
                    violations.append(f"{path.name}: interior part={tok!r} matched {hit}")

        self.assertEqual(
            violations,
            [],
            f"Permanent Law #7 modern-Earth lookalike violations ({len(violations)}):\n  - "
            + "\n  - ".join(violations[:20]),
        )

    def test_03_zero_nans_infs_and_degenerate_scales_across_all_77_files(self) -> None:
        issues: list[str] = []

        # 1. All 67 place JSONs
        for path, data in self.places_data.items():
            bad_nums = _find_non_finite_numbers(data, path.name, limit=5)
            issues.extend(bad_nums)

            n_parts = len(data.get("block_part_ids") or [])
            n_pals = len(data.get("palette_names") or [])
            for idx, inst in enumerate(data.get("instances") or []):
                if not isinstance(inst, list) or len(inst) < 6:
                    issues.append(f"{path.name}: instances[{idx}] malformed len={len(inst) if isinstance(inst, list) else type(inst)}")
                    break
                p_idx, pal_idx = inst[0], inst[1]
                if not (0 <= p_idx < n_parts):
                    issues.append(f"{path.name}: instances[{idx}] part_idx={p_idx} out of [0,{n_parts})")
                    break
                if n_pals > 0 and not (0 <= pal_idx < n_pals):
                    issues.append(f"{path.name}: instances[{idx}] pal_idx={pal_idx} out of [0,{n_pals})")
                    break
                # 9-elem = [p, pal, x, y, z, yaw, pitch, roll, scale]; 11-elem = [..., sx, sy, sz]
                if len(inst) >= 9:
                    for s_i, sc in enumerate(inst[8:]):
                        if not isinstance(sc, (int, float)) or not math.isfinite(sc) or sc <= 0.01 or sc > 50.0:
                            issues.append(f"{path.name}: instances[{idx}] degenerate scale[{s_i}]={sc!r}")
                            break

        # 2. Both V2 city interior manifests
        for path, data in self.interiors_data.items():
            bad_nums = _find_non_finite_numbers(data.get("summary"), f"{path.name}.summary", limit=5)
            bad_nums.extend(_find_non_finite_numbers(data.get("elevators"), f"{path.name}.elevators", limit=5))
            issues.extend(bad_nums)
            for fs in data.get("full_shells") or []:
                uid = fs.get("unit_id", "?")
                bad_fs = _find_non_finite_numbers(fs, f"{path.name}.{uid}", limit=3)
                if bad_fs:
                    issues.extend(bad_fs)
                    break
                for r in fs.get("rooms") or []:
                    a = r.get("local_aabb")
                    if not isinstance(a, list) or len(a) != 6 or a[3] <= a[0] or a[4] <= a[1] or a[5] <= a[2]:
                        issues.append(f"{path.name}/{uid}/{r.get('room_id')}: degenerate room AABB {a!r}")
                        break
                for pr in fs.get("props") or []:
                    sc = pr.get("scale", 1.0)
                    if not isinstance(sc, (int, float)) or not math.isfinite(sc) or sc <= 0.05 or sc > 10.0:
                        issues.append(f"{path.name}/{uid}/{pr.get('prop_id')}: degenerate prop scale {sc!r}")
                        break
            for sr in data.get("interior_seed_manifest") or []:
                fp = sr.get("footprint_m")
                if not isinstance(fp, list) or len(fp) != 3 or any((not math.isfinite(v) or v <= 0.1) for v in fp):
                    issues.append(f"{path.name}/{sr.get('unit_id')}: degenerate seed footprint_m {fp!r}")
                    break

        # 3. All 8 V7 ship reports
        for path, data in self.ships_data.items():
            bad_nums = _find_non_finite_numbers(data, path.name, limit=5)
            issues.extend(bad_nums)
            for dim_k in ("length", "width", "height"):
                val = data.get(dim_k)
                if not isinstance(val, (int, float)) or not math.isfinite(val) or val <= 1.0:
                    issues.append(f"{path.name}: degenerate {dim_k}={val!r}")
            tris = data.get("triangles", 0)
            if not isinstance(tris, int) or tris < 100_000:
                issues.append(f"{path.name}: unexpectedly low V7 triangles={tris!r}")

        self.assertEqual(
            issues,
            [],
            f"NaN / Inf / degenerate scale violations ({len(issues)}):\n  - "
            + "\n  - ".join(issues[:20]),
        )

    def test_04_kharis_100pct_planet_purity_city_interiors_and_all_15_outposts(self) -> None:
        violations: list[str] = []

        # 1. Mos Karran V4 exterior + ALL 15 Kharis outposts (`kharis_loc_01..15.json`)
        for path in [MOS_KARRAN_JSON, *KHARIS_OUTPOSTS]:
            data = self.places_data[path]
            for pid in data.get("block_part_ids") or []:
                hit = _check_kharis_forbidden(str(pid))
                if hit:
                    violations.append(f"{path.name}: forbidden Kharis part {pid!r} ({hit})")
            for pal in data.get("palette_names") or []:
                if "arden_glass" in str(pal).lower() or "concord_marble" in str(pal).lower():
                    violations.append(f"{path.name}: forbidden Kharis palette {pal!r}")
            # Also check vertical_links if present (ZERO steel skybridges or maglevs on Kharis!)
            for vl in data.get("vertical_links") or []:
                kind = str(vl.get("kind", "")).lower()
                if any(tok in kind for tok in ("skybridge", "tram", "maglev", "subway")):
                    violations.append(f"{path.name}: forbidden Kharis vertical_link kind={kind!r}")

        # 2. Mos Karran V4 streamed city interior manifest (`mos_karran_v4_interior_manifest_v2.json`)
        mk_int = self.interiors_data[MOS_KARRAN_INT_V2]
        self.assertEqual(mk_int["summary"]["planet_theme"], "arid_frontier")
        for sr in mk_int.get("interior_seed_manifest") or []:
            if not str(sr.get("archetype", "")).startswith("kharis_"):
                violations.append(f"mos_karran_v4_int seed {sr.get('unit_id')}: non-Kharis archetype {sr.get('archetype')!r}")
                break
            if sr.get("has_elevator") and sr.get("elevator_style") != "frontier_salvage_hoist":
                violations.append(f"mos_karran_v4_int seed {sr.get('unit_id')}: non-hoist elevator {sr.get('elevator_style')!r}")
                break
        for el in mk_int.get("elevators") or []:
            if el.get("style") != "frontier_salvage_hoist":
                violations.append(f"mos_karran_v4_int elev {el.get('shaft_id')}: forbidden style {el.get('style')!r}")
        for fs in mk_int.get("full_shells") or []:
            uid = fs.get("unit_id", "?")
            for w in fs.get("interior_walls") or []:
                if w.get("wall_type") == "framed_glass_partition":
                    violations.append(f"mos_karran_v4_int/{uid}: forbidden framed_glass_partition wall {w.get('wall_id')}")
            for r in fs.get("rooms") or []:
                hit = _check_kharis_forbidden(str(r.get("module_part_id", "")))
                if hit:
                    violations.append(f"mos_karran_v4_int/{uid}: forbidden room mesh {r.get('module_part_id')!r} ({hit})")
            for pr in fs.get("props") or []:
                pid = str(pr.get("part_id", ""))
                hit = _check_kharis_forbidden(pid)
                if hit:
                    violations.append(f"mos_karran_v4_int/{uid}: forbidden interior prop {pid!r} ({hit})")

        self.assertEqual(
            violations,
            [],
            f"Kharis planet-purity violations ({len(violations)}):\n  - "
            + "\n  - ".join(violations[:20]),
        )

    def test_05_all_8_v7_ships_zero_clearcoat_zero_sc_ext_greebles_zero_toy_colors(self) -> None:
        violations: list[str] = []
        for path, data in self.ships_data.items():
            ship = data.get("name", path.stem)

            # A. ZERO Clearcoat (`Coat Weight > 0`)
            cc = data.get("clearcoat_audit") or {}
            if not cc.get("zero_clearcoat_pass", False):
                violations.append(f"{ship}: clearcoat_audit.zero_clearcoat_pass is not True ({cc})")
            if cc.get("clearcoat_violations"):
                violations.append(f"{ship}: clearcoat_violations={cc['clearcoat_violations']}")
            if int(cc.get("checked_bsdf", 0)) <= 0:
                violations.append(f"{ship}: clearcoat_audit.checked_bsdf <= 0")

            # B. ZERO generic `sc_ext_*` greeble parts + verified bespoke V7 exterior kit usage
            bespoke_raw = data.get("bespoke_ext_parts_used") or {}
            bespoke_parts = list(bespoke_raw.keys()) if isinstance(bespoke_raw, dict) else list(bespoke_raw)
            kit_parts = list(data.get("kit_parts_used") or [])
            zone_parts = [
                p
                for z in (data.get("engineered_zones") or [])
                for p in (z.get("bespoke_parts") or [])
            ]
            for part_name in (*bespoke_parts, *kit_parts, *zone_parts):
                if str(part_name).lower().startswith("sc_ext_"):
                    violations.append(f"{ship}: forbidden generic greeble part {part_name!r}")

            bespoke_v7 = [p for p in bespoke_parts if str(p).lower().startswith(SHIP_V7_BESPOKE_PREFIXES)]
            if len(bespoke_v7) < 6:
                violations.append(f"{ship}: expected >= 6 bespoke V7 exterior parts, found {len(bespoke_v7)}: {bespoke_v7}")

            # C. ZERO toy orange / olive camo materials
            all_mats = list(data.get("materials") or []) + list((data.get("glb") or {}).get("materials") or [])
            for mat_name in all_mats:
                ml = str(mat_name).lower()
                for tok in SHIP_V7_FORBIDDEN_COLOR_TOKENS:
                    if tok in ml:
                        violations.append(f"{ship}: forbidden material color token {tok!r} in {mat_name!r}")

            # D. Valid multi-material visual GLB + collision GLB
            if not (data.get("glb") or {}).get("valid_multi_material", False):
                violations.append(f"{ship}: glb.valid_multi_material is False")
            if not (data.get("collision_glb") or {}).get("valid_collision_mesh", False):
                violations.append(f"{ship}: collision_glb.valid_collision_mesh is False")

        self.assertEqual(
            violations,
            [],
            f"V7 ship quality gate violations ({len(violations)}):\n  - "
            + "\n  - ".join(violations[:20]),
        )

    def test_06_guard_self_check_catches_real_regressions_without_false_positives(self) -> None:
        # Must CATCH genuine Permanent Law #7 modern-Earth lookalikes
        for bad_earth in (
            "earth_sedan_parked_4m",
            "city_suv_prop",
            "delivery_van_white",
            "asphalt_crosswalk_4m",
            "street_traffic_light_6m",
            "stop_sign_post",
            "rooftop_helipad_h",
            "suburban_gas_station_16m",
            "yellow_cab_taxi",
        ):
            self.assertIsNotNone(_check_earth_token(bad_earth), f"Failed to catch Earth lookalike: {bad_earth}")

        # Must ALLOW valid sci-fi transit railcars and non-H starport pads
        for valid_scifi in (
            "mktr_maglev_lead_cab_car_14m",
            "mktr_street_tram_articulated_car_12m",
            "mktr_panoramic_turbolift_car_4m",
            "sh2_starport_pad_24m",
            "rf3_cargo_pad_apron_36m",
            "mkst_street_food_synth_cart_3m",
        ):
            self.assertIsNone(_check_earth_token(valid_scifi), f"False positive on valid sci-fi part: {valid_scifi}")

        # Must CATCH Arden/modern leaks on Kharis, while ALLOWING Kharis mudbrick fortress curtain walls
        for bad_kharis in (
            "mkhs_sculpted_olive_tree_planter_3m",
            "mc6_elevated_maglev_viaduct_64m",
            "mkvm_enclosed_glass_skybridge_8m",
            "cdi_diagrid_corporate_midrise_32m",
            "framed_glass_partition",
            "street_tram_line",
        ):
            self.assertIsNotNone(_check_kharis_forbidden(bad_kharis), f"Failed to catch Kharis violation: {bad_kharis}")

        for valid_kharis in (
            "kwg_curtain_wall_straight_24m",
            "kwg_curtain_wall_damaged_patch_24m",
            "kwg_gate_grand_caravan_28m",
            "fs_native_domed_cantina_16m",
            "fs_moisture_vaporator",
        ):
            self.assertIsNone(_check_kharis_forbidden(valid_kharis), f"False positive on valid Kharis part: {valid_kharis}")


if __name__ == "__main__":
    unittest.main()
