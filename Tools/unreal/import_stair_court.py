"""Validate or install the two paired Meridian NEXT stair assemblies.

The shared Nanite importer handles material remapping and keeps the
invisible collision partner independent from the visible dressing.
Use --source and --materials for a dry preflight outside the editor.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import import_kit, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import import_kit, validate_kit


KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_stair_court"
FOLDER = "/Game/Art/Modular/StairCourt"
SCHEMA = "meridian_stair_court_v1"
MANIFEST = "stair_court.json"
STAMP = "mn-stair-v1"
NAMES = {"sc42_works", "sc42_bath"}
BAY = "MI_PBR_ArchGlass_CurtainWall"


def fixtures(part):
    roles = {"task": 4, "counter": 4, "bench": 4, "serving": 4, "lintel": 3, "gate": 3, "cross": 3}
    lamps = part["lights"]
    if len(lamps) != len(roles) or {lamp["id"]: lamp["priority"] for lamp in lamps} != roles:
        raise ValueError(f"Invalid fixtures on {part['id']}")
    for lamp in lamps:
        for field in ("axis", "aim", "point", "colour"):
            if len(lamp[field]) != 3 or not all(map(math.isfinite, lamp[field])):
                raise ValueError(f"Invalid light {field} on {part['id']}")
        a, u = lamp["aim"], lamp["axis"]
        if (
            lamp["kind"] != "rect"
            or abs(math.hypot(*a) - 1) > 2e-6
            or abs(math.hypot(*u) - 1) > 2e-6
            or abs(sum(x * y for x, y in zip(a, u))) > 2e-6
            or not 0.0 < lamp["lumens"] <= 6800
            or not 0.0 < lamp["reach_m"] <= 7.0
            or not 0.0 < lamp["width_m"] < 10.0
            or not 0.0 < lamp["height_m"] < 4.0
            or not all(0.0 <= v <= 1.0 for v in lamp["colour"])
            or not all(
                lo <= v <= hi for lo, v, hi in zip(part["bounds_min"], lamp["point"], part["bounds_max"])
            )
        ):
            raise ValueError(f"Invalid light {lamp['id']} on {part['id']}")


def validate(source, inventory=None):
    parts = validate_kit(source, MANIFEST, SCHEMA, FOLDER, r"sc42_(?:works|bath)", NAMES, inventory)
    for p in parts:
        m = "SM_" + p["id"]
        if (
            p["glass"]
            or p["moving"]
            or p["path"] != f"{FOLDER}/{m}.{m}"
            or p["materials"].count(BAY) != 1
            or p["bays"] <= 0
            or p["collision_triangles"] <= 0
            or p["bounds_min"] != [-9.0, -4.6, -0.76]
            or p["bounds_max"] != [9.0, 4.6, p["height_m"]]
            or p["collision_bounds_min"] != p["bounds_min"]
            or p["collision_bounds_max"] != p["bounds_max"]
            or not 3.8 <= p["bridge_z_m"] <= 4.4
            or p["clear_under_bridge_m"] < 3.1
            or len(p["stairs"]) != 2
            or len(p["doors"]) != 4
            or len(p["exits"]) != 2
            or len(p["routes"]) != 6
            or not p["through"]
        ):
            raise ValueError("Invalid stair assembly " + p["id"])
        fixtures(p)
    return parts


def run_editor(ue):
    parts = validate(KIT)
    import_kit(ue, parts, KIT, FOLDER, STAMP, "StairCourt")
    for part in parts:
        for suffix in ("", "_c"):
            name = FOLDER + "/SM_" + part["id"] + suffix
            if not ue.EditorAssetLibrary.does_asset_exist(name):
                raise RuntimeError("Missing stair package " + name)


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=KIT)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        inventory = (
            {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
            if args.materials
            else None
        )
        parts = validate(args.source, inventory)
        print(
            f"StairCourt OK. {len(parts)} pairs, {sum(p['triangles'] for p in parts):,} visual, "
            f"{sum(p['collision_triangles'] for p in parts):,} collision triangles, "
            f"{sum(len(p['doors']) for p in parts)} open rooms, "
            f"{sum(len(p['lights']) for p in parts)} emitters."
        )
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
