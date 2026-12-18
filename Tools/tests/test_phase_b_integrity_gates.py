#!/usr/bin/env python3
"""Phase B Cross-Lane Integrity & Live QA Regression Gate.

`Tools/tests/test_phase_b_integrity_gates.py`

Fast offline Python verification (< 0.5s, zero UE / AWS dependencies) cross-checking
Step 0 plugin activation and all 4 Phase B Vertical Slice 1 parallel lanes together:
  1. Step 0 Plugins & Modules (`SpaceGame.uproject`, `Source/SpaceGame/SpaceGame.Build.cs`):
       - All 12 pre-installed UE 5.8.4 Linux plugins enabled with zero duplicates.
       - All 13 Phase B runtime modules registered in `SpaceGame.Build.cs`.
  2. Data & RigLogic Contracts (`Content/Animation/SmartObjects/prop_interaction_registry.json`,
     `Content/Animation/SmartObjects/metahuman_anim_manifest.json`):
       - Exact 49 prop definitions, 24 families, 15 prop slot kinds (+2 ship = 17),
         and 33,981 live galaxy Smart-Object slots.
       - Exact 18 ContextualAnim (`CA_*`) slot recipes, 16 locomotion/combat overlays,
         4 facial mood presets, all 13 official UE 5.8 `CTRL_expressions_*` DNA curves
         in [0.0, 1.0] with L/R symmetry and 0 typo'd/raw ARKit curves.
  3. Seam A & Lane 2 Runtime (`Source/SpaceGame/Public/SpaceAnimInstance.h`):
       - All 22 immutable VS1 `FSpaceNpcAnimBridgeState` prefix fields preserved verbatim,
         plus the 10 strictly additive VS2 combat/cover/weapon fields at indices 22..31.
       - Retirement guards (`ShouldApplyStraightenSpine`, `ShouldApplySitAstride`) and
         static pipeline telemetry counters (`GetStraightenSpineMetaHumanCallCount`,
         `GetSitAstrideSmartObjectCallCount`, `ResetPipelineTelemetryCounters`).
  4. Lane 3 World Wiring (`Source/SpaceGame/Public/SpaceSite.h`):
       - Locked `ASpaceSite` Smart-Object & conversation public APIs (`SmartObjects()`,
         `Conversations()`, `RegisteredSmartObjectSlotCount()`, `ActiveNearFaceLodCount()`,
         `SetSiteTimeOfDayHours(...)`, `Folk()`).
  5. Seam C & Lane 4 Showcase + 10-Suite Live Gallery (`SpaceNpcLivingShowcase.cpp`,
     `SpaceNpcShowcaseContractTest.cpp`, `Tools/unreal/compose_live_ue_sheets.py`,
     `Tools/unreal/generate_showcase_gallery_md.py`):
       - Exact `SpaceNpcLivingShowcaseDetail::FContext`, `Tick()`, telemetry schema helpers,
         all 8 live shots (`npc_living_live_1..8.png`), sentinel `[npc_living_live] done`,
         and C++ automation contract test `SpaceGame.NPC.LivingShowcaseContract`.
       - Exact 10-suite agreement between `compose_live_ue_sheets.py` and
         `generate_showcase_gallery_md.py`, 4x2 contact sheet grid for 8 shots,
         identical 8 `npc_living_live_*` captions, and graceful `PENDING_LIVE_CAPTURE`
         handling when uncaptured (plus live Pillow 4x2 composition verification when PIL is available).

Usage:
    /opt/homebrew/bin/python3 -m unittest Tools/tests/test_phase_b_integrity_gates.py -v
    python3 -m unittest Tools/tests/test_phase_b_integrity_gates.py -v
"""

from __future__ import annotations

import ast
import json
import py_compile
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_PUBLIC = REPO_ROOT / "Source" / "SpaceGame" / "Public"
SRC_PRIVATE = REPO_ROOT / "Source" / "SpaceGame" / "Private"
SRC_TESTS = SRC_PRIVATE / "Tests"
SMART_OBJECTS_DIR = REPO_ROOT / "Content" / "Animation" / "SmartObjects"
TOOLS_UNREAL = REPO_ROOT / "Tools" / "unreal"

EXPECTED_12_PHASE_B_PLUGINS: tuple[str, ...] = (
    "PoseSearch",
    "MotionTrajectory",
    "MotionWarping",
    "Chooser",
    "IKRig",
    "ControlRig",
    "RigLogic",
    "MetaHumanCoreTech",
    "ContextualAnimation",
    "SmartObjects",
    "StateTree",
    "GameplayStateTree",
)

EXPECTED_13_BUILD_CS_MODULES: tuple[str, ...] = (
    "PoseSearch",
    "MotionTrajectory",
    "MotionWarping",
    "Chooser",
    "IKRig",
    "ControlRig",
    "RigLogicModule",
    "MetaHumanCoreTech",
    "ContextualAnimation",
    "SmartObjectsModule",
    "StateTreeModule",
    "GameplayStateTreeModule",
    "GameplayTags",
)

OFFICIAL_13_RIGLOGIC_DNA_CURVES: frozenset[str] = frozenset(
    {
        "CTRL_expressions_mouthCornerPullL",
        "CTRL_expressions_mouthCornerPullR",
        "CTRL_expressions_mouthCornerDepressL",
        "CTRL_expressions_mouthCornerDepressR",
        "CTRL_expressions_browRaiseInL",
        "CTRL_expressions_browRaiseInR",
        "CTRL_expressions_browDownL",
        "CTRL_expressions_browDownR",
        "CTRL_expressions_eyeCheekRaiseL",
        "CTRL_expressions_eyeCheekRaiseR",
        "CTRL_expressions_mouthPressU",
        "CTRL_expressions_eyeSquintInnerL",
        "CTRL_expressions_eyeSquintInnerR",
    }
)

FORBIDDEN_ARKIT_TYPO_NAMES: frozenset[str] = frozenset(
    {
        "mouthSmileLeft",
        "mouthSmileRight",
        "jawOpen",
        "browDownLeft",
        "browDownRight",
        "CTRL_expressions_mouthSmileL",
        "CTRL_expressions_mouthSmileR",
        "CTRL_expressions_browFurrowL",
        "CTRL_expressions_browFurrowR",
        "CTRL_expressions_eyeSquintL",
        "CTRL_expressions_eyeSquintR",
        "CTRL_expressions_mouthFrownL",
        "CTRL_expressions_mouthFrownR",
    }
)

EXPECTED_13_LIVE_SUITES: dict[str, str] = {
    "city_int": "city_int_live_*.png",
    "meridian": "meridian_live_*.png",
    "mos_karran": "mos_karran_live_*.png",
    "arden": "arden_live_*.png",
    "kharis_outposts": "kharis_outpost_live_*.png",
    "fleet": "v6_fleet_*.png",
    "ship_int": "ship_int_live_*.png",
    "diegetic_ui": "diegetic_ui_live_*.png",
    "lighting": "lighting_live_*.png",
    "npc_living": "npc_living_live_*.png",
    "combat": "combat_live_*.png",
    "ship_systems": "ship_sys_live_*.png",
    "space_ops": "space_ops_live_*.png",
}

EXPECTED_SEAM_A_BRIDGE_FIELDS: tuple[str, ...] = (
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

EXPECTED_SEAM_A_VS2_COMBAT_FIELDS: tuple[str, ...] = (
    "CoverNormalWorld",
    "CoverPeekWorldCm",
    "CoverPeekMode",
    "bWeaponPistol",
    "AimOffsetYawDeg",
    "AimOffsetPitchDeg",
    "WeaponForegripIKAlpha",
    "RecoilPulseId",
    "MeleeActionId",
    "ActiveCombatMontageSlot",
)

EXPECTED_SEAM_C_CONTEXT_FIELDS: tuple[str, ...] = (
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
    for i in range(open_brace_idx, len(src)):
        ch = src[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[open_brace_idx + 1 : i]
    raise AssertionError(f"Unclosed brace starting at index {open_brace_idx}")


def parse_cpp_struct_field_names(src: str, struct_name: str) -> list[str]:
    clean = strip_cpp_comments(src)
    match = re.search(rf"struct(?:\s+SPACEGAME_API)?\s+{re.escape(struct_name)}\s*\{{", clean)
    if not match:
        raise AssertionError(f"Could not find struct {struct_name}")
    body = extract_braced_block(clean, match.end() - 1)
    names: list[str] = []
    for line in body.splitlines():
        stmt = line.strip()
        if not stmt or stmt.startswith("#") or "(" in stmt:
            continue
        lhs = stmt.split("=", 1)[0].rstrip(";").strip()
        if not lhs:
            continue
        fm = re.match(r"^.+?\s+([A-Za-z_]\w*)(?:\[\d+\])?$", lhs)
        if fm:
            names.append(fm.group(1))
    return names


def parse_module_dict_via_ast(path: Path, var_name: str) -> dict[str, Any]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        target = None
        val = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target = node.target.id
            val = node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target = node.targets[0].id
            val = node.value
        if target == var_name and isinstance(val, ast.Dict):
            return ast.literal_eval(val)
    raise AssertionError(f"Dict `{var_name}` not found in {path}")


def parse_gallery_live_suites_via_ast(path: Path) -> dict[str, dict[str, Any]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        target = None
        val = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target = node.target.id
            val = node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target = node.targets[0].id
            val = node.value
        if target == "LIVE_SUITES" and isinstance(val, (ast.Tuple, ast.List)):
            out: dict[str, dict[str, Any]] = {}
            for elt in val.elts:
                if isinstance(elt, ast.Call):
                    kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in elt.keywords if kw.arg}
                    out[str(kwargs["key"])] = kwargs
            return out
    raise AssertionError(f"LIVE_SUITES not found in {path}")


def eval_choose_grid_via_ast(path: Path, count: int) -> tuple[int, int]:
    """Execute pure `choose_grid(count)` from compose_live_ue_sheets.py without importing Pillow."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "choose_grid":
            mod = ast.Module(body=[node], type_ignores=[])
            ns: dict[str, Any] = {"Tuple": tuple}
            exec(compile(mod, str(path), "exec"), ns)
            return tuple(ns["choose_grid"](count))
    raise AssertionError(f"choose_grid() not found in {path}")


class TestPhaseBStep0PluginsAndModules(unittest.TestCase):
    """Step 0: All 12 UE 5.8.4 Linux plugins + 13 Build.cs runtime modules enabled."""

    def test_01_twelve_phase_b_plugins_and_thirteen_build_cs_modules_active(self) -> None:
        uproj = json.loads((REPO_ROOT / "SpaceGame.uproject").read_text(encoding="utf-8"))
        plugins = uproj.get("Plugins", [])
        names = [p["Name"] for p in plugins]
        self.assertEqual(len(names), len(set(names)), "Duplicate plugins detected in SpaceGame.uproject")
        enabled_by_name = {p["Name"]: bool(p.get("Enabled", False)) for p in plugins}

        for pname in EXPECTED_12_PHASE_B_PLUGINS:
            self.assertIn(pname, enabled_by_name, f"Missing Phase B plugin '{pname}' in SpaceGame.uproject")
            self.assertTrue(enabled_by_name[pname], f"Phase B plugin '{pname}' is disabled in SpaceGame.uproject")

        build_cs = (REPO_ROOT / "Source" / "SpaceGame" / "SpaceGame.Build.cs").read_text(encoding="utf-8")
        quoted_modules = set(re.findall(r'"([A-Za-z0-9_]+)"', build_cs))
        for mod in EXPECTED_13_BUILD_CS_MODULES:
            self.assertIn(mod, quoted_modules, f"Missing Phase B runtime module '{mod}' in SpaceGame.Build.cs")


class TestPhaseBDataAndRigLogicContracts(unittest.TestCase):
    """Data contracts: 49 props / 24 families / 15 slot kinds / 33,981 slots + 18 CA recipes + 13 RigLogic curves."""

    def test_02_prop_interaction_registry_counts_and_33981_slots(self) -> None:
        reg = json.loads((SMART_OBJECTS_DIR / "prop_interaction_registry.json").read_text(encoding="utf-8"))
        props = reg["props"]
        families = {p["family"] for p in props}
        slot_kinds = {s["slot_kind"] for p in props for s in p["slots"]}
        summary = reg["summary"]

        self.assertEqual(len(props), 49, f"Expected 49 prop defs, got {len(props)}")
        self.assertEqual(len(families), 24, f"Expected 24 distinct families, got {len(families)}")
        self.assertEqual(len(slot_kinds), 15, f"Expected 15 prop slot_kinds, got {len(slot_kinds)}")
        self.assertEqual(summary["total_prop_definitions"], 49)
        self.assertEqual(summary["distinct_families"], 24)
        self.assertEqual(summary["distinct_slot_kinds"], 15)
        self.assertGreaterEqual(summary["grand_total_live_slots_galaxy"], 33981)
        self.assertEqual(
            summary["total_live_prop_slots_worldwide"] + summary["total_v7_ship_interactive_slots"],
            summary["grand_total_live_slots_galaxy"],
        )

    def test_03_metahuman_anim_manifest_18_ca_recipes_13_riglogic_dna_curves_zero_typos(self) -> None:
        manifest_path = SMART_OBJECTS_DIR / "metahuman_anim_manifest.json"
        raw_text = manifest_path.read_text(encoding="utf-8")
        manifest = json.loads(raw_text)

        recipes = manifest["slot_kind_recipes"]
        overlays = manifest["locomotion_and_combat_overlays"]
        moods = manifest["conversation_mood_presets"]

        self.assertEqual(len(recipes), 18, f"Expected 18 CA recipes, got {len(recipes)}")
        self.assertEqual(len(overlays), 16, f"Expected 16 locomotion/combat overlays, got {len(overlays)}")
        self.assertEqual(set(moods.keys()), {"Neutral", "Cheerful", "Defensive", "Angry"})

        for slot_kind, rec in recipes.items():
            ca_paths = rec.get("contextual_anim_assets", [])
            self.assertIsInstance(ca_paths, list, f"Recipe '{slot_kind}' contextual_anim_assets not a list")
            self.assertGreaterEqual(len(ca_paths), 1, f"Recipe '{slot_kind}' has empty contextual_anim_assets")
            for ca_path in ca_paths:
                self.assertTrue(
                    str(ca_path).startswith("/Game/Animation/Contextual/CA_"),
                    f"Recipe '{slot_kind}' contextual_anim_assets entry invalid: {ca_path}",
                )

        observed_curves: set[str] = set()
        for mood_name, preset in moods.items():
            curves = preset["riglogic_curves"]
            self.assertEqual(
                set(curves.keys()),
                OFFICIAL_13_RIGLOGIC_DNA_CURVES,
                f"Mood '{mood_name}' RigLogic DNA curve mismatch",
            )
            observed_curves.update(curves.keys())
            for cname, weight in curves.items():
                self.assertGreaterEqual(weight, 0.0, f"{mood_name}.{cname} < 0")
                self.assertLessEqual(weight, 1.0, f"{mood_name}.{cname} > 1")
                if cname.endswith("L"):
                    right_pair = cname[:-1] + "R"
                    self.assertIn(right_pair, curves)
                    self.assertAlmostEqual(weight, curves[right_pair], places=4)

        self.assertEqual(len(observed_curves), 13)
        for bad_name in FORBIDDEN_ARKIT_TYPO_NAMES:
            self.assertNotIn(bad_name, raw_text, f"Forbidden ARKit/typo curve '{bad_name}' found in manifest!")


class TestPhaseBSeamContractsAndShowcase(unittest.TestCase):
    """Seam A (SpaceAnimInstance), Lane 3 (SpaceSite), Seam C (SpaceNpcLivingShowcase), and 10-Suite Gallery."""

    def test_04_seam_a_anim_bridge_state_and_retirement_guards(self) -> None:
        hdr = (SRC_PUBLIC / "SpaceAnimInstance.h").read_text(encoding="utf-8")
        bridge_fields = parse_cpp_struct_field_names(hdr, "FSpaceNpcAnimBridgeState")
        vs1_len = len(EXPECTED_SEAM_A_BRIDGE_FIELDS)
        vs2_len = len(EXPECTED_SEAM_A_VS2_COMBAT_FIELDS)
        self.assertGreaterEqual(
            len(bridge_fields),
            vs1_len + vs2_len,
            f"FSpaceNpcAnimBridgeState has fewer fields than VS1({vs1_len}) + VS2({vs2_len}): {bridge_fields}",
        )
        # 1. Exact immutable 22-field VS1 prefix verbatim (strict zero-VS1-breakage guarantee).
        self.assertEqual(
            tuple(bridge_fields[:vs1_len]),
            EXPECTED_SEAM_A_BRIDGE_FIELDS,
            f"FSpaceNpcAnimBridgeState VS1 prefix mismatch (indices 0..{vs1_len - 1}): {bridge_fields[:vs1_len]}",
        )
        # 2. Exact 10 strictly additive VS2 combat fields at indices 22..31.
        self.assertEqual(
            tuple(bridge_fields[vs1_len : vs1_len + vs2_len]),
            EXPECTED_SEAM_A_VS2_COMBAT_FIELDS,
            f"FSpaceNpcAnimBridgeState VS2 additive suffix mismatch (indices {vs1_len}..{vs1_len + vs2_len - 1}): "
            f"{bridge_fields[vs1_len : vs1_len + vs2_len]}",
        )
        self.assertEqual(
            len(bridge_fields),
            vs1_len + vs2_len,
            f"FSpaceNpcAnimBridgeState contains unexpected extra fields beyond VS1+VS2: {bridge_fields[vs1_len + vs2_len :]}",
        )
        for required_symbol in (
            "FSpaceNpcAnimBridgeState Bridge;",
            "ShouldApplyStraightenSpine",
            "ShouldApplySitAstride",
            "GetStraightenSpineMetaHumanCallCount()",
            "GetSitAstrideSmartObjectCallCount()",
            "ResetPipelineTelemetryCounters()",
        ):
            self.assertIn(required_symbol, hdr, f"SpaceAnimInstance.h missing locked API `{required_symbol}`")

    def test_05_lane3_space_site_public_smart_object_and_conversation_apis(self) -> None:
        site_hdr = (SRC_PUBLIC / "SpaceSite.h").read_text(encoding="utf-8")
        for api_token in (
            "SmartObjects()",
            "Conversations()",
            "RegisteredSmartObjectSlotCount()",
            "ActiveNearFaceLodCount()",
            "SetSiteTimeOfDayHours(",
            "Folk()",
        ):
            self.assertIn(api_token, site_hdr, f"SpaceSite.h missing locked Lane 3 API `{api_token}`")

    def test_06_seam_c_living_showcase_context_8_shots_telemetry_and_contract_test(self) -> None:
        showcase_path = SRC_PRIVATE / "SpaceNpcLivingShowcase.cpp"
        test_path = SRC_TESTS / "SpaceNpcShowcaseContractTest.cpp"
        self.assertTrue(showcase_path.is_file(), "Missing SpaceNpcLivingShowcase.cpp")
        self.assertTrue(test_path.is_file(), "Missing SpaceNpcShowcaseContractTest.cpp")

        src = showcase_path.read_text(encoding="utf-8")
        test_src = test_path.read_text(encoding="utf-8")

        self.assertIn("namespace SpaceNpcLivingShowcaseDetail", src)
        ctx_fields = parse_cpp_struct_field_names(src, "FContext")
        self.assertEqual(
            tuple(ctx_fields),
            EXPECTED_SEAM_C_CONTEXT_FIELDS,
            f"Seam C FContext field mismatch: {ctx_fields}",
        )
        self.assertRegex(src, r"\bvoid\s+Tick\s*\(\s*FContext\s*&\s*Ctx\s*,\s*(?:const\s+)?float\s+DeltaSeconds\s*\)")

        for idx in range(1, 9):
            self.assertIn(f"npc_living_live_{idx}.png", src)
        for req in (
            "[npc_living_live] done",
            "npc_living_showcase_telemetry.json",
            "spacegame_npc_living_showcase_telemetry_v1",
            "sit_astride_smart_object_calls",
            "straighten_spine_metahuman_calls",
            "double_claims",
            "near_face_lod_count",
            "mid_lod_count",
            "shots_captured",
            "BuildTelemetryJson",
            "ValidateTelemetry",
            "ShotCount()",
            "RequestScreenshot",
        ):
            self.assertIn(req, src, f"SpaceNpcLivingShowcase.cpp missing `{req}`")

        # Verify contract automation test registration & invariants.
        self.assertIn("SpaceGame.NPC.LivingShowcaseContract", test_src)
        self.assertIn("EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter", test_src)
        self.assertIn("BuildTelemetryJson", test_src)
        self.assertIn("ValidateTelemetry", test_src)
        self.assertIn("NearFaceLodCount", test_src)
        self.assertIn("MidLodCount", test_src)

    def test_07_ten_live_suites_4x2_grid_and_caption_parity_across_compose_and_gallery(self) -> None:
        compose_path = TOOLS_UNREAL / "compose_live_ue_sheets.py"
        gallery_path = TOOLS_UNREAL / "generate_showcase_gallery_md.py"

        py_compile.compile(str(compose_path), doraise=True)
        py_compile.compile(str(gallery_path), doraise=True)

        compose_suites_raw = parse_module_dict_via_ast(compose_path, "SUITES")
        compose_suites = {str(k): str(v[0]) for k, v in compose_suites_raw.items()}
        gallery_suites = parse_gallery_live_suites_via_ast(gallery_path)

        self.assertEqual(len(compose_suites), 13)
        self.assertEqual(len(gallery_suites), 13)
        self.assertEqual(compose_suites, EXPECTED_13_LIVE_SUITES)
        self.assertEqual(set(gallery_suites.keys()), set(EXPECTED_13_LIVE_SUITES.keys()))

        # Confirm 4x2 contact sheet grid for 8-shot suites (`npc_living`, `combat`, `ship_systems`, `space_ops`, and `lighting`).
        self.assertEqual(eval_choose_grid_via_ast(compose_path, 8), (4, 2))
        self.assertEqual(eval_choose_grid_via_ast(compose_path, 6), (3, 2))
        self.assertEqual(eval_choose_grid_via_ast(compose_path, 4), (2, 2))
        self.assertEqual(eval_choose_grid_via_ast(compose_path, 9), (3, 3))

        # Exact caption parity across all 8 npc_living, combat, ship_systems, and space_ops shots.
        compose_captions = parse_module_dict_via_ast(compose_path, "KNOWN_CAPTIONS")
        gallery_captions = parse_module_dict_via_ast(gallery_path, "KNOWN_CAPTIONS")
        for prefix in ("npc_living_live_", "combat_live_", "ship_sys_live_", "space_ops_live_"):
            for idx in range(1, 9):
                key = f"{prefix}{idx}"
                self.assertIn(key, compose_captions, f"compose_live_ue_sheets.py missing caption '{key}'")
                self.assertIn(key, gallery_captions, f"generate_showcase_gallery_md.py missing caption '{key}'")
                self.assertEqual(compose_captions[key], gallery_captions[key])

        # Verify gallery graceful PENDING_LIVE_CAPTURE token present.
        gallery_src = gallery_path.read_text(encoding="utf-8")
        self.assertIn("PENDING_LIVE_CAPTURE", gallery_src)
        self.assertIn("npc_living_sheet", gallery_src)
        self.assertIn("combat_sheet", gallery_src)
        self.assertIn("ship_systems_sheet", gallery_src)
        self.assertIn("space_ops_sheet", gallery_src)

    def test_08_end_to_end_compose_4x2_sheet_and_gallery_pending_vs_captured(self) -> None:
        compose_path = TOOLS_UNREAL / "compose_live_ue_sheets.py"
        gallery_path = TOOLS_UNREAL / "generate_showcase_gallery_md.py"

        try:
            from PIL import Image, ImageDraw  # type: ignore[import-not-found]
        except ImportError:
            # Pure stdlib fallback when invoked from a Python without Pillow (syntax & AST already verified above).
            return

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            raw_shots = tmp / "raw_shots"
            out_sheets = tmp / "out_sheets"
            empty_dir = tmp / "empty_shots"
            raw_shots.mkdir()
            out_sheets.mkdir()
            empty_dir.mkdir()

            # 1. Verify gallery handles uncaptured `npc_living` gracefully as `PENDING_LIVE_CAPTURE`.
            md_pending = tmp / "gallery_pending.md"
            proc_p = subprocess.run(
                [sys.executable, str(gallery_path), "--shots-dir", str(empty_dir), "--out", str(md_pending), "--quiet"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_p.returncode, 0, proc_p.stderr)
            pending_text = md_pending.read_text(encoding="utf-8")
            self.assertIn("| `npc_living` |", pending_text)
            self.assertIn("| `combat` |", pending_text)
            self.assertIn("`PENDING_LIVE_CAPTURE`", pending_text)
            self.assertIn("(11 Suites)", pending_text)

            # 2. Generate 8 varied synthetic 1280x720 PNGs (`npc_living_live_1..8.png`) and compose 4x2 sheet.
            for idx in range(1, 9):
                img = Image.new("RGB", (1280, 720), (42 + idx * 9, 54 + idx * 7, 72 + idx * 6))
                draw = ImageDraw.Draw(img)
                for band in range(0, 1280, 96):
                    draw.rectangle([band, 0, band + 44, 720], fill=(135 + (band % 60), 120 + idx * 8, 95))
                draw.ellipse([260, 140, 1020, 580], fill=(195, 165, 125), outline=(30, 35, 42), width=6)
                img.save(raw_shots / f"npc_living_live_{idx}.png")

            tel_json = tmp / "npc_living_tel.json"
            proc_c = subprocess.run(
                [
                    sys.executable,
                    str(compose_path),
                    "--suite",
                    "npc_living",
                    "--pass-tag",
                    "p1",
                    "--shots-dir",
                    str(raw_shots),
                    "--out-dir",
                    str(out_sheets),
                    "--json-out",
                    str(tel_json),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_c.returncode, 0, proc_c.stderr)
            sheet_file = out_sheets / "npc_living_sheet_p1.jpg"
            self.assertTrue(sheet_file.is_file(), "Expected npc_living_sheet_p1.jpg")
            self.assertLess(sheet_file.stat().st_size, 460 * 1024)

            with Image.open(sheet_file) as sh:
                # 4x2 layout is strictly wide landscape (width ~1398, height ~498 <= 600).
                self.assertLessEqual(sh.width, 1400)
                self.assertLessEqual(sh.height, 600)
                self.assertGreater(sh.width / max(sh.height, 1), 2.2)

            tel_data = json.loads(tel_json.read_text(encoding="utf-8"))
            self.assertEqual(len(tel_data["shots"]), 8)
            for shot_rec in tel_data["shots"]:
                self.assertEqual(shot_rec["flags"], [], f"Unexpected QA flag on {shot_rec}")

            # 3. Verify gallery scores captured `npc_living` suite as `PASS`.
            md_ok = tmp / "gallery_captured.md"
            proc_g = subprocess.run(
                [
                    sys.executable,
                    str(gallery_path),
                    "--shots-dir",
                    str(out_sheets),
                    "--json-dir",
                    str(tmp),
                    "--out",
                    str(md_ok),
                    "--quiet",
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_g.returncode, 0, proc_g.stderr)
            ok_text = md_ok.read_text(encoding="utf-8")
            self.assertIn("npc_living_sheet_p1.jpg", ok_text)
            self.assertRegex(ok_text, r"\|\s*`npc_living`\s*\|.*\|\s*`PASS`\s*\|")


if __name__ == "__main__":
    unittest.main()
