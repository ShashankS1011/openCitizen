"""Install the Medina rooms' new solar shutters with their paired solids."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit

SOURCE = HERE.parents[1]/"SourceAssets/generated/loc_kit/kharis_windows"
FOLDER = "/Game/Art/Modular/KharisWindows"
DOC = "kharis_windows_manifest.json"
SCHEMA = "mos_karran_windows_v1"
REQUIRED = {"ksw_"+k+"_window_shutter" for k in (
    "studio", "water", "archive", "inn", "hearth", "reed", "timber", "blue", "canvas")}


def validate(directory, inventory=None):
    parts = validate_kit(directory, DOC, SCHEMA, FOLDER, "ksw_[a-z_]+", REQUIRED, inventory)
    for part in parts:
        if part["id"] not in REQUIRED or part["glass"] or part["moving"] or part.get("collision_triangles") != 12:
            raise ValueError(f"Invalid Medina shutter {part['id']}")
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
        import_kit(unreal, validate(SOURCE), SOURCE, FOLDER, "kharis-windows-v1", "KharisWindows")


if __name__ == "__main__":
    main()
