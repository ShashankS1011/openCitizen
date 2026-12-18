"""Verify, then install the fitted adobe headers with their collision meshes."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit,validate_kit

SOURCE=HERE.parents[1]/"SourceAssets/generated/loc_kit/kharis_eaves"
FOLDER="/Game/Art/Modular/KharisEaves"
DOC="kharis_eaves_manifest.json"
SCHEMA="mos_karran_eaves_v1"


def validate(directory,inventory=None):
    parts=validate_kit(directory,DOC,SCHEMA,FOLDER,r"ke01_roof_(4|6|8|12|16)x[48](_[we][0246][ns][02])*",
                       {"ke01_roof_4x4","ke01_roof_6x8","ke01_roof_8x4","ke01_roof_8x8"},inventory)
    if len(parts)!=24 or any(p["moving"] or p["glass"] or not p.get("collision_triangles") for p in parts):
        raise ValueError("Incomplete set of roof supports")
    return parts


def main():
    parts=validate(SOURCE)
    try:
        import unreal
    except ImportError:
        print(f"Verified {len(parts)} headers with {sum(p['triangles'] for p in parts):,} triangles")
    else:
        import_kit(unreal,parts,SOURCE,FOLDER,"kharis-eaves-v1","KharisEaves")


if __name__=="__main__":
    main()
