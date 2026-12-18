"""Install Mos Karran's Rain House and potter's bench without replacing any stock kit."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/rain_house"
FOLDER="/Game/Art/Modular/RainHouse"
PAIRED={"rh01_"+p for p in ("register","clock","span","ink","stair","wash","shop","crown",
                            "sherbet","clay","desk","press","loom","diverter","taps")}
GLASS={"rh01_"+p+"_glass" for p in ("span","shop","taps")}
MOVING={"rh01_"+p for p in ("urn","mark","job","wax","boat","valve","level","jet","selector","time")}
REQUIRED=PAIRED|GLASS|MOVING


def validate(source,inventory=None):
    parts=validate_kit(source,"rain_house.json","mos_karran_medina_rain_v1",FOLDER,
                       "rh01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        pid=p["id"]
        if (pid not in REQUIRED or bool(p.get("collision_triangles"))!=(pid in PAIRED)
                or p["moving"]!=(pid in MOVING) or p["glass"]!=(pid in GLASS)):
            raise ValueError(f"Unexpected Rain House part or collision: {pid}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"rain-v1","RainHouse")


def main():
    try:
        import unreal
    except ImportError:
        cli=argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source",type=Path,default=KIT)
        cli.add_argument("--materials",type=Path)
        args=cli.parse_args()
        inventory={Path(v.strip()).stem for v in args.materials.read_text().splitlines()} if args.materials else None
        parts=validate(args.source,inventory)
        print(f"OK {len(parts)} Rain House modules, {len(PAIRED)} collision, {len(GLASS)} glass, "
              f"{len(MOVING)} dynamic, {len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()
