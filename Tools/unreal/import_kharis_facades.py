"""Import only the optional Mos Karris shop elevations. Outside Unreal, validate the source GLBs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit  # noqa: E402

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/kharis_facades"
FOLDER = "/Game/Art/Modular/KharisFacades"
DOC = "kharis_facades_manifest.json"
SCHEMA = "mos_karran_facades_v1"

# Match SpaceFacadeKit.h. Only features with substantial projections
# onto the pedestrian plane get paired low-complexity collision.
SOLIDS = (
    "wine",
    "bread",
    "resin",
    "cloth",
    "track",
    "reed",
    "salt",
    "pier",
    "channel",
    "foot",
    "sill",
    "hydria",
    "tea",
    "cups",
    "distiller",
    "spools",
    "arcade",
    "samovar",
    "cooler",
    "still",
    "looms",
    "bolts",
    "turn",
    "elbow",
    "corner",
)
NAMES = SOLIDS + (
    "grate",
    "comb",
    "ochre",
    "fan",
    "pantry",
    "throat",
    "oriel",
    "lapis",
    "madder",
    "indigo",
    "flaps",
    "sailing",
    "filterbank",
    "lattice",
    "splint",
    "windpots",
    "stave",
    "shroud",
    "coping",
    "drain",
    "fin_left",
    "fin_right",
    "crest",
    "long_crest",
    "bypass",
    "shoe",
)
PARTS = tuple("kc01_" + key for key in NAMES)


def validate(directory, inventory=None):
    parts = validate_kit(directory, DOC, SCHEMA, FOLDER, "kc01_[a-z_]+", set(PARTS), inventory)
    if tuple(item["id"] for item in parts) != PARTS:
        raise ValueError("Stale facade catalogue")
    for key, entry in zip(NAMES, parts):
        paired = bool(entry.get("collision_triangles"))
        if (
            entry["glass"]
            or entry["moving"]
            or len(entry["materials"]) > 8
            or paired != (key in SOLIDS)
            or paired != (directory / (entry["id"] + "_c.glb")).exists()
        ):
            raise ValueError("Invalid facade or collision assignment for " + key)
    return parts


def main():
    try:
        import unreal
    except ImportError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--materials", type=Path)
        args = cli.parse_args()
        inventory = (
            None
            if not args.materials
            else {Path(t.strip()).stem for t in args.materials.read_text().splitlines()}
        )
        parts = validate(args.source, inventory)
        print(
            f"Verified {len(parts)} elevations, {sum(p['triangles'] for p in parts)} visible triangles, "
            f"{sum(p.get('collision_triangles', 0) for p in parts)} collision triangles"
        )
    else:
        import_kit(unreal, validate(SOURCE), SOURCE, FOLDER, "kharis-facades-v1", "KharisFacades")


if __name__ == "__main__":
    main()
