"""Wind, root contact, local moisture and frost for the scanned Arden understory.

The five generated instances use the original texture sets. The original
materials and meshes stay intact. HISM instances supply dry soil, shade,
gust phase and age. Local pre-skinned Z pins the roots even on tilted ground.
"""
from pathlib import Path
import sys

ROOT = "/Game/Planet/Growth"
SCANS = "/Game/Art/Megascans/Plants/Arden"
# Linear calibration accounts for direct sunlight passing through the leaves.
PLANTS = {
    "LadyFernWdvlditia": ((.39, .535, .585), .078),
    "WildGrassVlkhcbxia": ((.62, .605, .72), .185),
    "WildGrassVczndjqja": ((.73, .72, .72), .166),
    "RoughMeadowGrassSkfjj": ((.84, .758, .68), .141),
    "SwampGrassTefocd1r": ((.54, .66, .715), .162),
}

# X is normalized height. A single phase shared across neighbouring
# clumps gives a travelling wave. The faster curl depends on the blade.
STEM_CODE = """
float h = saturate((Local.z - Profile.x) * Profile.y);
float soil = saturate(Dry + (.31 * Traits.z - .136) + .18 * h - .29 * Traits.x);
return float3(h, soil, saturate(Traits.x));
"""
# Ground pressure at the four thrust footprints, or the two soles and
# their fading impressions. Positions and falloff radii are in cm here.
# Keep the moving high/low origin separate until in translated world space.
PRESSURE_CODE = """
struct FStemPressure
{
    float4 Sample(float3 at, float3 up, float4 site, float inverseRadius, float vertical)
    {
        float3 delta = at - site.xyz;
        float above = dot(up,delta);
        float3 reach = (delta - up*above)*inverseRadius;
        float distance2 = dot(reach,reach);
        float edge = saturate(1.-distance2);
        float push = site.w*edge*edge*(1.-smoothstep(vertical*.56,vertical,abs(above)));
        // A stagnation point at the centre, followed by a strong
        // radial current that decays smoothly at the edge.
        float3 flow = reach * (push*rsqrt(.042+distance2));
        return float4(flow,push);
    }

    // Horizontal coordinates in the ship frame, cm. The rounded
    // tread rectangle has a diffuse margin for leaves on the edge.
    float Contact(float3 root, float4 site, float halfX, float halfY)
    {
        float3 d = root-site.xyz;
        float x = max(0.,abs(d.x)-halfX+7.);
        float y = max(0.,abs(d.y)-halfY+7.);
        return site.w * (1.-smoothstep(49.,961.,x*x+y*y))
                      * (1.-smoothstep(18.,47.,abs(d.z)));
    }

    float Ramp(float3 root, float4 toe)
    {
        // Walkable ramp rises forward, releasing the taller blades
        // as the clearance grows away from the lip.
        float3 d = root-toe.xyz;
        float edge = 1.-smoothstep(97.,120.,abs(d.y));
        float rise = smoothstep(-24.,-2.,d.x)*(1.-smoothstep(5.,131.,d.x));
        return toe.w * edge * rise * (1.-smoothstep(18.,47.,abs(d.z)));
    }

    float3 Displace(float4 pressure, float3 up, float3 bias, float stem, float h, float leg)
    {
        float force = saturate(pressure.w);
        float3 response = pressure.xyz + bias*force*.21;
        float response2 = dot(response,response);
        float3 direction = response * rsqrt(.023+response2);
        float sine = saturate(sqrt(response2)*1.33) * (.78+.12*leg) * h;
        // Rotate the free length instead of scaling a clump or moving
        // the roots. In the downflow near a jet the stalk also buckles.
        float drop = max(1.-sqrt(max(.001,1.-sine*sine)),force*h*(.39+.16*leg));
        return stem * (direction*sine - up*drop);
    }
};
FStemPressure StemPressure;
"""

BREEZE_CODE = PRESSURE_CODE + """
float h = saturate((Local.z - Profile.x) * Profile.y);
float phase = Traits.y;
float speed = max(.01,length(Breeze));
float drive = speed/(speed+7.);
float pulse = .55 + .32*sin(Clock*2.18-phase) + .13*sin(Clock*3.27-2.*phase);
float ripple = .14*sin(Clock*6.03 + 6.283*Traits.z + .079*Local.x + .042*Local.y - phase);
float reach = min(21.,max(0.,Local.z-Profile.x)*Profile.z);
float bend = reach*h*(.36+.64*h) * (1.-.48*Traits.x) * drive * (pulse+ripple);
float3 wind = Breeze*(bend/speed);
[branch] if (abs(PressHigh.w) > 1. && h > .001)
{
    float3 anchor = (PressHigh.xyz + PrimaryView.PreViewTranslation.High)
                  + (PressLow.xyz + PrimaryView.PreViewTranslation.Low);
    float3 relative = GetTranslatedWorldPosition(Parameters) - anchor;
    [branch] if (dot(relative,relative) < PressLow.w*PressLow.w)
    {
        float3 up = PressUp.xyz;
        float invRadius = rcp(abs(PressHigh.w));
        float ceiling = PressUp.w;
        float4 f = StemPressure.Sample(relative,up,PressA,invRadius,ceiling)
                 + StemPressure.Sample(relative,up,PressB,invRadius,ceiling)
                 + StemPressure.Sample(relative,up,PressC,invRadius,ceiling)
                 + StemPressure.Sample(relative,up,PressD,invRadius,ceiling);
        float leg = PressHigh.w < 0. ? 1. : 0.;
        float3 bias = (Breeze - dot(up,Breeze)*up) / speed;
        float stem = min(77.,max(0.,Local.z-Profile.x)*length(GetInstanceToWorldDF(Parameters).M[2].xyz));
        float3 response = StemPressure.Displace(f,up,bias,stem,h,leg);
        wind = wind*(1.-.77*saturate(f.w)) + response;
    }
}
[branch] if (LandingHigh.w > 1. && h > .001)
{
    float3 centre = (LandingHigh.xyz + PrimaryView.PreViewTranslation.High)
                  + (LandingLow.xyz + PrimaryView.PreViewTranslation.Low);
    float3 delta = GetTranslatedWorldPosition(Parameters) - centre;
    [branch] if (dot(delta,delta) < LandingHigh.w*LandingHigh.w)
    {
        float3 axis = GetInstanceToWorldDF(Parameters).M[2].xyz;
        float3 stalk = max(0.,Local.z-Profile.x)*axis;
        float3 foot = delta-stalk;
        float3 root = float3(dot(foot,LandingX.xyz),dot(foot,cross(LandingUp.xyz,LandingX.xyz)),dot(foot,LandingUp.xyz));
        float load = max(StemPressure.Contact(root,LandingA,46.*LandingX.w,37.*LandingX.w),
                         StemPressure.Contact(root,LandingB,46.,37.));
        load = max(load,StemPressure.Contact(root,LandingC,46.,37.));
        load = max(load,StemPressure.Ramp(root,LandingToe));
        wind = lerp(wind,-.962*stalk,load);
    }
}
return wind;
"""
LEAF_CODE = """
float h = saturate(Life.x);
float shade = saturate(Life.z);
// Between the blades of the scan's picture the open sky is painted black. In its small versions, a few dozen metres off, that black ran into the
// blades: the grass lost all the light of the sky and stood as a dark patch round the walker. No blade is really shaded below this.
float open = max(Packed.r,.80);
float film = saturate(SurfaceWater.x);
float dry = Life.y * (1.-.28*film);
float browning = dry*dry;
float root = smoothstep(.015,.66,h);
float occlusion = lerp(.30,1.,root) * (1.-.33*shade) * lerp(.72,1.,open);
float3 living = Albedo * Chlorophyll;
float pigment = dot(living,float3(.26,.64,.10));
float3 sap = lerp(float3(.85,.975,1.09),float3(1.26,.96,.67),dry);
// Straw is much paler than the green leaf it was: with its water and its green gone nothing in it takes up light.
float3 leaf = lerp(living*sap,pigment*lerp(float3(1.4,.955,.486),float3(3.05,2.42,1.22),smoothstep(.35,.85,dry)),browning*.80);
leaf = lerp(leaf,leaf*float3(.78,.93,.82),film)*occlusion;
// The tips catch frost first. Keep veins and the darker underside visible.
float ice = saturate(SurfaceWater.y) * smoothstep(.37,.89,h) * (.48+.45*open);
leaf = lerp(leaf,float3(.52,.60,.64)*(.77+min(.28,pigment)),ice);
// The leaf atlas packs linear transmittance into B. Keep the original
// dry-to-live ratio, root and ice response without tinting the front.
Diffusion = leaf * saturate(Packed.b) * lerp(1.,.14/.27,dry) * (.64+.36*root) * (1.-.72*ice);
Gloss = lerp(clamp(.12+.86*Packed.g,.39,.87),.305,.74*film*root);
Gloss = lerp(Gloss,.78,ice);
Ambient = saturate(open * (.49+.51*root));
return leaf;
"""


PRESSURE_PINS = ("PressHigh", "PressLow", "PressUp", "PressA", "PressB", "PressC", "PressD",
                 "LandingHigh", "LandingLow", "LandingUp", "LandingX", "LandingA", "LandingB", "LandingC", "LandingToe")


def pressure_inputs(material):
    import unreal
    from build_content import ASSETS, TOOLS, expr

    folder = "/Game/Planet/Weather"
    name = "MPC_GroundPressure"
    ASSETS.make_directory(folder)
    path = f"{folder}/{name}"
    collection = (ASSETS.load_asset(path) if ASSETS.does_asset_exist(path)
                  else TOOLS.create_asset(name, folder, unreal.MaterialParameterCollection,
                                          unreal.MaterialParameterCollectionFactoryNew()))
    if not collection:
        raise RuntimeError(f"Could not build {path}")
    vectors = list(collection.get_editor_property("vector_parameters"))
    existing = {str(param.get_editor_property("parameter_name")) for param in vectors}
    for key in PRESSURE_PINS:
        if key not in existing:
            param = unreal.CollectionVectorParameter()
            param.set_editor_property("parameter_name", key)
            param.set_editor_property("default_value", unreal.LinearColor(0., 0., 0., 0.))
            vectors.append(param)
    if not set(PRESSURE_PINS) <= existing:
        collection.set_editor_property("vector_parameters", vectors)
        if not ASSETS.save_loaded_asset(collection, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save {path}")
    pins = []
    for index, key in enumerate(PRESSURE_PINS):
        node = expr(material, unreal.MaterialExpressionCollectionParameter, -1690, 1000 + index*136)
        node.set_editor_property("collection", collection)
        node.set_editor_property("parameter_name", key)
        pins.append((key, node, ""))
    return pins


def build():
    import unreal
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import plant_maps
    from build_precipitation import water_node
    from build_content import (ASSETS, EDIT, TOOLS, connect, connect_property, custom_node, expr,
                               finish, material_asset)
    kind = unreal.CustomMaterialOutputType
    props = unreal.MaterialProperty
    sample = unreal.MaterialSamplerType
    ASSETS.make_directory(ROOT)

    maps = (("BaseColorMap", "BC", sample.SAMPLERTYPE_COLOR),
            ("NormalMap", "N", sample.SAMPLERTYPE_NORMAL),
            ("ORMMap", "ORM", sample.SAMPLERTYPE_MASKS))
    scans = {}
    verified = {row["texture"]: row for row in plant_maps.records().values()}
    for name in PLANTS:
        prefix = f"{SCANS}/{name}"
        mesh = ASSETS.load_asset(f"{prefix}/SM_MS_{name}")
        textures = [ASSETS.load_asset(f"{prefix}/Textures/T_{name}_{suffix}") for _, suffix, _ in maps]
        if mesh is None or not all(textures):
            raise RuntimeError(f"Missing scan inputs for {name}")
        normal, packed = textures[1:]
        row = verified.get(plant_maps.package(normal))
        if not row:
            raise RuntimeError(f"Unverified plant maps for {name}")
        plant_maps.validate_pair(unreal, row, normal, packed)
        bounds = mesh.get_bounds()
        z0 = max(0., bounds.origin.z - bounds.box_extent.z)
        height = max(5., bounds.origin.z + bounds.box_extent.z - z0)
        scans[name] = (textures, z0, height)

    mat, path = material_asset(ROOT, "M_Groundcover")
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("used_with_nanite", True)
    EDIT.set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)

    def vector(label, rgb, y):
        param = expr(mat, unreal.MaterialExpressionVectorParameter, -1620, y)
        param.set_editor_property("parameter_name", label)
        param.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.))
        return param

    local = expr(mat, unreal.MaterialExpressionPreSkinnedPosition, -1620, 40)
    profile = vector("Profile", (0., .02, .18), 155)
    breeze = vector("Breeze", (2., 1., 0.), 555)
    pigment = vector("Chlorophyll", (.57, .61, .675), -440)
    clock = expr(mat, unreal.MaterialExpressionTime, -1620, 728)
    traits = expr(mat, unreal.MaterialExpressionPerInstanceCustomData3Vector, -1620, 310)
    traits.set_editor_property("data_index", 1)
    dryness = expr(mat, unreal.MaterialExpressionPerInstanceCustomData, -1620, -72)
    dryness.set_editor_property("data_index", 0)
    common = [("Local", local, ""), ("Profile", profile, "RGB"), ("Traits", traits, "")]
    stem = custom_node(mat, STEM_CODE, kind.CMOT_FLOAT3, common+[("Dry", dryness, "")], -1170, 130)
    carry = expr(mat, unreal.MaterialExpressionVertexInterpolator, -861, 120)
    connect(stem, "", carry, "VS")
    motion = custom_node(mat, BREEZE_CODE, kind.CMOT_FLOAT3,
                         common+[("Clock", clock, ""), ("Breeze", breeze, "RGB")]+pressure_inputs(mat), -1040, 547)
    connect_property(motion, "", props.MP_WORLD_POSITION_OFFSET)
    inputs = []
    defaults = next(iter(scans.values()))[0]
    for i, (label, _, sampler) in enumerate(maps):
        node = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1120, -838+i*271)
        node.set_editor_property("parameter_name", label)
        node.set_editor_property("texture", defaults[i])
        node.set_editor_property("sampler_type", sampler)
        inputs.append(node)
    leaf = custom_node(mat, LEAF_CODE, kind.CMOT_FLOAT3,
                       [("Albedo", inputs[0], "RGB"), ("Packed", inputs[2], "RGB"),
                        ("Life", carry, ""), ("Chlorophyll", pigment, "RGB"),
                        ("SurfaceWater", water_node(mat, 270), "")], -404, -152,
                       extra_outputs=(("Diffusion",kind.CMOT_FLOAT3),("Gloss",kind.CMOT_FLOAT1),
                                      ("Ambient",kind.CMOT_FLOAT1)))
    for pin, prop in [("",props.MP_BASE_COLOR),("Gloss",props.MP_ROUGHNESS),
                      ("Diffusion",props.MP_SUBSURFACE_COLOR),("Ambient",props.MP_AMBIENT_OCCLUSION)]:
        connect_property(leaf, pin, prop)
    connect_property(inputs[1], "RGB", props.MP_NORMAL)
    finish(mat, path)
    for name, (textures,z0,height) in scans.items():
        key = "MI_MS_"+name
        asset = f"{ROOT}/{key}"
        inst = (ASSETS.load_asset(asset) if ASSETS.does_asset_exist(asset) else
                TOOLS.create_asset(key, ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()))
        EDIT.set_material_instance_parent(inst, mat)
        rgb, bend = PLANTS[name]
        for (label, _, _), tex in zip(maps, textures):
            EDIT.set_material_instance_texture_parameter_value(inst, label, tex)
        EDIT.set_material_instance_vector_parameter_value(inst, "Chlorophyll", unreal.LinearColor(*rgb,1.))
        EDIT.set_material_instance_vector_parameter_value(inst, "Profile", unreal.LinearColor(z0,1./height,bend,1.))
        EDIT.update_material_instance(inst)
        if not ASSETS.save_loaded_asset(inst, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save {asset}")
        unreal.log(f"[Groundcover] {key} root {z0:.1f} cm height {height:.1f} cm")
    unreal.log(f"[Groundcover] saved {len(scans)} understory materials")


if __name__ == "__main__":
    build()
