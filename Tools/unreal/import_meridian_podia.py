"""Import the paired Meridian tower replacements without changing stock meshes."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import import_kit, validate_kit
    from .import_meridian_works import structure
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import import_kit, validate_kit
    from import_meridian_works import structure

SOURCE = HERE.parents[1] / "SourceAssets/generated/districts/meridian_podia"
LAYOUT = HERE.parents[1] / "Content/Places/meridian_next_quarters_v1.json"
MANIFEST = "meridian_podia.json"
SCHEMA = "meridian_podia_v1"
FOLDER = "/Game/Art/Modular/MeridianPodia"
SOURCES = {
    "mc6_aspire_loop_arch_420m": "79127410c7b3e5685a2f2f42d2141407ba33d4bb293d567f0d9ad9ca66414a65",
    "mc6_bevel_hood_monolith_130m": "d17f5a216c745ead55a804d1dc9a1feb3fd31f8854d3851c457e53f0b4b77a62",
    "mc6_cornice_pilaster_slim_145m": "156381277b354d5d2ce7a648732612c5551df8698f27304849a8cdf656eb00d1",
    "mc6_cornice_pilaster_tower_175m": "3d03cdc669db35dc78b1de4fad35d6e50bca95e5a68a222fb842af95ccc58f13",
    "mc6_corporate_ziggurat_440m": "23862cc96a94dc5829ee396929bcff5f1cc3c373fd8f695df0b883a91f157e21",
    "mc6_hooded_slate_slab_155m": "6bc1980d56c62b07a1f72410c2fb0615d4c5a92b8297440536dbd73896265a98",
}


def package(key):
    return FOLDER+"/SM_"+key


def packages():
    return sorted(package(key)+suffix for key in SOURCES for suffix in ("", "_c"))


def check(source=SOURCE, inventory=None):
    rows = validate_kit(source, MANIFEST, SCHEMA, FOLDER, r"mc6_[a-z0-9_]+", set(SOURCES), inventory)
    if [p["id"] for p in rows] != sorted(SOURCES):
        raise ValueError("Wrong tower sources or order")
    for part in rows:
        key = part["id"]
        if (part["path"] != package(key)+".SM_"+key or part["glass"] or part["moving"]
                or not part.get("collision_triangles") or part["lights"] or part["survey"] != SOURCES[key]):
            raise ValueError("Incomplete fixed tower or changed attachment "+key)
    return rows


def receipt(source):
    return dict(parts=sorted(SOURCES), receipt=sha256((source/MANIFEST).read_bytes()).hexdigest())


def attach(plan, source):
    check(source)
    if "tower_refits" in plan or any(p.startswith(FOLDER+"/") for p in plan["required"]):
        raise ValueError("Duplicate tower assembly")
    plan["tower_refits"] = receipt(source)
    plan["required"] = sorted(set(plan["required"]) | set(packages()))
    plan["package_count"] = len(plan["required"])


def validate(source=SOURCE, layout=LAYOUT, inventory=None):
    plan = json.loads(layout.read_bytes())
    if (plan.get("tower_refits") != receipt(source)
            or packages() != sorted(k for k in plan["required"] if k.startswith(FOLDER+"/"))
            or plan["package_count"] != len(plan["required"])):
        raise ValueError("Layout was built against different tower bases")
    return check(source, inventory)


def run_editor(ue):
    parts = validate()
    import_kit(ue, parts, SOURCE, FOLDER, "mn-podia-1", "MeridianPodia", structure=structure)


if __name__ == "__main__":
    try:
        import unreal
    except ImportError:
        print("MeridianPodia OK", len(validate()), "towers")
    else:
        run_editor(unreal)

