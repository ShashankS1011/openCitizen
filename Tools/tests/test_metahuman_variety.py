#!/usr/bin/env python3
"""MetaHuman Crowd Diversity, Role Uniform/Palette & RigLogic Expressive Face Gate.

`Tools/tests/test_metahuman_variety.py`

Pure offline CPU verification (< 0.15s, zero UE / Blender / AWS dependencies)
validating SpaceGame's MetaHuman crowd diversity, role-based outfit & palette
system (`ESpaceNpcArchetype`, `FSpaceMetaHumanAppearanceSpec`), and procedural
RigLogic Expressive Facial State Machine (`ESpaceFacialMood`) in:
  - `Source/SpaceGame/Public/SpaceMetaHuman.h`
  - `Source/SpaceGame/Private/SpaceMetaHuman.cpp`
  - `Content/MetaHumans/cast.json`
"""

from __future__ import annotations

import json
import math
import re
import sys
import unittest
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
METAHUMAN_H_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceMetaHuman.h"
METAHUMAN_CPP_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceMetaHuman.cpp"
CAST_JSON_PATH = REPO_ROOT / "Content" / "MetaHumans" / "cast.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_metahuman_riglogic_mood_curves import OFFICIAL_UE58_METAHUMAN_RIGLOGIC_CONTROLS  # noqa: E402

EXPECTED_ARCHETYPES = (
    "SecurityConcordGuard",
    "StarportPilot",
    "MechanicEngineer",
    "MerchantVendor",
    "CivilianCommuter",
    "MosKarranDesertLocal",
    "HighSocietyDignitary",
    "OutlawMercenary",
)

EXPECTED_FACIAL_MOODS = (
    "Neutral",
    "RelaxedSmile",
    "Cheerful",
    "FocusedCombat",
    "DefensiveAlert",
    "AngryHostile",
    "FatiguedResting",
    "PainFlinch",
)

SWATCH_TABLE_NAMES = {
    "SecurityConcordGuard": "SecurityGuardSwatches",
    "StarportPilot": "StarportPilotSwatches",
    "MechanicEngineer": "MechanicEngineerSwatches",
    "MerchantVendor": "MerchantVendorSwatches",
    "CivilianCommuter": "CivilianCommuterSwatches",
    "MosKarranDesertLocal": "MosKarranDesertSwatches",
    "HighSocietyDignitary": "HighSocietyDignitarySwatches",
    "OutlawMercenary": "OutlawMercenarySwatches",
}


def parse_cpp_enum(src: str, enum_name: str) -> List[str]:
    m = re.search(rf"enum\s+class\s+{re.escape(enum_name)}\s*:\s*uint8\s*\{{([^}}]+)\}}", src, re.S)
    if not m:
        raise AssertionError(f"Could not find `enum class {enum_name} : uint8`")
    body = re.sub(r"//.*", "", m.group(1))
    vals = [tok.split("=")[0].strip() for tok in body.split(",") if tok.strip()]
    return [v for v in vals if v != "Count"]


def parse_swatch_table(cpp_src: str, array_name: str) -> List[Dict[str, object]]:
    m = re.search(
        rf"static\s+const\s+FArchetypeSwatch\s+{re.escape(array_name)}\[SwatchesPerArchetype\]\s*=\s*\{{(.*?)\n\t\t\}};",
        cpp_src,
        re.S,
    )
    if not m:
        raise AssertionError(f"Could not locate swatch table `{array_name}` in SpaceMetaHuman.cpp")
    body = m.group(1)
    color_pat = r"FLinearColor\(\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\)"
    row_pat = re.compile(
        rf"\{{\s*{color_pat}\s*,\s*{color_pat}\s*,\s*{color_pat}\s*,\s*{color_pat}\s*,\s*{color_pat}\s*,\s*"
        r"([+-]?[0-9.]+)f?\s*,\s*([+-]?[0-9.]+)f?\s*,\s*(true|false)\s*\}",
        re.S,
    )
    rows: List[Dict[str, object]] = []
    for rm in row_pat.finditer(body):
        nums = [float(rm.group(i)) for i in range(1, 23)]
        rows.append(
            {
                "torso": (nums[0], nums[1], nums[2]),
                "jacket": (nums[4], nums[5], nums[6]),
                "legs": (nums[8], nums[9], nums[10]),
                "boots": (nums[12], nums[13], nums[14]),
                "trim": (nums[16], nums[17], nums[18]),
                "wear": nums[20],
                "roughness_offset": nums[21],
                "prefer_helmet": rm.group(23) == "true",
            }
        )
    return rows


def parse_hair_presets(cpp_src: str) -> List[Dict[str, object]]:
    m = re.search(r"static\s+const\s+FHairTonePreset\s+Presets\[\]\s*=\s*\{(.*?)\n\t\t\};", cpp_src, re.S)
    if not m:
        raise AssertionError("Could not locate FHairTonePreset Presets[] in SpaceMetaHuman.cpp")
    row_pat = re.compile(
        r"\{\s*FLinearColor\(\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*[0-9.]+f?\s*\)\s*,\s*"
        r"([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\}",
        re.S,
    )
    out = []
    for rm in row_pat.finditer(m.group(1)):
        out.append(
            {
                "tint": (float(rm.group(1)), float(rm.group(2)), float(rm.group(3))),
                "melanin": float(rm.group(4)),
                "redness": float(rm.group(5)),
                "roughness": float(rm.group(6)),
                "grey": float(rm.group(7)),
            }
        )
    return out


def parse_expressive_mood_presets(cpp_src: str) -> Dict[str, Dict[str, float]]:
    m = re.search(r"static\s+const\s+FExpressiveMoodPreset\s+Presets\[\]\s*=\s*\{(.*?)\n\t\t\};", cpp_src, re.S)
    if not m:
        raise AssertionError("Could not locate FExpressiveMoodPreset Presets[] in SpaceMetaHuman.cpp")
    fields = (
        "MouthSmile",
        "MouthFrown",
        "BrowRaise",
        "BrowFurrow",
        "EyeCheekRaise",
        "MouthPress",
        "EyeSquintInner",
        "NoseWrinkle",
        "EyeLidPress",
        "JawClench",
        "BaseEyeDroop",
        "BaseJawOpen",
        "BlinkIntervalScale",
        "SaccadeSpeedScale",
    )
    row_pat = re.compile(r"\{([0-9.f,\s+-]+)\}")
    rows = []
    for rm in row_pat.finditer(m.group(1)):
        vals = [float(tok.strip().rstrip("f")) for tok in rm.group(1).split(",") if tok.strip()]
        if len(vals) == len(fields):
            rows.append(dict(zip(fields, vals)))
    if len(rows) != len(EXPECTED_FACIAL_MOODS):
        raise AssertionError(f"Expected {len(EXPECTED_FACIAL_MOODS)} mood presets, found {len(rows)}")
    return dict(zip(EXPECTED_FACIAL_MOODS, rows))


def mix_appearance_hash(val: int) -> int:
    val = (val + 0x9E3779B9) & 0xFFFFFFFF
    val = ((val ^ (val >> 16)) * 0x85EBCA6B) & 0xFFFFFFFF
    val = ((val ^ (val >> 13)) * 0xC2B2AE35) & 0xFFFFFFFF
    return (val ^ (val >> 16)) & 0xFFFFFFFF


def hash_unit01(seed: int, lane: int) -> float:
    mixed = mix_appearance_hash((seed ^ ((lane * 0x27D4EB2D + 0x165667B1) & 0xFFFFFFFF)) & 0xFFFFFFFF)
    return float(mixed >> 8) / 16777216.0


def hash_signed(seed: int, lane: int) -> float:
    return hash_unit01(seed, lane) * 2.0 - 1.0


def linear_rgb_to_hsv(rgb: Tuple[float, float, float]) -> Tuple[float, float, float]:
    r, g, b = rgb
    mx = max(r, g, b)
    mn = min(r, g, b)
    diff = mx - mn
    if diff <= 1e-8:
        h = 0.0
    elif mx == r:
        h = (60.0 * ((g - b) / diff)) % 360.0
    elif mx == g:
        h = (60.0 * ((b - r) / diff + 2.0)) % 360.0
    else:
        h = (60.0 * ((r - g) / diff + 4.0)) % 360.0
    s = 0.0 if mx <= 1e-8 else diff / mx
    return h, s, mx


def hsv_to_linear_rgb(hsv: Tuple[float, float, float]) -> Tuple[float, float, float]:
    h, s, v = hsv
    c = v * s
    x = c * (1.0 - abs(((h / 60.0) % 2.0) - 1.0))
    m = v - c
    if h < 60.0:
        rp, gp, bp = c, x, 0.0
    elif h < 120.0:
        rp, gp, bp = x, c, 0.0
    elif h < 180.0:
        rp, gp, bp = 0.0, c, x
    elif h < 240.0:
        rp, gp, bp = 0.0, x, c
    elif h < 300.0:
        rp, gp, bp = x, 0.0, c
    else:
        rp, gp, bp = c, 0.0, x
    return rp + m, gp + m, bp + m


def clamp_pbr(rgb: Tuple[float, float, float], lo: float = 0.025, hi: float = 0.88) -> Tuple[float, float, float]:
    return tuple(max(lo, min(hi, c)) for c in rgb)  # type: ignore[return-value]


def jitter_pbr(
    rgb: Tuple[float, float, float],
    seed: int,
    lane: int,
    hue_j: float,
    sat_j: float,
    val_j: float,
) -> Tuple[float, float, float]:
    if seed == 0:
        return clamp_pbr(rgb)
    h, s, v = linear_rgb_to_hsv(rgb)
    h = (h + hash_signed(seed, lane) * hue_j + 360.0) % 360.0
    s = max(0.04, min(0.86, s + hash_signed(seed, lane + 17) * sat_j))
    v = max(0.04, min(0.88, v + hash_signed(seed, lane + 37) * val_j))
    return clamp_pbr(hsv_to_linear_rgb((h, s, v)))


def rgb_dist(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def luma(c: Tuple[float, float, float]) -> float:
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


class TestMetaHumanVariety(unittest.TestCase):
    mh_h: str
    mh_cpp: str
    cast: Dict[str, object]
    swatches: Dict[str, List[Dict[str, object]]]
    hair_presets: List[Dict[str, object]]
    mood_presets: Dict[str, Dict[str, float]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.mh_h = METAHUMAN_H_PATH.read_text(encoding="utf-8")
        cls.mh_cpp = METAHUMAN_CPP_PATH.read_text(encoding="utf-8")
        cls.cast = json.loads(CAST_JSON_PATH.read_text(encoding="utf-8"))
        cls.swatches = {
            arch: parse_swatch_table(cls.mh_cpp, arr_name)
            for arch, arr_name in SWATCH_TABLE_NAMES.items()
        }
        cls.hair_presets = parse_hair_presets(cls.mh_cpp)
        cls.mood_presets = parse_expressive_mood_presets(cls.mh_cpp)

    def test_01_public_api_enums_structs_and_backward_compatibility(self) -> None:
        self.assertEqual(tuple(parse_cpp_enum(self.mh_h, "ESpaceNpcArchetype")), EXPECTED_ARCHETYPES)
        self.assertEqual(tuple(parse_cpp_enum(self.mh_h, "ESpaceFacialMood")), EXPECTED_FACIAL_MOODS)

        required_new_symbols = (
            "struct SPACEGAME_API FSpaceMetaHumanAppearanceSpec",
            "struct SPACEGAME_API FSpaceFacialStateInput",
            "ResolveArchetypeForRole(",
            "ArchetypeName(",
            "ResolveAppearanceSpecForArchetype(",
            "ResolveAppearanceSpec(",
            "ApplyAppearanceOverrides(",
            "FacialMoodName(",
            "ResolveFacialMood(",
            "EvaluateExpressiveRigLogicCurves(",
        )
        for sym in required_new_symbols:
            self.assertIn(sym, self.mh_h, f"Missing new public API symbol `{sym}` in SpaceMetaHuman.h")

        # Full backward compatibility with all existing callers & unit tests.
        required_legacy_symbols = (
            "ApplyToCharacter(",
            "SetFirstPersonHeadHidden(",
            "HandGripSocket(",
            "CanonicalHandGripInHandR(",
            "CanonicalHandGripInHandL(",
            "HeldPropMountCatalog(",
            "FindHeldPropMountSpec(",
            "ResolveHeldPropAttachment(",
            "ResolveBodyAnimClass(",
            "ResolveFaceAnimClass(",
            "FindFaceComponent(",
            "EvaluateFaceLodTier(",
            "EvaluateRigLogicDnaCurves(",
            "UpdateFaceLodAndRigLogic(",
            "HasAnyBuilt(",
            "BuiltRoles(",
            "ReloadRegistry(",
        )
        for sym in required_legacy_symbols:
            self.assertIn(sym, self.mh_h, f"Broken backward-compatible API symbol `{sym}` in SpaceMetaHuman.h")

        # Verify ApplyToCharacter and UpdateFaceLodAndRigLogic wire the new systems directly.
        apply_fn = self.mh_cpp[self.mh_cpp.find("bool SpaceMetaHuman::ApplyToCharacter(") : self.mh_cpp.find("UClass* SpaceMetaHuman::ResolveBodyAnimClass()")]
        self.assertIn("ResolveAppearanceSpec(Role, Seed, RegionHint)", apply_fn)
        self.assertIn("ApplyAppearanceOverrides(BodyMesh, OutExtraParts, Appearance)", apply_fn)

        update_fn = self.mh_cpp[self.mh_cpp.find("SpaceMetaHuman::EFaceLodTier SpaceMetaHuman::UpdateFaceLodAndRigLogic(") :]
        self.assertIn("ResolveFacialMood(Bridge)", update_fn)
        self.assertIn("EvaluateExpressiveRigLogicCurves(", update_fn)

    def test_02_cast_json_inventory_and_crowd_aliases(self) -> None:
        roles = self.cast["roles"]
        self.assertIsInstance(roles, dict)
        self.assertEqual(len(roles), 26, "Expected 26 defined cast roles in cast.json")

        built_roles = sorted(k for k, v in roles.items() if v.get("built"))
        unbuilt_roles = sorted(k for k, v in roles.items() if not v.get("built"))
        self.assertGreaterEqual(len(built_roles), 12, f"Expected >= 12 built MetaHuman roles, got {built_roles}")

        # Every unbuilt cast.json role must be explicitly mapped in SpaceMetaHuman.cpp Aliases.
        for role_name in unbuilt_roles:
            self.assertIn(
                f'TEXT("{role_name}")',
                self.mh_cpp,
                f"Unbuilt cast.json role `{role_name}` missing from SpaceMetaHuman.cpp role alias table",
            )

        # Verify new crowd district/outpost/crew aliases exist.
        for alias in (
            "concord_guard",
            "desert_local",
            "mos_karran_local",
            "dignitary",
            "mercenary",
            "outlaw",
            "commuter",
            "starport_pilot",
            "deck_crew",
            "bazaar_vendor",
        ):
            self.assertIn(f'TEXT("{alias}")', self.mh_cpp, f"Missing crowd alias `{alias}`")

    def test_03_swatch_pbr_bounds_contrast_and_role_coherence(self) -> None:
        total_swatches = 0
        for arch, rows in self.swatches.items():
            self.assertEqual(len(rows), 6, f"{arch} must have 6 curated swatches")
            total_swatches += len(rows)

            for idx, sw in enumerate(rows):
                for zone in ("torso", "jacket", "legs", "boots", "trim"):
                    rgb = sw[zone]
                    for ch in rgb:
                        self.assertTrue(
                            math.isfinite(ch) and 0.02 <= ch <= 0.90,
                            f"{arch}[{idx}].{zone} channel {ch} out of PBR albedo range [0.02, 0.90]",
                        )

                # Contrast invariant: upper garment (torso or jacket) must visibly separate from legs or trim.
                torso = sw["torso"]
                jacket = sw["jacket"]
                legs = sw["legs"]
                trim = sw["trim"]
                upper_vs_legs = max(rgb_dist(torso, legs), rgb_dist(jacket, legs))
                upper_vs_trim = max(rgb_dist(torso, trim), rgb_dist(jacket, trim))
                self.assertGreaterEqual(
                    upper_vs_legs,
                    0.07,
                    f"{arch}[{idx}] torso/jacket too close to legs ({upper_vs_legs:.3f})",
                )
                self.assertGreaterEqual(
                    upper_vs_trim,
                    0.35,
                    f"{arch}[{idx}] trim accent lacks silhouette contrast ({upper_vs_trim:.3f})",
                )
                self.assertLessEqual(
                    luma(sw["boots"]),
                    0.20,
                    f"{arch}[{idx}] boots luminance unexpectedly bright ({luma(sw['boots']):.3f})",
                )

            # All 6 swatches within an archetype must be mutually distinct.
            for i in range(len(rows)):
                for j in range(i + 1, len(rows)):
                    sig_dist = (
                        rgb_dist(rows[i]["torso"], rows[j]["torso"])
                        + rgb_dist(rows[i]["jacket"], rows[j]["jacket"])
                        + rgb_dist(rows[i]["trim"], rows[j]["trim"])
                    )
                    self.assertGreater(
                        sig_dist,
                        0.15,
                        f"{arch} swatches {i} and {j} are too similar (dist={sig_dist:.3f})",
                    )

        self.assertEqual(total_swatches, 48, "Expected 8 archetypes x 6 swatches = 48 curated colorways")

        # Role-authentic wear & silhouette invariants across archetypes.
        def avg_wear(arch_name: str) -> float:
            vals = [float(r["wear"]) for r in self.swatches[arch_name]]
            return sum(vals) / len(vals)

        self.assertGreater(avg_wear("MosKarranDesertLocal"), 0.50)
        self.assertGreater(avg_wear("OutlawMercenary"), 0.55)
        self.assertGreater(avg_wear("MechanicEngineer"), 0.40)
        self.assertLess(avg_wear("HighSocietyDignitary"), 0.10)
        self.assertTrue(all(r["prefer_helmet"] for r in self.swatches["SecurityConcordGuard"]))
        self.assertTrue(all(float(r["roughness_offset"]) < 0.0 for r in self.swatches["HighSocietyDignitary"]))

    def test_04_twenty_npc_plaza_crowd_diversity_invariants(self) -> None:
        self.assertGreaterEqual(len(self.hair_presets), 8, "Expected >= 8 natural hair tone presets")
        wide_mix_archetypes = {
            "CivilianCommuter",
            "MosKarranDesertLocal",
            "MerchantVendor",
            "OutlawMercenary",
            "MechanicEngineer",
        }

        for arch_idx, arch in enumerate(EXPECTED_ARCHETYPES):
            table = self.swatches[arch]
            wide_mix = arch in wide_mix_archetypes
            specs = []
            for seed in range(20):
                arch_tag = (arch_idx * 0x9E3779B1) & 0xFFFFFFFF
                mixed = 0 if seed == 0 else mix_appearance_hash(seed ^ arch_tag)
                base_v = 0 if seed == 0 else (seed % 6)
                j_v = (mix_appearance_hash(mixed ^ 0x13579BDF) % 6) if (wide_mix and seed >= 6) else base_v
                l_v = (mix_appearance_hash(mixed ^ 0x2468ACE1) % 6) if (wide_mix and seed >= 6) else base_v
                hj, sj, vj = (14.0, 0.09, 0.07) if wide_mix else (6.0, 0.04, 0.04)

                torso = jitter_pbr(table[base_v]["torso"], mixed, 1, hj, sj, vj)
                jacket = jitter_pbr(table[j_v]["jacket"], mixed, 2, hj, sj, vj)
                legs = jitter_pbr(table[l_v]["legs"], mixed, 3, hj * 0.6, sj * 0.6, vj * 0.6)
                trim = jitter_pbr(table[base_v]["trim"], mixed, 5, hj * 0.7, 0.06, 0.05)

                skin_mel = 0.0 if seed == 0 else hash_signed(mixed, 10) * 0.12
                skin_red = 0.0 if seed == 0 else hash_signed(mixed, 11) * 0.045
                skin_rgh = 0.0 if seed == 0 else hash_signed(mixed, 12) * 0.05
                val_scale = 1.0 - skin_mel * 0.85
                skin_tint = (
                    max(0.86, min(1.12, val_scale * (1.0 + skin_red * 0.70))),
                    max(0.85, min(1.11, val_scale * (1.0 - skin_red * 0.15))),
                    max(0.84, min(1.10, val_scale * (1.0 - skin_red * 0.55 - skin_mel * 0.12))),
                )
                hair_idx = mix_appearance_hash(mixed ^ 0x51A7BEEF) % len(self.hair_presets)
                hair_mel = max(0.05, min(0.95, float(self.hair_presets[hair_idx]["melanin"]) + (0.0 if seed == 0 else hash_signed(mixed, 20) * 0.07)))

                specs.append(
                    {
                        "torso": torso,
                        "jacket": jacket,
                        "legs": legs,
                        "trim": trim,
                        "skin_mel": skin_mel,
                        "skin_rgh": skin_rgh,
                        "skin_tint": skin_tint,
                        "hair_idx": hair_idx,
                        "hair_mel": hair_mel,
                    }
                )

            # 20/20 unique visual signatures — zero identical clones in a 20-NPC plaza!
            rounded_sigs = {
                (
                    tuple(round(c, 3) for c in s["torso"]),
                    tuple(round(c, 3) for c in s["jacket"]),
                    s["hair_idx"],
                    round(s["skin_mel"], 3),
                )
                for s in specs
            }
            self.assertEqual(len(rounded_sigs), 20, f"{arch}: duplicate twins detected among 20 plaza NPCs")

            # Wide mean pairwise outfit color separation.
            pair_dists = []
            for i in range(20):
                for j in range(i + 1, 20):
                    d = (
                        rgb_dist(specs[i]["torso"], specs[j]["torso"])
                        + rgb_dist(specs[i]["jacket"], specs[j]["jacket"])
                        + rgb_dist(specs[i]["legs"], specs[j]["legs"])
                    )
                    pair_dists.append(d)
            mean_pair_dist = sum(pair_dists) / len(pair_dists)
            min_expected = 0.24 if wide_mix else 0.14
            self.assertGreaterEqual(
                mean_pair_dist,
                min_expected,
                f"{arch}: low mean pairwise outfit distance across 20 NPCs ({mean_pair_dist:.3f} < {min_expected})",
            )

            # Natural skin & hair spread across the 20 NPCs.
            skin_mels = [s["skin_mel"] for s in specs]
            self.assertGreater(max(skin_mels) - min(skin_mels), 0.14, f"{arch}: insufficient skin melanin spread")
            for s in specs:
                for ch in s["skin_tint"]:
                    self.assertTrue(0.84 <= ch <= 1.12, f"{arch}: unnatural SkinTint channel {ch}")
            distinct_hair = {s["hair_idx"] for s in specs}
            self.assertGreaterEqual(len(distinct_hair), 5, f"{arch}: only {len(distinct_hair)} hair presets in 20 NPCs")

    def test_05_material_slot_classification_and_ocular_safety(self) -> None:
        # Must skip ocular & oral slots so eyeballs/teeth are never tinted.
        for skip_tok in ("eye", "cornea", "sclera", "teeth", "saliva", "lacrimal", "lash", "occlusion", "tongue"):
            self.assertIn(f'TEXT("{skip_tok}")', self.mh_cpp, f"Missing ocular/oral safety skip for `{skip_tok}`")

        # Must support UE 5.8 MetaHuman skin, hair, and multi-zone clothing dynamic parameters.
        for param in (
            "Melanin",
            "Redness",
            "RoughnessOffset",
            "Color_MAIN",
            "Whiteness",
            "DyeColor",
            "BaseColor",
            "BaseColorTint",
            "SecondaryColor",
            "AccentColor",
            "WearAmount",
            "DustAmount",
        ):
            self.assertIn(f'TEXT("{param}")', self.mh_cpp, f"Missing dynamic material parameter `{param}`")

    def test_06_riglogic_expressive_facial_state_machine_and_40_official_dna_curves(self) -> None:
        # 1. Verify backward-compatible EvaluateRigLogicDnaCurves still emits exact 13 curves.
        legacy_start = self.mh_cpp.find("SpaceMetaHuman::FRigLogicCurveFrame SpaceMetaHuman::EvaluateRigLogicDnaCurves(")
        legacy_end = self.mh_cpp.find("ESpaceNpcArchetype SpaceMetaHuman::ResolveArchetypeForRole(", legacy_start)
        self.assertNotEqual(legacy_start, -1)
        self.assertNotEqual(legacy_end, -1)
        legacy_body = self.mh_cpp[legacy_start:legacy_end]
        legacy_adds = re.findall(r"OutFrame\.Curves\.Add\(", legacy_body)
        self.assertEqual(len(legacy_adds), 13, "EvaluateRigLogicDnaCurves must preserve exact 13-curve contract")

        # 2. Verify EvaluateExpressiveRigLogicCurves emits exact 40 official UE 5.8 DNA curves.
        expr_start = self.mh_cpp.find("SpaceMetaHuman::FRigLogicCurveFrame SpaceMetaHuman::EvaluateExpressiveRigLogicCurves(\n\tconst FSpaceFacialStateInput& Input)")
        expr_end = self.mh_cpp.find("SpaceMetaHuman::FRigLogicCurveFrame SpaceMetaHuman::EvaluateExpressiveRigLogicCurves(\n\tconst FSpaceNpcAnimBridgeState& Bridge", expr_start)
        self.assertNotEqual(expr_start, -1, "Could not locate EvaluateExpressiveRigLogicCurves(FSpaceFacialStateInput)")
        self.assertNotEqual(expr_end, -1)
        expr_body = self.mh_cpp[expr_start:expr_end]

        emitted_curves = re.findall(r'Frame\.Curves\.Add\(\{FName\(TEXT\("(CTRL_expressions_[A-Za-z0-9_]+)"\)\)', expr_body)
        self.assertEqual(len(emitted_curves), 40, f"Expected 40 expressive RigLogic curves, found {len(emitted_curves)}")
        self.assertEqual(len(set(emitted_curves)), 40, "Duplicate CTRL_expressions_* curves emitted")

        for ctrl in emitted_curves:
            self.assertIn(
                ctrl,
                OFFICIAL_UE58_METAHUMAN_RIGLOGIC_CONTROLS,
                f"Non-official / typo'd UE 5.8 DNA curve `{ctrl}` in EvaluateExpressiveRigLogicCurves",
            )
            if ctrl.endswith("L"):
                twin = ctrl[:-1] + "R"
                self.assertIn(twin, emitted_curves, f"Bilateral curve `{ctrl}` missing twin `{twin}`")

        # Verify required procedural layers exist: blink, saccade gaze, speech jaw/lips, pain/fatigue.
        for must_have in (
            "CTRL_expressions_eyeBlinkL",
            "CTRL_expressions_eyeBlinkR",
            "CTRL_expressions_eyeLookLeftL",
            "CTRL_expressions_eyeLookRightR",
            "CTRL_expressions_eyeLookUpL",
            "CTRL_expressions_eyeLookDownR",
            "CTRL_expressions_jawOpen",
            "CTRL_expressions_mouthFunnelUL",
            "CTRL_expressions_mouthUpperLipRaiseL",
            "CTRL_expressions_mouthLowerLipDepressL",
            "CTRL_expressions_mouthStretchL",
            "CTRL_expressions_browDownL",
            "CTRL_expressions_eyeSquintInnerL",
            "CTRL_expressions_noseWrinkleL",
            "CTRL_expressions_eyeLidPressL",
            "CTRL_expressions_jawClenchL",
        ):
            self.assertIn(must_have, emitted_curves)

        # Verify natural blink micro-asymmetry & double-blink logic.
        self.assertIn("BlinkAsym", expr_body)
        self.assertIn("SecondBlinkEnv", expr_body)
        self.assertIn("SaccadeEpoch", expr_body)

        # 3. Validate all 8 ESpaceFacialMood presets for authentic emotional & behavioral polarity.
        for mood_name, p in self.mood_presets.items():
            for k, v in p.items():
                self.assertTrue(math.isfinite(v), f"{mood_name}.{k} non-finite")
                if k in ("BlinkIntervalScale", "SaccadeSpeedScale"):
                    self.assertTrue(0.25 <= v <= 2.0, f"{mood_name}.{k}={v} out of range")
                else:
                    self.assertTrue(0.0 <= v <= 1.0, f"{mood_name}.{k}={v} outside [0, 1]")

        relaxed = self.mood_presets["RelaxedSmile"]
        cheerful = self.mood_presets["Cheerful"]
        combat = self.mood_presets["FocusedCombat"]
        angry = self.mood_presets["AngryHostile"]
        fatigued = self.mood_presets["FatiguedResting"]
        pain = self.mood_presets["PainFlinch"]

        # Relaxed cafe/lounge smile: clearly warm, strictly softer than exuberant Cheerful.
        self.assertTrue(0.30 <= relaxed["MouthSmile"] <= 0.55)
        self.assertGreater(cheerful["MouthSmile"], relaxed["MouthSmile"] + 0.25)
        self.assertEqual(relaxed["MouthFrown"], 0.0)
        self.assertEqual(relaxed["BrowFurrow"], 0.0)

        # Focused combat / aiming: strong brow furrow + squint + jaw clench + locked gaze + fast saccades.
        self.assertGreaterEqual(combat["BrowFurrow"], 0.70)
        self.assertGreaterEqual(combat["EyeSquintInner"], 0.60)
        self.assertGreaterEqual(combat["JawClench"], 0.50)
        self.assertEqual(combat["MouthSmile"], 0.0)
        self.assertGreater(combat["BlinkIntervalScale"], 1.30)
        self.assertGreater(combat["SaccadeSpeedScale"], 1.30)

        # Angry hostile exceeds combat frown/brow.
        self.assertGreater(angry["MouthFrown"], combat["MouthFrown"])
        self.assertGreater(angry["BrowFurrow"], combat["BrowFurrow"])

        # Fatigued resting/sleeping: heavy eyelid droop, slack jaw, slow saccades.
        self.assertGreaterEqual(fatigued["BaseEyeDroop"], 0.55)
        self.assertGreaterEqual(fatigued["BaseJawOpen"], 0.05)
        self.assertLess(fatigued["SaccadeSpeedScale"], 0.50)

        # Pain flinch (HitReact): tight eye squeeze + nose wrinkle + brow furrow + zero smile.
        self.assertGreaterEqual(pain["EyeLidPress"], 0.75)
        self.assertGreaterEqual(pain["BaseEyeDroop"], 0.65)
        self.assertGreaterEqual(pain["NoseWrinkle"], 0.70)
        self.assertGreaterEqual(pain["BrowFurrow"], 0.80)
        self.assertGreaterEqual(pain["EyeSquintInner"], 0.75)
        self.assertEqual(pain["MouthSmile"], 0.0)

    def test_07_cpp_includes_and_clang20_werror_hygiene(self) -> None:
        self.assertIn('#include "Materials/MaterialInstanceDynamic.h"', self.mh_cpp)
        self.assertIn('#include "Engine/World.h"', self.mh_cpp)
        # Ensure every UE_ARRAY_COUNT in new code uses explicit uint32 cast to prevent -Wsign-conversion.
        for m in re.finditer(r"UE_ARRAY_COUNT\(", self.mh_cpp):
            prefix = self.mh_cpp[max(0, m.start() - 24) : m.start()]
            self.assertIn("static_cast<uint32>(", prefix, f"Uncast UE_ARRAY_COUNT near `{prefix}`")
        # Balanced braces sanity check.
        self.assertEqual(self.mh_h.count("{"), self.mh_h.count("}"), "Unbalanced braces in SpaceMetaHuman.h")
        self.assertEqual(self.mh_cpp.count("{"), self.mh_cpp.count("}"), "Unbalanced braces in SpaceMetaHuman.cpp")


if __name__ == "__main__":
    unittest.main(verbosity=2)
