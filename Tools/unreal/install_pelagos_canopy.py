"""Install an opt-in optical continuation of the Pelagos island tree layer.

Execute with Unreal Python after building the universal ground. The original
material and its connections are read-only. Launch with -PelagosCanopy.
"""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specialize_ground as graph

TARGET = graph.UNIVERSAL + "_PelagosCanopy30"
TAG = "// Pelagos tropical crowns 30 from "
PARAM = "PelagosCut30"
MARKER = (-30., 0., 0., 1.)

# The activated material consumes the two plant channels on Ocean only. The
# signed metre height and legacy forest floor are unchanged. The same camera
# range as the actual tree cells drives the optical overlap. No new samplers.
HEADER = r"""
    // MeadowView is set only by the island binding. MeadowGrid is the
    // local crop of the active building and landing footprints.
    float islandRange = MeadowView.y;
    float islandQA = max(0.,-MeadowView.z);
    float islandTransfer = 0.;
    [branch] if (isOceanWorld > .5 && islandRange >= 2400. && Tier2DebugMask <= .004)
    {
        // Keep the still-resident foreground visible through the gaps.
        // Reach full strength at the requested radius. The native
        // tree cell guard extends beyond that handoff.
        islandTransfer = smoothstep(.90*islandRange,islandRange,.01*Dist);
    }
"""

# Projecting the five original tropical LOD0 meshes with the real 0.35 alpha
# cut, scale moments and species weights gives 72.38,76.09,81.69,87.70,92.60
# square metres at view cosines 0,.25,.50,.75,1. The rounded candidate lattice
# is 23x23 in an L12 node at 510 km radius. The angular Jacobian corrects for
# the greater density near cube seams. Tree scale shrinks on marginal cays.
COMPOSITE = r"""
    [branch] if (islandTransfer > .0 || islandQA > .5)
    {
        float islandChance = 0.;
        float islandClosure = 0.;
        float islandClear = 0.;
        float islandDry = 0.;
        [branch] if (UV0.x > .00001 || islandQA > .5)
        {
            // Smooth the same .95/1.15 m and 22/30 degree thresholds
            // used by the native generator. Never use sand as an exclusion.
            float islandLow = lerp(1.15,.95,smoothstep(.0123,.0184,slopeVal));
            float islandWarm = saturate(UV0.y);
            float islandBank = min(height,(WA*255.-128.)*.02);
            islandDry = smoothstep(islandLow,islandLow+.42,islandBank)
                      * (1.-smoothstep(.0728,.1339746,slopeVal))
                      * (1.-smoothstep(.02,.28,snowField));
            islandClear = MeadowGrid.x < -30.5 ? 1. : 0.;
            [branch] if (MeadowGrid.z > 0.)
            {
                float2 cut = (UV3-MeadowGrid.xy)*MeadowGrid.z;
                [branch] if (all(cut>=0.) && all(cut<=1.))
                {
                    islandClear = smoothstep(.03,.40,Texture2DSampleLevel(TMeadowLive,TDetailSampler,cut,0.).r);
                }
            }
            // The broad mean reconstructs the sub-vertex part of the coast ramp.
            // UV0.x carries the real noisy grove probability, including gaps.
            float islandInterior = smoothstep(4.5,16.,height);
            float islandMean = lerp(.623,.80,islandInterior)*islandWarm
                             * (.30+.70*smoothstep(islandLow,islandLow+1.45,height));
            islandChance = saturate(lerp(UV0.x,islandMean,.48))*islandDry*(1.-islandClear);
            [branch] if (islandChance > .00001 && islandTransfer > .0)
            {
                float3 islandEye = normalize(Parameters.CameraVector);
                float islandMu = saturate(abs(dot(islandEye,up)));
                float islandForeshorten = max(.08,abs(dot(islandEye,N)));
                float majorTreeAxis = max(max(abs(up.x),abs(up.y)),abs(up.z));
                float minorTreeProduct = up.x*up.y*up.z / majorTreeAxis;
                float islandJacobian = majorTreeAxis + minorTreeProduct*minorTreeProduct/majorTreeAxis;
                float islandScale = (.80+.26*smoothstep(islandLow,6.5,height)) / 1.06;
                float islandPerM2 = islandChance*islandScale*islandScale*saturate(upDot)
                                  / (72.31103*islandJacobian);
                float islandViewArea = 72.38 + islandMu*(16.4+3.82*islandMu);
                float opacity = 1.-exp2(-1.442695*islandViewArea*islandPerM2/islandForeshorten);
                // A projected palm still spans 2–4 pixels where one trace on
                // the ground already traverses 25–80 m. Project the existing
                // patch derivatives onto the viewer-facing crown footprint.
                // Retain 16% of ray depth to bound foreshortening and include
                // the angular width of the three neighbouring projections.
                float3 islandDX = float3(gZx,gXx.x);
                float3 islandDY = float3(gZy,gXy.x);
                islandDX -= .84*islandEye*dot(islandEye,islandDX);
                islandDY -= .84*islandEye*dot(islandEye,islandDY);
                float islandPixel = sqrt(max(dot(islandDX,islandDX),dot(islandDY,islandDY)));
                float islandDetail = 1.-smoothstep(6.*islandScale,16.*islandScale,islandPixel);
                float4 islandBump = float4(0.,0.,0.,.5);
                [branch] if (islandDetail > .001)
                {
                    // A triangular lattice on each octant gives each ray
                    // three fixed projection directions. Faces share edge
                    // directions. Interpolate energy in centred samples so
                    // contrast stays even as the pilot banks or turns.
                    float3 mag = abs(islandEye);
                    float2 rayGrid = mag.xy*(10./(mag.x+mag.y+mag.z));
                    float2 vertex = floor(rayGrid);
                    float2 f = frac(rayGrid);
                    float flip = step(1.,f.x+f.y);
                    f = lerp(f,1.-f,flip);
                    vertex += flip;
                    float orientation = 1.-2.*flip;
                    float3 bary = normalize(float3(max(0.,1.-f.x-f.y),f));
                    float3 octant = 2.*step(0.,islandEye)-1.;
                    // Use the planet-local FP32 address. A change in eye
                    // orientation only modifies weights. Each projected
                    // field stays fixed across mesh LODs and 96 m blocks.
                    float3 islandBase = surfaceM - up*height;
                    [unroll] for (int crownIndex=0; crownIndex<3; ++crownIndex)
                    {
                        float2 lattice = vertex+orientation*float2(crownIndex==1?1.:0.,crownIndex==2?1.:0.);
                        float3 rayAxis = normalize(octant*float3(lattice,10.-lattice.x-lattice.y));
                        float3 upright = islandBase - .87*rayAxis*dot(rayAxis,islandBase);
                        float4 clump = Tone.AtGrad(upright*100.,1090.,67.);
                        clump.xyz -= .87*rayAxis*dot(rayAxis,clump.xyz);
                        clump.w -= .5;
                        islandBump += clump*bary[crownIndex];
                    }
                }
                float tufts = (islandBump.w-.5)*islandDetail;
                opacity += min(opacity,1.-opacity)*clamp(1.40*tufts,-1.,1.);
                islandClosure = islandTransfer*opacity;
                // Use the survey's aggregate leaf roughness and Fresnel
                // response on crown pixels. The radial soil highlight was
                // much brighter than the broken-up glints in live palms.
                litLeaves = max(litLeaves,islandClosure);

                // Diffuse albedo from the balanced island leaves and wood.
                // UE supplies directional light, skylight and atmospheric haze.
                float3 islandLeaf = lerp(float3(.035,.039,.012),float3(.0321,.0426,.0096),
                                         .58+.32*islandMu);
                float3 islandKey = ResolvedView.AtmosphereLightDirection[0].xyz;
                float sunUp = saturate(dot(islandKey,up));
                float solarArea = 72.38+sunUp*(16.4+3.82*sunUp);
                float sunCover = 1.-exp2(-1.442695*solarArea*islandPerM2/max(.12,sunUp));
                float daylight = smoothstep(.01,.30,sunUp);
                float grain = clamp(1.+.40*(grove-.5)+.36*(stand-.5)+.93*tufts,.43,1.57);
                float forward = 1.+.12*daylight*dot(islandKey,islandEye);
                float shade = islandTransfer*daylight*sunCover;
                terrainFar = lerp(terrainFar*(1.-.44*shade),islandLeaf*grain*forward,islandClosure);
                float3 crownNormal = normalize(lerp(N,up,.6)-.40*islandDetail
                                   *(islandBump.xyz-up*dot(up,islandBump.xyz)));
                surveyNormal = normalize(lerp(surveyNormal,crownNormal,islandClosure));
                reliefAO = lerp(reliefAO,clamp(.86-.20*opacity+.10*tufts,.54,1.),islandClosure);
            }
        }
        [branch] if (islandQA > .5)
        {
            // Dark ground removes BRDF effects. The regular atmosphere, depth
            // and live trees remain, so the masks share the production lens.
            float mask = islandQA < 1.5 ? saturate(UV0.x) :
                         islandQA < 2.5 ? islandChance :
                         islandQA < 3.5 ? islandClosure : islandDry*(1.-islandClear);
            Normal=N; Rough=1.; AO=1.; SpecularLevel=0.;
            Emissive=float3(1.,1.,1.)*(mask*.18);
            return float3(0.,0.,0.);
        }
    }
"""


def transform(code):
    if code.startswith(TAG):
        raise ValueError("Use the universal material as input")
    for token in ("float2 Extra = float2(UV1.y, UV2.x);", "float height = UV2.y;",
                  "float isOceanWorld", "TMeadowLive", "float3 surveyNormal",
                  "float groundPixelM", "float snowField = ", "float surf = "):
        if token not in code:
            raise ValueError("Unsupported ground input " + token)
    # Optical crowns are composited after the soil, geology, beach and snow.
    # Remove the old coarse woodland tint only as the measured crowns arrive.
    survey = "float survey = isLivingWorld * smoothstep(49000., 197000., Dist);"
    code = graph.replace_once(code, survey, survey +
        "\nif (isOceanWorld > .5 && MeadowView.z < -.5 && Tier2DebugMask <= .004) { survey = 1.; }")
    stock = "    float3 land = lerp(heath, canopyTone, woodland);"
    code = graph.replace_once(code, stock, HEADER +
                              "    float3 land = lerp(heath, canopyTone, woodland*(1.-islandTransfer));")
    anchor = "    reliefAO = saturate(1. - .35*shadow - .22*fault);"
    code = graph.replace_once(code, anchor, anchor + COMPOSITE)
    return code


def install(ue):
    assets = ue.EditorAssetLibrary
    source, pins, original = graph.graph(ue, graph.UNIVERSAL)
    expected = TAG + sha256(original.encode()).hexdigest() + "\n" + transform(original)
    if not {"MeadowGrid", "TMeadowLive", "MeadowView", "UV0", "UV2", "UV3"} <= set(pins):
        raise ValueError("The source is missing an island input")
    if not isinstance(pins["MeadowGrid"], ue.MaterialExpressionVectorParameter):
        raise ValueError("Expected the universal grid vector")
    exists = assets.does_asset_exist(TARGET)
    if not exists and not assets.duplicate_asset(graph.UNIVERSAL, TARGET):
        raise RuntimeError("Could not duplicate the universal ground")
    shader, links, previous = graph.graph(ue, TARGET)
    if (shader == source or shader.get_path_name().split(".",1)[0] != TARGET
            or list(links) != list(pins) or any(links[k] == pins[k] for k in links)
            or (exists and not previous.startswith(TAG) and previous != original)
            or (not exists and previous != original)):
        raise RuntimeError("Refusing to modify an unexpected material graph")
    if any(graph.signature(ue, links[k]) != graph.signature(ue, pins[k])
           for k in pins if k != "MeadowGrid"):
        raise RuntimeError("Refresh the derivative from the updated universal bindings")
    marker = links["MeadowGrid"]
    if not isinstance(marker, ue.MaterialExpressionVectorParameter):
        raise RuntimeError("Unknown cut binding")
    name = str(marker.get_editor_property("parameter_name"))
    if name not in ("MeadowGrid", PARAM):
        raise RuntimeError("Unexpected grid parameter")
    def valid():
        value = marker.get_editor_property("default_value")
        return (str(marker.get_editor_property("parameter_name")) == PARAM
                and tuple(value.get_editor_property(k) for k in "rgba") == MARKER)
    if previous == expected and valid():
        ue.log("[island-stand] Current " + TARGET)
        return
    if exists:
        from pbr_snapshot import editor_snapshot
        editor_snapshot(ue, [TARGET], "island_canopy30")
    marker.set_editor_property("parameter_name", PARAM)
    marker.set_editor_property("default_value", ue.LinearColor(*MARKER))
    shader.set_editor_property("code", expected)
    _, updated, installed = graph.graph(ue, TARGET)
    if updated != links or installed != expected or not valid() or graph.graph(ue, graph.UNIVERSAL)[2] != original:
        raise RuntimeError("Material verification failed")
    ue.MaterialEditingLibrary.recompile_material(assets.load_asset(TARGET))
    if not assets.save_asset(TARGET, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + TARGET)
    ue.log("[island-stand] Saved " + TARGET)


if __name__ == "__main__":
    import unreal
    install(unreal)
