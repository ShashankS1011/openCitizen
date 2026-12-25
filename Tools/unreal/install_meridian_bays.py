"""Install a dedicated Nanite material for sealed Meridian clerestories.

The signed source pair comes from city_gen_v2.windward.atlas. Upper-level
blind glazing is a separate mesh slot. Real exterior and interior openings,
shop windows, apartment glass and doors never go through this shader.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import sys


HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/"SourceAssets/generated/meridian_glazing"
FOLDER="/Game/Materials/PBR/MeridianBays"
MASTER="M_MeridianBay"
MAPS=("T_MeridianBays","T_MeridianFurniture")


# A cube intersection in pane space after Joost van Dongen, Interior Mapping
# (CGI 2008). Our projections match two local renders: a perspective image
# from one room-length outside the aperture, and an orthographic silhouette.
# The pane's UV is encoded as [2*n,2*n+1]. At a corner either endpoint
# unambiguously belongs to this window, even after Nanite quantization.
SHADE=r"""
float2 ids = floor(Pane * 0.5 + 0.125);
float2 uv = saturate(Pane - 2.0 * ids);
float band = ids.y;
// Several adjacent bays can have the same blind position. Hash both
// coordinates and the building, even for identical suites next door.
float key = ids.x + band*19.0 + floor(Pick*243.0);
float seed = frac(.36791*key + frac(.013421*key)*37.171);
float number = fmod(ids.x + floor(Pick*16.0) + band*7.0, 16.0);
float2 cell = float2(fmod(number,4.0), floor(number*0.25));
float3 eye = normalize(EyeTangent);
float cosine = max(0.023,abs(eye.z));
// U points right, V down, eye points away from the room.
// Ray depth 1 is the back wall, 4.5 metres from the plane of the glass.
float2 ray = (-eye.xy / cosine) * float2(4.5/5.0,4.5/3.1);
float2 bound = lerp(uv,1.0-uv,step(0.0,ray))/max(abs(ray),1.e-5);
float distanceIn = min(1.0,min(bound.x,bound.y));
float2 exitUV = saturate(uv + ray*distanceIn);
float2 mapped = 0.5 + (exitUV - 0.5) / (1.0 + distanceIn);
float2 front = uv + ray*(1.28/4.5);
float2 texOrigin = cell*0.25 + (16.0/2048.0);
float2 texScale = float2(480.0/2048.0,480.0/2048.0);
// Cap the footprint inside the per-cell gutter. At low projected
// resolution the occupancy and reflection replace the subpixel detail.
float footprint = max(1.0,DepthCm*.00123/(.34+.66*cosine));
float lod = min(log2(footprint),4.0);
float3 room = Texture2DSampleLevel(Rear, RearSampler, texOrigin+mapped*texScale, max(0.,lod-.52)).rgb;
// The lower plane is a transparent, orthographic cutout. Its silhouettes
// share the same height registration in each cell. Mix the furniture and
// room groups independently, maintaining the correct parallax direction.
float prop = fmod(13.0 * ids.x + 5.0*band + floor(Pick*97.),16.);
float2 propOrigin = float2(fmod(prop,4.),floor(prop*.25))*.25+(16./2048.);
float4 objectLayer = Texture2DSampleLevel(NearLayer, NearLayerSampler, propOrigin+saturate(front)*texScale,lod);
float2 margin = min(front,1.0-front);
float inFront = saturate(min(margin.x,margin.y)*260.0/footprint);
room = lerp(room,objectLayer.rgb,objectLayer.a*inFront);

float detail = 1.0-smoothstep(13.0,56.0,footprint);
float3 glazing = lerp(float3(.021,.043,.065),float3(.052,.090,.124),seed);
float3 balance = lerp(float3(.79,.892,1.0), float3(1.0,.811,.576),frac(number*.304+seed*.128));
float curtain = band < 1.0 ? 0.0 : (band<2.0 ? .105 : (band<3.0 ? .358 : .88));
float inside = smoothstep(curtain-.009,curtain+.011,uv.y);
float weave = (.5 + .5*cos(uv.y*249.756))*saturate(1.0-footprint*.134);
float blind = 1.0-inside;
float3 shade = balance*(.121+.070*weave);
float2 trim = min(uv,1.-uv);
float sky = smoothstep(0.,.041,min(trim.x,trim.y));
float live = smoothstep(.33,.51,seed);
float energy = lerp(.045,.55+seed*.45,live);
// Evening (0 by day: nothing changes): one room in three is lit, each by lamps of its own strength and tone, mostly warm.
float who = frac(sin(dot(float3(ids, floor(Pick*811.)), float3(12.9898,78.233,37.719)))*43758.5453);
float tone = frac(who*57.31+.137*band);
float3 lamps = tone < .38 ? float3(1.,.60,.29) : (tone < .68 ? float3(1.,.71,.43) : (tone < .86 ? float3(1.,.85,.68) : (tone < .96 ? float3(.80,.91,1.) : float3(.42,.88,.92))));
energy = lerp(energy, who < .34 ? .30+.70*frac(who*131.7) : .012, Evening);
balance = lerp(balance, lamps, Evening);
float3 behind = lerp(shade,room,inside);
behind = lerp(balance*.079,behind,detail);
float clarity = sky*lerp(.12,1.,smoothstep(.044,.573,cosine));
float3 filtered = behind * (float3(.728,.876,.981)*clarity*energy);
// Atlas values are linear reflectances. At exterior exposure a value
// of one nit leaves even the lamps black. Preserve independently lit
// rooms through the fade to the aerial view without lighting every pane.
Glow = filtered * Radiance * lerp(balance, float3(1.,1.,1.), lerp(.56,.12,Evening)) * (1.-.67*blind);
Metal = .37 + .091*seed;
Rough = .139 + .092*seed + blind*.024;
return max(.001,glazing*(.72+.28*sky) + filtered*.24);
"""


def validate(folder=SOURCE):
    doc=json.loads((folder/"glazing.json").read_bytes())
    if (doc["schema"]!="meridian_bays_v1" or doc["grid"]!=[4,4] or doc["shape"]!=[5.,4.5,3.1]
            or doc["cell"]!=512 or doc["pad"]!=16 or doc["separation"]!=1.28
            or doc["samples"]<9 or set(doc["files"])!=set(MAPS)):
        raise ValueError("Bay projection and material no longer agree")
    if ([r["id"] for r in doc["rooms"]]!=list(range(16)) or
            any(not .02<r["coverage"]<.85 or min(r["back"],r["front"])<20 for r in doc["rooms"])):
        raise ValueError("Missing rear surface or front layer")
    for i,name in enumerate(MAPS):
        raw=(folder/(name+".png")).read_bytes()
        if (raw[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">2I2B",raw[16:26])!=(2048,2048,8,6 if i else 2)
                or sha256(raw).hexdigest()!=doc["files"][name]):
            raise ValueError("Incorrect room map or channel count on "+name)
    return doc


def install(u,m):
    assets=u.EditorAssetLibrary
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)
    images=[]
    for i,name in enumerate(MAPS):
        tex=m.import_texture(SOURCE/(name+".png"),FOLDER,name,"color",force=True)
        tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property("compression_no_alpha",i==0)
        tex.set_editor_property("srgb",True)
        tex.set_editor_property("mip_gen_settings",u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
        if (not assets.save_asset(FOLDER+"/"+name,only_if_is_dirty=False) or
                tex.get_editor_property("compression_no_alpha")!=(i==0) or
                not tex.get_editor_property("srgb") or tex.get_editor_property("lod_bias")!=0):
            raise RuntimeError("Incomplete glazing map "+name)
        images.append(tex)

    mat,path=m._material_asset(FOLDER,MASTER,fresh=False)
    m._enable_mesh_usages(mat,include_nanite=True)
    mat.set_editor_property("tangent_space_normal",True)
    vector=m._expr(mat,u.MaterialExpressionCameraVectorWS,-1400,-395)
    local=m._expr(mat,u.MaterialExpressionTransform,-1040,-395)
    local.set_editor_property("transform_source_type",u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    local.set_editor_property("transform_type",u.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
    m._connect(vector,"",local,"")
    sampler=u.MaterialSamplerType.SAMPLERTYPE_COLOR
    inputs=[
        ("EyeTangent",local,""),
        ("Pane",m._expr(mat,u.MaterialExpressionTextureCoordinate,-1040,-235),""),
        ("Pick",m._expr(mat,u.MaterialExpressionPerInstanceRandom,-1040,-90),""),
        ("DepthCm",m._expr(mat,u.MaterialExpressionPixelDepth,-1040,51),""),
        ("Rear",m._tex_obj_param(mat,"RearRooms",images[0],sampler,-1040,192),""),
        ("NearLayer",m._tex_obj_param(mat,"BayObjects",images[1],sampler,-1040,417),""),
        ("Radiance",m._scalar_param(mat,"RoomRadiance",410.,-1040,673),""),
        ("Evening",m._scalar_param(mat,"Evening",0.,-1040,760),""),
    ]
    c=u.CustomMaterialOutputType
    node=m._custom_node(mat,SHADE,c.CMOT_FLOAT3,inputs,-530,-96,
                        extra_outputs=[("Glow",c.CMOT_FLOAT3),("Metal",c.CMOT_FLOAT1),("Rough",c.CMOT_FLOAT1)])
    out=u.MaterialProperty
    for pin,key in (("return",out.MP_BASE_COLOR),("Glow",out.MP_EMISSIVE_COLOR),
                    ("Metal",out.MP_METALLIC),("Rough",out.MP_ROUGHNESS)):
        if not u.MaterialEditingLibrary.connect_material_property(node,pin,key):
            raise RuntimeError("Unwired output "+pin)
    mat=m._finish_material(mat,path)
    if mat.get_editor_property("blend_mode")!=u.BlendMode.BLEND_OPAQUE:
        raise RuntimeError("Bay material must remain opaque for Nanite")
    u.log("[meridian-bays] installed 16 sealed room profiles, two 2048 maps, metal, roughness and interior light")


def main():
    validate()
    try:
        import unreal
    except ImportError:
        print("Checked 16 Meridian bay profiles")
        return
    sys.path.insert(0,str(HERE))
    import tiered_materials
    install(unreal,tiered_materials)


if __name__=="__main__":
    main()

