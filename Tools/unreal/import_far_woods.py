"""Import job `farwoods`: the clumps of the far woods (Tools/planet/make_far_woods.py) as Nanite meshes, and M_FarWood that colours them.
Reads *.wood from FAR_WOODS_FROM or ~/far_woods. Everything goes to /Game/Planet/FarWoods, which is cooked."""
from array import array
from pathlib import Path
import json
import os
import sys
import time

import unreal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_content as content
from build_precipitation import water_node

HOME = "/Game/Planet/FarWoods"
lib, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
YES = unreal.GeometryScriptOutcomePins.SUCCESS


def need(ok, why):
    if not ok:
        raise RuntimeError("[farwoods] " + why)


def master():
    mp, out = unreal.MaterialProperty, unreal.CustomMaterialOutputType
    m, path = content.material_asset(HOME, "M_FarWood")
    m.set_editor_property("two_sided", True)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    baked = content.expr(m, unreal.MaterialExpressionVertexColor, -900, 0)
    facing = content.expr(m, unreal.MaterialExpressionVertexNormalWS, -900, 150)
    axis = content.expr(m, unreal.MaterialExpressionConstant3Vector, -1200, 300)
    axis.set_editor_property("constant", unreal.LinearColor(0., 0., 1., 0.))
    rise = content.expr(m, unreal.MaterialExpressionTransform, -900, 300)
    rise.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE)
    rise.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    content.connect(axis, "", rise, "")
    rand = content.expr(m, unreal.MaterialExpressionPerInstanceRandom, -900, 450)
    weather = {}
    for key in ("SurfaceWater", "SurfaceState"):
        weather[key] = water_node(m, 600 + 130 * len(weather))
        weather[key].set_editor_property("parameter_name", key)
    code = (HERE.parent / "planet/far_wood.hlsl").read_text()
    look = content.custom_node(m, code, out.CMOT_FLOAT3,
                               [("Baked", baked, ""), ("Share", baked, "A"), ("Facing", facing, ""), ("Rise", rise, ""), ("Rand", rand, ""),
                                ("SurfaceWater", weather["SurfaceWater"], ""), ("SurfaceState", weather["SurfaceState"], "")], -300, 0,
                               extra_outputs=(("Through", out.CMOT_FLOAT3), ("Rough", out.CMOT_FLOAT1)))
    for pin, channel in (("", mp.MP_BASE_COLOR), ("Rough", mp.MP_ROUGHNESS), ("Through", mp.MP_SUBSURFACE_COLOR)):
        content.connect_property(look, pin, channel)
    content.connect_property(content.constant(m, .28, 700), "", mp.MP_SPECULAR)
    for use in ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE"):
        edit.set_base_material_usage(m, getattr(unreal.MaterialUsage, use), True)
    content.finish(m, path)
    counted = edit.get_statistics(m).num_pixel_shader_instructions
    need(counted > 0 or "-nullrhi" in unreal.SystemLibrary.get_command_line().lower(), "M_FarWood does not compile")
    return lib.load_asset(path)


def clump(source, material):
    with open(source, "rb") as f:
        head = json.loads(f.readline())
        many = head["corners"]
        parts = [array("f") for _ in range(3)]
        for part, wide in zip(parts, (3, 3, 4)):
            part.frombytes(f.read(4 * wide * many))
            need(len(part) == wide * many, source.name + " is cut short")
    p, n, c = parts
    need(many % 3 == 0 and many > 30, source.name + " holds no triangles")
    data = unreal.GeometryScriptSimpleMeshBuffers()
    data.set_editor_property("vertices", [unreal.Vector(*p[i:i + 3]) for i in range(0, 3 * many, 3)])
    data.set_editor_property("normals", [unreal.Vector(*n[i:i + 3]) for i in range(0, 3 * many, 3)])
    data.set_editor_property("vertex_colors", [unreal.LinearColor(*c[i:i + 4]) for i in range(0, 4 * many, 4)])
    data.set_editor_property("uv0", [unreal.Vector2D(0., 0.)] * many)  # (not used, but a mesh without any stops the editor)
    # (Unreal is left-handed: seen from outside the corners run the other way round.)
    data.set_editor_property("triangles", [unreal.IntVector(i, i + 2, i + 1) for i in range(0, many, 3)])
    shape = unreal.DynamicMesh()
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(shape, data)
    need(shape.get_triangle_count() == many // 3, f"{source.name}: {shape.get_triangle_count()} of {many // 3} triangles")
    out = f"{HOME}/{source.stem}"
    if lib.does_asset_exist(out):
        need(lib.delete_asset(out), "cannot replace " + out)
    how = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    how.set_editor_property("enable_collision", False)
    how.set_editor_property("enable_recompute_normals", False)
    how.set_editor_property("enable_recompute_tangents", False)
    mesh, result = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(shape, out, how)
    need(result == YES and mesh, "no mesh for " + source.name)
    mesh.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=material, material_slot_name="Wood")])
    settings = unreal.MeshNaniteSettings()
    settings.set_editor_property("enabled", True)
    settings.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
    mesh.set_editor_property("nanite_settings", settings)
    need(lib.save_asset(out, only_if_is_dirty=False), "cannot save " + out)
    box = mesh.get_bounding_box()
    need(400 < box.max.z < 6000 and box.max.x - box.min.x > 1500, f"{source.name} has the wrong size: {box}")
    return many // 3


def run():
    folder = Path(os.environ.get("FAR_WOODS_FROM", str(Path.home() / "far_woods")))
    sources, began = sorted(folder.glob("SM_FarWood_*.wood")), time.time()
    need(sources, f"no clumps in {folder}")
    material, triangles = master(), 0
    for source in sources:
        triangles += clump(source, material)
        unreal.SystemLibrary.collect_garbage()
    have = [a for a in lib.list_assets(HOME, True) if "SM_FarWood_" in a]
    need(len(have) >= len(sources), f"{len(have)} of {len(sources)} meshes are there")
    unreal.log(f"[farwoods] ok, {len(sources)} clumps with {triangles} triangles in {time.time() - began:.0f} s")


run()
