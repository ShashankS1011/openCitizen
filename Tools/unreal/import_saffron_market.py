"""Install the Saffron Steps, berths, service counters and shopfronts."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/saffron_market"
FOLDER="/Game/Art/Modular/SaffronMarket"
PAIRED={"sm01_"+s for s in (
    "rise","gantry","galleries","corner","floor","loft","cooling","tank","lantern","repair","pavilion","lookout",
    "clock","stamp","handoff","baker","desk","lights","sill","street","terrace","counter","marketbar",
    "shopfront","parcels","porter","apron","mast","luggage")}
REQUIRED=PAIRED|{"sm01_triage","sm01_fronds"}


def validate(source,inventory=None):
    parts=validate_kit(source,"saffron_market.json","saffron_market_v1",FOLDER,"sm01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        pid=p["id"]
        if (pid not in REQUIRED or bool(p.get("collision_triangles"))!=(pid in PAIRED)
                or p["moving"] or p["glass"]):
            raise ValueError(f"Unexpected module or collision in Saffron Market: {pid}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"saffron-market-v1","SaffronMarket")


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
        print(f"OK {len(parts)} Saffron Market modules, {len(PAIRED)} collision, "
              f"{len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()
