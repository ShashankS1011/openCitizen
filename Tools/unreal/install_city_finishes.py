"""Install the opt-in small craft surfaces, isolated from all vehicle materials.

No changes to the tiered material or any of its instances. The stockroom
casts and lathe parts have known real dimensions, a metal F0 and a separate
dielectric tarnish colour. Stamp the local-space maps before the age patina
so new tool marks remain distinct even on a well-used fixture.
"""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/"SourceAssets/generated/city_finishes"
FOLDER="/Game/Materials/PBR/SettlementCraft"
MASTER="M_SettlementCraft"
# Field, linear reflectance, oxide/glaze, metal, central roughness, slope multiplier
LOOKS={
    "CopperBrass":      ("Turned", (.873,.546,.188), (.217,.121,.036), .861,.322,1.18),
    "BrushedTitanium":  ("Turned", (.492,.514,.542), (.151,.194,.212), .896,.365,1.08),
    "BrushedSteel":     ("Turned", (.578,.606,.645), (.142,.158,.163), .872,.314,1.26),
    "ChromePolished":   ("Turned", (.628,.683,.727), (.154,.163,.186), .933,.209,.62),
    "AnodizedBronze":   ("Foundry",(.515,.262,.091), (.079,.167,.138), .753,.416,.91),
    "CastIronDark":     ("Foundry",(.109,.128,.141), (.084,.059,.041), .692,.487,1.04),
    "ForgedGunmetal":   ("Foundry",(.183,.193,.201), (.135,.083,.046), .771,.446,1.05),
    "GlazedCeramicWhite":("Kiln",  (.763,.722,.613), (.348,.203,.091), .0,.246,1.02),
    "AurelianSlip":     ("Kiln",   (.794,.756,.665), (.378,.185,.056), .0,.231,1.16),
    "DeepBlue":         ("Kiln",   (.027,.107,.172), (.037,.297,.264), .0,.213,1.13),
    "BrickSlip":        ("Kiln",   (.371,.119,.061), (.641,.291,.106), .0,.387,1.32),
}
PITCH={"Turned":416., "Foundry":542., "Kiln":312.}

SHADE="""
// LP in local centimetres prevents texture swimming during orbital travel.
// Source mesh normals are interpolated before applying the three gradients.
float3 s=max(float3(length(BasisX),length(BasisY),length(BasisZ)),1e-5);
float3 ex=BasisX/s.x,ey=BasisY/s.y,ez=BasisZ/s.z;
float3 n=normalize(GeometricNormal+float3(0.,0.,1e-7));
float3 ln=float3(dot(n,ex),dot(n,ey),dot(n,ez));
float3 weight=ln*ln;
weight*=weight;
weight=weight/max(1.e-6,weight.x+weight.y+weight.z);
float3 pt=LP*(s*(10./max(1.,PeriodMM)));
float seed=InstanceSeed>=0. ? InstanceSeed : max(PieceSeed,0.);
pt+=frac(seed*float3(2.671,4.128,7.737));
// Keep horizontal tooling continuous around a change of axis. Use coarse
// mips for projected subpixel grain and retain its mean roughness.
float2 x=pt.yz,y=pt.xz,z=pt.xy;
float4 surface=Texture2DSample(Field,FieldSampler,x)*weight.x
             + Texture2DSample(Field,FieldSampler,y)*weight.y
             + Texture2DSample(Field,FieldSampler,z)*weight.z;
float2 tx=Texture2DSample(Cut,CutSampler,x).rg*2.-1.;
float2 ty=Texture2DSample(Cut,CutSampler,y).rg*2.-1.;
float2 tz=Texture2DSample(Cut,CutSampler,z).rg*2.-1.;
// BC5 carries the exact signed X/Y slopes at 3.5 times their physical
// gradient. Unproject each pair before averaging, without normal seams.
tx*=rsqrt(max(1.-dot(tx,tx),.04));
ty*=rsqrt(max(1.-dot(ty,ty),.04));
tz*=rsqrt(max(1.-dot(tz,tz),.04));
float3 slope=(float3(0.,tx)*weight.x+float3(ty.x,0.,ty.y)*weight.y+float3(tz,0.)*weight.z)*(Relief/3.5);
float3 worldTilt=slope.x*ex+slope.y*ey+slope.z*ez;
ShadingNormal=normalize(n+worldTilt-n*dot(n,worldTilt));
float valley=saturate((surface.a-.50)*2.);
float tarnish=saturate(surface.b*(.89+.22*seed));
float exposed=1.-tarnish;
Metallic=saturate(Metal*exposed);
Roughness=clamp(Polish+.47*(surface.g-.47)+.093*tarnish+.041*valley,.145,.865);
Occlusion=saturate(1.-valley*.393);
return saturate(lerp(Age.rgb,Reflectance.rgb,exposed)*(.54+.55*surface.r));
"""


def validate(directory=SOURCE):
    receipt=json.loads((directory/"finish.json").read_text())
    if (receipt.get("schema")!="settlement_craft_v1" or receipt["size"]!=1024 or receipt["normal_gain"]!=3.5
            or set(receipt["finishes"])!=set(PITCH)):
        raise ValueError("Stale surface receipt")
    for key,pitch in PITCH.items():
        table=receipt["finishes"][key]
        if table["pitch_mm"]!=pitch:
            raise ValueError(f"Incorrect physical size {key}")
        for channel,mode in (("Surface",6),("Normal",2)):
            data=(directory/f"{key}_{channel}.png").read_bytes()
            if (data[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">IIBB",data[16:26])!=(1024,1024,8,mode)
                    or sha256(data).hexdigest()!=table[channel]):
                raise ValueError(f"Unrecognized {key} {channel}")
    return receipt


def master(u,m,material,cut):
    mat,path=m._material_asset(FOLDER,MASTER,fresh=False)
    m._enable_mesh_usages(mat,include_nanite=True)
    mat.set_editor_property("tangent_space_normal",False)
    world=m._expr(mat,u.MaterialExpressionWorldPosition,-1470,-784)
    lp=m._expr(mat,u.MaterialExpressionTransformPosition,-1160,-786)
    xfm=u.MaterialPositionTransformSource
    lp.set_editor_property("transform_source_type",xfm.TRANSFORMPOSSOURCE_WORLD)
    lp.set_editor_property("transform_type",xfm.TRANSFORMPOSSOURCE_LOCAL)
    m._connect(world,"",lp,"")
    inputs={"LP":lp}
    for k,name in enumerate("XYZ"):
        y=-629+k*135
        axis=m._expr(mat,u.MaterialExpressionConstant3Vector,-1470,y)
        direction=[0.,0.,0.,0.]
        direction[k]=1.
        axis.set_editor_property("constant",u.LinearColor(*direction))
        basis=m._expr(mat,u.MaterialExpressionTransform,-1160,y)
        basis.set_editor_property("transform_source_type",u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
        basis.set_editor_property("transform_type",u.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        m._connect(axis,"",basis,"")
        inputs["Basis"+name]=basis
    inputs.update(GeometricNormal=m._expr(mat,u.MaterialExpressionVertexNormalWS,-1160,-178),
                  InstanceSeed=m._custom_data_expr(mat,5,-1.,-1160,-40),
                  PieceSeed=m._cpd_scalar_param(mat,"CPD_WeatherSeed",5,-1.,-1160,120),
                  Field=m._tex_obj_param(mat,"Field",material,u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,-1160,300),
                  Cut=m._tex_obj_param(mat,"Cut",cut,u.MaterialSamplerType.SAMPLERTYPE_NORMAL,-1160,555))
    for i,(key,value) in enumerate((("PeriodMM",416.),("Relief",1.),("Polish",.35),("Metal",.89))):
        inputs[key]=m._scalar_param(mat,key,value,-740,-707+i*136)
    inputs["Reflectance"]=m._vector_param(mat,"Reflectance",(.8,.5,.19,1.),-740,-110)
    inputs["Age"]=m._vector_param(mat,"Age",(.3,.15,.09,1.),-740,165)
    c=u.CustomMaterialOutputType
    node=m._custom_node(mat,SHADE,c.CMOT_FLOAT3,[(key,value,"") for key,value in inputs.items()],
         -300,-208,extra_outputs=[("Metallic",c.CMOT_FLOAT1),("Roughness",c.CMOT_FLOAT1),
                                  ("ShadingNormal",c.CMOT_FLOAT3),("Occlusion",c.CMOT_FLOAT1)])
    prop=u.MaterialProperty
    for pin,key in (("return",prop.MP_BASE_COLOR),("Roughness",prop.MP_ROUGHNESS),
                    ("Metallic",prop.MP_METALLIC),("ShadingNormal",prop.MP_NORMAL),("Occlusion",prop.MP_AMBIENT_OCCLUSION)):
        if not u.MaterialEditingLibrary.connect_material_property(node,pin,key):
            raise RuntimeError("Unwired property "+pin)
    return m._finish_material(mat,path)
def install(u,m):
    assets,edit=u.EditorAssetLibrary,u.MaterialEditingLibrary
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)
    fields={}
    for key in PITCH:
        maps=[]
        for channel in ("Surface","Normal"):
            name=f"T_Craft_{key}_{channel}"
            mode="normal_dx" if channel=="Normal" else "color"
            tex=m.import_texture(SOURCE/f"{key}_{channel}.png",FOLDER,name,mode,force=True)
            if channel=="Surface":
                tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_BC7)
                tex.set_editor_property("srgb",False)
                tex.set_editor_property("compression_no_alpha",False)
                tex.set_editor_property("mip_gen_settings",u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
                if not assets.save_asset(FOLDER+"/"+name,only_if_is_dirty=False):
                    raise RuntimeError("Could not save "+name)
            fmt=u.TextureCompressionSettings
            expected=fmt.TC_NORMALMAP if channel=="Normal" else fmt.TC_BC7
            if (tex.get_editor_property("srgb") or tex.get_editor_property("lod_bias")!=0
                    or tex.get_editor_property("compression_settings")!=expected
                    or (channel=="Surface" and tex.get_editor_property("compression_no_alpha"))
                    or (channel=="Normal" and tex.get_editor_property("flip_green_channel"))):
                raise RuntimeError("Bad channel settings "+name)
            maps.append(tex)
        fields[key]=maps
    parent=master(u,m,*fields["Turned"])
    for name,(key,tint,age,metal,rough,relief) in LOOKS.items():
        scalars={"PeriodMM":PITCH[key],"Metal":metal,"Polish":rough,"Relief":relief}
        vectors={"Reflectance":(*tint,1.),"Age":(*age,1.)}
        textures=dict(zip(("Field","Cut"),fields[key]))
        instance=m.create_material_instance(FOLDER,"MI_Craft_"+name,parent,scalars,vectors,textures)
        for slot,texture in textures.items():
            if edit.get_material_instance_texture_parameter_value(instance,slot)!=texture:
                raise RuntimeError(f"Wrong {slot} in {name}")
        for slot,value in scalars.items():
            if abs(edit.get_material_instance_scalar_parameter_value(instance,slot)-value)>.0001:
                raise RuntimeError(f"Uncalibrated {slot} in {name}")
        for slot,value in vectors.items():
            color=edit.get_material_instance_vector_parameter_value(instance,slot)
            if max(abs(a-b) for a,b in zip((color.r,color.g,color.b),value))>.0001:
                raise RuntimeError(f"Changed colour {slot} in {name}")
    u.log(f"[craft-finish] verified {len(LOOKS)} instances of {MASTER}, 6 textures")


def main():
    validate()
    try:
        import unreal
    except ImportError:
        print(f"Verified {len(PITCH)} surfaces, {len(LOOKS)} calibrated finishes")
        return
    sys.path.insert(0,str(HERE))
    import tiered_materials
    install(unreal,tiered_materials)


if __name__=="__main__":
    main()
