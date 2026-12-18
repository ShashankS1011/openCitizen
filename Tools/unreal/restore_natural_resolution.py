"""Remove the retired 2K import cap on previously imported 4K nature scans.

For Unreal Editor. Material graphs, streaming policy, platform groups and
source pixels stay unchanged. Re-running after a partial import is safe.
"""
import json
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from repair_shared_materials import backup


ROOTS = ("/Game/Art/Megascans/3DAssets", "/Game/Art/Megascans/Plants")


def main():
    assets = unreal.EditorAssetLibrary
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    packages = sorted(str(row.package_name)
                      for root in ROOTS
                      for row in registry.get_assets_by_path(root, recursive=True)
                      if str(row.asset_class_path.asset_name) == "Texture2D")
    if not packages:
        raise RuntimeError("No natural textures registered")
    report = []
    for index, package in enumerate(packages):
        tex = assets.load_asset(package)
        if not isinstance(tex, unreal.Texture2D):
            raise RuntimeError("Invalid scan " + package)
        size = (tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
        before = tex.get_editor_property("max_texture_size")
        if before == 2048 and max(size) > before:
            backup(package)
            tex.set_editor_property("max_texture_size", 0)
            if not assets.save_asset(package, only_if_is_dirty=False):
                raise RuntimeError("Failed to save " + package)
            if tex.get_editor_property("max_texture_size") != 0:
                raise RuntimeError("Could not clear old resolution cap for " + package)
            unreal.log(f"[Resolution] {index + 1}/{len(packages)} {package} {size}")
        report.append(dict(package=package, size=size, initial=before,
                           limit=tex.get_editor_property("max_texture_size")))
        if index % 12 == 11:
            unreal.SystemLibrary.collect_garbage()
    path = Path(unreal.Paths.project_saved_dir()) / "Review/native_nature.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n")
    count = sum(row["limit"] != row["initial"] for row in report)
    unreal.log(f"[Resolution] Restored {count} of {len(report)} scanned textures")


if __name__ == "__main__":
    main()
