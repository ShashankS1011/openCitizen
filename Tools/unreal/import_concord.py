"""Import the five additive Atlas Walk modules and three collision partners."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/concord"
FOLDER="/Game/Art/Modular/Concord"
PAIRED={"cc01_span","cc01_atlas","cc01_forum"}
REQUIRED=PAIRED|{"cc01_span_glass","cc01_suites"}


def validate(source,inventory=None):
    parts=validate_kit(source,"concord.json","concord_v1",FOLDER,"cc01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        if p["id"] not in REQUIRED or bool(p.get("collision_triangles"))!=(p["id"] in PAIRED):
            raise ValueError(f"Unexpected module or collision in Concord kit: {p['id']}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"concord-v1","Concord")


def main():
    try:
        import unreal
    except ImportError:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source",type=Path,default=KIT)
        parser.add_argument("--materials",type=Path)
        args=parser.parse_args()
        materials={Path(v.strip()).stem for v in args.materials.read_text().splitlines()} if args.materials else None
        parts=validate(args.source,materials)
        print(f"OK {len(parts)} Atlas Walk modules, {len(PAIRED)} collision, {len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()

