"""Register site-specific artwork without modifying any shared sign, mesh or station.

Offline: python3 -B Tools/unreal/install_site_enamels.py
Editor: -ExecutePythonScript=.../Tools/unreal/install_site_enamels.py
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from struct import unpack
import sys


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/"SourceAssets/pbr_library/enamels"
FOLDER = "/Game/Materials/PBR/Enamels"
LIGHT = {"Dune_Field": 1.55, "Dune_Urban": 2.7, "Port_Field": 2.3,
         "Port_Urban": 4.0, "Service_Field": 1.8, "Service_Urban": 3.2}


# The static and instanced seed channels are identical to tiered_materials.
# Each painted banner has local coordinates in a 984 x 368 px window. Move
# the whole pair of banners by the same number of cells, wrapping at 8.
# Direction signs, service labels and both 2048 px trims retain their own UVs.
ENAMEL = """
float choice = saturate(InstanceSeed >= 0.0 ? InstanceSeed : PieceSeed);
float2 px = ArtworkUV * 2048.0;
float2 cell = floor(px / float2(1016.0, 392.0));
float first = cell.x + cell.y * 2.0;
float phase = floor(min(7.0, choice*8.0));
float dest = first + phase;
dest -= floor(dest * 0.125) * 8.0;
float row = floor(dest * 0.5);
float2 replacement = float2(dest - row*2.0, row);
float2 offset = (replacement - cell) * float2(1016.0, 392.0);
float move = TurnBanners * (px.y < 1584.0 ? 1.0 : 0.0);
float2 coords = ArtworkUV + offset * (move / 2048.0);
float3 ink = Texture2DSample(EnamelMap, EnamelMapSampler, coords).rgb;
float gloss = smoothstep(0.16, 0.79, ink.r) * saturate(0.46 + ink.r - ink.b);
float value = dot(ink, float3(0.27, 0.62, 0.11));
Polish = lerp(0.51, 0.27, gloss);
Leaf = gloss * 0.48;
Glow = ink * Candle * (0.18 + 0.82*smoothstep(0.02, 0.44, value));
return ink * (0.53 + 0.13*gloss);
"""


def validate(folder=SOURCE):
    record = json.loads((folder/"enamels.json").read_bytes())
    if set(record) != {name+".png" for name in LIGHT}:
        raise ValueError("Missing or extra group in artwork manifest")
    for file, claimed in record.items():
        data = (folder/file).read_bytes()
        if (data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR"
                or unpack(">IIBB",data[16:26]) != (2048,2048,8,2)
                or sha256(data).hexdigest() != claimed):
            raise ValueError("Damaged plate "+file)
    if len(set(record.values())) != len(record):
        raise ValueError("Reused plate")


def master(u,m,default):
    mat,path = m._material_asset(FOLDER, "M_SiteEnamel", fresh=False)
    m._enable_mesh_usages(mat,include_nanite=True)
    c = u.CustomMaterialOutputType
    uv = m._expr(mat,u.MaterialExpressionTextureCoordinate,-843,-350)
    tex = m._tex_obj_param(mat,"EnamelMap",default,u.MaterialSamplerType.SAMPLERTYPE_COLOR,-843,-140)
    inst = m._custom_data_expr(mat,5,-1.,-843,58)
    piece = m._cpd_scalar_param(mat,"CPD_WeatherSeed",5,-1.,-843,225)
    vary = m._scalar_param(mat,"TurnBanners",0.,-843,418)
    light = m._scalar_param(mat,"Candle",2.,-843,608)
    node = m._custom_node(mat,ENAMEL,c.CMOT_FLOAT3,
        [("ArtworkUV",uv,""),("EnamelMap",tex,""),("InstanceSeed",inst,""),
         ("PieceSeed",piece,""),("TurnBanners",vary,""),("Candle",light,"")],
        -360,-224,extra_outputs=[("Glow",c.CMOT_FLOAT3),("Polish",c.CMOT_FLOAT1),("Leaf",c.CMOT_FLOAT1)])
    prop = u.MaterialProperty
    for pin,key in (("return",prop.MP_BASE_COLOR),("Glow",prop.MP_EMISSIVE_COLOR),
                    ("Polish",prop.MP_ROUGHNESS),("Leaf",prop.MP_METALLIC)):
        if not u.MaterialEditingLibrary.connect_material_property(node,pin,key):
            raise RuntimeError("Unwired enamel property "+pin)
    return m._finish_material(mat,path)


def install(u,m):
    assets = u.EditorAssetLibrary
    edit = u.MaterialEditingLibrary
    if not assets.does_directory_exist(FOLDER):
        assets.make_directory(FOLDER)
    textures={}
    for name in LIGHT:
        package="T_Enamel_"+name
        tex=m.import_texture(SOURCE/(name+".png"),FOLDER,package,"color",force=True)
        tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property("never_stream",False)
        if not assets.save_asset(FOLDER+"/"+package,only_if_is_dirty=False):
            raise RuntimeError("Save failed "+name)
        if not tex.get_editor_property("srgb") or tex.get_editor_property("lod_bias")!=0:
            raise RuntimeError("Bad texture settings "+name)
        textures[name]=tex
    parent=master(u,m,textures["Port_Field"])
    for name,candle in LIGHT.items():
        vary = float(name in ("Port_Field","Dune_Field"))
        plate = m.create_material_instance(FOLDER,"MI_Enamel_"+name,parent,
                scalars={"Candle":candle,"TurnBanners":vary},textures={"EnamelMap":textures[name]})
        effective = edit.get_material_instance_texture_parameter_value(plate,"EnamelMap")
        if not effective or effective.get_path_name()!=textures[name].get_path_name():
            raise RuntimeError("Wrong sheet on "+name)
        for key,expected in (("Candle",candle),("TurnBanners",vary)):
            if abs(edit.get_material_instance_scalar_parameter_value(plate,key)-expected)>1e-4:
                raise RuntimeError("Wrong setting on "+name+"."+key)
        u.log(f"[site-enamels] Verified {name} light={candle} banners={vary}")
    u.log("[site-enamels] Complete 6")


def main():
    validate()
    try:
        import unreal
    except ImportError:
        print("Verified six 2048 px sheets")
        return
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import tiered_materials
    install(unreal,tiered_materials)


if __name__ == "__main__":
    main()
