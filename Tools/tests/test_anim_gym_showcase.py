#!/usr/bin/env python3
"""Animation Gym Showcase & Catwalk Foot-Lock IK Regression Gate Suite.

`Tools/tests/test_anim_gym_showcase.py`

Fast offline verification validating:
  1. Deliverable 1 (`Source/SpaceGame/Private/SpaceAnimInstance.cpp`):
       - Foot-sole 7.5 cm sphere sweep (`SweepSingleByChannel` + `FCollisionShape::MakeSphere`)
         replacing 0-radius `LineTraceSingleByChannel` in `UpdatePlanetUpFootLockTraces`
       - Tightened envelope (`FootTraceUpCm = 26.0`, `FootTraceDownCm = 42.0`, `MaxFootOffsetCm = 18.0f`)
       - Walkable normal check (`>= 0.65`) and `!Hit.bStartPenetrating` guard
       - Flat-deck / ledge-drop sanity guard in `ApplyUniversalFootLockIK` clamping
         `ClampedOffL/R` to `[-16, +16] cm` (with smooth fade toward 0 below -16 cm) and
         `TargetPelvisDropCm` to `[-14, 0] cm`.
  2. Deliverable 2 (`SpaceAnimGymShowcase.h`, `SpaceAnimGymShowcase.cpp`):
       - Seam C `FSpaceKitShowcaseContext` exact 16-field layout + `SpaceAnimGymShowcase` API
         (`IsRequested`, `IsAnimGymShowcaseActive`, `ShotDirectory`, `ExpectedShotCount`, `Reset`,
          `RunAnimGymShowcase`, `TickAnimGymShowcase`, `Tick`)
       - All 7 core animation clips x 12 frames (`0.0833 s` = 12 FPS, `anim_gym_<clip>_f00..f11.png`)
       - Calibrated metric height ruler (`0.0, 0.5, 1.0, 1.5, 1.75 m`) and open-grate steel catwalk
       - Zero `/Engine/BasicShapes/` and zero `WorldGridMaterial` fallbacks
       - Telemetry schema (`Saved/Reports/anim_gym_telemetry.json`) and sentinel `[anim_gym] done`
       - Linux Clang 20 strictness (zero `FMath::Hypot`, balanced delimiters/`#if`, zero unused
         `static` helpers, scope-aware `-Wshadow` audit, clean teardown).
  3. Post-processor (`Tools/stitch_anim_gym.py`):
       - Pure-Python frame discovery, telemetry formatting, and frame badge formatting
       - End-to-end animated GIF + 4x3 JPG filmstrip generation via Pillow when available
         (including `/opt/homebrew/bin/python3` subprocess check).

Usage:
    python3 -m unittest Tools/tests/test_anim_gym_showcase.py -v
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "Tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import stitch_anim_gym  # noqa: E402

ANIM_INSTANCE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceAnimInstance.cpp"
ANIM_INSTANCE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceAnimInstance.h"
GYM_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceAnimGymShowcase.h"
GYM_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceAnimGymShowcase.cpp"
SITE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceSite.h"
METAHUMAN_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceMetaHuman.h"
FACE_ANIM_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceFaceAnimInstance.h"
TRAVERSAL_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceTraversalSystem.h"
COVER_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceCoverSystem.h"
PLANET_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "PlanetActor.h"
STITCH_PY = REPO_ROOT / "Tools" / "stitch_anim_gym.py"

EXPECTED_CONTEXT_FIELDS: tuple[str, ...] = (
    "World",
    "Planet",
    "Camera",
    "Ship",
    "Walker",
    "SkyLight",
    "ShotDir",
    "SunPlanetM",
    "ViewPlanetM",
    "TestFailures",
    "bShowcaseCameraActive",
    "bArdenPlacesPopulated",
    "ArdenStreamedActors",
    "AnchorGroundCm",
    "AnchorUp",
    "AnchorNorth",
)

EXPECTED_CLIPS: tuple[str, ...] = (
    "walk_unarmed_profile",
    "walk_catwalk_profile",
    "rifle_ads_closeup",
    "rifle_walk_lowered",
    "rifle_reload_seq",
    "pistol_ads_closeup",
    "crate_carry_walk",
    "gasp_barricade_vault",
    "division_cover_peek_reload",
    "facial_mood_closeup",
)

EXPECTED_HTML_GROUPS: tuple[str, ...] = (
    "Weapon Handling",
    "Locomotion & Traversal",
    "Cover & RigLogic Facial Expressions",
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


def strip_cpp_comments_and_strings(src: str) -> str:
    """Remove comments and string/char literals for syntax & scope checks."""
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
            out.append(" ")
            i += 1
            while i < n and src[i] != quote:
                if src[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    if src[i] == "\n":
                        out.append("\n")
                    i += 1
            if i < n:
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def extract_named_block(src: str, header_regex: str) -> str:
    """Find a C++ struct/function/namespace definition header and return its balanced braced body."""
    match = re.search(header_regex, src)
    if not match:
        raise AssertionError(f"Could not locate C++ block matching regex: {header_regex}")
    open_idx = src.find("{", match.end() - 1)
    if open_idx < 0:
        raise AssertionError(f"Missing opening brace for regex: {header_regex}")
    depth = 0
    for idx in range(open_idx, len(src)):
        if src[idx] == "{":
            depth += 1
        elif src[idx] == "}":
            depth -= 1
            if depth == 0:
                return src[open_idx + 1 : idx]
    raise AssertionError(f"Unbalanced braces for regex: {header_regex}")


class TestCatwalkFootLockFix(unittest.TestCase):
    """Regression gates for Deliverable 1: bent-knees catwalk Foot-Lock IK fix."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_anim = ANIM_INSTANCE_CPP.read_text(encoding="utf-8")
        cls.src_anim = strip_cpp_comments(cls.raw_anim)
        cls.clean_anim = strip_cpp_comments_and_strings(cls.raw_anim)

    def test_01_sphere_sweep_constants_and_header(self) -> None:
        self.assertIn('#include "CollisionShape.h"', self.src_anim)
        self.assertIn("constexpr double FootTraceUpCm = 26.0;", self.src_anim)
        self.assertIn("constexpr double FootTraceDownCm = 42.0;", self.src_anim)
        self.assertIn("constexpr float MaxFootOffsetCm = 18.0f;", self.src_anim)
        self.assertIn("constexpr float FootSoleSweepRadiusCm = 7.5f;", self.src_anim)
        self.assertIn("constexpr double MinFootWalkableNormalDot = 0.65;", self.src_anim)
        self.assertIn("constexpr float FootLedgeDropGuardCm = 16.0f;", self.src_anim)
        self.assertIn("constexpr float MaxFootPelvisDropCm = 14.0f;", self.src_anim)

    def test_02_update_foot_lock_uses_sphere_sweep_and_normal_guard(self) -> None:
        fn_body = extract_named_block(
            self.src_anim,
            r"void\s+USpaceAnimInstance::UpdatePlanetUpFootLockTraces\s*\([^)]*\)\s*\{",
        )
        self.assertIn("FCollisionShape::MakeSphere(FootSoleSweepRadiusCm)", fn_body)
        self.assertIn("SweepSingleByChannel(", fn_body)
        self.assertNotIn("LineTraceSingleByChannel(", fn_body)
        self.assertIn("!Hit.bStartPenetrating", fn_body)
        self.assertIn(">= MinFootWalkableNormalDot", fn_body)
        self.assertIn("FootLedgeDropGuardCm", fn_body)

    def test_03_apply_universal_foot_lock_sanity_guard(self) -> None:
        fn_body = extract_named_block(
            self.src_anim,
            r"void\s+ApplyUniversalFootLockIK\s*\([^)]*\)\s*\{",
        )
        self.assertIn("SanitizeFootOffsetCm", fn_body)
        self.assertIn("FootLedgeDropGuardCm", fn_body)
        self.assertIn("-MaxFootPelvisDropCm, 0.0f", fn_body)
        self.assertNotIn("-22.0f, 22.0f", fn_body)
        self.assertNotIn("-22.0f, 0.0f", fn_body)

    def test_04_anim_instance_syntax_and_clang20_hygiene(self) -> None:
        self.assertNotIn("FMath::Hypot", self.raw_anim)
        stack: list[tuple[str, int]] = []
        pairs = {")": "(", "}": "{", "]": "["}
        line_no = 1
        for ch in self.clean_anim:
            if ch == "\n":
                line_no += 1
            elif ch in "({[":
                stack.append((ch, line_no))
            elif ch in ")}]":
                self.assertTrue(
                    stack and stack[-1][0] == pairs[ch],
                    f"SpaceAnimInstance.cpp: unmatched closing '{ch}' at line {line_no}",
                )
                stack.pop()
        self.assertEqual(stack, [], f"SpaceAnimInstance.cpp: unclosed delimiters: {stack[-3:]}")


class TestAnimGymShowcase(unittest.TestCase):
    """Offline regression gates for Deliverable 2: Animation Gym Showcase & stitcher."""

    @classmethod
    def setUpClass(cls) -> None:
        if not GYM_H.exists():
            raise AssertionError(f"Missing showcase header: {GYM_H}")
        if not GYM_CPP.exists():
            raise AssertionError(f"Missing showcase source: {GYM_CPP}")
        cls.raw_h = GYM_H.read_text(encoding="utf-8")
        cls.raw_cpp = GYM_CPP.read_text(encoding="utf-8")
        cls.src_h = strip_cpp_comments(cls.raw_h)
        cls.src_cpp = strip_cpp_comments(cls.raw_cpp)
        cls.clean_h = strip_cpp_comments_and_strings(cls.raw_h)
        cls.clean_cpp = strip_cpp_comments_and_strings(cls.raw_cpp)

        cls.site_h = strip_cpp_comments(SITE_H.read_text(encoding="utf-8"))
        cls.anim_h = strip_cpp_comments(ANIM_INSTANCE_H.read_text(encoding="utf-8"))
        cls.mh_h = strip_cpp_comments(METAHUMAN_H.read_text(encoding="utf-8"))
        cls.face_h = strip_cpp_comments(FACE_ANIM_H.read_text(encoding="utf-8"))
        cls.trav_h = strip_cpp_comments(TRAVERSAL_H.read_text(encoding="utf-8"))
        cls.cover_h = strip_cpp_comments(COVER_H.read_text(encoding="utf-8"))
        cls.planet_h = strip_cpp_comments(PLANET_H.read_text(encoding="utf-8"))

    def test_01_seam_c_header_and_source_api(self) -> None:
        self.assertIn("#pragma once", self.src_h)
        self.assertIn("struct FSpaceKitShowcaseContext", self.src_h)
        self.assertIn("namespace SpaceAnimGymShowcase", self.src_h)
        self.assertIn("namespace SpaceAnimGymShowcase", self.src_cpp)

        ctx_body = extract_named_block(self.src_h, r"struct\s+FSpaceKitShowcaseContext\s*\{")
        for field_name in EXPECTED_CONTEXT_FIELDS:
            self.assertRegex(
                ctx_body,
                rf"\b{re.escape(field_name)}\b",
                f"FSpaceKitShowcaseContext missing expected field '{field_name}'",
            )

        for decl in (
            "bool IsRequested();",
            "bool IsAnimGymShowcaseActive();",
            "FString ShotDirectory();",
            "int32 ExpectedShotCount();",
            "void Reset();",
            "void RunAnimGymShowcase(UWorld* World);",
            "void TickAnimGymShowcase(UWorld* World, float DeltaSeconds);",
            "void Tick(FSpaceKitShowcaseContext& Ctx, float DeltaSeconds);",
        ):
            self.assertIn(decl, self.src_h, f"SpaceAnimGymShowcase.h missing declaration: {decl}")

        for impl in (
            "bool IsRequested()",
            "bool IsAnimGymShowcaseActive()",
            "FString ShotDirectory()",
            "int32 ExpectedShotCount()",
            "void Reset()",
            "void RunAnimGymShowcase(UWorld* World)",
            "void TickAnimGymShowcase(UWorld* World, const float DeltaSeconds)",
            "void Tick(FSpaceKitShowcaseContext& Ctx, const float DeltaSeconds)",
        ):
            self.assertIn(impl, self.src_cpp, f"SpaceAnimGymShowcase.cpp missing implementation: {impl}")

        self.assertIn('TEXT("PlanetAnimGymShowcase")', self.src_cpp)
        self.assertIn('TEXT("AnimGymShowcase")', self.src_cpp)
        self.assertIn("FramesPerClip = 36;", self.src_cpp)
        self.assertIn("FrameStepSec = 1.0f / 18.0f;", self.src_cpp)
        self.assertIn("CoreClipTotal = 10;", self.src_cpp)
        self.assertIn('TEXT("Screenshots/LinuxEditor")', self.src_cpp)

    def test_02_ten_clips_barricade_cover_facial_and_telemetry_schema(self) -> None:
        self.assertEqual(len(EXPECTED_CLIPS), 10)
        for clip_name in EXPECTED_CLIPS:
            self.assertIn(f'TEXT("{clip_name}")', self.src_cpp, f"Missing core clip '{clip_name}'")

        # Zero fallback geometry or grid materials
        self.assertNotIn("/Engine/BasicShapes/", self.src_cpp)
        self.assertNotIn("WorldGridMaterial", self.src_cpp)

        # Calibrated height ruler (0.0, 0.5, 1.0, 1.5, 1.75 m), open-grate catwalk & Tier-3 barricade
        self.assertIn("{ 0.0, 50.0, 100.0, 150.0, 175.0 }", self.src_cpp)
        self.assertIn("SM_mk_catwalk_grate_4m", self.src_cpp)
        self.assertIn("SM_mkh_deployable_cover_barricade", self.src_cpp)
        self.assertIn("BarricadeCanonicalHeightCm", self.src_cpp)
        self.assertIn("SubjectRootOffsetAlongUpCm", self.src_cpp)
        self.assertIn('TEXT("anim_gym_%s_f%02d.png")', self.src_cpp)
        self.assertIn('TEXT("anim_gym_telemetry.json")', self.src_cpp)
        self.assertIn('UE_LOG(LogTemp, Display, TEXT("[anim_gym] done"));', self.src_cpp)

        # Clip 8: GASP Barricade Vault via FSpaceTraversalController + FSpaceTraversalProber
        for tok in (
            '#include "SpaceTraversalSystem.h"',
            "FSpaceTraversalController",
            "FSpaceTraversalProber::ProbeWorld",
            "FSpaceTraversalProber::ClassifyObstacle",
            "ESpaceTraversalAction::VaultCover",
            "SetTraversalSnapshot(",
        ):
            self.assertIn(tok, self.src_cpp, f"Missing GASP traversal vault wiring: {tok}")

        # Clip 9: Division Cover Peek & Reload via FSpaceCoverQuery + FSpaceDivisionCoverController
        for tok in (
            '#include "SpaceCoverSystem.h"',
            "FSpaceCoverQuery",
            "FSpaceDivisionCoverController",
            "MakeDeployableBarricadeDescriptor",
            "ESpaceCoverState::CoverIdle",
            "ESpaceCoverState::CoverPeekOverTop",
            "ESpaceCoverState::CoverReloading",
            "SetDivisionCoverSnapshot(",
        ):
            self.assertIn(tok, self.src_cpp, f"Missing Division cover wiring: {tok}")

        # Clip 10: RigLogic Expressive Facial State Machine close-up (~85 cm portrait)
        for tok in (
            '#include "SpaceFaceAnimInstance.h"',
            "SpaceMetaHuman::EvaluateExpressiveRigLogicCurves",
            "SpaceMetaHuman::UpdateFaceLodAndRigLogic",
            "SpaceMetaHuman::FindFaceComponent",
            "ESpaceFacialMood::RelaxedSmile",
            "ESpaceFacialMood::FocusedCombat",
            "ESpaceFacialMood::PainFlinch",
            "ESpaceFacialMood::Neutral",
            "CTRL_expressions_eyeBlinkL",
            "CTRL_expressions_jawOpen",
        ):
            self.assertIn(tok, self.src_cpp, f"Missing RigLogic facial showcase wiring: {tok}")

        for json_key in (
            "schema",
            "clip_name",
            "pelvis_z_min_cm",
            "pelvis_z_max_cm",
            "left_foot_offset_cm",
            "right_foot_offset_cm",
            "left_hand_grip_err_cm",
            "mm_hit_count",
            "traversal_clip",
            "traversal_apex_z_cm",
            "cover_states_visited",
            "facial_moods_visited",
            "facial_curve_count",
            "clips",
            "all_passed",
        ):
            self.assertIn(f'TEXT("{json_key}")', self.src_cpp, f"Missing telemetry JSON key '{json_key}'")

        # Cross-verify external C++ APIs exist verbatim in headers
        for sym in ("Stand", "BodyMesh", "SyncHeldPropVisual", "GetHeldPropLeftHandTargetWorld", "Pads", "ToWorld"):
            self.assertIn(sym, self.site_h, f"SpaceSite.h missing symbol '{sym}'")
        for sym in (
            "SetExplicitLeftHandIKTarget",
            "SetDivisionCoverSnapshot",
            "SetTraversalSnapshot",
            "ComputeCombatOverlayWeights",
            "GetMotionMatchHitCallCount",
            "GetMotionMatchSearchCallCount",
            "BpLeftFootOffsetCm",
            "BpRightFootOffsetCm",
            "bPlayingReload",
            "ReloadNormalizedTime",
        ):
            self.assertIn(sym, self.anim_h, f"SpaceAnimInstance.h missing symbol '{sym}'")
        for sym in (
            "CanonicalHandGripInHandL",
            "UpdateFaceLodAndRigLogic",
            "EvaluateExpressiveRigLogicCurves",
            "FindFaceComponent",
            "FacialMoodName",
            "ESpaceFacialMood",
            "FSpaceFacialStateInput",
        ):
            self.assertIn(sym, self.mh_h, f"SpaceMetaHuman.h missing symbol '{sym}'")
        for sym in ("USpaceFaceAnimInstance", "PersonalitySeed", "SpeechEnergy"):
            self.assertIn(sym, self.face_h, f"SpaceFaceAnimInstance.h missing symbol '{sym}'")
        for sym in (
            "BarricadeCanonicalHeightCm",
            "FSpaceTraversalController",
            "FSpaceTraversalProber",
            "FSpaceTraversalStartParams",
            "FSpaceTraversalAnimSnapshot",
        ):
            self.assertIn(sym, self.trav_h, f"SpaceTraversalSystem.h missing symbol '{sym}'")
        for sym in (
            "FSpaceCoverQuery",
            "FSpaceDivisionCoverController",
            "FSpaceDivisionCoverInput",
            "MakeDeployableBarricadeDescriptor",
            "CoverPeekOverTop",
            "CoverReloading",
        ):
            self.assertIn(sym, self.cover_h, f"SpaceCoverSystem.h missing symbol '{sym}'")
        for sym in ("Terrain", "AddMicroGradedSite", "UpdateFor", "IsSettled", "NumChunks"):
            self.assertIn(sym, self.planet_h, f"PlanetActor.h missing symbol '{sym}'")

    def test_03_clang20_strictness_syntax_unused_and_shadow(self) -> None:
        self.assertNotIn("FMath::Hypot", self.raw_h)
        self.assertNotIn("FMath::Hypot", self.raw_cpp)

        self.assertGreaterEqual(len(re.findall(r"\bCleanup\s*\(", self.src_cpp)), 2)
        self.assertGreaterEqual(len(re.findall(r"\bRestoreLightingAndExposure\s*\(", self.src_cpp)), 2)
        self.assertIn("DestroyActorBucket(GAnimGym.BarricadeActors);", self.src_cpp)

        for label, clean_text in (("SpaceAnimGymShowcase.h", self.clean_h), ("SpaceAnimGymShowcase.cpp", self.clean_cpp)):
            stack: list[tuple[str, int]] = []
            pairs = {")": "(", "}": "{", "]": "["}
            line_no = 1
            for ch in clean_text:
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
            self.assertEqual(stack, [], f"{label}: unclosed delimiters: {stack[-3:]}")

            pp_depth = 0
            for ln_i, ln in enumerate(clean_text.splitlines(), 1):
                s = ln.strip()
                if re.match(r"^#\s*(?:if|ifdef|ifndef)\b", s):
                    pp_depth += 1
                elif re.match(r"^#\s*endif\b", s):
                    pp_depth -= 1
                    self.assertGreaterEqual(pp_depth, 0, f"{label}: extra #endif at line {ln_i}")
            self.assertEqual(pp_depth, 0, f"{label}: unclosed preprocessor #if block (depth={pp_depth})")

        static_fns = set(re.findall(r"\bstatic\s+[A-Za-z0-9_:*&<> ]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", self.src_cpp))
        unused = [fn for fn in sorted(static_fns) if len(re.findall(rf"\b{re.escape(fn)}\b", self.src_cpp)) < 2]
        self.assertEqual(unused, [], f"Unused static helpers in SpaceAnimGymShowcase.cpp: {unused}")

        decl_re = re.compile(
            r"^\s*(?:const\s+|constexpr\s+|static\s+|mutable\s+)*"
            r"(?:(?:unsigned|signed|long|short)\s+)*"
            r"(?:bool|int8|int16|int32|int64|uint8|uint16|uint32|uint64|float|double|int|size_t|auto|"
            r"F[A-Z][A-Za-z0-9_]*|U[A-Z][A-Za-z0-9_]*|A[A-Z][A-Za-z0-9_]*|E[A-Z][A-Za-z0-9_]*|"
            r"TArray<[^>]+>|TSharedRef<[^>]+>|TSharedPtr<[^>]+>|TWeakObjectPtr<[^>]+>|"
            r"planet::[A-Za-z0-9_]+)"
            r"(?:\s*const)?(?:\s*[*&]+)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|;|\(|:|\{)"
        )
        if_decl_re = re.compile(
            r"\b(?:if|for|while)\s*\(\s*(?:const\s+)?(?:auto|bool|int32|uint32|float|double|"
            r"[FAUE][A-Z][A-Za-z0-9_]*|TWeakObjectPtr<[^>]+>)"
            r"(?:\s*const)?(?:\s*[*&]+)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|:)"
        )
        scopes: list[set[str]] = [set()]
        shadows: list[tuple[int, str]] = []
        skip = {
            "return", "else", "if", "for", "while", "switch", "case",
            "break", "continue", "true", "false", "nullptr", "this", "const",
        }
        for ln_i, ln in enumerate(self.clean_cpp.splitlines(), 1):
            for match in (decl_re.search(ln), if_decl_re.search(ln)):
                if not match:
                    continue
                var = match.group(1)
                if var in skip:
                    continue
                for outer in scopes[:-1]:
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
        self.assertEqual(shadows, [], f"Clang 20 -Wshadow findings: {shadows}")

    def test_04_stitch_anim_gym_discovery_groups_and_html(self) -> None:
        self.assertEqual(stitch_anim_gym.CANONICAL_CLIP_ORDER, EXPECTED_CLIPS)
        self.assertEqual(
            tuple(grp["title"] for grp in stitch_anim_gym.CLIP_GROUPS),
            EXPECTED_HTML_GROUPS,
        )
        grouped_clips = [c for grp in stitch_anim_gym.CLIP_GROUPS for c in grp["clips"]]
        self.assertEqual(len(grouped_clips), 10)
        self.assertEqual(set(grouped_clips), set(EXPECTED_CLIPS))

        # Verify 36-frame even filmstrip sampling spans f00 through f35 cleanly
        fake_36 = [(i, Path(f"f{i:02d}.png")) for i in range(36)]
        sampled_12 = stitch_anim_gym._select_filmstrip_frames(fake_36, 12)
        self.assertEqual(len(sampled_12), 12)
        self.assertEqual(sampled_12[0][0], 0)
        self.assertEqual(sampled_12[-1][0], 35)

        with tempfile.TemporaryDirectory(prefix="anim_gym_unit_") as tmp:
            tmp_dir = Path(tmp)
            for clip in ("walk_catwalk_profile", "gasp_barricade_vault", "division_cover_peek_reload", "facial_mood_closeup"):
                for idx in range(36):
                    (tmp_dir / f"anim_gym_{clip}_f{idx:02d}.png").write_bytes(b"fake")
            (tmp_dir / "unrelated_shot.png").write_bytes(b"ignore")

            discovered = stitch_anim_gym.discover_clip_frames(tmp_dir)
            self.assertEqual(
                list(discovered.keys()),
                ["walk_catwalk_profile", "gasp_barricade_vault", "division_cover_peek_reload", "facial_mood_closeup"],
            )
            self.assertEqual([i for i, _ in discovered["gasp_barricade_vault"]], list(range(36)))

            telem_file = tmp_dir / "anim_gym_telemetry.json"
            telem_file.write_text(
                json.dumps(
                    {
                        "schema": "spacegame_anim_gym_telemetry_v1",
                        "clips": [
                            {
                                "clip_name": "walk_catwalk_profile",
                                "label": "Catwalk Sphere-Sweep Proof",
                                "pelvis_z_min_cm": 92.4,
                                "pelvis_z_max_cm": 95.8,
                                "left_foot_offset_cm": -0.4,
                                "right_foot_offset_cm": 0.2,
                                "left_hand_grip_err_cm": 0.0,
                                "mm_hit_count": 36,
                                "passed": True,
                            },
                            {
                                "clip_name": "gasp_barricade_vault",
                                "label": "GASP Barricade Vault",
                                "pelvis_z_min_cm": 91.0,
                                "pelvis_z_max_cm": 182.5,
                                "traversal_clip": "/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Vault_1_0_walk_F_Rfoot",
                                "traversal_apex_z_cm": 182.5,
                                "traversal_completed": True,
                                "passed": True,
                            },
                            {
                                "clip_name": "division_cover_peek_reload",
                                "label": "Division Cover Peek & Reload",
                                "pelvis_z_min_cm": 65.0,
                                "pelvis_z_max_cm": 94.0,
                                "cover_states_visited": ["CoverIdle", "CoverPeekOverTop", "CoverReloading"],
                                "passed": True,
                            },
                            {
                                "clip_name": "facial_mood_closeup",
                                "label": "RigLogic Expressive Facial Close-Up",
                                "pelvis_z_min_cm": 93.0,
                                "pelvis_z_max_cm": 93.5,
                                "facial_moods_visited": ["RelaxedSmile", "FocusedCombat", "PainFlinch", "Neutral"],
                                "facial_curve_count": 40,
                                "facial_max_blink_alpha": 0.98,
                                "facial_max_jaw_open_alpha": 0.62,
                                "passed": True,
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            tmap = stitch_anim_gym.load_telemetry_map(telem_file)
            self.assertIn("gasp_barricade_vault", tmap)
            self.assertIn("division_cover_peek_reload", tmap)
            self.assertIn("facial_mood_closeup", tmap)

            title, metrics = stitch_anim_gym.format_telemetry_header(
                "walk_catwalk_profile", tmap["walk_catwalk_profile"], 36, 18.0
            )
            self.assertIn("[PASS]", title)
            self.assertIn("pelvis_z=[92.4, 95.8] cm", metrics)
            self.assertIn("mm_hits=36", metrics)

            _, vault_metrics = stitch_anim_gym.format_telemetry_header(
                "gasp_barricade_vault", tmap["gasp_barricade_vault"], 36, 18.0
            )
            self.assertIn("MH_M_Neutral_Traversal_Vault_1_0_walk_F_Rfoot", vault_metrics)

            _, cover_metrics = stitch_anim_gym.format_telemetry_header(
                "division_cover_peek_reload", tmap["division_cover_peek_reload"], 36, 18.0
            )
            self.assertIn("CoverIdle->CoverPeekOverTop->CoverReloading", cover_metrics)

            _, facial_metrics = stitch_anim_gym.format_telemetry_header(
                "facial_mood_closeup", tmap["facial_mood_closeup"], 36, 18.0
            )
            self.assertIn("riglogic=40c (4 moods)", facial_metrics)

            badge = stitch_anim_gym.format_frame_badge(6, 12.0, {"pelvis_z_cm": 94.2})
            self.assertIn("f06  0.50s", badge)
            self.assertIn("pelvis 94.2cm", badge)

            mood_badge = stitch_anim_gym.format_frame_badge(
                6, 18.0, {"facial_mood": "RelaxedSmile", "facial_blink_alpha": 0.95, "facial_jaw_open_alpha": 0.42}
            )
            self.assertIn("RelaxedSmile", mood_badge)

            cover_badge = stitch_anim_gym.format_frame_badge(14, 18.0, {"cover_state": "CoverPeekOverTop"})
            self.assertIn("CoverPeekOverTop", cover_badge)

            # Verify grouped HTML gallery generation for all 10 clips
            html_out = stitch_anim_gym.build_index_html(
                output_dir=tmp_dir / "gallery",
                stitched_results=[
                    {
                        "clip_name": clip,
                        "frames": 36,
                        "webp": f"anim_gym_{clip}.webp",
                        "gif": f"anim_gym_{clip}.gif",
                        "filmstrip_jpg": f"anim_gym_{clip}_filmstrip.jpg",
                        "mp4": None,
                    }
                    for clip in EXPECTED_CLIPS
                ],
                telemetry_map=tmap,
                fps=18.0,
            )
            self.assertTrue(html_out.exists())
            html_text = html_out.read_text(encoding="utf-8")
            for grp_title in EXPECTED_HTML_GROUPS:
                self.assertIn(html.escape(grp_title), html_text, f"index.html missing section '{grp_title}'")
            for clip in EXPECTED_CLIPS:
                self.assertIn(f'data-clip="{clip}"', html_text, f"index.html missing card for '{clip}'")
                self.assertIn(f"anim_gym_{clip}.webp", html_text)
            self.assertIn("RigLogic 40 DNA curves", html_text)
            self.assertIn("CoverIdle -&gt; CoverPeekOverTop -&gt; CoverReloading", html_text)
            self.assertIn("MH_M_Neutral_Traversal_Vault_1_0_walk_F_Rfoot", html_text)

    def test_05_stitch_anim_gym_end_to_end_pillow(self) -> None:
        """End-to-end 36-frame @ 18 FPS WebP + GIF + 4x3 JPG filmstrip + grouped index.html verification."""
        brew_py = Path("/opt/homebrew/bin/python3")
        pil_py: str | None = None
        if stitch_anim_gym.HAS_PIL:
            pil_py = sys.executable
        elif brew_py.exists():
            chk = subprocess.run(
                [str(brew_py), "-c", "import PIL"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if chk.returncode == 0:
                pil_py = str(brew_py)

        if not pil_py:
            self.skipTest("Pillow (PIL) unavailable in test environment")

        with tempfile.TemporaryDirectory(prefix="anim_gym_e2e_") as tmp:
            tmp_dir = Path(tmp)
            in_dir = tmp_dir / "frames"
            out_dir = tmp_dir / "out"
            in_dir.mkdir(parents=True, exist_ok=True)
            telem_path = tmp_dir / "anim_gym_telemetry.json"
            telem_path.write_text(
                json.dumps(
                    {
                        "schema": "spacegame_anim_gym_telemetry_v1",
                        "clips": [
                            {
                                "clip_name": "gasp_barricade_vault",
                                "label": "GASP Barricade Vault over 1.05 m Barricade",
                                "pelvis_z_min_cm": 92.0,
                                "pelvis_z_max_cm": 180.0,
                                "left_foot_offset_cm": -0.3,
                                "right_foot_offset_cm": 0.4,
                                "left_hand_grip_err_cm": 0.0,
                                "mm_hit_count": 12,
                                "traversal_clip": "/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Vault_1_0_walk_F_Rfoot",
                                "traversal_apex_z_cm": 180.0,
                                "traversal_completed": True,
                                "passed": True,
                                "frames": [
                                    {"frame": i, "pelvis_z_cm": 92.0 + (i % 6) * 14.0}
                                    for i in range(36)
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            gen_script = (
                "from pathlib import Path\n"
                "from PIL import Image\n"
                f"d = Path({str(in_dir)!r})\n"
                "for i in range(36):\n"
                "    Image.new('RGB', (320, 180), (40 + i * 5, 90, 160)).save("
                "d / f'anim_gym_gasp_barricade_vault_f{i:02d}.png')\n"
            )
            gen_proc = subprocess.run([pil_py, "-c", gen_script], capture_output=True, text=True, check=False)
            self.assertEqual(gen_proc.returncode, 0, gen_proc.stderr)

            summary_path = out_dir / "summary.json"
            stitch_proc = subprocess.run(
                [
                    pil_py,
                    str(STITCH_PY),
                    "--input-dir",
                    str(in_dir),
                    "--output-dir",
                    str(out_dir),
                    "--telemetry",
                    str(telem_path),
                    "--fps",
                    "18",
                    "--tile-width",
                    "240",
                    "--gif-width",
                    "240",
                    "--no-mp4",
                    "--summary-json",
                    str(summary_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(stitch_proc.returncode, 0, stitch_proc.stderr)

            gif_path = out_dir / "anim_gym_gasp_barricade_vault.gif"
            webp_path = out_dir / "anim_gym_gasp_barricade_vault.webp"
            jpg_path = out_dir / "anim_gym_gasp_barricade_vault_filmstrip.jpg"
            html_path = out_dir / "index.html"
            self.assertTrue(gif_path.exists() and gif_path.stat().st_size > 100)
            self.assertTrue(webp_path.exists() and webp_path.stat().st_size > 100)
            self.assertTrue(jpg_path.exists() and jpg_path.stat().st_size > 100)
            self.assertTrue(html_path.exists() and html_path.stat().st_size > 500)
            self.assertTrue(gif_path.read_bytes().startswith(b"GIF8"))
            self.assertTrue(jpg_path.read_bytes().startswith(b"\xff\xd8\xff"))

            html_content = html_path.read_text(encoding="utf-8")
            for grp_title in EXPECTED_HTML_GROUPS:
                self.assertIn(html.escape(grp_title), html_content)
            self.assertIn("anim_gym_gasp_barricade_vault.webp", html_content)

            verify_script = (
                "from PIL import Image; "
                f"g = Image.open({str(gif_path)!r}); "
                "assert getattr(g, 'n_frames', 1) == 36, f'expected 36 gif frames, got {getattr(g, \"n_frames\", 1)}'; "
                f"w = Image.open({str(webp_path)!r}); "
                "assert getattr(w, 'n_frames', 1) == 36, f'expected 36 webp frames, got {getattr(w, \"n_frames\", 1)}'; "
                f"s = Image.open({str(jpg_path)!r}); "
                "assert s.width > s.height and s.width == 4 * 240 + 5 * 10, f'unexpected sheet size {s.size}'"
            )
            v_proc = subprocess.run([pil_py, "-c", verify_script], capture_output=True, text=True, check=False)
            self.assertEqual(v_proc.returncode, 0, v_proc.stderr)


EXPECTED_KIMODO_CLIPS: tuple[str, ...] = (
    "kimodo_rifle_patrol_lowready",
    "kimodo_division_cover_peek",
    "kimodo_diner_seated_drink",
    "kimodo_workbench_wrench_repair",
    "kimodo_bunk_lie_sleep",
)


class TestKimodoPocAnimGymShowcase(unittest.TestCase):
    """Regression gates for the 5-clip NVIDIA Kimodo PoC MetaHuman Showcase mode."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_h = GYM_H.read_text(encoding="utf-8")
        cls.raw_cpp = GYM_CPP.read_text(encoding="utf-8")
        cls.src_h = strip_cpp_comments(cls.raw_h)
        cls.src_cpp = strip_cpp_comments(cls.raw_cpp)
        cls.cloud_ue_py = REPO_ROOT / "Tools" / "cloud_ue.py"

    def test_01_cpp_kimodo_poc_mode_sequences_props_and_commands(self) -> None:
        self.assertIn("bool IsKimodoModeRequested();", self.src_h)
        self.assertIn("void RunKimodoAnimGymShowcase(UWorld* World);", self.src_h)
        self.assertIn("KimodoClipTotal = 5;", self.src_cpp)
        self.assertIn("ExpectedKimodoTotalFrames = KimodoClipTotal * FramesPerClip;", self.src_cpp)
        self.assertIn('TEXT("Space.AnimGymCapture")', self.src_cpp)
        self.assertIn('TEXT("Space.KimodoAnimGymCapture")', self.src_cpp)
        self.assertIn('TEXT("SPACEGAME_ANIM_GYM_MODE")', self.src_cpp)
        self.assertIn('TEXT("-AnimGymMode=")', self.src_cpp)
        self.assertIn("EAnimationMode::AnimationSingleNode", self.src_cpp)
        self.assertIn("ResolveKimodoAnimSequence", self.src_cpp)
        self.assertIn("BuildKimodoPropStage", self.src_cpp)
        self.assertIn("DestroyActorBucket(GAnimGym.KimodoPropActors);", self.src_cpp)
        self.assertIn('TEXT("kimodo_anim_gym_telemetry.json")', self.src_cpp)
        self.assertIn('TEXT("[kimodo_gym] done")', self.src_cpp)

        # All 5 clips + both canonical Retargeted/KimodoPoC and fallback Animation/Kimodo asset paths
        for cid in EXPECTED_KIMODO_CLIPS:
            self.assertIn(f'TEXT("{cid}")', self.src_cpp, f"Missing Kimodo clip '{cid}'")
            self.assertIn(
                f"/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_{cid}.MH_{cid}",
                self.src_cpp,
                f"Missing primary retargeted sequence path for '{cid}'",
            )
            self.assertIn(
                f"/Game/Animation/Kimodo/MH_{cid}.MH_{cid}",
                self.src_cpp,
                f"Missing fallback sequence path for '{cid}'",
            )

        # Calibrated ergonomic reference props + held props
        for tok in (
            "LowCoverBarricade",
            "DinerBoothAndTable",
            "Workbench",
            "CrewBunk",
            "FVector(52.0, 128.0, 48.0)",
            "FVector(76.0, 136.0, 76.0)",
            "FVector(80.0, 185.0, 95.0)",
            "FVector(95.0, 205.0, 52.0)",
            'TEXT("weapon_rifle")',
            'TEXT("prop_tin_mug")',
            'TEXT("prop_wrench_tool")',
        ):
            self.assertIn(tok, self.src_cpp, f"Missing Kimodo ergonomic staging token: {tok}")

    def test_02_stitch_anim_gym_kimodo_mode_discovery_badges_and_html(self) -> None:
        self.assertEqual(stitch_anim_gym.KIMODO_CLIP_ORDER, EXPECTED_KIMODO_CLIPS)

        with tempfile.TemporaryDirectory(prefix="kimodo_gym_unit_") as tmp:
            tmp_dir = Path(tmp)
            # Mix core and kimodo frames to verify --mode kimodo filters strictly to the 5 Kimodo clips
            for idx in range(36):
                (tmp_dir / f"anim_gym_walk_unarmed_profile_f{idx:02d}.png").write_bytes(b"core")
            for clip in EXPECTED_KIMODO_CLIPS:
                for idx in range(36):
                    (tmp_dir / f"anim_gym_{clip}_f{idx:02d}.png").write_bytes(b"kimodo")

            discovered = stitch_anim_gym.discover_clip_frames(tmp_dir, mode="kimodo")
            self.assertEqual(list(discovered.keys()), list(EXPECTED_KIMODO_CLIPS))
            self.assertEqual(len(discovered["kimodo_bunk_lie_sleep"]), 36)

            loaded_badges = stitch_anim_gym.build_clip_badges(
                "kimodo_rifle_patrol_lowready",
                {
                    "passed": True,
                    "kimodo_sequence_loaded": True,
                    "kimodo_sequence_path": "/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_kimodo_rifle_patrol_lowready.MH_kimodo_rifle_patrol_lowready",
                },
                36,
                18.0,
            )
            badge_texts = [t for t, _ in loaded_badges]
            self.assertIn("Kimodo SOMA-77", badge_texts)
            self.assertIn("MH_kimodo_rifle_patrol_lowready", badge_texts)

            fallback_badges = stitch_anim_gym.build_clip_badges(
                "kimodo_bunk_lie_sleep",
                {
                    "passed": True,
                    "kimodo_sequence_loaded": False,
                    "kimodo_fallback_used": True,
                },
                36,
                18.0,
            )
            self.assertIn("Fallback Pose (Pending Import)", [t for t, _ in fallback_badges])

            stitched_fake = [
                {
                    "clip_name": cid,
                    "frames": 36,
                    "webp": f"anim_gym_{cid}.webp",
                    "gif": f"anim_gym_{cid}.gif",
                    "filmstrip_jpg": f"anim_gym_{cid}_filmstrip.jpg",
                    "mp4": None,
                }
                for cid in EXPECTED_KIMODO_CLIPS
            ]
            tmap = {
                cid: {
                    "clip_name": cid,
                    "passed": True,
                    "kimodo_sequence_loaded": True,
                    "kimodo_sequence_path": f"/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_{cid}",
                }
                for cid in EXPECTED_KIMODO_CLIPS
            }
            kimodo_html = stitch_anim_gym.build_index_html(
                output_dir=tmp_dir / "gallery",
                stitched_results=stitched_fake,
                telemetry_map=tmap,
                fps=18.0,
                mode="kimodo",
            )
            self.assertEqual(kimodo_html.name, "kimodo_index.html")
            ktext = kimodo_html.read_text(encoding="utf-8")
            self.assertIn("NVIDIA Kimodo PoC", ktext)
            for cid in EXPECTED_KIMODO_CLIPS:
                self.assertIn(f'data-clip="{cid}"', ktext)
                self.assertIn(f"anim_gym_{cid}.webp", ktext)

            # Unified index.html also embeds the Kimodo PoC section when Kimodo clips are present
            main_html = stitch_anim_gym.build_index_html(
                output_dir=tmp_dir / "gallery",
                stitched_results=stitched_fake,
                telemetry_map=tmap,
                fps=18.0,
                mode="all",
            )
            self.assertEqual(main_html.name, "index.html")
            mtext = main_html.read_text(encoding="utf-8")
            self.assertIn("NVIDIA Kimodo PoC", mtext)
            for grp_title in EXPECTED_HTML_GROUPS:
                self.assertIn(html.escape(grp_title), mtext)

    def test_03_stitch_anim_gym_kimodo_mode_end_to_end_pillow(self) -> None:
        brew_py = Path("/opt/homebrew/bin/python3")
        pil_py: str | None = None
        if stitch_anim_gym.HAS_PIL:
            pil_py = sys.executable
        elif brew_py.exists():
            chk = subprocess.run(
                [str(brew_py), "-c", "import PIL"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if chk.returncode == 0:
                pil_py = str(brew_py)

        if not pil_py:
            self.skipTest("Pillow (PIL) unavailable in test environment")

        with tempfile.TemporaryDirectory(prefix="kimodo_gym_e2e_") as tmp:
            tmp_dir = Path(tmp)
            in_dir = tmp_dir / "frames"
            out_dir = tmp_dir / "out"
            in_dir.mkdir(parents=True, exist_ok=True)
            telem_path = tmp_dir / "kimodo_anim_gym_telemetry.json"
            telem_path.write_text(
                json.dumps(
                    {
                        "schema": "spacegame_anim_gym_telemetry_v1",
                        "mode": "kimodo_poc",
                        "clips": [
                            {
                                "clip_name": "kimodo_division_cover_peek",
                                "label": "NVIDIA Kimodo — Division 1.05 m Low-Cover Peek & Duck",
                                "pelvis_z_min_cm": 62.0,
                                "pelvis_z_max_cm": 96.0,
                                "kimodo_sequence_path": "/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_kimodo_division_cover_peek",
                                "kimodo_sequence_loaded": True,
                                "kimodo_fallback_used": False,
                                "passed": True,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            gen_script = (
                "from pathlib import Path\n"
                "from PIL import Image\n"
                f"d = Path({str(in_dir)!r})\n"
                "for i in range(36):\n"
                "    Image.new('RGB', (320, 180), (30 + i * 5, 110, 180)).save("
                "d / f'anim_gym_kimodo_division_cover_peek_f{i:02d}.png')\n"
            )
            gen_proc = subprocess.run([pil_py, "-c", gen_script], capture_output=True, text=True, check=False)
            self.assertEqual(gen_proc.returncode, 0, gen_proc.stderr)

            summary_path = out_dir / "kimodo_summary.json"
            proc = subprocess.run(
                [
                    pil_py,
                    str(STITCH_PY),
                    "--mode",
                    "kimodo",
                    "--input-dir",
                    str(in_dir),
                    "--output-dir",
                    str(out_dir),
                    "--telemetry",
                    str(telem_path),
                    "--fps",
                    "18",
                    "--tile-width",
                    "240",
                    "--gif-width",
                    "240",
                    "--no-mp4",
                    "--summary-json",
                    str(summary_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            self.assertEqual(summary["mode"], "kimodo")
            self.assertEqual(summary["clips_stitched"], 1)
            self.assertTrue((out_dir / "kimodo_index.html").is_file())
            self.assertTrue((out_dir / "index.html").is_file())
            self.assertTrue((out_dir / "anim_gym_kimodo_division_cover_peek.webp").is_file())
            self.assertIn("Kimodo SOMA-77", (out_dir / "kimodo_index.html").read_text(encoding="utf-8"))
            self.assertIn("NVIDIA Kimodo PoC", (out_dir / "index.html").read_text(encoding="utf-8"))

    def test_04_cloud_ue_kimodo_gym_command_and_flags(self) -> None:
        import py_compile

        py_compile.compile(str(self.cloud_ue_py), doraise=True)
        import cloud_ue  # noqa: E402

        flags = cloud_ue.build_anim_gym_flags(
            mode="kimodo",
            clips="kimodo_rifle_patrol_lowready,kimodo_bunk_lie_sleep",
            frames=36,
            fps=18.0,
        )
        self.assertIn("-PlanetV6FleetShowcase", flags)
        self.assertIn("-PlanetAnimGymShowcase", flags)
        self.assertIn("-AnimGymMode=kimodo", flags)
        self.assertIn("-AnimGymFrames=36", flags)
        self.assertIn("-AnimGymFps=18.0", flags)
        self.assertTrue(any(f.startswith("-AnimGymClips=") and "kimodo_bunk_lie_sleep" in f for f in flags))

        core_flags = cloud_ue.build_anim_gym_flags(mode="core")
        self.assertNotIn("-AnimGymMode=kimodo", core_flags)

        # Verify CLI parser accepts `kimodo_gym --help` and `anim_gym --help` cleanly (zero AWS calls)
        for subcmd in ("kimodo_gym", "anim_gym"):
            proc = subprocess.run(
                [sys.executable, str(self.cloud_ue_py), subcmd, "--help"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"cloud_ue.py {subcmd} --help failed:\n{proc.stderr}")
            self.assertIn("--frames", proc.stdout)
            self.assertIn("--fps", proc.stdout)


if __name__ == "__main__":
    unittest.main()
