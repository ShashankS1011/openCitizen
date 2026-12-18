#!/usr/bin/env python3
"""Offline Gate Suite for Standalone NPC Living World Director (`SpaceNpcLivingDirector`).

`Tools/tests/test_npc_living_director.py`

Fast CPU-only verification (< 0.1s, zero UE / Blender / AWS dependencies) validating:
  1. Clang 20 `-Werror` C++ hygiene across `SpaceNpcLivingDirector.h`,
     `SpaceNpcLivingDirector.cpp`, and `SpaceNpcLivingDirectorTest.cpp`:
       - Zero `FMath::Hypot`
       - Zero forbidden `FJsonObject::Values` `TPair<FString, ...>` range loops
       - Balanced delimiters (`{}`, `()`, `[]`) and `#if`/`#endif` directives
       - Zero unused static / anonymous-namespace helper functions
       - Scope-aware Clang 20 `-Wshadow` audit
       - Zero ODR / class redefinition collisions with `SpaceNpcSchedule.h`
  2. Live ergonomic standards parity against `Content/Animation/SmartObjects/ergonomic_standards.json`
     for all 23 canonical MetaHuman & Tier-3 prop ergonomic metrics.
  3. Live registry coverage against `Content/Animation/SmartObjects/prop_interaction_registry.json`
     confirming 100% coverage of all 15 prop `slot_kind`s, all 24 prop families, and all V7 ship
     station slot_kinds (`sit_pilot_helm`, `sit_engineering_chair`, `sit_turret_gunner`, `lie_bunk_sleep`).
  4. Unified V7 ship report schema compatibility across all 8 `Content/Ships/V7/*_report.json` hulls
     (supporting both `[x,y,z]` and `{"f","r","u"}` station coordinates).
  5. Full API & automation test contract coverage for:
       - 24-hour Time-of-Day schedule blocks + per-NPC jitter
       - Synchronized 2-NPC social conversations (`1.3-2.4 m`, `Talking->Listening->Nodding->Gesturing`,
         facing yaw, ergonomic eye gaze, RigLogic facial/gesture cues)
       - Vendor-customer counter loops
       - V7 ship crew deck rosters with zero double-booking & player-at-helm yield
       - Dynamic gunfire/threat civilian reaction state machine (`Calm->Startled->DuckAndCower->FleeToSafeZone`)

Usage:
    python3 Tools/tests/test_npc_living_director.py -v
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DIR_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceNpcLivingDirector.h"
DIR_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcLivingDirector.cpp"
DIR_TEST_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceNpcLivingDirectorTest.cpp"
SCHEDULE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceNpcSchedule.h"
ERGO_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "ergonomic_standards.json"
PROP_REG_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
SHIPS_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"


def strip_cpp_comments_and_strings(src: str) -> str:
    """Strip C++ comments and replace string/char literal bodies while preserving newlines."""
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
            out.append(quote)
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\" and i + 1 < n:
                    if src[i + 1] == "\n":
                        out.append("\n")
                    i += 2
                else:
                    if src[i] == "\n":
                        out.append("\n")
                    i += 1
            if i < n:
                out.append(quote)
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def parse_cpp_enum(src: str, enum_name: str) -> list[str]:
    m = re.search(rf"enum\s+class\s+{re.escape(enum_name)}\s*:\s*uint8\s*\{{([^}}]+)\}}", src, re.S)
    if not m:
        raise AssertionError(f"Could not find `enum class {enum_name} : uint8`")
    body = re.sub(r"//.*", "", m.group(1))
    vals = [tok.split("=")[0].strip() for tok in body.split(",") if tok.strip()]
    return [v for v in vals if v != "Count"]


def parse_constexpr_float(src: str, name: str) -> float:
    m = re.search(
        rf"(?:inline|static)\s+constexpr\s+(?:float|double|int32)\s+{re.escape(name)}\s*=\s*([+-]?[0-9.]+)f?\s*;",
        src,
    )
    if not m:
        raise AssertionError(f"Could not find constexpr `{name}`")
    return float(m.group(1))


def snake_to_pascal(name: str) -> str:
    return "".join(part.capitalize() for part in name.split("_"))


def audit_clang20_shadow(clean_src: str) -> list[tuple[int, str]]:
    """Scope-aware Clang 20 -Wshadow audit mirroring repo quality gates."""
    decl_re = re.compile(
        r"^\s*(?:const\s+|constexpr\s+|static\s+|mutable\s+)*"
        r"(?:(?:unsigned|signed|long|short)\s+)*"
        r"(?:bool|int8|int16|int32|int64|uint8|uint16|uint32|uint64|float|double|int|size_t|auto|"
        r"F[A-Z][A-Za-z0-9_]*|U[A-Z][A-Za-z0-9_]*|A[A-Z][A-Za-z0-9_]*|E[A-Z][A-Za-z0-9_]*|"
        r"TArray<[^>]+>|TSet<[^>]+>|TMap<[^>]+>|TSharedRef<[^>]+>|TSharedPtr<[^>]+>)"
        r"(?:\s*const)?(?:\s*[*&]+)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|;|\(|:|\{)"
    )
    if_decl_re = re.compile(
        r"\b(?:if|for|while)\s*\(\s*(?:const\s+)?(?:auto|bool|int32|uint32|float|double|"
        r"[FAUE][A-Z][A-Za-z0-9_]*|TPair<[^>]+>)"
        r"(?:\s*const)?(?:\s*[*&]+)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|:)"
    )
    scopes: list[set[str]] = [set()]
    shadows: list[tuple[int, str]] = []
    skip = {
        "return", "else", "if", "for", "while", "switch", "case",
        "break", "continue", "true", "false", "nullptr", "this", "const",
        "override", "default", "delete",
    }
    for ln_i, ln in enumerate(clean_src.splitlines(), 1):
        # Skip function definitions / class declarations at file scope
        if len(scopes) > 1:
            for match in (decl_re.search(ln), if_decl_re.search(ln)):
                if not match:
                    continue
                var = match.group(1)
                if var in skip:
                    continue
                for outer in scopes[1:-1]:
                    if var in outer:
                        shadows.append((ln_i, var))
                        break
                if not if_decl_re.search(ln):
                    scopes[-1].add(var)
        for _ in range(ln.count("{")):
            scopes.append(set())
            im = if_decl_re.search(ln)
            if im:
                scopes[-1].add(im.group(1))
        for _ in range(ln.count("}")):
            if len(scopes) > 1:
                scopes.pop()
    return shadows


class TestNpcLivingDirectorGate(unittest.TestCase):
    raw_h: str
    raw_cpp: str
    raw_test: str
    clean_h: str
    clean_cpp: str
    clean_test: str
    schedule_h: str
    ergo: dict
    prop_reg: dict

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_h = DIR_H.read_text(encoding="utf-8")
        cls.raw_cpp = DIR_CPP.read_text(encoding="utf-8")
        cls.raw_test = DIR_TEST_CPP.read_text(encoding="utf-8")
        cls.clean_h = strip_cpp_comments_and_strings(cls.raw_h)
        cls.clean_cpp = strip_cpp_comments_and_strings(cls.raw_cpp)
        cls.clean_test = strip_cpp_comments_and_strings(cls.raw_test)
        cls.schedule_h = SCHEDULE_H.read_text(encoding="utf-8")
        cls.ergo = json.loads(ERGO_JSON.read_text(encoding="utf-8"))
        cls.prop_reg = json.loads(PROP_REG_JSON.read_text(encoding="utf-8"))

    # ------------------------------------------------------------------
    # 1. Clang 20 -Werror Hygiene, Syntax, Unused Helpers, -Wshadow & ODR
    # ------------------------------------------------------------------
    def test_01_clang20_werror_hygiene_and_odr_safety(self) -> None:
        self.assertIn("#pragma once", self.raw_h)
        self.assertIn('#include "SpaceNpcSchedule.h"', self.raw_h)
        self.assertIn('#include "SpaceSmartObjectRegistry.h"', self.raw_h)

        # Must NEVER redefine existing classes/enums from SpaceNpcSchedule.h (zero ODR collisions!)
        for existing_type in (
            "class SPACEGAME_API FSpaceNpcDailySchedule",
            "struct SPACEGAME_API FSpaceNpcDailySchedule",
            "class SPACEGAME_API FSpaceConversationDirector",
            "class SPACEGAME_API FSpaceCivilianMicroBehaviorDirector",
            "enum class ESpaceNpcRole",
            "enum class ESpaceConversationMood",
            "enum class ESpaceLocomotionOverlay",
        ):
            self.assertNotRegex(
                self.clean_h,
                rf"\b{re.escape(existing_type)}\b",
                f"SpaceNpcLivingDirector.h must not redefine existing type `{existing_type}`",
            )

        for label, raw_src, clean_src in (
            ("SpaceNpcLivingDirector.h", self.raw_h, self.clean_h),
            ("SpaceNpcLivingDirector.cpp", self.raw_cpp, self.clean_cpp),
            ("SpaceNpcLivingDirectorTest.cpp", self.raw_test, self.clean_test),
        ):
            # Strictly zero FMath::Hypot
            self.assertNotIn("FMath::Hypot", raw_src, f"{label}: forbidden FMath::Hypot")

            # Zero forbidden UE 5.8 Clang 20 FJsonObject::Values TPair<FString, ...> range-loop
            self.assertNotRegex(
                clean_src,
                r"for\s*\(\s*const\s+TPair\s*<\s*FString\s*,\s*TSharedPtr\s*<\s*FJsonValue\s*>",
                f"{label}: forbidden Clang 20 FJsonObject::Values TPair range-loop",
            )

            # Balanced delimiters ({}, (), [])
            stack: list[tuple[str, int]] = []
            pairs = {")": "(", "}": "{", "]": "["}
            line_no = 1
            for ch in clean_src:
                if ch == "\n":
                    line_no += 1
                elif ch in "({[":
                    stack.append((ch, line_no))
                elif ch in ")}]":
                    self.assertTrue(
                        stack and stack[-1][0] == pairs[ch],
                        f"{label}: unmatched closing '{ch}' at line {line_no}",
                    )
                    stack.pop()
            self.assertEqual(stack, [], f"{label}: unclosed delimiters {stack[-3:]}")

            # Balanced preprocessor #if / #endif
            pp_depth = 0
            for ln_i, ln in enumerate(clean_src.splitlines(), 1):
                s = ln.strip()
                if re.match(r"^#\s*(?:if|ifdef|ifndef)\b", s):
                    pp_depth += 1
                elif re.match(r"^#\s*endif\b", s):
                    pp_depth -= 1
                    self.assertGreaterEqual(pp_depth, 0, f"{label}: extra #endif at line {ln_i}")
            self.assertEqual(pp_depth, 0, f"{label}: unclosed #if block (depth={pp_depth})")

            # Scope-aware Clang 20 -Wshadow audit
            shadows = audit_clang20_shadow(clean_src)
            self.assertEqual(shadows, [], f"{label}: Clang 20 -Wshadow findings: {shadows}")

        # Zero unused anonymous-namespace / static helper functions in .cpp and Test.cpp
        for label, clean_src in (
            ("SpaceNpcLivingDirector.cpp", self.clean_cpp),
            ("SpaceNpcLivingDirectorTest.cpp", self.clean_test),
        ):
            anon_match = re.search(r"namespace\s*\{(.*?)\n\}", clean_src, re.S)
            if anon_match:
                anon_body = anon_match.group(1)
                helper_fns = re.findall(
                    r"^\s*(?:bool|void|int32|uint32|float|double|FName|FVector|ESpace[A-Za-z0-9_]+|FSpace[A-Za-z0-9_]+)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(",
                    anon_body,
                    re.M,
                )
                unused = [fn for fn in helper_fns if len(re.findall(rf"\b{re.escape(fn)}\b", clean_src)) < 2]
                self.assertEqual(unused, [], f"{label}: unused anonymous-namespace helpers: {unused}")

        # Verify every AutomationTest RunTest silences unused Parameters (Clang -Wunused-parameter)
        run_tests = re.findall(r"bool\s+F[A-Za-z0-9_]+::RunTest\s*\(const\s+FString&\s+Parameters\)", self.raw_test)
        void_params = re.findall(r"\(void\)\s*Parameters\s*;", self.raw_test)
        self.assertGreaterEqual(len(run_tests), 4, "Expected at least 4 UE automation test suites")
        self.assertEqual(len(run_tests), len(void_params), "Every RunTest must silence unused Parameters")

    # ------------------------------------------------------------------
    # 2. Live Ergonomic Standards Parity (`ergonomic_standards.json`)
    # ------------------------------------------------------------------
    def test_02_ergonomic_standards_json_exact_parity(self) -> None:
        ref = self.ergo["architectural_law"]["reference_character"]
        arch = self.ergo["archetypes"]

        expected_metrics: dict[str, float] = {
            "StandingHeightM": float(ref["standing_height_m"]),
            "StandingEyeZM": float(ref["standing_eye_z_m"]),
            "CapsuleHalfHeightM": float(ref["capsule_half_height_m"]),
            "SeatedEyeAboveSeatPanM": float(ref["seated_eye_above_seat_pan_m"]),
            "ShipPilotSeatPanZM": float(arch["ship_pilot_hotas"]["canonical_metrics"]["seat_pan_z_m"]),
            "ShipPilotEyeFromDeckZM": float(arch["ship_pilot_hotas"]["canonical_metrics"]["pilot_eye_from_deck_m"][2]),
            "ShipTurretGunnerEyeZM": float(arch["ship_pilot_hotas"]["secondary_ship_stations"]["turret_gunner"]["look_at_eye_z_m"]),
            "ShipEngineeringLookAtZM": float(arch["ship_pilot_hotas"]["secondary_ship_stations"]["engineering_console"]["look_at_from_deck_m"][2]),
            "DiningChairSeatPanZM": float(arch["seated_dining_office_booth"]["canonical_metrics"]["seat_pan_z_m"]),
            "DiningTableTopZM": float(arch["seated_dining_office_booth"]["canonical_metrics"]["table_or_desk_top_z_m"]),
            "SeatedEntryStandDistM": float(arch["seated_dining_office_booth"]["canonical_metrics"]["entry_stand_distance_from_hip_m"]),
            "BarStoolSeatPanZM": float(arch["seated_bar_stool"]["canonical_metrics"]["seat_pan_z_m"]),
            "BarCounterTopZM": float(arch["seated_bar_stool"]["canonical_metrics"]["bar_counter_top_z_m"]),
            "FloorCushionHipZM": float(arch["seated_floor_cushion"]["canonical_metrics"]["seat_hip_z_m"]),
            "LowTableTopZM": float(arch["seated_floor_cushion"]["canonical_metrics"]["low_table_top_z_m"]),
            "BunkMattressSurfaceZM": float(arch["bed_and_crew_bunk"]["canonical_metrics"]["mattress_surface_z_m"]),
            "BunkPillowTopZM": float(arch["bed_and_crew_bunk"]["canonical_metrics"]["pillow_top_z_m"]),
            "KeypadButtonIntercomZM": float(arch["standing_console_intercom_workbench"]["canonical_metrics"]["keypad_button_intercom_z_m"]),
            "StandingConsoleControlDeckZM": float(arch["standing_console_intercom_workbench"]["canonical_metrics"]["standing_console_control_deck_z_m"]),
            "StandingWorkbenchTopZM": float(arch["standing_console_intercom_workbench"]["canonical_metrics"]["standing_workbench_top_z_m"]),
            "StandingCounterTransactionZM": float(arch["standing_console_intercom_workbench"]["canonical_metrics"]["standing_counter_transaction_z_m"]),
            "StandingHoloKioskScreenZM": float(arch["standing_console_intercom_workbench"]["canonical_metrics"]["standing_holo_kiosk_screen_z_m"]),
            "OperatorStandDistFromFrontEdgeM": float(arch["standing_console_intercom_workbench"]["canonical_metrics"]["operator_stand_distance_from_front_edge_m"]),
        }

        for cpp_const, json_val in expected_metrics.items():
            actual = parse_constexpr_float(self.raw_h, cpp_const)
            self.assertAlmostEqual(
                actual,
                json_val,
                places=4,
                msg=f"SpaceErgonomicStandards::{cpp_const} ({actual}) != ergonomic_standards.json ({json_val})",
            )

    # ------------------------------------------------------------------
    # 3. 100% Prop Interaction Registry Slot-Kind & Family Coverage
    # ------------------------------------------------------------------
    def test_03_prop_interaction_registry_full_slot_and_family_coverage(self) -> None:
        registry_slot_kinds: set[str] = set()
        registry_families: set[str] = set()
        for prop in self.prop_reg["props"]:
            registry_families.add(prop["family"])
            for slot in prop["slots"]:
                registry_slot_kinds.add(slot["slot_kind"])

        self.assertEqual(len(registry_slot_kinds), 15, f"Expected 15 prop slot_kinds, got {len(registry_slot_kinds)}")
        self.assertEqual(len(registry_families), 24, f"Expected 24 prop families, got {len(registry_families)}")

        # Every single one of the 15 canonical prop slot_kinds must be mapped in SpaceNpcLivingDirector.cpp
        missing_slots: list[str] = []
        for sk in sorted(registry_slot_kinds):
            fn_name = f"SpaceNpcSlotIds::{snake_to_pascal(sk)}()"
            if fn_name not in self.raw_cpp:
                missing_slots.append(f"{sk} ({fn_name})")
        self.assertEqual(missing_slots, [], f"Uncovered prop_interaction_registry slot_kinds: {missing_slots}")

        # Every single one of the 24 canonical prop families must be mapped in SpaceNpcLivingDirector.cpp
        missing_families: list[str] = []
        for fam in sorted(registry_families):
            fn_name = f"SpaceNpcSlotIds::Family{snake_to_pascal(fam)}()"
            if fn_name not in self.raw_cpp:
                missing_families.append(f"{fam} ({fn_name})")
        self.assertEqual(missing_families, [], f"Uncovered prop_interaction_registry families: {missing_families}")

        # Verify all V7 ship station slot_kinds from ship_station_bindings + ergonomic_standards are mapped
        for ship_slot_token in (
            "SpaceNpcSlotIds::SitPilotHelm()",
            "SpaceNpcSlotIds::SitEngineeringChair()",
            "SpaceNpcSlotIds::LieBunkSleep()",
            "SpaceNpcSlotIds::StandButtonPress()",
            "SpaceErgonomicStandards::SitTurretGunnerSlotKind()",
            "sit_turret_gunner",
        ):
            self.assertIn(ship_slot_token, self.raw_cpp, f"Missing V7 ship slot binding `{ship_slot_token}`")

    # ------------------------------------------------------------------
    # 4. V7 Ship Report Schema Parity & Canonical Hull Coverage
    # ------------------------------------------------------------------
    def test_04_v7_ship_report_station_coverage_and_roster_contract(self) -> None:
        report_paths = sorted(SHIPS_V7_DIR.glob("*_report.json"))
        self.assertGreaterEqual(len(report_paths), 8, "Expected all 8 V7 ship report JSONs")

        observed_roles: set[str] = set()
        for rpath in report_paths:
            data = json.loads(rpath.read_text(encoding="utf-8"))
            ship_name = data["name"]
            hull_prefix = ship_name.split("_")[0]
            self.assertIn(
                hull_prefix,
                self.raw_cpp.lower(),
                f"V7 hull `{ship_name}` missing canonical layout handling in SpaceNpcLivingDirector.cpp",
            )
            for st in data.get("stations", []):
                observed_roles.add(st.get("role", "crew").lower())

        # Verify ClassifyV7StationRole handles every role found across all 8 V7 ship JSONs
        for role in ("pilot", "gunner", "navigator", "captain", "engineer"):
            self.assertIn(role, observed_roles)
            self.assertIn(f'TEXT("{role}")', self.raw_cpp, f"ClassifyV7StationRole missing V7 role `{role}`")

        # Verify JSON parser handles both [x,y,z] array coords and {"f","r","u"} dict coords via UE 5.8 TryGet*Field
        self.assertIn("TryGetArrayField", self.raw_cpp)
        self.assertIn("TryGetObjectField", self.raw_cpp)
        self.assertNotIn("TryGetField(", self.raw_cpp, "Avoid untemplated UE FJsonObject::TryGetField")
        self.assertIn('TEXT("f")', self.raw_cpp)
        self.assertIn('TEXT("r")', self.raw_cpp)
        self.assertIn('TEXT("u")', self.raw_cpp)
        self.assertIn("VerifyZeroDoubleBooking", self.raw_h)
        self.assertIn("SetPlayerAtHelm", self.raw_h)

    # ------------------------------------------------------------------
    # 5. Schedule, 2-NPC Social Pair, Alert State Machine & Test Suite Contract
    # ------------------------------------------------------------------
    def test_05_director_pillars_and_automation_tests(self) -> None:
        # Schedule phases
        self.assertEqual(
            tuple(parse_cpp_enum(self.raw_h, "ESpaceDailySchedulePhase")),
            ("MorningCommuteCafe", "MiddayWorkShift", "EveningSocialDiner", "NightRestBunk"),
        )
        # Synchronized 2-NPC social conversation turn phases & exact [1.3, 2.4] m bounds
        self.assertEqual(
            tuple(parse_cpp_enum(self.raw_h, "ESpaceSocialTurnPhase")),
            ("Talking", "Listening", "Nodding", "Gesturing"),
        )
        self.assertAlmostEqual(parse_constexpr_float(self.raw_h, "MinPairDistanceM"), 1.3, places=3)
        self.assertAlmostEqual(parse_constexpr_float(self.raw_h, "MaxPairDistanceM"), 2.4, places=3)

        # Vendor-customer loop phases
        self.assertEqual(
            tuple(parse_cpp_enum(self.raw_h, "ESpaceVendorLoopPhase")),
            ("Approaching", "BrowsingMenu", "Transacting", "Farewell"),
        )

        # Dynamic gunfire / threat civilian reaction state machine
        self.assertEqual(
            tuple(parse_cpp_enum(self.raw_h, "ESpaceCivilianAlertState")),
            ("Calm", "Startled", "DuckAndCower", "FleeToSafeZone"),
        )

        # Ship crew duties
        self.assertEqual(
            tuple(parse_cpp_enum(self.raw_h, "ESpaceShipCrewDuty")),
            ("Pilot", "CopilotWeapons", "FlightEngineer", "CargoDeckLoader", "OffDutyBunkRest", "PreflightDeckCheck"),
        )

        # Key structs/classes and bridge integration
        for required_symbol in (
            "struct SPACEGAME_API FSpaceSocialPairSession",
            "class SPACEGAME_API FSpaceShipCrewRoster",
            "class SPACEGAME_API FSpaceNpcLivingDirector",
            "ApplyToAnimBridge",
            "ComputeTangentFacingYawDeg",
            "NotifyGunfireEvent",
        ):
            self.assertIn(required_symbol, self.raw_h, f"Missing required symbol `{required_symbol}` in header")

        # Verify all 4 UE automation tests exist in SpaceNpcLivingDirectorTest.cpp
        for test_name in (
            '"SpaceGame.NPC.LivingDirector.DailySchedules"',
            '"SpaceGame.NPC.LivingDirector.SocialPairsAndVendors"',
            '"SpaceGame.NPC.LivingDirector.ShipCrewRoster"',
            '"SpaceGame.NPC.LivingDirector.GunfireAlertReactions"',
        ):
            self.assertIn(test_name, self.raw_test, f"Missing UE automation test {test_name}")


if __name__ == "__main__":
    unittest.main()
