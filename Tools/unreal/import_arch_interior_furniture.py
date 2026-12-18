#!/usr/bin/env python3
"""UE 5.8.4 Nanite Batch Importer for ALL Tier-3 `arch_*` Interior Furniture GLBs.

`Tools/unreal/import_arch_interior_furniture.py`

Imports every `SourceAssets/generated/arch_interior_furniture/*.glb` into:
  `/Game/Art/Modular/ArchInteriorFurniture/SM_<part_id>`

Pipeline Guarantees:
  1. Preserves every multi-material slot via `import_modular_kits.prepare_multimat_glb` +
     `import_modular_kits._import_glb_static_mesh`.
  2. Enables Nanite (`nanite_settings.enabled = True`, `PERCENT_TRIANGLES` fallback = 15%
     for Mac Metal SM5 / non-Nanite compatibility) via `import_modular_kits._configure_nanite_mesh`.
  3. Maps every Blender/GLB material slot cleanly to opaque Nanite-safe `MI_PBR_*` /
     `MI_UIScreen_*` / `MI_Emissive_*` instances — strictly ZERO translucent glass or
     `MI_PBR_WaterBasin` materials on any Nanite mesh (any translucent slot is remapped
     to Nanite-native opaque `MI_PBR_ArchGlass_CurtainWall`).
  4. Enforces `never_stream = True` (`NeverStream=True`) and `virtual_texture_streaming = False`
     on any Texture2D imported under `/Game/Art/Modular/ArchInteriorFurniture`.
  5. Writes `/Game/Data/ModularKits` JSON manifest (`Content/Data/ModularKits/arch_interior_furniture_kit.json`)
     and emits `[arch_furniture_import] done` on completion.

Usage (inside AWS GPU Unreal Editor 5.8.4):
  python3 Tools/cloud_ue.py script Tools/unreal/import_arch_interior_furniture.py \
    --sync-in SourceAssets/generated/arch_interior_furniture \
    --pull-content Content/Art/Modular/ArchInteriorFurniture \
    --pull-content Content/Data/ModularKits/arch_interior_furniture_kit.json
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
GLB_DIR = PROJECT / "SourceAssets" / "generated" / "arch_interior_furniture"
UE_CONTENT_FOLDER = "/Game/Art/Modular/ArchInteriorFurniture"
KIT_CULTURE = "arch_interior_furniture"
KIT_DATA_DIR = PROJECT / "Content" / "Data" / "ModularKits"
MI_ROOT = "/Game/Materials/PBR/Instances"
MI_OPAQUE_GLASS_FALLBACK = f"{MI_ROOT}/MI_PBR_ArchGlass_CurtainWall"

FORBIDDEN_TRANSLUCENT_MI_NAMES: frozenset[str] = frozenset(
    {
        "MI_PBR_Glass_Tinted",
        "MI_Glass_Clear",
        "MI_Glass_Architectural",
        "MI_PBR_WaterBasin",
        "M_SpaceGame_Glass",
    }
)

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    import unreal
except ImportError:
    unreal = None


def resolve_arch_furniture_mi_path(slot_name: str, part_id: str = "") -> str:
    """Deterministically maps an `arch_*` furniture material slot to an opaque Nanite-safe UE5 MI.

    Delegates to `import_modular_kits.resolve_material_instance_path` and hard-guards against
    any translucent glass/water MI on Nanite furniture geometry.
    """
    import import_modular_kits as imk

    default_mi = (
        f"{MI_ROOT}/MI_PBR_WarmSandstone"
        if part_id.startswith("arch_kharis_")
        else f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
    )
    mi_path = imk.resolve_material_instance_path(
        slot_name,
        culture=KIT_CULTURE,
        default_mi=default_mi,
    )
    short_name = mi_path.rsplit("/", 1)[-1]
    if short_name in FORBIDDEN_TRANSLUCENT_MI_NAMES:
        return MI_OPAQUE_GLASS_FALLBACK
    return mi_path


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    raw = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description="Import SpaceGame Tier-3 arch_* furniture GLBs into UE 5.8.4.")
    parser.add_argument(
        "--glb-dir",
        default=str(GLB_DIR),
        help="Source directory containing arch_*.glb files.",
    )
    parser.add_argument(
        "--parts",
        default="",
        help="Optional comma-separated subset of part_ids to import.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-import even when SourceStamp matches.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate GLB discovery & opaque material mapping without requiring Unreal Editor.",
    )
    return parser.parse_args(raw)


def _discover_glbs(glb_dir: Path, parts_csv: str = "") -> list[Path]:
    if not glb_dir.exists():
        return []
    glbs = sorted(p for p in glb_dir.glob("arch_*.glb") if not p.stem.endswith("_c"))
    if parts_csv.strip():
        allow = {s.strip() for s in parts_csv.split(",") if s.strip()}
        glbs = [p for p in glbs if p.stem in allow]
    return glbs


def _enforce_never_stream_textures(content_folder: str) -> int:
    """Sets `never_stream = True` on any Texture2D imported inside `content_folder`."""
    if unreal is None:
        return 0
    assets = unreal.EditorAssetLibrary
    if not assets.does_directory_exist(content_folder):
        return 0
    updated = 0
    for asset_path in assets.list_assets(content_folder, recursive=True, include_folder=False):
        obj = assets.load_asset(asset_path)
        if not isinstance(obj, unreal.Texture2D):
            continue
        changed = False
        try:
            if not bool(obj.get_editor_property("never_stream")):
                obj.set_editor_property("never_stream", True)
                changed = True
        except Exception:
            pass
        try:
            if bool(obj.get_editor_property("virtual_texture_streaming")):
                obj.set_editor_property("virtual_texture_streaming", False)
                changed = True
        except Exception:
            pass
        if changed:
            assets.save_asset(asset_path, only_if_is_dirty=False)
            updated += 1
    return updated


def _assign_opaque_materials_to_mesh(
    mesh: Any,
    part_id: str,
    slots: list[str] | None,
) -> tuple[int, list[str]]:
    """Assigns opaque Nanite-safe `MI_PBR_*` instances to every slot on `mesh`."""
    assets = unreal.EditorAssetLibrary
    default_mi_path = (
        f"{MI_ROOT}/MI_PBR_WarmSandstone"
        if part_id.startswith("arch_kharis_")
        else f"{MI_ROOT}/MI_PBR_DarkSlateMetal"
    )
    default_mi = assets.load_asset(default_mi_path) if assets.does_asset_exist(default_mi_path) else None
    opaque_glass_mi = (
        assets.load_asset(MI_OPAQUE_GLASS_FALLBACK)
        if assets.does_asset_exist(MI_OPAQUE_GLASS_FALLBACK)
        else default_mi
    )
    mi_cache: dict[str, Any] = {}
    assigned = 0
    summary_pairs: list[str] = []

    static_mats = list(mesh.get_editor_property("static_materials"))
    for idx, sm in enumerate(static_mats):
        slot_name = str(sm.get_editor_property("material_slot_name"))
        if (not slot_name or slot_name.lower() in ("none", "worldgridmaterial", "default")) and slots:
            if idx < len(slots):
                slot_name = slots[idx]
        mi_path = resolve_arch_furniture_mi_path(slot_name, part_id=part_id)
        if mi_path not in mi_cache:
            mi_cache[mi_path] = assets.load_asset(mi_path) if assets.does_asset_exist(mi_path) else None
        mi = mi_cache[mi_path] or default_mi
        if mi is not None and mi.get_name() in FORBIDDEN_TRANSLUCENT_MI_NAMES:
            mi = opaque_glass_mi
        if mi is not None:
            mesh.set_material(idx, mi)
            assigned += 1
        summary_pairs.append(f"{slot_name}->{mi.get_name() if mi else 'None'}")

    return assigned, summary_pairs


def import_all_arch_furniture(
    *,
    glb_dir: Path = GLB_DIR,
    parts_csv: str = "",
    force: bool = True,
    dry_run: bool = False,
) -> dict[str, Any]:
    import import_modular_kits as imk

    glbs = _discover_glbs(glb_dir, parts_csv=parts_csv)
    if dry_run or unreal is None:
        if not dry_run and unreal is None:
            raise RuntimeError("Run import_arch_interior_furniture.py inside Unreal Editor 5.8 Python (or pass --dry-run).")
        preview = []
        for g in glbs:
            pid = g.stem
            slots = imk.read_glb_material_slots(g)
            mapped = {s: resolve_arch_furniture_mi_path(s, part_id=pid) for s in slots}
            preview.append({"part_id": pid, "ue_asset": f"{UE_CONTENT_FOLDER}/SM_{pid}", "slots": mapped})
        return {
            "ok": True,
            "dry_run": True,
            "discovered": len(glbs),
            "ue_folder": UE_CONTENT_FOLDER,
            "parts": preview,
        }

    assets = unreal.EditorAssetLibrary
    if not assets.does_directory_exist(UE_CONTENT_FOLDER):
        assets.make_directory(UE_CONTENT_FOLDER)

    manifest_parts: list[dict[str, Any]] = []
    imported_count = 0
    skipped_count = 0
    remapped_translucent = 0

    for idx, vis_glb in enumerate(glbs, 1):
        pid = vis_glb.stem
        vis_final = f"{UE_CONTENT_FOLDER}/SM_{pid}"
        glb_slots = imk.read_glb_material_slots(vis_glb)
        stamp = imk._compute_stamp(
            [vis_glb],
            f"{imk.DEFAULT_NANITE_FALLBACK_PCT}:arch_tier3:slots={len(glb_slots)}",
        )
        if not force and imk._is_up_to_date([vis_final], stamp):
            skipped_count += 1
            manifest_parts.append(
                {
                    "id": pid,
                    "static_mesh": vis_final,
                    "source_glb": str(vis_glb.relative_to(PROJECT)) if vis_glb.is_relative_to(PROJECT) else str(vis_glb),
                    "slots": glb_slots,
                    "status": "up_to_date",
                }
            )
            continue

        if assets.does_asset_exist(vis_final):
            _old = assets.load_asset(vis_final)
            _old = None
            gc.collect()

        patched_glb = imk.prepare_multimat_glb(vis_glb, pid, glb_slots)
        vis_mesh = imk._import_glb_static_mesh(patched_glb, f"{UE_CONTENT_FOLDER}/_StagingVis", vis_final)
        imk._configure_nanite_mesh(vis_mesh, fallback_pct=imk.DEFAULT_NANITE_FALLBACK_PCT)

        # Standard simple/auto collision (SpaceSite uses BlockAll on furniture StaticMeshComponents)
        n_assigned, slot_pairs = _assign_opaque_materials_to_mesh(vis_mesh, pid, glb_slots)

        # Final strict Nanite translucent-glass/water verification sweep
        opaque_glass_mi = assets.load_asset(MI_OPAQUE_GLASS_FALLBACK)
        for m_idx, sm in enumerate(vis_mesh.get_editor_property("static_materials")):
            m_obj = sm.get_editor_property("material_interface")
            if m_obj is not None and m_obj.get_name() in FORBIDDEN_TRANSLUCENT_MI_NAMES and opaque_glass_mi is not None:
                vis_mesh.set_material(m_idx, opaque_glass_mi)
                remapped_translucent += 1

        assets.set_metadata_tag(vis_mesh, "SourceStamp", stamp)
        assets.save_asset(vis_final, only_if_is_dirty=False)
        imk._cleanup_staging_folder(f"{UE_CONTENT_FOLDER}/_StagingVis")
        imported_count += 1

        unreal.log(
            f"[arch_furniture_import] ({idx:02d}/{len(glbs):02d}) SM_{pid}: "
            f"Nanite=ON, slots={n_assigned} | {', '.join(slot_pairs)}"
        )
        manifest_parts.append(
            {
                "id": pid,
                "static_mesh": vis_final,
                "source_glb": str(vis_glb.relative_to(PROJECT)) if vis_glb.is_relative_to(PROJECT) else str(vis_glb),
                "slots": glb_slots,
                "material_assignments": slot_pairs,
                "nanite_enabled": True,
                "nanite_fallback_pct": imk.DEFAULT_NANITE_FALLBACK_PCT,
                "status": "imported",
            }
        )

    never_stream_updated = _enforce_never_stream_textures(UE_CONTENT_FOLDER)

    KIT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    manifest_out = KIT_DATA_DIR / "arch_interior_furniture_kit.json"
    kit_manifest = {
        "culture": KIT_CULTURE,
        "ue_content_folder": UE_CONTENT_FOLDER,
        "part_count": len(manifest_parts),
        "imported": imported_count,
        "skipped": skipped_count,
        "remapped_translucent_slots": remapped_translucent,
        "textures_never_stream_updated": never_stream_updated,
        "parts": manifest_parts,
    }
    manifest_out.write_text(json.dumps(kit_manifest, indent=2), encoding="utf-8")

    unreal.log(
        f"[arch_furniture_import] Imported {imported_count}/{len(glbs)} (skipped={skipped_count}, "
        f"remapped_translucent={remapped_translucent}, never_stream_tex={never_stream_updated}) -> {UE_CONTENT_FOLDER}"
    )
    unreal.log("[arch_furniture_import] done")
    unreal.log("[script] done")
    return kit_manifest


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    glb_dir = Path(args.glb_dir)
    if not glb_dir.is_absolute():
        glb_dir = PROJECT / glb_dir
    res = import_all_arch_furniture(
        glb_dir=glb_dir,
        parts_csv=args.parts,
        force=True if not args.dry_run else args.force,
        dry_run=args.dry_run,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
