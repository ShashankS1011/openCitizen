"""New pictures in existing textures: the ship skins without words (generate_plain_hull_4k.py), pad paint, sign plates and trim.

Every asset keeps its name and its settings, so that no material or mesh has to be touched.
"""
from __future__ import annotations

from pathlib import Path
import sys

import unreal

ROOT = Path(__file__).resolve().parents[2]
SKIN, DECAL, TRIM = "/Game/Materials/PBR/Textures/ShipPaneling/", "/Game/Materials/PBR/Decals/", "/Game/Locations/Shared/Textures/"
KEEP = ("compression_settings", "srgb", "flip_green_channel", "mip_gen_settings", "lod_group", "never_stream",
        "virtual_texture_streaming", "lod_bias", "max_texture_size", "filter", "address_x", "address_y")


def pictures():
    ship = ROOT/"SourceAssets/generated/ship_textures"
    for stem, tag in (("sc_hull_panel_light_4k", "ScHullPanelLight4k"), ("sc_hull_panel_dark_4k", "ScHullPanelDark4k"),
                      ("sc_hull_greeble_trim_4k", "ScHullGreebleTrim4k")):
        for part, suffix in (("col", "Col"), ("nor", "Nor"), ("height", "Disp")):
            yield ship/f"{stem}_{part}.png", SKIN+f"T_{tag}_{suffix}"
        for part, suffix in (("rough", "Rough"), ("ao", "AO"), ("metal", "Metal")):
            yield ship/"ue_split"/f"{stem}_{part}.png", SKIN+f"T_{tag}_{suffix}"
    for stem, name in (("scifi_pad_markings", "ScifiPadMarkings"), ("decal_stencils", "DecalStencils"), ("scifi_signage_atlas", "ScifiSignageAtlas")):
        yield ROOT/"SourceAssets/pbr_library/decals"/f"{stem}.png", DECAL+"T_Decal_"+name
    for part, suffix in (("col", "Col"), ("nor", "Nor"), ("orm", "ORM")):
        yield ROOT/"SourceAssets/generated/location_textures"/f"loc_trim_arch_{part}.png", TRIM+"T_LocTrimArch_"+suffix


def main():
    # --only takes the start of a file name.
    only = sys.argv[sys.argv.index("--only")+1] if "--only" in sys.argv else ""
    lib, jobs = unreal.EditorAssetLibrary, [job for job in pictures() if job[0].name.startswith(only)]
    for source, path in jobs:
        if not source.is_file() or not lib.does_asset_exist(path):
            raise FileNotFoundError(f"{source} -> {path}")
    for source, path in jobs:
        old = lib.load_asset(path)
        settings = {key: old.get_editor_property(key) for key in KEEP}
        task = unreal.AssetImportTask()
        for key, value in dict(filename=str(source), destination_path=path.rsplit("/", 1)[0], destination_name=path.rsplit("/", 1)[1],
                               automated=True, replace_existing=True, save=False).items():
            task.set_editor_property(key, value)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        new = lib.load_asset(path)
        for key, value in settings.items():
            new.set_editor_property(key, value)
        if not lib.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError(f"Cannot save {path}")
        unreal.log(f"[plain markings] {path} {new.blueprint_get_size_x()}")
    unreal.log(f"[plain markings] {len(jobs)} textures")


if __name__ == "__main__":
    main()
