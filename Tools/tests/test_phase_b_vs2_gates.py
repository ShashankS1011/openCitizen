#!/usr/bin/env python3
"""Phase B Vertical Slice 2 Combat, Tactical Cover, Crate Carry & Showcase Gate Suite.

`Tools/tests/test_phase_b_vs2_gates.py`

Fast offline Python verification (< 0.5s, zero UE / AWS / Pillow dependencies) validating
Phase B Vertical Slice 2 contracts, player combat/cover/crate bridge, 8-shot live combat
showcase, and zero Vertical Slice 1 regressions:
  1. 25 Tactical Cover Props Contract (`combat_cover_and_weapon_stances.json`):
       - Exact 8 cover prop families, 25 total cover props (17 CombatCoverLow in
         [0.85..1.35] m with popup fire enabled, 8 CombatCoverHigh >= 1.80 m with popup
         fire disabled), unit cover normals, valid peek offsets, and 3 ship seated controls.
  2. 5 VS2 Combat Overlays & 43 VS2 Assets (`verify_gasp_clip_coverage.py` + canonical JSONs):
       - Exact 5 VS2 combat overlays (ArmedPatrolRifleLow, ArmedAimRifle, CombatCoverLow,
         CombatCoverHigh, HandToHandGuard) with strict combat & carry speed monotonicity.
       - Exact 184 total catalog assets = 141 VS1 + 43 VS2 (32 VS2 GASP + 11 VS2 Custom).
  3. Additive Seam A VS2 Bridge Fields & Smart-Object Registry Bits:
       - All 22 VS1 fields preserved + all 10 locked VS2 additive fields on
         `FSpaceNpcAnimBridgeState` in `SpaceAnimInstance.h`.
       - Bits 0..16 preserved + bits 17..19 (`CombatCoverLow`, `CombatCoverHigh`,
         `SitTurretGunner`), `CoverAny`, and `ClaimBestTacticalCover` in
         `SpaceSmartObjectRegistry.h`.
  4. Player Combat, Two-Handed Crate Carry & Tactical Cover Bridge (`SpaceCharacter.{h,cpp}`):
       - Additive `FCommands` (`bAim`, `bToggleCover`, `bMelee`), isolated `[E]` civilian
         mask excluding `CoverAny`, `[C]` tactical cover claim & clean auto-release (zero
         leaked claims), `CarryCargoCrateTwoHand` dual-hand `Carried->GetActorTransform()`
         IK, Rifle/Pistol overlays + `bWeaponPistol` + recoil pulse, and `HandToHandGuard`
         CQC melee slot.
  5. `SpaceCombatShowcase.cpp` 8-Shot Contract (`-PlanetCombatShowcase`):
       - Exact `SpaceCombatShowcaseDetail::FContext`, `FTelemetry`, `Tick()`, 8 shots
         (`combat_live_1.png` .. `combat_live_8.png`), `combat_live_report.json`,
         `[combat_live] shot_i=` & `[combat_live] done` sentinels, `SetActorTickEnabled(false)`
         + `AlwaysTickPoseAndRefreshBones`, `+350 cm` ground trace, built-only `cast.json`
         MetaHuman roles, and all 8 VS2 combat/cover/crate/CQC/ship-turret domains.
  6. Zero Vertical Slice 1 Regressions:
       - `prop_interaction_registry.json` (49 props, 24 families, 33,981 live slots),
         `metahuman_anim_manifest.json` (18 recipes, 16 overlays, 4 facial moods),
         `ESpaceLocomotionOverlay` (16 overlays), and `SpaceNpcLivingShowcase.cpp` intact.

Usage:
    python3 -m unittest Tools/tests/test_phase_b_vs2_gates.py -v
"""

from __future__ import annotations

import importlib.util
import json
import math
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_PUBLIC = REPO_ROOT / "Source" / "SpaceGame" / "Public"
SRC_PRIVATE = REPO_ROOT / "Source" / "SpaceGame" / "Private"
SMART_OBJECTS_DIR = REPO_ROOT / "Content" / "Animation" / "SmartObjects"
METAHUMANS_CAST_PATH = REPO_ROOT / "Content" / "MetaHumans" / "cast.json"
TOOLS_UNREAL = REPO_ROOT / "Tools" / "unreal"

COMBAT_SPEC_PATH = SMART_OBJECTS_DIR / "combat_cover_and_weapon_stances.json"
ANIM_MANIFEST_PATH = SMART_OBJECTS_DIR / "metahuman_anim_manifest.json"
PROP_REGISTRY_PATH = SMART_OBJECTS_DIR / "prop_interaction_registry.json"

SPACE_ANIM_H = SRC_PUBLIC / "SpaceAnimInstance.h"
SPACE_REGISTRY_H = SRC_PUBLIC / "SpaceSmartObjectRegistry.h"
SPACE_SCHEDULE_H = SRC_PUBLIC / "SpaceNpcSchedule.h"
SPACE_CHARACTER_H = SRC_PUBLIC / "SpaceCharacter.h"
SPACE_CHARACTER_CPP = SRC_PRIVATE / "SpaceCharacter.cpp"
SPACE_COMBAT_SHOWCASE_CPP = SRC_PRIVATE / "SpaceCombatShowcase.cpp"
SPACE_NPC_LIVING_SHOWCASE_CPP = SRC_PRIVATE / "SpaceNpcLivingShowcase.cpp"

EXPECTED_8_COVER_FAMILIES: frozenset[str] = frozenset(
    {
        "cargo_crate",
        "bar_counter",
        "diner_booth",
        "plaza_bench",
        "console_panel",
        "workbench",
        "bulkhead_corner",
        "concrete_barrier",
    }
)

EXPECTED_5_VS2_COMBAT_OVERLAYS: tuple[str, ...] = (
    "CombatCoverLow",
    "CombatCoverHigh",
    "ArmedAimRifle",
    "ArmedPatrolRifleLow",
    "HandToHandGuard",
)

EXPECTED_22_VS1_BRIDGE_FIELDS: tuple[str, ...] = (
    "bMetaHumanPipelineActive",
    "PlanetUpWorld",
    "DesiredGroundVelLocalCm",
    "FacingYawDeltaRad",
    "LayerSpec",
    "bInSmartObjectSlot",
    "ActiveSlotKind",
    "ContextualAnimAssetPath",
    "SeatHipTargetWorldCm",
    "bHasSeatHipTarget",
    "LeftHandIKWorldCm",
    "RightHandIKWorldCm",
    "HandIKAlpha",
    "HeldPropId",
    "LookAtWorldCm",
    "bHasLookAtTarget",
    "Mood",
    "Gesture",
    "FacialWeights",
    "bIsSpeaking",
    "bYieldingToPlayer",
    "ViewerDistanceCm",
)

EXPECTED_10_VS2_BRIDGE_FIELDS: tuple[tuple[str, str], ...] = (
    ("FVector", "CoverNormalWorld"),
    ("FVector", "CoverPeekWorldCm"),
    ("uint8", "CoverPeekMode"),
    ("bool", "bWeaponPistol"),
    ("float", "AimOffsetYawDeg"),
    ("float", "AimOffsetPitchDeg"),
    ("float", "WeaponForegripIKAlpha"),
    ("uint32", "RecoilPulseId"),
    ("uint32", "MeleeActionId"),
    ("FName", "ActiveCombatMontageSlot"),
)

EXPECTED_17_VS1_SLOT_BITS: tuple[tuple[str, int], ...] = (
    ("SitOfficeChair", 0),
    ("SitDinerBooth", 1),
    ("SitBarStoolHigh", 2),
    ("SitPlazaBench", 3),
    ("SitTransitBench", 4),
    ("SitLoungeLow", 5),
    ("SitFloorCushion", 6),
    ("LieBunkSleep", 7),
    ("StandVendorCounter", 8),
    ("StandKioskBrowse", 9),
    ("StandConsoleOperate", 10),
    ("StandWorkbenchRepair", 11),
    ("StandButtonPress", 12),
    ("StandCratePickupDrop", 13),
    ("StandElevatorRide", 14),
    ("SitPilotHelm", 15),
    ("SitEngineeringChair", 16),
)

EXPECTED_3_VS2_SLOT_BITS: tuple[tuple[str, int], ...] = (
    ("CombatCoverLow", 17),
    ("CombatCoverHigh", 18),
    ("SitTurretGunner", 19),
)

EXPECTED_CONTEXT_FIELDS: tuple[str, ...] = (
    "World",
    "PC",
    "ActiveSite",
    "ActiveShip",
    "Step",
    "Elapsed",
    "bDone",
)


def strip_cpp_comments(src: str) -> str:
    """Remove C++ // and /* ... */ comments while preserving string literals."""
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
        elif c == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif c in ('"', "'"):
            quote = c
            out.append(c)
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\" and i + 1 < n:
                    out.append(src[i : i + 2])
                    i += 2
                else:
                    out.append(src[i])
                    i += 1
            if i < n:
                out.append(src[i])
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def extract_braced_block(src: str, open_brace_idx: int) -> str:
    """Return substring inside balanced `{ ... }` starting at open_brace_idx."""
    depth = 0
    for idx in range(open_brace_idx, len(src)):
        ch = src[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[open_brace_idx + 1 : idx]
    raise ValueError("Unbalanced braces while parsing C++ source")


def extract_named_block(src: str, header_regex: str) -> str:
    """Find a C++ struct/class/enum/namespace definition header and return its braced body."""
    match = re.search(header_regex, src)
    if not match:
        raise AssertionError(f"Could not locate C++ block matching regex: {header_regex}")
    brace_idx = src.find("{", match.end() - 1)
    if brace_idx < 0:
        raise AssertionError(f"Missing opening brace for regex: {header_regex}")
    return extract_braced_block(src, brace_idx)


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_verify_gasp_module():
    """Import Tools/unreal/verify_gasp_clip_coverage.py directly without mutating sys.path."""
    script_path = TOOLS_UNREAL / "verify_gasp_clip_coverage.py"
    spec = importlib.util.spec_from_file_location("verify_gasp_clip_coverage_vs2", script_path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"Unable to load module spec for {script_path}")
    mod = importlib.util.module_from_spec(spec)
    # Register in sys.modules so @dataclass type-annotation resolution works under Python 3.12+
    import sys

    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestPhaseBVS2Gates(unittest.TestCase):
    """Cross-lane Phase B Vertical Slice 2 integrity, combat bridge & showcase gates."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.combat_spec = load_json(COMBAT_SPEC_PATH)
        cls.anim_manifest = load_json(ANIM_MANIFEST_PATH)
        cls.prop_registry = load_json(PROP_REGISTRY_PATH)
        cls.cast_json = load_json(METAHUMANS_CAST_PATH)
        cls.verify_gasp = load_verify_gasp_module()

    # ------------------------------------------------------------------
    # 1. 25 Tactical Cover Props Contract
    # ------------------------------------------------------------------
    def test_01_tactical_cover_props_25_contract(self) -> None:
        spec = self.combat_spec
        self.assertEqual(spec.get("schema"), "spacegame_combat_and_cover_stances_v1")

        policy = spec.get("planet_up_coordinate_policy", {})
        self.assertTrue(policy.get("straighten_spine_disabled_for_metahumans"))
        self.assertEqual(policy.get("cover_normal_projection"), "character_tangent_plane_local")
        self.assertEqual(policy.get("trajectory_frame"), "character_tangent_plane_local")

        classifier = spec.get("tactical_cover_prop_classifier", {})
        families = classifier.get("prop_families", {})
        self.assertEqual(
            set(families.keys()),
            EXPECTED_8_COVER_FAMILIES,
            "tactical_cover_prop_classifier.prop_families must match exact 8 cover families",
        )

        seen_part_ids: set[str] = set()
        low_count = 0
        high_count = 0

        for fam_name, fam_obj in families.items():
            props = fam_obj.get("props", [])
            self.assertGreater(len(props), 0, f"Cover family '{fam_name}' must contain >= 1 prop")
            for prop in props:
                pid = str(prop.get("part_id", ""))
                self.assertTrue(pid, f"Empty part_id in cover family '{fam_name}'")
                self.assertNotIn(pid, seen_part_ids, f"Duplicate cover prop part_id '{pid}'")
                seen_part_ids.add(pid)

                ue_mesh = str(prop.get("ue_static_mesh", ""))
                self.assertTrue(
                    ue_mesh.startswith("/Game/"),
                    f"Cover prop '{pid}' ue_static_mesh must start with /Game/, got '{ue_mesh}'",
                )

                max_occ = prop.get("max_occupants", 0)
                self.assertIn(max_occ, (1, 2, 3), f"Cover prop '{pid}' max_occupants out of 1..3: {max_occ}")

                width_m = float(prop.get("cover_width_m", 0.0))
                self.assertGreater(width_m, 0.4, f"Cover prop '{pid}' cover_width_m too narrow: {width_m}")

                anchor = prop.get("cover_anchor_local_m")
                self.assertIsInstance(anchor, list)
                self.assertEqual(len(anchor), 3)
                for val in anchor:
                    self.assertTrue(math.isfinite(float(val)), f"Non-finite anchor on '{pid}'")

                facing = prop.get("cover_facing_local")
                self.assertIsInstance(facing, list)
                self.assertEqual(len(facing), 3)
                facing_len = math.sqrt(sum(float(v) * float(v) for v in facing))
                self.assertAlmostEqual(
                    facing_len,
                    1.0,
                    places=3,
                    msg=f"Cover prop '{pid}' cover_facing_local must be unit length, got {facing_len}",
                )

                if prop.get("allow_left_peek"):
                    lp = prop.get("left_peek_local_m")
                    self.assertIsInstance(lp, list)
                    self.assertEqual(len(lp), 3)
                if prop.get("allow_right_peek"):
                    rp = prop.get("right_peek_local_m")
                    self.assertIsInstance(rp, list)
                    self.assertEqual(len(rp), 3)

                overlay = str(prop.get("cover_overlay", ""))
                eff_h = float(prop.get("effective_cover_height_m", 0.0))
                if overlay == "CombatCoverLow":
                    low_count += 1
                    self.assertGreaterEqual(eff_h, 0.85, f"Low cover '{pid}' height {eff_h} < 0.85 m")
                    self.assertLessEqual(eff_h, 1.35, f"Low cover '{pid}' height {eff_h} > 1.35 m")
                    self.assertTrue(
                        prop.get("allow_popup_fire"),
                        f"Low cover '{pid}' must allow popup fire",
                    )
                    pp = prop.get("popup_peek_local_m")
                    self.assertIsInstance(pp, list, f"Low cover '{pid}' missing popup_peek_local_m")
                    self.assertEqual(len(pp), 3)
                elif overlay == "CombatCoverHigh":
                    high_count += 1
                    self.assertGreaterEqual(eff_h, 1.80, f"High cover '{pid}' height {eff_h} < 1.80 m")
                    self.assertFalse(
                        prop.get("allow_popup_fire"),
                        f"High cover '{pid}' must disable popup fire",
                    )
                else:
                    self.fail(f"Cover prop '{pid}' has unexpected cover_overlay '{overlay}'")

        self.assertEqual(len(seen_part_ids), 25, "Expected exact 25 tactical cover props")
        self.assertEqual(low_count, 17, "Expected exact 17 CombatCoverLow props")
        self.assertEqual(high_count, 8, "Expected exact 8 CombatCoverHigh props")

        ship_controls = spec.get("ship_seated_combat_controls", {})
        for required_station in ("sit_turret_gunner", "sit_pilot_helm", "sit_engineering_chair"):
            self.assertIn(required_station, ship_controls)

    # ------------------------------------------------------------------
    # 2. 5 VS2 Combat Overlays & 43 VS2 Assets Catalog Contract
    # ------------------------------------------------------------------
    def test_02_vs2_combat_overlays_and_43_asset_catalog(self) -> None:
        vgc = self.verify_gasp
        self.assertEqual(set(vgc.VS2_OVERLAYS), set(EXPECTED_5_VS2_COMBAT_OVERLAYS))

        stances = self.combat_spec.get("armed_and_prop_stances", {})
        for ov_name in EXPECTED_5_VS2_COMBAT_OVERLAYS:
            self.assertIn(ov_name, stances, f"Missing VS2 combat stance '{ov_name}'")

        # Strict combat speed monotonicity: 90 < 105 < 125 < 150 < 165 cm/s
        combat_speeds = [float(stances[ov]["max_speed_cm_per_sec"]) for ov in EXPECTED_5_VS2_COMBAT_OVERLAYS]
        self.assertEqual(combat_speeds, [90.0, 105.0, 125.0, 150.0, 165.0])
        for a, b in zip(combat_speeds, combat_speeds[1:]):
            self.assertLess(a, b, f"Combat speeds must be strictly monotonic: {combat_speeds}")

        # Strict carry + civilian speed monotonicity: 110 < 120 < 135 < 185 < 360 cm/s
        ref_civ = self.combat_spec["speed_hierarchy_contracts"]["reference_civilian_speeds_cm_per_sec"]
        carry_and_civ = [
            float(stances["CarryCargoCrateTwoHand"]["max_speed_cm_per_sec"]),
            float(stances["HoldDrinkGlass"]["max_speed_cm_per_sec"]),
            float(ref_civ["RelaxedWalk"]),
            float(ref_civ["BriskWalk"]),
            float(ref_civ["Jog"]),
        ]
        self.assertEqual(carry_and_civ, [110.0, 120.0, 135.0, 185.0, 360.0])
        for a, b in zip(carry_and_civ, carry_and_civ[1:]):
            self.assertLess(a, b, f"Carry/civilian speeds must be strictly monotonic: {carry_and_civ}")

        # Exact Phase B required clip catalog: 141 VS1 + 43 VS2 = 184 total (32 VS2 GASP + 11 VS2 Custom)
        catalog, summary = vgc.build_required_clip_catalog(self.anim_manifest, self.combat_spec)
        vs1_items = [item for item in catalog if item.vertical_slice == "VS1"]
        vs2_items = [item for item in catalog if item.vertical_slice == "VS2"]
        vs2_gasp = [item for item in vs2_items if item.missing_category == vgc.STATUS_MISSING_GASP]
        vs2_custom = [item for item in vs2_items if item.missing_category == vgc.STATUS_MISSING_CUSTOM]

        self.assertEqual(len(catalog), 184, f"Expected 184 total Phase B clip assets, got {len(catalog)}")
        self.assertEqual(len(vs1_items), 141, f"Expected 141 VS1 clip assets, got {len(vs1_items)}")
        self.assertEqual(len(vs2_items), 43, f"Expected 43 VS2 clip assets, got {len(vs2_items)}")
        self.assertEqual(len(vs2_gasp), 32, f"Expected 32 VS2 GASP assets, got {len(vs2_gasp)}")
        self.assertEqual(len(vs2_custom), 11, f"Expected 11 VS2 Custom assets, got {len(vs2_custom)}")
        self.assertEqual(summary.get("combat_stances_spec"), 7)

        seen_paths: set[str] = set()
        for item in vs2_items:
            self.assertTrue(
                item.asset_path.startswith("/Game/Animation/"),
                f"VS2 clip path must start with /Game/Animation/: {item.asset_path}",
            )
            self.assertNotIn(item.asset_path, seen_paths, f"Duplicate VS2 clip path: {item.asset_path}")
            seen_paths.add(item.asset_path)

    # ------------------------------------------------------------------
    # 3. Additive Seam A VS2 Bridge Fields & Smart-Object Registry Bits
    # ------------------------------------------------------------------
    def test_03_seam_a_vs2_bridge_fields_and_registry_bits(self) -> None:
        anim_h = strip_cpp_comments(SPACE_ANIM_H.read_text(encoding="utf-8"))
        bridge_body = extract_named_block(
            anim_h,
            r"struct\s+(?:SPACEGAME_API\s+)?FSpaceNpcAnimBridgeState\s*\{",
        )

        # All 22 VS1 fields preserved
        for field_name in EXPECTED_22_VS1_BRIDGE_FIELDS:
            self.assertRegex(
                bridge_body,
                rf"\b{re.escape(field_name)}\b",
                f"VS1 Seam A bridge field '{field_name}' missing from FSpaceNpcAnimBridgeState",
            )

        # All 10 VS2 additive fields present with exact locked types
        for cpp_type, field_name in EXPECTED_10_VS2_BRIDGE_FIELDS:
            self.assertRegex(
                bridge_body,
                rf"\b{re.escape(cpp_type)}\s+{re.escape(field_name)}\b",
                f"VS2 Seam A bridge field '{cpp_type} {field_name}' missing from FSpaceNpcAnimBridgeState",
            )

        # Locked USpaceAnimInstance VS2 constants & tangent-plane cover normal helper
        for symbol in (
            "LowCoverCapsuleHalfHeightCm = 62.0f",
            "HighCoverCapsuleHalfHeightCm = 88.0f",
            "AimOffsetYawLimitDeg = 90.0f",
            "AimOffsetPitchMinDeg = -65.0f",
            "AimOffsetPitchMaxDeg = 70.0f",
            "ProjectCoverNormalToTangentPlane",
            "ComputeCombatOverlayWeights",
            "StepRecoilRecovery",
            "StepMeleeStrikePulse",
        ):
            self.assertIn(symbol, anim_h, f"Expected symbol '{symbol}' in SpaceAnimInstance.h")

        # SpaceSmartObjectRegistry.h additive bits 17..19 while preserving bits 0..16
        reg_h = strip_cpp_comments(SPACE_REGISTRY_H.read_text(encoding="utf-8"))
        slot_ns = extract_named_block(reg_h, r"namespace\s+ESpaceSmartSlotKind\s*\{")

        for name, bit in EXPECTED_17_VS1_SLOT_BITS:
            self.assertRegex(
                slot_ns,
                rf"\b{re.escape(name)}\s*=\s*1u\s*<<\s*{bit}\b",
                f"VS1 slot bit '{name} = 1u << {bit}' altered or missing",
            )
        for name, bit in EXPECTED_3_VS2_SLOT_BITS:
            self.assertRegex(
                slot_ns,
                rf"\b{re.escape(name)}\s*=\s*1u\s*<<\s*{bit}\b",
                f"VS2 slot bit '{name} = 1u << {bit}' missing",
            )

        self.assertRegex(
            slot_ns,
            r"\bCoverAny\s*=\s*CombatCoverLow\s*\|\s*CombatCoverHigh\b",
            "ESpaceSmartSlotKind::CoverAny must equal CombatCoverLow | CombatCoverHigh",
        )
        for api_sym in (
            "ClaimBestTacticalCover",
            "LoadCoverPropsFromFile",
            "ResolveDefaultCoverPropsPath",
            "CoverPropDefinitionCount",
        ):
            self.assertIn(api_sym, reg_h, f"Expected VS2 registry API '{api_sym}' in SpaceSmartObjectRegistry.h")

    # ------------------------------------------------------------------
    # 4. Player Combat, Two-Handed Crate & Tactical Cover Bridge
    # ------------------------------------------------------------------
    def test_04_player_character_combat_cover_and_crate_bridge(self) -> None:
        char_h = strip_cpp_comments(SPACE_CHARACTER_H.read_text(encoding="utf-8"))
        char_cpp = strip_cpp_comments(SPACE_CHARACTER_CPP.read_text(encoding="utf-8"))

        # Additive FCommands fields
        cmds_body = extract_named_block(char_h, r"struct\s+FCommands\s*\{")
        for cmd_field in ("bAim", "bToggleCover", "bMelee", "bUse"):
            self.assertRegex(
                cmds_body,
                rf"\bbool\s+{re.escape(cmd_field)}\b",
                f"Expected FCommands::{cmd_field} in SpaceCharacter.h",
            )

        # Public player combat / tactical cover APIs in SpaceCharacter.h
        for decl in (
            "TryTogglePlayerCover",
            "ReleasePlayerCoverClaim",
            "IsInTacticalCover",
            "IsInLowCover",
            "ActiveCoverPeekMode",
            "ActiveCoverClaim",
            "TriggerPlayerMeleeStrike",
            "IsAiming",
            "RecoilPulseCounter",
            "MeleeActionCounter",
            "TryBeginPlayerSmartObjectInteract",
            "ReleasePlayerSmartObjectClaim",
        ):
            self.assertIn(decl, char_h, f"Expected declaration '{decl}' in SpaceCharacter.h")

        # Civilian [E] mask explicitly excludes CoverAny
        self.assertRegex(
            char_cpp,
            r"CivilianSmartInteractMask\s*=\s*ESpaceSmartSlotKind::All\s*&\s*~ESpaceSmartSlotKind::CoverAny",
            "Civilian [E] interaction must exclude ESpaceSmartSlotKind::CoverAny",
        )

        # Input keys wired ([C] cover toggle, [Q] melee, RMB aim)
        self.assertIn("EKeys::C", char_cpp)
        self.assertIn("EKeys::Q", char_cpp)
        self.assertIn("EKeys::RightMouseButton", char_cpp)

        # Two-handed crate carry dual-hand IK from Carried->GetActorTransform() + 110 cm/s cap
        for tok in (
            "LocoCtx.bCarryingCargoCrate = bCarryingCrate",
            "FSpaceNpcDailySchedule::ResolveLocomotionLayer(LocoCtx)",
            "Carried->GetActorTransform()",
            "MoveCapCmPerSec = 110.0",
            "prop_cargo_crate_small",
        ):
            self.assertIn(tok, char_cpp, f"Expected crate-carry token '{tok}' in SpaceCharacter.cpp")

        # Rifle & Pistol ADS/Low-Ready + bWeaponPistol + foregrip IK + recoil pulse
        for tok in (
            "ESpaceNpcArmedState::RifleAiming",
            "ESpaceNpcArmedState::RifleLowReady",
            "bWeaponPistol",
            "WeaponForegripIKAlpha",
            "AimOffsetYawDeg",
            "AimOffsetPitchDeg",
            "RecoilPulseId",
            "UpperBody.AdditiveRecoil",
        ):
            self.assertIn(tok, char_cpp, f"Expected weapon bridge token '{tok}' in SpaceCharacter.cpp")

        # Hand-to-hand CQC guard & melee montage slot
        for tok in (
            "ESpaceNpcArmedState::HandToHand",
            "MeleeActionId",
            "UpperBody.MeleeStrike",
        ):
            self.assertIn(tok, char_cpp, f"Expected CQC token '{tok}' in SpaceCharacter.cpp")

        # Tactical cover claim, tangent-plane normal projection, crouch capsule & leak-free release
        for tok in (
            "ESpaceNpcCoverState::LowCover",
            "ESpaceNpcCoverState::HighCover",
            "ClaimBestTacticalCover",
            "ESpaceSmartSlotKind::CoverAny",
            "USpaceAnimInstance::ProjectCoverNormalToTangentPlane",
            "USpaceAnimInstance::LowCoverCapsuleHalfHeightCm",
            "USpaceAnimInstance::HighCoverCapsuleHalfHeightCm",
            "FullBody.CoverPeek",
        ):
            self.assertIn(tok, char_cpp, f"Expected tactical cover token '{tok}' in SpaceCharacter.cpp")

        # Must release cover claim across lifecycle transitions (EndPlay, Place, StandAt, StartRiding, Carry, death/sprint/jump)
        release_calls = len(re.findall(r"\bReleasePlayerCoverClaim\s*\(", char_cpp))
        self.assertGreaterEqual(
            release_calls,
            8,
            f"Expected >= 8 ReleasePlayerCoverClaim() guards across lifecycle transitions, found {release_calls}",
        )

    # ------------------------------------------------------------------
    # 5. SpaceCombatShowcase.cpp 8-Shot Contract
    # ------------------------------------------------------------------
    def test_05_space_combat_showcase_8_shot_contract(self) -> None:
        self.assertTrue(SPACE_COMBAT_SHOWCASE_CPP.exists(), "SpaceCombatShowcase.cpp must exist")
        raw_src = SPACE_COMBAT_SHOWCASE_CPP.read_text(encoding="utf-8")
        src = strip_cpp_comments(raw_src)

        # Seam C namespace, FContext, FTelemetry, helpers, Tick()
        self.assertIn("namespace SpaceCombatShowcaseDetail", src)
        ctx_body = extract_named_block(src, r"struct\s+FContext\s*\{")
        for field_name in EXPECTED_CONTEXT_FIELDS:
            self.assertRegex(
                ctx_body,
                rf"\b{re.escape(field_name)}\b",
                f"SpaceCombatShowcaseDetail::FContext missing field '{field_name}'",
            )

        for sym in (
            "struct FTelemetry",
            "ExpectedShotTotal = 8",
            "int32 ShotCount()",
            "ShotFileName(",
            "ShotLabel(",
            "ValidateTelemetry(",
            "BuildTelemetryJson(",
            "void Tick(FContext& Ctx, const float DeltaSeconds)",
        ):
            self.assertIn(sym, src, f"Missing showcase contract symbol '{sym}' in SpaceCombatShowcase.cpp")

        # Exact 8 filenames + JSON report + progress/done sentinels
        for idx in range(1, 9):
            self.assertIn(f'TEXT("combat_live_{idx}.png")', src)
        self.assertIn('TEXT("combat_live_report.json")', src)
        self.assertIn('TEXT("CombatLive")', src)
        self.assertIn("[combat_live] shot_i=%d file=%s status=%s", src)
        self.assertIn("[combat_live] done", src)

        # Live UE 5.8 MetaHuman staging discipline: disable actor tick + refresh bones + +350 cm ground trace
        self.assertIn("SetActorTickEnabled(false)", src)
        self.assertIn("EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones", src)
        self.assertIn("TraceGroundFrom350Cm", src)
        self.assertIn("350.0", src)
        self.assertIn("SpaceMetaHuman::HandGripSocket", src)

        # All 8 VS2 combat domains covered (Shot 7 showcases Rifle Reload & Lowered-Gun Sidearm Patrol)
        for domain_token in (
            "ESpaceLocomotionOverlay::ArmedPatrolRifleLow",
            "ESpaceLocomotionOverlay::ArmedAimRifle",
            "bWeaponPistol",
            "ESpaceLocomotionOverlay::CarryCargoCrateTwoHand",
            "ESpaceLocomotionOverlay::CombatCoverLow",
            "ESpaceLocomotionOverlay::CombatCoverHigh",
            "RifleReloadAndPatrol",
            "bPlayingReload",
            "ReloadNormalizedTime",
            "sit_turret_gunner",
            "aw_int_armored_blast_bulkhead_4m",
            "ClaimBestTacticalCover",
            "DoubleClaims",
        ):
            self.assertIn(domain_token, src, f"Expected combat showcase domain token '{domain_token}'")

        # Every staged MetaHuman role literal in SpaceCombatShowcase.cpp must be a built role in cast.json!
        built_roles = {
            str(role_id)
            for role_id, meta in self.cast_json.get("roles", {}).items()
            if isinstance(meta, dict) and meta.get("built") is True
        }
        self.assertGreaterEqual(len(built_roles), 12, "Expected >= 12 built MetaHuman roles in cast.json")

        staged_roles = set(re.findall(r'\.Role\s*=\s*TEXT\("([^"]+)"\)', src))
        self.assertGreaterEqual(len(staged_roles), 4, "Expected >= 4 distinct MetaHuman roles staged in showcase")
        unbuilt = staged_roles - built_roles
        self.assertEqual(
            unbuilt,
            set(),
            f"SpaceCombatShowcase.cpp references unbuilt cast.json roles: {sorted(unbuilt)}",
        )

    # ------------------------------------------------------------------
    # 6. Zero Vertical Slice 1 Regressions
    # ------------------------------------------------------------------
    def test_06_zero_vs1_regressions(self) -> None:
        # prop_interaction_registry.json intact
        pr = self.prop_registry
        pr_summary = pr.get("summary", {})
        self.assertEqual(len(pr.get("props", [])), 49)
        self.assertEqual(pr_summary.get("distinct_families"), 24)
        self.assertGreaterEqual(pr_summary.get("grand_total_live_slots_galaxy"), 33981)

        # metahuman_anim_manifest.json intact
        mm = self.anim_manifest
        self.assertEqual(len(mm.get("slot_kind_recipes", {})), 18)
        self.assertEqual(len(mm.get("locomotion_and_combat_overlays", [])), 16)
        self.assertEqual(len(mm.get("conversation_mood_presets", {})), 4)

        # ESpaceLocomotionOverlay still has exact 16 overlays (+ trailing Count sentinel)
        sched_h = strip_cpp_comments(SPACE_SCHEDULE_H.read_text(encoding="utf-8"))
        overlay_body = extract_named_block(
            sched_h,
            r"enum\s+class\s+ESpaceLocomotionOverlay\s*:\s*uint8\s*\{",
        )
        enumerators = [
            tok.split("=")[0].strip()
            for tok in overlay_body.split(",")
            if tok.strip()
        ]
        real_overlays = [e for e in enumerators if e != "Count"]
        self.assertEqual(
            len(real_overlays),
            16,
            f"ESpaceLocomotionOverlay must preserve exact 16 overlays, got {len(real_overlays)}: {real_overlays}",
        )

        # VS1 SpaceNpcLivingShowcase.cpp untouched & intact
        self.assertTrue(SPACE_NPC_LIVING_SHOWCASE_CPP.exists())
        vs1_src = SPACE_NPC_LIVING_SHOWCASE_CPP.read_text(encoding="utf-8")
        for idx in range(1, 9):
            self.assertIn(f'TEXT("npc_living_live_{idx}.png")', vs1_src)
        self.assertIn("[npc_living_live] done", vs1_src)


if __name__ == "__main__":
    unittest.main()
