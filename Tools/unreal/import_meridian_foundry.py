"""Preflight or install the two Foundry meshes and their local heat colours.

No level, site, stock shader or pre-existing lighting package is edited.
An offline dry run can also check the layout inventory and source PBR list.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import MI_ROOT, assign, validate_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import MI_ROOT, assign, validate_kit


_spec = importlib.util.spec_from_file_location(
    "foundry_contract", HERE.parent / "sites/city_gen_v2/corona48/catalogue.py"
)
cat = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cat)
KIT = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_foundry"
FOLDER = cat.FOLDER
STAMP = "meridian-foundry-v1"
OWNER = "MeridianFoundryParent"
PARENT = "/Game/Materials/PBR/M_SpaceGame_Emissive"
AMBER = "MI_Emissive_Amber"
PRECISION = 5


def validate(source, inventory=None, placement=None):
    expected = cat.inventory()
    if placement is not None and placement != expected:
        raise ValueError("Staged layout differs from the Foundry contract")
    source = Path(source)
    keys = {item["id"] for item in expected["parts"]}
    parts = validate_kit(
        source,
        cat.MANIFEST,
        cat.SCHEMA,
        FOLDER,
        r"fe48_(?:corona|circuit)",
        keys,
        None if inventory is None else set(inventory) | set(cat.HEAT),
    )
    if inventory is not None and AMBER not in inventory:
        raise ValueError("Missing Foundry heat parent " + AMBER)
    for item in parts:
        key = item["id"]
        for field, value in cat.entry(key).items():
            if item.get(field) != value:
                raise ValueError(f"Invalid {field} for {key}")
        heat = {m for m in item["materials"] if m.startswith("MI_FE48_")}
        if (
            item["glass"]
            or item["moving"]
            or not 0 < item["collision_triangles"] < item["triangles"]
            or heat != (set(cat.HEAT) if key == cat.CORE else set())
        ):
            raise ValueError("Incorrect geometry or heat palette for " + key)
    return parts


def package(asset):
    return str(asset.get_path_name()).split(".", 1)[0] if asset else ""


def matches(edit, instance, parent, name):
    if not instance or instance.get_editor_property("parent") != parent:
        return False
    expected, strength, _ = cat.HEAT[name]
    colour = edit.get_material_instance_vector_parameter_value(instance, "EmissiveColor")
    return (
        all(abs(a - b) < 0.00001 for a, b in zip(expected, (colour.r, colour.g, colour.b)))
        and abs(
            edit.get_material_instance_scalar_parameter_value(instance, "EmissiveStrength") - strength
        )
        < 0.0001
    )


def prepare(ue, parts):
    """Check every shared parent and destination before making kit-local changes."""
    assets = ue.EditorAssetLibrary
    edit = ue.MaterialEditingLibrary
    materials = {}
    names = {m for item in parts for m in item["materials"]} - set(cat.HEAT)
    for name in sorted(names | {AMBER}):
        path = MI_ROOT + "/" + name
        source = assets.load_asset(path) if assets.does_asset_exist(path) else None
        if package(source) != path:
            raise RuntimeError("Missing stock material " + path)
        materials[name] = source
    for item in parts:
        for suffix in ("", "_c"):
            path = FOLDER + "/SM_" + item["id"] + suffix
            if assets.does_asset_exist(path):
                mesh = assets.load_asset(path)
                if (
                    not isinstance(mesh, ue.StaticMesh)
                    or package(mesh) != path
                    or not str(assets.get_metadata_tag(mesh, "SourceStamp")).startswith(STAMP + "-")
                ):
                    raise RuntimeError("Refusing to replace unowned mesh " + path)

    parent = materials[AMBER]
    if (
        not isinstance(parent, ue.MaterialInstanceConstant)
        or package(parent.get_editor_property("parent")) != PARENT
    ):
        raise RuntimeError("Unexpected parent of " + AMBER)
    for name in cat.HEAT:
        path = FOLDER + "/" + name
        if assets.does_asset_exist(path):
            child = assets.load_asset(path)
            if (
                not isinstance(child, ue.MaterialInstanceConstant)
                or package(child) != path
                or child.get_editor_property("parent") != parent
                or str(assets.get_metadata_tag(child, OWNER)) != package(parent)
            ):
                raise RuntimeError("Refusing to replace unowned material " + path)
            materials[name] = child

    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)
    for name, (colour, strength, _) in cat.HEAT.items():
        instance = materials.get(name)
        if matches(edit, instance, parent, name):
            continue
        if not instance:
            instance = ue.AssetToolsHelpers.get_asset_tools().create_asset(
                name, FOLDER, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()
            )
            if package(instance) != FOLDER + "/" + name:
                raise RuntimeError("Could not create " + name)
            edit.set_material_instance_parent(instance, parent)
        edit.set_material_instance_vector_parameter_value(
            instance, "EmissiveColor", ue.LinearColor(*colour, 1.0)
        )
        edit.set_material_instance_scalar_parameter_value(instance, "EmissiveStrength", strength)
        edit.update_material_instance(instance)
        if not matches(edit, instance, parent, name):
            raise RuntimeError("Invalid heat colour " + name)
        assets.set_metadata_tag(instance, OWNER, package(parent))
        if not assets.save_loaded_asset(instance, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + name)
        materials[name] = instance
    return materials


def verify(ue, item, visual, proxy, materials):
    key = item["id"]
    if not visual or not proxy or visual.get_editor_property("complex_collision_mesh") != proxy:
        raise RuntimeError("Missing collision pair for " + key)
    settings = visual.get_editor_property("nanite_settings")
    body = visual.get_editor_property("body_setup")
    if (
        not settings.get_editor_property("enabled")
        or settings.get_editor_property("position_precision") != PRECISION
        or not body
        or body.get_editor_property("collision_trace_flag")
        != ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    ):
        raise RuntimeError("Invalid Foundry import settings for " + key)
    actual = sorted(
        package(slot.get_editor_property("material_interface"))
        for slot in visual.get_editor_property("static_materials")
    )
    if actual != sorted(package(materials[m]) for m in item["materials"]):
        raise RuntimeError("Incorrect material bindings for " + key)


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk

    assets = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    parts = validate(KIT)
    materials = prepare(ue, parts)

    def save(obj, path, stamp):
        assets.set_metadata_tag(obj, "SourceStamp", stamp)
        if not assets.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + path)

    for item in parts:
        key = item["id"]
        final = f"{FOLDER}/SM_{key}"
        stamp = STAMP + "-" + item["signature"]
        if mk._is_up_to_date([final, final + "_c"], stamp):
            verify(ue, item, assets.load_asset(final), assets.load_asset(final + "_c"), materials)
            ue.log("[MeridianFoundry] current " + key)
            continue
        visual = mk._import_glb_static_mesh(KIT / (key + ".glb"), FOLDER + "/_StagingVis", final)
        count = assign(visual, item, materials)
        proxy = mk._import_glb_static_mesh(KIT / (key + "_c.glb"), FOLDER + "/_StagingCol", final + "_c")
        mk._configure_collision_only_mesh(proxy)
        save(proxy, final + "_c", stamp)
        mk._attach_walkable_collision(visual, proxy, force_complex=True)
        settings = visual.get_editor_property("nanite_settings")
        settings.set_editor_property("enabled", True)
        settings.set_editor_property("position_precision", PRECISION)
        settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        settings.set_editor_property("fallback_percent_triangles", 0.85)
        editor.set_nanite_settings(visual, settings, True)
        verify(ue, item, visual, proxy, materials)
        save(visual, final, stamp)
        ue.log(f"[MeridianFoundry] saved {key} materials={count}")
    ue.log("[MeridianFoundry] verified furnace, walkable gallery, collision and heat colours")


def main():
    try:
        import unreal
    except ImportError:
        ap = argparse.ArgumentParser(description=__doc__)
        ap.add_argument("--source", type=Path, default=KIT)
        ap.add_argument("--materials", type=Path)
        ap.add_argument("--inventory", type=Path)
        args = ap.parse_args()
        inventory = (
            {Path(s.strip()).stem for s in args.materials.read_text().splitlines()}
            if args.materials
            else None
        )
        placement = json.loads(args.inventory.read_text()) if args.inventory else None
        parts = validate(args.source, inventory, placement)
        print(
            f"Foundry checked {len(parts)} visual meshes, {sum(p['triangles'] for p in parts):,} visible triangles, "
            f"{sum(p['collision_triangles'] for p in parts):,} collision triangles, "
            f"{sum(len(p['lights']) for p in parts)} emitters."
        )
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
