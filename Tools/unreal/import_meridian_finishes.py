"""Import only the fitted static Meridian architecture, paving and planting.

Outside Unreal this verifies the complete kit against the material list
from the target editor. Every finish is intentionally collision-free.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit,validate_kit

SOURCE=HERE.parents[1]/"SourceAssets/generated/loc_kit/meridian_finishes"
FOLDER="/Game/Art/Modular/MeridianFinishes"
REQUIRED={"mf01_"+suffix for suffix in (
    "canopy","reading","arrival","arrival_glass","deck",
    "archive","courts","civic","market","bay","olive","palm",
    "bell","garden","letter","glassway","portico","walk","walk_glass")}


def validate(directory,inventory=None):
    parts=validate_kit(directory,"meridian_finishes_manifest.json","meridian_finishes_v1",FOLDER,
                       "mf01_[a-z_]+",REQUIRED,inventory)
    for part in parts:
        if (part["id"] not in REQUIRED or part["moving"] or part.get("collision_triangles")
                or bool(part["glass"])!=(part["id"] in ("mf01_arrival_glass","mf01_walk_glass"))):
            raise ValueError(f"Unexpected Meridian finishes module: {part['id']}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(SOURCE),SOURCE,FOLDER,"meridian-finishes-v1","MeridianFinishes")


def main():
    try:
        import unreal
    except ImportError:
        cli=argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source",type=Path,default=SOURCE)
        cli.add_argument("--materials",type=Path)
        args=cli.parse_args()
        materials={Path(v.strip()).stem for v in args.materials.read_text().splitlines()} if args.materials else None
        parts=validate(args.source,materials)
        print(f"OK {len(parts)} static finishes, {sum(p['triangles']for p in parts)} faces, "
              f"{len({slot for p in parts for slot in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()

