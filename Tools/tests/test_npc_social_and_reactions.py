#!/usr/bin/env python3
"""Phase B VS3 Living Civilian Micro-Behaviors, Social Encounters & Hazard Reactions Gate.

`Tools/tests/test_npc_social_and_reactions.py`

Fast offline CPU verification (< 0.1s, zero UE / Blender / AWS dependencies) cross-checking
Phase B Vertical Slice 3 living civilian micro-behaviors across:
  - `Source/SpaceGame/Public/SpaceNpcSchedule.h`
  - `Source/SpaceGame/Private/SpaceNpcSchedule.cpp`
  - `Source/SpaceGame/Private/SpaceNpcLife.cpp`
  - `Source/SpaceGame/Private/Tests/SpaceNpcScheduleTest.cpp`
  - Read-only cross-checks against `Source/SpaceGame/Private/SpaceAnimInstance.cpp`

Validates:
  1. Binary/ODR header safety and preservation of locked VS1/VS2 enums
     (`ESpaceConversationMood` == 4 moods, `ESpaceLocomotionOverlay` == 16 overlays).
  2. Passing pedestrian social micro-encounters: 2.5-5.5 s duration, >= 18 s per-NPC cooldown,
     hard active pair cap, Cheerful/Neutral compatibility, speaker alternation, eye-contact LookAt,
     and canonical `PSD_Seated_CivilianSocial` Motion Matching DB routing.
  3. Player-proximity awareness (<= 4.5 m / 450 cm, forward cone dot > 0.25) for shopkeepers,
     bartenders, bench-sitters, and standing patrons + vendor/bar counter polite `NodAgree` greeting pulse.
  4. Dynamic gunfire (<= 22 m / 2200 cm) & starship landing thruster-wash (<= 16 m / 1600 cm)
     world-event hook `NotifyCivilianHazardPulse(WorldPosCm, RadiusCm, bIsGunfire)`, Alert/Fearful
     mood shifts, Smart-Object/encounter interruption, `WalkBrisk` / `JogSprint` / `CombatCoverLow`
     Motion Matching DB & speed threshold parity, and 12-20 s calm recovery.
  5. Standing idle micro-fidget variety (`CheckDatapadWrist`, `WeightShift`, `GlanceSkyShips`,
     `RelaxedCounterLean`) with deterministic per-NPC SplitMix32 salted timer desynchronization.
  6. Full `SpaceNpcLife.cpp` runtime wiring, `SpaceNpcScheduleTest.cpp` C++ automation test
     coverage (`SpaceGame.NPC.SocialAndReactions`), and C++ brace/syntax hygiene.

Usage:
    python3 Tools/tests/test_npc_social_and_reactions.py -v
    python3 -m unittest Tools/tests/test_npc_social_and_reactions.py -v
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEDULE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceNpcSchedule.h"
SCHEDULE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcSchedule.cpp"
NPC_LIFE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcLife.cpp"
SCHEDULE_TEST_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceNpcScheduleTest.cpp"
ANIM_INSTANCE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceAnimInstance.cpp"


def strip_cpp_comments_and_strings(src: str) -> str:
    """Strip C++ comments and replace string/char literal bodies for clean brace/symbol checks."""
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
                    i += 2
                else:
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


def parse_constexpr_number(src: str, name: str) -> float:
    m = re.search(rf"static\s+constexpr\s+(?:float|double|int32)\s+{re.escape(name)}\s*=\s*([+-]?[0-9.]+)f?\s*;", src)
    if not m:
        raise AssertionError(f"Could not find `static constexpr ... {name} = ...;`")
    return float(m.group(1))


def splitmix32(val: int) -> int:
    x = (val + 0x9E3779B9) & 0xFFFFFFFF
    x = ((x ^ (x >> 16)) * 0x85EBCA6B) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 0xC2B2AE35) & 0xFFFFFFFF
    return (x ^ (x >> 16)) & 0xFFFFFFFF


def hash_to_unit_float(seed: int) -> float:
    return float(splitmix32(seed) >> 8) * (1.0 / 16777216.0)


class TestPhaseBVS3NpcSocialAndReactions(unittest.TestCase):
    hdr: str
    cpp: str
    life_cpp: str
    test_cpp: str
    anim_cpp: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.hdr = SCHEDULE_H.read_text(encoding="utf-8")
        cls.cpp = SCHEDULE_CPP.read_text(encoding="utf-8")
        cls.life_cpp = NPC_LIFE_CPP.read_text(encoding="utf-8")
        cls.test_cpp = SCHEDULE_TEST_CPP.read_text(encoding="utf-8")
        cls.anim_cpp = ANIM_INSTANCE_CPP.read_text(encoding="utf-8")

    def test_01_header_odr_safety_and_locked_enum_preservation(self) -> None:
        # Locked VS1/VS2 enums MUST remain untouched (zero RigLogic or overlay count breakage).
        conv_moods = parse_cpp_enum(self.hdr, "ESpaceConversationMood")
        self.assertEqual(tuple(conv_moods), ("Neutral", "Cheerful", "Defensive", "Angry"))

        overlays = parse_cpp_enum(self.hdr, "ESpaceLocomotionOverlay")
        self.assertEqual(len(overlays), 16, f"ESpaceLocomotionOverlay must remain 16, got {len(overlays)}")

        # New VS3 enums cleanly cover awareness roles, Alert/Fearful reaction moods, hazard actions & 4 idle fidgets.
        self.assertEqual(
            tuple(parse_cpp_enum(self.hdr, "ESpaceCivilianAwarenessRole")),
            ("None", "Shopkeeper", "Bartender", "BenchSitter", "StandingPatron"),
        )
        self.assertEqual(
            tuple(parse_cpp_enum(self.hdr, "ESpaceCivilianReactionMood")),
            ("Calm", "Alert", "Fearful"),
        )
        self.assertEqual(
            tuple(parse_cpp_enum(self.hdr, "ESpaceCivilianHazardAction")),
            ("None", "DuckCover", "BriskScatter", "SprintScatter"),
        )
        self.assertEqual(
            tuple(parse_cpp_enum(self.hdr, "ESpaceIdleMicroFidget")),
            ("CheckDatapadWrist", "WeightShift", "GlanceSkyShips", "RelaxedCounterLean"),
        )

        # Global world-event hook exported with SPACEGAME_API and declaration-only in header (ODR-safe!).
        self.assertRegex(
            self.hdr,
            r"SPACEGAME_API\s+uint64\s+NotifyCivilianHazardPulse\s*\(\s*const\s+FVector\s*&\s*WorldPosCm\s*,\s*float\s+RadiusCm\s*,\s*bool\s+bIsGunfire\s*\)\s*;",
        )
        self.assertRegex(
            self.cpp,
            r"uint64\s+NotifyCivilianHazardPulse\s*\(\s*const\s+FVector\s*&\s*WorldPosCm\s*,\s*float\s+RadiusCm\s*,\s*bool\s+bIsGunfire\s*\)\s*\{",
        )
        # Ensure zero non-inline free function bodies leaked into SpaceNpcSchedule.h.
        clean_hdr = strip_cpp_comments_and_strings(self.hdr)
        self.assertNotRegex(
            clean_hdr,
            r"SPACEGAME_API\s+[A-Za-z0-9_<>:&*\s]+\bNotifyCivilianHazardPulse\s*\([^)]*\)\s*\{",
        )

    def test_02_social_micro_encounter_invariants_and_civilian_social_db(self) -> None:
        min_dur = parse_constexpr_number(self.hdr, "MinMicroEncounterDurationSec")
        max_dur = parse_constexpr_number(self.hdr, "MaxMicroEncounterDurationSec")
        cooldown = parse_constexpr_number(self.hdr, "MicroEncounterCooldownSec")
        pair_cap = int(parse_constexpr_number(self.hdr, "DefaultMaxActiveEncounterPairs"))
        trig_rad = parse_constexpr_number(self.hdr, "MicroEncounterTriggerRadiusCm")

        self.assertAlmostEqual(min_dur, 2.5, places=3)
        self.assertAlmostEqual(max_dur, 5.5, places=3)
        self.assertGreaterEqual(cooldown, 18.0)
        self.assertTrue(1 <= pair_cap <= 12, f"Hard active pair cap {pair_cap} must stay sane")
        self.assertTrue(120.0 <= trig_rad <= 350.0, f"Trigger radius {trig_rad} cm out of natural passing range")

        # Real 9,905-pose CivilianSocial Motion Matching DB path parity with SpaceAnimInstance.cpp!
        social_db_path = "/Game/Animation/GASP/Databases/PSD_Seated_CivilianSocial"
        self.assertIn(social_db_path, self.cpp)
        self.assertIn(social_db_path, self.anim_cpp)
        self.assertIn("PSD_Seated_CivilianSocial", self.cpp)

        # Compatibility, cap, speaker alternation, eye-contact LookAt, and cooldown enforcement in implementation.
        for required_snippet in (
            "InMood == ESpaceConversationMood::Cheerful || InMood == ESpaceConversationMood::Neutral",
            "ActiveEncounters.Num() >= MaxActiveEncounterPairs",
            "IsNpcOnEncounterCooldown",
            "LookAtPartnerEyeWorldCm = PartnerEye",
            "1 - InitialSpeaker",
            "EncounterCooldownUntilSec.Add(Removed.NpcAId, CooldownEndSec)",
            "EncounterCooldownUntilSec.Add(Removed.NpcBId, CooldownEndSec)",
        ):
            self.assertIn(required_snippet, self.cpp, f"SpaceNpcSchedule.cpp missing micro-encounter logic `{required_snippet}`")

    def test_03_player_gaze_awareness_and_counter_greeting_invariants(self) -> None:
        gaze_dist = parse_constexpr_number(self.hdr, "PlayerGazeMaxDistanceCm")
        gaze_dot = parse_constexpr_number(self.hdr, "PlayerGazeMinForwardDot")
        greet_dist = parse_constexpr_number(self.hdr, "CounterGreetingMaxDistanceCm")
        greet_dur = parse_constexpr_number(self.hdr, "CounterGreetingDurationSec")
        greet_cd = parse_constexpr_number(self.hdr, "CounterGreetingCooldownSec")

        self.assertAlmostEqual(gaze_dist, 450.0, places=3, msg="Player gaze radius must equal 4.5 m (450 cm)")
        self.assertAlmostEqual(gaze_dot, 0.25, places=3, msg="Forward gaze cone threshold must equal 0.25")
        self.assertLessEqual(greet_dist, gaze_dist)
        self.assertGreaterEqual(greet_dist, 200.0)
        self.assertTrue(1.5 <= greet_dur <= 4.0)
        self.assertGreaterEqual(greet_cd, 10.0)

        for required_snippet in (
            "ForwardDot > PlayerGazeMinForwardDot",
            "DistCm <= static_cast<double>(PlayerGazeMaxDistanceCm)",
            "IsEligibleForPlayerGaze",
            "IsVendorOrBarCounterRole",
            "ESpaceConversationGesture::NodAgree",
            "bGreetingJustTriggered = true",
            "bGreetingPulseActive = true",
            "ESpaceCivilianAwarenessRole::Shopkeeper",
            "ESpaceCivilianAwarenessRole::Bartender",
            "ESpaceCivilianAwarenessRole::BenchSitter",
            "ESpaceCivilianAwarenessRole::StandingPatron",
        ):
            self.assertIn(required_snippet, self.cpp, f"SpaceNpcSchedule.cpp missing player awareness logic `{required_snippet}`")

    def test_04_gunfire_and_ship_wash_hazard_reactions_and_recovery(self) -> None:
        gun_rad = parse_constexpr_number(self.hdr, "DefaultGunfireReactionRadiusCm")
        wash_rad = parse_constexpr_number(self.hdr, "DefaultShipWashReactionRadiusCm")
        min_rec = parse_constexpr_number(self.hdr, "MinHazardRecoveryCalmSec")
        max_rec = parse_constexpr_number(self.hdr, "MaxHazardRecoveryCalmSec")

        self.assertAlmostEqual(gun_rad, 2200.0, places=3, msg="Gunfire reaction radius must equal 22 m (2200 cm)")
        self.assertAlmostEqual(wash_rad, 1600.0, places=3, msg="Starship thruster-wash radius must equal 16 m (1600 cm)")
        self.assertAlmostEqual(min_rec, 12.0, places=3, msg="Min calm recovery must equal 12 s")
        self.assertAlmostEqual(max_rec, 20.0, places=3, msg="Max calm recovery must equal 20 s")

        # Verify exact Motion Matching database path parity with SpaceAnimInstance.cpp!
        for db_path in (
            "/Game/Animation/GASP/Databases/PSD_Unarmed_WalkBrisk",
            "/Game/Animation/GASP/Databases/PSD_Unarmed_JogSprint",
            "/Game/Animation/GASP/Databases/PSD_Combat_CoverLow",
        ):
            self.assertIn(db_path, self.cpp, f"SpaceNpcSchedule.cpp missing Motion Matching DB path `{db_path}`")
            self.assertIn(db_path, self.anim_cpp, f"SpaceAnimInstance.cpp missing Motion Matching DB path `{db_path}`")

        # Cross-verify SpaceAnimInstance speed routing thresholds (WalkBrisk >= 140 cm/s, JogSprint >= 260 cm/s).
        self.assertIn("SpeedCmPerSec >= 260.0f", self.anim_cpp)
        self.assertIn("SpeedCmPerSec >= 140.0f", self.anim_cpp)

        # Verify scatter speeds in SpaceNpcSchedule.cpp cleanly land inside WalkBrisk [140..259] and JogSprint [>= 260].
        brisk_speeds = [float(x) for x in re.findall(r"NewDbTag\s*=\s*WalkBriskDatabaseTag\(\);\s*NewDbPath\s*=\s*WalkBriskDatabasePath\(\);\s*NewSpeedCm\s*=\s*([0-9.]+)f;", self.cpp)]
        jog_speeds = [float(x) for x in re.findall(r"NewDbTag\s*=\s*JogSprintDatabaseTag\(\);\s*NewDbPath\s*=\s*JogSprintDatabasePath\(\);\s*NewSpeedCm\s*=\s*([0-9.]+)f;", self.cpp)]
        self.assertGreaterEqual(len(brisk_speeds), 2, "Expected WalkBrisk scatter speeds for both gunfire and ship wash")
        self.assertGreaterEqual(len(jog_speeds), 2, "Expected JogSprint scatter speeds for both gunfire and ship wash")
        for spd in brisk_speeds:
            self.assertTrue(140.0 <= spd < 260.0, f"WalkBrisk scatter speed {spd} cm/s outside [140, 260)")
        for spd in jog_speeds:
            self.assertGreaterEqual(spd, 260.0, f"JogSprint scatter speed {spd} cm/s must be >= 260 cm/s")

        # Verify encounter cancellation, casual Smart-Object break, Alert/Fearful moods, and calm recovery cleanup.
        for required_snippet in (
            "CancelMicroEncounterForNpc(InNpcId, SafeTimeSec",
            "State.bBreakCasualSmartSlot = true;",
            "ESpaceCivilianReactionMood::Alert",
            "ESpaceCivilianReactionMood::Fearful",
            "ExistingState->CalmElapsedSec >= ExistingState->RecoveryDurationSec",
            "ActiveHazardReactions.Remove(InNpcId);",
        ):
            self.assertIn(required_snippet, self.cpp, f"SpaceNpcSchedule.cpp missing hazard reaction logic `{required_snippet}`")

    def test_05_standing_idle_micro_fidgets_and_deterministic_desync(self) -> None:
        min_fidget = parse_constexpr_number(self.hdr, "MinIdleFidgetDurationSec")
        max_fidget = parse_constexpr_number(self.hdr, "MaxIdleFidgetDurationSec")
        self.assertTrue(4.0 <= min_fidget < max_fidget <= 10.0)

        for required_snippet in (
            "ESpaceIdleMicroFidget::CheckDatapadWrist",
            "ESpaceIdleMicroFidget::WeightShift",
            "ESpaceIdleMicroFidget::GlanceSkyShips",
            "ESpaceIdleMicroFidget::RelaxedCounterLean",
            "Out.Gesture = ESpaceConversationGesture::CheckDatapad;",
            "Out.HeadPitchOffsetRad = -0.28f;",
            "Out.HeadPitchOffsetRad = 0.30f;",
            "Out.FacialWeights.PostureOpenness = FMath::Max(Out.FacialWeights.PostureOpenness, 0.72f);",
        ):
            self.assertIn(required_snippet, self.cpp, f"SpaceNpcSchedule.cpp missing idle micro-fidget logic `{required_snippet}`")

        # Mirror the exact C++ SplitMix32 salted timer math across 32 NPCs at t=12.0 s:
        # proves zero robotic crowd lockstep and 100% 4-fidget cycle coverage for counter NPCs.
        counter_cycle = ("RelaxedCounterLean", "CheckDatapadWrist", "WeightShift", "GlanceSkyShips")
        simultaneous: set[str] = set()
        for npc_id in range(1000, 1032):
            base_hash = splitmix32(((npc_id * 0x9E3779B1) & 0xFFFFFFFF) ^ 0x51F15E5)
            cycle_dur = min_fidget + (max_fidget - min_fidget) * hash_to_unit_float((base_hash + 13) & 0xFFFFFFFF)
            phase_salt = hash_to_unit_float((base_hash + 29) & 0xFFFFFFFF) * cycle_dur
            cycle_idx = int((12.0 + phase_salt) // cycle_dur)
            fidget = counter_cycle[(cycle_idx + (base_hash % 4)) % 4]
            simultaneous.add(fidget)

            if npc_id == 1000:
                seen_4 = {
                    counter_cycle[(int((step * cycle_dur + 0.25 + phase_salt) // cycle_dur) + (base_hash % 4)) % 4]
                    for step in range(4)
                }
                self.assertEqual(len(seen_4), 4, "Counter NPC must rotate through all 4 micro-fidgets")

        self.assertGreaterEqual(len(simultaneous), 3, f"Expected >= 3 simultaneous idle micro-fidgets, got {simultaneous}")

    def test_06_space_npc_life_runtime_wiring_and_bridge_routing(self) -> None:
        required_life_tokens = (
            "FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector()",
            "BehaviorDir.TickIfNeeded(WorldTimeSec)",
            "DetectAmbientGunfireAndShipWash(",
            "NotifyCivilianHazardPulse(",
            "BehaviorDir.EvaluateCivilianHazardReaction(",
            "HazardReaction.bBreakCasualSmartSlot",
            "ReleaseActiveSmartClaim()",
            "FSpaceCivilianMicroBehaviorDirector::CombatCoverLowDatabaseTag()",
            "BehaviorDir.QueryMicroEncounterForNpc(",
            "BehaviorDir.TryStartSocialMicroEncounter(",
            "BehaviorDir.UpdateEncounterMemberPose(",
            "MicroEncView.PoseSearchDatabaseTag",
            "MicroEncView.LookAtPartnerEyeWorldCm",
            "FSpaceCivilianMicroBehaviorDirector::ClassifyAwarenessRole(",
            "BehaviorDir.EvaluatePlayerAwareness(",
            "AwarenessResult.bTrackPlayerGaze",
            "AwarenessResult.bGreetingPulseActive",
            "FSpaceCivilianMicroBehaviorDirector::EvaluateIdleMicroFidget(",
            "FidgetState.Gesture",
            "FidgetState.LookAtWorldCm",
            "SpaceMetaHuman::UpdateFaceLodAndRigLogic(",
            "ducking for cover",
            "stopping for a quick word",
        )
        for token in required_life_tokens:
            self.assertIn(token, self.life_cpp, f"SpaceNpcLife.cpp missing VS3 wiring token `{token}`")

    def test_07_cpp_automation_tests_and_syntax_hygiene(self) -> None:
        # Both existing DailyRoutines AND new SocialAndReactions C++ automation tests present.
        self.assertIn('SpaceGame.NPC.DailyRoutines', self.test_cpp)
        self.assertIn('SpaceGame.NPC.SocialAndReactions', self.test_cpp)
        for expected_call in (
            "TryStartSocialMicroEncounter",
            "EvaluatePassingPedestrians",
            "IsNpcOnEncounterCooldown",
            "CivilianSocialDatabaseTag",
            "EvaluatePlayerAwareness",
            "NotifyCivilianHazardPulse",
            "EvaluateCivilianHazardReaction",
            "WalkBriskDatabaseTag",
            "JogSprintDatabaseTag",
            "EvaluateIdleMicroFidget",
        ):
            self.assertIn(expected_call, self.test_cpp, f"SpaceNpcScheduleTest.cpp missing coverage for `{expected_call}`")

        # Verify balanced delimiters and zero forbidden typo'd ARKit curves across all 4 owned C++ files.
        forbidden_curves = (
            "mouthSmileLeft",
            "mouthSmileRight",
            "CTRL_expressions_mouthSmileL",
            "CTRL_expressions_browFurrowL",
            "CTRL_expressions_eyeSquintL",
        )
        for path in (SCHEDULE_H, SCHEDULE_CPP, NPC_LIFE_CPP, SCHEDULE_TEST_CPP):
            raw = path.read_text(encoding="utf-8")
            for bad in forbidden_curves:
                self.assertNotIn(bad, raw, f"Forbidden curve `{bad}` found in {path.name}")
            clean = strip_cpp_comments_and_strings(raw)
            self.assertEqual(clean.count("{"), clean.count("}"), f"Unbalanced {{}} in {path.name}")
            self.assertEqual(clean.count("("), clean.count(")"), f"Unbalanced () in {path.name}")
            self.assertEqual(clean.count("["), clean.count("]"), f"Unbalanced [] in {path.name}")
            if_cnt = len(re.findall(r"^\s*#\s*(?:if|ifdef|ifndef)\b", raw, re.M))
            endif_cnt = len(re.findall(r"^\s*#\s*endif\b", raw, re.M))
            self.assertEqual(if_cnt, endif_cnt, f"Unbalanced #if/#endif in {path.name}")


if __name__ == "__main__":
    unittest.main()
