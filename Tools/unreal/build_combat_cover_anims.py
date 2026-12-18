#!/usr/bin/env python3
"""
SpaceGame — Phase B Vertical Slice 2 Combat, Cover, Carry, CQC, Bunk & Turret Animation Builder
===============================================================================================
Builds and validates the VS2 combat, tactical cover, two-hand crate carry, CQC melee, bunk sleep,
and turret gunner Unreal Engine 5.8.4 animation assets from the canonical JSON contracts:

  - Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json
  - Content/Animation/SmartObjects/metahuman_anim_manifest.json

Dual-mode execution (matches `build_metahuman_retarget_and_rig.py` and
`build_smart_object_contextual_anims.py`):
  1. Offline validation / dry-run (macOS / CI, zero `unreal` dependency):
       python3 Tools/unreal/build_combat_cover_anims.py --offline-validate
       python3 Tools/unreal/build_combat_cover_anims.py --dry-run --out Saved/Reports/combat_cover_anims_report.json
  2. Live Unreal Engine 5.8.4 Linux headless Editor Python (`Tools/cloud_ue.py script`):
       Executes idempotent asset creation/updating for:
         - 2 UPoseSearchSchemas (`/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_{Combat,Carry}`)
         - 6 UPoseSearchDatabases (`/Game/Animation/GASP/Databases/PSD_*`) + ChooserTable metadata
         - 1 UAimOffsetBlendSpace (`/Game/Animation/MetaHuman/Combat/MH_Rifle_ADS_AimOffset`)
         - 1 Recoil additive montage (`AM_Rifle_FireRecoil_Additive`, slot `UpperBody.AdditiveRecoil`)
         - 10 Tactical cover montages (`AM_CoverLow_*`, `AM_CoverHigh_*`)
         - 6 Unarmed CQC melee montages (`AM_CQC_*`)
         - 10 VS2 Smart-Object montages (bunk sleep, turret gunner, crate pickup/drop)
         - 5 UContextualAnimSceneAssets (`CA_CQC_GrappleBreak_Paired`, `CA_Lie_Bunk_Sleep`,
           `CA_Sit_TurretGunner`, `CA_Crate_Pickup`, `CA_Crate_Drop`) + manifest alias
           `CA_Bunk_LieDown_Sleep`
       Writes `Saved/Reports/combat_cover_anims_report.json` and emits `[script] done`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

try:
    import unreal  # type: ignore

    HAS_UNREAL = True
except ImportError:
    unreal = None  # type: ignore
    HAS_UNREAL = False


REPO_ROOT = Path(__file__).resolve().parents[2]
COMBAT_SPEC_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
CAST_JSON_PATH = REPO_ROOT / "Content" / "MetaHumans" / "cast.json"
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "combat_cover_anims_report.json"

# Canonical UE 5.8.4 folders (matching setup_metahuman_animation_pipeline.py & verify_gasp_clip_coverage.py)
POSE_SEARCH_SCHEMA_FOLDER = "/Game/Animation/GASP/MotionMatching"
POSE_SEARCH_DB_FOLDER = "/Game/Animation/GASP/Databases"
CHOOSER_FOLDER = "/Game/Animation/GASP/Choosers"
CHOOSER_TABLE_PATH = "/Game/Animation/GASP/Choosers/CHT_SpaceMetaHuman_PoseSearch"
COMBAT_ASSET_FOLDER = "/Game/Animation/MetaHuman/Combat"
SMART_OBJECT_MONTAGE_FOLDER = "/Game/Animation/Montages/SmartObjects"
CONTEXTUAL_ANIM_FOLDER = "/Game/Animation/Contextual"

# Raw Fab & retargeted clip discovery roots (gracefully tolerated when absent)
RETARGETED_CLIP_ROOT = "/Game/Animation/MetaHuman/Retargeted"
RAW_COMBAT_CLIP_ROOT = "/Game/Animation/GASP/RawClips/Combat"
RAW_CARRY_CLIP_ROOT = "/Game/Animation/GASP/RawClips/Carry"
COMBAT_CLIP_SCAN_ROOTS: tuple[str, ...] = (
    RETARGETED_CLIP_ROOT,
    RAW_COMBAT_CLIP_ROOT,
    RAW_CARRY_CLIP_ROOT,
    COMBAT_ASSET_FOLDER,
    "/Game/Animation/MetaHuman/Locomotion",
)

# Expected target schemas, databases, AimOffset, montages, and ContextualAnim scenes
REQUIRED_SCHEMAS: tuple[str, ...] = (
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
)

REQUIRED_POSE_SEARCH_DATABASES: dict[str, dict[str, Any]] = {
    "PSD_Armed_Rifle_LowReady": {
        "asset_path": "/Game/Animation/GASP/Databases/PSD_Armed_Rifle_LowReady",
        "schema_path": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
        "stance_id": "ArmedPatrolRifleLow",
        "database_tag": "PSDB_RifleLowReady",
        "vertical_slice": "VS2",
        "clip_match_tokens": ("rifle", "lowready", "low_ready", "patrol"),
    },
    "PSD_Armed_Rifle_ADS": {
        "asset_path": "/Game/Animation/GASP/Databases/PSD_Armed_Rifle_ADS",
        "schema_path": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
        "stance_id": "ArmedAimRifle",
        "database_tag": "PSDB_RifleADS",
        "vertical_slice": "VS2",
        "clip_match_tokens": ("rifle", "ads", "aim", "strafe"),
    },
    "PSD_Combat_CoverLow": {
        "asset_path": "/Game/Animation/GASP/Databases/PSD_Combat_CoverLow",
        "schema_path": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
        "stance_id": "CombatCoverLow",
        "database_tag": "PSDB_CombatCover",
        "vertical_slice": "VS2",
        "clip_match_tokens": ("coverlow", "cover_low", "crouch_cover", "crouch"),
    },
    "PSD_Combat_CoverHigh": {
        "asset_path": "/Game/Animation/GASP/Databases/PSD_Combat_CoverHigh",
        "schema_path": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
        "stance_id": "CombatCoverHigh",
        "database_tag": "PSDB_CombatCover",
        "vertical_slice": "VS2",
        "clip_match_tokens": ("coverhigh", "cover_high", "leanpeek", "cover"),
    },
    "PSD_Combat_UnarmedCQC": {
        "asset_path": "/Game/Animation/GASP/Databases/PSD_Combat_UnarmedCQC",
        "schema_path": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
        "stance_id": "HandToHandGuard",
        "database_tag": "PSDB_HandToHandGuard",
        "vertical_slice": "VS2",
        "clip_match_tokens": ("cqc", "unarmed", "guard", "melee", "punch", "dodge"),
    },
    "PSD_Carry_CargoCrate": {
        "asset_path": "/Game/Animation/GASP/Databases/PSD_Carry_CargoCrate",
        "schema_path": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
        "stance_id": "CarryCargoCrateTwoHand",
        "database_tag": "PSDB_CarryCargoCrate",
        "vertical_slice": "VS1",
        "clip_match_tokens": ("carry", "crate", "cargo", "box"),
    },
}

EXPECTED_COMBAT_MONOTONIC_ORDER: tuple[str, ...] = (
    "CombatCoverLow",
    "CombatCoverHigh",
    "ArmedAimRifle",
    "ArmedPatrolRifleLow",
    "HandToHandGuard",
)
EXPECTED_COMBAT_SPEEDS_CM_S: dict[str, float] = {
    "CombatCoverLow": 90.0,
    "CombatCoverHigh": 105.0,
    "ArmedAimRifle": 125.0,
    "ArmedPatrolRifleLow": 150.0,
    "HandToHandGuard": 165.0,
}

EXPECTED_CARRY_MONOTONIC_ORDER: tuple[str, ...] = (
    "CarryCargoCrateTwoHand",
    "HoldDrinkGlass",
    "RelaxedWalk",
    "BriskWalk",
    "Jog",
)
EXPECTED_CARRY_SPEEDS_CM_S: dict[str, float] = {
    "CarryCargoCrateTwoHand": 110.0,
    "HoldDrinkGlass": 120.0,
    "RelaxedWalk": 135.0,
    "BriskWalk": 185.0,
    "Jog": 360.0,
}

EXPECTED_AIM_OFFSET_PATH = "/Game/Animation/MetaHuman/Combat/MH_Rifle_ADS_AimOffset"
EXPECTED_RECOIL_MONTAGE_PATH = "/Game/Animation/MetaHuman/Combat/AM_Rifle_FireRecoil_Additive"
EXPECTED_RECOIL_SLOT = "UpperBody.AdditiveRecoil"

EXPECTED_LOW_COVER_MONTAGES: dict[str, str] = {
    "/Game/Animation/MetaHuman/Combat/AM_CoverLow_Enter": "FullBody.CoverTransition",
    "/Game/Animation/MetaHuman/Combat/AM_CoverLow_PopUpFire": "FullBody.CoverPeek",
    "/Game/Animation/MetaHuman/Combat/AM_CoverLow_LeanLeftFire": "FullBody.CoverPeek",
    "/Game/Animation/MetaHuman/Combat/AM_CoverLow_LeanRightFire": "FullBody.CoverPeek",
    "/Game/Animation/MetaHuman/Combat/AM_CoverLow_Exit": "FullBody.CoverTransition",
}

EXPECTED_HIGH_COVER_MONTAGES: dict[str, str] = {
    "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_Enter": "FullBody.CoverTransition",
    "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_PeekLeftFire": "FullBody.CoverPeek",
    "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_PeekRightFire": "FullBody.CoverPeek",
    "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_SwapShoulder": "UpperBody.CoverTransition",
    "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_Exit": "FullBody.CoverTransition",
}

EXPECTED_CQC_MONTAGES: dict[str, str] = {
    "/Game/Animation/MetaHuman/Combat/AM_CQC_Jab_L": "UpperBody.MeleeStrike",
    "/Game/Animation/MetaHuman/Combat/AM_CQC_Cross_R": "UpperBody.MeleeStrike",
    "/Game/Animation/MetaHuman/Combat/AM_CQC_Hook_R": "FullBody.MeleeHeavy",
    "/Game/Animation/MetaHuman/Combat/AM_CQC_BlockGuard": "UpperBody.MeleeDefense",
    "/Game/Animation/MetaHuman/Combat/AM_CQC_SlipDodge": "FullBody.MeleeEvade",
    "/Game/Animation/MetaHuman/Combat/AM_CQC_HitReact_Directional": "FullBody.HitReact",
}

EXPECTED_PRIMARY_CONTEXTUAL_ANIMS: tuple[str, ...] = (
    "/Game/Animation/Contextual/CA_CQC_GrappleBreak_Paired",
    "/Game/Animation/Contextual/CA_Lie_Bunk_Sleep",
    "/Game/Animation/Contextual/CA_Sit_TurretGunner",
    "/Game/Animation/Contextual/CA_Crate_Pickup",
    "/Game/Animation/Contextual/CA_Crate_Drop",
)

# Manifest-canonical alias for bunk sleep checked by verify_gasp_clip_coverage.py
BUNK_MANIFEST_ALIAS_CA_PATH = "/Game/Animation/Contextual/CA_Bunk_LieDown_Sleep"

EXPECTED_VS2_ASSET_COUNT = 43
EXPECTED_COVER_FAMILY_COUNT = 8
EXPECTED_COVER_PROP_COUNT = 25
EXPECTED_LOW_COVER_PROP_COUNT = 17
EXPECTED_HIGH_COVER_PROP_COUNT = 8

VS2_OVERLAY_IDS: frozenset[str] = frozenset(
    {
        "ArmedPatrolRifleLow",
        "ArmedAimRifle",
        "CombatCoverLow",
        "CombatCoverHigh",
        "HandToHandGuard",
    }
)
VS2_SLOT_KINDS: frozenset[str] = frozenset({"lie_bunk_sleep", "sit_turret_gunner"})

FALLBACK_BODY_SKELETONS: tuple[str, ...] = (
    "/Game/MetaHumans/Common/Female/Tall/NormalWeight/Body/metahuman_base_skel.metahuman_base_skel",
    "/Game/MetaHumans/Common/Male/Tall/NormalWeight/Body/metahuman_base_skel.metahuman_base_skel",
    "/Game/Characters/Mannequins/Meshes/SK_Mannequin.SK_Mannequin",
)


def _log(msg: str) -> None:
    if HAS_UNREAL and hasattr(unreal, "log"):
        unreal.log(msg)
    else:
        print(msg)


def _warn(msg: str) -> None:
    if HAS_UNREAL and hasattr(unreal, "log_warning"):
        unreal.log_warning(msg)
    else:
        print(f"WARNING: {msg}")


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _strip_object_suffix(asset_path: str) -> str:
    return str(asset_path).strip().split(".", 1)[0]


def load_combat_and_manifest_specs(
    combat_spec_path: Path = COMBAT_SPEC_PATH,
    manifest_path: Path = MANIFEST_PATH,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Loads both canonical JSON contracts as single sources of truth."""
    combat_spec = json.loads(combat_spec_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return combat_spec, manifest


def build_vs2_required_asset_catalog(
    combat_spec: dict[str, Any],
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Constructs the deterministic 43-entry VS2 asset catalog directly from
    `metahuman_anim_manifest.json` + `combat_cover_and_weapon_stances.json`, aligned 1:1
    with `Tools/unreal/verify_gasp_clip_coverage.py`.
    """
    entries: dict[str, dict[str, Any]] = {}

    def _add(
        asset_path: str,
        *,
        pillar: str,
        owner_id: str,
        role: str,
        asset_group: str,
        montage_slot: str | None = None,
    ) -> None:
        pkg = _strip_object_suffix(asset_path)
        if not pkg or pkg in entries:
            return
        entries[pkg] = {
            "asset_path": pkg,
            "asset_name": pkg.rsplit("/", 1)[-1],
            "pillar": pillar,
            "owner_id": owner_id,
            "role": role,
            "asset_group": asset_group,
            "montage_slot": montage_slot,
            "vertical_slice": "VS2",
        }

    # 1. VS2 combat locomotion overlays from manifest
    for ov in manifest.get("locomotion_and_combat_overlays", []):
        oid = str(ov.get("overlay_id", ""))
        if oid not in VS2_OVERLAY_IDS:
            continue
        db_path = ov.get("pose_search_database")
        if db_path:
            _add(
                str(db_path),
                pillar="locomotion_overlay",
                owner_id=oid,
                role="pose_search_database",
                asset_group="pose_search_database",
            )
        for clip_path in ov.get("expected_gasp_import_paths", []):
            pkg = _strip_object_suffix(str(clip_path))
            if pkg == EXPECTED_AIM_OFFSET_PATH:
                group = "aim_offset"
            elif pkg.startswith("/Game/Animation/GASP/RawClips/"):
                group = "raw_fab_clip"
            else:
                group = "overlay_clip_derived"
            _add(
                pkg,
                pillar="locomotion_overlay",
                owner_id=oid,
                role="overlay_clip",
                asset_group=group,
            )

    # 2. Combat stance-specific montages & paired CQC sync from combat_cover_and_weapon_stances.json
    armed_stances = combat_spec.get("armed_and_prop_stances", {})
    for sid, sdata in sorted(armed_stances.items()):
        if sid not in VS2_OVERLAY_IDS:
            continue
        recoil = sdata.get("recoil_additive_impulse") or {}
        if recoil.get("montage_asset"):
            _add(
                str(recoil["montage_asset"]),
                pillar="locomotion_overlay",
                owner_id=sid,
                role="recoil_additive",
                asset_group="combat_montage",
                montage_slot=str(recoil.get("montage_slot", "")),
            )
        for tname, tdata in sorted((sdata.get("transitions") or {}).items()):
            if isinstance(tdata, dict) and tdata.get("montage_asset"):
                _add(
                    str(tdata["montage_asset"]),
                    pillar="locomotion_overlay",
                    owner_id=sid,
                    role=f"cover_{tname}",
                    asset_group="combat_montage",
                    montage_slot=str(tdata.get("montage_slot", "")),
                )
        cqc_cfg = sdata.get("cqc_engagement_contract") or {}
        if cqc_cfg.get("contextual_sync_asset"):
            _add(
                str(cqc_cfg["contextual_sync_asset"]),
                pillar="locomotion_overlay",
                owner_id=sid,
                role="cqc_paired_sync",
                asset_group="contextual_anim_scene",
            )
        for mname, mdata in sorted((sdata.get("montage_slots") or {}).items()):
            if isinstance(mdata, dict) and mdata.get("asset"):
                _add(
                    str(mdata["asset"]),
                    pillar="locomotion_overlay",
                    owner_id=sid,
                    role=f"melee_{mname}",
                    asset_group="combat_montage",
                    montage_slot=str(mdata.get("slot", "")),
                )

    # 3. VS2 Smart-Object recipes (lie_bunk_sleep, sit_turret_gunner) from manifest
    recipes = manifest.get("slot_kind_recipes", {})
    for sk in sorted(VS2_SLOT_KINDS):
        rec = recipes.get(sk)
        if not isinstance(rec, dict):
            continue
        for ca_path in rec.get("contextual_anim_assets", []):
            _add(
                str(ca_path),
                pillar="smart_object_recipe",
                owner_id=sk,
                role="contextual_anim_scene",
                asset_group="contextual_anim_scene",
            )
        if rec.get("entry_montage_asset"):
            _add(
                str(rec["entry_montage_asset"]),
                pillar="smart_object_recipe",
                owner_id=sk,
                role="entry_montage",
                asset_group="smart_object_montage",
                montage_slot=str(rec.get("entry_montage_slot", "FullBody.SmartObjectEntry")),
            )
        if rec.get("exit_montage_asset"):
            _add(
                str(rec["exit_montage_asset"]),
                pillar="smart_object_recipe",
                owner_id=sk,
                role="exit_montage",
                asset_group="smart_object_montage",
                montage_slot=str(rec.get("exit_montage_slot", "FullBody.SmartObjectExit")),
            )
        for loop_path in rec.get("loop_pose_variants", []):
            _add(
                str(loop_path),
                pillar="smart_object_recipe",
                owner_id=sk,
                role="loop_variant",
                asset_group="smart_object_montage",
                montage_slot="FullBody.SmartObjectLoop",
            )

    return sorted(entries.values(), key=lambda x: (x["pillar"], x["owner_id"], x["asset_path"]))


def build_combat_cover_asset_plan(
    combat_spec_path: Path = COMBAT_SPEC_PATH,
    manifest_path: Path = MANIFEST_PATH,
) -> dict[str, Any]:
    """
    Compiles the complete, deterministic VS2 build plan from the JSON contracts:
      - 2 UPoseSearchSchemas (`PSS_SpaceMetaHuman_Combat`, `PSS_SpaceMetaHuman_Carry`)
      - 6 UPoseSearchDatabases (`PSD_*`) + ChooserTable routing rows
      - 1 AimOffsetBlendSpace (`MH_Rifle_ADS_AimOffset`)
      - 17 Combat montages (1 recoil additive + 10 cover + 6 CQC melee)
      - 10 Smart-Object VS2/carry montages (4 bunk + 4 turret + 2 crate pickup/drop)
      - 5 Primary UContextualAnimSceneAssets + 1 manifest alias (`CA_Bunk_LieDown_Sleep`)
      - 43-entry VS2 coverage catalog + 25 cover props across 8 families
    """
    combat_spec, manifest = load_combat_and_manifest_specs(combat_spec_path, manifest_path)
    skel_cfg = combat_spec.get("skeleton_and_blend_bones", {})
    armed_stances = combat_spec.get("armed_and_prop_stances", {})
    manifest_overlays = {
        str(item.get("overlay_id")): item
        for item in manifest.get("locomotion_and_combat_overlays", [])
        if isinstance(item, dict) and item.get("overlay_id")
    }
    slot_recipes = manifest.get("slot_kind_recipes", {})

    # 1. PoseSearch Schemas (2)
    schemas: list[dict[str, Any]] = [
        {
            "asset_name": "PSS_SpaceMetaHuman_Combat",
            "asset_path": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
            "role": "combat",
            "target_skeleton": str(skel_cfg.get("target_metahuman_body_skeleton", FALLBACK_BODY_SKELETONS[0])),
            "upper_body_blend_root_bone": str(skel_cfg.get("upper_body_blend_root_bone", "spine_02")),
            "upper_body_blend_bones": list(skel_cfg.get("upper_body_blend_bones", ["spine_02", "clavicle_l", "clavicle_r"])),
            "stances": [
                "ArmedPatrolRifleLow",
                "ArmedAimRifle",
                "CombatCoverLow",
                "CombatCoverHigh",
                "HandToHandGuard",
            ],
        },
        {
            "asset_name": "PSS_SpaceMetaHuman_Carry",
            "asset_path": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
            "role": "carry",
            "target_skeleton": str(skel_cfg.get("target_metahuman_body_skeleton", FALLBACK_BODY_SKELETONS[0])),
            "upper_body_blend_root_bone": str(skel_cfg.get("upper_body_blend_root_bone", "spine_02")),
            "upper_body_blend_bones": list(skel_cfg.get("upper_body_blend_bones", ["spine_02", "clavicle_l", "clavicle_r"])),
            "stances": ["CarryCargoCrateTwoHand"],
        },
    ]

    # 2. PoseSearch Databases (6)
    databases: list[dict[str, Any]] = []
    for db_name, meta in REQUIRED_POSE_SEARCH_DATABASES.items():
        sid = meta["stance_id"]
        stance = armed_stances.get(sid, {})
        mov = manifest_overlays.get(sid, {})
        expected_clips = [_strip_object_suffix(p) for p in mov.get("expected_gasp_import_paths", [])]
        raw_clips = [p for p in expected_clips if p.startswith("/Game/Animation/GASP/RawClips/")]
        databases.append(
            {
                "asset_name": db_name,
                "asset_path": _strip_object_suffix(str(stance.get("pose_search_database", meta["asset_path"]))),
                "schema_path": _strip_object_suffix(str(stance.get("pose_search_schema", meta["schema_path"]))),
                "chooser_table": _strip_object_suffix(str(stance.get("chooser_table", CHOOSER_TABLE_PATH))),
                "stance_id": sid,
                "cpp_enum": str(stance.get("cpp_enum", "")),
                "database_tag": str(stance.get("pose_search_database_tag", meta["database_tag"])),
                "max_speed_cm_per_sec": stance.get("max_speed_cm_per_sec"),
                "inertialization_sec": stance.get("inertialization_sec"),
                "hand_ik_mode": str(stance.get("hand_ik_mode", "None")),
                "chooser_channels": dict(mov.get("chooser_channels", {})),
                "gasp_clip_tags": list(mov.get("gasp_clip_tags", [])),
                "expected_clip_paths": expected_clips,
                "expected_raw_fab_clips": raw_clips,
                "clip_match_tokens": list(meta["clip_match_tokens"]),
                "vertical_slice": meta["vertical_slice"],
            }
        )

    # 3. Rifle ADS 8-Way AimOffset
    aim_raw = (armed_stances.get("ArmedAimRifle") or {}).get("aim_offset_8way") or {}
    aim_offset: dict[str, Any] = {
        "asset_name": "MH_Rifle_ADS_AimOffset",
        "asset_path": _strip_object_suffix(str(aim_raw.get("asset", EXPECTED_AIM_OFFSET_PATH))),
        "stance_id": "ArmedAimRifle",
        "strafe_directions": int(aim_raw.get("strafe_directions", 8)),
        "yaw_range_deg": [float(v) for v in aim_raw.get("yaw_range_deg", [-90.0, 90.0])],
        "pitch_range_deg": [float(v) for v in aim_raw.get("pitch_range_deg", [-65.0, 70.0])],
        "hip_to_shoulder_blend_sec": float(aim_raw.get("hip_to_shoulder_blend_sec", 0.14)),
        "target_skeleton": str(skel_cfg.get("target_metahuman_body_skeleton", FALLBACK_BODY_SKELETONS[0])),
    }

    # 4. Combat Montages (1 recoil additive + 10 cover + 6 CQC melee = 17)
    combat_montages: list[dict[str, Any]] = []

    recoil_raw = (armed_stances.get("ArmedAimRifle") or {}).get("recoil_additive_impulse") or {}
    combat_montages.append(
        {
            "asset_path": _strip_object_suffix(str(recoil_raw.get("montage_asset", EXPECTED_RECOIL_MONTAGE_PATH))),
            "asset_name": _strip_object_suffix(str(recoil_raw.get("montage_asset", EXPECTED_RECOIL_MONTAGE_PATH))).rsplit("/", 1)[-1],
            "category": "recoil_additive",
            "stance_id": "ArmedAimRifle",
            "action_key": "fire_recoil",
            "montage_slot": str(recoil_raw.get("montage_slot", EXPECTED_RECOIL_SLOT)),
            "is_additive": True,
            "blend_in_sec": 0.04,
            "blend_out_sec": float(recoil_raw.get("recovery_sec", 0.16)),
            "duration_sec": float(recoil_raw.get("recovery_sec", 0.16)),
            "uses_motion_warping": False,
            "params": {
                "kickback_cm": float(recoil_raw.get("kickback_cm", 2.4)),
                "pitch_kick_deg": float(recoil_raw.get("pitch_kick_deg", 3.2)),
                "roll_jitter_deg": float(recoil_raw.get("roll_jitter_deg", 0.8)),
                "recovery_sec": float(recoil_raw.get("recovery_sec", 0.16)),
            },
        }
    )

    for cover_stance, cat_name in (("CombatCoverLow", "cover_low"), ("CombatCoverHigh", "cover_high")):
        transitions = (armed_stances.get(cover_stance) or {}).get("transitions") or {}
        for tkey, tdata in transitions.items():
            if not isinstance(tdata, dict) or not tdata.get("montage_asset"):
                continue
            pkg = _strip_object_suffix(str(tdata["montage_asset"]))
            blend_s = float(tdata.get("blend_sec", 0.18))
            combat_montages.append(
                {
                    "asset_path": pkg,
                    "asset_name": pkg.rsplit("/", 1)[-1],
                    "category": cat_name,
                    "stance_id": cover_stance,
                    "action_key": tkey,
                    "montage_slot": str(tdata.get("montage_slot", "")),
                    "is_additive": False,
                    "blend_in_sec": blend_s,
                    "blend_out_sec": blend_s,
                    "duration_sec": max(0.35, round(blend_s * 2.5, 3)),
                    "uses_motion_warping": bool(tdata.get("uses_motion_warping", False)),
                    "peek_offset_local_m": tdata.get("peek_offset_local_m"),
                }
            )

    cqc_slots = (armed_stances.get("HandToHandGuard") or {}).get("montage_slots") or {}
    for mkey, mdata in cqc_slots.items():
        if not isinstance(mdata, dict) or not mdata.get("asset"):
            continue
        pkg = _strip_object_suffix(str(mdata["asset"]))
        combat_montages.append(
            {
                "asset_path": pkg,
                "asset_name": pkg.rsplit("/", 1)[-1],
                "category": "cqc_melee",
                "stance_id": "HandToHandGuard",
                "action_key": mkey,
                "montage_slot": str(mdata.get("slot", "")),
                "is_additive": False,
                "blend_in_sec": float(mdata.get("blend_in_sec", 0.08)),
                "blend_out_sec": float(mdata.get("blend_out_sec", 0.16)),
                "duration_sec": float(mdata.get("duration_sec", 0.50)),
                "uses_motion_warping": mkey in ("jab", "cross", "hook"),
            }
        )

    # 5. VS2 Smart-Object & Crate Carry Montages (4 bunk + 4 turret + 2 crate = 10)
    smart_object_montages: list[dict[str, Any]] = []
    for sk in ("lie_bunk_sleep", "sit_turret_gunner"):
        rec = slot_recipes.get(sk) or {}
        if rec.get("entry_montage_asset"):
            pkg = _strip_object_suffix(str(rec["entry_montage_asset"]))
            smart_object_montages.append(
                {
                    "asset_path": pkg,
                    "asset_name": pkg.rsplit("/", 1)[-1],
                    "category": f"smart_object_{sk}",
                    "owner_id": sk,
                    "role": "entry_montage",
                    "montage_slot": str(rec.get("entry_montage_slot", "FullBody.SmartObjectEntry")),
                    "blend_in_sec": 0.20,
                    "blend_out_sec": 0.20,
                    "uses_motion_warping": True,
                }
            )
        for loop_path in rec.get("loop_pose_variants", []):
            pkg = _strip_object_suffix(str(loop_path))
            smart_object_montages.append(
                {
                    "asset_path": pkg,
                    "asset_name": pkg.rsplit("/", 1)[-1],
                    "category": f"smart_object_{sk}",
                    "owner_id": sk,
                    "role": "loop_variant",
                    "montage_slot": "FullBody.SmartObjectLoop",
                    "blend_in_sec": 0.22,
                    "blend_out_sec": 0.22,
                    "uses_motion_warping": False,
                }
            )
        if rec.get("exit_montage_asset"):
            pkg = _strip_object_suffix(str(rec["exit_montage_asset"]))
            smart_object_montages.append(
                {
                    "asset_path": pkg,
                    "asset_name": pkg.rsplit("/", 1)[-1],
                    "category": f"smart_object_{sk}",
                    "owner_id": sk,
                    "role": "exit_montage",
                    "montage_slot": str(rec.get("exit_montage_slot", "FullBody.SmartObjectExit")),
                    "blend_in_sec": 0.20,
                    "blend_out_sec": 0.20,
                    "uses_motion_warping": False,
                }
            )

    crate_trans = (armed_stances.get("CarryCargoCrateTwoHand") or {}).get("prop_transitions") or {}
    for role_key, slot_name in (
        ("pickup_montage", "FullBody.SmartObjectEntry"),
        ("drop_montage", "FullBody.SmartObjectExit"),
    ):
        if crate_trans.get(role_key):
            pkg = _strip_object_suffix(str(crate_trans[role_key]))
            smart_object_montages.append(
                {
                    "asset_path": pkg,
                    "asset_name": pkg.rsplit("/", 1)[-1],
                    "category": "prop_carry_crate",
                    "owner_id": "CarryCargoCrateTwoHand",
                    "role": role_key,
                    "montage_slot": slot_name,
                    "blend_in_sec": 0.18,
                    "blend_out_sec": 0.18,
                    "uses_motion_warping": role_key == "pickup_montage",
                }
            )

    # 6. ContextualAnimSceneAssets (5 primary + 1 manifest alias for bunk sleep)
    cqc_contract = (armed_stances.get("HandToHandGuard") or {}).get("cqc_engagement_contract") or {}
    bunk_rec = slot_recipes.get("lie_bunk_sleep") or {}
    turret_rec = slot_recipes.get("sit_turret_gunner") or {}
    contextual_anims: list[dict[str, Any]] = [
        {
            "asset_name": "CA_CQC_GrappleBreak_Paired",
            "asset_path": _strip_object_suffix(
                str(cqc_contract.get("contextual_sync_asset", "/Game/Animation/Contextual/CA_CQC_GrappleBreak_Paired"))
            ),
            "owner_id": "HandToHandGuard",
            "role": "cqc_paired_sync",
            "roles": ["Attacker", "Defender"],
            "sync_points": ["Warp_CQC_PairedCenter", "Warp_CQC_DefenderAnchor"],
            "hand_ik_mode": "None",
            "paired_grappling_distance_m": list(cqc_contract.get("paired_grappling_distance_m", [0.85, 1.15])),
            "optimal_strike_range_m": float(cqc_contract.get("optimal_strike_range_m", 0.95)),
            "manifest_aliases": [],
        },
        {
            "asset_name": "CA_Lie_Bunk_Sleep",
            "asset_path": "/Game/Animation/Contextual/CA_Lie_Bunk_Sleep",
            "owner_id": "lie_bunk_sleep",
            "role": "contextual_anim_scene",
            "roles": ["Occupant", "BunkProp"],
            "sync_points": [str(bunk_rec.get("entry_warp_sync_point", "Warp_Bunk_SideEdge"))],
            "hand_ik_mode": str(bunk_rec.get("hand_ik_mode", "None")),
            "foot_lock_mode": str(bunk_rec.get("foot_lock_mode", "SupineOff")),
            "manifest_aliases": [
                _strip_object_suffix(str(p))
                for p in bunk_rec.get("contextual_anim_assets", [BUNK_MANIFEST_ALIAS_CA_PATH])
                if _strip_object_suffix(str(p)) != "/Game/Animation/Contextual/CA_Lie_Bunk_Sleep"
            ],
        },
        {
            "asset_name": "CA_Sit_TurretGunner",
            "asset_path": _strip_object_suffix(
                str((turret_rec.get("contextual_anim_assets") or ["/Game/Animation/Contextual/CA_Sit_TurretGunner"])[0])
            ),
            "owner_id": "sit_turret_gunner",
            "role": "contextual_anim_scene",
            "roles": ["Gunner", "TurretChair"],
            "sync_points": [str(turret_rec.get("entry_warp_sync_point", "Warp_ShipTurret_HarnessEntry"))],
            "hand_ik_mode": str(turret_rec.get("hand_ik_mode", "HotasStick")),
            "foot_lock_mode": str(turret_rec.get("foot_lock_mode", "FootrestPin")),
            "manifest_aliases": [],
        },
        {
            "asset_name": "CA_Crate_Pickup",
            "asset_path": _strip_object_suffix(
                str(crate_trans.get("pickup_contextual_anim", "/Game/Animation/Contextual/CA_Crate_Pickup"))
            ),
            "owner_id": "CarryCargoCrateTwoHand",
            "role": "prop_pickup_sync",
            "roles": ["Carrier", "CargoCrate"],
            "sync_points": ["Warp_Crate_Approach", "Warp_Crate_TwoHandGrip"],
            "hand_ik_mode": "TwoHand",
            "held_prop_pool": list(crate_trans.get("held_prop_pool", ["prop_cargo_crate_small"])),
            "manifest_aliases": [],
        },
        {
            "asset_name": "CA_Crate_Drop",
            "asset_path": _strip_object_suffix(
                str(crate_trans.get("drop_contextual_anim", "/Game/Animation/Contextual/CA_Crate_Drop"))
            ),
            "owner_id": "CarryCargoCrateTwoHand",
            "role": "prop_drop_sync",
            "roles": ["Carrier", "CargoCrate"],
            "sync_points": ["Warp_Crate_DropTarget", "Warp_Crate_Release"],
            "hand_ik_mode": "TwoHand",
            "held_prop_pool": list(crate_trans.get("held_prop_pool", ["prop_cargo_crate_small"])),
            "manifest_aliases": [],
        },
    ]

    # 7. Cover prop catalog summary (25 props across 8 families: 17 Low + 8 High)
    classifier = combat_spec.get("tactical_cover_prop_classifier", {})
    prop_families = classifier.get("prop_families", {})
    cover_props: list[dict[str, Any]] = []
    for fam_name, fam_data in prop_families.items():
        for prop in fam_data.get("props", []):
            cover_props.append(
                {
                    "family": fam_name,
                    "part_id": str(prop.get("part_id", "")),
                    "cover_overlay": str(prop.get("cover_overlay", "")),
                    "effective_cover_height_m": prop.get("effective_cover_height_m"),
                    "cover_width_m": prop.get("cover_width_m"),
                    "max_occupants": prop.get("max_occupants"),
                    "allow_popup_fire": bool(prop.get("allow_popup_fire", False)),
                    "allow_left_peek": bool(prop.get("allow_left_peek", False)),
                    "allow_right_peek": bool(prop.get("allow_right_peek", False)),
                    "ue_static_mesh": str(prop.get("ue_static_mesh", "")),
                }
            )

    vs2_catalog = build_vs2_required_asset_catalog(combat_spec, manifest)

    return {
        "schema": "spacegame_vs2_combat_cover_plan_v1",
        "target_engine": str(combat_spec.get("target_engine", "UE 5.8.4")),
        "source_files": {
            "combat_spec": str(combat_spec_path.relative_to(REPO_ROOT)),
            "manifest": str(manifest_path.relative_to(REPO_ROOT)),
        },
        "target_body_skeleton": str(skel_cfg.get("target_metahuman_body_skeleton", FALLBACK_BODY_SKELETONS[0])),
        "chooser_table": CHOOSER_TABLE_PATH,
        "pose_search_schemas": schemas,
        "pose_search_databases": databases,
        "aim_offset": aim_offset,
        "combat_montages": combat_montages,
        "smart_object_montages": smart_object_montages,
        "contextual_anims": contextual_anims,
        "cover_classifier_rules": dict(classifier.get("classification_rules", {})),
        "cover_families": sorted(prop_families.keys()),
        "cover_props": cover_props,
        "vs2_catalog": vs2_catalog,
        "counts": {
            "pose_search_schemas": len(schemas),
            "pose_search_databases": len(databases),
            "aim_offsets": 1,
            "recoil_montages": sum(1 for m in combat_montages if m["category"] == "recoil_additive"),
            "cover_low_montages": sum(1 for m in combat_montages if m["category"] == "cover_low"),
            "cover_high_montages": sum(1 for m in combat_montages if m["category"] == "cover_high"),
            "cover_montages_total": sum(1 for m in combat_montages if m["category"] in ("cover_low", "cover_high")),
            "cqc_melee_montages": sum(1 for m in combat_montages if m["category"] == "cqc_melee"),
            "combat_montages_total": len(combat_montages),
            "smart_object_montages": len(smart_object_montages),
            "contextual_anims_primary": len(contextual_anims),
            "contextual_anims_aliases": sum(len(c["manifest_aliases"]) for c in contextual_anims),
            "cover_families": len(prop_families),
            "cover_props_total": len(cover_props),
            "cover_props_low": sum(1 for p in cover_props if p["cover_overlay"] == "CombatCoverLow"),
            "cover_props_high": sum(1 for p in cover_props if p["cover_overlay"] == "CombatCoverHigh"),
            "vs2_catalog_total": len(vs2_catalog),
        },
    }


def validate_combat_cover_spec(
    combat_spec_path: Path = COMBAT_SPEC_PATH,
    manifest_path: Path = MANIFEST_PATH,
) -> dict[str, Any]:
    """
    Pure offline validator for all Phase B Vertical Slice 2 combat, cover, carry, CQC,
    bunk, and turret contracts. Zero `unreal` dependency.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if not combat_spec_path.is_file():
        return {"passed": False, "errors": [f"Missing combat spec JSON: {combat_spec_path}"], "warnings": warnings}
    if not manifest_path.is_file():
        return {"passed": False, "errors": [f"Missing manifest JSON: {manifest_path}"], "warnings": warnings}

    combat_spec, manifest = load_combat_and_manifest_specs(combat_spec_path, manifest_path)
    plan = build_combat_cover_asset_plan(combat_spec_path, manifest_path)

    # 1. Skeleton & upper-body blend bone contract
    skel_cfg = combat_spec.get("skeleton_and_blend_bones", {})
    if skel_cfg.get("upper_body_blend_root_bone") != "spine_02":
        errors.append(f"Expected upper_body_blend_root_bone='spine_02', got {skel_cfg.get('upper_body_blend_root_bone')!r}")
    if skel_cfg.get("upper_body_blend_bones") != ["spine_02", "clavicle_l", "clavicle_r"]:
        errors.append(f"Unexpected upper_body_blend_bones: {skel_cfg.get('upper_body_blend_bones')!r}")
    if skel_cfg.get("weapon_attach_bone") != "hand_r":
        errors.append(f"Expected weapon_attach_bone='hand_r', got {skel_cfg.get('weapon_attach_bone')!r}")

    # 2. Schemas & 6 PoseSearch Databases parity with combat_spec + manifest
    schema_paths = [s["asset_path"] for s in plan["pose_search_schemas"]]
    for req_schema in REQUIRED_SCHEMAS:
        if req_schema not in schema_paths:
            errors.append(f"Missing required PoseSearchSchema in plan: {req_schema}")
        if not req_schema.startswith(f"{POSE_SEARCH_SCHEMA_FOLDER}/"):
            errors.append(f"Schema outside canonical folder {POSE_SEARCH_SCHEMA_FOLDER}: {req_schema}")

    armed_stances = combat_spec.get("armed_and_prop_stances", {})
    manifest_overlays = {
        str(o.get("overlay_id")): o
        for o in manifest.get("locomotion_and_combat_overlays", [])
        if isinstance(o, dict) and o.get("overlay_id")
    }

    db_by_name = {d["asset_name"]: d for d in plan["pose_search_databases"]}
    if len(db_by_name) != 6:
        errors.append(f"Expected 6 PoseSearchDatabases, got {len(db_by_name)}")
    for db_name, expected_meta in REQUIRED_POSE_SEARCH_DATABASES.items():
        entry = db_by_name.get(db_name)
        if entry is None:
            errors.append(f"Missing PoseSearchDatabase: {db_name}")
            continue
        if entry["asset_path"] != expected_meta["asset_path"]:
            errors.append(f"{db_name} path mismatch: {entry['asset_path']} != {expected_meta['asset_path']}")
        if entry["schema_path"] != expected_meta["schema_path"]:
            errors.append(f"{db_name} schema mismatch: {entry['schema_path']} != {expected_meta['schema_path']}")
        sid = expected_meta["stance_id"]
        mov = manifest_overlays.get(sid)
        if mov is None:
            errors.append(f"Stance {sid} missing from metahuman_anim_manifest.json locomotion_and_combat_overlays")
        else:
            if _strip_object_suffix(str(mov.get("pose_search_database", ""))) != entry["asset_path"]:
                errors.append(
                    f"Manifest DB mismatch for {sid}: {mov.get('pose_search_database')} != {entry['asset_path']}"
                )
            if _strip_object_suffix(str(mov.get("pose_search_schema", ""))) != entry["schema_path"]:
                errors.append(
                    f"Manifest schema mismatch for {sid}: {mov.get('pose_search_schema')} != {entry['schema_path']}"
                )

    # 3. Combat & Carry speed monotonicity invariants
    speed_cfg = combat_spec.get("speed_hierarchy_contracts", {})
    ref_civ = speed_cfg.get("reference_civilian_speeds_cm_per_sec", {})

    combat_speeds: dict[str, float] = {}
    for sid in EXPECTED_COMBAT_MONOTONIC_ORDER:
        st = armed_stances.get(sid)
        if not isinstance(st, dict):
            errors.append(f"Missing combat stance in JSON: {sid}")
            continue
        sp = st.get("max_speed_cm_per_sec")
        sp_mps = st.get("max_speed_mps")
        if not isinstance(sp, (int, float)):
            errors.append(f"Stance {sid} missing numeric max_speed_cm_per_sec")
            continue
        combat_speeds[sid] = float(sp)
        if float(sp) != EXPECTED_COMBAT_SPEEDS_CM_S[sid]:
            errors.append(
                f"Combat speed contract drift for {sid}: got {sp} cm/s, expected {EXPECTED_COMBAT_SPEEDS_CM_S[sid]} cm/s"
            )
        if isinstance(sp_mps, (int, float)) and abs(float(sp_mps) - (float(sp) / 100.0)) > 1e-4:
            errors.append(f"Stance {sid} mps/cm_s mismatch: {sp_mps} m/s vs {sp} cm/s")

    for a, b in zip(EXPECTED_COMBAT_MONOTONIC_ORDER, EXPECTED_COMBAT_MONOTONIC_ORDER[1:]):
        if a in combat_speeds and b in combat_speeds and not (combat_speeds[a] < combat_speeds[b]):
            errors.append(f"Combat speed monotonicity violated: {a} ({combat_speeds[a]}) !< {b} ({combat_speeds[b]})")

    carry_speeds: dict[str, float] = {}
    for cid in ("CarryCargoCrateTwoHand", "HoldDrinkGlass"):
        st = armed_stances.get(cid)
        if not isinstance(st, dict) or not isinstance(st.get("max_speed_cm_per_sec"), (int, float)):
            errors.append(f"Missing carry stance speed for {cid}")
            continue
        carry_speeds[cid] = float(st["max_speed_cm_per_sec"])
    for ref_key in ("RelaxedWalk", "BriskWalk", "Jog"):
        val = ref_civ.get(ref_key)
        if not isinstance(val, (int, float)):
            errors.append(f"Missing civilian reference speed for {ref_key}")
        else:
            carry_speeds[ref_key] = float(val)

    for cname, expected_spd in EXPECTED_CARRY_SPEEDS_CM_S.items():
        if cname in carry_speeds and carry_speeds[cname] != expected_spd:
            errors.append(
                f"Carry/locomotion speed contract drift for {cname}: got {carry_speeds[cname]}, expected {expected_spd}"
            )
    for a, b in zip(EXPECTED_CARRY_MONOTONIC_ORDER, EXPECTED_CARRY_MONOTONIC_ORDER[1:]):
        if a in carry_speeds and b in carry_speeds and not (carry_speeds[a] < carry_speeds[b]):
            errors.append(f"Carry speed monotonicity violated: {a} ({carry_speeds[a]}) !< {b} ({carry_speeds[b]})")

    if "HandToHandGuard" in combat_speeds and "Jog" in carry_speeds:
        if not (combat_speeds["HandToHandGuard"] < carry_speeds["Jog"]):
            errors.append(
                f"Combat top speed HandToHandGuard ({combat_speeds['HandToHandGuard']}) must be < Jog ({carry_speeds['Jog']})"
            )

    # 4. AimOffset & Recoil & Cover (10) & CQC (6) Montage slot & path validation
    ao = plan["aim_offset"]
    if ao["asset_path"] != EXPECTED_AIM_OFFSET_PATH:
        errors.append(f"AimOffset path mismatch: {ao['asset_path']} != {EXPECTED_AIM_OFFSET_PATH}")
    if ao["yaw_range_deg"] != [-90.0, 90.0]:
        errors.append(f"AimOffset yaw range mismatch: {ao['yaw_range_deg']} != [-90.0, 90.0]")
    if ao["pitch_range_deg"] != [-65.0, 70.0]:
        errors.append(f"AimOffset pitch range mismatch: {ao['pitch_range_deg']} != [-65.0, 70.0]")
    if ao["strafe_directions"] != 8:
        errors.append(f"AimOffset strafe_directions mismatch: {ao['strafe_directions']} != 8")

    combat_montage_map = {m["asset_path"]: m for m in plan["combat_montages"]}
    expected_combat_montage_slots: dict[str, str] = {
        EXPECTED_RECOIL_MONTAGE_PATH: EXPECTED_RECOIL_SLOT,
        **EXPECTED_LOW_COVER_MONTAGES,
        **EXPECTED_HIGH_COVER_MONTAGES,
        **EXPECTED_CQC_MONTAGES,
    }
    for mpath, expected_slot in expected_combat_montage_slots.items():
        mrec = combat_montage_map.get(mpath)
        if mrec is None:
            errors.append(f"Missing expected combat montage: {mpath}")
            continue
        if mrec["montage_slot"] != expected_slot:
            errors.append(f"Montage slot mismatch for {mpath}: got {mrec['montage_slot']!r}, expected {expected_slot!r}")
        if mrec["blend_in_sec"] <= 0.0 or mrec["blend_out_sec"] <= 0.0:
            errors.append(f"Montage {mpath} must have positive blend_in/blend_out seconds")

    # Verify enter cover transitions enable MotionWarping and exit transitions do not
    for enter_path in (
        "/Game/Animation/MetaHuman/Combat/AM_CoverLow_Enter",
        "/Game/Animation/MetaHuman/Combat/AM_CoverHigh_Enter",
    ):
        if enter_path in combat_montage_map and not combat_montage_map[enter_path]["uses_motion_warping"]:
            errors.append(f"Cover entry montage {enter_path} must set uses_motion_warping=True")

    # 5. ContextualAnimSceneAssets (5 primary + bunk alias)
    ca_paths = {c["asset_path"] for c in plan["contextual_anims"]}
    ca_aliases = {a for c in plan["contextual_anims"] for a in c.get("manifest_aliases", [])}
    for req_ca in EXPECTED_PRIMARY_CONTEXTUAL_ANIMS:
        if req_ca not in ca_paths:
            errors.append(f"Missing required ContextualAnimSceneAsset: {req_ca}")
    if BUNK_MANIFEST_ALIAS_CA_PATH not in ca_aliases and BUNK_MANIFEST_ALIAS_CA_PATH not in ca_paths:
        errors.append(f"Missing manifest bunk ContextualAnim alias: {BUNK_MANIFEST_ALIAS_CA_PATH}")

    # 6. Tactical cover prop classifier (25 props across 8 families: 17 Low + 8 High)
    rules = plan["cover_classifier_rules"]
    low_range = rules.get("low_cover_effective_height_range_m", [])
    high_min = rules.get("high_cover_min_effective_height_m")
    min_width = float(rules.get("min_cover_width_m", 0.5))
    standoff = rules.get("agent_standoff_from_face_m")

    if low_range != [0.85, 1.35]:
        errors.append(f"Unexpected low_cover_effective_height_range_m: {low_range!r} (expected [0.85, 1.35])")
    if high_min != 1.8:
        errors.append(f"Unexpected high_cover_min_effective_height_m: {high_min!r} (expected 1.8)")

    low_contract = (armed_stances.get("CombatCoverLow") or {}).get("cover_geometry_contract") or {}
    high_contract = (armed_stances.get("CombatCoverHigh") or {}).get("cover_geometry_contract") or {}
    if low_contract.get("height_range_m") != low_range:
        errors.append(
            f"CombatCoverLow.cover_geometry_contract.height_range_m ({low_contract.get('height_range_m')}) "
            f"!= classifier low_cover_effective_height_range_m ({low_range})"
        )
    if high_contract.get("min_height_m") != high_min:
        errors.append(
            f"CombatCoverHigh.cover_geometry_contract.min_height_m ({high_contract.get('min_height_m')}) "
            f"!= classifier high_cover_min_effective_height_m ({high_min})"
        )
    if low_contract.get("cover_standoff_m") != standoff or high_contract.get("cover_standoff_m") != standoff:
        errors.append("Cover stance standoff does not match tactical_cover_prop_classifier.agent_standoff_from_face_m")

    counts = plan["counts"]
    if counts["cover_families"] != EXPECTED_COVER_FAMILY_COUNT:
        errors.append(f"Expected {EXPECTED_COVER_FAMILY_COUNT} cover families, got {counts['cover_families']}")
    if counts["cover_props_total"] != EXPECTED_COVER_PROP_COUNT:
        errors.append(f"Expected {EXPECTED_COVER_PROP_COUNT} cover props, got {counts['cover_props_total']}")
    if counts["cover_props_low"] != EXPECTED_LOW_COVER_PROP_COUNT:
        errors.append(f"Expected {EXPECTED_LOW_COVER_PROP_COUNT} low cover props, got {counts['cover_props_low']}")
    if counts["cover_props_high"] != EXPECTED_HIGH_COVER_PROP_COUNT:
        errors.append(f"Expected {EXPECTED_HIGH_COVER_PROP_COUNT} high cover props, got {counts['cover_props_high']}")

    seen_parts: set[str] = set()
    low_min_h, low_max_h = (float(low_range[0]), float(low_range[1])) if len(low_range) == 2 else (0.85, 1.35)
    high_min_h = float(high_min) if isinstance(high_min, (int, float)) else 1.8
    for p in plan["cover_props"]:
        pid = p["part_id"]
        if not pid:
            errors.append(f"Cover prop in family {p['family']} has empty part_id")
            continue
        if pid in seen_parts:
            errors.append(f"Duplicate cover prop part_id: {pid}")
        seen_parts.add(pid)

        h = p["effective_cover_height_m"]
        w = p["cover_width_m"]
        ov = p["cover_overlay"]
        if not isinstance(h, (int, float)) or not isinstance(w, (int, float)):
            errors.append(f"Cover prop {pid} missing numeric height/width")
            continue
        if float(w) < min_width:
            errors.append(f"Cover prop {pid} width {w}m < min_cover_width_m {min_width}m")
        if int(p["max_occupants"] or 0) < 1:
            errors.append(f"Cover prop {pid} max_occupants must be >= 1")
        if not p["ue_static_mesh"].startswith("/Game/"):
            errors.append(f"Cover prop {pid} ue_static_mesh must start with /Game/: {p['ue_static_mesh']!r}")
        if ov == "CombatCoverLow":
            if not (low_min_h <= float(h) <= low_max_h):
                errors.append(f"Low cover prop {pid} height {h}m outside [{low_min_h}, {low_max_h}]m")
            if not p["allow_popup_fire"]:
                errors.append(f"Low cover prop {pid} must allow popup fire (allow_popup_fire=True)")
        elif ov == "CombatCoverHigh":
            if float(h) < high_min_h:
                errors.append(f"High cover prop {pid} height {h}m < {high_min_h}m")
            if p["allow_popup_fire"]:
                errors.append(f"High cover prop {pid} must disallow popup fire (allow_popup_fire=False)")
        else:
            errors.append(f"Cover prop {pid} has invalid cover_overlay {ov!r}")

    # 7. Exact 43-asset VS2 alignment
    if counts["vs2_catalog_total"] != EXPECTED_VS2_ASSET_COUNT:
        errors.append(
            f"Expected {EXPECTED_VS2_ASSET_COUNT} VS2 catalog assets, got {counts['vs2_catalog_total']}"
        )

    vs2_group_breakdown: dict[str, int] = {}
    for entry in plan["vs2_catalog"]:
        grp = entry["asset_group"]
        vs2_group_breakdown[grp] = vs2_group_breakdown.get(grp, 0) + 1

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "counts": counts,
        "vs2_group_breakdown": dict(sorted(vs2_group_breakdown.items())),
        "combat_speeds_cm_per_sec": combat_speeds,
        "carry_speeds_cm_per_sec": carry_speeds,
        "combat_speed_monotonic_ok": all(
            combat_speeds.get(a, -1.0) < combat_speeds.get(b, -1.0)
            for a, b in zip(EXPECTED_COMBAT_MONOTONIC_ORDER, EXPECTED_COMBAT_MONOTONIC_ORDER[1:])
        ),
        "carry_speed_monotonic_ok": all(
            carry_speeds.get(a, -1.0) < carry_speeds.get(b, -1.0)
            for a, b in zip(EXPECTED_CARRY_MONOTONIC_ORDER, EXPECTED_CARRY_MONOTONIC_ORDER[1:])
        ),
        "schemas_verified": schema_paths,
        "databases_verified": sorted(db_by_name.keys()),
        "montage_slots_verified": dict(sorted((p, m["montage_slot"]) for p, m in combat_montage_map.items())),
        "contextual_anims_verified": sorted(ca_paths),
        "contextual_anim_aliases_verified": sorted(ca_aliases),
    }


# ---------------------------------------------------------------------------
# UE 5.8.4 Linux Editor Python helpers (strictly guarded; safe when offline)
# ---------------------------------------------------------------------------


def _ue_asset_exists(asset_path: str) -> bool:
    eal = getattr(unreal, "EditorAssetLibrary", None) if HAS_UNREAL else None
    if eal is None:
        return False
    try:
        return bool(eal.does_asset_exist(_strip_object_suffix(asset_path)))
    except Exception:
        return False


def _ue_load_asset(asset_path: str) -> Any:
    eal = getattr(unreal, "EditorAssetLibrary", None) if HAS_UNREAL else None
    if eal is None:
        return None
    pkg = _strip_object_suffix(asset_path)
    try:
        if eal.does_asset_exist(pkg):
            return eal.load_asset(pkg)
    except Exception:
        return None
    return None


def _ue_ensure_directory(folder_path: str) -> None:
    eal = getattr(unreal, "EditorAssetLibrary", None) if HAS_UNREAL else None
    if eal is None:
        return
    try:
        if not eal.does_directory_exist(folder_path):
            eal.make_directory(folder_path)
    except Exception:
        pass


def _ue_save_asset(asset_obj: Any, asset_path: str = "") -> bool:
    eal = getattr(unreal, "EditorAssetLibrary", None) if HAS_UNREAL else None
    if eal is None or asset_obj is None:
        return False
    try:
        if hasattr(eal, "save_loaded_asset"):
            try:
                return bool(eal.save_loaded_asset(asset_obj, False))
            except TypeError:
                return bool(eal.save_loaded_asset(asset_obj))
        if asset_path and hasattr(eal, "save_asset"):
            return bool(eal.save_asset(_strip_object_suffix(asset_path), False))
    except Exception as exc:
        _warn(f"save_asset notice for {asset_path or asset_obj}: {exc}")
    return False


def _ue_stamp_metadata(asset_obj: Any, tags: dict[str, Any]) -> None:
    eal = getattr(unreal, "EditorAssetLibrary", None) if HAS_UNREAL else None
    if eal is None or asset_obj is None or not hasattr(eal, "set_metadata_tag"):
        return
    for key, val in tags.items():
        try:
            text_val = (
                json.dumps(val, separators=(",", ":"))
                if isinstance(val, (dict, list))
                else str(val)
            )
            eal.set_metadata_tag(asset_obj, str(key), text_val)
        except Exception:
            pass


def _discover_target_body_skeleton_ue(preferred_path: str) -> Any:
    """Finds the target MetaHuman body USkeleton gracefully without crashing if absent."""
    if not HAS_UNREAL:
        return None
    candidates: list[str] = []
    if preferred_path:
        candidates.append(preferred_path)
    if CAST_JSON_PATH.is_file():
        try:
            cast_data = json.loads(CAST_JSON_PATH.read_text(encoding="utf-8"))
            for ch in cast_data.get("characters", []):
                bp_path = str(ch.get("blueprint", ""))
                if bp_path:
                    folder = _strip_object_suffix(bp_path).rsplit("/", 1)[0]
                    candidates.append(f"{folder}/Body/metahuman_base_skel")
        except Exception:
            pass
    candidates.extend(FALLBACK_BODY_SKELETONS)

    skel_cls = getattr(unreal, "Skeleton", None)
    for cand in candidates:
        obj = _ue_load_asset(cand)
        if obj is not None:
            if skel_cls is None or isinstance(obj, skel_cls):
                return obj
            if hasattr(obj, "get_editor_property"):
                try:
                    sk = obj.get_editor_property("skeleton")
                    if sk is not None:
                        return sk
                except Exception:
                    pass

    # Fallback AssetRegistry scan under /Game/MetaHumans for body skeleton
    ar_helpers = getattr(unreal, "AssetRegistryHelpers", None)
    if ar_helpers is not None:
        try:
            reg = ar_helpers.get_asset_registry()
            for adata in reg.get_assets_by_path("/Game/MetaHumans", recursive=True) or []:
                cls_name = (
                    str(adata.asset_class_path.asset_name)
                    if hasattr(adata, "asset_class_path")
                    else str(getattr(adata, "asset_class", ""))
                )
                name_low = str(adata.asset_name).lower()
                if cls_name == "Skeleton" and "face" not in name_low:
                    loaded = _ue_load_asset(str(adata.package_name))
                    if loaded is not None:
                        return loaded
        except Exception:
            pass
    return None


def _create_or_load_typed_asset_ue(
    asset_path: str,
    asset_cls_names: tuple[str, ...],
    factory_cls_names: tuple[str, ...] = (),
    *,
    factory_props: dict[str, Any] | None = None,
) -> tuple[Any, bool]:
    """
    Idempotently loads an existing asset or creates a new one using guarded UE 5.8.4 APIs.
    Never raises AttributeError / RuntimeError if a plugin or factory class is absent.
    """
    if not HAS_UNREAL:
        return None, False
    pkg = _strip_object_suffix(asset_path)
    folder, name = pkg.rsplit("/", 1)
    _ue_ensure_directory(folder)

    existing = _ue_load_asset(pkg)
    if existing is not None:
        return existing, False

    asset_cls = None
    for cname in asset_cls_names:
        cand = getattr(unreal, cname, None)
        if cand is not None:
            asset_cls = cand
            break
    if asset_cls is None:
        return None, False

    factories: list[Any] = []
    for fname in factory_cls_names:
        fcls = getattr(unreal, fname, None)
        if fcls is not None:
            try:
                fac = fcls()
                if factory_props and hasattr(fac, "set_editor_property"):
                    for pk, pv in factory_props.items():
                        if pv is not None:
                            try:
                                fac.set_editor_property(pk, pv)
                            except Exception:
                                pass
                factories.append(fac)
            except Exception:
                pass
    factories.append(None)

    ath = getattr(unreal, "AssetToolsHelpers", None)
    if ath is None:
        return None, False
    asset_tools = ath.get_asset_tools()

    for fac in factories:
        try:
            created = asset_tools.create_asset(name, folder, asset_cls, fac)
            if created is not None:
                return created, True
        except Exception as exc:
            _warn(f"create_asset attempt ({pkg}, factory={type(fac).__name__}): {exc}")
    return None, False


def discover_combat_anim_sequences_ue() -> dict[str, Any]:
    """
    Scans `/Game/Animation/MetaHuman/Retargeted` and `/Game/Animation/GASP/RawClips/{Combat,Carry}`
    (plus `/Game/Animation/MetaHuman/{Combat,Locomotion}`) for `AnimSequence` clips without crashing
    when optional Fab clip folders do not exist yet.
    """
    discovered: list[dict[str, Any]] = []
    if not HAS_UNREAL:
        return {
            "scanned_roots": list(COMBAT_CLIP_SCAN_ROOTS),
            "discovered_sequences": [],
            "discovered_paths": [],
            "discovered_count": 0,
        }

    ar_helpers = getattr(unreal, "AssetRegistryHelpers", None)
    eal = getattr(unreal, "EditorAssetLibrary", None)
    anim_seq_cls = getattr(unreal, "AnimSequence", None)
    if ar_helpers is None or eal is None:
        return {
            "scanned_roots": list(COMBAT_CLIP_SCAN_ROOTS),
            "discovered_sequences": [],
            "discovered_paths": [],
            "discovered_count": 0,
        }

    seen: set[str] = set()
    reg = ar_helpers.get_asset_registry()
    for root in COMBAT_CLIP_SCAN_ROOTS:
        try:
            if not eal.does_directory_exist(root):
                continue
            entries = reg.get_assets_by_path(root, recursive=True) or []
        except Exception:
            continue
        for adata in entries:
            cls_name = (
                str(adata.asset_class_path.asset_name)
                if hasattr(adata, "asset_class_path")
                else str(getattr(adata, "asset_class", ""))
            )
            if cls_name != "AnimSequence":
                continue
            pkg = _strip_object_suffix(str(adata.package_name))
            if pkg in seen:
                continue
            seen.add(pkg)
            obj = _ue_load_asset(pkg)
            if obj is not None and (anim_seq_cls is None or isinstance(obj, anim_seq_cls)):
                discovered.append({"asset_path": pkg, "asset_name": str(adata.asset_name), "object": obj})

    return {
        "scanned_roots": list(COMBAT_CLIP_SCAN_ROOTS),
        "discovered_sequences": discovered,
        "discovered_paths": sorted(d["asset_path"] for d in discovered),
        "discovered_count": len(discovered),
    }


def _get_existing_db_animation_paths_ue(db_asset: Any) -> set[str]:
    """Collects package paths already attached to a UPoseSearchDatabase for idempotent updates."""
    existing: set[str] = set()
    if not HAS_UNREAL or db_asset is None:
        return existing
    try:
        if hasattr(db_asset, "get_num_animation_assets") and hasattr(db_asset, "get_animation_asset"):
            count = int(db_asset.get_num_animation_assets())
            for idx in range(count):
                anim_obj = db_asset.get_animation_asset(idx)
                if anim_obj is not None and hasattr(anim_obj, "get_path_name"):
                    existing.add(_strip_object_suffix(str(anim_obj.get_path_name())))
            return existing
    except Exception:
        pass
    try:
        if hasattr(db_asset, "get_editor_property"):
            entries = db_asset.get_editor_property("animation_assets") or []
            for item in entries:
                anim_obj = getattr(item, "animation", None)
                if anim_obj is None and hasattr(item, "get_editor_property"):
                    try:
                        anim_obj = item.get_editor_property("animation")
                    except Exception:
                        anim_obj = None
                if anim_obj is not None and hasattr(anim_obj, "get_path_name"):
                    existing.add(_strip_object_suffix(str(anim_obj.get_path_name())))
    except Exception:
        pass
    return existing


def _match_sequences_for_database(
    db_spec: dict[str, Any],
    discovered_sequences: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Matches retargeted/raw combat/carry AnimSequences to a PoseSearchDatabase by path/name tokens."""
    expected_set = {_strip_object_suffix(p) for p in db_spec.get("expected_clip_paths", [])}
    tokens = tuple(str(t).lower() for t in db_spec.get("clip_match_tokens", []))
    matched: list[dict[str, Any]] = []
    seen_paths: set[str] = set()

    for rec in discovered_sequences:
        pkg = rec["asset_path"]
        low = pkg.lower()
        if pkg in expected_set or any(tok in low for tok in tokens):
            if pkg not in seen_paths:
                seen_paths.add(pkg)
                matched.append(rec)
    return matched


def build_combat_pose_search_assets_ue(
    plan: dict[str, Any],
    *,
    target_skeleton: Any = None,
    clip_discovery: dict[str, Any] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Idempotently creates/updates:
      - 2 UPoseSearchSchemas (`PSS_SpaceMetaHuman_Combat`, `PSS_SpaceMetaHuman_Carry`)
      - 6 UPoseSearchDatabases (`PSD_*`)
      - ChooserTable (`/Game/Animation/GASP/Choosers/CHT_SpaceMetaHuman_PoseSearch`) metadata
    Cleanly attaches any discovered combat/carry `AnimSequence`s and reports `present_clips` vs
    `awaiting_fab_clips` without crashing when raw Fab drop-in clips are absent.
    """
    schema_paths = [s["asset_path"] for s in plan["pose_search_schemas"]]
    db_paths = [d["asset_path"] for d in plan["pose_search_databases"]]

    summary: dict[str, Any] = {
        "mode": "offline_dry_run" if not HAS_UNREAL else ("ue5_dry_run" if dry_run else "ue5_editor_python"),
        "plugin_available": bool(HAS_UNREAL and hasattr(unreal, "PoseSearchDatabase")),
        "chooser_plugin_available": bool(HAS_UNREAL and hasattr(unreal, "ChooserTable")),
        "schemas_created": [],
        "schemas_existing": [],
        "schemas_pending": [],
        "databases_created": [],
        "databases_existing": [],
        "databases_pending": [],
        "chooser_status": "offline_dry_run" if not HAS_UNREAL else "pending",
        "database_clip_status": {},
    }

    if not HAS_UNREAL or dry_run:
        summary["schemas_pending"] = sorted(schema_paths)
        summary["databases_pending"] = sorted(db_paths)
        for db_spec in plan["pose_search_databases"]:
            summary["database_clip_status"][db_spec["asset_name"]] = {
                "asset_path": db_spec["asset_path"],
                "schema_path": db_spec["schema_path"],
                "attached_clip_count": 0,
                "present_clips": [],
                "awaiting_fab_clips": list(db_spec.get("expected_raw_fab_clips", [])),
            }
        return summary

    _ue_ensure_directory(POSE_SEARCH_SCHEMA_FOLDER)
    _ue_ensure_directory(POSE_SEARCH_DB_FOLDER)
    _ue_ensure_directory(CHOOSER_FOLDER)

    if not hasattr(unreal, "PoseSearchDatabase"):
        _warn("PoseSearch plugin (unreal.PoseSearchDatabase) unavailable; marking schemas & databases pending.")
        summary["schemas_pending"] = sorted(schema_paths)
        summary["databases_pending"] = sorted(db_paths)
        return summary

    # 1. Build/update 2 UPoseSearchSchemas
    loaded_schemas: dict[str, Any] = {}
    for sc in plan["pose_search_schemas"]:
        sp = sc["asset_path"]
        asset, created = _create_or_load_typed_asset_ue(
            sp,
            ("PoseSearchSchema",),
            ("PoseSearchSchemaFactory",),
        )
        if asset is None:
            summary["schemas_pending"].append(sp)
            continue
        dirty = created
        if target_skeleton is not None and hasattr(asset, "set_editor_property"):
            try:
                if asset.get_editor_property("skeleton") is None:
                    asset.set_editor_property("skeleton", target_skeleton)
                    dirty = True
            except Exception:
                pass
        _ue_stamp_metadata(
            asset,
            {
                "SpaceGameSchemaRole": sc["role"],
                "SpaceGameUpperBodyBlendRoot": sc["upper_body_blend_root_bone"],
                "SpaceGameUpperBodyBlendBones": ",".join(sc["upper_body_blend_bones"]),
                "SpaceGameStances": ",".join(sc["stances"]),
            },
        )
        if dirty:
            _ue_save_asset(asset, sp)
        loaded_schemas[sp] = asset
        if created:
            summary["schemas_created"].append(sp)
        else:
            summary["schemas_existing"].append(sp)

    # 2. Build/update 6 UPoseSearchDatabases and attach any matching combat/carry AnimSequences
    discovered_seqs = (clip_discovery or {}).get("discovered_sequences", [])
    for db_spec in plan["pose_search_databases"]:
        dp = db_spec["asset_path"]
        db_name = db_spec["asset_name"]
        asset, created = _create_or_load_typed_asset_ue(
            dp,
            ("PoseSearchDatabase",),
            ("PoseSearchDatabaseFactory",),
        )
        present_clips = [p for p in db_spec.get("expected_clip_paths", []) if _ue_asset_exists(p)]
        awaiting_fab = [p for p in db_spec.get("expected_raw_fab_clips", []) if not _ue_asset_exists(p)]

        if asset is None:
            summary["databases_pending"].append(dp)
            summary["database_clip_status"][db_name] = {
                "asset_path": dp,
                "schema_path": db_spec["schema_path"],
                "attached_clip_count": 0,
                "present_clips": present_clips,
                "awaiting_fab_clips": awaiting_fab,
            }
            continue

        dirty = created
        schema_obj = loaded_schemas.get(db_spec["schema_path"])
        if schema_obj is not None and hasattr(asset, "set_editor_property"):
            try:
                if asset.get_editor_property("schema") is None:
                    asset.set_editor_property("schema", schema_obj)
                    dirty = True
            except Exception:
                pass

        matched_seqs = _match_sequences_for_database(db_spec, discovered_seqs)
        existing_db_paths = _get_existing_db_animation_paths_ue(asset)
        attached_count = len(existing_db_paths)
        if matched_seqs and hasattr(asset, "add_animation"):
            for rec in matched_seqs[:24]:
                if rec["asset_path"] in existing_db_paths:
                    continue
                try:
                    asset.add_animation(rec["object"])
                    existing_db_paths.add(rec["asset_path"])
                    attached_count += 1
                    dirty = True
                except Exception:
                    break

        _ue_stamp_metadata(
            asset,
            {
                "SpaceGameStanceId": db_spec["stance_id"],
                "SpaceGamePoseSearchTag": db_spec["database_tag"],
                "SpaceGameChooserChannels": db_spec.get("chooser_channels", {}),
                "SpaceGameClipTags": ",".join(db_spec.get("gasp_clip_tags", [])),
            },
        )
        if dirty:
            _ue_save_asset(asset, dp)

        if created:
            summary["databases_created"].append(dp)
        else:
            summary["databases_existing"].append(dp)

        summary["database_clip_status"][db_name] = {
            "asset_path": dp,
            "schema_path": db_spec["schema_path"],
            "attached_clip_count": attached_count,
            "present_clips": present_clips,
            "awaiting_fab_clips": awaiting_fab,
        }

    # 3. Ensure ChooserTable exists and stamp VS2 combat/carry routing metadata
    if hasattr(unreal, "ChooserTable"):
        cht_asset, cht_created = _create_or_load_typed_asset_ue(
            CHOOSER_TABLE_PATH,
            ("ChooserTable",),
            ("ChooserTableFactory",),
        )
        if cht_asset is not None:
            _ue_stamp_metadata(
                cht_asset,
                {
                    "SpaceGameVS2Databases": ",".join(d["asset_name"] for d in plan["pose_search_databases"]),
                    "SpaceGameVS2ChooserRows": [
                        {
                            "stance_id": d["stance_id"],
                            "database": d["asset_path"],
                            "channels": d.get("chooser_channels", {}),
                        }
                        for d in plan["pose_search_databases"]
                    ],
                },
            )
            _ue_save_asset(cht_asset, CHOOSER_TABLE_PATH)
            summary["chooser_status"] = "created" if cht_created else "existing_updated"
        else:
            summary["chooser_status"] = "create_failed"
    else:
        summary["chooser_status"] = "plugin_unavailable"

    return summary


def build_rifle_aim_offset_ue(
    plan: dict[str, Any],
    *,
    target_skeleton: Any = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Idempotently creates/updates `/Game/Animation/MetaHuman/Combat/MH_Rifle_ADS_AimOffset`
    (`UAimOffsetBlendSpace` with graceful `UBlendSpace` fallback) configured with yaw `[-90, +90]`
    and pitch `[-65, +70]` axis specs + metadata tags.
    """
    ao = plan["aim_offset"]
    ao_path = ao["asset_path"]
    result: dict[str, Any] = {
        "mode": "offline_dry_run" if not HAS_UNREAL else ("ue5_dry_run" if dry_run else "ue5_editor_python"),
        "asset_path": ao_path,
        "yaw_range_deg": ao["yaw_range_deg"],
        "pitch_range_deg": ao["pitch_range_deg"],
        "strafe_directions": ao["strafe_directions"],
        "status": "offline_dry_run" if not HAS_UNREAL else ("dry_run" if dry_run else "pending"),
    }
    if not HAS_UNREAL or dry_run:
        return result

    _ue_ensure_directory(COMBAT_ASSET_FOLDER)
    asset, created = _create_or_load_typed_asset_ue(
        ao_path,
        ("AimOffsetBlendSpace", "BlendSpace"),
        ("AimOffsetBlendSpaceFactoryNew", "AimOffsetBlendSpaceFactory", "BlendSpaceFactoryNew"),
        factory_props={"target_skeleton": target_skeleton},
    )
    if asset is None:
        result["status"] = "factory_or_skeleton_unavailable"
        return result

    # Configure AimOffset yaw/pitch blend parameter axes when UE 5.8 Python exposes blend_parameters
    try:
        if target_skeleton is not None and hasattr(asset, "set_editor_property"):
            try:
                if asset.get_editor_property("skeleton") is None:
                    asset.set_editor_property("skeleton", target_skeleton)
            except Exception:
                pass
        if hasattr(asset, "get_editor_property") and hasattr(asset, "set_editor_property"):
            params = list(asset.get_editor_property("blend_parameters") or [])
            if len(params) >= 2:
                yaw_min, yaw_max = ao["yaw_range_deg"]
                pitch_min, pitch_max = ao["pitch_range_deg"]
                for idx, (label, lo, hi) in enumerate(
                    (("AimYaw", yaw_min, yaw_max), ("AimPitch", pitch_min, pitch_max))
                ):
                    bp = params[idx]
                    for attr, val in (("display_name", label), ("min", float(lo)), ("max", float(hi)), ("grid_num", 4)):
                        try:
                            if hasattr(bp, "set_editor_property"):
                                bp.set_editor_property(attr, val)
                            elif hasattr(bp, attr):
                                setattr(bp, attr, val)
                        except Exception:
                            pass
                try:
                    asset.set_editor_property("blend_parameters", params)
                except Exception:
                    pass
    except Exception as exc:
        _warn(f"AimOffset axis config notice on {ao_path}: {exc}")

    _ue_stamp_metadata(
        asset,
        {
            "SpaceGameAimOffsetSpec": {
                "stance_id": ao["stance_id"],
                "strafe_directions": ao["strafe_directions"],
                "yaw_range_deg": ao["yaw_range_deg"],
                "pitch_range_deg": ao["pitch_range_deg"],
                "hip_to_shoulder_blend_sec": ao["hip_to_shoulder_blend_sec"],
            }
        },
    )
    _ue_save_asset(asset, ao_path)
    result["status"] = "created" if created else "existing_updated"
    return result


def _configure_montage_slot_ue(montage_obj: Any, slot_name: str, blend_in: float, blend_out: float) -> None:
    """Safely stamps the primary AnimMontage slot track name and blend-in/out times in UE 5.8."""
    if not HAS_UNREAL or montage_obj is None:
        return
    try:
        if hasattr(montage_obj, "get_editor_property") and hasattr(montage_obj, "set_editor_property"):
            tracks = list(montage_obj.get_editor_property("slot_anim_tracks") or [])
            if tracks:
                t0 = tracks[0]
                if hasattr(t0, "set_editor_property"):
                    t0.set_editor_property("slot_name", slot_name)
                elif hasattr(t0, "slot_name"):
                    t0.slot_name = slot_name
                montage_obj.set_editor_property("slot_anim_tracks", tracks)
    except Exception:
        pass
    for prop_name, val in (("blend_in", blend_in), ("blend_out", blend_out)):
        try:
            blend_struct = montage_obj.get_editor_property(prop_name)
            if blend_struct is not None and hasattr(blend_struct, "set_editor_property"):
                blend_struct.set_editor_property("blend_time", float(val))
                montage_obj.set_editor_property(prop_name, blend_struct)
        except Exception:
            pass


def build_combat_montages_ue(
    plan: dict[str, Any],
    *,
    target_skeleton: Any = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Idempotently creates/updates:
      - 17 combat montages (`AM_Rifle_FireRecoil_Additive`, 10 `AM_Cover*`, 6 `AM_CQC_*`)
      - 10 VS2/carry Smart-Object montages (4 bunk, 4 turret, 2 crate pickup/drop)
    """
    all_specs = list(plan["combat_montages"]) + list(plan["smart_object_montages"])
    summary: dict[str, Any] = {
        "mode": "offline_dry_run" if not HAS_UNREAL else ("ue5_dry_run" if dry_run else "ue5_editor_python"),
        "combat_montages_expected": len(plan["combat_montages"]),
        "smart_object_montages_expected": len(plan["smart_object_montages"]),
        "created_assets": [],
        "existing_assets": [],
        "pending_assets": [],
    }

    if not HAS_UNREAL or dry_run:
        summary["pending_assets"] = sorted(m["asset_path"] for m in all_specs)
        return summary

    _ue_ensure_directory(COMBAT_ASSET_FOLDER)
    _ue_ensure_directory(SMART_OBJECT_MONTAGE_FOLDER)

    for mspec in all_specs:
        mp = mspec["asset_path"]
        asset, created = _create_or_load_typed_asset_ue(
            mp,
            ("AnimMontage",),
            ("AnimMontageFactory",),
            factory_props={"target_skeleton": target_skeleton},
        )
        if asset is None:
            summary["pending_assets"].append(mp)
            continue

        if target_skeleton is not None and hasattr(asset, "set_editor_property"):
            try:
                if asset.get_editor_property("skeleton") is None:
                    asset.set_editor_property("skeleton", target_skeleton)
            except Exception:
                pass

        _configure_montage_slot_ue(
            asset,
            str(mspec.get("montage_slot", "DefaultSlot")),
            float(mspec.get("blend_in_sec", 0.16)),
            float(mspec.get("blend_out_sec", 0.16)),
        )
        _ue_stamp_metadata(
            asset,
            {
                "SpaceGameMontageCategory": mspec.get("category", ""),
                "SpaceGameMontageSlot": mspec.get("montage_slot", ""),
                "SpaceGameUsesMotionWarping": bool(mspec.get("uses_motion_warping", False)),
                "SpaceGameMontageSpec": mspec,
            },
        )
        _ue_save_asset(asset, mp)
        if created:
            summary["created_assets"].append(mp)
        else:
            summary["existing_assets"].append(mp)

    return summary


def build_combat_contextual_anims_ue(
    plan: dict[str, Any],
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Idempotently creates/updates all 5 primary VS2/carry `UContextualAnimSceneAsset`s under
    `/Game/Animation/Contextual/` (`CA_CQC_GrappleBreak_Paired`, `CA_Lie_Bunk_Sleep`,
    `CA_Sit_TurretGunner`, `CA_Crate_Pickup`, `CA_Crate_Drop`) plus manifest alias
    `CA_Bunk_LieDown_Sleep`.
    """
    primary_paths = [c["asset_path"] for c in plan["contextual_anims"]]
    alias_paths = [a for c in plan["contextual_anims"] for a in c.get("manifest_aliases", [])]

    summary: dict[str, Any] = {
        "mode": "offline_dry_run" if not HAS_UNREAL else ("ue5_dry_run" if dry_run else "ue5_editor_python"),
        "plugin_available": bool(HAS_UNREAL and hasattr(unreal, "ContextualAnimSceneAsset")),
        "created_assets": [],
        "existing_assets": [],
        "alias_created_assets": [],
        "alias_existing_assets": [],
        "pending_assets": [],
        "pending_alias_assets": [],
    }

    if not HAS_UNREAL or dry_run:
        summary["pending_assets"] = sorted(primary_paths)
        summary["pending_alias_assets"] = sorted(alias_paths)
        return summary

    _ue_ensure_directory(CONTEXTUAL_ANIM_FOLDER)
    if not hasattr(unreal, "ContextualAnimSceneAsset"):
        _warn("ContextualAnimation plugin (unreal.ContextualAnimSceneAsset) unavailable; marking 5 CA_* pending.")
        summary["pending_assets"] = sorted(primary_paths)
        summary["pending_alias_assets"] = sorted(alias_paths)
        return summary

    def _stamp_ca(obj: Any, rec: dict[str, Any]) -> None:
        _ue_stamp_metadata(
            obj,
            {
                "SpaceGameOwnerId": rec["owner_id"],
                "SpaceGameRole": rec["role"],
                "SpaceGameSyncPoints": ",".join(rec.get("sync_points", [])),
                "SpaceGameHandIKMode": rec.get("hand_ik_mode", "None"),
                "SpaceGameContextualSpec": rec,
            },
        )

    for rec in plan["contextual_anims"]:
        cp = rec["asset_path"]
        asset, created = _create_or_load_typed_asset_ue(
            cp,
            ("ContextualAnimSceneAsset",),
            ("ContextualAnimSceneAssetFactory",),
        )
        if asset is not None:
            _stamp_ca(asset, rec)
            _ue_save_asset(asset, cp)
            if created:
                summary["created_assets"].append(cp)
            else:
                summary["existing_assets"].append(cp)
        else:
            summary["pending_assets"].append(cp)

        for ap in rec.get("manifest_aliases", []):
            if ap == cp or not ap.startswith(f"{CONTEXTUAL_ANIM_FOLDER}/"):
                continue
            a_obj, a_created = _create_or_load_typed_asset_ue(
                ap,
                ("ContextualAnimSceneAsset",),
                ("ContextualAnimSceneAssetFactory",),
            )
            if a_obj is not None:
                _stamp_ca(a_obj, rec)
                _ue_save_asset(a_obj, ap)
                if a_created:
                    summary["alias_created_assets"].append(ap)
                else:
                    summary["alias_existing_assets"].append(ap)

    return summary


def audit_vs2_43_assets_ue(plan: dict[str, Any]) -> dict[str, Any]:
    """Reports present vs awaiting-Fab-clip status across all 43 VS2 catalog entries."""
    present: list[str] = []
    awaiting_fab: list[str] = []
    missing_authored: list[str] = []

    for entry in plan["vs2_catalog"]:
        ap = entry["asset_path"]
        if HAS_UNREAL and _ue_asset_exists(ap):
            present.append(ap)
        elif entry["asset_group"] in ("raw_fab_clip", "overlay_clip_derived"):
            awaiting_fab.append(ap)
        else:
            missing_authored.append(ap)

    return {
        "vs2_expected_total": len(plan["vs2_catalog"]),
        "present_count": len(present),
        "awaiting_fab_clips_count": len(awaiting_fab),
        "missing_authored_count": len(missing_authored),
        "present_assets": sorted(present),
        "awaiting_fab_clips": sorted(awaiting_fab),
        "missing_authored_assets": sorted(missing_authored),
    }


def run_combat_cover_pipeline(
    *,
    combat_spec_path: Path = COMBAT_SPEC_PATH,
    manifest_path: Path = MANIFEST_PATH,
    offline_validate: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Executes offline validation + (in UE mode) idempotent VS2 combat/cover/carry asset creation."""
    plan = build_combat_cover_asset_plan(combat_spec_path, manifest_path)
    validation = validate_combat_cover_spec(combat_spec_path, manifest_path)

    effective_dry_run = bool(dry_run or offline_validate or not HAS_UNREAL)
    target_skeleton = (
        _discover_target_body_skeleton_ue(plan["target_body_skeleton"])
        if (HAS_UNREAL and not effective_dry_run)
        else None
    )
    clip_discovery = discover_combat_anim_sequences_ue() if (HAS_UNREAL and not effective_dry_run) else {
        "scanned_roots": list(COMBAT_CLIP_SCAN_ROOTS),
        "discovered_sequences": [],
        "discovered_paths": [],
        "discovered_count": 0,
    }

    pose_search_res = build_combat_pose_search_assets_ue(
        plan,
        target_skeleton=target_skeleton,
        clip_discovery=clip_discovery,
        dry_run=effective_dry_run,
    )
    aim_offset_res = build_rifle_aim_offset_ue(
        plan,
        target_skeleton=target_skeleton,
        dry_run=effective_dry_run,
    )
    montages_res = build_combat_montages_ue(
        plan,
        target_skeleton=target_skeleton,
        dry_run=effective_dry_run,
    )
    contextual_res = build_combat_contextual_anims_ue(
        plan,
        dry_run=effective_dry_run,
    )
    vs2_audit = audit_vs2_43_assets_ue(plan)

    return {
        "schema": "spacegame_combat_cover_anims_report_v1",
        "mode": "offline_validate" if offline_validate else (
            "offline_dry_run" if not HAS_UNREAL else ("ue5_dry_run" if dry_run else "ue5_editor_python")
        ),
        "has_unreal": HAS_UNREAL,
        "target_body_skeleton_path": plan["target_body_skeleton"],
        "target_body_skeleton_loaded": bool(target_skeleton is not None),
        "validation": validation,
        "clip_discovery": {
            "scanned_roots": clip_discovery["scanned_roots"],
            "discovered_count": clip_discovery["discovered_count"],
            "discovered_paths": clip_discovery["discovered_paths"],
        },
        "build": {
            "pose_search": pose_search_res,
            "aim_offset": aim_offset_res,
            "montages": montages_res,
            "contextual_anims": contextual_res,
        },
        "vs2_43_asset_alignment": vs2_audit,
        "plan_summary": {
            "counts": plan["counts"],
            "schemas": [s["asset_path"] for s in plan["pose_search_schemas"]],
            "databases": [d["asset_path"] for d in plan["pose_search_databases"]],
            "aim_offset": plan["aim_offset"]["asset_path"],
            "combat_montages": [
                {"asset_path": m["asset_path"], "montage_slot": m["montage_slot"], "category": m["category"]}
                for m in plan["combat_montages"]
            ],
            "smart_object_montages": [
                {"asset_path": m["asset_path"], "montage_slot": m["montage_slot"], "owner_id": m["owner_id"]}
                for m in plan["smart_object_montages"]
            ],
            "contextual_anims": [
                {
                    "asset_path": c["asset_path"],
                    "owner_id": c["owner_id"],
                    "manifest_aliases": c.get("manifest_aliases", []),
                }
                for c in plan["contextual_anims"]
            ],
            "cover_families": plan["cover_families"],
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phase B VS2 Combat, Cover, Carry, CQC, Bunk & Turret Animation Asset Builder."
    )
    parser.add_argument(
        "--offline-validate",
        action="store_true",
        help="Validate all VS2 combat/cover/carry/CQC contracts offline without UE (env: SPACEGAME_OFFLINE_VALIDATE=1).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and compute build plan without creating UE assets (env: SPACEGAME_DRY_RUN=1).",
    )
    parser.add_argument(
        "--out",
        "--json-out",
        dest="out",
        type=Path,
        default=None,
        help="Optional output path for JSON build report (defaults to Saved/Reports/combat_cover_anims_report.json in UE mode; env: SPACEGAME_JSON_OUT / SPACEGAME_OUT).",
    )
    args, _unknown = parser.parse_known_args(argv)

    offline_validate = bool(args.offline_validate or _env_bool("SPACEGAME_OFFLINE_VALIDATE", False))
    dry_run = bool(args.dry_run or _env_bool("SPACEGAME_DRY_RUN", False))
    env_out = (os.environ.get("SPACEGAME_JSON_OUT") or os.environ.get("SPACEGAME_OUT") or "").strip()

    report = run_combat_cover_pipeline(
        offline_validate=offline_validate,
        dry_run=dry_run,
    )
    validation = report["validation"]
    counts = validation.get("counts", {})

    _log("=== SpaceGame Phase B VS2 Combat, Cover, Carry & CQC Animation Builder ===")
    _log(
        f"[Validation] {'PASS' if validation['passed'] else 'FAIL'} | "
        f"schemas={counts.get('pose_search_schemas', 0)}/2 | "
        f"databases={counts.get('pose_search_databases', 0)}/6 | "
        f"aim_offset={counts.get('aim_offsets', 0)}/1 | "
        f"combat_montages={counts.get('combat_montages_total', 0)}/17 "
        f"(recoil={counts.get('recoil_montages', 0)}, cover={counts.get('cover_montages_total', 0)}, cqc={counts.get('cqc_melee_montages', 0)}) | "
        f"CA={counts.get('contextual_anims_primary', 0)}/5 (+{counts.get('contextual_anims_aliases', 0)} alias) | "
        f"cover_props={counts.get('cover_props_total', 0)}/25 ({counts.get('cover_props_low', 0)}L+{counts.get('cover_props_high', 0)}H / {counts.get('cover_families', 0)} families) | "
        f"vs2_catalog={counts.get('vs2_catalog_total', 0)}/43"
    )
    for err in validation.get("errors", [])[:20]:
        _warn(f"  ERROR: {err}")

    out_path = args.out or (Path(env_out) if env_out else None)
    if out_path is None and HAS_UNREAL:
        out_path = DEFAULT_REPORT_PATH
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        _log(f"[Report] Wrote VS2 combat/cover animation report to {out_path}")

    if not validation["passed"]:
        return 1
    _log("[script] done")
    return 0


if __name__ == "__main__":
    _rc = main()
    if not HAS_UNREAL:
        sys.exit(_rc)
