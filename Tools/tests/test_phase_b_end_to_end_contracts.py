#!/usr/bin/env python3
"""Phase B Vertical Slice 1 End-to-End Cross-Contract Verification Suite.

`Tools/tests/test_phase_b_end_to_end_contracts.py`

Independently cross-checks ALL FOUR Phase B Vertical Slice 1 artifacts together
(read-only across JSON data + C++ headers & implementations) to guarantee 100.0%
1:1 parity across every `slot_kind`, every prop `family`, every mood enum &
RigLogic curve (`Neutral`, `Cheerful`, `Defensive`, `Angry`), every locomotion
overlay (`16/16`), and every NPC role (`14/14`):

  1. `Content/Animation/SmartObjects/prop_interaction_registry.json`
  2. `Content/Animation/SmartObjects/metahuman_anim_manifest.json`
  3. `Source/SpaceGame/Public/SpaceSmartObjectRegistry.h` (+ `.cpp` string/curve parity)
  4. `Source/SpaceGame/Public/SpaceNpcSchedule.h` (+ `.cpp` FName/switch parity)

Pure offline CPU verification (< 0.2 s, zero UE runtime or network dependency).

Usage:
    python3 -m unittest Tools/tests/test_phase_b_end_to_end_contracts.py -v
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
MANIFEST_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
REGISTRY_HEADER = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceSmartObjectRegistry.h"
REGISTRY_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSmartObjectRegistry.cpp"
SCHEDULE_HEADER = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceNpcSchedule.h"
SCHEDULE_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcSchedule.cpp"

CANONICAL_MOODS: tuple[str, ...] = ("Neutral", "Cheerful", "Defensive", "Angry")
MANIFEST_FORWARD_COMPAT_RECIPES: frozenset[str] = frozenset({"sit_turret_gunner"})
VS2_ADDITIVE_SLOT_KINDS: frozenset[str] = frozenset({
    "combat_cover_low",
    "combat_cover_high",
    "sit_turret_gunner",
})
MANIFEST_STATION_FAMILY_ALIASES: frozenset[str] = frozenset({
    "bunk_bed",
    "ship_pilot_seat",
    "ship_engineering_seat",
    "ship_turret_seat",
})


def _extract_brace_block(source: str, anchor_pattern: str) -> str:
    """Extracts the balanced `{ ... }` body immediately following `anchor_pattern`."""
    m = re.search(anchor_pattern, source)
    if not m:
        raise AssertionError(f"Could not find block matching pattern: {anchor_pattern}")
    brace_start = source.find("{", m.end() - 1)
    if brace_start < 0:
        raise AssertionError(f"No opening '{{' found after pattern: {anchor_pattern}")
    depth = 0
    for idx in range(brace_start, len(source)):
        ch = source[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return source[brace_start + 1 : idx]
    raise AssertionError(f"Unbalanced braces for pattern: {anchor_pattern}")


def _parse_enum_class_values(header_text: str, enum_name: str, *, drop_count: bool = True) -> list[str]:
    """Parses ordered enumerator names from `enum class <enum_name> : uint8 { ... };`."""
    body = _extract_brace_block(header_text, rf"\benum\s+class\s+{re.escape(enum_name)}\b[^{{]*\{{")
    # Strip C++ single-line and block comments before splitting entries.
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.DOTALL)
    body = re.sub(r"//[^\n]*", "", body)
    values: list[str] = []
    for raw_entry in body.split(","):
        entry = raw_entry.strip()
        if not entry:
            continue
        name = re.split(r"[\s=]", entry, maxsplit=1)[0].strip()
        if not name:
            continue
        if drop_count and name == "Count":
            continue
        values.append(name)
    return values


def _pascal_to_snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


class TestPhaseBEndToEndContracts(unittest.TestCase):
    """Cross-contract parity gate spanning JSON registries, animation manifest, and C++ headers."""

    registry: dict[str, Any]
    manifest: dict[str, Any]
    reg_h: str
    reg_cpp: str
    sched_h: str
    sched_cpp: str

    @classmethod
    def setUpClass(cls) -> None:
        for path in (
            REGISTRY_JSON,
            MANIFEST_JSON,
            REGISTRY_HEADER,
            REGISTRY_CPP,
            SCHEDULE_HEADER,
            SCHEDULE_CPP,
        ):
            if not path.is_file():
                raise FileNotFoundError(f"Missing required Phase B artifact: {path}")

        cls.registry = json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
        cls.reg_h = REGISTRY_HEADER.read_text(encoding="utf-8")
        cls.reg_cpp = REGISTRY_CPP.read_text(encoding="utf-8")
        cls.sched_h = SCHEDULE_HEADER.read_text(encoding="utf-8")
        cls.sched_cpp = SCHEDULE_CPP.read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 1. Slot Kind 1:1 Parity across ALL 4 artifacts (15 prop + 2 ship = 17)
    # ------------------------------------------------------------------
    def test_01_slot_kind_four_way_parity(self) -> None:
        # (A) prop_interaction_registry.json: 15 prop slot_kinds + 2 ship-only = 17
        prop_slot_kinds: set[str] = {
            slot["slot_kind"]
            for prop in self.registry["props"]
            for slot in prop["slots"]
        }
        ship_slot_kinds: set[str] = {
            tpl["slot_kind"]
            for tpl in self.registry["ship_station_bindings"]["slot_templates"].values()
        }
        all_registry_slot_kinds = prop_slot_kinds | ship_slot_kinds

        self.assertEqual(len(prop_slot_kinds), 15, f"Expected 15 prop slot_kinds, got {sorted(prop_slot_kinds)}")
        self.assertEqual(
            self.registry["summary"]["distinct_slot_kinds"],
            len(prop_slot_kinds),
            "summary.distinct_slot_kinds does not match actual prop slot_kinds count",
        )
        self.assertEqual(
            ship_slot_kinds - prop_slot_kinds,
            {"sit_pilot_helm", "sit_engineering_chair"},
            "Unexpected ship-only slot_kinds in ship_station_bindings.slot_templates",
        )
        self.assertEqual(len(all_registry_slot_kinds), 17)

        # (B) metahuman_anim_manifest.json: 100% 1:1 coverage of all 17 + forward-compat sit_turret_gunner
        recipes = self.manifest["slot_kind_recipes"]
        manifest_slot_kinds = set(recipes.keys())
        missing_in_manifest = sorted(all_registry_slot_kinds - manifest_slot_kinds)
        self.assertEqual(missing_in_manifest, [], f"Manifest missing slot_kinds: {missing_in_manifest}")

        extra_in_manifest = manifest_slot_kinds - all_registry_slot_kinds
        self.assertEqual(
            extra_in_manifest,
            set(MANIFEST_FORWARD_COMPAT_RECIPES),
            f"Unexpected extra recipes in manifest: {sorted(extra_in_manifest)}",
        )
        for key, rec in recipes.items():
            self.assertEqual(rec.get("slot_kind"), key, f"Recipe key/field mismatch for '{key}'")

        # (C) SpaceSmartObjectRegistry.h: ESpaceSmartSlotKind single-bit flags 0..19 -> exact 17 VS1 + 3 VS2 = 20
        ns_body = _extract_brace_block(self.reg_h, r"\bnamespace\s+ESpaceSmartSlotKind\b[^{]*\{")
        flag_matches = re.findall(
            r"inline\s+constexpr\s+uint32\s+(\w+)\s*=\s*1u\s*<<\s*(\d+)\s*;\s*//\s*([a-z0-9_]+)",
            ns_body,
        )
        self.assertEqual(len(flag_matches), 20, f"Expected 20 ESpaceSmartSlotKind flags (17 VS1 + 3 VS2), got {len(flag_matches)}")

        bit_indices = [int(bit) for _, bit, _ in flag_matches]
        self.assertEqual(bit_indices, list(range(20)), f"Bit indices must be contiguous 0..19, got {bit_indices}")

        header_flag_pascal_to_snake: dict[str, str] = {}
        vs1_header_flag_pascal_to_snake: dict[str, str] = {}
        vs2_header_flag_snakes: set[str] = set()
        for pascal_name, bit_str, comment_snake in flag_matches:
            self.assertEqual(
                _pascal_to_snake(pascal_name),
                comment_snake,
                f"ESpaceSmartSlotKind::{pascal_name} does not match comment '{comment_snake}'",
            )
            header_flag_pascal_to_snake[pascal_name] = comment_snake
            if int(bit_str) < 17:
                vs1_header_flag_pascal_to_snake[pascal_name] = comment_snake
            else:
                vs2_header_flag_snakes.add(comment_snake)

        self.assertEqual(
            set(vs1_header_flag_pascal_to_snake.values()),
            all_registry_slot_kinds,
            "ESpaceSmartSlotKind VS1 bits 0..16 out of sync with prop_interaction_registry.json",
        )
        self.assertEqual(
            vs2_header_flag_snakes,
            set(VS2_ADDITIVE_SLOT_KINDS),
            "ESpaceSmartSlotKind VS2 additive bits 17..19 out of sync with VS2 contract",
        )

        # Also verify SpaceSmartObjectRegistry.cpp SlotKindFromString() handles all 20/20 identically
        cpp_slot_body = _extract_brace_block(
            self.reg_cpp,
            r"FSpaceSmartObjectRegistry::SlotKindFromString\([^)]*\)\s*\{",
        )
        cpp_slot_pairs = re.findall(
            r'TEXT\("([a-z0-9_]+)"\)\)\s*return\s+ESpaceSmartSlotKind::(\w+)\s*;',
            cpp_slot_body,
        )
        self.assertEqual(len(cpp_slot_pairs), 20, "SlotKindFromString must map all 20 slot_kinds (17 VS1 + 3 VS2)")
        cpp_slot_map = {s: p for s, p in cpp_slot_pairs}
        self.assertEqual(set(cpp_slot_map.keys()), all_registry_slot_kinds | VS2_ADDITIVE_SLOT_KINDS)
        for snake_name, pascal_name in cpp_slot_map.items():
            self.assertEqual(
                header_flag_pascal_to_snake.get(pascal_name),
                snake_name,
                f"SlotKindFromString mismatch: '{snake_name}' -> ESpaceSmartSlotKind::{pascal_name}",
            )

        # (D) SpaceNpcSchedule.h: SpaceNpcSlotIds slot_kind accessors -> exact 17/17
        sched_ns_h = _extract_brace_block(self.sched_h, r"\bnamespace\s+SpaceNpcSlotIds\b[^{]*\{")
        sched_slot_decls = re.findall(
            r'SPACEGAME_API\s+FName\s+(?!Family)(\w+)\(\)\s*;\s*//\s*"([a-z0-9_]+)"',
            sched_ns_h,
        )
        self.assertEqual(
            len(sched_slot_decls),
            17,
            f"Expected 17 SpaceNpcSlotIds slot_kind accessors, got {len(sched_slot_decls)}",
        )
        sched_slot_h_map = dict(sched_slot_decls)
        self.assertEqual(
            set(sched_slot_h_map.values()),
            all_registry_slot_kinds,
            "SpaceNpcSlotIds slot_kind declarations out of sync with prop_interaction_registry.json",
        )
        # Verify identical PascalCase naming between ESpaceSmartSlotKind VS1 bits 0..16 and SpaceNpcSlotIds
        self.assertEqual(
            sched_slot_h_map,
            vs1_header_flag_pascal_to_snake,
            "SpaceNpcSlotIds and ESpaceSmartSlotKind VS1 PascalCase->snake_case mappings diverged",
        )

        # Verify SpaceNpcSchedule.cpp implementations + AllPropSlotKinds() (15) + AllSlotKinds() (17)
        sched_ns_cpp = _extract_brace_block(self.sched_cpp, r"\bnamespace\s+SpaceNpcSlotIds\b[^{]*\{")
        cpp_fn_literals = dict(
            re.findall(
                r'FName\s+(\w+)\(\)\s*\{\s*static\s+const\s+FName\s+V\(TEXT\("([a-z0-9_]+)"\)\)\s*;\s*return\s+V;\s*\}',
                sched_ns_cpp,
            )
        )
        for fn_name, expected_literal in sched_slot_h_map.items():
            self.assertEqual(
                cpp_fn_literals.get(fn_name),
                expected_literal,
                f"SpaceNpcSlotIds::{fn_name}() in .cpp does not return '{expected_literal}'",
            )

        all_prop_kinds_body = _extract_brace_block(sched_ns_cpp, r"AllPropSlotKinds\(\)\s*\{")
        all_prop_kinds_fns = re.findall(r"\b([A-Z]\w+)\(\)", all_prop_kinds_body)
        self.assertEqual(
            {cpp_fn_literals[fn] for fn in all_prop_kinds_fns},
            prop_slot_kinds,
            "SpaceNpcSlotIds::AllPropSlotKinds() out of sync with the 15 prop slot_kinds",
        )

        all_kinds_body = _extract_brace_block(sched_ns_cpp, r"AllSlotKinds\(\)\s*\{")
        all_kinds_fns = re.findall(r"\b([A-Z]\w+)\(\)", all_kinds_body)
        self.assertEqual(
            {cpp_fn_literals[fn] for fn in all_kinds_fns},
            all_registry_slot_kinds,
            "SpaceNpcSlotIds::AllSlotKinds() out of sync with all 17 canonical slot_kinds",
        )

    # ------------------------------------------------------------------
    # 2. Prop Family 1:1 Parity (24/24 across JSON + manifest + C++)
    # ------------------------------------------------------------------
    def test_02_prop_family_four_way_parity(self) -> None:
        # (A) prop_interaction_registry.json: 24 distinct families
        reg_family_to_kinds: dict[str, set[str]] = {}
        for prop in self.registry["props"]:
            fam = prop["family"]
            reg_family_to_kinds.setdefault(fam, set()).update(
                slot["slot_kind"] for slot in prop["slots"]
            )
        reg_families = set(reg_family_to_kinds.keys())
        summary_families = set(self.registry["summary"]["live_slots_by_family"].keys())

        self.assertEqual(len(reg_families), 24, f"Expected 24 prop families, got {len(reg_families)}")
        self.assertEqual(self.registry["summary"]["distinct_families"], 24)
        self.assertEqual(reg_families, summary_families, "props[].family != summary.live_slots_by_family keys")

        # (B) metahuman_anim_manifest.json: prop_family_to_slot_kinds + slot_kind_recipes[].prop_families
        manifest_fam_map: dict[str, list[str]] = self.manifest["prop_family_to_slot_kinds"]
        manifest_families = set(manifest_fam_map.keys())
        self.assertEqual(
            sorted(reg_families - manifest_families),
            [],
            "Manifest prop_family_to_slot_kinds missing registry families",
        )
        self.assertEqual(
            manifest_families - reg_families,
            set(MANIFEST_STATION_FAMILY_ALIASES),
            f"Unexpected extra families in manifest prop_family_to_slot_kinds: {sorted(manifest_families - reg_families)}",
        )

        # Every registry family's slot_kinds must match manifest prop_family_to_slot_kinds 1:1
        # AND appear inside the corresponding recipe's `prop_families` list!
        recipes = self.manifest["slot_kind_recipes"]
        for fam, expected_kinds in sorted(reg_family_to_kinds.items()):
            manifest_kinds = set(manifest_fam_map[fam])
            self.assertEqual(
                manifest_kinds,
                expected_kinds,
                f"Manifest prop_family_to_slot_kinds['{fam}']={sorted(manifest_kinds)} != registry {sorted(expected_kinds)}",
            )
            for sk in expected_kinds:
                self.assertIn(
                    fam,
                    recipes[sk]["prop_families"],
                    f"Recipe '{sk}'.prop_families missing registry family '{fam}'",
                )

        # (C) SpaceNpcSchedule.h: SpaceNpcSlotIds::Family*() -> exact 24/24
        sched_ns_h = _extract_brace_block(self.sched_h, r"\bnamespace\s+SpaceNpcSlotIds\b[^{]*\{")
        family_decls = re.findall(
            r'SPACEGAME_API\s+FName\s+(Family\w+)\(\)\s*;\s*//\s*"([a-z0-9_]+)"',
            sched_ns_h,
        )
        self.assertEqual(len(family_decls), 24, f"Expected 24 Family*() declarations, got {len(family_decls)}")
        family_h_map = dict(family_decls)
        self.assertEqual(
            set(family_h_map.values()),
            reg_families,
            "SpaceNpcSlotIds::Family*() declarations out of sync with prop_interaction_registry.json",
        )
        for fn_name, snake_fam in family_h_map.items():
            self.assertEqual(
                _pascal_to_snake(fn_name.removeprefix("Family")),
                snake_fam,
                f"SpaceNpcSlotIds::{fn_name}() does not match comment '{snake_fam}'",
            )

        # (D) SpaceNpcSchedule.cpp: Family*() string literals, AllPropFamilies() (24/24), SlotKindForPropFamily()
        sched_ns_cpp = _extract_brace_block(self.sched_cpp, r"\bnamespace\s+SpaceNpcSlotIds\b[^{]*\{")
        cpp_fn_literals = dict(
            re.findall(
                r'FName\s+(\w+)\(\)\s*\{\s*static\s+const\s+FName\s+V\(TEXT\("([a-z0-9_]+)"\)\)\s*;\s*return\s+V;\s*\}',
                sched_ns_cpp,
            )
        )
        for fn_name, expected_fam in family_h_map.items():
            self.assertEqual(
                cpp_fn_literals.get(fn_name),
                expected_fam,
                f"SpaceNpcSlotIds::{fn_name}() in .cpp does not return '{expected_fam}'",
            )

        all_fam_body = _extract_brace_block(sched_ns_cpp, r"AllPropFamilies\(\)\s*\{")
        all_fam_fns = re.findall(r"\b(Family\w+)\(\)", all_fam_body)
        self.assertEqual(
            {cpp_fn_literals[fn] for fn in all_fam_fns},
            reg_families,
            "SpaceNpcSlotIds::AllPropFamilies() out of sync with the 24 prop families",
        )

        # Every family handled in SlotKindForPropFamily() must map strictly to slot_kinds valid for that family in JSON
        map_body = _extract_brace_block(sched_ns_cpp, r"SlotKindForPropFamily\([^)]*\)\s*\{")
        handled_families: set[str] = set()
        for fam_fn, ret_expr in re.findall(
            r"if\s*\(\s*InFamily\s*==\s*(Family\w+)\(\)\s*\)\s*return\s+([^;]+);",
            map_body,
        ):
            fam_str = cpp_fn_literals[fam_fn]
            handled_families.add(fam_str)
            returned_kind_fns = re.findall(r"\b([A-Z]\w+)\(\)", ret_expr)
            self.assertGreaterEqual(len(returned_kind_fns), 1, f"Empty return for {fam_fn}")
            for kfn in returned_kind_fns:
                kind_str = cpp_fn_literals[kfn]
                self.assertIn(
                    kind_str,
                    reg_family_to_kinds[fam_str],
                    f"SlotKindForPropFamily('{fam_str}') returns '{kind_str}', not in registry {sorted(reg_family_to_kinds[fam_str])}",
                )
        self.assertEqual(
            handled_families,
            reg_families,
            f"SlotKindForPropFamily() missing families: {sorted(reg_families - handled_families)}",
        )

    # ------------------------------------------------------------------
    # 3. Mood Enum & RigLogic Curve 1:1 Parity (4/4 moods x 11 curves)
    # ------------------------------------------------------------------
    def test_03_mood_enum_and_riglogic_curve_parity(self) -> None:
        # (A) C++ header enums: ESpaceNpcMood == ESpaceConversationMood in exact order
        reg_moods = tuple(_parse_enum_class_values(self.reg_h, "ESpaceNpcMood", drop_count=True))
        conv_moods = tuple(_parse_enum_class_values(self.sched_h, "ESpaceConversationMood", drop_count=True))
        self.assertEqual(reg_moods, CANONICAL_MOODS, f"ESpaceNpcMood mismatch: {reg_moods}")
        self.assertEqual(conv_moods, CANONICAL_MOODS, f"ESpaceConversationMood mismatch: {conv_moods}")

        # (B) metahuman_anim_manifest.json conversation_mood_presets keys & cpp_enum
        presets = self.manifest["conversation_mood_presets"]
        self.assertEqual(tuple(presets.keys()), CANONICAL_MOODS, "Manifest mood preset order/keys mismatch")
        for mood in CANONICAL_MOODS:
            self.assertEqual(presets[mood]["mood"], mood)
            self.assertEqual(presets[mood]["cpp_enum"], f"ESpaceNpcMood::{mood}")

        # (C) prop_interaction_registry.json supported_moods & manifest slot_kind_recipes conversation_moods
        canonical_set = set(CANONICAL_MOODS)
        seen_reg_moods: set[str] = set()
        for prop in self.registry["props"]:
            for slot in prop["slots"]:
                sm = slot.get("supported_moods", [])
                self.assertGreaterEqual(len(sm), 1, f"{prop['part_id']}.{slot['slot_name']} empty supported_moods")
                unknown = set(sm) - canonical_set
                self.assertEqual(unknown, set(), f"{prop['part_id']}.{slot['slot_name']} unknown moods: {unknown}")
                seen_reg_moods.update(sm)
        self.assertEqual(seen_reg_moods, canonical_set, "Registry supported_moods do not cover all 4 moods")

        seen_manifest_moods: set[str] = set()
        for sk, rec in self.manifest["slot_kind_recipes"].items():
            cm = rec.get("conversation_moods", [])
            self.assertGreaterEqual(len(cm), 1, f"Recipe '{sk}' empty conversation_moods")
            unknown = set(cm) - canonical_set
            self.assertEqual(unknown, set(), f"Recipe '{sk}' unknown conversation_moods: {unknown}")
            seen_manifest_moods.update(cm)
        self.assertEqual(seen_manifest_moods, canonical_set, "Manifest recipe conversation_moods do not cover all 4 moods")

        # (D) FSpaceNpcMoodCurves struct fields <-> manifest summary_curves + posture_targets (11/11)
        curves_struct = _extract_brace_block(self.reg_h, r"\bstruct\s+SPACEGAME_API\s+FSpaceNpcMoodCurves\b[^{]*\{")
        cpp_float_fields = re.findall(r"\bfloat\s+(\w+)\s*=", curves_struct)
        self.assertEqual(len(cpp_float_fields), 11, f"Expected 11 FSpaceNpcMoodCurves float fields, got {cpp_float_fields}")

        expected_json_field_map = {
            "MouthSmile": ("summary_curves", "mouth_smile"),
            "MouthFrown": ("summary_curves", "mouth_frown"),
            "BrowRaise": ("summary_curves", "brow_raise"),
            "BrowFurrow": ("summary_curves", "brow_furrow"),
            "EyeSquint": ("summary_curves", "eye_squint"),
            "JawClench": ("summary_curves", "jaw_clench"),
            "ArmCrossWeight": ("summary_curves", "arm_cross_weight"),
            "GestureEnergy": ("summary_curves", "gesture_energy"),
            "HeadTiltDeg": ("posture_targets", "head_tilt_deg"),
            "SpineLeanDeg": ("posture_targets", "spine_lean_deg"),
            "BlinkRateScale": ("posture_targets", "blink_rate_scale"),
        }
        self.assertEqual(set(cpp_float_fields), set(expected_json_field_map.keys()))

        # (E) Exact numeric parity (4 moods x 11 curves = 44 floats) between GetMoodCurves() .cpp and manifest JSON
        get_mood_body = _extract_brace_block(
            self.reg_cpp,
            r"FSpaceSmartObjectRegistry::GetMoodCurves\([^)]*\)\s*\{",
        )
        case_blocks = re.findall(
            r"case\s+ESpaceNpcMood::(\w+)\s*:(.*?)break\s*;",
            get_mood_body,
            flags=re.DOTALL,
        )
        self.assertEqual({m for m, _ in case_blocks}, canonical_set, "GetMoodCurves missing mood switch cases")
        for mood_name, block in case_blocks:
            assigned = {
                fld: float(val)
                for fld, val in re.findall(r"Curves\.(\w+)\s*=\s*(-?[0-9]+(?:\.[0-9]+)?)f\s*;", block)
            }
            self.assertEqual(
                set(assigned.keys()),
                set(expected_json_field_map.keys()),
                f"GetMoodCurves({mood_name}) did not assign all 11 fields",
            )
            for cpp_field, (section, json_key) in expected_json_field_map.items():
                json_val = float(presets[mood_name][section][json_key])
                self.assertAlmostEqual(
                    assigned[cpp_field],
                    json_val,
                    places=5,
                    msg=f"Mood curve drift for {mood_name}.{cpp_field}: C++={assigned[cpp_field]} vs JSON={json_val}",
                )

        # (F) String parsers in both .cpp files handle all 4/4 moods
        reg_mood_from = _extract_brace_block(self.reg_cpp, r"FSpaceSmartObjectRegistry::MoodFromString\([^)]*\)\s*\{")
        reg_mood_lits = set(re.findall(r'TEXT\("([a-z]+)"\)', reg_mood_from))
        self.assertEqual(reg_mood_lits, {m.lower() for m in CANONICAL_MOODS})

        sched_mood_to = _extract_brace_block(self.sched_cpp, r"FSpaceConversationDirector::MoodToName\([^)]*\)\s*\{")
        sched_mood_to_lits = set(re.findall(r'TEXT\("([A-Za-z]+)"\)', sched_mood_to))
        self.assertEqual(sched_mood_to_lits, canonical_set)

        sched_mood_from = _extract_brace_block(self.sched_cpp, r"FSpaceConversationDirector::MoodFromName\([^)]*\)\s*\{")
        sched_mood_from_lits = set(re.findall(r'TEXT\("([a-z]+)"\)', sched_mood_from))
        self.assertEqual(sched_mood_from_lits, {m.lower() for m in CANONICAL_MOODS})

    # ------------------------------------------------------------------
    # 4. Locomotion Overlay 1:1 Parity (16/16 C++ <-> Manifest)
    # ------------------------------------------------------------------
    def test_04_locomotion_overlay_sixteen_way_parity(self) -> None:
        cpp_overlays = _parse_enum_class_values(self.sched_h, "ESpaceLocomotionOverlay", drop_count=True)
        manifest_overlays = self.manifest["locomotion_and_combat_overlays"]
        manifest_overlay_ids = [o["overlay_id"] for o in manifest_overlays]

        self.assertEqual(len(cpp_overlays), 16, f"Expected 16 ESpaceLocomotionOverlay values, got {len(cpp_overlays)}")
        self.assertEqual(len(manifest_overlay_ids), 16, f"Expected 16 manifest overlays, got {len(manifest_overlay_ids)}")
        self.assertEqual(
            cpp_overlays,
            manifest_overlay_ids,
            "ESpaceLocomotionOverlay order/names in SpaceNpcSchedule.h != metahuman_anim_manifest.json",
        )

        # Every slot_kind_recipe upper_body_overlay must be None or a valid ESpaceLocomotionOverlay
        overlay_set = set(cpp_overlays)
        for sk, rec in self.manifest["slot_kind_recipes"].items():
            ub = rec.get("upper_body_overlay")
            if ub is not None:
                self.assertIn(
                    ub,
                    overlay_set,
                    f"Recipe '{sk}' upper_body_overlay='{ub}' is not in ESpaceLocomotionOverlay",
                )

        # Verify GetLocomotionLayerSpec() in SpaceNpcSchedule.cpp explicitly handles all 16/16 cases
        # and agrees on seated vs stationary speed == 0.0
        layer_spec_body = _extract_brace_block(
            self.sched_cpp,
            r"FSpaceNpcDailySchedule::GetLocomotionLayerSpec\([^)]*\)\s*\{",
        )
        case_blocks = dict(
            re.findall(
                r"case\s+ESpaceLocomotionOverlay::(\w+)\s*:(.*?)break\s*;",
                layer_spec_body,
                flags=re.DOTALL,
            )
        )
        self.assertEqual(
            set(case_blocks.keys()),
            overlay_set,
            f"GetLocomotionLayerSpec() missing overlay cases: {sorted(overlay_set - set(case_blocks.keys()))}",
        )

        for ov in manifest_overlays:
            oid = ov["overlay_id"]
            block = case_blocks[oid]
            if ov["category"] == "seated_interaction":
                self.assertEqual(ov["target_speed_mps"], [0.0, 0.0], f"Seated overlay {oid} must have 0 target speed")
                self.assertIn("Spec.bIsSeated = true;", block, f"C++ GetLocomotionLayerSpec({oid}) missing bIsSeated=true")
                self.assertIn("Spec.MaxSpeedCmPerSec = 0.0f;", block, f"C++ GetLocomotionLayerSpec({oid}) must zero speed")
            elif ov["category"] == "standing_interaction":
                self.assertEqual(ov["target_speed_mps"], [0.0, 0.0], f"Standing interaction {oid} must have 0 speed")
                self.assertIn("Spec.bIsStationaryInteraction = true;", block)
                self.assertIn("Spec.MaxSpeedCmPerSec = 0.0f;", block)

    # ------------------------------------------------------------------
    # 5. NPC Role (14/14) & Schedule Slot-ID Reference Integrity
    # ------------------------------------------------------------------
    def test_05_npc_role_and_schedule_reference_integrity(self) -> None:
        roles = _parse_enum_class_values(self.sched_h, "ESpaceNpcRole", drop_count=True)
        self.assertEqual(len(roles), 14, f"Expected 14 ESpaceNpcRole values, got {len(roles)}: {roles}")
        role_set = set(roles)

        # Verify GetRoleRegion(), RoleToName(), and GetRoleScheduleTable() cover all 14/14 roles
        for fn_label, pattern in (
            ("GetRoleScheduleTable", r"GetRoleScheduleTable\([^)]*\)\s*\{"),
            ("GetRoleRegion", r"FSpaceNpcDailySchedule::GetRoleRegion\([^)]*\)\s*\{"),
            ("RoleToName", r"FSpaceNpcDailySchedule::RoleToName\([^)]*\)\s*\{"),
        ):
            body = _extract_brace_block(self.sched_cpp, pattern)
            handled = set(re.findall(r"case\s+ESpaceNpcRole::(\w+)\s*:", body))
            self.assertEqual(
                handled,
                role_set,
                f"{fn_label}() missing ESpaceNpcRole cases: {sorted(role_set - handled)}",
            )

        # Verify every SpaceNpcSlotIds::X() reference in SpaceNpcSchedule.cpp is declared in SpaceNpcSchedule.h
        sched_ns_h = _extract_brace_block(self.sched_h, r"\bnamespace\s+SpaceNpcSlotIds\b[^{]*\{")
        declared_fns = set(re.findall(r"SPACEGAME_API\s+(?:const\s+TArray<FName>&|FName|bool)\s+(\w+)\s*\(", sched_ns_h))
        referenced_fns = set(re.findall(r"SpaceNpcSlotIds::(\w+)\s*\(", self.sched_cpp))
        undeclared = sorted(referenced_fns - declared_fns)
        self.assertEqual(undeclared, [], f"SpaceNpcSchedule.cpp calls undeclared SpaceNpcSlotIds::*: {undeclared}")

    # ------------------------------------------------------------------
    # 6. Cross-File Paths, Contextual Anim Parity & Registry Rollups
    # ------------------------------------------------------------------
    def test_06_contextual_anim_and_registry_cross_links(self) -> None:
        # Manifest source_registry & C++ ResolveDefaultRegistryPath() point to the exact same JSON
        self.assertEqual(
            self.manifest.get("source_registry"),
            "Content/Animation/SmartObjects/prop_interaction_registry.json",
        )
        default_path_body = _extract_brace_block(
            self.reg_cpp,
            r"FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath\(\)\s*\{",
        )
        for segment in ("Animation", "SmartObjects", "prop_interaction_registry.json"):
            self.assertIn(f'TEXT("{segment}")', default_path_body)

        # Every contextual_anim in prop_interaction_registry.json (props + ships) must exist in manifest recipe
        recipes = self.manifest["slot_kind_recipes"]
        allowed_ik = set(self.manifest["allowed_hand_ik_modes"])
        for prop in self.registry["props"]:
            for slot in prop["slots"]:
                sk = slot["slot_kind"]
                ca = slot["contextual_anim"]
                self.assertIn(
                    ca,
                    recipes[sk]["contextual_anim_assets"],
                    f"{prop['part_id']}.{slot['slot_name']} contextual_anim '{ca}' missing from manifest recipe '{sk}'",
                )
        for role_name, tpl in self.registry["ship_station_bindings"]["slot_templates"].items():
            sk = tpl["slot_kind"]
            ca = tpl["contextual_anim"]
            self.assertIn(
                ca,
                recipes[sk]["contextual_anim_assets"],
                f"ship_station_bindings.{role_name} contextual_anim '{ca}' missing from manifest recipe '{sk}'",
            )

        for sk, rec in recipes.items():
            self.assertIn(rec["hand_ik_mode"], allowed_ik, f"Recipe '{sk}' uses invalid hand_ik_mode")

        # Independently verify summary rollups match props[] + ship_station_bindings.ships
        props = self.registry["props"]
        summary = self.registry["summary"]
        modular_count = sum(1 for p in props if not p["part_id"].startswith("arch_"))
        arch_count = sum(1 for p in props if p["part_id"].startswith("arch_"))
        total_instances = sum(p["world_instances"]["total_instances"] for p in props)
        total_prop_slots = sum(p["world_instances"]["total_live_slots"] for p in props)
        ships = self.registry["ship_station_bindings"]["ships"]
        total_ship_slots = sum(s["total_slots"] for s in ships.values())

        self.assertEqual(len(props), summary["total_prop_definitions"])
        self.assertEqual(modular_count, summary["modular_glb_definitions"])
        self.assertEqual(arch_count, summary["arch_ensemble_definitions"])
        self.assertEqual(total_instances, summary["total_world_prop_instances_covered"])
        self.assertEqual(total_prop_slots, summary["total_live_prop_slots_worldwide"])
        self.assertEqual(len(ships), 8, "Expected all 8 V7 hero ships in ship_station_bindings.ships")
        self.assertEqual(total_ship_slots, summary["total_v7_ship_interactive_slots"])
        self.assertEqual(total_prop_slots + total_ship_slots, summary["grand_total_live_slots_galaxy"])


if __name__ == "__main__":
    unittest.main()
