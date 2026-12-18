"""Install Tern House, the W06 street tile and all paired guest suites."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/tern_house"
FOLDER="/Game/Art/Modular/TernHouse"
PAIRED={"th01_"+s for s in (
    "house","door","pier","library","lab","belvedere","tent","vault","pagoda","stair",
    "landings","salons","desk","breakfast","club","service","suite_walls","west","east",
    "reader","surveyor","painter","cartographer","fern","sound","claret")}
MOVING={"th01_door","th01_plate","th01_photo","th01_clock","th01_water"}
GLASS={"th01_"+s+"_glass" for s in ("house","belvedere","salons","suite_walls","west","east")}
REQUIRED=PAIRED|GLASS|MOVING


def validate(source,inventory=None):
    parts=validate_kit(source,"tern_house.json","tern_house_v1",FOLDER,"th01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        pid=p["id"]
        if (pid not in REQUIRED or bool(p.get("collision_triangles"))!=(pid in PAIRED)
                or p["moving"]!=(pid.removesuffix("_glass") in MOVING) or p["glass"]!=(pid in GLASS)):
            raise ValueError(f"Unexpected module or collision in Tern House: {pid}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"tern-house-v1","TernHouse")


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
        print(f"OK {len(parts)} Tern House modules, {len(PAIRED)} collision, {len(GLASS)} overlays, "
              f"{len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()

