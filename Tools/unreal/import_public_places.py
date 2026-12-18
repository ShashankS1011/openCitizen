"""Import only the additive public landing and Medina fittings.
Run in Unreal with -ExecutePythonScript or use --source for CPU validation.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import validate_kit, import_kit

KIT = HERE.parents[1]/"SourceAssets/generated/loc_kit/public_places"
FOLDER = "/Game/Art/Modular/PublicPlaces"
SOLID = {"pp01_"+name for name in ("bay_steps","tide_gate","east_market","glasshouse","wellhouse",
                                    "roller","salvage_car")}
REQUIRED = SOLID | {"pp01_"+name for name in (
    "arcade","tide_gate_glass","glasshouse_glass","atlas","cart_0","cart_1","cart_2","clinic","harbour_till",
    "indigo","keys","ochre","spice","tea","till","water")}



def validate(source,inventory=None):
    batch = validate_kit(source,"public_places.json","public_places_v1",FOLDER,
                         "pp01_[a-z0-9_]+",REQUIRED,inventory)
    for p in batch:
        if bool(p.get("collision_triangles"))!=(p["id"] in SOLID):
            raise ValueError(f"Unexpected collision configuration for {p['id']}")
    return batch


def main():
    try:
        import unreal
    except ImportError:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source",type=Path,default=KIT)
        parser.add_argument("--materials",type=Path)
        args = parser.parse_args()
        materials = {Path(v.strip()).stem for v in args.materials.read_text().splitlines()} if args.materials else None
        batch = validate(args.source,materials)
        print(f"OK {len(batch)} visuals, {sum(bool(p.get('collision_triangles')) for p in batch)} "
              f"collision companions, {len({m for p in batch for m in p['materials']})} materials")
    else:
        import_kit(unreal,validate(KIT),KIT,FOLDER,"public-v1","PublicPlaces")


if __name__=="__main__":
    main()
