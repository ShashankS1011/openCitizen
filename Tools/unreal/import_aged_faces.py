"""Head maps of people who looked too young, ten years older (made by age_faces.py), into /Game/Characters/People/AgedFaces/<head>.

Five heads of the crowd get only a finer colour map with it: the pores and freckles theirs was too small for (-PriorSkinGrain: not).
The heads and their materials stay as they are: SpaceMetaHuman.cpp hangs these maps into them (-PriorYoungFaces: not).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "SourceAssets/generated/aged_faces"
MOUNT = "/Game/Characters/People/AgedFaces/"
HEADS = ("MHC_pilot", "MHC_mechanic", "ShortFemale_Head01", "AverageFemale_Head01", "AverageFemale_Head02", "ShortMale_Head01")
FINER = ("AverageMale_Head02", "ShortMale_Head02", "TallMale_Head01", "TallMale_Head02", "ShortFemale_Head02")      # (GRAIN in age_faces.py)
KINDS = {"BC": (True, "TC_DEFAULT"), "N": (False, "TC_NORMALMAP")}


def prepare():
    files = {(h, k): SOURCE / f"{h}_{k}.png" for h in HEADS for k in KINDS}
    files.update({(h, "BC"): SOURCE / f"{h}_BC.png" for h in FINER})
    for path in files.values():
        head = path.read_bytes()[:24]
        wide = int.from_bytes(head[16:20], "big")
        if head[1:4] != b"PNG" or wide not in (2048, 4096) or wide != int.from_bytes(head[20:24], "big"):
            raise ValueError(f"Not a square map of 2048 or 4096: {path}")
    print(f"[Aged faces] {len(files)} maps for {len(HEADS)+len(FINER)} heads")
    return files


def main():
    files = prepare()
    if "--dry-run" in sys.argv:
        print("[Aged faces] Dry run passed")
        return
    import unreal
    assets, tools = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()
    for (head, kind), path in files.items():
        gamma, packed = KINDS[kind]
        task = unreal.AssetImportTask()
        task.filename, task.destination_path, task.destination_name = str(path), MOUNT + head, f"T_Head_{kind}_VT"
        task.automated, task.replace_existing, task.save = True, True, False
        tools.import_asset_tasks([task])
        product = assets.load_asset(f"{MOUNT}{head}/T_Head_{kind}_VT")
        if not isinstance(product, unreal.Texture2D):
            raise RuntimeError(f"No texture came of {path}")
        product.set_editor_property("srgb", gamma)
        product.set_editor_property("compression_settings", getattr(unreal.TextureCompressionSettings, packed))
        product.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER if gamma else unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP)
        product.set_editor_property("flip_green_channel", False)
        product.set_editor_property("virtual_texture_streaming", True)      # (the head materials sample virtual textures)
        if not assets.save_loaded_asset(product, only_if_is_dirty=False):
            raise RuntimeError(f"Not saved: {product.get_path_name()}")
        unreal.log(f"[Aged faces] {head} {kind} {product.blueprint_get_size_x()}")


if __name__ == "__main__":
    main()
