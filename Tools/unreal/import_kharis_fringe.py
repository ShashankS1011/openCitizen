"""Validate and install the optional outer Mos Karris yard meshes and solids."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit  # noqa: E402

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/kharis_fringe"
FOLDER = "/Game/Art/Modular/KharisFringe"
DOC = "kharis_fringe_manifest.json"
SCHEMA = "mos_karran_fringe_v1"
NAMES = (
    "dewcomb",
    "gallery",
    "exchange",
    "keel",
    "derrick",
    "cowl",
    "hall",
    "kiln",
    "pan",
    "still",
    "header",
    "rampart",
    "bank",
    "shale",
    "shipment",
    "reel",
    "casks",
    "screen",
)
REQUIRED = {"kf01_" + key for key in NAMES}


def validate(directory, inventory=None):
    parts = validate_kit(directory, DOC, SCHEMA, FOLDER, "kf01_[a-z_]+", REQUIRED, inventory)
    for p in parts:
        if (
            p["id"] not in REQUIRED
            or p["glass"]
            or p["moving"]
            or not p.get("collision_triangles")
            or len(p["materials"]) > 8
        ):
            raise ValueError(f"Invalid yard mesh {p['id']}")
    return parts


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source", type=Path, default=SOURCE)
        parser.add_argument("--materials", type=Path)
        args = parser.parse_args()
        inventory = (
            None
            if not args.materials
            else {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
        )
        parts = validate(args.source, inventory)
        print(
            f"Verified {len(parts)} yard modules, {sum(p['triangles'] for p in parts)} visible triangles, "
            f"{sum(p['collision_triangles'] for p in parts)} collision triangles"
        )
    else:
        import_kit(unreal, validate(SOURCE), SOURCE, FOLDER, "kharis-fringe-v1", "KharisFringe")


if __name__ == "__main__":
    main()
