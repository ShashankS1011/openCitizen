"""Import Capital Quay's civilian terminal, capital piers and panoramic lift."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit, validate_kit

KIT=HERE.parents[1]/"SourceAssets/generated/loc_kit/capital_quay"
FOLDER="/Game/Art/Modular/CapitalQuay"
PAIRED={"cq01_"+s for s in ("span","pavilion","cupola","desks","cab","promenade",
                            "window","end","exit","board","crossing","berth","crane")}
GLASS={"cq01_"+s+"_glass" for s in ("pavilion","window","end")}
LETTERS={"cq01_"+s for s in ("aster","beacon","coral","dawn","ember")}
REQUIRED=PAIRED|GLASS|LETTERS


def validate(source,inventory=None):
    parts=validate_kit(source,"capital_quay.json","capital_quay_v1",FOLDER,"cq01_[a-z_]+",REQUIRED,inventory)
    for p in parts:
        pid=p["id"]
        if (pid not in REQUIRED or bool(p.get("collision_triangles"))!=(pid in PAIRED)
                or p["moving"]!=(pid=="cq01_cab")):
            raise ValueError(f"Unexpected module or collision in Capital Quay: {pid}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(KIT),KIT,FOLDER,"capital-quay-v1","CapitalQuay")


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
        print(f"OK {len(parts)} Capital Quay modules, {len(PAIRED)} collision, {len(GLASS)} glass, "
              f"{len({m for p in parts for m in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()
