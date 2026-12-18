#!/usr/bin/env python3
"""In-place 5-second material slot remapper for imported /Game/Art/Ships/V6/* StaticMeshes."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import unreal

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import import_modular_kits as imk  # noqa: E402
import build_sc_ship_materials as bsm  # noqa: E402


def _update_sc_hull_mis(assets) -> list[str]:
    """Updates scalar/vector calibration on existing 4K SC Hull MIs in-place (< 2s, zero texture re-import)."""
    updated_mis: list[str] = []
    for rec in bsm.SC_SHIP_MI_RECIPES:
        path = f"{bsm.MI_FOLDER}/{rec['name']}"
        if not assets.does_asset_exist(path):
            continue
        mi = assets.load_asset(path)
        if mi is None:
            continue
        scalars = {
            "AlbedoCalibration": rec["albedo_cal"],
            "PhysicalSizeM": rec["physical_size_m"],
            "NormalStrength": rec["normal_str"],
            "RoughBias": rec["rbias"],
            "RoughMin": rec["rmin"],
            "RoughMax": rec["rmax"],
            "MetallicOverride": rec["metallic"],
            "Wealth": rec["wealth"],
            "Wear": rec["wear"],
        }
        for k, v in scalars.items():
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, k, float(v))
        unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
            mi, "PrimaryTint", unreal.LinearColor(*rec["tint"])
        )
        unreal.MaterialEditingLibrary.update_material_instance(mi)
        assets.save_asset(path, only_if_is_dirty=False)
        updated_mis.append(rec["name"])
    return updated_mis


LEGACY_NANITE_MATERIAL_FOLDERS: tuple[str, ...] = (
    "/Game/Places/anchorage",
    "/Game/Places/kiln",
    "/Game/Places/meridian",
    "/Game/Places/outpost",
    "/Game/Places/station",
    "/Game/Places/tycho",
    "/Game/Ships/Bastion",
    "/Game/Ships/Citadel",
    "/Game/Ships/Wyvern",
)


def _enable_nanite_on_legacy_materials(assets) -> list[str]:
    """Fixes bUsedWithNanite=True on ALL legacy /Game/Places/*/M_* and /Game/Ships/*/M_* materials."""
    fixed: list[str] = []
    for folder in LEGACY_NANITE_MATERIAL_FOLDERS:
        if not assets.does_directory_exist(folder):
            continue
        for ap_full in sorted(assets.list_assets(folder, recursive=False, include_folder=False)):
            ap = ap_full.split(".")[0]
            mat = assets.load_asset(ap)
            if not isinstance(mat, unreal.Material):
                continue
            try:
                if not mat.get_editor_property("used_with_nanite"):
                    mat.set_editor_property("used_with_nanite", True)
                    unreal.MaterialEditingLibrary.recompile_material(mat)
                    assets.save_asset(ap, only_if_is_dirty=False)
                    fixed.append(ap)
            except Exception as exc:
                unreal.log_warning(f"[remap_v6_ships] could not set used_with_nanite on {ap}: {exc}")
    return fixed


def main() -> None:
    assets = unreal.EditorAssetLibrary
    updated_mis = _update_sc_hull_mis(assets)
    fixed_nanite = _enable_nanite_on_legacy_materials(assets)
    updated = []
    for root in ("/Game/Art/Ships/V7", "/Game/Art/Ships/V6"):
        if not assets.does_directory_exist(root):
            continue
        for ap_full in sorted(assets.list_assets(root, recursive=True, include_folder=False)):
            ap = ap_full.split(".")[0]
            short = ap.rsplit("/", 1)[-1]
            if not short.startswith("SM_") or short.endswith("_c"):
                continue
            ship_id = short[3:]
            mesh = assets.load_asset(ap)
            if not isinstance(mesh, unreal.StaticMesh):
                continue
            static_mats = mesh.get_editor_property("static_materials")
            changes = []
            for idx, sm in enumerate(static_mats):
                slot = str(sm.get_editor_property("material_slot_name"))
                target_mi_path = imk.resolve_material_instance_path(slot, culture=ship_id)
                cur = sm.get_editor_property("material_interface")
                cur_name = cur.get_name() if cur else "None"
                target_name = target_mi_path.rsplit("/", 1)[-1]
                if cur_name != target_name:
                    mi = assets.load_asset(target_mi_path)
                    if mi is not None:
                        mesh.set_material(idx, mi)
                        changes.append(f"{slot}:{cur_name}->{target_name}")
            if changes:
                assets.save_asset(ap, only_if_is_dirty=False)
                unreal.log(f"[remap_v6_ships] {short}: {', '.join(changes)}")
                updated.append({"mesh": short, "changes": changes})
    print(json.dumps({"ok": True, "updated_mis": updated_mis, "fixed_nanite": fixed_nanite, "updated": updated}, indent=2))
    unreal.log("[script] done")


if __name__ == "__main__":
    main()
