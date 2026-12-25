"""Pores and fine lines on the heads that came without them, and shorter lashes.

Twelve heads (/Game/MetaHumans/MHC_*) and three finer portraits wear a skin meant for some way off: "Use Micro Skin Details" is off in its parent,
so at talking distance they looked like wax. A switch like that cannot be set in a running game. Each gets a skin of its own here, a child of
the one it wears with that switch on, under /Game/Characters/People/CloseSkin/<head>/Face/. SpaceMetaHuman.cpp puts it on (-PriorSkinRelief: not).
The lashes are made by Tools/assets/lash_masks.py.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LASHES = ROOT/"SourceAssets/generated/lashes"
SKINS = "/Game/Characters/People/CloseSkin/"
SWITCH = "Use Micro Skin Details"
HEADS = ("colonist", "dock_master", "engineer", "guard", "mechanic", "medbay_medic", "merchant", "meridian_citizen_a", "officer", "pilot", "senate_aide", "trader")
WORN = {f"MHC_{h}": (f"/Game/MetaHumans/MHC_{h}/Face/Materials/", "MI_Face_Skin_Baked_LOD3_VT") for h in HEADS}
WORN.update({f"High/MHC_{h}": (f"/Game/Portraits/High/MHC_{h}/Face/Materials/", "MI_Face_Skin_Baked_LOD1_VT") for h in ("dock_master", "mechanic", "pilot")})


def prepare():
    files = {}
    for path in sorted(LASHES.glob("T_Lashes_*.png")):
        head = path.read_bytes()[:24]
        if head[1:4] != b"PNG" or int.from_bytes(head[16:20], "big") != 2048 or int.from_bytes(head[20:24], "big") != 2048:
            raise ValueError(f"Not a mask of 2048: {path}")
        files[path.stem] = path
    if set(files) != {"T_Lashes_Full", "T_Lashes_Plain"}:
        raise ValueError(f"The lashes in {LASHES} are not complete: {sorted(files)}")
    return files


def main():
    files = prepare()
    if "--dry-run" in sys.argv:
        for folder, name in WORN.values():
            if not (ROOT/"Content"/f"{folder[6:]}{name}.uasset").exists():
                raise ValueError(f"Missing: {folder}{name}")
        print(f"[close faces] dry run passed: {len(WORN)} skins, {len(files)} masks")
        return
    import unreal
    assets, edit, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
    for head, (folder, name) in WORN.items():
        parent = assets.load_asset(folder+name)
        if not isinstance(parent, unreal.MaterialInstanceConstant):
            raise RuntimeError(f"No skin at {folder}{name}")
        place = f"{SKINS}{head}/Face"
        skin = assets.load_asset(f"{place}/{name}") if assets.does_asset_exist(f"{place}/{name}") else \
            tools.create_asset(name, place, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(skin, parent)
        edit.set_material_instance_static_switch_parameter_value(skin, SWITCH, True)
        edit.update_material_instance(skin)
        if not edit.get_material_instance_static_switch_parameter_value(skin, SWITCH):
            raise RuntimeError(f"{head}: the switch did not stay on")
        if not assets.save_loaded_asset(skin, only_if_is_dirty=False):
            raise RuntimeError(f"Not saved: {skin.get_path_name()}")
        unreal.log(f"[close faces] {head}")
    for name, path in files.items():
        task = unreal.AssetImportTask()
        task.filename, task.destination_path, task.destination_name = str(path), "/Game/MetaHumans/MHC_crown/Lashes", name
        task.automated, task.replace_existing, task.save = True, True, False
        tools.import_asset_tasks([task])
        mask = assets.load_asset(f"/Game/MetaHumans/MHC_crown/Lashes/{name}")
        if not isinstance(mask, unreal.Texture2D):
            raise RuntimeError(f"No texture came of {path}")
        mask.set_editor_property("srgb", False)
        mask.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        mask.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
        if not assets.save_loaded_asset(mask, only_if_is_dirty=False):
            raise RuntimeError(f"Not saved: {name}")
        unreal.log(f"[close faces] {name} {mask.blueprint_get_size_x()}")


if __name__ == "__main__":
    main()
