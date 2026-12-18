"""Dry-run or install the optional Mos Karris Windworks fittings.

The commandlet reuses existing opaque materials. Like the Medina craft kit,
these are static Nanite visuals with no collision meshes.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit

SOURCE = HERE.parents[1]/"SourceAssets/generated/loc_kit/kharis_windworks"
FOLDER = "/Game/Art/Modular/KharisWindworks"
DOC = "kharis_windworks_manifest.json"
SCHEMA = "mos_karran_windworks_v1"
REQUIRED = {"kw01_"+key for key in (
    "tidal", "sand", "vent", "fired", "dawn", "loop", "lath", "sail", "blue_sail",
    "impeller", "cooler", "reeds", "gale", "coil", "veil", "turn", "cord", "synth")}


def validate(directory, inventory=None):
    records = validate_kit(directory, DOC, SCHEMA, FOLDER, "kw01_[a-z_]+", REQUIRED, inventory)
    for part in records:
        if (part["id"] not in REQUIRED or part["glass"] or part["moving"]
                or part.get("collision_triangles") or not 1 <= len(part["materials"]) <= 8):
            raise ValueError(f"Unexpected Windworks fitting {part['id']}")
    return records


def run_editor(unreal):
    import_kit(unreal, validate(SOURCE), SOURCE, FOLDER, "kharis-windworks-v1", "KharisWindworks")


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=SOURCE)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(q.strip()).stem for q in args.materials.read_text().splitlines()}
        parts = validate(args.source, inventory)
        print(f"Verified {len(parts)} static meshes, {sum(q['triangles'] for q in parts)} triangles, "
              f"{len({m for q in parts for m in q['materials']})} existing materials")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
