#!/usr/bin/env python3
"""Verify GASP, MetaHuman, Smart-Object & Combat animation clip coverage for Phase B.

`Tools/unreal/verify_gasp_clip_coverage.py`

Pure offline Python tool (zero UE / Blender / Pillow dependencies) that:
  1. Reads `Content/Animation/SmartObjects/metahuman_anim_manifest.json` and
     `Content/Animation/SmartObjects/combat_cover_and_weapon_stances.json`.
  2. Builds the exact required animation asset catalog across:
       - All 18 Smart-Object interaction recipes (contextual anims + entry/loop/exit montages)
       - All 16 locomotion / prop-carry / seated / combat overlays (PoseSearch DBs +
         expected GASP/retargeted clips + 8-way AimOffset + recoil + cover transitions +
         6 hand-to-hand melee combo montage slots + crate/drink transitions)
       - All 4 RigLogic facial mood presets (Neutral, Cheerful, Defensive, Angry)
  3. Scans target content directories (e.g. `Content/Animation/GASP`,
     `Content/Animation/MetaHuman/Retargeted`, `Content/Animation`) for `.uasset` and
     `.fbx` clips, classifying every requirement as:
       - `PRESENT`
       - `MISSING_EPIC_FAB_GASP`
       - `MISSING_CUSTOM_CONTEXTUAL`
  4. Computes exact Vertical Slice 1 vs Vertical Slice 2 readiness percentages, writes
     a structured JSON report (`Saved/Reports/gasp_clip_coverage_report.json`), and
     prints an actionable Epic Fab download & authoring checklist.

Usage:
    python3 Tools/unreal/verify_gasp_clip_coverage.py
    python3 Tools/unreal/verify_gasp_clip_coverage.py \
        --scan-dirs Content/Animation/GASP Content/Animation/MetaHuman/Retargeted \
        --out Saved/Reports/gasp_clip_coverage_report.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import unreal  # type: ignore[import-not-found]

    HAS_UNREAL = True
except ImportError:
    unreal = None
    HAS_UNREAL = False

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
DEFAULT_COMBAT_SPEC_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"
DEFAULT_CONTENT_ROOT = REPO_ROOT / "Content"
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "gasp_clip_coverage_report.json"

DEFAULT_SCAN_DIRS: Tuple[Path, ...] = (
    DEFAULT_CONTENT_ROOT / "Animation",
    DEFAULT_CONTENT_ROOT / "Animation" / "GASP",
    DEFAULT_CONTENT_ROOT / "Animation" / "GASP" / "RawClips",
    DEFAULT_CONTENT_ROOT / "Animation" / "MetaHuman" / "Retargeted",
)


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    return raw in ("1", "true", "yes", "on")


def _log(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log(msg)
    else:
        print(msg)

STATUS_PRESENT = "PRESENT"
STATUS_MISSING_GASP = "MISSING_EPIC_FAB_GASP"
STATUS_MISSING_CUSTOM = "MISSING_CUSTOM_CONTEXTUAL"

VS2_SLOT_KINDS = frozenset({"lie_bunk_sleep", "sit_turret_gunner"})
VS2_OVERLAYS = frozenset({
    "ArmedPatrolRifleLow",
    "ArmedAimRifle",
    "CombatCoverLow",
    "CombatCoverHigh",
    "HandToHandGuard",
})


@dataclass
class ClipRequirement:
    asset_path: str
    asset_name: str
    pillar: str          # "smart_object_recipe" | "locomotion_overlay" | "facial_mood"
    owner_id: str        # slot_kind, overlay_id, or mood name
    role: str            # e.g. "entry_montage", "loop_variant", "pose_search_database", "aim_offset"
    vertical_slice: str  # "VS1" or "VS2"
    missing_category: str  # STATUS_MISSING_GASP or STATUS_MISSING_CUSTOM
    fab_pack_id: str     # bucket for actionable download/authoring checklist


def _asset_stem(ue_asset_path: str) -> str:
    """Extract UE asset basename without `/Game/.../` prefix or `.AssetName` suffix."""
    tail = ue_asset_path.rsplit("/", 1)[-1]
    if "." in tail:
        tail = tail.split(".", 1)[0]
    return tail


def _normalize_ue_path(ue_asset_path: str) -> str:
    """Normalize `/Game/Foo/Bar.Bar` -> `/Game/Foo/Bar`."""
    if "." in ue_asset_path.rsplit("/", 1)[-1]:
        prefix, tail = ue_asset_path.rsplit("/", 1)
        return f"{prefix}/{tail.split('.', 1)[0]}"
    return ue_asset_path


def _classify_missing_source(ue_asset_path: str, pillar: str, vertical_slice: str) -> Tuple[str, str]:
    """Deterministically categorize a missing asset into Epic Fab GASP vs custom contextual + pack id."""
    norm = _normalize_ue_path(ue_asset_path)
    if norm.startswith("/Game/Animation/GASP/"):
        if vertical_slice == "VS2" or "/Combat/" in norm or "PSD_Armed_" in norm or "PSD_Combat_" in norm:
            return STATUS_MISSING_GASP, "fab_combat_rifle_cover_cqc_packs"
        if "/Social/" in norm or "/Carry/" in norm or "/ShipCrew/" in norm or "/Interact/" in norm:
            return STATUS_MISSING_GASP, "fab_civilian_social_and_carry_packs"
        return STATUS_MISSING_GASP, "epic_fab_gasp_core_locomotion"

    if norm.startswith("/Game/Animation/MetaHuman/Locomotion/"):
        if "CarryCrate" in norm or "HoldDrink" in norm or "Seated_" in norm or "OperateWallPanel" in norm:
            return STATUS_MISSING_GASP, "fab_civilian_social_and_carry_packs"
        return STATUS_MISSING_GASP, "epic_fab_gasp_core_locomotion"

    if norm.startswith("/Game/Animation/MetaHuman/Combat/"):
        return STATUS_MISSING_GASP, "fab_combat_rifle_cover_cqc_packs"

    if norm.startswith("/Game/Animation/MetaHuman/FacialMoods/"):
        return STATUS_MISSING_CUSTOM, "spacegame_riglogic_facial_mood_poses"

    if norm.startswith("/Game/Animation/Contextual/"):
        return STATUS_MISSING_CUSTOM, "spacegame_contextual_anim_scenes"

    if norm.startswith("/Game/Animation/Montages/SmartObjects/"):
        if pillar == "facial_mood" or "AM_Talk_" in norm:
            return STATUS_MISSING_CUSTOM, "spacegame_conversation_gesture_montages"
        return STATUS_MISSING_CUSTOM, "spacegame_smart_object_montages"

    return STATUS_MISSING_CUSTOM, "spacegame_custom_animation_assets"


def build_required_clip_catalog(
    manifest: Dict[str, Any],
    combat_spec: Dict[str, Any],
) -> Tuple[List[ClipRequirement], Dict[str, int]]:
    """Build the complete deduplicated Phase B required clip catalog from both canonical JSONs."""
    by_norm_path: Dict[str, ClipRequirement] = {}

    def register(
        asset_path: str,
        pillar: str,
        owner_id: str,
        role: str,
        vertical_slice: str,
    ) -> None:
        if not isinstance(asset_path, str) or not asset_path.startswith("/Game/Animation/"):
            return
        norm = _normalize_ue_path(asset_path)
        miss_cat, pack_id = _classify_missing_source(norm, pillar, vertical_slice)
        existing = by_norm_path.get(norm)
        if existing is not None:
            # Promote VS2 -> VS1 if a clip is also required in Vertical Slice 1!
            if existing.vertical_slice == "VS2" and vertical_slice == "VS1":
                existing.vertical_slice = "VS1"
            return
        by_norm_path[norm] = ClipRequirement(
            asset_path=norm,
            asset_name=_asset_stem(norm),
            pillar=pillar,
            owner_id=owner_id,
            role=role,
            vertical_slice=vertical_slice,
            missing_category=miss_cat,
            fab_pack_id=pack_id,
        )

    # -------------------------------------------------------------------------
    # 1. All 18 Smart-Object interaction recipes (contextual + entry/loop/exit)
    # -------------------------------------------------------------------------
    recipes = manifest.get("slot_kind_recipes", {})
    for slot_kind, rec in recipes.items():
        vs = "VS2" if slot_kind in VS2_SLOT_KINDS else "VS1"
        for ca in rec.get("contextual_anim_assets", []):
            register(ca, "smart_object_recipe", slot_kind, "contextual_anim_scene", vs)
        register(rec.get("entry_montage_asset", ""), "smart_object_recipe", slot_kind, "entry_montage", vs)
        for lp in rec.get("loop_pose_variants", []):
            register(lp, "smart_object_recipe", slot_kind, "loop_variant", vs)
        register(rec.get("exit_montage_asset", ""), "smart_object_recipe", slot_kind, "exit_montage", vs)

    # -------------------------------------------------------------------------
    # 2. All 16 locomotion / prop-carry / seated / combat overlays
    # -------------------------------------------------------------------------
    overlays = manifest.get("locomotion_and_combat_overlays", [])
    for ov in overlays:
        ov_id = str(ov.get("overlay_id", ""))
        vs = "VS2" if ov_id in VS2_OVERLAYS else "VS1"
        register(ov.get("pose_search_database", ""), "locomotion_overlay", ov_id, "pose_search_database", vs)
        for raw_p in ov.get("expected_gasp_import_paths", []):
            register(raw_p, "locomotion_overlay", ov_id, "overlay_clip", vs)

    # Enrich combat & prop-carry overlays from combat_cover_and_weapon_stances.json
    combat_stances = combat_spec.get("armed_and_prop_stances", {})
    for ov_id, st in combat_stances.items():
        vs = "VS2" if ov_id in VS2_OVERLAYS else "VS1"
        register(st.get("pose_search_database", ""), "locomotion_overlay", ov_id, "pose_search_database", vs)

        aim = st.get("aim_offset_8way")
        if isinstance(aim, dict):
            register(aim.get("asset", ""), "locomotion_overlay", ov_id, "aim_offset_8way", vs)

        recoil = st.get("recoil_additive_impulse")
        if isinstance(recoil, dict):
            register(recoil.get("montage_asset", ""), "locomotion_overlay", ov_id, "recoil_additive", vs)

        transitions = st.get("transitions")
        if isinstance(transitions, dict):
            for t_name, t_obj in transitions.items():
                if isinstance(t_obj, dict):
                    register(t_obj.get("montage_asset", ""), "locomotion_overlay", ov_id, f"cover_{t_name}", vs)

        cqc = st.get("cqc_engagement_contract")
        if isinstance(cqc, dict):
            register(cqc.get("contextual_sync_asset", ""), "locomotion_overlay", ov_id, "cqc_paired_sync", vs)

        mslots = st.get("montage_slots")
        if isinstance(mslots, dict):
            for slot_key, slot_val in mslots.items():
                if isinstance(slot_val, dict):
                    register(slot_val.get("asset", ""), "locomotion_overlay", ov_id, f"melee_{slot_key}", vs)

        prop_tr = st.get("prop_transitions")
        if isinstance(prop_tr, dict):
            for tk, tv in prop_tr.items():
                if isinstance(tv, str) and tv.startswith("/Game/Animation/"):
                    register(tv, "locomotion_overlay", ov_id, f"prop_{tk}", vs)

    # Ship seated combat controls cross-references
    ship_controls = combat_spec.get("ship_seated_combat_controls", {})
    for sk, ctrl in ship_controls.items():
        vs = "VS2" if sk in VS2_SLOT_KINDS else "VS1"
        register(ctrl.get("contextual_anim", ""), "smart_object_recipe", sk, "contextual_anim_scene", vs)
        ik = ctrl.get("dual_hand_ik_recipe", {})
        for k, v in ik.items():
            if isinstance(v, str) and v.startswith("/Game/Animation/"):
                register(v, "smart_object_recipe", sk, k, vs)

    # -------------------------------------------------------------------------
    # 3. All 4 RigLogic facial mood presets (Neutral, Cheerful, Defensive, Angry)
    # -------------------------------------------------------------------------
    moods = manifest.get("conversation_mood_presets", {})
    for mood_key, m_obj in moods.items():
        register(m_obj.get("facial_pose_asset", ""), "facial_mood", mood_key, "riglogic_facial_pose", "VS1")
        for g_montage in m_obj.get("upper_body_gesture_montages", []):
            register(g_montage, "facial_mood", mood_key, "gesture_montage", "VS1")

    catalog = sorted(by_norm_path.values(), key=lambda c: (c.vertical_slice, c.pillar, c.owner_id, c.asset_path))
    source_counts = {
        "smart_object_recipes": len(recipes),
        "locomotion_and_combat_overlays": len(overlays),
        "facial_mood_presets": len(moods),
        "combat_stances_spec": len(combat_stances),
    }
    return catalog, source_counts


def scan_animation_directories(
    scan_dirs: Sequence[Path],
    content_root: Path,
) -> Tuple[Dict[str, str], Dict[str, str], List[str]]:
    """Scan directories for `.uasset` and `.fbx` files, returning (by_ue_path, by_stem_lower, scanned_existing)."""
    by_ue_path: Dict[str, str] = {}
    by_stem_lower: Dict[str, str] = {}
    scanned_existing: List[str] = []
    seen_dirs: set[Path] = set()
    resolved_content = content_root.resolve()

    for raw_dir in scan_dirs:
        resolved = raw_dir.resolve()
        if resolved in seen_dirs:
            continue
        seen_dirs.add(resolved)
        if not resolved.is_dir():
            continue
        scanned_existing.append(str(resolved))
        for fp in sorted(resolved.rglob("*")):
            if not fp.is_file():
                continue
            ext = fp.suffix.lower()
            if ext not in (".uasset", ".fbx"):
                continue
            stem_key = fp.stem.lower()
            # Prefer `.uasset` over `.fbx` if both exist for the same clip name.
            if stem_key not in by_stem_lower or ext == ".uasset":
                by_stem_lower[stem_key] = str(fp)
            try:
                rel = fp.resolve().relative_to(resolved_content).with_suffix("")
                ue_path = "/Game/" + rel.as_posix()
                if ue_path not in by_ue_path or ext == ".uasset":
                    by_ue_path[ue_path] = str(fp)
            except ValueError:
                pass

    return by_ue_path, by_stem_lower, scanned_existing


def _pct(num: int, den: int) -> float:
    return round((100.0 * num / den), 2) if den > 0 else 100.0


def _count_disk_assets(target_dir: Path) -> Dict[str, Any]:
    if not target_dir.is_dir():
        return {"exists": False, "uasset_count": 0, "fbx_count": 0}
    uassets = 0
    fbxs = 0
    for fp in target_dir.rglob("*"):
        if not fp.is_file():
            continue
        ext = fp.suffix.lower()
        if ext == ".uasset":
            uassets += 1
        elif ext == ".fbx":
            fbxs += 1
    return {"exists": True, "uasset_count": uassets, "fbx_count": fbxs}


def evaluate_clip_coverage(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    combat_spec_path: Path = DEFAULT_COMBAT_SPEC_PATH,
    scan_dirs: Sequence[Path] = DEFAULT_SCAN_DIRS,
    content_root: Path = DEFAULT_CONTENT_ROOT,
) -> Dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    combat_spec = json.loads(combat_spec_path.read_text(encoding="utf-8"))

    catalog, source_counts = build_required_clip_catalog(manifest, combat_spec)
    by_ue_path, by_stem_lower, scanned_existing = scan_animation_directories(scan_dirs, content_root)
    disk_uasset_inventory = {
        "gasp_raw_clips": _count_disk_assets(content_root / "Animation" / "GASP" / "RawClips"),
        "metahuman_retargeted": _count_disk_assets(content_root / "Animation" / "MetaHuman" / "Retargeted"),
        "animation_root": _count_disk_assets(content_root / "Animation"),
        "mannequin_fallback_anims": _count_disk_assets(content_root / "Characters" / "Mannequins" / "Anims"),
    }

    records: List[Dict[str, Any]] = []
    counts = {
        STATUS_PRESENT: 0,
        STATUS_MISSING_GASP: 0,
        STATUS_MISSING_CUSTOM: 0,
    }

    slice_buckets: Dict[str, Dict[str, int]] = {
        "VS1": {"total": 0, STATUS_PRESENT: 0, STATUS_MISSING_GASP: 0, STATUS_MISSING_CUSTOM: 0},
        "VS2": {"total": 0, STATUS_PRESENT: 0, STATUS_MISSING_GASP: 0, STATUS_MISSING_CUSTOM: 0},
    }
    pillar_buckets: Dict[str, Dict[str, int]] = {
        "smart_object_recipe": {"total": 0, STATUS_PRESENT: 0, STATUS_MISSING_GASP: 0, STATUS_MISSING_CUSTOM: 0},
        "locomotion_overlay": {"total": 0, STATUS_PRESENT: 0, STATUS_MISSING_GASP: 0, STATUS_MISSING_CUSTOM: 0},
        "facial_mood": {"total": 0, STATUS_PRESENT: 0, STATUS_MISSING_GASP: 0, STATUS_MISSING_CUSTOM: 0},
    }
    missing_by_pack: Dict[str, List[str]] = {}

    for req in catalog:
        found_file = by_ue_path.get(req.asset_path) or by_stem_lower.get(req.asset_name.lower())
        if found_file is not None:
            status = STATUS_PRESENT
        else:
            status = req.missing_category
            missing_by_pack.setdefault(req.fab_pack_id, []).append(req.asset_path)

        counts[status] += 1
        sb = slice_buckets[req.vertical_slice]
        sb["total"] += 1
        sb[status] += 1

        pb = pillar_buckets[req.pillar]
        pb["total"] += 1
        pb[status] += 1

        rec = asdict(req)
        rec["status"] = status
        rec["resolved_disk_path"] = found_file
        records.append(rec)

    pack_metadata: Dict[str, Dict[str, str]] = {
        "epic_fab_gasp_core_locomotion": {
            "title": "Epic Game Animation Sample Project (GASP — Free on Fab)",
            "source": "Fab (Epic Games, Free) -> Content/Animation/GASP -> batch retarget via RTG_GASP_To_MetaHuman",
            "vertical_slice": "VS1",
            "action": "Download GASP in Fab, copy UEFN locomotion clips to Content/Animation/GASP/RawClips, then run build_metahuman_retarget_and_rig.py on AWS UE 5.8.",
        },
        "fab_civilian_social_and_carry_packs": {
            "title": "Civilian, Sitting, Bar/Social & Crate-Carry Mocap Packs (Fab / MoCap Online)",
            "source": "Fab (MoCap Online Civilian/Social/Sitting Pro) -> IK Retarget to metahuman_base_skel",
            "vertical_slice": "VS1",
            "action": "Import civilian sit/bar/booth/cushion/console/crate FBX clips into Content/Animation/GASP/RawClips and retarget onto metahuman_base_skel.",
        },
        "fab_combat_rifle_cover_cqc_packs": {
            "title": "Rifle, Tactical Cover & Hand-to-Hand CQC Mocap Packs (Fab / MoCap Online / Kubold)",
            "source": "Fab (Rifle Pro + Cover + Unarmed CQC) -> Content/Animation/MetaHuman/Combat",
            "vertical_slice": "VS2",
            "action": "Import rifle low-ready/ADS 8-way strafe, low/high cover peeks, and CQC melee combo FBX clips for Vertical Slice 2.",
        },
        "spacegame_contextual_anim_scenes": {
            "title": "SpaceGame Smart-Object ContextualAnimSceneAssets (CA_*)",
            "source": "Generated in UE 5.8 via Tools/unreal/build_smart_object_contextual_anims.py",
            "vertical_slice": "VS1+VS2",
            "action": "Run `python3 Tools/cloud_ue.py script Tools/unreal/build_smart_object_contextual_anims.py` after enabling ContextualAnimation plugin.",
        },
        "spacegame_smart_object_montages": {
            "title": "Smart-Object Enter/Loop/Exit AnimMontages (AM_*)",
            "source": "Built in UE 5.8 from retargeted civilian & ship-crew clips",
            "vertical_slice": "VS1+VS2",
            "action": "Wrap retargeted sit/console/crate/ship-station sequences into AnimMontages under /Game/Animation/Montages/SmartObjects/.",
        },
        "spacegame_conversation_gesture_montages": {
            "title": "Upper-Body Conversational Gesture Montages (AM_Talk_*)",
            "source": "Layered on spine_02 for Neutral/Cheerful/Defensive/Angry turns",
            "vertical_slice": "VS1",
            "action": "Author or retarget 8 upper-body talk/nod/laugh/cross-arms/point montages under /Game/Animation/Montages/SmartObjects/.",
        },
        "spacegame_riglogic_facial_mood_poses": {
            "title": "MetaHuman RigLogic Facial Mood PoseAssets (PA_MH_Mood_*)",
            "source": "Driven by metahuman_anim_manifest.json riglogic_curves on Face_Archetype_Skeleton",
            "vertical_slice": "VS1",
            "action": "Bake the 4 calibrated RigLogic expression PoseAssets (Neutral, Cheerful, Defensive, Angry) under /Game/Animation/MetaHuman/FacialMoods/.",
        },
    }

    checklist: List[Dict[str, Any]] = []
    for pack_id, meta in pack_metadata.items():
        missing_assets = sorted(missing_by_pack.get(pack_id, []))
        checklist.append({
            "pack_id": pack_id,
            "title": meta["title"],
            "vertical_slice": meta["vertical_slice"],
            "source": meta["source"],
            "missing_count": len(missing_assets),
            "status": "COMPLETE" if not missing_assets else "ACTION_REQUIRED",
            "action": meta["action"],
            "sample_missing_assets": missing_assets[:8],
        })

    total_req = len(catalog)
    vs1 = slice_buckets["VS1"]
    vs2 = slice_buckets["VS2"]

    report: Dict[str, Any] = {
        "schema": "spacegame_gasp_clip_coverage_v1",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_contracts": {
            "metahuman_anim_manifest": str(manifest_path),
            "combat_cover_and_weapon_stances": str(combat_spec_path),
        },
        "source_coverage_counts": source_counts,
        "scan_directories_requested": [str(p) for p in scan_dirs],
        "scan_directories_existing": scanned_existing,
        "disk_uasset_inventory": disk_uasset_inventory,
        "summary": {
            "total_required_assets": total_req,
            "present": counts[STATUS_PRESENT],
            "missing_epic_fab_gasp": counts[STATUS_MISSING_GASP],
            "missing_custom_contextual": counts[STATUS_MISSING_CUSTOM],
            "overall_readiness_pct": _pct(counts[STATUS_PRESENT], total_req),
        },
        "vertical_slice_readiness": {
            "VS1": {
                "total": vs1["total"],
                "present": vs1[STATUS_PRESENT],
                "missing_epic_fab_gasp": vs1[STATUS_MISSING_GASP],
                "missing_custom_contextual": vs1[STATUS_MISSING_CUSTOM],
                "readiness_pct": _pct(vs1[STATUS_PRESENT], vs1["total"]),
            },
            "VS2": {
                "total": vs2["total"],
                "present": vs2[STATUS_PRESENT],
                "missing_epic_fab_gasp": vs2[STATUS_MISSING_GASP],
                "missing_custom_contextual": vs2[STATUS_MISSING_CUSTOM],
                "readiness_pct": _pct(vs2[STATUS_PRESENT], vs2["total"]),
            },
        },
        "pillar_breakdown": {
            k: {
                "total": b["total"],
                "present": b[STATUS_PRESENT],
                "missing_epic_fab_gasp": b[STATUS_MISSING_GASP],
                "missing_custom_contextual": b[STATUS_MISSING_CUSTOM],
                "readiness_pct": _pct(b[STATUS_PRESENT], b["total"]),
            }
            for k, b in pillar_buckets.items()
        },
        "epic_fab_download_checklist": checklist,
        "assets": records,
    }
    return report


def format_console_summary(report: Dict[str, Any]) -> str:
    s = report["summary"]
    vs1 = report["vertical_slice_readiness"]["VS1"]
    vs2 = report["vertical_slice_readiness"]["VS2"]
    sc = report["source_coverage_counts"]

    inv = report.get("disk_uasset_inventory", {})
    raw_u = inv.get("gasp_raw_clips", {}).get("uasset_count", 0)
    ret_u = inv.get("metahuman_retargeted", {}).get("uasset_count", 0)
    fb_u = inv.get("mannequin_fallback_anims", {}).get("uasset_count", 0)

    lines: List[str] = [
        "=" * 84,
        "SPACEGAME PHASE B — GASP & METAHUMAN ANIMATION CLIP COVERAGE REPORT",
        "=" * 84,
        f"  Contracts indexed : {sc['smart_object_recipes']} Smart-Object recipes | "
        f"{sc['locomotion_and_combat_overlays']} overlays | {sc['facial_mood_presets']} RigLogic moods",
        f"  On-Disk .uassets  : GASP/RawClips={raw_u} | MetaHuman/Retargeted={ret_u} | MannequinFallback={fb_u}",
        f"  Total Required    : {s['total_required_assets']} unique animation assets",
        f"  PRESENT           : {s['present']} ({s['overall_readiness_pct']:.2f}%)",
        f"  MISSING_FAB_GASP  : {s['missing_epic_fab_gasp']}",
        f"  MISSING_CUSTOM    : {s['missing_custom_contextual']}",
        "-" * 84,
        f"  Vertical Slice 1 (Civilian Core) : {vs1['present']:3d}/{vs1['total']:3d} PRESENT "
        f"({vs1['readiness_pct']:6.2f}%) | Fab/GASP missing={vs1['missing_epic_fab_gasp']} | Custom missing={vs1['missing_custom_contextual']}",
        f"  Vertical Slice 2 (Combat/Bunk)   : {vs2['present']:3d}/{vs2['total']:3d} PRESENT "
        f"({vs2['readiness_pct']:6.2f}%) | Fab/GASP missing={vs2['missing_epic_fab_gasp']} | Custom missing={vs2['missing_custom_contextual']}",
        "-" * 84,
        "ACTIONABLE EPIC FAB DOWNLOAD & AUTHORING CHECKLIST:",
    ]
    for item in report["epic_fab_download_checklist"]:
        lines.append(
            f"  [{item['status']:15s}] ({item['vertical_slice']:7s}) {item['title']} "
            f"— {item['missing_count']} missing"
        )
        if item["missing_count"] > 0:
            lines.append(f"      -> {item['action']}")
    lines.append("=" * 84)
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Verify GASP / MetaHuman / Smart-Object / Combat animation clip coverage."
    )
    ap.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help=f"Path to metahuman_anim_manifest.json (default: {DEFAULT_MANIFEST_PATH}).",
    )
    ap.add_argument(
        "--combat-spec",
        type=Path,
        default=DEFAULT_COMBAT_SPEC_PATH,
        help=f"Path to combat_cover_and_weapon_stances.json (default: {DEFAULT_COMBAT_SPEC_PATH}).",
    )
    ap.add_argument(
        "--content-root",
        type=Path,
        default=DEFAULT_CONTENT_ROOT,
        help=f"UE Content root corresponding to /Game/ (default: {DEFAULT_CONTENT_ROOT}).",
    )
    ap.add_argument(
        "--scan-dirs",
        nargs="+",
        type=Path,
        default=list(DEFAULT_SCAN_DIRS),
        help="One or more directories to scan recursively for .uasset / .fbx clips.",
    )
    ap.add_argument(
        "--out",
        "--json-out",
        dest="out",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help=f"Output JSON report path (default: {DEFAULT_REPORT_PATH}; env: SPACEGAME_JSON_OUT).",
    )
    ap.add_argument(
        "--strict-vs1",
        action="store_true",
        help="Return non-zero exit code if Vertical Slice 1 readiness < 100%% (env: SPACEGAME_STRICT_VS1=1).",
    )
    ap.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress console summary output (env: SPACEGAME_QUIET=1).",
    )
    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    args, _unknown = build_arg_parser().parse_known_args(argv)
    env_out = os.environ.get("SPACEGAME_JSON_OUT", "").strip()
    env_scan = os.environ.get("SPACEGAME_SCAN_DIRS", "").strip()
    strict_vs1 = bool(args.strict_vs1 or _env_bool("SPACEGAME_STRICT_VS1", False))
    quiet = bool(args.quiet or _env_bool("SPACEGAME_QUIET", False))

    out_path = Path(env_out) if (env_out and args.out == DEFAULT_REPORT_PATH) else args.out
    scan_dirs = list(args.scan_dirs)
    if env_scan and args.scan_dirs == list(DEFAULT_SCAN_DIRS):
        scan_dirs = [Path(tok.strip()) for tok in env_scan.split(",") if tok.strip()]

    report = evaluate_clip_coverage(
        manifest_path=args.manifest,
        combat_spec_path=args.combat_spec,
        scan_dirs=scan_dirs,
        content_root=args.content_root,
    )
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if not quiet:
        _log(format_console_summary(report))
        if out_path is not None:
            _log(f"Report written: {out_path}")

    if strict_vs1 and report["vertical_slice_readiness"]["VS1"]["readiness_pct"] < 100.0:
        return 1
    if HAS_UNREAL or not quiet:
        _log("[script] done")
    return 0


if __name__ == "__main__":
    _rc = main()
    if not HAS_UNREAL:
        raise SystemExit(_rc)
