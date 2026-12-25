"""The materials of the wild plants, all of them under /Game/Planet/Wild so that they are cooked: M_WildLeaf and M_WildBark from
Tools/planet/wild_plant.hlsl, and an instance with its own copies of the scans for every material of Epic's Megaplants.

Epic's master material belongs to an editor plugin and cannot go into the game. Used by import_country_trees.py."""
from pathlib import Path
import sys

import unreal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_content as content
from build_precipitation import water_node

HOME = "/Game/Planet/Wild"
lib, edit = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
# Per kind: tint and light let through; bend of the whole plant, sway of twigs and leaves in cm; moss; usual height in m.
# (Tints: leaves in the scans are yellower and lighter than leaves that hang in the air: measured over the cut-out leaf, linear, hazel .072 .089 .012, where a
# summer leaf gives back about .040 .070 .025, twice as much green as red. In a wood under cloud whole crowns shone neon yellow by it. The tint makes up the difference.)
KINDS = {
    # (Bark first, or it would take the green of its leaves. That of the hazels and hornbeams came out orange beside the other trunks: a little greyer.)
    "Hazel_Bark": dict(Height=5.0, Tint=(.76, .78, .80, .84), FarShade=.74, Bend=.040, Twig=5., Leaf=.8, Moss=.4),
    "Hornbeam_01_Bark": dict(Height=14.0, Tint=(.84, .84, .82, .82), FarShade=.70, Bend=.024, Twig=6., Leaf=.7, Moss=.65),
    "Oak_Bark": dict(Height=15.0, Tint=(.90, .86, .84, .78), FarShade=.64, Bend=.018, Twig=5., Leaf=.7, Moss=.75),
    "Spruce": dict(Height=24.0, Tint=(.80, .90, .93, .50), FarShade=.56, Bend=.030, Twig=5., Leaf=.12, Moss=.45),
    "Conifer": dict(Height=16.0, Tint=(.84, .92, .92, .50), FarShade=.58, Bend=.030, Twig=5., Leaf=.12, Moss=.35),
    "Oak": dict(Height=15.0, Tint=(.38, .50, .60, .70), FarShade=.64, Bend=.018, Twig=5., Leaf=.7, Moss=.75),
    "Hornbeam": dict(Height=14.0, Tint=(.53, .70, 1.0, .72), FarShade=.70, Bend=.024, Twig=6., Leaf=.7, Moss=.65),
    "Hazel": dict(Height=5.0, Tint=(.54, .73, 1.25, .72), FarShade=.74, Bend=.040, Twig=5., Leaf=.8, Moss=.4),
    "Beech_Leaf": dict(Height=18.0, Tint=(.86, 1.12, 1.35, .70), FarShade=.62, Bend=.018, Twig=5., Leaf=.7, Moss=.65),
    "Beech": dict(Height=18.0, Tint=(.86, .86, .82, .78), FarShade=.62, Bend=.018, Twig=5., Leaf=.7, Moss=.65),
    "Juniper": dict(Height=6.0, Tint=(.95, .97, .97, .4), FarShade=.66, Bend=.014, Twig=2.5, Leaf=.1, Moss=.0),
    "Greasewood": dict(Height=1.6, Tint=(1.0, 1.0, 1.0, .5), Bend=.05, Twig=2.5, Leaf=.3, Moss=.0),
    "Heather": dict(Height=0.5, Tint=(.56, .60, .60, .50), Bend=.10, Twig=1.2, Leaf=.15, Moss=.0),
    "Fern": dict(Height=1.0, Tint=(.32, .44, .25, .60),  # (the scan is of a sunlit frond: beside the other ferns it stood there almost white)
                  Bend=.16, Twig=2., Leaf=.4, Moss=.0),
    "Bilberry": dict(Height=0.35, Tint=(.33, .44, .85, .45), Bend=.05, Twig=1., Leaf=.3, Moss=.0),  # (lit through at full it shone from under the trees)
    "Verbena": dict(Height=0.5, Tint=(.50, .56, .55, .60), Bend=.05, Twig=2., Leaf=.4, Moss=.0),
    "": dict(Height=0.5, Tint=(1.0, 1.0, 1.0, .75), Bend=.05, Twig=2., Leaf=.4, Moss=.0),
}


def code(part, leafy):
    text = (HERE.parent / "planet/wild_plant.hlsl").read_text()
    parts = {p.split("\n", 1)[0].strip(): p.split("\n", 1)[1] for p in text.split("//#part ")[1:]}
    kept, on = [], [True]
    for line in parts[part].splitlines():  # (a custom node has no switches of its own)
        word = line.strip()
        if word == "#if LEAFY":
            on.append(leafy)
        elif word == "#else":
            on[-1] = not on[-1]
        elif word == "#endif":
            on.pop()
        elif all(on):
            kept.append(line)
    assert len(on) == 1
    return "\n".join(kept)


def master(leafy, colour, packed, cut=False):
    """cut: leaves (or lichen) that are painted on cards and cut out by the picture's alpha, as the beech has them."""
    name, mp, out = ("M_WildLeaf" if leafy else "M_WildBark") + ("Cut" if cut else ""), unreal.MaterialProperty, unreal.CustomMaterialOutputType
    m, path = content.material_asset(HOME, name)
    m.set_editor_property("two_sided", leafy)
    if cut:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        m.set_editor_property("opacity_mask_clip_value", .38)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE if leafy else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    y = [0]

    def node(kind, **values):
        y[0] += 120
        item = content.expr(m, kind, -1300, y[0])
        for prop, value in values.items():
            item.set_editor_property(prop, value)
        return item

    kinds = unreal.MaterialSamplerType
    picture = node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name="Colour", texture=colour, sampler_type=kinds.SAMPLERTYPE_COLOR)
    pack = node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name="Packed", texture=packed, sampler_type=kinds.SAMPLERTYPE_MASKS)
    world = node(unreal.MaterialExpressionWorldPosition)
    camera, away = node(unreal.MaterialExpressionCameraPositionWS), node(unreal.MaterialExpressionDistance)
    content.connect(world, "", away, "A")
    content.connect(camera, "", away, "B")
    axis = node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0., 0., 1., 0.))
    lift = node(unreal.MaterialExpressionTransform, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
                transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    content.connect(axis, "", lift, "")
    # Where this plant stands and how high a point is on it: from its own pivot. (Position and bounds of the object are those of
    # the whole component, in which hundreds of plants stand.)
    origin = node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0., 0., 0., 0.))
    seat = node(unreal.MaterialExpressionTransformPosition, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE,
                transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    content.connect(origin, "", seat, "")
    place = content.custom_node(m, "Up = normalize(Rise); Scale = length(Rise); return dot(WP-Foot,Up);", out.CMOT_FLOAT1,
                                [("Rise", lift, ""), ("Foot", seat, ""), ("WP", world, "")], -900, 700,
                                extra_outputs=(("Scale", out.CMOT_FLOAT1), ("Up", out.CMOT_FLOAT3)))
    rand = node(unreal.MaterialExpressionPerInstanceRandom)
    weather = {}
    for key in ("SurfaceWater", "SurfaceState", "SurfaceWind"):
        weather[key] = water_node(m, 1500 + 130 * len(weather))
        weather[key].set_editor_property("parameter_name", key)
    numbers = {}
    for key, value in dict(NormalForce=1., FarShade=.80, Bend=.03, Twig=4., Leaf=.5, Moss=0., Height=8.).items():
        numbers[key] = node(unreal.MaterialExpressionScalarParameter, parameter_name=key, default_value=value)
    # (Metres from foot to tip of the mesh itself, set by the game for each kind of tree; nothing set reads as nought, and Height stands in.)
    tall_here = node(unreal.MaterialExpressionScalarParameter, parameter_name="TallHere", default_value=0., use_custom_primitive_data=True, primitive_data_index=0)
    still = node(unreal.MaterialExpressionScalarParameter, parameter_name="StillVoxels", default_value=0., use_custom_primitive_data=True, primitive_data_index=1)
    tint = node(unreal.MaterialExpressionVectorParameter, parameter_name="Tint", default_value=unreal.LinearColor(1., 1., 1., .75))
    facing = node(unreal.MaterialExpressionVertexNormalWS)

    look = content.custom_node(m, code("surface", leafy), out.CMOT_FLOAT3,
                               [("Colour", picture, "RGB"), ("Packed", pack, "RGBA"), ("Rand", rand, ""), ("Seat", seat, ""), ("Rise", place, "Up"),
                                ("High", place, ""), ("Facing", facing, ""), ("Dist", away, ""), ("Tint", tint, "RGBA"),
                                ("NormalForce", numbers["NormalForce"], ""), ("FarShade", numbers["FarShade"], ""), ("Moss", numbers["Moss"], ""),
                                ("WP", world, ""), ("Grown", place, "Scale"), ("Height", numbers["Height"], ""), ("TallHere", tall_here, ""), ("StillVoxels", still, ""),
                                ("SurfaceWater", weather["SurfaceWater"], ""), ("SurfaceState", weather["SurfaceState"], "")], -300, 0,
                               extra_outputs=(("Normal", out.CMOT_FLOAT3), ("Through", out.CMOT_FLOAT3), ("Rough", out.CMOT_FLOAT1), ("AO", out.CMOT_FLOAT1)))
    sway = content.custom_node(m, code("wind", leafy), out.CMOT_FLOAT3,
                               [("WP", world, ""), ("Seat", seat, ""), ("Rise", place, "Up"), ("High", place, ""), ("Grown", place, "Scale"), ("Height", numbers["Height"], ""),
                                ("Rand", rand, ""), ("Time", node(unreal.MaterialExpressionTime), ""), ("SurfaceWind", weather["SurfaceWind"], ""),
                                ("Bend", numbers["Bend"], ""), ("Twig", numbers["Twig"], ""), ("Leaf", numbers["Leaf"], ""),
                                ("StillVoxels", still, ""), ("SurfaceWater", weather["SurfaceWater"], ""), ("Flat", node(unreal.MaterialExpressionVertexColor), "A")], -300, 900)
    for pin, channel in (("", mp.MP_BASE_COLOR), ("Normal", mp.MP_NORMAL), ("Rough", mp.MP_ROUGHNESS), ("AO", mp.MP_AMBIENT_OCCLUSION)):
        content.connect_property(look, pin, channel)
    if leafy:
        content.connect_property(look, "Through", mp.MP_SUBSURFACE_COLOR)
    if cut:
        content.connect_property(picture, "A", mp.MP_OPACITY_MASK)
    content.connect_property(content.constant(m, .28, 1200), "", mp.MP_SPECULAR)
    content.connect_property(sway, "", mp.MP_WORLD_POSITION_OFFSET)
    for use in ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_VOXELS"):
        if hasattr(unreal.MaterialUsage, use):
            edit.set_base_material_usage(m, getattr(unreal.MaterialUsage, use), True)
    content.finish(m, path)
    counted = edit.get_statistics(m).num_pixel_shader_instructions
    if counted <= 0 and "-nullrhi" not in unreal.SystemLibrary.get_command_line().lower():  # (hours of trees in the default material would follow)
        raise RuntimeError(f"[wild] {path} does not compile")
    unreal.log(f"[wild] built {path}: {counted} pixel instructions")
    return lib.load_asset(path)


def copy(asset, folder):
    """This asset's twin below HOME; made once."""
    path = f"{HOME}/{folder}/{asset.get_name()}"
    if not lib.does_asset_exist(path):
        if not lib.duplicate_asset(asset.get_path_name().split(".")[0], path) or not lib.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError("[wild] cannot copy " + asset.get_path_name())
    twin = lib.load_asset(path)
    # (Epic streams the bark as virtual textures; an ordinary sampler refuses those, and the whole material falls back to grey.)
    if isinstance(twin, unreal.Texture2D) and twin.get_editor_property("virtual_texture_streaming"):
        twin.set_editor_property("virtual_texture_streaming", False)
        if not lib.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError("[wild] cannot save " + path)
    return twin


masters, made = {}, {}


def ours(theirs):
    """Our own material for one of theirs."""
    name = theirs.get_name()
    if name in made:
        return made[name]
    pictures = {n: edit.get_material_instance_texture_parameter_value(theirs, n) for n in ("Base Color", "Normal")}
    if not all(pictures.values()):
        raise RuntimeError("[wild] no pictures in " + name)
    colour, packed = copy(pictures["Base Color"], "Textures"), copy(pictures["Normal"], "Textures")
    leafy = not edit.get_material_instance_static_switch_parameter_value(theirs, "DefaultLit Trunk")
    if leafy not in masters:
        masters[leafy] = master(leafy, colour, packed)
    path = f"{HOME}/Materials/{name}"
    mine = lib.load_asset(path) if lib.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, HOME + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mine, masters[leafy])
    edit.set_material_instance_texture_parameter_value(mine, "Colour", colour)
    edit.set_material_instance_texture_parameter_value(mine, "Packed", packed)
    for key, value in next(v for k, v in KINDS.items() if k in name).items():
        if key == "Tint":
            edit.set_material_instance_vector_parameter_value(mine, key, unreal.LinearColor(*value))
        else:
            edit.set_material_instance_scalar_parameter_value(mine, key, value)
    edit.set_material_instance_scalar_parameter_value(mine, "NormalForce", edit.get_material_instance_scalar_parameter_value(theirs, "Normal Strength"))
    edit.update_material_instance(mine)
    lib.save_asset(path, only_if_is_dirty=False)
    made[name] = mine
    return mine


def strangers(folder=HOME):
    """Everything below the folder that needs something which is not cooked: {asset: [what it needs]}."""
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous([folder], True)
    wanted = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True,
                                                   include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
    bad = {}
    for path in lib.list_assets(folder, True):
        package = path.split(".")[0]
        for needs in registry.get_dependencies(package, wanted) or []:
            needs = str(needs)
            if not needs.startswith(("/Script/", "/Engine/", "/Game/Planet/")):
                bad.setdefault(package, []).append(needs)
    return bad
