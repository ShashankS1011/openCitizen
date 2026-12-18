"""Install the Meridian NEXT arcade kit and check its material and collision contracts."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/meridian_arcades"
FOLDER="/Game/Art/Modular/MeridianArcades"
ARCHES={"ap01_"+s for s in ("stairs","markethall","meridian","dusk","civic","midtown","hills")}
STORES={"ap01_"+s for s in ("tempo","selvedge","clement","orchid","lucent","trundle")}
ROUTES={"ap01_route_"+s for s in ("lantern","spice","ferry","crown","metro","tern")}
SIGNS={"ap01_name_"+s for s in ("delta","ridge","flight","cedar","uptown","central","neon",
                                      "victoria","atlas","civic","astra","summit")}
PAIRED=ARCHES|STORES|ROUTES|{"ap01_sorting"}
MOVING={"ap01_parcel","ap01_hand","ap01_car"}
GLASS={s+"_glass" for s in ARCHES|{"ap01_tempo"}}
REQUIRED=PAIRED|SIGNS|GLASS|MOVING|{"ap01_crest"}


def validate(source,inventory=None):
    parts=validate_kit(source,"meridian_arcades_manifest.json","meridian_arcades_v1",FOLDER,"ap01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        pid=p["id"]
        if (pid not in REQUIRED or bool(p.get("collision_triangles"))!=(pid in PAIRED)
                or p["moving"]!=(pid.removesuffix("_glass") in MOVING) or p["glass"]!=(pid in GLASS)):
            raise ValueError(f"Unexpected module or collision in Meridian arcade: {pid}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"meridian-arcades-v1","MeridianArcades")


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
        print(f"OK {len(parts)} Meridian arcade modules, {len(PAIRED)} collision, {len(GLASS)} overlays, "
              f"{len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()

