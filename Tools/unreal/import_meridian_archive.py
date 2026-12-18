"""Preflight or import the optional visual-only library layer."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit,validate_kit

SOURCE=HERE.parents[1]/"SourceAssets/generated/loc_kit/meridian_archive"
FOLDER="/Game/Art/Modular/MeridianFinishes/Archive"
IDS=tuple("ma01_"+name for name in (
    "cornice","tide","tide_glass","packet","packet_glass",
    "folio","folio_glass","binding","register"))


def validate(directory,inventory=None):
    parts=validate_kit(directory,"meridian_archive_manifest.json","meridian_archive_v1",
                       FOLDER,"ma01_[a-z_]+",set(IDS),inventory)
    if tuple(p["id"]for p in parts)!=IDS:
        raise ValueError("Expected nine modules in placement order")
    for p in parts:
        if (p["moving"] or p.get("collision_triangles") or
                (directory/(p["id"]+"_c.glb")).exists() or p["glass"]!=p["id"].endswith("_glass")):
            raise ValueError("Archive must be visual-only with separate glazing")
    return parts


def main():
    try:
        import unreal
    except ImportError:
        cli=argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source",type=Path,default=SOURCE)
        cli.add_argument("--materials",type=Path)
        args=cli.parse_args()
        inventory={Path(v.strip()).stem for v in args.materials.read_text().splitlines()} if args.materials else None
        parts=validate(args.source,inventory)
        names={material for p in parts for material in p["materials"]}
        print(f"OK {len(parts)} archive modules, {sum(p['triangles'] for p in parts)} triangles, "
              f"{len(names)} materials")
    else:
        import_kit(unreal,validate(SOURCE),SOURCE,FOLDER,"meridian-archive-v1","MeridianArchive")


if __name__=="__main__":
    main()
