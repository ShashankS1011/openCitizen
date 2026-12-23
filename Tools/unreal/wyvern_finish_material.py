"""Optional hull and control finishes. Run in Unreal after the Wyvern refit.

The common panel material and every mesh slot remain available as fallbacks.
Use --dry-run on a development machine to check the two packed maps.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
SOURCE = HERE.parents[1] / "SourceAssets/generated/ships_v7/wyvern_finish"
FOLDER = "/Game/Art/Ships/V7/Wyvern/Refit/Finish"
PREFIX = "MI_Wyv_Worn_"


# CPD slots 8..11 follow liquid water, deposited dust, snow and recent
# heating. Slot 12 identifies movable cockpit pieces in their own space.
# The four stock PBR maps and two packed maps use six samplers on all tiers.
COAT = r"""
float3 p = LocalCm.xyz * .01;
float3 n = normalize(LocalNor.xyz+float3(0.,0.,.00001));
float3 weights = n*n;
weights *= weights*weights;
weights /= max(weights.x+weights.y+weights.z,1.e-6);
float cam = max(ViewDepthCm,0.)*.01;
float nearView = 1.-smoothstep(4.,21.,cam);
float hatch = step(3.5, Hardware);
float moving = step(4.5,Hardware);
float vane = moving*(1.-step(6.5,Hardware));
float intake = step(6.5,Hardware)*(1.-step(8.5,Hardware));
float cooler = step(8.5,Hardware);
float inverted = step(5.5,Hardware)*(1.-step(6.5,Hardware))
               + step(7.5,Hardware)*(1.-step(9.5,Hardware));
float topSide = 1.-2.*inverted;
float hardware = step(.5, Hardware)*(1.-hatch);
float hand = hardware*(1.-step(1.5,Hardware));
float support = step(1.5,Hardware)*(1.-step(2.5,Hardware));
float span = step(4.43,p.x)*(1.-step(8.58,p.x));
float console = span*(1.-smoothstep(1.11,1.42,abs(p.y)))*step(.11,p.z)*(1.-smoothstep(1.82,2.07,p.z));
float deck = max(hardware,console);

// The same four-metre stock as the underlying paint. Rotate each sampled
// tangent into its own projection plane before blending the gradients.
float2 uvX = p.yz/PanelM;
float2 uvY = p.xz/PanelM;
float2 uvZ = p.xy/PanelM;
float3 panel = Texture2DSample(TCol,TColSampler,uvX).rgb*weights.x
             + Texture2DSample(TCol,TColSampler,uvY).rgb*weights.y
             + Texture2DSample(TCol,TColSampler,uvZ).rgb*weights.z;
float relief = Texture2DSample(TAO,TAOSampler,uvX).r*weights.x
             + Texture2DSample(TAO,TAOSampler,uvY).r*weights.y
             + Texture2DSample(TAO,TAOSampler,uvZ).r*weights.z;
float satin = Texture2DSample(TRough,TRoughSampler,uvX).r*weights.x
            + Texture2DSample(TRough,TRoughSampler,uvY).r*weights.y
            + Texture2DSample(TRough,TRoughSampler,uvZ).r*weights.z;
float2 nx = (2.*Texture2DSample(TNor,TNorSampler,uvX).rg-1.)*weights.x;
float2 ny = (2.*Texture2DSample(TNor,TNorSampler,uvY).rg-1.)*weights.y;
float2 nz = (2.*Texture2DSample(TNor,TNorSampler,uvZ).rg-1.)*weights.z;
float3 rise = float3(ny.x+nz.x,nx.x+nz.y,nx.y+ny.y);

// Six depth tests in one sheet. Use explicit derivatives so the other
// side of the airframe never affects the mip at a change of sign.
float3 q = (p+float3(11.2,11.2,1.))/float3(25.6,22.4,6.);
float3 face = 1.-step(float3(0.,0.,0.),n);
float2 uZ = float2(q.x,1.-q.y)*.5;
float2 uY = float2(q.x,1.-q.z)*float2(.5,.25);
float2 uX = float2(q.y,1.-q.z)*float2(.5,.25);
float4 caps = Texture2DSampleGrad(TMap,TMapSampler,uZ+float2(.5*face.z,0.),ddx(uZ),ddy(uZ));
float4 side = Texture2DSampleGrad(TMap,TMapSampler,uY+float2(.5*face.y,.5),ddx(uY),ddy(uY));
float4 nose = Texture2DSampleGrad(TMap,TMapSampler,uX+float2(.5*face.x,.75),ddx(uX),ddy(uX));
float3 difference = abs(float3(nose.a,side.a,caps.a)-q)*float3(25.6,22.4,6.);
float3 cover = 1.-smoothstep(float3(.066,.06,.021),float3(.204,.191,.086),difference);
cover *= step(float3(.001,.001,.001),float3(nose.a,side.a,caps.a))*weights*(1.-deck)*(1.-moving);
float outside = saturate(cover.x+cover.y+cover.z);
float3 logbook = (nose.rgb-float3(0.,0.,.5))*cover.x
               + (side.rgb-float3(0.,0.,.5))*cover.y
               + (caps.rgb-float3(0.,0.,.5))*cover.z;

// A half-metre sample contains blade marks, grit and the normal field
// of individual rain beads. No screen-space sampling or moving grain.
float3 tile = p*lerp(1.73,3.81,deck);
float4 sx = Texture2DSample(TFinish,TFinishSampler,tile.yz)*weights.x;
float4 sy = Texture2DSample(TFinish,TFinishSampler,tile.xz)*weights.y;
float4 sz = Texture2DSample(TFinish,TFinishSampler,tile.xy)*weights.z;
float4 coat = sx+sy+sz;
float2 sweep = float2(p.x*.097+p.z*.026,p.y*.133);
float climate = (Texture2DSampleGrad(TFinish,TFinishSampler,sweep,float2(.013,0.),float2(0.,.013)).g-.49)*1.57;
float grit = coat.g-.49;
float scratchMark = coat.r*nearView;
float2 dx = sx.ba*2.-weights.x;
float2 dy = sy.ba*2.-weights.y;
float2 dz = sz.ba*2.-weights.z;
float3 bead = float3(dy.x+dz.x,dx.x+dz.y,dx.y+dy.y);
float drop = saturate(dot(bead,bead)*3.);
float edge = logbook.r;
// Large fairings retain panel seams. Suppress them near the actual
// geometric lips and on small hardware where a second row of fasteners
// would run straight across a single bolt head or a raised letter.
float2 cap = abs(float2(p.x+2.178,abs(p.y)-5.64));
float port = (1.-smoothstep(.39,.47,max(cap.x,cap.y)))*step(1.35,p.z);
float printStrength = lerp(.73,.21,trimWeight)*(1.-.83*max(max(hatch,port),deck))*(1.-.42*edge);
panel = lerp(float3(.224,.238,.262),panel,printStrength);
relief = lerp(.966,relief,printStrength);
satin = lerp(.659,satin,printStrength);
float repaired = saturate(-2.*logbook.b);
float oil = saturate(logbook.b*2.);
float cavity = saturate(logbook.g+.57*(1.-relief));
float spent = saturate(.38+cavity*.43 + .18*oil-.44*repaired);
float sampleWear = 1.-step(.95,min(WearRGB.r,min(WearRGB.g,WearRGB.b)));
float vertexRim = WearRGB.r*sampleWear;
float vertexBay = WearRGB.g*sampleWear;
float dusting = saturate(cavity*(.73+.28*grit)+.11*vertexBay+.24*oil);
float lip = saturate(edge+.21*vertexRim);
float chipSeed = lip*(.77+.65*grit)+scratchMark*(.42+.27*spent);
float chips = smoothstep(.54,.87,chipSeed)*saturate(1.05-trimWeight*.64);
float scuff = saturate((.32*lip+.33*scratchMark*spent)*(1.-chips));

// Overhauled surfaces are slightly cooler. The black gasket remains
// rubber, even along an exposed edge that has lost its paint.
float metal = MetalBase;
float3 colour = panel*Pigment.rgb*lerp(.715,.82,step(.45,metal));
colour *= lerp(.55,1.,relief)*(1.+.082*grit);
colour *= 1.-dusting*.39;
colour = lerp(colour,colour*float3(.72,.565,.458),oil*.94);
colour = lerp(colour,colour*float3(1.11,1.17,1.23)+float3(.006,.011,.014),repaired);
float3 primer = lerp(float3(.251,.241,.2),float3(.267,.308,.332),satin);
float3 substrate = lerp(primer,float3(.36,.398,.401),smoothstep(.62,.88,chipSeed));
float scrape = saturate(chips*.86+scuff*.31)*(1.-Rubber)*(1.-.56*deck);
colour = lerp(colour,substrate,scrape);
metal = lerp(metal,.78,scrape);
float rough = clamp(satin-.09,RoughBase-.087,RoughBase+.094);
rough += .081*grit+.144*dusting-.064*oil-.103*scrape-.057*repaired;
float shade = relief*(1.-.23*logbook.g);
float strength = lerp(.67,.242,trimWeight)*printStrength;

// Grip palms, thumb stops, bolster and switch bezels develop a smaller
// band of polished material. Display, canopy and indicator slots retain
// their own unmodified shaders.
float rubbed = saturate(hand*(.56+.25*smoothstep(.19,.86,abs(n.y)))+
                        support*.29*smoothstep(.34,.85,n.z)+.18*console);
colour *= 1.+rubbed*(.16+grit*.12);
rough = lerp(rough,max(.381,rough-.118),rubbed);
rough = lerp(rough,max(.429-.071*rubbed,rough),deck);
strength *= 1.-deck*.57;
rise += float3(grit,-grit*.47,scratchMark*.24)*(.072+.037*deck)*nearView;

// Each shutter has its own coordinates. The trailing edges temper to
// straw and blue under load, with the hottest edge inside the throat.
if (vane>.5)
{
    float temper = smoothstep(.26,1.04,-p.x+.067*abs(p.y));
    float blue = smoothstep(.21,.96,temper+.21*grit);
    float under = smoothstep(.04,.45,-n.z);
    float3 film = lerp(float3(1.14,.831,.546),float3(.674,.784,1.13),blue);
    float soot = saturate(.31+.49*under+.31*grit)*temper;
    colour *= lerp(float3(1.,1.,1.),film,temper*(1.-.8*Rubber))*(1.-.63*soot);
    rough += .18*soot;
    outside = smoothstep(.24,.74,n.z*topSide)*(1.-temper);
}

// The two travelling inlet shutters meet at a shared seal. Abrasion on
// their closing lips and the polished hinge band stay fixed in local space.
if (intake>.5)
{
    float seam = 1.-smoothstep(.006,.029,abs(p.z+.428)+.006*grit);
    float gritLine = smoothstep(.27,.423,-p.z+.028*grit)*max(n.x,0.);
    float band = 1.-smoothstep(.008,.062,abs(p.z));
    float polished = saturate(seam+.38*band)*(1.-Rubber);
    colour = lerp(colour,float3(.247,.283,.291),.68*polished);
    rough += .13*gritLine-.127*polished;
    metal = lerp(metal,.71,polished);
    outside = smoothstep(.04,.82,n.x)*(1.-band*.8);
}
// Oxidation grades from the hot root to cooler exposed tips. The port
// and starboard blades use the same positive span before deployment.
if (cooler>.5)
{
    float trailing = smoothstep(.43,1.19,-p.x-.96*p.y);
    float root = 1.-smoothstep(.13,2.24,p.y+.27*grit);
    float hot = saturate(root*.9+.24*trailing+.09*grit);
    float3 film = lerp(float3(1.23,1.,.803),float3(.732,.824,1.234),smoothstep(.39,.87,hot));
    colour *= lerp(float3(1.,1.,1.),film,hot*(1.-Rubber));
    rough += .106*trailing-.094*hot;
    outside = (1.-.86*root)*smoothstep(-.28,.82,n.z*topSide);
}

// Exposure is accumulated by the ship and persists through a weather
// transition. Rain rinses the dust, then the air stream dries the skin.
float facing = saturate(.56*n.z*topSide+.46+.19*n.x);
float water = Wetness*outside*saturate(.34+.81*facing+.22*cavity);
float silicate = Dust*outside*saturate(.14+.61*facing+.58*cavity+.32*grit+.4*climate);
float cinder = RecentHeat*outside*smoothstep(.03,.88,n.x)*(.28+.55*edge);
float snow = saturate(Snow*1.28)*outside*smoothstep(.59,.91,n.z*topSide)
             *smoothstep(.14,.91,Snow+.18*grit+.28*cavity+.83*climate-.65*lip-.50*oil-.27*repaired);
colour = lerp(colour,float3(.24,.166,.088),silicate*.38);
colour *= 1.-.21*water-.18*cinder;
colour = lerp(colour,float3(.52,.59,.668)*(1.+.16*grit),snow*.91);
rough += .22*silicate+.056*cinder;
rough = lerp(rough,max(.205,rough*.57),water);
rough = lerp(rough,.108,drop*water*nearView);
rough = lerp(rough,.747,snow);
metal *= (1.-.51*silicate)*(1.-snow);
float3 gradient = rise*strength+bead*(water*.276*nearView);
gradient = gradient-n*dot(n,gradient);
NormalLS = normalize(n+gradient*(1.-.68*snow));
Roughness = clamp(rough,.115,.918);
Metallic = saturate(metal);
Ambient = clamp(shade,.085,1.);
return saturate(colour);
"""



def validate(source=SOURCE):
    doc = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    if doc["origin_m"] != [-11.2,-11.2,-1.] or doc["span_m"] != [25.6,22.4,6.]:
        raise ValueError("Projected coordinates no longer match the shader")
    refit = source.parent / "wyvern_refit"
    palette = json.loads((refit / "manifest.json").read_text(encoding="utf-8"))["palette"]
    if not 2_700_000 < doc["triangles"] < 3_100_000:
        raise ValueError("Incomplete hull projection")
    for key, size in (("Flightline",4096), ("Residue",1024)):
        entry = doc["maps"][key]
        src = source / entry["filename"]
        data = src.read_bytes()
        if data[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">IIBB", data[16:26]) != (size,size,8,6):
            raise ValueError(f"Expected an RGBA8 {size}x{size} image at {src}")
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(f"Map digest mismatch for {src}")
    return palette, doc["maps"]


def _texture(unreal, label, entry):
    task = unreal.AssetImportTask()
    name = "T_Wyv_" + label
    task.filename = str(SOURCE / entry["filename"])
    task.destination_path = FOLDER
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = unreal.EditorAssetLibrary.load_asset(f"{FOLDER}/{name}")
    if not tex:
        raise RuntimeError("Texture import failed for " + name)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_no_alpha", False)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    tex.set_editor_property("lod_bias", 0)
    tex.set_editor_property("max_texture_size", 0)
    tex.set_editor_property("never_stream", True)
    tex.set_editor_property("virtual_texture_streaming", False)
    tex.set_editor_property("filter", unreal.TextureFilter.TF_DEFAULT)
    if not unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + name)
    return tex


def build(palette, masks):
    import unreal
    import tiered_materials as tm
    import build_sc_ship_materials as library
    import import_wyvern_refit as kit

    assets = unreal.EditorAssetLibrary
    assets.make_directory(FOLDER)
    sampler = unreal.MaterialSamplerType
    stock = "T_ScHullPanelLight4k_"
    textures = []
    for param, kind in (("Col",sampler.SAMPLERTYPE_COLOR), ("Nor",sampler.SAMPLERTYPE_NORMAL),
                        ("Rough",sampler.SAMPLERTYPE_GRAYSCALE), ("AO",sampler.SAMPLERTYPE_GRAYSCALE)):
        name = f"{library.TEX_FOLDER}/{stock}{param}"
        source = assets.load_asset(name)
        if not source:
            raise RuntimeError("Expected the existing ship panel library at " + name)
        textures.append(("T"+param, source, kind))
    for param, key in (("TMap","Flightline"), ("TFinish","Residue")):
        tex = _texture(unreal,key,masks[key])
        textures.append((param, tex, sampler.SAMPLERTYPE_MASKS))

    material, path = tm._material_asset(FOLDER,"M_WyvernFinish",fresh=False)
    material.set_editor_property("blend_mode",unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property("shading_model",unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    material.set_editor_property("tangent_space_normal",False)
    tm._enable_mesh_usages(material)

    def link(src, src_pin, dest, dest_pin):
        if not unreal.MaterialEditingLibrary.connect_material_expressions(src, src_pin, dest, dest_pin):
            raise RuntimeError(f"Wire failed from {src_pin} to {dest_pin}")

    def bind(src, pin, prop):
        if not unreal.MaterialEditingLibrary.connect_material_property(src, pin, prop):
            raise RuntimeError(f"Could not bind {pin} -> {prop}")

    # Transform before demoting to float in the custom expression. This
    # keeps the printed edge marks stable over large planetary distances.
    wp = tm._expr(material,unreal.MaterialExpressionWorldPosition,-1710,-540)
    local = tm._expr(material,unreal.MaterialExpressionTransformPosition,-1330,-540)
    local.set_editor_property("transform_source_type",unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    local.set_editor_property("transform_type",unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    link(wp,"",local,"")
    n = tm._expr(material,unreal.MaterialExpressionVertexNormalWS,-1710,-390)
    nor = tm._expr(material,unreal.MaterialExpressionTransform,-1330,-390)
    nor.set_editor_property("transform_source_type",unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    nor.set_editor_property("transform_type",unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    link(n,"",nor,"")
    data = [("LocalCm",local,""), ("LocalNor",nor,""),
            ("WearRGB",tm._expr(material,unreal.MaterialExpressionVertexColor,-1330,-245),""),
            ("ViewDepthCm",tm._expr(material,unreal.MaterialExpressionPixelDepth,-1330,-88),""),
            ("Pigment",tm._vector_param(material,"Pigment",(.24,.31,.39,1.),-1330,42),"")]
    defaults = (("PanelM",4.),("MetalBase",.421),("RoughBase",.42),("trimWeight",0.),("Rubber",0.))
    for i,(label, default) in enumerate(defaults):
        data.append((label,tm._scalar_param(material,label,default,-1330,220+i*119),""))
    for i,label in enumerate(("Wetness","Dust","Snow","RecentHeat","Hardware")):
        data.append((label,tm._cpd_scalar_param(material,"CPD_"+label,8+i,0.,-1330,875+i*119),""))
    for i,(label, texture, kind) in enumerate(textures):
        data.append((label,tm._tex_obj_param(material,label,texture,kind,-1160,1565+i*204),""))
    custom = unreal.CustomMaterialOutputType
    outputs = [("NormalLS",custom.CMOT_FLOAT3),("Roughness",custom.CMOT_FLOAT1),
               ("Metallic",custom.CMOT_FLOAT1),("Ambient",custom.CMOT_FLOAT1)]
    node = tm._custom_node(material,COAT,custom.CMOT_FLOAT3,data,-580,440,outputs)
    world = tm._expr(material,unreal.MaterialExpressionTransform,-270,730)
    world.set_editor_property("transform_source_type",unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
    world.set_editor_property("transform_type",unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    link(node,"NormalLS",world,"")
    p = unreal.MaterialProperty
    bind(node,"",p.MP_BASE_COLOR)
    bind(node,"Roughness",p.MP_ROUGHNESS)
    bind(node,"Metallic",p.MP_METALLIC)
    bind(node,"Ambient",p.MP_AMBIENT_OCCLUSION)
    bind(tm._scalar_param(material,"CoatSpecular",.36,-270,560),"",p.MP_SPECULAR)
    bind(world,"",p.MP_NORMAL)
    tm._finish_material(material,path)

    for key, rgb in kit.PAINT.items():
        _, rough, metal = palette[key]
        trim = key in {"Carbon","Seal","Steel","Bronze"}
        if not trim:
            # Armour is painted, not anodised: with the palette's gloss the sun bleached every
            # colour on an upper face to the same pale grey. Bare metal shows where paint is gone.
            rough, metal = max(.60,rough+.15), .3*metal
        settings = {"PanelM":.84 if trim else 4., "MetalBase":metal, "RoughBase":rough,
                    "trimWeight":float(trim), "Rubber":float(key in {"Seal","Carbon"})}
        name = PREFIX+key
        item = library._create_mi(FOLDER,name,material,settings,{"Pigment":(*rgb,1.)},{})
        if not item or not assets.does_asset_exist(f"{FOLDER}/{name}"):
            raise RuntimeError("Missing fitted finish " + name)
    unreal.log(f"[Wyvern Finish] Two packed masks, one master and {len(kit.PAINT)} material instances saved.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run",action="store_true")
    args = parser.parse_args(argv)
    palette, masks = validate()
    if args.dry_run:
        print("[Wyvern Finish] Dry run passed")
    else:
        build(palette,masks)


if __name__ == "__main__":
    main()

