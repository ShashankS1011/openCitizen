"""Dry-run or install the optional Mos Karris street fittings.

The commandlet reuses existing opaque materials. Like the Medina craft kit,
these are static Nanite visuals with no collision meshes.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit  # noqa: E402 - Unreal executes by filename

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/kharis_street"
FOLDER = "/Game/Art/Modular/KharisStreet"
DOC = "kharis_street_manifest.json"
SCHEMA = "mos_karran_street_v1"
REQUIRED = {
    "kt01_" + key
    for key in (
        "pulley",
        "journal",
        "pin",
        "link",
        "stay",
        "beam",
        "outrigger",
        "yard",
        "harp",
        "span",
        "vane",
        "pocket",
        "lattice",
        "iris",
        "rain",
        "cistern",
        "scuppers",
        "spring",
        "winding",
        "dyer",
        "lapis",
        "madder",
        "spill",
        "basin",
    )
}


def validate(directory, inventory=None):
    records = validate_kit(directory, DOC, SCHEMA, FOLDER, "kt01_[a-z_]+", REQUIRED, inventory)
    for part in records:
        if (
            part["id"] not in REQUIRED
            or part["glass"]
            or part["moving"]
            or part.get("collision_triangles")
            or not 1 <= len(part["materials"]) <= 8
        ):
            raise ValueError(f"Unexpected street fitting {part['id']}")
    return records


def run_editor(unreal):
    import_kit(unreal, validate(SOURCE), SOURCE, FOLDER, "kharis-street-v1", "KharisStreet")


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
        print(
            f"Verified {len(parts)} static meshes, {sum(q['triangles'] for q in parts)} triangles, "
            f"{len({m for q in parts for m in q['materials']})} existing materials"
        )
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
