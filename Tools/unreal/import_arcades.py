"""Single editor pass for OrbitalDecks, WallWalk and Concord. Skips current packages."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import import_orbital_decks as orbital
import import_wall_walk as wall
import import_concord as concord


def main():
    try:
        import unreal
    except ImportError:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--materials",type=Path,help="Optional list of names from the target PBR library")
        args=parser.parse_args()
        materials={Path(v.strip()).stem for v in args.materials.read_text().splitlines()} if args.materials else None
        for group,source in ((orbital,orbital.DEFAULT),(wall,wall.KIT),(concord,concord.KIT)):
            parts=group.validate(source,materials)
            print(f"{group.FOLDER}: {len(parts)} visual, {sum(bool(p.get('collision_triangles')) for p in parts)} collision")
    else:
        orbital.run_editor(unreal)
        wall.run_editor(unreal)
        concord.run_editor(unreal)
        unreal.log("[Arcades] three kits complete")


if __name__=="__main__":
    main()

