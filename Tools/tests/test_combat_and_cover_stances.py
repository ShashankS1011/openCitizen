#!/usr/bin/env python3
"""Offline Verification Suite for Phase B Vertical Slice 2 Combat, Cover, Armed Patrol & Hand-to-Hand Spec.

`Tools/tests/test_combat_and_cover_stances.py`

Pure CPU verification (< 0.3s, zero UE runtime dependency) enforcing:
  1. Schema validity (`spacegame_combat_and_cover_stances_v1`), planet-up coordinate policy,
     and skeleton/Control-Rig alignment with `metahuman_anim_manifest.json`.
  2. 100% verbatim parity with `ESpaceLocomotionOverlay` in `SpaceNpcSchedule.h` and
     calibrated speeds, accelerations, turn rates, inertialization blend times, hand IK flags,
     and `PoseSearchDatabaseTag`s in `SpaceNpcSchedule.cpp`.
  3. 100% parity with `metahuman_anim_manifest.json` PoseSearch schemas/databases, ChooserTable,
     `allowed_hand_ik_modes`, and `spine_02`/`clavicle_l`/`clavicle_r` upper-body blend bones.
  4. Strict monotonic speed hierarchies across both combat/cover and prop-carry overlays.
  5. Stance-specific combat mechanics (muzzle discipline, 8-way ADS aim offset & recoil,
     low/high cover transitions, CQC 0.85-1.15 m grappling & 6 melee montage slots, crate/drink transitions).
  6. Automatic Tactical Cover Prop Classifier parity across all 8 required deployed prop families
     (`cargo_crate`, `bar_counter`, `diner_booth`, `plaza_bench`, `console_panel`, `workbench`,
     `bulkhead_corner`, `concrete_barrier`) with exact `prop_interaction_registry.json` & binary `.glb`
     bounds, cover height bounds (`0.85-1.35 m` Low, `>= 1.80 m` High), and collision-free peek offsets.
  7. Ship seated combat controls (`sit_turret_gunner`, `sit_pilot_helm`, `sit_engineering_chair`)
     dual-hand IK recipes matching `metahuman_anim_manifest.json`.
"""

from __future__ import annotations

import json
import math
import re
import struct
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
REGISTRY_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
SCHEDULE_H_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceNpcSchedule.h"
SCHEDULE_CPP_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcSchedule.cpp"

REQUIRED_STANCES = (
    "ArmedPatrolRifleLow",
    "ArmedAimRifle",
    "CombatCoverLow",
    "CombatCoverHigh",
    "HandToHandGuard",
    "CarryCargoCrateTwoHand",
    "HoldDrinkGlass",
)

REQUIRED_COVER_FAMILIES = (
    "cargo_crate",
    "bar_counter",
    "diner_booth",
    "plaza_bench",
    "console_panel",
    "workbench",
    "bulkhead_corner",
    "concrete_barrier",
)

REQUIRED_SHIP_STATIONS = (
    "sit_turret_gunner",
    "sit_pilot_helm",
    "sit_engineering_chair",
)


def parse_cpp_locomotion_overlays_h(src: str) -> list[str]:
    match = re.search(r"enum class ESpaceLocomotionOverlay\s*:\s*uint8\s*\{([^}]+)\}", src, re.S)
    if not match:
        raise AssertionError("Could not locate ESpaceLocomotionOverlay in SpaceNpcSchedule.h")
    body = re.sub(r"//.*", "", match.group(1))
    vals = [tok.split("=")[0].strip() for tok in body.split(",") if tok.strip()]
    return [v for v in vals if v != "Count"]


def parse_cpp_layer_specs(src: str) -> dict[str, dict[str, Any]]:
    fn_match = re.search(
        r"FSpaceLocomotionLayerSpec\s+FSpaceNpcDailySchedule::GetLocomotionLayerSpec\s*\([^)]*\)\s*\{(.*?)\n\}",
        src,
        re.S,
    )
    if not fn_match:
        raise AssertionError("Could not locate GetLocomotionLayerSpec in SpaceNpcSchedule.cpp")
    body = fn_match.group(1)

    tag_map = dict(re.findall(r'static const FName\s+(\w+)\s*\(\s*TEXT\("([^"]+)"\)\s*\)\s*;', body))
    specs: dict[str, dict[str, Any]] = {}

    case_pat = re.compile(r"case\s+ESpaceLocomotionOverlay::(\w+)\s*:(.*?)break;", re.S)
    for m in case_pat.finditer(body):
        overlay = m.group(1)
        blk = m.group(2)

        def grab_float(field: str, default: float = 0.0) -> float:
            fm = re.search(rf"Spec\.{field}\s*=\s*([0-9.]+)f?\s*;", blk)
            return float(fm.group(1)) if fm else default

        def grab_bool(field: str, default: bool) -> bool:
            bm = re.search(rf"Spec\.{field}\s*=\s*(true|false)\s*;", blk)
            return (bm.group(1) == "true") if bm else default

        tm = re.search(r"Spec\.PoseSearchDatabaseTag\s*=\s*(\w+)\s*;", blk)
        tag_val = tag_map.get(tm.group(1), "") if tm else ""

        specs[overlay] = {
            "max_speed_cm_per_sec": grab_float("MaxSpeedCmPerSec", 135.0),
            "max_accel_cm_per_sec2": grab_float("MaxAccelCmPerSec2", 420.0),
            "turn_rate_deg_per_sec": grab_float("TurnRateDegPerSec", 240.0),
            "inertialization_sec": grab_float("InertializationBlendSec", 0.22),
            "use_upper_body_overlay": grab_bool("bUseUpperBodyOverlay", False),
            "requires_left_hand_ik": grab_bool("bRequiresLeftHandIK", False),
            "requires_right_hand_ik": grab_bool("bRequiresRightHandIK", False),
            "allow_turn_in_place": grab_bool("bAllowTurnInPlace", True),
            "allow_foot_lock_ik": grab_bool("bAllowFootLockIK", True),
            "pose_search_database_tag": tag_val,
        }
    return specs


def glb_zup_bounds(path: Path) -> dict[str, list[float]]:
    data = path.read_bytes()
    jlen = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20 : 20 + jlen])
    mn = [1e9, 1e9, 1e9]
    mx = [-1e9, -1e9, -1e9]
    for acc in j.get("accessors", []):
        if acc.get("type") == "VEC3" and "min" in acc and "max" in acc:
            a, b = acc["min"], acc["max"]
            zmin = [a[0], -b[2], a[1]]
            zmax = [b[0], -a[2], b[1]]
            for i in range(3):
                mn[i] = min(mn[i], zmin[i])
                mx[i] = max(mx[i], zmax[i])
    mn = [round(v, 3) for v in mn]
    mx = [round(v, 3) for v in mx]
    sz = [round(mx[i] - mn[i], 3) for i in range(3)]
    return {"min": mn, "max": mx, "size": sz}


def point_outside_xy_aabb_clearance(pt: list[float], bounds: dict[str, list[float]]) -> float:
    mn = bounds["min"]
    mx = bounds["max"]
    dx = max(mn[0] - pt[0], 0.0, pt[0] - mx[0])
    dy = max(mn[1] - pt[1], 0.0, pt[1] - mx[1])
    return math.hypot(dx, dy)


class TestCombatAndCoverStances(unittest.TestCase):
    spec: dict[str, Any]
    manifest: dict[str, Any]
    registry: dict[str, Any]
    cpp_overlays: list[str]
    cpp_specs: dict[str, dict[str, Any]]
    manifest_overlays: dict[str, dict[str, Any]]
    reg_props_by_id: dict[str, dict[str, Any]]
    reg_held_props: set[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.cpp_overlays = parse_cpp_locomotion_overlays_h(SCHEDULE_H_PATH.read_text(encoding="utf-8"))
        cls.cpp_specs = parse_cpp_layer_specs(SCHEDULE_CPP_PATH.read_text(encoding="utf-8"))
        cls.manifest_overlays = {
            item["overlay_id"]: item for item in cls.manifest["locomotion_and_combat_overlays"]
        }
        cls.reg_props_by_id = {p["part_id"]: p for p in cls.registry["props"]}
        cls.reg_held_props = {
            hp
            for p in cls.registry["props"]
            for s in p["slots"]
            for hp in s.get("held_prop_pool", [])
        }

    def test_01_schema_and_planet_up_skeleton_parity(self) -> None:
        self.assertEqual(self.spec.get("schema"), "spacegame_combat_and_cover_stances_v1")
        self.assertEqual(self.spec.get("target_engine"), self.manifest.get("target_engine"))

        # Verify planet-up tangent-plane coordinate conventions match metahuman_anim_manifest.json.
        pol = self.spec["planet_up_coordinate_policy"]
        mpol = self.manifest["planet_up_coordinate_policy"]
        for key in (
            "trajectory_frame",
            "foot_ik_trace_axis",
            "foot_ik_trace_up_cm",
            "foot_ik_trace_down_cm",
            "straighten_spine_disabled_for_metahumans",
        ):
            self.assertEqual(pol[key], mpol[key], f"planet_up_coordinate_policy mismatch on {key}")

        skel = self.spec["skeleton_and_blend_bones"]
        mskel = self.manifest["skeleton_and_retarget_pipeline"]
        self.assertEqual(skel["target_metahuman_body_skeleton"], mskel["target_metahuman_body_skeleton"])
        self.assertEqual(skel["control_rig_fbik"], mskel["control_rig_fbik"])
        self.assertEqual(skel["body_anim_bp"], mskel["body_anim_bp"])
        self.assertEqual(skel["upper_body_blend_root_bone"], mskel["layered_blend_upper_body_bone"])
        self.assertEqual(skel["upper_body_blend_bones"], ["spine_02", "clavicle_l", "clavicle_r"])

    def test_02_exact_cpp_enum_and_speed_parity(self) -> None:
        self.assertEqual(len(self.cpp_overlays), 16, "SpaceNpcSchedule.h should define 16 overlays")
        stances = self.spec["armed_and_prop_stances"]

        for name in REQUIRED_STANCES:
            self.assertIn(name, self.cpp_overlays, f"{name} missing from ESpaceLocomotionOverlay in SpaceNpcSchedule.h")
            self.assertIn(name, self.cpp_specs, f"{name} missing from GetLocomotionLayerSpec in SpaceNpcSchedule.cpp")
            self.assertIn(name, stances, f"{name} missing from combat_cover_and_weapon_stances.json")

            entry = stances[name]
            cpp = self.cpp_specs[name]
            self.assertEqual(entry["overlay_id"], name)
            self.assertEqual(entry["cpp_enum"], f"ESpaceLocomotionOverlay::{name}")
            self.assertAlmostEqual(entry["max_speed_cm_per_sec"], cpp["max_speed_cm_per_sec"], places=4)
            self.assertAlmostEqual(entry["max_speed_mps"], cpp["max_speed_cm_per_sec"] / 100.0, places=4)
            self.assertAlmostEqual(entry["max_accel_cm_per_sec2"], cpp["max_accel_cm_per_sec2"], places=4)
            self.assertAlmostEqual(entry["turn_rate_deg_per_sec"], cpp["turn_rate_deg_per_sec"], places=4)
            self.assertAlmostEqual(entry["inertialization_sec"], cpp["inertialization_sec"], places=4)
            self.assertEqual(entry["use_upper_body_overlay"], cpp["use_upper_body_overlay"])
            self.assertEqual(entry["requires_left_hand_ik"], cpp["requires_left_hand_ik"])
            self.assertEqual(entry["requires_right_hand_ik"], cpp["requires_right_hand_ik"])
            self.assertEqual(entry["allow_turn_in_place"], cpp["allow_turn_in_place"])
            self.assertEqual(entry["allow_foot_lock_ik"], cpp["allow_foot_lock_ik"])
            self.assertEqual(entry["pose_search_database_tag"], cpp["pose_search_database_tag"])

        # Verify reference civilian locomotion speeds match SpaceNpcSchedule.cpp verbatim.
        ref_speeds = self.spec["speed_hierarchy_contracts"]["reference_civilian_speeds_cm_per_sec"]
        for ref_name, ref_spd in ref_speeds.items():
            self.assertIn(ref_name, self.cpp_specs)
            self.assertAlmostEqual(ref_spd, self.cpp_specs[ref_name]["max_speed_cm_per_sec"], places=4)

    def test_03_manifest_parity_blend_bones_and_ik_bounds(self) -> None:
        allowed_ik = set(self.manifest["allowed_hand_ik_modes"])
        stances = self.spec["armed_and_prop_stances"]

        for name, entry in stances.items():
            self.assertIn(name, self.manifest_overlays, f"{name} missing from metahuman_anim_manifest.json")
            m_ov = self.manifest_overlays[name]
            self.assertEqual(entry["category"], m_ov["category"])
            self.assertEqual(entry["pose_search_schema"], m_ov["pose_search_schema"])
            self.assertEqual(entry["pose_search_database"], m_ov["pose_search_database"])
            self.assertEqual(entry["chooser_table"], m_ov["chooser_table"])
            self.assertIn(entry["hand_ik_mode"], allowed_ik)
            self.assertEqual(entry["hand_ik_mode"], m_ov["hand_ik_mode"])

            # Inertialization blend time bounds [0.15, 0.30] s.
            blend_sec = entry["inertialization_sec"]
            self.assertTrue(0.15 <= blend_sec <= 0.30, f"{name} inertialization_sec={blend_sec} out of [0.15, 0.30]")

            # Upper-body blend bones (spine_02 + clavicle_l + clavicle_r) with normalized [0..1] weights.
            ub = entry["upper_body_blend"]
            self.assertEqual(ub["primary_bone"], "spine_02")
            bones = [bf["bone"] for bf in ub["branch_filters"]]
            self.assertEqual(bones, ["spine_02", "clavicle_l", "clavicle_r"])
            for bf in ub["branch_filters"]:
                self.assertTrue(0.0 <= bf["weight"] <= 1.0, f"{name}.{bf['bone']} blend weight out of [0..1]")

            # Hand IK blend weights & finite local offsets.
            hik = entry["hand_ik_targets"]
            for wk in ("left_hand_ik_weight", "right_hand_ik_weight"):
                self.assertTrue(0.0 <= hik[wk] <= 1.0, f"{name}.{wk} out of [0..1]")
            for k, val in hik.items():
                if k.endswith("_local_m"):
                    self.assertEqual(len(val), 3)
                    self.assertTrue(all(math.isfinite(x) for x in val))
                    self.assertLessEqual(math.sqrt(sum(x * x for x in val)), 1.0, f"{name}.{k} offset > 1 m")

    def test_04_strict_monotonic_speed_hierarchies(self) -> None:
        stances = self.spec["armed_and_prop_stances"]
        refs = self.spec["speed_hierarchy_contracts"]["reference_civilian_speeds_cm_per_sec"]

        # Combat hierarchy: 0 < CombatCoverLow < CombatCoverHigh < ArmedAimRifle < ArmedPatrolRifleLow < HandToHandGuard < Jog
        combat_order = self.spec["speed_hierarchy_contracts"]["combat_monotonic_order"]
        self.assertEqual(
            combat_order,
            ["CombatCoverLow", "CombatCoverHigh", "ArmedAimRifle", "ArmedPatrolRifleLow", "HandToHandGuard"],
        )
        prev = 0.0
        for ov in combat_order:
            spd = stances[ov]["max_speed_cm_per_sec"]
            self.assertGreater(spd, prev, f"Combat speed hierarchy violated at {ov} ({spd} <= {prev})")
            prev = spd
        self.assertLess(prev, refs["Jog"])

        # Prop-carry hierarchy: 0 < CarryCargoCrateTwoHand < HoldDrinkGlass < RelaxedWalk < BriskWalk < Jog
        carry_order = self.spec["speed_hierarchy_contracts"]["prop_carry_monotonic_order"]
        self.assertEqual(carry_order, ["CarryCargoCrateTwoHand", "HoldDrinkGlass"])
        self.assertGreater(stances["CarryCargoCrateTwoHand"]["max_speed_cm_per_sec"], 0.0)
        self.assertLess(
            stances["CarryCargoCrateTwoHand"]["max_speed_cm_per_sec"],
            stances["HoldDrinkGlass"]["max_speed_cm_per_sec"],
        )
        self.assertLess(stances["HoldDrinkGlass"]["max_speed_cm_per_sec"], refs["RelaxedWalk"])
        self.assertLess(refs["RelaxedWalk"], refs["BriskWalk"])
        self.assertLess(refs["BriskWalk"], refs["Jog"])

    def test_05_stance_specific_combat_cqc_and_prop_contracts(self) -> None:
        stances = self.spec["armed_and_prop_stances"]

        # ArmedPatrolRifleLow muzzle discipline
        patrol = stances["ArmedPatrolRifleLow"]
        self.assertTrue(patrol["muzzle_discipline"]["muzzle_safe"])
        self.assertLess(patrol["muzzle_discipline"]["low_ready_pitch_deg"], 0.0)

        # ArmedAimRifle 8-way aim offset & recoil additive
        aim = stances["ArmedAimRifle"]
        self.assertEqual(aim["aim_offset_8way"]["strafe_directions"], 8)
        self.assertEqual(aim["aim_offset_8way"]["asset"], "/Game/Animation/MetaHuman/Combat/MH_Rifle_ADS_AimOffset")
        self.assertGreater(aim["recoil_additive_impulse"]["kickback_cm"], 0.0)
        self.assertGreater(aim["recoil_additive_impulse"]["recovery_sec"], 0.0)

        # CombatCoverLow height range [0.85, 1.35] & pop-up / lean transitions
        low = stances["CombatCoverLow"]
        self.assertEqual(low["cover_geometry_contract"]["height_range_m"], [0.85, 1.35])
        for tr_key in ("enter_low_cover", "popup_over_fire", "lean_left_fire", "lean_right_fire", "exit_low_cover"):
            self.assertIn(tr_key, low["transitions"])
            tr = low["transitions"][tr_key]
            self.assertTrue(tr["montage_asset"].startswith("/Game/Animation/"))
            self.assertTrue(0.08 <= tr["blend_sec"] <= 0.35)

        # CombatCoverHigh min height >= 1.80 & left/right corner peek transitions
        high = stances["CombatCoverHigh"]
        self.assertGreaterEqual(high["cover_geometry_contract"]["min_height_m"], 1.80)
        self.assertLess(
            low["cover_geometry_contract"]["crouch_capsule_half_height_cm"],
            high["cover_geometry_contract"]["stand_capsule_half_height_cm"],
        )
        for tr_key in ("enter_high_cover", "corner_peek_left_fire", "corner_peek_right_fire", "exit_high_cover"):
            self.assertIn(tr_key, high["transitions"])
            self.assertTrue(high["transitions"][tr_key]["montage_asset"].startswith("/Game/Animation/"))

        # HandToHandGuard grappling distance [0.85, 1.15] & 6 melee montage slots
        cqc = stances["HandToHandGuard"]
        self.assertEqual(cqc["cqc_engagement_contract"]["paired_grappling_distance_m"], [0.85, 1.15])
        for move in ("jab", "cross", "hook", "block", "dodge", "hit_react"):
            self.assertIn(move, cqc["montage_slots"])
            mv = cqc["montage_slots"][move]
            self.assertTrue(mv["asset"].startswith("/Game/Animation/"))
            self.assertGreater(mv["duration_sec"], 0.20)
            self.assertTrue(0.04 <= mv["blend_in_sec"] <= 0.25)
            self.assertTrue(0.08 <= mv["blend_out_sec"] <= 0.30)

        # Prop-carry transitions & held prop registry parity
        crate = stances["CarryCargoCrateTwoHand"]["prop_transitions"]
        self.assertEqual(crate["pickup_contextual_anim"], "/Game/Animation/Contextual/CA_Crate_Pickup")
        self.assertEqual(crate["drop_contextual_anim"], "/Game/Animation/Contextual/CA_Crate_Drop")
        for hp in crate["held_prop_pool"]:
            self.assertIn(hp, self.reg_held_props)

        drink = stances["HoldDrinkGlass"]["prop_transitions"]
        for hp in drink["held_prop_pool"]:
            self.assertIn(hp, self.reg_held_props)

    def test_06_tactical_cover_prop_classifier_and_real_glb_bounds(self) -> None:
        clf = self.spec["tactical_cover_prop_classifier"]
        rules = clf["classification_rules"]
        self.assertEqual(rules["low_cover_effective_height_range_m"], [0.85, 1.35])
        self.assertGreaterEqual(rules["high_cover_min_effective_height_m"], 1.80)

        fams = clf["prop_families"]
        for req_fam in REQUIRED_COVER_FAMILIES:
            self.assertIn(req_fam, fams, f"Missing required tactical cover prop family: {req_fam}")
            self.assertGreaterEqual(len(fams[req_fam]["props"]), 1)

        low_count = 0
        high_count = 0
        for fam_key, fam_obj in fams.items():
            self.assertEqual(fam_obj["family"], fam_key)
            for prop in fam_obj["props"]:
                pid = prop["part_id"]
                cov = prop["cover_overlay"]
                self.assertIn(cov, ("CombatCoverLow", "CombatCoverHigh"))
                bounds = prop["mesh_bounds_local_m"]
                eff_h = prop["effective_cover_height_m"]

                # Verify exact bounds parity against prop_interaction_registry.json or live binary .glb!
                if prop["bounds_source"] == "prop_interaction_registry":
                    self.assertIn(pid, self.reg_props_by_id, f"{pid} not found in prop_interaction_registry.json")
                    reg_b = self.reg_props_by_id[pid]["mesh_bounds_local_m"]
                    self.assertEqual(bounds, reg_b, f"{pid} bounds drifted from prop_interaction_registry.json")
                elif prop["bounds_source"] == "binary_glb_vertices":
                    glb_path = REPO_ROOT / prop["source_ref"]
                    self.assertTrue(glb_path.is_file(), f"Missing source GLB for {pid}: {glb_path}")
                    live_b = glb_zup_bounds(glb_path)
                    for axis in ("min", "max", "size"):
                        for i in range(3):
                            self.assertAlmostEqual(
                                bounds[axis][i],
                                live_b[axis][i],
                                delta=0.005,
                                msg=f"{pid} binary GLB bounds mismatch on {axis}[{i}]",
                            )
                else:
                    self.fail(f"Unexpected bounds_source {prop['bounds_source']} on {pid}")

                # Cover height contract validation.
                if cov == "CombatCoverLow":
                    low_count += 1
                    self.assertTrue(
                        0.85 <= eff_h <= 1.35,
                        f"{pid} CombatCoverLow effective_cover_height_m={eff_h} outside [0.85, 1.35]",
                    )
                    self.assertTrue(prop["allow_popup_fire"])
                    self.assertIn("popup_peek_local_m", prop)
                    self.assertGreaterEqual(
                        prop["popup_peek_local_m"][2],
                        eff_h + 0.25,
                        f"{pid} popup peek height must clear cover lip by >= 0.25 m",
                    )
                else:
                    high_count += 1
                    self.assertGreaterEqual(
                        eff_h,
                        1.80,
                        f"{pid} CombatCoverHigh effective_cover_height_m={eff_h} < 1.80 m",
                    )
                    self.assertFalse(prop["allow_popup_fire"])
                    self.assertNotIn("popup_peek_local_m", prop)

                # Geometric clearance: anchor and left/right peeks must lie strictly outside mesh XY AABB!
                anchor_clr = point_outside_xy_aabb_clearance(prop["cover_anchor_local_m"], bounds)
                self.assertGreaterEqual(
                    anchor_clr,
                    0.35,
                    f"{pid} cover_anchor_local_m clearance {anchor_clr:.3f}m < 0.35m",
                )
                left_clr = point_outside_xy_aabb_clearance(prop["left_peek_local_m"], bounds)
                right_clr = point_outside_xy_aabb_clearance(prop["right_peek_local_m"], bounds)
                self.assertGreaterEqual(left_clr, 0.35, f"{pid} left_peek clearance {left_clr:.3f}m < 0.35m")
                self.assertGreaterEqual(right_clr, 0.35, f"{pid} right_peek clearance {right_clr:.3f}m < 0.35m")

                facing = prop["cover_facing_local"]
                self.assertAlmostEqual(math.sqrt(sum(c * c for c in facing)), 1.0, places=4)
                self.assertAlmostEqual(facing[2], 0.0, places=4)

        self.assertGreaterEqual(low_count, 12)
        self.assertGreaterEqual(high_count, 8)

    def test_07_ship_seated_combat_controls_parity(self) -> None:
        controls = self.spec["ship_seated_combat_controls"]
        recipes = self.manifest["slot_kind_recipes"]

        for sk in REQUIRED_SHIP_STATIONS:
            self.assertIn(sk, controls, f"Missing ship control recipe: {sk}")
            self.assertIn(sk, recipes, f"{sk} missing from metahuman_anim_manifest.json slot_kind_recipes")

            ctrl = controls[sk]
            m_rec = recipes[sk]
            ov = ctrl["overlay_id"]
            self.assertEqual(ctrl["slot_kind"], sk)
            self.assertEqual(ctrl["prop_families"], m_rec["prop_families"])
            self.assertIn(ctrl["contextual_anim"], m_rec["contextual_anim_assets"])
            self.assertEqual(ov, m_rec["upper_body_overlay"])
            self.assertEqual(ctrl["hand_ik_mode"], m_rec["hand_ik_mode"])
            self.assertEqual(ctrl["foot_lock_mode"], m_rec["foot_lock_mode"])
            self.assertEqual(ctrl["cpp_enum"], f"ESpaceLocomotionOverlay::{ov}")

            # Match SpaceNpcSchedule.cpp stationary seated speed & inertialization verbatim.
            self.assertAlmostEqual(ctrl["max_speed_cm_per_sec"], self.cpp_specs[ov]["max_speed_cm_per_sec"], places=4)
            self.assertAlmostEqual(ctrl["max_speed_cm_per_sec"], 0.0, places=4)
            self.assertAlmostEqual(ctrl["inertialization_sec"], self.cpp_specs[ov]["inertialization_sec"], places=4)

            ik = ctrl["dual_hand_ik_recipe"]
            self.assertTrue(0.8 <= ik["left_hand_ik_weight"] <= 1.0)
            self.assertTrue(0.8 <= ik["right_hand_ik_weight"] <= 1.0)
            self.assertTrue(ik["left_hand_socket"])
            self.assertTrue(ik["right_hand_socket"])

            # Verify referenced loop montages exist in metahuman_anim_manifest.json loop_pose_variants.
            m_loops = set(m_rec["loop_pose_variants"])
            for k, v in ik.items():
                if k.endswith("_montage"):
                    self.assertIn(v, m_loops, f"{sk}.{k} ({v}) not in manifest loop_pose_variants")

        # Engineering overhead breaker reach sanity
        eng_ik = controls["sit_engineering_chair"]["dual_hand_ik_recipe"]
        self.assertEqual(eng_ik["overhead_breaker_socket"], "OverheadBreaker_R")
        self.assertTrue(0.50 <= eng_ik["overhead_reach_max_arm_m"] <= 0.85)


if __name__ == "__main__":
    unittest.main()
