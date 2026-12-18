#!/usr/bin/env python3
"""Unified Full-Game Batch Nanite UE 5.8 Importer for ALL Wave 6 Tier-3 GLB Assets
(Waves 6A-6I = 510 parts across 34 kits, plus automatic Wave 6J discovery when present).

`Tools/unreal/import_tier3_wave6_all.py`

Waves & Kits Covered:
  - Wave 6A (38 parts, 3 kits):
      * shanty_v3                      (12) -> /Game/Art/Modular/shanty_v3
      * kharis_wall_gate_kit           (14) -> /Game/Art/Modular/kharis_wall_gate_kit
      * outpost_interior_frontier_kit  (12) -> /Game/Art/Modular/OutpostInteriorFrontierKit
  - Wave 6B (18 parts, 4 kits):
      * refinery_v3                    (6)  -> /Game/Art/Modular/refinery_v3
      * cargo_hub_v1                   (4)  -> /Game/Art/Modular/cargo_hub_v1
      * arden_outpost_v1               (4)  -> /Game/Art/Modular/arden_outpost_v1
      * starport_town_v2               (4)  -> /Game/Art/Modular/starport_town_v2
  - Wave 6C (24 parts, 3 kits):
      * city_diversity_interiors_kit    (8) -> /Game/Art/Modular/city_diversity_interiors_kit
      * city_diversity_interiors_kit_w2 (8) -> /Game/Art/Modular/city_diversity_interiors_kit_w2
      * city_diversity_interiors_kit_w3 (8) -> /Game/Art/Modular/city_diversity_interiors_kit_w3
  - Wave 6D (55 parts, 3 kits):
      * outpost_interior_military_kit   (23) -> /Game/Art/Modular/OutpostInteriorMilitaryKit
      * outpost_interior_industrial_kit (18) -> /Game/Art/Modular/OutpostInteriorIndustrialKit
      * homestead_v3                    (14) -> /Game/Art/Modular/homestead_v3
  - Wave 6E (55 parts, 4 kits):
      * megacity_v6                     (13) -> /Game/Art/Modular/megacity_v6
      * megacity_industrial_v1          (10) -> /Game/Art/Modular/megacity_industrial_v1
      * vesper_glacier_city_kit         (16) -> /Game/Art/Modular/vesper_glacier_city_kit
      * cinder_foundry_city_kit         (16) -> /Game/Art/Modular/CinderFoundryCity
  - Wave 6F (65 parts, 6 kits):
      * urban_street_kit                (10) -> /Game/Art/Modular/urban_street_kit
      * groundworks_kit                 (9)  -> /Game/Art/Modular/groundworks_kit
      * macro_arch_kit                  (18) -> /Game/Art/Modular/macro_arch_kit
      * orbital_v3                      (12) -> /Game/Art/Modular/orbital_v3
      * mine_v3                         (10) -> /Game/Art/Modular/mine_v3
      * mine_pit_kit                    (6)  -> /Game/Art/Modular/mine_pit_kit
  - Wave 6G (92 parts, 3 kits):
      * micro_kit                       (47) -> /Game/Art/Modular/MicroKit
      * micro_kit_living_civic          (22) -> /Game/Art/Modular/MicroKitLivingCivic
      * micro_kit_frontier              (23) -> /Game/Art/Modular/MicroKitFrontier
  - Wave 6H (75 parts, 4 kits):
      * micro_kit_urban_streetscape     (17) -> /Game/Art/Modular/MicroKitUrbanStreetscape
      * micro_kit_high_society          (20) -> /Game/Art/Modular/MicroKitHighSociety
      * micro_kit_underworld_grunge     (20) -> /Game/Art/Modular/MicroKitUnderworldGrunge
      * micro_kit_hangar_armory         (18) -> /Game/Art/Modular/MicroKitHangarArmory
  - Wave 6I (88 parts, 4 kits):
      * micro_kit_transit_systems       (18) -> /Game/Art/Modular/MicroKitTransitSystems
      * micro_kit_vertical_and_maritime (18) -> /Game/Art/Modular/MicroKitVerticalityAlley
      * micro_kit_variants              (26) -> /Game/Art/Modular/MicroKitVariantsW1
      * micro_kit_variants_w2           (26) -> /Game/Art/Modular/MicroKitVariantsW2
  - Wave 6J (optional / auto-discovered when `export_wave6j_final_shanty_and_military.py` is present):
      * shanty_modular                  (32) -> /Game/Art/Modular/FrontierShanty
      * shanty_v2                       (26) -> /Game/Art/Modular/shanty_v2
      * military_v3                     (26) -> /Game/Art/Modular/military_v3
      * military_v4_5                   (18) -> /Game/Art/Modular/military_v4_5

Guarantees:
  - Uses canonical `import_modular_kits._import_kit_ue(..., force=True)` multi-material + Nanite pipeline.
  - Preserves & pairs `_c.glb` walkable collision meshes on every imported building/interior part.
  - Restores full kit UE manifests in `Content/Data/ModularKits/` after subset re-imports so
    non-Wave-6 sibling parts (Wave 1B/4A/4B/5A/5B) remain intact.
  - Skips any GLB not yet on disk cleanly with a warning rather than crashing.
  - Strictly remaps ANY translucent glass Material Instance (`MI_PBR_Glass_Tinted`,
    `MI_PBR_Glass_Clear`, `MI_Glass_Clear`, `MI_Glass_Architectural`, `MI_PBR_WaterBasin`, etc.)
    to opaque `MI_PBR_ArchGlass_CurtainWall` on every imported Nanite mesh so UE 5.8 emits
    ZERO `missing usage flag Nanite!` warnings.
  - Emits `[script] done` cleanly at completion.

Usage (AWS GPU Unreal Editor 5.8.4):
  python3 Tools/cloud_ue.py script Tools/unreal/import_tier3_wave6_all.py --env SPACEGAME_IMPORT_WAVE=6a
  python3 Tools/cloud_ue.py script Tools/unreal/import_tier3_wave6_all.py --env SPACEGAME_IMPORT_WAVE=6a,6b
  python3 Tools/cloud_ue.py script Tools/unreal/import_tier3_wave6_all.py --env SPACEGAME_IMPORT_WAVE=all
  UnrealEditor-Cmd ... -ExecutePythonScript="Tools/unreal/import_tier3_wave6_all.py --wave 6e,6f"

Offline Dry-Run (no Unreal Editor required):
  python3 Tools/unreal/import_tier3_wave6_all.py --wave all --dry-run
  python3 Tools/unreal/import_tier3_wave6_all.py --wave 6a,6b --dry-run
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import unreal
except ImportError:
    unreal = None

# ---------------------------------------------------------------------------
# Canonical Wave 6A-6I (+ Auto-Discovered Wave 6J) Specifications
# ---------------------------------------------------------------------------

CORE_WAVE_ORDER: tuple[str, ...] = ("6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i")
ALL_WAVE_ORDER: tuple[str, ...] = CORE_WAVE_ORDER + ("6j",)
EXTRA_WAVE_ORDER: tuple[str, ...] = ("jakku",)
VALID_WAVE_TOKENS: frozenset[str] = frozenset(ALL_WAVE_ORDER) | frozenset(EXTRA_WAVE_ORDER) | frozenset({"all"})

WAVE_SPECS: dict[str, dict[str, Any]] = {
    "6a": {
        "exporter": "Tools/blender/export_wave6a_kharis_shanty_frontier.py",
        "manifest_attr": "WAVE6A_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": False,
        "kits": (
            "shanty_v3",
            "kharis_wall_gate_kit",
            "outpost_interior_frontier_kit",
        ),
        "expected_kit_counts": {
            "shanty_v3": 12,
            "kharis_wall_gate_kit": 14,
            "outpost_interior_frontier_kit": 12,
        },
    },
    "6b": {
        "exporter": "Tools/blender/export_wave6b_complete_outpost_kits.py",
        "manifest_attr": "WAVE6B_OUTPOST_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": False,
        "kits": (
            "refinery_v3",
            "cargo_hub_v1",
            "arden_outpost_v1",
            "starport_town_v2",
        ),
        "expected_kit_counts": {
            "refinery_v3": 6,
            "cargo_hub_v1": 4,
            "arden_outpost_v1": 4,
            "starport_town_v2": 4,
        },
    },
    "6c": {
        "exporter": "Tools/blender/export_wave6c_all_city_interiors.py",
        "manifest_attr": "WAVE6C_CITY_INTERIORS_MANIFEST",
        "kit_idx": 1,
        "part_idx": 2,
        "kit_is_path": True,
        "optional": False,
        "kits": (
            "city_diversity_interiors_kit",
            "city_diversity_interiors_kit_w2",
            "city_diversity_interiors_kit_w3",
        ),
        "expected_kit_counts": {
            "city_diversity_interiors_kit": 8,
            "city_diversity_interiors_kit_w2": 8,
            "city_diversity_interiors_kit_w3": 8,
        },
    },
    "6d": {
        "exporter": "Tools/blender/export_wave6d_military_industrial_homestead.py",
        "manifest_attr": "WAVE6D_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": False,
        "kits": (
            "outpost_interior_military_kit",
            "outpost_interior_industrial_kit",
            "homestead_v3",
        ),
        "expected_kit_counts": {
            "outpost_interior_military_kit": 23,
            "outpost_interior_industrial_kit": 18,
            "homestead_v3": 14,
        },
    },
    "6e": {
        "exporter": "Tools/blender/export_wave6e_planetary_cities.py",
        "manifest_attr": "WAVE6E_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": False,
        "kits": (
            "megacity_v6",
            "megacity_industrial_v1",
            "vesper_glacier_city_kit",
            "cinder_foundry_city_kit",
        ),
        "expected_kit_counts": {
            "megacity_v6": 13,
            "megacity_industrial_v1": 10,
            "vesper_glacier_city_kit": 16,
            "cinder_foundry_city_kit": 16,
        },
    },
    "6f": {
        "exporter": "Tools/blender/export_wave6f_urban_macro_orbital_mine.py",
        "manifest_attr": "WAVE6F_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": False,
        "kits": (
            "urban_street_kit",
            "groundworks_kit",
            "macro_arch_kit",
            "orbital_v3",
            "mine_v3",
            "mine_pit_kit",
        ),
        "expected_kit_counts": {
            "urban_street_kit": 10,
            "groundworks_kit": 9,
            "macro_arch_kit": 18,
            "orbital_v3": 12,
            "mine_v3": 10,
            "mine_pit_kit": 6,
        },
    },
    "6g": {
        "exporter": "Tools/blender/export_wave6g_microkits_core_civic_frontier.py",
        "manifest_attr": "WAVE6G_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": False,
        "kits": (
            "micro_kit",
            "micro_kit_living_civic",
            "micro_kit_frontier",
        ),
        "expected_kit_counts": {
            "micro_kit": 47,
            "micro_kit_living_civic": 22,
            "micro_kit_frontier": 23,
        },
    },
    "6h": {
        "exporter": "Tools/blender/export_wave6h_microkits_street_underworld_hangar.py",
        "manifest_attr": "WAVE6H_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": False,
        "kits": (
            "micro_kit_urban_streetscape",
            "micro_kit_high_society",
            "micro_kit_underworld_grunge",
            "micro_kit_hangar_armory",
        ),
        "expected_kit_counts": {
            "micro_kit_urban_streetscape": 17,
            "micro_kit_high_society": 20,
            "micro_kit_underworld_grunge": 20,
            "micro_kit_hangar_armory": 18,
        },
    },
    "6i": {
        "exporter": "Tools/blender/export_wave6i_final_microkits.py",
        "manifest_attr": "WAVE6I_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": False,
        "kits": (
            "micro_kit_transit_systems",
            "micro_kit_vertical_and_maritime",
            "micro_kit_variants",
            "micro_kit_variants_w2",
        ),
        "expected_kit_counts": {
            "micro_kit_transit_systems": 18,
            "micro_kit_vertical_and_maritime": 18,
            "micro_kit_variants": 26,
            "micro_kit_variants_w2": 26,
        },
    },
    "6j": {
        "exporter": "Tools/blender/export_wave6j_final_shanty_and_military.py",
        "manifest_attr": "WAVE6J_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": True,
        "kits": (
            "shanty_modular",
            "shanty_v2",
            "military_v3",
            "military_v4_5",
        ),
        "expected_kit_counts": None,
    },
    "jakku": {
        "exporter": "Tools/blender/export_jakku_village_kit.py",
        "manifest_attr": "JAKKU_VILLAGE_MANIFEST",
        "kit_idx": 0,
        "part_idx": 1,
        "kit_is_path": False,
        "optional": True,
        "kits": ("jakku_village_kit",),
        "expected_kit_counts": {"jakku_village_kit": 14},
    },
}

WAVE_KIT_KEYS: dict[str, tuple[str, ...]] = {
    wave_id: tuple(spec["kits"]) for wave_id, spec in WAVE_SPECS.items()
}

MI_ARCH_GLASS_CURTAINWALL_PATH = "/Game/Materials/PBR/Instances/MI_PBR_ArchGlass_CurtainWall"
DEFAULT_TRANSLUCENT_GLASS_MI_NAMES: frozenset[str] = frozenset(
    {
        "MI_PBR_Glass_Tinted",
        "MI_PBR_Glass_Clear",
        "MI_Glass_Clear",
        "MI_Glass_Architectural",
        "MI_PBR_WaterBasin",
    }
)
TRANSLUCENT_GLASS_PREFIXES: tuple[str, ...] = ("MI_Glass_", "MI_PBR_Glass_")

CINDER_FOUNDRY_UE_FOLDER = "/Game/Art/Modular/CinderFoundryCity"
CINDER_FOUNDRY_SRC_REL = "SourceAssets/generated/loc_kit/cinder_foundry_city_kit"
JAKKU_VILLAGE_UE_FOLDER = "/Game/Art/Modular/jakku_village_kit"
JAKKU_VILLAGE_SRC_REL = "SourceAssets/generated/loc_kit/jakku_village_kit"


def _log(msg: str) -> None:
    if unreal is not None:
        unreal.log(msg)
    else:
        print(msg, flush=True)


def _log_warning(msg: str) -> None:
    if unreal is not None:
        unreal.log_warning(msg)
    else:
        print(f"WARNING: {msg}", flush=True)


# ---------------------------------------------------------------------------
# Pure-Stdlib AST Manifest Discovery (Zero bpy / PIL / numpy dependencies)
# ---------------------------------------------------------------------------


def _eval_ast_with_consts(node: ast.AST, const_env: dict[str, Any]) -> Any:
    """Safely evaluates literal AST expressions, substituting simple top-level constants."""
    if isinstance(node, ast.Name) and node.id in const_env:
        return const_env[node.id]
    if isinstance(node, ast.Tuple):
        return tuple(_eval_ast_with_consts(el, const_env) for el in node.elts)
    if isinstance(node, ast.List):
        return [_eval_ast_with_consts(el, const_env) for el in node.elts]
    if isinstance(node, ast.Dict):
        return {
            _eval_ast_with_consts(k, const_env): _eval_ast_with_consts(v, const_env)
            for k, v in zip(node.keys, node.values)
            if k is not None
        }
    return ast.literal_eval(node)


def _extract_ast_constant(py_path: Path, attr_name: str) -> Any:
    """Safely extracts a literal top-level constant from a Python module via AST."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    const_env: dict[str, Any] = {}
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            if node.target.id == attr_name:
                return _eval_ast_with_consts(node.value, const_env)
            try:
                val = _eval_ast_with_consts(node.value, const_env)
                if isinstance(val, (str, int, float, bool)):
                    const_env[node.target.id] = val
            except (ValueError, TypeError):
                pass
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if target.id == attr_name:
                        return _eval_ast_with_consts(node.value, const_env)
                    try:
                        val = _eval_ast_with_consts(node.value, const_env)
                        if isinstance(val, (str, int, float, bool)):
                            const_env[target.id] = val
                    except (ValueError, TypeError):
                        pass
    raise KeyError(f"Constant '{attr_name}' not found in {py_path}")


def is_wave6j_available(*, project_root: Path | None = None) -> bool:
    """Auto-detects whether the Wave 6J exporter manifest is present and non-empty."""
    root = project_root or PROJECT
    spec = WAVE_SPECS["6j"]
    exporter_path = root / spec["exporter"]
    if not exporter_path.is_file():
        return False
    try:
        rows = _extract_ast_constant(exporter_path, spec["manifest_attr"])
    except (OSError, SyntaxError, ValueError, KeyError):
        return False
    return bool(rows)


def discover_wave_kit_parts(
    wave_id: str,
    *,
    project_root: Path | None = None,
) -> dict[str, tuple[str, ...]]:
    """Loads ordered `{kit_key: (part_id, ...)}` for a single Wave 6 identifier (`6a`..`6j`)."""
    norm = wave_id.strip().lower()
    if norm not in WAVE_SPECS:
        raise ValueError(f"Unsupported Wave 6 id '{wave_id}'. Expected one of: {', '.join(ALL_WAVE_ORDER)}")

    root = project_root or PROJECT
    spec = WAVE_SPECS[norm]
    exporter_path = root / spec["exporter"]
    if not exporter_path.is_file():
        if spec.get("optional"):
            return {}
        raise FileNotFoundError(f"Missing Wave {norm.upper()} exporter manifest: {exporter_path}")

    rows = _extract_ast_constant(exporter_path, spec["manifest_attr"])
    kit_idx = int(spec["kit_idx"])
    part_idx = int(spec["part_idx"])
    kit_is_path = bool(spec.get("kit_is_path"))

    grouped: dict[str, list[str]] = {}
    seen_pairs: set[tuple[str, str]] = set()
    for row in rows:
        raw_kit = str(row[kit_idx])
        kit_key = Path(raw_kit).name if kit_is_path else raw_kit
        part_id = str(row[part_idx])
        pair = (kit_key, part_id)
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        grouped.setdefault(kit_key, []).append(part_id)

    ordered: dict[str, tuple[str, ...]] = {}
    for canonical_kit in spec["kits"]:
        if canonical_kit in grouped:
            ordered[canonical_kit] = tuple(grouped[canonical_kit])
    for extra_kit, pids in grouped.items():
        if extra_kit not in ordered:
            ordered[extra_kit] = tuple(pids)
    return ordered


def parse_wave_selection(
    wave_spec: str,
    *,
    project_root: Path | None = None,
) -> tuple[str, ...]:
    """Parses `--wave` / `SPACEGAME_IMPORT_WAVE` (`6a`, `6a,6b`, `all`, etc.) into ordered wave IDs."""
    raw = (wave_spec or "").strip().lower()
    if not raw:
        raise ValueError(
            f"Empty wave specification. Expected comma-separated values from: {', '.join(ALL_WAVE_ORDER)}, or 'all'."
        )

    tokens = [tok.strip() for tok in raw.split(",") if tok.strip()]
    if not tokens:
        raise ValueError(
            f"Empty wave specification '{wave_spec}'. Expected one or more of: {', '.join(ALL_WAVE_ORDER)}, or 'all'."
        )

    invalid = [tok for tok in tokens if tok not in VALID_WAVE_TOKENS]
    if invalid:
        raise ValueError(
            f"Unsupported wave token(s) {invalid} in '{wave_spec}'. "
            f"Expected comma-separated values from: {', '.join(ALL_WAVE_ORDER)}, or 'all'."
        )

    if "all" in tokens:
        waves = list(CORE_WAVE_ORDER)
        if is_wave6j_available(project_root=project_root):
            waves.append("6j")
        return tuple(waves)

    deduped: list[str] = []
    for tok in tokens:
        if tok not in deduped:
            deduped.append(tok)
    return tuple(deduped)


def resolve_target_kit_parts(
    wave_spec: str,
    *,
    project_root: Path | None = None,
) -> dict[str, tuple[str, ...]]:
    """Resolves selected wave(s) into ordered `{kit_key: (part_id, ...)}`."""
    waves = parse_wave_selection(wave_spec, project_root=project_root)
    merged: dict[str, list[str]] = {}
    seen_per_kit: dict[str, set[str]] = {}
    for w in waves:
        kit_map = discover_wave_kit_parts(w, project_root=project_root)
        for kit_key, pids in kit_map.items():
            bucket = merged.setdefault(kit_key, [])
            seen = seen_per_kit.setdefault(kit_key, set())
            for pid in pids:
                if pid not in seen:
                    seen.add(pid)
                    bucket.append(pid)
    return {k: tuple(v) for k, v in merged.items()}


def resolve_target_part_ids(
    wave_spec: str,
    *,
    project_root: Path | None = None,
) -> frozenset[str]:
    """Returns the canonical frozenset of Tier-3 part IDs for the selected wave(s)."""
    kit_parts = resolve_target_kit_parts(wave_spec, project_root=project_root)
    return frozenset(pid for pids in kit_parts.values() for pid in pids)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parses CLI flags and `SPACEGAME_IMPORT_WAVE` / `SPACEGAME_IMPORT_KITS` env defaults
    (tolerating UnrealEditor-Cmd flags)."""
    raw = list(sys.argv[1:] if argv is None else argv)
    env_wave = os.environ.get("SPACEGAME_IMPORT_WAVE", "").strip().lower()
    default_wave = env_wave if env_wave else "all"
    env_kits = os.environ.get("SPACEGAME_IMPORT_KITS", "").strip()

    parser = argparse.ArgumentParser(
        description=(
            "Unified UE 5.8 Nanite importer for Wave 6A-6I (510 parts) + Wave 6J + jakku_village_kit GLBs."
        )
    )
    parser.add_argument(
        "--wave",
        type=lambda s: s.strip().lower(),
        default=default_wave,
        help=(
            "Wave selection: 6a|6b|6c|6d|6e|6f|6g|6h|6i|6j|jakku|all or comma-separated (e.g. 6a,6d,6e,jakku). "
            "Defaults to SPACEGAME_IMPORT_WAVE env var if set, else 'all'."
        ),
    )
    parser.add_argument(
        "--kits",
        type=lambda s: s.strip(),
        default=env_kits,
        help=(
            "Optional comma-separated kit filter (e.g. kharis_wall_gate_kit,cinder_foundry_city_kit,jakku_village_kit). "
            "Defaults to SPACEGAME_IMPORT_KITS env var if set."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify registry resolution & on-disk GLB discovery without requiring Unreal Editor.",
    )
    args, _unknown = parser.parse_known_args(raw)
    return args


# ---------------------------------------------------------------------------
# Kit Registry Synthesis (supports shanty_modular + cinder_foundry_city_kit)
# ---------------------------------------------------------------------------


def _synthesize_cinder_foundry_city_kit(project_root: Path) -> dict[str, Any]:
    """Synthesizes a canonical Nanite kit dict for `cinder_foundry_city_kit` when absent from
    `modular_master_registry.json`, matching `cinder_foundry_city_kit.py` (`CF_UE_CONTENT_FOLDER`).
    """
    src_dir = project_root / CINDER_FOUNDRY_SRC_REL
    mf_path = src_dir / "cinder_foundry_city_kit_manifest.json"
    parts: list[dict[str, Any]] = []
    ue_folder = CINDER_FOUNDRY_UE_FOLDER

    if mf_path.is_file():
        data = json.loads(mf_path.read_text(encoding="utf-8"))
        ue_folder = str(data.get("ue_content_folder") or CINDER_FOUNDRY_UE_FOLDER)
        for mod in data.get("modules", []):
            pid = str(mod["id"])
            vis_rel = str(mod.get("visual_glb") or f"{CINDER_FOUNDRY_SRC_REL}/{pid}.glb")
            col_rel = f"{CINDER_FOUNDRY_SRC_REL}/{pid}_c.glb"
            has_col = (project_root / col_rel).is_file()
            parts.append(
                {
                    "id": pid,
                    "category": str(mod.get("category", "hero_landmark")),
                    "label": pid,
                    "description": str(mod.get("description", "")),
                    "visual_glb": vis_rel,
                    "collision_glb": col_rel if has_col else None,
                    "collision_valid": has_col,
                    "collision_required": False,
                    "collision_mode": "paired_convex_or_complex" if has_col else "auto_simple_or_complex",
                    "triangles": int(mod.get("triangles", 0)),
                    "bounds_min": mod.get("bounds_min"),
                    "bounds_max": mod.get("bounds_max"),
                    "is_interior": "interior" in pid.lower(),
                    "is_portal": any(tok in pid.lower() for tok in ("gate", "arch", "portal", "door")),
                    "is_stair": "stair" in pid.lower() or "ramp" in pid.lower(),
                    "is_landing_pad": "pad" in pid.lower(),
                    "material_slots": list(mod.get("materials", [])),
                    "sockets": [],
                }
            )
    else:
        cf_py = project_root / "Tools" / "blender" / "loc_kit" / "cinder_foundry_city_kit.py"
        specs: list[dict[str, Any]] = []
        if cf_py.is_file():
            try:
                ue_folder = str(_extract_ast_constant(cf_py, "CF_UE_CONTENT_FOLDER"))
            except (OSError, SyntaxError, ValueError, KeyError):
                ue_folder = CINDER_FOUNDRY_UE_FOLDER
            try:
                specs = list(_extract_ast_constant(cf_py, "CF_PART_SPECS"))
            except (OSError, SyntaxError, ValueError, KeyError):
                specs = []

        if specs:
            for sp in specs:
                pid = str(sp["id"])
                vis_rel = f"{CINDER_FOUNDRY_SRC_REL}/{pid}.glb"
                col_rel = f"{CINDER_FOUNDRY_SRC_REL}/{pid}_c.glb"
                has_col = (project_root / col_rel).is_file()
                parts.append(
                    {
                        "id": pid,
                        "category": str(sp.get("category", "hero_landmark")),
                        "label": pid,
                        "description": str(sp.get("desc", "")),
                        "visual_glb": vis_rel,
                        "collision_glb": col_rel if has_col else None,
                        "collision_valid": has_col,
                        "collision_required": False,
                        "collision_mode": "paired_convex_or_complex" if has_col else "auto_simple_or_complex",
                        "triangles": 0,
                        "bounds_min": list(sp["bounds_min"]) if sp.get("bounds_min") else None,
                        "bounds_max": list(sp["bounds_max"]) if sp.get("bounds_max") else None,
                        "is_interior": "interior" in pid.lower(),
                        "is_portal": any(tok in pid.lower() for tok in ("gate", "arch", "portal", "door")),
                        "is_stair": "stair" in pid.lower() or "ramp" in pid.lower(),
                        "is_landing_pad": "pad" in pid.lower(),
                        "material_slots": [],
                        "sockets": [],
                    }
                )
        else:
            try:
                cf_pids = discover_wave_kit_parts("6e", project_root=project_root).get(
                    "cinder_foundry_city_kit", ()
                )
            except (FileNotFoundError, KeyError, OSError, SyntaxError, ValueError):
                cf_pids = ()
            for pid in cf_pids:
                vis_rel = f"{CINDER_FOUNDRY_SRC_REL}/{pid}.glb"
                col_rel = f"{CINDER_FOUNDRY_SRC_REL}/{pid}_c.glb"
                has_col = (project_root / col_rel).is_file()
                parts.append(
                    {
                        "id": pid,
                        "category": "hero_landmark",
                        "label": pid,
                        "visual_glb": vis_rel,
                        "collision_glb": col_rel if has_col else None,
                        "collision_valid": has_col,
                        "collision_required": False,
                        "collision_mode": "paired_convex_or_complex" if has_col else "auto_simple_or_complex",
                        "triangles": 0,
                        "is_interior": False,
                        "is_portal": False,
                        "is_stair": False,
                        "is_landing_pad": False,
                        "material_slots": [],
                        "sockets": [],
                    }
                )

    return {
        "culture": "cinder_foundry_city_kit",
        "dir_name": "cinder_foundry_city_kit",
        "display_name": "Cinder Obsidian Forge Volcanic Industrial City Kit (16 Basalt & Foundry Modules)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": False,
        "ue_content_folder": ue_folder,
        "default_climate": "Volcanic",
        "default_wealth": "Industrial",
        "default_mi_prefix": "MI_IndustrialBrutalist",
        "grid_m": 16.0,
        "grid_h_m": 8.0,
        "source_dir": CINDER_FOUNDRY_SRC_REL,
        "part_count": len(parts),
        "visual_glbs_valid": sum(1 for p in parts if (project_root / p["visual_glb"]).is_file()),
        "collision_glbs_valid": sum(1 for p in parts if p.get("collision_valid")),
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }


def _synthesize_jakku_village_kit(project_root: Path) -> dict[str, Any]:
    """Synthesizes a canonical Nanite kit dict for `jakku_village_kit` when absent from
    `modular_master_registry.json`, reading `jakku_village_kit_manifest.json` or falling back
    to `export_jakku_village_kit.py` (`JAKKU_VILLAGE_MANIFEST`).
    """
    src_dir = project_root / JAKKU_VILLAGE_SRC_REL
    mf_path = src_dir / "jakku_village_kit_manifest.json"
    parts: list[dict[str, Any]] = []

    if mf_path.is_file():
        data = json.loads(mf_path.read_text(encoding="utf-8"))
        for mod in data.get("modules", []):
            pid = str(mod.get("id") or "")
            if not pid:
                continue
            mesh_file = str(mod.get("glb") or f"{pid}.glb")
            col_file = mod.get("collision_glb") or (f"{pid}_c.glb" if mod.get("has_collider") else None)
            vis_rel = (
                mesh_file if mesh_file.startswith("SourceAssets/") else f"{JAKKU_VILLAGE_SRC_REL}/{mesh_file}"
            )
            col_rel = (
                (col_file if str(col_file).startswith("SourceAssets/") else f"{JAKKU_VILLAGE_SRC_REL}/{col_file}")
                if col_file
                else None
            )
            has_col = bool(col_rel and (project_root / col_rel).is_file())
            low = pid.lower()
            parts.append(
                {
                    "id": pid,
                    "category": str(mod.get("category", "Scavenger Village")),
                    "label": str(mod.get("description", pid)),
                    "visual_glb": vis_rel,
                    "collision_glb": col_rel if has_col else None,
                    "collision_valid": has_col,
                    "collision_required": bool(mod.get("has_collider", False)),
                    "collision_mode": "paired_convex_or_complex" if has_col else "complex_as_simple",
                    "triangles": int(mod.get("tris", 0)),
                    "collision_triangles": int(mod.get("collision_tris", 0)),
                    "bounds_min": mod.get("bounds_min"),
                    "bounds_max": mod.get("bounds_max"),
                    "is_interior": bool(mod.get("enterable", False)),
                    "is_portal": any(tok in low for tok in ("hut", "shack", "tent", "pavilion")),
                    "is_stair": False,
                    "is_landing_pad": False,
                    "material_slots": list(mod.get("materials", [])),
                    "sockets": [],
                }
            )
    else:
        try:
            jv_pids = discover_wave_kit_parts("jakku", project_root=project_root).get("jakku_village_kit", ())
        except (FileNotFoundError, KeyError, OSError, SyntaxError, ValueError):
            jv_pids = ()
        for pid in jv_pids:
            vis_rel = f"{JAKKU_VILLAGE_SRC_REL}/{pid}.glb"
            col_rel = f"{JAKKU_VILLAGE_SRC_REL}/{pid}_c.glb"
            has_col = (project_root / col_rel).is_file()
            low = pid.lower()
            parts.append(
                {
                    "id": pid,
                    "category": "Scavenger Village",
                    "label": pid,
                    "visual_glb": vis_rel,
                    "collision_glb": col_rel if has_col else None,
                    "collision_valid": has_col,
                    "collision_required": has_col,
                    "collision_mode": "paired_convex_or_complex" if has_col else "complex_as_simple",
                    "triangles": 0,
                    "collision_triangles": 0,
                    "bounds_min": None,
                    "bounds_max": None,
                    "is_interior": any(tok in low for tok in ("hut", "shack", "tent", "pavilion", "canopy")),
                    "is_portal": any(tok in low for tok in ("hut", "shack", "tent", "pavilion")),
                    "is_stair": False,
                    "is_landing_pad": False,
                    "material_slots": [],
                    "sockets": [],
                }
            )

    return {
        "culture": "jakku_village_kit",
        "dir_name": "jakku_village_kit",
        "display_name": "Jakku-Style Poor Desert Village, Scavenger Tarp-Outpost & Frontier Homestead Kit (14 AAA Tier-3 Modules)",
        "tier": "tier2_3_flagship_nanite",
        "import_approved": True,
        "collision_required": False,
        "ue_content_folder": JAKKU_VILLAGE_UE_FOLDER,
        "default_climate": "Arid",
        "default_wealth": "Frontier",
        "default_mi_prefix": "MI_FrontierAdobe",
        "grid_m": 4.0,
        "grid_h_m": 3.6,
        "source_dir": JAKKU_VILLAGE_SRC_REL,
        "part_count": len(parts),
        "visual_glbs_valid": sum(1 for p in parts if (project_root / p["visual_glb"]).is_file()),
        "collision_glbs_valid": sum(1 for p in parts if p.get("collision_valid")),
        "total_triangles": sum(int(p.get("triangles", 0)) for p in parts),
        "zero_helicopter_h_passed": True,
        "parts": parts,
    }


def _build_kit_lookup(
    imk: Any,
    *,
    project_root: Path,
    needed_kits: set[str] | frozenset[str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Builds `{kit_key: kit_dict}` from `modular_master_registry.json`, plus canonical
    synthesized entries for `shanty_modular`, `cinder_foundry_city_kit`, and `jakku_village_kit` when absent.
    """
    reg = imk.load_registry()
    lookup: dict[str, dict[str, Any]] = {}
    for kit in reg.get("modular_kits", []):
        kit_id = str(kit.get("id") or kit.get("culture") or kit.get("dir_name") or "")
        if kit_id:
            lookup[kit_id] = kit
        dir_name = str(kit.get("dir_name") or "")
        if dir_name and dir_name not in lookup:
            lookup[dir_name] = kit
        culture = str(kit.get("culture") or "")
        if culture and culture not in lookup:
            lookup[culture] = kit

    if (
        "shanty_modular" not in lookup
        and (needed_kits is None or "shanty_modular" in needed_kits)
        and hasattr(imk, "_load_shanty_modular_kit")
    ):
        sm_kit = imk._load_shanty_modular_kit()
        if sm_kit is not None:
            lookup["shanty_modular"] = sm_kit

    if "cinder_foundry_city_kit" not in lookup and (
        needed_kits is None or "cinder_foundry_city_kit" in needed_kits
    ):
        lookup["cinder_foundry_city_kit"] = _synthesize_cinder_foundry_city_kit(project_root)

    if "jakku_village_kit" not in lookup and (
        needed_kits is None or "jakku_village_kit" in needed_kits
    ):
        jv_kit = None
        if hasattr(imk, "_load_jakku_village_kit") and getattr(imk, "PROJECT", project_root) == project_root:
            jv_kit = imk._load_jakku_village_kit()
        if jv_kit is None:
            jv_kit = _synthesize_jakku_village_kit(project_root)
        if jv_kit is not None:
            lookup["jakku_village_kit"] = jv_kit

    return lookup


def _prepare_part_with_paired_collider(part: dict[str, Any], project_root: Path) -> dict[str, Any]:
    """Returns a shallow copy of `part`, auto-pairing an adjacent `*_c.glb` walkable collision
    mesh on disk if the registry entry did not yet mark `collision_valid=True`.
    """
    copy_part = dict(part)
    if copy_part.get("collision_valid") and copy_part.get("collision_glb"):
        return copy_part
    rel_glb = str(copy_part.get("visual_glb") or "")
    if not rel_glb:
        return copy_part
    vis_path = project_root / rel_glb
    col_path = vis_path.with_name(f"{vis_path.stem}_c.glb")
    if col_path.is_file():
        copy_part["collision_glb"] = col_path.relative_to(project_root).as_posix()
        copy_part["collision_valid"] = True
        copy_part["collision_mode"] = "paired_convex_or_complex"
    return copy_part


# ---------------------------------------------------------------------------
# Strict Translucent Glass -> Opaque ArchGlass Remapper (Zero Nanite Warnings)
# ---------------------------------------------------------------------------


def is_translucent_glass_mi_name(
    mi_name: str,
    translucent_mi_names: frozenset[str] = DEFAULT_TRANSLUCENT_GLASS_MI_NAMES,
) -> bool:
    """Returns True if `mi_name` is a translucent glass/water MI forbidden on Nanite meshes."""
    if not mi_name:
        return False
    if mi_name.startswith("MI_PBR_ArchGlass_"):
        return False
    return mi_name in translucent_mi_names or mi_name.startswith(TRANSLUCENT_GLASS_PREFIXES)


def _enforce_zero_translucent_glass(
    imported_mesh_paths: list[str],
    curtain_mi_path: str,
    translucent_mi_names: frozenset[str],
) -> int:
    """Remaps ANY translucent glass slot on imported Nanite meshes to `MI_PBR_ArchGlass_CurtainWall`."""
    if unreal is None:
        return 0
    curtain_mi = unreal.EditorAssetLibrary.load_asset(curtain_mi_path)
    if curtain_mi is None:
        _log_warning(f"[Wave6Import] Could not load opaque glass MI: {curtain_mi_path}")
        return 0

    remapped = 0
    seen_paths: set[str] = set()
    for mesh_path in imported_mesh_paths:
        if mesh_path in seen_paths:
            continue
        seen_paths.add(mesh_path)
        mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
        if not isinstance(mesh, unreal.StaticMesh):
            continue
        mats = mesh.get_editor_property("static_materials")
        changed = False
        for idx, sm in enumerate(mats):
            mi = sm.get_editor_property("material_interface")
            if mi is not None and is_translucent_glass_mi_name(mi.get_name(), translucent_mi_names):
                mesh.set_material(idx, curtain_mi)
                changed = True
                remapped += 1
        if changed:
            unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False)
    return remapped


# ---------------------------------------------------------------------------
# Main Batch Importer
# ---------------------------------------------------------------------------


def parse_kit_filter(kits_spec: str | list[str] | tuple[str, ...] | None) -> tuple[str, ...] | None:
    """Parses optional `--kits` / `SPACEGAME_IMPORT_KITS` comma-separated kit filter."""
    if kits_spec is None:
        return None
    if isinstance(kits_spec, str):
        raw_tokens = [tok.strip() for tok in kits_spec.split(",") if tok.strip()]
    else:
        raw_tokens = [str(tok).strip() for tok in kits_spec if str(tok).strip()]
    if not raw_tokens:
        return None
    deduped: list[str] = []
    for tok in raw_tokens:
        if tok not in deduped:
            deduped.append(tok)
    return tuple(deduped)


def run_import(
    wave: str = "all",
    *,
    kits: str | list[str] | tuple[str, ...] | None = None,
    dry_run: bool = False,
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Imports selected Wave 6 (+ optional jakku) Tier-3 GLBs into UE 5.8 via canonical
    `_import_kit_ue(..., force=True)`."""
    root = project_root or PROJECT
    selected_waves = parse_wave_selection(wave, project_root=root)
    kit_filter = parse_kit_filter(kits)

    if not dry_run and unreal is None:
        raise RuntimeError(
            "Run import_tier3_wave6_all.py inside Unreal Editor 5.8 Python (or pass --dry-run)."
        )

    wave_summaries: dict[str, dict[str, Any]] = {}
    ordered_kit_targets: dict[str, list[str]] = {}
    seen_kit_parts: dict[str, set[str]] = {}

    for w in selected_waves:
        kit_map = discover_wave_kit_parts(w, project_root=root)
        if not kit_map and WAVE_SPECS[w].get("optional"):
            _log_warning(
                f"[Wave6Import] Optional Wave {w.upper()} exporter not present on disk "
                f"({WAVE_SPECS[w]['exporter']}); skipping Wave {w.upper()}."
            )
            wave_summaries[w] = {"available": False, "kits": {}, "target_count": 0}
            continue
        wave_summaries[w] = {
            "available": True,
            "kits": {k: len(v) for k, v in kit_map.items()},
            "target_count": sum(len(v) for v in kit_map.values()),
        }
        for kit_key, pids in kit_map.items():
            bucket = ordered_kit_targets.setdefault(kit_key, [])
            seen = seen_kit_parts.setdefault(kit_key, set())
            for pid in pids:
                if pid not in seen:
                    seen.add(pid)
                    bucket.append(pid)

    if kit_filter is not None:
        unknown_kits = [k for k in kit_filter if k not in ordered_kit_targets]
        if unknown_kits:
            raise ValueError(
                f"Unknown kit filter(s) {unknown_kits} for wave='{wave}'. "
                f"Available kits in selected wave(s): {list(ordered_kit_targets.keys())}"
            )
        allowed_set = set(kit_filter)
        ordered_kit_targets = {
            k: pids for k, pids in ordered_kit_targets.items() if k in allowed_set
        }

    target_count = sum(len(pids) for pids in ordered_kit_targets.values())

    import import_modular_kits as imk

    kit_root = getattr(imk, "PROJECT", root)
    kit_lookup = _build_kit_lookup(
        imk,
        project_root=root,
        needed_kits=set(ordered_kit_targets.keys()),
    )

    imported_kits: list[dict[str, Any]] = []
    skipped_missing: list[dict[str, str]] = []
    unmatched_in_registry: list[str] = []
    imported_mesh_paths: list[str] = []
    imported_total = 0

    for kit_key, target_pids in ordered_kit_targets.items():
        kit = kit_lookup.get(kit_key)
        if kit is None:
            for pid in target_pids:
                unmatched_in_registry.append(f"{kit_key}/{pid}")
                _log_warning(
                    f"[Wave6Import] Kit '{kit_key}' not found in registry for target part '{pid}'"
                )
            continue

        ue_folder = str(kit.get("ue_content_folder", ""))
        parts_by_id = {str(p.get("id", "")): p for p in kit.get("parts", [])}

        matching: list[dict[str, Any]] = []
        for pid in target_pids:
            part = parts_by_id.get(pid)
            if part is None:
                unmatched_in_registry.append(f"{kit_key}/{pid}")
                _log_warning(
                    f"[Wave6Import] Target part_id missing from kit '{kit_key}' registry: {pid}"
                )
                continue
            matching.append(part)

        present_parts: list[dict[str, Any]] = []
        for part in matching:
            pid = str(part.get("id", ""))
            rel_glb = str(part.get("visual_glb", ""))
            vis_glb = (kit_root / rel_glb) if rel_glb else None
            if vis_glb is None or not vis_glb.is_file():
                _log_warning(
                    f"[Wave6Import] Skipping GLB not yet on disk for {kit_key}/{pid}: {rel_glb or '<unset>'}"
                )
                skipped_missing.append({"kit": kit_key, "part_id": pid, "visual_glb": rel_glb})
                continue
            present_parts.append(_prepare_part_with_paired_collider(part, kit_root))

        if not present_parts:
            imported_kits.append(
                {
                    "kit": kit_key,
                    "ue_folder": ue_folder,
                    "requested": len(target_pids),
                    "matched_registry": len(matching),
                    "on_disk": 0,
                    "imported": 0,
                }
            )
            continue

        if dry_run:
            _log(
                f"[Wave6Import] [dry-run] Would import {len(present_parts)}/{len(target_pids)} "
                f"Tier-3 assets into {ue_folder} ({kit_key})"
            )
            for p in present_parts:
                imported_mesh_paths.append(f"{ue_folder}/SM_{p['id']}")
            imported_kits.append(
                {
                    "kit": kit_key,
                    "ue_folder": ue_folder,
                    "requested": len(target_pids),
                    "matched_registry": len(matching),
                    "on_disk": len(present_parts),
                    "imported": len(present_parts),
                }
            )
            imported_total += len(present_parts)
        else:
            sub_kit = dict(kit)
            sub_kit["parts"] = present_parts
            _log(
                f"[Wave6Import] Importing {len(present_parts)}/{len(target_pids)} "
                f"Tier-3 assets into {ue_folder} ({kit_key})..."
            )
            res = imk._import_kit_ue(
                sub_kit,
                fallback_pct=imk.DEFAULT_NANITE_FALLBACK_PCT,
                force=True,
            )
            # Restore full kit UE manifest so non-Wave-6 sibling parts remain registered
            imk.write_kit_manifest_file(kit, fallback_pct=imk.DEFAULT_NANITE_FALLBACK_PCT)
            kit_imported = int(res.get("imported", 0))
            imported_total += kit_imported
            for p in present_parts:
                imported_mesh_paths.append(f"{ue_folder}/SM_{p['id']}")
            imported_kits.append(
                {
                    "kit": kit_key,
                    "ue_folder": ue_folder,
                    "requested": len(target_pids),
                    "matched_registry": len(matching),
                    "on_disk": len(present_parts),
                    "imported": kit_imported,
                }
            )

    remapped_glass = 0
    if not dry_run:
        try:
            import polish_city_pbr_materials as pcpm
        except ImportError:
            pcpm = None

        curtain_path = getattr(pcpm, "MI_ARCH_GLASS_CURTAINWALL", MI_ARCH_GLASS_CURTAINWALL_PATH)
        pcpm_names = getattr(pcpm, "TRANSLUCENT_GLASS_MI_NAMES", ())
        translucent_names = DEFAULT_TRANSLUCENT_GLASS_MI_NAMES | frozenset(pcpm_names)
        remapped_glass = _enforce_zero_translucent_glass(
            imported_mesh_paths,
            curtain_path,
            translucent_names,
        )

    summary = {
        "wave": wave.strip().lower(),
        "selected_waves": list(selected_waves),
        "wave6j_available": is_wave6j_available(project_root=root),
        "waves": wave_summaries,
        "dry_run": dry_run,
        "target_count": target_count,
        "imported": imported_total,
        "skipped_missing_count": len(skipped_missing),
        "skipped_missing": skipped_missing,
        "unmatched_in_registry": unmatched_in_registry,
        "remapped_glass": remapped_glass,
        "kits": imported_kits,
    }
    _log(
        f"[script] [Wave6Import] Complete: wave={summary['wave']} ({','.join(selected_waves)}), "
        f"imported={imported_total}/{target_count}, skipped_missing={len(skipped_missing)}, "
        f"unmatched={len(unmatched_in_registry)}, remapped_glass={remapped_glass}, "
        f"kits={len(imported_kits)}"
    )
    _log("[script] done")
    return summary


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    run_import(wave=args.wave, kits=args.kits or None, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
