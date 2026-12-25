"""Builds M_Rock_Country from Tools/planet/country_rock.hlsl: one skin for the placed rocks of every natural world.

It takes the same pictures under the same names as the scans' shared material (which the cities use too and which stays as it is);
the game makes an instance per cell from the scan's own (PlanetActor.cpp, DressRock). Import job `rocks`; needs no source pictures.
"""
from pathlib import Path
import sys

import unreal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_content as content
from build_precipitation import water_node

NAME = "M_Rock_Country"
SCAN = "/Game/Planet/Ground/T_Rock_"


def build():
    kinds, out = unreal.MaterialSamplerType, unreal.CustomMaterialOutputType
    material, path = content.material_asset(content.ROOT, NAME, fresh=True)
    material.set_editor_property("tangent_space_normal", False)
    material.set_editor_property("used_with_nanite", True)
    unreal.MaterialEditingLibrary.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    sources, y = [], 0

    def node(kind, key=None, name=None, pin="", **values):
        nonlocal y
        y += 150
        item = content.expr(material, kind, -900, y)
        if name:
            item.set_editor_property("parameter_name", name)
        for prop, value in values.items():
            item.set_editor_property(prop, value)
        if key:
            sources.append((key, item, pin))
        return item

    uv = node(unreal.MaterialExpressionTextureCoordinate)
    scale = node(unreal.MaterialExpressionScalarParameter, None, "UVScale", default_value=1.)
    laid = node(unreal.MaterialExpressionMultiply)
    content.connect(uv, "", laid, "A")
    content.connect(scale, "", laid, "B")

    def picture(name, asset, kind):
        texture = content.ASSETS.load_asset(asset)
        if not texture:
            raise RuntimeError("Missing " + asset)
        item = node(unreal.MaterialExpressionTextureSampleParameter2D, None, name, texture=texture, sampler_type=kind)
        content.connect(laid, "", item, "UVs")
        return item

    # (The defaults only have to be of the right kind: the game sets each scan's own.)
    sources.append(("Color", picture("BaseColorMap", SCAN + "D", kinds.SAMPLERTYPE_COLOR), "RGB"))
    sources.append(("Orm", picture("ORMMap", SCAN + "A", kinds.SAMPLERTYPE_MASKS), "RGB"))
    turned = node(unreal.MaterialExpressionTransform, "Nor", transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_TANGENT,
                  transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    content.connect(picture("NormalMap", SCAN + "N", kinds.SAMPLERTYPE_NORMAL), "RGB", turned, "")
    node(unreal.MaterialExpressionVertexNormalWS, "Geo")
    node(unreal.MaterialExpressionPerInstanceRandom, "Lot")
    marks = node(unreal.MaterialExpressionVertexColor, "Marks", pin="")
    sources.append(("Scan", marks, "A"))
    node(unreal.MaterialExpressionPerInstanceCustomData3Vector, "Here", data_index=0)
    node(unreal.MaterialExpressionPerInstanceCustomData, "Hue", data_index=3)
    # (The place in a cube 4096 m wide, cut off in the engine's own wide numbers: Kharis lies 2e12 cm from the middle of everything.)
    world, cube = content.expr(material, unreal.MaterialExpressionWorldPosition, -1500, 0), content.expr(material, unreal.MaterialExpressionConstant3Vector, -1500, 200)
    cube.set_editor_property("constant", unreal.LinearColor(409600., 409600., 409600., 0.))
    camera = content.expr(material, unreal.MaterialExpressionCameraPositionWS, -1500, 100)
    place = node(unreal.MaterialExpressionFmod, "World")
    content.connect(world, "", place, "A")
    content.connect(cube, "", place, "B")
    # (From the stone's own foot to this point of it: what the sea has blackened is told by its height.)
    middle, foot = content.expr(material, unreal.MaterialExpressionConstant3Vector, -1700, 300), content.expr(material, unreal.MaterialExpressionTransformPosition, -1600, 300)
    middle.set_editor_property("constant", unreal.LinearColor(0., 0., 0., 0.))
    foot.set_editor_property("transform_source_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE)
    foot.set_editor_property("transform_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    content.connect(middle, "", foot, "")
    rise = node(unreal.MaterialExpressionSubtract, "Rise")
    content.connect(world, "", rise, "A")
    content.connect(foot, "", rise, "B")
    distance = node(unreal.MaterialExpressionDistance, "Dist")
    content.connect(world, "", distance, "A")
    content.connect(camera, "", distance, "B")
    node(unreal.MaterialExpressionTextureObjectParameter, "RockD", "RockD", texture=content.ASSETS.load_asset(SCAN + "D"), sampler_type=kinds.SAMPLERTYPE_COLOR)
    for name, value in (("RoughnessScale", 1.), ("SnowHere", 0.), ("Placed", 0.), ("OwnLight", .095)):
        node(unreal.MaterialExpressionScalarParameter, name, name, default_value=value)
    for name, value in (("Tint", (1., 1., 1., 1.)), ("Up", (0., 0., 1., 0.)), ("Moss", (.06, .08, .03, 0.)), ("Dust", (.4, .25, .15, 0.)), ("Stone", (.3, .27, .22, 0.))):
        node(unreal.MaterialExpressionVectorParameter, name, name, pin="RGBA", default_value=unreal.LinearColor(*value))
    sources.append(("SurfaceWater", water_node(material, y + 150), ""))
    state = water_node(material, y + 300)
    state.set_editor_property("parameter_name", "SurfaceState")
    sources.append(("SurfaceState", state, ""))

    code = (HERE.parent / "planet/country_rock.hlsl").read_text()
    shader = content.custom_node(material, code, out.CMOT_FLOAT3, sources, -300, 300, extra_outputs=(
        ("Normal", out.CMOT_FLOAT3), ("Rough", out.CMOT_FLOAT1), ("AO", out.CMOT_FLOAT1)))
    prop = unreal.MaterialProperty
    for pin, channel in (("", prop.MP_BASE_COLOR), ("Normal", prop.MP_NORMAL), ("Rough", prop.MP_ROUGHNESS), ("AO", prop.MP_AMBIENT_OCCLUSION)):
        content.connect_property(shader, pin, channel)
    content.finish(material, path)
    # A material that fails only says so in the log and is drawn as the grey default: ask it.
    count = unreal.MaterialEditingLibrary.get_statistics(material).num_pixel_shader_instructions
    if count <= 0 and "-nullrhi" not in unreal.SystemLibrary.get_command_line().lower():  # (nothing is counted without a card; the cook tells then)
        raise RuntimeError(f"[rocks] {path} does not compile")
    unreal.log(f"[rocks] built {path}: {count} pixel instructions")


if __name__ == "__main__":
    build()
