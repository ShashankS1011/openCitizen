"""Import the paired Meridian tower replacements without changing stock meshes."""

from __future__ import annotations

from hashlib import sha256
import json
import os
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
    "cdi_diagrid_corporate_midrise_32m": "752345dbd76bc6756b5c37381c5e9bfaf19b655f5c7d824b8747fd55aa948fa2",
    "rf3_cracker_monolith_150m": "01d9d0a87971f0cf8cfbc6bf973a841662886bd6d061b8b6693f5dc27ca7450e",
    "meridian_next_tower_aerostat": "74176ea9ddf1fe02247c3752b1c6be1e169755667fc41a3f1ba597429042bb46",
    "meridian_next_tower_confluence": "7b85bb09e0c2eea83912fd584d5a35c6ff0e8d4c67f34631442a72c7d7b449a3",
    "meridian_next_tower_consulate": "52af581de727bb8aee24c889c11dead8a8eb79862153b510925a71d49ae39718",
    "meridian_next_tower_gatehouse": "80b95f06130d962a4065bf0359c78f044e9c1dc310e95e7d29f9fb5628c0fe3b",
    "meridian_next_tower_laguna": "1974e62beab458a5077c85ec7da340cca8184713c5aa5cbfe6e1dbd0ae578a99",
    "meridian_next_tower_mistral": "14eb257ed7e9f640061dfeb9daef0aeb371e767071564d7554325f8f9f01054d",
    "meridian_next_tower_observatory": "88dd1658ba6bf96a93344d9ac4c291c02415c784e25df690cff38c9e16776392",
    "meridian_next_tower_solarium": "91d360b7c49640aadbd9fa874eb02313cfc4e67f22a88ea91325256406516b8a",
    "urb_dense_midrise_row_48m": "f42e7f0d12376f8cc44c1a578d778d6beda356d4ce76cbee0ed392446b241b1b",
    "mc6_aspire_loop_arch_420m": "79127410c7b3e5685a2f2f42d2141407ba33d4bb293d567f0d9ad9ca66414a65",
    "mc6_bevel_hood_monolith_130m": "d17f5a216c745ead55a804d1dc9a1feb3fd31f8854d3851c457e53f0b4b77a62",
    "mc6_cornice_pilaster_slim_145m": "156381277b354d5d2ce7a648732612c5551df8698f27304849a8cdf656eb00d1",
    "mc6_cornice_pilaster_tower_175m": "3d03cdc669db35dc78b1de4fad35d6e50bca95e5a68a222fb842af95ccc58f13",
    "mc6_corporate_ziggurat_440m": "23862cc96a94dc5829ee396929bcff5f1cc3c373fd8f695df0b883a91f157e21",
    "mc6_hooded_slate_slab_155m": "6bc1980d56c62b07a1f72410c2fb0615d4c5a92b8297440536dbd73896265a98",
}

if os.environ.get("CITY42"):                            # the round lobbies (districts/rotundas): for good once 41e has moved in
    SOURCES["cdi_cylindrical_atrium_tower_32m"] = "daefa0109edd379953248f874b1d841baf56e511a954bba8109ec042a8d770c3"


def package(key):
    return FOLDER+"/SM_"+key


def packages():
    return sorted(package(key)+suffix for key in SOURCES for suffix in ("", "_c"))


def check(source=SOURCE, inventory=None):
    rows = validate_kit(source, MANIFEST, SCHEMA, FOLDER, r"(?:cdi_diagrid_corporate_midrise_32m|cdi_cylindrical_atrium_tower_32m|mc6_[a-z0-9_]+|urb_dense_midrise_row_48m|rf3_cracker_monolith_150m|meridian_next_tower_[a-z]+)", set(SOURCES), inventory)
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

