#!/usr/bin/env python3
"""
SpaceGame — Zero-Manual-Click Post-Download GASP Database Populator & AnimBP Wirer
==================================================================================
One-command UE 5.8.4 Linux Editor Python script that runs right after staging Epic Fab's
`Game Animation Sample` (500+ clips), `Lyra Starter Game`, and optional Mixamo clips to wire:

  Stage 1 — Smart Bucketing & Population of All 11 Canonical `UPoseSearchDatabase`s:
    Deterministically classifies retargeted (and raw fallback) `AnimSequence`s from GASP UEFN,
    Lyra Starter Game, and Mixamo into SpaceGame's 11 manifest-canonical databases:
      - `PSD_Unarmed_WalkRelaxed`    (alias: `PSD_Locomotion_RelaxedWalk`)  -> `PSS_SpaceMetaHuman_Locomotion`
      - `PSD_Unarmed_WalkBrisk`      (alias: `PSD_Locomotion_BriskWalk`)    -> `PSS_SpaceMetaHuman_Locomotion`
      - `PSD_Unarmed_JogSprint`      (alias: `PSD_Locomotion_Jog`)          -> `PSS_SpaceMetaHuman_Locomotion`
      - `PSD_Carry_CargoCrate`                                              -> `PSS_SpaceMetaHuman_Carry`
      - `PSD_Seated_CivilianSocial`  (alias: `PSD_Social_Drink`)            -> `PSS_SpaceMetaHuman_Seated`
      - `PSD_Seated_ShipCrew`        (alias: `PSD_Seated_Pilot`)            -> `PSS_SpaceMetaHuman_Seated`
      - `PSD_Armed_Rifle_LowReady`                                          -> `PSS_SpaceMetaHuman_Combat`
      - `PSD_Armed_Rifle_ADS`                                               -> `PSS_SpaceMetaHuman_Combat`
      - `PSD_Combat_CoverLow`                                               -> `PSS_SpaceMetaHuman_Combat`
      - `PSD_Combat_CoverHigh`                                              -> `PSS_SpaceMetaHuman_Combat`
      - `PSD_Combat_UnarmedCQC`                                             -> `PSS_SpaceMetaHuman_Combat`
    Idempotently attaches sequences via runtime-probed UE 5.8 PoseSearch Python APIs, verifies
    `UPoseSearchSchema` binding, and saves every updated database.

  Stage 2 — Wire & Compile `ABP_SpaceMetaHuman_Body` & `ABP_SpaceMetaHuman_Face`:
    - Verifies/reparents `ABP_SpaceMetaHuman_Body` to `/Script/SpaceGame.SpaceAnimInstance`.
    - Probes UE 5.8 Python AnimGraph APIs (`BlueprintEditorLibrary`, `AnimationBlueprintLibrary`,
      `EdGraph`, `AnimGraphNode_*`, `K2Node_*`) to populate the Body graph
      (`MotionMatching`/`SequencePlayer` -> `DefaultSlot` -> upper-body combat/action slots ->
      `ControlRig` (`CR_SpaceMetaHuman_FBIK`) -> `Root`) and Face graph (`CopyPoseFromMesh` ->
      `RigLogic` + `PA_MH_Mood_*` -> `Root`) without crashing if UE 5.8 Python keeps specific
      AnimGraph node factories C++-only.
    - Compiles both AnimBPs and verifies compiled `AnimNode_*` count (`>= 2` threshold required
      by `SpaceMetaHuman.cpp`'s `HasPopulatedAnimGraph()`).

  Stage 3 — Post-Wire Verification Report:
    Writes deterministic JSON report `Saved/Reports/gasp_populate_animbp_report.json` and emits
    the canonical `[script] done` sentinel.

Usage:
  Offline validation / dry-run (macOS / CI, zero `unreal` dependency):
    python3 Tools/unreal/populate_gasp_databases_and_animbp.py --offline-validate
    python3 Tools/unreal/populate_gasp_databases_and_animbp.py --dry-run --out Saved/Reports/gasp_populate_animbp_report.json

  Live UE 5.8.4 Linux headless Editor Python (`Tools/cloud_ue.py script`):
    UnrealEditor-Cmd SpaceGame.uproject -run=pythonscript \
      -script=Tools/unreal/populate_gasp_databases_and_animbp.py -NullRHI -Unattended
"""

from __future__ import annotations

import argparse
import json
import os
import re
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
MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
COMBAT_SPEC_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"
CAST_JSON_PATH = REPO_ROOT / "Content" / "MetaHumans" / "cast.json"
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "gasp_populate_animbp_report.json"

# Canonical UE 5.8.4 folders & asset paths
POSE_SEARCH_SCHEMA_FOLDER = "/Game/Animation/GASP/MotionMatching"
POSE_SEARCH_DB_FOLDER = "/Game/Animation/GASP/Databases"
CHOOSER_TABLE_PATH = "/Game/Animation/GASP/Choosers/CHT_SpaceMetaHuman_PoseSearch"
CONTROL_RIG_FBIK_PATH = "/Game/Animation/ControlRig/CR_SpaceMetaHuman_FBIK"
BODY_ANIM_BP_PATH = "/Game/Animation/Blueprints/ABP_SpaceMetaHuman_Body"
FACE_ANIM_BP_PATH = "/Game/Animation/Blueprints/ABP_SpaceMetaHuman_Face"
SPACE_ANIM_INSTANCE_CLASS_PATH = "/Script/SpaceGame.SpaceAnimInstance"

RETARGETED_CLIP_ROOT = "/Game/Animation/MetaHuman/Retargeted"
RAW_CLIPS_ROOT = "/Game/Animation/GASP/RawClips"
SECONDARY_ANIM_ROOTS: tuple[str, ...] = (
    "/Game/Animation/MetaHuman/Combat",
    "/Game/Animation/MetaHuman/Locomotion",
)
CLIP_SCAN_ROOTS: tuple[str, ...] = (
    RETARGETED_CLIP_ROOT,
    RAW_CLIPS_ROOT,
    *SECONDARY_ANIM_ROOTS,
)

# Exact 11 manifest-canonical UPoseSearchDatabases and their 4 UPoseSearchSchemas
CANONICAL_DATABASE_TO_SCHEMA: dict[str, str] = {
    "PSD_Unarmed_WalkRelaxed": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Unarmed_WalkBrisk": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Unarmed_JogSprint": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Locomotion",
    "PSD_Carry_CargoCrate": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
    "PSD_Seated_CivilianSocial": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Seated",
    "PSD_Seated_ShipCrew": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Seated",
    "PSD_Armed_Rifle_LowReady": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "PSD_Armed_Rifle_ADS": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_CoverLow": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_CoverHigh": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "PSD_Combat_UnarmedCQC": "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
}

CANONICAL_DATABASE_ORDER: tuple[str, ...] = tuple(CANONICAL_DATABASE_TO_SCHEMA.keys())

# Friendly shorthand aliases -> manifest-canonical database names
DATABASE_ALIASES: dict[str, str] = {
    "PSD_Locomotion_RelaxedWalk": "PSD_Unarmed_WalkRelaxed",
    "PSD_Locomotion_BriskWalk": "PSD_Unarmed_WalkBrisk",
    "PSD_Locomotion_Jog": "PSD_Unarmed_JogSprint",
    "PSD_Social_Drink": "PSD_Seated_CivilianSocial",
    "PSD_Seated_Pilot": "PSD_Seated_ShipCrew",
}

REQUIRED_SCHEMAS: tuple[str, ...] = (
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Locomotion",
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Carry",
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Combat",
    "/Game/Animation/GASP/MotionMatching/PSS_SpaceMetaHuman_Seated",
)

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

FACE_MOOD_POSE_ASSETS: tuple[str, ...] = (
    "/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_Neutral",
    "/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_Cheerful",
    "/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_Defensive",
    "/Game/Animation/MetaHuman/FacialMoods/PA_MH_Mood_Angry",
)

# Minimum compiled AnimNode_* count required by SpaceMetaHuman.cpp::HasPopulatedAnimGraph()
MIN_COMPILED_ANIM_NODES = 2

# Deterministic caps for steady/tactical fallback backfill on the 3 specialized databases so
# ALL 11/11 canonical UPoseSearchDatabases are 100% populated & KD-tree indexed on metahuman_base_skel!
CARRY_FALLBACK_CAP = 40
SEATED_SHIPCREW_FALLBACK_CAP = 30
COVER_HIGH_FALLBACK_CAP = 60

_FALLBACK_EXCLUDE_ADDITIVE_TOKENS: frozenset[str] = frozenset({"add", "additive", "overridepose", "ao", "aimoffset"})
_FALLBACK_EXCLUDE_FAST_TOKENS: frozenset[str] = frozenset(
    {
        "sprint",
        "sprinting",
        "run",
        "running",
        "jog",
        "jogging",
        "dash",
        "jump",
        "jumping",
        "fall",
        "falling",
        "land",
        "landing",
        "vault",
        "mantle",
        "hurdle",
        "climb",
        "traversal",
        "traverse",
        "parkour",
        "slide",
        "ragdoll",
        "getup",
        "tackle",
    }
)

# ---------------------------------------------------------------------------
# Token dictionaries for pure-Python deterministic clip -> database routing
# ---------------------------------------------------------------------------

_CQC_TOKENS: frozenset[str] = frozenset(
    {
        "cqc",
        "melee",
        "punch",
        "jab",
        "hook",
        "uppercut",
        "kick",
        "parry",
        "grapple",
        "shove",
        "takedown",
        "brawl",
        "boxing",
        "martial",
        "handtohand",
        "dodge",
        "elbow",
    }
)
_CQC_PHRASES: tuple[str, ...] = (
    "hand_to_hand",
    "unarmed_combat",
    "unarmed_fight",
    "unarmed_guard",
    "block_guard",
    "block_melee",
    "fight_stance",
    "guard_strafe",
    "guard_idle",
    "slip_dodge",
    "cqc_slip",
    "cqc_cross",
    "melee_cross",
    "cross_punch",
    "cross_r",
    "cross_l",
    "hit_react",
)

_COVER_TOKENS: frozenset[str] = frozenset({"cover", "blindfire", "peek"})
_COVER_PHRASES: tuple[str, ...] = (
    "blind_fire",
    "low_cover",
    "high_cover",
    "cover_low",
    "cover_high",
    "corner_peek",
    "wall_peek",
    "peek_left",
    "peek_right",
    "peek_over",
    "popup_fire",
    "pop_up",
    "swap_shoulder",
)

_CROUCH_TOKENS: frozenset[str] = frozenset({"crouch", "crouched", "crouching", "crch", "kneel", "kneeling"})

_WEAPON_TOKENS: frozenset[str] = frozenset(
    {
        "rifle",
        "pistol",
        "carbine",
        "shotgun",
        "smg",
        "weapon",
        "weapons",
        "gun",
        "armed",
        "shooter",
        "blaster",
        "sidearm",
    }
)
_ADS_TOKENS: frozenset[str] = frozenset(
    {
        "ads",
        "aim",
        "aiming",
        "aimoffset",
        "ironsights",
        "ironsight",
        "sighted",
        "fire",
        "firing",
        "shoot",
        "shooting",
        "recoil",
        "burst",
    }
)
_ADS_PHRASES: tuple[str, ...] = (
    "aim_offset",
    "aim_down_sights",
    "iron_sights",
    "combat_strafe",
    "strafe_combat",
    "fire_recoil",
    "ads_strafe",
    "ads_walk",
    "ads_idle",
)
_LOW_READY_TOKENS: frozenset[str] = frozenset(
    {"lowready", "patrol", "hip", "hipfire", "holster", "equip", "unequip", "relaxed", "ready"}
)
_LOW_READY_PHRASES: tuple[str, ...] = ("low_ready", "hip_fire", "rifle_low", "pistol_low", "weapon_equip")

_CARRY_TOKENS: frozenset[str] = frozenset(
    {"carry", "carrying", "crate", "crates", "cargo", "box", "boxes", "haul", "hauling", "tray", "heavybox"}
)
_CARRY_PHRASES: tuple[str, ...] = (
    "carry_box",
    "carry_crate",
    "cargo_crate",
    "pick_up_box",
    "pickup_box",
    "pickup_crate",
    "drop_crate",
    "two_hand_carry",
    "twohand_carry",
    "hold_box",
    "hold_crate",
)

_SHIP_CREW_TOKENS: frozenset[str] = frozenset(
    {
        "pilot",
        "copilot",
        "helm",
        "hotas",
        "yoke",
        "throttle",
        "cockpit",
        "turret",
        "gunner",
        "shipcrew",
        "bunk",
        "sleep",
        "sleeping",
        "supine",
        "berth",
        "medbay",
        "bridge",
    }
)
_SHIP_CREW_PHRASES: tuple[str, ...] = (
    "ship_crew",
    "pilot_seat",
    "turret_chair",
    "turret_seat",
    "engineering_chair",
    "engineer_seat",
    "lie_bunk",
    "bunk_sleep",
    "bunk_lie",
    "seated_pilot",
    "seated_engineer",
)

_SOCIAL_SEATED_TOKENS: frozenset[str] = frozenset(
    {
        "sit",
        "sitting",
        "seated",
        "booth",
        "stool",
        "barstool",
        "bench",
        "chair",
        "cushion",
        "lounge",
        "sofa",
        "bar",
        "diner",
        "drink",
        "drinking",
        "sip",
        "sipping",
        "glass",
        "mug",
        "cup",
        "coffee",
        "cocktail",
        "eat",
        "eating",
        "dine",
        "dining",
        "bowl",
        "social",
        "talk",
        "talking",
        "chat",
        "chatting",
        "convo",
        "conversation",
        "laugh",
        "laughing",
        "cheerful",
        "argue",
        "arguing",
        "bartender",
        "wave",
        "waving",
        "nod",
        "nodding",
        "gesture",
    }
)
_SOCIAL_SEATED_PHRASES: tuple[str, ...] = (
    "hold_drink",
    "drink_glass",
    "bar_stool",
    "diner_booth",
    "sitting_talking",
    "sitting_idle",
    "sitting_drinking",
)

_JOG_RUN_TOKENS: frozenset[str] = frozenset(
    {
        "jog",
        "jogging",
        "run",
        "running",
        "sprint",
        "sprinting",
        "dash",
        "dashing",
        "jump",
        "jumping",
        "fall",
        "falling",
        "land",
        "landing",
        "vault",
        "mantle",
        "hurdle",
        "traversal",
        "traverse",
        "parkour",
        "slide",
    }
)

_BRISK_WALK_TOKENS: frozenset[str] = frozenset({"brisk", "fast", "hurry", "march", "stride", "powerwalk", "purposeful"})
_RELAXED_WALK_TOKENS: frozenset[str] = frozenset({"relaxed", "slow", "stroll", "saunter", "casual", "leisure", "calm"})
_WALK_LOCO_TOKENS: frozenset[str] = frozenset(
    {"walk", "walking", "idle", "turn", "turninplace", "pivot", "pivots", "start", "stop", "loop", "strafe", "stand", "standing"}
)
_INTERACT_STANDING_TOKENS: frozenset[str] = frozenset(
    {"interact", "panel", "keypad", "console", "terminal", "kiosk", "button", "typing", "type", "workbench", "wrench", "repair", "operate"}
)

# Built-in golden probe set used by --offline-validate to prove all 11 databases classify cleanly
GOLDEN_OFFLINE_CLIP_PROBES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    # Real Epic Fab GASP UEFN locomotion clips
    ("M_Neutral_Walk_Loop_F", "Locomotion/Walk/M_Neutral_Walk_Loop_F", ("PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk")),
    ("M_Neutral_Walk_Slow_F", "Locomotion/Walk/M_Neutral_Walk_Slow_F", ("PSD_Unarmed_WalkRelaxed",)),
    ("M_Neutral_Walk_Fast_F", "Locomotion/Walk/M_Neutral_Walk_Fast_F", ("PSD_Unarmed_WalkBrisk",)),
    ("M_Neutral_Idle_Ready", "Locomotion/Walk/M_Neutral_Idle_Ready", ("PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk")),
    ("M_Neutral_Pivot_180", "Locomotion/Walk/M_Neutral_Pivot_180", ("PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk")),
    ("M_Neutral_Run_Start_L90", "Locomotion/Jog/M_Neutral_Run_Start_L90", ("PSD_Unarmed_JogSprint",)),
    ("M_Neutral_Sprint_Loop_F", "Locomotion/Jog/M_Neutral_Sprint_Loop_F", ("PSD_Unarmed_JogSprint",)),
    ("A_Jog_Fwd", "Locomotion/Jog/A_Jog_Fwd", ("PSD_Unarmed_JogSprint",)),
    ("MF_Walk_Fwd", "Locomotion/Walk/MF_Walk_Fwd", ("PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk")),
    ("M_Neutral_Crouch_Walk_F", "Combat/Cover/M_Neutral_Crouch_Walk_F", ("PSD_Combat_CoverLow",)),
    # Real Lyra Starter Game combat clips
    ("MM_Rifle_Jog_Fwd", "Combat/Rifle/MM_Rifle_Jog_Fwd", ("PSD_Armed_Rifle_LowReady",)),
    ("MM_Pistol_Idle", "Combat/Rifle/MM_Pistol_Idle", ("PSD_Armed_Rifle_LowReady",)),
    ("A_Rifle_LowReady_Walk", "Combat/Rifle/A_Rifle_LowReady_Walk", ("PSD_Armed_Rifle_LowReady",)),
    ("MM_Rifle_Fire", "Combat/Rifle/MM_Rifle_Fire", ("PSD_Armed_Rifle_ADS",)),
    ("A_Rifle_ADS_Strafe", "Combat/Rifle/A_Rifle_ADS_Strafe", ("PSD_Armed_Rifle_ADS",)),
    ("A_CoverLow_Idle_Peek", "Combat/Cover/A_CoverLow_Idle_Peek", ("PSD_Combat_CoverLow",)),
    ("A_CoverHigh_LeanPeek", "Combat/Cover/A_CoverHigh_LeanPeek", ("PSD_Combat_CoverHigh",)),
    ("A_CQC_Guard_Strafe", "Combat/CQC/A_CQC_Guard_Strafe", ("PSD_Combat_UnarmedCQC",)),
    ("MM_Melee_Jab_L", "Combat/CQC/MM_Melee_Jab_L", ("PSD_Combat_UnarmedCQC",)),
    ("MM_Unarmed_Walk_Fwd", "Locomotion/Walk/MM_Unarmed_Walk_Fwd", ("PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk")),
    # Mixamo / SpaceGame civilian carry, social, drinking, seated & ship crew clips
    ("Carry_Box_Walk_Fwd", "Carry/Carry_Box_Walk_Fwd", ("PSD_Carry_CargoCrate",)),
    ("Sitting_Talking", "Social/Sitting_Talking", ("PSD_Seated_CivilianSocial",)),
    ("Drinking_Idle", "Social/Drinking_Idle", ("PSD_Seated_CivilianSocial",)),
    ("Pilot_Seat_HOTAS_Idle", "ShipCrew/Pilot_Seat_HOTAS_Idle", ("PSD_Seated_ShipCrew",)),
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


def resolve_canonical_database_name(db_name: str) -> str:
    """Translates shorthand aliases (e.g. `PSD_Locomotion_RelaxedWalk`) to manifest-canonical names."""
    clean = str(db_name).strip().rsplit("/", 1)[-1].split(".", 1)[0]
    return DATABASE_ALIASES.get(clean, clean)


def _extract_tokens_and_snake(text: str) -> tuple[frozenset[str], str]:
    """Splits CamelCase, digits, slashes, and punctuation into lowercase tokens + `_`-padded snake."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    tokens = [tok for tok in re.split(r"[^a-z0-9]+", s.lower()) if tok]
    return frozenset(tokens), "_" + "_".join(tokens) + "_"


def _has_any_phrase(padded_snake: str, phrases: tuple[str, ...]) -> bool:
    return any(f"_{ph}_" in padded_snake for ph in phrases)


def is_single_frame_aim_offset_pose(clip_name: str, rel_path: str = "") -> bool:
    """
    Returns True for single-frame AimOffset additive pose clips (`*_AO_*`, `*_AO`, `AO_*`,
    `AimOffset`) which must be excluded from PoseSearch Motion Matching looping databases.
    """
    stem = _strip_object_suffix(clip_name).rsplit("/", 1)[-1]
    padded = f"_{stem.lower()}_"
    if "_ao_" in padded:
        return True
    stem_tokens, stem_snake = _extract_tokens_and_snake(stem)
    if "ao" in stem_tokens or "aimoffset" in stem_tokens or "_aim_offset_" in stem_snake:
        return True
    if rel_path:
        path_tokens, path_snake = _extract_tokens_and_snake(rel_path)
        if (
            "aimoffset" in path_tokens
            or "aimoffsets" in path_tokens
            or "_aim_offset_" in path_snake
            or "_aim_offsets_" in path_snake
        ):
            return True
    return False


def classify_clip_to_databases(clip_name: str, rel_path: str = "") -> list[str]:
    """
    Pure-Python deterministic classifier mapping a clip stem + relative UE/disk path
    (GASP UEFN, Lyra Starter Game, Mixamo, or retargeted `MH_*` clips) into 1 or more
    of SpaceGame's 11 manifest-canonical `UPoseSearchDatabase` names.

    Returns `[]` for single-frame `*_AO_*` AimOffset poses so Motion Matching databases
    only receive clean looping/transition clips.

    Order of priority prevents cross-contamination (e.g. `"unarmed"` never hits `"armed"`,
    `"M_Neutral_Crouch_Walk_F"` routes to `PSD_Combat_CoverLow` rather than standing walk,
    `"Sitting_Talking"` & `"Drinking_*"` route to `PSD_Seated_CivilianSocial`).
    """
    if is_single_frame_aim_offset_pose(clip_name, rel_path):
        return []

    stem = _strip_object_suffix(clip_name).rsplit("/", 1)[-1]
    # Strip retarget prefix `MH_` for clean stem token matching (keep original tokens too)
    stem_clean = stem[3:] if stem.lower().startswith("mh_") else stem
    stem_tokens, stem_snake = _extract_tokens_and_snake(stem_clean)
    path_tokens, path_snake = _extract_tokens_and_snake(rel_path)
    all_tokens = stem_tokens | path_tokens
    all_snake = stem_snake + path_snake[1:]

    is_explicit_unarmed = "unarmed" in stem_tokens or ("unarmed" in all_tokens and "cqc" not in all_tokens)

    # 1. Unarmed CQC / Melee (highest combat specificity)
    if (stem_tokens & _CQC_TOKENS) or _has_any_phrase(stem_snake, _CQC_PHRASES) or (
        ("cqc" in path_tokens or "melee" in path_tokens) and not (stem_tokens & _WEAPON_TOKENS)
    ):
        return ["PSD_Combat_UnarmedCQC"]

    # 2. Tactical Cover (Low vs High)
    has_cover = bool(stem_tokens & _COVER_TOKENS) or _has_any_phrase(stem_snake, _COVER_PHRASES) or (
        "cover" in path_tokens
    )
    has_crouch = bool(stem_tokens & _CROUCH_TOKENS)
    if has_cover:
        is_low = (
            "low" in stem_tokens
            or "coverlow" in stem_tokens
            or has_crouch
            or _has_any_phrase(all_snake, ("low_cover", "cover_low", "popup_fire", "pop_up"))
        )
        is_high = (
            "high" in stem_tokens
            or "coverhigh" in stem_tokens
            or "corner" in stem_tokens
            or "wall" in stem_tokens
            or "stand" in stem_tokens
            or "standing" in stem_tokens
            or _has_any_phrase(all_snake, ("high_cover", "cover_high", "corner_peek", "wall_peek", "swap_shoulder"))
        )
        if is_low and not is_high:
            return ["PSD_Combat_CoverLow"]
        if is_high and not is_low:
            return ["PSD_Combat_CoverHigh"]
        return ["PSD_Combat_CoverLow", "PSD_Combat_CoverHigh"]

    # 2b. Ship Crew Seated Stations (checked before generic weapon `"gun"` so `Ship_Turret_Gun_Fire` routes to ShipCrew)
    if (
        bool(stem_tokens & _SHIP_CREW_TOKENS)
        or _has_any_phrase(all_snake, _SHIP_CREW_PHRASES)
        or "shipcrew" in path_tokens
    ):
        return ["PSD_Seated_ShipCrew"]

    # 3. Armed Rifle / Pistol (ADS vs LowReady, plus crouched rifle -> CoverLow)
    has_weapon = (
        bool(stem_tokens & _WEAPON_TOKENS)
        or (
            not is_explicit_unarmed
            and bool(path_tokens & {"rifle", "pistol", "weapons", "weapon"})
            and not bool(stem_tokens & (_CARRY_TOKENS | _SHIP_CREW_TOKENS | _SOCIAL_SEATED_TOKENS))
        )
    )
    if has_weapon:
        is_ads = bool(stem_tokens & _ADS_TOKENS) or _has_any_phrase(stem_snake, _ADS_PHRASES)
        is_low_ready = bool(stem_tokens & _LOW_READY_TOKENS) or _has_any_phrase(stem_snake, _LOW_READY_PHRASES)
        out: list[str] = []
        if has_crouch:
            out.append("PSD_Combat_CoverLow")
        if is_ads and not is_low_ready:
            out.append("PSD_Armed_Rifle_ADS")
        elif is_low_ready and not is_ads:
            out.append("PSD_Armed_Rifle_LowReady")
        elif is_ads and is_low_ready:
            out.extend(["PSD_Armed_Rifle_ADS", "PSD_Armed_Rifle_LowReady"])
        else:
            # General rifle/pistol locomotion (e.g. MM_Rifle_Jog_Fwd, MM_Pistol_Idle)
            if "strafe" in stem_tokens:
                out.append("PSD_Armed_Rifle_ADS")
            else:
                out.append("PSD_Armed_Rifle_LowReady")
        return list(dict.fromkeys(out))

    # 4. Unarmed Crouch (GASP M_Neutral_Crouch_Walk_F / Crouch_Idle -> CombatCoverLow database)
    if has_crouch:
        return ["PSD_Combat_CoverLow"]

    # 5. Carry Cargo Crate (Two-hand heavy carry)
    if (
        bool(stem_tokens & _CARRY_TOKENS)
        or _has_any_phrase(all_snake, _CARRY_PHRASES)
        or ("carry" in path_tokens and not bool(stem_tokens & _SOCIAL_SEATED_TOKENS))
    ):
        return ["PSD_Carry_CargoCrate"]

    # 7. Seated / Social / Drinking / Eating / Talking
    has_social = (
        bool(stem_tokens & _SOCIAL_SEATED_TOKENS)
        or _has_any_phrase(all_snake, _SOCIAL_SEATED_PHRASES)
        or "social" in path_tokens
    )
    if has_social:
        # Standing walk-while-holding-drink also supports HoldDrinkGlass (PSD_Unarmed_WalkRelaxed)
        if ("walk" in stem_tokens or "hold" in stem_tokens) and not bool(
            stem_tokens & {"sit", "sitting", "seated", "stool", "booth", "bench", "chair", "lounge"}
        ):
            return ["PSD_Seated_CivilianSocial", "PSD_Unarmed_WalkRelaxed"]
        return ["PSD_Seated_CivilianSocial"]

    # 8. Unarmed Jog / Run / Sprint / Traversal / Jump / Fall / Land
    if bool(stem_tokens & _JOG_RUN_TOKENS) or ("jog" in path_tokens and "walk" not in stem_tokens):
        return ["PSD_Unarmed_JogSprint"]

    # 9. Standing Interact (Wall Panel / Console / Workbench -> OperateWallPanel overlay uses PSD_Unarmed_WalkRelaxed)
    if bool(stem_tokens & _INTERACT_STANDING_TOKENS) or "interact" in path_tokens:
        return ["PSD_Unarmed_WalkRelaxed"]

    # 10. Unarmed Walk / Idle / Turn / Pivot (Relaxed vs Brisk vs Shared Neutral)
    is_brisk = bool(stem_tokens & _BRISK_WALK_TOKENS)
    is_relaxed = bool(stem_tokens & _RELAXED_WALK_TOKENS)
    if is_brisk and not is_relaxed:
        return ["PSD_Unarmed_WalkBrisk"]
    if is_relaxed and not is_brisk:
        return ["PSD_Unarmed_WalkRelaxed"]
    if bool(stem_tokens & _WALK_LOCO_TOKENS) or "walk" in path_tokens or "locomotion" in path_tokens:
        return ["PSD_Unarmed_WalkRelaxed", "PSD_Unarmed_WalkBrisk"]

    # Safe fallback for unrecognized neutral unarmed locomotion clips
    return ["PSD_Unarmed_WalkRelaxed"]


def _score_carry_fallback_clip(clip_name: str, rel_path: str = "") -> int | None:
    """
    Scores a non-AimOffset clip as a steady lower-body walk/idle candidate for `PSD_Carry_CargoCrate`
    (lower score = higher priority; None = excluded).
    Excludes sprints, jumps, crouches, weapons, CQC strikes, seated/bench, and additive poses.
    """
    if is_single_frame_aim_offset_pose(clip_name, rel_path):
        return None
    stem = _strip_object_suffix(clip_name).rsplit("/", 1)[-1]
    stem_clean = stem[3:] if stem.lower().startswith("mh_") else stem
    tokens, snake = _extract_tokens_and_snake(stem_clean)
    if (
        (tokens & _FALLBACK_EXCLUDE_ADDITIVE_TOKENS)
        or (tokens & _FALLBACK_EXCLUDE_FAST_TOKENS)
        or (tokens & _WEAPON_TOKENS)
        or (tokens & _CQC_TOKENS)
        or (tokens & _CROUCH_TOKENS)
        or (tokens & {"sit", "sitting", "seated", "bench", "stool", "booth", "chair", "lounge", "bunk", "sleep"})
        or _has_any_phrase(snake, _CQC_PHRASES)
    ):
        return None

    has_walk = "walk" in tokens or "walking" in tokens
    has_idle = "idle" in tokens
    has_relaxed = bool(tokens & _RELAXED_WALK_TOKENS)
    has_steady_dir = bool(
        tokens & {"fwd", "bwd", "left", "right", "f", "b", "l", "r", "fl", "fr", "bl", "br", "ll", "lr", "rl", "rr", "loop"}
    )
    if has_walk and has_relaxed:
        return 0 if has_steady_dir else 1
    if has_walk and has_steady_dir:
        return 2
    if has_idle and not (tokens & {"gesture", "convo", "talk", "drink", "eat", "fire", "reload"}):
        return 3 if has_relaxed else 4
    if has_walk:
        return 5
    return None


def _score_seated_shipcrew_fallback_clip(clip_name: str, rel_path: str = "") -> int | None:
    """
    Scores a non-AimOffset clip as a seated/subtle-idle candidate for `PSD_Seated_ShipCrew`
    (lower score = higher priority; None = excluded).
    Prioritizes authentic GASP bench/sit/interaction clips first, then subtle lookat/relaxed idles.
    """
    if is_single_frame_aim_offset_pose(clip_name, rel_path):
        return None
    stem = _strip_object_suffix(clip_name).rsplit("/", 1)[-1]
    stem_clean = stem[3:] if stem.lower().startswith("mh_") else stem
    tokens, snake = _extract_tokens_and_snake(stem_clean)
    if (
        (tokens & _FALLBACK_EXCLUDE_ADDITIVE_TOKENS)
        or (tokens & _FALLBACK_EXCLUDE_FAST_TOKENS)
        or (tokens & _WEAPON_TOKENS)
        or (tokens & _CQC_TOKENS)
        or (tokens & _CROUCH_TOKENS)
        or _has_any_phrase(snake, _CQC_PHRASES)
    ):
        return None

    has_seated = bool(tokens & {"bench", "sit", "sitting", "seated", "chair", "stool", "booth", "lounge"})
    if has_seated:
        # Prefer seated idle / twitch / convo / into before out transitions
        if "idle" in tokens or "twitch" in tokens or "convo" in tokens:
            return 0
        if "into" in tokens:
            return 1
        return 2
    if "walk" in tokens or "walking" in tokens or "pivot" in tokens or "strafe" in tokens:
        return None
    if ("lookat" in tokens or "lookatpoi" in tokens) and ("idle" in tokens or "gesture" in tokens):
        return 3
    if "idle" in tokens:
        return 4 if ("relaxed" in tokens or "stand" in tokens or "loop" in tokens) else 5
    return None


def _score_cover_high_fallback_clip(clip_name: str, rel_path: str = "") -> int | None:
    """
    Scores a non-AimOffset clip as a tactical high-cover/lean/peek/armed-strafe/crouch-transition
    candidate for `PSD_Combat_CoverHigh` (lower score = higher priority; None = excluded).
    """
    if is_single_frame_aim_offset_pose(clip_name, rel_path):
        return None
    stem = _strip_object_suffix(clip_name).rsplit("/", 1)[-1]
    stem_clean = stem[3:] if stem.lower().startswith("mh_") else stem
    tokens, snake = _extract_tokens_and_snake(stem_clean)
    if (
        (tokens & _FALLBACK_EXCLUDE_ADDITIVE_TOKENS)
        or (tokens & _CQC_TOKENS)
        or _has_any_phrase(snake, _CQC_PHRASES)
        or (tokens & {"sprint", "sprinting", "jump", "jumping", "fall", "falling", "land", "landing", "vault", "mantle", "hurdle", "climb", "ragdoll", "getup", "tackle"})
        or (tokens & {"fire", "firing", "shoot", "shooting", "reload", "equip", "unequip", "holster", "recoil"})
    ):
        return None

    has_weapon = bool(tokens & _WEAPON_TOKENS)
    has_crouch = bool(tokens & _CROUCH_TOKENS)
    has_cover_or_peek = bool(tokens & (_COVER_TOKENS | {"lean", "corner", "wall"}))
    if has_cover_or_peek:
        return 0
    if has_weapon and has_crouch:
        if tokens & {"entry", "exit", "idle", "turn", "pivot"}:
            return 1
        return 2
    if has_weapon and (tokens & {"idle", "walk", "strafe", "turn", "pivot", "start", "stop", "hipfire", "lowready", "ads"}):
        if "jog" in tokens or "run" in tokens:
            return 5
        return 3 if ("rifle" in tokens) else 4
    if has_crouch and (tokens & {"idle", "walk", "loop", "turn", "pivot"}):
        return 5
    return None


def backfill_sparse_databases(
    bucketed: dict[str, list[dict[str, Any]]],
    eligible_clips: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Deterministically tops up `PSD_Carry_CargoCrate`, `PSD_Seated_ShipCrew`, and `PSD_Combat_CoverHigh`
    using compatible non-AimOffset clips from `eligible_clips` while preserving any explicit clips first.
    Guarantees all 11/11 canonical UPoseSearchDatabases have real metahuman_base_skel motion poses!
    Returns `{db_name: num_fallback_clips_added}`.
    """
    added_counts: dict[str, int] = {
        "PSD_Carry_CargoCrate": 0,
        "PSD_Seated_ShipCrew": 0,
        "PSD_Combat_CoverHigh": 0,
    }
    if not eligible_clips:
        return added_counts

    specs = (
        ("PSD_Carry_CargoCrate", CARRY_FALLBACK_CAP, _score_carry_fallback_clip),
        ("PSD_Seated_ShipCrew", SEATED_SHIPCREW_FALLBACK_CAP, _score_seated_shipcrew_fallback_clip),
        ("PSD_Combat_CoverHigh", COVER_HIGH_FALLBACK_CAP, _score_cover_high_fallback_clip),
    )

    for db_name, cap, scorer in specs:
        existing_list = bucketed.setdefault(db_name, [])
        existing_paths = {c["asset_path"] for c in existing_list}
        remaining = cap - len(existing_paths)
        if remaining <= 0:
            continue

        scored: list[tuple[int, str, dict[str, Any]]] = []
        seen_scored: set[str] = set()
        for clip in eligible_clips:
            ap = clip["asset_path"]
            if ap in existing_paths or ap in seen_scored:
                continue
            tier = scorer(clip["asset_name"], clip.get("rel_path", ""))
            if tier is not None:
                seen_scored.add(ap)
                scored.append((tier, ap, clip))

        scored.sort(key=lambda item: (item[0], item[1]))
        chosen = scored[:remaining]
        for _tier, ap, clip in chosen:
            existing_list.append(clip)
            existing_paths.add(ap)
        added_counts[db_name] = len(chosen)

    return added_counts


def load_manifest_database_registry(
    manifest_path: Path = MANIFEST_PATH,
) -> dict[str, dict[str, Any]]:
    """Loads the exact 11 canonical PoseSearchDatabases and their schema bindings from manifest JSON."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    registry: dict[str, dict[str, Any]] = {}
    for ov in manifest.get("locomotion_and_combat_overlays", []):
        db_path = _strip_object_suffix(str(ov.get("pose_search_database", "")))
        schema_path = _strip_object_suffix(str(ov.get("pose_search_schema", "")))
        oid = str(ov.get("overlay_id", ""))
        if not db_path:
            continue
        db_name = db_path.rsplit("/", 1)[-1]
        entry = registry.setdefault(
            db_name,
            {
                "database_name": db_name,
                "asset_path": db_path,
                "schema_path": schema_path,
                "chooser_table": _strip_object_suffix(str(ov.get("chooser_table", CHOOSER_TABLE_PATH))),
                "overlay_ids": [],
                "expected_import_paths": [],
            },
        )
        if oid and oid not in entry["overlay_ids"]:
            entry["overlay_ids"].append(oid)
        for p in ov.get("expected_gasp_import_paths", []):
            pkg = _strip_object_suffix(str(p))
            if pkg and pkg not in entry["expected_import_paths"]:
                entry["expected_import_paths"].append(pkg)
    return registry


def validate_offline_contract(
    manifest_path: Path = MANIFEST_PATH,
    combat_spec_path: Path = COMBAT_SPEC_PATH,
) -> dict[str, Any]:
    """
    Pure offline validator verifying:
      - Manifest + combat spec exist and agree on all 11 canonical UPoseSearchDatabases & 4 schemas.
      - All 5 shorthand aliases map to valid manifest-canonical databases.
      - Built-in golden GASP / Lyra / Mixamo probe corpus covers all 11 databases cleanly.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if not manifest_path.is_file():
        return {"passed": False, "errors": [f"Missing manifest: {manifest_path}"], "warnings": warnings}
    if not combat_spec_path.is_file():
        return {"passed": False, "errors": [f"Missing combat spec: {combat_spec_path}"], "warnings": warnings}

    registry = load_manifest_database_registry(manifest_path)
    combat_spec = json.loads(combat_spec_path.read_text(encoding="utf-8"))

    # 1. Verify exact 11 canonical databases and 4 schemas
    if set(registry.keys()) != set(CANONICAL_DATABASE_TO_SCHEMA.keys()):
        missing = sorted(set(CANONICAL_DATABASE_TO_SCHEMA.keys()) - set(registry.keys()))
        extra = sorted(set(registry.keys()) - set(CANONICAL_DATABASE_TO_SCHEMA.keys()))
        errors.append(f"Canonical 11-database mismatch: missing={missing}, extra={extra}")

    for db_name, expected_schema in CANONICAL_DATABASE_TO_SCHEMA.items():
        rec = registry.get(db_name)
        if rec is None:
            continue
        if rec["schema_path"] != expected_schema:
            errors.append(f"Schema mismatch for {db_name}: manifest has {rec['schema_path']}, expected {expected_schema}")
        if rec["asset_path"] != f"{POSE_SEARCH_DB_FOLDER}/{db_name}":
            errors.append(f"Unexpected DB asset path for {db_name}: {rec['asset_path']}")

    # Cross-check combat_cover_and_weapon_stances.json database & schema bindings
    for sid, sdata in (combat_spec.get("armed_and_prop_stances") or {}).items():
        db_p = _strip_object_suffix(str(sdata.get("pose_search_database", "")))
        sc_p = _strip_object_suffix(str(sdata.get("pose_search_schema", "")))
        db_n = db_p.rsplit("/", 1)[-1]
        if db_n not in CANONICAL_DATABASE_TO_SCHEMA:
            errors.append(f"Combat spec stance {sid} references unknown DB: {db_p}")
        elif CANONICAL_DATABASE_TO_SCHEMA[db_n] != sc_p:
            errors.append(f"Combat spec stance {sid} schema {sc_p} != canonical {CANONICAL_DATABASE_TO_SCHEMA[db_n]}")

    # 2. Verify aliases resolve to valid canonical databases
    for alias, target in DATABASE_ALIASES.items():
        if target not in CANONICAL_DATABASE_TO_SCHEMA:
            errors.append(f"Alias {alias} points to unknown DB {target}")

    # 3. Verify built-in golden probe corpus covers all 11 databases with exact routing
    probe_buckets: dict[str, list[str]] = {db: [] for db in CANONICAL_DATABASE_ORDER}
    probe_mismatches: list[str] = []
    for stem, rel, expected_dbs in GOLDEN_OFFLINE_CLIP_PROBES:
        actual = classify_clip_to_databases(stem, rel)
        if not actual:
            probe_mismatches.append(f"{stem}: returned empty DB list")
        for db in actual:
            if db not in probe_buckets:
                probe_mismatches.append(f"{stem}: unknown DB {db}")
            else:
                probe_buckets[db].append(stem)
        for req_db in expected_dbs:
            if req_db not in actual:
                probe_mismatches.append(f"{stem} ({rel}): expected {req_db}, got {actual}")

    if probe_mismatches:
        errors.extend(probe_mismatches)

    empty_probe_dbs = sorted(db for db, items in probe_buckets.items() if not items)
    if empty_probe_dbs:
        errors.append(f"Golden probe corpus failed to cover databases: {empty_probe_dbs}")

    # 4. Verify backfill_sparse_databases populates all 11/11 DBs even on a realistic AWS-style
    #    GASP+Lyra retargeted corpus lacking explicit Carry/ShipCrew/CoverHigh assets (with zero _AO_ leaks!)
    aws_style_corpus = [
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_M_Relaxed_Walk_Loop_F", "asset_name": "MH_M_Relaxed_Walk_Loop_F", "rel_path": "MH_M_Relaxed_Walk_Loop_F"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_M_Relaxed_Walk_Loop_B", "asset_name": "MH_M_Relaxed_Walk_Loop_B", "rel_path": "MH_M_Relaxed_Walk_Loop_B"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_M_Neutral_Walk_Loop_F", "asset_name": "MH_M_Neutral_Walk_Loop_F", "rel_path": "MH_M_Neutral_Walk_Loop_F"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_M_Neutral_Stand_Idle_Loop", "asset_name": "MH_M_Neutral_Stand_Idle_Loop", "rel_path": "MH_M_Neutral_Stand_Idle_Loop"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_M_Neutral_Run_Loop_F", "asset_name": "MH_M_Neutral_Run_Loop_F", "rel_path": "MH_M_Neutral_Run_Loop_F"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_M_interaction_bench_idle_loop", "asset_name": "MH_M_interaction_bench_idle_loop", "rel_path": "MH_M_interaction_bench_idle_loop"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_int_sit_bench_sit_convo_L", "asset_name": "MH_int_sit_bench_sit_convo_L", "rel_path": "MH_int_sit_bench_sit_convo_L"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_LookAtPOI_test_relaxed_idle_loop", "asset_name": "MH_LookAtPOI_test_relaxed_idle_loop", "rel_path": "MH_LookAtPOI_test_relaxed_idle_loop"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_MM_Rifle_Walk_Fwd", "asset_name": "MH_MM_Rifle_Walk_Fwd", "rel_path": "MH_MM_Rifle_Walk_Fwd"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_MM_Rifle_Idle_ADS", "asset_name": "MH_MM_Rifle_Idle_ADS", "rel_path": "MH_MM_Rifle_Idle_ADS"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_MM_Rifle_Crouch_Idle", "asset_name": "MH_MM_Rifle_Crouch_Idle", "rel_path": "MH_MM_Rifle_Crouch_Idle"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_M_relaxed_ragdoll_shove_stand_F_A", "asset_name": "MH_M_relaxed_ragdoll_shove_stand_F_A", "rel_path": "MH_M_relaxed_ragdoll_shove_stand_F_A"},
        {"asset_path": f"{RETARGETED_CLIP_ROOT}/MH_MM_Rifle_Idle_ADS_AO_CC", "asset_name": "MH_MM_Rifle_Idle_ADS_AO_CC", "rel_path": "MH_MM_Rifle_Idle_ADS_AO_CC"},
    ]
    sim_buckets: dict[str, list[dict[str, Any]]] = {db: [] for db in CANONICAL_DATABASE_ORDER}
    sim_eligible: list[dict[str, Any]] = []
    for c in aws_style_corpus:
        if is_single_frame_aim_offset_pose(c["asset_name"], c["rel_path"]):
            continue
        sim_eligible.append(c)
        for db in classify_clip_to_databases(c["asset_name"], c["rel_path"]):
            sim_buckets[db].append(c)
    sim_backfill = backfill_sparse_databases(sim_buckets, sim_eligible)
    sim_empty = sorted(db for db, items in sim_buckets.items() if not items)
    if sim_empty:
        errors.append(f"AWS-style backfill failed to cover all 11 databases: empty={sim_empty}")
    for db, items in sim_buckets.items():
        for item in items:
            if is_single_frame_aim_offset_pose(item["asset_name"], item["rel_path"]):
                errors.append(f"Single-frame AimOffset leaked into {db} during backfill: {item['asset_name']}")

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "database_count": len(registry),
        "schema_count": len(REQUIRED_SCHEMAS),
        "canonical_databases": list(CANONICAL_DATABASE_ORDER),
        "database_aliases": dict(DATABASE_ALIASES),
        "probe_count": len(GOLDEN_OFFLINE_CLIP_PROBES),
        "probe_bucket_counts": {db: len(probe_buckets[db]) for db in CANONICAL_DATABASE_ORDER},
        "aws_style_backfill_covered_databases": sum(1 for items in sim_buckets.values() if items),
        "aws_style_backfill_counts": sim_backfill,
    }


# ---------------------------------------------------------------------------
# Guarded UE 5.8.4 Linux Editor Python helpers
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
            text_val = json.dumps(val, separators=(",", ":")) if isinstance(val, (dict, list)) else str(val)
            eal.set_metadata_tag(asset_obj, str(key), text_val)
        except Exception:
            pass


def _create_or_load_typed_asset_ue(
    asset_path: str,
    asset_cls_names: tuple[str, ...],
    factory_cls_names: tuple[str, ...] = (),
    *,
    factory_props: dict[str, Any] | None = None,
) -> tuple[Any, bool]:
    """Idempotently loads or creates a UE 5.8 asset without throwing if plugins/factories are absent."""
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
            _warn(f"create_asset notice ({pkg}, factory={type(fac).__name__}): {exc}")
    return None, False


# ---------------------------------------------------------------------------
# Stage 1 — Discover, Classify & Populate All 11 UPoseSearchDatabases
# ---------------------------------------------------------------------------


def discover_anim_sequences_ue(
    roots: tuple[str, ...] = CLIP_SCAN_ROOTS,
) -> dict[str, Any]:
    """
    Scans `/Game/Animation/MetaHuman/Retargeted` first. When `Retargeted` contains `> 0`
    MetaHuman-skeleton `AnimSequence`s, stops immediately (`clip_source_mode = "retargeted_only"`)
    so raw `SK_Mannequin`/`SK_UEFN_Mannequin` clips in `/Game/Animation/GASP/RawClips` are NEVER
    mixed into the 11 `metahuman_base_skel` PoseSearchDatabases. Falls back to `RawClips` and
    secondary roots only when `Retargeted` is empty.
    """
    if not HAS_UNREAL:
        return {
            "scanned_roots": list(roots),
            "per_root_counts": {r: 0 for r in roots},
            "clip_source_mode": "offline_dry_run",
            "clips": [],
            "total_clips_discovered": 0,
        }

    ar_helpers = getattr(unreal, "AssetRegistryHelpers", None)
    eal = getattr(unreal, "EditorAssetLibrary", None)
    anim_seq_cls = getattr(unreal, "AnimSequence", None)
    if ar_helpers is None or eal is None:
        return {
            "scanned_roots": list(roots),
            "per_root_counts": {r: 0 for r in roots},
            "clip_source_mode": "registry_unavailable",
            "clips": [],
            "total_clips_discovered": 0,
        }

    reg = ar_helpers.get_asset_registry()
    per_root_counts: dict[str, int] = {}
    scanned_roots: list[str] = []
    clips: list[dict[str, Any]] = []
    seen_pkgs: set[str] = set()
    clip_source_mode = "empty"

    for root in roots:
        scanned_roots.append(root)
        count = 0
        try:
            if not eal.does_directory_exist(root):
                per_root_counts[root] = 0
                continue
            entries = reg.get_assets_by_path(root, recursive=True) or []
        except Exception as exc:
            _warn(f"AssetRegistry scan notice on {root}: {exc}")
            per_root_counts[root] = 0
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
            if pkg in seen_pkgs:
                continue
            seen_pkgs.add(pkg)
            obj = _ue_load_asset(pkg)
            if obj is None or (anim_seq_cls is not None and not isinstance(obj, anim_seq_cls)):
                continue
            rel = pkg[len(root):].lstrip("/") if pkg.startswith(root) else pkg.lstrip("/")
            clips.append(
                {
                    "asset_path": pkg,
                    "asset_name": str(adata.asset_name),
                    "source_root": root,
                    "rel_path": rel,
                    "object": obj,
                }
            )
            count += 1
        per_root_counts[root] = count

        # Critical skeleton purity guard: once Retargeted yields > 0 MetaHuman clips, never mix RawClips!
        if root == RETARGETED_CLIP_ROOT and count > 0:
            clip_source_mode = "retargeted_only"
            break
        if count > 0 and clip_source_mode == "empty":
            clip_source_mode = "raw_clips_fallback"

    clips.sort(key=lambda c: c["asset_path"])
    return {
        "scanned_roots": scanned_roots,
        "per_root_counts": per_root_counts,
        "clip_source_mode": clip_source_mode,
        "clips": clips,
        "total_clips_discovered": len(clips),
    }


def _get_existing_db_animation_paths_ue(db_asset: Any) -> set[str]:
    """Reads existing AnimSequence package paths in a UPoseSearchDatabase for idempotency."""
    existing: set[str] = set()
    if not HAS_UNREAL or db_asset is None:
        return existing

    # Path A: UE 5.4-5.8 helper methods get_num_animation_assets / get_animation_asset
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

    # Path B: animation_assets property inspection
    try:
        if hasattr(db_asset, "get_editor_property"):
            arr = db_asset.get_editor_property("animation_assets") or []
            for item in arr:
                anim_obj = None
                for attr in ("sequence", "animation", "anim_asset"):
                    if hasattr(item, attr):
                        anim_obj = getattr(item, attr, None)
                    elif hasattr(item, "get_editor_property"):
                        try:
                            anim_obj = item.get_editor_property(attr)
                        except Exception:
                            anim_obj = None
                    if anim_obj is not None:
                        break
                if anim_obj is not None and hasattr(anim_obj, "get_path_name"):
                    existing.add(_strip_object_suffix(str(anim_obj.get_path_name())))
    except Exception:
        pass
    return existing


def _attach_sequence_to_db_ue(db_asset: Any, seq_obj: Any) -> tuple[bool, str]:
    """
    Probes UE 5.8 PoseSearchDatabase Python mutation APIs safely in priority order:
      1. `db.add_animation(seq)`
      2. `db.add_animation_asset(seq)` or `db.add_animation_asset(PoseSearchDatabaseSequence(sequence=seq))`
      3. `animation_assets` editor property append with `PoseSearchDatabaseSequence` / `PoseSearchDatabaseAnimationAsset`
    Returns `(attached_ok, api_name)`.
    """
    if not HAS_UNREAL or db_asset is None or seq_obj is None:
        return False, "unavailable"

    # Method 1: add_animation(seq)
    if hasattr(db_asset, "add_animation"):
        try:
            db_asset.add_animation(seq_obj)
            return True, "add_animation"
        except Exception:
            pass

    # Method 2: add_animation_asset(seq or wrapper struct)
    if hasattr(db_asset, "add_animation_asset"):
        try:
            db_asset.add_animation_asset(seq_obj)
            return True, "add_animation_asset_direct"
        except Exception:
            pass
        for wrapper_name in ("PoseSearchDatabaseSequence", "PoseSearchDatabaseAnimationAsset"):
            wcls = getattr(unreal, wrapper_name, None)
            if wcls is None:
                continue
            try:
                wrapper = wcls()
                for prop in ("sequence", "animation", "anim_asset"):
                    if hasattr(wrapper, "set_editor_property"):
                        try:
                            wrapper.set_editor_property(prop, seq_obj)
                            break
                        except Exception:
                            pass
                    elif hasattr(wrapper, prop):
                        setattr(wrapper, prop, seq_obj)
                        break
                db_asset.add_animation_asset(wrapper)
                return True, f"add_animation_asset_{wrapper_name}"
            except Exception:
                pass

    # Method 3: animation_assets array editor property append
    if hasattr(db_asset, "get_editor_property") and hasattr(db_asset, "set_editor_property"):
        for wrapper_name in ("PoseSearchDatabaseSequence", "PoseSearchDatabaseAnimationAsset"):
            wcls = getattr(unreal, wrapper_name, None)
            if wcls is None:
                continue
            try:
                arr = list(db_asset.get_editor_property("animation_assets") or [])
                wrapper = wcls()
                for prop in ("sequence", "animation", "anim_asset"):
                    if hasattr(wrapper, "set_editor_property"):
                        try:
                            wrapper.set_editor_property(prop, seq_obj)
                            break
                        except Exception:
                            pass
                    elif hasattr(wrapper, prop):
                        setattr(wrapper, prop, seq_obj)
                        break
                arr.append(wrapper)
                db_asset.set_editor_property("animation_assets", arr)
                return True, f"editor_property_animation_assets_{wrapper_name}"
            except Exception:
                pass

    return False, "no_exposed_python_attach_api"


def populate_pose_search_databases_ue(
    db_registry: dict[str, dict[str, Any]],
    *,
    clip_discovery: dict[str, Any] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Stage 1: Classifies all discovered AnimSequences into the 11 manifest-canonical
    UPoseSearchDatabases, binds each database to its exact UPoseSearchSchema, attaches
    matching clips idempotently, and saves every updated database.
    """
    discovered = (clip_discovery or {}).get("clips", [])
    clip_source_mode = str((clip_discovery or {}).get("clip_source_mode", "offline_dry_run"))
    bucketed: dict[str, list[dict[str, Any]]] = {db: [] for db in CANONICAL_DATABASE_ORDER}
    eligible_clips: list[dict[str, Any]] = []
    skipped_aim_offset: list[str] = []
    unclassified: list[str] = []

    for clip in discovered:
        if is_single_frame_aim_offset_pose(clip["asset_name"], clip.get("rel_path", "")):
            skipped_aim_offset.append(clip["asset_path"])
            continue
        eligible_clips.append(clip)
        targets = classify_clip_to_databases(clip["asset_name"], clip.get("rel_path", ""))
        if not targets:
            unclassified.append(clip["asset_path"])
            continue
        for db_name in targets:
            canon = resolve_canonical_database_name(db_name)
            if canon in bucketed:
                bucketed[canon].append(clip)

    # Top up specialized databases (PSD_Carry_CargoCrate, PSD_Seated_ShipCrew, PSD_Combat_CoverHigh)
    # with compatible non-AimOffset metahuman_base_skel clips so all 11/11 DBs are populated & indexed!
    fallback_backfill_counts = backfill_sparse_databases(bucketed, eligible_clips)

    per_db: dict[str, dict[str, Any]] = {}
    plugin_available = bool(HAS_UNREAL and hasattr(unreal, "PoseSearchDatabase"))
    editor_tools = getattr(unreal, "SpaceAnimEditorTools", None) if HAS_UNREAL else None
    has_cpp_editor_tools = bool(
        editor_tools is not None and hasattr(editor_tools, "populate_pose_search_database")
    )

    if not HAS_UNREAL or dry_run or not plugin_available:
        for db_name in CANONICAL_DATABASE_ORDER:
            meta = db_registry.get(db_name, {})
            classified_paths = sorted({c["asset_path"] for c in bucketed[db_name]})
            per_db[db_name] = {
                "asset_path": meta.get("asset_path", f"{POSE_SEARCH_DB_FOLDER}/{db_name}"),
                "schema_path": meta.get("schema_path", CANONICAL_DATABASE_TO_SCHEMA[db_name]),
                "exists": False,
                "created": False,
                "schema_bound": False,
                "clips_classified_count": len(classified_paths),
                "clips_classified_sample": classified_paths[:10],
                "clips_attached_new": 0,
                "clips_already_present": 0,
                "total_clips_in_db": 0,
                "attach_api_used": "offline_dry_run" if not HAS_UNREAL else ("ue5_dry_run" if dry_run else "plugin_unavailable"),
                "saved": False,
            }
        return {
            "mode": "offline_dry_run" if not HAS_UNREAL else ("ue5_dry_run" if dry_run else "ue5_editor_python"),
            "plugin_available": plugin_available,
            "cpp_editor_tools_available": has_cpp_editor_tools,
            "clip_source_mode": clip_source_mode,
            "scanned_roots": list((clip_discovery or {}).get("scanned_roots", CLIP_SCAN_ROOTS)),
            "per_root_counts": dict((clip_discovery or {}).get("per_root_counts", {})),
            "total_clips_discovered": len(discovered),
            "total_clips_classified": len(discovered) - len(unclassified) - len(skipped_aim_offset),
            "skipped_aim_offset_count": len(skipped_aim_offset),
            "skipped_aim_offset_sample": sorted(skipped_aim_offset)[:16],
            "unclassified_clips": sorted(unclassified),
            "databases_total_count": len(CANONICAL_DATABASE_ORDER),
            "databases_populated_count": 0,
            "total_clips_attached_new": 0,
            "total_clips_in_all_dbs": 0,
            "fallback_backfill_counts": fallback_backfill_counts,
            "per_database": per_db,
        }

    # Live UE 5.8.4 execution
    _ue_ensure_directory(POSE_SEARCH_SCHEMA_FOLDER)
    _ue_ensure_directory(POSE_SEARCH_DB_FOLDER)

    loaded_schemas: dict[str, Any] = {}
    for sp in REQUIRED_SCHEMAS:
        sc_obj, _sc_created = _create_or_load_typed_asset_ue(
            sp,
            ("PoseSearchSchema",),
            ("PoseSearchSchemaFactory",),
        )
        if sc_obj is not None:
            loaded_schemas[sp] = sc_obj

    total_attached_new = 0
    total_in_all_dbs = 0
    populated_dbs = 0

    for db_name in CANONICAL_DATABASE_ORDER:
        meta = db_registry.get(db_name, {})
        db_path = meta.get("asset_path", f"{POSE_SEARCH_DB_FOLDER}/{db_name}")
        schema_path = meta.get("schema_path", CANONICAL_DATABASE_TO_SCHEMA[db_name])
        matched_clips = bucketed[db_name]
        classified_paths = sorted({c["asset_path"] for c in matched_clips})

        db_obj, created = _create_or_load_typed_asset_ue(
            db_path,
            ("PoseSearchDatabase",),
            ("PoseSearchDatabaseFactory",),
        )
        if db_obj is None:
            per_db[db_name] = {
                "asset_path": db_path,
                "schema_path": schema_path,
                "exists": False,
                "created": False,
                "schema_bound": False,
                "clips_classified_count": len(classified_paths),
                "clips_classified_sample": classified_paths[:10],
                "clips_attached_new": 0,
                "clips_already_present": 0,
                "total_clips_in_db": 0,
                "attach_api_used": "db_create_failed",
                "saved": False,
            }
            continue

        dirty = created
        schema_bound = False
        schema_obj = loaded_schemas.get(schema_path)
        if hasattr(db_obj, "get_editor_property") and hasattr(db_obj, "set_editor_property"):
            try:
                cur_schema = db_obj.get_editor_property("schema")
                if cur_schema is None and schema_obj is not None:
                    db_obj.set_editor_property("schema", schema_obj)
                    cur_schema = schema_obj
                    dirty = True
                schema_bound = cur_schema is not None
            except Exception:
                schema_bound = False

        # Deduplicate matched clip objects deterministically by asset_path
        unique_clips: list[dict[str, Any]] = []
        seen_clip_paths: set[str] = set()
        for clip in matched_clips:
            ap = clip["asset_path"]
            if ap not in seen_clip_paths and clip.get("object") is not None:
                seen_clip_paths.add(ap)
                unique_clips.append(clip)

        attached_new = 0
        already_present = 0
        total_in_db = 0
        populated_paths: set[str] = set()
        attach_api_used = "no_clips_matched" if not unique_clips else "already_populated"

        # Preferred path: SpaceGame C++ bridge USpaceAnimEditorTools (UE 5.8.4 PoseSearchDatabase.h)
        if has_cpp_editor_tools and unique_clips:
            pre_count = 0
            if hasattr(editor_tools, "get_pose_search_database_asset_count"):
                try:
                    pre_count = int(editor_tools.get_pose_search_database_asset_count(db_obj))
                except Exception:
                    pre_count = 0
            loaded_seqs = [c["object"] for c in unique_clips]
            try:
                added = int(editor_tools.populate_pose_search_database(db_obj, loaded_seqs, True))
                post_count = added
                if hasattr(editor_tools, "get_pose_search_database_asset_count"):
                    try:
                        post_count = int(editor_tools.get_pose_search_database_asset_count(db_obj))
                    except Exception:
                        post_count = added
                already_present = min(pre_count, post_count)
                attached_new = max(0, post_count - pre_count)
                total_in_db = post_count
                populated_paths = {c["asset_path"] for c in unique_clips} if post_count > 0 else set()
                attach_api_used = "SpaceAnimEditorTools.populate_pose_search_database"
                dirty = True
            except Exception as exc:
                _warn(f"SpaceAnimEditorTools.populate_pose_search_database notice on {db_name}: {exc}")
                has_cpp_editor_tools = False

        # Fallback path: direct Python PoseSearch mutation probes (if SpaceAnimEditorTools unavailable)
        if not has_cpp_editor_tools and unique_clips:
            existing_paths = _get_existing_db_animation_paths_ue(db_obj)
            already_present = len(existing_paths)
            for clip in unique_clips:
                if clip["asset_path"] in existing_paths:
                    continue
                ok, api_name = _attach_sequence_to_db_ue(db_obj, clip["object"])
                attach_api_used = api_name
                if ok:
                    existing_paths.add(clip["asset_path"])
                    attached_new += 1
                    dirty = True
                elif api_name == "no_exposed_python_attach_api":
                    break
            total_in_db = len(existing_paths)
            populated_paths = existing_paths
        elif not unique_clips:
            if has_cpp_editor_tools and hasattr(editor_tools, "get_pose_search_database_asset_count"):
                try:
                    total_in_db = int(editor_tools.get_pose_search_database_asset_count(db_obj))
                    already_present = total_in_db
                except Exception:
                    total_in_db = 0
            else:
                existing_paths = _get_existing_db_animation_paths_ue(db_obj)
                total_in_db = len(existing_paths)
                already_present = total_in_db
                populated_paths = existing_paths

        # Request database index rebuild when UE 5.8 exposes it
        if attached_new > 0 or (attach_api_used == "SpaceAnimEditorTools.populate_pose_search_database" and total_in_db > 0):
            for rebuild_fn in ("request_rebuild", "synchronize_with_external_dependencies"):
                if hasattr(db_obj, rebuild_fn):
                    try:
                        getattr(db_obj, rebuild_fn)()
                    except Exception:
                        pass

        _ue_stamp_metadata(
            db_obj,
            {
                "SpaceGameDatabaseName": db_name,
                "SpaceGameSchemaPath": schema_path,
                "SpaceGamePopulatedClipCount": total_in_db,
                "SpaceGameClassifiedClipCount": len(classified_paths),
                "SpaceGameClipSourceMode": clip_source_mode,
                "SpaceGamePopulatedClips": sorted(populated_paths)[:64],
            },
        )
        saved = _ue_save_asset(db_obj, db_path) if (dirty or attached_new > 0 or len(classified_paths) > 0) else False

        total_attached_new += attached_new
        total_in_all_dbs += total_in_db
        if total_in_db > 0:
            populated_dbs += 1

        per_db[db_name] = {
            "asset_path": db_path,
            "schema_path": schema_path,
            "exists": True,
            "created": created,
            "schema_bound": schema_bound,
            "clips_classified_count": len(classified_paths),
            "clips_classified_sample": classified_paths[:10],
            "clips_attached_new": attached_new,
            "clips_already_present": already_present,
            "total_clips_in_db": total_in_db,
            "attach_api_used": attach_api_used,
            "saved": saved,
        }

    return {
        "mode": "ue5_editor_python",
        "plugin_available": True,
        "cpp_editor_tools_available": has_cpp_editor_tools,
        "clip_source_mode": clip_source_mode,
        "scanned_roots": list((clip_discovery or {}).get("scanned_roots", CLIP_SCAN_ROOTS)),
        "per_root_counts": dict((clip_discovery or {}).get("per_root_counts", {})),
        "total_clips_discovered": len(discovered),
        "total_clips_classified": len(discovered) - len(unclassified) - len(skipped_aim_offset),
        "skipped_aim_offset_count": len(skipped_aim_offset),
        "skipped_aim_offset_sample": sorted(skipped_aim_offset)[:16],
        "unclassified_clips": sorted(unclassified),
        "databases_total_count": len(CANONICAL_DATABASE_ORDER),
        "databases_populated_count": populated_dbs,
        "total_clips_attached_new": total_attached_new,
        "total_clips_in_all_dbs": total_in_all_dbs,
        "fallback_backfill_counts": fallback_backfill_counts,
        "per_database": per_db,
    }


# ---------------------------------------------------------------------------
# Stage 2 — Wire & Compile ABP_SpaceMetaHuman_Body & ABP_SpaceMetaHuman_Face
# ---------------------------------------------------------------------------


def probe_ue58_animgraph_apis() -> dict[str, Any]:
    """Safely probes which UE 5.8.4 Python AnimBlueprint / AnimGraph APIs are exposed."""
    if not HAS_UNREAL:
        return {
            "has_unreal": False,
            "blueprint_editor_library": False,
            "compile_blueprint": False,
            "reparent_blueprint": False,
            "animation_blueprint_library": False,
            "ed_graph_class": False,
            "anim_graph_node_classes": {},
            "k2_node_classes": {},
            "can_author_animgraph_nodes_via_python": False,
        }

    bpel = getattr(unreal, "BlueprintEditorLibrary", None)
    abl = getattr(unreal, "AnimationBlueprintLibrary", None)
    ed_graph_cls = getattr(unreal, "EdGraph", None)

    anim_node_names = (
        "AnimGraphNode_MotionMatching",
        "AnimGraphNode_PoseSearch",
        "AnimGraphNode_SequencePlayer",
        "AnimGraphNode_Slot",
        "AnimGraphNode_LayeredBoneBlend",
        "AnimGraphNode_ControlRig",
        "AnimGraphNode_ModifyBone",
        "AnimGraphNode_TwoBoneIK",
        "AnimGraphNode_CopyPoseFromMesh",
        "AnimGraphNode_RigLogic",
        "AnimGraphNode_PoseBlendNode",
        "AnimGraphNode_Root",
    )
    anim_node_avail = {name: hasattr(unreal, name) for name in anim_node_names}

    k2_names = ("K2Node_CallFunction", "K2Node_VariableGet", "K2Node_Event")
    k2_avail = {name: hasattr(unreal, name) for name in k2_names}

    has_node_spawner = bool(
        (abl is not None and any(hasattr(abl, fn) for fn in ("add_node", "add_anim_graph_node", "create_node")))
        or (ed_graph_cls is not None and any(hasattr(ed_graph_cls, fn) for fn in ("add_node", "create_node")))
    )
    has_any_anim_node_cls = any(anim_node_avail.values())

    return {
        "has_unreal": True,
        "blueprint_editor_library": bpel is not None,
        "compile_blueprint": bool(bpel is not None and hasattr(bpel, "compile_blueprint")),
        "reparent_blueprint": bool(bpel is not None and hasattr(bpel, "reparent_blueprint")),
        "animation_blueprint_library": abl is not None,
        "ed_graph_class": ed_graph_cls is not None,
        "anim_graph_node_classes": anim_node_avail,
        "k2_node_classes": k2_avail,
        "can_author_animgraph_nodes_via_python": bool(has_node_spawner and has_any_anim_node_cls),
    }


def _resolve_space_anim_instance_class_ue() -> Any:
    if not HAS_UNREAL:
        return None
    cls = getattr(unreal, "SpaceAnimInstance", None)
    if cls is not None:
        return cls
    load_cls = getattr(unreal, "load_class", None)
    if callable(load_cls):
        try:
            return load_cls(None, SPACE_ANIM_INSTANCE_CLASS_PATH)
        except Exception:
            pass
    return None


def _count_compiled_anim_nodes_ue(bp_asset: Any) -> int:
    """
    Mirrors `SpaceMetaHuman.cpp::HasPopulatedAnimGraph(const UClass* AnimClass)` by counting
    compiled `AnimNode_*` properties or AnimGraph nodes on the AnimBlueprint.
    """
    if not HAS_UNREAL or bp_asset is None:
        return 0

    # 1. Inspect AnimGraph EdGraph nodes if exposed
    graph_node_count = 0
    for graph_prop in ("function_graphs", "ubergraph_pages"):
        try:
            graphs = bp_asset.get_editor_property(graph_prop) or []
        except Exception:
            graphs = []
        for g in graphs:
            gname = ""
            try:
                gname = str(g.get_name()) if hasattr(g, "get_name") else str(g)
            except Exception:
                gname = ""
            if "animgraph" not in gname.lower():
                continue
            try:
                nodes = g.get_editor_property("nodes") if hasattr(g, "get_editor_property") else getattr(g, "nodes", [])
                graph_node_count = max(graph_node_count, len(nodes or []))
            except Exception:
                pass

    # 2. Inspect generated class / CDO properties for compiled AnimNode_* structs
    struct_prop_count = 0
    try:
        gen_cls = bp_asset.generated_class() if hasattr(bp_asset, "generated_class") else None
        if gen_cls is not None:
            for attr in dir(gen_cls):
                if "animgraphnode_" in attr.lower() or "animnode_" in attr.lower():
                    struct_prop_count += 1
            if hasattr(gen_cls, "get_default_object"):
                cdo = gen_cls.get_default_object()
                if cdo is not None:
                    for attr in dir(cdo):
                        if "animgraphnode_" in attr.lower() or "animnode_" in attr.lower():
                            struct_prop_count += 1
    except Exception:
        pass

    return max(graph_node_count, struct_prop_count)


def _find_anim_graph_ue(bp_asset: Any) -> Any:
    """Locates the AnimBlueprint's AnimGraph EdGraph object if exposed to Python."""
    if not HAS_UNREAL or bp_asset is None:
        return None
    bpel = getattr(unreal, "BlueprintEditorLibrary", None)
    if bpel is not None and hasattr(bpel, "find_graph"):
        try:
            g = bpel.find_graph(bp_asset, "AnimGraph")
            if g is not None:
                return g
        except Exception:
            pass
    abl = getattr(unreal, "AnimationBlueprintLibrary", None)
    if abl is not None and hasattr(abl, "get_animation_graphs"):
        try:
            graphs = abl.get_animation_graphs(bp_asset) or []
            if graphs:
                return graphs[0]
        except Exception:
            pass
    for graph_prop in ("function_graphs", "ubergraph_pages"):
        try:
            graphs = bp_asset.get_editor_property(graph_prop) or []
        except Exception:
            graphs = []
        for g in graphs:
            try:
                gname = str(g.get_name()) if hasattr(g, "get_name") else str(g)
                if "animgraph" in gname.lower():
                    return g
            except Exception:
                pass
    return None


def _attempt_wire_animgraph_nodes_ue(
    bp_asset: Any,
    desired_node_specs: list[dict[str, Any]],
    api_probe: dict[str, Any],
) -> dict[str, Any]:
    """
    Attempts to spawn & wire desired AnimGraph nodes when UE 5.8 Python exposes AnimGraph
    node authoring APIs; otherwise returns a structured non-fatal capability report.
    """
    if not HAS_UNREAL or bp_asset is None:
        return {
            "status": "offline_or_missing_bp",
            "wired_nodes": [],
            "missing_node_classes": [s["preferred_classes"][0] for s in desired_node_specs],
        }

    anim_graph = _find_anim_graph_ue(bp_asset)
    if anim_graph is None:
        return {
            "status": "animgraph_not_exposed_in_python",
            "wired_nodes": [],
            "missing_node_classes": [s["preferred_classes"][0] for s in desired_node_specs],
        }

    abl = getattr(unreal, "AnimationBlueprintLibrary", None)
    wired_nodes: list[str] = []
    missing_classes: list[str] = []
    spawned_objs: list[Any] = []

    for spec in desired_node_specs:
        chosen_cls = None
        chosen_name = ""
        for cname in spec["preferred_classes"]:
            cand = getattr(unreal, cname, None)
            if cand is not None:
                chosen_cls = cand
                chosen_name = cname
                break
        if chosen_cls is None:
            if not spec.get("optional", False):
                missing_classes.append(spec["preferred_classes"][0])
            continue

        node_obj = None
        # Probe available graph node insertion methods cleanly
        for spawner in (
            lambda c=chosen_cls: anim_graph.add_node(c) if hasattr(anim_graph, "add_node") else None,
            lambda c=chosen_cls: anim_graph.create_node(c) if hasattr(anim_graph, "create_node") else None,
            lambda c=chosen_cls: abl.add_anim_graph_node(bp_asset, anim_graph, c)
            if (abl is not None and hasattr(abl, "add_anim_graph_node"))
            else None,
        ):
            try:
                node_obj = spawner()
                if node_obj is not None:
                    break
            except Exception:
                node_obj = None

        if node_obj is not None:
            for pk, pv in (spec.get("properties") or {}).items():
                if pv is not None and hasattr(node_obj, "set_editor_property"):
                    try:
                        node_obj.set_editor_property(pk, pv)
                    except Exception:
                        pass
            wired_nodes.append(f"{spec['role']}:{chosen_name}")
            spawned_objs.append(node_obj)
        else:
            missing_classes.append(chosen_name)

    # Attempt linear pose-pin chaining if spawned nodes expose pins
    if len(spawned_objs) >= 2:
        for prev_n, next_n in zip(spawned_objs, spawned_objs[1:]):
            try:
                if hasattr(prev_n, "get_output_pin") and hasattr(next_n, "get_input_pin"):
                    out_pin = prev_n.get_output_pin()
                    in_pin = next_n.get_input_pin()
                    if out_pin is not None and in_pin is not None and hasattr(out_pin, "make_link_to"):
                        out_pin.make_link_to(in_pin)
            except Exception:
                pass

    if wired_nodes:
        status = "wired_via_python" if not missing_classes else "partially_wired_via_python"
    elif not api_probe.get("can_author_animgraph_nodes_via_python", False):
        status = "python_animgraph_api_readonly"
    else:
        status = "no_nodes_spawned"

    return {
        "status": status,
        "wired_nodes": wired_nodes,
        "missing_node_classes": missing_classes,
    }


def _compile_blueprint_ue(bp_asset: Any) -> tuple[bool, str]:
    if not HAS_UNREAL or bp_asset is None:
        return False, "unavailable"
    bpel = getattr(unreal, "BlueprintEditorLibrary", None)
    if bpel is not None and hasattr(bpel, "compile_blueprint"):
        try:
            bpel.compile_blueprint(bp_asset)
            return True, "BlueprintEditorLibrary.compile_blueprint"
        except Exception as exc:
            _warn(f"Blueprint compile notice: {exc}")
            return False, f"compile_error:{exc}"
    keu = getattr(unreal, "KismetEditorUtilities", None)
    if keu is not None and hasattr(keu, "compile_blueprint"):
        try:
            keu.compile_blueprint(bp_asset)
            return True, "KismetEditorUtilities.compile_blueprint"
        except Exception as exc:
            _warn(f"Kismet compile notice: {exc}")
            return False, f"compile_error:{exc}"
    return False, "compile_api_unavailable"


def wire_and_compile_animbps_ue(
    *,
    stage1_result: dict[str, Any] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Stage 2: Verifies/reparents `ABP_SpaceMetaHuman_Body` to `USpaceAnimInstance`, probes and
    attempts AnimGraph wiring for Body (`MotionMatching`/`SequencePlayer` -> `DefaultSlot` ->
    upper-body combat slots -> `CR_SpaceMetaHuman_FBIK` -> `Root`) and Face (`CopyPoseFromMesh` ->
    `RigLogic` + `PA_MH_Mood_*` -> `Root`), compiles both AnimBPs, and checks the compiled
    `AnimNode_*` count against `SpaceMetaHuman.cpp`'s `HasPopulatedAnimGraph()` (`>= 2`).
    """
    api_probe = probe_ue58_animgraph_apis()

    body_planned_chain = [
        "PoseSource(MotionMatching:CHT_SpaceMetaHuman_PoseSearch|SequencePlayer)",
        "Slot(DefaultSlot)",
        "LayeredBoneBlend(spine_02,clavicle_l,clavicle_r)+Slots(UpperBody.WeaponEquip|AdditiveRecoil|MeleeStrike)",
        f"ControlRig({CONTROL_RIG_FBIK_PATH})",
        "OutputPose(Root)",
    ]
    face_planned_chain = [
        "CopyPoseFromMesh(BodyLeaderPose)",
        "RigLogic(MetaHumanDNA)",
        "PoseBlendNode(PA_MH_Mood_Neutral|Cheerful|Defensive|Angry)",
        "OutputPose(Root)",
    ]

    if not HAS_UNREAL or dry_run:
        mode = "offline_dry_run" if not HAS_UNREAL else "ue5_dry_run"
        return {
            "mode": mode,
            "exposed_apis": api_probe,
            "body_animbp": {
                "asset_path": BODY_ANIM_BP_PATH,
                "exists": False,
                "parent_class": SPACE_ANIM_INSTANCE_CLASS_PATH,
                "inherits_space_anim_instance": False,
                "compiled": False,
                "compile_api": mode,
                "compiled_anim_node_count": 0,
                "passes_has_populated_anim_graph": False,
                "animgraph_wiring_status": mode,
                "fallback_active": True,
                "planned_chain": body_planned_chain,
                "wired_nodes": [],
                "saved": False,
            },
            "face_animbp": {
                "asset_path": FACE_ANIM_BP_PATH,
                "exists": False,
                "parent_class": "/Script/Engine.AnimInstance",
                "compiled": False,
                "compile_api": mode,
                "compiled_anim_node_count": 0,
                "passes_has_populated_anim_graph": False,
                "animgraph_wiring_status": mode,
                "fallback_active": True,
                "planned_chain": face_planned_chain,
                "wired_nodes": [],
                "saved": False,
            },
        }

    # --- Body AnimBP ---
    body_bp = _ue_load_asset(BODY_ANIM_BP_PATH)
    space_anim_cls = _resolve_space_anim_instance_class_ue()
    body_info: dict[str, Any] = {
        "asset_path": BODY_ANIM_BP_PATH,
        "exists": body_bp is not None,
        "parent_class": "",
        "inherits_space_anim_instance": False,
        "compiled": False,
        "compile_api": "skipped",
        "compiled_anim_node_count": 0,
        "passes_has_populated_anim_graph": False,
        "animgraph_wiring_status": "missing_animbp",
        "fallback_active": True,
        "planned_chain": body_planned_chain,
        "wired_nodes": [],
        "saved": False,
    }

    if body_bp is not None:
        # 1. Verify / reparent to USpaceAnimInstance
        cur_parent = None
        try:
            cur_parent = body_bp.get_editor_property("parent_class")
        except Exception:
            cur_parent = None
        parent_name = str(cur_parent.get_path_name()) if (cur_parent is not None and hasattr(cur_parent, "get_path_name")) else str(cur_parent or "")
        inherits_space = "SpaceAnimInstance" in parent_name or (space_anim_cls is not None and cur_parent == space_anim_cls)

        if not inherits_space and space_anim_cls is not None:
            bpel = getattr(unreal, "BlueprintEditorLibrary", None)
            if bpel is not None and hasattr(bpel, "reparent_blueprint"):
                try:
                    bpel.reparent_blueprint(body_bp, space_anim_cls)
                    inherits_space = True
                    parent_name = SPACE_ANIM_INSTANCE_CLASS_PATH
                except Exception as exc:
                    _warn(f"Reparent notice for {BODY_ANIM_BP_PATH}: {exc}")

        body_info["parent_class"] = parent_name or SPACE_ANIM_INSTANCE_CLASS_PATH
        body_info["inherits_space_anim_instance"] = inherits_space

        # 2. Check existing compiled node count before attempting Python graph mutations
        pre_count = _count_compiled_anim_nodes_ue(body_bp)
        if pre_count >= MIN_COMPILED_ANIM_NODES:
            wire_res = {"status": "already_populated", "wired_nodes": [], "missing_node_classes": []}
        else:
            cr_asset = _ue_load_asset(CONTROL_RIG_FBIK_PATH)
            psd_default = _ue_load_asset(f"{POSE_SEARCH_DB_FOLDER}/PSD_Unarmed_WalkRelaxed")
            body_node_specs = [
                {
                    "role": "pose_source",
                    "preferred_classes": ("AnimGraphNode_MotionMatching", "AnimGraphNode_PoseSearch", "AnimGraphNode_SequencePlayer"),
                    "properties": {"database": psd_default},
                },
                {
                    "role": "default_slot",
                    "preferred_classes": ("AnimGraphNode_Slot",),
                    "properties": {"slot_name": "DefaultSlot"},
                },
                {
                    "role": "upper_body_blend",
                    "preferred_classes": ("AnimGraphNode_LayeredBoneBlend",),
                    "properties": {},
                },
                {
                    "role": "control_rig_fbik",
                    "preferred_classes": ("AnimGraphNode_ControlRig",),
                    "properties": {"control_rig_class": cr_asset},
                },
                {
                    "role": "seat_pelvis_align",
                    "preferred_classes": ("AnimGraphNode_ModifyBone",),
                    "optional": True,
                    "properties": {
                        "bone_to_modify": "pelvis",
                        "translation_property": "SeatPelvisOffsetZ",
                    },
                },
                {
                    "role": "left_hand_two_bone_ik",
                    "preferred_classes": ("AnimGraphNode_TwoBoneIK",),
                    "optional": True,
                    "properties": {
                        "ik_bone": "hand_l",
                        "effector_location_property": "LeftHandIKTargetWorld",
                        "effector_rotation_property": "LeftHandIKRotationWorld",
                        "alpha_property": "LeftHandIKAlpha",
                    },
                },
            ]
            wire_res = _attempt_wire_animgraph_nodes_ue(body_bp, body_node_specs, api_probe)

        _ue_stamp_metadata(
            body_bp,
            {
                "SpaceGameParentClass": SPACE_ANIM_INSTANCE_CLASS_PATH,
                "SpaceGameControlRig": CONTROL_RIG_FBIK_PATH,
                "SpaceGameChooserTable": CHOOSER_TABLE_PATH,
                "SpaceGameMontageSlots": ",".join(BODY_MONTAGE_SLOTS),
                "SpaceGameAnimGraphRecipe": body_planned_chain,
                "SpaceGameLeftHandIKBindings": "hand_l:LeftHandIKTargetWorld,LeftHandIKRotationWorld,LeftHandIKAlpha",
                "SpaceGameSeatPelvisBindings": "pelvis:SeatPelvisOffsetZ",
            },
        )
        compiled_ok, compile_api = _compile_blueprint_ue(body_bp)
        post_count = _count_compiled_anim_nodes_ue(body_bp)
        passes_gate = bool(inherits_space and post_count >= MIN_COMPILED_ANIM_NODES)
        saved = _ue_save_asset(body_bp, BODY_ANIM_BP_PATH)

        body_info.update(
            {
                "compiled": compiled_ok,
                "compile_api": compile_api,
                "compiled_anim_node_count": post_count,
                "passes_has_populated_anim_graph": passes_gate,
                "animgraph_wiring_status": wire_res["status"],
                "fallback_active": not passes_gate,
                "wired_nodes": wire_res["wired_nodes"],
                "missing_node_classes": wire_res["missing_node_classes"],
                "saved": saved,
            }
        )

    # --- Face AnimBP ---
    face_bp = _ue_load_asset(FACE_ANIM_BP_PATH)
    face_info: dict[str, Any] = {
        "asset_path": FACE_ANIM_BP_PATH,
        "exists": face_bp is not None,
        "parent_class": "/Script/Engine.AnimInstance",
        "compiled": False,
        "compile_api": "skipped",
        "compiled_anim_node_count": 0,
        "passes_has_populated_anim_graph": False,
        "animgraph_wiring_status": "missing_animbp",
        "fallback_active": True,
        "planned_chain": face_planned_chain,
        "wired_nodes": [],
        "saved": False,
    }

    if face_bp is not None:
        pre_face_count = _count_compiled_anim_nodes_ue(face_bp)
        if pre_face_count >= MIN_COMPILED_ANIM_NODES:
            face_wire = {"status": "already_populated", "wired_nodes": [], "missing_node_classes": []}
        else:
            neutral_pose = _ue_load_asset(FACE_MOOD_POSE_ASSETS[0])
            face_node_specs = [
                {
                    "role": "copy_pose_from_mesh",
                    "preferred_classes": ("AnimGraphNode_CopyPoseFromMesh",),
                    "properties": {"use_attached_parent": True},
                },
                {
                    "role": "rig_logic",
                    "preferred_classes": ("AnimGraphNode_RigLogic",),
                    "properties": {},
                },
                {
                    "role": "mood_pose_blend",
                    "preferred_classes": ("AnimGraphNode_PoseBlendNode",),
                    "properties": {"pose_asset": neutral_pose},
                },
            ]
            face_wire = _attempt_wire_animgraph_nodes_ue(face_bp, face_node_specs, api_probe)

        _ue_stamp_metadata(
            face_bp,
            {
                "SpaceGameFaceMoodPoseAssets": ",".join(FACE_MOOD_POSE_ASSETS),
                "SpaceGameAnimGraphRecipe": face_planned_chain,
            },
        )
        face_compiled, face_compile_api = _compile_blueprint_ue(face_bp)
        post_face_count = _count_compiled_anim_nodes_ue(face_bp)
        face_passes = bool(post_face_count >= MIN_COMPILED_ANIM_NODES)
        face_saved = _ue_save_asset(face_bp, FACE_ANIM_BP_PATH)

        face_info.update(
            {
                "compiled": face_compiled,
                "compile_api": face_compile_api,
                "compiled_anim_node_count": post_face_count,
                "passes_has_populated_anim_graph": face_passes,
                "animgraph_wiring_status": face_wire["status"],
                "fallback_active": not face_passes,
                "wired_nodes": face_wire["wired_nodes"],
                "missing_node_classes": face_wire["missing_node_classes"],
                "saved": face_saved,
            }
        )

    return {
        "mode": "ue5_editor_python",
        "exposed_apis": api_probe,
        "body_animbp": body_info,
        "face_animbp": face_info,
    }


# ---------------------------------------------------------------------------
# Stage 3 — Orchestrator & Deterministic Report Export
# ---------------------------------------------------------------------------


def run_populate_and_wire_pipeline(
    *,
    manifest_path: Path = MANIFEST_PATH,
    combat_spec_path: Path = COMBAT_SPEC_PATH,
    offline_validate: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Executes offline contract audit + Stage 1 (11 DBs) + Stage 2 (AnimBPs) + Stage 3 (Verify)."""
    validation = validate_offline_contract(manifest_path, combat_spec_path)
    db_registry = load_manifest_database_registry(manifest_path) if manifest_path.is_file() else {}

    effective_dry_run = bool(dry_run or offline_validate or not HAS_UNREAL)
    clip_discovery = (
        discover_anim_sequences_ue()
        if (HAS_UNREAL and not effective_dry_run)
        else {
            "scanned_roots": list(CLIP_SCAN_ROOTS),
            "per_root_counts": {r: 0 for r in CLIP_SCAN_ROOTS},
            "clip_source_mode": "offline_dry_run",
            "clips": [],
            "total_clips_discovered": 0,
        }
    )

    stage1 = populate_pose_search_databases_ue(
        db_registry,
        clip_discovery=clip_discovery,
        dry_run=effective_dry_run,
    )
    stage2 = wire_and_compile_animbps_ue(
        stage1_result=stage1,
        dry_run=effective_dry_run,
    )

    body_ready = bool(stage2["body_animbp"]["passes_has_populated_anim_graph"])
    face_ready = bool(stage2["face_animbp"]["passes_has_populated_anim_graph"])
    dbs_populated = int(stage1["databases_populated_count"])
    total_attached = int(stage1["total_clips_in_all_dbs"])
    fallback_active = bool(stage2["body_animbp"]["fallback_active"])
    ready_to_render = bool(validation["passed"] and (dbs_populated > 0 or not HAS_UNREAL or effective_dry_run))

    recommended_flags: list[str] = []
    if body_ready:
        recommended_flags.append("-UseMetaHumanBodyAnimBP")
    if face_ready:
        recommended_flags.append("-UseMetaHumanFaceAnimBP")

    stage3 = {
        "all_11_databases_valid": bool(validation["passed"] and validation.get("database_count") == 11),
        "databases_populated_count": dbs_populated,
        "databases_total_count": len(CANONICAL_DATABASE_ORDER),
        "total_clips_in_all_dbs": total_attached,
        "body_animbp_ready": body_ready,
        "face_animbp_ready": face_ready,
        "fallback_active": fallback_active,
        "ready_to_render": ready_to_render,
        "recommended_launch_flags": recommended_flags,
        "runtime_note": (
            "ABP_SpaceMetaHuman_Body passes HasPopulatedAnimGraph() (>= 2 AnimNodes); safe to pass -UseMetaHumanBodyAnimBP."
            if body_ready
            else "USpaceAnimInstance C++ fallback remains seamlessly active until ABP_SpaceMetaHuman_Body has >= 2 compiled AnimNodes."
        ),
    }

    mode = (
        "offline_validate"
        if offline_validate
        else ("offline_dry_run" if not HAS_UNREAL else ("ue5_dry_run" if dry_run else "ue5_editor_python"))
    )

    return {
        "schema": "spacegame_gasp_populate_animbp_report_v1",
        "mode": mode,
        "has_unreal": HAS_UNREAL,
        "validation": validation,
        "stage1_databases": stage1,
        "stage2_animbps": stage2,
        "stage3_verification": stage3,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Zero-Manual-Click Post-Download GASP Database Populator & MetaHuman AnimBP Wirer."
    )
    parser.add_argument(
        "--offline-validate",
        action="store_true",
        help="Validate 11-DB schema alignment and deterministic clip bucketing offline (env: SPACEGAME_OFFLINE_VALIDATE=1).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run discovery & classification without mutating UE assets (env: SPACEGAME_DRY_RUN=1).",
    )
    parser.add_argument(
        "--out",
        "--json-out",
        dest="out",
        type=Path,
        default=None,
        help="Optional path for JSON report (defaults to Saved/Reports/gasp_populate_animbp_report.json in UE mode; env: SPACEGAME_JSON_OUT / SPACEGAME_OUT).",
    )
    args, _unknown = parser.parse_known_args(argv)

    offline_validate = bool(args.offline_validate or _env_bool("SPACEGAME_OFFLINE_VALIDATE", False))
    dry_run = bool(args.dry_run or _env_bool("SPACEGAME_DRY_RUN", False))
    env_out = (os.environ.get("SPACEGAME_JSON_OUT") or os.environ.get("SPACEGAME_OUT") or "").strip()

    report = run_populate_and_wire_pipeline(
        offline_validate=offline_validate,
        dry_run=dry_run,
    )
    val = report["validation"]
    s1 = report["stage1_databases"]
    s2 = report["stage2_animbps"]
    s3 = report["stage3_verification"]

    _log("=== SpaceGame Zero-Manual-Click GASP Database Populator & AnimBP Wirer ===")
    _log(
        f"[Validation] {'PASS' if val['passed'] else 'FAIL'} | "
        f"databases={val.get('database_count', 0)}/11 | "
        f"schemas={val.get('schema_count', 0)}/4 | "
        f"golden_probes={val.get('probe_count', 0)} (all 11 buckets covered)"
    )
    _log(
        f"[Stage 1 ({s1['mode']}, source={s1.get('clip_source_mode', 'unknown')})] "
        f"clips_discovered={s1['total_clips_discovered']} | "
        f"classified={s1['total_clips_classified']} | "
        f"skipped_ao={s1.get('skipped_aim_offset_count', 0)} | "
        f"dbs_populated={s1['databases_populated_count']}/11 | "
        f"total_clips_in_dbs={s1['total_clips_in_all_dbs']}"
    )
    _log(
        f"[Stage 2 ({s2['mode']})] body_animbp={s2['body_animbp']['animgraph_wiring_status']} "
        f"(nodes={s2['body_animbp']['compiled_anim_node_count']}, inherits_SpaceAnim={s2['body_animbp']['inherits_space_anim_instance']}) | "
        f"face_animbp={s2['face_animbp']['animgraph_wiring_status']} "
        f"(nodes={s2['face_animbp']['compiled_anim_node_count']}) | "
        f"fallback_active={s3['fallback_active']}"
    )
    for err in val.get("errors", [])[:20]:
        _warn(f"  ERROR: {err}")

    out_path = args.out or (Path(env_out) if env_out else None)
    if out_path is None and HAS_UNREAL:
        out_path = DEFAULT_REPORT_PATH
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        _log(f"[Report] Wrote GASP populate & AnimBP report to {out_path}")

    if not val["passed"]:
        return 1
    _log("[script] done")
    return 0


if __name__ == "__main__":
    _rc = main()
    if not HAS_UNREAL:
        sys.exit(_rc)
