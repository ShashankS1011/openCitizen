"""Tier 0 UE5 Location Master Materials & Planet-Aware Biome Weathering Builder.

Creates Metal-SM5-safe (<= 4 texture samplers per material) master materials and default
material instances in /Game/Locations/Shared/:
  - /Game/Locations/Shared/M_LocMaster       (4 samplers: Col, Nor, ORM, Emi)
  - /Game/Locations/Shared/M_LocCurtainGlass (4 samplers: Col, Nor, ORM, Emi)
  - /Game/Locations/Shared/M_LocEmissive     (1 sampler:  optional Emi mask)

Planet-aware weathering parameters on M_LocMaster:
  - SnowAmount  : World-up snow accumulation on roofs, ledges & plazas (Vesper / New Babbage)
  - DustAmount  : Windblown terracotta dust (Kharis) or volcanic ash (Cinder)
  - DustColor   : Linear RGB color of accumulated dust / ash
  - Wetness     : Rain darkening & puddle specular gloss (Pelagos / Arden)
  - WorldUp     : Local surface up-vector (default +Z; set per-site on spherical planets)
  - UseRadialUp : Set 1.0 to compute up = normalize(WorldPosition) on origin-centered planets

Usage (inside Unreal Editor Python):
  import location_materials
  location_materials.build_all()
"""

import os

try:
    import unreal
except ImportError:
    unreal = None

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
TEX_SOURCE_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "location_textures")

SHARED_FOLDER = "/Game/Locations/Shared"
TEX_FOLDER = f"{SHARED_FOLDER}/Textures"
MI_FOLDER = f"{SHARED_FOLDER}/Instances"

# Explicit Metal-SM5 sampler budget verification (limit: <= 4 per material)
MATERIAL_SAMPLER_BUDGET = {
    f"{SHARED_FOLDER}/M_LocMaster": 4,
    f"{SHARED_FOLDER}/M_LocCurtainGlass": 4,
    f"{SHARED_FOLDER}/M_LocEmissive": 1,
}

LOCATION_TEXTURE_SETS = {
    "loc_concrete_deck":    {"prefix": "T_LocConcreteDeck",    "emissive": False, "uv_scale": 1.0},
    "loc_industrial_steel": {"prefix": "T_LocIndustrialSteel", "emissive": False, "uv_scale": 1.0},
    "loc_white_cladding":   {"prefix": "T_LocWhiteCladding",   "emissive": False, "uv_scale": 1.0},
    "loc_curtain_glass":    {"prefix": "T_LocCurtainGlass",    "emissive": True,  "uv_scale": 0.125},
    "loc_trim_arch":        {"prefix": "T_LocTrimArch",        "emissive": True,  "uv_scale": 1.0},
    "loc_interior_finish":  {"prefix": "T_LocInteriorFinish",  "emissive": False, "uv_scale": 1.0},
}


# ----------------------------------------------------------------------------------------------
# HLSL Custom Node Shaders (Metal SM5 & LWC safe, strictly <= 4 Texture2DSample calls)
# ----------------------------------------------------------------------------------------------

LOC_MASTER_HLSL = r"""
struct FLocNoise
{
    float Hash(float2 p)
    {
        p = frac(p * float2(0.1031, 0.1030));
        p += dot(p, p.yx + 33.33);
        return frac((p.x + p.y) * p.x);
    }
    float Noise(float2 p)
    {
        float2 i = floor(p);
        float2 f = frac(p);
        f = f * f * (3.0 - 2.0 * f);
        return lerp(
            lerp(Hash(i), Hash(i + float2(1.0, 0.0)), f.x),
            lerp(Hash(i + float2(0.0, 1.0)), Hash(i + float2(1.0, 1.0)), f.x),
            f.y
        );
    }
    float Fbm(float2 p)
    {
        return Noise(p) * 0.52 + Noise(p * 2.07 + 11.3) * 0.30 + Noise(p * 4.31 + 5.7) * 0.18;
    }
};

FLocNoise N;

// LWC-safe world-space breakup coordinates (wrapped cleanly before noise evaluation).
float2 wMacro = frac(WP.xy * 0.00028 + float2(WP.z * 0.00017, -WP.z * 0.00013)) * 22.0;
float2 wDetail = frac(WP.xy * 0.0019 + float2(WP.z * 0.0011, WP.z * 0.0007)) * 18.0;
float macroCloud = N.Fbm(wMacro);
float driftNoise = N.Fbm(wDetail + float2(macroCloud * 1.4, -macroCloud * 0.9));
float fineNoise = N.Noise(UV * 11.0 + float2(InstRand * 7.3, InstRand * 13.1));

// 4 texture samplers total: TCol, TNor, TORM (R=AO, G=Roughness, B=Metallic), TEmi.
float2 tuv = UV * UVScale;
float3 colTex = Texture2DSample(TCol, TColSampler, tuv).rgb;
float3 ormTex = Texture2DSample(TORM, TORMSampler, tuv).rgb;
float2 norXY = (Texture2DSample(TNor, TNorSampler, tuv).rg * 2.0 - 1.0) * NormalStrength;
float3 emiTex = Texture2DSample(TEmi, TEmiSampler, tuv).rgb;

// Base color with subtle per-instance variation and optional accent blend (driven by Wear.b or AccentBlend).
float instVar = 0.94 + 0.12 * InstRand;
float accentMask = saturate(AccentBlend + Wear.b * AccentBlend);
float3 tint = lerp(PrimaryTint.rgb, AccentTint.rgb, accentMask);
float3 baseCol = colTex * tint * instVar * (0.91 + 0.18 * macroCloud);

// Vertex wear (R = exposed convex edges, G = crevice occlusion) + procedural grime & edge chipping.
float edgeMask = saturate(pow(saturate(Wear.r), 1.8) * (0.55 + 0.70 * fineNoise) * EdgeWear * 1.45);
float crevice = saturate(pow(saturate(Wear.g), 1.6) * 0.75 + (1.0 - ormTex.r) * 0.55);
float grimeMask = saturate(crevice * (0.45 + 0.80 * driftNoise) * Grime * 1.35);

// Apply grime darkening and metallic edge wear highlights.
baseCol = lerp(baseCol, baseCol * 0.36 + float3(0.015, 0.013, 0.011), grimeMask * 0.65);
baseCol = lerp(baseCol, float3(0.56, 0.58, 0.62), edgeMask * 0.72);

float baseAO = clamp(ormTex.r * lerp(1.0, 0.58, grimeMask), 0.18, 1.0);
float baseRough = saturate(ormTex.g * RoughnessScale + grimeMask * 0.24 - edgeMask * 0.22 + (fineNoise - 0.5) * 0.07);
float baseMetal = saturate(lerp(ormTex.b * MetallicScale, 0.95, edgeMask * 0.75) * (1.0 - grimeMask * 0.45));
float3 baseNor = normalize(float3(norXY.x, norXY.y, sqrt(saturate(1.0 - dot(norXY, norXY)))));

// Planet-aware up direction: radial planet normal when UseRadialUp > 0.5, else WorldUp parameter.
float wpLen = max(length(WP), 1.0);
float3 upDir = (UseRadialUp > 0.5) ? (WP / wpLen) : normalize(WorldUp.xyz + float3(0.0, 0.0, 1e-5));
float upDot = saturate(dot(normalize(VNorm), upDir));

// 1) Wetness (Pelagos / Arden): darkens porous surfaces, forms glossy puddles on upward decks.
float wetAmt = saturate(Wetness);
float puddleMask = smoothstep(0.68, 0.94, upDot) * smoothstep(0.32, 0.72, driftNoise) * wetAmt;
float dampMask = saturate(wetAmt * (0.55 + 0.45 * upDot));
baseCol *= lerp(1.0, 0.58, dampMask * (1.0 - baseMetal * 0.6));
baseRough = lerp(baseRough, 0.22, dampMask * 0.55);
baseRough = lerp(baseRough, 0.06, puddleMask * 0.88);
baseNor = normalize(lerp(baseNor, float3(0.0, 0.0, 1.0), puddleMask * 0.82));

// 2) Windblown Dust / Volcanic Ash (Kharis / Cinder): collects on upward ledges and crevices.
float dustAmt = saturate(DustAmount);
float dustSlope = smoothstep(0.30, 0.88, upDot + (driftNoise - 0.5) * 0.35);
float dustMask = saturate((dustSlope * 0.78 + crevice * 0.42) * dustAmt * (0.65 + 0.55 * macroCloud));
baseCol = lerp(baseCol, DustColor.rgb * (0.85 + 0.30 * driftNoise), dustMask * 0.85);
baseRough = lerp(baseRough, 0.88, dustMask * 0.80);
baseMetal = lerp(baseMetal, 0.02, dustMask * 0.85);
baseNor = normalize(lerp(baseNor, float3(0.0, 0.0, 1.0), dustMask * 0.35));

// 3) World-Up Snow Accumulation (Vesper / New Babbage): crisp drifted snow on roofs, parapets & plazas.
float snowAmt = saturate(SnowAmount);
float snowThreshold = lerp(0.95, 0.38, snowAmt);
float snowMask = smoothstep(snowThreshold - 0.14, snowThreshold + 0.12, upDot + (driftNoise - 0.48) * 0.28) * smoothstep(0.0, 0.12, snowAmt);
float3 snowCol = float3(0.84, 0.88, 0.94) * (0.93 + 0.10 * driftNoise);
baseCol = lerp(baseCol, snowCol, snowMask);
baseRough = lerp(baseRough, 0.42 + 0.14 * fineNoise, snowMask);
baseMetal = lerp(baseMetal, 0.0, snowMask);
baseAO = lerp(baseAO, 0.92, snowMask * 0.65);
baseNor = normalize(lerp(baseNor, float3(0.0, 0.0, 1.0), snowMask * 0.72));

// Emissive output (zero unless EmissiveStrength > 0, e.g. trim lightstrips & thermal radiators).
Emissive = emiTex * EmissiveTint.rgb * EmissiveStrength * (1.0 - snowMask * 0.65);
Metallic = baseMetal;
Roughness = baseRough;
Normal = baseNor;
AO = baseAO;
return baseCol;
"""


LOC_CURTAIN_GLASS_HLSL = r"""
// 4 texture samplers total: TCol, TNor, TORM, TEmi.
float2 tuv = UV * UVScale;
float3 colTex = Texture2DSample(TCol, TColSampler, tuv).rgb;
float3 ormTex = Texture2DSample(TORM, TORMSampler, tuv).rgb;
float2 norXY = (Texture2DSample(TNor, TNorSampler, tuv).rg * 2.0 - 1.0) * NormalStrength;
float3 emiTex = Texture2DSample(TEmi, TEmiSampler, tuv).rgb;

// Grazing Fresnel reflectance for skyscraper glass curtain walls.
float ndotv = saturate(dot(normalize(VNorm), normalize(CamVec)));
float fresnel = pow(1.0 - ndotv, 4.0);

// Slight per-instance variation so adjacent towers don't glow identically.
float instGlow = 0.78 + 0.44 * InstRand;
float3 glassCol = colTex * GlassTint.rgb;
// Subtle sky-blue grazing tint on glass panes (where roughness is low).
float isPane = 1.0 - smoothstep(0.12, 0.30, ormTex.g);
glassCol = lerp(glassCol, glassCol + float3(0.10, 0.17, 0.26), fresnel * isPane * 0.65);

// Optional frost/snow rim on upward-facing mullions/spandrels.
float wpLen = max(length(WP), 1.0);
float3 upDir = (UseRadialUp > 0.5) ? (WP / wpLen) : normalize(WorldUp.xyz + float3(0.0, 0.0, 1e-5));
float upDot = saturate(dot(normalize(VNorm), upDir));
float frostMask = smoothstep(0.55, 0.88, upDot) * saturate(SnowAmount) * (1.0 - isPane * 0.55);

glassCol = lerp(glassCol, float3(0.84, 0.89, 0.95), frostMask * 0.85);
Roughness = saturate(lerp(ormTex.g * RoughnessScale, 0.45, frostMask));
Metallic = saturate(lerp(ormTex.b, 0.0, frostMask));
Normal = normalize(float3(norXY.x, norXY.y, sqrt(saturate(1.0 - dot(norXY, norXY)))));
AO = ormTex.r;
Emissive = emiTex * EmissiveTint.rgb * EmissiveStrength * instGlow * (1.0 - frostMask * 0.75);
return glassCol;
"""


LOC_EMISSIVE_HLSL = r"""
// 1 texture sampler total: TEmi (masked when UseMaskTex > 0.5).
float3 maskTex = Texture2DSample(TEmi, TEmiSampler, UV * UVScale).rgb;
float3 maskVal = lerp(float3(1.0, 1.0, 1.0), maskTex, saturate(UseMaskTex));
float wave = (PulseSpeed > 0.001) ? lerp(PulseMin, 1.0, 0.5 + 0.5 * sin(Time * PulseSpeed + InstRand * 6.28318)) : 1.0;
return EmissiveColor.rgb * maskVal * EmissiveStrength * wave;
"""


# ----------------------------------------------------------------------------------------------
# UE5 Material & Texture Graph Utilities
# ----------------------------------------------------------------------------------------------

def _tools():
    return unreal.AssetToolsHelpers.get_asset_tools()


def _assets():
    return unreal.EditorAssetLibrary


def _edit():
    return unreal.MaterialEditingLibrary


def _connect(src, src_pin, dst, dst_pin):
    if not _edit().connect_material_expressions(src, src_pin, dst, dst_pin):
        raise RuntimeError(f"Failed to connect '{src_pin}' -> '{dst_pin}'")


def _connect_prop(node, pin, prop):
    if not _edit().connect_material_property(node, pin, prop):
        raise RuntimeError(f"Failed to connect '{pin}' -> {prop}")


def _expr(material, kind, x, y):
    return _edit().create_material_expression(material, kind, x, y)


def _scalar_param(material, name, default, x, y):
    node = _expr(material, unreal.MaterialExpressionScalarParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", float(default))
    return node


def _vector_param(material, name, rgba, x, y):
    node = _expr(material, unreal.MaterialExpressionVectorParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", unreal.LinearColor(rgba[0], rgba[1], rgba[2], rgba[3]))
    return node


def _tex_obj_param(material, name, tex, sampler_type, x, y):
    node = _expr(material, unreal.MaterialExpressionTextureObjectParameter, x, y)
    node.set_editor_property("parameter_name", name)
    if tex is not None:
        node.set_editor_property("texture", tex)
    node.set_editor_property("sampler_type", sampler_type)
    return node


def _custom_node(material, code, output_type, sources, x, y, extra_outputs=()):
    node = _expr(material, unreal.MaterialExpressionCustom, x, y)
    inputs = []
    for name, _, _ in sources:
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    node.set_editor_property("inputs", inputs)
    outputs = []
    for name, kind in extra_outputs:
        entry = unreal.CustomOutput()
        entry.set_editor_property("output_name", name)
        entry.set_editor_property("output_type", kind)
        outputs.append(entry)
    if outputs:
        node.set_editor_property("additional_outputs", outputs)
    node.set_editor_property("output_type", output_type)
    node.set_editor_property("code", code)
    for name, src, pin in sources:
        _connect(src, pin, node, name)
    return node


def _material_asset(folder, name, fresh=True):
    path = f"{folder}/{name}"
    if fresh and _assets().does_asset_exist(path):
        _assets().delete_asset(path)
        unreal.SystemLibrary.collect_garbage()
    if _assets().does_asset_exist(path):
        mat = _assets().load_asset(path)
        _edit().delete_all_material_expressions(mat)
    else:
        mat = _tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError(f"Could not create material {path}")
    return mat, path


def _finish_material(material, path):
    _edit().recompile_material(material)
    if not _assets().save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save material {path}")
    return material


def import_texture(file_path, folder, name, kind):
    """Imports a PNG into UE5 with proper compression and sRGB flags.
    kind: 'color' (sRGB), 'normal' (DirectX TC_NORMALMAP), 'orm' (Linear TC_MASKS)."""
    if not os.path.exists(file_path):
        raise RuntimeError(f"Missing texture {file_path}; run Tools/assets/generate_location_textures.py first.")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", file_path)
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    _tools().import_asset_tasks([task])
    tex = _assets().load_asset(f"{folder}/{name}")
    if tex is None:
        raise RuntimeError(f"Texture import failed for {file_path}")
    if kind == "normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("flip_green_channel", False)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    elif kind == "orm":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    else:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SHARPEN2)
    # Sampled inside Custom HLSL TextureObjectParameter shaders -> prevent UE5 streamer mip-drop!
    tex.set_editor_property("never_stream", True)
    tex.set_editor_property("virtual_texture_streaming", False)
    tex.set_editor_property("lod_bias", 0)
    tex.set_editor_property("max_texture_size", 0)
    tex.set_editor_property("filter", unreal.TextureFilter.TF_DEFAULT)
    _assets().save_asset(f"{folder}/{name}", only_if_is_dirty=False)
    return tex


# ----------------------------------------------------------------------------------------------
# Tier-0 Texture Set Importer
# ----------------------------------------------------------------------------------------------

def import_location_textures(source_dir=TEX_SOURCE_DIR, tex_folder=TEX_FOLDER):
    """Imports all 6 Tier-0 2K location PBR texture sets into /Game/Locations/Shared/Textures/."""
    imported = {}
    for set_name, spec in LOCATION_TEXTURE_SETS.items():
        prefix = spec["prefix"]
        entry = {}
        entry["col"] = import_texture(os.path.join(source_dir, f"{set_name}_col.png"), tex_folder, f"{prefix}_Col", "color")
        entry["nor"] = import_texture(os.path.join(source_dir, f"{set_name}_nor.png"), tex_folder, f"{prefix}_Nor", "normal")
        entry["orm"] = import_texture(os.path.join(source_dir, f"{set_name}_orm.png"), tex_folder, f"{prefix}_ORM", "orm")
        if spec["emissive"]:
            entry["emi"] = import_texture(os.path.join(source_dir, f"{set_name}_emi.png"), tex_folder, f"{prefix}_Emi", "color")
        else:
            entry["emi"] = None
        imported[set_name] = entry
    return imported


# ----------------------------------------------------------------------------------------------
# Master Material Builders (all strictly <= 4 samplers, Metal SM5 safe)
# ----------------------------------------------------------------------------------------------

def build_m_loc_master(textures, folder=SHARED_FOLDER):
    """Builds /Game/Locations/Shared/M_LocMaster (4 texture samplers, planet-aware weathering)."""
    mat, path = _material_asset(folder, "M_LocMaster", fresh=True)
    default_set = textures["loc_white_cladding"]
    default_emi = textures["loc_trim_arch"]["emi"]

    uv = _expr(mat, unreal.MaterialExpressionTextureCoordinate, -1000, -100)
    wear = _expr(mat, unreal.MaterialExpressionVertexColor, -1000, 0)
    wp = _expr(mat, unreal.MaterialExpressionWorldPosition, -1000, 100)
    vnorm = _expr(mat, unreal.MaterialExpressionVertexNormalWS, -1000, 200)
    inst = _expr(mat, unreal.MaterialExpressionPerInstanceRandom, -1000, 300)

    # Look & weathering parameters
    p_primary = _vector_param(mat, "PrimaryTint", (1.0, 1.0, 1.0, 1.0), -1000, 420)
    p_accent = _vector_param(mat, "AccentTint", (0.85, 0.42, 0.08, 1.0), -1000, 560)
    p_accent_b = _scalar_param(mat, "AccentBlend", 0.0, -1000, 700)
    p_uv_scale = _scalar_param(mat, "UVScale", 1.0, -1000, 780)
    p_nor_str = _scalar_param(mat, "NormalStrength", 1.0, -1000, 860)
    p_rough_s = _scalar_param(mat, "RoughnessScale", 1.0, -1000, 940)
    p_metal_s = _scalar_param(mat, "MetallicScale", 1.0, -1000, 1020)
    p_edge = _scalar_param(mat, "EdgeWear", 0.35, -1000, 1100)
    p_grime = _scalar_param(mat, "Grime", 0.25, -1000, 1180)
    p_emi_str = _scalar_param(mat, "EmissiveStrength", 0.0, -1000, 1260)
    p_emi_tnt = _vector_param(mat, "EmissiveTint", (1.0, 1.0, 1.0, 1.0), -1000, 1340)

    # Planet-aware biome weathering parameters
    p_snow = _scalar_param(mat, "SnowAmount", 0.0, -720, 420)
    p_dust = _scalar_param(mat, "DustAmount", 0.0, -720, 500)
    p_dust_c = _vector_param(mat, "DustColor", (0.58, 0.30, 0.16, 1.0), -720, 580)
    p_wet = _scalar_param(mat, "Wetness", 0.0, -720, 720)
    p_up = _vector_param(mat, "WorldUp", (0.0, 0.0, 1.0, 0.0), -720, 800)
    p_radial = _scalar_param(mat, "UseRadialUp", 0.0, -720, 940)

    # Exactly 4 texture object parameters (Metal SM5 safe)
    t_col = _tex_obj_param(mat, "ColTex", default_set["col"], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -720, 1060)
    t_nor = _tex_obj_param(mat, "NorTex", default_set["nor"], unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -720, 1180)
    t_orm = _tex_obj_param(mat, "ORMTex", default_set["orm"], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -720, 1300)
    t_emi = _tex_obj_param(mat, "EmiTex", default_emi, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -720, 1420)

    node = _custom_node(
        mat, LOC_MASTER_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
        [
            ("UV", uv, ""), ("Wear", wear, ""), ("WP", wp, ""), ("VNorm", vnorm, ""), ("InstRand", inst, ""),
            ("PrimaryTint", p_primary, ""), ("AccentTint", p_accent, ""), ("AccentBlend", p_accent_b, ""),
            ("UVScale", p_uv_scale, ""), ("NormalStrength", p_nor_str, ""),
            ("RoughnessScale", p_rough_s, ""), ("MetallicScale", p_metal_s, ""),
            ("EdgeWear", p_edge, ""), ("Grime", p_grime, ""),
            ("EmissiveStrength", p_emi_str, ""), ("EmissiveTint", p_emi_tnt, ""),
            ("SnowAmount", p_snow, ""), ("DustAmount", p_dust, ""), ("DustColor", p_dust_c, ""),
            ("Wetness", p_wet, ""), ("WorldUp", p_up, ""), ("UseRadialUp", p_radial, ""),
            ("TCol", t_col, ""), ("TNor", t_nor, ""), ("TORM", t_orm, ""), ("TEmi", t_emi, ""),
        ],
        -260, 180,
        extra_outputs=[
            ("Metallic", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
            ("Roughness", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
            ("Normal", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
            ("AO", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
            ("Emissive", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
        ],
    )
    _connect_prop(node, "return", unreal.MaterialProperty.MP_BASE_COLOR)
    _connect_prop(node, "Metallic", unreal.MaterialProperty.MP_METALLIC)
    _connect_prop(node, "Roughness", unreal.MaterialProperty.MP_ROUGHNESS)
    _connect_prop(node, "Normal", unreal.MaterialProperty.MP_NORMAL)
    _connect_prop(node, "AO", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    _connect_prop(node, "Emissive", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    _edit().set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    return _finish_material(mat, path)


def build_m_loc_curtain_glass(textures, folder=SHARED_FOLDER):
    """Builds /Game/Locations/Shared/M_LocCurtainGlass (4 samplers: reflective skyscraper glazing + lit interiors)."""
    mat, path = _material_asset(folder, "M_LocCurtainGlass", fresh=True)
    glass_set = textures["loc_curtain_glass"]

    uv = _expr(mat, unreal.MaterialExpressionTextureCoordinate, -950, -80)
    wp = _expr(mat, unreal.MaterialExpressionWorldPosition, -950, 20)
    vnorm = _expr(mat, unreal.MaterialExpressionVertexNormalWS, -950, 120)
    cam_v = _expr(mat, unreal.MaterialExpressionCameraVectorWS, -950, 220)
    inst = _expr(mat, unreal.MaterialExpressionPerInstanceRandom, -950, 320)

    p_tint = _vector_param(mat, "GlassTint", (0.90, 0.96, 1.04, 1.0), -950, 440)
    p_emi_tnt = _vector_param(mat, "EmissiveTint", (1.0, 0.96, 0.90, 1.0), -950, 580)
    p_emi_str = _scalar_param(mat, "EmissiveStrength", 3.5, -950, 720)
    p_uv_scale = _scalar_param(mat, "UVScale", 0.125, -950, 800)
    p_nor_str = _scalar_param(mat, "NormalStrength", 1.1, -950, 880)
    p_rough_s = _scalar_param(mat, "RoughnessScale", 1.0, -950, 960)
    p_snow = _scalar_param(mat, "SnowAmount", 0.0, -680, 440)
    p_up = _vector_param(mat, "WorldUp", (0.0, 0.0, 1.0, 0.0), -680, 520)
    p_radial = _scalar_param(mat, "UseRadialUp", 0.0, -680, 660)

    t_col = _tex_obj_param(mat, "ColTex", glass_set["col"], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -680, 780)
    t_nor = _tex_obj_param(mat, "NorTex", glass_set["nor"], unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -680, 900)
    t_orm = _tex_obj_param(mat, "ORMTex", glass_set["orm"], unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -680, 1020)
    t_emi = _tex_obj_param(mat, "EmiTex", glass_set["emi"], unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -680, 1140)

    node = _custom_node(
        mat, LOC_CURTAIN_GLASS_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
        [
            ("UV", uv, ""), ("WP", wp, ""), ("VNorm", vnorm, ""), ("CamVec", cam_v, ""), ("InstRand", inst, ""),
            ("GlassTint", p_tint, ""), ("EmissiveTint", p_emi_tnt, ""), ("EmissiveStrength", p_emi_str, ""),
            ("UVScale", p_uv_scale, ""), ("NormalStrength", p_nor_str, ""), ("RoughnessScale", p_rough_s, ""),
            ("SnowAmount", p_snow, ""), ("WorldUp", p_up, ""), ("UseRadialUp", p_radial, ""),
            ("TCol", t_col, ""), ("TNor", t_nor, ""), ("TORM", t_orm, ""), ("TEmi", t_emi, ""),
        ],
        -260, 180,
        extra_outputs=[
            ("Metallic", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
            ("Roughness", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
            ("Normal", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
            ("AO", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
            ("Emissive", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
        ],
    )
    _connect_prop(node, "return", unreal.MaterialProperty.MP_BASE_COLOR)
    _connect_prop(node, "Metallic", unreal.MaterialProperty.MP_METALLIC)
    _connect_prop(node, "Roughness", unreal.MaterialProperty.MP_ROUGHNESS)
    _connect_prop(node, "Normal", unreal.MaterialProperty.MP_NORMAL)
    _connect_prop(node, "AO", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    _connect_prop(node, "Emissive", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    _edit().set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    return _finish_material(mat, path)


def build_m_loc_emissive(textures, folder=SHARED_FOLDER):
    """Builds /Game/Locations/Shared/M_LocEmissive (1 sampler: signage, core glows, beacons, light strips)."""
    mat, path = _material_asset(folder, "M_LocEmissive", fresh=True)
    default_emi = textures["loc_trim_arch"]["emi"]

    uv = _expr(mat, unreal.MaterialExpressionTextureCoordinate, -850, 0)
    time_n = _expr(mat, unreal.MaterialExpressionTime, -850, 100)
    inst = _expr(mat, unreal.MaterialExpressionPerInstanceRandom, -850, 200)

    p_col = _vector_param(mat, "EmissiveColor", (0.20, 0.85, 1.0, 1.0), -850, 320)
    p_str = _scalar_param(mat, "EmissiveStrength", 18.0, -850, 460)
    p_use = _scalar_param(mat, "UseMaskTex", 0.0, -850, 540)
    p_uvs = _scalar_param(mat, "UVScale", 1.0, -850, 620)
    p_spd = _scalar_param(mat, "PulseSpeed", 0.0, -850, 700)
    p_min = _scalar_param(mat, "PulseMin", 0.25, -850, 780)
    t_emi = _tex_obj_param(mat, "EmiTex", default_emi, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -850, 880)

    emi = _custom_node(
        mat, LOC_EMISSIVE_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
        [
            ("UV", uv, ""), ("Time", time_n, ""), ("InstRand", inst, ""),
            ("EmissiveColor", p_col, ""), ("EmissiveStrength", p_str, ""),
            ("UseMaskTex", p_use, ""), ("UVScale", p_uvs, ""),
            ("PulseSpeed", p_spd, ""), ("PulseMin", p_min, ""), ("TEmi", t_emi, ""),
        ],
        -300, 260,
    )

    base_c = _expr(mat, unreal.MaterialExpressionConstant3Vector, -300, -40)
    base_c.set_editor_property("constant", unreal.LinearColor(0.05, 0.05, 0.06, 1.0))
    rough_c = _expr(mat, unreal.MaterialExpressionConstant, -300, 100)
    rough_c.set_editor_property("r", 0.22)

    _connect_prop(base_c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    _connect_prop(rough_c, "", unreal.MaterialProperty.MP_ROUGHNESS)
    _connect_prop(emi, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    _edit().set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    return _finish_material(mat, path)


# ----------------------------------------------------------------------------------------------
# Ready-to-Use Material Instances (Shared Base + Biome Weathering Presets)
# ----------------------------------------------------------------------------------------------

def _create_or_update_mi(folder, name, parent, scalars=None, vectors=None, textures=None):
    path = f"{folder}/{name}"
    if _assets().does_asset_exist(path):
        mi = _assets().load_asset(path)
    else:
        factory = unreal.MaterialInstanceConstantFactoryNew()
        mi = _tools().create_asset(name, folder, unreal.MaterialInstanceConstant, factory)
    if mi is None:
        raise RuntimeError(f"Failed to create MaterialInstance {path}")
    _edit().set_material_instance_parent(mi, parent)
    for k, v in (scalars or {}).items():
        _edit().set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in (vectors or {}).items():
        _edit().set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(v[0], v[1], v[2], v[3]))
    for k, v in (textures or {}).items():
        if v is not None:
            _edit().set_material_instance_texture_parameter_value(mi, k, v)
    _edit().update_material_instance(mi)
    _assets().save_asset(path, only_if_is_dirty=False)
    return mi


def build_location_material_instances(masters, textures, mi_folder=MI_FOLDER):
    """Creates clean MaterialInstanceConstant presets for each Tier-0 texture set & emissive channel."""
    m_master = masters["M_LocMaster"]
    m_glass = masters["M_LocCurtainGlass"]
    m_emi = masters["M_LocEmissive"]
    out = {}

    for set_name, mi_name, extra_s in (
        ("loc_concrete_deck",    "MI_LocConcreteDeck",    {"UVScale": 1.0, "EdgeWear": 0.25, "Grime": 0.35, "EmissiveStrength": 0.0}),
        ("loc_industrial_steel", "MI_LocIndustrialSteel", {"UVScale": 1.0, "EdgeWear": 0.45, "Grime": 0.35, "EmissiveStrength": 0.0}),
        ("loc_white_cladding",   "MI_LocWhiteCladding",   {"UVScale": 1.0, "EdgeWear": 0.20, "Grime": 0.18, "EmissiveStrength": 0.0}),
        ("loc_trim_arch",        "MI_LocTrimArch",        {"UVScale": 1.0, "EdgeWear": 0.30, "Grime": 0.20, "EmissiveStrength": 14.0}),
        ("loc_interior_finish",  "MI_LocInteriorFinish",  {"UVScale": 1.0, "EdgeWear": 0.08, "Grime": 0.10, "EmissiveStrength": 0.0}),
    ):
        tset = textures[set_name]
        t_params = {"ColTex": tset["col"], "NorTex": tset["nor"], "ORMTex": tset["orm"]}
        if tset["emi"] is not None:
            t_params["EmiTex"] = tset["emi"]
        out[mi_name] = _create_or_update_mi(mi_folder, mi_name, m_master, scalars=extra_s, textures=t_params)

    # Biome-weathering showcase instances (Vesper snow, Kharis dust, Pelagos wet)
    t_white = textures["loc_white_cladding"]
    out["MI_LocWhiteCladding_Snow"] = _create_or_update_mi(
        mi_folder, "MI_LocWhiteCladding_Snow", m_master,
        scalars={"UVScale": 1.0, "SnowAmount": 0.78, "EdgeWear": 0.18, "Grime": 0.12},
        textures={"ColTex": t_white["col"], "NorTex": t_white["nor"], "ORMTex": t_white["orm"]},
    )
    t_steel = textures["loc_industrial_steel"]
    out["MI_LocIndustrialSteel_Dust"] = _create_or_update_mi(
        mi_folder, "MI_LocIndustrialSteel_Dust", m_master,
        scalars={"UVScale": 1.0, "DustAmount": 0.65, "EdgeWear": 0.45, "Grime": 0.35},
        vectors={"DustColor": (0.58, 0.30, 0.16, 1.0)},
        textures={"ColTex": t_steel["col"], "NorTex": t_steel["nor"], "ORMTex": t_steel["orm"]},
    )
    t_conc = textures["loc_concrete_deck"]
    out["MI_LocConcreteDeck_Wet"] = _create_or_update_mi(
        mi_folder, "MI_LocConcreteDeck_Wet", m_master,
        scalars={"UVScale": 1.0, "Wetness": 0.75, "Grime": 0.35},
        textures={"ColTex": t_conc["col"], "NorTex": t_conc["nor"], "ORMTex": t_conc["orm"]},
    )

    # Curtain glass instances
    out["MI_LocCurtainGlass"] = _create_or_update_mi(
        mi_folder, "MI_LocCurtainGlass", m_glass,
        scalars={"UVScale": 0.125, "EmissiveStrength": 3.5},
    )
    out["MI_LocCurtainGlass_Snow"] = _create_or_update_mi(
        mi_folder, "MI_LocCurtainGlass_Snow", m_glass,
        scalars={"UVScale": 0.125, "EmissiveStrength": 4.2, "SnowAmount": 0.75},
    )

    # Emissive instances (signs, light strips, molten cores, landing beacons)
    for mi_name, col, strength, pulse in (
        ("MI_LocEmissive_Cyan",   (0.18, 0.86, 1.00, 1.0), 18.0, 0.0),
        ("MI_LocEmissive_Warm",   (1.00, 0.86, 0.62, 1.0), 14.0, 0.0),
        ("MI_LocEmissive_Amber",  (1.00, 0.42, 0.06, 1.0), 28.0, 0.0),
        ("MI_LocEmissive_Beacon", (1.00, 0.14, 0.05, 1.0), 42.0, 2.6),
    ):
        out[mi_name] = _create_or_update_mi(
            mi_folder, mi_name, m_emi,
            scalars={"EmissiveStrength": strength, "PulseSpeed": pulse, "UseMaskTex": 0.0},
            vectors={"EmissiveColor": col},
        )
    return out


def build_all(source_dir=TEX_SOURCE_DIR):
    """Full Tier-0 UE5 location material pipeline: textures + 3 master materials + default instances."""
    if unreal is None:
        raise RuntimeError("location_materials.build_all() must be executed inside Unreal Editor Python.")
    textures = import_location_textures(source_dir=source_dir)
    masters = {
        "M_LocMaster": build_m_loc_master(textures),
        "M_LocCurtainGlass": build_m_loc_curtain_glass(textures),
        "M_LocEmissive": build_m_loc_emissive(textures),
    }
    instances = build_location_material_instances(masters, textures)
    unreal.log(
        f"[loc_materials] Built {len(masters)} masters (samplers <= 4: {MATERIAL_SAMPLER_BUDGET}) "
        f"and {len(instances)} instances from {len(textures)} Tier-0 2K texture sets."
    )
    return {"textures": textures, "masters": masters, "instances": instances}


if __name__ == "__main__" and unreal is not None:
    build_all()
