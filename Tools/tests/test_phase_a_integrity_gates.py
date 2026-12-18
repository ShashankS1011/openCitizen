#!/usr/bin/env python3
"""Phase A Cross-Track Integrity & Live QA Regression Gate.

`Tools/tests/test_phase_a_integrity_gates.py`

Pure offline Python verification (< 0.5s, zero UE / Pillow / AWS dependencies)
cross-checking all 4 Phase A Star-Citizen tracks together:
  1. Track UI-SC (`SpaceDiegeticScreen.{h,cpp}`, `SpaceInstruments.cpp`,
     `SpaceDiegeticShowcase.cpp`, `SpacePanels.cpp`, `SpaceWorldPanels.cpp`,
     `Tools/cloud_ue.py`, `Tools/unreal/compose_live_ue_sheets.py`,
     `Tools/unreal/generate_showcase_gallery_md.py`):
       - All 8 `ESpaceMfdPage` pages implemented across header + renderer + showcase.
       - `MaxConcurrentRTs == 12` hard render-target pool cap enforced.
       - `SpaceUi` palette tokens used with zero ad-hoc `FLinearColor(` regressions
         in `SpacePanels.cpp` and `SpaceWorldPanels.cpp`.
       - 100% agreement on all 9 live UE 5.8 suite slugs & shot patterns across
         `cloud_ue.py`, `compose_live_ue_sheets.py`, and `generate_showcase_gallery_md.py`.
  2. Track A1 (`SpaceSite.{h,cpp}`, `SpaceElevatorKinematics.{h,cpp}`,
     `SpaceMechAudio.{h,cpp}`, `Tools/blender/ships_v7/v7_articulation.py`):
       - Exact 6-phase elevator FSM enum parity (`IdleOpen`, `DoorsClosing`,
         `DepartLock`, `Moving`, `ArriveSettle`, `DoorsOpening`) across shared
         kinematics, `ASpaceSite`, and `ASpaceShip`.
       - `0.72` sliding door collision handoff & anti-pinch safety presence.
       - Procedural mechanical audio PCM cache budget strictly `<= 250 KB` (`250 * 1024 B`).
       - All 8/8 V7 ship articulation plans valid (`76` articulated parts, `16` turrets,
         `6` unique shared door leaves across all 7 walkable hulls).
  3. Track S-FULL (`SpaceShip.{h,cpp}`, `SpaceShipParts.cpp`, `SpaceShipSystems.{h,cpp}`):
       - All 19 Seam A `ASpaceShip::FMfdTelemetry` fields match `FSpaceMfdTelemetry`
         in `SpaceDiegeticScreen.h` field-for-field (exact type, name, array dimension)
         and are copied inside `FillMfdTelemetry<>`.
       - All 16/16 V7 turrets across `Content/Ships/V7/*_report.json` match
         `v7_articulation.py` and synthesize non-optional repairable `ESpaceBay::Turret`
         bays in `SpaceShipSystems.cpp`.
       - `ForwardBeamLight` (`180,000 cd` / `180 m` = `18000.f` cm) wired end-to-end.
  4. Track L1 (`SpaceLightingShowcase.cpp`, `SpaceGameMode.cpp`,
     `Tools/sites/outpost_interiors_composer.py`,
     `Tools/sites/city_gen/interior_floorplan_grammar.py`, `Content/Places/`):
       - Underworld `5200K` fluorescent / `2600K` amber task lighting differentiation
         vs Luxury `3000K` gallery and Kharis `2400K` desert lanterns.
       - Calibrated interior lighting in `outpost_interiors_composer.py` and valid
         calibrated lights across all 65 Arden (50) + Kharis (15) outposts.
       - `bShowcaseOwnsExposure` guard present in `SpaceGameMode.cpp` and all 8 live
         lighting shots (`lighting_live_1..8.png`, `[lighting_live] done`) present in
         `SpaceLightingShowcase.cpp`.
"""

from __future__ import annotations

import ast
import json
import math
import re
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_PUBLIC = REPO_ROOT / "Source" / "SpaceGame" / "Public"
SRC_PRIVATE = REPO_ROOT / "Source" / "SpaceGame" / "Private"
CONTENT_PLACES = REPO_ROOT / "Content" / "Places"
CONTENT_SHIPS_V7 = REPO_ROOT / "Content" / "Ships" / "V7"

EXPECTED_8_MFD_PAGES = (
    "Power",
    "Shields",
    "Weapons",
    "Heat",
    "SelfStatus",
    "Target",
    "Comms",
    "Nav",
)

EXPECTED_9_LIVE_SUITES: dict[str, str] = {
    "city_int": "city_int_live_*.png",
    "meridian": "meridian_live_*.png",
    "mos_karran": "mos_karran_live_*.png",
    "arden": "arden_live_*.png",
    "kharis_outposts": "kharis_outpost_live_*.png",
    "fleet": "v6_fleet_*.png",
    "ship_int": "ship_int_live_*.png",
    "diegetic_ui": "diegetic_ui_live_*.png",
    "lighting": "lighting_live_*.png",
}

EXPECTED_6_ELEVATOR_PHASES = (
    "IdleOpen",
    "DoorsClosing",
    "DepartLock",
    "Moving",
    "ArriveSettle",
    "DoorsOpening",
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


def parse_cpp_enum_values(src: str, enum_name: str) -> list[str]:
    clean = strip_cpp_comments(src)
    match = re.search(rf"enum\s+class\s+{re.escape(enum_name)}\s*:\s*uint8\s*\{{([^}}]+)\}}", clean, re.S)
    if not match:
        raise AssertionError(f"Could not find `enum class {enum_name} : uint8`")
    values: list[str] = []
    for raw_entry in match.group(1).split(","):
        entry = raw_entry.strip()
        if not entry:
            continue
        name = re.split(r"[\s=]", entry, maxsplit=1)[0].strip()
        if name and name != "Count":
            values.append(name)
    return values


def extract_braced_block(src: str, open_brace_idx: int) -> str:
    """Return substring inside balanced `{ ... }` starting at open_brace_idx."""
    depth = 0
    for i in range(open_brace_idx, len(src)):
        ch = src[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[open_brace_idx + 1 : i]
    raise AssertionError(f"Unclosed brace starting at index {open_brace_idx}")


def parse_cpp_struct_fields(src: str, struct_name: str) -> list[tuple[str, str, str]]:
    """Parse (type, field_name, array_suffix) tuples from a C++ struct body (brace-balanced)."""
    clean = strip_cpp_comments(src)
    match = re.search(rf"struct(?:\s+SPACEGAME_API)?\s+{re.escape(struct_name)}\s*\{{", clean)
    if not match:
        raise AssertionError(f"Could not find struct {struct_name}")
    body = extract_braced_block(clean, match.end() - 1)
    fields: list[tuple[str, str, str]] = []
    for line in body.splitlines():
        stmt = line.strip()
        if not stmt or stmt.startswith("//") or "(" in stmt:
            continue
        # Strip initializer (`= ...;`) and trailing semicolon.
        lhs = stmt.split("=", 1)[0].rstrip(";").strip()
        if not lhs:
            continue
        fm = re.match(r"^(.+?)\s+([A-Za-z_]\w*)(\[\d+\])?$", lhs)
        if fm:
            ftype = re.sub(r"\s+", " ", fm.group(1).strip())
            fname = fm.group(2).strip()
            farr = fm.group(3) or ""
            fields.append((ftype, fname, farr))
    return fields


def parse_compose_suites_via_ast(path: Path) -> dict[str, str]:
    """Parse SUITES dict from compose_live_ue_sheets.py via AST (zero Pillow dependency)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        target_name = None
        value_node = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
            value_node = node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
            value_node = node.value
        if target_name == "SUITES" and isinstance(value_node, ast.Dict):
            out: dict[str, str] = {}
            for k_node, v_node in zip(value_node.keys, value_node.values):
                key = ast.literal_eval(k_node)
                val = ast.literal_eval(v_node)
                out[str(key)] = str(val[0])
            return out
    raise AssertionError(f"SUITES dict not found in {path}")


def parse_gallery_live_suites_via_ast(path: Path) -> dict[str, tuple[str, ...]]:
    """Parse LIVE_SUITES tuple from generate_showcase_gallery_md.py via AST (zero Pillow dependency)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        target_name = None
        value_node = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name = node.target.id
            value_node = node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name = node.targets[0].id
            value_node = node.value
        if target_name == "LIVE_SUITES" and isinstance(value_node, (ast.Tuple, ast.List)):
            out: dict[str, tuple[str, ...]] = {}
            for elt in value_node.elts:
                if isinstance(elt, ast.Call):
                    kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in elt.keywords if kw.arg}
                    out[str(kwargs["key"])] = tuple(str(p) for p in kwargs["shot_prefixes"])
            return out
    raise AssertionError(f"LIVE_SUITES tuple not found in {path}")


class TestTrackUiScIntegrity(unittest.TestCase):
    """Track UI-SC: 8 MFD pages, MaxConcurrentRTs=12, SpaceUi token hygiene, 9-suite CLI/QA parity."""

    def test_01_eight_mfd_pages_and_rt_pool_cap_12(self) -> None:
        hdr = (SRC_PUBLIC / "SpaceDiegeticScreen.h").read_text(encoding="utf-8")
        cpp = (SRC_PRIVATE / "SpaceDiegeticScreen.cpp").read_text(encoding="utf-8")
        inst = (SRC_PRIVATE / "SpaceInstruments.cpp").read_text(encoding="utf-8")
        showcase = (SRC_PRIVATE / "SpaceDiegeticShowcase.cpp").read_text(encoding="utf-8")

        pages = parse_cpp_enum_values(hdr, "ESpaceMfdPage")
        self.assertEqual(tuple(pages), EXPECTED_8_MFD_PAGES, f"ESpaceMfdPage mismatch: {pages}")

        # Hard pool cap == 12 in header + enforced in pool acquire & showcase telemetry check.
        self.assertRegex(hdr, r"static\s+constexpr\s+int32\s+MaxConcurrentRTs\s*=\s*12\s*;")
        self.assertIn("MaxConcurrentRTs", cpp)
        self.assertIn("MaxConcurrentRTs", showcase)

        # Every single one of the 8 MFD pages is handled in SpaceInstruments.cpp (labels + render).
        for page in EXPECTED_8_MFD_PAGES:
            occurrences = len(re.findall(rf"\bESpaceMfdPage::{page}\b", inst))
            self.assertGreaterEqual(
                occurrences,
                3,
                f"SpaceInstruments.cpp should handle ESpaceMfdPage::{page} across short label, title, and renderer (found {occurrences})",
            )

        # Showcase captures all 6 diegetic_ui_live shots and logs completion sentinel.
        for idx in range(1, 7):
            self.assertIn(f"diegetic_ui_live_{idx}.png", showcase)
        self.assertIn("[diegetic_ui_live] done", showcase)

    def test_02_spaceui_tokens_and_zero_adhoc_flinearcolor_regressions(self) -> None:
        for filename in ("SpacePanels.cpp", "SpaceWorldPanels.cpp"):
            src = (SRC_PRIVATE / filename).read_text(encoding="utf-8")
            clean = strip_cpp_comments(src)
            self.assertRegex(
                clean,
                r"\busing\s+namespace\s+SpaceUi\s*;",
                f"{filename} must use SpaceUi token namespace",
            )
            adhoc_colors = re.findall(r"\bFLinearColor\s*\(", clean)
            self.assertEqual(
                len(adhoc_colors),
                0,
                f"{filename} regressed with {len(adhoc_colors)} ad-hoc FLinearColor(...) call(s) instead of SpaceUi tokens",
            )

    def test_03_nine_live_suite_slugs_and_patterns_agree_across_cloud_compose_gallery(self) -> None:
        cloud_src = (REPO_ROOT / "Tools" / "cloud_ue.py").read_text(encoding="utf-8")
        compose_suites = parse_compose_suites_via_ast(REPO_ROOT / "Tools" / "unreal" / "compose_live_ue_sheets.py")
        gallery_suites = parse_gallery_live_suites_via_ast(
            REPO_ROOT / "Tools" / "unreal" / "generate_showcase_gallery_md.py"
        )

        # All 9 Phase A suites must exist across compose_live_ue_sheets.py and generate_showcase_gallery_md.py
        # (superset-compatible with Phase B suites such as `npc_living` while keeping compose & gallery in lockstep).
        self.assertTrue(
            set(compose_suites.keys()).issuperset(EXPECTED_9_LIVE_SUITES.keys()),
            f"compose_live_ue_sheets.py missing Phase A suites: {set(EXPECTED_9_LIVE_SUITES) - set(compose_suites)}",
        )
        self.assertTrue(
            set(gallery_suites.keys()).issuperset(EXPECTED_9_LIVE_SUITES.keys()),
            f"generate_showcase_gallery_md.py missing Phase A suites: {set(EXPECTED_9_LIVE_SUITES) - set(gallery_suites)}",
        )
        self.assertEqual(set(compose_suites.keys()), set(gallery_suites.keys()))

        # Every single one of the 9 Phase A PNG shot globs agrees across compose, cloud_ue.py, and gallery.
        cloud_globs = set(re.findall(r'"([a-z0-9_]+\*\.png)"', cloud_src))
        for slug, glob_pat in EXPECTED_9_LIVE_SUITES.items():
            self.assertEqual(
                compose_suites[slug],
                glob_pat,
                f"compose_live_ue_sheets.py pattern mismatch for '{slug}': {compose_suites[slug]} != {glob_pat}",
            )
            self.assertIn(
                glob_pat,
                cloud_globs,
                f"Tools/cloud_ue.py missing shot glob '{glob_pat}' for live suite '{slug}'",
            )
            stem_prefix = glob_pat.replace("*.png", "")
            self.assertIn(
                stem_prefix,
                gallery_suites[slug],
                f"generate_showcase_gallery_md.py suite '{slug}' missing shot prefix '{stem_prefix}'",
            )


class TestTrackA1Integrity(unittest.TestCase):
    """Track A1: 6-phase elevator FSM parity, 0.72 door handoff + anti-pinch, <=250 KB PCM, 8/8 V7 articulation."""

    def test_01_six_phase_elevator_fsm_parity_and_door_safety(self) -> None:
        kin_h = (SRC_PUBLIC / "SpaceElevatorKinematics.h").read_text(encoding="utf-8")
        kin_cpp = (SRC_PRIVATE / "SpaceElevatorKinematics.cpp").read_text(encoding="utf-8")
        site_h = (SRC_PUBLIC / "SpaceSite.h").read_text(encoding="utf-8")
        site_cpp = (SRC_PRIVATE / "SpaceSite.cpp").read_text(encoding="utf-8")
        ship_h = (SRC_PUBLIC / "SpaceShip.h").read_text(encoding="utf-8")

        kin_phases = parse_cpp_enum_values(kin_h, "ESpaceElevatorPhase")
        site_phases = parse_cpp_enum_values(site_h, "EElevatorPhase")
        self.assertEqual(tuple(kin_phases), EXPECTED_6_ELEVATOR_PHASES)
        self.assertEqual(tuple(site_phases), EXPECTED_6_ELEVATOR_PHASES)

        # ASpaceShip embeds the shared SpaceElevatorKinematics::FFsmState.
        self.assertIn('#include "SpaceElevatorKinematics.h"', ship_h)
        self.assertIn("SpaceElevatorKinematics::FFsmState", ship_h)

        # Every 6-phase transition is handled in both SpaceElevatorKinematics.cpp and SpaceSite.cpp.
        for phase in EXPECTED_6_ELEVATOR_PHASES:
            self.assertIn(f"ESpaceElevatorPhase::{phase}", kin_cpp)
            self.assertIn(f"EElevatorPhase::{phase}", site_cpp)

        # 0.72 sliding door collision handoff + anti-pinch presence.
        self.assertRegex(site_cpp, r"DoorCollisionOpenThreshold\s*=\s*0\.72f\s*;")
        self.assertIn("bAntiPinchTriggered", site_h)
        self.assertIn("DoorAntiPinchRadiusCm", site_cpp)
        self.assertIn("bAntiPinchTriggered = true;", site_cpp)
        self.assertIn("TriggerAntiPinchReopen", kin_h)
        self.assertIn("FFsmState::TriggerAntiPinchReopen", kin_cpp)

    def test_02_procedural_mech_audio_pcm_cache_under_250kb(self) -> None:
        audio_h = (SRC_PUBLIC / "SpaceMechAudio.h").read_text(encoding="utf-8")
        audio_cpp = (SRC_PRIVATE / "SpaceMechAudio.cpp").read_text(encoding="utf-8")

        self.assertRegex(audio_h, r"SampleRateHz\s*=\s*44100\s*;")
        self.assertRegex(audio_h, r"MaxMemoryBudgetBytes\s*=\s*250\s*\*\s*1024\s*;")

        cues = parse_cpp_enum_values(audio_h, "ESpaceMechSound")
        self.assertGreaterEqual(len(cues), 13)

        # Parse every Synth*(Instance.Buffers[static_cast<int32>(ESpaceMechSound::<Cue>)], ..., DurSec) call.
        # Duration is the final float arg for TwoNoteChime/ImpactLatch/DeniedBeep/PowerTriad,
        # 4th arg for DoorSlide (before bool), and 4th arg for ServoSweep (before HarmonicGain).
        synth_calls = re.findall(
            r"(Synth\w+)\s*\(\s*Instance\.Buffers\[static_cast<int32>\(ESpaceMechSound::(\w+)\)\]\s*,([^)]+)\)",
            audio_cpp,
        )
        synthesized_cues = {cue for _, cue, _ in synth_calls}
        self.assertEqual(synthesized_cues, set(cues), "Not all ESpaceMechSound cues are synthesized")

        total_bytes = 0
        for fn_name, _cue, arg_str in synth_calls:
            args = [a.strip() for a in arg_str.split(",")]
            if fn_name in ("SynthDoorSlide", "SynthServoSweep"):
                dur_sec = float(args[2].rstrip("f"))
            else:
                dur_sec = float(args[-1].rstrip("f"))
            self.assertGreater(dur_sec, 0.0)
            total_bytes += round(dur_sec * 44100) * 2  # 16-bit mono PCM

        self.assertLessEqual(
            total_bytes,
            250 * 1024,
            f"Procedural PCM cache {total_bytes} B exceeds 250 KB ({250 * 1024} B) budget",
        )

    def test_03_eight_v7_articulation_plans_76_parts_16_turrets_6_shared_doors(self) -> None:
        ships_v7_dir = str(REPO_ROOT / "Tools" / "blender" / "ships_v7")
        if ships_v7_dir not in sys.path:
            sys.path.insert(0, ships_v7_dir)
        import v7_articulation as va

        builders = va.ALL_V7_ARTICULATION_PLAN_BUILDERS
        self.assertEqual(len(builders), 8, f"Expected 8 V7 articulation builders, got {len(builders)}")

        total_parts = 0
        total_turrets = 0
        for ship_id, builder_fn in builders.items():
            plan = builder_fn()
            validation = va.validate_articulation_plan(plan)
            self.assertTrue(
                validation.get("valid", False),
                f"{ship_id} articulation plan invalid: {validation.get('errors')}",
            )
            self.assertEqual(validation.get("errors", []), [])
            total_parts += len(plan.get("parts", []))
            total_turrets += len(plan.get("turrets", []))

        self.assertEqual(total_parts, 76, f"Expected 76 total articulated V7 parts, got {total_parts}")
        self.assertEqual(total_turrets, 16, f"Expected 16 total articulated V7 turrets, got {total_turrets}")

        unique_door_leaves: set[str] = set()
        for ship_id, kit in va.V7_SHIP_SHARED_DOOR_KIT.items():
            self.assertTrue(kit["leaf_mesh_l"].startswith("/Game/Art/Ships/V7/SharedDoors/"), ship_id)
            self.assertTrue(kit["leaf_mesh_r"].startswith("/Game/Art/Ships/V7/SharedDoors/"), ship_id)
            unique_door_leaves.add(kit["leaf_mesh_l"])
            unique_door_leaves.add(kit["leaf_mesh_r"])
        self.assertEqual(
            len(unique_door_leaves),
            6,
            f"Expected 6 unique shared V7 door leaf meshes (3 kits x L/R), got {len(unique_door_leaves)}",
        )


class TestTrackSFullIntegrity(unittest.TestCase):
    """Track S-FULL: 19 Seam A telemetry fields parity, 16/16 V7 turret bays, ForwardBeamLight 180k cd / 180 m."""

    def test_01_seam_a_19_mfd_telemetry_fields_match_field_for_field(self) -> None:
        ship_h = (SRC_PUBLIC / "SpaceShip.h").read_text(encoding="utf-8")
        screen_h = (SRC_PUBLIC / "SpaceDiegeticScreen.h").read_text(encoding="utf-8")

        ship_fields = parse_cpp_struct_fields(ship_h, "FMfdTelemetry")
        screen_fields = parse_cpp_struct_fields(screen_h, "FSpaceMfdTelemetry")
        screen_map = {fname: (ftype, farr) for ftype, fname, farr in screen_fields}

        self.assertEqual(
            len(ship_fields),
            19,
            f"Expected exact 19 Seam A fields in ASpaceShip::FMfdTelemetry, got {len(ship_fields)}",
        )

        # Locate FillMfdTelemetry<> body using balanced braces to ensure every single field is actively copied.
        fill_match = re.search(r"void\s+FillMfdTelemetry\s*\([^)]*\)\s*const\s*\{", ship_h, re.S)
        self.assertIsNotNone(fill_match, "FillMfdTelemetry<> template missing from SpaceShip.h")
        fill_body = extract_braced_block(ship_h, fill_match.end() - 1) if fill_match else ""

        for ftype, fname, farr in ship_fields:
            self.assertIn(
                fname,
                screen_map,
                f"Seam A drift: ASpaceShip::FMfdTelemetry.{fname} missing from FSpaceMfdTelemetry",
            )
            self.assertEqual(
                screen_map[fname],
                (ftype, farr),
                f"Seam A type mismatch on '{fname}': ship={(ftype, farr)} vs screen={screen_map[fname]}",
            )
            self.assertRegex(
                fill_body,
                rf"\bOut\.{re.escape(fname)}\b",
                f"FillMfdTelemetry<> does not copy field '{fname}'",
            )

    def test_02_sixteen_v7_turrets_synthesize_repairable_bays(self) -> None:
        ships_v7_dir = str(REPO_ROOT / "Tools" / "blender" / "ships_v7")
        if ships_v7_dir not in sys.path:
            sys.path.insert(0, ships_v7_dir)
        import v7_articulation as va

        reports = sorted(CONTENT_SHIPS_V7.glob("*_report.json"))
        self.assertEqual(len(reports), 8, f"Expected 8 V7 ship reports, got {len(reports)}")

        total_report_turrets = 0
        for rep_path in reports:
            rep = json.loads(rep_path.read_text(encoding="utf-8"))
            ship_id = rep_path.stem.replace("_report", "")
            rep_turrets = rep.get("turrets", [])
            plan_turrets = va.ALL_V7_ARTICULATION_PLAN_BUILDERS[ship_id]().get("turrets", [])
            self.assertEqual(
                len(rep_turrets),
                len(plan_turrets),
                f"{ship_id}: report turret count ({len(rep_turrets)}) != articulation plan ({len(plan_turrets)})",
            )
            total_report_turrets += len(rep_turrets)
        self.assertEqual(total_report_turrets, 16, f"Expected 16 V7 report turrets, got {total_report_turrets}")

        # Verify LoadV6HeroClass synthesizes repairable non-optional ESpaceBay::Turret bays for every turret.
        sys_cpp = (SRC_PRIVATE / "SpaceShipSystems.cpp").read_text(encoding="utf-8")
        v6_idx = sys_cpp.find("LoadV6HeroClass")
        self.assertGreater(v6_idx, 0)
        v6_body = sys_cpp[v6_idx:]
        self.assertIn("TurretBay.Kind = ESpaceBay::Turret;", v6_body)
        self.assertIn("TurretBay.AtM = Turret.MountM;", v6_body)
        self.assertIn("TurretBay.bOptional = false;", v6_body)
        self.assertIn("Ship.Bays.Add(TurretBay);", v6_body)

    def test_03_forward_beam_light_180k_cd_180m_wired(self) -> None:
        ship_h = (SRC_PUBLIC / "SpaceShip.h").read_text(encoding="utf-8")
        ship_cpp = (SRC_PRIVATE / "SpaceShip.cpp").read_text(encoding="utf-8")
        parts_cpp = (SRC_PRIVATE / "SpaceShipParts.cpp").read_text(encoding="utf-8")

        self.assertIn("USpotLightComponent* ForwardBeamSpotLight()", ship_h)
        self.assertIn("TObjectPtr<class USpotLightComponent> ForwardBeamLight;", ship_h)
        self.assertIn("Searchlight->SetIntensityUnits(ELightUnits::Candelas);", parts_cpp)
        self.assertIn("Searchlight->SetIntensity(180000.f);", parts_cpp)
        self.assertIn("Searchlight->SetAttenuationRadius(18000.f);", parts_cpp)
        self.assertIn("ForwardBeamLight = Searchlight;", parts_cpp)
        self.assertIn("Out.bForwardBeamOn = bForwardBeamShown;", ship_cpp)


class TestTrackL1Integrity(unittest.TestCase):
    """Track L1: Underworld 5200K/2600K palette, 65 outposts calibrated lighting, bShowcaseOwnsExposure guard."""

    def test_01_underworld_5200k_2600k_lighting_differentiation(self) -> None:
        city_gen_dir = str(REPO_ROOT / "Tools" / "sites" / "city_gen")
        if city_gen_dir not in sys.path:
            sys.path.insert(0, city_gen_dir)
        import interior_floorplan_grammar as ifg

        uw_bar = ifg._resolve_room_lighting_profile("seedy_tenement_den", "noodle_bar_front", "poor")
        uw_sleep = ifg._resolve_room_lighting_profile("seedy_tenement_den", "sleeper_squat_unit", "poor")
        lux_lobby = ifg._resolve_room_lighting_profile("luxury_corporate_tower", "reception_lobby", "luxury")
        kh_hall = ifg._resolve_room_lighting_profile("kharis_bazaar_cantina", "kharis_cantina_hall", "mid")

        # Underworld must use cool 5200K fluorescent overhead + warm 2600K amber task pools,
        # and stay distinctly moodier (lower base lumens & lower target luma band) than Luxury!
        for uw in (uw_bar, uw_sleep):
            self.assertEqual(uw["kelvin"], 5200)
            self.assertEqual(uw["task_kelvin"], 2600)
            self.assertLess(uw["lumens"], lux_lobby["lumens"])
            self.assertLess(uw["target_luma_band"][1], lux_lobby["target_luma_band"][0])

        self.assertEqual(lux_lobby["kelvin"], 3000)
        self.assertEqual(kh_hall["kelvin"], 2400)
        self.assertGreater(kh_hall["color_rgb"][0], kh_hall["color_rgb"][2], "Kharis lantern must stay warm amber")

    def test_02_outpost_composer_and_all_65_outposts_calibrated_lighting(self) -> None:
        composer_src = (REPO_ROOT / "Tools" / "sites" / "outpost_interiors_composer.py").read_text(encoding="utf-8")
        kelvins = [int(k) for k in re.findall(r'"kelvin"\s*:\s*(\d+)', composer_src)]
        self.assertGreaterEqual(len(kelvins), 25, "outpost_interiors_composer.py should define calibrated room lights")
        for k in kelvins:
            self.assertTrue(2000 <= k <= 6000, f"Outpost interior kelvin {k} outside calibrated [2000, 6000]")
        self.assertIn("site_builder.add_light(", composer_src)
        self.assertIn("energy", composer_src)

        arden_files = sorted(CONTENT_PLACES.glob("arden_loc_*.json"))
        kharis_files = sorted(CONTENT_PLACES.glob("kharis_loc_*.json"))
        self.assertEqual(len(arden_files), 50, f"Expected 50 Arden outposts, got {len(arden_files)}")
        self.assertEqual(len(kharis_files), 15, f"Expected 15 Kharis outposts, got {len(kharis_files)}")
        self.assertEqual(len(arden_files) + len(kharis_files), 65)

        for outpost_path in (*arden_files, *kharis_files):
            data = json.loads(outpost_path.read_text(encoding="utf-8"))
            lights = data.get("lights", [])
            self.assertGreaterEqual(len(lights), 1, f"{outpost_path.name} has zero calibrated lights")
            for lt in lights:
                lum = float(lt.get("lumens_suggested", lt.get("lumens", 0.0)))
                rad = float(lt.get("radius_m", 0.0))
                col = lt.get("colour", lt.get("color", []))
                self.assertTrue(math.isfinite(lum) and lum > 0.0, f"{outpost_path.name} invalid lumens {lum}")
                self.assertTrue(math.isfinite(rad) and rad > 0.0, f"{outpost_path.name} invalid radius_m {rad}")
                self.assertEqual(len(col), 3, f"{outpost_path.name} light missing 3-channel RGB color")
                self.assertTrue(all(0.0 <= float(c) <= 1.0 for c in col), f"{outpost_path.name} RGB out of [0..1]")

    def test_03_lighting_showcase_and_gamemode_exposure_ownership_guard(self) -> None:
        showcase_cpp = (SRC_PRIVATE / "SpaceLightingShowcase.cpp").read_text(encoding="utf-8")
        gm_cpp = (SRC_PRIVATE / "SpaceGameMode.cpp").read_text(encoding="utf-8")

        for idx in range(1, 9):
            self.assertIn(f"lighting_live_{idx}.png", showcase_cpp)
        self.assertIn("[lighting_live] done", showcase_cpp)
        self.assertIn("8.8", showcase_cpp)

        # SpaceGameMode must respect bShowcaseOwnsExposure so live lighting showcases own EV100 cleanly.
        self.assertIn("bShowcaseOwnsExposure", gm_cpp)
        self.assertRegex(gm_cpp, r"if\s*\(\s*!bShowcaseOwnsExposure\s*\)")


if __name__ == "__main__":
    unittest.main()
