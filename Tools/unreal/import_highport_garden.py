"""Install the Highport glasshouse kit and check its material and collision contracts."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/highport_garden"
FOLDER="/Game/Art/Modular/HighportGarden"
PAIRED={"hg01_"+s for s in ("vestibule","drum","shell","stair","balcony","counter","daylight","herbs",
                               "dawn","night","root","fern","orchid","dial","baffle","selector")}
GLASS={"hg01_"+s+"_glass" for s in ("vestibule","drum","shell","balcony")}
MOVING={"hg01_"+s for s in ("selector","sun","carousel","postmark","bud","note","needle")}
DECOR={"hg01_"+s for s in ("tree","palm","vine","platform","lamps")}
REQUIRED=PAIRED|GLASS|MOVING|DECOR


def validate(source,inventory=None):
    parts=validate_kit(source,"highport_garden_manifest.json","highport_garden_v1",FOLDER,"hg01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        pid=p["id"]
        if (pid not in REQUIRED or bool(p.get("collision_triangles"))!=(pid in PAIRED)
                or p["moving"]!=(pid.removesuffix("_glass") in MOVING) or p["glass"]!=(pid in GLASS)):
            raise ValueError(f"Unexpected module or collision in Highport glasshouse: {pid}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"highport-garden-v1","HighportGarden")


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
        print(f"OK {len(parts)} Highport glasshouse modules, {len(PAIRED)} collision, {len(GLASS)} overlays, "
              f"{len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()

