"""Validate and import only the paired Meridian infill houses.

Use --materials with a newline-separated list of deployed material asset
names on the command line. In the editor, run with -ExecutePythonScript.
"""

from __future__ import annotations
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import validate_kit, import_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import validate_kit, import_kit

FOLDER = "/Game/Art/Modular/CourtCity"
SCHEMA = "meridian_court_city_v1"
MANIFEST = "court_city.json"
KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_courtcity"
STAMP = "mn-court-v1"
BAY = "MI_PBR_ArchGlass_CurtainWall"
NAMES = {
    f"cc41_{family}_{width:02d}"
    for families, widths in (
        (("cove", "forge", "crest"), (8, 10, 14, 16, 20, 22, 28, 32)),
        (("keel", "loom", "delta"), (8, 10, 14)),
        (("hall", "works", "yard"), (8, 14)),
    )
    for family in families
    for width in widths
}


def validate(source, inventory=None):
    parts = validate_kit(source, MANIFEST, SCHEMA, FOLDER, r"cc41_[a-z]+_[0-9]{2}", NAMES, inventory)
    for p in parts:
        name = p["id"]
        mesh = "SM_" + name
        if (
            name not in NAMES
            or p["glass"]
            or p["moving"]
            or p["collision_triangles"] <= 0
            or p["materials"].count(BAY) != 1
            or p["bays"] < 1
            or not p["doors"]
            or p["path"] != f"{FOLDER}/{mesh}.{mesh}"
            or p["collision_bounds_min"] != p["bounds_min"]
            or p["collision_bounds_max"] != p["bounds_max"]
        ):
            raise ValueError(f"Invalid court building {name}")
    return parts


def run_editor(ue):
    parts = validate(KIT)
    import_kit(ue, parts, KIT, FOLDER, STAMP, "CourtCity")
    for item in parts:
        for suffix in ("", "_c"):
            path = FOLDER + "/SM_" + item["id"] + suffix
            if not ue.EditorAssetLibrary.does_asset_exist(path):
                raise RuntimeError("Missing court package " + path)


def main():
    try:
        import unreal
    except ImportError:
        ap = argparse.ArgumentParser(description=__doc__)
        ap.add_argument("--source", type=Path, default=KIT)
        ap.add_argument("--materials", type=Path)
        args = ap.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
        parts = validate(args.source, inventory)
        print(
            f"CourtCity OK. {len(parts)} paired meshes, "
            f"{sum(p['triangles'] for p in parts):,} visual triangles, "
            f"{sum(p['collision_triangles'] for p in parts):,} collision triangles, "
            f"{sum(len(p['doors']) for p in parts)} open studios, "
            f"{sum(p['through'] for p in parts)} through passages."
        )
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
