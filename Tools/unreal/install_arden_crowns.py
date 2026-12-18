"""Add a view-dependent, mip-filtered canopy to the Grove41 parent.

The view's optical path samples the same rooted crown field at three
elevations. A fourth projection follows the light. The parent still resolves
species, local ecology, projected extinction and the live tree residency mask.
No vegetation transforms, model draw distances or atlas pages change.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import install_arden_grove as grove
import specialize_ground as sg

GEN = HERE.parents[1]/"SourceAssets/generated/arden_crowns"
FAMILY = {"_Grove41":"_Crowns41"}
TAG = "// Arden 34 projected canopy of "
TEX = "TCrowns34"
NAME = "T_ArdenCrownOptics34"
FOLDER = "/Game/Planet/Growth"

RAYS = r"""
                // Drop the dominant radial component before the planar
                // lookup. The 1,536 m texture divides the 3,072 m world
                // tile. Projection uses the datum beneath the mesh so that
                // trees stay upright as ground LOD changes.
                float3 eyeT = swardView-up*dot(swardView,up);
                float3 sunT = key-up*dot(key,up);
                float3 absUp = abs(up);
                float3 keep = (absUp.x>=axis) ? float3(1.,0.,0.) :
                              (absUp.y>=axis) ? float3(0.,1.,0.) : float3(0.,0.,1.);
                float3 planeX = float3(0.,0.,1.)*keep.x+float3(1.,0.,0.)*(1.-keep.x);
                float3 planeY = float3(0.,0.,1.)*keep.y+float3(0.,1.,0.)*(1.-keep.y);
                float3 foot = P*.01-up*height;
                float2 root = float2(dot(planeX,foot),dot(planeY,foot));
                float2 eyeD = float2(dot(planeX,eyeT),dot(planeY,eyeT))/max(.17,mu);
                float2 sunD = float2(dot(planeX,sunT),dot(planeY,sunT))/max(.19,sunlight);
                float dEdge = axis-max(dot(absUp,planeX),dot(absUp,planeY));
                float grain = smoothstep(0.,.0022,dEdge)*(1.-smoothstep(6.,16.,pxMinor));
                float4 crown = float4(.5,.5,.40516*.482,.40516);
                float penumbra = .40516;
                [branch] if (grain>.001)
                {
                    // The upper canopy faces the camera. Its footprint at
                    // low elevation is finer than that of the soil beneath.
                    // Explicit LOD remains stable over live/absent tile edges.
                    float mip = max(0.,log2(max(.125,pxMinor*1.079)));
                    float sizeM = lerp(.78,1.05,Extra.y)*lerp(.88,1.09,coneRatio);
                    float4 top = Texture2DSampleLevel(TCrowns34,TGrassDSampler,
                        (root+eyeD*(sizeM*14.2))*(1./1536.),mip);
                    float4 mid = Texture2DSampleLevel(TCrowns34,TGrassDSampler,
                        (root+eyeD*(sizeM*10.8))*(1./1536.),mip);
                    float4 low = Texture2DSampleLevel(TCrowns34,TGrassDSampler,
                        (root+eyeD*(sizeM*7.4))*(1./1536.),mip);
                    penumbra = Texture2DSampleLevel(TCrowns34,TGrassDSampler,
                        (root+sunD*(sizeM*10.8))*(1./1536.),mip+.24).w;
                    crown = .31*top+.47*mid+.22*low;
                }
                // Preserve the area mean of each optical family regardless
                // of how many of the three projections happen to overlap.
                float peaks = grain*(crown.w-.40516);
                float edgeGain = min(extinction.x/.40516,(1.-extinction.x)/.59484);
                float closure = saturate(extinction.x + edgeGain*peaks*lerp(2.,1.15,mu));
                alpha = missing*closure;
                float day = smoothstep(.015,.23,sunlight);
                float lightGain = min(extinction.y/.40516,(1.-extinction.y)/.59484);
                float shadow = saturate(extinction.y+lightGain*grain*(penumbra-.40516)*1.32);
                float shade = missing*shadow*day;
                float3 lateral = planeX*(2.*crown.r-1.)+planeY*(2.*crown.g-1.);
                float3 tangent = lateral-up*dot(lateral,up);
                float3 n = normalize(lerp(N,up,.74)+grain*tangent*1.85);
                float lightEdge = clamp(dot(tangent,key),-.6,.6);
                float tint = grain*(crown.b-.482*crown.w);
                float stands = clamp(1.+.38*(grove-.5)+.48*(stand-.5)+3.2*tint
                    +grain*lightEdge*.54+.16*peaks,.27,1.84);
                float3 leaf = lerp(float3(.0321,.0451,.0121),float3(.0325,.0399,.0171),coneRatio);
                float3 lit = leaf*stands*(1.+.13*day*dot(key,swardView));
                // Sunlit outer branchlets, cooler bases, with no emissive term.
                lit *= lerp(float3(.79,.93,1.02),float3(1.22,1.06,.92),saturate(.5+3.*tint+lightEdge));
                groveGround = lerp(groveGround*(1.-.64*shade),lit,alpha);
                Normal = normalize(lerp(Normal,n,alpha));
                AO = lerp(AO,clamp(.87-.28*extinction.x+.32*peaks,.44,1.),alpha);
                Rough = lerp(Rough,.85,alpha);
                SpecularLevel = lerp(SpecularLevel,.12,alpha);"""


def transform(parent,kind):
    expected = next((key for key,value in grove.FAMILY.items() if value == kind),None)
    if (kind not in FAMILY or not expected or not parent.startswith(grove.TAG+expected+" ")
            or parent.count(grove.COMPOSITE.rstrip())!=1 or TEX in parent):
        raise ValueError("Expected the original live-tree program at "+kind)
    for token in ("float pxMinor = ", "float3 P = Tone.TileF3(", "float height = UV2.y;"):
        if parent.count(token)!=1:
            raise ValueError("Missing position or footprint "+token)
    a=parent.index("                // One metric crown field")
    b=parent.index("                SpecularLevel = lerp(SpecularLevel,.15,alpha);",a)
    b=parent.index("\n",b)
    return TAG+kind+" "+sha256(parent.encode()).hexdigest()+"\n"+parent[:a]+RAYS+parent[b:]


def check_data():
    img = GEN/"crown_optics.png"
    meta=json.loads((GEN/"optics.json").read_text())
    raw=img.read_bytes()
    if (sha256(raw).hexdigest()!=meta["sha256"] or meta["metres"]!=1536.
            or any(int.from_bytes(raw[p:p+4],"big")!=2048 for p in (16,20))
            or raw[:8]!=b"\x89PNG\r\n\x1a\n" or raw[24:26]!=b"\x08\x06"
            or meta["size"]!=2048 or meta["pitch"]!=16 or abs(meta["alpha"]-.40516)>.0001
            or abs(meta["brightness"]-.482)>.0001):
        raise ValueError("Changed crown profile, recalibrate projected area")
    return img,meta["sha256"]


def optics(ue):
    from import_downloaded_megascans import import_scan_texture
    img,digest=check_data()
    lib=ue.EditorAssetLibrary
    path=FOLDER+"/"+NAME
    if lib.does_asset_exist(path):
        texture=lib.load_asset(path)
        if lib.get_metadata_tag(texture,"OpticalProfile")!=digest:
            raise ValueError("Unexpected optical field at "+path)
    else:
        texture=import_scan_texture(img,FOLDER,NAME,"ormh",2048)
        texture.set_editor_property("srgb",False)
        texture.set_editor_property("compression_settings",ue.TextureCompressionSettings.TC_BC7)
        texture.set_editor_property("compression_no_alpha",False)
        texture.set_editor_property("mip_gen_settings",ue.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        lib.set_metadata_tag(texture,"OpticalProfile",digest)
        if not lib.save_loaded_asset(texture,only_if_is_dirty=False):
            raise RuntimeError("Cannot save crown optics")
    if (not texture or texture.get_editor_property("srgb")
            or texture.get_editor_property("mip_gen_settings")!=ue.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE
            or texture.get_editor_property("compression_no_alpha")
            or texture.get_editor_property("compression_settings")!=ue.TextureCompressionSettings.TC_BC7):
        raise RuntimeError("Invalid crown texture properties")
    return texture


def install(ue):
    assets=ue.EditorAssetLibrary
    edit=ue.MaterialEditingLibrary
    atlas=optics(ue)
    for suffix,source in grove.FAMILY.items():
        parent=grove.ROOT+source
        path=grove.ROOT+FAMILY[source]
        root,pins,old=sg.graph(ue,parent)
        if old!=grove.transform(sg.graph(ue,grove.ROOT+suffix)[2],suffix):
            raise RuntimeError("Rebuild Grove from the current survey before projecting crowns")
        target=transform(old,source)
        exists=assets.does_asset_exist(path)
        if not exists and not assets.duplicate_asset(parent,path):
            raise RuntimeError("Cannot duplicate "+parent)
        shader,links,code=sg.graph(ue,path)
        if (shader==root or shader.get_path_name().split(".",1)[0]!=path
                or (not exists and code!=old) or (exists and not code.startswith(TAG))):
            raise RuntimeError("Unrecognized crown parent at "+path)
        mat=assets.load_asset(path)
        if not exists:
            args=list(shader.get_editor_property("inputs"))
            pin=ue.CustomInput()
            pin.set_editor_property("input_name",TEX)
            shader.set_editor_property("inputs",args+[pin])
            image=edit.create_material_expression(mat,ue.MaterialExpressionTextureObject,-1490,8440)
            image.set_editor_property("texture",atlas)
            image.set_editor_property("sampler_type",ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            if not edit.connect_material_expressions(image,"",shader,TEX):
                raise RuntimeError("Could not connect "+TEX)
            shader,links,_=sg.graph(ue,path)
        if (list(links)!=[*pins,TEX] or links[TEX].get_editor_property("texture")!=atlas
                or any(sg.signature(ue,links[k])!=sg.signature(ue,pins[k]) for k in pins)):
            raise RuntimeError("Unknown crown binding at "+path)
        if code!=target:
            if exists:
                from pbr_snapshot import editor_snapshot
                editor_snapshot(ue,[path],"arden_crowns34")
            shader.set_editor_property("code", target)
            if sg.graph(ue,path)[2]!=target or sg.graph(ue,parent)[2]!=old:
                raise RuntimeError("Broken projection at "+path)
            edit.recompile_material(mat)
            if not assets.save_asset(path,only_if_is_dirty=False):
                raise RuntimeError("Cannot save "+path)
        ue.log("[ArdenCrowns] Verified "+path)


if __name__=="__main__":
    try:
        import unreal
    except ImportError:
        print(check_data())
    else:
        install(unreal)
