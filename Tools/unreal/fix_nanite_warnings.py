#!/usr/bin/env python3
"""UE 5.8 Zero-Warning Nanite Material Usage & Translucent-on-Nanite Fixer.

Fast, idempotent Unreal Editor Python script that eliminates all 4 live UE 5.8 Vulkan SM6
Nanite material usage warnings across `/Game/` assets:
  1. `/Game/Weapons/Space/M_gun_glass.M_gun_glass` (translucent weapon optics on SM_pistol/SM_rifle)
  2. `/Game/Blocks/M_Block_armor_plate.M_Block_armor_plate` (opaque block PBR material missing bUsedWithNanite)
  3. `/Game/Materials/PBR/Instances/MI_Glass_Clear.MI_Glass_Clear` (translucent glass on Nanite meshes)
  4. `/Game/Materials/PBR/Instances/MI_PBR_Glass_Tinted.MI_PBR_Glass_Tinted` (translucent glass on Nanite meshes)

Policy:
  - Opaque / Masked materials (M_Block_armor_plate, all opaque M_Block*, and any opaque/masked
    base material referenced by a Nanite StaticMesh): set `used_with_nanite = True`, recompile, save.
  - Translucent materials on Nanite StaticMeshes (cannot use Nanite in UE 5.8):
      * Weapons, Vehicles, Ships (see-through cockpit canopies), OutpostInterior* walkable rooms,
        MicroKit* props/balustrades/elevators/canopies, and enterable `*_interior_*` shells:
        preserve crystal-clear translucent materials and set `nanite_settings.enabled = False`.
      * Large solid exterior architectural facade/tower shells (e.g. Concord Spire / Capitol):
        keep `Nanite=True` and remap decorative glazing/water slots to opaque Nanite-native
        `MI_PBR_ArchGlass_CurtainWall`, `MI_PBR_ArchGlass_WarmDesert`, or `MI_PBR_WaterBasin_Opaque`.

Usage (run on AWS UE 5.8 workstation):
    python3 Tools/cloud_ue.py script Tools/unreal/fix_nanite_warnings.py \
      --pull-content Content/Blocks \
      --pull-content Content/Weapons \
      --pull-content Content/Materials \
      --pull-content Content/Art \
      --pull-content Content/Places \
      --pull-content Content/Ships \
      --pull-content Content/Vehicles
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

try:
    import unreal  # type: ignore
except ImportError:  # pragma: no cover - allows pure-Python policy verification outside UE Editor
    unreal = None

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

PBR_MI_ROOT = "/Game/Materials/PBR/Instances"
MI_ARCH_GLASS_CURTAINWALL = f"{PBR_MI_ROOT}/MI_PBR_ArchGlass_CurtainWall"
MI_ARCH_GLASS_WARM_DESERT = f"{PBR_MI_ROOT}/MI_PBR_ArchGlass_WarmDesert"
MI_WATER_BASIN_OPAQUE = f"{PBR_MI_ROOT}/MI_PBR_WaterBasin_Opaque"

# Explicit opaque materials known to be assigned dynamically or statically onto Nanite meshes.
EXPLICIT_OPAQUE_NANITE_MATERIALS: tuple[str, ...] = (
    "/Game/Blocks/M_Block_armor_plate",
    "/Game/Blocks/M_Block",
)

# Scan roots covering all gameplay meshes + legacy V1 ship/bike canopies while keeping
# multi-million-triangle V7/V6 hero ships (`/Game/Art/Ships/V7`) 100% Nanite-protected.
STATIC_MESH_SCAN_ROOTS: tuple[str, ...] = (
    "/Game/Weapons",
    "/Game/Blocks",
    "/Game/Art/Modular",
    "/Game/Art/Cities",
    "/Game/Places",
    "/Game/Ships",
    "/Game/Vehicles",
)

# Read-only audit root for multi-million-tri V7 ships (NEVER disable Nanite or opaque cockpits!).
V7_SHIP_AUDIT_ONLY_ROOTS: tuple[str, ...] = (
    "/Game/Art/Ships/V7",
)

KNOWN_TRANSLUCENT_MAT_NAMES: frozenset[str] = frozenset(
    {
        "M_glass",
        "M_gun_glass",
        "M_BlockGlass",
        "MI_Glass_Clear",
        "MI_PBR_Glass_Tinted",
        "MI_Glass_Architectural",
        "MI_PBR_WaterBasin",
    }
)

# Folder prefixes whose meshes with translucent glass MUST keep crystal-clear see-through glass
# by disabling Nanite (cockpit canopies, weapon optics, enterable outpost interiors, small glass props).
KEEP_TRANSPARENT_PATH_PREFIXES: tuple[str, ...] = (
    "/Game/Weapons/",
    "/Game/Vehicles/",
    "/Game/Art/Ships/",
    "/Game/Ships/",
    "/Game/Art/Modular/OutpostInterior",
    "/Game/Art/Modular/MicroKit",
)

# Filename/asset tokens that require genuine see-through transparency (never opaque glazing).
KEEP_TRANSPARENT_NAME_TOKENS: tuple[str, ...] = (
    "_interior_",
    "_int_",
    "viewport",
    "link_tunnel",
    "glass_elevator",
    "glass_balustrade",
    "balustrade",
    "conservatory",
    "transit_shelter",
    "rain_shelter",
    "noise_barrier",
    "platform_screen_door",
    "floating_glass_stair",
    "water_wall",
    "ballistic_window",
    "curved_glass_bay",
    "cryo_stasis",
    "scanner_bed",
    "bio_specimen",
    "terrarium",
    "chandelier",
    "pendant_lamp",
    "fare_gate",
    "security_scanner",
    "optical_sensor",
    "holo_",
    "biolab",
    "dispatch_control",
    "river_suspension_walkway",
    "medbay",
    "clinic",
    "assay_lab",
    "cantina",
    "bazaar",
    "hotel_lobby",
    "lounge",
    "library",
    "archive",
    "cafe",
    "shop",
    "armory",
    "diner",
    "apartment",
    "pistol",
    "rifle",
)

DESERT_WARM_PREFIXES: tuple[str, ...] = (
    "sm_fs_",
    "sm_sh2_",
    "sm_sh3_",
    "sm_oif_",
    "sm_kharis_",
    "sm_kwg_",
)

DESERT_WARM_FOLDER_TOKENS: tuple[str, ...] = (
    "frontiershanty",
    "shanty_",
    "kharis",
    "outpostinteriorfrontier",
)

WATER_SLOT_TOKENS: tuple[str, ...] = (
    "water",
    "basin",
    "fountain",
    "pool",
)


def classify_translucent_mesh(asset_path: str, translucent_slots: list[tuple[int, str, str]]) -> dict[str, Any]:
    """Deterministically classifies whether a Nanite mesh with translucent slots should disable Nanite
    (preserving real see-through glass) or remap decorative exterior facade glass to opaque Nanite MIs.
    """
    pkg = asset_path.split(".")[0]
    short = pkg.rsplit("/", 1)[-1]
    short_lower = short.lower()
    pkg_lower = pkg.lower()

    uses_weapon_glass = any(mat_name == "M_gun_glass" for _idx, _slot, mat_name in translucent_slots)
    keep_by_folder = any(pkg.startswith(prefix) for prefix in KEEP_TRANSPARENT_PATH_PREFIXES)
    keep_by_token = any(tok in short_lower for tok in KEEP_TRANSPARENT_NAME_TOKENS)

    if uses_weapon_glass or keep_by_folder or keep_by_token:
        return {
            "policy": "disable_nanite_keep_translucent",
            "slot_remaps": {},
        }

    is_desert = short_lower.startswith(DESERT_WARM_PREFIXES) or any(
        tok in pkg_lower for tok in DESERT_WARM_FOLDER_TOKENS
    )
    default_opaque_mi = MI_ARCH_GLASS_WARM_DESERT if is_desert else MI_ARCH_GLASS_CURTAINWALL

    slot_remaps: dict[int, str] = {}
    for idx, slot_name, mat_name in translucent_slots:
        s_low = f"{slot_name} {mat_name}".lower()
        if any(tok in s_low for tok in WATER_SLOT_TOKENS):
            slot_remaps[idx] = MI_WATER_BASIN_OPAQUE
        else:
            slot_remaps[idx] = default_opaque_mi

    return {
        "policy": "remap_opaque_nanite_glass",
        "slot_remaps": slot_remaps,
    }


def _require_unreal() -> None:
    if unreal is None:
        raise RuntimeError("fix_nanite_warnings.py must be executed inside Unreal Editor Python")


def _get_base_material(mat_interface):
    if mat_interface is None:
        return None
    if isinstance(mat_interface, unreal.Material):
        return mat_interface
    if hasattr(mat_interface, "get_base_material"):
        try:
            return mat_interface.get_base_material()
        except Exception:
            return None
    return None


def _is_translucent_material(mat_interface) -> bool:
    if mat_interface is None:
        return False
    if mat_interface.get_name() in KNOWN_TRANSLUCENT_MAT_NAMES:
        return True
    base = _get_base_material(mat_interface)
    if base is not None:
        try:
            return base.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_TRANSLUCENT
        except Exception:
            pass
    return False


def _ensure_opaque_material_used_with_nanite(
    mat_interface,
    checked_base_paths: set[str],
    updated_materials: list[str],
) -> bool:
    """Enables `used_with_nanite = True` on an opaque/masked base Material (saving once per material)."""
    base = _get_base_material(mat_interface)
    if base is None:
        return False
    base_pkg = base.get_path_name().split(".")[0]
    if base_pkg in checked_base_paths:
        return False
    checked_base_paths.add(base_pkg)

    try:
        blend_mode = base.get_editor_property("blend_mode")
        if blend_mode not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED):
            return False
        if bool(base.get_editor_property("used_with_nanite")):
            return False
        base.set_editor_property("used_with_nanite", True)
        unreal.MaterialEditingLibrary.recompile_material(base)
        unreal.EditorAssetLibrary.save_asset(base_pkg, only_if_is_dirty=False)
        updated_materials.append(base_pkg)
        unreal.log(f"[fix_nanite_warnings] enabled used_with_nanite=True on opaque material {base_pkg}")
        return True
    except Exception as exc:
        unreal.log_warning(f"[fix_nanite_warnings] failed enabling used_with_nanite on {base_pkg}: {exc}")
        return False


def _load_or_build_opaque_arch_glass_mis() -> dict[str, Any]:
    assets = unreal.EditorAssetLibrary
    targets = (MI_ARCH_GLASS_CURTAINWALL, MI_ARCH_GLASS_WARM_DESERT, MI_WATER_BASIN_OPAQUE)
    loaded: dict[str, Any] = {}
    missing = [p for p in targets if not assets.does_asset_exist(p)]
    if missing:
        try:
            import polish_city_pbr_materials as pcpm  # type: ignore

            master = pcpm.build_opaque_arch_glass_master()
            loaded.update(pcpm.create_or_update_opaque_arch_glass_instances(master))
        except Exception as exc:
            unreal.log_warning(f"[fix_nanite_warnings] could not auto-build opaque arch glass MIs: {exc}")

    for path in targets:
        if path not in loaded and assets.does_asset_exist(path):
            mi = assets.load_asset(path)
            if mi is not None:
                loaded[path] = mi
    return loaded


def _fix_block_materials(checked_base_paths: set[str], updated_materials: list[str]) -> None:
    """Ensures M_Block_armor_plate and all opaque /Game/Blocks/M_Block* materials have used_with_nanite=True."""
    assets = unreal.EditorAssetLibrary
    candidates: list[str] = list(EXPLICIT_OPAQUE_NANITE_MATERIALS)
    if assets.does_directory_exist("/Game/Blocks"):
        for ap_full in sorted(assets.list_assets("/Game/Blocks", recursive=False, include_folder=False)):
            pkg = ap_full.split(".")[0]
            short = pkg.rsplit("/", 1)[-1]
            if short.startswith("M_") and pkg not in candidates:
                candidates.append(pkg)

    for pkg in candidates:
        if not assets.does_asset_exist(pkg):
            continue
        obj = assets.load_asset(pkg)
        if obj is not None:
            _ensure_opaque_material_used_with_nanite(obj, checked_base_paths, updated_materials)


def _list_static_meshes_in_roots(roots: tuple[str, ...]) -> list[str]:
    """Fast AssetRegistry enumeration of StaticMesh package paths across target folders."""
    assets = unreal.EditorAssetLibrary
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    mesh_pkgs: set[str] = set()

    for root in roots:
        if not assets.does_directory_exist(root):
            continue
        ar_filter = unreal.ARFilter(
            package_paths=[root],
            recursive_paths=True,
            class_paths=[unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh")],
        )
        try:
            found = registry.get_assets(ar_filter)
            for ad in found:
                pkg = str(ad.package_name)
                if pkg:
                    mesh_pkgs.add(pkg)
        except Exception:
            # Fallback for older/alternate AssetRegistry Python bindings.
            for ap_full in assets.list_assets(root, recursive=True, include_folder=False):
                pkg = ap_full.split(".")[0]
                short = pkg.rsplit("/", 1)[-1]
                if short.startswith("SM_"):
                    mesh_pkgs.add(pkg)

    return sorted(mesh_pkgs)


def main() -> int:
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    checked_base_paths: set[str] = set()
    updated_opaque_materials: list[str] = []
    disabled_nanite_meshes: list[dict[str, Any]] = []
    remapped_opaque_meshes: list[dict[str, Any]] = []
    already_clean = 0
    non_nanite_skipped = 0

    # 1. Fix opaque /Game/Blocks/M_Block_armor_plate (+ all opaque /Game/Blocks/M_*) & ensure arch glass MIs.
    _fix_block_materials(checked_base_paths, updated_opaque_materials)
    opaque_glass_mis = _load_or_build_opaque_arch_glass_mis()
    for mi in opaque_glass_mis.values():
        _ensure_opaque_material_used_with_nanite(mi, checked_base_paths, updated_opaque_materials)

    # 2. Scan all gameplay StaticMeshes across target roots for Nanite material usage violations.
    mesh_pkgs = _list_static_meshes_in_roots(STATIC_MESH_SCAN_ROOTS)
    for pkg in mesh_pkgs:
        mesh = assets.load_asset(pkg)
        if not isinstance(mesh, unreal.StaticMesh):
            continue

        settings = mesh.get_editor_property("nanite_settings")
        if not bool(settings.get_editor_property("enabled")):
            non_nanite_skipped += 1
            continue

        static_mats = mesh.get_editor_property("static_materials")
        translucent_slots: list[tuple[int, str, str]] = []
        for idx, sm in enumerate(static_mats):
            slot_name = str(sm.get_editor_property("material_slot_name"))
            mat_iface = sm.get_editor_property("material_interface")
            if mat_iface is None:
                continue
            if _is_translucent_material(mat_iface):
                translucent_slots.append((idx, slot_name, mat_iface.get_name()))
            else:
                # Guarantee any opaque/masked material used on a Nanite mesh has used_with_nanite=True.
                _ensure_opaque_material_used_with_nanite(mat_iface, checked_base_paths, updated_opaque_materials)

        if not translucent_slots:
            already_clean += 1
            continue

        decision = classify_translucent_mesh(pkg, translucent_slots)
        mesh_dirty = False

        if decision["policy"] == "remap_opaque_nanite_glass":
            remaps: dict[int, str] = decision["slot_remaps"]
            all_targets_available = all(target_path in opaque_glass_mis for target_path in remaps.values())
            if all_targets_available and remaps:
                slot_changes: list[str] = []
                for idx, slot_name, cur_name in translucent_slots:
                    target_path = remaps[idx]
                    target_mi = opaque_glass_mis[target_path]
                    mesh.set_material(idx, target_mi)
                    slot_changes.append(f"{slot_name}:{cur_name}->{target_mi.get_name()}")
                    mesh_dirty = True
                if mesh_dirty:
                    remapped_opaque_meshes.append({"asset": pkg, "changes": slot_changes})
            else:
                decision["policy"] = "disable_nanite_keep_translucent"

        if decision["policy"] == "disable_nanite_keep_translucent":
            settings.set_editor_property("enabled", False)
            sm_sub.set_nanite_settings(mesh, settings, True)
            mesh_dirty = True
            disabled_nanite_meshes.append(
                {
                    "asset": pkg,
                    "translucent_mats": sorted({mat_name for _i, _s, mat_name in translucent_slots}),
                }
            )

        if mesh_dirty:
            assets.save_asset(pkg, only_if_is_dirty=False)

    # 3. Read-only audit of multi-million-triangle V7 hero ships (do NOT disable Nanite or opaque cockpits).
    v7_ship_translucent_audit: list[dict[str, Any]] = []
    for pkg in _list_static_meshes_in_roots(V7_SHIP_AUDIT_ONLY_ROOTS):
        mesh = assets.load_asset(pkg)
        if not isinstance(mesh, unreal.StaticMesh):
            continue
        settings = mesh.get_editor_property("nanite_settings")
        if not bool(settings.get_editor_property("enabled")):
            continue
        found_translucent: list[str] = []
        for sm in mesh.get_editor_property("static_materials"):
            mat_iface = sm.get_editor_property("material_interface")
            if mat_iface is not None and _is_translucent_material(mat_iface):
                found_translucent.append(f"{sm.get_editor_property('material_slot_name')}->{mat_iface.get_name()}")
        if found_translucent:
            v7_ship_translucent_audit.append({"asset": pkg, "translucent_slots": found_translucent})

    report = {
        "ok": True,
        "scanned_static_meshes": len(mesh_pkgs),
        "already_clean_nanite": already_clean,
        "non_nanite_skipped": non_nanite_skipped,
        "updated_opaque_materials_count": len(updated_opaque_materials),
        "updated_opaque_materials": updated_opaque_materials,
        "remapped_opaque_nanite_count": len(remapped_opaque_meshes),
        "remapped_opaque_nanite_meshes": remapped_opaque_meshes,
        "disabled_nanite_transparent_count": len(disabled_nanite_meshes),
        "disabled_nanite_transparent_meshes": disabled_nanite_meshes,
        "v7_ship_nanite_translucent_audit_count": len(v7_ship_translucent_audit),
        "v7_ship_nanite_translucent_audit": v7_ship_translucent_audit,
    }
    report_path = REPO_ROOT / "Saved" / "Reports" / "fix_nanite_warnings_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    unreal.log(
        f"[script] fix_nanite_warnings: scanned={len(mesh_pkgs)}, "
        f"opaque_mats_fixed={len(updated_opaque_materials)}, "
        f"remapped_opaque_nanite={len(remapped_opaque_meshes)}, "
        f"disabled_nanite_transparent={len(disabled_nanite_meshes)}, "
        f"already_clean={already_clean}, "
        f"v7_ship_audit_only={len(v7_ship_translucent_audit)}"
    )
    unreal.log("[script] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
