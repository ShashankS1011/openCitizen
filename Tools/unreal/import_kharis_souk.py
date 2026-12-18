"""Verify the optional Mos Karris trading house and install its paired meshes."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_orbital_decks import import_kit, validate_kit

SOURCE = HERE.parents[1]/"SourceAssets/generated/loc_kit/kharis_souk"
FOLDER = "/Game/Art/Modular/KharisSouk"
DOC = "kharis_souk_manifest.json"
SCHEMA = "mos_karran_souk_v1"
REQUIRED = {"ks01_"+key for key in (
    "exchange","ice","link","return","sky","floors","throat","stair","lookout",
    "count","wake","dais","lantern","radiator","beam","separator","bins",
    "bellows","vault","linen")}


def validate(directory, inventory=None):
    records = validate_kit(directory,DOC,SCHEMA,FOLDER,"ks01_[a-z_]+",REQUIRED,inventory)
    for p in records:
        if p["id"] not in REQUIRED or p["glass"] or p["moving"] or not p.get("collision_triangles"):
            raise ValueError(f"Unexpected souk mesh {p['id']}")
    return records


def run_editor(unreal):
    import_kit(unreal,validate(SOURCE),SOURCE,FOLDER,"kharis-souk-v1","KharisSouk")


def main():
    try:
        import unreal
    except ImportError:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source",type=Path,default=SOURCE)
        parser.add_argument("--materials",type=Path)
        a=parser.parse_args()
        inventory=None if not a.materials else {Path(q.strip()).stem for q in a.materials.read_text().splitlines()}
        records=validate(a.source,inventory)
        print(f"Verified {len(records)} paired meshes, {sum(q['triangles'] for q in records)} visible triangles, "
              f"{sum(q['collision_triangles'] for q in records)} collision triangles")
    else:
        run_editor(unreal)


if __name__=="__main__":
    main()
