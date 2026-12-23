#!/usr/bin/env python3
"""Offline regression gate for Tier 2 Human-Scale Prop Calibration (1.78 m MetaHuman scale).

Verifies:
1. Zero inflated authored prop scales (> 1.05) on bollards, curbs, cover barricades,
   benches, crates, or furniture across the 3 planetary site builders.
2. ASpaceSite::GetHumanScalePropCalibration in SpaceSite.cpp covers all flagged freestanding
   props, passes strict human-scale dimension bands against modular_master_registry.json,
   and keeps Smart-Object seat_z heights in [0.38 m, 0.52 m] against prop_interaction_registry.json.
3. Zero structural walls, floors, stairs, doors, roofs, arches, columns, bulkheads, trusses,
   pads, or exterior building shells exist in the calibration table.
4. SpaceSite.cpp passes the exact same calibrated FTransform (with bottom-Z ground-contact
   preservation) into BOTH HISM/StaticMesh placement AND SmartObjectRegistry registration.
"""

from __future__ import annotations

import ast
import json
import pathlib
import py_compile
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SPACE_SITE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceSite.h"
SPACE_SITE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSite.cpp"
MODULAR_REGISTRY = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
PROP_INTERACTION_REGISTRY = (
    REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
)
COMBAT_COVER_REGISTRY = (
    REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"
)
SITE_BUILDERS = [
    REPO_ROOT / "Tools" / "sites" / "arden_hero_locations_builder.py",
    REPO_ROOT / "Tools" / "sites" / "arden_lowtier_builder.py",
    REPO_ROOT / "Tools" / "sites" / "kharis_outposts_builder.py",
]

# Keywords identifying freestanding human-scale props in site builders that must never be
# explicitly inflated above scale=1.05.
BUILDER_PROP_KEYWORDS = (
    "bollard",
    "curb",
    "barricade",
    "bench",
    "chair",
    "armchair",
    "stool",
    "sofa",
    "booth",
    "table",
    "desk",
    "crate",
    "barrel",
    "drum",
    "bin",
    "compactor",
    "kiosk",
    "rail",
    "balustrade",
    "cargo_stack",
    "workbench",
    "console",
    "counter",
    "locker",
    "vending",
    "cart",
    "pallet",
)

# Structural architecture word tokens strictly forbidden inside GetHumanScalePropCalibration
# (matched against underscore-delimited part_id segments so e.g. "terraced" bench does not false-positive).
FORBIDDEN_STRUCTURAL_SEGMENTS = {
    "wall",
    "walls",
    "floor",
    "floors",
    "ceiling",
    "roof",
    "rooftop",
    "stair",
    "stairs",
    "stairwell",
    "ramp",
    "door",
    "doors",
    "doorway",
    "airlock",
    "gate",
    "gatehouse",
    "arch",
    "column",
    "pillar",
    "beam",
    "ibeam",
    "girder",
    "truss",
    "bridge",
    "skybridge",
    "skywalk",
    "skyvault",
    "viaduct",
    "tower",
    "monolith",
    "building",
    "hall",
    "pavilion",
    "townhouse",
    "hangar",
    "dome",
    "biodome",
    "spire",
    "pad",
    "apron",
    "plaza",
    "road",
    "deckway",
    "corridor",
    "tunnel",
    "shaft",
    "facade",
    "curtain",
    "walkway",
    "catwalk",
    "balcony",
    "terrace",
    "bulkhead",
    "shell",
    "hull",
    "wing",
    "cockpit",
    "foundation",
    "parapet",
    "window",
    "elevator",
    "turbolift",
}


def parse_calibration_table_from_cpp(cpp_text: str) -> dict[str, tuple[float, float, float]]:
    """Extracts the { TEXT("part_id"), FVector(sx, sy, sz) } map from GetHumanScalePropCalibration."""
    fn_match = re.search(
        r"FVector\s+ASpaceSite::GetHumanScalePropCalibration\s*\([^)]*\)\s*\{(?P<body>.*?)\n\}",
        cpp_text,
        re.DOTALL,
    )
    if not fn_match:
        raise AssertionError("ASpaceSite::GetHumanScalePropCalibration definition not found in SpaceSite.cpp")
    body = fn_match.group("body")
    entries: dict[str, tuple[float, float, float]] = {}
    pattern = re.compile(
        r'\{\s*TEXT\(\s*"([^"]+)"\s*\)\s*,\s*FVector\(\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\)\s*\}'
    )
    for m in pattern.finditer(body):
        pid = m.group(1)
        if pid in entries:
            raise AssertionError(f"Duplicate calibration entry for '{pid}' in SpaceSite.cpp")
        entries[pid] = (float(m.group(2)), float(m.group(3)), float(m.group(4)))
    return entries


def load_registry_parts() -> dict[str, dict]:
    data = json.loads(MODULAR_REGISTRY.read_text(encoding="utf-8"))
    parts: dict[str, dict] = {}
    for group in ("modular_kits", "legacy_kits"):
        for kit in data.get(group, []):
            for part in kit.get("parts", []):
                parts[part["id"]] = part
    return parts


def load_smart_object_props() -> dict[str, dict]:
    data = json.loads(PROP_INTERACTION_REGISTRY.read_text(encoding="utf-8"))
    return {entry["part_id"]: entry for entry in data.get("props", [])}


def load_cover_props() -> dict[str, dict]:
    data = json.loads(COMBAT_COVER_REGISTRY.read_text(encoding="utf-8"))
    out: dict[str, dict] = {}
    for fam in data.get("tactical_cover_prop_classifier", {}).get("prop_families", {}).values():
        for entry in fam.get("props", []):
            out[entry["part_id"]] = entry
    return out


class TestHumanScalePropCalibration(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.header_text = SPACE_SITE_H.read_text(encoding="utf-8")
        cls.cpp_text = SPACE_SITE_CPP.read_text(encoding="utf-8")
        cls.calibration = parse_calibration_table_from_cpp(cls.cpp_text)
        cls.registry_parts = load_registry_parts()
        cls.so_props = load_smart_object_props()
        cls.cover_props = load_cover_props()

    def _get_part_size_m(self, part_id: str) -> tuple[float, float, float]:
        if part_id in self.registry_parts:
            p = self.registry_parts[part_id]
            bmin, bmax = p["bounds_min"], p["bounds_max"]
            return (bmax[0] - bmin[0], bmax[1] - bmin[1], bmax[2] - bmin[2])
        if part_id in self.so_props:
            sz = self.so_props[part_id]["mesh_bounds_local_m"]["size"]
            return (float(sz[0]), float(sz[1]), float(sz[2]))
        raise AssertionError(f"Calibrated part '{part_id}' not found in modular or SmartObject registries")

    def test_site_builders_zero_inflated_prop_scales(self) -> None:
        """All 3 site builders compile cleanly and place zero bollards/curbs/props with scale > 1.05."""
        violations: list[str] = []
        for builder_path in SITE_BUILDERS:
            self.assertTrue(builder_path.exists(), f"Missing site builder: {builder_path}")
            py_compile.compile(str(builder_path), doraise=True)
            tree = ast.parse(builder_path.read_text(encoding="utf-8"), filename=str(builder_path))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                if not node.args or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    continue
                part_id = node.args[0].value
                part_low = part_id.lower()
                # Skip large macro turrets/structures whose names incidentally contain "railgun" or "barricade_16m"
                if "railgun" in part_low or "16m" in part_low or "32m" in part_low or "48m" in part_low:
                    continue
                if not any(tok in part_low for tok in BUILDER_PROP_KEYWORDS):
                    continue
                for kw in node.keywords:
                    if kw.arg == "scale" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, (int, float)):
                        sc = float(kw.value.value)
                        if sc > 1.05:
                            violations.append(f"{builder_path.name}:L{node.lineno} {part_id} scale={sc}")
        self.assertEqual(violations, [], f"Found inflated prop scale > 1.05 in site builders: {violations}")

    def test_required_flagship_props_present_and_valid(self) -> None:
        """Every Coordinator-flagged oversized prop is present in GetHumanScalePropCalibration with sane factors."""
        required_props = {
            "mk_deck_strobe_bollard",
            "mk_deck_curb_edge_4m",
            "mku_battered_concrete_bollard_row_4m",
            "mkst_low_path_bollard_cluster_4m",
            "mkl_parking_stanchion_bollard",
            "mkh_deployable_cover_barricade",
            "mk_safety_rail_4m",
            "mkl_atrium_planter_bench_4m",
            "mkhs_marble_brass_coffee_table_2m",
            "mkl_holo_coffee_table",
            "mkhs_executive_conference_table_5m",
            "mkhs_designer_accent_armchair_1m",
            "mk_int_ergo_chair",
            "mkl_personal_workstation_desk",
        }
        missing = sorted(required_props - set(self.calibration.keys()))
        self.assertEqual(missing, [], f"Missing required flagship calibration entries: {missing}")

        for pid, (sx, sy, sz) in self.calibration.items():
            # Verify part exists in modular_master_registry or prop_interaction_registry
            dx, dy, dz = self._get_part_size_m(pid)
            self.assertGreater(dx, 0.0, f"{pid} dx must be positive")
            self.assertGreater(dy, 0.0, f"{pid} dy must be positive")
            self.assertGreater(dz, 0.0, f"{pid} dz must be positive")
            for axis_name, val in (("x", sx), ("y", sy), ("z", sz)):
                self.assertGreaterEqual(val, 0.50, f"{pid} scale.{axis_name}={val} too extreme (< 0.50)")
                self.assertLessEqual(val, 1.00, f"{pid} scale.{axis_name}={val} must not inflate (> 1.00)")

    def test_calibrated_human_scale_dimensions_and_seat_heights(self) -> None:
        """Calibrated bounding heights and Smart-Object seat_z offsets satisfy strict 1.78 m MetaHuman bands."""
        # 1. Bollards & stanchions <= 0.96 m tall
        bollard_ids = [pid for pid in self.calibration if "bollard" in pid or "stanchion" in pid]
        self.assertGreaterEqual(len(bollard_ids), 5, "Expected >= 5 calibrated bollard/stanchion entries")
        for pid in bollard_ids:
            _, _, dz = self._get_part_size_m(pid)
            cal_h = dz * self.calibration[pid][2]
            self.assertLessEqual(cal_h, 0.96, f"Bollard {pid} calibrated height {cal_h:.3f}m > 0.96m")
            self.assertGreaterEqual(cal_h, 0.72, f"Bollard {pid} calibrated height {cal_h:.3f}m < 0.72m")

        # 2. Deck curbs <= 0.34 m tall (and 4 m modular span preserved)
        curb_ids = [pid for pid in self.calibration if "curb" in pid]
        self.assertIn("mk_deck_curb_edge_4m", curb_ids)
        for pid in curb_ids:
            _, _, dz = self._get_part_size_m(pid)
            sx, _, sz = self.calibration[pid]
            cal_h = dz * sz
            self.assertLessEqual(cal_h, 0.34, f"Curb {pid} calibrated height {cal_h:.3f}m > 0.34m")
            self.assertGreaterEqual(cal_h, 0.20, f"Curb {pid} calibrated height {cal_h:.3f}m < 0.20m")
            self.assertAlmostEqual(sx, 1.00, places=3, msg=f"Curb {pid} must preserve 4m longitudinal span")

        # 3. Deployable cover barricades 1.00-1.22 m tall
        barricade_ids = [pid for pid in self.calibration if "barricade" in pid]
        self.assertIn("mkh_deployable_cover_barricade", barricade_ids)
        for pid in barricade_ids:
            _, _, dz = self._get_part_size_m(pid)
            cal_h = dz * self.calibration[pid][2]
            self.assertGreaterEqual(cal_h, 1.00, f"Cover barricade {pid} height {cal_h:.3f}m < 1.00m")
            self.assertLessEqual(cal_h, 1.22, f"Cover barricade {pid} height {cal_h:.3f}m > 1.22m")

        # 4. Safety rails & balustrades 0.96-1.04 m tall (and 4 m modular span preserved)
        rail_ids = [pid for pid in self.calibration if "rail" in pid or "balustrade" in pid]
        self.assertIn("mk_safety_rail_4m", rail_ids)
        for pid in rail_ids:
            _, _, dz = self._get_part_size_m(pid)
            sx, _, sz = self.calibration[pid]
            cal_h = dz * sz
            self.assertGreaterEqual(cal_h, 0.96, f"Rail {pid} height {cal_h:.3f}m < 0.96m")
            self.assertLessEqual(cal_h, 1.04, f"Rail {pid} height {cal_h:.3f}m > 1.04m")
            self.assertAlmostEqual(sx, 1.00, places=3, msg=f"Rail {pid} must preserve 4m modular span")

        # 5. Coffee tables 0.44-0.58 m tall
        coffee_ids = [pid for pid in self.calibration if "coffee_table" in pid]
        self.assertEqual(
            set(coffee_ids),
            {"mkhs_marble_brass_coffee_table_2m", "mkl_holo_coffee_table"},
        )
        for pid in coffee_ids:
            _, _, dz = self._get_part_size_m(pid)
            cal_h = dz * self.calibration[pid][2]
            self.assertGreaterEqual(cal_h, 0.44, f"Coffee table {pid} height {cal_h:.3f}m < 0.44m")
            self.assertLessEqual(cal_h, 0.58, f"Coffee table {pid} height {cal_h:.3f}m > 0.58m")

        # 6. Conference / dining / colony / folding tables: tabletop surface in 0.72-0.84 m
        #    (Composite Smart-Object tables with integrated high-back chairs check actual tabletop
        #    hand_ik_target Z rather than squashing chair backrests down to 0.84 m!)
        table_ids = [
            pid for pid in self.calibration
            if "table" in pid and "coffee_table" not in pid
        ]
        self.assertIn("mkhs_executive_conference_table_5m", table_ids)
        for pid in table_ids:
            sz = self.calibration[pid][2]
            if pid in self.so_props:
                hand_zs = [
                    float(sl["hand_ik_target_local_m"][2]) * sz
                    for sl in self.so_props[pid].get("slots", [])
                    if sl.get("hand_ik_target_local_m")
                ]
                self.assertTrue(hand_zs, f"Smart-Object table {pid} missing hand_ik_target_local_m")
                for tbl_z in hand_zs:
                    self.assertGreaterEqual(tbl_z, 0.72, f"Table {pid} tabletop height {tbl_z:.3f}m < 0.72m")
                    self.assertLessEqual(tbl_z, 0.84, f"Table {pid} tabletop height {tbl_z:.3f}m > 0.84m")
            else:
                _, _, dz = self._get_part_size_m(pid)
                cal_h = dz * sz
                self.assertGreaterEqual(cal_h, 0.72, f"Table {pid} height {cal_h:.3f}m < 0.72m")
                self.assertLessEqual(cal_h, 0.84, f"Table {pid} height {cal_h:.3f}m > 0.84m")

        # 7. Workstation desks: desktop surface in 0.72-0.82 m, total monitor/lamp AABB <= 1.40 m
        workstation_desks = [
            pid for pid in self.calibration
            if "desk" in pid and "reception" not in pid and "concierge" not in pid
        ]
        self.assertIn("mkl_personal_workstation_desk", workstation_desks)
        for pid in workstation_desks:
            _, _, dz = self._get_part_size_m(pid)
            sz = self.calibration[pid][2]
            cal_h = dz * sz
            self.assertGreaterEqual(cal_h, 0.72, f"Desk {pid} height {cal_h:.3f}m < 0.72m")
            self.assertLessEqual(cal_h, 1.40, f"Desk {pid} total height {cal_h:.3f}m > 1.40m")
            if pid in self.so_props:
                for sl in self.so_props[pid].get("slots", []):
                    hand = sl.get("hand_ik_target_local_m")
                    if hand:
                        desk_z = float(hand[2]) * sz
                        self.assertGreaterEqual(desk_z, 0.72, f"Desk {pid} desktop height {desk_z:.3f}m < 0.72m")
                        self.assertLessEqual(desk_z, 0.82, f"Desk {pid} desktop height {desk_z:.3f}m > 0.82m")

        # 8. Smart-Object seated benches/chairs/armchairs/sofas/tables/desks seat_z in [0.38 m, 0.52 m]
        #    (excluding high bar stools, floor cushions, elevated transit vehicles, and sleep bunks)
        standard_sit_kinds = {
            "sit_office_chair",
            "sit_diner_booth",
            "sit_plaza_bench",
            "sit_lounge_low",
        }
        checked_seated_props = 0
        for pid, so in self.so_props.items():
            sz_scale = self.calibration.get(pid, (1.0, 1.0, 1.0))[2]
            for slot in so.get("slots", []):
                if slot.get("slot_kind") not in standard_sit_kinds:
                    continue
                seat_hip = slot.get("seat_hip_local_m")
                if not seat_hip:
                    continue
                final_seat_z = float(seat_hip[2]) * sz_scale
                checked_seated_props += 1
                self.assertGreaterEqual(
                    final_seat_z,
                    0.38,
                    f"{pid}/{slot.get('slot_name')} final seat_z={final_seat_z:.3f}m < 0.38m",
                )
                self.assertLessEqual(
                    final_seat_z,
                    0.52,
                    f"{pid}/{slot.get('slot_name')} final seat_z={final_seat_z:.3f}m > 0.52m",
                )
                # Dedicated seated benches/chairs/armchairs/sofas must hit [0.40, 0.51 m] without Z-squashing
                # (mktr_platform_bench_and_shelter_6m builder is updated to 0.48 m pending AWS GLB re-export).
                if any(k in pid for k in ("bench", "chair", "sofa")) and "conference_table" not in pid:
                    self.assertGreaterEqual(
                        final_seat_z,
                        0.40,
                        f"Seated prop {pid} final seat_z={final_seat_z:.3f}m < 0.40m",
                    )
                    self.assertLessEqual(
                        final_seat_z,
                        0.51,
                        f"Seated prop {pid} final seat_z={final_seat_z:.3f}m > 0.51m",
                    )
        self.assertGreaterEqual(checked_seated_props, 15, "Expected >= 15 verified standard seated SmartObject slots")

        # 9. Calibrated CombatCoverLow props retain >= 0.85 m effective crouch-cover protection
        for pid, cover in self.cover_props.items():
            if pid not in self.calibration:
                continue
            if cover.get("cover_overlay") == "CombatCoverLow":
                eff_h = float(cover["effective_cover_height_m"]) * self.calibration[pid][2]
                self.assertGreaterEqual(
                    eff_h,
                    0.85,
                    f"Calibrated CombatCoverLow prop {pid} effective height {eff_h:.3f}m dropped below 0.85m",
                )

    def test_zero_structural_parts_in_calibration_table(self) -> None:
        """Strictly forbids structural walls, floors, stairs, doors, roofs, arches, columns, or building shells."""
        forbidden_arch_prefixes = (
            "oim_",
            "oii_",
            "oif_",
            "cdi_",
            "cdi2_",
            "cdi3_",
            "mc6_",
            "m4_",
            "m45_",
            "ard_",
            "gw_",
            "st2_",
            "mac_",
            "sh3_",
            "rf3_",
            "mn3_",
            "cg1_",
            "urb_",
            "vg_",
            "kwg_",
        )
        offenders: list[str] = []
        for pid in self.calibration:
            low = pid.lower()
            segments = set(low.split("_"))
            hit_segments = sorted(segments & FORBIDDEN_STRUCTURAL_SEGMENTS)
            if hit_segments:
                offenders.append(f"{pid} (matched forbidden structural segment(s) {hit_segments})")
            if any(low.startswith(pref) for pref in forbidden_arch_prefixes):
                offenders.append(f"{pid} (matched forbidden architectural shell/kit prefix)")
            dx, dy, dz = self._get_part_size_m(pid)
            if max(dx, dy) >= 8.0 or dz >= 4.0:
                offenders.append(f"{pid} (macro architectural dimensions {dx:.2f}x{dy:.2f}x{dz:.2f}m)")
        self.assertEqual(offenders, [], f"Structural architectural parts found in calibration table: {offenders}")

    def test_spacesite_cpp_wiring_and_smart_object_parity(self) -> None:
        """SpaceSite.{h,cpp} exposes calibration helpers and feeds the exact calibrated FTransform to HISM & SmartObjects."""
        # Header declarations
        self.assertIn("static FVector GetHumanScalePropCalibration(const FString& PartId);", self.header_text)
        self.assertIn("static FVector ComputeCalibratedPropScale(const FString& PartId, double AuthoredScale);", self.header_text)
        self.assertIn("const FVector& Scale3D,", self.header_text)

        # Authored scale > 1.05 clamp & variant/path normalization
        self.assertIn("NormalizePartKey", self.cpp_text)
        self.assertIn('Key.Find(TEXT("__")', self.cpp_text)
        self.assertIn("NormalizedAuthored > 1.05", self.cpp_text)
        self.assertIn("NormalizedAuthored = 1.0;", self.cpp_text)

        # Main HISM placement loop: calibrated InstTransform feeds BOTH Shapes->AddInstance AND RegisterSitePropInstance
        hism_block_match = re.search(
            r"FVector CalibratedScale = [^;]*ComputeCalibratedPropScale\(BlockNameStr, Scale\);.*?"
            r"FTransform InstTransform = InstanceLocalTransform\([^;]+CalibratedScale,\s*bModularV2\);.*?"
            r"Shapes->AddInstance\(InstTransform,\s*false\);.*?"
            r"const FTransform InstWorldCm = InstTransform \* SiteWorldXf;.*?"
            r"SmartObjectRegistry\.RegisterSitePropInstance\([^;]+BlockNameStr,\s*InstWorldCm,\s*bModularV2\);",
            self.cpp_text,
            re.DOTALL,
        )
        self.assertIsNotNone(
            hism_block_match,
            "Main HISM loop must apply ComputeCalibratedPropScale to InstTransform and pass the exact same "
            "InstTransform to both Shapes->AddInstance and SmartObjectRegistry.RegisterSitePropInstance",
        )
        # Ensure footprint clear box also uses component-wise CalibratedScale
        self.assertIn("const FBox ScaledBox(RawBox.Min * CalibratedScale, RawBox.Max * CalibratedScale);", self.cpp_text)

        # Streamed building interior props loop: calibrated PropLocalCm feeds BOTH RegisterSitePropInstance AND SetRelativeTransform
        stream_block_match = re.search(
            r"const FVector PropCalibratedScale = [^;]*ComputeCalibratedPropScale\(Prop\.PartId,\s*RawPropScale\);.*?"
            r"FTransform PropLocalCm = InstanceLocalTransform\([^;]+PropCalibratedScale,\s*bIsModularV2\);.*?"
            r"const FTransform PropWorldCm = PropLocalCm \* StreamSiteWorldXf;.*?"
            r"SmartObjectRegistry\.RegisterSitePropInstance\([^;]+Prop\.PartId,\s*PropWorldCm,\s*bIsModularV2[^;]*?\).*?"
            r"Comp->SetRelativeTransform\(PropLocalCm\);",
            self.cpp_text,
            re.DOTALL,
        )
        self.assertIsNotNone(
            stream_block_match,
            "Streamed interior prop loop must apply ComputeCalibratedPropScale to PropLocalCm and pass the exact "
            "same PropLocalCm to both SmartObjectRegistry.RegisterSitePropInstance and Comp->SetRelativeTransform",
        )

        # Basic C++ delimiter balance check on both SpaceSite.h and SpaceSite.cpp
        for path, text in ((SPACE_SITE_H, self.header_text), (SPACE_SITE_CPP, self.cpp_text)):
            # Strip line & block comments and string literals roughly for delimiter sanity
            stripped = re.sub(r"//[^\n]*", "", text)
            stripped = re.sub(r"/\*.*?\*/", "", stripped, flags=re.DOTALL)
            stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped)
            self.assertEqual(stripped.count("{"), stripped.count("}"), f"Unbalanced braces in {path.name}")
            self.assertEqual(stripped.count("("), stripped.count(")"), f"Unbalanced parens in {path.name}")


if __name__ == "__main__":
    unittest.main()
