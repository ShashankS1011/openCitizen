"""Import the two opaque Nanite pavilion reliefs. The original Capitol stays intact.

Without Unreal, check the pair with --source <kit> --materials <inventory>.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_reliefs"
FOLDER = "/Game/Art/Modular/MeridianReliefs"
REQUIRED = {"rv01_tide", "rv01_sky"}


def validate(directory, inventory=None):
    parts = validate_kit(directory, "meridian_reliefs_manifest.json", "meridian_reliefs_v1",
                         FOLDER, "rv01_[a-z]+", REQUIRED, inventory)
    for part in parts:
        if (part["id"] not in REQUIRED or part["glass"] or part["moving"]
                or part.get("collision_triangles") or len(part["materials"]) != 9):
            raise ValueError(f"Unexpected Capitol fitting {part['id']}")
        # The elevation and its short return are one mesh with a single datum.
        x, y, z = part["bounds_min"]
        u, v, w = part["bounds_max"]
        if part["id"] == "rv01_sky":
            x, u = -u, -x
        if not (-8.60 < x < -8.42 and 9.24 < u < 9.34 and -.76 < y < -.70
                and 6.93 < v < 7.06 and -12.15 < z < -11.95 and 11.78 < w < 12.15):
            raise ValueError(f"Relief outside its surveyed footprint {part['id']}")
    return parts


def main():
    try:
        import unreal
    except ImportError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--materials", type=Path)
        args = cli.parse_args()
        inventory = None
        if args.materials:
            inventory = {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
        parts = validate(args.source, inventory)
        print(f"OK {len(parts)} Capitol reliefs, {sum(p['triangles'] for p in parts)} faces")
    else:
        import_kit(unreal, validate(SOURCE), SOURCE, FOLDER, "meridian-reliefs-v1", "MeridianReliefs")


if __name__ == "__main__":
    main()
