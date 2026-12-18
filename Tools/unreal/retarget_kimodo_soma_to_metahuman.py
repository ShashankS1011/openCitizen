#!/usr/bin/env python3
"""UE 5.8.4 NVIDIA Kimodo SOMA-77 -> MetaHuman IK Retargeter & AnimGym Preview Pipeline.

`Tools/unreal/retarget_kimodo_soma_to_metahuman.py`

End-to-end UE 5.8.4 Editor Python pipeline (plus offline `--dry-run` validation) that:
  1. Auto-imports the SOMA-77 `.fbx` skeletal mesh (`SKM_SOMA_77.fbx`) + 5 PoC animation
     sequences (`kimodo_*.fbx`) from `SourceAssets/generated/kimodo_poc/fbx/` into
     `/Game/Animation/Imports/KimodoPoC/`.
  2. Programmatically builds `/Game/Animation/Retargeting/IK_SOMA_77` and
     `/Game/Animation/Retargeting/RTG_SOMA_To_MetaHuman`, mapping all SOMA-77 body,
     root, and (when present) 10 finger chains onto `/Game/Animation/Retargeting/IK_MetaHuman_Body`
     with exact bone-translation retargeting (`root = Animation`, `pelvis = AnimationScaled`,
     `ik_* = Animation`, all other bones = `Skeleton`).
  3. Batch-retargets all 5 clips via UE 5.8 `IKRetargetBatchOperation.duplicate_and_retarget`
     into `/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_kimodo_*`, emits the 18 FPS
     AnimGym preview manifest (`Saved/AnimGym/animgym_preview_kimodo_poc.json`), and logs
     the `[script] done` sentinel.

Usage Offline (macOS / CI, zero Unreal Engine dependency):
    python3 Tools/unreal/retarget_kimodo_soma_to_metahuman.py --dry-run

Usage Live Inside AWS UE 5.8.4 Editor Python:
    UnrealEditor-Cmd SpaceGame.uproject -run=pythonscript \
        -script="Tools/unreal/retarget_kimodo_soma_to_metahuman.py"
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    import unreal  # type: ignore[import-not-found]

    HAS_UNREAL = True
except ImportError:
    unreal = None
    HAS_UNREAL = False


# =============================================================================
# 1. Canonical Paths, Schemas & Ergonomic Standards
# =============================================================================

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
UNREAL_TOOLS_DIR = Path(__file__).resolve().parent
ERGONOMIC_STANDARDS_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "ergonomic_standards.json"
DEFAULT_FBX_INPUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "kimodo_poc" / "fbx"
DEFAULT_ANIMGYM_MANIFEST_PATH = REPO_ROOT / "Saved" / "AnimGym" / "animgym_preview_kimodo_poc.json"
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "kimodo_soma_retarget_poc_report.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

ANIMGYM_PREVIEW_SCHEMA = "spacegame_animgym_preview_manifest_v1"
REPORT_SCHEMA = "spacegame_kimodo_soma_retarget_poc_v1"

IMPORTS_UE_DIR = "/Game/Animation/Imports/KimodoPoC"
RETARGETED_UE_DIR = "/Game/Animation/MetaHuman/Retargeted/KimodoPoC"
IK_RIG_FOLDER = "/Game/Animation/Retargeting"

SOURCE_SKM_NAME = "SKM_SOMA_77"
SOURCE_SKM_UE_PATH = f"{IMPORTS_UE_DIR}/{SOURCE_SKM_NAME}"
SOURCE_IK_RIG_NAME = "IK_SOMA_77"
SOURCE_IK_RIG_PATH = f"{IK_RIG_FOLDER}/{SOURCE_IK_RIG_NAME}"
TARGET_IK_RIG_NAME = "IK_MetaHuman_Body"
TARGET_IK_RIG_PATH = f"{IK_RIG_FOLDER}/{TARGET_IK_RIG_NAME}"
RETARGETER_NAME = "RTG_SOMA_To_MetaHuman"
RETARGETER_PATH = f"{IK_RIG_FOLDER}/{RETARGETER_NAME}"

ANIMGYM_CAPTURE_FPS = 18
ANIMGYM_FRAMES_PER_CLIP = 18

TARGET_METAHUMAN_MESH_CANDIDATES: tuple[str, ...] = (
    "/Game/MetaHumans/MHC_pilot/Body/SKM_MHC_pilot_BodyMesh",
    "/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/f_med_nrw_body",
    "/Game/MetaHumans/Common/Male/Medium/NormalWeight/Body/m_med_nrw_body",
)

IK_AUX_BONES: tuple[str, ...] = (
    "ik_foot_root",
    "ik_foot_l",
    "ik_foot_r",
    "ik_hand_root",
    "ik_hand_gun",
    "ik_hand_l",
    "ik_hand_r",
)

# Exact UE 5.8 MetaHuman bone-translation retargeting policy:
#   - root    -> Animation       (preserves root motion displacement)
#   - pelvis  -> AnimationScaled (scales hip height proportionally to MetaHuman stature)
#   - ik_*    -> Animation       (preserves auxiliary hand/foot IK targets)
#   - others  -> Skeleton        (prevents bone stretching across SOMA-77 -> MetaHuman proportions)
BONE_TRANSLATION_RETARGET_POLICY: dict[str, str] = {
    "root": "Animation",
    "pelvis": "AnimationScaled",
    **{b: "Animation" for b in IK_AUX_BONES},
    "default_other_bones": "Skeleton",
}

SOMA_RETARGET_ROOT_CANDIDATES: tuple[str, ...] = ("Hips", "hips", "Pelvis", "pelvis")
SOMA_ROOT_BONE_CANDIDATES: tuple[str, ...] = ("Root", "root", "Hips", "hips")

MIN_VERIFIED_ARM_ALIGN_DEG = 10.0

# Ordered parent-to-child bone candidate tuples aligned from SOMA-77 horizontal T-pose to
# MetaHuman A-pose in `RTG_SOMA_To_MetaHuman`. Pelvis/Legs/Feet and Head leaf are intentionally
# excluded so locomotion, crouching, seated hips, supine bunk alignment, and ground contact stay intact.
SOMA_SOURCE_ALIGN_BONE_CANDIDATES: tuple[tuple[str, ...], ...] = (
    ("Spine1", "Spine", "spine_01"),
    ("Spine2", "spine_02"),
    ("Chest", "Spine3", "spine_05"),
    ("Neck1", "Neck", "neck_01"),
    ("Neck2", "neck_02"),
    ("LeftShoulder", "LeftClavicle", "clavicle_l"),
    ("LeftArm", "LeftUpperArm", "upperarm_l"),
    ("LeftForeArm", "LeftLowerArm", "lowerarm_l"),
    ("LeftHand", "LeftWrist", "hand_l"),
    ("RightShoulder", "RightClavicle", "clavicle_r"),
    ("RightArm", "RightUpperArm", "upperarm_r"),
    ("RightForeArm", "RightLowerArm", "lowerarm_r"),
    ("RightHand", "RightWrist", "hand_r"),
)

METAHUMAN_TARGET_ALIGN_BONE_CANDIDATES: tuple[tuple[str, ...], ...] = (
    ("spine_01",),
    ("spine_02",),
    ("spine_03",),
    ("spine_04",),
    ("spine_05",),
    ("neck_01",),
    ("neck_02",),
    ("clavicle_l",),
    ("upperarm_l",),
    ("lowerarm_l",),
    ("hand_l",),
    ("clavicle_r",),
    ("upperarm_r",),
    ("lowerarm_r",),
    ("hand_r",),
)

SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION: dict[str, Any] = {
    "source_rest_pose": "SOMA_77_TPose",
    "target_rest_pose": "MetaHuman_APose",
    "alignment_side": "SOURCE",
    "alignment_method": "CHAIN_TO_CHAIN",
    "upperarm_drop_deg": 45.0,
    "forearm_bend_deg": 15.0,
    "left_upperarm_bone_candidates": ("LeftArm", "LeftUpperArm", "upperarm_l"),
    "right_upperarm_bone_candidates": ("RightArm", "RightUpperArm", "upperarm_r"),
    "left_forearm_bone_candidates": ("LeftForeArm", "LeftLowerArm", "lowerarm_l"),
    "right_forearm_bone_candidates": ("RightForeArm", "RightLowerArm", "lowerarm_r"),
    "source_bones_to_align_ordered": tuple(c[0] for c in SOMA_SOURCE_ALIGN_BONE_CANDIDATES),
    "target_bones_to_align_ordered": tuple(c[0] for c in METAHUMAN_TARGET_ALIGN_BONE_CANDIDATES),
    "preserved_unaligned_chains": ("Root", "LeftLeg", "RightLeg"),
    "preserve_authored_fingers": True,
}


# =============================================================================
# 2. Complete SOMA-77 -> MetaHuman Chain Mapping Table (Body + Root + 10 Fingers)
# =============================================================================


@dataclass(frozen=True)
class SomaChainMapping:
    """Declarative mapping between one SOMA-77 bone chain and its MetaHuman target chain."""

    chain_name: str
    soma_start_candidates: tuple[str, ...]
    soma_end_candidates: tuple[str, ...]
    metahuman_start_bone: str
    metahuman_end_bone: str
    solver_mode: str
    translation_mode: str = "None"
    blend_to_source: float = 0.0
    ik_goal: str = ""
    soma_goal_bone_candidates: tuple[str, ...] = ()
    metahuman_goal_bone: str = ""
    optional_if_absent: bool = False
    is_finger: bool = False

    @property
    def primary_soma_start(self) -> str:
        return self.soma_start_candidates[0]

    @property
    def primary_soma_end(self) -> str:
        return self.soma_end_candidates[0]


SOMA77_TO_METAHUMAN_CHAINS: tuple[SomaChainMapping, ...] = (
    # Ground root chain (preserves locomotion root-motion delta when Root bone is present).
    SomaChainMapping(
        chain_name="Root",
        soma_start_candidates=("Root", "root"),
        soma_end_candidates=("Root", "root"),
        metahuman_start_bone="root",
        metahuman_end_bone="root",
        solver_mode="FK",
        translation_mode="GloballyScaled",
        blend_to_source=0.0,
        optional_if_absent=True,
    ),
    # Core 8 body chains matching SpaceGame's canonical IK_MetaHuman_Body layout:
    SomaChainMapping(
        chain_name="Spine",
        soma_start_candidates=("Spine1", "Spine", "spine_01"),
        soma_end_candidates=("Chest", "Spine3", "Spine2", "spine_05"),
        metahuman_start_bone="spine_01",
        metahuman_end_bone="spine_05",
        solver_mode="FK",
    ),
    SomaChainMapping(
        chain_name="Head",
        soma_start_candidates=("Neck1", "Neck", "neck_01"),
        soma_end_candidates=("Head", "head"),
        metahuman_start_bone="neck_01",
        metahuman_end_bone="head",
        solver_mode="FK",
    ),
    SomaChainMapping(
        chain_name="LeftClavicle",
        soma_start_candidates=("LeftShoulder", "LeftClavicle", "clavicle_l"),
        soma_end_candidates=("LeftShoulder", "LeftClavicle", "clavicle_l"),
        metahuman_start_bone="clavicle_l",
        metahuman_end_bone="clavicle_l",
        solver_mode="FK",
    ),
    SomaChainMapping(
        chain_name="RightClavicle",
        soma_start_candidates=("RightShoulder", "RightClavicle", "clavicle_r"),
        soma_end_candidates=("RightShoulder", "RightClavicle", "clavicle_r"),
        metahuman_start_bone="clavicle_r",
        metahuman_end_bone="clavicle_r",
        solver_mode="FK",
    ),
    SomaChainMapping(
        chain_name="LeftArm",
        soma_start_candidates=("LeftArm", "LeftUpperArm", "upperarm_l"),
        soma_end_candidates=("LeftHand", "LeftWrist", "hand_l"),
        metahuman_start_bone="upperarm_l",
        metahuman_end_bone="hand_l",
        solver_mode="IK_And_FK",
        ik_goal="hand_l_goal",
        soma_goal_bone_candidates=("LeftHand", "LeftWrist", "hand_l"),
        metahuman_goal_bone="hand_l",
    ),
    SomaChainMapping(
        chain_name="RightArm",
        soma_start_candidates=("RightArm", "RightUpperArm", "upperarm_r"),
        soma_end_candidates=("RightHand", "RightWrist", "hand_r"),
        metahuman_start_bone="upperarm_r",
        metahuman_end_bone="hand_r",
        solver_mode="IK_And_FK",
        ik_goal="hand_r_goal",
        soma_goal_bone_candidates=("RightHand", "RightWrist", "hand_r"),
        metahuman_goal_bone="hand_r",
    ),
    SomaChainMapping(
        chain_name="LeftLeg",
        soma_start_candidates=("LeftLeg", "LeftUpLeg", "LeftThigh", "thigh_l"),
        soma_end_candidates=("LeftToeBase", "LeftToe", "LeftFoot", "ball_l"),
        metahuman_start_bone="thigh_l",
        metahuman_end_bone="ball_l",
        solver_mode="IK_FootLock",
        blend_to_source=1.0,
        ik_goal="foot_l_goal",
        soma_goal_bone_candidates=("LeftFoot", "LeftAnkle", "foot_l"),
        metahuman_goal_bone="foot_l",
    ),
    SomaChainMapping(
        chain_name="RightLeg",
        soma_start_candidates=("RightLeg", "RightUpLeg", "RightThigh", "thigh_r"),
        soma_end_candidates=("RightToeBase", "RightToe", "RightFoot", "ball_r"),
        metahuman_start_bone="thigh_r",
        metahuman_end_bone="ball_r",
        solver_mode="IK_FootLock",
        blend_to_source=1.0,
        ik_goal="foot_r_goal",
        soma_goal_bone_candidates=("RightFoot", "RightAnkle", "foot_r"),
        metahuman_goal_bone="foot_r",
    ),
    # 10 SOMA-77 finger chains (strictly FK, translation_mode=None, mapped whenever present on skeleton):
    SomaChainMapping(
        chain_name="LeftThumb",
        soma_start_candidates=("LeftHandThumb1", "LeftThumb1", "thumb_01_l"),
        soma_end_candidates=("LeftHandThumb3", "LeftThumb3", "LeftHandThumb2", "thumb_03_l"),
        metahuman_start_bone="thumb_01_l",
        metahuman_end_bone="thumb_03_l",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="LeftIndex",
        soma_start_candidates=("LeftHandIndex1", "LeftIndex1", "index_01_l"),
        soma_end_candidates=("LeftHandIndex3", "LeftIndex3", "index_03_l"),
        metahuman_start_bone="index_01_l",
        metahuman_end_bone="index_03_l",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="LeftMiddle",
        soma_start_candidates=("LeftHandMiddle1", "LeftMiddle1", "middle_01_l"),
        soma_end_candidates=("LeftHandMiddle3", "LeftMiddle3", "middle_03_l"),
        metahuman_start_bone="middle_01_l",
        metahuman_end_bone="middle_03_l",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="LeftRing",
        soma_start_candidates=("LeftHandRing1", "LeftRing1", "ring_01_l"),
        soma_end_candidates=("LeftHandRing3", "LeftRing3", "ring_03_l"),
        metahuman_start_bone="ring_01_l",
        metahuman_end_bone="ring_03_l",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="LeftPinky",
        soma_start_candidates=("LeftHandPinky1", "LeftHandLittle1", "LeftPinky1", "pinky_01_l"),
        soma_end_candidates=("LeftHandPinky3", "LeftHandLittle3", "LeftPinky3", "pinky_03_l"),
        metahuman_start_bone="pinky_01_l",
        metahuman_end_bone="pinky_03_l",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="RightThumb",
        soma_start_candidates=("RightHandThumb1", "RightThumb1", "thumb_01_r"),
        soma_end_candidates=("RightHandThumb3", "RightThumb3", "RightHandThumb2", "thumb_03_r"),
        metahuman_start_bone="thumb_01_r",
        metahuman_end_bone="thumb_03_r",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="RightIndex",
        soma_start_candidates=("RightHandIndex1", "RightIndex1", "index_01_r"),
        soma_end_candidates=("RightHandIndex3", "RightIndex3", "index_03_r"),
        metahuman_start_bone="index_01_r",
        metahuman_end_bone="index_03_r",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="RightMiddle",
        soma_start_candidates=("RightHandMiddle1", "RightMiddle1", "middle_01_r"),
        soma_end_candidates=("RightHandMiddle3", "RightMiddle3", "middle_03_r"),
        metahuman_start_bone="middle_01_r",
        metahuman_end_bone="middle_03_r",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="RightRing",
        soma_start_candidates=("RightHandRing1", "RightRing1", "ring_01_r"),
        soma_end_candidates=("RightHandRing3", "RightRing3", "ring_03_r"),
        metahuman_start_bone="ring_01_r",
        metahuman_end_bone="ring_03_r",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
    SomaChainMapping(
        chain_name="RightPinky",
        soma_start_candidates=("RightHandPinky1", "RightHandLittle1", "RightPinky1", "pinky_01_r"),
        soma_end_candidates=("RightHandPinky3", "RightHandLittle3", "RightPinky3", "pinky_03_r"),
        metahuman_start_bone="pinky_01_r",
        metahuman_end_bone="pinky_03_r",
        solver_mode="FK",
        optional_if_absent=True,
        is_finger=True,
    ),
)

CORE_REQUIRED_CHAINS: tuple[str, ...] = (
    "Spine",
    "Head",
    "LeftClavicle",
    "RightClavicle",
    "LeftArm",
    "RightArm",
    "LeftLeg",
    "RightLeg",
)

FINGER_CHAIN_NAMES: tuple[str, ...] = (
    "LeftThumb",
    "LeftIndex",
    "LeftMiddle",
    "LeftRing",
    "LeftPinky",
    "RightThumb",
    "RightIndex",
    "RightMiddle",
    "RightRing",
    "RightPinky",
)


# =============================================================================
# 3. 5-Clip Kimodo PoC Retarget Manifest
# =============================================================================


@dataclass(frozen=True)
class KimodoRetargetClipSpec:
    clip_id: str
    fbx_filename: str
    imported_ue_path: str
    target_ue_path: str
    category: str
    stance: str
    ergonomic_profile: str
    ergonomic_archetype: str
    root_motion: bool
    loopable: bool
    duration_sec: float
    animgym_camera: str
    notes: str


KIMODO_RETARGET_CLIPS: tuple[KimodoRetargetClipSpec, ...] = (
    KimodoRetargetClipSpec(
        clip_id="kimodo_rifle_patrol_lowready",
        fbx_filename="kimodo_rifle_patrol_lowready.fbx",
        imported_ue_path=f"{IMPORTS_UE_DIR}/kimodo_rifle_patrol_lowready",
        target_ue_path=f"{RETARGETED_UE_DIR}/MH_kimodo_rifle_patrol_lowready",
        category="patrol",
        stance="rifle_low_ready",
        ergonomic_profile="weapon_rifle",
        ergonomic_archetype="weapons_rifle_and_pistol",
        root_motion=True,
        loopable=True,
        duration_sec=3.0,
        animgym_camera="combat_3q_full",
        notes="Relaxed muzzle-down tactical rifle patrol walk (loopable, 3.0 s).",
    ),
    KimodoRetargetClipSpec(
        clip_id="kimodo_division_cover_peek",
        fbx_filename="kimodo_division_cover_peek.fbx",
        imported_ue_path=f"{IMPORTS_UE_DIR}/kimodo_division_cover_peek",
        target_ue_path=f"{RETARGETED_UE_DIR}/MH_kimodo_division_cover_peek",
        category="cover",
        stance="cover_low",
        ergonomic_profile="weapon_rifle",
        ergonomic_archetype="weapons_rifle_and_pistol",
        root_motion=False,
        loopable=False,
        duration_sec=4.0,
        animgym_camera="cover_corner_3q",
        notes="Crouched behind 1.05 m low cover, peeking up to aim over barricade, then ducking down (4.0 s).",
    ),
    KimodoRetargetClipSpec(
        clip_id="kimodo_diner_seated_drink",
        fbx_filename="kimodo_diner_seated_drink.fbx",
        imported_ue_path=f"{IMPORTS_UE_DIR}/kimodo_diner_seated_drink",
        target_ue_path=f"{RETARGETED_UE_DIR}/MH_kimodo_diner_seated_drink",
        category="living",
        stance="seated_social",
        ergonomic_profile="sit_diner_booth",
        ergonomic_archetype="seated_dining_office_booth",
        root_motion=False,
        loopable=False,
        duration_sec=4.0,
        animgym_camera="smart_object_3q",
        notes="Seated at 0.48 m diner booth / 0.76 m table, picking up mug, taking a sip, setting it down (4.0 s).",
    ),
    KimodoRetargetClipSpec(
        clip_id="kimodo_workbench_wrench_repair",
        fbx_filename="kimodo_workbench_wrench_repair.fbx",
        imported_ue_path=f"{IMPORTS_UE_DIR}/kimodo_workbench_wrench_repair",
        target_ue_path=f"{RETARGETED_UE_DIR}/MH_kimodo_workbench_wrench_repair",
        category="living",
        stance="standing_interact",
        ergonomic_profile="stand_workbench_repair",
        ergonomic_archetype="standing_console_intercom_workbench",
        root_motion=False,
        loopable=True,
        duration_sec=4.0,
        animgym_camera="smart_object_3q",
        notes="Standing at 0.95 m industrial workbench tightening bolts with wrench (loopable, 4.0 s).",
    ),
    KimodoRetargetClipSpec(
        clip_id="kimodo_bunk_lie_sleep",
        fbx_filename="kimodo_bunk_lie_sleep.fbx",
        imported_ue_path=f"{IMPORTS_UE_DIR}/kimodo_bunk_lie_sleep",
        target_ue_path=f"{RETARGETED_UE_DIR}/MH_kimodo_bunk_lie_sleep",
        category="living",
        stance="supine_bunk",
        ergonomic_profile="lie_bunk_sleep",
        ergonomic_archetype="bed_and_crew_bunk",
        root_motion=True,
        loopable=False,
        duration_sec=4.0,
        animgym_camera="smart_object_3q",
        notes="Climbing onto 0.52 m crew bunk mattress and lying down relaxed on back/side to sleep (4.0 s).",
    ),
)


# =============================================================================
# 4. Pure-Python Bone Policy, Alias Resolution & AnimGym Manifest Builders
# =============================================================================


def resolve_bone_translation_mode(bone_name: str) -> str:
    """Returns exact UE 5.8 bone-translation retargeting policy for a target MetaHuman bone."""
    low = str(bone_name).strip().lower()
    if low == "root":
        return BONE_TRANSLATION_RETARGET_POLICY["root"]
    if low == "pelvis":
        return BONE_TRANSLATION_RETARGET_POLICY["pelvis"]
    if low in BONE_TRANSLATION_RETARGET_POLICY:
        return BONE_TRANSLATION_RETARGET_POLICY[low]
    return BONE_TRANSLATION_RETARGET_POLICY["default_other_bones"]


def resolve_first_present_bone(
    candidates: Sequence[str],
    available_bones: set[str] | frozenset[str] | Sequence[str],
) -> str | None:
    """Resolves the first matching bone name from `candidates` (exact match, then case-insensitive)."""
    avail_list = list(available_bones)
    exact_set = set(avail_list)
    for cand in candidates:
        if cand in exact_set:
            return cand
    lower_map = {b.lower(): b for b in avail_list}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    return None


def resolve_soma_chains_for_bone_set(
    available_bones: set[str] | frozenset[str] | Sequence[str],
    chains: Sequence[SomaChainMapping] = SOMA77_TO_METAHUMAN_CHAINS,
) -> list[dict[str, Any]]:
    """Resolves every mappable SOMA-77 chain against a concrete skeleton bone set."""
    resolved: list[dict[str, Any]] = []
    for ch in chains:
        start_bone = resolve_first_present_bone(ch.soma_start_candidates, available_bones)
        end_bone = resolve_first_present_bone(ch.soma_end_candidates, available_bones)
        if not start_bone or not end_bone:
            if ch.optional_if_absent:
                continue
            # Fall back to canonical primary names if skeleton inspection returned an empty list
            if not available_bones:
                start_bone = ch.primary_soma_start
                end_bone = ch.primary_soma_end
            else:
                continue
        goal_bone = (
            resolve_first_present_bone(ch.soma_goal_bone_candidates, available_bones)
            if ch.soma_goal_bone_candidates
            else None
        )
        if ch.ik_goal and not goal_bone:
            goal_bone = end_bone
        resolved.append(
            {
                "chain_name": ch.chain_name,
                "soma_start_bone": start_bone,
                "soma_end_bone": end_bone,
                "soma_goal_bone": goal_bone or "",
                "metahuman_start_bone": ch.metahuman_start_bone,
                "metahuman_end_bone": ch.metahuman_end_bone,
                "metahuman_goal_bone": ch.metahuman_goal_bone,
                "ik_goal": ch.ik_goal,
                "solver_mode": ch.solver_mode,
                "translation_mode": ch.translation_mode,
                "blend_to_source": ch.blend_to_source,
                "is_finger": ch.is_finger,
            }
        )
    return resolved


def quat_angle_deg(quat: Any) -> float:
    """Returns shortest-arc rotation angle in degrees `[0, 180]` for an `unreal.Quat` or `(x, y, z, w)`."""
    if quat is None:
        return 0.0
    if hasattr(quat, "w"):
        x = float(getattr(quat, "x", 0.0))
        y = float(getattr(quat, "y", 0.0))
        z = float(getattr(quat, "z", 0.0))
        w = float(quat.w)
    else:
        x, y, z, w = (float(quat[0]), float(quat[1]), float(quat[2]), float(quat[3]))
    norm = math.sqrt(x * x + y * y + z * z + w * w)
    if norm <= 1e-8:
        return 0.0
    w_clamped = max(-1.0, min(1.0, abs(w) / norm))
    return math.degrees(2.0 * math.acos(w_clamped))


def resolve_retarget_pose_alignment_bones(
    available_bones: set[str] | frozenset[str] | Sequence[str],
    *,
    side: str = "SOURCE",
) -> list[str]:
    """Resolves ordered parent-to-child upper-body/arm bones for T-pose -> A-pose alignment.

    Intentionally excludes Root, Hips/pelvis, Legs/Feet, Head leaf, and Fingers so locomotion,
    ground contact, head pitch, and authored finger curl remain undisturbed.
    """
    candidates_table = (
        SOMA_SOURCE_ALIGN_BONE_CANDIDATES
        if str(side).upper() == "SOURCE"
        else METAHUMAN_TARGET_ALIGN_BONE_CANDIDATES
    )
    avail = list(available_bones)
    if not avail:
        return [c[0] for c in candidates_table]
    resolved: list[str] = []
    seen: set[str] = set()
    for cands in candidates_table:
        hit = resolve_first_present_bone(cands, avail)
        if hit and hit not in seen:
            resolved.append(hit)
            seen.add(hit)
    return resolved


def resolve_preserved_unaligned_bones(
    available_bones: set[str] | frozenset[str] | Sequence[str],
    *,
    side: str = "SOURCE",
) -> list[str]:
    """Returns bones whose retarget pose must stay at reference identity (root, pelvis, legs, head, fingers)."""
    aligned = set(resolve_retarget_pose_alignment_bones(available_bones, side=side))
    return [b for b in available_bones if b not in aligned]


def compute_soma_apose_fallback_offsets(
    available_bones: set[str] | frozenset[str] | Sequence[str],
) -> list[dict[str, Any]]:
    """Deterministic axis-angle local offsets transforming SOMA-77 T-pose arms into MetaHuman A-pose.

    Verified against `SKM_SOMA_77.fbx` local bone axes:
      - `LeftArm`  (`localY=(-1,0,0)`, `localX=(0,0,-1)`, `localZ=(0,+1,0)`): `-45°` about local `Z` drops arm down.
      - `RightArm` (`localY=(+1,0,0)`, `localX=(0,0,+1)`, `localZ=(0,+1,0)`): `+45°` about local `Z` drops arm down.
      - `LeftForeArm` / `RightForeArm`: `+15°` about local `X` adds natural forward A-pose elbow pre-bend.
    """
    drop_deg = float(SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION["upperarm_drop_deg"])
    bend_deg = float(SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION["forearm_bend_deg"])
    specs = (
        (SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION["left_upperarm_bone_candidates"], (0.0, 0.0, 1.0), -drop_deg),
        (SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION["right_upperarm_bone_candidates"], (0.0, 0.0, 1.0), +drop_deg),
        (SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION["left_forearm_bone_candidates"], (1.0, 0.0, 0.0), +bend_deg),
        (SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION["right_forearm_bone_candidates"], (1.0, 0.0, 0.0), +bend_deg),
    )
    avail = list(available_bones)
    offsets: list[dict[str, Any]] = []
    for cands, axis, deg in specs:
        bone = resolve_first_present_bone(cands, avail) if avail else cands[0]
        if bone:
            half_rad = math.radians(deg) * 0.5
            s = math.sin(half_rad)
            c = math.cos(half_rad)
            offsets.append(
                {
                    "bone": bone,
                    "axis": axis,
                    "angle_deg": deg,
                    "quat_xyzw": (axis[0] * s, axis[1] * s, axis[2] * s, c),
                }
            )
    return offsets


def load_ergonomic_standards(path: Path = ERGONOMIC_STANDARDS_PATH) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Ergonomic standards file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def build_animgym_preview_manifest(
    clips: Sequence[KimodoRetargetClipSpec] = KIMODO_RETARGET_CLIPS,
    *,
    ergonomic_standards_path: Path = ERGONOMIC_STANDARDS_PATH,
) -> dict[str, Any]:
    """Builds the canonical 18 FPS AnimGym preview manifest (`Saved/AnimGym/animgym_preview_kimodo_poc.json`)."""
    standards = load_ergonomic_standards(ergonomic_standards_path)
    archetypes = standards.get("archetypes", {})
    pack_id = "kimodo_poc"

    animgym_clips: list[dict[str, Any]] = []
    for clip in clips:
        arch = archetypes.get(clip.ergonomic_archetype, {})
        metrics = dict(arch.get("canonical_metrics") or arch.get("canonical_frame") or {})
        mh_stem = clip.target_ue_path.rsplit("/", 1)[-1]
        animgym_clips.append(
            {
                "clip_id": f"{pack_id}_{mh_stem.lower()}",
                "sequence_ue_path": clip.target_ue_path,
                "montage_ue_path": None,
                "category": clip.category,
                "stance": clip.stance,
                "ergonomic_profile": clip.ergonomic_profile,
                "ergonomic_metrics": metrics,
                "camera_preset": clip.animgym_camera,
                "fps": ANIMGYM_CAPTURE_FPS,
                "frame_count": ANIMGYM_FRAMES_PER_CLIP,
                "frame_dt_sec": round(1.0 / ANIMGYM_CAPTURE_FPS, 6),
                "loopable": clip.loopable,
                "root_motion": clip.root_motion,
                "output_frame_pattern": f"Saved/AnimGym/{pack_id}/anim_gym_{mh_stem.lower()}_f%02d.png",
                "output_gif_path": f"Saved/AnimGym/{pack_id}/anim_gym_{mh_stem.lower()}.gif",
                "output_mp4_path": f"Saved/AnimGym/{pack_id}/anim_gym_{mh_stem.lower()}.mp4",
            }
        )

    return {
        "schema": ANIMGYM_PREVIEW_SCHEMA,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pack_id": pack_id,
        "pack_title": "NVIDIA Kimodo (Kimodo-SOMA-RP) 5-Clip MetaHuman Proof-of-Concept",
        "source_skeleton": "SOMA-77",
        "ik_rig_source": SOURCE_IK_RIG_PATH,
        "ik_rig_target": TARGET_IK_RIG_PATH,
        "retargeter_path": RETARGETER_PATH,
        "capture_fps": ANIMGYM_CAPTURE_FPS,
        "frames_per_clip": ANIMGYM_FRAMES_PER_CLIP,
        "output_root": f"Saved/AnimGym/{pack_id}",
        "stitch_command": (
            f"/opt/homebrew/bin/python3 Tools/stitch_anim_gym.py "
            f"--input-dir Saved/AnimGym/{pack_id} "
            f"--output-dir Saved/AnimGym/{pack_id}/review "
            f"--fps {ANIMGYM_CAPTURE_FPS}"
        ),
        "clip_count": len(animgym_clips),
        "clips": animgym_clips,
    }


def validate_retarget_spec(
    clips: Sequence[KimodoRetargetClipSpec] = KIMODO_RETARGET_CLIPS,
    *,
    ergonomic_standards_path: Path = ERGONOMIC_STANDARDS_PATH,
) -> dict[str, Any]:
    """Validates SOMA-77 -> MetaHuman chain completeness, bone-translation policy, and clip specs."""
    errors: list[str] = []
    chain_names = {c.chain_name for c in SOMA77_TO_METAHUMAN_CHAINS}

    for req in CORE_REQUIRED_CHAINS:
        if req not in chain_names:
            errors.append(f"Missing required core chain mapping: {req}")
    for finger in FINGER_CHAIN_NAMES:
        if finger not in chain_names:
            errors.append(f"Missing required finger chain mapping: {finger}")
    if "Root" not in chain_names:
        errors.append("Missing Root chain mapping")

    # Verify exact bone-translation retargeting policy invariants.
    if resolve_bone_translation_mode("root") != "Animation":
        errors.append("Bone translation policy violation: root must be 'Animation'")
    if resolve_bone_translation_mode("pelvis") != "AnimationScaled":
        errors.append("Bone translation policy violation: pelvis must be 'AnimationScaled'")
    if resolve_bone_translation_mode("spine_01") != "Skeleton":
        errors.append("Bone translation policy violation: non-root/non-pelvis bones must be 'Skeleton'")
    for ik_bone in IK_AUX_BONES:
        if resolve_bone_translation_mode(ik_bone) != "Animation":
            errors.append(f"Bone translation policy violation: {ik_bone} must be 'Animation'")

    standards = load_ergonomic_standards(ergonomic_standards_path)
    archetypes = standards.get("archetypes", {})
    seen_targets: set[str] = set()
    for clip in clips:
        if not clip.target_ue_path.startswith(f"{RETARGETED_UE_DIR}/MH_kimodo_"):
            errors.append(f"{clip.clip_id}: target_ue_path must start with {RETARGETED_UE_DIR}/MH_kimodo_")
        if clip.target_ue_path in seen_targets:
            errors.append(f"Duplicate target_ue_path: {clip.target_ue_path}")
        seen_targets.add(clip.target_ue_path)
        if clip.ergonomic_archetype not in archetypes:
            errors.append(f"{clip.clip_id}: unknown ergonomic_archetype {clip.ergonomic_archetype!r}")

    return {
        "valid": len(errors) == 0,
        "total_chains": len(SOMA77_TO_METAHUMAN_CHAINS),
        "core_body_chains": len(CORE_REQUIRED_CHAINS),
        "finger_chains": len(FINGER_CHAIN_NAMES),
        "has_root_chain": "Root" in chain_names,
        "clip_count": len(clips),
        "errors": errors,
    }


# =============================================================================
# 5. Live UE 5.8.4 Editor Python Execution Helpers
# =============================================================================


def _log(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log(f"[KimodoSomaRetarget] {msg}")
    else:
        print(f"[KimodoSomaRetarget] {msg}")


def _warn(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log_warning(f"[KimodoSomaRetarget] {msg}")
    else:
        print(f"[KimodoSomaRetarget][WARN] {msg}", file=sys.stderr)


def _normalize_ue_pkg(path: str) -> str:
    clean = str(path or "").strip().replace("\\", "/").rstrip("/")
    if "." in clean.rsplit("/", 1)[-1]:
        clean = clean.rsplit(".", 1)[0]
    return clean


def _ue_asset_exists(ue_pkg: str) -> bool:
    if not HAS_UNREAL:
        return False
    return bool(unreal.EditorAssetLibrary.does_asset_exist(_normalize_ue_pkg(ue_pkg)))


def _ue_load_asset(ue_pkg: str) -> Any:
    if not HAS_UNREAL:
        return None
    norm = _normalize_ue_pkg(ue_pkg)
    if not unreal.EditorAssetLibrary.does_asset_exist(norm):
        return None
    return unreal.EditorAssetLibrary.load_asset(norm)


def _ue_ensure_directory(ue_dir: str) -> None:
    if HAS_UNREAL and not unreal.EditorAssetLibrary.does_directory_exist(ue_dir):
        unreal.EditorAssetLibrary.make_directory(ue_dir)


def _ue_save_asset(asset: Any, ue_pkg: str = "") -> bool:
    if not HAS_UNREAL or asset is None:
        return False
    eal = unreal.EditorAssetLibrary
    try:
        return bool(eal.save_loaded_asset(asset, False))
    except TypeError:
        try:
            return bool(eal.save_loaded_asset(asset))
        except Exception as exc:
            _warn(f"save_loaded_asset notice ({ue_pkg}): {exc}")
    except Exception as exc:
        _warn(f"save_loaded_asset notice ({ue_pkg}): {exc}")
    return False


def _create_or_load_asset_ue(
    name: str,
    folder: str,
    asset_cls_names: tuple[str, ...],
    factory_cls_names: tuple[str, ...] = (),
) -> tuple[Any, bool, str]:
    asset_path = f"{folder.rstrip('/')}/{name}"
    if not HAS_UNREAL:
        return None, False, "offline"
    _ue_ensure_directory(folder)
    if _ue_asset_exists(asset_path):
        loaded = _ue_load_asset(asset_path)
        if loaded is not None:
            return loaded, False, "existing"

    asset_cls = next((getattr(unreal, c, None) for c in asset_cls_names if getattr(unreal, c, None) is not None), None)
    if asset_cls is None:
        return None, False, f"missing_class:{','.join(asset_cls_names)}"

    factory = None
    for fname in factory_cls_names:
        fcls = getattr(unreal, fname, None)
        if fcls is not None:
            try:
                factory = fcls()
                break
            except Exception:
                factory = None

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    created = None
    for fac in ([factory, None] if factory is not None else [None]):
        try:
            created = asset_tools.create_asset(name, folder, asset_cls, fac)
            if created is not None:
                break
        except Exception as exc:
            _warn(f"create_asset attempt ({asset_path}): {exc}")
    if created is not None:
        _ue_save_asset(created, asset_path)
        return created, True, "created"
    return None, False, "create_returned_none"


def _get_skeleton_from_mesh_ue(mesh_obj: Any) -> Any:
    if mesh_obj is None:
        return None
    for getter in (
        lambda m: m.get_skeleton() if hasattr(m, "get_skeleton") else None,
        lambda m: m.get_editor_property("skeleton") if hasattr(m, "get_editor_property") else None,
    ):
        try:
            sk = getter(mesh_obj)
            if sk is not None:
                return sk
        except Exception:
            continue
    return None


def _get_skeleton_bone_names_ue(skeleton_asset: Any) -> list[str]:
    if not HAS_UNREAL or skeleton_asset is None:
        return []
    names: list[str] = []
    try:
        if hasattr(skeleton_asset, "get_bone_name") and hasattr(skeleton_asset, "get_editor_property"):
            bone_tree = skeleton_asset.get_editor_property("bone_tree")
            for idx in range(len(bone_tree) if bone_tree is not None else 0):
                names.append(str(skeleton_asset.get_bone_name(idx)))
    except Exception:
        pass
    return names


def _apply_metahuman_bone_translation_policy_ue(target_skeleton: Any) -> int:
    """Applies exact bone-translation retargeting policy (`root=Animation`, `pelvis=AnimationScaled`, others=`Skeleton`)."""
    if not HAS_UNREAL or target_skeleton is None:
        return 0
    enum_cls = getattr(unreal, "BoneTranslationRetargetingMode", None)
    if enum_cls is None or not hasattr(target_skeleton, "set_bone_translation_retargeting_mode"):
        _warn("USkeleton.set_bone_translation_retargeting_mode unavailable in this UE build.")
        return 0

    mode_map = {
        "Animation": getattr(enum_cls, "ANIMATION", None),
        "AnimationScaled": getattr(enum_cls, "ANIMATION_SCALED", None),
        "Skeleton": getattr(enum_cls, "SKELETON", None),
    }
    if any(v is None for v in mode_map.values()):
        return 0

    bone_names = _get_skeleton_bone_names_ue(target_skeleton)
    if not bone_names:
        return 0

    updated = 0
    for idx, bname in enumerate(bone_names):
        try:
            mode = mode_map[resolve_bone_translation_mode(bname)]
            target_skeleton.set_bone_translation_retargeting_mode(idx, mode, False)
            updated += 1
        except Exception as exc:
            _warn(f"Bone translation mode warning on {bname}: {exc}")
    _ue_save_asset(target_skeleton)
    return updated


def _import_soma_fbx_assets_ue(
    fbx_dir: Path,
    clips: Sequence[KimodoRetargetClipSpec],
    *,
    overwrite: bool,
) -> dict[str, Any]:
    """Step 1: Imports SOMA-77 reference SkeletalMesh + 5 animation `.fbx` files into `/Game/Animation/Imports/KimodoPoC/`."""
    summary: dict[str, Any] = {
        "soma_mesh_ue_path": "",
        "soma_skeleton_ue_path": "",
        "imported_anims": [],
        "skipped_existing": [],
        "missing_fbx": [],
        "errors": [],
    }
    if not HAS_UNREAL:
        return summary

    _ue_ensure_directory(IMPORTS_UE_DIR)
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

    # 1a. Import reference SOMA-77 SkeletalMesh + Skeleton (`SKM_SOMA_77.fbx`).
    ref_skm_disk = fbx_dir / f"{SOURCE_SKM_NAME}.fbx"
    soma_mesh = _ue_load_asset(SOURCE_SKM_UE_PATH)
    if (soma_mesh is None or overwrite) and ref_skm_disk.is_file():
        task = unreal.AssetImportTask()
        task.filename = str(ref_skm_disk)
        task.destination_path = IMPORTS_UE_DIR
        task.destination_name = SOURCE_SKM_NAME
        task.automated = True
        task.save = True
        task.replace_existing = True
        opts = unreal.FbxImportUI()
        opts.import_mesh = True
        opts.import_as_skeletal = True
        opts.import_animations = False
        opts.import_materials = False
        opts.import_textures = False
        opts.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
        task.options = opts
        try:
            asset_tools.import_asset_tasks([task])
            soma_mesh = _ue_load_asset(SOURCE_SKM_UE_PATH)
        except Exception as exc:
            summary["errors"].append(f"Failed importing {ref_skm_disk}: {exc}")

    if soma_mesh is None:
        summary["errors"].append(
            f"SOMA-77 SkeletalMesh not found at {SOURCE_SKM_UE_PATH} (disk: {ref_skm_disk})"
        )
        return summary

    soma_skel = _get_skeleton_from_mesh_ue(soma_mesh)
    summary["soma_mesh_ue_path"] = _normalize_ue_pkg(soma_mesh.get_path_name())
    summary["soma_skeleton_ue_path"] = (
        _normalize_ue_pkg(soma_skel.get_path_name()) if soma_skel is not None else ""
    )

    # 1b. Import all 5 clip FBX files onto the shared SOMA-77 USkeleton.
    anim_tasks: list[tuple[Any, KimodoRetargetClipSpec]] = []
    for clip in clips:
        if _ue_asset_exists(clip.imported_ue_path) and not overwrite:
            summary["skipped_existing"].append(clip.imported_ue_path)
            continue
        fbx_disk = fbx_dir / clip.fbx_filename
        if not fbx_disk.is_file():
            summary["missing_fbx"].append(str(fbx_disk))
            continue

        task = unreal.AssetImportTask()
        task.filename = str(fbx_disk)
        task.destination_path = IMPORTS_UE_DIR
        task.destination_name = clip.clip_id
        task.automated = True
        task.save = True
        task.replace_existing = True

        opts = unreal.FbxImportUI()
        opts.import_mesh = False
        opts.import_as_skeletal = False
        opts.import_animations = True
        opts.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
        if soma_skel is not None:
            opts.skeleton = soma_skel
        try:
            anim_data = opts.anim_sequence_import_data
            if hasattr(anim_data, "animation_length"):
                anim_data.animation_length = unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME
            if hasattr(anim_data, "use_default_sample_rate"):
                anim_data.use_default_sample_rate = False
            if hasattr(anim_data, "custom_sample_rate"):
                anim_data.custom_sample_rate = 30
        except Exception:
            pass
        task.options = opts
        anim_tasks.append((task, clip))

    if anim_tasks:
        try:
            asset_tools.import_asset_tasks([t[0] for t in anim_tasks])
            for _task, clip in anim_tasks:
                if _ue_asset_exists(clip.imported_ue_path):
                    summary["imported_anims"].append(clip.imported_ue_path)
                else:
                    summary["errors"].append(f"FBX import produced no AnimSequence at {clip.imported_ue_path}")
        except Exception as exc:
            summary["errors"].append(f"Batch FBX animation import error: {exc}")

    return summary


def build_ik_soma_77_ue(soma_mesh: Any) -> tuple[Any, list[dict[str, Any]]]:
    """Step 2a: Programmatically builds `/Game/Animation/Retargeting/IK_SOMA_77` using UE 5.8 `IKRigController`."""
    if not HAS_UNREAL or soma_mesh is None:
        return None, []

    rig_asset, _created, status = _create_or_load_asset_ue(
        SOURCE_IK_RIG_NAME,
        IK_RIG_FOLDER,
        ("IKRigDefinition",),
        ("IKRigDefinitionFactory", "IKRigAssetFactory"),
    )
    if rig_asset is None:
        _warn(f"Failed creating/loading {SOURCE_IK_RIG_PATH} ({status})")
        return None, []

    ctrl_cls = getattr(unreal, "IKRigController", None)
    if ctrl_cls is None or not hasattr(ctrl_cls, "get_controller"):
        _warn("unreal.IKRigController.get_controller unavailable.")
        return rig_asset, []

    controller = ctrl_cls.get_controller(rig_asset)
    if controller is None:
        return rig_asset, []

    if hasattr(controller, "set_skeletal_mesh"):
        try:
            controller.set_skeletal_mesh(soma_mesh)
        except Exception as exc:
            _warn(f"set_skeletal_mesh warning on {SOURCE_IK_RIG_NAME}: {exc}")

    soma_skel = _get_skeleton_from_mesh_ue(soma_mesh)
    bone_names = _get_skeleton_bone_names_ue(soma_skel)
    retarget_root = resolve_first_present_bone(SOMA_RETARGET_ROOT_CANDIDATES, bone_names) or "Hips"
    if hasattr(controller, "set_retarget_root"):
        try:
            controller.set_retarget_root(retarget_root)
        except Exception as exc:
            _warn(f"set_retarget_root({retarget_root}) warning on {SOURCE_IK_RIG_NAME}: {exc}")

    # Attach Full-Body IK solver (matches SpaceGame's IK_MetaHuman_Body solver setup).
    num_solvers = int(controller.get_num_solvers()) if hasattr(controller, "get_num_solvers") else 0
    if num_solvers == 0 and hasattr(controller, "add_solver"):
        fbik_cls = getattr(unreal, "IKRigFBIKSolver", None) or getattr(unreal, "IKRigFullBodyIKSolver", None)
        if fbik_cls is not None:
            for arg in (fbik_cls, fbik_cls.static_class() if hasattr(fbik_cls, "static_class") else None):
                if arg is None:
                    continue
                try:
                    controller.add_solver(arg)
                    break
                except Exception:
                    continue

    existing_chains = (
        {str(c.chain_name) for c in (controller.get_retarget_chains() or [])}
        if hasattr(controller, "get_retarget_chains")
        else set()
    )
    existing_goals = (
        {str(g.goal_name) for g in (controller.get_all_goals() or [])}
        if hasattr(controller, "get_all_goals")
        else set()
    )

    resolved_chains = resolve_soma_chains_for_bone_set(bone_names)
    for ch in resolved_chains:
        cname = ch["chain_name"]
        goal_name = ch["ik_goal"]
        goal_bone = ch["soma_goal_bone"]
        if goal_name and goal_bone:
            try:
                if goal_name not in existing_goals and hasattr(controller, "add_new_goal"):
                    controller.add_new_goal(goal_name, goal_bone)
                    existing_goals.add(goal_name)
                if hasattr(controller, "get_num_solvers") and int(controller.get_num_solvers()) > 0:
                    if hasattr(controller, "connect_goal_to_solver"):
                        controller.connect_goal_to_solver(goal_name, 0)
            except Exception as exc:
                _warn(f"Goal setup warning on {SOURCE_IK_RIG_NAME}.{goal_name}: {exc}")

        if cname not in existing_chains and hasattr(controller, "add_retarget_chain"):
            try:
                controller.add_retarget_chain(cname, ch["soma_start_bone"], ch["soma_end_bone"], goal_name)
                existing_chains.add(cname)
            except Exception as exc:
                _warn(f"Retarget chain setup warning on {SOURCE_IK_RIG_NAME}.{cname}: {exc}")

    _ue_save_asset(rig_asset, SOURCE_IK_RIG_PATH)
    return rig_asset, resolved_chains


def _align_soma_tpose_to_metahuman_apose_ue(
    controller: Any,
    *,
    source_bones: Sequence[str],
    target_bones: Sequence[str],
    unreal_mod: Any = None,
) -> dict[str, Any]:
    """Aligns SOMA-77's horizontal T-pose to MetaHuman's A-pose inside `RTG_SOMA_To_MetaHuman`.

    Strategy order (idempotent — resets both SOURCE & TARGET retarget poses first):
      1. `auto_align_bones(src_upper_and_arms, CHAIN_TO_CHAIN, SOURCE)` — keeps MetaHuman in its
         factory A-pose (natural ~15° elbow hinge pole vector, zero twist/leg/foot distortion) and
         rotates SOMA-77 Spine/Neck/Clavicles/Arms/ForeArms/Hands to match MetaHuman exactly.
      2. Fallback 1: `auto_align_all_bones(SOURCE)` + reset pelvis/root/legs/feet/head/fingers.
      3. Fallback 2: `auto_align_bones(tgt_upper_and_arms, CHAIN_TO_CHAIN, TARGET)` (if a UE build
         only populates TARGET auto-align offsets).
      4. Fallback 3: `auto_align_all_bones(TARGET)` + reset pelvis/root/legs/feet/head/fingers.
      5. Fallback 4: explicit axis-angle `set_rotation_offset_for_retarget_pose_bone` on SOMA-77
         `LeftArm` / `RightArm` / `LeftForeArm` / `RightForeArm`.
    """
    ue = unreal_mod if unreal_mod is not None else unreal
    summary: dict[str, Any] = {
        "strategy_used": "none",
        "side": "SOURCE",
        "aligned_bones": [],
        "bone_offset_angles_deg": {},
        "verified_tpose_to_apose_applied": False,
        "warnings": [],
    }
    if ue is None or controller is None:
        return summary

    sot_enum = getattr(ue, "RetargetSourceOrTarget", None)
    if sot_enum is None:
        summary["warnings"].append("unreal.RetargetSourceOrTarget unavailable")
        return summary

    method_enum = getattr(ue, "RetargetAutoAlignMethod", None)
    chain_method = getattr(method_enum, "CHAIN_TO_CHAIN", None) if method_enum is not None else None

    src_align_bones = resolve_retarget_pose_alignment_bones(source_bones, side="SOURCE")
    tgt_align_bones = resolve_retarget_pose_alignment_bones(target_bones, side="TARGET")
    src_preserved_bones = resolve_preserved_unaligned_bones(source_bones, side="SOURCE")
    tgt_preserved_bones = resolve_preserved_unaligned_bones(target_bones, side="TARGET")

    src_left_arm = resolve_first_present_bone(
        SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION["left_upperarm_bone_candidates"],
        source_bones or src_align_bones,
    )
    src_right_arm = resolve_first_present_bone(
        SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION["right_upperarm_bone_candidates"],
        source_bones or src_align_bones,
    )
    tgt_left_arm = resolve_first_present_bone(("upperarm_l",), target_bones or tgt_align_bones) or "upperarm_l"
    tgt_right_arm = resolve_first_present_bone(("upperarm_r",), target_bones or tgt_align_bones) or "upperarm_r"

    def _get_pose_name(side_enum: Any) -> str:
        if hasattr(controller, "get_current_retarget_pose_name"):
            try:
                name = controller.get_current_retarget_pose_name(side_enum)
                if name:
                    return str(name)
            except Exception:
                pass
        return "Default"

    def _reset_pose(side_enum: Any, bones: Sequence[str] = ()) -> None:
        if hasattr(controller, "reset_retarget_pose"):
            try:
                controller.reset_retarget_pose(_get_pose_name(side_enum), list(bones), side_enum)
            except Exception as exc:
                summary["warnings"].append(f"reset_retarget_pose notice: {exc}")

    def _measure_offsets(bones: Sequence[str], side_enum: Any) -> dict[str, float]:
        out: dict[str, float] = {}
        if not hasattr(controller, "get_rotation_offset_for_retarget_pose_bone"):
            return out
        for b in bones:
            try:
                q = controller.get_rotation_offset_for_retarget_pose_bone(b, side_enum)
                out[b] = round(quat_angle_deg(q), 2)
            except Exception:
                continue
        return out

    def _arms_verified(angles: Mapping[str, float], left_bone: str | None, right_bone: str | None) -> bool:
        return (
            float(angles.get(left_bone or "", 0.0)) >= MIN_VERIFIED_ARM_ALIGN_DEG
            and float(angles.get(right_bone or "", 0.0)) >= MIN_VERIFIED_ARM_ALIGN_DEG
        )

    # Always reset both sides first so `--overwrite` re-runs are 100% deterministic.
    _reset_pose(sot_enum.SOURCE)
    _reset_pose(sot_enum.TARGET)

    # Strategy 1 (Primary): auto_align_bones(SOURCE, CHAIN_TO_CHAIN) on Spine/Neck/Clavicles/Arms/Hands.
    if hasattr(controller, "auto_align_bones") and chain_method is not None and src_align_bones:
        try:
            controller.auto_align_bones(src_align_bones, chain_method, sot_enum.SOURCE)
            angles = _measure_offsets(src_align_bones, sot_enum.SOURCE)
            if _arms_verified(angles, src_left_arm, src_right_arm):
                summary.update(
                    {
                        "strategy_used": "auto_align_bones_source_chain_to_chain",
                        "side": "SOURCE",
                        "aligned_bones": list(src_align_bones),
                        "bone_offset_angles_deg": angles,
                        "verified_tpose_to_apose_applied": True,
                    }
                )
                return summary
            summary["warnings"].append(
                f"auto_align_bones(SOURCE) produced sub-threshold arm offsets: {angles}"
            )
        except Exception as exc:
            summary["warnings"].append(f"auto_align_bones(SOURCE) notice: {exc}")

    # Strategy 2 (Fallback 1): auto_align_all_bones(SOURCE) + reset legs/pelvis/root/head/fingers.
    if hasattr(controller, "auto_align_all_bones"):
        _reset_pose(sot_enum.SOURCE)
        try:
            controller.auto_align_all_bones(sot_enum.SOURCE)
            if src_preserved_bones:
                _reset_pose(sot_enum.SOURCE, src_preserved_bones)
            angles = _measure_offsets(src_align_bones, sot_enum.SOURCE)
            if _arms_verified(angles, src_left_arm, src_right_arm):
                summary.update(
                    {
                        "strategy_used": "auto_align_all_bones_source_upper_only",
                        "side": "SOURCE",
                        "aligned_bones": list(src_align_bones),
                        "bone_offset_angles_deg": angles,
                        "verified_tpose_to_apose_applied": True,
                    }
                )
                return summary
            summary["warnings"].append(
                f"auto_align_all_bones(SOURCE) produced sub-threshold arm offsets: {angles}"
            )
        except Exception as exc:
            summary["warnings"].append(f"auto_align_all_bones(SOURCE) notice: {exc}")

    # Strategy 3 (Fallback 2): auto_align_bones(TARGET, CHAIN_TO_CHAIN) on MetaHuman Spine/Neck/Arms.
    _reset_pose(sot_enum.SOURCE)
    _reset_pose(sot_enum.TARGET)
    if hasattr(controller, "auto_align_bones") and chain_method is not None and tgt_align_bones:
        try:
            controller.auto_align_bones(tgt_align_bones, chain_method, sot_enum.TARGET)
            angles = _measure_offsets(tgt_align_bones, sot_enum.TARGET)
            if _arms_verified(angles, tgt_left_arm, tgt_right_arm):
                summary.update(
                    {
                        "strategy_used": "auto_align_bones_target_chain_to_chain",
                        "side": "TARGET",
                        "aligned_bones": list(tgt_align_bones),
                        "bone_offset_angles_deg": angles,
                        "verified_tpose_to_apose_applied": True,
                    }
                )
                return summary
            summary["warnings"].append(
                f"auto_align_bones(TARGET) produced sub-threshold arm offsets: {angles}"
            )
        except Exception as exc:
            summary["warnings"].append(f"auto_align_bones(TARGET) notice: {exc}")

    # Strategy 4 (Fallback 3): auto_align_all_bones(TARGET) + reset legs/pelvis/root/head/fingers.
    if hasattr(controller, "auto_align_all_bones"):
        _reset_pose(sot_enum.TARGET)
        try:
            controller.auto_align_all_bones(sot_enum.TARGET)
            if tgt_preserved_bones:
                _reset_pose(sot_enum.TARGET, tgt_preserved_bones)
            angles = _measure_offsets(tgt_align_bones, sot_enum.TARGET)
            if _arms_verified(angles, tgt_left_arm, tgt_right_arm):
                summary.update(
                    {
                        "strategy_used": "auto_align_all_bones_target_upper_only",
                        "side": "TARGET",
                        "aligned_bones": list(tgt_align_bones),
                        "bone_offset_angles_deg": angles,
                        "verified_tpose_to_apose_applied": True,
                    }
                )
                return summary
        except Exception as exc:
            summary["warnings"].append(f"auto_align_all_bones(TARGET) notice: {exc}")

    # Strategy 5 (Fallback 4): deterministic local-space A-pose quaternion offsets on SOMA-77 arms.
    _reset_pose(sot_enum.TARGET)
    _reset_pose(sot_enum.SOURCE)
    if hasattr(controller, "set_rotation_offset_for_retarget_pose_bone"):
        quat_cls = getattr(ue, "Quat", None)
        applied_bones: list[str] = []
        for entry in compute_soma_apose_fallback_offsets(source_bones):
            qx, qy, qz, qw = entry["quat_xyzw"]
            try:
                q_obj = quat_cls(qx, qy, qz, qw) if quat_cls is not None else (qx, qy, qz, qw)
                controller.set_rotation_offset_for_retarget_pose_bone(
                    entry["bone"],
                    q_obj,
                    sot_enum.SOURCE,
                )
                applied_bones.append(entry["bone"])
            except Exception as exc:
                summary["warnings"].append(
                    f"set_rotation_offset_for_retarget_pose_bone({entry['bone']}) notice: {exc}"
                )
        angles = _measure_offsets(applied_bones, sot_enum.SOURCE)
        summary.update(
            {
                "strategy_used": "explicit_soma_apose_quat_fallback",
                "side": "SOURCE",
                "aligned_bones": applied_bones,
                "bone_offset_angles_deg": angles,
                "verified_tpose_to_apose_applied": _arms_verified(angles, src_left_arm, src_right_arm),
            }
        )
    return summary


def build_rtg_soma_to_metahuman_ue(
    source_rig: Any,
    target_rig: Any,
    *,
    source_mesh: Any,
    target_mesh: Any,
    resolved_chains: Sequence[Mapping[str, Any]],
    alignment_out: dict[str, Any] | None = None,
) -> Any:
    """Step 2b: Programmatically builds `/Game/Animation/Retargeting/RTG_SOMA_To_MetaHuman`."""
    if not HAS_UNREAL or source_rig is None or target_rig is None:
        return None

    rtg_asset, _created, status = _create_or_load_asset_ue(
        RETARGETER_NAME,
        IK_RIG_FOLDER,
        ("IKRetargeter",),
        ("IKRetargetFactory", "IKRetargeterFactory"),
    )
    if rtg_asset is None:
        _warn(f"Failed creating/loading {RETARGETER_PATH} ({status})")
        return None

    ctrl_cls = getattr(unreal, "IKRetargeterController", None)
    if ctrl_cls is None or not hasattr(ctrl_cls, "get_controller"):
        _warn("unreal.IKRetargeterController.get_controller unavailable.")
        return rtg_asset

    controller = ctrl_cls.get_controller(rtg_asset)
    if controller is None:
        return rtg_asset

    sot_enum = getattr(unreal, "RetargetSourceOrTarget", None)
    if sot_enum is not None and hasattr(controller, "set_ik_rig"):
        try:
            controller.set_ik_rig(sot_enum.SOURCE, source_rig)
            controller.set_ik_rig(sot_enum.TARGET, target_rig)
        except Exception as exc:
            _warn(f"set_ik_rig warning on {RETARGETER_NAME}: {exc}")

    if sot_enum is not None and hasattr(controller, "set_preview_mesh"):
        try:
            if source_mesh is not None:
                controller.set_preview_mesh(sot_enum.SOURCE, source_mesh)
            if target_mesh is not None:
                controller.set_preview_mesh(sot_enum.TARGET, target_mesh)
        except Exception as exc:
            _warn(f"set_preview_mesh warning on {RETARGETER_NAME}: {exc}")

    # UE 5.6-5.8 op-stack retargeter: ensure default ops exist before mapping chains.
    if hasattr(controller, "add_default_ops"):
        try:
            num_ops = int(controller.get_num_retarget_ops()) if hasattr(controller, "get_num_retarget_ops") else 0
            if num_ops == 0:
                controller.add_default_ops()
        except Exception as exc:
            _warn(f"add_default_ops notice on {RETARGETER_NAME}: {exc}")

    am_enum = getattr(unreal, "AutoMapChainType", None)
    if am_enum is not None and hasattr(controller, "auto_map_chains"):
        try:
            controller.auto_map_chains(am_enum.EXACT, True)
        except Exception as exc:
            _warn(f"auto_map_chains warning on {RETARGETER_NAME}: {exc}")

    # Enforce explicit chain mappings & Foot-Lock (blend_to_source = 1.0) on LeftLeg/RightLeg.
    for ch in resolved_chains:
        cname = str(ch["chain_name"])
        if hasattr(controller, "set_source_chain"):
            try:
                controller.set_source_chain(cname, cname)
            except Exception:
                pass
        if ch["solver_mode"] == "IK_FootLock" and hasattr(controller, "get_retarget_chain_settings"):
            try:
                chain_settings = controller.get_retarget_chain_settings(cname)
                if hasattr(chain_settings, "ik") and hasattr(chain_settings.ik, "blend_to_source"):
                    chain_settings.ik.blend_to_source = float(ch["blend_to_source"])
                    controller.set_retarget_chain_settings(cname, chain_settings)
            except Exception:
                pass

    # Align SOMA-77 horizontal T-pose arms/clavicles/spine to MetaHuman A-pose in the retarget pose.
    src_skel = _get_skeleton_from_mesh_ue(source_mesh)
    tgt_skel = _get_skeleton_from_mesh_ue(target_mesh)
    align_summary = _align_soma_tpose_to_metahuman_apose_ue(
        controller,
        source_bones=_get_skeleton_bone_names_ue(src_skel),
        target_bones=_get_skeleton_bone_names_ue(tgt_skel),
    )
    if alignment_out is not None:
        alignment_out.clear()
        alignment_out.update(align_summary)
    _log(
        f"T-pose -> A-pose alignment ({RETARGETER_NAME}): strategy={align_summary['strategy_used']} "
        f"side={align_summary['side']} verified={align_summary['verified_tpose_to_apose_applied']} "
        f"angles_deg={align_summary['bone_offset_angles_deg']}"
    )
    if not align_summary["verified_tpose_to_apose_applied"]:
        _warn(
            f"Retarget pose alignment did not reach >= {MIN_VERIFIED_ARM_ALIGN_DEG} deg on both arms: "
            f"{align_summary}"
        )

    _ue_save_asset(rtg_asset, RETARGETER_PATH)
    return rtg_asset


def _call_duplicate_and_retarget_ue(
    batch_cls: Any,
    asset_datas: list[Any],
    src_mesh: Any,
    tgt_mesh: Any,
    rtg_obj: Any,
    target_dir: str,
    *,
    overwrite: bool,
) -> list[Any]:
    """Calls UE 5.8.4 12-arg `IKRetargetBatchOperation.duplicate_and_retarget` with 10-arg fallback."""
    try:
        return list(
            batch_cls.duplicate_and_retarget(
                asset_datas,
                src_mesh,
                tgt_mesh,
                rtg_obj,
                "",
                "",
                "MH_",
                "",
                target_dir,
                False,
                False,
                bool(overwrite),
            )
            or []
        )
    except TypeError:
        return list(
            batch_cls.duplicate_and_retarget(
                asset_datas,
                src_mesh,
                tgt_mesh,
                rtg_obj,
                "",
                "",
                "MH_",
                "",
                False,
                bool(overwrite),
            )
            or []
        )


def _resolve_metahuman_target_ue() -> tuple[Any, Any, Any]:
    """Resolves MetaHuman target body mesh, body USkeleton, and existing `IK_MetaHuman_Body`."""
    tgt_mesh = None
    for cand in TARGET_METAHUMAN_MESH_CANDIDATES:
        obj = _ue_load_asset(cand)
        if obj is not None:
            tgt_mesh = obj
            break
    tgt_skel = _get_skeleton_from_mesh_ue(tgt_mesh)
    tgt_rig = _ue_load_asset(TARGET_IK_RIG_PATH)
    if tgt_rig is None and tgt_mesh is not None:
        try:
            import build_metahuman_retarget_and_rig as bmr  # noqa: WPS433

            tgt_rig = bmr.build_ik_rig_ue(TARGET_IK_RIG_NAME, tgt_mesh)
        except Exception as exc:
            _warn(f"Lazy IK_MetaHuman_Body build notice: {exc}")
    return tgt_mesh, tgt_skel, tgt_rig


def run_retarget_kimodo_poc(
    *,
    fbx_dir: Path = DEFAULT_FBX_INPUT_DIR,
    clips: Sequence[KimodoRetargetClipSpec] = KIMODO_RETARGET_CLIPS,
    overwrite: bool = False,
    dry_run: bool = False,
    animgym_out: Path | None = None,
    report_out: Path | None = None,
    ergonomic_standards_path: Path = ERGONOMIC_STANDARDS_PATH,
) -> tuple[int, dict[str, Any]]:
    """Executes (or offline-plans in `--dry-run`) the complete SOMA-77 -> MetaHuman 5-clip pipeline."""
    validation = validate_retarget_spec(clips, ergonomic_standards_path=ergonomic_standards_path)
    animgym_manifest = build_animgym_preview_manifest(
        clips,
        ergonomic_standards_path=ergonomic_standards_path,
    )

    report: dict[str, Any] = {
        "schema": REPORT_SCHEMA,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "ue5_editor_python" if (HAS_UNREAL and not dry_run) else "dry_run",
        "fbx_input_dir": str(fbx_dir),
        "imports_ue_dir": IMPORTS_UE_DIR,
        "retargeted_ue_dir": RETARGETED_UE_DIR,
        "ik_rig_source": SOURCE_IK_RIG_PATH,
        "ik_rig_target": TARGET_IK_RIG_PATH,
        "retargeter_path": RETARGETER_PATH,
        "tpose_to_apose_calibration": dict(SOMA_TPOSE_TO_METAHUMAN_APOSE_CALIBRATION),
        "bone_translation_policy": dict(BONE_TRANSLATION_RETARGET_POLICY),
        "chain_mappings": [asdict(c) for c in SOMA77_TO_METAHUMAN_CHAINS],
        "validation": validation,
        "animgym_preview_manifest": animgym_manifest,
        "execution": {
            "fbx_import": {},
            "metahuman_bones_configured": 0,
            "resolved_soma_chains": [],
            "retarget_pose_alignment": {},
            "retargeted_count": 0,
            "retargeted_assets": [],
        },
        "errors": list(validation["errors"]),
    }

    if not validation["valid"]:
        for err in validation["errors"]:
            _warn(f"Validation error: {err}")
        return 1, report

    if dry_run or not HAS_UNREAL:
        _log(
            f"[Dry-Run] PASS | {SOURCE_IK_RIG_NAME} -> {TARGET_IK_RIG_NAME} ({RETARGETER_NAME}) | "
            f"chains={validation['total_chains']} (core={validation['core_body_chains']}, "
            f"fingers={validation['finger_chains']}, root=True) | clips={len(clips)} | "
            f"animgym_18fps_clips={animgym_manifest['clip_count']}"
        )
        for clip in clips:
            fbx_present = (fbx_dir / clip.fbx_filename).is_file()
            _log(
                f"  - {clip.clip_id:32s} | fbx={'present' if fbx_present else 'pending':7s} | "
                f"rm={str(clip.root_motion):5s} -> {clip.target_ue_path}"
            )
        if animgym_out is not None:
            animgym_out.parent.mkdir(parents=True, exist_ok=True)
            animgym_out.write_text(json.dumps(animgym_manifest, indent=2) + "\n", encoding="utf-8")
            report["animgym_preview_manifest_path"] = str(animgym_out)
        if report_out is not None:
            report_out.parent.mkdir(parents=True, exist_ok=True)
            report_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        _log("[script] done")
        return 0, report

    # Live UE 5.8.4 execution path.
    import_summary = _import_soma_fbx_assets_ue(fbx_dir, clips, overwrite=overwrite)
    report["execution"]["fbx_import"] = import_summary
    if import_summary["errors"]:
        report["errors"].extend(import_summary["errors"])

    soma_mesh = _ue_load_asset(SOURCE_SKM_UE_PATH)
    if soma_mesh is None:
        report["errors"].append(f"Unable to load imported SOMA-77 SkeletalMesh at {SOURCE_SKM_UE_PATH}")
        _log("[script] done")
        return 1, report

    tgt_mesh, tgt_skel, tgt_rig = _resolve_metahuman_target_ue()
    if tgt_mesh is None or tgt_rig is None:
        report["errors"].append(
            f"Unable to resolve target MetaHuman body mesh or {TARGET_IK_RIG_PATH}"
        )
        _log("[script] done")
        return 1, report

    report["execution"]["metahuman_bones_configured"] = _apply_metahuman_bone_translation_policy_ue(tgt_skel)

    src_rig, resolved_chains = build_ik_soma_77_ue(soma_mesh)
    report["execution"]["resolved_soma_chains"] = resolved_chains
    if src_rig is None:
        report["errors"].append(f"Failed creating {SOURCE_IK_RIG_PATH}")
        _log("[script] done")
        return 1, report

    align_summary: dict[str, Any] = {}
    rtg_obj = build_rtg_soma_to_metahuman_ue(
        src_rig,
        tgt_rig,
        source_mesh=soma_mesh,
        target_mesh=tgt_mesh,
        resolved_chains=resolved_chains,
        alignment_out=align_summary,
    )
    report["execution"]["retarget_pose_alignment"] = align_summary
    if rtg_obj is None:
        report["errors"].append(f"Failed creating {RETARGETER_PATH}")
        _log("[script] done")
        return 1, report

    batch_cls = getattr(unreal, "IKRetargetBatchOperation", None)
    if batch_cls is None or not hasattr(batch_cls, "duplicate_and_retarget"):
        report["errors"].append("unreal.IKRetargetBatchOperation.duplicate_and_retarget unavailable")
        _log("[script] done")
        return 1, report

    _ue_ensure_directory(RETARGETED_UE_DIR)
    asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
    resolved_clips: list[tuple[KimodoRetargetClipSpec, Any]] = []
    for clip in clips:
        if _ue_asset_exists(clip.target_ue_path) and not overwrite:
            report["execution"]["retargeted_assets"].append(clip.target_ue_path)
            continue
        adata = asset_registry.get_asset_by_object_path(f"{clip.imported_ue_path}.{clip.clip_id}")
        if adata is None or not adata.is_valid():
            loaded = _ue_load_asset(clip.imported_ue_path)
            if loaded is None:
                report["errors"].append(f"Imported SOMA AnimSequence not found: {clip.imported_ue_path}")
                continue
            adata = unreal.AssetRegistryHelpers.create_asset_data(loaded)
        resolved_clips.append((clip, adata))

    if resolved_clips:
        try:
            _call_duplicate_and_retarget_ue(
                batch_cls,
                [item[1] for item in resolved_clips],
                soma_mesh,
                tgt_mesh,
                rtg_obj,
                RETARGETED_UE_DIR,
                overwrite=overwrite,
            )
        except Exception as exc:
            report["errors"].append(f"Batch retarget exception: {exc}")

        for clip, _adata in resolved_clips:
            dst_obj = _ue_load_asset(clip.target_ue_path)
            if dst_obj is not None:
                try:
                    dst_obj.set_editor_property("enable_root_motion", bool(clip.root_motion))
                    if clip.root_motion:
                        dst_obj.set_editor_property("force_root_lock", False)
                    _ue_save_asset(dst_obj, clip.target_ue_path)
                except Exception as exc:
                    _warn(f"Post-retarget property/save notice on {clip.target_ue_path}: {exc}")
                report["execution"]["retargeted_count"] += 1
                report["execution"]["retargeted_assets"].append(clip.target_ue_path)
            else:
                report["errors"].append(f"Expected retargeted clip missing: {clip.target_ue_path}")

    out_animgym = animgym_out or DEFAULT_ANIMGYM_MANIFEST_PATH
    out_animgym.parent.mkdir(parents=True, exist_ok=True)
    out_animgym.write_text(json.dumps(animgym_manifest, indent=2) + "\n", encoding="utf-8")
    report["animgym_preview_manifest_path"] = str(out_animgym)
    _log(f"Wrote 18 FPS AnimGym preview manifest to {out_animgym}")

    out_report = report_out or DEFAULT_REPORT_PATH
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    _log(f"Wrote retarget report to {out_report}")

    _log("[script] done")
    return (1 if report["errors"] else 0), report


# =============================================================================
# 6. CLI Entrypoint
# =============================================================================


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Auto-import Kimodo SOMA-77 FBX clips, build IK_SOMA_77 + RTG_SOMA_To_MetaHuman, "
            "batch-retarget all 5 clips onto MetaHuman, and emit the 18 FPS AnimGym preview manifest."
        )
    )
    parser.add_argument(
        "--fbx-dir",
        type=Path,
        default=DEFAULT_FBX_INPUT_DIR,
        help=f"Directory containing converted SOMA-77 .fbx files (default: {DEFAULT_FBX_INPUT_DIR}).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate SOMA-77 -> MetaHuman chain map, bone policy, and AnimGym manifest offline.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Force re-import and re-retarget of existing assets.",
    )
    parser.add_argument(
        "--animgym-out",
        type=Path,
        default=None,
        help=f"Output path for AnimGym 18 FPS preview manifest (live default: {DEFAULT_ANIMGYM_MANIFEST_PATH}).",
    )
    parser.add_argument(
        "--report-out",
        type=Path,
        default=None,
        help=f"Optional JSON report output path (live default: {DEFAULT_REPORT_PATH}).",
    )
    args, _unknown = parser.parse_known_args(argv)
    return args


def main(argv: Sequence[str] | None = None) -> int:
    import os

    args = _parse_args(argv)
    force_overwrite = bool(args.overwrite) or os.environ.get("SPACEGAME_KIMODO_OVERWRITE", "").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    rc, _report = run_retarget_kimodo_poc(
        fbx_dir=args.fbx_dir,
        overwrite=force_overwrite,
        dry_run=args.dry_run,
        animgym_out=args.animgym_out,
        report_out=args.report_out,
    )
    return rc


if __name__ == "__main__":
    _rc = main()
    if not HAS_UNREAL:
        raise SystemExit(_rc)
