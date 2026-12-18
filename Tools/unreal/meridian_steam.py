"""Warm counter steam, instanced and lit by the existing translucency volume.

Use from import_meridian_merchants.py. The bowls carry a few crossed wisps
at the actual surface of the broth. UV0 integer tiles index six different
convection cycles. No CPU tick, actor, particle system or texture set.
"""

from hashlib import sha256

MASK = r"""
// UV starts at the liquid, rising to the cooler vapour. Low contrast
// ridges emerge, buckle sideways, then disappear before the top edge.
float seed = floor(FlowMap.x);
float h = saturate(1.0 - FlowMap.y);
float x = frac(FlowMap.x) * 2.0 - 1.0;
float phase = 2.38 * seed + 4.76;
float t = HeatTime * (.84 + .12*cos(phase)) + phase;
float advect = 9.3*h - 4.2*t;
float trail = sin(advect + .91*cos(1.7*t + phase));
float side = (.05+.22*h)*trail + .093*sin(2.45*advect + 4.*x + phase);
float ridge = x - side;
float pulse = .59 + .23*sin(advect+5.*ridge) + .16*cos(2.7*advect - ridge*11.1);
float w = .19 + .37*h;
float core = exp2(-2.47*ridge*ridge/(w*w));
float crease = exp2(-27.*(ridge-.29*trail)*(ridge-.29*trail));
float riseMask = smoothstep(.0,.073,h) * (1. - smoothstep(.34,.978,h));
float edge = 1. - smoothstep(.63,.91,abs(x));
float fade = (1. - smoothstep(550.,1550.,RangeCm)) * smoothstep(4.,18.,RangeCm);
return saturate((.138*core + .063*crease)*pulse*riseMask*edge*SoftMask*fade);
"""


def package(obj):
    return str(obj.get_path_name()).split(".", 1)[0] if obj else ""


def install(ue, root, child):
    """The only new material and instance. Leave all existing parents alone."""
    import build_content as bc

    assets = ue.EditorAssetLibrary
    name = "M_MeridianMerchantSteam"
    parent_path = root + "/" + name
    marker = "MeridianMK47Steam"
    stamp = "flow-v1-" + sha256(MASK.encode("ascii")).hexdigest()
    mi_path = child.rsplit("/", 1)[0]
    mi_name = child.rsplit("/", 1)[1]
    material = assets.load_asset(parent_path) if assets.does_asset_exist(parent_path) else None
    instance = assets.load_asset(child) if assets.does_asset_exist(child) else None
    if instance and (
        package(instance) != child or package(instance.get_editor_property("parent")) != parent_path
    ):
        raise RuntimeError("Name in use " + child)
    if material:
        old = str(assets.get_metadata_tag(material, marker))
        if package(material) != parent_path or not old.startswith("flow-v1-"):
            raise RuntimeError("Unexpected material " + parent_path)
        if old == stamp and instance:
            return
    if not assets.does_directory_exist(root):
        assets.make_directory(root)
    material, path = bc.material_asset(root, name)
    if not material or package(material) != path:
        raise RuntimeError("Missing material " + path)
    material.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    material.set_editor_property("two_sided", True)
    bc.EDIT.set_base_material_usage(material, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    fade = bc.expr(material, ue.MaterialExpressionDepthFade, -940, 640)
    fade.set_editor_property("fade_distance_default", 3.4)
    alpha = bc.custom_node(
        material,
        MASK,
        ue.CustomMaterialOutputType.CMOT_FLOAT1,
        [
            ("FlowMap", bc.expr(material, ue.MaterialExpressionTextureCoordinate, -940, 40), ""),
            ("HeatTime", bc.expr(material, ue.MaterialExpressionTime, -940, 240), ""),
            ("RangeCm", bc.expr(material, ue.MaterialExpressionPixelDepth, -940, 440), ""),
            ("SoftMask", fade, ""),
        ],
        -460,
        220,
    )
    color = bc.color_node(material, (0.871, 0.867, 0.849), -80)
    bc.connect_property(color, "", ue.MaterialProperty.MP_BASE_COLOR)
    bc.connect_property(alpha, "", ue.MaterialProperty.MP_OPACITY)
    assets.set_metadata_tag(material, marker, stamp)
    bc.finish(material, path)
    if not instance:
        factory = ue.MaterialInstanceConstantFactoryNew()
        instance = ue.AssetToolsHelpers.get_asset_tools().create_asset(
            mi_name, mi_path, ue.MaterialInstanceConstant, factory
        )
        if not instance or package(instance) != child:
            raise RuntimeError("Could not create " + child)
        bc.EDIT.set_material_instance_parent(instance, material)
        bc.EDIT.update_material_instance(instance)
        if not assets.save_loaded_asset(instance, only_if_is_dirty=False):
            raise RuntimeError("Could not save " + child)
    if package(instance.get_editor_property("parent")) != parent_path:
        raise RuntimeError("Incorrect steam parent")
    ue.log("[MeridianMerchants] installed " + child)
