"""Verify or import static ceramic, metal and textile fittings for Mos Karris.

Requires the common orbital deck importer, existing material instances and
complete source kit. No collision, gameplay actors or procedural blueprints.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit,validate_kit

SOURCE=HERE.parents[1]/"SourceAssets/generated/loc_kit/kharis_craft"
FOLDER="/Game/Art/Modular/KharisCraft"
REQUIRED={"kh01_"+suffix for suffix in (
    "hearth","foundry","saffron","claret","cistern","spice",
    "bond","sill","sands","cedars","chase",
    "gorge","night","indigo","notes","shifts","receiver","survey","loom","pans",
    "carafe","fruit","souvenirs","linens","radio","library","larder",
    "alloy","sail","reeds","cloth",
    "bastion","brass","oasis","refuge","scales","valance","vault")}
REQUIRED.update("kh01_plate_"+q for q in
                ("tea","spice","water","books","clinic","diner","noodles","post","signal","goods","rooms","parts"))
REQUIRED.update("kh01_"+k+"_"+q for k in ("cedar","rail") for q in
                ("alcove","booth","courtyard","hall","lobby","nave","parlor"))


def validate(directory,inventory=None):
    parts=validate_kit(directory,"kharis_craft_manifest.json","mos_karran_craft_v1",FOLDER,
                       "kh01_[a-z_]+",REQUIRED,inventory)
    for part in parts:
        if (part["id"] not in REQUIRED or part["moving"] or part.get("collision_triangles")
                or part["glass"] or len(part["materials"])!=len(set(part["materials"]))):
            raise ValueError(f"Unexpected Medina fitting: {part['id']}")
    return parts


def run_editor(unreal):
    import_kit(unreal,validate(SOURCE),SOURCE,FOLDER,"kharis-craft-v1","KharisCraft")


def main():
    try:
        import unreal
    except ImportError:
        cli=argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source",type=Path,default=SOURCE)
        cli.add_argument("--materials",type=Path)
        args=cli.parse_args()
        materials={Path(v.strip()).stem for v in args.materials.read_text().splitlines()} if args.materials else None
        parts=validate(args.source,materials)
        print(f"OK {len(parts)} static pieces, {sum(p['triangles']for p in parts)} faces, "
              f"{len({slot for p in parts for slot in p['materials']})} materials")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()
