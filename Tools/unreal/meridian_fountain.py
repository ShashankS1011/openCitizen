"""Two small, self-contained water materials for the Meridian covered market.

No map, scene capture, custom vertex offset or new master dependencies. Local
coordinates are in TEXCOORD_0, so the same effects line up with every rotated
hall. Only the four ribbons use translucency. The pool writes ordinary depth.
This file is also importable in a plain Python validation process.
"""

from __future__ import annotations

from hashlib import sha256


BASIN = r"""
// UV.xy describes the real metre positions in the local flat water surface.
// The four weirs land at +/-1.719 m. The upper basin has no impact patches.
float2 p=(PoolUV-0.5)*4.4;
float2 a=abs(p);
float2 contact=(a.x>=a.y) ? float2(1.719,0.) : float2(0.,1.719);
float2 delta=p-contact*sign(p);
float radius=length(p);
float upper=1.0-smoothstep(1.0,1.16,radius);
float reach=length(delta);
float2 dir=delta/max(reach,0.001);
float front=(1.0-upper)*(1.0-smoothstep(0.19,0.94,reach));
// Keep incident ripples soft at a distance. Do not scroll the entire pool.
float band=1.0-smoothstep(0.022,0.069,length(fwidth(p)));
float2 axes=float2(dot(p,float2(9.3,3.5)),dot(p,float2(2.8,-16.1)));
float2 scroll=axes+Clock*float2(-2.81,4.15);
float2 swell=cos(scroll);
float2 n=0.027*float2(swell.x+swell.y*.47,swell.y-swell.x*.23);
float turn=reach*44.0-Clock*10.42+0.34*sin(scroll.y);
n+=dir*(front*0.107*band*cos(turn));
n+=band*(0.02+0.019*front)*sin(axes.yx*1.73+scroll);
float jet=length((a.x>a.y ? delta : delta.yx)*float2(1.8,0.69));
float bubbles=(1.-upper)*(1.-smoothstep(.034,.238,jet+0.022*sin(scroll.x*2.17)*band));
float fizz=0.5+0.5*sin(dot(p,float2(89.,137.))-Clock*16.1+sin(123.*p.y+Clock*4.9)*3.4);
float white=bubbles*(.68+band*(fizz-.5)*.47);
// A submerged radial tile course, displaced by the apparent water column.
// The subtly refracted mortar lines stay fixed to the bowl.
float2 bed=p-0.108*n;
float r=length(bed);
float2 arc=float2(8.5*r,atan2(bed.y,bed.x+1e-6)*7.6394373);
float2 edge=abs(frac(arc+.5)-.5);
float2 width=clamp(fwidth(arc),.02,.34);
float2 grout=1.-smoothstep(.011,.014+width,edge);
float seam=band*max(grout.x,grout.y);
float caustic=saturate(.51+.26*swell.x+.19*swell.y+.23*front*cos(turn));
float3 stone=lerp(float3(.018,.085,.090),float3(.074,.278,.248),caustic);
stone*=1.0-.39*seam;
stone*=.72+.28*smoothstep(.48,.86,radius);
float thread=band*pow(saturate(caustic),13.)*(.18+.63*front);
WaterNormal=normalize(float3(n,1.));
WaterRoughness=.079+.051*(1.-caustic)+.19*white;
WaterSpecular=.257;
WaterLight=float3(.022,.087,.089)*caustic+float3(.18,.27,.245)*thread+float3(.19,.276,.252)*white;
return lerp(stone,float3(.623,.832,.805),white);
"""


CASCADE = r"""
// PoolUV.x is fractional travel time, not vertical position.
// 1.45 metres of drop takes 0.544 s. A dyed particle follows the arc.
float t=saturate(PoolUV.x);
float across=PoolUV.y;
float path=t-Clock*1.839;
float thin=1.-smoothstep(.438,.5,abs(across-.5));
float band=1.-smoothstep(.015,.07,fwidth(across));
float falling=sin(49.*path+4.71*across);
float swirl=sin(23.*across+9.*path+1.3*falling);
float lanes=sin(92.*across+.84*swirl+1.24*sin(18.8*path));
float strand=band*lanes+(1.-band)*swirl*.48;
float taper=.5+.5*strand;
float crest=pow(saturate(.42+.34*strand+.24*falling+.13*swirl),5.);
float edge=1.-smoothstep(.0,.032,min(across,1.-across));
float contact=smoothstep(.866,.993,t);
float broad=.46+.21*falling+.17*swirl;
WaterNormal=normalize(float3(.083*falling+.028*strand,.133*strand+.037*swirl,1.));
WaterRoughness=.074+.056*(1.-taper)+contact*.17;
WaterSpecular=.257;
WaterOpacity=clamp(.119+thin*(.104+.139*taper+.071*broad)+.166*edge+.27*crest+.22*contact,.13,.69);
// Pixel-normal offset is zero without optical slopes. Keep thin sheets readable.
WaterRefraction=1.+thin*(.023+.012*broad);
WaterLight=float3(.047,.118,.132)*broad+float3(.47,.612,.624)*(crest+.29*contact+.23*edge);
return lerp(float3(.105,.307,.329),float3(.65,.891,.875),saturate(.61*crest+.29*contact+.27*taper));
"""


PINS=(
    ("WaterNormal", "CMOT_FLOAT3", "MP_NORMAL"),
    ("WaterRoughness", "CMOT_FLOAT1", "MP_ROUGHNESS"),
    ("WaterSpecular", "CMOT_FLOAT1", "MP_SPECULAR"),
    ("WaterLight", "CMOT_FLOAT3", "MP_EMISSIVE_COLOR"),
)
SHEET_PINS=(
    ("WaterOpacity", "CMOT_FLOAT1", "MP_OPACITY"),
    ("WaterRefraction", "CMOT_FLOAT1", "MP_REFRACTION"),
)
FALLBACK=("MI_PBR_WaterBasin_Opaque","MI_Glass_CanopyClear")


def material(u,folder,sheet):
    """Create a versioned additive asset. Never clear a working graph."""
    src=CASCADE if sheet else BASIN
    digest=sha256(("water2"+src).encode("utf8")).hexdigest()
    name=("M_Fall_" if sheet else "M_Basin_")+digest[:12]
    path=f"{folder}/Water/{name}"
    assets=u.EditorAssetLibrary
    edit=u.MaterialEditingLibrary
    if assets.does_asset_exist(path):
        m=assets.load_asset(path)
        if not m or assets.get_metadata_tag(m,"MeridianWater")!=digest:
            raise ValueError(f"Unrecognized water material at {path}")
        return m
    if not assets.does_directory_exist(folder+"/Water"):
        assets.make_directory(folder+"/Water")
    m=u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder+"/Water",u.Material,u.MaterialFactoryNew())
    if not m:
        raise RuntimeError(f"Unable to create {path}")
    edit.set_base_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES,True)
    if sheet:
        m.set_editor_property("blend_mode",u.BlendMode.BLEND_TRANSLUCENT)
        m.set_editor_property("two_sided",True)
        m.set_editor_property("translucency_lighting_mode",u.TranslucencyLightingMode.TLM_SURFACE)
        mode=getattr(getattr(u,"RefractionMode",None),"RM_PIXEL_NORMAL_OFFSET",None)
        if mode is not None:
            m.set_editor_property("refraction_method",mode)
    elif hasattr(u.MaterialUsage,"MATUSAGE_NANITE"):
        edit.set_base_material_usage(m,u.MaterialUsage.MATUSAGE_NANITE,True)

    uv=edit.create_material_expression(m,u.MaterialExpressionTextureCoordinate,-810,-140)
    clock=edit.create_material_expression(m,u.MaterialExpressionTime,-810,120)
    node=edit.create_material_expression(m,u.MaterialExpressionCustom,-513,-85)
    inputs=(("PoolUV",uv),("Clock",clock))
    entries=[]
    for key,_ in inputs:
        entry=u.CustomInput()
        entry.set_editor_property("input_name",key)
        entries.append(entry)
    pins=PINS+SHEET_PINS if sheet else PINS
    extra=[]
    for key,kind,_ in pins:
        entry=u.CustomOutput()
        entry.set_editor_property("output_name",key)
        entry.set_editor_property("output_type",getattr(u.CustomMaterialOutputType,kind))
        extra.append(entry)
    node.set_editor_property("inputs",entries)
    node.set_editor_property("additional_outputs",extra)
    node.set_editor_property("output_type",u.CustomMaterialOutputType.CMOT_FLOAT3)
    node.set_editor_property("code",src)
    for key,arg in inputs:
        if not edit.connect_material_expressions(arg,"",node,key):
            raise RuntimeError(f"Unconnected {path} {key}")
    for key,_,prop in (("","","MP_BASE_COLOR"),)+pins:
        if not edit.connect_material_property(node,key,getattr(u.MaterialProperty,prop)):
            raise RuntimeError(f"Unconnected {path} {prop}")
    edit.recompile_material(m)
    assets.set_metadata_tag(m,"MeridianWater",digest)
    if not assets.save_asset(path,only_if_is_dirty=False):
        raise RuntimeError(f"Failed saving {path}")
    return m


def bind(u,folder,static=False):
    """Check both fallback slots first, then bind the pair or both static materials."""
    from import_orbital_decks import MI_ROOT
    assets=u.EditorAssetLibrary
    rows=[]
    for sheet in (False,True):
        path=folder+"/SM_ms01_pool"+("_glass" if sheet else "")
        piece=assets.load_asset(path)
        base=assets.load_asset(f"{MI_ROOT}/{FALLBACK[sheet]}")
        if not base or not piece or len(piece.get_editor_property("static_materials"))!=1:
            raise RuntimeError(f"Missing water dependency or invalid slot count at {path}")
        rows.append((path,piece,base))
    choices=[fallback for _,_,fallback in rows]
    if not static:
        try:
            choices=[material(u,folder,sheet) for sheet in (False,True)]
        except Exception as exc:
            # Retain the two known-good materials on hosts with older Python bindings.
            u.log_warning(f"[MeridianShops] water fallback to static material pair: {exc}")
    for (path,piece,_),target in zip(rows,choices):
        if piece.get_material(0)!=target:
            piece.set_material(0,target)
            if piece.get_material(0)!=target or not assets.save_asset(path,only_if_is_dirty=False):
                raise RuntimeError(f"Cannot bind {path} to {target.get_name()}")
        u.log(f"[MeridianShops] verified {path} water={target.get_name()}")
