#!/usr/bin/env python3
"""Compile the generated material expressions in isolation, before a cloud cook.

Pass a UE Engine directory containing ShaderConductor's DXC headers and
libraries. This checks HLSL and Vulkan code generation. The packaged test
still needs to check graph connections and actual rendering.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
MATERIALS = ROOT/"Tools/unreal"
CONSTANTS = {
    "GRASS_VERT_TONE_CODE", "GRASS_PIXEL_CODE", "GRASS_WIND_CODE",
    "STEM_CODE", "WOODLAND_CODE", "REED_UV", "REED_CODE", "LEAF_CODE", "PRESSURE_CODE", "BREEZE_CODE", "TILE_CM", "GRASS_TARGET", "CANOPY_COLOR", "TREE_FADE_START_M", "TREE_FADE_END_M",
    "CANOPY_START_M", "TONE_STRUCT_HLSL", "TONE_HLSL", "GROUND", "PROJECTED_SURFACE_HLSL", "GROUND_CODE", "CLIFF_ROCK_CODE",
    "SHELF_CODE", "ORBIT_SEA_CODE", "SWELL_CODE", "SEA_DISPLACEMENT", "SEA_CODE", "STARS_CODE", "CLOUD", "FALL_CODE", "EXPOSURE_CODE",
}
PROLOGUE = """
struct FDFVector3 {float3 High; float3 Low;};
struct PixelInput {FDFVector3 AbsoluteWorldPosition; float3 WorldPosition_CamRelative; float3 CameraVector;};
struct ViewState {float4 SkyPlanetTranslatedWorldCenterAndViewHeight; float3 TranslatedWorldCameraOrigin; float4 AtmosphereLightDirection[2]; float4 ViewSizeAndInvSize; float4x4 ViewToClip;};
ViewState ResolvedView;
PixelInput Parameters;
#define Texture2DSample(T,S,UV) T.Sample(S,UV)
#define Texture2DSampleLevel(T,S,UV,L) T.SampleLevel(S,UV,L)
#define Texture3DSampleLevel(T,S,UV,L) T.SampleLevel(S,UV,L)
#define Texture2DSampleGrad(T,S,UV,X,Y) T.SampleGrad(S,UV,X,Y)
"""
SHELF = """
float3 VN, BasinColor, ShelfColor;
float2 AxisEast, AxisNorth, AxisPole;
float Fresh, BasinDepth, Sounding, SeaRadiusKm;
"""


def programs():
    # Evaluate only the constants and string formatting functions. Importing
    # the module would instantiate Unreal asset tools outside the editor.
    env = {"PROJECT": str(ROOT)}
    for script in ("build_content.py", "build_sky_weather.py", "build_precipitation.py", "build_rain_surfaces.py", "build_groundcover.py", "import_bank_plants.py", "import_woodland.py"):
        f = MATERIALS/script
        tree = ast.parse(f.read_text())
        tree.body = [n for n in tree.body
                     if (isinstance(n, ast.Assign) and len(n.targets) == 1
                         and getattr(n.targets[0], "id", "") in CONSTANTS)
                     or (isinstance(n, ast.FunctionDef) and n.name in ("vec", "foundation_layers", "calibrated_ground_code", "calibrated_cliff_code", "fill"))]
        exec(compile(tree, str(f), "exec"), env)
    fill = env["fill"]
    ground_inputs = """
Texture2D TDetail, TErosion, TGrassD, TGrassA, TGrassN, TDryD, TDryN, TDryA, TForestA, TForestN, TForestD;
Texture2D TBareA, TBareD, TBareN, TBiomeSurfD, TBiomeSurfN, TBiomeSurfORM;
Texture2D TRockA, TRockD, TRockN, TSandD, TSandN, TSandA, TSnowD, TSnowN, TSnowA;
Texture2D TPebbleD, TPebbleN, TPebbleA, TMossD, TMossN, TMossA;
Texture2D TLooseD, TLooseN, TLooseORM, TScanOptics, TLooseOptics;
float3 OpticalMaps;
Texture2D TCanopyMeadow, TCanopyPasture, TMeadowLive;
float CanopyStrength;
float3 MeadowView, MeadowGrid;
float3 ScanProfile, LooseProfile;
float ParallaxAmount;
float WoodlandStrength,BedStrength,ErgStrength;
float3 WayLocal,WayForward,WayAcross,PatchOffsetM;
float3 GetPositionPrimitiveSpace(PixelInput p){return p.WorldPosition_CamRelative;}
Texture2D TWayfield, TTrackBed;
SamplerState TDetailSampler, TGrassDSampler;
float2 UV0,UV1,UV2,UV3;
float3 BareTint,BiomeTint,East,North,Up,W,WP;
float4 SurfaceWater;
float Texels,Bare,BareDark,BiomeMode,LavaLevelM,LavaGlow,WetShoreStrength,RoughnessScale;
float Tier2ErosionWeight,Tier2DebugMask,WA,Dist;
"""
    ground = fill(env["calibrated_ground_code"]())
    outputs = {"Normal": 3, "Rough": 1, "Emissive": 3, "AO": 1, "SpecularLevel": 1}
    yield "ground", ground_inputs, ground, "float3", outputs
    sys.path.insert(0, str(MATERIALS))
    from specialize_ground import specialize
    import install_sward as sward
    import install_arden_grove as grove
    import install_arden_crowns as crowns
    arden = specialize(ground)
    yield "ground_arden", ground_inputs, arden, "float3", outputs
    surface = sward.transform(arden)
    yield "ground_sward", ground_inputs, surface, "float3", outputs
    forest = grove.transform(surface, sward.SURFACE)
    forest_inputs = ground_inputs + "float3 GroveBroad31, GroveHigh31;\n"
    yield "ground_grove", forest_inputs, forest, "float3", outputs
    canopy = crowns.transform(forest, grove.FAMILY[sward.SURFACE])
    yield "ground_crowns", forest_inputs + "Texture2D TCrowns34;\n", canopy, "float3", outputs
    cliff_inputs = """
float3 WP,CamRel,WN,V,PlanetCenter,RockTint,MossTint;
float Dist,InstRand,MossAmount,SnowAmount,Desaturate,RoughnessScale;
Texture2D TRockD,TRockN,TRockA,TGrassD;
SamplerState TRockDSampler;
struct FDFMatrix {float4x4 M;};
FDFMatrix CliffTransform;
FDFMatrix GetInstanceToWorldDF(PixelInput input) {return CliffTransform;}
float3 GetPositionInstanceSpace(PixelInput input) {return input.WorldPosition_CamRelative;}
"""
    cliff = fill(env["calibrated_cliff_code"]())
    cliff_outputs = {"Normal": 3, "Rough": 1, "AO": 1, "Spec": 1}
    yield "cliff", cliff_inputs, cliff, "float3", cliff_outputs
    import install_cliff_strata as cliffs
    yield "cliff_strata", cliff_inputs + "float3 WallSite,GradeN; float WallHeight,GradeBias;\n", cliffs.transform(cliff, env["TILE_CM"]), "float3", cliff_outputs
    yield "basin", SHELF, fill(env["ORBIT_SEA_CODE"]), "float3", {"Rough": 1, "SurfaceNormal": 3}
    yield "swell", SHELF + """
float3 WindSea;
float Time,Dist,LavaOcean,BedStep;
""", fill(env["SEA_DISPLACEMENT"]), "float3", {}
    yield "water", SHELF + """
float3 CamVec, WindSea, DeepColor, ShallowColor, SeaScattering, SeaAbsorption;
float2 Drift;
float Time,Dist,WaterDepth,LavaOcean,LavaGlow,ShelfBlend,BedStep,SlopeFilter;
""", fill(env["SEA_CODE"]), "float3", {"BaseCol": 3, "Rough": 1, "Opacity": 1, "Emissive": 3,
                                        "Scatter": 3, "Absorb": 3,"Reflectivity": 1}
    yield "stars", """
Texture2D TStars;
SamplerState TStarsSampler;
float3 V,Ahead,Air;
float Warp,Brightness;
""", fill(env["STARS_CODE"]), "float3", {}
    yield "weather", """
Texture3D WeatherMap,Shape,Detail;
SamplerState WeatherMapSampler,ShapeSampler,DetailSampler;
float AirTime,WindMps;
float3 RelativeCm,CameraRelativeCm,WeatherOffset,LowCentre,ShowerCentre,CloudTint;
float CloudRelief,ConvectiveBanks,CloudOptics,CloudNight;
float MaterialExpressionVolumeSampleShadowSampleDistance(PixelInput p){return abs(p.WorldPosition_CamRelative.z);}
float LayerFloorM,CamDistCm,CloudCoverage,CloudDensity,CloudRadiusM,PressureScale,WetClimate,StormOverride;
""", env["CLOUD"], "float", {"CloudAlbedo": 3}
    yield "surfaces", """
Texture2D CoverTexture;
struct PrimaryViewState {FDFVector3 PreViewTranslation;};
PrimaryViewState PrimaryView;
float3 SurveyOrigin, SurveyResidual, GroundEast, GroundNorth, GroundUp, Survey;
float4 SurfaceWater;
""", env["EXPOSURE_CODE"], "float3", {"Alpha": 1, "Gloss": 1}
    yield "blade_climate", """
float3 WP;
float Rand, Dry;
""", fill(env["GRASS_VERT_TONE_CODE"]), "float4", {}
    yield "blade_surface", """
float3 VC, Live, Straw;
float4 ToneAge;
""", env["GRASS_PIXEL_CODE"], "float3", {"Subsurface": 3}
    yield "blade_motion", """
float3 VC, WP;
float Time;
""", env["GRASS_WIND_CODE"], "float3", {}
    yield "roots", """
float3 Local,Profile,Traits;
float Dry;
""", env["STEM_CODE"], "float3", {}
    yield "breeze", """
struct PrimaryViewState {FDFVector3 PreViewTranslation;};
PrimaryViewState PrimaryView;
float3 GetTranslatedWorldPosition(PixelInput input) {return input.WorldPosition_CamRelative;}
float4 PressHigh, PressLow, PressUp, PressA, PressB, PressC, PressD;
float4 LandingHigh, LandingLow, LandingUp, LandingX, LandingA, LandingB, LandingC, LandingToe;
struct FDFMatrix {float4x4 M;};
FDFMatrix PlantTransform;
FDFMatrix GetInstanceToWorldDF(PixelInput input) {return PlantTransform;}
float3 Local,Profile,Traits,Breeze;
float Clock;
""", env["BREEZE_CODE"], "float3", {}
    yield "canopy", """
float3 Life, Packed, Chlorophyll, Albedo;
float4 SurfaceWater;
""", env["LEAF_CODE"], "float3", {"Diffusion": 3, "Gloss": 1, "Ambient": 1}
    yield "woodland", """
float3 Life;
float2 Key;
float4 SurfaceWater;
Texture2D TOak, TMaple;
SamplerState TOakSampler, TMapleSampler;
""", env["WOODLAND_CODE"], "float3", {"Diffusion": 3, "Gloss": 1, "Ambient": 1}
    yield "reed_uv", """
float2 Key;
float3 Variation;
float Lane;
""", env["REED_UV"], "float2", {}
    yield "reeds", """
float3 Life, Variation, Albedo, NormalTS, Response;
float2 Key;
float4 SurfaceWater;
float Side, Lane;
""", env["REED_CODE"], "float3", {"Diffusion": 3, "Gloss": 1, "Ambient": 1, "DetailNormal": 3, "Specular": 1}
    yield "fall", """
float2 UV,Payload;
float4 SurfaceWater;
""", env["FALL_CODE"], "float3", {"Alpha": 1}

    sys.path.insert(0, str(MATERIALS))
    from import_orbital_workwear import suit_shader
    for name, flight in (("fabric", False), ("flightwear", True)):
        yield name, """
float2 Key, CutUV, Fatigue;
float3 FabricDrill, FabricSecond, FabricShell, FabricAccent, FabricSignal;
float3 Loom, TwillNormal, LeatherNormal, TwillMask, LeatherMask, TwillColour;
float Wear,TwillHeight,LeatherHeight;
""", suit_shader(flight), "float3", {"NormalTS":3, "Rough":1, "Metal":1, "Lamps":3, "Occlusion":1, "Spec":1}


def wrap(inputs, code, kind, outputs):
    fields = [("float" if size == 1 else "float3") + " " + name for name,size in outputs.items()]
    pins = ", ".join("out " + field for field in fields)
    variables = "".join(field + ";\n" for field in fields)
    sample = f"Material({', '.join(outputs)})" + "".join(" + " + key for key in outputs)
    if kind == "float4":
        sample = f"({sample}).rgb"
    elif kind == "float2":
        sample = f"float3({sample},0.)"
    return (PROLOGUE + inputs + f"{kind} Material({pins})\n{{\n" + code
            + "\n}\nfloat4 main() : SV_Target0 {\n" + variables + "float3 result = " + sample
            + ";\nreturn float4(result,1.);\n}\n")


def build(engine, output):
    inc = engine/"Source/ThirdParty/ShaderConductor/ShaderConductor/External/DirectXShaderCompiler/include"
    target = "Mac" if sys.platform == "darwin" else "Linux/x86_64-unknown-linux-gnu"
    lib = engine/"Binaries/ThirdParty/ShaderConductor"/target
    subprocess.run([shutil.which("clang++") or "c++", "-std=c++20", "-I", str(inc),
                    "-L", str(lib), "-Wl,-rpath,"+str(lib), str(Path(__file__).with_name("ShaderCheck.cpp")),
                    "-ldxcompiler", "-o", str(output)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    compiler = parser.add_mutually_exclusive_group(required=True)
    compiler.add_argument("--engine", type=Path)
    compiler.add_argument("--compiler", type=Path, help="Existing ShaderCheck binary")
    args = parser.parse_args()
    passed = True
    with tempfile.TemporaryDirectory() as tmp:
        exe = args.compiler or Path(tmp)/"check"
        if args.engine:
            build(args.engine, exe)
        for name, *shader in programs():
            source = Path(tmp)/(name+".hlsl")
            source.write_text(wrap(*shader))
            result = subprocess.run([str(exe.absolute()), str(source)], capture_output=True)
            print(f"{name:10s} {'FAIL' if result.returncode else 'OK'}", flush=True)
            if result.stderr:
                print(result.stderr.decode("utf-8", "replace"), file=sys.stderr)
            passed &= not result.returncode
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
