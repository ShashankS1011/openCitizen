"""The field grass past the nearest plants: M_Sward42 and its three instances, for the same baked groups as M_Sward27 (install_sward.py), which stays.

What was wrong with the old one. It never got the cure for the lost light of the sky (build_groundcover.py: `open`), and seen from above its roots
counted as in full shade: from 30 m up the grass stood as a dark brown patch, two to three times darker than the ground behind it, about the ship
wherever it flew. It ended at 158 m seen flat, all of it at one distance, and it stood still beyond 46 m.
Now: the light of the near plants; the blades seen from above lit as the tops are; every group sinks at its own distance between FieldEnds.x and .y;
and the wind goes over it. The two vectors are set by the game (PlanetFieldStream.cpp), so values can be compared without another import."""
from pathlib import Path
import sys

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_groundcover as growth
from build_content import ASSETS, EDIT, TOOLS, connect, connect_property, custom_node, expr, finish, material_asset
from build_precipitation import water_node

NAME = "M_Sward42"
SOURCES = ("WildGrassVlkhcbxia", "RoughMeadowGrassSkfjj", "WildGrassVczndjqja")
RANGE = """
float focal = clamp(ResolvedView.ViewSizeAndInvSize.x*abs(ResolvedView.ViewToClip[0][0])/1988.26,.5,2.);
float3 offset = GetTranslatedWorldPosition(Parameters)-ResolvedView.TranslatedWorldCameraOrigin;
float3 axis = GetInstanceToWorldDF(Parameters).M[2].xyz;
float range = .01*length(offset)/focal, mu = abs(dot(normalize(offset),normalize(axis)));
"""
# Life: height on the blade, dryness, shade, and the view: up to 1 seen from the side, down to -1 seen from above.
STEM = RANGE + """
float h = saturate((Local.z - Profile.x) * Profile.y);
// (Below zero: green among lush fern and sedge, by the game's -FreshGrass. The seed heads stay a little paler.)
float soil = Dry < 0. ? Dry * (1. - .35 * h * h) : saturate(Dry + (.31 * Traits.z - .136) + .18 * h - .29 * Traits.x);
float side = 1.-smoothstep(.055,.213,mu), over = smoothstep(.07,.32,mu)*smoothstep(44.,85.,range);
return float4(h, soil, saturate(Traits.x), side-over);
"""
SWAY = RANGE + """
// Each group goes down at its own distance, into ground that by then already shows the same field.
float last = lerp(FieldEnds.x+34.,FieldEnds.y,frac(Traits.z*7.31+Traits.y*.159));
float fall = smoothstep(last-34.,last,range);
// The gusts of the near grass (build_groundcover.py), without the tremble that is finer than a point of the screen here.
float h = saturate((Local.z - Profile.x) * Profile.y), speed = max(.01,length(Breeze)), drive = speed/(speed+7.);
float phase = Traits.y+.011*Local.x+.007*Local.y;
float bend = min(21.,max(0.,Local.z-Profile.x)*Profile.z)*h*(.36+.64*h)*(1.-.48*Traits.x)*drive*(.55+.32*sin(Clock*2.18-phase)+.13*sin(Clock*3.27-2.*phase));
return Breeze*(bend/speed*(1.-smoothstep(120.,220.,range))) - (max(0.,Local.z+1.2)*fall+34.*smoothstep(.76,1.,fall))*axis;
"""


def leaf_code():
    code = growth.LEAF_CODE
    for old, new in (
            ("float dry = Life.y * (1.-.28*film);", "float dry = max(Life.y,0.) * (1.-.28*film), lush = saturate(-Life.y);"),
            ("float pigment = dot(living,float3(.26,.64,.10));", "float pigment = dot(living,float3(.26,.64,.10));\nliving = lerp(living,pigment*float3(.50,.92,.25),.88*lush); // (the two tall kinds are straw by their pictures)\npigment = dot(living,float3(.26,.64,.10));"),
            ("float occlusion = lerp(.30,1.,root)", "float over = saturate(-Life.w), side = saturate(Life.w);\nfloat occlusion = lerp(lerp(.30,FieldSeen.y,over),1.,root)"),
            ("float3 living = Albedo * Chlorophyll;", "float3 living = Albedo * Chlorophyll * lerp(float3(.941,.888,.866),float3(1.19,1.23,1.13),side) * lerp(1.,FieldSeen.x,over);"),
            ("Ambient = saturate(open * (.49+.51*root));", "Ambient = saturate(open * lerp(lerp(.49,FieldSeen.z,over),1.,root));")):
        if code.count(old) != 1:
            raise RuntimeError("The near grass has changed: " + old)
        code = code.replace(old, new)
    return code


def build():
    kind, props = unreal.CustomMaterialOutputType, unreal.MaterialProperty
    sample = unreal.MaterialSamplerType
    mat, path = material_asset(growth.ROOT, NAME)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("used_with_nanite", True)
    EDIT.set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)

    def vector(label, value, y):
        param = expr(mat, unreal.MaterialExpressionVectorParameter, -1620, y)
        param.set_editor_property("parameter_name", label)
        param.set_editor_property("default_value", unreal.LinearColor(*value, 1.))
        return param

    local = expr(mat, unreal.MaterialExpressionPreSkinnedPosition, -1620, 40)
    profile, breeze = vector("Profile", (0., .02, .18), 155), vector("Breeze", (2., 1., 0.), 555)
    pigment, ends, seen = vector("Chlorophyll", (.57, .61, .675), -440), vector("FieldEnds", (149., 232., 0.), 820), vector("FieldSeen", (1.35, .52, .74), -600)
    clock = expr(mat, unreal.MaterialExpressionTime, -1620, 728)
    traits = expr(mat, unreal.MaterialExpressionPerInstanceCustomData3Vector, -1620, 310)
    traits.set_editor_property("data_index", 1)
    dryness = expr(mat, unreal.MaterialExpressionPerInstanceCustomData, -1620, -72)
    dryness.set_editor_property("data_index", 0)
    common = [("Local", local, ""), ("Profile", profile, "RGB"), ("Traits", traits, "")]
    stem = custom_node(mat, STEM, kind.CMOT_FLOAT4, common + [("Dry", dryness, "")], -1170, 130)
    carry = expr(mat, unreal.MaterialExpressionVertexInterpolator, -861, 120)
    connect(stem, "", carry, "VS")
    sway = custom_node(mat, SWAY, kind.CMOT_FLOAT3, common + [("Clock", clock, ""), ("Breeze", breeze, "RGB"), ("FieldEnds", ends, "RGB")], -1040, 547)
    connect_property(sway, "", props.MP_WORLD_POSITION_OFFSET)
    maps = (("BaseColorMap", "BC", sample.SAMPLERTYPE_COLOR), ("NormalMap", "N", sample.SAMPLERTYPE_NORMAL), ("ORMMap", "ORM", sample.SAMPLERTYPE_MASKS))
    pictures = {name: [ASSETS.load_asset(f"{growth.SCANS}/{name}/Textures/T_{name}_{suffix}") for _, suffix, _ in maps] for name in SOURCES}
    if not all(all(three) for three in pictures.values()):
        raise RuntimeError("A scan of the field grass is missing")
    inputs = []
    for i, (label, _, sampler) in enumerate(maps):
        node = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1120, -838 + i * 271)
        node.set_editor_property("parameter_name", label)
        node.set_editor_property("texture", pictures[SOURCES[0]][i])
        node.set_editor_property("sampler_type", sampler)
        inputs.append(node)
    leaf = custom_node(mat, leaf_code(), kind.CMOT_FLOAT3, [("Albedo", inputs[0], "RGB"), ("Packed", inputs[2], "RGB"), ("Life", carry, ""), ("Chlorophyll", pigment, "RGB"),
        ("FieldSeen", seen, "RGB"), ("SurfaceWater", water_node(mat, 270), "")], -404, -152,
        extra_outputs=(("Diffusion", kind.CMOT_FLOAT3), ("Gloss", kind.CMOT_FLOAT1), ("Ambient", kind.CMOT_FLOAT1)))
    for pin, prop in (("", props.MP_BASE_COLOR), ("Gloss", props.MP_ROUGHNESS), ("Diffusion", props.MP_SUBSURFACE_COLOR), ("Ambient", props.MP_AMBIENT_OCCLUSION)):
        connect_property(leaf, pin, prop)
    connect_property(inputs[1], "RGB", props.MP_NORMAL)
    finish(mat, path)
    for name in SOURCES:
        old = ASSETS.load_asset(f"{growth.ROOT}/MI_Sward27_{name}")  # (its height, its bend and its colour, once matched to the single plants)
        if not old:
            raise RuntimeError("Missing MI_Sward27_" + name)
        key, asset = "MI_Sward42_" + name, f"{growth.ROOT}/MI_Sward42_{name}"
        inst = ASSETS.load_asset(asset) if ASSETS.does_asset_exist(asset) else TOOLS.create_asset(key, growth.ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        EDIT.set_material_instance_parent(inst, mat)
        for (label, _, _), picture in zip(maps, pictures[name]):
            EDIT.set_material_instance_texture_parameter_value(inst, label, picture)
        for label in ("Chlorophyll", "Profile"):
            value = EDIT.get_material_instance_vector_parameter_value(old, label)
            EDIT.set_material_instance_vector_parameter_value(inst, label, value)
            got = EDIT.get_material_instance_vector_parameter_value(inst, label)
            if abs(got.r - value.r) + abs(got.g - value.g) + abs(got.b - value.b) > 1e-4:
                raise RuntimeError(f"{key}: {label} was not taken")
            unreal.log(f"[far-sward] {key} {label} {value.r:.4f} {value.g:.4f} {value.b:.4f}")
        EDIT.update_material_instance(inst)
        if not ASSETS.save_loaded_asset(inst, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + asset)
    unreal.log("[far-sward] saved the material and three instances")


if __name__ == "__main__":
    build()
