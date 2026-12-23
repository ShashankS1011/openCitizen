"""Imports the capital ships and the fighter and the bike again whose models changed: meshes only, their materials stay.

  import_fleet_only.py [Citadel Bastion Halcyon Shrike bike tycho]
"""
from __future__ import annotations

from pathlib import Path
import sys

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_content


def main():
    known = {title: folder for folder, title in build_content.MORE_SHIPS.items()}
    fresh = build_content.up_to_date
    build_content.up_to_date = lambda paths, stamp: all(p.rsplit("/", 1)[1].startswith("M_") for p in paths) or fresh(paths, stamp)
    make = build_content.surface_material

    def keep(folder, name, *rest, **more):
        path = f"{folder}/{name}"
        return unreal.EditorAssetLibrary.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else make(folder, name, *rest, **more)
    build_content.surface_material = keep
    for title in sys.argv[1:] or [*known, "bike", "tycho"]:
        if title == "bike":
            build_content.build_bike()
            continue
        if title == "tycho":
            build_content.build_place(title)
            continue
        build_content.build_more_ship(known[title], title)
        if not unreal.EditorAssetLibrary.does_asset_exist(f"/Game/Ships/{title}/SM_ship_{title.lower()}"):
            raise RuntimeError(f"{title} was lost on the way")
        unreal.log(f"[fleet] {title}")


if __name__ == "__main__":
    main()
