"""Install the Meridian NEXT street kit and check its material and collision contracts."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/meridian_streets"
FOLDER="/Game/Art/Modular/MeridianStreets"
PAIRED={"sl01_"+s for s in ("press","civic","freight","fresh","car","pavilion","library","exchange","letter",
                               "signal","lamp","kiosk","depot","box","barrow","parasol","baggage")}
GLASS={"sl01_"+s+"_glass" for s in ("pavilion","exchange","letter")}
MOVING={"sl01_"+s for s in ("press","civic","postdoor","envelope","freight","fresh","car","brake","shutter","issue","platen",
                             "tea_lid","lever","selector","carrier","walk","pause","red","amber","go")}
REQUIRED=PAIRED|GLASS|MOVING


def validate(source,inventory=None):
    parts=validate_kit(source,"meridian_streets_manifest.json","meridian_streets_v1",FOLDER,"sl01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        pid=p["id"]
        if (pid not in REQUIRED or bool(p.get("collision_triangles"))!=(pid in PAIRED)
                or p["moving"]!=(pid.removesuffix("_glass") in MOVING) or p["glass"]!=(pid in GLASS)):
            raise ValueError(f"Unexpected module or collision in Meridian street: {pid}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"meridian-streets-v1","MeridianStreets")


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
        print(f"OK {len(parts)} Meridian street modules, {len(PAIRED)} collision, {len(GLASS)} overlays, "
              f"{len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()

