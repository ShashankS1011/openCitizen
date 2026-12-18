#!/usr/bin/env python3
"""Zero-Friction Fab GASP / Lyra / Mixamo Animation Clip Staging & Ingestion Tool.

`Tools/unreal/stage_fab_gasp_and_lyra_clips.py`

Extracts ONLY lightweight animation `.uasset`s from downloaded Epic Fab sample projects
(e.g. `~/Downloads/GameAnimationSample`, `~/Downloads/LyraStarterGame`) into canonical
`Content/Animation/GASP/RawClips/<bucket>/` folders — strictly skipping multi-GB `.umap`
levels, static/skeletal meshes, textures, audio, Niagara VFX, and `DerivedDataCache`/`Saved`/
`Intermediate` directories — plus stages optional Mixamo `.fbx` clips from
`SourceAssets/mocap_fbx/` into `SourceAssets/generated/mocap_staged/<bucket>/`.

Computes live coverage against SpaceGame's canonical `184`-clip Phase B manifest
(`141` Vertical Slice 1 / `43` Vertical Slice 2) via `verify_gasp_clip_coverage.py`
and prints the exact 3 next-step AWS UE 5.8.4 commands.

Usage:
    # Safe dry-run preview (default — zero files copied or mutated!):
    python3 Tools/unreal/stage_fab_gasp_and_lyra_clips.py \
        --gasp-dir ~/Downloads/GameAnimationSample \
        --lyra-dir ~/Downloads/LyraStarterGame \
        --dry-run

    # Apply idempotent staging & write manifests:
    python3 Tools/unreal/stage_fab_gasp_and_lyra_clips.py \
        --gasp-dir ~/Downloads/GameAnimationSample \
        --lyra-dir ~/Downloads/LyraStarterGame \
        --mixamo-fbx-dir SourceAssets/mocap_fbx \
        --apply \
        --json-out Saved/Reports/fab_staging_report.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
UNREAL_TOOLS_DIR = Path(__file__).resolve().parent
if str(UNREAL_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(UNREAL_TOOLS_DIR))

import verify_gasp_clip_coverage as clip_cov  # noqa: E402

DEFAULT_DEST_DIR = REPO_ROOT / "Content" / "Animation" / "GASP" / "RawClips"
DEFAULT_FBX_DEST_DIR = REPO_ROOT / "SourceAssets" / "generated" / "mocap_staged"
DEFAULT_CONTENT_ROOT = REPO_ROOT / "Content"
DEFAULT_MANIFEST_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
DEFAULT_COMBAT_SPEC_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "combat_cover_and_weapon_stances.json"

FAB_MANIFEST_FILENAME = "staged_fab_manifest.json"
MIXAMO_MANIFEST_FILENAME = "staged_mixamo_manifest.json"

CANONICAL_BUCKETS: Tuple[str, ...] = (
    "Locomotion/Walk",
    "Locomotion/Jog",
    "Carry",
    "Social",
    "Interact",
    "ShipCrew",
    "Combat/Rifle",
    "Combat/Cover",
    "Combat/CQC",
)

# Directories strictly excluded anywhere in a downloaded UE5 sample project tree.
EXCLUDED_DIR_NAMES: frozenset[str] = frozenset(
    {
        "deriveddatacache",
        "saved",
        "intermediate",
        "binaries",
        "build",
        "platforms",
        "config",
        "source",
        ".git",
        "__pycache__",
        "__macosx",
        "maps",
        "levels",
        "textures",
        "texture",
        "materials",
        "material",
        "audio",
        "sounds",
        "sound",
        "sfx",
        "music",
        "vfx",
        "fx",
        "niagara",
        "particles",
        "ui",
        "widgets",
        "hud",
        "fonts",
        "environment",
        "environments",
        "props",
        "architecture",
        "foliage",
        "landscape",
        "lighting",
        "cinematics",
        "sequencer",
        "movies",
        "meshes",
        "staticmeshes",
        "skeletalmeshes",
        "developers",
        "collections",
        "__externalactors__",
        "__externalobjects__",
        "externalactors",
        "externalobjects",
    }
)

# Non-animation UE5 asset filename prefixes (skipped even inside animation folders!).
# Note: `MF_` is intentionally NOT excluded because UE5 Mannequin/GASP clips use `MF_Walk_*` / `MF_Jog_*`!
NON_ANIM_PREFIXES: Tuple[str, ...] = (
    "t_",
    "m_",
    "mi_",
    "ml_",
    "mpc_",
    "sm_",
    "sk_",
    "skm_",
    "phys_",
    "pa_phys",
    "bp_",
    "abp_",
    "ali_",
    "w_",
    "wbp_",
    "ns_",
    "ne_",
    "s_",
    "sc_",
    "sfx_",
    "mss_",
    "l_",
    "lv_",
    "da_",
    "dt_",
    "e_",
    "f_",
    "bpi_",
    "pc_",
    "gm_",
    "gs_",
    "ps_",
    "ga_",
    "ge_",
    "gc_",
    "imc_",
    "ia_",
)

# Positive UE5 animation asset filename prefixes.
ANIM_PREFIXES: Tuple[str, ...] = (
    "a_",
    "mm_",
    "as_",
    "am_",
    "mf_",
    "anim_",
    "ao_",
    "bs_",
    "pa_",
    "pose_",
    "psd_",
    "pss_",
    "ct_",
    "cr_",
    "ca_",
    "rtg_",
    "ikr_",
    "ik_",
    "idle_",
    "walk_",
    "jog_",
    "run_",
    "sprint_",
    "strafe_",
    "crouch_",
    "turn_",
    "pivot_",
    "start_",
    "stop_",
    "jump_",
    "fall_",
    "land_",
    "vault_",
    "mantle_",
    "hurdle_",
    "traversal_",
    "sit_",
    "stand_",
    "carry_",
    "crate_",
    "drink_",
    "eat_",
    "talk_",
    "rifle_",
    "pistol_",
    "cover_",
    "melee_",
    "punch_",
    "cqc_",
    "combat_",
    "reload_",
    "fire_",
    "aim_",
    "recoil_",
)

# Folder path hints that confirm an animation subtree inside GASP / Lyra.
ANIM_PATH_HINTS: frozenset[str] = frozenset(
    {
        "animation",
        "animations",
        "anims",
        "anim",
        "posesearch",
        "pose_search",
        "motionmatching",
        "motion_matching",
        "locomotion",
        "montages",
        "montage",
        "contextual",
        "retargeting",
        "retargeted",
        "databases",
        "choosers",
        "unarmed",
        "rifle",
        "pistol",
        "weapons",
        "combat",
        "cover",
        "cqc",
        "melee",
        "social",
        "carry",
        "interact",
        "shipcrew",
        "traversal",
    }
)

# Ordered deterministic classification rules: first match wins.
# Each keyword is matched on CamelCase/separator token boundaries (single token or `_`-joined phrase),
# preventing false substring hits like `"armed"` inside `"unarmed"`, `"eat"` inside `"breathing"`,
# or `"ads"` inside `"heads"`!
BUCKET_RULES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (
        "Combat/CQC",
        (
            "cqc",
            "melee",
            "punch",
            "jab",
            "hook",
            "kick",
            "parry",
            "grapple",
            "shove",
            "takedown",
            "handtohand",
            "hand_to_hand",
            "brawl",
            "block_melee",
            "unarmed_fight",
        ),
    ),
    (
        "Combat/Cover",
        (
            "cover",
            "blindfire",
            "blind_fire",
            "peek_low",
            "peek_high",
            "peek_left",
            "peek_right",
            "low_cover",
            "high_cover",
            "peek",
        ),
    ),
    (
        "Combat/Rifle",
        (
            "rifle",
            "pistol",
            "carbine",
            "shotgun",
            "weapon",
            "weapons",
            "gun",
            "ads",
            "aimoffset",
            "aim_offset",
            "ao",
            "aim",
            "recoil",
            "reload",
            "fire",
            "shoot",
            "holster",
            "equip",
            "unequip",
            "lowready",
            "low_ready",
            "hipfire",
            "hip_fire",
            "armed",
            "combat",
            "hitreact",
            "hit_react",
            "death",
        ),
    ),
    (
        "ShipCrew",
        (
            "pilot",
            "copilot",
            "helm",
            "hotas",
            "yoke",
            "cockpit",
            "turret",
            "gunner",
            "engineer",
            "engineering",
            "engineering_chair",
            "ship_crew",
            "shipcrew",
            "bunk",
            "sleep",
            "berth",
            "medbay",
        ),
    ),
    (
        "Carry",
        (
            "carry",
            "crate",
            "cargo",
            "haul",
            "pickup",
            "pick_up",
            "drop_crate",
            "twohand",
            "two_hand",
            "tray",
        ),
    ),
    (
        "Social",
        (
            "talk",
            "chat",
            "convo",
            "conversation",
            "gesture",
            "cheerful",
            "defensive",
            "angry",
            "laugh",
            "nod",
            "wave",
            "argue",
            "social",
            "mood",
            "facial",
            "sit",
            "seated",
            "booth",
            "stool",
            "bench",
            "cushion",
            "lounge",
            "chair",
            "bar",
            "diner",
            "drink",
            "glass",
            "mug",
            "cup",
            "bowl",
            "sip",
            "eat",
            "dine",
        ),
    ),
    (
        "Interact",
        (
            "interact",
            "button",
            "keypad",
            "panel",
            "console",
            "terminal",
            "kiosk",
            "workbench",
            "repair",
            "wrench",
            "vendor",
            "counter",
            "intercom",
            "elevator",
            "lift",
            "press",
            "touch",
            "typing",
            "type",
            "operate",
        ),
    ),
    (
        "Locomotion/Jog",
        (
            "jog",
            "run",
            "sprint",
            "dash",
            "hurry",
            "jump",
            "fall",
            "land",
            "vault",
            "mantle",
            "hurdle",
            "traverse",
            "traversal",
        ),
    ),
)

NEXT_STEP_AWS_COMMANDS: Tuple[str, ...] = (
    "python3 Tools/cloud_ue.py sync Content/Animation/GASP/RawClips",
    "python3 Tools/cloud_ue.py phase_b_retarget",
    "python3 Tools/cloud_ue.py phase_b_contextual",
)


@dataclass
class StagedClipRecord:
    source_pack: str           # "gasp" | "lyra" | "mixamo_fbx"
    source_path: str
    source_rel_path: str
    dest_path: str
    dest_rel_path: str
    ue_asset_path: str
    bucket: str
    stem: str
    size_bytes: int
    sha256: str
    action: str                # "WOULD_COPY" | "COPIED" | "UPDATED" | "UNCHANGED"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _resolve_project_scan_roots(input_dir: Path) -> List[Path]:
    """Resolve `<proj>/Content` plus any `<proj>/Plugins/**/Content` trees (e.g. Lyra ShooterCore)."""
    resolved = input_dir.expanduser().resolve()
    if not resolved.is_dir():
        return [resolved]

    content_sub = resolved / "Content"
    if not content_sub.is_dir():
        return [resolved]

    roots: List[Path] = [content_sub]
    plugins_dir = resolved / "Plugins"
    if plugins_dir.is_dir():
        for cand in sorted(plugins_dir.rglob("Content")):
            if not cand.is_dir():
                continue
            rel_parts = [p.lower() for p in cand.relative_to(plugins_dir).parts]
            # Skip build/cache dirs or nested `Content/.../Content` subdirectories.
            if any(p in EXCLUDED_DIR_NAMES for p in rel_parts[:-1]):
                continue
            if "content" in rel_parts[:-1]:
                continue
            roots.append(cand)
    return roots


def _extract_tokens_and_snake(text: str) -> Tuple[frozenset[str], str]:
    """Split CamelCase and punctuation into lowercase tokens + `_`-padded snake string."""
    split_camel = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    split_camel = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", split_camel)
    tokens = [tok for tok in re.split(r"[^a-z0-9]+", split_camel.lower()) if tok]
    return frozenset(tokens), "_" + "_".join(tokens) + "_"


def classify_clip_bucket(rel_path_posix: str, stem: str, source_pack: str) -> str:
    """Deterministically map a clip path + stem into one of the 9 canonical RawClips buckets."""
    combined = f"{rel_path_posix}/{stem}"
    token_set, padded_snake = _extract_tokens_and_snake(combined)

    for bucket, keywords in BUCKET_RULES:
        for kw in keywords:
            if "_" in kw:
                if f"_{kw}_" in padded_snake:
                    return bucket
            else:
                if kw in token_set:
                    return bucket

    # Lyra clips inside ShooterCore / Weapons without explicit unarmed/walk/idle keywords default to Combat/Rifle.
    if source_pack == "lyra" and "unarmed" not in token_set:
        if any(tok in token_set for tok in ("shooter", "weapon", "weapons", "combat")) or "_lyra_gun_" in padded_snake:
            return "Combat/Rifle"

    return "Locomotion/Walk"


def _should_skip_uasset(
    fp: Path,
    rel_parts_lower: Sequence[str],
    max_file_bytes: int,
) -> Optional[str]:
    """Return skip reason string if file should NOT be staged, else None."""
    ext = fp.suffix.lower()
    if ext == ".umap":
        return "excluded_map"
    if ext != ".uasset":
        return "non_uasset"

    # Check parent directories for excluded non-animation trees.
    for part in rel_parts_lower[:-1]:
        if part in EXCLUDED_DIR_NAMES:
            return "excluded_dir"

    stem_lower = fp.stem.lower()
    for bad_prefix in NON_ANIM_PREFIXES:
        if stem_lower.startswith(bad_prefix):
            return "non_anim_prefix"

    try:
        size = fp.stat().st_size
    except OSError:
        return "unreadable_file"

    if size <= 0:
        return "empty_file"
    if size > max_file_bytes:
        return "exceeds_size_limit"

    has_anim_prefix = any(stem_lower.startswith(pfx) for pfx in ANIM_PREFIXES)
    has_anim_dir_hint = any(
        (part in ANIM_PATH_HINTS) or any(h in part for h in ("anim", "posesearch", "motionmatch", "locomotion", "montage"))
        for part in rel_parts_lower[:-1]
    )
    if not (has_anim_prefix or has_anim_dir_hint):
        return "not_animation_candidate"

    return None


def discover_uasset_clips(
    source_root: Path,
    source_pack: str,
    *,
    max_file_mb: float = 25.0,
) -> Tuple[List[Tuple[Path, str, str]], Dict[str, int]]:
    """Scan a downloaded Fab UE5 project (GASP / Lyra) and return animation `.uasset` candidates.

    Automatically scans both `<proj>/Content` and any `<proj>/Plugins/**/Content` subtrees
    (such as Lyra's `Plugins/GameFeatures/ShooterCore/Content/`).

    Returns:
        candidates: list of `(abs_file_path, rel_posix_path, bucket)`
        skipped: dict of skip_reason -> count
    """
    resolved_input = source_root.expanduser().resolve()
    if not resolved_input.is_dir():
        raise FileNotFoundError(f"Source directory not found: {source_root}")

    scan_roots = _resolve_project_scan_roots(resolved_input)
    max_bytes = int(max_file_mb * 1024 * 1024)
    candidates: List[Tuple[Path, str, str]] = []
    skipped: Dict[str, int] = {}

    for scan_root in scan_roots:
        for fp in sorted(scan_root.rglob("*")):
            if not fp.is_file():
                continue
            rel_in_scan = fp.relative_to(scan_root)
            rel_parts_lower = [p.lower() for p in rel_in_scan.parts]
            reason = _should_skip_uasset(fp, rel_parts_lower, max_bytes)
            if reason is not None:
                skipped[reason] = skipped.get(reason, 0) + 1
                continue
            rel_posix = fp.relative_to(resolved_input).as_posix()
            bucket = classify_clip_bucket(rel_posix, fp.stem, source_pack)
            candidates.append((fp, rel_posix, bucket))

    return candidates, skipped


def discover_mixamo_fbx_clips(
    fbx_root: Path,
    *,
    max_file_mb: float = 50.0,
) -> Tuple[List[Tuple[Path, str, str]], Dict[str, int]]:
    """Scan a local Mixamo / raw mocap `.fbx` folder and return categorized clip candidates."""
    resolved = fbx_root.expanduser().resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"Mixamo FBX directory not found: {fbx_root}")

    max_bytes = int(max_file_mb * 1024 * 1024)
    candidates: List[Tuple[Path, str, str]] = []
    skipped: Dict[str, int] = {}

    for fp in sorted(resolved.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(resolved)
        parts_lower = [p.lower() for p in rel.parts]
        if any(p in ("__macosx", ".git", "deriveddatacache", "saved", "intermediate") for p in parts_lower[:-1]):
            skipped["excluded_dir"] = skipped.get("excluded_dir", 0) + 1
            continue
        if fp.name.startswith("._") or fp.name == ".DS_Store":
            skipped["hidden_metadata"] = skipped.get("hidden_metadata", 0) + 1
            continue
        if fp.suffix.lower() != ".fbx":
            skipped["non_fbx"] = skipped.get("non_fbx", 0) + 1
            continue
        size = fp.stat().st_size
        if size <= 0:
            skipped["empty_file"] = skipped.get("empty_file", 0) + 1
            continue
        if size > max_bytes:
            skipped["exceeds_size_limit"] = skipped.get("exceeds_size_limit", 0) + 1
            continue
        rel_posix = rel.as_posix()
        bucket = classify_clip_bucket(rel_posix, fp.stem, "mixamo_fbx")
        candidates.append((fp, rel_posix, bucket))

    return candidates, skipped


def _to_ue_game_path(dest_path: Path, content_root: Path) -> str:
    try:
        rel = dest_path.resolve().relative_to(content_root.resolve()).with_suffix("")
        return "/Game/" + rel.as_posix()
    except ValueError:
        return ""


def _stage_file_batch(
    items: Sequence[Tuple[str, Path, str, str]],
    dest_root: Path,
    *,
    content_root: Path,
    apply_changes: bool,
    ue_import_base: Optional[str] = None,
) -> Tuple[List[StagedClipRecord], Dict[str, int]]:
    """Stage `(source_pack, src_path, src_rel, bucket)` entries idempotently into `dest_root/<bucket>/`."""
    resolved_dest = dest_root.expanduser().resolve()
    records: List[StagedClipRecord] = []
    action_counts: Dict[str, int] = {"COPIED": 0, "UPDATED": 0, "UNCHANGED": 0, "WOULD_COPY": 0, "WOULD_UPDATE": 0}
    claimed_dests: set[str] = set()

    for source_pack, src_path, src_rel, bucket in items:
        bucket_dir = resolved_dest / bucket
        base_stem = src_path.stem
        ext_lower = src_path.suffix.lower()
        dst_path = bucket_dir / f"{base_stem}{ext_lower}"
        if str(dst_path).lower() in claimed_dests:
            # Disambiguate rare same-name collisions across packs or subdirectories deterministically.
            candidate_stem = f"{base_stem}__{source_pack}"
            dst_path = bucket_dir / f"{candidate_stem}{ext_lower}"
            suffix_idx = 2
            while str(dst_path).lower() in claimed_dests:
                dst_path = bucket_dir / f"{candidate_stem}_{suffix_idx}{ext_lower}"
                suffix_idx += 1
        claimed_dests.add(str(dst_path).lower())

        src_size = src_path.stat().st_size
        src_hash = _sha256_file(src_path)

        if dst_path.is_file() and dst_path.stat().st_size == src_size and _sha256_file(dst_path) == src_hash:
            action = "UNCHANGED"
        elif dst_path.is_file():
            if apply_changes:
                bucket_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_path, dst_path)
                action = "UPDATED"
            else:
                action = "WOULD_UPDATE"
        else:
            if apply_changes:
                bucket_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_path, dst_path)
                action = "COPIED"
            else:
                action = "WOULD_COPY"

        action_counts[action] = action_counts.get(action, 0) + 1
        ue_path = _to_ue_game_path(dst_path, content_root)
        if not ue_path and ue_import_base:
            ue_path = f"{ue_import_base.rstrip('/')}/{bucket}/{dst_path.stem}"

        records.append(
            StagedClipRecord(
                source_pack=source_pack,
                source_path=str(src_path),
                source_rel_path=src_rel,
                dest_path=str(dst_path),
                dest_rel_path=f"{bucket}/{dst_path.name}",
                ue_asset_path=ue_path,
                bucket=bucket,
                stem=dst_path.stem,
                size_bytes=src_size,
                sha256=src_hash,
                action=action,
            )
        )

    return records, action_counts


def _compute_projected_manifest_coverage(
    staged_uasset_records: Sequence[StagedClipRecord],
    staged_fbx_records: Sequence[StagedClipRecord],
    *,
    dest_dir: Path,
    fbx_dest_dir: Path,
    content_root: Path,
    manifest_path: Path,
    combat_spec_path: Path,
    apply_changes: bool,
) -> Dict[str, Any]:
    """Compute exact 184-clip Phase B coverage (live on disk when applied, or projected in dry-run)."""
    scan_dirs: List[Path] = [
        content_root / "Animation",
        dest_dir,
        fbx_dest_dir,
    ]
    live_report = clip_cov.evaluate_clip_coverage(
        manifest_path=manifest_path,
        combat_spec_path=combat_spec_path,
        scan_dirs=scan_dirs,
        content_root=content_root,
    )

    if apply_changes or (not staged_uasset_records and not staged_fbx_records):
        return {
            "mode": "applied_on_disk" if apply_changes else "live_on_disk",
            "total_required": live_report["summary"]["total_required_assets"],
            "present": live_report["summary"]["present"],
            "overall_readiness_pct": live_report["summary"]["overall_readiness_pct"],
            "vs1": live_report["vertical_slice_readiness"]["VS1"],
            "vs2": live_report["vertical_slice_readiness"]["VS2"],
        }

    # In --dry-run mode, also project post-apply coverage without touching disk!
    planned_stems = {r.stem.lower() for r in (*staged_uasset_records, *staged_fbx_records)}
    planned_ue = {r.ue_asset_path for r in staged_uasset_records if r.ue_asset_path}

    total_req = live_report["summary"]["total_required_assets"]
    proj_present = 0
    vs_totals = {"VS1": 0, "VS2": 0}
    vs_present = {"VS1": 0, "VS2": 0}
    vs_missing_gasp = {"VS1": 0, "VS2": 0}
    vs_missing_custom = {"VS1": 0, "VS2": 0}

    for rec in live_report["assets"]:
        vs = rec["vertical_slice"]
        vs_totals[vs] = vs_totals.get(vs, 0) + 1
        already_present = rec["status"] == clip_cov.STATUS_PRESENT
        would_match = (rec["asset_path"] in planned_ue) or (rec["asset_name"].lower() in planned_stems)
        if already_present or would_match:
            proj_present += 1
            vs_present[vs] = vs_present.get(vs, 0) + 1
        elif rec["missing_category"] == clip_cov.STATUS_MISSING_GASP:
            vs_missing_gasp[vs] = vs_missing_gasp.get(vs, 0) + 1
        else:
            vs_missing_custom[vs] = vs_missing_custom.get(vs, 0) + 1

    return {
        "mode": "dry_run_projected",
        "total_required": total_req,
        "present": proj_present,
        "overall_readiness_pct": round(100.0 * proj_present / max(total_req, 1), 2),
        "vs1": {
            "total": vs_totals["VS1"],
            "present": vs_present["VS1"],
            "missing_epic_fab_gasp": vs_missing_gasp["VS1"],
            "missing_custom_contextual": vs_missing_custom["VS1"],
            "readiness_pct": round(100.0 * vs_present["VS1"] / max(vs_totals["VS1"], 1), 2),
        },
        "vs2": {
            "total": vs_totals["VS2"],
            "present": vs_present["VS2"],
            "missing_epic_fab_gasp": vs_missing_gasp["VS2"],
            "missing_custom_contextual": vs_missing_custom["VS2"],
            "readiness_pct": round(100.0 * vs_present["VS2"] / max(vs_totals["VS2"], 1), 2),
        },
    }


def _count_by_bucket(records: Sequence[StagedClipRecord]) -> Dict[str, int]:
    counts: Dict[str, int] = {b: 0 for b in CANONICAL_BUCKETS}
    for r in records:
        counts[r.bucket] = counts.get(r.bucket, 0) + 1
    return counts


def run_staging(
    *,
    gasp_dir: Optional[Path] = None,
    lyra_dir: Optional[Path] = None,
    mixamo_fbx_dir: Optional[Path] = None,
    dest_dir: Path = DEFAULT_DEST_DIR,
    fbx_dest_dir: Path = DEFAULT_FBX_DEST_DIR,
    content_root: Path = DEFAULT_CONTENT_ROOT,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    combat_spec_path: Path = DEFAULT_COMBAT_SPEC_PATH,
    apply_changes: bool = False,
    max_file_mb: float = 25.0,
) -> Dict[str, Any]:
    """Run full Fab GASP / Lyra / Mixamo discovery, categorization, idempotent copy, and coverage audit."""
    uasset_inputs: List[Tuple[str, Path, str, str]] = []
    skipped_by_source: Dict[str, Dict[str, int]] = {}
    sources_info: Dict[str, Optional[str]] = {
        "gasp_dir": str(gasp_dir.expanduser().resolve()) if gasp_dir else None,
        "lyra_dir": str(lyra_dir.expanduser().resolve()) if lyra_dir else None,
        "mixamo_fbx_dir": str(mixamo_fbx_dir.expanduser().resolve()) if mixamo_fbx_dir else None,
    }

    if gasp_dir is not None:
        gasp_items, gasp_skipped = discover_uasset_clips(gasp_dir, "gasp", max_file_mb=max_file_mb)
        skipped_by_source["gasp"] = gasp_skipped
        for fp, rel_p, bucket in gasp_items:
            uasset_inputs.append(("gasp", fp, rel_p, bucket))

    if lyra_dir is not None:
        lyra_items, lyra_skipped = discover_uasset_clips(lyra_dir, "lyra", max_file_mb=max_file_mb)
        skipped_by_source["lyra"] = lyra_skipped
        for fp, rel_p, bucket in lyra_items:
            uasset_inputs.append(("lyra", fp, rel_p, bucket))

    fbx_inputs: List[Tuple[str, Path, str, str]] = []
    if mixamo_fbx_dir is not None:
        fbx_items, fbx_skipped = discover_mixamo_fbx_clips(mixamo_fbx_dir, max_file_mb=max_file_mb)
        skipped_by_source["mixamo_fbx"] = fbx_skipped
        for fp, rel_p, bucket in fbx_items:
            fbx_inputs.append(("mixamo_fbx", fp, rel_p, bucket))

    uasset_records, uasset_actions = _stage_file_batch(
        uasset_inputs,
        dest_dir,
        content_root=content_root,
        apply_changes=apply_changes,
    )
    fbx_records, fbx_actions = _stage_file_batch(
        fbx_inputs,
        fbx_dest_dir,
        content_root=content_root,
        apply_changes=apply_changes,
        ue_import_base="/Game/Animation/GASP/RawClips",
    )

    coverage = _compute_projected_manifest_coverage(
        uasset_records,
        fbx_records,
        dest_dir=dest_dir,
        fbx_dest_dir=fbx_dest_dir,
        content_root=content_root,
        manifest_path=manifest_path,
        combat_spec_path=combat_spec_path,
        apply_changes=apply_changes,
    )

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    fab_manifest_path = dest_dir.expanduser().resolve() / FAB_MANIFEST_FILENAME
    mixamo_manifest_path = fbx_dest_dir.expanduser().resolve() / MIXAMO_MANIFEST_FILENAME

    fab_manifest_payload: Dict[str, Any] = {
        "schema": "spacegame_staged_fab_clips_v1",
        "generated_utc": now_utc,
        "mode": "apply" if apply_changes else "dry_run",
        "sources": {k: v for k, v in sources_info.items() if k in ("gasp_dir", "lyra_dir")},
        "dest_dir": str(dest_dir.expanduser().resolve()),
        "canonical_buckets": list(CANONICAL_BUCKETS),
        "summary": {
            "total_uassets_staged": len(uasset_records),
            "total_size_mb": round(sum(r.size_bytes for r in uasset_records) / (1024.0 * 1024.0), 3),
            "actions": uasset_actions,
            "by_bucket": _count_by_bucket(uasset_records),
            "by_source": {
                "gasp": sum(1 for r in uasset_records if r.source_pack == "gasp"),
                "lyra": sum(1 for r in uasset_records if r.source_pack == "lyra"),
            },
            "skipped_by_source": {k: v for k, v in skipped_by_source.items() if k in ("gasp", "lyra")},
        },
        "manifest_coverage": coverage,
        "next_step_aws_commands": list(NEXT_STEP_AWS_COMMANDS),
        "clips": [asdict(r) for r in uasset_records],
    }

    mixamo_manifest_payload: Dict[str, Any] = {
        "schema": "spacegame_staged_mixamo_fbx_v1",
        "generated_utc": now_utc,
        "mode": "apply" if apply_changes else "dry_run",
        "source_dir": sources_info["mixamo_fbx_dir"],
        "dest_dir": str(fbx_dest_dir.expanduser().resolve()),
        "target_ue_import_root": "/Game/Animation/GASP/RawClips",
        "target_retargeter": "/Game/Animation/Retargeting/RTG_GASP_To_MetaHuman",
        "target_skeleton": "/Game/MetaHumans/Common/Female/Tall/NormalWeight/Body/metahuman_base_skel.metahuman_base_skel",
        "summary": {
            "total_fbx_staged": len(fbx_records),
            "total_size_mb": round(sum(r.size_bytes for r in fbx_records) / (1024.0 * 1024.0), 3),
            "actions": fbx_actions,
            "by_bucket": _count_by_bucket(fbx_records),
            "skipped": skipped_by_source.get("mixamo_fbx", {}),
        },
        "clips": [asdict(r) for r in fbx_records],
    }

    written_manifests: List[str] = []
    if apply_changes:
        if uasset_records or gasp_dir is not None or lyra_dir is not None:
            fab_manifest_path.parent.mkdir(parents=True, exist_ok=True)
            fab_manifest_path.write_text(json.dumps(fab_manifest_payload, indent=2) + "\n", encoding="utf-8")
            written_manifests.append(str(fab_manifest_path))
        if fbx_records or mixamo_fbx_dir is not None:
            mixamo_manifest_path.parent.mkdir(parents=True, exist_ok=True)
            mixamo_manifest_path.write_text(json.dumps(mixamo_manifest_payload, indent=2) + "\n", encoding="utf-8")
            written_manifests.append(str(mixamo_manifest_path))

    return {
        "schema": "spacegame_fab_gasp_lyra_staging_report_v1",
        "generated_utc": now_utc,
        "mode": "apply" if apply_changes else "dry_run",
        "sources": sources_info,
        "written_manifests": written_manifests,
        "fab_uassets": fab_manifest_payload,
        "mixamo_fbx": mixamo_manifest_payload,
        "manifest_coverage": coverage,
        "next_step_aws_commands": list(NEXT_STEP_AWS_COMMANDS),
    }


def format_console_report(report: Dict[str, Any]) -> str:
    fab_sum = report["fab_uassets"]["summary"]
    fbx_sum = report["mixamo_fbx"]["summary"]
    cov = report["manifest_coverage"]
    vs1 = cov["vs1"]
    vs2 = cov["vs2"]

    lines: List[str] = [
        "=" * 86,
        f"SPACEGAME PHASE B — FAB GASP / LYRA / MIXAMO CLIP STAGING ({report['mode'].upper()})",
        "=" * 86,
        f"  GASP Source    : {report['sources']['gasp_dir'] or '(not provided)'}",
        f"  Lyra Source    : {report['sources']['lyra_dir'] or '(not provided)'}",
        f"  Mixamo FBX Src : {report['sources']['mixamo_fbx_dir'] or '(not provided)'}",
        "-" * 86,
        f"  Fab .uassets   : {fab_sum['total_uassets_staged']} clips ({fab_sum['total_size_mb']:.2f} MB) | "
        f"gasp={fab_sum['by_source']['gasp']} lyra={fab_sum['by_source']['lyra']} | actions={fab_sum['actions']}",
        f"  Mixamo .fbx    : {fbx_sum['total_fbx_staged']} clips ({fbx_sum['total_size_mb']:.2f} MB) | actions={fbx_sum['actions']}",
        "  Bucket Breakdown (Fab .uassets / Mixamo .fbx):",
    ]
    for bucket in CANONICAL_BUCKETS:
        u_cnt = fab_sum["by_bucket"].get(bucket, 0)
        f_cnt = fbx_sum["by_bucket"].get(bucket, 0)
        if u_cnt or f_cnt:
            lines.append(f"    - {bucket:<18s} : {u_cnt:4d} .uasset | {f_cnt:4d} .fbx")

    lines.extend(
        [
            "-" * 86,
            f"  184-Clip Manifest Coverage ({cov['mode']}):",
            f"    - Overall : {cov['present']:3d}/{cov['total_required']:3d} ({cov['overall_readiness_pct']:6.2f}%)",
            f"    - VS1     : {vs1['present']:3d}/{vs1['total']:3d} ({vs1['readiness_pct']:6.2f}%)",
            f"    - VS2     : {vs2['present']:3d}/{vs2['total']:3d} ({vs2['readiness_pct']:6.2f}%)",
            "-" * 86,
            "  NEXT 3 AWS UE 5.8.4 COMMANDS:",
        ]
    )
    for idx, cmd in enumerate(report["next_step_aws_commands"], 1):
        lines.append(f"    {idx}. {cmd}")
    lines.append("=" * 86)
    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Stage ONLY animation .uassets from Fab GASP/Lyra & optional Mixamo .fbx clips cleanly into SpaceGame."
    )
    ap.add_argument("--gasp-dir", type=Path, default=None, help="Path to downloaded Epic GameAnimationSample project or Content dir.")
    ap.add_argument("--lyra-dir", type=Path, default=None, help="Path to downloaded Epic LyraStarterGame project or Content dir.")
    ap.add_argument("--mixamo-fbx-dir", type=Path, default=None, help="Optional folder of Mixamo/custom .fbx mocap clips (e.g. SourceAssets/mocap_fbx).")
    ap.add_argument("--dest-dir", type=Path, default=DEFAULT_DEST_DIR, help=f"Destination RawClips folder (default: {DEFAULT_DEST_DIR}).")
    ap.add_argument("--fbx-dest-dir", type=Path, default=DEFAULT_FBX_DEST_DIR, help=f"Destination staged FBX folder (default: {DEFAULT_FBX_DEST_DIR}).")
    ap.add_argument("--max-file-mb", type=float, default=25.0, help="Max allowed single .uasset size in MB (default: 25.0).")
    mode_group = ap.add_mutually_exclusive_group()
    mode_group.add_argument("--dry-run", action="store_true", help="Preview discovered clips & projected coverage without writing files (default).")
    mode_group.add_argument("--apply", action="store_true", help="Copy animation clips idempotently and write staged manifests.")
    ap.add_argument("--json-out", type=Path, default=None, help="Optional path to write full JSON staging report.")
    ap.add_argument("--quiet", action="store_true", help="Suppress console summary table.")
    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if args.gasp_dir is None and args.lyra_dir is None and args.mixamo_fbx_dir is None:
        print(
            "ERROR: Provide at least one of --gasp-dir, --lyra-dir, or --mixamo-fbx-dir.",
            file=sys.stderr,
        )
        return 2

    apply_changes = bool(args.apply and not args.dry_run)
    report = run_staging(
        gasp_dir=args.gasp_dir,
        lyra_dir=args.lyra_dir,
        mixamo_fbx_dir=args.mixamo_fbx_dir,
        dest_dir=args.dest_dir,
        fbx_dest_dir=args.fbx_dest_dir,
        apply_changes=apply_changes,
        max_file_mb=args.max_file_mb,
    )

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if not args.quiet:
        print(format_console_report(report))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
