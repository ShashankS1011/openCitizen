#!/usr/bin/env python3
"""Enables bUsedWithNanite on all eligible Surface Opaque/Masked UMaterials so UE 5.8 Vulkan SM6
Nanite renders every ship, modular building, prop, and weapon with zero WorldGridMaterial fallbacks."""

import unreal


def main() -> None:
    assets = unreal.EditorAssetLibrary
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    roots = [
        "/Game/Materials",
        "/Game/Planet",
        "/Game/Ships",
        "/Game/Art",
        "/Game/Weapons",
        "/Game/Space",
        "/Game/Places",
    ]
    ar.scan_paths_synchronous(roots, True)

    updated = 0
    checked = 0
    for root in roots:
        if not assets.does_directory_exist(root):
            continue
        for ap_full in sorted(assets.list_assets(root, recursive=True, include_folder=False)):
            ap = ap_full.split(".")[0]
            adata = ar.get_asset_by_object_path(ap_full)
            if adata and str(adata.asset_class_path.asset_name) != "Material":
                continue
            obj = assets.load_asset(ap)
            if not isinstance(obj, unreal.Material):
                continue
            checked += 1
            domain = obj.get_editor_property("material_domain")
            blend = obj.get_editor_property("blend_mode")
            if domain != unreal.MaterialDomain.MD_SURFACE:
                continue
            if blend not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED):
                continue
            cur = bool(obj.get_editor_property("used_with_nanite"))
            if not cur:
                obj.set_editor_property("used_with_nanite", True)
                assets.save_asset(ap, only_if_is_dirty=False)
                updated += 1

    unreal.log(f"[script] enable_nanite_usage: checked={checked} UMaterials, updated={updated} with bUsedWithNanite=True")
    unreal.log("[script] done")


if __name__ == "__main__":
    main()
