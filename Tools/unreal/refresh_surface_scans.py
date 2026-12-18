"""Install the calibrated data maps in the existing surface and fabric materials.

Run prepare_surface_scans.py before this script. Each existing texture is backed
up before its first change. Material instances and geometry are left intact.
"""
import json
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_downloaded_megascans as library
from repair_shared_materials import backup


def main():
    assets = unreal.EditorAssetLibrary
    staged = [a for a in library.load_staged_inventory()["assets"] if a["category"] in ("surfaces", "cloth")]
    jobs = []
    for asset in staged:
        info, image = library.scan_pack(asset["asset_id"])
        if not image:
            raise RuntimeError("Run Tools/assets/prepare_surface_scans.py first")
        folder, name = info["folder"], info["texture"]
        prefix = folder + "/" + name
        for suffix in ("_N", "_ORM", "_BC"):
            if not assets.does_asset_exist(prefix + suffix):
                raise RuntimeError("Missing base scan " + prefix + suffix)
        jobs.append((info, image, folder, name, prefix))
    results = []
    for info, image, folder, name, prefix in jobs:
        size = tuple(info["size_px"])
        for suffix in ("_BC", "_N"):
            package = prefix + suffix
            texture = assets.load_asset(package)
            backup(package)
            texture.set_editor_property("max_texture_size", 0)
            texture.set_editor_property("lod_bias", 0)
            if suffix == "_N":
                normal = texture
                normal.set_editor_property("flip_green_channel", bool(info["flip_green"]))
            if not assets.save_asset(package, only_if_is_dirty=False):
                raise RuntimeError("Cannot store " + package)
            measured = (texture.blueprint_get_size_x(), texture.blueprint_get_size_y())
            if measured != size:
                raise RuntimeError(f"Source dimensions {measured} != {size} for {package}")
        backup(prefix + "_ORM")
        data = library.import_scan_texture(image, folder, name+"_ORM", "ormh", 0)
        if (data.blueprint_get_size_x(), data.blueprint_get_size_y()) != size:
            raise RuntimeError("Packed scan dimensions differ from source " + prefix)
        if data.get_path_name().split(".", 1)[0] != prefix + "_ORM":
            raise RuntimeError("Unexpected texture destination " + data.get_path_name())
        source = data.get_editor_property("asset_import_data").get_first_filename()
        if "surface_scans" not in source or data.get_editor_property("srgb") or data.get_editor_property("compression_no_alpha"):
            raise RuntimeError("Wrong mask source or alpha settings: " + source)
        results.append({"asset": prefix, "file": source,
                        "flip": normal.get_editor_property("flip_green_channel"),
                        "size": [data.blueprint_get_size_x(), data.blueprint_get_size_y()]})
        unreal.log("[scans] {} height={} flip={}".format(
            name, info.get("source", "fabric"), results[-1]["flip"]))
        if len(results) % 4 == 0:
            unreal.SystemLibrary.collect_garbage()
    target = Path(unreal.Paths.project_saved_dir()) / "Review" / "calibrated_scans.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(results, indent=2))
    unreal.log(f"[scans] Verified {len(results)} installed maps")


if __name__ == "__main__":
    main()
