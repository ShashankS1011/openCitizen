"""Validate or import only the optional Meridian Shops package.

Offline: python3 Tools/unreal/import_meridian_shops.py [--source dir]
Editor: -ExecutePythonScript=.../Tools/unreal/import_meridian_shops.py
Set MERIDIAN_SHOPS_SOURCE for a staged source. Set MERIDIAN_SHOPS_DRY=1
to bind the static water pair instead of the animated water materials.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from import_orbital_decks import import_kit,validate_kit
from import_meridian_homes import check_body
import meridian_fountain

SOURCE=Path(os.environ.get("MERIDIAN_SHOPS_SOURCE",HERE.parents[1]/"SourceAssets/generated/meridian_shops"))
FOLDER="/Game/Art/Modular/MeridianShops"
MANIFEST="meridian_shops_manifest.json"
VERSION="meridian-shops-v1"
OBSERVED={
    "urb_shopfront_arcade_24m":"25da02b807b0266d8e8dea4d1ac9f8fda96c0ea7bf67793fa445a3fe5ffd318a",
    "cdi2_interior_covered_market_bazaar_24m":"177dfd892e90ce28a279df7ebb8b275f5a6a20ce67fdacf7ef8b162fc8a0fae7",
}
TRADES="optic sound bread leaf orbit clock kiln tea folio radio loom lamp kite harp gauge sugar".split()
PAIRED={"ms01_"+n for n in "arcade ribbon petal switch wicker shut".split()}
MODULES=PAIRED|{"ms01_"+kind+"_"+trade for kind in ("case","blade") for trade in TRADES}
MODULES.update("ms01_hall_"+name for name in ("spice","foundry","gallery","garden"))
MODULES.update(("ms01_basin","ms01_pool","ms01_pool_glass"))


def validate(directory,inventory=None):
    parts=validate_kit(directory,MANIFEST,"meridian_shops_v1",FOLDER,r"ms01_[a-z0-9_]+",MODULES,inventory)
    if json.loads((directory/MANIFEST).read_text()).get("sources")!=OBSERVED:
        raise ValueError("Not the surveyed street and market shells")
    if len(parts)!=len(MODULES) or {p["id"] for p in parts if p.get("collision_triangles")}!=PAIRED:
        raise ValueError("Unexpected inventory or missing shop collision mesh")
    for p in parts:
        pid=p["id"]
        if p["glass"]!=(pid=="ms01_pool_glass") or not 0<len(p["materials"])<=64:
            raise ValueError("Invalid glazing or invalid slot count for "+pid)
        if pid.startswith("ms01_pool") and p["materials"]!=[meridian_fountain.FALLBACK[p["glass"]]]:
            raise ValueError("Invalid water fallback on "+pid)
    return parts


def verify_editor(u,parts):
    for p in parts:
        name=p["id"]
        path=f"{FOLDER}/SM_{name}"
        mesh=u.EditorAssetLibrary.load_asset(path)
        if not mesh:
            raise RuntimeError("Missing "+path)
        if name in PAIRED:
            check_body(u,mesh,path)
        n=len(mesh.get_editor_property("static_materials"))
        expected=p["materials"]
        if len(expected)!=n:
            raise RuntimeError(f"Unexpected slot count for {path}")
        materials=[mesh.get_material(i) for i in range(n)]
        if not all(materials):
            raise RuntimeError(f"Unset surface in {path}")
        names=sorted(m.get_name() for m in materials)
        if name.startswith("ms01_pool"):
            prefix="M_Fall_" if p["glass"] else "M_Basin_"
            if names!=expected and not names[0].startswith(prefix):
                raise RuntimeError(f"Wrong water surfaces {path}: {names}")
        elif names!=sorted(expected):
            raise RuntimeError(f"Stale surfaces {path}: {names}")


def main():
    try:
        import unreal
    except ImportError:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--source",type=Path,default=SOURCE)
        parser.add_argument("--materials",type=Path,help="Optional package list at target")
        args=parser.parse_args()
        materials={Path(n.strip()).stem for n in args.materials.read_text().splitlines()} if args.materials else None
        parts=validate(args.source,materials)
        print(f"OK {len(parts)} modules, {len(PAIRED)} contact pairs, {sum(m['triangles'] for m in parts):,} triangles")
    else:
        parts=validate(SOURCE)
        import_kit(unreal,parts,SOURCE,FOLDER,VERSION,"MeridianShops")
        meridian_fountain.bind(unreal,FOLDER,os.environ.get("MERIDIAN_SHOPS_DRY","0")=="1")
        verify_editor(unreal,parts)
        unreal.log(f"[MeridianShops] verified {len(parts)} modules, {len(PAIRED)} walkable contacts and water slots")


if __name__=="__main__":
    main()
