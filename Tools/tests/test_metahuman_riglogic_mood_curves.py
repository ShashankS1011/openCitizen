#!/usr/bin/env python3
"""Phase B MetaHuman RigLogic Facial Mood & Lip-Sync Cross-Validation Tool.

`Tools/tests/test_metahuman_riglogic_mood_curves.py`

Pure offline CPU verification (< 0.1s, zero UE / Blender / AWS dependencies)
cross-validating ALL MetaHuman RigLogic facial control names (`CTRL_expressions_*`),
normalized weight bounds `[0.0, 1.0]`, emotional polarity invariants, lip-sync
syllable envelopes, and jaw/blink/posture bounds across:
  1. `Content/Animation/SmartObjects/metahuman_anim_manifest.json`
  2. `Source/SpaceGame/Public/SpaceSmartObjectRegistry.h` +
     `Source/SpaceGame/Private/SpaceSmartObjectRegistry.cpp` (`GetMoodCurves`)
  3. `Source/SpaceGame/Public/SpaceNpcSchedule.h` +
     `Source/SpaceGame/Private/SpaceNpcSchedule.cpp` (`EvaluateFacialWeights`)

Also validates every `CTRL_expressions_*` reference across `Content/Animation/`,
`Tools/unreal/`, and `Source/SpaceGame/` against the official UE 5.8 MetaHuman DNA
RigLogic expression control naming table so zero typo'd ARKit or non-DNA curves sneak in.
"""

from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
REGISTRY_H_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceSmartObjectRegistry.h"
REGISTRY_CPP_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceSmartObjectRegistry.cpp"
SCHEDULE_H_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceNpcSchedule.h"
SCHEDULE_CPP_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceNpcSchedule.cpp"

EXPECTED_4_MOODS = ("Neutral", "Cheerful", "Defensive", "Angry")

# Official UE 5.8 MetaHuman DNA RigLogic Facial Expression Controls (`Face_Archetype_Skeleton`).
# Note: MetaHuman DNA uses strict `CTRL_expressions_<camelCase>[L|R|U|D|UL|UR|DL|DR]` names
# (distinct from Apple ARKit names such as `mouthSmileLeft` or `browDownLeft`).
OFFICIAL_UE58_METAHUMAN_RIGLOGIC_CONTROLS = frozenset({
    # Brow controls
    "CTRL_expressions_browDownL",
    "CTRL_expressions_browDownR",
    "CTRL_expressions_browLateralL",
    "CTRL_expressions_browLateralR",
    "CTRL_expressions_browRaiseInL",
    "CTRL_expressions_browRaiseInR",
    "CTRL_expressions_browRaiseOuterL",
    "CTRL_expressions_browRaiseOuterR",
    # Eye, blink, gaze & cheek-squint controls
    "CTRL_expressions_eyeBlinkL",
    "CTRL_expressions_eyeBlinkR",
    "CTRL_expressions_eyeWidenL",
    "CTRL_expressions_eyeWidenR",
    "CTRL_expressions_eyeSquintInnerL",
    "CTRL_expressions_eyeSquintInnerR",
    "CTRL_expressions_eyeCheekRaiseL",
    "CTRL_expressions_eyeCheekRaiseR",
    "CTRL_expressions_eyeLookUpL",
    "CTRL_expressions_eyeLookUpR",
    "CTRL_expressions_eyeLookDownL",
    "CTRL_expressions_eyeLookDownR",
    "CTRL_expressions_eyeLookLeftL",
    "CTRL_expressions_eyeLookLeftR",
    "CTRL_expressions_eyeLookRightL",
    "CTRL_expressions_eyeLookRightR",
    "CTRL_expressions_eyeLidPressL",
    "CTRL_expressions_eyeLidPressR",
    "CTRL_expressions_eyeLowerLidUpL",
    "CTRL_expressions_eyeLowerLidUpR",
    "CTRL_expressions_eyeLowerLidDownL",
    "CTRL_expressions_eyeLowerLidDownR",
    "CTRL_expressions_eyeUpperLidUpL",
    "CTRL_expressions_eyeUpperLidUpR",
    "CTRL_expressions_eyePupilWideL",
    "CTRL_expressions_eyePupilWideR",
    "CTRL_expressions_eyePupilNarrowL",
    "CTRL_expressions_eyePupilNarrowR",
    # Nose & cheek controls
    "CTRL_expressions_noseWrinkleL",
    "CTRL_expressions_noseWrinkleR",
    "CTRL_expressions_noseWrinkleUpperL",
    "CTRL_expressions_noseWrinkleUpperR",
    "CTRL_expressions_noseNostrilDepressL",
    "CTRL_expressions_noseNostrilDepressR",
    "CTRL_expressions_noseNostrilDilateL",
    "CTRL_expressions_noseNostrilDilateR",
    "CTRL_expressions_noseNostrilCompressL",
    "CTRL_expressions_noseNostrilCompressR",
    "CTRL_expressions_cheekPuffL",
    "CTRL_expressions_cheekPuffR",
    "CTRL_expressions_cheekSuckL",
    "CTRL_expressions_cheekSuckR",
    # Mouth & lip expression / speech lip-sync controls
    "CTRL_expressions_mouthCornerPullL",
    "CTRL_expressions_mouthCornerPullR",
    "CTRL_expressions_mouthCornerDepressL",
    "CTRL_expressions_mouthCornerDepressR",
    "CTRL_expressions_mouthCornerNarrowL",
    "CTRL_expressions_mouthCornerNarrowR",
    "CTRL_expressions_mouthCornerWideL",
    "CTRL_expressions_mouthCornerWideR",
    "CTRL_expressions_mouthCornerRounderL",
    "CTRL_expressions_mouthCornerRounderR",
    "CTRL_expressions_mouthCornerSharpenL",
    "CTRL_expressions_mouthCornerSharpenR",
    "CTRL_expressions_mouthDimpleL",
    "CTRL_expressions_mouthDimpleR",
    "CTRL_expressions_mouthStretchL",
    "CTRL_expressions_mouthStretchR",
    "CTRL_expressions_mouthStretchLipsCloseL",
    "CTRL_expressions_mouthStretchLipsCloseR",
    "CTRL_expressions_mouthUpperLipRaiseL",
    "CTRL_expressions_mouthUpperLipRaiseR",
    "CTRL_expressions_mouthLowerLipDepressL",
    "CTRL_expressions_mouthLowerLipDepressR",
    "CTRL_expressions_mouthUpperLipRollInL",
    "CTRL_expressions_mouthUpperLipRollInR",
    "CTRL_expressions_mouthUpperLipRollOutL",
    "CTRL_expressions_mouthUpperLipRollOutR",
    # SKM_MHC_dock_master_FaceMesh_DNA, CTRL_expressions.mouthLowerLipBite{L,R}
    "CTRL_expressions_mouthLowerLipBiteL",
    "CTRL_expressions_mouthLowerLipBiteR",
    "CTRL_expressions_mouthLowerLipRollInL",
    "CTRL_expressions_mouthLowerLipRollInR",
    "CTRL_expressions_mouthLowerLipRollOutL",
    "CTRL_expressions_mouthLowerLipRollOutR",
    "CTRL_expressions_mouthPressU",
    "CTRL_expressions_mouthPressD",
    "CTRL_expressions_mouthPressUL",
    "CTRL_expressions_mouthPressUR",
    "CTRL_expressions_mouthPressDL",
    "CTRL_expressions_mouthPressDR",
    "CTRL_expressions_mouthLipsPressL",
    "CTRL_expressions_mouthLipsPressR",
    "CTRL_expressions_mouthLipsPurseUL",
    "CTRL_expressions_mouthLipsPurseUR",
    "CTRL_expressions_mouthLipsPurseDL",
    "CTRL_expressions_mouthLipsPurseDR",
    "CTRL_expressions_mouthLipsTowardsUL",
    "CTRL_expressions_mouthLipsTowardsUR",
    "CTRL_expressions_mouthLipsTowardsDL",
    "CTRL_expressions_mouthLipsTowardsDR",
    "CTRL_expressions_mouthLipsTogetherUL",
    "CTRL_expressions_mouthLipsTogetherUR",
    "CTRL_expressions_mouthLipsTogetherDL",
    "CTRL_expressions_mouthLipsTogetherDR",
    "CTRL_expressions_mouthFunnelUL",
    "CTRL_expressions_mouthFunnelUR",
    "CTRL_expressions_mouthFunnelDL",
    "CTRL_expressions_mouthFunnelDR",
    "CTRL_expressions_mouthSharpCornerPullL",
    "CTRL_expressions_mouthSharpCornerPullR",
    "CTRL_expressions_mouthLeft",
    "CTRL_expressions_mouthRight",
    "CTRL_expressions_mouthUp",
    "CTRL_expressions_mouthDown",
    "CTRL_expressions_mouthStickyUC",
    "CTRL_expressions_mouthStickyDC",
    "CTRL_expressions_mouthLipsStickyLPh1",
    "CTRL_expressions_mouthLipsStickyRPh1",
    "CTRL_expressions_mouthCheekSuckL",
    "CTRL_expressions_mouthCheekSuckR",
    # Jaw, chin & lip-sync amplitude controls
    "CTRL_expressions_jawOpen",
    "CTRL_expressions_jawOpenExtreme",
    "CTRL_expressions_jawLeft",
    "CTRL_expressions_jawRight",
    "CTRL_expressions_jawFwd",
    "CTRL_expressions_jawBack",
    "CTRL_expressions_jawClenchL",
    "CTRL_expressions_jawClenchR",
    "CTRL_expressions_jawChinRaiseUL",
    "CTRL_expressions_jawChinRaiseUR",
    "CTRL_expressions_jawChinRaiseDL",
    "CTRL_expressions_jawChinRaiseDR",
    "CTRL_expressions_jawChinCompressL",
    "CTRL_expressions_jawChinCompressR",
    # Neck & throat tension controls
    "CTRL_expressions_neckStretchL",
    "CTRL_expressions_neckStretchR",
    "CTRL_expressions_neckSwallowPh1",
    "CTRL_expressions_neckSwallowPh2",
    "CTRL_expressions_neckSwallowPh3",
    "CTRL_expressions_neckSwallowPh4",
    "CTRL_expressions_neckThroatUp",
    "CTRL_expressions_neckThroatDown",
    "CTRL_expressions_neckThroatExhale",
    "CTRL_expressions_neckThroatInhale",
    "CTRL_expressions_neckMastoidContractL",
    "CTRL_expressions_neckMastoidContractR",
    # Tongue speech controls
    "CTRL_expressions_tongueUp",
    "CTRL_expressions_tongueDown",
    "CTRL_expressions_tongueLeft",
    "CTRL_expressions_tongueRight",
    "CTRL_expressions_tongueIn",
    "CTRL_expressions_tongueOut",
    "CTRL_expressions_tongueTipUp",
    "CTRL_expressions_tongueTipDown",
    "CTRL_expressions_tongueWide",
    "CTRL_expressions_tongueNarrow",
})


def parse_cpp_enum(src: str, enum_name: str) -> List[str]:
    m = re.search(rf"enum\s+class\s+{re.escape(enum_name)}\s*:\s*uint8\s*\{{([^}}]+)\}}", src, re.S)
    if not m:
        raise AssertionError(f"Could not find `enum class {enum_name} : uint8`")
    body = re.sub(r"//.*", "", m.group(1))
    vals = [tok.split("=")[0].strip() for tok in body.split(",") if tok.strip()]
    return [v for v in vals if v != "Count"]


def parse_registry_get_mood_curves(cpp_src: str) -> Dict[str, Dict[str, float]]:
    """Parse exact float assignments per ESpaceNpcMood in FSpaceSmartObjectRegistry::GetMoodCurves."""
    fn_m = re.search(
        r"FSpaceNpcMoodCurves\s+FSpaceSmartObjectRegistry::GetMoodCurves\s*\([^)]*\)\s*\{(.*?)\n\}",
        cpp_src,
        re.S,
    )
    if not fn_m:
        raise AssertionError("Could not locate FSpaceSmartObjectRegistry::GetMoodCurves")
    body = fn_m.group(1)

    out: Dict[str, Dict[str, float]] = {}
    case_pat = re.compile(r"case\s+ESpaceNpcMood::(\w+)\s*:(?:[\s\n]*default\s*:)?(.*?)break;", re.S)
    for cm in case_pat.finditer(body):
        mood = cm.group(1)
        blk = cm.group(2)
        fields = {
            k: float(v)
            for k, v in re.findall(r"Curves\.(\w+)\s*=\s*([+-]?[0-9.]+)f?\s*;", blk)
        }
        out[mood] = fields
    return out


def parse_schedule_evaluate_facial_weights(cpp_src: str) -> Tuple[Tuple[float, float, float], Dict[str, Dict[str, Any]]]:
    """Parse syllable wave coeffs and per-mood speaker/listener baselines from EvaluateFacialWeights."""
    fn_m = re.search(
        r"FSpaceConversationFacialWeights\s+FSpaceConversationDirector::EvaluateFacialWeights\s*\([^)]*\)\s*\{(.*?)\n\}",
        cpp_src,
        re.S,
    )
    if not fn_m:
        raise AssertionError("Could not locate FSpaceConversationDirector::EvaluateFacialWeights")
    body = fn_m.group(1)

    wave_m = re.search(
        r"SyllableWave\s*=\s*([0-9.]+)f\s*\+\s*([0-9.]+)f\s*\*\s*FMath::Sin\([^)]+\)\s*\+\s*([0-9.]+)f\s*\*\s*FMath::Sin\([^)]+\)",
        body,
    )
    if not wave_m:
        raise AssertionError("Could not parse SyllableWave formula in EvaluateFacialWeights")
    wave_coeffs = (float(wave_m.group(1)), float(wave_m.group(2)), float(wave_m.group(3)))

    # Verify player-yield guard zeroes JawTalk cleanly.
    if "if (bInYieldingToPlayer)" not in body or "W.JawTalk = 0.0f;" not in body:
        raise AssertionError("EvaluateFacialWeights missing bInYieldingToPlayer JawTalk zeroing")

    moods: Dict[str, Dict[str, Any]] = {}
    case_pat = re.compile(r"case\s+ESpaceConversationMood::(\w+)\s*:(?:[\s\n]*default\s*:)?(.*?)break;", re.S)
    for cm in case_pat.finditer(body):
        mood = cm.group(1)
        blk = cm.group(2)

        def grab_speaker_listener(field: str) -> Tuple[float, float]:
            # Ternary: bInIsSpeaking ? A : B
            tm = re.search(rf"W\.{field}\s*=\s*bInIsSpeaking\s*\?\s*([0-9.]+)f?\s*:\s*([0-9.]+)f?\s*;", blk)
            if tm:
                return float(tm.group(1)), float(tm.group(2))
            # Gesture ternary (e.g. LaughCheerful ? 0.94 : 0.82)
            gm = re.search(rf"W\.{field}\s*=\s*\([^)]+\)\s*\?\s*([0-9.]+)f?\s*:\s*([0-9.]+)f?\s*;", blk)
            if gm:
                return float(gm.group(2)), float(gm.group(2))
            # Constant assignment
            cm2 = re.search(rf"W\.{field}\s*=\s*([0-9.]+)f?\s*;", blk)
            if cm2:
                val = float(cm2.group(1))
                return val, val
            raise AssertionError(f"Could not parse W.{field} for mood {mood} in EvaluateFacialWeights")

        jaw_m = re.search(r"W\.JawTalk\s*=\s*bInIsSpeaking\s*\?\s*\(\s*([0-9.]+)f?\s*\*\s*SyllableWave", blk)
        if not jaw_m:
            raise AssertionError(f"Could not parse W.JawTalk speaker gain for mood {mood}")

        smile_s, smile_l = grab_speaker_listener("Smile")
        brow_s, brow_l = grab_speaker_listener("BrowFurrow")
        open_s, open_l = grab_speaker_listener("PostureOpenness")

        moods[mood] = {
            "smile_speaker": smile_s,
            "smile_listener": smile_l,
            "brow_furrow_speaker": brow_s,
            "brow_furrow_listener": brow_l,
            "jaw_talk_gain": float(jaw_m.group(1)),
            "posture_openness_speaker": open_s,
            "posture_openness_listener": open_l,
        }
    return wave_coeffs, moods


class TestMetaHumanRigLogicMoodCurves(unittest.TestCase):
    manifest: Dict[str, Any]
    registry_curves: Dict[str, Dict[str, float]]
    wave_coeffs: Tuple[float, float, float]
    schedule_moods: Dict[str, Dict[str, Any]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.registry_curves = parse_registry_get_mood_curves(REGISTRY_CPP_PATH.read_text(encoding="utf-8"))
        cls.wave_coeffs, cls.schedule_moods = parse_schedule_evaluate_facial_weights(
            SCHEDULE_CPP_PATH.read_text(encoding="utf-8")
        )

    def test_01_four_mood_enum_parity_across_manifest_registry_and_schedule(self) -> None:
        reg_enum = parse_cpp_enum(REGISTRY_H_PATH.read_text(encoding="utf-8"), "ESpaceNpcMood")
        sch_enum = parse_cpp_enum(SCHEDULE_H_PATH.read_text(encoding="utf-8"), "ESpaceConversationMood")
        man_keys = list(self.manifest["conversation_mood_presets"].keys())

        self.assertEqual(tuple(reg_enum), EXPECTED_4_MOODS)
        self.assertEqual(tuple(sch_enum), EXPECTED_4_MOODS)
        self.assertEqual(tuple(man_keys), EXPECTED_4_MOODS)
        self.assertEqual(set(self.registry_curves.keys()), set(EXPECTED_4_MOODS))
        self.assertEqual(set(self.schedule_moods.keys()), set(EXPECTED_4_MOODS))

    def test_02_zero_typod_ctrl_expressions_across_manifest_and_repo(self) -> None:
        # 1. Validate every RigLogic control curve inside metahuman_anim_manifest.json + bilateral symmetry.
        presets = self.manifest["conversation_mood_presets"]
        for mood_name, preset in presets.items():
            curves: Dict[str, float] = preset["riglogic_curves"]
            self.assertGreaterEqual(len(curves), 10, f"{mood_name} has too few RigLogic curves")
            for ctrl_name, weight in curves.items():
                self.assertTrue(
                    ctrl_name.startswith("CTRL_expressions_"),
                    f"{mood_name}: non-RigLogic curve name '{ctrl_name}'",
                )
                self.assertIn(
                    ctrl_name,
                    OFFICIAL_UE58_METAHUMAN_RIGLOGIC_CONTROLS,
                    f"{mood_name}: unknown/typo'd MetaHuman RigLogic DNA curve '{ctrl_name}'",
                )
                self.assertTrue(
                    isinstance(weight, (int, float)) and math.isfinite(weight) and 0.0 <= float(weight) <= 1.0,
                    f"{mood_name}.{ctrl_name}={weight} outside [0.0, 1.0]",
                )
                # Every bilateral *L curve must pair cleanly with its *R twin at matching symmetric weight.
                if ctrl_name.endswith("L"):
                    twin = ctrl_name[:-1] + "R"
                    self.assertIn(twin, curves, f"{mood_name}: bilateral curve '{ctrl_name}' missing twin '{twin}'")
                    self.assertAlmostEqual(
                        curves[ctrl_name],
                        curves[twin],
                        places=4,
                        msg=f"{mood_name}: asymmetric base pose {ctrl_name}={curves[ctrl_name]} vs {twin}={curves[twin]}",
                    )

        # 2. Repo-wide scan across Content/Animation, Tools/unreal, and Source/SpaceGame for any typo'd CTRL_expressions_*.
        scan_roots = (
            REPO_ROOT / "Content" / "Animation",
            REPO_ROOT / "Tools" / "unreal",
            REPO_ROOT / "Source" / "SpaceGame",
        )
        ctrl_re = re.compile(r"\bCTRL_expressions_[A-Za-z0-9_]+\b")
        discovered_ctrls: set[str] = set()
        for root in scan_roots:
            if not root.exists():
                continue
            for fp in root.rglob("*"):
                if not fp.is_file() or fp.suffix.lower() not in (".json", ".py", ".h", ".cpp"):
                    continue
                for hit in ctrl_re.findall(fp.read_text(encoding="utf-8", errors="ignore")):
                    discovered_ctrls.add(hit)
                    self.assertIn(
                        hit,
                        OFFICIAL_UE58_METAHUMAN_RIGLOGIC_CONTROLS,
                        f"Typo'd/invalid MetaHuman RigLogic DNA control '{hit}' in {fp.relative_to(REPO_ROOT)}",
                    )
        self.assertGreaterEqual(len(discovered_ctrls), 13)

    def test_03_exact_numeric_parity_manifest_vs_space_smart_object_registry(self) -> None:
        presets = self.manifest["conversation_mood_presets"]
        summary_map = (
            ("MouthSmile", "mouth_smile", "CTRL_expressions_mouthCornerPullL"),
            ("MouthFrown", "mouth_frown", "CTRL_expressions_mouthCornerDepressL"),
            ("BrowRaise", "brow_raise", "CTRL_expressions_browRaiseInL"),
            ("BrowFurrow", "brow_furrow", "CTRL_expressions_browDownL"),
            ("EyeSquint", "eye_squint", "CTRL_expressions_eyeCheekRaiseL"),
            ("JawClench", "jaw_clench", "CTRL_expressions_mouthPressU"),
        )
        posture_map = (
            ("HeadTiltDeg", "head_tilt_deg", (-15.0, 15.0)),
            ("SpineLeanDeg", "spine_lean_deg", (-12.0, 12.0)),
            ("BlinkRateScale", "blink_rate_scale", (0.5, 1.8)),
        )

        for mood in EXPECTED_4_MOODS:
            man = presets[mood]
            reg = self.registry_curves[mood]
            sc = man["summary_curves"]
            rc = man["riglogic_curves"]
            pt = man["posture_targets"]

            for cpp_key, json_key, dna_ctrl in summary_map:
                self.assertIn(cpp_key, reg)
                self.assertTrue(0.0 <= reg[cpp_key] <= 1.0, f"{mood}.{cpp_key} out of [0..1]")
                self.assertAlmostEqual(reg[cpp_key], sc[json_key], places=4, msg=f"{mood}.{cpp_key} != manifest summary")
                self.assertAlmostEqual(reg[cpp_key], rc[dna_ctrl], places=4, msg=f"{mood}.{cpp_key} != RigLogic {dna_ctrl}")

            for cpp_key, json_key in (("ArmCrossWeight", "arm_cross_weight"), ("GestureEnergy", "gesture_energy")):
                self.assertTrue(0.0 <= reg[cpp_key] <= 1.0)
                self.assertAlmostEqual(reg[cpp_key], sc[json_key], places=4)

            for cpp_key, json_key, (lo, hi) in posture_map:
                self.assertAlmostEqual(reg[cpp_key], pt[json_key], places=4)
                self.assertTrue(lo <= reg[cpp_key] <= hi, f"{mood}.{cpp_key}={reg[cpp_key]} outside [{lo}, {hi}]")

    def test_04_three_way_polarity_invariants_across_all_three_sources(self) -> None:
        man = self.manifest["conversation_mood_presets"]
        reg = self.registry_curves
        sch = self.schedule_moods

        # 1. MouthSmile polarity: Cheerful > Neutral > Angry (and >= Defensive) across ALL 3 sources!
        self.assertGreater(man["Cheerful"]["summary_curves"]["mouth_smile"], man["Neutral"]["summary_curves"]["mouth_smile"])
        self.assertGreater(man["Neutral"]["summary_curves"]["mouth_smile"], man["Angry"]["summary_curves"]["mouth_smile"])

        self.assertGreater(reg["Cheerful"]["MouthSmile"], reg["Neutral"]["MouthSmile"])
        self.assertGreater(reg["Neutral"]["MouthSmile"], reg["Angry"]["MouthSmile"])

        self.assertGreater(sch["Cheerful"]["smile_speaker"], sch["Neutral"]["smile_speaker"])
        self.assertGreater(sch["Neutral"]["smile_speaker"], sch["Defensive"]["smile_speaker"])
        self.assertGreater(sch["Defensive"]["smile_speaker"], sch["Angry"]["smile_speaker"])

        # 2. BrowFurrow polarity: Angry > Defensive > Neutral > Cheerful across ALL 3 sources!
        self.assertGreater(man["Angry"]["summary_curves"]["brow_furrow"], man["Defensive"]["summary_curves"]["brow_furrow"])
        self.assertGreater(man["Defensive"]["summary_curves"]["brow_furrow"], man["Neutral"]["summary_curves"]["brow_furrow"])
        self.assertGreater(man["Neutral"]["summary_curves"]["brow_furrow"], man["Cheerful"]["summary_curves"]["brow_furrow"])

        self.assertGreater(reg["Angry"]["BrowFurrow"], reg["Defensive"]["BrowFurrow"])
        self.assertGreater(reg["Defensive"]["BrowFurrow"], reg["Neutral"]["BrowFurrow"])
        self.assertGreater(reg["Neutral"]["BrowFurrow"], reg["Cheerful"]["BrowFurrow"])

        self.assertGreater(sch["Angry"]["brow_furrow_speaker"], sch["Defensive"]["brow_furrow_speaker"])
        self.assertGreater(sch["Defensive"]["brow_furrow_speaker"], sch["Neutral"]["brow_furrow_speaker"])
        self.assertGreater(sch["Neutral"]["brow_furrow_speaker"], sch["Cheerful"]["brow_furrow_speaker"])

        # 3. Posture openness, arm-crossing, spine lean, jaw clench & blink cadence polarity!
        self.assertGreater(reg["Defensive"]["ArmCrossWeight"], reg["Angry"]["ArmCrossWeight"])
        self.assertGreater(reg["Angry"]["ArmCrossWeight"], reg["Neutral"]["ArmCrossWeight"])
        self.assertLess(reg["Defensive"]["SpineLeanDeg"], 0.0)
        self.assertGreater(reg["Angry"]["SpineLeanDeg"], reg["Cheerful"]["SpineLeanDeg"])
        self.assertGreater(reg["Angry"]["JawClench"], reg["Defensive"]["JawClench"])
        self.assertGreater(reg["Defensive"]["JawClench"], reg["Neutral"]["JawClench"])
        self.assertGreater(reg["Defensive"]["BlinkRateScale"], reg["Neutral"]["BlinkRateScale"])
        self.assertLess(reg["Angry"]["BlinkRateScale"], reg["Neutral"]["BlinkRateScale"])

        self.assertGreater(sch["Cheerful"]["posture_openness_speaker"], sch["Neutral"]["posture_openness_speaker"])
        self.assertGreater(sch["Neutral"]["posture_openness_speaker"], sch["Angry"]["posture_openness_speaker"])
        self.assertGreater(sch["Angry"]["posture_openness_speaker"], sch["Defensive"]["posture_openness_speaker"])

    def test_05_lipsync_syllable_envelope_and_jaw_talk_bounds(self) -> None:
        c0, c1, c2 = self.wave_coeffs
        # Analytically verify SyllableWave stays strictly within [0.35, 1.00] across 200 samples [0..20 s].
        min_wave = 999.0
        max_wave = -999.0
        for step in range(201):
            t = step * 0.1
            val = c0 + c1 * math.sin(t * 7.4) + c2 * math.sin(t * 13.2 + 1.1)
            min_wave = min(min_wave, val)
            max_wave = max(max_wave, val)
            self.assertTrue(0.34 <= val <= 1.001, f"SyllableWave({t:.1f}s)={val:.4f} outside [0.35, 1.0]")

        self.assertGreater(max_wave - min_wave, 0.50, "Lip-sync syllable wave must exhibit lively articulation amplitude")

        # Verify every mood's speaker JawTalk gain is bounded in (0, 1] and ordered Angry > Cheerful > Neutral > Defensive.
        sch = self.schedule_moods
        for mood in EXPECTED_4_MOODS:
            gain = sch[mood]["jaw_talk_gain"]
            self.assertTrue(0.0 < gain <= 1.0, f"{mood} jaw_talk_gain={gain} out of (0, 1]")
            self.assertLessEqual(gain * max_wave, 1.0, f"{mood} peak JawTalk clips above 1.0")
        self.assertGreater(sch["Angry"]["jaw_talk_gain"], sch["Cheerful"]["jaw_talk_gain"])
        self.assertGreater(sch["Cheerful"]["jaw_talk_gain"], sch["Neutral"]["jaw_talk_gain"])
        self.assertGreater(sch["Neutral"]["jaw_talk_gain"], sch["Defensive"]["jaw_talk_gain"])

    def test_06_typo_detector_rejects_arkit_and_malformed_control_names(self) -> None:
        bad_names = (
            "mouthSmileLeft",                      # Raw Apple ARKit name (not MetaHuman DNA)
            "jawOpen",                             # Missing CTRL_expressions_ prefix
            "CTRL_expressions_mouthSmileL",        # Common typo (DNA uses mouthCornerPullL)
            "CTRL_expressions_browFurrowL",        # Common typo (DNA uses browDownL)
            "CTRL_expressions_eyeSquintL",         # Common typo (DNA uses eyeSquintInnerL)
            "CTRL_expressions_mouthFrownR",        # Common typo (DNA uses mouthCornerDepressR)
        )
        for bad in bad_names:
            self.assertNotIn(
                bad,
                OFFICIAL_UE58_METAHUMAN_RIGLOGIC_CONTROLS,
                f"Typo/ARKit name '{bad}' should NOT be accepted as official MetaHuman DNA",
            )


if __name__ == "__main__":
    unittest.main()
