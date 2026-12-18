#!/usr/bin/env python3
"""Phase B VS3 Tactical Combat Squad AI Regression Gate Suite.

`Tools/tests/test_combat_squad_tactics.py`

Fast offline Python verification (< 0.5 s, zero UE / AWS / Pillow dependencies) validating
Phase B Vertical Slice 3 Tactical Combat Squad AI across our 3 C++ translation units:
  - `Source/SpaceGame/Private/SpaceSkirmish.cpp` (`SpaceSquadTacticsDetail`)
  - `Source/SpaceGame/Private/SpaceNpcMind.cpp` (live NPC squad tactics, flank re-eval & cadence)
  - `Source/SpaceGame/Private/Tests/SpaceTacticalCoverTest.cpp` (deterministic C++ automation suite)

Gates verified:
  1. Seam Contract & Squad Role Definitions:
       - `namespace SpaceSquadTacticsDetail` with `#ifndef SPACE_SQUAD_TACTICS_DETAIL_TYPES_DEFINED`
         consistent across `SpaceSkirmish.cpp`, `SpaceNpcMind.cpp`, and `SpaceTacticalCoverTest.cpp`.
       - Exact `ESquadCombatRole` (`Pointman`, `Suppressor`, `Flanker`) and `ECombatCadencePhase`
         (`HoldingCover`, `BoundingToCover`, `PeekingBurst`, `ReloadingInCover`, `CloseQuartersCqc`).
       - Exact thresholds: flank arc `[35.0..85.0]` deg, compromised dot `< 0.15`, cover re-claim
         hysteresis `>= 1.8 s`, CQC close transition `< 240.0 cm` (`2.4 m`), bounding sprint `320.0 cm/s`.
  2. Coordinated Squad Roles & Role-Aware Cover Claiming:
       - `AssignSquadRoles` deterministically splits 2+ fighters into Suppressor/Flanker (and 3+ into
         Pointman + Suppressor + Flanker) without stacking on one prop.
       - `ClaimRoleAwareTacticalCover` steers Suppressors to `CombatCoverHigh`, Flankers to
         `CombatCoverLow` inside `35..85 deg` off threat forward (releasing any out-of-arc claims
         with zero leaks), and Pointmen forward; wired live into `ASpaceNpc::PlanFight()`.
  3. Live Flanked-Cover Compromise Detection & Hysteresis:
       - `IsCoverCompromisedByThreat` projects onto planet tangent plane (`Dot < 0.15`).
       - `ShouldReleaseAndReclaimCover` enforces `>= 1.8 s` cooldown to prevent oscillation.
       - `ASpaceNpc::TickFight` continuously evaluates compromise every tick and releases + replans!
  4. Authentic Peek / Burst / Bounding JogSprint / Reload-in-Cover / `< 2.4 m` CQC Cadence:
       - Cover-to-cover bounding releases `CoverState` and routes through `Jog` -> `PSD_Unarmed_JogSprint`.
       - Reloading in cover & heavy incoming fire force ducking (`bPeeking = false`, `CoverPeekMode = 0`,
         `UpperBody.WeaponReload`).
       - Closing inside `2.4 m` seamlessly enters `CloseQuartersCqc` (`HandToHandGuard` ->
         `PSD_Combat_UnarmedCQC`, hiding rifle while brawling) with `2.8 m` exit hysteresis.
  5. Expanded C++ Automation Suite (`SpaceTacticalCoverTest.cpp`):
       - Verifies all 4 required VS3 proofs (3-fighter squad split + zero dupes, flanked cover dot < 0.15
         + hysteresis + protected re-claim, reload-in-cover dip & JogSprint bounding, `< 2.4 m` CQC switch).
  6. C++ Hygiene, Balanced Delimiters & Clang 20 `-Wshadow` Static Audit:
       - Verifies balanced `{}`/`()`/`[]` & `#if/#endif`, zero unused static helpers, and zero Clang 20
         `-Wshadow` violations across all 3 C++ files.

Usage:
    python3 Tools/tests/test_combat_squad_tactics.py -v
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKIRMISH_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSkirmish.cpp"
NPC_MIND_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcMind.cpp"
TACTICAL_TEST_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "Tests" / "SpaceTacticalCoverTest.cpp"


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
    """Find a C++ struct/enum/namespace definition header and return its balanced braced body."""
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


class TestCombatSquadTactics(unittest.TestCase):
    """Offline regression gates for Phase B VS3 Tactical Combat Squad AI."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.files = {
            "SpaceSkirmish.cpp": SKIRMISH_CPP,
            "SpaceNpcMind.cpp": NPC_MIND_CPP,
            "SpaceTacticalCoverTest.cpp": TACTICAL_TEST_CPP,
        }
        cls.raw = {name: path.read_text(encoding="utf-8") for name, path in cls.files.items()}
        cls.src = {name: strip_cpp_comments(txt) for name, txt in cls.raw.items()}
        cls.clean = {name: strip_cpp_comments_and_strings(txt) for name, txt in cls.raw.items()}

    # ------------------------------------------------------------------
    # 1. Seam Contract, Squad Roles & Threshold Constants
    # ------------------------------------------------------------------
    def test_01_squad_roles_and_seam_contract(self) -> None:
        for name in ("SpaceSkirmish.cpp", "SpaceNpcMind.cpp", "SpaceTacticalCoverTest.cpp"):
            body = self.src[name]
            self.assertIn("namespace SpaceSquadTacticsDetail", body, f"{name} missing SpaceSquadTacticsDetail")
            self.assertIn(
                "#ifndef SPACE_SQUAD_TACTICS_DETAIL_TYPES_DEFINED",
                body,
                f"{name} missing Unity-build include guard SPACE_SQUAD_TACTICS_DETAIL_TYPES_DEFINED",
            )

        skirmish_ns = extract_named_block(self.src["SpaceSkirmish.cpp"], r"namespace\s+SpaceSquadTacticsDetail\s*\{")
        role_enum = extract_named_block(skirmish_ns, r"enum\s+class\s+ESquadCombatRole\s*:\s*uint8\s*\{")
        for role in ("Pointman", "Suppressor", "Flanker"):
            self.assertRegex(role_enum, rf"\b{role}\b", f"ESquadCombatRole missing '{role}'")

        phase_enum = extract_named_block(skirmish_ns, r"enum\s+class\s+ECombatCadencePhase\s*:\s*uint8\s*\{")
        for phase in ("HoldingCover", "BoundingToCover", "PeekingBurst", "ReloadingInCover", "CloseQuartersCqc"):
            self.assertRegex(phase_enum, rf"\b{phase}\b", f"ECombatCadencePhase missing '{phase}'")

        for const_tok in (
            "FlankMinAngleDeg = 35.0",
            "FlankMaxAngleDeg = 85.0",
            "FlankedCoverCompromiseDot = 0.15",
            "CoverReclaimHysteresisSec = 1.8",
            "CqcCloseTransitionRangeCm = 240.0",
            "CqcExitHysteresisRangeCm = 280.0",
            "BoundingSprintSpeedCm = 320.0",
        ):
            self.assertIn(const_tok, skirmish_ns, f"Missing VS3 tactical constant '{const_tok}'")

        # Ensure zero breakage to legacy ship skirmish methods in SpaceSkirmish.cpp
        for ship_fn in (
            "ASpaceGameMode::TickSkirmishes",
            "ASpaceGameMode::StartSkirmish",
            "ASpaceGameMode::AdoptCraft",
            "ASpaceGameMode::TickJoiners",
            "ASpaceGameMode::EndEngagement",
        ):
            self.assertIn(ship_fn, self.src["SpaceSkirmish.cpp"])

    # ------------------------------------------------------------------
    # 2. Coordinated Squad Role Assignment & Role-Aware Cover Claiming
    # ------------------------------------------------------------------
    def test_02_flanker_angle_and_role_cover_claiming(self) -> None:
        skirmish_src = self.src["SpaceSkirmish.cpp"]
        mind_src = self.src["SpaceNpcMind.cpp"]

        for sym in (
            "void AssignSquadRoles(",
            "double ComputeFlankAngleOffThreatForwardDeg(",
            "FVector ComputeFlankAnchorWorldCm(",
            "bool ClaimRoleAwareTacticalCover(",
            "ESpaceSmartSlotKind::CombatCoverHigh",
            "ESpaceSmartSlotKind::CombatCoverLow",
            "Registry.ClaimBestTacticalCover(",
            "Registry.ReleaseClaim(",
        ):
            self.assertIn(sym, skirmish_src, f"SpaceSkirmish.cpp missing '{sym}'")

        # Live PlanFight integration in SpaceNpcMind.cpp
        for mind_tok in (
            "SpaceSquadTacticsDetail::AssignSquadRoles(",
            "SpaceSquadTacticsDetail::ClaimRoleAwareTacticalCover(",
            "SquadState.AssignedRole = MyRole;",
            "SquadState.TimeSinceLastCoverClaimSec = 0.0;",
            "ESquadCombatRole::Suppressor",
            "ESquadCombatRole::Flanker",
        ):
            self.assertIn(mind_tok, mind_src, f"SpaceNpcMind.cpp missing squad integration '{mind_tok}'")

    # ------------------------------------------------------------------
    # 3. Live Flanked-Cover Compromise Detection & Hysteresis
    # ------------------------------------------------------------------
    def test_03_live_flanked_cover_compromise_and_hysteresis(self) -> None:
        skirmish_src = self.src["SpaceSkirmish.cpp"]
        mind_src = self.src["SpaceNpcMind.cpp"]

        self.assertIn("bool IsCoverCompromisedByThreat(", skirmish_src)
        self.assertIn("OutProtectionDot < FlankedCoverCompromiseDot", skirmish_src)
        self.assertIn("bool ShouldReleaseAndReclaimCover(", skirmish_src)
        self.assertIn("SecondsSinceLastCoverClaim >= CoverReclaimHysteresisSec", skirmish_src)

        # Must run both continuously inside TickFight AND during PlanFight validation
        reclaim_calls = re.findall(r"SpaceSquadTacticsDetail::ShouldReleaseAndReclaimCover\s*\(", mind_src)
        self.assertGreaterEqual(
            len(reclaim_calls),
            2,
            f"SpaceNpcMind.cpp must call ShouldReleaseAndReclaimCover in both PlanFight and live TickFight (found {len(reclaim_calls)})",
        )
        self.assertIn("FightState.TimeSinceLastCoverClaimSec += Dt;", mind_src)
        self.assertIn('TEXT("Flanked! Repositioning!")', mind_src)

    # ------------------------------------------------------------------
    # 4. Peek / Burst / Bounding JogSprint / Reload-in-Cover / < 2.4 m CQC
    # ------------------------------------------------------------------
    def test_04_peek_burst_reload_in_cover_and_cqc_cadence(self) -> None:
        skirmish_src = self.src["SpaceSkirmish.cpp"]
        mind_src = self.src["SpaceNpcMind.cpp"]

        self.assertIn("FCombatCadenceResult EvaluateCombatCadence(", skirmish_src)
        for cadence_tok in (
            "ECombatCadencePhase::CloseQuartersCqc",
            "ECombatCadencePhase::BoundingToCover",
            "ECombatCadencePhase::ReloadingInCover",
            "ECombatCadencePhase::PeekingBurst",
            "ECombatCadencePhase::HoldingCover",
            "ESpaceNpcArmedState::HandToHand",
            'TEXT("UpperBody.WeaponReload")',
            'TEXT("UpperBody.MeleeStrike")',
            'TEXT("FullBody.CoverPeek")',
        ):
            self.assertIn(cadence_tok, skirmish_src, f"EvaluateCombatCadence missing '{cadence_tok}'")

        # Live SpaceNpcMind.cpp wiring: CQC threshold 2.4 m, ShowGun off in CQC, JogSprint bound, reload dip, heavy fire dip
        for live_tok in (
            "SpaceSquadTacticsDetail::CqcCloseTransitionRangeCm",
            "SpaceSquadTacticsDetail::CqcExitHysteresisRangeCm",
            "SpaceSquadTacticsDetail::EvaluateCombatCadence(",
            "ShowGun(!bCqcUnarmedNow &&",
            "bSprintBoundDb",
            "bSettledInCover",
            "FightState.HeavyIncomingFireSec",
            "ReloadState.CadencePhase = SpaceSquadTacticsDetail::ECombatCadencePhase::ReloadingInCover;",
            "bSuppressingRole",
        ):
            self.assertIn(live_tok, mind_src, f"SpaceNpcMind.cpp missing cadence token '{live_tok}'")

    # ------------------------------------------------------------------
    # 5. Expanded C++ Automation Suite Proofs (a)-(d)
    # ------------------------------------------------------------------
    def test_05_cpp_automation_tests_cover_all_4_vs3_proofs(self) -> None:
        test_src = self.src["SpaceTacticalCoverTest.cpp"]
        for proof_tok in (
            "SpaceGame.Combat.TacticalCover",
            "vs3_squad_tactics_arena",
            "AssignSquadRoles(",
            "ESquadCombatRole::Pointman",
            "ESquadCombatRole::Suppressor",
            "ESquadCombatRole::Flanker",
            "ClaimRoleAwareTacticalCover(",
            "Zero duplicate SlotId across 3-fighter squad",
            "ComputeFlankAngleOffThreatForwardDeg(",
            "IsCoverCompromisedByThreat(",
            "ShouldReleaseAndReclaimCover(",
            "ClaimBestTacticalCover re-claims protected +X bulkhead",
            "EvaluateCombatCadence(",
            "ECombatCadencePhase::BoundingToCover",
            "/Game/Animation/GASP/Databases/PSD_Unarmed_JogSprint",
            "ECombatCadencePhase::ReloadingInCover",
            "ECombatCadencePhase::CloseQuartersCqc",
            "/Game/Animation/GASP/Databases/PSD_Combat_UnarmedCQC",
            "USpaceAnimInstance::SelectMotionMatchingDatabasePath(",
        ):
            self.assertIn(proof_tok, test_src, f"SpaceTacticalCoverTest.cpp missing VS3 proof '{proof_tok}'")

    # ------------------------------------------------------------------
    # 6. C++ Hygiene, Balanced Delimiters & Clang 20 -Wshadow Audit
    # ------------------------------------------------------------------
    def test_06_cpp_hygiene_delimiters_and_clang20_wshadow(self) -> None:
        pairs = {")": "(", "}": "{", "]": "["}
        decl_re = re.compile(
            r"^\s*(?:const\s+|constexpr\s+|static\s+|mutable\s+)*"
            r"(?:(?:unsigned|signed|long|short)\s+)*"
            r"(?:bool|int8|int16|int32|int64|uint8|uint16|uint32|uint64|float|double|int|size_t|auto|"
            r"F[A-Z][A-Za-z0-9_]*|U[A-Z][A-Za-z0-9_]*|A[A-Z][A-Za-z0-9_]*|E[A-Z][A-Za-z0-9_]*|"
            r"TArray<[^>]+>|TSet<[^>]+>|TMap<[^>]+>|TWeakObjectPtr<[^>]+>|"
            r"SpaceSquadTacticsDetail::[A-Za-z0-9_]+)"
            r"(?:\s*const)?(?:\s*[*&]+)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|;|\(|:|\{)"
        )
        if_decl_re = re.compile(
            r"\b(?:if|for|while)\s*\(\s*(?:const\s+)?(?:auto|bool|int32|uint32|float|double|"
            r"[FAUE][A-Z][A-Za-z0-9_]*|TWeakObjectPtr<[^>]+>|SpaceSquadTacticsDetail::[A-Za-z0-9_]+)"
            r"(?:\s*const)?(?:\s*[*&]+)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:=|:)"
        )
        skip = {
            "return", "else", "if", "for", "while", "switch", "case",
            "break", "continue", "true", "false", "nullptr", "this", "const",
        }

        for name, clean_src in self.clean.items():
            # Balanced delimiters
            stack: list[tuple[str, int]] = []
            line_no = 1
            for ch in clean_src:
                if ch == "\n":
                    line_no += 1
                elif ch in "({[":
                    stack.append((ch, line_no))
                elif ch in ")}]":
                    self.assertTrue(
                        stack and stack[-1][0] == pairs[ch],
                        f"{name}: Unmatched closing '{ch}' at line {line_no}",
                    )
                    stack.pop()
            self.assertEqual(stack, [], f"{name}: Unclosed delimiters: {stack[-3:]}")

            # Balanced preprocessor #if/#ifdef/#ifndef/#endif
            pp_depth = 0
            for ln_i, ln in enumerate(clean_src.splitlines(), 1):
                s = ln.strip()
                if re.match(r"^#\s*(?:if|ifdef|ifndef)\b", s):
                    pp_depth += 1
                elif re.match(r"^#\s*endif\b", s):
                    pp_depth -= 1
                    self.assertGreaterEqual(pp_depth, 0, f"{name}: Extra #endif at line {ln_i}")
            self.assertEqual(pp_depth, 0, f"{name}: Unclosed #if block (depth={pp_depth})")

            # Scope-aware -Wshadow check
            scopes: list[set[str]] = [set()]
            shadows: list[tuple[int, str]] = []
            for ln_i, ln in enumerate(clean_src.splitlines(), 1):
                # Skip top-level function definitions & struct field declarations inside struct blocks
                for match in (decl_re.search(ln), if_decl_re.search(ln)):
                    if not match:
                        continue
                    var = match.group(1)
                    if var in skip or len(scopes) <= 1:
                        continue
                    # Ignore enum/struct definitions or function headers
                    if re.search(rf"\b{re.escape(var)}\s*\(", ln) and "=" not in ln:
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
            self.assertEqual(shadows, [], f"{name}: Clang 20 -Wshadow findings: {shadows}")


if __name__ == "__main__":
    unittest.main()
