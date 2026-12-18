#!/usr/bin/env python3
"""Idempotent UE 5.8 Batch Retargeting Script for the AAA Lyra Gun Combat Animation Expansion.

`Tools/unreal/retarget_lyra_gun_combat_expansion.py`

Expands SpaceGame's shared MetaHuman gun-combat animation library (used by BOTH NPCs via
`SpaceNpcMind` / `SpaceMetaHuman` and the playable MetaHuman `SpaceCharacter` in 1P & 3P)
across six tactical firearm categories while strictly excluding all hand-to-hand melee,
brawl, fistfight, shove, takedown, and emote clips:

  1. `reloading`              — Rifle / Pistol / Shotgun standing & additive reloads + montages
  2. `equip_holster`          — Rifle / Pistol equip, generic unequip/holster montage, spawn draw
  3. `firing_recoil`          — Rifle / Pistol / Shotgun fire, dry-fire, recoil & grenade toss
  4. `cover_crouch`           — Rifle / Pistol / Unarmed crouch idle, 15-pose crouch AO, turns,
                                4-way crouch walk/start/stop/pivot, crouch BlendSpace
  5. `lowered_gun_locomotion` — Rifle hipfire/low-ready & ADS idles, 9/15-pose AimOffsets,
                                4-way Lyra + 8-way diagonal UE5 Mannequin Walk/Jog loops,
                                starts, stops, pivots, leans, turns, jumps, idle breaks
  6. `hit_reacts`             — Directional Front/Back/Left/Right Light/Med/Heavy hit-react
                                flinches & directional combat death sequences + montages

Follows the exact UE 5.8.4 `IKRetargetBatchOperation.duplicate_and_retarget` pattern from
`Tools/unreal/build_metahuman_retarget_and_rig.py`, reusing the canonical 18-chain IK Rigs
(`IK_Lyra_Mannequin` -> `IK_MetaHuman_Body` via `RTG_Lyra_To_MetaHuman` and
`IK_Space_Mannequin` -> `IK_MetaHuman_Body` via `RTG_Mannequin_To_MetaHuman`).

Usage offline (pure Python 3 validation / dry-run, zero Unreal Engine dependency):
    python3 Tools/unreal/retarget_lyra_gun_combat_expansion.py --offline-validate
    python3 Tools/unreal/retarget_lyra_gun_combat_expansion.py --dry-run

Usage inside UE 5.8 Editor (Linux/macOS/Win64):
    UnrealEditor-Cmd SpaceGame.uproject -run=pythonscript \
        -script=Tools/unreal/retarget_lyra_gun_combat_expansion.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

try:
    import unreal  # type: ignore[import-not-found]

    HAS_UNREAL = True
except ImportError:
    unreal = None
    HAS_UNREAL = False


REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
UNREAL_TOOLS_DIR = Path(__file__).resolve().parent
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "lyra_gun_combat_expansion_report.json"

if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

RAW_LYRA_COMBAT_ROOT = "/Game/Animation/GASP/RawClips/Combat/Rifle"
RAW_LYRA_WALK_ROOT = "/Game/Animation/GASP/RawClips/Locomotion/Walk"
MANNEQUIN_ANIMS_ROOT = "/Game/Characters/Mannequins/Anims"
RETARGETED_COMBAT_ROOT = "/Game/Animation/MetaHuman/Retargeted/Combat/Rifle"
RETARGETED_WALK_ROOT = "/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk"
IK_RIG_FOLDER = "/Game/Animation/Retargeting"
TARGET_IK_RIG_NAME = "IK_MetaHuman_Body"
DEFAULT_BATCH_SIZE = 32

# Canonical six firearm-combat categories (strictly zero melee/brawl categories).
CATEGORIES: tuple[str, ...] = (
    "reloading",
    "equip_holster",
    "firing_recoil",
    "cover_crouch",
    "lowered_gun_locomotion",
    "hit_reacts",
)

# Forbidden tokens enforced across EVERY manifest entry & derived clip.
FORBIDDEN_MELEE_TOKENS: tuple[str, ...] = (
    "melee",
    "attack_",
    "chargedattack",
    "brawl",
    "fistfight",
    "punch",
    "kick",
    "shove",
    "takedown",
    "grapple",
    "cqc",
    "fingerguns",
    "emote_mw",
    "loadingscreen",
)

VALID_ASSET_CLASSES: frozenset[str] = frozenset(
    {
        "AnimSequence",
        "AnimMontage",
        "AimOffsetBlendSpace",
        "BlendSpace",
    }
)

RETARGETER_PROFILES: dict[str, dict[str, Any]] = {
    "lyra_mannequin": {
        "ik_rig_name": "IK_Lyra_Mannequin",
        "retargeter_name": "RTG_Lyra_To_MetaHuman",
        "retargeter_path": f"{IK_RIG_FOLDER}/RTG_Lyra_To_MetaHuman",
        "source_skeleton_path": "/Game/Characters/Heroes/Mannequin/Meshes/SK_Mannequin",
        "mesh_candidates": (
            "/Game/Characters/Heroes/Mannequin/Meshes/SKM_Manny",
            "/Game/Characters/Heroes/Mannequin/Meshes/SKM_Quinn",
        ),
    },
    "space_mannequin": {
        "ik_rig_name": "IK_Space_Mannequin",
        "retargeter_name": "RTG_Mannequin_To_MetaHuman",
        "retargeter_path": f"{IK_RIG_FOLDER}/RTG_Mannequin_To_MetaHuman",
        "source_skeleton_path": "/Game/Characters/Mannequins/Meshes/SK_Mannequin",
        "mesh_candidates": (
            "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple",
            "/Game/Characters/Mannequins/Meshes/SKM_Manny",
            "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple",
        ),
    },
}

TARGET_METAHUMAN_MESH_CANDIDATES: tuple[str, ...] = (
    "/Game/MetaHumans/MHC_pilot/Body/SKM_MHC_pilot_BodyMesh",
    "/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/f_med_nrw_body",
    "/Game/MetaHumans/Common/Male/Medium/NormalWeight/Body/m_med_nrw_body",
)


@dataclass(frozen=True)
class GunCombatClipSpec:
    """Declarative source -> target retarget mapping for a single Lyra/Mannequin gun-combat asset."""

    category: str
    weapon: str
    asset_class: str
    retargeter_profile: str
    source_ue_path: str
    target_ue_path: str
    usage_role: str

    @property
    def source_name(self) -> str:
        return self.source_ue_path.rsplit("/", 1)[-1]

    @property
    def target_name(self) -> str:
        return self.target_ue_path.rsplit("/", 1)[-1]

    @property
    def target_dir(self) -> str:
        return self.target_ue_path.rsplit("/", 1)[0]


@dataclass(frozen=True)
class DerivedUnequipSpec:
    """Reversed-playrate MetaHuman holster/unequip AnimSequence derived from a retargeted Equip clip."""

    category: str
    weapon: str
    source_retargeted_ue_path: str
    target_ue_path: str
    rate_scale: float
    usage_role: str


# =============================================================================
# 1. Explicit, Verified Gun Combat Source -> Target Manifest (Zero Melee/Brawl)
# =============================================================================


def _infer_weapon(stem: str) -> str:
    low = stem.lower()
    if "rifle" in low:
        return "rifle"
    if "pistol" in low:
        return "pistol"
    if "shotgun" in low:
        return "shotgun"
    if "unarmed" in low:
        return "unarmed"
    return "generic"


def _infer_asset_class(stem: str) -> str:
    if stem.startswith("AM_"):
        return "AnimMontage"
    if stem.startswith("AO_"):
        return "AimOffsetBlendSpace"
    if stem.startswith("BS_"):
        return "BlendSpace"
    return "AnimSequence"


def _lyra_combat_entries(
    category: str,
    stems: Sequence[str],
    usage_role: str,
    *,
    source_root: str = RAW_LYRA_COMBAT_ROOT,
    target_root: str = RETARGETED_COMBAT_ROOT,
) -> list[GunCombatClipSpec]:
    return [
        GunCombatClipSpec(
            category=category,
            weapon=_infer_weapon(stem),
            asset_class=_infer_asset_class(stem),
            retargeter_profile="lyra_mannequin",
            source_ue_path=f"{source_root}/{stem}",
            target_ue_path=f"{target_root}/MH_{stem}",
            usage_role=usage_role,
        )
        for stem in stems
    ]


# 15-pose standard Lyra AimOffset grid suffixes (5 yaw x 3 pitch).
_LYRA_AO_15_SUFFIXES: tuple[str, ...] = (
    "CC",
    "CD",
    "CU",
    "LBC",
    "LBD",
    "LBU",
    "LC",
    "LD",
    "LU",
    "RBC",
    "RBD",
    "RBU",
    "RC",
    "RD",
    "RU",
)

# 17-pose Pistol MM ADS AimOffset grid (adds CD_45 and CU_45).
_LYRA_PISTOL_MM_AO_17_SUFFIXES: tuple[str, ...] = (
    "CC",
    "CD",
    "CD_45",
    "CU",
    "CU_45",
    "LBC",
    "LBD",
    "LBU",
    "LC",
    "LD",
    "LU",
    "RBC",
    "RBD",
    "RBU",
    "RC",
    "RD",
    "RU",
)

_CARDINALS: tuple[str, ...] = ("Bwd", "Fwd", "Left", "Right")
_LOCO_VARIANTS: tuple[str, ...] = ("", "_Pivot", "_Start", "_Stop")
_TURN_SUFFIXES: tuple[str, ...] = (
    "TurnLeft_180",
    "TurnLeft_90",
    "TurnRight_180",
    "TurnRight_90",
)
_JUMP_SUFFIXES: tuple[str, ...] = (
    "Jump_Apex",
    "Jump_Fall_Land",
    "Jump_Fall_Loop",
    "Jump_RecoveryAdditive",
    "Jump_Start",
    "Jump_Start_Loop",
)


def _cardinal_set(prefix: str) -> list[str]:
    return [f"{prefix}_{d}{v}" for d in _CARDINALS for v in _LOCO_VARIANTS]


def _ao_set(prefix: str, suffixes: Sequence[str] = _LYRA_AO_15_SUFFIXES) -> list[str]:
    return [f"{prefix}_{s}" for s in suffixes]


def _build_gun_combat_manifest() -> tuple[GunCombatClipSpec, ...]:
    """Builds the authoritative 438-asset Lyra + UE5 Mannequin gun-combat retarget manifest."""
    entries: list[GunCombatClipSpec] = []

    # -------------------------------------------------------------------------
    # Category 1: RELOADING (6 AnimSequences + 3 AnimMontages = 9 assets)
    # Note: Lyra has no dedicated crouch-reload sequence; C++ layers standing
    # MH_MM_{Rifle,Pistol}_Reload upper-body bone-masked over crouch base clips.
    # -------------------------------------------------------------------------
    entries.extend(
        _lyra_combat_entries(
            "reloading",
            (
                "MM_Rifle_Reload",
                "MM_Rifle_Reload_Additive",
                "MM_Pistol_Reload",
                "MM_Pistol_Reload_Additive",
                "MM_Shotgun_Reload",
                "MM_Shotgun_Reload_Additive",
            ),
            "weapon_reload_seq",
        )
    )
    entries.extend(
        _lyra_combat_entries(
            "reloading",
            (
                "AM_MM_Rifle_Reload",
                "AM_MM_Pistol_Reload",
                "AM_MM_Shotgun_Reload",
            ),
            "weapon_reload_montage",
        )
    )

    # -------------------------------------------------------------------------
    # Category 2: EQUIP / UNHOLSTER / HOLSTER (10 AnimSequences + 4 Montages = 14)
    # -------------------------------------------------------------------------
    entries.extend(
        _lyra_combat_entries(
            "equip_holster",
            (
                "MM_Rifle_Equip",
                "MM_Rifle_Equip_Additive",
                "MM_Rifle_Spawn",
                "MM_Rifle_Spawn_Fast",
                "MM_Rifle_Spawn_Turn180",
                "MM_Pistol_Equip",
                "MM_Pistol_Equip_Additive",
                "MM_Pistol_Spawn",
                "MM_Pistol_Spawn_Slow",
                "MM_Pistol_Spawn_Turn180",
            ),
            "weapon_equip_seq",
        )
    )
    entries.extend(
        _lyra_combat_entries(
            "equip_holster",
            (
                "AM_MM_Generic_Unequip",
                "AM_MM_Rifle_Equip",
                "AM_MM_Pistol_Equip",
                "AM_MM_Pistol_Spawn",
            ),
            "weapon_equip_unequip_montage",
        )
    )

    # -------------------------------------------------------------------------
    # Category 3: FIRING & RECOIL (9 AnimSequences + 6 Montages = 15 assets)
    # Note: Lyra fires additively over both Hipfire and ADS AimOffset poses.
    # -------------------------------------------------------------------------
    entries.extend(
        _lyra_combat_entries(
            "firing_recoil",
            (
                "MM_Rifle_Fire",
                "MM_Rifle_DryFire",
                "MM_Rifle_DryFire_Additive",
                "MM_Rifle_GrenadeToss",
                "MM_Rifle_GrenadeToss_Additive",
                "MM_Pistol_Fire",
                "MM_Pistol_DryFire",
                "MM_Pistol_DryFire_Additive",
                "MM_Shotgun_Fire",
            ),
            "weapon_fire_recoil_seq",
        )
    )
    entries.extend(
        _lyra_combat_entries(
            "firing_recoil",
            (
                "AM_MM_Rifle_Fire",
                "AM_MM_Rifle_DryFire",
                "AM_MM_Rifle_GrenadeToss",
                "AM_MM_Pistol_Fire",
                "AM_MM_Pistol_DryFire",
                "AM_MM_Shotgun_Fire",
            ),
            "weapon_fire_recoil_montage",
        )
    )

    # -------------------------------------------------------------------------
    # Category 4: COVER & CROUCHED COMBAT (86 AnimSequences + 1 AO + 1 BS = 88)
    # -------------------------------------------------------------------------
    # 4a. Rifle Crouch (39 AnimSequences + 1 AimOffset + 1 BlendSpace)
    rifle_crouch_seqs = [
        "MM_Rifle_Crouch_Entry",
        "MM_Rifle_Crouch_Exit",
        "MM_Rifle_Crouch_Idle",
        "MM_Rifle_Crouch_OverridePose",
        *[f"MM_Rifle_Crouch_{t}" for t in _TURN_SUFFIXES],
        *_cardinal_set("MM_Rifle_Crouch_Walk"),
        *_ao_set("MM_Rifle_Crouch_Idle_AO"),
    ]
    entries.extend(_lyra_combat_entries("cover_crouch", rifle_crouch_seqs, "rifle_crouch_combat_seq"))
    entries.extend(
        _lyra_combat_entries(
            "cover_crouch",
            ("AO_MM_Rifle_Crouch_Idle", "BS_MM_Rifle_Crouch_Walk"),
            "rifle_crouch_ao_bs",
        )
    )

    # 4b. Pistol Crouch (24 AnimSequences)
    pistol_crouch_seqs = [
        "MM_Pistol_Crouch_Entry",
        "MM_Pistol_Crouch_Exit",
        "MM_Pistol_Crouch_Idle",
        "MM_Pistol_Crouch_OverridePose",
        *[f"MM_Pistol_Crouch_{t}" for t in _TURN_SUFFIXES],
        *_cardinal_set("MM_Pistol_Crouch_Walk"),
    ]
    entries.extend(_lyra_combat_entries("cover_crouch", pistol_crouch_seqs, "pistol_crouch_combat_seq"))

    # 4c. Unarmed Crouch (23 AnimSequences in RawClips/Locomotion/Walk -> Retargeted/Locomotion/Walk)
    unarmed_crouch_seqs = [
        "MM_Unarmed_Crouch_Entry",
        "MM_Unarmed_Crouch_Exit",
        "MM_Unarmed_Crouch_Idle",
        *[f"MM_Unarmed_Crouch_{t}" for t in _TURN_SUFFIXES],
        *_cardinal_set("MM_Unarmed_Crouch_Walk"),
    ]
    entries.extend(
        _lyra_combat_entries(
            "cover_crouch",
            unarmed_crouch_seqs,
            "unarmed_crouch_cover_seq",
            source_root=RAW_LYRA_WALK_ROOT,
            target_root=RETARGETED_WALK_ROOT,
        )
    )

    # -------------------------------------------------------------------------
    # Category 5: LOWERED-GUN / PATROL LOCOMOTION & AIMING
    # (251 Lyra AnimSequences + 17 Mannequin 8-Way Diagonals/ADS + 5 AO + 1 BS = 274)
    # -------------------------------------------------------------------------
    # 5a. Rifle MM & MF Standing Hipfire / Low-Ready / ADS / Walk / Jog / Turns / Leans / Jump
    rifle_mm_loco = [
        "MM_Rifle_Hipfire_OverridePose",
        "MM_Rifle_IdleBreak_Fidget",
        "MM_Rifle_IdleBreak_Scan",
        "MM_Rifle_Idle_ADS",
        "MM_Rifle_Idle_Hipfire",
        *_ao_set("MM_Rifle_Idle_ADS_AO"),
        *_ao_set("MM_Rifle_Idle_Hipfire_AO"),
        *_cardinal_set("MM_Rifle_Walk"),
        *_cardinal_set("MM_Rifle_Jog"),
        "MM_Rifle_Jog_Fwd_RAW",
        "MM_Rifle_Jog_Lean_Center",
        "MM_Rifle_Jog_Lean_Right",
        "MM_Rifle_Jog_Leans_Left",
        *[f"MM_Rifle_{t}" for t in _TURN_SUFFIXES],
        *[f"MM_Rifle_{j}" for j in _JUMP_SUFFIXES],
    ]
    rifle_mf_loco = [
        "MF_Rifle_Idle_ADS",
        "MF_Rifle_Idle_Hipfire",
        "Mf_Rifle_IdleBreak_Fidget",
        *_cardinal_set("MF_Rifle_Walk"),
        *_cardinal_set("MF_Rifle_Jog"),
        *[f"MF_Rifle_{t}" for t in _TURN_SUFFIXES],
    ]
    entries.extend(_lyra_combat_entries("lowered_gun_locomotion", rifle_mm_loco, "rifle_locomotion_mm_seq"))
    entries.extend(_lyra_combat_entries("lowered_gun_locomotion", rifle_mf_loco, "rifle_locomotion_mf_seq"))

    # 5b. Pistol MM & MF Standing Hipfire / ADS / Walk / Jog / Pivots / Turns / Jump
    pistol_mm_loco = [
        "MM_Pistol_IdleBreak_Scan",
        "MM_Pistol_Idle_ADS",
        "MM_Pistol_Idle_Hipfire",
        *_ao_set("MM_Pistol_Idle_ADS_AO", _LYRA_PISTOL_MM_AO_17_SUFFIXES),
        *_cardinal_set("MM_Pistol_Walk"),
        # Lyra names Pistol MM Jog pivots as MM_Pistol_Jog_Pivot_<Dir> + shared MM_Pistol_Jog_Stop.
        "MM_Pistol_Jog_Bwd",
        "MM_Pistol_Jog_Bwd_Start",
        "MM_Pistol_Jog_Bwd_Stop",
        "MM_Pistol_Jog_Fwd",
        "MM_Pistol_Jog_Fwd_Start",
        "MM_Pistol_Jog_Fwd_Stop",
        "MM_Pistol_Jog_Left",
        "MM_Pistol_Jog_Left_Start",
        "MM_Pistol_Jog_Left_Stop",
        "MM_Pistol_Jog_Right",
        "MM_Pistol_Jog_Right_Start",
        "MM_Pistol_Jog_Right_Stop",
        "MM_Pistol_Jog_Pivot_Bwd",
        "MM_Pistol_Jog_Pivot_Fwd",
        "MM_Pistol_Jog_Pivot_Left",
        "MM_Pistol_Jog_Pivot_Right",
        "MM_Pistol_Jog_Stop",
        *[f"MM_Pistol_{t}" for t in _TURN_SUFFIXES],
        *[f"MM_Pistol_{j}" for j in _JUMP_SUFFIXES],
    ]
    pistol_mf_loco = [
        "MF_Pistol_Hipfire_OverridePose",
        "MF_Pistol_IdleBreak_Scan",
        "MF_Pistol_Idle_ADS",
        "MF_Pistol_Idle_Hipfire",
        *_ao_set("MF_Pistol_Idle_ADS_AO"),
        # Lyra MF Pistol Walk omits Left_Start and Walk Pivots (verified against LyraStarterGame).
        "MF_Pistol_Walk_Bwd",
        "MF_Pistol_Walk_Bwd_Start",
        "MF_Pistol_Walk_Bwd_Stop",
        "MF_Pistol_Walk_Fwd",
        "MF_Pistol_Walk_Fwd_Start",
        "MF_Pistol_Walk_Fwd_Stop",
        "MF_Pistol_Walk_Left",
        "MF_Pistol_Walk_Left_Stop",
        "MF_Pistol_Walk_Right",
        "MF_Pistol_Walk_Right_Start",
        "MF_Pistol_Walk_Right_Stop",
        *_cardinal_set("MF_Pistol_Jog"),
        *[f"MF_Pistol_{t}" for t in _TURN_SUFFIXES],
    ]
    entries.extend(_lyra_combat_entries("lowered_gun_locomotion", pistol_mm_loco, "pistol_locomotion_mm_seq"))
    entries.extend(_lyra_combat_entries("lowered_gun_locomotion", pistol_mf_loco, "pistol_locomotion_mf_seq"))

    # 5c. Shotgun & Unarmed-Ready (Holstered Patrol) AimOffsets / Idles
    entries.extend(
        _lyra_combat_entries(
            "lowered_gun_locomotion",
            (
                "MM_Shotgun_Idle_ADS",
                "MM_Shotgun_Idle_Hipfire",
                "MF_Shotgun_Idle_Hipfire",
            ),
            "shotgun_idle_seq",
        )
    )
    entries.extend(
        _lyra_combat_entries(
            "lowered_gun_locomotion",
            _ao_set("MM_Unarmed_Idle_Ready_AO"),
            "holstered_ready_ao_seq",
        )
    )

    # 5d. Lyra AimOffsetBlendSpace & BlendSpace Assets (currently NOT retargeted!)
    entries.extend(
        _lyra_combat_entries(
            "lowered_gun_locomotion",
            (
                "AO_MM_Rifle_Idle_ADS",
                "AO_MM_Rifle_Idle_Hipfire",
                "AO_MM_Pistol_Idle_ADS",
                "AO_MF_Pistol_Idle_ADS",
                "AO_MM_Unarmed_Idle_Ready",
                "BS_MM_Rifle_Jog_Leans",
            ),
            "weapon_aimoffset_blendspace",
        )
    )

    # 5e. UE5 Mannequin 8-Way Diagonal Rifle & Pistol Walk/Jog + Pistol ADS Alt (17 clips — currently NOT retargeted!)
    # Lyra only ships 4-way cardinals; these 16 diagonals eliminate USpaceAnimInstance diagonal fallback faking.
    mannequin_8way_specs: tuple[tuple[str, str, str], ...] = (
        ("rifle", f"{MANNEQUIN_ANIMS_ROOT}/Rifle/Walk/MF_Rifle_Walk_Fwd_Left", "rifle_walk_diag_fl"),
        ("rifle", f"{MANNEQUIN_ANIMS_ROOT}/Rifle/Walk/MF_Rifle_Walk_Fwd_Right", "rifle_walk_diag_fr"),
        ("rifle", f"{MANNEQUIN_ANIMS_ROOT}/Rifle/Walk/MF_Rifle_Walk_Bwd_Left", "rifle_walk_diag_bl"),
        ("rifle", f"{MANNEQUIN_ANIMS_ROOT}/Rifle/Walk/MF_Rifle_Walk_Bwd_Right", "rifle_walk_diag_br"),
        ("rifle", f"{MANNEQUIN_ANIMS_ROOT}/Rifle/Jog/MF_Rifle_Jog_Fwd_Left", "rifle_jog_diag_fl"),
        ("rifle", f"{MANNEQUIN_ANIMS_ROOT}/Rifle/Jog/MF_Rifle_Jog_Fwd_Right", "rifle_jog_diag_fr"),
        ("rifle", f"{MANNEQUIN_ANIMS_ROOT}/Rifle/Jog/MF_Rifle_Jog_Bwd_Left", "rifle_jog_diag_bl"),
        ("rifle", f"{MANNEQUIN_ANIMS_ROOT}/Rifle/Jog/MF_Rifle_Jog_Bwd_Right", "rifle_jog_diag_br"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Walk/MF_Pistol_Walk_Fwd_Left", "pistol_walk_diag_fl"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Walk/MF_Pistol_Walk_Fwd_Right", "pistol_walk_diag_fr"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Walk/MF_Pistol_Walk_Bwd_Left", "pistol_walk_diag_bl"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Walk/MF_Pistol_Walk_Bwd_Right", "pistol_walk_diag_br"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Jog/MF_Pistol_Jog_Fwd_Left", "pistol_jog_diag_fl"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Jog/MF_Pistol_Jog_Fwd_Right", "pistol_jog_diag_fr"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Jog/MF_Pistol_Jog_Bwd_Left", "pistol_jog_diag_bl"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Jog/MF_Pistol_Jog_Bwd_Right", "pistol_jog_diag_br"),
        ("pistol", f"{MANNEQUIN_ANIMS_ROOT}/Pistol/Aim/MF_Pistol_Idle_ADS1", "pistol_idle_ads_alt"),
    )
    for weapon, src_pkg, role in mannequin_8way_specs:
        stem = src_pkg.rsplit("/", 1)[-1]
        entries.append(
            GunCombatClipSpec(
                category="lowered_gun_locomotion",
                weapon=weapon,
                asset_class="AnimSequence",
                retargeter_profile="space_mannequin",
                source_ue_path=src_pkg,
                target_ue_path=f"{RETARGETED_COMBAT_ROOT}/MH_{stem}",
                usage_role=role,
            )
        )

    # -------------------------------------------------------------------------
    # Category 6: HIT REACTIONS & COMBAT FLINCHES (+ Directional Combat Deaths)
    # (19 AnimSequences + 19 AnimMontages = 38 assets)
    # -------------------------------------------------------------------------
    hitreact_and_death_stems: tuple[str, ...] = (
        "MM_HitReact_Front_Lgt_01",
        "MM_HitReact_Front_Lgt_02",
        "MM_HitReact_Front_Lgt_03",
        "MM_HitReact_Front_Lgt_04",
        "MM_HitReact_Front_Med_01",
        "MM_HitReact_Front_Med_02",
        "MM_HitReact_Front_Hvy_01",
        "MM_HitReact_Back_Lgt_01",
        "MM_HitReact_Back_Med_01",
        "MM_HitReact_Left_Lgt_01",
        "MM_HitReact_Left_Med_01",
        "MM_HitReact_Right_Lgt_01",
        "MM_HitReact_Right_Med_01",
        "MM_Death_Front_01",
        "MM_Death_Front_02",
        "MM_Death_Front_03",
        "MM_Death_Back_01",
        "MM_Death_Left_01",
        "MM_Death_Right_01",
    )
    entries.extend(_lyra_combat_entries("hit_reacts", hitreact_and_death_stems, "combat_hitreact_death_seq"))
    entries.extend(
        _lyra_combat_entries(
            "hit_reacts",
            tuple(f"AM_{s}" for s in hitreact_and_death_stems),
            "combat_hitreact_death_montage",
        )
    )

    return tuple(entries)


GUN_COMBAT_MANIFEST: tuple[GunCombatClipSpec, ...] = _build_gun_combat_manifest()

# Optional post-retarget derived AnimSequences so C++ USpaceAnimInstance can evaluate
# dedicated Rifle & Pistol Holster/Unequip sequences directly without montage slots.
DERIVED_UNEQUIP_SEQUENCES: tuple[DerivedUnequipSpec, ...] = (
    DerivedUnequipSpec(
        category="equip_holster",
        weapon="rifle",
        source_retargeted_ue_path=f"{RETARGETED_COMBAT_ROOT}/MH_MM_Rifle_Equip",
        target_ue_path=f"{RETARGETED_COMBAT_ROOT}/MH_MM_Rifle_Unequip",
        rate_scale=-1.0,
        usage_role="rifle_unequip_reversed_seq",
    ),
    DerivedUnequipSpec(
        category="equip_holster",
        weapon="pistol",
        source_retargeted_ue_path=f"{RETARGETED_COMBAT_ROOT}/MH_MM_Pistol_Equip",
        target_ue_path=f"{RETARGETED_COMBAT_ROOT}/MH_MM_Pistol_Unequip",
        rate_scale=-1.0,
        usage_role="pistol_unequip_reversed_seq",
    ),
)


# =============================================================================
# 2. Pure Python Validation, Disk Audit & Deterministic Batch Planning
# =============================================================================


def _log(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log(f"[LyraGunCombatRetarget] {msg}")
    else:
        print(f"[LyraGunCombatRetarget] {msg}")


def _warn(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log_warning(f"[LyraGunCombatRetarget] {msg}")
    else:
        print(f"[LyraGunCombatRetarget][WARN] {msg}", file=sys.stderr)


def normalize_ue_package_path(path: str) -> str:
    clean = str(path or "").strip()
    if "." in clean.rsplit("/", 1)[-1]:
        clean = clean.rsplit(".", 1)[0]
    return clean.rstrip("/")


def ue_package_to_disk_path(ue_pkg: str, *, content_dir: Path = CONTENT_DIR) -> Path:
    norm = normalize_ue_package_path(ue_pkg)
    if norm.startswith("/Game/"):
        rel = norm[len("/Game/") :]
    else:
        rel = norm.lstrip("/")
    return content_dir / f"{rel}.uasset"


def contains_forbidden_melee_token(text: str) -> str | None:
    low = text.lower()
    for token in FORBIDDEN_MELEE_TOKENS:
        if token in low:
            return token
    return None


def validate_manifest(
    entries: Sequence[GunCombatClipSpec] = GUN_COMBAT_MANIFEST,
    *,
    derived_unequips: Sequence[DerivedUnequipSpec] = DERIVED_UNEQUIP_SEQUENCES,
    content_dir: Path = CONTENT_DIR,
    check_source_files_exist: bool = True,
) -> dict[str, Any]:
    """Validates manifest schema, strict melee exclusion, uniqueness, and on-disk source assets."""
    errors: list[str] = []
    seen_sources: set[str] = set()
    seen_targets: set[str] = set()
    category_counts: Counter[str] = Counter()

    if not entries:
        errors.append("GUN_COMBAT_MANIFEST is empty")

    for spec in entries:
        if spec.category not in CATEGORIES:
            errors.append(f"Invalid category '{spec.category}' on {spec.source_ue_path}")
        category_counts[spec.category] += 1

        if spec.asset_class not in VALID_ASSET_CLASSES:
            errors.append(f"Invalid asset_class '{spec.asset_class}' on {spec.source_ue_path}")

        if spec.retargeter_profile not in RETARGETER_PROFILES:
            errors.append(f"Unknown retargeter_profile '{spec.retargeter_profile}' on {spec.source_ue_path}")

        for label, val in (
            ("source_ue_path", spec.source_ue_path),
            ("target_ue_path", spec.target_ue_path),
            ("usage_role", spec.usage_role),
        ):
            bad_tok = contains_forbidden_melee_token(val)
            if bad_tok is not None:
                errors.append(f"Forbidden melee/brawl token '{bad_tok}' in {label}: {val}")

        if not spec.source_ue_path.startswith("/Game/"):
            errors.append(f"source_ue_path must start with /Game/: {spec.source_ue_path}")
        if not spec.target_ue_path.startswith("/Game/Animation/MetaHuman/Retargeted/"):
            errors.append(
                f"target_ue_path must be under /Game/Animation/MetaHuman/Retargeted/: {spec.target_ue_path}"
            )
        if not spec.target_name.startswith("MH_"):
            errors.append(f"target asset name must start with MH_: {spec.target_ue_path}")

        if spec.source_ue_path in seen_sources:
            errors.append(f"Duplicate source_ue_path: {spec.source_ue_path}")
        seen_sources.add(spec.source_ue_path)

        if spec.target_ue_path in seen_targets:
            errors.append(f"Duplicate target_ue_path: {spec.target_ue_path}")
        seen_targets.add(spec.target_ue_path)

        if check_source_files_exist:
            src_disk = ue_package_to_disk_path(spec.source_ue_path, content_dir=content_dir)
            if not src_disk.is_file():
                errors.append(f"Missing source .uasset on disk: {src_disk} ({spec.source_ue_path})")

    for cat in CATEGORIES:
        if category_counts[cat] == 0:
            errors.append(f"Required category '{cat}' has 0 manifest entries")

    for dspec in derived_unequips:
        if dspec.category not in CATEGORIES:
            errors.append(f"Invalid derived unequip category '{dspec.category}'")
        if dspec.rate_scale >= 0.0:
            errors.append(f"Derived unequip {dspec.target_ue_path} must use negative rate_scale")
        for val in (dspec.source_retargeted_ue_path, dspec.target_ue_path, dspec.usage_role):
            bad_tok = contains_forbidden_melee_token(val)
            if bad_tok is not None:
                errors.append(f"Forbidden token '{bad_tok}' in derived unequip: {val}")
        if dspec.source_retargeted_ue_path not in seen_targets:
            errors.append(
                f"Derived unequip source {dspec.source_retargeted_ue_path} is not in GUN_COMBAT_MANIFEST targets"
            )
        if dspec.target_ue_path in seen_targets:
            errors.append(f"Derived unequip target collides with manifest target: {dspec.target_ue_path}")
        seen_targets.add(dspec.target_ue_path)

    return {
        "valid": len(errors) == 0,
        "total_manifest_entries": len(entries),
        "total_derived_unequips": len(derived_unequips),
        "by_category": {cat: category_counts[cat] for cat in CATEGORIES},
        "errors": errors,
    }


def audit_manifest_disk_status(
    entries: Sequence[GunCombatClipSpec] = GUN_COMBAT_MANIFEST,
    *,
    content_dir: Path = CONTENT_DIR,
) -> dict[str, Any]:
    """Audits every manifest entry against Content/ on disk without needing Unreal Engine."""
    already_retargeted: list[GunCombatClipSpec] = []
    pending_retarget: list[GunCombatClipSpec] = []
    missing_sources: list[GunCombatClipSpec] = []

    by_category: dict[str, dict[str, int]] = {
        cat: {"already_retargeted": 0, "pending_retarget": 0, "total": 0} for cat in CATEGORIES
    }
    pending_by_class: Counter[str] = Counter()
    pending_by_profile: Counter[str] = Counter()

    for spec in entries:
        src_disk = ue_package_to_disk_path(spec.source_ue_path, content_dir=content_dir)
        dst_disk = ue_package_to_disk_path(spec.target_ue_path, content_dir=content_dir)
        if not src_disk.is_file():
            missing_sources.append(spec)
        by_category[spec.category]["total"] += 1
        if dst_disk.is_file():
            already_retargeted.append(spec)
            by_category[spec.category]["already_retargeted"] += 1
        else:
            pending_retarget.append(spec)
            by_category[spec.category]["pending_retarget"] += 1
            pending_by_class[spec.asset_class] += 1
            pending_by_profile[spec.retargeter_profile] += 1

    return {
        "total_manifest_entries": len(entries),
        "already_retargeted_count": len(already_retargeted),
        "pending_retarget_count": len(pending_retarget),
        "missing_source_count": len(missing_sources),
        "by_category": by_category,
        "pending_by_asset_class": dict(sorted(pending_by_class.items())),
        "pending_by_profile": dict(sorted(pending_by_profile.items())),
        "pending_targets": [s.target_ue_path for s in pending_retarget],
    }


def plan_retarget_batches(
    entries: Sequence[GunCombatClipSpec] = GUN_COMBAT_MANIFEST,
    *,
    overwrite: bool = False,
    categories: Iterable[str] | None = None,
    asset_classes: Iterable[str] | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
    content_dir: Path = CONTENT_DIR,
    existing_target_checker: Any = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Groups pending retarget specs deterministically by (profile, asset_class, target_dir)."""
    cat_filter = set(categories) if categories else None
    cls_filter = set(asset_classes) if asset_classes else None
    effective_batch_size = max(1, int(batch_size or DEFAULT_BATCH_SIZE))

    selected: list[GunCombatClipSpec] = []
    skipped_existing = 0
    filtered_out = 0

    for spec in entries:
        if cat_filter is not None and spec.category not in cat_filter:
            filtered_out += 1
            continue
        if cls_filter is not None and spec.asset_class not in cls_filter:
            filtered_out += 1
            continue

        if existing_target_checker is not None:
            target_exists = bool(existing_target_checker(spec.target_ue_path))
        else:
            target_exists = ue_package_to_disk_path(spec.target_ue_path, content_dir=content_dir).is_file()

        if target_exists and not overwrite:
            skipped_existing += 1
            continue
        selected.append(spec)

    # Process AnimSequences first so any AnimMontage/AimOffset/BlendSpace retarget sees them.
    class_order = {
        "AnimSequence": 0,
        "AimOffsetBlendSpace": 1,
        "BlendSpace": 2,
        "AnimMontage": 3,
    }
    grouped: dict[tuple[str, str, str], list[GunCombatClipSpec]] = {}
    for spec in selected:
        key = (spec.retargeter_profile, spec.asset_class, spec.target_dir)
        grouped.setdefault(key, []).append(spec)

    batches: list[dict[str, Any]] = []
    for key in sorted(grouped.keys(), key=lambda k: (class_order.get(k[1], 99), k[0], k[2])):
        profile_key, asset_class, target_dir = key
        items = sorted(grouped[key], key=lambda s: s.source_ue_path)
        for i in range(0, len(items), effective_batch_size):
            chunk = items[i : i + effective_batch_size]
            batches.append(
                {
                    "retargeter_profile": profile_key,
                    "asset_class": asset_class,
                    "target_dir": target_dir,
                    "specs": chunk,
                }
            )

    summary = {
        "queued_count": len(selected),
        "skipped_existing": skipped_existing,
        "filtered_out": filtered_out,
        "batch_count": len(batches),
        "batch_size": effective_batch_size,
    }
    return batches, summary


# =============================================================================
# 3. Live UE 5.8 Editor Python Batch Retargeting Execution
# =============================================================================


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
    if not HAS_UNREAL:
        return
    if not unreal.EditorAssetLibrary.does_directory_exist(ue_dir):
        unreal.EditorAssetLibrary.make_directory(ue_dir)


def _resolve_first_mesh_ue(candidates: Sequence[str]) -> tuple[Any, str]:
    for cand in candidates:
        obj = _ue_load_asset(cand)
        if obj is not None:
            return obj, cand
    return None, ""


def _resolve_retargeter_for_profile_ue(
    profile_key: str,
    target_body_mesh: Any,
) -> tuple[Any, Any, str, str]:
    """Loads or builds the canonical 18-chain IK Rig + IK Retargeter matching build_metahuman_retarget_and_rig.py."""
    profile = RETARGETER_PROFILES[profile_key]
    src_mesh, src_mesh_path = _resolve_first_mesh_ue(profile["mesh_candidates"])
    if src_mesh is None:
        return None, None, "", ""

    rtg_path = profile["retargeter_path"]
    rtg_obj = _ue_load_asset(rtg_path)
    if rtg_obj is not None:
        return src_mesh, rtg_obj, src_mesh_path, rtg_path

    # Lazily reuse canonical 18-chain IK Rig & Retargeter builders from build_metahuman_retarget_and_rig.py.
    import build_metahuman_retarget_and_rig as bmr  # noqa: WPS433

    src_rig = bmr.build_ik_rig_ue(profile["ik_rig_name"], src_mesh)
    tgt_rig = bmr.build_ik_rig_ue(TARGET_IK_RIG_NAME, target_body_mesh)
    if src_rig is None or tgt_rig is None:
        return src_mesh, None, src_mesh_path, ""

    rtg_obj = bmr.build_ik_retargeter_ue(
        src_rig,
        tgt_rig,
        retargeter_name=profile["retargeter_name"],
        source_mesh=src_mesh,
        target_mesh=target_body_mesh,
    )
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
        # UE 5.8.4 exact C++ signature (IKRetargetBatchOperation.h:206):
        # (Assets, SourceMesh, TargetMesh, Retargeter, Search, Replace, Prefix, Suffix,
        #  TargetPath, bUseSourcePath, bIncludeReferencedAssets, bOverwriteExistingFiles)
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


def _synthesize_unequip_sequences_ue(
    derived_specs: Sequence[DerivedUnequipSpec] = DERIVED_UNEQUIP_SEQUENCES,
    *,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Creates reversed-playrate MH_MM_{Rifle,Pistol}_Unequip AnimSequences from retargeted Equip clips."""
    summary: dict[str, Any] = {"created": [], "skipped_existing": [], "missing_source": [], "errors": []}
    if not HAS_UNREAL:
        return summary

    for dspec in derived_specs:
        dst_pkg = normalize_ue_package_path(dspec.target_ue_path)
        src_pkg = normalize_ue_package_path(dspec.source_retargeted_ue_path)
        if _ue_asset_exists(dst_pkg) and not overwrite:
            summary["skipped_existing"].append(dst_pkg)
            continue
        if not _ue_asset_exists(src_pkg):
            summary["missing_source"].append(src_pkg)
            continue
        try:
            if _ue_asset_exists(dst_pkg) and overwrite:
                unreal.EditorAssetLibrary.delete_asset(dst_pkg)
            ok = unreal.EditorAssetLibrary.duplicate_asset(src_pkg, dst_pkg)
            if not ok:
                summary["errors"].append(f"duplicate_asset failed: {src_pkg} -> {dst_pkg}")
                continue
            dup_seq = _ue_load_asset(dst_pkg)
            if dup_seq is not None:
                dup_seq.set_editor_property("rate_scale", float(dspec.rate_scale))
                unreal.EditorAssetLibrary.save_loaded_asset(dup_seq, only_if_is_dirty=False)
                summary["created"].append(dst_pkg)
        except Exception as exc:
            summary["errors"].append(f"{dst_pkg}: {exc}")
    return summary


def run_retarget_expansion(
    *,
    entries: Sequence[GunCombatClipSpec] = GUN_COMBAT_MANIFEST,
    overwrite: bool = False,
    dry_run: bool = False,
    categories: Iterable[str] | None = None,
    asset_classes: Iterable[str] | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
    synthesize_unequip: bool = True,
    content_dir: Path = CONTENT_DIR,
) -> dict[str, Any]:
    """Executes (or previews in dry-run/offline mode) the idempotent Lyra gun-combat retarget batch."""
    validation = validate_manifest(entries, content_dir=content_dir, check_source_files_exist=True)
    disk_audit = audit_manifest_disk_status(entries, content_dir=content_dir)

    existing_checker = _ue_asset_exists if HAS_UNREAL else None
    batches, plan_summary = plan_retarget_batches(
        entries,
        overwrite=overwrite,
        categories=categories,
        asset_classes=asset_classes,
        batch_size=batch_size,
        content_dir=content_dir,
        existing_target_checker=existing_checker,
    )

    report: dict[str, Any] = {
        "schema": "spacegame_lyra_gun_combat_expansion_v1",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "ue5_editor_python" if (HAS_UNREAL and not dry_run) else "dry_run",
        "overwrite": bool(overwrite),
        "validation": validation,
        "disk_audit": disk_audit,
        "plan": plan_summary,
        "retargeted_count": 0,
        "retargeted_assets": [],
        "skipped_existing": plan_summary["skipped_existing"],
        "errors": [],
        "derived_unequip_sequences": {},
    }

    if not validation["valid"]:
        report["errors"].extend(validation["errors"])
        return report

    if dry_run or not HAS_UNREAL:
        _log(
            f"[Dry-Run] total={len(entries)}, already_retargeted={disk_audit['already_retargeted_count']}, "
            f"queued={plan_summary['queued_count']} across {plan_summary['batch_count']} batch(es)."
        )
        return report

    # Ensure AssetRegistry has indexed all RawClips, Mannequin Anims, Retargeting, and MetaHumans.
    asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
    if hasattr(asset_registry, "scan_paths_synchronous"):
        try:
            asset_registry.scan_paths_synchronous(
                [
                    RAW_LYRA_COMBAT_ROOT,
                    RAW_LYRA_WALK_ROOT,
                    MANNEQUIN_ANIMS_ROOT,
                    RETARGETED_COMBAT_ROOT,
                    RETARGETED_WALK_ROOT,
                    IK_RIG_FOLDER,
                    "/Game/Characters/Heroes/Mannequin",
                    "/Game/Characters/Mannequins",
                    "/Game/MetaHumans",
                ],
                True,
            )
        except Exception as exc:
            _warn(f"AssetRegistry scan_paths_synchronous notice: {exc}")

    tgt_mesh, tgt_mesh_path = _resolve_first_mesh_ue(TARGET_METAHUMAN_MESH_CANDIDATES)
    if tgt_mesh is None:
        err = f"Unable to resolve target MetaHuman body mesh from {TARGET_METAHUMAN_MESH_CANDIDATES}"
        _warn(err)
        report["errors"].append(err)
        return report

    batch_cls = getattr(unreal, "IKRetargetBatchOperation", None)
    if batch_cls is None or not hasattr(batch_cls, "duplicate_and_retarget"):
        err = "unreal.IKRetargetBatchOperation.duplicate_and_retarget unavailable in this UE build"
        _warn(err)
        report["errors"].append(err)
        return report

    profile_cache: dict[str, tuple[Any, Any, str, str]] = {}

    def _run_chunk_isolated(
        chunk_items: list[tuple[GunCombatClipSpec, Any, bool]],
        src_mesh_obj: Any,
        rtg_obj: Any,
        target_dir: str,
    ) -> list[tuple[GunCombatClipSpec, Any, bool]]:
        if not chunk_items:
            return []
        asset_datas = [item[1] for item in chunk_items]
        try:
            _call_duplicate_and_retarget_ue(
                batch_cls,
                asset_datas,
                src_mesh_obj,
                tgt_mesh,
                rtg_obj,
                target_dir,
                overwrite=overwrite,
            )
            return chunk_items
        except Exception as exc:
            if len(chunk_items) == 1:
                bad_spec = chunk_items[0][0]
                _warn(f"Retarget failed for {bad_spec.source_ue_path}: {exc}")
                report["errors"].append({"clip": bad_spec.source_ue_path, "error": str(exc)})
                return []
            mid = len(chunk_items) // 2
            _warn(
                f"Chunk ({len(chunk_items)} assets) threw '{exc}'; bisecting ({mid} + {len(chunk_items) - mid})."
            )
            return _run_chunk_isolated(chunk_items[:mid], src_mesh_obj, rtg_obj, target_dir) + _run_chunk_isolated(
                chunk_items[mid:], src_mesh_obj, rtg_obj, target_dir
            )

    for batch in batches:
        profile_key = batch["retargeter_profile"]
        target_dir = batch["target_dir"]
        specs: list[GunCombatClipSpec] = batch["specs"]
        _ue_ensure_directory(target_dir)

        if profile_key not in profile_cache:
            profile_cache[profile_key] = _resolve_retargeter_for_profile_ue(profile_key, tgt_mesh)
        src_mesh, rtg_obj, src_mesh_path, rtg_path = profile_cache[profile_key]
        if src_mesh is None or rtg_obj is None:
            err = f"Profile '{profile_key}' missing source mesh ({src_mesh_path}) or retargeter ({rtg_path})"
            _warn(err)
            report["errors"].append(err)
            continue

        resolved_chunk: list[tuple[GunCombatClipSpec, Any, bool]] = []
        for spec in specs:
            src_pkg = normalize_ue_package_path(spec.source_ue_path)
            adata = asset_registry.get_asset_by_object_path(f"{src_pkg}.{spec.source_name}")
            if adata is None or not adata.is_valid():
                loaded = _ue_load_asset(src_pkg)
                if loaded is None:
                    report["errors"].append({"clip": src_pkg, "error": "Source asset failed to load"})
                    continue
                adata = unreal.AssetRegistryHelpers.create_asset_data(loaded)

            src_root_motion = False
            if spec.asset_class == "AnimSequence":
                src_obj = _ue_load_asset(src_pkg)
                if src_obj is not None:
                    try:
                        src_root_motion = bool(src_obj.get_editor_property("enable_root_motion"))
                    except Exception:
                        src_root_motion = False
            resolved_chunk.append((spec, adata, src_root_motion))

        completed = _run_chunk_isolated(resolved_chunk, src_mesh, rtg_obj, target_dir)
        for spec, _adata, src_root_motion in completed:
            dst_pkg = normalize_ue_package_path(spec.target_ue_path)
            dst_obj = _ue_load_asset(dst_pkg)
            if dst_obj is not None:
                if spec.asset_class == "AnimSequence" and src_root_motion:
                    try:
                        dst_obj.set_editor_property("enable_root_motion", True)
                    except Exception:
                        pass
                try:
                    unreal.EditorAssetLibrary.save_loaded_asset(dst_obj, only_if_is_dirty=False)
                except Exception as save_exc:
                    _warn(f"Save notice on {dst_pkg}: {save_exc}")
                report["retargeted_count"] += 1
                report["retargeted_assets"].append(dst_pkg)
            else:
                report["errors"].append(
                    {"clip": spec.source_ue_path, "error": f"Expected output not found at {dst_pkg}"}
                )

    if synthesize_unequip:
        report["derived_unequip_sequences"] = _synthesize_unequip_sequences_ue(overwrite=overwrite)

    _log(
        f"[Done] retargeted={report['retargeted_count']}, skipped_existing={report['skipped_existing']}, "
        f"errors={len(report['errors'])}, target_mesh={tgt_mesh_path}"
    )
    return report


# =============================================================================
# 4. CLI Entrypoint
# =============================================================================


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Idempotent UE 5.8 batch retargeter for SpaceGame's Lyra Gun Combat Animation Expansion."
    )
    parser.add_argument(
        "--offline-validate",
        action="store_true",
        help="Validate manifest schema, melee exclusion, and on-disk source paths without UE.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview pending vs already-retargeted counts without modifying assets.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Force re-retargeting of already existing MH_* outputs.",
    )
    parser.add_argument(
        "--category",
        action="append",
        choices=CATEGORIES,
        help="Optional category filter (may be specified multiple times).",
    )
    parser.add_argument(
        "--asset-class",
        action="append",
        choices=sorted(VALID_ASSET_CLASSES),
        help="Optional asset class filter (may be specified multiple times).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=int(os.environ.get("SPACEGAME_RETARGET_BATCH_SIZE", str(DEFAULT_BATCH_SIZE))),
        help=f"Assets per IKRetargetBatchOperation chunk (default: {DEFAULT_BATCH_SIZE}).",
    )
    parser.add_argument(
        "--no-synthesize-unequip",
        action="store_true",
        help="Skip creating reversed-playrate MH_MM_{Rifle,Pistol}_Unequip sequences.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional JSON report output path.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)

    if args.offline_validate:
        validation = validate_manifest(GUN_COMBAT_MANIFEST, check_source_files_exist=True)
        audit = audit_manifest_disk_status(GUN_COMBAT_MANIFEST)
        if not validation["valid"]:
            for err in validation["errors"]:
                print(f"[Spec Validation] FAIL: {err}", file=sys.stderr)
            return 1
        print(
            f"[Spec Validation] PASS: {validation['total_manifest_entries']} gun-combat assets verified "
            f"(0 melee/brawl clips; already_retargeted={audit['already_retargeted_count']}, "
            f"pending_retarget={audit['pending_retarget_count']}, "
            f"derived_unequips={validation['total_derived_unequips']})."
        )
        for cat in CATEGORIES:
            c = audit["by_category"][cat]
            print(
                f"  - {cat:24s}: already={c['already_retargeted']:3d}  "
                f"pending={c['pending_retarget']:3d}  total={c['total']:3d}"
            )
        return 0

    report = run_retarget_expansion(
        overwrite=args.overwrite,
        dry_run=args.dry_run,
        categories=args.category,
        asset_classes=args.asset_class,
        batch_size=args.batch_size,
        synthesize_unequip=not args.no_synthesize_unequip,
    )

    out_path = args.json_out or (DEFAULT_REPORT_PATH if (HAS_UNREAL and not args.dry_run) else None)
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        _log(f"Wrote report to {out_path}")

    if HAS_UNREAL:
        unreal.log("[script] done")
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
