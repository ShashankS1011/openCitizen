"""Add far forest shading to the full Arden surface from install_sward.py."""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import specialize_ground as sg

ROOT = sg.ARDEN
FAMILY = {"_Sward41":"_Grove41"}
TAG = "// Arden 31 live tree continuation of "
OPTICS = ("GroveBroad31","GroveHigh31")
DEFAULT = (-31.,0.,0.,1.)

# Light extinction and the image use different directions. The footprint
# belongs to the equal-angle 18 x 18 scatter grid inside each L12 cell.
# Never perturb the streamed cell lookup with wind, blade shear or camera yaw.
COMPOSITE = r"""
        float3 groveGround = lerp(terrainFar,canopyColour,canopyBlend);
        float groveQA = GroveBroad31.z;
        [branch] if (MeadowGrid.z > 0. && GroveHigh31.z > .5 &&
                    ((Dist > 450000. && Extra.y > .00001) || groveQA > .5))
        {
            float live = 0.;
            [branch] if (Dist < 1400000.)
            {
                // The tree ring and the patch share exact cube addresses.
                // Bilinear over the outer 8% of either cell. X wraps in
                // TGrassDSampler. Two guard rows keep the six faces separate.
                float2 cell = MeadowGrid.xy + UV3 * MeadowGrid.z;
                float2 f = frac(cell) - .5;
                float2 feather = sign(f)*smoothstep(.42,.58,abs(f));
                float row = floor(cell.y) - 128.*floor(cell.y/128.);
                float faceBase = 130.*floor(MeadowGrid.y/128.) + 1.;
                float2 texel = float2(floor(cell.x),faceBase+row)+.5+feather;
                live = Texture2DSampleLevel(TMeadowLive,TGrassDSampler,texel/float2(128.,780.),0.).r;
                live *= 1.-smoothstep(1120000.,1400000.,Dist);
            }
            // PlateauWide has an all-vertex upper bound of 4,500 m. This
            // contribution and its first derivative are zero up to that bound.
            float missing = smoothstep(450000.,471000.,Dist)*(1.-live);
            float slopeBand = smoothstep(.006,.052,slopeVal);
            float warm = 1.-smoothstep(482.,824.,height+93.*slopeBand+37.*dry);
            float pine = smoothstep(249.,360.,height+111.*slopeBand)*(1.-saturate(UV0.y));
            // UV2.x is the original forest probability, including drainage,
            // patch-scale glades, erosion, cliffs and the native climate.
            // Estimate the additional biome-slot eligibility at terrain LOD.
            float site = Extra.y * smoothstep(17.,36.,height)*warm
                       * smoothstep(.33,1.25,(WA*255.-128.)*.02)
                       * (1.-smoothstep(.047,.074,slopeVal)) * (1.-smoothstep(.04,.52,snowField));
            float alpha = 0.;
            [branch] if (missing*site > .00001)
            {
                // Correct the angular grid's obliquity and the radial area
                // increase above the datum. Use the unperturbed terrain face.
                float axis = max(max(abs(up.x),abs(up.y)),abs(up.z));
                float edgeProduct = up.x*up.y*up.z/axis;
                float jacobian = axis+edgeProduct*edgeProduct/axis;
                float scaleH = 640000./(640000.+height);
                float sitesPerM2 = site*saturate(upDot)*scaleH*scaleH/(185.92372*jacobian);
                // Highland pool weights are 4.0 of alder and 11.32 of native
                // fir and pine. The alder dimensions are measured at load.
                // Fir area fit from 10 alpha-tested source meshes at 5 angles.
                float alderAge = .68+.32*Extra.y;
                float coneAge = .767+.233*Extra.y;
                float2 alder = lerp(GroveBroad31.xy,.2610966*GroveHigh31.xy,pine)*alderAge*alderAge;
                float cone = .7389034*pine*coneAge*coneAge;
                float3 key = ResolvedView.AtmosphereLightDirection[0].xyz;
                float sunlight = saturate(dot(key,N));
                float2 axisCos = saturate(float2(abs(dot(swardView,up)),dot(key,up)));
                float2 c2 = axisCos*axisCos;
                float2 coneArea = cone*(41.023-13.009*c2*c2);
                float2 area = lerp(alder.x,alder.y,c2)+coneArea;
                float2 extinction = 1.-exp2(-1.442695*sitesPerM2*area/
                                          max(float2(.070,.125),float2(mu,sunlight)));
                float coneRatio = coneArea.x/max(.001,area.x);
                // One metric crown field, fixed in planet space. Suppress
                // unresolved roughness before the mean interception changes.
                float grain = 1.-smoothstep(3.8,12.8,pixelMetres);
                float4 crown = float4(0.,0.,0.,.5);
                [branch] if (grain > .001)
                {
                    crown = Tone.AtGrad(P-up*height*100.,1075.,89.);
                }
                float peaks = grain*(crown.w-.5);
                float closure = extinction.x+min(extinction.x,1.-extinction.x)*clamp(2.1*peaks,-1.,1.);
                alpha = missing*closure;
                float day = smoothstep(.015,.23,sunlight);
                float shade = missing*extinction.y*day;
                // Linear balanced leaves. Lighting, fog, clouds and exposure
                // remain with the existing world-space ground BRDF.
                float3 leaf = lerp(float3(.0301,.0432,.0092),float3(.0339,.0419,.0131),coneRatio);
                float stands = clamp(1.+.35*(grove-.5)+.38*(stand-.5)+.66*peaks,.56,1.48);
                float backlight = 1.+.11*day*dot(key,swardView);
                groveGround = lerp(groveGround*(1.-.36*shade),leaf*stands*backlight,alpha);
                float3 n = normalize(lerp(N,up,.56)-.30*grain*(crown.xyz-up*dot(up,crown.xyz)));
                Normal = normalize(lerp(Normal,n,alpha));
                AO = lerp(AO,clamp(.88-.23*extinction.x+.14*peaks,.56,1.),alpha);
                Rough = lerp(Rough,.84,alpha);
                SpecularLevel = lerp(SpecularLevel,.15,alpha);
            }
            [branch] if (groveQA > .5)
            {
                float mask = groveQA < 1.5 ? Extra.y : groveQA < 2.5 ? site :
                             groveQA < 3.5 ? missing : groveQA < 4.5 ? alpha : pine*site;
                Emissive = float3(.18,.18,.18)*mask;
                Normal=N; AO=1.; Rough=1.; SpecularLevel=0.;
                return float3(0.,0.,0.);
            }
        }
        return groveGround;
"""


def transform(parent, suffix):
    if suffix not in FAMILY or not parent.startswith("// Arden projected detail " + suffix[1:] + " from "):
        raise ValueError("Expected the unmodified Sward41 parent")
    for token in ("float2 Extra = float2(UV1.y, UV2.x);", "float height = UV2.y;", "float3 swardView = ",
                  "float mu = saturate(abs(dot(swardView,N)));", "float pixelMetres = ", "float snowField = ",
                  "float3 surveyNormal = N;", "[branch] if (survey > .999 && Tier2DebugMask <= .004)"):
        if parent.count(token) != 1:
            raise ValueError("Unrecognized survey parent around " + token)
    if any(token in parent for token in (*OPTICS,"TMeadowLive","MeadowGrid","groveGround")):
        raise ValueError("Sward already consumes a required tree channel")
    exit_line = "        return lerp(terrainFar,canopyColour,canopyBlend);"
    code = sg.replace_once(parent,exit_line,COMPOSITE.rstrip())
    return TAG+suffix+" "+sha256(parent.encode()).hexdigest()+"\n"+code


def add_parameters(ue, path, shader):
    edit = ue.MaterialEditingLibrary
    material = ue.EditorAssetLibrary.load_asset(path)
    inputs = list(shader.get_editor_property("inputs"))
    for name in OPTICS:
        slot = ue.CustomInput()
        slot.set_editor_property("input_name",name)
        inputs.append(slot)
    shader.set_editor_property("inputs",inputs)
    for k,name in enumerate(OPTICS):
        node = edit.create_material_expression(material,ue.MaterialExpressionVectorParameter,-1490,7850+180*k)
        node.set_editor_property("parameter_name",name)
        node.set_editor_property("default_value",ue.LinearColor(*DEFAULT))
        if not edit.connect_material_expressions(node,"",shader,name):
            raise RuntimeError("Cannot connect " + name)


def verify(ue, links, pins):
    if list(links) != list(pins)+list(OPTICS):
        raise RuntimeError("Unexpected Grove material layout")
    if any(links[k] == pins[k] or sg.signature(ue,links[k]) != sg.signature(ue,pins[k]) for k in pins):
        raise RuntimeError("Refresh Grove after changing a Sward binding")
    for name in OPTICS:
        link=links[name]
        if (not isinstance(link,ue.MaterialExpressionVectorParameter)
                or str(link.get_editor_property("parameter_name")) != name
                or tuple(link.get_editor_property("default_value").get_editor_property(k) for k in "rgba") != DEFAULT):
            raise RuntimeError("Invalid Grove parameter " + name)


def install(ue):
    assets=ue.EditorAssetLibrary
    jobs=[]
    for suffix,target in FAMILY.items():
        source,pins,original=sg.graph(ue,ROOT+suffix)
        if not {"MeadowGrid","TMeadowLive","MeadowView","UV3"} <= set(pins):
            raise RuntimeError("Missing live-grid bindings on " + suffix)
        jobs.append((ROOT+target,source,pins,original,transform(original,suffix),ROOT+suffix))
    for path,source,pins,original,expected,parent in jobs:
        exists=assets.does_asset_exist(path)
        if not exists and not assets.duplicate_asset(parent,path):
            raise RuntimeError("Could not duplicate " + parent)
        shader,links,old=sg.graph(ue,path)
        if (shader==source or shader.get_path_name().split(".",1)[0]!=path
                or (not exists and old!=original) or (exists and not old.startswith(TAG))):
            raise RuntimeError("Refusing to modify an unknown derivative at " + path)
        if exists:
            verify(ue,links,pins)
            if expected==old:
                ue.log("[ArdenGrove] Current " + path)
                continue
            from pbr_snapshot import editor_snapshot
            editor_snapshot(ue,[path],"arden_grove31")
        else:
            add_parameters(ue,path,shader)
            shader,links,old=sg.graph(ue,path)
            verify(ue,links,pins)
        shader.set_editor_property("code",expected)
        _,after,installed=sg.graph(ue,path)
        verify(ue,after,pins)
        if installed!=expected or sg.graph(ue,parent)[2]!=original:
            raise RuntimeError("Grove graph verification failed at " + path)
        ue.MaterialEditingLibrary.recompile_material(assets.load_asset(path))
        if not assets.save_asset(path,only_if_is_dirty=False):
            raise RuntimeError("Could not save " + path)
        ue.log("[ArdenGrove] Saved " + path)


if __name__=="__main__":
    import unreal
    install(unreal)
