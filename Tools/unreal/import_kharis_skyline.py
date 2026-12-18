"""Install the fitted towers and household condensers with their paired solids."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit

SOURCE = HERE.parents[1]/"SourceAssets/generated/loc_kit/kharis_skyline"
FOLDER = "/Game/Art/Modular/KharisSkyline"
DOC = "kharis_skyline_manifest.json"
SCHEMA = "mos_karran_skyline_v1"
REQUIRED = {"ksky_"+name for name in (
    "dockmaster", "cistern", "bazaar", "windmill", "kiln", "dryer",
    "tall_dryer", "still", "gate", "post")}


def validate(directory, inventory=None):
    parts = validate_kit(directory, DOC, SCHEMA, FOLDER, "ksky_[a-z_]+", REQUIRED, inventory)
    for part in parts:
        if part["id"] not in REQUIRED or part["glass"] or part["moving"] or not part.get("collision_triangles"):
            raise ValueError(f"Invalid landmark {part['id']}")
    return parts


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=SOURCE)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        inventory = None if not args.materials else {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
        parts = validate(args.source, inventory)
        print(f"Verified {len(parts)} paired modules, {sum(p['triangles'] for p in parts)} visible triangles, "
              f"{sum(p['collision_triangles'] for p in parts)} collision triangles")
    else:
        import_kit(unreal, validate(SOURCE), SOURCE, FOLDER, "kharis-skyline-v1", "KharisSkyline")


if __name__ == "__main__":
    main()
