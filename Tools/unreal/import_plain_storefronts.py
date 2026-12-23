"""The storefront picture without words, in the texture that every town already uses.

The asset keeps its name and every setting (see KEEP); no mesh, material or place has to be touched.
"""
from __future__ import annotations

from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/"SourceAssets/pbr_library/ui_decals/urban_storefront_plain.png"
ASSET = "/Game/Materials/PBR/Decals/T_Decal_UrbanStorefrontSignage"
KEEP = ("compression_settings", "srgb", "flip_green_channel", "mip_gen_settings", "lod_group", "never_stream",
        "virtual_texture_streaming", "lod_bias", "max_texture_size", "filter", "address_x", "address_y")


def state(texture):
    return {k: str(texture.get_editor_property(k)) for k in KEEP} | {"size": (texture.blueprint_get_size_x(), texture.blueprint_get_size_y())}


def main():
    lib = unreal.EditorAssetLibrary
    old = lib.load_asset(ASSET)
    if not SOURCE.is_file() or not old:
        raise FileNotFoundError(f"{SOURCE} -> {ASSET}")
    before, settings = state(old), {k: old.get_editor_property(k) for k in KEEP}
    unreal.log(f"[plain storefronts] before {before}")
    task = unreal.AssetImportTask()
    folder, name = ASSET.rsplit("/", 1)
    for key, value in dict(filename=str(SOURCE), destination_path=folder, destination_name=name, automated=True,
                           replace_existing=True, save=False).items():
        task.set_editor_property(key, value)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    new = lib.load_asset(ASSET)
    for key, value in settings.items():
        new.set_editor_property(key, value)
    after = state(new)
    unreal.log(f"[plain storefronts] after  {after}")
    if after != before:
        raise RuntimeError("The texture came out with other settings, nothing saved")
    if not lib.save_asset(ASSET, only_if_is_dirty=False):
        raise RuntimeError(f"Cannot save {ASSET}")


if __name__ == "__main__":
    main()
