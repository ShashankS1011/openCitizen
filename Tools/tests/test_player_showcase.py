#!/usr/bin/env python3
"""Playable MetaHuman 1st-Person & 3rd-Person AAA Visual Verification Showcase Regression Gate Suite.

`Tools/tests/test_player_showcase.py`

Fast offline Python verification (< 0.5s, zero UE / AWS / Pillow dependencies) validating
`Source/SpaceGame/Public/SpacePlayerShowcase.h` and `Source/SpaceGame/Private/SpacePlayerShowcase.cpp`
(`-PlanetPlayerShowcase`):
  1. Seam C Header & Source API Contract:
       - `struct FSpaceKitShowcaseContext` (exact 16-field layout compatible with SpaceKitTest.cpp)
       - `namespace SpacePlayerShowcase` exporting `IsRequested()`, `ShotDirectory()`,
         `ExpectedShotCount()` (4), `Reset()`, and `Tick(FSpaceKitShowcaseContext&, float)`.
  2. 4-Shot Live Verification Manifest, Report JSON & Exact Sentinel:
       - `player_live_1.png` .. `player_live_4.png`
       - `player_live_report.json` (primary shot directory + `Saved/Reports/` mirror)
       - Exact sentinel `UE_LOG(LogTemp, Display, TEXT("[player_live] done"));`
       - Golden afternoon exposure `EV 11.4` and `NearClipPlane` verification.
  3. Real Playable MetaHuman Character & Wyvern V7 Cockpit Contract:
       - Zero `/Engine/BasicShapes/` and zero `WorldGridMaterial` fallbacks
       - Verifies `-18.0` deg pitch in Shot 1, 1P Rifle ADS in Shot 2, 3P OTS Rifle ADS in Shot 3,
         and parked `wyvern_v7` + `BuildCockpitMfds()` + `SetFocused(true)` + `SeatPilot()` in Shot 4
         (with ZERO duplicate `TickCockpitMfds()` calls so `ASpaceShip::Tick()` renders both MFDs cleanly)
       - Cross-verifies called member methods exist verbatim in `SpaceCharacter.h`, `SpaceShip.h`,
         `SpaceSite.h`, and `PlanetActor.h`.
  4. Linux Clang 20 Strictness, Hygiene & Cleanup:
       - Zero `FMath::Hypot`
       - Balanced delimiters and preprocessor `#if/#endif` directives in both `.h` and `.cpp`
       - Zero unused `static` helpers
       - Scope-aware Clang 20 `-Wshadow` audit
       - Clean `Cleanup()` and `RestoreLightingAndExposure()` teardown.

Usage:
    python3 Tools/tests/test_player_showcase.py -v
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SHOWCASE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpacePlayerShowcase.h"
SHOWCASE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpacePlayerShowcase.cpp"
CHARACTER_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceCharacter.h"
SHIP_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceShip.h"
SITE_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceSite.h"
PLANET_H = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "PlanetActor.h"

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
    """Find a C++ struct/namespace definition header and return its balanced braced body."""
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


class TestPlayerShowcase(unittest.TestCase):
    """Offline regression gates for the Playable MetaHuman 1P/3P Showcase (-PlanetPlayerShowcase)."""

    @classmethod
    def setUpClass(cls) -> None:
        if not SHOWCASE_H.exists():
            raise AssertionError(f"Missing showcase header: {SHOWCASE_H}")
        if not SHOWCASE_CPP.exists():
            raise AssertionError(f"Missing showcase source: {SHOWCASE_CPP}")
        cls.raw_h = SHOWCASE_H.read_text(encoding="utf-8")
        cls.raw_cpp = SHOWCASE_CPP.read_text(encoding="utf-8")
        cls.src_h = strip_cpp_comments(cls.raw_h)
        cls.src_cpp = strip_cpp_comments(cls.raw_cpp)
        cls.clean_h = strip_cpp_comments_and_strings(cls.raw_h)
        cls.clean_cpp = strip_cpp_comments_and_strings(cls.raw_cpp)

        cls.char_h = strip_cpp_comments(CHARACTER_H.read_text(encoding="utf-8"))
        cls.ship_h = strip_cpp_comments(SHIP_H.read_text(encoding="utf-8"))
        cls.site_h = strip_cpp_comments(SITE_H.read_text(encoding="utf-8"))
        cls.planet_h = strip_cpp_comments(PLANET_H.read_text(encoding="utf-8"))

    # ------------------------------------------------------------------
    # 1. Seam C Header & Source API Contract
    # ------------------------------------------------------------------
    def test_01_seam_c_header_and_source_api(self) -> None:
        self.assertIn("#pragma once", self.src_h)
        self.assertIn("struct FSpaceKitShowcaseContext", self.src_h)
        self.assertIn("namespace SpacePlayerShowcase", self.src_h)
        self.assertIn("namespace SpacePlayerShowcase", self.src_cpp)

        ctx_body = extract_named_block(self.src_h, r"struct\s+FSpaceKitShowcaseContext\s*\{")
        for field_name in EXPECTED_CONTEXT_FIELDS:
            self.assertRegex(
                ctx_body,
                rf"\b{re.escape(field_name)}\b",
                f"FSpaceKitShowcaseContext missing expected field '{field_name}'",
            )

        for decl in (
            "bool IsRequested();",
            "FString ShotDirectory();",
            "int32 ExpectedShotCount();",
            "void Reset();",
            "void Tick(FSpaceKitShowcaseContext& Ctx, float DeltaSeconds);",
        ):
            self.assertIn(decl, self.src_h, f"SpacePlayerShowcase.h missing declaration: {decl}")

        for impl in (
            "bool IsRequested()",
            "FString ShotDirectory()",
            "int32 ExpectedShotCount()",
            "void Reset()",
            "void Tick(FSpaceKitShowcaseContext& Ctx, const float DeltaSeconds)",
        ):
            self.assertIn(impl, self.src_cpp, f"SpacePlayerShowcase.cpp missing implementation: {impl}")

        self.assertIn('TEXT("PlanetPlayerShowcase")', self.src_cpp)
        self.assertIn("PlayerShotTotal = 4;", self.src_cpp)

    # ------------------------------------------------------------------
    # 2. 4-Shot Manifest, JSON Report & Exact Sentinel
    # ------------------------------------------------------------------
    def test_02_four_shot_manifest_report_and_sentinel(self) -> None:
        for idx in range(1, 5):
            self.assertIn(
                f'TEXT("player_live_{idx}.png")',
                self.src_cpp,
                f"Missing required shot filename player_live_{idx}.png",
            )

        self.assertIn('TEXT("player_live_report.json")', self.src_cpp)
        self.assertIn('TEXT("Reports")', self.src_cpp)
        self.assertIn('UE_LOG(LogTemp, Display, TEXT("[player_live] done"));', self.src_cpp)
        self.assertIn("TargetGoldenAfternoonEV = 11.4f;", self.src_cpp)
        self.assertIn("NearClipPlane", self.src_cpp)

        for json_key in (
            "schema",
            "site_id",
            "near_clip_plane_cm",
            "near_clip_ok",
            "exposure_ev",
            "shots_captured",
            "shots_expected",
            "wyvern_mfd_count",
            "first_person_verified",
            "first_person_ads_verified",
            "third_person_ads_verified",
            "pilot_seated_verified",
            "all_passed",
            "shots",
        ):
            self.assertIn(f'TEXT("{json_key}")', self.src_cpp, f"Missing JSON report key '{json_key}'")

    # ------------------------------------------------------------------
    # 3. Playable MetaHuman 1P/3P & Wyvern V7 Cockpit Contract
    # ------------------------------------------------------------------
    def test_03_playable_metahuman_and_wyvern_cockpit_contract(self) -> None:
        # Zero fallback geometry or grid materials
        self.assertNotIn("/Engine/BasicShapes/", self.src_cpp)
        self.assertNotIn("WorldGridMaterial", self.src_cpp)

        # Port Meridian starport apron staging
        self.assertIn('TEXT("meridian_v2")', self.src_cpp)
        self.assertIn('TEXT("PORT MERIDIAN")', self.src_cpp)

        # Shot 1 (-18 deg 1P low-ready), Shot 2 (1P ADS), Shot 3 (3P OTS ADS), Shot 4 (Wyvern V7 Cockpit)
        for token in (
            "EPlayerShotMode::FirstPersonLowReady",
            "EPlayerShotMode::FirstPersonRifleAds",
            "EPlayerShotMode::ThirdPersonOtsRifleAds",
            "EPlayerShotMode::FirstPersonWyvernCockpit",
            "-18.0,",
            "ESpaceItem::Rifle",
            'TEXT("wyvern_v7")',
            "BuildCockpitMfds()",
            "SetPowered(true)",
            "SetFocused(true)",
            "SeatPilot(",
            "UnseatPilot()",
        ):
            self.assertIn(token, self.src_cpp, f"Missing expected shot staging token '{token}'")

        # Must NOT double-tick cockpit MFDs — let ASpaceShip::Tick() render both MFDs cleanly!
        self.assertNotIn(
            "TickCockpitMfds(",
            self.src_cpp,
            "SpacePlayerShowcase.cpp must NOT manually call TickCockpitMfds(); let ASpaceShip::Tick() drive MFDs cleanly!",
        )

        # Cross-verify called APIs exist verbatim in engine headers
        for sym in (
            "EnsureBodyBuilt",
            "PlaceOnFloor",
            "FaceAlong",
            "SetShip",
            "SetFirstPerson",
            "bThirdPerson",
            "OrbitRad",
            "Held",
            "IsAiming",
            "IsEquipping",
            "IsSeatedInShip",
            "LookPitchRad",
            "EyePositionM",
            "ViewBlendAlpha",
            "CurrentCameraBoomCm",
        ):
            self.assertIn(sym, self.char_h, f"ASpaceCharacter header missing symbol '{sym}'")

        for sym in (
            "SetClass",
            "AddPad",
            "ParkOnPad",
            "SnapParts",
            "SetPowerPlantOnline",
            "SetEnginesOnline",
            "SetShieldsOnline",
            "SetWeaponsOnline",
            "SetPowerTriangle",
            "BoostShieldFace",
            "SetLightChannel",
            "RebuildShipSmartObjects",
            "RefreshShipSmartObjectTransforms",
            "BuildCockpitMfds",
            "CockpitMfdCount",
            "CockpitMfd",
            "SeatPilot",
            "UnseatPilot",
            "HasPilot",
            "IsSeatTransitioning",
            "EyePositionM",
        ):
            self.assertIn(sym, self.ship_h, f"ASpaceShip header missing symbol '{sym}'")

        for sym in (
            "Exists",
            "Build",
            "BuildMicroGradePatchesFromReport",
            "RegisterPlanetClearings",
            "SetSiteTimeOfDayHours",
            "Pads",
            "ToWorld",
        ):
            self.assertIn(sym, self.site_h, f"ASpaceSite header missing symbol '{sym}'")

        for sym in (
            "Terrain",
            "AddMicroGradedSite",
            "UpdateFor",
            "IsSettled",
            "NumChunks",
        ):
            self.assertIn(sym, self.planet_h, f"APlanetActor header missing symbol '{sym}'")

    # ------------------------------------------------------------------
    # 4. Linux Clang 20 Strictness: Zero FMath::Hypot, Syntax, Unused & -Wshadow
    # ------------------------------------------------------------------
    def test_04_clang20_strictness_syntax_and_cleanup(self) -> None:
        # Strictly zero FMath::Hypot in either file
        self.assertNotIn("FMath::Hypot", self.raw_h)
        self.assertNotIn("FMath::Hypot", self.raw_cpp)

        # Verify Cleanup and exposure restoration are defined and invoked
        self.assertGreaterEqual(len(re.findall(r"\bCleanup\s*\(", self.src_cpp)), 2)
        self.assertGreaterEqual(len(re.findall(r"\bRestoreLightingAndExposure\s*\(", self.src_cpp)), 2)

        # Balanced delimiters and preprocessor directives in both .h and .cpp
        for label, clean_text in (("SpacePlayerShowcase.h", self.clean_h), ("SpacePlayerShowcase.cpp", self.clean_cpp)):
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

        # Zero unused static helper functions in SpacePlayerShowcase.cpp
        static_fns = set(re.findall(r"\bstatic\s+[A-Za-z0-9_:*&<> ]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", self.src_cpp))
        unused = [fn for fn in sorted(static_fns) if len(re.findall(rf"\b{re.escape(fn)}\b", self.src_cpp)) < 2]
        self.assertEqual(unused, [], f"Unused static helpers in SpacePlayerShowcase.cpp: {unused}")

        # Scope-aware Clang 20 -Wshadow audit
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


if __name__ == "__main__":
    unittest.main()
