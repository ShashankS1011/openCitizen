"""Validate and install the city surface, frontage and lettering update.

Run with normal Python to verify every source file, slot and manifest. Run in
the Linux UE editor to import changed meshes. The GPU host is authoritative for
the existing .uasset files and for the placement catalogues in Content.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GENERATED = ROOT / "SourceAssets/generated"
KITS = GENERATED / "loc_kit"
sys.path.insert(0, str(HERE))
import import_modular_kits as modular
from import_orbital_decks import check_glb

NEW = ("meridian_supports", "meridian_lift", "meridian_fittings", "kharis_windworks", "meridian_archive")
PLACES = ("tern_house", "meridian_streets", "meridian_arcades", "concord", "winter_garden",
          "saffron_market", "meridian_finishes", "capital_quay", "rain_house", "wall_walk",
          "kharis_craft", "public_places", "starling_post")
MICRO = {
    "micro_kit_frontier": {"mkf_neon_blade_sign_unit"},
    "micro_kit_underworld_grunge": {"mku_vertical_neon_blade_sign_3m", "mku_flicker_noodle_sign_2m"},
}
BLOCKS = {"sign_pylon", "sign_blade", "hab_wall_front", "plaza_wall_front"}
DECALS = {"scifi_pad_markings": "T_Decal_ScifiPadMarkings", "decal_stencils": "T_Decal_DecalStencils"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def selected_kits():
    """Overlay the three updated micro parts on the complete kit records.

    The older micro GLBs have unnamed slots. The per-kit files record the
    surviving material order, including removal of obsolete letter faces.
    The saved master registry still describes the original slot lists.
    """
    registry = read(GENERATED / "modular_master_registry.json")
    for name, selected in MICRO.items():
        kit, = [k for k in registry["modular_kits"] if k["culture"] == name]
        parts = read(KITS / name / (name + "_manifest.json"))["parts"]
        source = {p["id"]: p for p in parts}
        for item in kit["parts"]:
            if item["id"] in selected:
                part = source[item["id"]]
                item.update(triangles=part["tris"], material_slots=part["materials"],
                            bounds_min=part["bounds_min"], bounds_max=part["bounds_max"])
        yield kit, selected
    yield modular._load_shanty_modular_kit(), {"fs_starport_pad_12m"}


def parts_for(name):
    tool = importlib.import_module("import_" + name)
    source = getattr(tool, "KIT", None) or tool.SOURCE
    if source.resolve() != (KITS / name).resolve():
        raise ValueError(f"Misplaced {name} kit at {source}")
    return tool, tool.validate(source)


def slot_map(kit, part):
    slots = modular.read_glb_material_slots(ROOT / part["visual_glb"]) or part["material_slots"]
    default = modular._default_mi_for_kit(kit)
    return {slot: modular.resolve_material_instance_path(slot, kit["culture"], default) for slot in slots}


def check_piece(kit, part):
    key = ROOT / part["visual_glb"]
    if not key.resolve().is_relative_to(KITS.resolve()):
        raise ValueError(key)
    raw = check_glb(key, None, part["triangles"])
    meta = json.loads(raw[20:20+int.from_bytes(raw[12:16],"little")])
    slots = slot_map(kit, part)
    count = len(meta["meshes"][0]["primitives"])
    if count != len(slots) or count != len(part["material_slots"]):
        raise ValueError(f"{key} has {count} groups, expected {len(slots)}")
    if part.get("collision_valid") and not (ROOT / part["collision_glb"]).is_file():
        raise ValueError(f"Missing collision for {key}")
    return slots


def preflight():
    ground = modular._load_meridian_next_chunks_kit()
    if (not ground or ground["collision_glbs_valid"] != 46 or len(ground["parts"]) != 46):
        raise ValueError("Expected the 33 ground tiles and 13 harbour modules with collision")
    materials = set()
    for part in ground["parts"]:
        materials.update(check_piece(ground, part).values())
    for kit, selected in selected_kits():
        installed = read(modular.KIT_DATA_DIR / (kit["culture"] + "_kit.json"))
        modular.merge_kit_manifest(installed, kit, selected)
        for part in kit["parts"]:
            if part["id"] in selected:
                materials.update(check_piece(kit, part).values())
    catalogue = read(GENERATED / "blocks/blocks.json")["blocks"]
    for name in BLOCKS:
        part = catalogue[name]
        check_glb(GENERATED / "blocks" / (name+".glb"), None, part["triangles"])
        if part.get("collision_triangles"):
            check_glb(GENERATED / "blocks" / (name+"_c.glb"), None, part["collision_triangles"])
    for name in DECALS:
        if not decal_path(name).is_file():
            raise FileNotFoundError(decal_path(name))
    packages = 0
    for name in PLACES + NEW:
        tool, parts = parts_for(name)
        packages += len(parts)
        materials.update(modular.MI_ROOT + "/" + m for p in parts for m in p["materials"])
    print(f"[civic] Validated {packages} place modules, 46 ground modules, 8 legacy meshes, "
          f"{len(materials)} materials, {len(DECALS)} decals")
    return materials


def decal_path(name):
    return ROOT / "SourceAssets/pbr_library/decals" / (name + ".png")


def import_decals(ue):
    import tiered_materials as tier
    lib = ue.EditorAssetLibrary
    for stem, name in DECALS.items():
        source = decal_path(stem)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        path = tier.DECAL_TEX_FOLDER + "/" + name
        obj = lib.load_asset(path)
        if not obj:
            raise RuntimeError(f"Missing base decal {path}")
        if lib.get_metadata_tag(obj, "CivicInk") == digest:
            ue.log(f"[civic] Current decal {name}")
            continue
        obj = tier.import_texture(source, tier.DECAL_TEX_FOLDER, name, "decal", force=True)
        lib.set_metadata_tag(obj, "CivicInk", digest)
        if not lib.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError(f"Cannot save {path}")
        ue.log(f"[civic] Saved decal {name} {digest}")


def install_modular(ue, kit, selected=None):
    modular._import_kit_ue(kit, modular.DEFAULT_NANITE_FALLBACK_PCT, False, selected=selected)
    for p in kit["parts"]:
        if selected and p["id"] not in selected:
            continue
        path = kit["ue_content_folder"] + "/SM_" + p["id"]
        mesh = ue.EditorAssetLibrary.load_asset(path)
        slots = mesh.get_editor_property("static_materials")
        actual = [m.get_editor_property("material_interface").get_path_name().split(".")[0] for m in slots]
        expected = slot_map(kit, p)
        if sorted(actual) != sorted(expected.values()):
            raise ValueError(f"Material mismatch on {path}: {actual} expected {expected}")
        if p.get("collision_valid"):
            collision = mesh.get_editor_property("complex_collision_mesh")
            if not collision or collision.get_name() != "SM_" + p["id"] + "_c":
                raise ValueError("Invalid walkable collision on " + path)
    ue.log(f"[civic] Verified {kit['culture']}")


def run_editor(ue, materials):
    # For a restart the editor still validates all dependencies before import.
    lib = ue.EditorAssetLibrary
    missing = [m for m in sorted(materials) if not lib.does_asset_exist(m)
               and m != modular.MI_ROOT + "/MI_MeridianLiftCanopy"]
    if missing:
        raise ValueError(f"Missing materials: {missing}")
    steps = ("legacy", "ground") + PLACES + NEW
    first = os.getenv("SPACEGAME_CIVIC_FIRST") or steps[0]
    for step in steps[steps.index(first):]:
        ue.log("[civic] Starting " + step)
        if step == "legacy":
            from build_content import build_blocks
            build_blocks(selected=BLOCKS)
            import_decals(ue)
            for kit, selected in selected_kits():
                install_modular(ue, kit, selected)
        elif step == "ground":
            install_modular(ue, modular._load_meridian_next_chunks_kit())
        else:
            importlib.import_module("import_" + step).main()
        ue.SystemLibrary.collect_garbage()
        ue.log("[civic] Completed " + step)
    ue.log("[civic] All groups complete")


def main():
    try:
        import unreal
    except ImportError:
        preflight()
    else:
        run_editor(unreal, preflight())


if __name__ == "__main__":
    main()
