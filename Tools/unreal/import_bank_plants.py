"""Import the original bank flora with a shared, wind-responsive foliage master."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
SRC = HERE.parents[1] / "SourceAssets/generated/riparian_reeds"
TARGET = "/Game/Planet/Growth"

# Each curved leaf or seed head selects one scan swatch for both
# sides. Keep UV derivatives valid when the face orientation changes.
REED_UV = """
// Custom node, float2. Key = UV0, Variation = vertex RGB, Lane = vertex A.
// Positive V follows the blade towards the tip. All app-side meshes use
// the original tissue codes so a missing colour import has a safe fallback.
float code = floor(Key.x*8.);
float across = saturate((frac(Key.x*8.)-.051)/.898);
float along = saturate((Key.y-.017)/.966);
float swatch = min(floor(saturate(Lane)*16.),15.);
float3 tone = Variation;
if (Lane<.01 || Lane>.99)
{
    swatch = code==0. ? 0. : code==1. ? 3. : code==2. ? 7. : code==3. ? 8. :
             code==4. ? 12. : code==5. ? 14. : code==6. ? 15. : 11.;
    tone = .5.xxx;
}
// Use different portions of the tissue even on adjacent leaves sharing
// a lane. Never reverse growth direction. Preserve the round seam.
if (tone.r<.5) across = 1.-across;
along = lerp(.096*tone.g,1.-.113*tone.b,along);
return float2(128.*swatch+16.5+95.*across,16.5+2015.*along)/2048.;
"""

REED_CODE = """
// Custom node, float3 result = base colour. NormalTS is the decoded
// tangent-space vector from SAMPLERTYPE_NORMAL. Side = TwoSidedSign.
// Additional outputs Diffusion(float3), Gloss(float AMOUNT OF ROUGHNESS),
// Ambient(float), DetailNormal(float3), Specular(float).
float slot = floor(Key.x*8.);
float across = saturate((frac(Key.x*8.)-.051)/.898);
float along = saturate((Key.y-.017)/.966);
float3 tone = (Lane<.01 || Lane>.99) ? .5.xxx : Variation;
float seed = (slot==5. || slot==6.) ? 1. : 0.;
float stem = (slot==4.) ? 1. : 0.;
float lamina = 1.-max(seed,stem);
float back = saturate(.5-.5*Side)*lamina;
float foot = smoothstep(.012,.31,Life.x);
float base = smoothstep(.022,.44,along);
float shade = saturate(Life.z);
float wet = saturate(SurfaceWater.x);
float ice = saturate(SurfaceWater.y)*smoothstep(.27,.93,along);
float dry = saturate(.63*Life.y+.14*shade+.16*along+.18*(tone.b-.5)-.12*wet);
// Narrow blades can cover less than one pixel. Protect the finest mips
// from neighbouring tissue colours with a per-slot average after the
// footprint exceeds the 16 texel border. There is no visibility change.
float footprint = max(95.*fwidth(across),2015.*fwidth(along));
float coarse = smoothstep(20.,81.,footprint);
float3 centre = float3(.152,.188,.029);
if (slot==1.) centre = float3(.145,.193,.030);
if (slot==2.) centre = float3(.291,.234,.058);
if (slot==3.) centre = float3(.361,.262,.085);
if (slot==4.) centre = float3(.238,.254,.048);
if (slot==5.) centre = float3(.106,.035,.011);
if (slot==6.) centre = float3(.370,.211,.057);
if (slot==7.) centre = float3(.445,.288,.108);
float3 scan = lerp(Albedo,centre,coarse);
float rough = lerp(Response.r,lerp(.632,.816,seed),coarse);
float transmit = lerp(Response.g,.033,coarse);
float relief = lerp(Response.b,.5,coarse);
float3 leaf = scan*float3(.585,.774,.845);
if (slot==1.) leaf *= float3(.78,.88,1.17);
if (slot==2.) leaf *= float3(.84,.91,.87);
if (slot==3. || slot==7.) leaf *= float3(1.08,.87,.84);
if (slot==4.) leaf *= float3(.89,.98,.91);
float lightness = dot(leaf,float3(.24,.68,.08));
float3 straw = lightness*float3(1.56,1.02,.48);
float edge = smoothstep(.396,.494,abs(across-.5))*lamina;
float tip = smoothstep(.70+.17*tone.g,.994,along)*lamina;
leaf = lerp(leaf,straw,saturate(.37*dry*dry+.11*edge*dry+.56*dry*tip));
leaf *= lerp(float3(1.,1.,1.),float3(1.16,1.07,1.21),back);
leaf *= (1.-.11*wet)*(.72+.28*foot)*(.79+.21*base);
float3 velvet = scan*(.92+.11*along+.12*(relief-.5))*(1.-.17*wet);
float3 tissue = lerp(leaf,velvet,seed);
tissue *= (.91+.18*tone.g)*(1.-.17*shade);
tissue *= 1.+float3(.10,-.015,-.08)*(tone.r-.5);
tissue = lerp(tissue,float3(.48,.55,.62)*(.81+.32*relief),ice*.74);
float scatter = lerp(.26+.32*sqrt(saturate(transmit))+.08*back,.034,seed);
Diffusion = tissue*scatter*(.68+.32*foot)*(1.-.71*ice);
Gloss = clamp(rough+.028*back+.038*dry+.018*(.5-relief)
             -wet*lerp(.153,.073,seed)+ice*.09,.4,.94);
Ambient = saturate((.59+.41*foot)*(.925+.12*relief));
Specular = lerp(.30,.21,seed)+wet*.085-ice*.04;
// UE's two-sided material path handles normal reversal. Only undo the
// deliberate in-lane U mirror and soften microtexture on wet tissue.
float2 xy = NormalTS.xy;
if (tone.r<.5) xy.x = -xy.x;
xy *= lerp(.91,1.13,seed)*(1.-.26*wet)*(1.-.32*ice)*(1.-coarse);
DetailNormal = normalize(float3(xy,sqrt(saturate(1.-dot(xy,xy)))));
return saturate(tissue);
"""


def growth_material(ue, title, pixel, posture, maps=(), tissue=None, still=False):
    from build_precipitation import water_node
    from build_content import EDIT, connect, connect_property, custom_node, expr, finish, material_asset
    from build_groundcover import BREEZE_CODE, STEM_CODE, pressure_inputs
    mat, path = material_asset(TARGET, title)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("used_with_nanite", True)
    EDIT.set_base_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    kind = ue.CustomMaterialOutputType
    props = ue.MaterialProperty

    def vector(label, rgb, y):
        param = expr(mat, ue.MaterialExpressionVectorParameter, -1620, y)
        param.set_editor_property("parameter_name", label)
        param.set_editor_property("default_value", ue.LinearColor(*rgb, 1.))
        return param

    coord = expr(mat, ue.MaterialExpressionTextureCoordinate, -808, -277)
    local = expr(mat, ue.MaterialExpressionPreSkinnedPosition, -1620, 40)
    profile = vector("Profile", posture, 155)
    breeze = vector("Breeze", (2., 1., 0.), 555)
    clock = expr(mat, ue.MaterialExpressionTime, -1620, 728)
    traits = expr(mat, ue.MaterialExpressionPerInstanceCustomData3Vector, -1620, 310)
    traits.set_editor_property("data_index", 1)
    dryness = expr(mat, ue.MaterialExpressionPerInstanceCustomData, -1620, -72)
    dryness.set_editor_property("data_index", 0)
    common = [("Local", local, ""), ("Profile", profile, "RGB"), ("Traits", traits, "")]
    stem = custom_node(mat, STEM_CODE, kind.CMOT_FLOAT3, common+[("Dry", dryness, "")], -1170, 130)
    carry = expr(mat, ue.MaterialExpressionVertexInterpolator, -861, 120)
    connect(stem, "", carry, "VS")
    motion = custom_node(mat, BREEZE_CODE, kind.CMOT_FLOAT3,
                         common+[("Clock", clock, ""), ("Breeze", breeze, "RGB")]+pressure_inputs(mat), -1040, 547)
    if not still:  # (what lies on the ground does not sway)
        connect_property(motion, "", props.MP_WORLD_POSITION_OFFSET)
    inputs = [("Key", coord, ""), ("Life", carry, ""), ("SurfaceWater", water_node(mat, 270), "")]
    for i, (pin, texture) in enumerate(maps):
        node = expr(mat, ue.MaterialExpressionTextureObject, -824, -560-244*i)
        node.set_editor_property("texture", texture)
        node.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_COLOR)
        inputs.append((pin, node, ""))
    outputs = [("Diffusion", kind.CMOT_FLOAT3), ("Gloss", kind.CMOT_FLOAT1), ("Ambient", kind.CMOT_FLOAT1)]
    bindings = [("", props.MP_BASE_COLOR), ("Gloss", props.MP_ROUGHNESS),
                ("Diffusion", props.MP_SUBSURFACE_COLOR), ("Ambient", props.MP_AMBIENT_OCCLUSION)]
    if tissue:
        from build_content import texture_sample
        mat.set_editor_property("tangent_space_normal", True)
        vertex = expr(mat, ue.MaterialExpressionVertexColor, -1500, -580)
        variation = [("Variation", vertex, ""), ("Lane", vertex, "A")]
        uv = custom_node(mat, REED_UV, kind.CMOT_FLOAT2, [("Key", coord, "")] + variation, -1190, -580)
        inputs += variation
        inputs.append(("Side", expr(mat, ue.MaterialExpressionTwoSidedSign, -776, -1190), ""))
        for i, (pin, tag, mode) in enumerate((("Albedo", "D", "color"), ("NormalTS", "N", "normal"),
                                              ("Response", "RT", "data"))):
            sample = texture_sample(mat, tissue[tag], mode, -500-i*240)
            connect(uv, "", sample, "UVs")
            inputs.append((pin, sample, "RGB"))
        outputs.extend((("DetailNormal", kind.CMOT_FLOAT3), ("Specular", kind.CMOT_FLOAT1)))
        bindings.extend((("DetailNormal", props.MP_NORMAL), ("Specular", props.MP_SPECULAR)))
    leaf = custom_node(mat, pixel, kind.CMOT_FLOAT3, inputs, -404, -152, extra_outputs=outputs)
    for pin, prop in bindings:
        connect_property(leaf, pin, prop)
    return finish(mat, path)


def material(ue):
    from import_downloaded_megascans import import_scan_texture
    maps = {}
    for tag, kind in (("D","color"), ("N","normal"), ("RT","masks")):
        name = "T_Reeds_" + tag
        tex = import_scan_texture(SRC/"maps"/(name+".png"), TARGET, name, kind, 0)
        if (tex.get_path_name().split(".")[0] != TARGET+"/"+name
                or (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) != (2048,2048)
                or tex.get_editor_property("srgb") != (tag == "D")
                or (tag == "N" and tex.get_editor_property("flip_green_channel"))):
            raise RuntimeError("Unusable reed map " + name)
        maps[tag] = tex
    return growth_material(ue, "M_Reeds", REED_CODE, (0., .0092, .145), tissue=maps)


def import_growth(ue, parent, source, label):
    import import_v7_articulated_ships as kit
    from build_content import without_distance_field, import_mesh, move_asset
    assets = ue.EditorAssetLibrary
    if "--material-only" in sys.argv:
        return
    records = json.loads((source/"manifest.json").read_text(encoding="utf-8"))
    for record in records:
        tag = record["item"]
        asset = TARGET+"/SM_"+tag
        mesh = import_mesh(str(source/(tag+".glb")), TARGET+"/_Staging")
        if len(mesh.get_editor_property("static_materials")) != 1:
            raise ValueError(f"{tag} needs one material slot")
        mesh.set_material(0, parent)
        kit._strip_all_mesh_collision(mesh)
        without_distance_field(mesh)
        if label == "Reeds":
            from import_arden_grass_patches import configure
            configure(ue, mesh, parent)
            from build_content import exact_fallback
            exact_fallback(mesh)
            if abs(mesh.get_num_triangles(0) - record["triangles"]) > .01*record["triangles"]:
                raise ValueError(tag + " lost triangles on import")
        else:
            kit.imk._configure_nanite_mesh(mesh, fallback_pct=.55)
        box = mesh.get_bounding_box()
        size = [getattr(box.max,a)-getattr(box.min,a) for a in "xyz"]
        if any(abs(dim-ref) > 1. for dim,ref in zip(size,record["size_cm"])):
            raise ValueError(f"{tag} scaled or rotated on import, got {size} cm")
        if abs(box.min.z-record["bottom_cm"]) > 1.:
            raise ValueError(f"{tag} root moved")
        move_asset(mesh, asset)
        if not assets.save_loaded_asset(mesh, only_if_is_dirty=False):
            raise RuntimeError(asset)
        ue.log(f"[{label}] {tag} {[round(v,1) for v in size]} cm")
    ue.log(f"[{label}] validated {len(records)} meshes")


def prepare_reeds(ue):
    """Check all existing guides and new atlas files before modifying the material."""
    import hashlib
    from pbr_snapshot import snapshot
    files = json.loads((SRC / "maps/manifest.json").read_text())["files"]
    assets = ue.EditorAssetLibrary
    packages = [TARGET+"/M_Reeds"]
    for tag in ("D","N","RT"):
        name = "T_Reeds_"+tag
        path = SRC / "maps" / (name+".png")
        if hashlib.sha256(path.read_bytes()).hexdigest() != files[path.name]:
            raise ValueError("Stale reed texture " + name)
        packages.append(TARGET + "/" + name)
    names = {r["item"] for r in json.loads((SRC/"clean/manifest.json").read_text())}
    if names != {"rush_01","rush_02","sedge_01","sedge_02","sedge_03"}:
        raise ValueError("Unexpected bank geometry")
    for name in sorted(names):
        if not (SRC/"clean"/(name+".glb")).is_file():
            raise FileNotFoundError(name)
        if "--material-only" not in sys.argv:
            packages.append(TARGET+"/SM_"+name)
    existing = [p for p in packages if assets.does_asset_exist(p)]
    if existing:
        snapshot(Path(ue.Paths.project_content_dir()), Path(ue.Paths.project_saved_dir()), existing, "reed_scans")


def main():
    import unreal as ue
    ue.EditorAssetLibrary.make_directory(TARGET)
    prepare_reeds(ue)
    import_growth(ue, material(ue), SRC/"clean", "Reeds")


if __name__ == "__main__":
    main()
