"""Import the six Wall Walk houses, including their paired open collision meshes."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/wall_walk"
FOLDER="/Game/Art/Modular/WallWalk"
REQUIRED={"ww01_"+k for k in ("spice","lodge","coppers","survey","weavers","dining")}


def validate(source,inventory=None):
    parts=validate_kit(source,"wall_walk.json","wall_walk_v1",FOLDER,"ww01_[a-z]+",REQUIRED,inventory)
    for p in parts:
        if not p.get("collision_triangles") or p["id"] not in REQUIRED:
            raise ValueError(f"Unexpected Wall Walk module {p['id']}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"wall-walk-v1","WallWalk")


def main():
    try:
        import unreal
    except ImportError:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source",type=Path,default=KIT)
        parser.add_argument("--materials",type=Path)
        opt=parser.parse_args()
        materials={Path(v.strip()).stem for v in opt.materials.read_text().splitlines()} if opt.materials else None
        batch=validate(opt.source,materials)
        print(f"OK {len(batch)} paired modules, {len({m for p in batch for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()
