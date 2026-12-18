#!/usr/bin/env python3
"""Universal Batch Animation Retarget & Motion-Matching Registration Pipeline for SpaceGame.

`Tools/unreal/batch_retarget_animation_pack.py`

Ingests external animation packs (Epic Game Animation Sample / GASP, Lyra, Kubold Rifle Cover,
MoCap Online, Kinemation, Mixamo FBX) into UE 5.8.4 MetaHumans in one command with zero manual
per-asset fiddling.

Key Capabilities:
  1. Multi-Skeleton Calibrated IK Retargeting -> `IK_MetaHuman_Body`:
       - `UE5_Manny`     -> `/Game/Animation/Retargeting/RTG_Lyra_To_MetaHuman` (proven calibrated
                            18-chain retargeter; supports UEFN/GASP via `RTG_GASP_To_MetaHuman`)
       - `UE4_Mannequin` -> `/Game/Animation/Retargeting/RTG_UE4_To_MetaHuman` (3-spine UE4 bone
                            chain + all 10 finger chains + A-pose alignment)
       - `Mixamo`        -> `/Game/Animation/Retargeting/RTG_Mixamo_To_MetaHuman` (`mixamorig:*`
                            or unprefixed Hips/Spine2/Arm/Leg + all 10 finger chains + T->A pose)
  2. Strict Fidelity Invariants:
       - Preserves root motion (`enable_root_motion` + root bone `Animation` translation policy).
       - Preserves Hand IK (`ik_hand_root/gun/l/r` + `HandIK_L_Alpha`/`HandIK_R_Alpha` curves).
       - Preserves ALL 10 authored finger chains (FK, `translation_mode="None"`, never clobbered).
       - Validates every clip's `ergonomic_profile` against
         `Content/Animation/SmartObjects/ergonomic_standards.json`.
  3. Auto-Montages & PoseSearch Motion-Matching Registration:
       - Builds `AnimMontage` wrappers (`AM_<target_name>`) assigned to SpaceGame's canonical
         montage slots (`FullBody.CoverPeek`, `UpperBody.WeaponReload`, `FullBody.SmartObjectLoop`,
         etc.).
       - Routes clips deterministically to SpaceGame's 11 canonical `UPoseSearchDatabase` (`PSD_*`)
         assets and registers them via `USpaceAnimEditorTools::PopulatePoseSearchDatabase` in UE5
         (and writes a machine-readable PSD registration manifest in both offline & UE modes).
  4. Automatic Animation Gym 18 FPS Preview Manifest:
       - Emits `Saved/AnimGym/animgym_preview_<pack_id>.json` so every newly ingested pack is
         automatically captured as smooth 18 FPS clips in `Saved/AnimGym/`.

Usage Offline (macOS / CI, zero Unreal Engine dependency):
    python3 Tools/unreal/batch_retarget_animation_pack.py --starter-pack gasp --offline-validate
    python3 Tools/unreal/batch_retarget_animation_pack.py --starter-pack kubold_rifle_cover --dry-run
    python3 Tools/unreal/batch_retarget_animation_pack.py --starter-pack mixamo_living_world --dry-run
    python3 Tools/unreal/batch_retarget_animation_pack.py --emit-template kubold_rifle_cover --out /tmp/kubold.json
    python3 Tools/unreal/batch_retarget_animation_pack.py --manifest path/to/pack_manifest.json --dry-run

Usage Live Inside UE 5.8.4 Editor Python:
    UnrealEditor-Cmd SpaceGame.uproject -run=pythonscript \
        -script="Tools/unreal/batch_retarget_animation_pack.py --manifest path/to/pack_manifest.json"
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

try:
    import unreal  # type: ignore[import-not-found]

    HAS_UNREAL = True
except ImportError:
    unreal = None
    HAS_UNREAL = False


# =============================================================================
# 1. Canonical Paths, Schemas, Categories, Stances & Ergonomic Standards
# =============================================================================

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
UNREAL_TOOLS_DIR = Path(__file__).resolve().parent
ERGONOMIC_STANDARDS_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "ergonomic_standards.json"
DEFAULT_REPORTS_DIR = REPO_ROOT / "Saved" / "Reports"
DEFAULT_ANIMGYM_DIR = REPO_ROOT / "Saved" / "AnimGym"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

MANIFEST_SCHEMA = "spacegame_anim_pack_manifest_v1"
REPORT_SCHEMA = "spacegame_batch_retarget_pack_report_v1"
PSD_MANIFEST_SCHEMA = "spacegame_psd_registration_manifest_v1"
ANIMGYM_PREVIEW_SCHEMA = "spacegame_animgym_preview_manifest_v1"

IK_RIG_FOLDER = "/Game/Animation/Retargeting"
TARGET_IK_RIG_NAME = "IK_MetaHuman_Body"
TARGET_IK_RIG_PATH = f"{IK_RIG_FOLDER}/{TARGET_IK_RIG_NAME}"
POSE_SEARCH_DB_FOLDER = "/Game/Animation/GASP/Databases"
POSE_SEARCH_SCHEMA_FOLDER = "/Game/Animation/GASP/MotionMatching"
DEFAULT_MONTAGE_ROOT = "/Game/Animation/MetaHuman/Montages"
DEFAULT_IMPORTS_UE_ROOT = "/Game/Animation/Imports"
DEFAULT_BATCH_SIZE = 32
ANIMGYM_CAPTURE_FPS = 18
ANIMGYM_FRAMES_PER_CLIP = 18

VALID_SOURCE_SKELETONS: tuple[str, ...] = (
    "UE5_Manny",
    "UE4_Mannequin",
    "Mixamo",
)

# Friendly aliases accepted in manifests and normalized to a canonical source_skeleton key.
SOURCE_SKELETON_ALIASES: dict[str, str] = {
    "ue5_manny": "UE5_Manny",
    "ue5_mannequin": "UE5_Manny",
    "lyra_mannequin": "UE5_Manny",
    "uefn_mannequin": "UE5_Manny",
    "gasp_uefn": "UE5_Manny",
    "ue4_mannequin": "UE4_Mannequin",
    "ue4": "UE4_Mannequin",
    "sk_mannequin_ue4": "UE4_Mannequin",
    "mixamo": "Mixamo",
    "mixamo_fbx": "Mixamo",
}

VALID_CATEGORIES: tuple[str, ...] = (
    "cover",
    "patrol",
    "living",
    "cockpit",
    "traversal",
)

CATEGORY_DEFAULT_TARGET_DIRS: dict[str, str] = {
    "cover": "/Game/Animation/MetaHuman/Retargeted/Combat/Cover",
    "patrol": "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle",
    "living": "/Game/Animation/MetaHuman/Retargeted/Social",
    "cockpit": "/Game/Animation/MetaHuman/Retargeted/ShipOps",
    "traversal": "/Game/Animation/MetaHuman/Retargeted/Locomotion/Traversal",
}

CATEGORY_DEFAULT_ANIMGYM_CAMERA: dict[str, str] = {
    "cover": "cover_corner_3q",
    "patrol": "combat_3q_full",
    "living": "smart_object_3q",
    "cockpit": "cockpit_seat_3q",
    "traversal": "traversal_profile_side",
}

VALID_STANCES: tuple[str, ...] = (
    "unarmed",
    "unarmed_walk",
    "unarmed_jog",
    "unarmed_sprint",
    "unarmed_crouch",
    "rifle_low_ready",
    "rifle_ads",
    "rifle_hipfire",
    "pistol_low_ready",
    "pistol_ads",
    "cover_high",
    "cover_low",
    "cqc",
    "carry_crate",
    "seated_pilot",
    "seated_turret",
    "seated_engineering",
    "seated_social",
    "seated_bar",
    "seated_floor_cushion",
    "supine_bunk",
    "standing_interact",
    "zero_g",
)

# Exact 11 canonical SpaceGame UPoseSearchDatabases and their 4 UPoseSearchSchemas
# (must stay 1:1 with SpaceAnimInstance.cpp and populate_gasp_databases_and_animbp.py).
CANONICAL_DATABASE_TO_SCHEMA: dict[str, str] = {
    "PSD_Unarmed_WalkRelaxed": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Unarmed_WalkBrisk": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Unarmed_JogSprint": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Carry_CargoCrate": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Carry",
    "PSD_Seated_CivilianSocial": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Seated",
    "PSD_Seated_ShipCrew": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Seated",
    "PSD_Armed_Rifle_LowReady": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Combat",
    "PSD_Armed_Rifle_ADS": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_CoverLow": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_CoverHigh": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_UnarmedCQC": f"{POSE_SEARCH_SCHEMA_FOLDER}/PSS_SpaceMetaHuman_Combat",
}

# Canonical montage slots supported by ABP_SpaceMetaHuman_Body / USpaceAnimInstance.
BODY_MONTAGE_SLOTS: tuple[str, ...] = (
    "DefaultSlot",
    "UpperBody.WeaponEquip",
    "UpperBody.WeaponReload",
    "UpperBody.AdditiveRecoil",
    "UpperBody.MeleeStrike",
    "UpperBody.MeleeDefense",
    "UpperBody.CoverTransition",
    "FullBody.CoverTransition",
    "FullBody.CoverPeek",
    "FullBody.MeleeHeavy",
    "FullBody.MeleeEvade",
    "FullBody.HitReact",
    "FullBody.SmartObjectEntry",
    "FullBody.SmartObjectLoop",
    "FullBody.SmartObjectExit",
)

TARGET_METAHUMAN_MESH_CANDIDATES: tuple[str, ...] = (
    "/Game/MetaHumans/MHC_pilot/Body/SKM_MHC_pilot_BodyMesh",
    "/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/f_med_nrw_body",
    "/Game/MetaHumans/Common/Male/Medium/NormalWeight/Body/m_med_nrw_body",
)

PRESERVED_ANIM_CURVES: tuple[str, ...] = (
    "Speed",
    "FootLock_L",
    "FootLock_R",
    "FootPlant_L",
    "FootPlant_R",
    "DistanceToStop",
    "YawDelta",
    "HandIK_L_Alpha",
    "HandIK_R_Alpha",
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

IK_AUX_BONES: tuple[str, ...] = (
    "ik_foot_root",
    "ik_foot_l",
    "ik_foot_r",
    "ik_hand_root",
    "ik_hand_gun",
    "ik_hand_l",
    "ik_hand_r",
)

BONE_TRANSLATION_RETARGET_POLICY: dict[str, str] = {
    "root": "Animation",
    "pelvis": "AnimationScaled",
    **{ik_bone: "Animation" for ik_bone in IK_AUX_BONES},
    "default_other_bones": "Skeleton",
}


# =============================================================================
# 2. Multi-Skeleton IK Rig Chain Maps (Exact 18 Chains, Zero Finger Clobbering)
# =============================================================================


def _ue5_18_chains() -> tuple[dict[str, Any], ...]:
    """Canonical 18-chain UE5 Manny / Lyra / MetaHuman chain layout."""
    return (
        {"chain_name": "Spine", "start_bone": "spine_01", "end_bone": "spine_05", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "Head", "start_bone": "neck_01", "end_bone": "head", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftClavicle", "start_bone": "clavicle_l", "end_bone": "clavicle_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightClavicle", "start_bone": "clavicle_r", "end_bone": "clavicle_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftArm", "start_bone": "upperarm_l", "end_bone": "hand_l", "ik_goal": "hand_l_goal", "solver_mode": "IK_And_FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightArm", "start_bone": "upperarm_r", "end_bone": "hand_r", "ik_goal": "hand_r_goal", "solver_mode": "IK_And_FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftLeg", "start_bone": "thigh_l", "end_bone": "ball_l", "ik_goal": "foot_l_goal", "solver_mode": "IK_FootLock", "translation_mode": "None", "blend_to_source": 1.0},
        {"chain_name": "RightLeg", "start_bone": "thigh_r", "end_bone": "ball_r", "ik_goal": "foot_r_goal", "solver_mode": "IK_FootLock", "translation_mode": "None", "blend_to_source": 1.0},
        # 10 finger chains: strictly FK, translation_mode=None, never clobbered.
        {"chain_name": "LeftThumb", "start_bone": "thumb_01_l", "end_bone": "thumb_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftIndex", "start_bone": "index_01_l", "end_bone": "index_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftMiddle", "start_bone": "middle_01_l", "end_bone": "middle_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftRing", "start_bone": "ring_01_l", "end_bone": "ring_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftPinky", "start_bone": "pinky_01_l", "end_bone": "pinky_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightThumb", "start_bone": "thumb_01_r", "end_bone": "thumb_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightIndex", "start_bone": "index_01_r", "end_bone": "index_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightMiddle", "start_bone": "middle_01_r", "end_bone": "middle_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightRing", "start_bone": "ring_01_r", "end_bone": "ring_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightPinky", "start_bone": "pinky_01_r", "end_bone": "pinky_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    )


def _ue4_18_chains() -> tuple[dict[str, Any], ...]:
    """Canonical 18-chain UE4 Mannequin (Kubold / MoCap Online UE4 packs) -> MetaHuman mapping."""
    return (
        {"chain_name": "Spine", "start_bone": "spine_01", "end_bone": "spine_03", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "Head", "start_bone": "neck_01", "end_bone": "head", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftClavicle", "start_bone": "clavicle_l", "end_bone": "clavicle_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightClavicle", "start_bone": "clavicle_r", "end_bone": "clavicle_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftArm", "start_bone": "upperarm_l", "end_bone": "hand_l", "ik_goal": "hand_l_goal", "solver_mode": "IK_And_FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightArm", "start_bone": "upperarm_r", "end_bone": "hand_r", "ik_goal": "hand_r_goal", "solver_mode": "IK_And_FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftLeg", "start_bone": "thigh_l", "end_bone": "ball_l", "ik_goal": "foot_l_goal", "solver_mode": "IK_FootLock", "translation_mode": "None", "blend_to_source": 1.0},
        {"chain_name": "RightLeg", "start_bone": "thigh_r", "end_bone": "ball_r", "ik_goal": "foot_r_goal", "solver_mode": "IK_FootLock", "translation_mode": "None", "blend_to_source": 1.0},
        # 10 UE4 finger chains: strictly FK, preserves Kubold/MoCap Online trigger & grip finger poses.
        {"chain_name": "LeftThumb", "start_bone": "thumb_01_l", "end_bone": "thumb_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftIndex", "start_bone": "index_01_l", "end_bone": "index_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftMiddle", "start_bone": "middle_01_l", "end_bone": "middle_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftRing", "start_bone": "ring_01_l", "end_bone": "ring_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftPinky", "start_bone": "pinky_01_l", "end_bone": "pinky_03_l", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightThumb", "start_bone": "thumb_01_r", "end_bone": "thumb_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightIndex", "start_bone": "index_01_r", "end_bone": "index_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightMiddle", "start_bone": "middle_01_r", "end_bone": "middle_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightRing", "start_bone": "ring_01_r", "end_bone": "ring_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightPinky", "start_bone": "pinky_01_r", "end_bone": "pinky_03_r", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    )


def _mixamo_18_chains(prefix: str = "mixamorig:") -> tuple[dict[str, Any], ...]:
    """Canonical 18-chain Mixamo humanoid -> MetaHuman mapping (supports prefixed or stripped bones)."""
    p = prefix
    return (
        {"chain_name": "Spine", "start_bone": f"{p}Spine", "end_bone": f"{p}Spine2", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "Head", "start_bone": f"{p}Neck", "end_bone": f"{p}Head", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftClavicle", "start_bone": f"{p}LeftShoulder", "end_bone": f"{p}LeftShoulder", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightClavicle", "start_bone": f"{p}RightShoulder", "end_bone": f"{p}RightShoulder", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftArm", "start_bone": f"{p}LeftArm", "end_bone": f"{p}LeftHand", "ik_goal": "hand_l_goal", "solver_mode": "IK_And_FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightArm", "start_bone": f"{p}RightArm", "end_bone": f"{p}RightHand", "ik_goal": "hand_r_goal", "solver_mode": "IK_And_FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftLeg", "start_bone": f"{p}LeftUpLeg", "end_bone": f"{p}LeftToeBase", "ik_goal": "foot_l_goal", "solver_mode": "IK_FootLock", "translation_mode": "None", "blend_to_source": 1.0},
        {"chain_name": "RightLeg", "start_bone": f"{p}RightUpLeg", "end_bone": f"{p}RightToeBase", "ik_goal": "foot_r_goal", "solver_mode": "IK_FootLock", "translation_mode": "None", "blend_to_source": 1.0},
        # 10 Mixamo finger chains: strictly FK, preserves glass/utensil/typing/tool finger poses.
        {"chain_name": "LeftThumb", "start_bone": f"{p}LeftHandThumb1", "end_bone": f"{p}LeftHandThumb3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftIndex", "start_bone": f"{p}LeftHandIndex1", "end_bone": f"{p}LeftHandIndex3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftMiddle", "start_bone": f"{p}LeftHandMiddle1", "end_bone": f"{p}LeftHandMiddle3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftRing", "start_bone": f"{p}LeftHandRing1", "end_bone": f"{p}LeftHandRing3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "LeftPinky", "start_bone": f"{p}LeftHandPinky1", "end_bone": f"{p}LeftHandPinky3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightThumb", "start_bone": f"{p}RightHandThumb1", "end_bone": f"{p}RightHandThumb3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightIndex", "start_bone": f"{p}RightHandIndex1", "end_bone": f"{p}RightHandIndex3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightMiddle", "start_bone": f"{p}RightHandMiddle1", "end_bone": f"{p}RightHandMiddle3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightRing", "start_bone": f"{p}RightHandRing1", "end_bone": f"{p}RightHandRing3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
        {"chain_name": "RightPinky", "start_bone": f"{p}RightHandPinky1", "end_bone": f"{p}RightHandPinky3", "solver_mode": "FK", "translation_mode": "None", "blend_to_source": 0.0},
    )


SKELETON_PROFILES: dict[str, dict[str, Any]] = {
    "UE5_Manny": {
        "source_skeleton": "UE5_Manny",
        "ik_rig_name": "IK_Lyra_Mannequin",
        "ik_rig_path": f"{IK_RIG_FOLDER}/IK_Lyra_Mannequin",
        "retargeter_name": "RTG_Lyra_To_MetaHuman",
        "retargeter_path": f"{IK_RIG_FOLDER}/RTG_Lyra_To_MetaHuman",
        "fallback_retargeter_path": f"{IK_RIG_FOLDER}/RTG_GASP_To_MetaHuman",
        "retarget_root_bone": "pelvis",
        "mesh_candidates": (
            "/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny",
            "/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny",
            "/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin",
            "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple",
        ),
        "reference_pose_calibration": {
            "source_rest_pose": "UE5_APose",
            "target_rest_pose": "MetaHuman_APose",
            "upperarm_drop_deg": 0.0,
            "preserve_authored_fingers": True,
        },
        "chains": _ue5_18_chains(),
    },
    "UE4_Mannequin": {
        "source_skeleton": "UE4_Mannequin",
        "ik_rig_name": "IK_UE4_Mannequin",
        "ik_rig_path": f"{IK_RIG_FOLDER}/IK_UE4_Mannequin",
        "retargeter_name": "RTG_UE4_To_MetaHuman",
        "retargeter_path": f"{IK_RIG_FOLDER}/RTG_UE4_To_MetaHuman",
        "fallback_retargeter_path": f"{IK_RIG_FOLDER}/RTG_Lyra_To_MetaHuman",
        "retarget_root_bone": "pelvis",
        "mesh_candidates": (
            "/Game/Animation/Imports/UE4_Mannequin/SK_Mannequin",
            "/Game/Characters/UE4_Mannequin/Mesh/SK_Mannequin",
            "/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny",
        ),
        "reference_pose_calibration": {
            "source_rest_pose": "UE4_APose",
            "target_rest_pose": "MetaHuman_APose",
            "upperarm_drop_deg": -5.0,
            "preserve_authored_fingers": True,
        },
        "chains": _ue4_18_chains(),
    },
    "Mixamo": {
        "source_skeleton": "Mixamo",
        "ik_rig_name": "IK_Mixamo",
        "ik_rig_path": f"{IK_RIG_FOLDER}/IK_Mixamo",
        "retargeter_name": "RTG_Mixamo_To_MetaHuman",
        "retargeter_path": f"{IK_RIG_FOLDER}/RTG_Mixamo_To_MetaHuman",
        "fallback_retargeter_path": f"{IK_RIG_FOLDER}/RTG_Lyra_To_MetaHuman",
        "retarget_root_bone": "mixamorig:Hips",
        "mesh_candidates": (
            "/Game/Animation/Imports/Mixamo/SKM_Mixamo_YBot",
            "/Game/Animation/Imports/Mixamo/SKM_Mixamo_XBot",
            "/Game/Animation/Imports/Mixamo/YBot",
        ),
        "reference_pose_calibration": {
            "source_rest_pose": "Mixamo_TPose",
            "target_rest_pose": "MetaHuman_APose",
            "upperarm_drop_deg": 42.0,
            "preserve_authored_fingers": True,
        },
        "chains": _mixamo_18_chains("mixamorig:"),
    },
}


# =============================================================================
# 3. Ergonomic Standards Loader & Resolver
# =============================================================================


def load_ergonomic_standards(path: Path = ERGONOMIC_STANDARDS_PATH) -> dict[str, Any]:
    """Loads SpaceGame's canonical `ergonomic_standards.json` contract."""
    if not path.is_file():
        raise FileNotFoundError(f"Ergonomic standards contract not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def build_ergonomic_profile_index(standards: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Builds a lookup map of every valid ergonomic_profile key -> canonical archetype metadata.

    Accepts:
      - Canonical archetype keys (`ship_pilot_hotas`, `seated_dining_office_booth`,
        `seated_bar_stool`, `seated_floor_cushion`, `bed_and_crew_bunk`,
        `standing_console_intercom_workbench`, `weapons_rifle_and_pistol`)
      - Every canonical `slot_kind` listed in `applies_to_slot_kinds` (e.g., `sit_pilot_helm`,
        `sit_diner_booth`, `lie_bunk_sleep`, `stand_workbench_repair`, `weapon_rifle`)
      - Exempt slot kinds listed in `non_ergonomic_exempt_slot_kinds` (e.g., `stand_crate_pickup_drop`)
      - `"none"` / `"exempt"` for pure locomotion / traversal clips without fixed prop contact.
    """
    index: dict[str, dict[str, Any]] = {
        "none": {
            "profile_key": "none",
            "archetype_id": "none",
            "title": "Free-space locomotion / traversal (no fixed prop contact)",
            "canonical_metrics": {},
            "exempt": True,
        },
        "exempt": {
            "profile_key": "exempt",
            "archetype_id": "exempt",
            "title": "Explicitly exempt non-contact motion clip",
            "canonical_metrics": {},
            "exempt": True,
        },
    }

    archetypes = standards.get("archetypes", {})
    if isinstance(archetypes, Mapping):
        for arch_id, arch in archetypes.items():
            if not isinstance(arch, Mapping):
                continue
            metrics = dict(arch.get("canonical_metrics") or arch.get("canonical_frame") or {})
            entry = {
                "profile_key": arch_id,
                "archetype_id": arch_id,
                "title": str(arch.get("title", arch_id)),
                "canonical_metrics": metrics,
                "tolerances": dict(arch.get("tolerances") or {}),
                "contextual_anims": list(arch.get("contextual_anims") or []),
                "exempt": False,
            }
            index[arch_id] = entry
            for slot_kind in arch.get("applies_to_slot_kinds", []) or []:
                slot_key = str(slot_kind)
                slot_entry = dict(entry)
                slot_entry["profile_key"] = slot_key
                slot_entry["slot_kind"] = slot_key
                index[slot_key] = slot_entry

    for exempt_slot in standards.get("non_ergonomic_exempt_slot_kinds", []) or []:
        slot_key = str(exempt_slot)
        index[slot_key] = {
            "profile_key": slot_key,
            "archetype_id": "non_ergonomic_exempt",
            "slot_kind": slot_key,
            "title": f"Non-ergonomic exempt Smart-Object slot ({slot_key})",
            "canonical_metrics": {},
            "exempt": True,
        }

    return index


# =============================================================================
# 4. Data Models, Normalization & Deterministic Routing
# =============================================================================


@dataclass(frozen=True)
class ClipRetargetSpec:
    """Normalized specification for a single animation clip inside a pack manifest."""

    source_path: str
    target_name: str
    stance: str
    ergonomic_profile: str
    register_psd: bool | str
    create_montage: bool | str
    root_motion: bool
    preserve_fingers: bool = True
    preserve_hand_ik: bool = True
    target_dir: str = ""
    animgym_camera: str = ""
    notes: str = ""


@dataclass(frozen=True)
class PackManifest:
    """Normalized representation of a SpaceGame animation pack manifest."""

    schema: str
    pack_id: str
    pack_title: str
    source_skeleton: str
    category: str
    clips: tuple[ClipRetargetSpec, ...]
    default_target_root: str = ""
    retargeter_override: str = ""


def normalize_ue_package_path(path_str: str) -> str:
    """Strips optional `.ObjectName` suffix and trailing slash from `/Game/...` package paths."""
    cleaned = path_str.strip().replace("\\", "/")
    if not cleaned.startswith("/Game/"):
        return cleaned
    cleaned = cleaned.rstrip("/")
    if "." in cleaned.rsplit("/", 1)[-1]:
        head, tail = cleaned.rsplit("/", 1)
        cleaned = f"{head}/{tail.split('.', 1)[0]}"
    return cleaned


def is_fbx_source_path(source_path: str) -> bool:
    return source_path.strip().lower().endswith(".fbx")


def ue_package_to_disk_path(ue_pkg: str, content_dir: Path = CONTENT_DIR) -> Path:
    norm = normalize_ue_package_path(ue_pkg)
    if not norm.startswith("/Game/"):
        raise ValueError(f"Expected /Game/... UE package path, got: {ue_pkg!r}")
    return content_dir / (norm[len("/Game/") :] + ".uasset")


def resolve_source_disk_path(source_path: str, repo_root: Path = REPO_ROOT, content_dir: Path = CONTENT_DIR) -> Path:
    """Resolves either a `/Game/...` package path or local `.fbx` path to its disk Path."""
    if source_path.strip().startswith("/Game/"):
        return ue_package_to_disk_path(source_path, content_dir=content_dir)
    p = Path(source_path)
    return p if p.is_absolute() else (repo_root / p)


def normalize_source_skeleton(raw: str) -> str:
    key = raw.strip().lower()
    if key in SOURCE_SKELETON_ALIASES:
        return SOURCE_SKELETON_ALIASES[key]
    return raw.strip()


def ensure_mh_prefix(name: str) -> str:
    stem = name.strip()
    if stem.lower().endswith(".uasset"):
        stem = stem[:-7]
    if stem.startswith("MH_"):
        return stem
    return f"MH_{stem}"


def resolve_target_psd(
    category: str,
    stance: str,
    target_name: str,
    register_psd: bool | str,
) -> str | None:
    """Deterministically routes a clip to one of SpaceGame's 11 canonical `PSD_*` databases.

    Returns `None` when `register_psd` is False (e.g. one-shot montages or non-Motion-Matching
    Smart-Object transitions) or the canonical `PSD_*` name when enabled.
    """
    if register_psd is False or register_psd is None or register_psd == "":
        return None
    if isinstance(register_psd, str):
        return register_psd.strip()

    low_stance = stance.strip().lower()
    low_name = target_name.lower()

    # 1. Explicit stance routing (highest priority, matches SpaceAnimInstance.cpp)
    stance_map: dict[str, str] = {
        "cover_high": "PSD_Combat_CoverHigh",
        "cover_low": "PSD_Combat_CoverLow",
        "rifle_ads": "PSD_Armed_Rifle_ADS",
        "pistol_ads": "PSD_Armed_Rifle_ADS",
        "rifle_low_ready": "PSD_Armed_Rifle_LowReady",
        "rifle_hipfire": "PSD_Armed_Rifle_LowReady",
        "pistol_low_ready": "PSD_Armed_Rifle_LowReady",
        "cqc": "PSD_Combat_UnarmedCQC",
        "carry_crate": "PSD_Carry_CargoCrate",
        "seated_pilot": "PSD_Seated_ShipCrew",
        "seated_turret": "PSD_Seated_ShipCrew",
        "seated_engineering": "PSD_Seated_ShipCrew",
        "seated_social": "PSD_Seated_CivilianSocial",
        "seated_bar": "PSD_Seated_CivilianSocial",
        "seated_floor_cushion": "PSD_Seated_CivilianSocial",
        "unarmed_jog": "PSD_Unarmed_JogSprint",
        "unarmed_sprint": "PSD_Unarmed_JogSprint",
        "unarmed_crouch": "PSD_Combat_CoverLow",
        "unarmed_walk": "PSD_Unarmed_WalkRelaxed",
    }
    if low_stance in stance_map:
        return stance_map[low_stance]

    # 2. Category + clip name fallback routing
    if category == "cover":
        if "high" in low_name or "wall" in low_name or "corner" in low_name:
            return "PSD_Combat_CoverHigh"
        return "PSD_Combat_CoverLow"
    if category == "patrol":
        if any(tok in low_name for tok in ("ads", "aim", "ironsight", "strafe")):
            return "PSD_Armed_Rifle_ADS"
        return "PSD_Armed_Rifle_LowReady"
    if category == "cockpit":
        return "PSD_Seated_ShipCrew"
    if category == "living":
        if any(tok in low_name for tok in ("crate", "carry", "cargo", "box")):
            return "PSD_Carry_CargoCrate"
        if any(tok in low_name for tok in ("sit", "seat", "chair", "bar", "booth", "dine", "eat", "drink", "cushion")):
            return "PSD_Seated_CivilianSocial"
        if any(tok in low_name for tok in ("flee", "run", "panic", "sprint")):
            return "PSD_Unarmed_JogSprint"
        return "PSD_Unarmed_WalkRelaxed"
    if category == "traversal":
        if any(tok in low_name for tok in ("jog", "run", "sprint", "vault", "hurdle", "slide", "roll", "jump")):
            return "PSD_Unarmed_JogSprint"
        if any(tok in low_name for tok in ("crouch", "sneak")):
            return "PSD_Combat_CoverLow"
        return "PSD_Unarmed_WalkBrisk"

    return "PSD_Unarmed_WalkRelaxed"


def resolve_montage_slot(category: str, stance: str, target_name: str, create_montage: bool | str) -> str | None:
    """Deterministically selects the canonical ABP montage slot for clips requesting a montage."""
    if create_montage is False or create_montage is None or create_montage == "":
        return None
    if isinstance(create_montage, str):
        return create_montage.strip()

    low = target_name.lower()
    if "reload" in low:
        return "UpperBody.WeaponReload"
    if any(tok in low for tok in ("equip", "unequip", "holster", "draw")):
        return "UpperBody.WeaponEquip"
    if any(tok in low for tok in ("recoil", "fire", "shoot")) and "peek" not in low and "blind" not in low:
        return "UpperBody.AdditiveRecoil"
    if "hitreact" in low or "flinch" in low:
        return "FullBody.HitReact"
    if any(tok in low for tok in ("peek", "blindfire", "blind_fire", "popup", "pop_up")):
        return "FullBody.CoverPeek"
    if category == "cover" or "cover" in low:
        return "FullBody.CoverTransition"
    if stance == "cqc" or any(tok in low for tok in ("punch", "jab", "hook", "melee", "strike")):
        return "UpperBody.MeleeStrike"
    if category in ("living", "cockpit"):
        if any(tok in low for tok in ("enter", "into", "sitdown", "sit_down", "liedown", "lie_down", "pickup", "pick_up")):
            return "FullBody.SmartObjectEntry"
        if any(tok in low for tok in ("exit", "out", "standup", "stand_up", "wake", "drop")):
            return "FullBody.SmartObjectExit"
        return "FullBody.SmartObjectLoop"
    return "DefaultSlot"


def parse_pack_manifest_dict(raw: Mapping[str, Any]) -> PackManifest:
    """Parses a raw JSON dictionary into a normalized `PackManifest`."""
    schema = str(raw.get("schema", MANIFEST_SCHEMA)).strip()
    pack_id = str(raw.get("pack_id", "")).strip()
    pack_title = str(raw.get("pack_title", pack_id)).strip()
    source_skeleton = normalize_source_skeleton(str(raw.get("source_skeleton", "")))
    category = str(raw.get("category", "")).strip().lower()
    default_target_root = str(raw.get("default_target_root", "")).strip().rstrip("/")
    retargeter_override = str(raw.get("retargeter_override", "")).strip()

    clips_raw = raw.get("clips", [])
    clips: list[ClipRetargetSpec] = []
    if isinstance(clips_raw, list):
        for item in clips_raw:
            if not isinstance(item, Mapping):
                continue
            clips.append(
                ClipRetargetSpec(
                    source_path=str(item.get("source_path", "")).strip(),
                    target_name=str(item.get("target_name", "")).strip(),
                    stance=str(item.get("stance", "unarmed")).strip().lower(),
                    ergonomic_profile=str(item.get("ergonomic_profile", "none")).strip(),
                    register_psd=item.get("register_psd", False),
                    create_montage=item.get("create_montage", False),
                    root_motion=bool(item.get("root_motion", False)),
                    preserve_fingers=bool(item.get("preserve_fingers", True)),
                    preserve_hand_ik=bool(item.get("preserve_hand_ik", True)),
                    target_dir=str(item.get("target_dir", "")).strip().rstrip("/"),
                    animgym_camera=str(item.get("animgym_camera", "")).strip(),
                    notes=str(item.get("notes", "")).strip(),
                )
            )

    return PackManifest(
        schema=schema,
        pack_id=pack_id,
        pack_title=pack_title,
        source_skeleton=source_skeleton,
        category=category,
        clips=tuple(clips),
        default_target_root=default_target_root,
        retargeter_override=retargeter_override,
    )


def load_pack_manifest(manifest_path: Path) -> PackManifest:
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        raise ValueError(f"Manifest must be a JSON object: {manifest_path}")
    return parse_pack_manifest_dict(raw)


# =============================================================================
# 5. Strict Manifest, Ergonomic & Finger-Fidelity Validation
# =============================================================================


def validate_pack_manifest(
    manifest: PackManifest,
    *,
    ergonomic_standards_path: Path = ERGONOMIC_STANDARDS_PATH,
    check_source_files_exist: bool = False,
    repo_root: Path = REPO_ROOT,
    content_dir: Path = CONTENT_DIR,
) -> dict[str, Any]:
    """Validates manifest schema, skeleton profile, ergonomic profiles, PSD routing, and finger safety."""
    errors: list[str] = []
    warnings: list[str] = []

    if manifest.schema != MANIFEST_SCHEMA:
        errors.append(f"Unsupported manifest schema {manifest.schema!r} (expected {MANIFEST_SCHEMA!r})")
    if not manifest.pack_id or not re.match(r"^[a-z0-9][a-z0-9_-]{1,63}$", manifest.pack_id):
        errors.append(f"Invalid pack_id {manifest.pack_id!r} (expected lowercase slug [a-z0-9_-])")
    if manifest.source_skeleton not in VALID_SOURCE_SKELETONS:
        errors.append(
            f"Unsupported source_skeleton {manifest.source_skeleton!r}; valid: {list(VALID_SOURCE_SKELETONS)}"
        )
    if manifest.category not in VALID_CATEGORIES:
        errors.append(f"Unsupported category {manifest.category!r}; valid: {list(VALID_CATEGORIES)}")
    if not manifest.clips:
        errors.append("Manifest must contain at least one clip in `clips[]`")

    # Verify target skeleton profile maintains all 18 chains & finger preservation.
    profile = SKELETON_PROFILES.get(manifest.source_skeleton)
    if profile is not None:
        chains = profile.get("chains", ())
        chain_names = {c["chain_name"] for c in chains}
        missing_fingers = [fn for fn in FINGER_CHAIN_NAMES if fn not in chain_names]
        if missing_fingers:
            errors.append(f"Skeleton profile {manifest.source_skeleton} missing finger chains: {missing_fingers}")
        if not profile.get("reference_pose_calibration", {}).get("preserve_authored_fingers", False):
            errors.append(f"Skeleton profile {manifest.source_skeleton} must preserve authored fingers")

    standards = load_ergonomic_standards(ergonomic_standards_path)
    ergo_index = build_ergonomic_profile_index(standards)

    seen_targets: set[str] = set()
    psd_counts: Counter[str] = Counter()
    ergo_counts: Counter[str] = Counter()
    montage_count = 0
    root_motion_count = 0
    existing_sources = 0
    missing_sources: list[str] = []

    for idx, clip in enumerate(manifest.clips):
        prefix = f"clips[{idx}] ({clip.target_name or clip.source_path})"
        if not clip.source_path:
            errors.append(f"{prefix}: missing source_path")
        if not clip.target_name:
            errors.append(f"{prefix}: missing target_name")
        else:
            mh_name = ensure_mh_prefix(clip.target_name)
            if mh_name in seen_targets:
                errors.append(f"{prefix}: duplicate target_name {mh_name!r}")
            seen_targets.add(mh_name)

        if clip.stance not in VALID_STANCES:
            errors.append(f"{prefix}: invalid stance {clip.stance!r}")

        if clip.ergonomic_profile not in ergo_index:
            errors.append(
                f"{prefix}: ergonomic_profile {clip.ergonomic_profile!r} not found in ergonomic_standards.json"
            )
        else:
            ergo_counts[ergo_index[clip.ergonomic_profile]["archetype_id"]] += 1

        # Strict finger-preservation invariant: never allow clobbering authored finger poses.
        if not clip.preserve_fingers:
            errors.append(
                f"{prefix}: preserve_fingers=False is forbidden (retarget pipeline must never clobber authored fingers)"
            )

        psd_name = resolve_target_psd(manifest.category, clip.stance, clip.target_name, clip.register_psd)
        if psd_name is not None:
            if psd_name not in CANONICAL_DATABASE_TO_SCHEMA:
                errors.append(
                    f"{prefix}: unknown PoseSearchDatabase {psd_name!r}; valid: {sorted(CANONICAL_DATABASE_TO_SCHEMA)}"
                )
            else:
                psd_counts[psd_name] += 1

        montage_slot = resolve_montage_slot(manifest.category, clip.stance, clip.target_name, clip.create_montage)
        if montage_slot is not None:
            if montage_slot not in BODY_MONTAGE_SLOTS:
                errors.append(
                    f"{prefix}: invalid montage slot {montage_slot!r}; valid: {list(BODY_MONTAGE_SLOTS)}"
                )
            else:
                montage_count += 1

        if clip.root_motion:
            root_motion_count += 1

        if clip.source_path:
            disk_path = resolve_source_disk_path(clip.source_path, repo_root=repo_root, content_dir=content_dir)
            if disk_path.is_file():
                existing_sources += 1
            else:
                missing_sources.append(clip.source_path)
                if check_source_files_exist:
                    errors.append(f"{prefix}: source file not found on disk: {disk_path}")

    if missing_sources and not check_source_files_exist:
        warnings.append(
            f"{len(missing_sources)}/{len(manifest.clips)} source clips are not yet staged on disk "
            f"(expected for starter templates before Fab/Mixamo drop-in)."
        )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "pack_id": manifest.pack_id,
        "source_skeleton": manifest.source_skeleton,
        "category": manifest.category,
        "total_clips": len(manifest.clips),
        "existing_sources_on_disk": existing_sources,
        "missing_sources_count": len(missing_sources),
        "psd_routed_counts": dict(sorted(psd_counts.items())),
        "ergonomic_archetype_counts": dict(sorted(ergo_counts.items())),
        "montage_count": montage_count,
        "root_motion_count": root_motion_count,
        "finger_preservation_enforced": True,
    }


# =============================================================================
# 6. Retarget Planning, PSD Manifest & AnimGym 18 FPS Preview Generation
# =============================================================================


def resolve_clip_target_ue_path(manifest: PackManifest, clip: ClipRetargetSpec) -> str:
    """Computes the canonical `/Game/.../MH_<Name>` output package path for a clip."""
    if clip.target_dir:
        target_dir = clip.target_dir
    elif manifest.default_target_root:
        target_dir = manifest.default_target_root
    else:
        base = CATEGORY_DEFAULT_TARGET_DIRS.get(manifest.category, "/Game/Animation/MetaHuman/Retargeted")
        target_dir = f"{base}/{manifest.pack_id}"
    return f"{target_dir}/{ensure_mh_prefix(clip.target_name)}"


def resolve_clip_montage_ue_path(manifest: PackManifest, clip: ClipRetargetSpec) -> str:
    """Computes the canonical `/Game/Animation/MetaHuman/Montages/<pack_id>/AM_<Name>` path."""
    mh_stem = ensure_mh_prefix(clip.target_name)
    bare = mh_stem[3:] if mh_stem.startswith("MH_") else mh_stem
    return f"{DEFAULT_MONTAGE_ROOT}/{manifest.pack_id}/AM_{bare}"


def plan_pack_ingestion(
    manifest: PackManifest,
    *,
    overwrite: bool = False,
    batch_size: int = DEFAULT_BATCH_SIZE,
    ergonomic_standards_path: Path = ERGONOMIC_STANDARDS_PATH,
    repo_root: Path = REPO_ROOT,
    content_dir: Path = CONTENT_DIR,
    existing_target_checker: Callable[[str], bool] | None = None,
) -> dict[str, Any]:
    """Builds the deterministic retarget batches, montage plan, PSD manifest, and AnimGym 18 FPS list."""
    standards = load_ergonomic_standards(ergonomic_standards_path)
    ergo_index = build_ergonomic_profile_index(standards)
    profile = SKELETON_PROFILES[manifest.source_skeleton]
    retargeter_path = manifest.retargeter_override or profile["retargeter_path"]

    def _target_exists(ue_pkg: str) -> bool:
        if existing_target_checker is not None:
            return bool(existing_target_checker(ue_pkg))
        return ue_package_to_disk_path(ue_pkg, content_dir=content_dir).is_file()

    queued_items: list[dict[str, Any]] = []
    skipped_existing: list[str] = []
    fbx_imports: list[dict[str, Any]] = []
    montage_plan: list[dict[str, Any]] = []
    psd_buckets: dict[str, list[str]] = {}
    animgym_clips: list[dict[str, Any]] = []

    for clip in manifest.clips:
        target_ue_path = resolve_clip_target_ue_path(manifest, clip)
        target_dir = target_ue_path.rsplit("/", 1)[0]
        target_stem = target_ue_path.rsplit("/", 1)[-1]
        source_disk = resolve_source_disk_path(clip.source_path, repo_root=repo_root, content_dir=content_dir)
        source_is_fbx = is_fbx_source_path(clip.source_path)

        staged_ue_source = (
            f"{DEFAULT_IMPORTS_UE_ROOT}/{manifest.pack_id}/{Path(clip.source_path).stem}"
            if source_is_fbx
            else normalize_ue_package_path(clip.source_path)
        )
        if source_is_fbx:
            fbx_imports.append(
                {
                    "fbx_disk_path": str(source_disk),
                    "fbx_exists_on_disk": source_disk.is_file(),
                    "import_dest_ue_dir": f"{DEFAULT_IMPORTS_UE_ROOT}/{manifest.pack_id}",
                    "import_dest_ue_path": staged_ue_source,
                    "source_skeleton": manifest.source_skeleton,
                }
            )

        ergo_meta = ergo_index.get(clip.ergonomic_profile, ergo_index["none"])
        psd_name = resolve_target_psd(manifest.category, clip.stance, clip.target_name, clip.register_psd)
        montage_slot = resolve_montage_slot(manifest.category, clip.stance, clip.target_name, clip.create_montage)

        already_exists = _target_exists(target_ue_path)
        item = {
            "source_path": clip.source_path,
            "staged_ue_source": staged_ue_source,
            "source_is_fbx": source_is_fbx,
            "source_exists_on_disk": source_disk.is_file(),
            "target_ue_path": target_ue_path,
            "target_dir": target_dir,
            "target_name": target_stem,
            "stance": clip.stance,
            "ergonomic_profile": clip.ergonomic_profile,
            "ergonomic_archetype": ergo_meta["archetype_id"],
            "ergonomic_metrics": ergo_meta["canonical_metrics"],
            "root_motion": clip.root_motion,
            "preserve_fingers": clip.preserve_fingers,
            "preserve_hand_ik": clip.preserve_hand_ik,
            "target_psd": psd_name,
            "montage_slot": montage_slot,
            "already_exists": already_exists,
        }

        if already_exists and not overwrite:
            skipped_existing.append(target_ue_path)
        else:
            queued_items.append(item)

        if psd_name is not None:
            psd_buckets.setdefault(psd_name, []).append(target_ue_path)

        if montage_slot is not None:
            montage_plan.append(
                {
                    "montage_ue_path": resolve_clip_montage_ue_path(manifest, clip),
                    "source_retargeted_sequence": target_ue_path,
                    "slot_name": montage_slot,
                    "root_motion": clip.root_motion,
                    "ergonomic_profile": clip.ergonomic_profile,
                }
            )

        animgym_clips.append(
            {
                "clip_id": f"{manifest.pack_id}_{target_stem.lower()}",
                "sequence_ue_path": target_ue_path,
                "montage_ue_path": resolve_clip_montage_ue_path(manifest, clip) if montage_slot else None,
                "category": manifest.category,
                "stance": clip.stance,
                "ergonomic_profile": clip.ergonomic_profile,
                "ergonomic_metrics": ergo_meta["canonical_metrics"],
                "camera_preset": clip.animgym_camera or CATEGORY_DEFAULT_ANIMGYM_CAMERA[manifest.category],
                "fps": ANIMGYM_CAPTURE_FPS,
                "frame_count": ANIMGYM_FRAMES_PER_CLIP,
                "frame_dt_sec": round(1.0 / ANIMGYM_CAPTURE_FPS, 6),
                "output_frame_pattern": f"Saved/AnimGym/{manifest.pack_id}/anim_gym_{target_stem.lower()}_f%02d.png",
                "output_gif_path": f"Saved/AnimGym/{manifest.pack_id}/anim_gym_{target_stem.lower()}.gif",
                "output_mp4_path": f"Saved/AnimGym/{manifest.pack_id}/anim_gym_{target_stem.lower()}.mp4",
            }
        )

    # Group queued items into target_dir chunks for IKRetargetBatchOperation.
    effective_batch = max(1, int(batch_size))
    by_dir: dict[str, list[dict[str, Any]]] = {}
    for item in queued_items:
        by_dir.setdefault(item["target_dir"], []).append(item)

    retarget_batches: list[dict[str, Any]] = []
    for target_dir in sorted(by_dir):
        items = by_dir[target_dir]
        for start in range(0, len(items), effective_batch):
            retarget_batches.append(
                {
                    "source_skeleton": manifest.source_skeleton,
                    "ik_rig_source": profile["ik_rig_path"],
                    "ik_rig_target": TARGET_IK_RIG_PATH,
                    "retargeter_path": retargeter_path,
                    "target_dir": target_dir,
                    "finger_chains_preserved": list(FINGER_CHAIN_NAMES),
                    "bone_translation_policy": dict(BONE_TRANSLATION_RETARGET_POLICY),
                    "preserved_curves": list(PRESERVED_ANIM_CURVES),
                    "items": items[start : start + effective_batch],
                }
            )

    psd_registration_manifest: dict[str, Any] = {
        "schema": PSD_MANIFEST_SCHEMA,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pack_id": manifest.pack_id,
        "source_skeleton": manifest.source_skeleton,
        "databases": {
            psd_name: {
                "database_ue_path": f"{POSE_SEARCH_DB_FOLDER}/{psd_name}",
                "schema_ue_path": CANONICAL_DATABASE_TO_SCHEMA[psd_name],
                "clip_count": len(clips_list),
                "sequences": sorted(set(clips_list)),
            }
            for psd_name, clips_list in sorted(psd_buckets.items())
        },
        "total_registered_clips": sum(len(set(v)) for v in psd_buckets.values()),
    }

    animgym_preview_manifest: dict[str, Any] = {
        "schema": ANIMGYM_PREVIEW_SCHEMA,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pack_id": manifest.pack_id,
        "pack_title": manifest.pack_title,
        "capture_fps": ANIMGYM_CAPTURE_FPS,
        "frames_per_clip": ANIMGYM_FRAMES_PER_CLIP,
        "output_root": f"Saved/AnimGym/{manifest.pack_id}",
        "stitch_command": (
            f"/opt/homebrew/bin/python3 Tools/stitch_anim_gym.py "
            f"--input-dir Saved/AnimGym/{manifest.pack_id} "
            f"--output-dir Saved/AnimGym/{manifest.pack_id}/review "
            f"--fps {ANIMGYM_CAPTURE_FPS}"
        ),
        "clip_count": len(animgym_clips),
        "clips": animgym_clips,
    }

    return {
        "pack_id": manifest.pack_id,
        "source_skeleton": manifest.source_skeleton,
        "retargeter_path": retargeter_path,
        "retarget_root_bone": profile["retarget_root_bone"],
        "chain_count": len(profile["chains"]),
        "finger_chain_count": len(FINGER_CHAIN_NAMES),
        "queued_count": len(queued_items),
        "skipped_existing_count": len(skipped_existing),
        "skipped_existing": skipped_existing,
        "batch_count": len(retarget_batches),
        "fbx_import_count": len(fbx_imports),
        "fbx_imports": fbx_imports,
        "retarget_batches": retarget_batches,
        "montage_plan": montage_plan,
        "psd_registration_manifest": psd_registration_manifest,
        "animgym_preview_manifest": animgym_preview_manifest,
    }


# =============================================================================
# 7. Live UE 5.8.4 Editor Python Execution (FBX Import, IK Retarget, Montage, PSD)
# =============================================================================


def _log(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log(f"[batch_retarget_pack] {msg}")
    else:
        print(f"[batch_retarget_pack] {msg}")


def _warn(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log_warning(f"[batch_retarget_pack] {msg}")
    else:
        print(f"[batch_retarget_pack] WARNING: {msg}", file=sys.stderr)


def _ue_asset_exists(ue_pkg: str) -> bool:
    if not HAS_UNREAL:
        return ue_package_to_disk_path(ue_pkg).is_file()
    return bool(unreal.EditorAssetLibrary.does_asset_exist(normalize_ue_package_path(ue_pkg)))


def _ue_load_asset(ue_pkg: str) -> Any:
    if not HAS_UNREAL:
        return None
    norm = normalize_ue_package_path(ue_pkg)
    if not unreal.EditorAssetLibrary.does_asset_exist(norm):
        return None
    return unreal.EditorAssetLibrary.load_asset(norm)


def _ue_ensure_directory(ue_dir: str) -> None:
    if HAS_UNREAL and not unreal.EditorAssetLibrary.does_directory_exist(ue_dir):
        unreal.EditorAssetLibrary.make_directory(ue_dir)


def _resolve_first_mesh_ue(candidates: Sequence[str]) -> tuple[Any, str]:
    for cand in candidates:
        obj = _ue_load_asset(cand)
        if obj is not None:
            return obj, cand
    return None, ""


def _import_fbx_clips_ue(fbx_imports: Sequence[Mapping[str, Any]], source_skeleton: str) -> dict[str, Any]:
    """Imports staged `.fbx` animation files into `/Game/Animation/Imports/<pack_id>/`."""
    summary: dict[str, Any] = {"imported": [], "skipped_existing": [], "missing_files": [], "errors": []}
    if not HAS_UNREAL or not fbx_imports:
        return summary

    profile = SKELETON_PROFILES[source_skeleton]
    src_mesh, _ = _resolve_first_mesh_ue(profile["mesh_candidates"])
    src_skel = src_mesh.skeleton if (src_mesh is not None and hasattr(src_mesh, "skeleton")) else None

    tasks = []
    for entry in fbx_imports:
        dest_pkg = entry["import_dest_ue_path"]
        if _ue_asset_exists(dest_pkg):
            summary["skipped_existing"].append(dest_pkg)
            continue
        if not Path(entry["fbx_disk_path"]).is_file():
            summary["missing_files"].append(entry["fbx_disk_path"])
            continue
        _ue_ensure_directory(entry["import_dest_ue_dir"])
        task = unreal.AssetImportTask()
        task.filename = entry["fbx_disk_path"]
        task.destination_path = entry["import_dest_ue_dir"]
        task.destination_name = Path(entry["fbx_disk_path"]).stem
        task.automated = True
        task.save = True
        task.replace_existing = True
        opts = unreal.FbxImportUI()
        opts.import_mesh = False
        opts.import_animations = True
        opts.import_as_skeletal = False
        if src_skel is not None:
            opts.skeleton = src_skel
        task.options = opts
        tasks.append((task, dest_pkg))

    if tasks:
        try:
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t[0] for t in tasks])
            for _task, dest_pkg in tasks:
                if _ue_asset_exists(dest_pkg):
                    summary["imported"].append(dest_pkg)
                else:
                    summary["errors"].append(f"FBX import produced no asset at {dest_pkg}")
        except Exception as exc:
            summary["errors"].append(f"FBX batch import exception: {exc}")

    return summary


def _resolve_retargeter_ue(manifest: PackManifest, target_body_mesh: Any) -> tuple[Any, Any, str, str]:
    """Resolves or lazily builds the calibrated 18-chain IK Rig + IK Retargeter for `source_skeleton`."""
    profile = SKELETON_PROFILES[manifest.source_skeleton]
    src_mesh, src_mesh_path = _resolve_first_mesh_ue(profile["mesh_candidates"])
    rtg_path = manifest.retargeter_override or profile["retargeter_path"]

    rtg_obj = _ue_load_asset(rtg_path)
    if rtg_obj is None and profile.get("fallback_retargeter_path"):
        fb_path = profile["fallback_retargeter_path"]
        rtg_obj = _ue_load_asset(fb_path)
        if rtg_obj is not None:
            rtg_path = fb_path

    if rtg_obj is None and src_mesh is not None and manifest.source_skeleton == "UE5_Manny":
        try:
            import build_metahuman_retarget_and_rig as bmr  # noqa: WPS433

            src_rig = bmr.build_ik_rig_ue(profile["ik_rig_name"], src_mesh)
            tgt_rig = bmr.build_ik_rig_ue(TARGET_IK_RIG_NAME, target_body_mesh)
            if src_rig is not None and tgt_rig is not None:
                rtg_obj = bmr.build_ik_retargeter_ue(
                    src_rig,
                    tgt_rig,
                    retargeter_name=profile["retargeter_name"],
                    source_mesh=src_mesh,
                    target_mesh=target_body_mesh,
                )
        except Exception as exc:
            _warn(f"Lazy IK Retargeter build fallback failed: {exc}")

    return src_mesh, rtg_obj, src_mesh_path, rtg_path if rtg_obj is not None else ""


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


def _build_montages_ue(montage_plan: Sequence[Mapping[str, Any]], *, overwrite: bool) -> dict[str, Any]:
    """Creates/updates canonical AnimMontage wrappers assigned to ABP_SpaceMetaHuman_Body slots."""
    summary: dict[str, Any] = {"created": [], "skipped_existing": [], "missing_sequence": [], "errors": []}
    if not HAS_UNREAL or not montage_plan:
        return summary

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    for entry in montage_plan:
        montage_pkg = entry["montage_ue_path"]
        seq_pkg = entry["source_retargeted_sequence"]
        slot_name = entry["slot_name"]
        if _ue_asset_exists(montage_pkg) and not overwrite:
            summary["skipped_existing"].append(montage_pkg)
            continue
        seq_obj = _ue_load_asset(seq_pkg)
        if seq_obj is None:
            summary["missing_sequence"].append(seq_pkg)
            continue
        try:
            montage_dir, montage_name = montage_pkg.rsplit("/", 1)
            _ue_ensure_directory(montage_dir)
            if _ue_asset_exists(montage_pkg) and overwrite:
                unreal.EditorAssetLibrary.delete_asset(montage_pkg)
            factory = unreal.AnimMontageFactory()
            factory.set_editor_property("source_animation", seq_obj)
            montage_obj = asset_tools.create_asset(montage_name, montage_dir, unreal.AnimMontage, factory)
            if montage_obj is not None:
                tracks = montage_obj.get_editor_property("slot_anim_tracks")
                if tracks and len(tracks) > 0:
                    tracks[0].set_editor_property("slot_name", unreal.Name(slot_name))
                unreal.EditorAssetLibrary.save_loaded_asset(montage_obj, only_if_is_dirty=False)
                summary["created"].append(montage_pkg)
        except Exception as exc:
            summary["errors"].append(f"{montage_pkg}: {exc}")
    return summary


def _register_pose_search_databases_ue(psd_manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Registers retargeted AnimSequences into canonical `PSD_*` via `USpaceAnimEditorTools`."""
    summary: dict[str, Any] = {"databases_updated": 0, "clips_added": 0, "per_database": {}, "errors": []}
    if not HAS_UNREAL:
        return summary

    editor_tools = getattr(unreal, "SpaceAnimEditorTools", None)
    if editor_tools is None:
        summary["errors"].append("unreal.SpaceAnimEditorTools C++ bridge not available in this editor build")
        return summary

    for psd_name, db_spec in psd_manifest.get("databases", {}).items():
        db_obj = _ue_load_asset(db_spec["database_ue_path"])
        schema_obj = _ue_load_asset(db_spec["schema_ue_path"])
        if db_obj is None:
            summary["errors"].append(f"Missing PoseSearchDatabase: {db_spec['database_ue_path']}")
            continue
        seqs = [obj for p in db_spec["sequences"] if (obj := _ue_load_asset(p)) is not None]
        if not seqs:
            summary["per_database"][psd_name] = {"added": 0, "indexed_poses": 0}
            continue
        try:
            added = int(editor_tools.populate_pose_search_database(db_obj, seqs, False))
            indexed = (
                int(editor_tools.ensure_database_schema_and_index(db_obj, schema_obj))
                if schema_obj is not None
                else 0
            )
            unreal.EditorAssetLibrary.save_loaded_asset(db_obj, only_if_is_dirty=False)
            summary["databases_updated"] += 1
            summary["clips_added"] += added
            summary["per_database"][psd_name] = {"added": added, "indexed_poses": indexed}
        except Exception as exc:
            summary["errors"].append(f"{psd_name}: {exc}")
    return summary


def run_batch_retarget_pack(
    manifest: PackManifest,
    *,
    dry_run: bool = False,
    overwrite: bool = False,
    batch_size: int = DEFAULT_BATCH_SIZE,
    check_source_files_exist: bool = False,
    ergonomic_standards_path: Path = ERGONOMIC_STANDARDS_PATH,
    repo_root: Path = REPO_ROOT,
    content_dir: Path = CONTENT_DIR,
    animgym_out: Path | None = None,
    psd_out: Path | None = None,
    report_out: Path | None = None,
) -> dict[str, Any]:
    """Executes (or offline-plans in `--dry-run` mode) the full universal pack retarget pipeline."""
    validation = validate_pack_manifest(
        manifest,
        ergonomic_standards_path=ergonomic_standards_path,
        check_source_files_exist=check_source_files_exist,
        repo_root=repo_root,
        content_dir=content_dir,
    )

    report: dict[str, Any] = {
        "schema": REPORT_SCHEMA,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "ue5_editor_python" if (HAS_UNREAL and not dry_run) else "dry_run",
        "pack_id": manifest.pack_id,
        "source_skeleton": manifest.source_skeleton,
        "category": manifest.category,
        "overwrite": bool(overwrite),
        "validation": validation,
        "plan": None,
        "execution": {
            "fbx_imports": {},
            "retargeted_count": 0,
            "retargeted_assets": [],
            "montages": {},
            "psd_registration": {},
        },
        "errors": list(validation["errors"]),
    }

    if not validation["valid"]:
        return report

    existing_checker = _ue_asset_exists if (HAS_UNREAL and not dry_run) else None
    plan = plan_pack_ingestion(
        manifest,
        overwrite=overwrite,
        batch_size=batch_size,
        ergonomic_standards_path=ergonomic_standards_path,
        repo_root=repo_root,
        content_dir=content_dir,
        existing_target_checker=existing_checker,
    )
    report["plan"] = plan

    if animgym_out is not None:
        animgym_out.parent.mkdir(parents=True, exist_ok=True)
        animgym_out.write_text(json.dumps(plan["animgym_preview_manifest"], indent=2), encoding="utf-8")
        report["animgym_preview_manifest_path"] = str(animgym_out)

    if psd_out is not None:
        psd_out.parent.mkdir(parents=True, exist_ok=True)
        psd_out.write_text(json.dumps(plan["psd_registration_manifest"], indent=2), encoding="utf-8")
        report["psd_registration_manifest_path"] = str(psd_out)

    if dry_run or not HAS_UNREAL:
        _log(
            f"[Dry-Run] pack={manifest.pack_id} ({manifest.source_skeleton} -> {plan['retargeter_path']}), "
            f"queued={plan['queued_count']}, skipped={plan['skipped_existing_count']}, "
            f"montages={len(plan['montage_plan'])}, "
            f"psd_clips={plan['psd_registration_manifest']['total_registered_clips']}, "
            f"animgym_18fps_clips={plan['animgym_preview_manifest']['clip_count']}"
        )
        if report_out is not None:
            report_out.parent.mkdir(parents=True, exist_ok=True)
            report_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    # Live UE 5.8.4 execution path.
    report["execution"]["fbx_imports"] = _import_fbx_clips_ue(plan["fbx_imports"], manifest.source_skeleton)
    tgt_mesh, tgt_mesh_path = _resolve_first_mesh_ue(TARGET_METAHUMAN_MESH_CANDIDATES)
    if tgt_mesh is None:
        report["errors"].append(f"Unable to resolve target MetaHuman mesh from {TARGET_METAHUMAN_MESH_CANDIDATES}")
        return report

    src_mesh, rtg_obj, src_mesh_path, rtg_path = _resolve_retargeter_ue(manifest, tgt_mesh)
    if src_mesh is None or rtg_obj is None:
        report["errors"].append(
            f"Unable to resolve source mesh ({src_mesh_path}) or retargeter ({rtg_path}) for {manifest.source_skeleton}"
        )
        return report

    batch_cls = getattr(unreal, "IKRetargetBatchOperation", None)
    if batch_cls is None or not hasattr(batch_cls, "duplicate_and_retarget"):
        report["errors"].append("unreal.IKRetargetBatchOperation.duplicate_and_retarget unavailable")
        return report

    asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
    for batch in plan["retarget_batches"]:
        target_dir = batch["target_dir"]
        _ue_ensure_directory(target_dir)
        resolved: list[tuple[dict[str, Any], Any]] = []
        for item in batch["items"]:
            src_pkg = item["staged_ue_source"]
            src_stem = src_pkg.rsplit("/", 1)[-1]
            adata = asset_registry.get_asset_by_object_path(f"{src_pkg}.{src_stem}")
            if adata is None or not adata.is_valid():
                loaded = _ue_load_asset(src_pkg)
                if loaded is None:
                    report["errors"].append(f"Source asset failed to load: {src_pkg}")
                    continue
                adata = unreal.AssetRegistryHelpers.create_asset_data(loaded)
            resolved.append((item, adata))

        if not resolved:
            continue

        try:
            _call_duplicate_and_retarget_ue(
                batch_cls,
                [r[1] for r in resolved],
                src_mesh,
                tgt_mesh,
                rtg_obj,
                target_dir,
                overwrite=overwrite,
            )
        except Exception as exc:
            report["errors"].append(f"Batch retarget exception on {target_dir}: {exc}")
            continue

        for item, _adata in resolved:
            dst_pkg = item["target_ue_path"]
            dst_obj = _ue_load_asset(dst_pkg)
            if dst_obj is None:
                # Rename if IKRetargetBatchOperation output used MH_<source_stem> instead of custom target_name.
                default_out = f"{target_dir}/{ensure_mh_prefix(item['staged_ue_source'].rsplit('/', 1)[-1])}"
                if default_out != dst_pkg and _ue_asset_exists(default_out):
                    unreal.EditorAssetLibrary.rename_asset(default_out, dst_pkg)
                    dst_obj = _ue_load_asset(dst_pkg)
            if dst_obj is not None:
                try:
                    dst_obj.set_editor_property("enable_root_motion", bool(item["root_motion"]))
                    unreal.EditorAssetLibrary.save_loaded_asset(dst_obj, only_if_is_dirty=False)
                except Exception as exc:
                    _warn(f"Post-retarget save notice on {dst_pkg}: {exc}")
                report["execution"]["retargeted_count"] += 1
                report["execution"]["retargeted_assets"].append(dst_pkg)
            else:
                report["errors"].append(f"Expected retargeted output not found at {dst_pkg}")

    report["execution"]["montages"] = _build_montages_ue(plan["montage_plan"], overwrite=overwrite)
    report["execution"]["psd_registration"] = _register_pose_search_databases_ue(plan["psd_registration_manifest"])

    if report_out is not None:
        report_out.parent.mkdir(parents=True, exist_ok=True)
        report_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        _log(f"Wrote report to {report_out}")

    return report


# =============================================================================
# 8. Ready-to-Run Starter Pack Manifests (GASP, Kubold Rifle Cover, Mixamo Living)
# =============================================================================

STARTER_PACK_TEMPLATES: dict[str, dict[str, Any]] = {
    "gasp": {
        "schema": MANIFEST_SCHEMA,
        "pack_id": "gasp_traversal_and_locomotion",
        "pack_title": "Epic Game Animation Sample (GASP) — Traversal, Climb, Slide & Roll Expansion",
        "source_skeleton": "UE5_Manny",
        "category": "traversal",
        "retargeter_override": "/Game/Animation/Retargeting/RTG_GASP_To_MetaHuman",
        "default_target_root": "/Game/Animation/MetaHuman/Retargeted/Locomotion/Traversal",
        "clips": [
            {
                "source_path": "/Game/Animation/GASP/RawClips/Locomotion/Jog/M_Neutral_Traversal_Vault_1_0_run_F_Lfoot",
                "target_name": "MH_GASP_Vault_1m_Run_L",
                "stance": "unarmed_jog",
                "ergonomic_profile": "none",
                "register_psd": True,
                "create_montage": "DefaultSlot",
                "root_motion": True,
                "notes": "Low-obstacle 1.0 m running vault (left foot takeoff).",
            },
            {
                "source_path": "/Game/Animation/GASP/RawClips/Locomotion/Jog/M_Neutral_Traversal_Mantle_1_0_stand_F_Lfoot",
                "target_name": "MH_GASP_Mantle_1m_Stand_L",
                "stance": "unarmed_walk",
                "ergonomic_profile": "none",
                "register_psd": True,
                "create_montage": "DefaultSlot",
                "root_motion": True,
                "notes": "1.0 m ledge mantle from standing.",
            },
            {
                "source_path": "/Game/Animation/GASP/RawClips/Locomotion/Jog/M_Neutral_Traversal_Hurdle_1_0_run_F_Rfoot",
                "target_name": "MH_GASP_Hurdle_1m_Run_R",
                "stance": "unarmed_jog",
                "ergonomic_profile": "none",
                "register_psd": True,
                "create_montage": "DefaultSlot",
                "root_motion": True,
                "notes": "1.0 m running hurdle clear.",
            },
            {
                "source_path": "/Game/Animation/GASP/RawClips/Locomotion/Jog/M_Neutral_Traversal_Vault_1_0_stand_F_Lfoot",
                "target_name": "MH_GASP_Vault_1m_Stand_L",
                "stance": "unarmed_walk",
                "ergonomic_profile": "none",
                "register_psd": True,
                "create_montage": "DefaultSlot",
                "root_motion": True,
                "notes": "1.0 m standing vault over low barrier or crate.",
            },
            {
                "source_path": "/Game/Animation/GASP/RawClips/Locomotion/Jog/M_Neutral_Traversal_Mantle_1_0_run_F_Rfoot",
                "target_name": "MH_GASP_Mantle_1m_Run_R",
                "stance": "unarmed_jog",
                "ergonomic_profile": "none",
                "register_psd": True,
                "create_montage": "DefaultSlot",
                "root_motion": True,
                "notes": "1.0 m running ledge mantle (right foot takeoff).",
            },
            {
                "source_path": "/Game/Animation/GASP/RawClips/Locomotion/Jog/M_Relaxed_Traversal_Vault_1_0_run_F_Lfoot",
                "target_name": "MH_GASP_Vault_1m_Relaxed_Run_L",
                "stance": "unarmed_jog",
                "ergonomic_profile": "none",
                "register_psd": False,
                "create_montage": "DefaultSlot",
                "root_motion": True,
                "notes": "Relaxed civilian/crew 1.0 m vault over obstacle.",
            },
        ],
    },
    "kubold_rifle_cover": {
        "schema": MANIFEST_SCHEMA,
        "pack_id": "kubold_rifle_cover_pro",
        "pack_title": "Kubold Rifle Cover Animset Pro — Division-Style High/Low Tactical Cover",
        "source_skeleton": "UE4_Mannequin",
        "category": "cover",
        "default_target_root": "/Game/Animation/MetaHuman/Retargeted/Combat/Cover/Kubold",
        "clips": [
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverHigh_Enter_L",
                "target_name": "MH_Kubold_CoverHigh_Enter_L",
                "stance": "cover_high",
                "ergonomic_profile": "weapons_rifle_and_pistol",
                "register_psd": True,
                "create_montage": "FullBody.CoverTransition",
                "root_motion": True,
                "notes": "Snap into standing high cover facing left.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverHigh_Idle_R",
                "target_name": "MH_Kubold_CoverHigh_Idle_R",
                "stance": "cover_high",
                "ergonomic_profile": "weapons_rifle_and_pistol",
                "register_psd": True,
                "create_montage": False,
                "root_motion": False,
                "notes": "Back-to-wall high cover idle (right edge).",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverHigh_Walk_L",
                "target_name": "MH_Kubold_CoverHigh_Move_L",
                "stance": "cover_high",
                "ergonomic_profile": "weapons_rifle_and_pistol",
                "register_psd": True,
                "create_montage": False,
                "root_motion": True,
                "notes": "Lateral wall-hug sidestep left in high cover.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverHigh_PeekRight_ADS",
                "target_name": "MH_Kubold_CoverHigh_PeekRight_ADS",
                "stance": "cover_high",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": "PSD_Combat_CoverHigh",
                "create_montage": "FullBody.CoverPeek",
                "root_motion": False,
                "notes": "Lean out right edge of high wall into sighted ADS.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverHigh_BlindFire_R",
                "target_name": "MH_Kubold_CoverHigh_BlindFire_R",
                "stance": "cover_high",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": False,
                "create_montage": "FullBody.CoverPeek",
                "root_motion": False,
                "notes": "High-cover blind fire around right corner.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverLow_Enter_Slide",
                "target_name": "MH_Kubold_CoverLow_Enter_Slide",
                "stance": "cover_low",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": True,
                "create_montage": "FullBody.CoverTransition",
                "root_motion": True,
                "notes": "Division-style slide into waist-high low cover.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverLow_Idle_R",
                "target_name": "MH_Kubold_CoverLow_Idle_R",
                "stance": "cover_low",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": True,
                "create_montage": False,
                "root_motion": False,
                "notes": "Crouched waist-high cover idle (capsule 62 cm).",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverLow_Move_R",
                "target_name": "MH_Kubold_CoverLow_Move_R",
                "stance": "cover_low",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": True,
                "create_montage": False,
                "root_motion": True,
                "notes": "Crouched lateral shuffle along low barrier.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverLow_PopUp_ADS",
                "target_name": "MH_Kubold_CoverLow_PopUp_ADS",
                "stance": "cover_low",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": "PSD_Combat_CoverLow",
                "create_montage": "FullBody.CoverPeek",
                "root_motion": False,
                "notes": "Pop-up (+0.32 m Z) over low barrier to ADS fire.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverLow_BlindFire_Over",
                "target_name": "MH_Kubold_CoverLow_BlindFire_Over",
                "stance": "cover_low",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": False,
                "create_montage": "FullBody.CoverPeek",
                "root_motion": False,
                "notes": "Overhead blind-fire above low barrier without exposing head.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverToCover_Sprint",
                "target_name": "MH_Kubold_CoverToCover_Sprint",
                "stance": "rifle_low_ready",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": "PSD_Armed_Rifle_LowReady",
                "create_montage": False,
                "root_motion": True,
                "notes": "Hunched tactical sprint between cover nodes.",
            },
            {
                "source_path": "/Game/Animation/Imports/Kubold_RifleCover/Rifle_CoverLow_Reload_Tactical",
                "target_name": "MH_Kubold_CoverLow_Reload_Tactical",
                "stance": "cover_low",
                "ergonomic_profile": "weapon_rifle",
                "register_psd": False,
                "create_montage": "UpperBody.WeaponReload",
                "root_motion": False,
                "notes": "In-cover crouched tactical reload keeping head below barrier.",
            },
        ],
    },
    "mixamo_living_world": {
        "schema": MANIFEST_SCHEMA,
        "pack_id": "mixamo_living_world_and_ship_ops",
        "pack_title": "Mixamo Commercial-Safe Living City NPCs, Smart Objects & Ship Crew Ops",
        "source_skeleton": "Mixamo",
        "category": "living",
        "default_target_root": "/Game/Animation/MetaHuman/Retargeted/Social/Mixamo",
        "clips": [
            {
                "source_path": "Content/Animation/Imports/Mixamo/Sitting_Drinking.fbx",
                "target_name": "MH_Mixamo_Sit_Dining_Drink",
                "stance": "seated_social",
                "ergonomic_profile": "seated_dining_office_booth",
                "register_psd": True,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "Calibrated to 0.48 m seat pan / 0.76 m dining table.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Sitting_Eating.fbx",
                "target_name": "MH_Mixamo_Sit_Dining_Eat",
                "stance": "seated_social",
                "ergonomic_profile": "sit_diner_booth",
                "register_psd": True,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "Seated dining bite & utensil motion on 0.76 m table.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Bar_Lean_Idle.fbx",
                "target_name": "MH_Mixamo_BarStool_Lean_Idle",
                "stance": "seated_bar",
                "ergonomic_profile": "seated_bar_stool",
                "register_psd": True,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "0.76 m high bar stool + 1.08 m counter lean.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Typing_Seated.fbx",
                "target_name": "MH_Mixamo_Desk_Typing_Loop",
                "stance": "seated_social",
                "ergonomic_profile": "sit_office_chair",
                "register_psd": True,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "Office desk typing loop (0.48 m chair / 0.76 m desk).",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Standing_Workbench_Repair.fbx",
                "target_name": "MH_Mixamo_Workbench_WrenchRepair",
                "stance": "standing_interact",
                "ergonomic_profile": "stand_workbench_repair",
                "register_psd": False,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "Mechanic wrench/weld repair on 0.94 m workbench.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Button_Pushing.fbx",
                "target_name": "MH_Mixamo_Keypad_ButtonPress_R",
                "stance": "standing_interact",
                "ergonomic_profile": "stand_button_press",
                "register_psd": False,
                "create_montage": "FullBody.SmartObjectEntry",
                "root_motion": False,
                "notes": "Wall intercom / airlock keypad press at 1.12 m Z.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Carrying_Crate_Walk.fbx",
                "target_name": "MH_Mixamo_Crate_Carry_Walk",
                "stance": "carry_crate",
                "ergonomic_profile": "stand_crate_pickup_drop",
                "register_psd": True,
                "create_montage": False,
                "root_motion": True,
                "notes": "Two-handed dockworker cargo crate carry walk.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Standing_Arguing.fbx",
                "target_name": "MH_Mixamo_Convo_Argue_Loop",
                "stance": "unarmed",
                "ergonomic_profile": "none",
                "register_psd": False,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "2-NPC heated conversation / gesturing.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Floor_Sit_CrossLegged.fbx",
                "target_name": "MH_Mixamo_Kharis_FloorCushion_Idle",
                "stance": "seated_floor_cushion",
                "ergonomic_profile": "seated_floor_cushion",
                "register_psd": True,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "Kharis desert tea lounge 0.18 m cushion + 0.48 m low table.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Lying_Sleeping_Idle.fbx",
                "target_name": "MH_Mixamo_Bunk_Sleep_Supine",
                "stance": "supine_bunk",
                "ergonomic_profile": "bed_and_crew_bunk",
                "register_psd": False,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "Crew bunk / medbay 0.52 m mattress supine sleep.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Driving_Pilot_Controls.fbx",
                "target_name": "MH_Mixamo_Cockpit_PilotHOTAS_Idle",
                "stance": "seated_pilot",
                "ergonomic_profile": "ship_pilot_hotas",
                "register_psd": True,
                "create_montage": "FullBody.SmartObjectLoop",
                "root_motion": False,
                "notes": "16 deg backrest rake / +0.30 m HOTAS dual-hand pilot pose.",
            },
            {
                "source_path": "Content/Animation/Imports/Mixamo/Terrified_Cower_Flee.fbx",
                "target_name": "MH_Mixamo_Civilian_Cower_Gunfire",
                "stance": "unarmed_crouch",
                "ergonomic_profile": "none",
                "register_psd": False,
                "create_montage": "FullBody.HitReact",
                "root_motion": False,
                "notes": "Civilian panic / duck-and-cower reaction on nearby gunfire.",
            },
        ],
    },
}


def get_starter_pack_manifest(template_key: str) -> PackManifest:
    if template_key not in STARTER_PACK_TEMPLATES:
        raise KeyError(f"Unknown starter pack {template_key!r}; valid: {sorted(STARTER_PACK_TEMPLATES)}")
    return parse_pack_manifest_dict(copy.deepcopy(STARTER_PACK_TEMPLATES[template_key]))


# =============================================================================
# 9. CLI Entrypoint
# =============================================================================


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Universal UE 5.8.4 MetaHuman batch animation retarget & PoseSearch registration pipeline."
    )
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument(
        "--manifest",
        type=Path,
        help="Path to a JSON pack manifest (`spacegame_anim_pack_manifest_v1`).",
    )
    src_group.add_argument(
        "--starter-pack",
        choices=sorted(STARTER_PACK_TEMPLATES.keys()),
        help="Run using one of the built-in starter pack templates (gasp, kubold_rifle_cover, mixamo_living_world).",
    )
    src_group.add_argument(
        "--emit-template",
        choices=sorted(STARTER_PACK_TEMPLATES.keys()),
        help="Write a ready-to-edit starter pack JSON manifest to `--out` and exit.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output path for `--emit-template`.",
    )
    parser.add_argument(
        "--offline-validate",
        action="store_true",
        help="Validate manifest schema, ergonomic profiles, finger preservation, and PSD routing without UE.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Plan batches, montages, PSD registration, and AnimGym 18 FPS preview list without mutating UE assets.",
    )
    parser.add_argument(
        "--require-sources-on-disk",
        action="store_true",
        help="Fail validation if any clip's source_path does not yet exist on disk.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Force re-retargeting of already existing MH_* outputs.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=int(os.environ.get("SPACEGAME_RETARGET_BATCH_SIZE", str(DEFAULT_BATCH_SIZE))),
        help=f"Clips per IKRetargetBatchOperation chunk (default: {DEFAULT_BATCH_SIZE}).",
    )
    parser.add_argument(
        "--animgym-out",
        type=Path,
        default=None,
        help="Optional output path for the AnimGym 18 FPS preview manifest JSON.",
    )
    parser.add_argument(
        "--psd-out",
        type=Path,
        default=None,
        help="Optional output path for the PoseSearchDatabase registration manifest JSON.",
    )
    parser.add_argument(
        "--report-out",
        type=Path,
        default=None,
        help="Optional output path for the full batch retarget report JSON.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)

    if args.emit_template:
        tpl = STARTER_PACK_TEMPLATES[args.emit_template]
        rendered = json.dumps(tpl, indent=2) + "\n"
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(rendered, encoding="utf-8")
            print(f"[batch_retarget_pack] Wrote starter template '{args.emit_template}' to {args.out}")
        else:
            print(rendered)
        return 0

    manifest = load_pack_manifest(args.manifest) if args.manifest else get_starter_pack_manifest(args.starter_pack)

    if args.offline_validate:
        validation = validate_pack_manifest(
            manifest,
            check_source_files_exist=args.require_sources_on_disk,
        )
        if not validation["valid"]:
            for err in validation["errors"]:
                print(f"[Validation FAIL] {err}", file=sys.stderr)
            return 1
        print(
            f"[Validation PASS] pack={validation['pack_id']} skeleton={validation['source_skeleton']} "
            f"category={validation['category']} clips={validation['total_clips']} "
            f"montages={validation['montage_count']} root_motion={validation['root_motion_count']} "
            f"psds={len(validation['psd_routed_counts'])} fingers_preserved=True"
        )
        for w in validation["warnings"]:
            print(f"  [Note] {w}")
        return 0

    animgym_out = args.animgym_out
    psd_out = args.psd_out
    report_out = args.report_out
    if HAS_UNREAL and not args.dry_run:
        animgym_out = animgym_out or (DEFAULT_ANIMGYM_DIR / f"animgym_preview_{manifest.pack_id}.json")
        psd_out = psd_out or (DEFAULT_REPORTS_DIR / f"psd_registration_{manifest.pack_id}.json")
        report_out = report_out or (DEFAULT_REPORTS_DIR / f"batch_retarget_{manifest.pack_id}_report.json")

    report = run_batch_retarget_pack(
        manifest,
        dry_run=args.dry_run,
        overwrite=args.overwrite,
        batch_size=args.batch_size,
        check_source_files_exist=args.require_sources_on_disk,
        animgym_out=animgym_out,
        psd_out=psd_out,
        report_out=report_out,
    )

    if HAS_UNREAL:
        unreal.log("[script] done")
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
