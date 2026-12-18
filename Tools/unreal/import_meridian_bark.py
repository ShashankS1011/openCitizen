"""Validate or install one Meridian NEXT linden and its opaque bark surface.

The leaf material, two bark textures and linden collision provider must
already exist in the project. Nothing outside the new folder is modified.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from import_meridian_canopy import existing_proxy, verify, LEAF, FOLDER as CANOPY  # noqa: E402
from import_orbital_decks import validate_kit, assign  # noqa: E402

SOURCE = HERE.parents[1] / "SourceAssets/generated/loc_kit/meridian_bark"
FOLDER = "/Game/Art/Modular/MeridianBark"
MANIFEST = "meridian_bark.json"
PART = "cy02_linden"
BARK = "MI_MeridianBark"
COLOR = "/Game/Planet/Trees/T_maple_bark_diff_1k"
NORMAL = "/Game/Planet/Trees/T_maple_bark_nor_gl_1k"
VERSION = "meridian-bark-1"
BASE = "777c7fc2cbba7fdac176e8f63b66761cbab416d5344ea865888f278f4b552a5a"
PROXY = "82f76f5541c1a7af843efb9456dc553fae2799780663265842072842da01fe56"


def validate(directory, hosts=None):
    (part,) = validate_kit(directory, MANIFEST, "meridian_bark_v1", FOLDER, PART, {PART})
    if (
        part["host"] != "meridian_next_linden"
        or part["materials"] != [LEAF, BARK]
        or part["moving"]
        or part["glass"]
        or part.get("collision_triangles")
        or (directory / (PART + "_c.glb")).exists()
        or part.get("source_sha256") != BASE
        or part.get("collision_sha256") != PROXY
    ):
        raise ValueError("The linden mesh, materials or collision changed")
    if hosts and sha256((hosts / (part["host"] + "_c.glb")).read_bytes()).hexdigest() != PROXY:
        raise ValueError("Expected the original linden collision provider")
    return part


def material(ue, color, normal):
    from build_content import EDIT, TOOLS, constant, texture_sample, connect_property, finish, material_asset

    # Reuse only the scans. The original forest tree material does a
    # distance fade on a masked pass. This street detail is opaque.
    mat, path = material_asset(FOLDER, "M_MeridianBark")
    mat.set_editor_property("two_sided", False)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("used_with_nanite", True)
    EDIT.set_base_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    p = ue.MaterialProperty
    connect_property(texture_sample(mat, color, "color", -200), "RGB", p.MP_BASE_COLOR)
    connect_property(texture_sample(mat, normal, "normal", 480), "RGB", p.MP_NORMAL)
    connect_property(constant(mat, 0.85, 30), "", p.MP_ROUGHNESS)
    connect_property(constant(mat, 0.2, 210), "", p.MP_SPECULAR)
    connect_property(constant(mat, 0.0, 390), "", p.MP_METALLIC)
    finish(mat, path)

    lib = ue.EditorAssetLibrary
    path = FOLDER + "/" + BARK
    instance = (
        lib.load_asset(path)
        if lib.does_asset_exist(path)
        else TOOLS.create_asset(
            BARK, FOLDER, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()
        )
    )
    if not instance:
        raise RuntimeError("Cannot create " + path)
    EDIT.set_material_instance_parent(instance, mat)
    EDIT.update_material_instance(instance)
    if instance.get_editor_property("parent") != mat or not lib.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("Cannot save " + path)
    return instance


def run_editor(ue):
    import import_modular_kits as mk

    part = validate(SOURCE)
    proxy = existing_proxy(ue, part)
    lib = ue.EditorAssetLibrary
    leaves, color, normal = map(lib.load_asset, (CANOPY + "/" + LEAF, COLOR, NORMAL))
    if not leaves or not color or not normal:
        raise RuntimeError("Need MeridianCanopy leaf material and both maple bark textures")
    if (
        not color.get_editor_property("srgb")
        or normal.get_editor_property("srgb")
        or (normal.get_editor_property("compression_settings") != ue.TextureCompressionSettings.TC_NORMALMAP)
    ):
        raise RuntimeError("Unexpected maple bark texture type")
    if not lib.does_directory_exist(FOLDER):
        lib.make_directory(FOLDER)
    instances = {LEAF: leaves, BARK: material(ue, color, normal)}
    final = FOLDER + "/SM_" + PART
    stamp = VERSION + "-" + part["signature"] + "-" + PROXY
    if mk._is_up_to_date([final], stamp):
        verify(ue, lib.load_asset(final), proxy, part)
        ue.log("[MeridianBark] current " + PART)
        return
    mesh = mk._import_glb_static_mesh(SOURCE / (PART + ".glb"), FOLDER + "/_Import", final)
    assign(mesh, part, instances)
    mk._attach_walkable_collision(mesh, proxy, force_complex=True)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    settings.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
    settings.set_editor_property("position_precision", 5)
    settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
    settings.set_editor_property("fallback_percent_triangles", 0.85)
    ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).set_nanite_settings(mesh, settings, True)
    verify(ue, mesh, proxy, part)
    lib.set_metadata_tag(mesh, "SourceStamp", stamp)
    if not lib.save_asset(final, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + final)
    ue.log(f"[MeridianBark] verified {PART} triangles={part['triangles']} collision={proxy.get_name()}")


def main():
    try:
        import unreal
    except ImportError:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("--source", type=Path, default=SOURCE)
        cli.add_argument("--hosts", type=Path)
        args = cli.parse_args()
        part = validate(args.source, args.hosts)
        print(f"OK {part['id']} triangles={part['triangles']} collision={part['host']}_c")
    else:
        run_editor(unreal)


if __name__ == "__main__":
    main()
