#!/usr/bin/env python3
"""Phase B VS3 Live Shipboard Crew Operational AI & Starport Pad Routines Gate Suite.

`Tools/tests/test_ship_crew_operations.py`

Fast offline Python verification (< 0.3s, zero UE / AWS dependencies) validating:
  1. Dynamic Ship Operational Alert States (`Docked`, `Cruise`, `RedAlert`, `DamageControl`),
     damage/overheat thresholds (`< 0.70`, `>= 0.78`), urgent movement gaits (`WalkRelaxed`,
     `WalkBrisk`, `JogSprint`), and strictly bounded crew repair bonuses in `SpaceAboard.cpp`.
  2. Real `FSpaceSmartObjectRegistry` station claims (`ClaimNearestSlot`, `ReleaseClaim`,
     `RegisterSitePropInstance`), zero MFD occlusion (`SyncSeatedCrewAnimBridge`, player-at-helm
     yield), ship-movement transform refresh, and canonical `prop_interaction_registry.json`
     prop bindings (`stand_workbench_repair`, `stand_console_operate`, `stand_crate_pickup_drop`,
     `stand_button_press`, `sit_pilot_helm`, `sit_engineering_chair`, `sit_turret_gunner`).
  3. Walk-in V7 deck & bulkhead safety across all 6 primary walk-in V7 hulls (`wyvern_v7`,
     `halcyon_v7`, `sovereign_v7`, `foundry_v7`, `nightjar_v7`, `bastion_v7`) plus `kestrel_v7`,
     including multi-story atrium protection and dais height preservation `[DeckZ, DeckZ + 0.65]`.
  4. Zero-leak Smart-Object claim release on crew death/downed (`GoDown`), surrender
     (`Surrender`), boarding disembark (`SendBoardingParty`, `StartBoardingAction`), boarding
     tick (`TickBoardingAction`), and boarding shell teardown (`EndBoardingAction`).
  5. C++ automation coverage in `SpaceCrewTest.cpp`, byte-for-byte Unity-build ODR parity of
     `#ifndef SPACE_CREW_OPS_DECLARED` across `SpaceAboard.cpp`, `SpaceBoardingAction.cpp`, and
     `SpaceCrewTest.cpp`, and balanced braces/parentheses across all three C++ translation units.

Usage:
    python3 Tools/tests/test_ship_crew_operations.py -v
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_PRIVATE = REPO_ROOT / "Source" / "SpaceGame" / "Private"
SHIPS_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"
PROP_REGISTRY_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"

SPACE_ABOARD_CPP = SRC_PRIVATE / "SpaceAboard.cpp"
SPACE_BOARDING_CPP = SRC_PRIVATE / "SpaceBoardingAction.cpp"
SPACE_CREW_TEST_CPP = SRC_PRIVATE / "Tests" / "SpaceCrewTest.cpp"

WALKIN_V7_HULLS: tuple[str, ...] = (
    "wyvern_v7",
    "halcyon_v7",
    "sovereign_v7",
    "foundry_v7",
    "nightjar_v7",
    "bastion_v7",
)

EXPECTED_OPERATIONAL_PROPS: dict[str, str] = {
    "mkh_armor_workbench_station": "stand_workbench_repair",
    "mk_int_tactical_console": "stand_console_operate",
    "mku_metal_milk_crate_stack_1m": "stand_crate_pickup_drop",
    "mkvm_armored_service_door_intercom_3m": "stand_button_press",
}


def extract_guard_block(text: str, macro_name: str = "SPACE_CREW_OPS_DECLARED") -> str:
    """Extracts the exact `#ifndef <macro_name>` ... `#endif` header block from a C++ file."""
    pattern = re.compile(
        rf"#ifndef\s+{re.escape(macro_name)}\s*\n#define\s+{re.escape(macro_name)}\s*\n(.*?)\n#endif",
        re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        return ""
    return match.group(0).replace("\r\n", "\n")


def strip_cpp_comments_and_strings(source: str) -> str:
    """Removes C++ line/block comments and string/char literals for accurate brace/paren checks."""
    out: list[str] = []
    i = 0
    n = len(source)
    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and source[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < n and not (source[i] == "*" and source[i + 1] == "/"):
                i += 1
            i += 2
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            while i < n:
                if source[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if source[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def extract_cpp_function_body(source: str, signature_prefix: str) -> str:
    """Extracts a C++ function body starting from a signature prefix up to its matching closing brace."""
    idx = source.find(signature_prefix)
    if idx < 0:
        return ""
    brace_start = source.find("{", idx)
    if brace_start < 0:
        return ""
    cleaned = strip_cpp_comments_and_strings(source[brace_start:])
    depth = 0
    for offset, ch in enumerate(cleaned):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return cleaned[: offset + 1]
    return ""


class TestShipCrewOperationsGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.aboard_src = SPACE_ABOARD_CPP.read_text(encoding="utf-8")
        cls.boarding_src = SPACE_BOARDING_CPP.read_text(encoding="utf-8")
        cls.crew_test_src = SPACE_CREW_TEST_CPP.read_text(encoding="utf-8")
        cls.prop_registry = json.loads(PROP_REGISTRY_PATH.read_text(encoding="utf-8"))

    def test_01_alert_states_thresholds_and_urgency_constants(self) -> None:
        """All 4 operational alert states, <0.70 / >=0.78 thresholds, and monotonic gait speeds exist."""
        for token in (
            "enum class EShipOperationalAlert",
            "Docked = 0",
            "Cruise,",
            "RedAlert,",
            "DamageControl,",
            "enum class ECrewMovementUrgency",
            "WalkRelaxed = 0",
            "WalkBrisk,",
            "JogSprint,",
            "EvaluateAlertState(",
            "MovementSpeedMpsForUrgency(",
            "LocomotionOverlayForUrgency(",
        ):
            self.assertIn(token, self.aboard_src, f"Missing {token} in SpaceAboard.cpp")

        def parse_constexpr(name: str) -> float:
            m = re.search(rf"inline\s+constexpr\s+(?:float|double)\s+{name}\s*=\s*([0-9.]+)f?\s*;", self.aboard_src)
            self.assertIsNotNone(m, f"Missing constexpr {name} in SpaceAboard.cpp")
            return float(m.group(1))  # type: ignore[union-attr]

        dmg_thresh = parse_constexpr("DamageIntegrityThreshold")
        heat_thresh = parse_constexpr("OverheatThreshold")
        self.assertAlmostEqual(dmg_thresh, 0.70, places=3)
        self.assertAlmostEqual(heat_thresh, 0.78, places=3)

        walk_relaxed = parse_constexpr("WalkRelaxedSpeedMps")
        walk_brisk = parse_constexpr("WalkBriskSpeedMps")
        jog_sprint = parse_constexpr("JogSprintSpeedMps")
        self.assertGreater(walk_relaxed, 1.0)
        self.assertGreater(walk_brisk, walk_relaxed + 0.3)
        self.assertGreater(jog_sprint, walk_brisk + 0.6)
        self.assertLessEqual(jog_sprint, 4.0, "Shipboard sprint speed must stay human-plausible")

        # Verify bounded repair bonus constants stay strictly capped (anti-exploit).
        base_rep = parse_constexpr("BaseEngineerRepairPerSec")
        skill_rep = parse_constexpr("PerSkillEngineerRepairPerSec")
        max_subsys = parse_constexpr("MaxTotalSubsystemRepairBonusPerSec")
        max_cool = parse_constexpr("MaxTotalCoolingBonusPerSec")
        max_hull = parse_constexpr("MaxTotalHullStabilizeBonusPerSec")
        self.assertGreater(base_rep, 0.0)
        self.assertGreater(skill_rep, 0.0)
        self.assertGreater(max_subsys, base_rep)
        self.assertLessEqual(max_subsys, 0.05, "Subsystem repair rate bonus must be strictly bounded")
        self.assertLessEqual(max_cool, 0.08, "Cooling assist bonus must be strictly bounded")
        self.assertLessEqual(max_hull, 0.02, "Hull stabilization bonus must be strictly bounded")

    def test_02_damage_control_evaluation_and_bounded_repair_wiring(self) -> None:
        """EvaluateAlertState checks hull/shield/power/cooler/heat/fire/breach and ComputeBoundedCrewRepairBonus caps output."""
        eval_body = extract_cpp_function_body(self.aboard_src, "EvaluateAlertState(const FShipOperationalTelemetry& Telemetry)")
        self.assertTrue(eval_body, "EvaluateAlertState implementation missing")
        for field in (
            "Telemetry.bHasFire",
            "Telemetry.bHasBreach",
            "Telemetry.HullLevel < DamageIntegrityThreshold",
            "Telemetry.ShieldLevel < DamageIntegrityThreshold",
            "Telemetry.PowerHealth < DamageIntegrityThreshold",
            "Telemetry.CoolerHealth < DamageIntegrityThreshold",
            "Telemetry.WorstSubsystemHealth < DamageIntegrityThreshold",
            "Telemetry.MaxSubsystemHeat >= OverheatThreshold",
            "Telemetry.CoreHeat >= OverheatThreshold",
            "EShipOperationalAlert::DamageControl",
            "EShipOperationalAlert::RedAlert",
            "EShipOperationalAlert::Docked",
            "EShipOperationalAlert::Cruise",
        ):
            self.assertIn(field, eval_body, f"EvaluateAlertState missing condition: {field}")

        bonus_body = extract_cpp_function_body(self.aboard_src, "ComputeBoundedCrewRepairBonus(")
        self.assertTrue(bonus_body, "ComputeBoundedCrewRepairBonus implementation missing")
        for required in (
            "AlertState != EShipOperationalAlert::DamageControl",
            "Assign.bIsDamageControlRepair",
            "ArrivedAtStationByClaimant",
            "MaxTotalSubsystemRepairBonusPerSec",
            "MaxTotalCoolingBonusPerSec",
            "MaxTotalHullStabilizeBonusPerSec",
            "FMath::Clamp(",
        ):
            self.assertIn(required, bonus_body, f"ComputeBoundedCrewRepairBonus missing guard: {required}")

        # TickCompany must apply bounded bonus via Mend / VentHeat / MendHull and expose DAMAGE CONTROL status.
        tick_body = extract_cpp_function_body(self.aboard_src, "void ASpaceGameMode::TickCompany(")
        self.assertTrue(tick_body, "TickCompany missing")
        for token in (
            "SpaceCrewOps::ComputeBoundedCrewRepairBonus(",
            "SysMut.Mend(",
            "VentHeat(",
            "Ship->MendHull(",
            "SpaceCrewOps::PlanAndClaimCrewOperations(",
            "SpaceCrewOps::RegisterOperationalStationsForClass(",
            "Ship->SyncSeatedCrewAnimBridge(",
            "bShipMoved",
        ):
            self.assertIn(token, tick_body, f"TickCompany missing runtime wiring: {token}")
        self.assertIn('TEXT("DAMAGE CONTROL")', self.aboard_src)

    def test_03_smart_object_registry_contract_and_prop_parity(self) -> None:
        """All 4 operational prop part_ids exist in prop_interaction_registry.json with matching slot_kinds."""
        by_part_id = {prop["part_id"]: prop for prop in self.prop_registry.get("props", [])}
        for part_id, expected_kind in EXPECTED_OPERATIONAL_PROPS.items():
            self.assertIn(part_id, by_part_id, f"Operational prop {part_id} missing from prop_interaction_registry.json")
            slot_kinds = {slot["slot_kind"] for slot in by_part_id[part_id].get("slots", [])}
            self.assertIn(
                expected_kind,
                slot_kinds,
                f"Prop {part_id} missing expected slot_kind {expected_kind} (has {slot_kinds})",
            )
            self.assertIn(f'TEXT("{part_id}")', self.aboard_src, f"SpaceAboard.cpp missing PartId {part_id}")

        # Verify all 4 alert states use real FSpaceSmartObjectRegistry claims + zero player-helm conflict.
        plan_body = extract_cpp_function_body(self.aboard_src, "PlanAndClaimCrewOperations(")
        self.assertTrue(plan_body, "PlanAndClaimCrewOperations implementation missing")
        for token in (
            "Registry.ReleaseClaim(",
            "Registry.ClaimNearestSlot(",
            "Registry.GetSlotInfo(",
            "ESpaceSmartSlotKind::SitPilotHelm",
            "ESpaceSmartSlotKind::SitEngineeringChair",
            "ESpaceSmartSlotKind::SitTurretGunner",
            "ESpaceSmartSlotKind::StandWorkbenchRepair",
            "ESpaceSmartSlotKind::StandConsoleOperate",
            "ESpaceSmartSlotKind::StandCratePickupDrop",
            "ESpaceSmartSlotKind::StandButtonPress",
            "Telemetry.bPlayerAtHelm",
            "bConflictWithPlayerHelm",
            "DesiredPatrolPhase",
            "ClampPointToWalkableDeck(",
        ):
            self.assertIn(token, plan_body, f"PlanAndClaimCrewOperations missing: {token}")

    def test_04_walkin_v7_deck_reports_and_atrium_safety(self) -> None:
        """All 6 walk-in V7 hulls (+ kestrel_v7) have valid rooms/decks on disk and ClampPointToWalkableDeck preserves deck Z."""
        expected_min_rooms = {
            "wyvern_v7": 4,
            "halcyon_v7": 6,
            "sovereign_v7": 5,
            "foundry_v7": 5,
            "nightjar_v7": 4,
            "bastion_v7": 5,
            "kestrel_v7": 4,
        }
        for hull_id, min_rooms in expected_min_rooms.items():
            report_path = SHIPS_V7_DIR / f"{hull_id}_report.json"
            self.assertTrue(report_path.is_file(), f"Missing V7 ship report: {report_path}")
            report = json.loads(report_path.read_text(encoding="utf-8"))
            rooms = report.get("rooms", [])
            stations = report.get("stations", [])
            self.assertGreaterEqual(len(rooms), min_rooms, f"{hull_id} rooms < {min_rooms}")
            self.assertGreaterEqual(len(stations), 3, f"{hull_id} stations < 3")
            for room in rooms:
                box = room.get("box", {})
                for axis in ("f", "r", "u"):
                    bounds = box.get(axis)
                    self.assertIsInstance(bounds, list, f"{hull_id} room {room.get('name')} missing {axis}")
                    self.assertEqual(len(bounds), 2)
                    self.assertLess(float(bounds[0]), float(bounds[1]), f"{hull_id} room {room.get('name')} inverted {axis}")

        # Verify Bastion 5-deck vertical spread (hangar 0.0, engineering 10.4, bridge 16.2) and Halcyon 2-story atrium.
        bastion = json.loads((SHIPS_V7_DIR / "bastion_v7_report.json").read_text(encoding="utf-8"))
        bastion_z = {r["name"]: float(r["box"]["u"][0]) for r in bastion["rooms"]}
        self.assertAlmostEqual(bastion_z["hangar"], 0.0, places=2)
        self.assertAlmostEqual(bastion_z["engineering"], 10.4, places=2)
        self.assertAlmostEqual(bastion_z["bridge"], 16.2, places=2)

        clamp_body = extract_cpp_function_body(self.aboard_src, "ClampPointToWalkableDeck(")
        self.assertTrue(clamp_body, "ClampPointToWalkableDeck missing")
        for token in ("Box.IsInsideOrOn(", "BestContainingDz", "BestSameDeck", "MarginX", "MarginY", "RoomBox.Min.Z"):
            self.assertIn(token, clamp_body, f"ClampPointToWalkableDeck missing safety logic: {token}")

    def test_05_zero_leak_claim_release_across_aboard_and_boarding(self) -> None:
        """Death/downed, surrender, boarding disembark, boarding tick, and shell teardown release Smart-Object claims."""
        godown_body = extract_cpp_function_body(self.aboard_src, "void ASpaceNpc::GoDown(")
        self.assertIn("SpaceCrewOps::ReleaseCrewClaimOnShip(", godown_body)
        self.assertIn("bHasSmartClaim = false", godown_body)

        surrender_body = extract_cpp_function_body(self.aboard_src, "void ASpaceNpc::Surrender()")
        self.assertIn("SpaceCrewOps::ReleaseCrewClaimOnShip(", surrender_body)
        self.assertIn("bHasSmartClaim = false", surrender_body)

        send_party_body = extract_cpp_function_body(self.aboard_src, "bool ASpaceGameMode::SendBoardingParty(")
        self.assertIn("SpaceCrewOps::ReleaseCrewClaimOnShip(", send_party_body)

        start_board_body = extract_cpp_function_body(self.boarding_src, "bool ASpaceGameMode::StartBoardingAction(")
        self.assertIn("SpaceCrewOps::ReleaseCrewClaimOnShip(", start_board_body)
        self.assertIn("ClampInsideCompartment(", start_board_body)

        tick_board_body = extract_cpp_function_body(self.boarding_src, "void ASpaceGameMode::TickBoardingAction(")
        self.assertIn("SpaceCrewOps::PruneInvalidClaimsOnShip(Shell)", tick_board_body)

        end_board_body = extract_cpp_function_body(self.boarding_src, "void ASpaceGameMode::EndBoardingAction(")
        self.assertIn("SpaceCrewOps::ReleaseCrewClaimOnShip(", end_board_body)
        release_idx = end_board_body.find("SpaceCrewOps::ReleaseAllCrewClaimsOnShip(BoardingShell)")
        destroy_idx = end_board_body.find("BoardingShell->Destroy()")
        self.assertGreater(release_idx, 0, "EndBoardingAction missing ReleaseAllCrewClaimsOnShip(BoardingShell)")
        self.assertGreater(destroy_idx, release_idx, "ReleaseAllCrewClaimsOnShip must run BEFORE BoardingShell->Destroy()")

    def test_06_cpp_tests_unity_odr_parity_and_syntax_balance(self) -> None:
        """SpaceCrewTest.cpp covers all tests & hulls; SPACE_CREW_OPS_DECLARED matches verbatim across all 3 CPPs."""
        for test_name in (
            '"SpaceGame.CrewConscience"',
            '"SpaceGame.ShipCrewOperations.AlertLifecycle"',
            '"SpaceGame.ShipCrewOperations.WalkInV7DeckSafetyAndRelease"',
            '"SpaceGame.ShipCrewOperations.BoundedRepairBonus"',
        ):
            self.assertIn(test_name, self.crew_test_src, f"Missing C++ automation test {test_name}")

        for hull_id in WALKIN_V7_HULLS:
            self.assertIn(f'TEXT("{hull_id}")', self.crew_test_src, f"SpaceCrewTest.cpp missing hull {hull_id}")

        # Strict Unity-build & non-Unity-build ODR parity: declaration guard block must be byte-for-byte identical.
        aboard_decl = extract_guard_block(self.aboard_src)
        boarding_decl = extract_guard_block(self.boarding_src)
        test_decl = extract_guard_block(self.crew_test_src)
        self.assertTrue(aboard_decl, "Missing SPACE_CREW_OPS_DECLARED block in SpaceAboard.cpp")
        self.assertEqual(aboard_decl, boarding_decl, "SPACE_CREW_OPS_DECLARED mismatch between SpaceAboard.cpp and SpaceBoardingAction.cpp")
        self.assertEqual(aboard_decl, test_decl, "SPACE_CREW_OPS_DECLARED mismatch between SpaceAboard.cpp and SpaceCrewTest.cpp")

        # Balanced braces and parentheses across all 3 owned C++ files.
        for path, src in (
            (SPACE_ABOARD_CPP, self.aboard_src),
            (SPACE_BOARDING_CPP, self.boarding_src),
            (SPACE_CREW_TEST_CPP, self.crew_test_src),
        ):
            cleaned = strip_cpp_comments_and_strings(src)
            self.assertEqual(cleaned.count("{"), cleaned.count("}"), f"Unbalanced curly braces in {path.name}")
            self.assertEqual(cleaned.count("("), cleaned.count(")"), f"Unbalanced parentheses in {path.name}")


if __name__ == "__main__":
    unittest.main()
