"""Import opaque fallen leaves, young plants and fruiting bodies for Arden."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
SRC = HERE.parents[1] / "SourceAssets"


# Dormant needles, scales, oak, maple, living sorrel, and stems
# use eight ribbons. Diffuse maps are addressed in the oak and maple charts.
# Foliage normals, the ribs of leaves, and cone scales come from real geometry.
WOODLAND_CODE = """
float stripIndex = floor(Key.x*8.);
float2 uv = saturate(float2((frac(Key.x*8.)-.051)/.898,(Key.y-.017)/.966));
float2 du = ddx(uv), dv = ddy(uv);
float sx = max(.0001,abs(du.x)+abs(dv.x));
float sy = max(.0001,abs(du.y)+abs(dv.y));
float ridge = 1.-smoothstep(.017,.071+sx,abs(uv.x-.5));
float rim = smoothstep(.36,.49+sx,abs(uv.x-.5));
float veinPhase = (uv.y-.46*abs(uv.x-.5))*46.;
float vein = pow(saturate(.5+.5*cos(veinPhase)),6.) * (1.-smoothstep(.03,.08,sy+.46*sx));
float grain = cos(173.*uv.x+sin(uv.y*6.)*.32)*sin(63.*uv.y)
            * (1.-smoothstep(.006,.031,sx)) * (1.-smoothstep(.01,.036,sy));
float moisture = saturate(SurfaceWater.x);
float age = saturate(Life.y+.215*Life.z);
float shade = saturate(Life.z);
float h = saturate(Life.x);
float3 tissue = float3(.114,.057,.019);
float transmission = .08;
float dryGloss = .76;
float foot = .76 + .24*smoothstep(0.,.17,h);
if (stripIndex == 0.)
{
    tissue = lerp(float3(.058,.063,.021),float3(.222,.110,.032),age*.78+.21*uv.y);
    tissue *= .81+.31*ridge+.11*uv.y;
}
else if (stripIndex == 1.)
{
    tissue = lerp(float3(.025,.012,.007),float3(.189,.083,.031),smoothstep(.12,.83,uv.y));
    tissue *= .72+.22*ridge+.31*rim+.25*uv.y;
    transmission = .025;
}
else if (stripIndex == 2. || stripIndex == 3.)
{
    float maple = stripIndex == 3. ? 1. : 0.;
    float3 col = stripIndex == 3. ? Texture2DSampleGrad(TMaple,TMapleSampler,uv,du,dv).rgb
                                  : Texture2DSampleGrad(TOak,TOakSampler,uv,du,dv).rgb;
    float y = dot(col,float3(.28,.61,.11));
    float patina = smoothstep(.22,.69, .24*age+.68*y+.082*uv.y);
    float3 tannin = lerp(float3(.037,.016,.006),float3(.236,.117,.032),patina);
    float3 summer = col*lerp(float3(.43,.294,.22),float3(.39,.331,.28),maple);
    tissue = lerp(summer,tannin,lerp(.54+.31*age,.17+.30*age,maple));
    tissue *= .73+.52*saturate(1.44*y);
    transmission = .16;
    dryGloss = .65;
}
else if (stripIndex == 4.)
{
    tissue = lerp(float3(.019,.081,.012),float3(.103,.215,.041),.37*age+.52*uv.y);
    tissue *= .84+.25*ridge+.157*vein+.23*rim;
    dryGloss = .51;
    transmission = .32;
    foot = .50+.50*smoothstep(0.,.48,h);
}
else
{
    tissue = lerp(float3(.102,.081,.031),float3(.34,.254,.139),uv.y);
    tissue *= .62+.38*smoothstep(.06,.6,h);
    transmission = .16;
}
float ice = smoothstep(.0,.95,SurfaceWater.y)*(.25+.75*h);
tissue *= (.74+.26*foot)*(1.-.26*shade)*(1.-.31*moisture)*(1.+grain*.147);
tissue = lerp(tissue,float3(.44,.497,.54),ice*.74);
Diffusion = tissue*transmission*(1.-ice);
Gloss = clamp(dryGloss-.23*moisture+.126*ice+.04*grain,.24,.92);
Ambient = foot*(1.-.39*shade);
return tissue;
"""


def main():
    import unreal as ue
    from build_content import import_texture
    from import_bank_plants import growth_material, import_growth, TARGET
    assets = ue.EditorAssetLibrary
    assets.make_directory(TARGET)
    scans=[]
    for pin, key in (("TOak","LeafSet016"),("TMaple","LeafSet027")):
        name="T_Woodland_"+key
        src=SRC/"ambientcg"/key/(key+"_1K-JPG_Color.jpg")
        path=TARGET+"/"+name
        tex=assets.load_asset(path) if assets.does_asset_exist(path) else import_texture(str(src),TARGET,name,"color")
        if not tex:
            raise RuntimeError(f"Missing {key}")
        # The custom UV remap cannot report density to the texture streamer.
        tex.set_editor_property("never_stream",True)
        tex.set_editor_property("lod_bias",0)
        if not assets.save_loaded_asset(tex,only_if_is_dirty=False):
            raise RuntimeError(f"Failed to save {name}")
        scans.append((pin,tex))
    base = growth_material(ue,"M_Woodland",WOODLAND_CODE,(.8,.123,.063),scans)
    import_growth(ue,base,SRC/"generated/woodland","Woodland")


if __name__=="__main__":
    main()

