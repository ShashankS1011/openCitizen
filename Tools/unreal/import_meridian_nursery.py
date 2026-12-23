"""Verify or import ornamental growth without replacing the garden's collision.

Generate with python3 -m Tools.sites.city_gen_v2.nursery
SourceAssets/generated/districts/meridian_nursery. The two reed atlases
share the installed riparian texture set. The other seven plants share
three compiled texture pages, including the scan normals and roughness.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "SourceAssets/generated/districts/meridian_nursery"
FOLDER = "/Game/Art/Modular/MeridianNursery"
REEDS = "/Game/Planet/Growth"
VERSION = "nursery-1"
MARSH = "MI_MeridianMarsh"
FOLIAGE = "MI_MeridianFoliage"
# Host cylinders in metres from the reference Civic and Gallery meshes.
HOST = {
    "cp36_plant_rush": (1.014, -0.0608, 2.1229),
    "cp36_plant_iris": (0.8161, -0.04, 0.9553),
    "cp36_plant_bay": (1.0293, -0.0554, 1.293),
    "mg39_v_broom": (0.9285, -0.0716, 1.4123),
    "mg39_v_quince": (1.0734, -0.1012, 1.8716),
    "mg39_v_clover": (0.3948, -0.0122, 0.1423),
    "mg39_v_maiden": (0.7433, -0.0189, 0.6007),
    "mg39_v_mallow": (0.4421, -0.0223, 0.6458),
    "mg39_v_mat": (0.385, -0.0192, 0.3321),
}


def check_file(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Stale art in {path.name}")
    return data


def validate(source=SOURCE):
    data = json.loads((source / "meridian_nursery.json").read_bytes())
    parts = data["parts"]
    if (
        data["schema"] != "meridian_nursery_v1"
        or sorted(p["id"] for p in parts) != sorted(HOST)
        or sorted(data["textures"]) != ["ARM", "D", "N"]
    ):
        raise ValueError("Incomplete nursery")
    for key, stamp in data["textures"].items():
        png = check_file(source / f"T_Nursery_{key}.png", stamp)
        if png[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack_from(">II", png, 16) != (2048, 2048):
            raise ValueError("Expected 2048 texture page")
    for p in parts:
        key = p["id"]
        r, zlo, zhi = HOST[key]
        material = MARSH if key in ("cp36_plant_rush", "cp36_plant_iris") else FOLIAGE
        if (
            p["materials"] != [material]
            or p["collision_triangles"]
            or not 1800 <= p["triangles"] <= 25000
            or not 0.0 < p["radius_m"] <= r
            or not zlo <= p["bottom_m"] < 0.0 < p["top_m"] <= zhi
        ):
            raise ValueError("Changed garden clearance " + key)
        raw = check_file(source / (key + ".glb"), p["sha256"])
        magic, version, total, length, kind = struct.unpack_from("<4sIII4s", raw)
        if (magic, version, total, kind) != (b"glTF", 2, len(raw), b"JSON"):
            raise ValueError("Invalid plant export " + key)
        doc = json.loads(raw[20 : 20 + length])
        (mesh,) = doc["meshes"]
        (primitive,) = mesh["primitives"]
        (mat,) = doc["materials"]
        attrs = primitive["attributes"]
        if (
            not mat["doubleSided"]
            or mat["name"] != material
            or mat["alphaMode"] != "OPAQUE"
            or doc["accessors"][primitive["indices"]]["count"] != 3 * p["triangles"]
            or any(
                doc["accessors"][attrs[a]]["count"] != p["vertices"]
                for a in ("POSITION", "NORMAL", "TEXCOORD_0")
            )
        ):
            raise ValueError("Unexpected surface " + key)
        points = doc["accessors"][attrs["POSITION"]]
        offset = doc["bufferViews"][points["bufferView"]]["byteOffset"] + length + 28
        for x, h, y in struct.iter_unpack("<fff", raw[offset : offset + 12 * p["vertices"]]):
            if not (x * x + y * y <= r * r and zlo <= h <= zhi):
                raise ValueError("Plant outside surveyed clearance " + key)
    return parts


def texture_page(ue, reed, tag):
    from import_downloaded_megascans import import_scan_texture

    final = REEDS if reed else FOLDER
    name = ("T_Reeds_" if reed else "T_Nursery_") + tag
    package = final + "/" + name
    if reed:
        texture = ue.EditorAssetLibrary.load_asset(package)
    else:
        mode = {"D": "color", "N": "normal", "ARM": "masks"}[tag]
        texture = import_scan_texture(SOURCE / (name + ".png"), final, name, mode, 0)
    if (
        not texture
        or texture.get_path_name().split(".")[0] != package
        or (texture.blueprint_get_size_x(), texture.blueprint_get_size_y()) != (2048, 2048)
        or texture.get_editor_property("srgb") != (tag == "D")
        or (tag == "N" and texture.get_editor_property("flip_green_channel"))
    ):
        raise RuntimeError("Missing or incorrectly imported map " + package)
    return texture


def leaf(ue, name):
    from build_content import (
        EDIT,
        TOOLS,
        connect_property,
        custom_node,
        expr,
        finish,
        material_asset,
        texture_sample,
    )

    reed = name == MARSH
    shader = HERE / ("meridian_marsh.hlsl" if reed else "meridian_foliage.hlsl")
    mat, path = material_asset(FOLDER, "M_" + name[3:])
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("used_with_nanite", True)
    mat.set_editor_property("tangent_space_normal", True)
    EDIT.set_base_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    inputs = [
        ("Key", expr(mat, ue.MaterialExpressionTextureCoordinate, -1020, 0), ""),
        ("Side", expr(mat, ue.MaterialExpressionTwoSidedSign, -1020, 175), ""),
        ("Seed", expr(mat, ue.MaterialExpressionPerInstanceRandom, -1020, 345), ""),
    ]
    plates = (
        ("Albedo", "D", "color"),
        ("NormalTS", "N", "normal"),
        ("Response", "RT" if reed else "ARM", "data"),
    )
    for i, (key, tag, sampler) in enumerate(plates):
        sample = texture_sample(mat, texture_page(ue, reed, tag), sampler, -1010 + 305 * i)
        inputs.append((key, sample, "RGB"))
    t = ue.CustomMaterialOutputType
    outputs = [
        ("Diffusion", t.CMOT_FLOAT3),
        ("DetailNormal", t.CMOT_FLOAT3),
        ("Ambient", t.CMOT_FLOAT1),
        ("Gloss", t.CMOT_FLOAT1),
        ("Specular", t.CMOT_FLOAT1),
    ]
    blade = custom_node(mat, shader.read_text(), t.CMOT_FLOAT3, inputs, -390, -145, extra_outputs=outputs)
    prop = ue.MaterialProperty
    for key, connector in (
        ("", prop.MP_BASE_COLOR),
        ("Diffusion", prop.MP_SUBSURFACE_COLOR),
        ("DetailNormal", prop.MP_NORMAL),
        ("Ambient", prop.MP_AMBIENT_OCCLUSION),
        ("Gloss", prop.MP_ROUGHNESS),
        ("Specular", prop.MP_SPECULAR),
    ):
        connect_property(blade, key, connector)
    finish(mat, path)
    instances = ue.EditorAssetLibrary
    path = FOLDER + "/" + name
    active = (
        instances.load_asset(path)
        if instances.does_asset_exist(path)
        else TOOLS.create_asset(
            name, FOLDER, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()
        )
    )
    EDIT.set_material_instance_parent(active, mat)
    EDIT.update_material_instance(active)
    if active.get_editor_property("parent") != mat or not instances.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + path)
    return active


def verify(ue, mesh, part):
    ns = mesh.get_editor_property("nanite_settings")
    if (
        not ns.get_editor_property("enabled")
        or ns.get_editor_property("position_precision") != 6
        or ns.get_editor_property("shape_preservation") != ue.NaniteShapePreservation.PRESERVE_AREA
    ):
        raise RuntimeError("Invalid Nanite settings for " + part["id"])
    if len(mesh.get_editor_property("static_materials")) != 1:
        raise RuntimeError("Expected one canopy finish on " + part["id"])
    material = mesh.get_material(0)
    if not material or material.get_path_name().split(".")[0] != FOLDER + "/" + part["materials"][0]:
        raise RuntimeError("Unexpected material on " + part["id"])


def run_editor(ue):
    sys.path.insert(0, str(HERE))
    import import_modular_kits as mk
    from import_orbital_decks import assign

    parts = validate()
    assets = ue.EditorAssetLibrary
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)
    materials = {k: leaf(ue, k) for k in (MARSH, FOLIAGE)}
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    for part in parts:
        name = part["id"]
        final = FOLDER + "/SM_" + name
        stamp = VERSION + "-" + part["sha256"]
        if mk._is_up_to_date([final], stamp):
            verify(ue, assets.load_asset(final), part)
            continue
        mesh = mk._import_glb_static_mesh(SOURCE / (name + ".glb"), FOLDER + "/_Import", final)
        assign(mesh, part, materials)
        editor.remove_collisions(mesh)
        ns = mesh.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        ns.set_editor_property("position_precision", 6)
        ns.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        ns.set_editor_property("fallback_target", ue.NaniteFallbackTarget.PERCENT_TRIANGLES)
        ns.set_editor_property("fallback_percent_triangles", 0.54)
        editor.set_nanite_settings(mesh, ns, True)
        verify(ue, mesh, part)
        assets.set_metadata_tag(mesh, "SourceStamp", stamp)
        if not assets.save_asset(final, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + final)
        ue.log("[MeridianNursery] saved " + name)
    ue.log("[MeridianNursery] verified 9/9")


if __name__ == "__main__":
    try:
        import unreal
    except ModuleNotFoundError:
        print("Verified", len(validate(Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE)), "plants")
    else:
        run_editor(unreal)
