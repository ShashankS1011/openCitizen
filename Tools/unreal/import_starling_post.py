"""Install the reversible Starling Post halls and Skylark passenger shuttle."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/starling_post"
FOLDER="/Game/Art/Modular/StarlingPost"
PAIRED={"sp01_"+key for key in ("transfer","lantern","orbit","quay","skylark","gate",
                                "office","deck","press","loft","planet","mural")}
GLASS={"sp01_"+key+"_glass" for key in ("transfer","lantern","orbit","quay",
                                         "skylark","gate","press","loft")}
MOVING={"sp01_"+key for key in ("blue","red","shade","gear","clock","hour","skylark","gate")}
REQUIRED=PAIRED|GLASS|MOVING


def validate(source,inventory=None):
    parts=validate_kit(source,"starling_post.json","starling_post_v1",FOLDER,"sp01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        pid=p["id"]
        if (pid not in REQUIRED or bool(p.get("collision_triangles"))!=(pid in PAIRED)
                or p["moving"]!=(pid.removesuffix("_glass") in MOVING) or p["glass"]!=(pid in GLASS)):
            raise ValueError(f"Unexpected Starling Post part or collision: {pid}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"starling-post-v1","StarlingPost")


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
        print(f"OK {len(parts)} Starling Post modules, {len(PAIRED)} collision, {len(GLASS)} overlays, "
              f"{len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()

