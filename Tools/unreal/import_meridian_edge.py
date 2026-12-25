"""The parts of Port Meridian's edge: lower court houses, courts and parks, yards, sheds, roads, and what stands in the fields.

SourceAssets/generated/loc_kit/meridian_edge/<kit>/<part>.glb with the list edge.json (made by work/py/edgepack.py). Parts already in are passed over.
Outside the editor it only checks the files.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SOURCE = HERE.parents[1]/"SourceAssets/generated/loc_kit/meridian_edge"
KITS = {"houses": ("/Game/Art/Modular/CourtCity", r"cc41_[a-z]+_[0-9]{2}_l[234]"), "courts": ("/Game/Art/Modular/EdgeCourts", r"ew02_[a-z]+_[0-9]+x[0-9]+"),
        "yards": ("/Game/Art/Modular/EdgeYards", r"ew0[34]_[a-z0-9_]+"), "works": ("/Game/Art/Modular/EdgeWorks", r"ew01_[a-z_]+")}
STAMP = "mn-edge-1"


def validate():
    plan = json.loads((SOURCE/"edge.json").read_text())
    if plan.get("schema") != "meridian_edge_kit_v1" or set(plan["kits"]) != set(KITS):
        raise ValueError("Not the kit of the edge")
    for name, parts in plan["kits"].items():
        folder, pattern = KITS[name]
        if not parts or len({p["id"] for p in parts}) != len(parts):
            raise ValueError("Empty or doubled: "+name)
        for p in parts:
            if not re.fullmatch(pattern, p["id"]) or p["path"] != f"{folder}/SM_{p['id']}.SM_{p['id']}" or p["glass"] or p["moving"]:
                raise ValueError("Not a part of this kit: "+p["id"])
            for tail in ("", "_c") if p["collision_triangles"] else ("",):
                if hashlib.md5((SOURCE/name/f"{p['id']}{tail}.glb").read_bytes()).hexdigest() != p["md5"+tail]:
                    raise ValueError("Changed or damaged: "+p["id"]+tail)
    return plan["kits"]


def main():
    kits = validate()
    try:
        import unreal
    except ImportError:
        print("MeridianEdge OK", {k: len(v) for k, v in kits.items()}, f"{sum(p['triangles'] for v in kits.values() for p in v):,} triangles")
        return
    from import_orbital_decks import import_kit
    from import_meridian_works import structure
    for name, parts in kits.items():
        import_kit(unreal, parts, SOURCE/name, KITS[name][0], STAMP, "MeridianEdge "+name, structure=None if name == "houses" else structure)
        for p in parts:
            if not unreal.EditorAssetLibrary.does_asset_exist(f"{KITS[name][0]}/SM_{p['id']}"):
                raise RuntimeError("Missing "+p["id"])
    unreal.log("[meridian edge] all in")


if __name__ == "__main__":
    main()
