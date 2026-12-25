"""Builds the project's generated Unreal assets. Runs inside the editor, without a window:

    python3 Tools/ue.py content

Unreal materials are binary assets, so they are described here in code and regenerated, never
edited by hand. Sources:
  SourceAssets/polyhaven   scanned textures and models   (Tools/assets/fetch_polyhaven.py)
  SourceAssets/prepared    game-ready trees               (Tools/assets/build_trees.py)
                           grass, plants, rocks, dead wood (Tools/assets/build_cover.py)
                           leaf textures with their black background filled (Tools/assets/fill_cutouts.py)

The script logs "[content] done" as its last act; the caller waits for that line and then ends
the editor, whose own shutdown can hang on macOS.

How the planet avoids visible cut-off lines, and what has to stay in step for it to work:
  - Grass is drawn in three rings (near, mid, far). Each dissolves before its edge while the next
    carries on underneath, and all of it takes its colour from the same function as the ground,
    so where the last ring ends the bare ground is already the colour of grass.
  - Trees dissolve between TREE_FADE_START_M and TREE_FADE_END_M. Before they start to, the ground
    under forest has already turned into a canopy-coloured carpet (between CANOPY_START_M and
    TREE_FADE_START_M), so trees thin out over something their own colour. The two tree numbers
    must match TreeFadeStartCm and TreeFadeEndCm in PlanetActor.cpp.
  - The ground's grass texture is laid down at three sizes, taking over from one another with
    distance, so it never smooths out into a flat colour.
"""

import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

import unreal

ROOT = "/Game/Planet"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SOURCE = os.path.join(PROJECT, "SourceAssets", "polyhaven")
PREPARED = os.path.join(PROJECT, "SourceAssets", "prepared")
ASSETS = unreal.EditorAssetLibrary
EDIT = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

CLIP = 0.35  # cut-out threshold of every masked material
TREE_FADE_START_M = 1800.0
TREE_FADE_END_M = 2400.0
CANOPY_START_M = 1050.0

# The colour an average patch of grass has, lit head-on (linear, before climate and drift).
GRASS_TARGET = (0.052, 0.082, 0.021)
# The colour an average leaf of the plants standing in the grass should have (linear). Scans come
# at very different brightnesses and hues (some three times brighter than others); each is pulled
# most of the way to this, which keeps its character but stops any one plant glowing in the field.
LEAF_TARGET = (0.060, 0.086, 0.024)
LEAF_PULL = 0.6  # 0 leaves a scan's hue alone, 1 makes every plant the same green
# The colour forest has from far above: the canopy carpet the ground turns into past the trees.
CANOPY_COLOR = (0.023, 0.042, 0.014)
MASSED_LEAF = 0.5  # how bright a distant tree is drawn, against the same tree close by

# Ground layers. For each: the Poly Haven texture set, how many metres one repeat covers, the
# scan's average colour (linear, measured from the source file) and the average colour the layer
# should have in the game. The shader rescales the scan to the target, which keeps its detail but
# puts it at a realistic brightness: scans of leaf litter are several times brighter than turf.
# Repeat lengths are physical metres. Carry the snapped 96 m phase across seams.
GROUND = {
    "Grass": ("leafy_grass", 2.0, (0.309, 0.231, 0.100), GRASS_TARGET),
    "Forest": ("forrest_ground_01", 2.0, (0.283, 0.242, 0.109), (0.070, 0.062, 0.036)),
    "Rock": ("rock_face_03", 2.0, (0.223, 0.141, 0.080), (0.056, 0.050, 0.043)),
    "Pebble": ("ganges_river_pebbles", 1.50, (0.23308, 0.19605, 0.15585), (0.146, 0.132, 0.119)),
    "Sand": ("sand_01", 1.5, (0.376, 0.305, 0.159), (0.340, 0.290, 0.190)),
    "Snow": ("snow_02", 2.0, (0.376, 0.376, 0.386), (0.800, 0.820, 0.850)),
    # Dry country: parched grass takes over from green as the detail under the grass colour, and
    # in the driest places patches of bare cracked earth show through.
    "Dry": ("withered_grass", 2.0, (0.430, 0.309, 0.206), GRASS_TARGET),
    "Bare": ("mud_cracked_dry_03", 2.0, (0.638, 0.406, 0.227), (0.250, 0.180, 0.115)),
}

# Shared by the ground and by everything that grows on it, so their colours always agree.
#
# Positions. The planet's centre is the world origin, so a point on the ground is hundreds of
# kilometres from it and an ordinary 32-bit position there is only good to a few centimetres:
# too coarse for patterns a metre across. Tone.Tile() takes the engine's high-precision position
# and wraps it into a cube TILE_CM on a side, which keeps full precision. Tone.At() is noise
# over that cube that repeats exactly at its faces, so nothing shows where the wrap happens.
TILE_CM = 307200.0  # 3072 m; every pattern drawn with Tone.At repeats at this distance
TONE_STRUCT_HLSL = r"""
struct FPlanetTone
{
    float3 Tile(FDFVector3 p)
    {
        float3 r = fmod(p.High, TILE_CM) + p.Low;
        return r - TILE_CM * floor(r / TILE_CM);
    }
    float3 TileF3(float3 p)
    {
        return p - TILE_CM * floor(p / TILE_CM);
    }
    float Hash(float3 p)
    {
        p = frac(p * 0.1031);
        p += dot(p, p.yzx + 33.33);
        return frac((p.x + p.y) * p.z);
    }
    // Smooth noise, 0..1. Plain: never repeats, for positions that are already small.
    float Noise(float3 x)
    {
        float3 i = floor(x);
        float3 f = frac(x);
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(lerp(Hash(i), Hash(i + float3(1, 0, 0)), f.x),
                         lerp(Hash(i + float3(0, 1, 0)), Hash(i + float3(1, 1, 0)), f.x), f.y),
                    lerp(lerp(Hash(i + float3(0, 0, 1)), Hash(i + float3(1, 0, 1)), f.x),
                         lerp(Hash(i + float3(0, 1, 1)), Hash(i + float3(1, 1, 1)), f.x), f.y), f.z);
    }
    // The same over a tiled position: features about `size` centimetres across (rounded so a
    // whole number fit the tile), a different pattern for each `salt`.
    float At(float3 tiled, float size, float salt)
    {
        float cells = max(floor(TILE_CM / size + 0.5), 1.0);
        float3 x = tiled * (cells / TILE_CM);
        float3 i0 = floor(x);
        i0 -= cells * floor(i0 / cells);
        float3 i1 = i0 + 1.0;
        i1 -= cells * floor(i1 / cells);
        float3 f = frac(x);
        f = f * f * (3.0 - 2.0 * f);
        i0 += salt;
        i1 += salt;
        return lerp(lerp(lerp(Hash(float3(i0.x, i0.y, i0.z)), Hash(float3(i1.x, i0.y, i0.z)), f.x),
                         lerp(Hash(float3(i0.x, i1.y, i0.z)), Hash(float3(i1.x, i1.y, i0.z)), f.x), f.y),
                    lerp(lerp(Hash(float3(i0.x, i0.y, i1.z)), Hash(float3(i1.x, i0.y, i1.z)), f.x),
                         lerp(Hash(float3(i0.x, i1.y, i1.z)), Hash(float3(i1.x, i1.y, i1.z)), f.x), f.y), f.z);
    }
    // Value (w in 0..1) + analytical 3D cell-space gradient (xyz) over the tiled cube in 8 hashes.
    float4 AtGrad(float3 tiled, float size, float salt)
    {
        float cells = max(floor(TILE_CM / size + 0.5), 1.0);
        float3 x = tiled * (cells / TILE_CM);
        float3 i0 = floor(x);
        i0 -= cells * floor(i0 / cells);
        float3 i1 = i0 + 1.0;
        i1 -= cells * floor(i1 / cells);
        float3 u = frac(x);
        float3 f = u * u * (3.0 - 2.0 * u);
        float3 df = 6.0 * u * (1.0 - u);
        i0 += salt;
        i1 += salt;
        float n000 = Hash(float3(i0.x, i0.y, i0.z));
        float n100 = Hash(float3(i1.x, i0.y, i0.z));
        float n010 = Hash(float3(i0.x, i1.y, i0.z));
        float n110 = Hash(float3(i1.x, i1.y, i0.z));
        float n001 = Hash(float3(i0.x, i0.y, i1.z));
        float n101 = Hash(float3(i1.x, i0.y, i1.z));
        float n011 = Hash(float3(i0.x, i1.y, i1.z));
        float n111 = Hash(float3(i1.x, i1.y, i1.z));
        float k0 = n000;
        float k1 = n100 - n000;
        float k2 = n010 - n000;
        float k3 = n001 - n000;
        float k4 = n000 - n100 - n010 + n110;
        float k5 = n000 - n010 - n001 + n011;
        float k6 = n000 - n100 - n001 + n101;
        float k7 = -n000 + n100 + n010 - n110 + n001 - n101 - n011 + n111;
        float val = k0 + k1 * f.x + k2 * f.y + k3 * f.z
                  + k4 * f.x * f.y + k5 * f.y * f.z + k6 * f.z * f.x
                  + k7 * f.x * f.y * f.z;
        float3 grad = df * float3(
            k1 + k4 * f.y + k6 * f.z + k7 * f.y * f.z,
            k2 + k5 * f.z + k4 * f.x + k7 * f.z * f.x,
            k3 + k6 * f.x + k5 * f.y + k7 * f.x * f.y
        );
        return float4(grad, val);
    }
    // An integral lattice in the prevailing wind frame over the tiled
    // planet. Only the phase of a ripple varies locally. Differentiating
    // a rotating frame times a kilometre-long position made dense streaks.
    float4 WindBed(float3 p, float size, float crossScale, float salt, float bend)
    {
        float n = floor(TILE_CM / size + .5);
        float3 wind = round(n*float3(-.28,-.91,-.30));
        float3 bank = round(n*crossScale*float3(.956,-.294,0.));
        float3 rise = round(n*float3(-.088,-.287,.954));
        float3 cell = float3(dot(p,wind),dot(p,bank),dot(p,rise))/n;
        cell.x += bend;
        float4 sand = AtGrad(cell,size,salt);
        sand.xyz = (wind*sand.x+bank*sand.y+rise*sand.z)/n;
        return sand;
    }
    // Broad light and dark drifts, about 32 m and 10 m across.
    float Drift(float3 tiled)
    {
        return 0.76 + 0.48 * At(tiled, 2400.0, 0.0);
    }
    // The colour of grass at a place: lush deep-emerald hollows and sunlit warm olive-gold
    // rolling meadow swells, painterly valley-scale fields, turning golden amber steppe
    // where the climate is dry. Used by ground and distant meadow coverage.
    float3 Grass(float3 tiled, float dryness)
    {
        float drySat = saturate(dryness);
        float dVal = At(tiled, 2400.0, 0.0);
        float3 c = float3(GRASS_TARGET) * (0.76 + 0.48 * dVal);
        // Broad valley-scale painterly meadow fields (~340 m) + rolling meadow swells (~62 m).
        float fieldMacro = At(tiled, 34000.0, 18.0);
        c *= lerp(float3(0.74, 0.98, 0.84), float3(1.34, 1.12, 0.62), smoothstep(0.26, 0.78, fieldMacro));
        float swell = At(tiled, 6200.0, 13.0);
        c *= lerp(float3(0.80, 0.98, 0.86), float3(1.24, 1.09, 0.68), smoothstep(0.24, 0.78, swell));
        c *= lerp(0.86, 1.16, smoothstep(0.28, 0.76, swell));
        // Local clover/fescue hue drift (15 m) reusing dVal for arm's-length mottling.
        c *= lerp(float3(1.16, 1.04, 0.74), float3(0.84, 1.00, 1.08), At(tiled, 1500.0, 7.0));
        c *= 0.88 + 0.24 * dVal;
        // Riparian & valley-hollow emerald lushness where moisture is high.
        float lush = 1.0 - smoothstep(0.06, 0.32, drySat);
        c *= lerp(float3(1.0, 1.0, 1.0), float3(0.80, 1.12, 0.76), lush * 0.65);
        // Smooth transition into golden savanna / dry amber steppe where dry > 0.15.
        [branch] if (drySat > 0.15)
        {
            float steppe = smoothstep(0.42, 0.86, drySat + (At(tiled, 1400.0, 3.0) - 0.5) * 0.28);
            float straw = saturate(steppe * 0.82 + 0.22 * smoothstep(0.64, 0.92, dVal) * smoothstep(0.15, 0.55, drySat));
            c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)) * float3(2.05, 1.56, 0.66), straw);
        }
        return c;
    }
};
FPlanetTone Tone;
"""
TONE_HLSL = TONE_STRUCT_HLSL + r"""
float3 P = Tone.Tile(Parameters.AbsoluteWorldPosition);
"""

# Used by the landscape and the rock formations on it.
PROJECTED_SURFACE_HLSL = r"""
// Follow one sightline through the scan's measured heights. All channels at
// an intersection must move together. Gradients are from the original patch
// coordinates, so occlusion edges don't force the albedo to its last mip.
// Never rotate or divide an absolute planetary coordinate at pixel
// precision. Reduce each 96 m step to fractional turns first. The two
// factors keep the products small even on the far side of the planet.
struct FGroundProjection
{
    float2 xy;
    float2 blocks;
    float2x2 turn;
    void Set(float2 localM, float2 snappedM, float2x2 axes)
    {
        xy=mul(axes,localM);
        blocks=round(snappedM*(1./96.));
        turn=axes;
    }
    float2 Address(float2 tileM)
    {
        float2 high=round(blocks*(1./64.));
        float2 low=blocks-high*64.;
        float2x2 stepUV=float2x2(turn[0]*(96./tileM.x),turn[1]*(96./tileM.y));
        stepUV-=round(stepUV);
        float2x2 jumps=stepUV*64.;
        jumps-=round(jumps);
        float2 cycle=frac(frac(mul(jumps,high))+frac(mul(stepUV,low)));
        return xy/tileM+cycle;
    }
};
struct FFootprint
{
    float2 uv;
    float2 dxUV;
    float2 dyUV;
    float horizon;
    float centre;
    float referenceMip;
    float3 axisU;
    float3 axisV;

    void Trace(Texture2D Pack, SamplerState Fil, FGroundProjection plane, float2 dxM, float2 dyM,
               float3 scale, float3 u, float3 v, float3 eye, float3 light, float3 faceN,
               float weight, float distanceCm, float2 phase)
    {
        uint mapX, mapY;
        Pack.GetDimensions(mapX,mapY);
        // Scans have square texels but some tracks cover rectangular
        // ground. Use the cooked map and its measured physical width.
        float2 resolution=max(1.,float2(mapX,mapY));
        float2 tileM=max(.05,scale.x)*(resolution/resolution.x);
        float2 perM=rcp(tileM);
        uv=plane.Address(tileM)+phase;
        referenceMip=max(0.,log2(resolution.x)-3.15);
        axisU=u;
        axisV=v;
        dxUV = dxM * perM;
        dyUV = dyM * perM;
        horizon=1.;
        centre=scale.z;
        float3 sight = eye - faceN * dot(faceN,eye);
        float facing = saturate(dot(faceN,eye));
        float nearTrace = 1.-smoothstep(260.,1650.,distanceCm);
        float range = min(.106, scale.y) * weight * nearTrace * smoothstep(.026,.162,facing);
        float2 sx=dxUV*resolution;
        float2 sy=dyUV*resolution;
        float major=max(.0001,max(length(sx),length(sy)));
        float minor=abs(sx.x*sy.y-sx.y*sy.x)/major;
        float mip=max(0.,log2(max(.36*major,.84*minor)));
        float2 slope = float2(dot(sight,u),dot(sight,v)) * perM / max(.185,facing);
        float2 run = slope * range;
        // Bound the ray at grazing angles. The less than one-pixel case is
        // continuous with the normal-only sample at the outer edge.
        [branch] if (range>.00024 && dot(run,run)>1.e-8)
        {
            float stride = rcp(lerp(15.,7.,facing));
            float2 start = uv + run*(1.-scale.z);
            float2 cursor = start;
            float z=1.;
            float lastError=0.;
            float error=1.-Texture2DSampleLevel(Pack,Fil,cursor,mip).a;
            [loop] for(int tap=0;tap<16;++tap)
            {
                if (error<=0.) break;
                lastError=error;
                z-=stride;
                cursor-=run*stride;
                error=z-Texture2DSampleLevel(Pack,Fil,cursor,mip).a;
            }
            float f = saturate(-error/max(.00001,lastError-error));
            float predicted=z+stride*f;
            float2 hit=start-run*(1.-predicted);
            float residual=predicted-Texture2DSampleLevel(Pack,Fil,hit,mip).a;
            float below = residual<0. ? predicted : z;
            float above = residual<0. ? z+stride : predicted;
            float eb = residual<0. ? residual : error;
            float ea = residual<0. ? lastError : residual;
            float level=lerp(below,above,saturate(-eb/max(.00001,ea-eb)));
            uv=start-run*(1.-level);
            // Directional cavity visibility. The material attenuates direct
            // light only on the sunlit side. Terrain keeps its own cast shadow.
            float sun = dot(faceN,light);
            [branch] if(sun>.035 && sun<.96 && range>.002)
            {
                float3 lateral=light-sun*faceN;
                float2 advance=float2(dot(lateral,u),dot(lateral,v))*perM*range/max(.12,sun);
                float occluded=0.;
                [unroll] for (int j=1; j<=4; ++j)
                {
                    float t=.020*j*j;
                    float top=Texture2DSampleLevel(Pack,Fil,uv+advance*t,mip+.23*j).a;
                    occluded=max(occluded,smoothstep(.009,.115,top-level-t));
                }
                horizon=1.-.58*occluded*nearTrace*smoothstep(.035,.20,sun);
            }
        }
    }
    float3 Vector(float2 rg, float3 normal)
    {
        float2 tangent=rg*2.-1.;
        float2 gradient=tangent * rsqrt(max(.195,1.-dot(tangent,tangent)));
        float3 offset=axisU*gradient.x+axisV*gradient.y;
        return offset-normal*dot(offset,normal);
    }
};
// Registered foundation maps share one footprint. A spatially coincident
// scan above this layer already owns most of the apparent surface relief.
// Reserve the full height span for exposed rock and unpainted substrate.
struct FBaseScan
{
    float3 albedo;
    float3 slope;
    float3 masks;
    void Tap(Texture2D D, Texture2D B, Texture2D A, SamplerState Fil,
             FGroundProjection mapping, float2 dx, float2 dy, float3 u, float3 v,
             float3 shape, float3 eye, float3 sun, float3 n, float relief,
             float distCM, float mixWeight)
    {
        FFootprint foot;
        foot.Trace(A,Fil,mapping,dx,dy,shape,u,v,eye,sun,n,relief,distCM,float2(0.,0.));
        float3 rgb=Texture2DSampleGrad(D,Fil,foot.uv,foot.dxUV,foot.dyUV).rgb;
        float2 rg=Texture2DSampleGrad(B,Fil,foot.uv,foot.dxUV,foot.dyUV).rg;
        float4 armh=Texture2DSampleGrad(A,Fil,foot.uv,foot.dxUV,foot.dyUV);
        // Direct illumination is attenuated by the ridge test. The red
        // mask controls indirect occlusion. Metalness is zero on soil.
        albedo+=mixWeight*rgb*foot.horizon;
        slope+=mixWeight*foot.Vector(rg,n);
        masks+=mixWeight*float3(armh.rg,armh.a-shape.z);
    }
};

// R is visible area. The other channels are premultiplied first-hit
// moments, so linear mips preserve even very small silhouettes.
struct FGrassStratum
{
    float coverage;
    float3 colour;
    float occlusion;

    void Evaluate(float4 projected, float roots, float cosine, float aspect, float4 fit,
                  float3 means, float3 pigment, float moisture, float vigor)
    {
        float fraction = saturate(roots);
        // Fit log2 of the free path, anchored at zero and full occupancy.
        // The measured tall field is almost solid from above, so fitting
        // coverage itself would miss the many partial-density overlaps.
        float logPath = fraction*(fit.x+(1.-fraction)*fit.z);
        float occupancy = 1.-exp2(logPath);
        // The cube face grid compresses towards its edges. Extra plants
        // stand a chance of filling any remaining clear part of the ray.
        float extra = max(0.,roots-1.);
        float local = saturate(projected.x * min(1.,occupancy/(1.-exp2(fit.x))));
        float heightRatio = aspect * (fit.y + (1.-fraction)*fit.w);
        float path = sqrt(1.+heightRatio*heightRatio*max(0.,rcp(max(.000625,cosine*cosine))-1.));
        coverage = saturate(1.-(1.-local)*exp2(logPath*max(0.,path*(1.+extra)-1.)));
        float also = saturate(projected.x-.025);
        float confidence = smoothstep(.0,.16,also);
        float3 moments = lerp(means,projected.yzw/max(.025,projected.x),confidence);
        float light = clamp(moments.z/means.z,.22,1.85);
        float height = clamp(moments.x/means.x,.06,2.4);
        occlusion = saturate(moments.y);
        // Project the incoming light onto a bed of upright, mutually
        // shading leaves. The exposure changes smoothly from roots to tips.
        float lambert = (.90+.10*vigor)*(1.25-.8*means.y);
        float grain = clamp(1.+(5.3-1.9*cosine)*(.53*(light-1.)+.24*(height-1.)-.68*(occlusion-means.y)),.23,1.90);
        colour = pigment*lambert*grain*lerp(float3(1.10,.90,.78),float3(.73,1.02,.94),moisture);
    }
};

"""
GROUND_CODE = TONE_STRUCT_HLSL + PROJECTED_SURFACE_HLSL + r"""
// WP carries the planet-local origin of the patch in multiples of 96 m.
// Keep the world address split during texturing and join it only for
// large-scale relief and the radial direction. This works off Arden too.
SpecularLevel = .30;
// The dynamic vertex factory stores texture coordinates in half precision.
// Object-space position retains the 32-bit mesh coordinates even while the
// planet is moving or world origin rebasing is active. Both operands are local.
float3 patchM = PatchOffsetM.rgb + .01 * GetPositionPrimitiveSpace(Parameters);
float3 surfaceM = WP.rgb + patchM;
float3 P = Tone.TileF3(fmod(WP.rgb, TILE_CM * .01) * 100. + patchM * 100.);
float2 UVX = patchM.zy;
float2 UVY = patchM.xz;
float2 UVZ = patchM.xy;
float2 Extra = float2(UV1.y, UV2.x);
// The detail picture: which way the ground faces here, and its rock and snow, drawn finer than
// the mesh. Its first and last texels lie on the patch's edges, so neighbours agree there.
float2 detailUV = (UV3 * (Texels - 1.0) + 0.5) / Texels;
float4 finer = Texture2DSample(TDetail, TDetailSampler, detailUV);
// Real-Lidar geomorphological erosion masks (R=Flow, G=Talus, B=Wear, A=Strata).
// Reuses TDetailSampler so Metal stays at 0 extra sampler slots!
float4 erosionRaw = Texture2DSample(TErosion, TDetailSampler, detailUV);
float4 erosion = erosionRaw * saturate(Tier2ErosionWeight);
float eFlow = erosion.r;
float eTalus = erosion.g;
float eWear = erosion.b;
float eStrata = erosion.a;
float2 lean = (finer.rg * 255.0 - 128.0) / 127.0;
float3 N = normalize(East.rgb * lean.x + North.rgb * lean.y + Up.rgb * sqrt(saturate(1.0 - dot(lean, lean))));
float3 bw = pow(abs(N), 10.0);
bw /= (bw.x + bw.y + bw.z);

// All tiling ground textures share TGrassDSampler so Metal stays well under its 16-sampler cap.
float2 gXx = ddx(UVX); float2 gXy = ddy(UVX);
float2 gYx = ddx(UVY); float2 gYy = ddy(UVY);
float2 gZx = ddx(UVZ); float2 gZy = ddy(UVZ);

// Dominant + optional secondary triplanar axis selection: eliminates the negligible 3rd axis
// always and skips the 2nd axis whenever dominant >= 0.96 (~80% of terrain pixels = 1 tap vs 3!).
bool domIsX = (bw.x >= bw.y && bw.x >= bw.z);
bool domIsY = (!domIsX && bw.y >= bw.z);
float2 planeD = domIsX ? WP.zy : (domIsY ? WP.xz : WP.xy);
const float2x2 straight=float2x2(1.,0.,0.,1.);
FGroundProjection UV0d;
UV0d.Set(domIsX ? UVX : (domIsY ? UVY : UVZ),planeD,straight);
float2 g0xd = domIsX ? gXx : (domIsY ? gYx : gZx);
float2 g0yd = domIsX ? gXy : (domIsY ? gYy : gZy);
float w0d = domIsX ? bw.x : (domIsY ? bw.y : bw.z);

bool secIsX = (!domIsX && (domIsY ? (bw.x >= bw.z) : (bw.x >= bw.y)));
bool secIsY = (!domIsY && !secIsX && (domIsX ? (bw.y >= bw.z) : true));
float2 planeS = secIsX ? WP.zy : (secIsY ? WP.xz : WP.xy);
FGroundProjection UV0s;
UV0s.Set(secIsX ? UVX : (secIsY ? UVY : UVZ),planeS,straight);
float2 g0xs = secIsX ? gXx : (secIsY ? gYx : gZx);
float2 g0ys = secIsX ? gXy : (secIsY ? gYy : gZy);
float w0s = secIsX ? bw.x : (secIsY ? bw.y : bw.z);
float secBlend = (Dist < 5000.0 && w0s > 0.06) ? (w0s / (w0d + w0s)) : 0.0;

// Carry the phase through the rotation too. Restarting from zero at
// each patch edge only works for repeats which divide the snap exactly.
#define TRI_TAP(T, UV, GX, GY, S) Texture2DSampleGrad(T, TGrassDSampler, (UV).Address(float2(S,S)), (GX) / (S), (GY) / (S))
#define TRI_COLOR_PAIR(T, UD, GXD, GYD, US, GXS, GYS, S) \
    (TRI_TAP(T, UD, GXD, GYD, S).rgb * (1.0 - secBlend) \
   + (secBlend > 0.0 ? TRI_TAP(T, US, GXS, GYS, S).rgb * secBlend : float3(0.0, 0.0, 0.0)))
#define TRI_COLOR(T, S) TRI_COLOR_PAIR(T, UV0d, g0xd, g0yd, UV0s, g0xs, g0ys, S)

// Distortion-free rotated triplanar coordinates (37 deg mid, 29 deg + 73 deg non-aligned dual far)
// break all visible tiling grids across incommensurate scales while keeping crisp un-swirled rock
// photography and ZERO extra per-pixel noise cost on grass/water/sky pixels.
float2x2 rot37 = float2x2(0.7986355, -0.6018150, 0.6018150, 0.7986355);
float2x2 rot29 = float2x2(0.8746197, -0.4848096, 0.4848096, 0.8746197);
float2x2 rot73 = float2x2(0.2923717, -0.9563048, 0.9563048, 0.2923717);
FGroundProjection UVdm; UVdm.Set(UV0d.xy,planeD,rot37); float2 gdxm = mul(rot37, g0xd); float2 gdym = mul(rot37, g0yd);
FGroundProjection UVsm; UVsm.Set(UV0s.xy,planeS,rot37); float2 gsxm = mul(rot37, g0xs); float2 gsym = mul(rot37, g0ys);
FGroundProjection UVdf1; UVdf1.Set(UV0d.xy,planeD,rot29); float2 gdxf1 = mul(rot29, g0xd); float2 gdyf1 = mul(rot29, g0yd);
FGroundProjection UVdf; UVdf.Set(UV0d.xy,planeD,rot73); float2 gdxf = mul(rot73, g0xd); float2 gdyf = mul(rot73, g0yd);
#define TRI_COLOR_M(T, S) TRI_COLOR_PAIR(T, UVdm, gdxm, gdym, UVsm, gsxm, gsym, S)
float3 scanU=domIsX ? float3(0.,0.,1.) : float3(1.,0.,0.);
float3 scanV=domIsY ? float3(0.,0.,1.) : float3(0.,1.,0.);
float3 minorU=secIsX ? float3(0.,0.,1.) : float3(1.,0.,0.);
float3 minorV=secIsY ? float3(0.,0.,1.) : float3(0.,1.,0.);
float3 turnU=rot37[0][0]*scanU+rot37[0][1]*scanV;
float3 turnV=rot37[1][0]*scanU+rot37[1][1]*scanV;
#define TRI_COLOR_F1(T, S) TRI_TAP(T, UVdf1, gdxf1, gdyf1, S).rgb
#define TRI_COLOR_F(T, S) TRI_TAP(T, UVdf, gdxf, gdyf, S).rgb

#define TRI_N_AXIS(ISX, ISY, TN) (ISX ? float3(N.x, N.y + TN.y, N.z + TN.x) : (ISY ? float3(N.x + TN.x, N.y, N.z + TN.y) : float3(N.x + TN.x, N.y + TN.y, N.z)))
#define TRI_NORMAL_PAIR(T, UD, GXD, GYD, US, GXS, GYS, S, OUT) { \
    float2 nd_ = TRI_TAP(T, UD, GXD, GYD, S).rg * 2.0 - 1.0; \
    OUT = TRI_N_AXIS(domIsX, domIsY, nd_); \
    [branch] if (secBlend > 0.0) { \
        float2 ns_ = TRI_TAP(T, US, GXS, GYS, S).rg * 2.0 - 1.0; \
        OUT = lerp(OUT, TRI_N_AXIS(secIsX, secIsY, ns_), secBlend); \
    } }
#define TRI_NORMAL(T, S, OUT) TRI_NORMAL_PAIR(T, UV0d, g0xd, g0yd, UV0s, g0xs, g0ys, S, OUT)
// UV gradients are covectors. Undo the look-up rotation before projection.
#define TRI_NORMAL_M(T, S, OUT) { \
    float2 nd_ = mul(TRI_TAP(T, UVdm, gdxm, gdym, S).rg * 2. - 1., rot37); \
    OUT = TRI_N_AXIS(domIsX, domIsY, nd_); \
    [branch] if (secBlend > 0.) { \
        float2 ns_ = mul(TRI_TAP(T, UVsm, gsxm, gsym, S).rg * 2. - 1., rot37); \
        OUT = lerp(OUT,TRI_N_AXIS(secIsX,secIsY,ns_),secBlend); \
    } }
#define TRI_NORMAL_F1(T, S, OUT) { float2 nd_ = mul(TRI_TAP(T, UVdf1, gdxf1, gdyf1, S).rg * 2.0 - 1.0, rot29); OUT = TRI_N_AXIS(domIsX, domIsY, nd_); }
#define TRI_NORMAL_F(T, S, OUT) { float2 nd_ = mul(TRI_TAP(T, UVdf, gdxf, gdyf, S).rg * 2.0 - 1.0, rot73); OUT = TRI_N_AXIS(domIsX, domIsY, nd_); }

float dry = saturate(Extra.x);
float3 up = normalize(surfaceM + float3(0.0, 0.0, 1e-5));
float upDot = dot(normalize(N), up);
float slopeVal = 1.0 - upDot;
float face = smoothstep(0.16, 0.42, slopeVal);
// Steep rock cliff mask: begins at 22 deg (1 - cos 22 = 0.073) and ramps strongly past 32 deg (0.152).
float steepCliff = saturate(smoothstep(0.073, 0.26, slopeVal) * (0.42 + 0.58 * smoothstep(0.152, 0.34, slopeVal)));
float isLivingWorld = (Bare < 0.01 && (BiomeMode < 0.5 || (BiomeMode > 1.5 && BiomeMode < 3.5))) ? 1.0 : 0.0;
float isDesertWorld = (Bare < 0.01 && BiomeMode > 0.5 && BiomeMode < 1.5) ? 1.0 : 0.0;
float isAlpineWorld = (Bare < 0.01 && BiomeMode > 1.5 && BiomeMode < 2.5) ? 1.0 : 0.0;
float isOceanWorld  = (Bare < 0.01 && BiomeMode > 2.5 && BiomeMode < 3.5) ? 1.0 : 0.0;

// Consistent sphere-tangent wind basis for beach/dune ripples and directional cues.
float3 windRight = normalize(cross(up, float3(0.28, 0.91, 0.30)) + float3(1e-4, 0.0, 0.0));
float3 windFwd = normalize(cross(up, windRight));

// Real-Lidar erosion-mask activation & calibrated high-contrast geological weights (exact 0.0 when TErosion is zero).
float hasErosion = saturate((eFlow + eTalus + eWear + eStrata) * 6.0);
float eFlowW   = smoothstep(0.06, 0.54, eFlow);
float eTalusW  = smoothstep(0.08, 0.56, eTalus);
float eWearW   = smoothstep(0.08, 0.56, eWear);
float eStrataW = smoothstep(0.05, 0.52, eStrata);
float cliffGateE = smoothstep(0.034, 0.16, slopeVal); // activates cleanly from ~15 deg up
float isVolcanicWorld = (Bare > 0.01 && BiomeMode > 3.5 && BiomeMode < 4.5) ? 1.0 : 0.0;

float snowCover = finer.a * (1.0 - Bare);
float rockCover = finer.b;
// Tier 2 Real-Lidar layer control: exposed convex ridges (eWear), stratified cliffs (eStrata), and steep
// talus fans (eTalus) drive the ACTUAL PBR rock/snow/vegetation weights EARLY instead of only tinting late!
if (hasErosion > 0.004)
{
    float desertRockOk = isDesertWorld > 0.5 ? smoothstep(0.05, 0.20, rockCover) : 1.0;
    float wearExpose = eWearW * smoothstep(0.018, 0.13, slopeVal) * 0.88;
    float strataExpose = eStrataW * cliffGateE * 0.94;
    float talusExpose = eTalusW * smoothstep(0.040, 0.16, slopeVal) * 0.48;
    rockCover = saturate(rockCover + (wearExpose + strataExpose + talusExpose) * desertRockOk);
    // Blow snow off razor-sharp wind-scoured alpine ridges & pack snow/ice into concave chutes.
    snowCover = saturate(snowCover - eWearW * cliffGateE * 0.42 + eFlowW * smoothstep(0.06, 0.40, snowCover) * 0.38);
}
// Riparian succession at approach distances. Anchor the hummocks to
// stable patches on the planet, even while the quadtree is changing LOD.
// Each row of this rotated basis is integral with length three. Advancing
// one full tile on any axis reaches an equivalent point on the new grid.
float groundPixelM = max(.001, sqrt(max(dot(gZx,gZx) + gXx.x*gXx.x, dot(gZy,gZy) + gXy.x*gXy.x)));
float hollows = 0., hummocks = 0., sedge = 0., leeShelter = 0.;
float3 meadowGrain = 1.;
float3 grassyNormal = 0.;
[branch] if (isLivingWorld > .5 && Dist > 10500. && Dist < 3.6e6 && slopeVal < .19)
{
    // A low broad saddle is likely to retain moisture. Subtle, sinuous
    // strips along its floor pick up alder and dark sedges. Keep this
    // broken up into shallow pools, not uniform lines on every contour.
    float openLand = smoothstep(10500.,33000.,Dist) * (1.-smoothstep(.03,.19,slopeVal));
    float3 localBed = P - up * UV2.y * 72.;
    float3 rotated = float3(dot(localBed,float3(1.,2.,2.)),dot(localBed,float3(2.,1.,-2.)),
                            dot(localBed,float3(-2.,2.,-1.)));
    float bed = Tone.At(rotated, 53700., 242.);
    float3 bars = P + (bed-.5)*float3(-7120.,4630.,3810.);
    float4 tussock = Tone.AtGrad(bars, 3970., 28.);
    float smallFade = 1. - smoothstep(2.1,7.2,groundPixelM);
    float4 clump = float4(0.,0.,0.,.5);
    [branch] if (smallFade > .001)
    {
        clump = Tone.AtGrad(rotated + (tussock.w-.5)*float3(1740.,-2900.,1560.), 2490., 189.);
    }
    float banks = 1.-smoothstep(8.,37.,groundPixelM);
    float details = openLand * banks * (1.-smoothstep(1.5e6,3.6e6,Dist));
    float bar = (tussock.w-.5) * (1.-smoothstep(6.,23.,groundPixelM));
    float stalks = (clump.w-.5) * smallFade;
    // The grain of bent grass is still visible within the much larger
    // patches of dry heath. Carry the same two source scans uphill,
    // exploiting their different rotations and natural colour scales.
    // Widen the gradient to cover the gentle warp at grazing angles.
    float sward = 0.;
    [branch] if (details > .002)
    {
        FGroundProjection bankUV = UVdf;
        FGroundProjection hayUV = UVdf1;
        // Small offsets in metres derived from the shared wetland mask.
        bankUV.xy += float2(62., -39.)*(bed-.5);
        hayUV.xy += float2(-26., 47.)*(bed-.5);
        float3 moss = TRI_TAP(TGrassD, bankUV, gdxf*1.27, gdyf*1.27, 307.).rgb * GRASS_UNIT;
        float3 hay = TRI_TAP(TDryD, hayUV, gdxf1*1.28, gdyf1*1.28, 491.).rgb * DRY_UNIT;
        float blend = saturate(.29 + .43*dry + .58*(bed-.47) - .32*eFlow - .37*bar);
        float3 fibre = lerp(moss, hay, blend);
        sward = clamp(dot(fibre-1.,float3(.27,.61,.12)), -.68,.79);
        meadowGrain = 1. + details*clamp(.46*(fibre-1.)+.46*sward,-.41,.51);
    }
    float channel = bed + .24*bar + .073*stalks + .155*sward;
    float retention = saturate(.38 + 1.23*bar + .84*stalks + .62*eFlow + .26*(.5-dry));
    hollows = details * (1.-smoothstep(.021,.132,abs(channel-.46))) * retention;
    leeShelter = details * saturate(.48 - 1.58*(channel-.45)) * (.3+.7*retention);
    hummocks = details * (.66*bar + .59*stalks + .34*sward);
    sedge = details * smoothstep(.46,.89,.43 + bar + .83*stalks) * retention;
    float3 fineGradient = float3(dot(clump.xyz,float3(1.,2.,-2.)),dot(clump.xyz,float3(2.,1.,2.)),
                                dot(clump.xyz,float3(2.,-2.,-1.))) / 3.;
    grassyNormal = (.076*tussock.xyz + .139*smallFade*fineGradient) * details;
    grassyNormal -= N*dot(N, grassyNormal);
}
// At flight altitudes use the terrain's actual elevation, water balance,
// slope, forest density and erosion channels. A patch's dominant biome can
// change at an LOD boundary, so keep its material overrides near the camera.
// A camera at eye height looks through many more rows of leaves than
// an observer above them. Each photograph encodes 12,800 actual clumps
// on 28.8 m of ground. Filter visibility-weighted moments, then divide.
// Preserve the landscape's slope, canopy, wet bank, snow and rock masks.
float3 canopyColour = 0.;
float canopyBlend = 0.;
float canopyShade = 1.;
float grassOnly = isLivingWorld*(1.-isOceanWorld)*(1.-isAlpineWorld);
// A drainage score indicates accumulation, even in dry weather. The signed
// freshwater bank and sea level share the bed's 0.6 to 1.88 m drying interval.
// Keep the registered submerged surface and the existing weather film intact.
float bankClearance = min(UV2.y,(WA*255.-128.)*.02);
float dryRunoff = grassOnly * smoothstep(.6,1.88,bankClearance) * (1.-saturate(SurfaceWater.x));
// The same three strata as live scatter. Project their two constituent
// types independently. Averaging the leaf counts before testing coverage
// would suppress the overlap and clump gaps between tall and short grass.
float diagram = 0.;
float meadow = MeadowView.x > .01 ? grassOnly : 0.;
[branch] if (meadow>.5)
{
    float rangeCm = 100.*MeadowView.x;
    float toField = smoothstep(.47*rangeCm,.985*rangeCm,Dist);
    float missing = 1.;
    [branch] if (MeadowGrid.z > 0.)
    {
        // UV3 indexes the actual terrain patch in cube-face coordinates.
        // Never shift the live-cell test with leaf parallax or wind.
        float width = 128.;
        float plane = floor(MeadowGrid.y/width);
        float2 grid = MeadowGrid.xy + UV3 * MeadowGrid.z;
        float2 edge = frac(grid)-.5;
        float2 sampleCell = floor(grid)+.5 + sign(edge)*smoothstep(.435,.565,abs(edge));
        // X wraps in the sampler. Use duplicated rows above/below each
        // face so bilinear filtering cannot leak between unrelated cells.
        float row = floor(grid.y)-width*floor(grid.y/width);
        float y = plane*(width+2.)+1.+row+(sampleCell.y-floor(grid.y));
        float2 lookup = float2(sampleCell.x/width, y/(6.*(width+2.)));
        toField = smoothstep(380.,1550.,Dist);
        [branch] if (Dist<rangeCm+16500.)
        {
            float here = Texture2DSampleLevel(TMeadowLive,TGrassDSampler,lookup,0.).r;
            missing = 1.-saturate(here);
        }
    }
    float probability = max(0.,UV0.x);
    float pasture = saturate(UV0.y);
    float aspect = clamp(UV1.x,.2,1.35);
    float visible = toField * (1.-smoothstep(1.45e6,3.8e6,Dist));
    [branch] if (visible>.0001 && probability>.0001 && missing>.0001)
    {
        float3 ray = normalize(Parameters.CameraVector);
        // Scatter grows along the radial direction even on low slopes.
        float cosine = abs(dot(ray,up));
        // averages several clumps. Preserve mean gaps when evaluating that average
        // through the nonlinear transmission of the short and tall strata.
        float unresolved = saturate((Dist-4000.)*(1./44500.));
        float understory = smoothstep(.27,1.17,UV2.x);
        float seepage = smoothstep(.12,.74,eFlow);
        float fieldVariance = (.30+1.53*understory)*(1.-.126*seepage*(1.-.72*understory));
        float depthBias = unresolved*fieldVariance*(.264+.736*pasture)*(probability+.044*understory);
        float grazing = .018+max(.1,cosine);
        probability *= grazing/(grazing+depthBias);
        // Shorter tufts have a larger fraction buried at the same sink.
        probability *= 1.-.40*saturate(1.-aspect)*cosine*cosine;
        float3 leanM = (ray-up*dot(ray,up))/max(.14,cosine);
        float2 planar = domIsX ? leanM.zy : (domIsY ? leanM.xz : leanM.xy);
        float sway = Tone.At(P,5140.,288.)-.5;
        float vigor = saturate((aspect-.62)*2.25);
        float moisture = saturate(.55-.48*dry+.54*eFlow+.20*hollows+.32*(vigor-.5)+.12*sway);
        FGroundProjection shortMap=UVdm;
        FGroundProjection tallMap=UVdf1;
        // Position the field at the measured first hit above the root
        // plane. Keep the distortion in world metres as the terrain streams.
        shortMap.xy += mul(rot37,planar)*(.06827*aspect) + float2(-2.,4.)*sway;
        tallMap.xy += mul(rot29,planar)*(.21888*aspect) + float2(3.,-2.)*sway;
        float4 fieldA=TRI_TAP(TCanopyMeadow,shortMap,gdxm,gdym,28.8);
        float4 fieldB=TRI_TAP(TCanopyPasture,tallMap,gdxf1,gdyf1,28.8);
        FGrassStratum shortLeaves;
        FGrassStratum longLeaves;
        shortLeaves.Evaluate(fieldA,probability*(1.-pasture),cosine,aspect,
            float4(-.9017378,.829,.0535162,-.0878113), float3(.151718,.509879,.261187),
            float3(.072656,.086299,.034155),moisture,vigor);
        longLeaves.Evaluate(fieldB,probability*pasture,cosine,aspect,
            float4(-4.2534377,.778,.4396918,-.1385845), float3(.198978,.696176,.377641),
            float3(.157145,.157074,.074189),moisture,vigor);
        // Tall leaves intercept first. Neighbouring meadows retain their
        // own soil colour, stone and runoff wherever a ray reaches the soil.
        float2 weights=float2(shortLeaves.coverage*(1.-longLeaves.coverage),longLeaves.coverage);
        // The tips of short tufts can clear a bent pasture blade. Recover
        // their share of the measured overlap without adding extra cover.
        float firstShort = shortLeaves.coverage*longLeaves.coverage*(.095+.12*cosine);
        weights += float2(firstShort,-firstShort);
        float coverSum = weights.x+weights.y;
        weights /= max(.0001,coverSum);
        float occ = dot(weights,float2(shortLeaves.occlusion,longLeaves.occlusion));
        float3 pigment = shortLeaves.colour*weights.x+longLeaves.colour*weights.y;
        float wind = max(.54,1.+.38*sway+.52*hummocks-.23*hollows-.18*sedge);
        float3 drift = lerp(float3(1.,1.,1.),meadowGrain,.62);
        // A view along the light sees fewer shaded leaf undersides.
        float3 toKey = ResolvedView.AtmosphereLightDirection[0].xyz;
        float keyWeight = smoothstep(0.,.30,dot(up,toKey));
        float leafResponse = clamp(.197+.255*keyWeight*dot(ray,toKey),.105,.395);
        pigment *= wind*drift*MeadowView.y*leafResponse*float3(1.26,1.,.82);
        pigment *= lerp(1.,.68,saturate(SurfaceWater.x));
        pigment = lerp(pigment,float3(.49,.56,.64),saturate(SurfaceWater.y)*.43);
        canopyColour = pigment;
        canopyShade = clamp(.96-.39*occ-.09*hollows+.05*vigor,.43,1.);
        // Transfer only the missing optical depth. Applying the full
        // projection underneath live leaves would darken an entire ring.
        float residual = missing < .99999 ? 1.-pow(max(.00001,1.-coverSum),missing) : coverSum;
        canopyBlend = visible*residual*CanopyStrength;
        diagram = coverSum;
    }
    [branch] if (MeadowView.z>.5 && MeadowView.z<1.5)
    {
        Normal = N;
        AO = 1.;
        Rough = .96;
        SpecularLevel = 0.;
        Emissive = float3(pasture,diagram,saturate(probability));
        return 0.;
    }
}
float resolveField = CanopyStrength * grassOnly * (1.-meadow) * smoothstep(3100.,15200.,Dist)
                 * (1.-smoothstep(1.45e6,3.8e6,Dist));
[branch] if (resolveField>.001 && slopeVal<.17)
{
    float blockers = max(max(snowCover,rockCover), max(W.b, Extra.y*.83));
    float wash = smoothstep(.125,1.27,(WA*255.-128.)*.02);
    float plain = smoothstep(2.,8.,UV2.y) * (1.-smoothstep(825.,1500.,UV2.y));
    float viable = wash*plain*(1.-smoothstep(.024,.165,slopeVal))*
        (1.-smoothstep(.055,.74,blockers));
    [branch] if(viable>.004)
    {
        // The harvest band follows the same gentle, drier foothill
        // interval as the biome scorer. Neighbouring kinds intergrade.
        float belt = smoothstep(95.,165.,UV2.y)*(1.-smoothstep(320.,500.,UV2.y));
        float basin = Tone.At(P,27000.,286.);
        float swale = Tone.At(P,5140.,288.);
        float straw = smoothstep(.14,.89,.67*belt+.36*dry+.58*(basin-.46)-.4*hollows);
        float rootSpread=.52*swale+.48*basin;
        FGroundProjection shortUV=UVdm;
        FGroundProjection tallUV=UVdf1;
        shortUV.xy += float2(-3.,6.)*(basin-.5);
        tallUV.xy += float2(7.,-3.)*(swale-.5);
        float4 matA=TRI_TAP(TCanopyMeadow,shortUV,gdxm,gdym,28.8);
        float4 matB=TRI_TAP(TCanopyPasture,tallUV,gdxf1,gdyf1,28.8);
        float4 mat = lerp(matA,matB,straw);
        float mu = abs(dot(normalize(Parameters.CameraVector), N));
        float k=lerp(.704,1.161,straw);
        // At grazing incidence the line of sight crosses several texels
        // before reaching the ground. Include local mean occupancy to
        // avoid projecting individual vertical holes onto a distant hill.
        float mean = lerp(.522324,.382428,straw);
        float horizon = 1.-smoothstep(.055,.58,mu);
        float localCover=saturate(mat.x);
        float opticalPath=sqrt(1.+k*k*max(0.,rcp(max(mu*mu,.0025))-1.));
        float stems=saturate(.63+.48*rootSpread+.27*hummocks-.34*hollows-.18*sedge);
        // The first intersection uses the footprint under the ray. The
        // remaining rows may intersect other stems, so use the measured
        // area of the whole stand. This commutes with mip averaging.
        float conceal=1.-(1.-localCover*stems)*pow(max(.0001,1.-mean*stems),max(0.,opticalPath-1.));
        float3 average = lerp(float3(.14098,.51365,.24299),float3(.27718,.50770,.14772),straw);
        float certainty = smoothstep(.018,.19,mat.x)*(1.-.61*horizon);
        float3 moments=lerp(average,mat.yzw/max(.018,mat.x),certainty);
        float leafHeight=moments.x * lerp(.45,1.10,straw);
        float occlusion=saturate(moments.y);
        float albedo=clamp(moments.z/max(.078,lerp(.243,.148,straw)),.33,1.79);
        float transmission=lerp(.98,1.17,mu);
        float3 chlorophyll=lerp(float3(.069,.082,.027),float3(.067,.056,.023),straw);
        chlorophyll=lerp(chlorophyll,float3(.102,.072,.025),smoothstep(.34,.89,dry)*.65);
        chlorophyll*=lerp(1.,float3(.52,.85,.73),saturate(.76*hollows+.32*leeShelter+.22*sedge));
        float localHeight=clamp(leafHeight/max(.04,lerp(.06344,.30490,straw)),.08,2.35);
        float detail=clamp(.80+.33*(albedo-1.)+.22*localHeight-.64*(occlusion-.52),.38,1.64);
        float sweep=.81+.35*swale+.50*hummocks+.12*(basin-.5);
        canopyShade=clamp(.99-.26*occlusion-.13*hollows+.075*localHeight,.62,1.);
        canopyColour=chlorophyll*detail*max(.46,sweep)*transmission*lerp(1.,meadowGrain,.67);
        canopyBlend=resolveField*viable*conceal;
    }
}
// Replace the underlying soil reflection only over projected leaves.
float litLeaves = canopyBlend*meadow;
float2 leafOptics = lerp(float2(.93,.03),float2(.82,.075),saturate(SurfaceWater.x));
float survey = isLivingWorld * smoothstep(49000., 197000., Dist);
// Share rock colour and slope through each transition, including the
// second projection where an escarpment turns through an axis boundary.
#define ROCK_PAIR(SHORT_M, BLOCK_M, BLEND) { \
    float blendAxis = w0s / (w0d+w0s); \
    float3 chipsRGB = TRI_COLOR_F1(TRockD, SHORT_M); \
    float3 slabRGB = TRI_COLOR_F(TRockD, BLOCK_M); \
    float2 reliefSmall = mul(TRI_TAP(TRockN,UVdf1,gdxf1,gdyf1,SHORT_M).rg*2.-1.,rot29); \
    float2 reliefBig = mul(TRI_TAP(TRockN,UVdf,gdxf,gdyf,BLOCK_M).rg*2.-1.,rot73); \
    float blendLayer = BLEND; \
    float3 scan = lerp(chipsRGB,slabRGB,blendLayer); \
    float2 reliefXY = lerp(reliefSmall,reliefBig,blendLayer); \
    rockSlope = TRI_N_AXIS(domIsX,domIsY,reliefXY) - N; \
    [branch] if (blendAxis > .024) \
    { \
        FGroundProjection b1; b1.Set(UV0s.xy,planeS,rot29); \
        FGroundProjection b2; b2.Set(UV0s.xy,planeS,rot73); \
        float2 x1=mul(rot29,g0xs), y1=mul(rot29,g0ys), x2=mul(rot73,g0xs), y2=mul(rot73,g0ys); \
        float3 lo = TRI_TAP(TRockD,b1,x1,y1,SHORT_M).rgb; \
        float3 hi = TRI_TAP(TRockD,b2,x2,y2,BLOCK_M).rgb; \
        float2 otherSmall = mul(TRI_TAP(TRockN,b1,x1,y1,SHORT_M).rg*2.-1.,rot29); \
        float2 otherBig = mul(TRI_TAP(TRockN,b2,x2,y2,BLOCK_M).rg*2.-1.,rot73); \
        float2 otherXY = lerp(otherSmall,otherBig,blendLayer); \
        scan = lerp(scan,lerp(lo,hi,blendLayer),blendAxis); \
        rockSlope = lerp(rockSlope,TRI_N_AXIS(secIsX,secIsY,otherXY)-N,blendAxis); \
    } \
    float3 tint = scan*ROCK_GAIN/float3(ROCK_TARGET); \
    float reflectance = dot(tint,float3(.24,.63,.13)); \
    fracture = lerp(reflectance.xxx,tint,.23); \
}
float3 terrainFar = 0.;
float surveyRoughness = .83;
float3 surveyNormal = N;
float reliefAO = 1.;
[branch] if (survey > .001)
{
    float3 km = surfaceM * .001;
    float height = UV2.y;
    float3 arc = float3(dot(km,float3(.36,.48,-.8)), dot(km,float3(-.8,.60,0.)),
                        dot(km,float3(.48,.64,.60)));
    float weather = Tone.Noise(km * .027 + 17.5);
    float basin = Tone.Noise(arc * .147 + 1.21 * weather + 3.7);
    float ridge = Tone.Noise(km * .71 + 1.65 * basin + 53.);
    float grove = lerp(Tone.Noise(arc * 3.69 + 1.29 * ridge + 32.), .5, smoothstep(5.5e6, 1.9e7, Dist));
    float stand = .5;
    [branch] if (Dist < 4.2e6)
    {
        float canopyShade = Tone.Noise(arc * 9.1 + float3(.45,-.7,1.7)*grove);
        stand = lerp(saturate(canopyShade+.37*hummocks), .5, smoothstep(1.e6,4.2e6,Dist));
    }
    float valley = smoothstep(.02,.58,eFlow);
    float heightZone = smoothstep(250.,1950.,height);
    float lee = saturate(.5 + dot(N-up, float3(.54,-.32,.78)) * 1.8);
    float district = .48*(basin-.5) + .39*(ridge-.5) + .14*(grove-.5) + .12*(stand-.5);
    float rain = saturate(.81 - .71*dry - district - .22*(weather-.5) + .23*valley + .11*lee);
    float exposure = saturate(.15 + .49*heightZone + .27*eWear + .24*(1.-lee));
    float drought = smoothstep(.14, .82, 1. - rain + .28 * exposure);
    float cool = saturate(.11 + .42*heightZone + .53*isAlpineWorld + .42*abs(up.z) - .4*isOceanWorld);
    float3 heath = lerp(float3(.105,.124,.045), float3(.035,.074,.036), smoothstep(.28,.87,rain));
    heath = lerp(heath, float3(.231,.153,.066), drought * (.60+.28*basin));
    heath = lerp(heath, float3(.072,.084,.058), .49*cool);
    float margin = saturate(.67*valley + .3*smoothstep(.28,.81,W.r-.66*Extra.y));
    heath = lerp(heath, float3(.044,.071,.039), margin);
    // Differentiate drought-stressed stalks, low shrubs, and the dark
    // thin rewetted soils that trace the edges of old drainage beds.
    float coolBank = saturate(.68*hollows + .49*leeShelter + .36*sedge + .38*valley);
    heath = lerp(heath, float3(.029,.061,.028), coolBank * (.89-.31*dry));
    heath *= max(.44, .94 + .52*hummocks - .22*sedge - .29*hollows) * meadowGrain;
    float3 canopyDusk = lerp(float3(.028,.060,.019),float3(.015,.034,.022),cool);
    float3 canopySun = lerp(float3(.063,.095,.027),float3(.028,.051,.031),cool);
    float crowns = saturate(.48 + 1.32*(stand-.5) + .75*(grove-.5) + .36*(ridge-.5));
    float3 canopyTone = lerp(canopyDusk,canopySun,crowns);
    float treeEdge = saturate(Extra.y * 1.18 + (stand-.5) * .39 + (grove-.5) * .33);
    float woodland = smoothstep(.02,.74,treeEdge) * smoothstep(.001,.10,Extra.y);
    canopyTone *= max(.42,1. + .52*hummocks - .27*hollows - .18*sedge) * lerp(1.,meadowGrain,.64);
    // The distant straw canopy must retain the dark gaps between blades.
    // Hummocks and alluvial hollows still carry the local wetland colour.
    float openHeath = (1.-smoothstep(.008,.071,slopeVal))*(1.-isAlpineWorld)
                    *(1.-isOceanWorld)*(1.-smoothstep(8500.,32000.,Dist*.01));
    heath *= lerp(1.,float3(.72,.574,.48),openHeath*(1.-.45*coolBank));
    float3 land = lerp(heath, canopyTone, woodland);
    float escarpment = smoothstep(.045,.245,slopeVal);
    float cliff = saturate(rockCover + .34*escarpment + .17*eTalus);
    // Detail maps get coarse on the skyline. Preserve a broad mountain's
    // structure even when its surface averages to a mild slope. The lees
    // collect scree at the foot of exposed ribs, then give way to scrub.
    float flank = smoothstep(.0048,.055,slopeVal);
    float upland = saturate(.57*heightZone + .57*isAlpineWorld + .32*eWearW);
    float outcrop = max(flank*(.24+.51*upland),smoothstep(.09,.71,cliff));
    outcrop = saturate(outcrop + .33*escarpment) * (1.-.62*woodland);
    float fault = 0., seam = 0., rib = 0., talus = 0., mineral = 0.;
    float3 reliefNormal = 0.;
    float3 scanned = 1.;
    [branch] if (outcrop > .001 && Dist < 8.2e6)
    {
        // Stretch fans down the slope. Large folds steer progressively
        // smaller cuts. Level and pixel footprint both gate fine bands.
        float fade = (1.-smoothstep(3.5e6,8.2e6,Dist))*(1.-smoothstep(43.,153.,groundPixelM));
        float finerFade = 1.-smoothstep(8.,31.,groundPixelM);
        float rubbleFade = 1.-smoothstep(2.3,9.,groundPixelM);
        float3 rockM = P - up*height*86.;
        float3 lithology = rockM + float3(17800.,-12800.,8200.)*(ridge-.5);
        float4 buttress = Tone.AtGrad(lithology,37100.,226.);
        float4 crag = Tone.AtGrad(lithology + float3(6800.,4380.,-5300.)*(buttress.w-.5), 9600., 211.);
        float4 cleft = Tone.AtGrad(lithology + (crag.w-.5)*2710., 2610., 193.);
        float4 chips = float4(0.,0.,0.,.5);
        [branch] if (rubbleFade>.001) { chips = Tone.AtGrad(P + (cleft.w-.5)*740., 714., 51.); }
        float fold = .74*buttress.w + .26*crag.w + .112*(cleft.w-.5)*finerFade + .041*(chips.w-.5)*rubbleFade;
        float valleyLine = abs(fold-.505);
        float canyon = 1.-smoothstep(.01,.092,valleyLine);
        float cleftLine = abs(crag.w+.21*(cleft.w-.5)*finerFade-.48);
        float channel = 1.-smoothstep(.008,.069,cleftLine);
        fault = saturate(.84*canyon+.67*channel*finerFade) * outcrop*fade;
        rib = smoothstep(.068,.25,valleyLine)*outcrop*fade;
        mineral = ((buttress.w-.5)*.76 + (crag.w-.5)*.68) * fade;
        // Granite is cut by intersecting sheets and joints. Evaluate them
        // on the planet, independent of the tile and the view. A periodic
        // function of height used to repeat every 76 m on every summit.
        // Stretch the coarser sheets along strike. Let the direction of
        // the local scarp and its worn recesses interrupt the contact.
        float3 plate = float3(arc.x*3.37,arc.z*2.11,arc.y*2.76 + height*.0113);
        plate += (buttress.w-.5)*float3(.78,-.47,1.23) + (crag.w-.5)*float3(-.15,.17,.44);
        float quartz = Tone.Noise(plate+37.88) + .104*(cleft.w-.5)*finerFade;
        float joint = Tone.Noise(float3(arc.x*7.38-arc.y*3.11,arc.y*2.73,
            arc.z*4.11 - height*.0062)+(.43*quartz+.87*fold)+16.46);
        float fractureMask = smoothstep(.19,.65, .76*joint + .51*eStrata - .25*eWear);
        float breakWidth = .017 + .018*rubbleFade + .031*smoothstep(3.,19.,groundPixelM);
        float fissure = 1.-smoothstep(.002,breakWidth+.036,abs(quartz-.47));
        float lip = 1.-smoothstep(.005,breakWidth+.023,abs(quartz-.54));
        seam = (.46*lip - .86*fissure + .22*(quartz-.5)) *
            fractureMask * (.74+.26*grove) * outcrop*finerFade*fade;
        mineral += ((quartz-.5)*.51 + (joint-.5)*.48)*outcrop*fade;
        float spine = smoothstep(.34,.62,joint+.34*(crag.w-.5))*(1.-fault);
        rib *= .63+.57*spine;
        talus = (1.-smoothstep(.034,.159,slopeVal)) * saturate(.12 + 1.46*upland + eTalusW) *
            saturate(.75*canyon+.46*channel+.47*(cleft.w-.5)*finerFade+.44*eTalusW) * flank * fade;
        float3 breakage = (.69*buttress.xyz + .82*crag.xyz) * (fold-.505)/max(.069,valleyLine);
        breakage += cleft.xyz*(.65*finerFade) + chips.xyz*(.42*rubbleFade);
        breakage -= .84*up*dot(up,breakage);
        reliefNormal = (.245+.147*spine)*breakage*outcrop*fade + up*(.13*seam);

        // Keep the scanned rock beyond the close-range pass. Distribute
        // two sizes in patches, in different rotated planes, and blend
        // projections across dominant-axis changes even far from camera.
        // All derivatives above the branch use metres. Separate the snap
        // origin to prevent sub-pixel swimming over large planet radii.
        float weathering = smoothstep(.23,.78, .59*crag.w+.41*grove+.25*(buttress.w-.5));
        float3 rockSlope, fracture;
        ROCK_PAIR(173.,667.,lerp(.23,.88,weathering))
        scanned = lerp(1.,clamp(1.+1.68*(fracture-1.),.31,2.24),fade);
        reliefNormal -= rockSlope * (1.12*outcrop*fade);
        reliefNormal -= N*dot(N,reliefNormal);
    }
    float strataFar = saturate(.37*weather + .32*ridge + .31*grove + .105*eStrata + .10*seam + .33*mineral);
    // Blue-grey weathered stone and warmer feldspar in fresh exposures.
    // Keep the bright end below the adjacent snow and leave a small
    // diffuse response even in the narrow cuts between spurs.
    float3 shale = lerp(float3(.049,.057,.062),float3(.056,.067,.084),cool);
    float3 granite = lerp(float3(.207,.153,.103),float3(.182,.171,.155),cool);
    float3 cliffTone = lerp(shale,granite,smoothstep(.108,.894,strataFar));
    float oxide = smoothstep(.44,.76,.64*basin + .36*grove - .42*mineral - .11*eFlow) * (1.-.64*cool);
    cliffTone *= lerp(1.,float3(1.25,.92,.72),oxide);
    cliffTone *= max(.49,1. + .295*rib + .241*seam - .436*fault) * lerp(1.,scanned,.86);
    float geological = smoothstep(.084,.84,cliff+.26*flank*upland+.24*rib+.15*mineral*flank) * (1.-.57*woodland);
    land = lerp(land,cliffTone,geological);
    // The scree apron shares the local parent rock, with pale fragments
    // sitting over darker, finer gravel along the watercourses.
    float3 scree = lerp(float3(.116,.088,.064),float3(.134,.132,.121),cool);
    scree = lerp(scree,cliffTone,.44) * (1.08-.23*valley);
    land = lerp(land,scree*lerp(1.,scanned,.49),talus*.85);
    land *= max(.57, 1.+.28*mineral*flank-.20*fault);
    float surf = max(saturate(W.b), (1.-smoothstep(0.,5.,height)) * (1.-escarpment) * .74);
    float3 beach = lerp(float3(.204,.151,.076), float3(.423,.355,.219), isOceanWorld);
    land = lerp(land, beach * (.78+.42*ridge), saturate(surf));
    // Scour rock spines and settle the remaining snow into cuts.
    float snowEdge = smoothstep(.01,.32,snowCover);
    float driftFar = saturate(snowCover + (ridge-.5)*.095 + .12*valley +
        (.39*fault - .47*rib + .097*seam + .27*talus + .16*(lee-.5) -
         .18*escarpment + .26*(scanned.g-1.))*snowEdge);
    float snowField = smoothstep(.16,.89,driftFar);
    float3 glacier = lerp(float3(.39,.48,.56),float3(.78,.80,.84),saturate(.21+.45*grove+.26*lee));
    glacier = lerp(glacier,float3(.20,.33,.385),.42*valley);
    glacier *= lerp(1.,scanned,.23*outcrop)*(1.-.27*fault+.12*seam+.1*mineral);
    land = lerp(land, glacier, snowField);
    surveyNormal = normalize(N - reliefNormal*(1.-.49*snowField));
    surveyNormal = normalize(surveyNormal - grassyNormal *
        (1.-geological) * (1.-snowField) * (1.-saturate(surf)) * (1.+.55*woodland));
    float shadow = saturate(.39*valley + .25*eTalus + .34*escarpment + .12*(1.-lee));
    float relief = lerp(.77,1.13,lee) * (.91 + .15*ridge + .25*(stand-.5));
    terrainFar = max(.002, land * lerp(relief, 1., .6*snowField));
    reliefAO = saturate(1. - .35*shadow - .22*fault);
    // Avoid the close-up normal, triplanar and geological texture work at
    // a subpixel footprint. Keep the debug views reachable at all altitudes.
    if (survey > .999 && Tier2DebugMask <= .004)
    {
        Normal = surveyNormal;
        Rough = lerp(.83,leafOptics.x,litLeaves);
        SpecularLevel = lerp(SpecularLevel,leafOptics.y,litLeaves);
        AO = lerp(reliefAO,canopyShade,canopyBlend);
        Emissive = 0.;
        return lerp(terrainFar,canopyColour,canopyBlend);
    }
}

// Windblown approaches under the walled city. The survey holds no painted
// colour. Different lanes expose gravel; the shoulders collect red silt.
// Local metres are projected before the planet's large origin is added,
// keeping the two ruts joined at the boundary of adjacent ground patches.
float3 pathGrain=1.;
float3 wayTone = float3(0.,0.,0.);
float wayWeight = 0.;
float tracks = 0.;
float3 rutSlope = 0.;
float polish = 0.;
float raisedLip = 0.;
[branch] if (WayLocal.z > .5 && isDesertWorld > .5)
{
    float2 st = WayLocal.xy + float2(dot(patchM,WayForward),dot(patchM,WayAcross));
    float2 du = ddx(st)/3584.;
    float2 dv = ddy(st)/3584.;
    float edge = 1.-smoothstep(1640.,1786.,max(abs(st.x),abs(st.y)));
    [branch] if (edge > .0001)
    {
        float breakup = Tone.Noise(float3(st*.159,.411));
        float curls = Tone.Noise(float3(st*.029,.73));
        float gust = Tone.Noise(float3(st*float2(.036,.008),.21));
        float2 displaced = st + (float2(curls,breakup)-.5)*float2(1.25,.75);
        float4 w = saturate(Texture2DSampleGrad(TWayfield,TGrassDSampler,.5+displaced/3584.,du,dv));
        float shelter = saturate(.96+.2*curls-.46*smoothstep(.54,.92,gust));
        float compacted = saturate(.89*w.r+.25*w.b+.35*w.a);
        float fines = saturate(.66*w.g + .17*w.b+.29*w.a);
        tracks = saturate(w.r*1.09) * edge * shelter;
        float grain = .79 + .24*breakup + .15*curls;
        float3 dust = lerp(float3(.363,.182,.087),float3(.272,.124,.057),gust);
        float3 pack = lerp(float3(.22,.115,.070),float3(.137,.059,.031),w.b);
        float3 margin = lerp(dust,pack,saturate(compacted+.24*w.a));
        float3 chalk = float3(.54,.30,.157) * smoothstep(.72,1.,w.r);
        wayTone = (margin + chalk*.225) * grain;
        wayWeight = edge * saturate(.61*fines+.68*compacted+.26*w.a) * shelter;
        wayWeight *= 1.-smoothstep(.29,.58,sqrt(saturate(1.-upDot*upDot)));
        // A coarse survey encodes *coordinates*, so both furrows stay
        // smooth through a bend and junctions can fall back to broad wear.
        [branch] if (WayLocal.z>1.5 && wayWeight>.006 && Dist<12200.)
        {
            float4 bed=Texture2DSampleLevel(TTrackBed,TGrassDSampler,.5+st/3584.,0.);
            float2 crossRoad=bed.xy*2.-1.;
            float trust=smoothstep(.70,.96,dot(crossRoad,crossRoad));
            float2 side=crossRoad*rsqrt(max(.04,dot(crossRoad,crossRoad)));
            float sideFootprint=max(abs(dot(side,du)),abs(dot(side,dv)))*3584.;
            float skew=(Tone.Noise(float3(st*.38,4.2))-.5)*.18;
            float sandDrag=Tone.Noise(float3(st*2.03,.22));
            float scars=Tone.Noise(float3(st*6.8,1.25));
            float chip=(scars-.5)*(1.-smoothstep(.024,.13,sideFootprint));
            float offset=(bed.a-.5)*18.+skew+(sandDrag-.5)*.074+.031*chip;
            float rim=abs(offset)-2.*bed.z;
            float smear=min(.54,sideFootprint*.47);
            float width=.153+.046*breakup+smear;
            float wheel=exp2(-1.7*rim*rim/(width*width));
            float ridge=abs(rim)-(.228+.074*sandDrag);
            float bank=exp2(-1.4*ridge*ridge/((.097+smear)*(.097+smear)));
            float press=sign(offset)*rim;
            float second=abs(offset+.36+.24*(curls-.5))-2.08*bed.z;
            float drift=exp2(-1.84*second*second/((.19+smear)*(.19+smear)));
            float gate=trust*edge*smoothstep(.03,.42,w.r+.12*w.g)*
                (1.-smoothstep(5600.,12200.,Dist))*(1.-smoothstep(.15,.64,sideFootprint));
            float windFill=saturate(.42+.87*breakup+.47*(sandDrag-.56)-.49*smoothstep(.54,.91,gust));
            float force=gate*windFill;
            // The compacted strip reflects more light at grazing angles.
            // Shoulders are lighter and friable. Add the derivative of a
            // shallow concave trough in the local surveyed tangent plane.
            polish=force*saturate(.9*wheel+.34*drift);
            raisedLip=force*bank;
            float indent=force*press*wheel*(.51+chip*.32)/width;
            rutSlope=-(side.x*WayForward+side.y*WayAcross)*indent;
            float traffic=smoothstep(.16,.66,w.r+.12*w.b);
            float swept=lerp(.82,1.13,breakup)*(.93+.19*sandDrag+.14*chip);
            float ravel=saturate(.54*breakup+.51*sandDrag+.18*chip);
            float swath=(1.-smoothstep(1.32,3.92,abs(offset)))*trust;
            wayTone*=lerp(1.,swept,wayWeight);
            wayTone*=1.-(.20+.09*ravel)*traffic*swath-.34*polish;
            wayTone=lerp(wayTone, dust*(1.14+chip*.42),.49*raisedLip);
            wayWeight=lerp(wayWeight,1.,saturate(.77*polish+.49*raisedLip+.18*swath*traffic));
        }
    }
}

// Beyond the last dunes, sand corridors and the ironstone scarps need
// to read at very different scales. Keep the same cliff slope and wind
// direction as the surface layer. All fields use the planet frame, so
// neither a datum shift nor a change of cubemap face rotates the grain.
float erg = isDesertWorld * saturate(ErgStrength) * smoothstep(36000.,125000.,Dist);
[branch] if (erg > .0001)
{
    float3 km = surfaceM * .001;
    float3 axis = float3(.28,.91,.30);
    float extent = smoothstep(1.6e6, 8.5e6, Dist);
    float province = Tone.Noise(km * .019 + 17.);
    float basin = Tone.Noise(km * .17 + province * 1.61 + 43.);
    float fan = Tone.Noise(km * 1.27 + basin * 1.25 + 85.);
    float antialias = 1.-smoothstep(1.4e6,7.8e6,Dist);
    float crag = .5;
    float crest = .5;
    float leeward = 0.;
    // Wind drapes dune trains around dark, gravel-rich outcrops.
    [branch] if (Dist < 7.8e6)
    {
        float warp = Tone.Noise(km * 3.6 + 1.13*fan + 31.);
        crag = lerp(.5,Tone.Noise(km * 11. + warp * 1.4 + 9.),antialias);
        float phase = dot(km,axis) * 41. + 31.*basin + 12.*fan + 3.1*warp;
        float crestWave = sin(phase) + .31*sin(phase*2. + .3);
        float temper = (1.-smoothstep(.03,.127,slopeVal)) * smoothstep(.31,.79,basin+.34*(fan-.5));
        crest += .47*crestWave*temper*antialias;
        leeward = (cos(phase) + .62*cos(phase*2. + .3))*temper*antialias;
    }
    float sinSlope = sqrt(saturate(1.-upDot*upDot));
    float cliff = max(smoothstep(.38,.62,sinSlope), eStrataW*smoothstep(.22,.44,sinSlope));
    float outcrop = saturate(max(cliff,1.45*smoothstep(.16,.38,sinSlope)*rockCover));
    float wadi = saturate(.72*eFlowW + .40*eTalusW + .31*eWearW);
    float pavement = smoothstep(.11,.65,rockCover + wadi*.32 + .22*(crag-.5));
    float dune = saturate(.52*smoothstep(-.08,.32,-dot(N,windFwd)) + .28*fan + .20*crest);
    float3 golden = lerp(float3(.389,.202,.077),float3(.58,.333,.141),dune);
    float iron = smoothstep(.16,.75,province*.59+basin*.27+fan*.14);
    float3 sand = golden*lerp(float3(1.06,1.14,1.27),float3(.84,.64,.49),iron);
    float fragment = 0.;
    float fissure = 0.;
    // Bedded sandstone and quartz lenses. Use independent orientations of
    // the two photographs for sloping surfaces between player and ridge.
    [branch] if (Dist<4.9e6)
    {
        float s1 = dot(TRI_TAP(TSandD,UVdf,gdxf,gdyf,337.).rgb,float3(.26,.63,.11));
        float s2 = dot(TRI_TAP(TBareD,UVdf1,gdxf1,gdyf1,131.).rgb,float3(.26,.63,.11));
        float stone = dot(TRI_TAP(TRockD,UVdf,gdxf,gdyf,548.).rgb,float3(.26,.63,.11));
        float s1avg = dot(Texture2DSampleLevel(TSandD,TGrassDSampler,.5.xx,10.).rgb,float3(.26,.63,.11));
        float s2avg = dot(Texture2DSampleLevel(TBareD,TGrassDSampler,.5.xx,10.).rgb,float3(.26,.63,.11));
        float savg = dot(Texture2DSampleLevel(TRockD,TGrassDSampler,.5.xx,10.).rgb,float3(.26,.63,.11));
        float horizonFade=1.-smoothstep(1.2e6,4.9e6,Dist);
        fragment=clamp(.72*(s1/max(.03,s1avg)-1.)+.51*(s2/max(.03,s2avg)-1.),-.77,.79)*horizonFade;
        fissure=clamp(1.23*(stone/max(.03,savg)-1.)+.39*fragment,-.77,.90)*horizonFade;
    }
    float salt = smoothstep(.63,.86,.45*(1.-province)+.43*(1.-basin)+.12*fan)
        * (1.-smoothstep(.0004,.013,slopeVal))*(1.-pavement);
    sand = lerp(sand,float3(.67,.545,.363),salt);
    float fines = smoothstep(.18,.82,.49*fan+.51*crag-.22*fragment+.16*wadi);
    sand *= 1.+.26*(crest-.5)+.16*(crag-.5)-.083*leeward+.43*fragment;
    sand *= lerp(float3(1.05,1.1,1.19),float3(.76,.69,.59),fines);
    float3 scree = lerp(float3(.19,.102,.061),float3(.321,.184,.102),fan);
    sand = lerp(sand,scree,saturate(.66*pavement+.37*wadi));
    // Thin beds follow height. Faint broad pigment changes persist to orbit.
    float bed = sin(UV2.y * .089 + fan * 5.7 + .66*crag);
    float band = saturate(.55*iron+.27*fan+.23*crag+.14*antialias*bed);
    float3 oxide = lerp(float3(.127,.052,.029),float3(.433,.148,.057),band);
    oxide *= 1.+.26*(crag-.5)-.25*eFlowW+.55*fissure;
    oxide = lerp(oxide,float3(.104,.049,.034),.35*saturate(.45*eWearW+.55*wadi-fissure));
    // Keep the sandstone face readable all the way out to its skyline.
    // Dunes and cliffs can be in one terrain patch with zero rockCover,
    // so let surveyed slope, talus and exposure decide across that patch.
    float3 cliffNormalOffset = 0.;
    float shadow = 0.;
    [branch] if (outcrop>.006 && groundPixelM<72. && Dist<6.2e6)
    {
        float closeEnough = (1.-smoothstep(16.,72.,groundPixelM))*(1.-smoothstep(2.6e6,6.2e6,Dist));
        float fine = 1.-smoothstep(2.7,12.4,groundPixelM);
        float striation = 1.-smoothstep(.94,4.8,groundPixelM);
        float3 rockSlope, fracture;
        float strata = saturate(.48*eStrataW+.34*eWearW+.28*cliff);
        float3 strataM = P + up*(UV2.y*86.) + float3(7440.,-5260.,2331.)*(crag-.5);
        float4 block = Tone.AtGrad(strataM,11800.,311.);
        float4 split = Tone.AtGrad(strataM+(block.w-.5)*2520.,3170.,317.);
        // Hand off to the coarser fracture pattern as pixels get wider.
        float blend = saturate(.19+.64*smoothstep(.29,.73,.47*block.w+.35*fan+.18*crag) + .39*(1.-fine));
        ROCK_PAIR(131.,307.,blend)
        float2 armA=TRI_TAP(TRockA,UVdf1,gdxf1,gdyf1,131.).rg;
        float2 armB=TRI_TAP(TRockA,UVdf,gdxf,gdyf,307.).rg;
        float2 response=lerp(armA,armB,blend);
        float longCrack = abs(block.w-.53+.132*(split.w-.52)*fine);
        float splitLine = abs(split.w-.44+.128*fissure);
        float breakLine = (1.-smoothstep(.016,.089,longCrack)) * smoothstep(.18,.63,split.w);
        float joint = (1.-smoothstep(.005,.065,splitLine))*striation;
        // Weathering follows inclined contacts rather than evenly spaced
        // stripes. Wind-exposed lips are lighter, crevices hold iron-rich dust.
        float3 scarp = (split.xyz*(.32*fine)+block.xyz*.21)*(.65+.51*strata);
        float quartz=smoothstep(.48,.79,split.w+.24*fissure-.20*joint)*striation;
        float3 textureGain=clamp(1.+1.53*(fracture-1.),.26,2.07);
        float splitShade = saturate((.39*breakLine+.39*joint+.47*(1.-response.x))*(.68+.42*strata));
        float worn = saturate(.63*eWearW+.56*iron-.42*eFlowW+.16*(split.w-.5));
        float3 rust = lerp(float3(.144,.055,.028),float3(.29,.083,.031),worn);
        float3 scarpAlbedo = lerp(oxide,rust,max(.12,.46*worn)) *
            textureGain * max(.32,.92+.26*fissure+.16*(block.w-.5)+.23*quartz-splitShade);
        oxide = lerp(oxide,scarpAlbedo,closeEnough);
        float weight=outcrop*closeEnough;
        shadow=weight*(.42*splitShade+.14*(1.-response.x));
        float3 gradient = rockSlope*(1.29-.16*eWearW) - scarp;
        cliffNormalOffset = (gradient - N*dot(gradient,N))*weight;
        surveyRoughness=lerp(.83,clamp(response.y,.44,.97),weight*.93);
    }
    terrainFar = lerp(sand,oxide,outcrop)*(1.+.13*extent);
    reliefAO = saturate(.983-.16*wadi-.115*outcrop-shadow);
    float drift = (.07*leeward + .06*(crest-.5))*(1.-outcrop)*(1.-pavement);
    surveyNormal = normalize(N + cliffNormalOffset + (windFwd - N*dot(windFwd,N))*drift);
    survey = erg;
    [branch] if (erg > .999 && Tier2DebugMask <= .004)
    {
        Normal = surveyNormal;
        Rough = surveyRoughness;
        AO = reliefAO;
        Emissive = 0.;
        Rough = lerp(Rough,.76,tracks);
        return lerp(terrainFar,wayTone,wayWeight);
    }
}

float ragged = 0.5;
[branch] if (rockCover > 0.015 || snowCover > 0.015)
{
    ragged = 0.55 * Tone.At(P, 2600.0, 41.0) + 0.45 * Tone.At(P, 420.0, 42.0);
}
float bankHeightM = (WA*255.-128.)*.02;
float under = max(1.0 - W.g, 0.001);
// Keep crisp geological rock/snow contrast out to 5-40 km and kill blurry macro camo boundaries on Lidar peaks!
float crisp = 1.0 - smoothstep(45000.0, 350000.0, Dist);
float edgeSoft = lerp(lerp(0.14, 0.32, crisp), 0.06, hasErosion * 0.78);
float ragAmp = (0.28 + 0.34 * crisp) * lerp(1.0, 0.46, hasErosion * saturate(cliffGateE + eWearW + eTalusW));
float wSnow = smoothstep(edgeSoft, 1.0 - edgeSoft, snowCover + (ragged - 0.5) * ragAmp);
float rockShare = smoothstep(edgeSoft, 1.0 - edgeSoft, rockCover + (0.5 - ragged) * ragAmp);

float rawSandFrac = min(W.b / under, 1.0);
float rawForestFrac = min(W.r / under, 1.0);

// Organic riverbank blending: break up the symmetrical freshwater gravel/earth rim with multi-scale
// 3D noise (18 m, 4.5 m, 1.2 m) so mossy stones, river silt, ferns/grass and forest humus interlock
// irregularly right down to the water's edge instead of forming hard uniform canal banks.
float gentleRiparian = isLivingWorld * (1.0 - smoothstep(0.032, 0.115, slopeVal)) * (1.0 - smoothstep(0.36, 0.68, dry)) * (1.0 - wSnow);
float noSeaSand = 1.0 - smoothstep(0.01, 0.08, rawSandFrac);
// The bank is registered to the actual wet mesh. Keep drainage texture
// and pool moss off a flat rock or a dry field of the same colour.
float freshBed = isLivingWorld * (1.-smoothstep(.6,1.88,bankHeightM)) * (1.-wSnow);
gentleRiparian *= 1.-smoothstep(.72,2.23,bankHeightM);
float riverRimHint = gentleRiparian * noSeaSand * smoothstep(0.02, 0.20, rockCover) * (1.0 - smoothstep(0.62, 0.78, rockCover));
float baseForestFrac = min(Extra.y * 0.85, rawForestFrac);
float bankEarthOnly = max(rawForestFrac - baseForestFrac, 0.0);
float riverEarthHint = gentleRiparian * noSeaSand * saturate(bankEarthOnly / 0.32);
riverRimHint = max(riverRimHint,freshBed*(1.-smoothstep(.17,.76,bankHeightM)));
float riverBankMask = saturate(riverRimHint * 1.15 + riverEarthHint * 0.85 + freshBed*.48);
float bankBreakup = 0.5;
float bankNoise45 = 0.5;
float bankNoise12 = 0.5;
[branch] if (isLivingWorld > 0.5 && (riverBankMask > 0.005 || (rawForestFrac > 0.005 && rawForestFrac < 0.995)))
{
    float bankNoise18 = Tone.At(P, 1800.0, 113.0);
    bankNoise45 = Tone.At(P, 450.0, 114.0);
    bankNoise12 = Tone.At(P, 120.0, 115.0);
    bankBreakup = 0.48 * bankNoise18 + 0.34 * bankNoise45 + 0.18 * bankNoise12;
    if (riverRimHint > 0.005)
    {
        float bankRockAllow = smoothstep(0.32, 0.74, bankBreakup + (bankNoise18 - 0.5) * 0.26);
        rockShare = lerp(rockShare, rockShare * bankRockAllow * 0.76, riverRimHint);
    }
}

float wRock = rockShare * (1.0 - wSnow);
float rest = (1.0 - wSnow) * (1.0 - rockShare);

// Broad, irregular, noise-warped coastal shore-to-grass transition (38 m, 11 m, 3.2 m):
// sandy tongues and grassy dune fingers interlock organically across a wide 12-28 m belt
// while keeping the wet lower surf swash cleanly sandy.
float wSand = 0.0;
[branch] if (rawSandFrac > 0.001)
{
    float sandWarp = 0.52 * Tone.At(P, 3800.0, 110.0)
                   + 0.32 * Tone.At(P, 1100.0, 111.0)
                   + 0.16 * Tone.At(P, 320.0, 112.0);
    float sandEdge = smoothstep(0.0, 0.14, rawSandFrac);
    float warpedSand = saturate((rawSandFrac - 0.08 + (sandWarp - 0.5) * 0.74) / 0.80);
    float surfLock = smoothstep(0.76, 0.94, rawSandFrac);
    wSand = max(warpedSand * sandEdge, surfLock) * rest;
}

float forestFracWarped = rawForestFrac;
if (isLivingWorld > 0.5 && (rawForestFrac > 0.005 || bankEarthOnly > 0.005))
{
    float bankEarthKeep = smoothstep(0.24, 0.74, bankBreakup + (bankNoise45 - 0.5) * 0.22);
    float combinedForest = baseForestFrac + bankEarthOnly * lerp(1.0, bankEarthKeep * 0.82, gentleRiparian * noSeaSand);
    float forestEdgeMask = smoothstep(0.0, 0.14, combinedForest) * (1.0 - smoothstep(0.84, 1.0, combinedForest));
    forestFracWarped = saturate(combinedForest + (bankBreakup - 0.5) * lerp(0.24, 0.52, riverBankMask) * forestEdgeMask);
}
float wForest = min(forestFracWarped * rest, max(rest - wSand, 0.0));
float wGrass = saturate(1.0 - wForest - wRock - wSand - wSnow);
// Dunes, basalt and lunar dust replace all four land outputs at
// exactly unit coverage. Their weather and erosion are separate.
// Keep the ice/sulphur case, where the mixed input can still affect AO.
bool replacesLand = isDesertWorld > .5 || (Bare == 1. && BiomeMode <= 4.5);
if (replacesLand) { wGrass = 0.; wForest = 0.; }

// The surveyed freshwater bed replaces dry land *before* layering.
// At full coverage only the graded shingle and mineral sediment below
// are visible. Do not run the forest, loam, lava, cornice, erosion and
// dry rock layers behind them. The signed shoreline, slope and distance
// ramps meet the same material in the transition on both sides.
float wetMineral = saturate(BedStrength)*freshBed*(1.-smoothstep(.015,.238,bankHeightM))
                 * (1.-smoothstep(.075,.235,slopeVal))*(1.-smoothstep(9700.,13550.,Dist))
                 * (1.-step(.004,Tier2DebugMask));
float3 color = 0.;
float riverMossMask = 0.;
Normal = N;
AO = 1.;
Rough = .58;
Emissive = 0.;
[branch] if (wetMineral < .99999)
{
float drift = Tone.Drift(P);

float coverScan = step(.01, ScanProfile.x)*smoothstep(.42,.84,w0d);
float baseTrace = ParallaxAmount * (1.-.77*coverScan);
float3 skyward = ResolvedView.AtmosphereLightDirection[0].xyz;
#define READ_BED(RESULT, DIFFUSE, TANGENT, MASK, PROFILE, TRACE) { \
    RESULT.Tap(DIFFUSE,TANGENT,MASK,TGrassDSampler,UV0d,g0xd,g0yd,scanU,scanV, \
        PROFILE,Parameters.CameraVector,skyward,N,(TRACE),Dist,1.-secBlend); \
    [branch] if (secBlend>.0) { \
        RESULT.Tap(DIFFUSE,TANGENT,MASK,TGrassDSampler,UV0s,g0xs,g0ys,minorU,minorV, \
           PROFILE,Parameters.CameraVector,skyward,N,0.,Dist,secBlend); \
    } \
}
FBaseScan turfScan = (FBaseScan)0;
FBaseScan strawScan = (FBaseScan)0;
FBaseScan litterScan = (FBaseScan)0;
FBaseScan sandstoneScan = (FBaseScan)0;
FBaseScan quartzScan = (FBaseScan)0;
FBaseScan powderScan = (FBaseScan)0;
float dryMix = smoothstep(.38,.82,dry);
float3 turfSlope = 0.;
float3 turfMasks = float3(1.,.88,0.);
float grassNear = 1.-smoothstep(3500.,9500.,Dist);
float forestNear = 1.-smoothstep(2800.,11000.,Dist);
float3 cGrass = float3(0.0, 0.0, 0.0);
float meadowTrailMask = 0.0;
float meadowEarthMask = 0.0;
float meadowPebbleSpark = 0.5;
[branch] if (wGrass > 0.015)
{
    float midMix = 1.-grassNear;
    float farMix = smoothstep(12000.0, 50000.0, Dist);
    float3 dNear = float3(0.0, 0.0, 0.0);
    float3 dMid = float3(0.0, 0.0, 0.0);
    float3 dFar = float3(0.0, 0.0, 0.0);
    [branch] if (midMix < 0.99 && farMix < 0.99)
    {
        float3 nearGrass = float3(0.0, 0.0, 0.0);
        float3 nearDry = float3(0.0, 0.0, 0.0);
        [branch] if (dryMix < .999)
        {
            READ_BED(turfScan,TGrassD,TGrassN,TGrassA,GRASS_PROFILE,baseTrace)
            nearGrass = turfScan.albedo * GRASS_UNIT;
        }
        [branch] if (dryMix > .001)
        {
            READ_BED(strawScan,TDryD,TDryN,TDryA,DRY_PROFILE,baseTrace)
            nearDry = strawScan.albedo * DRY_UNIT;
        }
        dNear = lerp(nearGrass, nearDry, dryMix);
        turfSlope = lerp(turfScan.slope,strawScan.slope,dryMix);
        turfMasks = lerp(turfScan.masks,strawScan.masks,dryMix);
    }
    [branch] if (midMix > 0.01 && farMix < 0.99) { dMid = TRI_COLOR_M(TGrassD, 6.0) * GRASS_UNIT; }
    [branch] if (farMix > 0.01) { dFar = TRI_COLOR_F(TGrassD, 48.0) * GRASS_UNIT; }
    float3 detail = lerp(lerp(dNear, dMid, midMix), dFar, farMix);
    float3 meadowTint = BiomeTint.rgb;
    // BiomeMode 2 (Vesper Alpine): crisp frosty subarctic cool blue-green & frosted-sedge valley turf.
    if (isAlpineWorld > 0.5)
    {
        float moor = smoothstep(0.46, 0.82, Tone.At(P, 4200.0, 27.0));
        meadowTint *= lerp(float3(0.84, 0.95, 0.98), float3(0.76, 0.86, 0.94), moor * 0.55);
    }
    // BiomeMode 3 (Pelagos Ocean): vibrant warm tropical emerald island turf & lush jungle ridges.
    else if (isOceanWorld > 0.5)
    {
        float loam = smoothstep(0.48, 0.86, dry + (Tone.At(P, 3600.0, 28.0) - 0.5) * 0.35);
        meadowTint *= lerp(float3(0.76, 1.38, 0.68), float3(1.14, 1.24, 0.64), loam * 0.48);
    }
    float ardenSlopeGreen = (1.0 - isDesertWorld) * (1.0 - isAlpineWorld) * (1.0 - isVolcanicWorld) * (1.0 - isOceanWorld);
    float grassDry = isAlpineWorld > 0.5 ? min(Extra.x, 0.32)
                   : (ardenSlopeGreen > 0.5 && hasErosion > 0.004
                      ? lerp(Extra.x, min(Extra.x, 0.22), smoothstep(0.022, 0.12, slopeVal) * hasErosion)
                      : Extra.x);
    cGrass = lerp(float3(1.0, 1.0, 1.0), detail, 0.85) * Tone.Grass(P, grassDry) * meadowTint;
    if (isAlpineWorld > 0.5)
    {
        // Keep low-elevation valleys lush cool emerald alpine grass, while cold/high ground beside
        // snow shifts into cool frosty grey-brown alpine tundra / cold slate scree & hoarfrost rime
        // (never warm golden-tan steppe straw).
        float gLuma = dot(cGrass, float3(0.30, 0.59, 0.11));
        float frostNoise = 0.58 * Tone.At(P, 680.0, 158.0) + 0.42 * Tone.At(P, 160.0, 159.0);
        float snowMargin = smoothstep(0.03, 0.34, wSnow + snowCover * 0.45);
        float coldTundra = saturate(smoothstep(0.36, 0.72, dry) * 0.85 + snowMargin * 0.65);
        cGrass = lerp(cGrass, float3(gLuma, gLuma, gLuma) * float3(0.82, 0.96, 0.96), lerp(0.18, 0.46, coldTundra));
        float3 frostTundra = lerp(float3(0.16, 0.17, 0.18), float3(0.22, 0.23, 0.24), frostNoise) * drift;
        cGrass = lerp(cGrass, frostTundra, coldTundra * (0.45 + 0.32 * smoothstep(0.28, 0.78, frostNoise)));
        float hoarfrost = saturate(snowMargin * (0.48 + 0.52 * smoothstep(0.35, 0.78, frostNoise)) + coldTundra * smoothstep(0.64, 0.90, frostNoise) * 0.28);
        cGrass = lerp(cGrass, float3(0.76, 0.85, 0.94) * (0.88 + 0.22 * frostNoise), hoarfrost * 0.54);
    }
    // Subtle sun-warmed coastal dune-grass tint where meadow feathers into sandy beaches (skipped on Alpine).
    float duneGrass = smoothstep(0.02, 0.34, wSand) * isLivingWorld * (1.0 - isAlpineWorld);
    cGrass *= lerp(float3(1.0, 1.0, 1.0), float3(1.08, 1.03, 0.86), duneGrass * 0.55);

    // Highland meadow ground micro-detail: dappled moss/clover tones, stony highland earth & pebble pockets,
    // and subtle winding natural dirt/gravel trails (pinched domain-warped 3D ridged noise abs(n) < 0.055)
    // gated to gentle open meadows on living worlds.
    float gentleMeadowSlope = 1.0 - smoothstep(0.025, 0.11, slopeVal);
    float openMeadow = isLivingWorld * gentleMeadowSlope
                     * (1.0 - smoothstep(0.18, 0.52, wForest + wRock + wSand + wSnow))
                     * (1.0 - smoothstep(0.05, 0.25, riverBankMask))
                     * (1.0 - smoothstep(0.55, 0.88, dry));
    [branch] if (openMeadow > 0.01 && Dist < 12000.0)
    {
        float mossCloverFade = 1.0 - smoothstep(5000.0, 12000.0, Dist);
        float meadowMossN = Tone.At(P, 260.0, 147.0);
        float cloverPatch = smoothstep(0.56, 0.84, meadowMossN) * openMeadow * mossCloverFade * (1.0 - isAlpineWorld * 0.75);
        float dampMossPatch = smoothstep(0.46, 0.16, meadowMossN) * openMeadow * mossCloverFade * (1.0 - dry * 0.65);
        cGrass *= lerp(float3(1.0, 1.0, 1.0), float3(0.76, 1.12, 0.68), dampMossPatch * 0.42);
        cGrass *= lerp(float3(1.0, 1.0, 1.0), float3(1.16, 1.10, 0.84), cloverPatch * 0.36);

        float trailW = (Tone.At(P, 7200.0, 134.0) - 0.5) * 3200.0;
        float trailN = Tone.At(P + float3(trailW, -trailW * 0.7, trailW * 0.5), 9500.0, 140.0) * 2.0 - 1.0;
        float trailRaw = 1.0 - smoothstep(0.018, 0.062, abs(trailN));
        meadowTrailMask = saturate(trailRaw * openMeadow * mossCloverFade);

        float pocketMacro = Tone.At(P, 1400.0, 144.0);
        meadowPebbleSpark = meadowMossN;
        float pocketRaw = smoothstep(0.58, 0.84, 0.62 * pocketMacro + 0.38 * meadowMossN);
        float meadowPocketMask = saturate(pocketRaw * openMeadow * mossCloverFade * (0.48 + 0.52 * smoothstep(0.01, 0.075, slopeVal)));

        meadowEarthMask = saturate(meadowTrailMask * 0.92 + meadowPocketMask * 0.72);
        [branch] if (meadowEarthMask > 0.01)
        {
            float3 bareSoil = TRI_COLOR_M(TBareD, 1.9) * BARE_GAIN * drift;
            float bareLuma = dot(bareSoil, float3(0.30, 0.59, 0.11));
            float3 warmTanGrey = lerp(bareSoil * float3(1.16, 1.06, 0.90),
                                      float3(bareLuma, bareLuma, bareLuma) * float3(1.18, 1.13, 1.04),
                                      0.34 + 0.32 * smoothstep(0.35, 0.85, meadowTrailMask));
            float3 alpineSoil = lerp(float3(bareLuma, bareLuma, bareLuma) * float3(0.92, 0.96, 1.02),
                                     float3(0.20, 0.21, 0.22) * drift, 0.50);
            float3 soilTone = isAlpineWorld > 0.5 ? alpineSoil : warmTanGrey;
            float pebbleFleck = smoothstep(0.68, 0.92, meadowPebbleSpark);
            float3 highlandSoil = soilTone * (0.80 + 0.44 * meadowPebbleSpark) + float3(0.032, 0.030, 0.025) * pebbleFleck;
            cGrass = lerp(cGrass, highlandSoil, meadowEarthMask * 0.88);
        }
    }

    [branch] if (dry > 0.55)
    {
        float patchy = 0.6 * Tone.At(P, 1100.0, 21.0) + 0.4 * Tone.At(P, 6000.0, 22.0);
        float bare = smoothstep(0.58, 0.95, dry) * smoothstep(0.35, 0.6, patchy + dry - 0.75);
        [branch] if (bare > 0.01)
        {
            float3 barePatch = TRI_COLOR(TBareD, BARE_M) * BARE_GAIN * drift;
            if (isAlpineWorld > 0.5)
            {
                float bpLuma = dot(barePatch, float3(0.30, 0.59, 0.11));
                barePatch = lerp(float3(bpLuma, bpLuma, bpLuma) * float3(0.92, 0.96, 1.02), float3(0.20, 0.21, 0.22) * drift, 0.58);
            }
            cGrass = lerp(cGrass, barePatch, bare);
        }
    }
    [branch] if (Dist > 2000.0)
    {
        // Fixed physical scales fade with projected pixel size. Changing
        // grain size in powers of two made the entire field swim in flight.
        float coarse = 1.-smoothstep(.42,1.94,groundPixelM);
        float fine = 1.-smoothstep(.046,.19,groundPixelM);
        float grain = (Tone.At(P, 174., 5.)-.5)*coarse;
        if (fine > .001) { grain += .72*(Tone.At(P, 19., 52.)-.5)*fine; }
        cGrass *= 1.0 + grain * .44 * smoothstep(2000.,8500.,Dist);
    }
    [branch] if (Dist > 10500.)
    {
        float arbours = saturate(.70*hollows+.31*leeShelter+.23*sedge);
        cGrass *= lerp(float3(1.,1.,1.),float3(.41,.62,.68),arbours);
        cGrass *= max(.52, 1. + .47*hummocks - .21*sedge - .21*hollows) * lerp(1.,meadowGrain,.64);
    }
    if (BiomeMode<.5 && isLivingWorld>.5)
    {
        float straw = (1.-smoothstep(.012,.094,slopeVal)) * (1.-.56*meadowEarthMask);
        float pool = saturate(.65*hollows+.28*leeShelter);
        // Pale turf is interrupted by straw litter and self-shadow. Keep this
        // response independent of the radius of the resident grass cells.
        float3 litter = lerp(float3(.58,.46,.38),float3(.45,.48,.41),pool);
        cGrass *= lerp(1.,litter,straw);
    }
}

float3 cForest = float3(0.0, 0.0, 0.0);
[branch] if (wForest > 0.015)
{
    float fMix = 1.-forestNear;
    float3 fNear = float3(0.0, 0.0, 0.0);
    float3 fMid = float3(0.0, 0.0, 0.0);
    [branch] if (fMix < .999)
    {
        READ_BED(litterScan,TForestD,TForestN,TForestA,FOREST_PROFILE,baseTrace)
        fNear = litterScan.albedo;
    }
    [branch] if (fMix > 0.01) { fMid = TRI_COLOR_M(TForestD, 12.0); }
    cForest = lerp(fNear, fMid, fMix) * FOREST_GAIN * drift;
    if (isAlpineWorld > 0.5)
    {
        float fLuma = dot(cForest, float3(0.30, 0.59, 0.11));
        float fFrost = smoothstep(0.05, 0.38, wSnow + snowCover * 0.40);
        cForest = lerp(cForest, float3(fLuma, fLuma, fLuma) * float3(0.86, 0.94, 1.00), 0.42);
        cForest = lerp(cForest, float3(0.68, 0.77, 0.86) * (0.85 + 0.30 * Tone.At(P, 320.0, 162.0)), fFrost * 0.30);
    }
}

float3 cRock = float3(0.0, 0.0, 0.0);
float3 rockArm = float3(0.85, 0.82, 0.0);
float rockMidMix = smoothstep(2200.0, 8500.0, Dist);
float rockFarMix = smoothstep(26000.0, 110000.0, Dist);
float rockFarBlend = 0.5;
float rockRidgeMask = 0.0;
float rockCreviceMask = 0.0;
float rockMicroCrack = 0.0;
float rockLedgeMoss = 0.0;
float strataBandVal = 0.5;
float strataLedge = 0.0;
float3 rockFacetDeltaN = float3(0.0, 0.0, 0.0);
bool hasActiveErosion = (hasErosion > 0.004) && (eStrataW * cliffGateE > 0.015 || eTalusW > 0.015 || eWearW > 0.015 || eFlowW > 0.015);
bool needRock = (wRock > 0.015) || (Bare > 0.01) || (BiomeMode > 0.5) || hasActiveErosion;
// Only bypass exact zeroes. Erosion still consumes rock even
// when its ordinary material weight is zero. On Kharis a cliff can
// appear on pure sand. Above .977, sin(slope) stays below the .22
// strata and .38 cliff ramps, and zero wRock excludes gravel too.
if (!hasActiveErosion && wRock == 0. && (isAlpineWorld > .5 || isOceanWorld > .5 ||
    (isDesertWorld > .5 && upDot > .977))) { needRock = false; }
[branch] if (needRock)
{
    float3 rockNear = float3(0.0, 0.0, 0.0);
    float3 rockMid = float3(0.0, 0.0, 0.0);
    float3 rockFar = float3(0.0, 0.0, 0.0);
    // Crisp un-swirled near + 37-deg rotated mid + dual non-aligned far (130 m @ 29 deg + 290 m @ 73 deg)
    // modulated by 3D noise so ZERO repeating texture bands can ever appear on distant mountain ranges.
    [branch] if (rockFarMix < 0.99)
    {
        rockMid = TRI_COLOR_M(TRockD, 17.5);
    }
    [branch] if (rockMidMix < 0.99 && rockFarMix < 0.99)
    {
        float exposed = smoothstep(.22,.75,wRock)*smoothstep(.03,.22,slopeVal);
        READ_BED(sandstoneScan,TRockD,TRockN,TRockA,ROCK_PROFILE,lerp(baseTrace,ParallaxAmount,exposed))
        rockNear = sandstoneScan.albedo;
        rockArm = float3(sandstoneScan.masks.rg,0.);
    }
    else if (rockFarMix < 0.99)
    {
        rockArm = TRI_COLOR_M(TRockA, 17.5);
    }
    [branch] if (rockFarMix > 0.01)
    {
        rockFarBlend = smoothstep(0.22, 0.78, 0.58 * Tone.At(P, 19000.0, 127.0) + 0.42 * Tone.At(P, 6800.0, 128.0));
        float3 rockFarA = TRI_COLOR_F1(TRockD, 130.0);
        float3 rockFarB = TRI_COLOR_F(TRockD, 290.0);
        rockFar = lerp(rockFarA, rockFarB, rockFarBlend);
    }
    // Blend near rock with rotated mid rock right down to close range so big near walls
    // never tile visually while preserving crisp close-up crystalline rock grain.
    float blocks = dot(rockMid * ROCK_GAIN, float3(0.33, 0.33, 0.33)) / dot(float3(ROCK_TARGET), float3(0.33, 0.33, 0.33));
    cRock = lerp(lerp(lerp(rockNear * lerp(1.0, blocks, 0.72), rockMid, 0.36), rockMid, rockMidMix), rockFar, rockFarMix) * ROCK_GAIN;

    // Multi-scale geological structure: Desert keeps sedimentary sandstone mesa strata (46 m + 16 m + 4.8 m);
    // real-Lidar eStrata drives crisp horizontal rock-bedding bands & ledge normals across ALL 4 stamped worlds!
    float macroNoise = Tone.At(P, 26000.0, 50.0);
    float midNoise = Tone.At(P, 6200.0, 52.0);
    if (isDesertWorld > 0.5)
    {
        float dip = dot(P, float3(0.0018, -0.0014, 0.0011)) + 165.0 * macroNoise + 52.0 * midNoise;
        float level = UV2.y + dip;
        float bed = frac(level / 46.0);
        float midBed = frac(level / 16.0);
        float fineBed = frac(level / 4.8);
        float macroFade = 1.0 - smoothstep(1400000.0, 5500000.0, Dist);
        float midFade = 1.0 - smoothstep(180000.0, 950000.0, Dist);
        float fineFade = 1.0 - smoothstep(14000.0, 75000.0, Dist);
        float macroLayer = smoothstep(0.08, 0.24, bed) - smoothstep(0.46, 0.66, bed);
        float midLayer = smoothstep(0.18, 0.36, midBed) - smoothstep(0.58, 0.76, midBed);
        float fineLayer = smoothstep(0.14, 0.32, fineBed) - smoothstep(0.56, 0.74, fineBed);
        strataBandVal = saturate(0.5 + (macroLayer - 0.5) * 0.58 + (midLayer - 0.5) * 0.28 + (fineLayer - 0.5) * 0.14 * fineFade);
        strataLedge = (cos(bed * 6.2831853) * 0.48 * macroFade + cos(midBed * 6.2831853) * 0.34 * midFade + cos(fineBed * 6.2831853) * 0.28 * fineFade) * face;
        float beds = lerp(1.0, lerp(0.66, 1.28, macroLayer), macroFade)
                   * lerp(1.0, lerp(0.84, 1.16, midLayer), midFade)
                   * lerp(1.0, lerp(0.90, 1.10, fineLayer), fineFade);
        cRock *= lerp(1.0, beds, saturate(face * 0.92 + wRock * 0.22));
    }
    if (eStrataW > 0.004)
    {
        // World-space dipped geological bedding coordinates (zero sin(eStrata*22) concentric contour bullseyes!).
        float eStrataBand = eStrataW * cliffGateE * (1.0 - wSnow * 0.78);
        float foldWarp = 26.0 * midNoise + 5.2 * Tone.At(P, 3800.0, 204.0) + 1.15 * Tone.At(P, 420.0, 205.0);
        float bedCoord = UV2.y + dot(P, float3(0.0017, -0.0012, 0.0011)) + foldWarp;
        float bed1 = frac(bedCoord / 13.5);
        float bed2 = frac(bedCoord / 4.2);
        float bed3 = frac(bedCoord / 1.15);
        float fineBedFade = 1.0 - smoothstep(12000.0, 48000.0, Dist);
        float midBedFade = 1.0 - smoothstep(90000.0, 320000.0, Dist);
        float l1 = smoothstep(0.08, 0.24, bed1) - smoothstep(0.68, 0.88, bed1);
        float l2 = smoothstep(0.10, 0.28, bed2) - smoothstep(0.66, 0.86, bed2);
        float l3 = smoothstep(0.12, 0.30, bed3) - smoothstep(0.64, 0.84, bed3);
        float eStrataProf = saturate(0.46 * l1 + 0.34 * lerp(0.5, l2, midBedFade) + 0.20 * lerp(0.5, l3, fineBedFade));
        // Asymmetric stepped bedding ledge normal (sharp catch-light lip + undercut crevice).
        float ledge1 = cos(bed1 * 6.2831853) * 0.48;
        float ledge2 = cos(bed2 * 6.2831853) * 0.38 * midBedFade;
        float ledge3 = cos(bed3 * 6.2831853) * 0.30 * fineBedFade;
        strataLedge += (ledge1 + ledge2 + ledge3) * eStrataBand * 1.35;
        if (isDesertWorld > 0.5)
        {
            strataBandVal = lerp(strataBandVal, eStrataProf, eStrataBand * 0.80);
            cRock *= lerp(1.0, lerp(0.64, 1.10, eStrataProf), eStrataBand * 0.55);
        }
        else if (isAlpineWorld > 0.5)
        {
            float3 alpBed = lerp(float3(0.50, 0.56, 0.66), float3(1.16, 1.20, 1.26), eStrataProf);
            cRock *= lerp(float3(1.0, 1.0, 1.0), alpBed, eStrataBand * 0.62);
        }
        else if (isVolcanicWorld > 0.5)
        {
            float3 basBed = lerp(float3(0.46, 0.44, 0.48), float3(1.24, 1.06, 0.92), eStrataProf);
            cRock *= lerp(float3(1.0, 1.0, 1.0), basBed, eStrataBand * 0.62);
        }
        else
        {
            // Energy-preserving alpine granite/slate stratification (full detail applied cleanly in Tier 2 block below).
            float3 granBed = lerp(float3(0.54, 0.57, 0.64), float3(1.12, 1.11, 1.08), eStrataProf);
            cRock *= lerp(float3(1.0, 1.0, 1.0), granBed, eStrataBand * 0.58);
        }
    }

    // 3D analytical ridged/faceted cleavage relief across steep mountain walls (1.6 m to 20+ km).
    // Ultra-macro 85 m alpine buttress cleavage (warped by 260 m 3D noise) stays strong from 250 m
    // out to 20 km so distant mountain ranges stay just as jagged, intricate, and 3D as close peaks!
    float ultraFacetIn = lerp(0.30, 1.0, smoothstep(8000.0, 25000.0, Dist));
    float ultraFacetFade = ultraFacetIn * (1.0 - smoothstep(2000000.0, 5200000.0, Dist));
    float macroFacetFade = 1.0 - smoothstep(450000.0, 1200000.0, Dist);
    float midFacetFade = 1.0 - smoothstep(42000.0, 180000.0, Dist);
    float fineFacetFade = 1.0 - smoothstep(7000.0, 24000.0, Dist);
    float facetMask = saturate(steepCliff * 0.94 + wRock * 0.24);

    float4 fUltra = float4(0.0, 0.0, 0.0, 0.5);
    float3 gUltra = float3(0.0, 0.0, 0.0);
    float ultraCrevice = 0.0;
    float ultraEdge = 0.0;
    [branch] if (ultraFacetFade > 0.005)
    {
        float3 warp260 = (float3(Tone.At(P, 26000.0, 124.0), Tone.At(P, 26000.0, 125.0), Tone.At(P, 26000.0, 126.0)) - 0.5) * 4800.0;
        fUltra = Tone.AtGrad(P + warp260, 8500.0, 129.0);
        float sUltra = fUltra.w * 2.0 - 1.0;
        float aUltra = sqrt(sUltra * sUltra + 0.012);
        gUltra = (sUltra / aUltra) * fUltra.xyz;
        // Monotonic valley recession + gradient-magnitude facet edge sharpening (no closed abs(n-0.5) rings).
        ultraCrevice = smoothstep(0.44, 0.14, saturate(fUltra.w)) * ultraFacetFade;
        ultraEdge = saturate(smoothstep(0.56, 0.86, saturate(fUltra.w)) * 0.72 + smoothstep(0.55, 1.45, length(gUltra)) * 0.38) * ultraFacetFade;
    }

    float3 warp110 = (float3(Tone.At(P, 11000.0, 121.0), Tone.At(P, 11000.0, 122.0), Tone.At(P, 11000.0, 123.0)) - 0.5) * 1800.0;
    float3 pFacetMacro = P + warp110;
    float3 pFacetMid = P + warp110 * 0.40;

    float4 fMacro = Tone.AtGrad(pFacetMacro, 2800.0, 71.0);
    float sMacro = fMacro.w * 2.0 - 1.0;
    float aMacro = sqrt(sMacro * sMacro + 0.014);
    float3 gMacro = (sMacro / aMacro) * fMacro.xyz;
    float macroCrevice = smoothstep(0.44, 0.14, saturate(fMacro.w)) * macroFacetFade;
    float macroEdge = saturate(smoothstep(0.56, 0.86, saturate(fMacro.w)) * 0.72 + smoothstep(0.55, 1.45, length(gMacro)) * 0.38) * macroFacetFade;

    float4 fMid = float4(0.0, 0.0, 0.0, 0.5);
    float3 gMid = float3(0.0, 0.0, 0.0);
    float midCrevice = 0.0;
    float midEdge = 0.0;
    [branch] if (midFacetFade > 0.005)
    {
        fMid = Tone.AtGrad(pFacetMid, 550.0, 72.0);
        float sMid = fMid.w * 2.0 - 1.0;
        float aMid = sqrt(sMid * sMid + 0.012);
        gMid = (sMid / aMid) * fMid.xyz;
        midCrevice = smoothstep(0.42, 0.14, saturate(fMid.w)) * midFacetFade;
        midEdge = saturate(smoothstep(0.58, 0.88, saturate(fMid.w)) * 0.65 + smoothstep(0.55, 1.45, length(gMid)) * 0.45) * midFacetFade;
    }

    float3 gFine = float3(0.0, 0.0, 0.0);
    float fineCrevice = 0.0;
    [branch] if (fineFacetFade > 0.005)
    {
        float4 fFine = Tone.AtGrad(pFacetMid, 160.0, 73.0);
        float sFine = fFine.w * 2.0 - 1.0;
        float aFine = sqrt(sFine * sFine + 0.016);
        gFine = (sFine / aFine) * fFine.xyz;
        fineCrevice = smoothstep(0.40, 0.14, saturate(fFine.w)) * fineFacetFade;
    }

    // Project non-repeating 3D fracture gradients into surface tangent plane for bold sunlit-vs-shadowed rock facets.
    float3 rawFacetG = gUltra * (0.76 * ultraFacetFade)
                     + gMacro * (0.64 * macroFacetFade)
                     + gMid * (0.52 * midFacetFade)
                     + gFine * (0.28 * fineFacetFade);
    float3 tangFacetG = rawFacetG - N * dot(rawFacetG, N);
    float tangLen = length(tangFacetG);
    rockFacetDeltaN = (tangLen > 1e-4 ? tangFacetG * (min(tangLen, 0.94) / tangLen) : float3(0.0, 0.0, 0.0)) * facetMask;

    // Vertical runoff chutes & natural broad geological ridge/gully shading.
    float3 chuteP = P - up * (dot(P, up) * 0.80);
    float gullyField = 0.58 * Tone.At(chuteP, 11000.0, 56.0) + 0.42 * Tone.At(chuteP, 2600.0, 57.0);
    float fineMottle = Tone.At(P, 1600.0, 60.0);
    rockMicroCrack = saturate(ultraCrevice * 0.58 + macroCrevice * 0.52 + midCrevice * 0.44 + fineCrevice * 0.30) * facetMask;
    float facetEdge = saturate(ultraEdge * 0.64 + macroEdge * 0.54 + midEdge * 0.44) * facetMask;
    float ridgeField = 0.52 * gullyField + 0.28 * macroNoise + 0.20 * fUltra.w;
    rockRidgeMask = saturate(smoothstep(0.52, 0.84, ridgeField) * saturate(0.32 + 0.68 * steepCliff) + facetEdge * 0.66);
    rockCreviceMask = saturate(smoothstep(0.46, 0.16, ridgeField) * saturate(0.30 + 0.70 * steepCliff) + ultraCrevice * 0.30 * facetMask);

    // Exposed sunlit granite aretes vs deep shadowed couloirs & fracture gullies (crisp from close-up to 20 km!).
    float totalCrevice = saturate(rockCreviceMask * 0.70 + rockMicroCrack * 0.72);
    cRock *= lerp(float3(1.0, 1.0, 1.0), float3(1.34, 1.25, 1.14), rockRidgeMask * 0.80);
    cRock *= lerp(float3(1.0, 1.0, 1.0), float3(0.38, 0.44, 0.56), totalCrevice * 0.84);
    float mineralMix = saturate(0.50 * macroNoise + 0.30 * fMacro.w + 0.20 * fUltra.w);
    cRock *= lerp(float3(1.18, 1.08, 0.94), float3(0.74, 0.83, 0.98), mineralMix) * (0.76 + 0.32 * midNoise + 0.18 * fineMottle);

    // Pelagos (Ocean, BiomeMode 3): rich volcanic dark-basalt sea-stack cliff rock contrasting with ivory coral beaches.
    if (isOceanWorld > 0.5)
    {
        cRock *= lerp(float3(0.56, 0.60, 0.68), float3(0.74, 0.76, 0.82), rockRidgeMask * 0.55);
    }
    // Vesper (Alpine, BiomeMode 2): cool alpine slate-granite cliffs beside snowfields.
    else if (isAlpineWorld > 0.5)
    {
        float rLuma = dot(cRock, float3(0.30, 0.59, 0.11));
        cRock = lerp(cRock, float3(rLuma, rLuma, rLuma) * float3(0.92, 0.96, 1.04), 0.35);
    }
    // Arden Real-Lidar granite cliffs: cool crisp weathered alpine granite/slate contrast (zero sandy-beige wash).
    else if (hasErosion > 0.004 && isDesertWorld < 0.5 && isVolcanicWorld < 0.5)
    {
        float rLuma = dot(cRock, float3(0.30, 0.59, 0.11));
        cRock = lerp(cRock, float3(rLuma, rLuma, rLuma) * float3(0.90, 0.92, 0.96), 0.34 * hasErosion);
    }

    // Living alpine moss, olive lichen & hardy mountain turf clinging to upward-facing cliff shelves!
    if (Bare < 0.01 && isDesertWorld < 0.5 && wSnow < 0.75)
    {
        float facetShelf = smoothstep(0.08, 0.36, dot(rockFacetDeltaN, up)) * smoothstep(0.28, 0.68, upDot);
        float shelfMask = saturate(smoothstep(0.46, 0.82, upDot) + facetShelf * 0.52) * (1.0 - smoothstep(0.38, 0.82, dry));
        float mossNoise = 0.55 * midNoise + 0.45 * Tone.At(P, 950.0, 99.0);
        rockLedgeMoss = saturate(shelfMask * smoothstep(0.32, 0.72, mossNoise) * (1.0 - wSnow) * (1.0 - rockMicroCrack * 0.65));
        float mossDry = isAlpineWorld > 0.5 ? min(dry, 0.30) : dry;
        float3 mossCol = Tone.Grass(P, mossDry) * lerp(float3(0.70, 0.84, 0.50), float3(0.54, 1.04, 0.44), isOceanWorld) * BiomeTint.rgb;
        cRock = lerp(cRock, mossCol, rockLedgeMoss * lerp(0.78, 0.86, isOceanWorld) * lerp(1.0, 0.20, isAlpineWorld));
    }
}

float3 cSand = float3(0.0, 0.0, 0.0);
float3 sandRippleDeltaN = float3(0.0, 0.0, 0.0);
float sandMacroSwell = 0.5;
float shorePebbleMask = 0.0;
float sandGlint = 0.0;
float sandRippleCrest = 0.5;
float3 dWindFwd = windFwd;
// Alpine and ocean beaches use the measured sand mask. Keep
// a Pelagos strand even under rock for the tidal wetness term.
bool needSand = wSand > 0.015 || Bare > 0.01 || BiomeMode > 0.5;
if (wSand == 0. && (isAlpineWorld > .5 ||
    (isOceanWorld > .5 && rawSandFrac == 0.))) { needSand = false; }
// Basalt replaces the sand layer entirely. On Kharis these
// conservative bounds imply rockSlopeGate == 1 and mesa == 1.
// Keep the rock, apron and erosion equations in both cases.
if ((isVolcanicWorld > .5 && Bare == 1.) ||
    (isDesertWorld > .5 && abs(upDot) < .92 && wRock > .70)) { needSand = false; }
[branch] if (needSand)
{
    float sandMid = smoothstep(1400.0, 8500.0, Dist);
    float sandFar = smoothstep(14000.0, 65000.0, Dist);
    float3 sNear = float3(0.0, 0.0, 0.0);
    float3 sMid = float3(0.0, 0.0, 0.0);
    [branch] if (sandMid < .999)
    {
        READ_BED(quartzScan,TSandD,TSandN,TSandA,SAND_PROFILE,baseTrace)
        sNear = quartzScan.albedo;
    }
    [branch] if (sandFar < 0.99) { sMid = TRI_COLOR_M(TSandD, 13.5); }
    float3 sFar = sMid;
    [branch] if (sandFar > 0.01) { sFar = TRI_COLOR_F(TSandD, 58.0); }

    // Project the planetary wind into the local surface only for lighting.
    // Actual crest positions below use the spatially fixed climate frame.
    // Multi-scale 3D procedural wind-blown sand ripples via domain-warped anisotropic Tone.AtGrad:
    // Kharis desert dunes get crisp 2.2 m mega-ripples + 0.52 m fine wind ripples strongly stretched
    // perpendicular to the swirling desert wind; living beaches keep 2.8 m + 0.75 m coastal ripples.
    float midRippleFade = 1.0 - smoothstep(lerp(4500.0, 7500.0, isDesertWorld), lerp(22000.0, 32000.0, isDesertWorld), Dist);
    float fineRippleFade = 1.0 - smoothstep(lerp(1200.0, 2200.0, isDesertWorld), lerp(7500.0, 11500.0, isDesertWorld), Dist);
    float anisoStretch = isDesertWorld > 0.5 ? 0.80 : 0.68;
    float midRippleScale = isDesertWorld > 0.5 ? 220.0 : 280.0;
    float fineRippleScale = isDesertWorld > 0.5 ? 52.0 : 75.0;
    float sandWarpFine = 0.;
    [branch] if (midRippleFade > .005 || fineRippleFade > 0.)
    {
        sandWarpFine = (Tone.At(P, 680.0, 61.0) - 0.5) * lerp(240.0, 190.0, isDesertWorld)
                     + (Tone.At(P, 190.0, 104.0) - 0.5) * lerp(44.0, 34.0, isDesertWorld);
    }

    float3 gRip28 = float3(0.0, 0.0, 0.0);
    float rip28Val = 0.5;
    [branch] if (midRippleFade > 0.005)
    {
        float4 fRip28 = Tone.WindBed(P, midRippleScale, 1.-anisoStretch, 105., sandWarpFine);
        float s28 = fRip28.w * 2.0 - 1.0;
        float a28 = sqrt(s28 * s28 + lerp(0.045, 0.022, isDesertWorld));
        rip28Val = 1.0 - a28;
        float3 gRaw28 = -(s28 / a28) * fRip28.xyz;
        gRip28 = gRaw28;
    }

    float3 gRip075 = float3(0.0, 0.0, 0.0);
    float rip075Val = 0.5;
    [branch] if (fineRippleFade > 0.005)
    {
        float4 fRip075 = Tone.WindBed(P, fineRippleScale, 1.-anisoStretch, 106., sandWarpFine);
        float s075 = fRip075.w * 2.0 - 1.0;
        float a075 = sqrt(s075 * s075 + lerp(0.035, 0.018, isDesertWorld));
        rip075Val = 1.0 - a075;
        float3 gRaw075 = -(s075 / a075) * fRip075.xyz;
        gRip075 = gRaw075;
    }

    // Asymmetric wind-wave ridge harmonic + broad rolling dune swells (for Desert & coastal dunes).
    float3 windHarmonic = round(float3(-.28,-.91,-.30) * lerp(4645.,5966.,isDesertWorld));
    float rippleCoord = dot(P * (6.2831853 / TILE_CM),windHarmonic) + sandWarpFine * lerp(.022,.028,isDesertWorld);
    float rippleWave = sin(rippleCoord) + lerp(0.25, 0.34, isDesertWorld) * sin(rippleCoord * 2.0);
    float rippleWaveSlope = (cos(rippleCoord) + lerp(0.45, 0.62, isDesertWorld) * cos(rippleCoord * 2.0)) * fineRippleFade;
    [branch] if (BiomeMode > .5 && BiomeMode < 1.5)
    {
        float macroCoord = dot(P * (6.2831853 / TILE_CM),float3(-27.,-89.,-29.))
            + Tone.At(P,18000.,64.) * 4.2 + Tone.At(P,2910.,67.) * 1.97;
        sandMacroSwell = 0.5 + 0.5 * sin(macroCoord);
    }

    float rippleBoost = isDesertWorld > 0.5 ? lerp(.68,.23,(1.-sandMid)*step(.01,ScanProfile.x)) : .82;
    float3 rawSandG = (gRip28 * (lerp(0.28, 0.36, isDesertWorld) * midRippleFade)
                     + gRip075 * (lerp(0.34, 0.44, isDesertWorld) * fineRippleFade)
                     + dWindFwd * (rippleWaveSlope * lerp(0.14, 0.19, isDesertWorld))) * rippleBoost;
    float3 tangSandG = rawSandG - N * dot(rawSandG, N);
    float sandGLen = length(tangSandG);
    float sandCap = isDesertWorld > 0.5 ? 0.28 : 0.52;
    float slipFaceSmooth = isDesertWorld > 0.5 ? (1.0 - smoothstep(0.06, 0.20, slopeVal) * 0.80) : (1.0 - face * 0.85);
    sandRippleDeltaN = (sandGLen > 1e-4 ? tangSandG * (min(sandGLen, sandCap) / sandGLen) : float3(0.0, 0.0, 0.0)) * slipFaceSmooth;
    float rawRippleCrest = saturate(0.5 + (rip28Val - 0.5) * 0.55 * midRippleFade + (rip075Val - 0.5) * 0.45 * fineRippleFade + rippleWave * lerp(0.08, 0.11, isDesertWorld) * fineRippleFade);
    sandRippleCrest = isDesertWorld > 0.5 ? lerp(0.5, rawRippleCrest, lerp(0.35, 1.0, slipFaceSmooth)) : rawRippleCrest;

    // Multi-scale anti-tiled sand + warm quartz vs cool damp silica mottling + fine mineral micro-grain.
    float sandVar = Tone.At(P, 420.0, 63.0);
    float sandDrift = 0.58 * Tone.At(P, 3800.0, 62.0) + 0.42 * Tone.At(P, 950.0, 107.0);
    float grainFade = 1.0 - smoothstep(1000.0, 6000.0, Dist);
    float sandGrain = 0.5;
    float sandMicro = 0.5;
    [branch] if (grainFade > 0.005)
    {
        sandGrain = Tone.At(P, 34.0, 108.0);
        sandMicro = Tone.At(P, 11.0, 109.0);
    }
    float3 sBase = lerp(lerp(sNear, sMid, 0.26 + 0.18 * sandVar), sMid, sandMid);
    sBase = lerp(sBase, sFar, sandFar);
    float3 mineralMottle = lerp(float3(0.88, 0.91, 0.96), float3(1.10, 1.04, 0.92), saturate(0.62 * sandDrift + 0.38 * sandVar));
    float rippleShade = lerp(lerp(0.90, 0.84, isDesertWorld), lerp(1.11, 1.16, isDesertWorld), sandRippleCrest);
    float grainMod = lerp(1.0, 0.86 + 0.28 * (0.6 * sandGrain + 0.4 * sandMicro), grainFade);
    cSand = sBase * SAND_GAIN * mineralMottle * rippleShade * grainMod * (0.86 + 0.28 * sandDrift);

    // Dry-sand micro-glint (sunlit quartz grains) for realistic roughness variation (0.68..0.92).
    sandGlint = smoothstep(0.62, 0.95, sandMicro * 0.65 + sandGrain * 0.35) * grainFade;

    // Living beaches: scattered shingle/pebble & crushed-shell clusters along waterline & upper wrack line.
    if (isLivingWorld > 0.5)
    {
        float wrackLine = smoothstep(0.16, 0.44, rawSandFrac) * (1.0 - smoothstep(0.56, 0.84, rawSandFrac));
        float waterEdge = smoothstep(0.64, 0.94, rawSandFrac);
        float pebbleCluster = 0.55 * Tone.At(P, 1400.0, 101.0) + 0.30 * Tone.At(P, 280.0, 102.0) + 0.15 * sandGrain;
        float pebbleZone = smoothstep(0.30, 0.72, pebbleCluster + (wrackLine * 0.16 + waterEdge * 0.18));
        float pebbleGrain = 0.64 + 0.72 * Tone.At(P, 55.0, 103.0);
        shorePebbleMask = saturate(pebbleZone * (0.34 + 0.34 * wrackLine + 0.36 * waterEdge + 0.45 * steepCliff));
        // Pelagos (Ocean, BiomeMode 3): radiant sun-bleached ivory-white coral sand spits & crushed shell beaches!
        if (isOceanWorld > 0.5)
        {
            float coralWarmth = 0.5 + 0.5 * sandDrift;
            float sandLumaP = dot(cSand, float3(0.30, 0.59, 0.11));
            float3 ivoryCoral = lerp(float3(0.76, 0.72, 0.60), float3(0.88, 0.85, 0.74), coralWarmth) * clamp(sandLumaP / 0.285, 0.84, 1.16);
            cSand = lerp(cSand * float3(1.65, 1.62, 1.48), ivoryCoral, 0.72) + float3(0.045, 0.042, 0.034) * sandRippleCrest;
            shorePebbleMask *= lerp(0.15, 0.82, steepCliff);
        }
        // Vesper (Alpine, BiomeMode 2): cool frosty grey-brown alpine shingle, glacial gravel & cold slate scree
        // instead of warm yellow-tan beach sand.
        else if (isAlpineWorld > 0.5)
        {
            float sandLumaA = dot(cSand, float3(0.30, 0.59, 0.11));
            float frostSandN = 0.58 * Tone.At(P, 520.0, 160.0) + 0.42 * Tone.At(P, 120.0, 161.0);
            float3 coldSlateSand = lerp(float3(0.17, 0.18, 0.19), float3(0.22, 0.23, 0.24), frostSandN) * clamp(sandLumaA / 0.26, 0.74, 1.24);
            cSand = lerp(float3(sandLumaA, sandLumaA, sandLumaA) * float3(0.84, 0.88, 0.94), coldSlateSand, 0.74);
            float sandFrost = saturate(smoothstep(0.03, 0.35, wSnow + snowCover * 0.45) * (0.45 + 0.55 * frostSandN) + smoothstep(0.68, 0.94, frostSandN) * 0.20);
            cSand = lerp(cSand, float3(0.68, 0.76, 0.86), sandFrost * 0.42);
            shorePebbleMask = saturate(shorePebbleMask + 0.25);
        }
        float3 shingleTint = isOceanWorld > 0.5 ? lerp(float3(1.55, 1.50, 1.38), float3(0.58, 0.60, 0.65), steepCliff)
                           : (isAlpineWorld > 0.5 ? float3(0.76, 0.84, 0.96) : float3(0.84, 0.81, 0.75));
        float3 shingleCol = lerp(TRI_COLOR_M(TBareD, 2.0), TRI_COLOR_F(TBareD, 7.2), 0.35) * BARE_GAIN * shingleTint * pebbleGrain;
        if (isAlpineWorld > 0.5)
        {
            float shLuma = dot(shingleCol, float3(0.30, 0.59, 0.11));
            shingleCol = lerp(shingleCol, float3(shLuma, shLuma, shLuma) * float3(0.92, 0.96, 1.04), 0.70);
        }
        float shellFleck = smoothstep(lerp(0.82, 0.70, isOceanWorld), 0.96, sandMicro) * grainFade * saturate(wrackLine * 0.8 + shorePebbleMask * 0.6 + isOceanWorld * 0.50);
        cSand = lerp(cSand, shingleCol, shorePebbleMask * lerp(0.66, 0.15, isOceanWorld));
        cSand = lerp(cSand, cSand * 1.18 + float3(0.065, 0.064, 0.056), shellFleck * lerp(0.45, 0.62, isOceanWorld));
    }
}

float3 cSnow = float3(0.0, 0.0, 0.0);
float3 snowDriftDeltaN = float3(0.0, 0.0, 0.0);
float snowGlint = 0.0;
[branch] if (wSnow > 0.0 && !replacesLand)
{
    float snowMid = smoothstep(2000.0, 14000.0, Dist);
    float snowSastrugiFade = 1.0 - smoothstep(14000.0, 75000.0, Dist);
    float snowFineFade = 1.0 - smoothstep(2400.0, 14000.0, Dist);
    float3 pSnowAniso = P - windRight * (dot(P, windRight) * 0.64);
    float3 gSnow12 = float3(0.0, 0.0, 0.0);
    float sastrugiVal = 0.5;
    [branch] if (snowSastrugiFade > 0.005)
    {
        float4 fSnow12 = Tone.AtGrad(pSnowAniso, 1200.0, 155.0);
        float s12 = fSnow12.w * 2.0 - 1.0;
        float a12 = sqrt(s12 * s12 + 0.032);
        sastrugiVal = 1.0 - a12;
        float3 gRaw12 = -(s12 / a12) * fSnow12.xyz;
        gSnow12 = gRaw12 - windRight * (dot(gRaw12, windRight) * 0.64);
    }
    float3 gSnow24 = float3(0.0, 0.0, 0.0);
    float fineSnowVal = 0.5;
    [branch] if (snowFineFade > 0.005)
    {
        float4 fSnow24 = Tone.AtGrad(pSnowAniso, 240.0, 156.0);
        float s24 = fSnow24.w * 2.0 - 1.0;
        float a24 = sqrt(s24 * s24 + 0.028);
        fineSnowVal = 1.0 - a24;
        float3 gRaw24 = -(s24 / a24) * fSnow24.xyz;
        gSnow24 = gRaw24 - windRight * (dot(gRaw24, windRight) * 0.64);
    }
    float snowBoost = isAlpineWorld > 0.5 ? 1.25 : 0.95;
    float3 rawSnowG = (gSnow12 * (0.24 * snowSastrugiFade) + gSnow24 * (0.20 * snowFineFade)) * snowBoost;
    float3 tangSnowG = rawSnowG - N * dot(rawSnowG, N);
    float snowGLen = length(tangSnowG);
    snowDriftDeltaN = (snowGLen > 1e-4 ? tangSnowG * (min(snowGLen, 0.36) / snowGLen) : float3(0.0, 0.0, 0.0)) * (1.0 - face * 0.55);
    float snowCrest = saturate(0.5 + (sastrugiVal - 0.5) * 0.60 * snowSastrugiFade + (fineSnowVal - 0.5) * 0.40 * snowFineFade);
    float snowMacroDrift = Tone.At(P, 3200.0, 65.0);
    float3 snowTroughHue = lerp(float3(0.78, 0.88, 1.04), float3(0.76, 0.87, 1.06), isAlpineWorld);
    float3 snowCrestHue = lerp(float3(1.05, 1.04, 1.02), float3(1.06, 1.06, 1.05), isAlpineWorld);
    float3 snowShadowHue = lerp(snowTroughHue, snowCrestHue, snowCrest);
    float snowGainScale = lerp(1.0, 1.15, isAlpineWorld);
    [branch] if (snowMid < .999)
    {
        READ_BED(powderScan,TSnowD,TSnowN,TSnowA,SNOW_PROFILE,baseTrace)
    }
    cSnow = lerp(powderScan.albedo, TRI_COLOR_M(TSnowD, 16.0), snowMid) * SNOW_GAIN * snowGainScale * snowShadowHue * (0.90 + 0.18 * snowMacroDrift);
    float rawSnowSpark = smoothstep(lerp(0.72, 0.66, isAlpineWorld), 0.98, Tone.At(P, 26.0, 157.0)) * (1.0 - smoothstep(1000.0, lerp(6500.0, 8200.0, isAlpineWorld), Dist));
    snowGlint = rawSnowSpark;
    if (isAlpineWorld > 0.5)
    {
        cSnow += float3(0.16, 0.19, 0.24) * rawSnowSpark * (0.40 + 0.60 * snowCrest);
    }
}

color = cGrass * wGrass + cForest * wForest + cRock * wRock + cSand * wSand + cSnow * wSnow;

// Intermediate sandy coastal loam / dry marram-turf belt where beach sand melts organically into meadow grass.
float sandGrassZone = saturate(4.0 * wSand * wGrass) * isLivingWorld;
float sandLoamMask = 0.0;
[branch] if (sandGrassZone > 0.01)
{
    float loamNoise = 0.55 * Tone.At(P, 260.0, 116.0) + 0.45 * Tone.At(P, 65.0, 117.0);
    sandLoamMask = saturate(sandGrassZone * (0.48 + 0.52 * smoothstep(0.22, 0.78, loamNoise)));
    float3 loamSoil = TRI_COLOR_M(TBareD, 2.4) * BARE_GAIN * float3(1.06, 0.96, 0.78) * (0.82 + 0.36 * loamNoise);
    float3 marramTurf = Tone.Grass(P, max(dry, 0.50)) * float3(1.16, 1.06, 0.74) * BiomeTint.rgb;
    if (isAlpineWorld > 0.5)
    {
        float loamLuma = dot(loamSoil, float3(0.30, 0.59, 0.11));
        loamSoil = lerp(float3(loamLuma, loamLuma, loamLuma) * float3(0.90, 0.95, 1.02), float3(0.20, 0.21, 0.22) * (0.82 + 0.36 * loamNoise), 0.58);
        marramTurf = Tone.Grass(P, min(dry, 0.28)) * float3(0.84, 0.96, 0.96) * BiomeTint.rgb;
    }
    float3 transitionCol = lerp(loamSoil, marramTurf, smoothstep(0.32, 0.72, wGrass + (loamNoise - 0.5) * 0.35));
    color = lerp(color, transitionCol, sandLoamMask * lerp(0.58, 0.24, isOceanWorld));
}

// Organic riverbank & lakeshore margin blending: cool wet slate-grey river gravel, crisp wet cobble
// relief (0.45 m & 1.4 m), velvety emerald moss clinging to damp bank stones, and dark forest humus
// interlocking organically right down to the water's edge.
float riverWet = 0.0;
float riverPebbleBlend = 0.0;
riverMossMask = 0.0;
float riverCobbleCrevice = 0.0;
float riverCobbleCrown = 0.5;
float3 riverCobbleDeltaN = float3(0.0, 0.0, 0.0);
[branch] if (riverBankMask > 0.01)
{
    float cobbleFade14 = 1.0 - smoothstep(4000.0, 15000.0, Dist);
    float cobbleFade045 = 1.0 - smoothstep(1400.0, 5500.0, Dist);
    float3 gCob14 = float3(0.0, 0.0, 0.0);
    float aCob14 = 0.5;
    [branch] if (cobbleFade14 > 0.005)
    {
        float4 fCob14 = Tone.AtGrad(P, 140.0, 131.0);
        float sCob14 = fCob14.w * 2.0 - 1.0;
        aCob14 = sqrt(sCob14 * sCob14 + 0.022);
        gCob14 = -(sCob14 / aCob14) * fCob14.xyz;
    }
    float3 gCob045 = float3(0.0, 0.0, 0.0);
    float aCob045 = 0.5;
    [branch] if (cobbleFade045 > 0.005)
    {
        float4 fCob045 = Tone.AtGrad(P, 45.0, 132.0);
        float sCob045 = fCob045.w * 2.0 - 1.0;
        aCob045 = sqrt(sCob045 * sCob045 + 0.018);
        gCob045 = -(sCob045 / aCob045) * fCob045.xyz;
    }
    riverCobbleCrevice = (1.0 - smoothstep(0.06, 0.34, min(aCob045, aCob14))) * max(cobbleFade14, cobbleFade045);
    riverCobbleCrown = smoothstep(0.28, 0.78, 0.55 * aCob045 + 0.45 * aCob14);

    float riverMossRaw = smoothstep(0.26, 0.70, 0.48 * bankNoise45 + 0.34 * bankNoise12 + 0.18 * riverCobbleCrown);
    float riverSilt = smoothstep(0.20, 0.78, 1.0 - bankBreakup);
    riverWet = saturate(riverRimHint * smoothstep(0.12, 0.52, rockCover) * (0.50 + 0.50 * bankNoise45));
    riverMossMask = saturate(riverMossRaw * smoothstep(0.45, 0.80, upDot) * (1.0 - smoothstep(0.68, 0.96, riverWet) * 0.52));
    riverPebbleBlend = saturate(riverRimHint * (0.50 + 0.56 * bankBreakup) * (1.0 - riverMossMask * 0.38));

    // Pale slate-grey river cobble/shingle bars with crisp stone-to-stone contrast against emerald moss & dark humus.
    float3 cobbleTex = lerp(TRI_COLOR_M(TBareD, 1.6), TRI_COLOR_F(TBareD, 5.2), 0.36) * BARE_GAIN;
    float cobbleLuma = dot(cobbleTex, float3(0.30, 0.59, 0.11));
    float3 paleSlateBase = lerp(cobbleTex, float3(cobbleLuma, cobbleLuma, cobbleLuma), 0.72) * float3(1.18, 1.21, 1.26);
    float3 stoneVariety = lerp(float3(0.70, 0.76, 0.84), float3(1.34, 1.30, 1.24), riverCobbleCrown);
    float cobbleDryLift = lerp(1.22, 0.92, smoothstep(0.25, 0.85, riverWet));
    float3 riverCobble = paleSlateBase * stoneVariety * cobbleDryLift * (0.76 + 0.48 * bankNoise12) * lerp(1.0, 0.40, riverCobbleCrevice * 0.82);
    if (wRock > 0.01)
    {
        riverCobble = lerp(riverCobble, max(cRock * float3(1.12, 1.16, 1.22), paleSlateBase * 0.82), saturate(wRock * 2.0) * 0.36);
    }
    float3 riverSiltCol = float3(0.038, 0.033, 0.024) * (0.75 + 0.50 * bankNoise45) * drift;
    float3 riverMossCol = Tone.Grass(P, 0.03) * float3(0.52, 1.06, 0.44) * BiomeTint.rgb * (0.80 + 0.40 * riverCobbleCrown);
    float3 bankCol = lerp(riverSiltCol, riverCobble, riverPebbleBlend);
    bankCol = lerp(bankCol, riverMossCol, riverMossMask * (0.60 + 0.28 * wGrass));
    color = lerp(color, bankCol, saturate(riverRimHint * 0.88 + riverEarthHint * 0.46 * riverSilt));
    // Lush dark-emerald riparian moisture tint where meadow/forest floor meets the river bank.
    color *= lerp(float3(1.0, 1.0, 1.0), float3(0.76, 1.05, 0.72), riverBankMask * wGrass * 0.50);

    // Tangent-plane cobble bump normal (1.4 m + 0.45 m) for crisp 3D wet stream cobbles.
    float3 rawCobG = gCob14 * (0.38 * cobbleFade14) + gCob045 * (0.50 * cobbleFade045);
    float3 tangCobG = rawCobG - N * dot(rawCobG, N);
    float cobGLen = length(tangCobG);
    riverCobbleDeltaN = (cobGLen > 1e-4 ? tangCobG * (min(cobGLen, 0.64) / cobGLen) : float3(0.0, 0.0, 0.0))
                      * saturate(riverPebbleBlend * 1.10 + riverWet * 0.55) * (1.0 - riverMossMask * 0.42);
}

// Talus / scree apron transition: stony gravel fans where steep mountain cliffs meet valley meadows.
float screeMask = 0.0;
[branch] if (Bare < 0.01 && wSnow < 0.85 && wRock > 0.08 && wRock < 0.74)
{
    float apron = smoothstep(0.08, 0.34, wRock) * (1.0 - smoothstep(0.44, 0.74, wRock));
    float debrisNoise = 0.58 * Tone.At(P, 1100.0, 59.0) + 0.42 * Tone.At(P, 240.0, 60.0);
    screeMask = saturate(apron * smoothstep(0.28, 0.76, debrisNoise) * saturate((wGrass + wForest + wSand) * 2.2) * (1.0 - wSnow) * (1.0 - riverBankMask));
    if (screeMask > 0.01)
    {
        float3 screeBase = cRock * lerp(1.18, 1.48, Tone.At(P, 120.0, 66.0));
        [branch] if (Dist < 22000.0)
        {
            float3 gravel = TRI_COLOR(TBareD, 2.2) * BARE_GAIN * (0.85 + 0.30 * Tone.At(P, 85.0, 67.0));
            screeBase = lerp(screeBase, gravel * 0.72 + cRock * 0.55, 0.55 * (1.0 - smoothstep(9000.0, 22000.0, Dist)));
        }
        if (isAlpineWorld > 0.5)
        {
            float scLuma = dot(screeBase, float3(0.30, 0.59, 0.11));
            float scFrost = smoothstep(0.04, 0.35, wSnow + snowCover * 0.45);
            screeBase = lerp(screeBase, float3(scLuma, scLuma, scLuma) * float3(0.92, 0.96, 1.04), 0.65);
            screeBase = lerp(screeBase, float3(0.20, 0.21, 0.22) * (0.85 + 0.30 * Tone.At(P, 120.0, 66.0)), 0.34);
            screeBase = lerp(screeBase, float3(0.70, 0.78, 0.88), scFrost * 0.28);
        }
        color = lerp(color, screeBase, screeMask * 0.84);
    }
}

[branch] if (Extra.y > 0.05 && Dist > CANOPY_START && Bare < 0.99)
{
    float cover = smoothstep(0.12, 0.55, Extra.y + (Tone.At(P, 3500.0, 0.0) - 0.5) * 0.3);
    float canopy = cover * smoothstep(CANOPY_START, TREE_FADE_START, Dist) * (1.0 - Bare);
    canopy *= (1.0 - saturate(eWearW * 0.85 + eStrataW * cliffGateE * 0.95 + eTalusW * smoothstep(0.025, 0.12, slopeVal) * 0.85 + eFlowW * 0.55));
    [branch] if (canopy > 0.01)
    {
        float crowns = (0.45 + 0.75 * Tone.At(P, 700.0, 0.0) + 0.35 * Tone.At(P, 260.0, 0.0)) * (0.8 + 0.4 * Tone.At(P, 6000.0, 0.0));
        color = lerp(color, float3(CANOPY_COLOR) * crowns * drift * BiomeTint.rgb, canopy * 0.96);
    }
}

// Wet shoreline darkening & glossiness: glossy surf swash right along coastal waterlines
// (keeping upper dry beach sand bright & wind-rippled) plus damp sheen on water-edge river cobbles.
float coastalSwash = 0.0;
float coastalDamp = 0.0;
float coastalWetBand = 0.0;
float riverWetBand = 0.0;
float wetBand = 0.0;
[branch] if (WetShoreStrength > 0.01 && Bare < 0.99 && (rawSandFrac > 0.25 || riverWet > 0.01))
{
    float swashNoise = Tone.At(P, 650.0, 81.0);
    coastalSwash = smoothstep(0.64, 0.92, rawSandFrac + (swashNoise - 0.5) * 0.16);
    coastalDamp = smoothstep(0.46, 0.78, rawSandFrac + (swashNoise - 0.5) * 0.18);
    float retainsMoisture = 1.0 - smoothstep(0.15, 0.60, dry);
    if (isOceanWorld > .5)
    {
        // UV2.y carries the signed elevation in metres on the actual sand.
        // Protect the last 5 cm of wash, then let the sheen recede before
        // the damp colour. Wind ripples dry on their crests first.
        float strand = 1. - smoothstep(9800., 32800., Dist);
        float tideM = UV2.y + .047*(swashNoise-.5) + .026*(sandRippleCrest-.5);
        coastalSwash *= 1. - strand*smoothstep(.054, .137, tideM);
        coastalDamp *= 1. - strand*smoothstep(.104, .268, tideM);
        retainsMoisture = lerp(retainsMoisture, 1., strand);
    }
    coastalWetBand = saturate(WetShoreStrength * (1.0 - Bare) * coastalSwash * retainsMoisture);
    riverWetBand = saturate(WetShoreStrength * (1.0 - Bare) * riverWet * (1.0 - riverMossMask * 0.78));
    wetBand = max(coastalWetBand, riverWetBand * 0.90);
    float dampDark = saturate(WetShoreStrength * (1.0 - Bare) * max(coastalDamp * 0.42 + coastalSwash * 0.58, riverWet * 0.70 * saturate(1.0 - riverMossMask * 0.45 - riverCobbleCrown * riverPebbleBlend * 0.25)) * (0.55 + 0.45 * swashNoise));
    color *= lerp(1.0, lerp(0.44, 0.72, isOceanWorld), dampDark * 0.78);
}

// Blend projected gradients before normalization. Each near normal and
// its roughness mask came from the exact albedo lookup above.
float3 nGrass = normalize(N+turfSlope*grassNear);
float3 nForest = normalize(N+litterScan.slope*forestNear);
float3 nRock = N;
float3 nSand = N;
float3 nSnow = N;
[branch] if (wGrass > .015 && grassNear < .999 && Dist < 22000.)
{
    float3 middle=N;
    TRI_NORMAL_M(TGrassN,6.,middle)
    nGrass=normalize(nGrass + (middle-N)*(1.-grassNear)*(1.-smoothstep(9400.,22000.,Dist)));
}
[branch] if (wForest > .015 && forestNear < .999 && Dist < 22000.)
{
    float3 middle=N;
    TRI_NORMAL_M(TForestN,12.,middle)
    nForest=normalize(nForest + (middle-N)*(1.-forestNear)*(1.-smoothstep(11000.,22000.,Dist)));
}
[branch] if (needRock)
{
    float3 nRockNear = N;
    float3 nRockMid = N;
    float3 nRockFar = N;
    nRockNear = normalize(N + sandstoneScan.slope);
    [branch] if (rockFarMix < 0.99) { TRI_NORMAL_M(TRockN, 17.5, nRockMid) }
    [branch] if (rockFarMix > 0.01)
    {
        float3 nRockFarA = N;
        float3 nRockFarB = N;
        TRI_NORMAL_F1(TRockN, 130.0, nRockFarA)
        TRI_NORMAL_F(TRockN, 290.0, nRockFarB)
        nRockFar = normalize(lerp(nRockFarA, nRockFarB, rockFarBlend));
    }
    nRock = lerp(lerp(nRockNear + (nRockMid - N) * 1.10, N + (nRockMid - N) * 1.60, rockMidMix),
                 N + (nRockFar - N) * 1.95, rockFarMix);
    // Inject bold non-repeating 3D angular rock-facet & ultra-macro buttress normals (+ desert & Lidar strata ledges).
    nRock = normalize(nRock + rockFacetDeltaN + up * (strataLedge * lerp(0.22, 0.36, hasErosion) * (1.0 - smoothstep(350000.0, 2200000.0, Dist))));
}
[branch] if (needSand)
{
    float nSandMix = smoothstep(1400.0, 8500.0, Dist);
    float3 nSandNear = N;
    float3 nSandMid = N;
    nSandNear = normalize(N + quartzScan.slope);
    [branch] if (nSandMix > 0.01 || Dist < 8500.0) { TRI_NORMAL_M(TSandN, 13.5, nSandMid) }
    nSand = lerp(lerp(nSandNear, nSandMid, 0.30), nSandMid, nSandMix);
    float desertSandNearRelax = 1.0 - smoothstep(2200.0, 6500.0, Dist);
    nSand = lerp(nSand, N, isDesertWorld * lerp(0.72, 0.35, desertSandNearRelax));
    [branch] if (shorePebbleMask > 0.05 && Dist < 12000.0)
    {
        float3 nPebble = N;
        TRI_NORMAL_M(TBareN, 2.0, nPebble)
        nSand = normalize(lerp(nSand, nPebble, shorePebbleMask * 0.68 * (1.0 - smoothstep(4500.0, 12000.0, Dist))));
    }
    // Multi-scale 3D wind-blown sand ripples perturbed directly into nSand (softened over pebble patches).
    nSand = normalize(nSand + sandRippleDeltaN * (1.0 - shorePebbleMask * 0.55));
}
[branch] if (!replacesLand && (wSnow > 0.015 || (Bare > 0.01 && BiomeMode > 4.5)))
{
    float nSnowMix = smoothstep(2000.0, 14000.0, Dist);
    float3 nSnowMid = N;
    nSnow = normalize(N + powderScan.slope);
    [branch] if (nSnowMix > 0.01) { TRI_NORMAL_M(TSnowN, 16.0, nSnowMid) }
    nSnow = normalize(lerp(nSnow, nSnowMid, nSnowMix) + snowDriftDeltaN);
}

Normal = normalize(nGrass * wGrass + nForest * wForest + nRock * wRock + nSand * wSand + nSnow * wSnow + N * 0.0001);
// Subtle soil/pebble micro-normal grit in coastal sand-to-grass loam transition, meadow gravel trails & riverbank cobbles.
[branch] if (sandLoamMask > 0.05 && Dist < 14000.0)
{
    float3 nLoam = N;
    TRI_NORMAL_M(TBareN, 2.4, nLoam)
    Normal = normalize(lerp(Normal, nLoam, sandLoamMask * 0.32 * (1.0 - smoothstep(5000.0, 14000.0, Dist))));
}
[branch] if (meadowEarthMask * wGrass > 0.03 && Dist < 15000.0)
{
    float3 nMeadowEarth = N;
    TRI_NORMAL_M(TBareN, 1.9, nMeadowEarth)
    Normal = normalize(lerp(Normal, nMeadowEarth, meadowEarthMask * wGrass * 0.74 * (1.0 - smoothstep(5000.0, 15000.0, Dist))));
}
[branch] if ((riverPebbleBlend > 0.04 || riverWet > 0.04) && Dist < 15000.0)
{
    float3 nRiverCobble = N;
    TRI_NORMAL_M(TBareN, 1.6, nRiverCobble)
    [branch] if (Dist < 4800.0)
    {
        float3 nRiverFine = N;
        TRI_NORMAL(TBareN, 0.70, nRiverFine)
        nRiverCobble = normalize(lerp(nRiverCobble, nRiverFine, 0.48 * (1.0 - smoothstep(1400.0, 4800.0, Dist))));
    }
    float riverNormWeight = saturate(riverPebbleBlend * 0.72 + riverWet * 0.34) * (1.0 - smoothstep(5000.0, 15000.0, Dist));
    Normal = normalize(lerp(Normal, nRiverCobble, riverNormWeight) + riverCobbleDeltaN);
}
// Inject stony scree micro-normal grit into talus transition bands.
if (screeMask > 0.01)
{
    float gritX = Tone.At(P, 55.0, 68.0) - 0.5;
    float gritY = Tone.At(P, 55.0, 69.0) - 0.5;
    float3 screeNorm = normalize(lerp(Normal, nRock, 0.65) + (East.rgb * gritX + North.rgb * gritY) * (0.42 * (1.0 - smoothstep(2500.0, 14000.0, Dist))));
    Normal = normalize(lerp(Normal, screeNorm, screeMask * 0.85));
}
// Thin water film slightly smooths micro-normal grit on wet coastal swash while preserving wet river cobble bump.
Normal = normalize(lerp(Normal, N, coastalWetBand * 0.24 + riverWetBand * 0.12));

float rockRough = lerp(clamp(rockArm.g * 0.94 + 0.08 + rockRidgeMask * 0.05 - rockCreviceMask * 0.08 - rockMicroCrack * 0.06, 0.44, 0.95), 0.90, rockLedgeMoss * 0.80);
float sandRough = clamp(lerp(0.84, 0.70, sandGlint * 0.65 + sandRippleCrest * 0.30) + shorePebbleMask * 0.08, 0.68, 0.92);
float snowRough = clamp(lerp(0.54, lerp(0.36, 0.28, isAlpineWorld), snowGlint * 0.75 + isAlpineWorld * 0.16), lerp(0.34, 0.28, isAlpineWorld), 0.58);
Rough = wGrass * 0.89 + wForest * 0.93 + wRock * rockRough + wSand * sandRough + wSnow * snowRough;
Rough = lerp(Rough, 0.92, meadowEarthMask * wGrass * 0.68);
Rough = lerp(Rough, 0.91, sandLoamMask * 0.45);
Rough = lerp(Rough, 0.91, riverBankMask * riverMossMask * 0.72);
Rough = lerp(Rough, 0.94, screeMask * 0.70);
Rough = lerp(Rough, 0.54, saturate(coastalDamp * (1.0 - coastalSwash) * WetShoreStrength * (1.0 - Bare)) * 0.55);
Rough = lerp(Rough, lerp(0.28, 0.14, saturate(riverWet * 0.85 + riverCobbleCrown * 0.25)), riverWetBand * 0.92);
Rough = lerp(Rough, lerp(0.22, 0.11, saturate(coastalSwash)), coastalWetBand * 0.90);
float rockAO = clamp(rockArm.r * 1.12, 0.36, 1.0) * lerp(1.0, 0.30, saturate(rockCreviceMask * 0.68 + rockMicroCrack * 0.80));
float detailAO = lerp(1.0, 0.48, riverCobbleCrevice * riverPebbleBlend * 0.76) * lerp(1.0, 0.82, meadowTrailMask * wGrass * 0.42 * (1.0 - meadowPebbleSpark));
AO = lerp(1.0, rockAO, saturate(wRock + screeMask * 0.45 + Bare * 0.75)) * detailAO;
Emissive = float3(0.0, 0.0, 0.0);

// A dry pasture has its own normals, occlusion and roughness. In
// particular dry blades must not inherit the green turf's gloss. Keep
// roughness in the same footprint as the corresponding colour transition.
float4 grainArea = float4(wGrass*grassNear, wForest*forestNear,
                          wSand*(1.-smoothstep(1400.,8500.,Dist)),
                          wSnow*(1.-smoothstep(2000.,14000.,Dist)));
float3 measured = turfMasks*grainArea.x + litterScan.masks*grainArea.y
                + quartzScan.masks*grainArea.z + powderScan.masks*grainArea.w;
float sumGrain = saturate(dot(grainArea,float4(1.,1.,1.,1.)));
float dryGround = saturate(1.-max(coastalWetBand,riverWetBand));
float3 decoded = measured/max(.001,sumGrain);
float openSky = clamp(decoded.r,.2,1.);
float roughBed = clamp(decoded.g-.034*decoded.b,.32,.97);
AO *= lerp(1.,openSky,sumGrain*.83);
Rough = lerp(Rough,roughBed,sumGrain*dryGround*lerp(.71,.37,wSnow));
// Rich bare / desert / volcanic / ice / toxic worlds (skipped on living Alpine & Ocean worlds!).
// BiomeMode matches PlanetActor.cpp: 0=Earthlike/Moon, 1=Desert, 2=Alpine, 3=Ocean, 4=Volcanic, 5=IceMoon/Toxic.
[branch] if (Bare > 0.01 || (BiomeMode > 0.5 && BiomeMode < 1.5) || BiomeMode > 3.5)
{
    FBaseScan clay = (FBaseScan)0;
    READ_BED(clay,TBareD,TBareN,TBareA,BARE_PROFILE,baseTrace)
    float3 cracked = clay.albedo;
    float3 nCracked = normalize(N + clay.slope);
    float3 nearBareArm = clay.masks;
    #undef READ_BED
    float sheets = smoothstep(0.46, 0.64, finer.a + (Tone.At(P, 21000.0, 73.0) - 0.5) * 0.18 + (Tone.At(P, 2400.0, 74.0) - 0.5) * 0.08);
    float macroVar = 0.74 + 0.52 * (0.55 * Tone.At(P, 48000.0, 75.0) + 0.45 * Tone.At(P, 4800.0, 76.0));
    float microGrit = 0.86 + 0.28 * Tone.At(P, 85.0, 77.0);
    float flatStone = saturate(wRock * 0.75 + face * 0.85);
    float3 baseRegolith = lerp(lerp(cSand * 1.15, cracked * BARE_GAIN * 1.25, 0.45), cRock * 2.1, flatStone);
    float luma = lerp(dot(baseRegolith, float3(0.3, 0.59, 0.11)), 0.28, smoothstep(6000.0, 90000.0, Dist) * 0.55);
    float3 bareCol = lerp(baseRegolith * 1.35, float3(luma, luma, luma), 0.35) * BareTint.rgb * lerp(1.0, BareDark, sheets) * macroVar * microGrit;
    float3 bareNorm = normalize(lerp(lerp(nSand, nCracked, 0.42), nRock, flatStone));
    float bareNearArmRough = clamp(nearBareArm.g-.035*nearBareArm.b,.41,.96);
    AO *= lerp(1.,max(.28,nearBareArm.r),.68*saturate(Bare)*(1.-flatStone));
    float bareRough = lerp(lerp(0.92, bareNearArmRough, (1.0 - smoothstep(5500.0, 8500.0, Dist)) * 0.65), rockRough, flatStone);
    float invRoughScale = 1.0 / max(RoughnessScale, 0.25);

    // BiomeMode 1: Desert (Kharis) — pure silky golden-apricot MAWI sand dunes with subtle fine wind
    // ripples & smooth velvety slip faces, plus rich stratified terracotta red-rock canyons & mesas!
    if (BiomeMode > 0.5 && BiomeMode < 1.5)
    {
        // Separate silky golden dune & valley floors (slope < 18 deg) sharply from towering Monument-Valley / Jedha
        // iron-oxide redrock mesa cliffs & canyon walls (slope >= 22..38 deg, gated so sand dune slip-faces stay golden)!
        float slopeSinD = sqrt(max(1.0 - upDot * upDot, 0.0));
        float cliffSlopeD = smoothstep(0.38, 0.62, slopeSinD); // ~22.5 deg -> 38 deg decisive redrock cliff wall ramp
        float rockSlopeGate = smoothstep(0.16, 0.38, slopeSinD); // keeps flat valley floors golden sand even in mesa basins!
        float mesa = saturate(max(wRock * rockSlopeGate * 1.45, max(cliffSlopeD * 0.98, eStrataW * smoothstep(0.22, 0.44, slopeSinD) * 0.98)));
        // Restrict gravelly desert reg strictly to flat rocky corridors OUTSIDE pure dunes (wRock > 0.08, slopeVal < 0.015).
        float flatCorridor = (1.0 - mesa) * smoothstep(0.08, 0.22, wRock) * (1.0 - smoothstep(0.008, 0.015, slopeVal));
        float regNoise = 0.62 * Tone.At(P, 14000.0, 85.0) + 0.38 * Tone.At(P, 3400.0, 152.0);
        float regMask = saturate(flatCorridor * smoothstep(0.46, 0.80, regNoise)) * 0.45;

        // Warm silky golden-apricot MAWI sand albedo: rich apricot-gold under sun (without clipping
        // to pale lemon-yellow under ACES) and velvety warm burnt-amber on leeward slip faces.
        float desertNearFade = 1.0 - smoothstep(2200.0, 6500.0, Dist);
        float windFace = dot(N, dWindFwd);
        float duneCrest = saturate(smoothstep(-0.08, 0.32, -windFace) * 0.52 + sandMacroSwell * 0.28 + sandRippleCrest * 0.20);
        float3 duneBase = lerp(float3(0.39, 0.205, 0.078), float3(0.58, 0.335, 0.138), duneCrest);
        float crestWarmth = smoothstep(0.52, 0.92, duneCrest) * (1.0 - smoothstep(0.10, 0.28, slopeVal) * 0.45);
        duneBase *= lerp(float3(1.0, 1.0, 1.0), float3(1.06, 1.02, 0.94), crestWarmth * 0.55);
        float sandLumaD = dot(cSand, float3(0.30, 0.59, 0.11));
        float sandMicroLo = lerp(0.93, 0.84, desertNearFade);
        float sandMicroHi = lerp(1.07, 1.16, desertNearFade);
        float sandMicroDetail = clamp(sandLumaD / 0.285, sandMicroLo, sandMicroHi);
        float sandMicroWeight = lerp(0.20, 0.55, desertNearFade);
        float alluvium = .53*Tone.At(P,48000.,75.)+.32*Tone.At(P,18000.,76.)+.15*regNoise;
        float scour = Tone.At(P,2410.,251.);
        float deposit = .53*scour+.29*Tone.At(P,488.,252.)+.18*Tone.At(P,148.,253.);
        float rust = smoothstep(.18,.83,.57*alluvium + .25*deposit + .18*regNoise);
        float pale = (1.-smoothstep(.009,.063,slopeVal))*smoothstep(.63,.92,deposit+.27*eFlowW);
        duneBase *= lerp(float3(1.02,1.09,1.17),float3(.76,.57,.49),rust);
        duneBase = lerp(duneBase,float3(.55,.407,.248),.69*pale);
        float duneMacroGentle = .78+.30*alluvium+.25*(deposit-.47)+.15*(scour-.51);
        float rippleShadeD = lerp(.88,1.08,sandRippleCrest);
        float3 duneCol = duneBase * lerp(1.0, sandMicroDetail, sandMicroWeight) * rippleShadeD * duneMacroGentle;

        // Gravelly interdune desert reg pavement in flat rocky corridors (TBareD + TBareN anti-tiled gravel).
        float3 regMid = TRI_COLOR_M(TBareD, 8.5);
        float regPebble = 0.78 + 0.44 * Tone.At(P, 72.0, 153.0);
        float3 regCol = lerp(cracked, regMid, 0.40) * BARE_GAIN * float3(1.18, 0.80, 0.48) * duneMacroGentle * regPebble;
        float darkReg = (1.-mesa)*smoothstep(.33,.75,.31*eFlowW+.29*eTalusW+.46*regNoise+.38*(1.-deposit));
        duneCol = lerp(duneCol, regCol, saturate(regMask*.76+darkReg*.46));
        duneCol *= lerp(1.,float3(.59,.51,.48),darkReg);

        // Close-range Kharis flat outpost apron gravel/crust grit (0..65 m, slopeVal < 0.025) while keeping distant dunes silky.
        float apronFlatMask = (1.0 - mesa) * (1.0 - smoothstep(0.012, 0.025, slopeVal)) * desertNearFade;
        float3 apronGritN = N;
        float apronGritAO = 1.0;
        float apronGritRough = 0.86;
        float apronPatchMask = 0.0;
        [branch] if (apronFlatMask > 0.005)
        {
            float apronPatch = smoothstep(0.24, 0.78, 0.58 * Tone.At(P, 380.0, 214.0) + 0.42 * Tone.At(P, 95.0, 215.0));
            apronPatchMask = apronFlatMask * saturate(0.32 + 0.68 * apronPatch);
            float3 crustFineD = TRI_COLOR_M(TBareD, 0.75) * BARE_GAIN;
            float3 crustMidD = TRI_COLOR(TBareD, 3.5) * BARE_GAIN;
            float3 crustArm = TRI_COLOR_M(TBareA, 0.75);
            float3 crustFineN = N;
            float3 crustMidN = N;
            TRI_NORMAL_M(TBareN, 0.75, crustFineN)
            TRI_NORMAL(TBareN, 3.5, crustMidN)
            float3 crustWarm = lerp(crustMidD, crustFineD, 0.58) * float3(1.42, 0.96, 0.52) * duneMacroGentle;
            duneCol = lerp(duneCol, crustWarm, apronPatchMask * 0.40);
            apronGritN = normalize(lerp(crustMidN, crustFineN, 0.55));
            apronGritAO = clamp(lerp(0.54, 1.0, crustArm.r * 1.05), 0.54, 1.0);
            apronGritRough = clamp(lerp(0.70, 0.94, crustArm.g), 0.70, 0.94);
        }

        // Dramatic Utah / Monument Valley / Jedha stratified iron-oxide redrock cliffs & mesa walls:
        // deep burgundy-rust oxide crevices -> burnt terracotta sandstone -> warm red-ochre caprock ledges.
        float rockLumaD = clamp(dot(cRock, float3(0.30, 0.59, 0.11)) * 2.15, 0.16, 0.98);
        float3 bandDeepOxide  = float3(0.17, 0.036, 0.014);
        float3 bandTerracotta = float3(0.49, 0.122, 0.044);
        float3 bandOchreLedge = float3(0.72, 0.242, 0.092);
        float3 redStrata = strataBandVal < 0.5
            ? lerp(bandDeepOxide, bandTerracotta, strataBandVal * 2.0)
            : lerp(bandTerracotta, bandOchreLedge, (strataBandVal - 0.5) * 2.0);
        float redMacroVar = 0.78 + 0.42 * Tone.At(P, 6200.0, 86.0);
        float3 mesaCol = redStrata * lerp(0.50, 1.40, rockLumaD) * redMacroVar;

        // Warm wind-blown sand apron only right at the gentle foot where redrock cliffs meet golden sand.
        float dustApron = smoothstep(0.05, 0.28, mesa) * (1.0 - smoothstep(0.28, 0.62, mesa));
        bareCol = lerp(duneCol, mesaCol, mesa) * lerp(1.0, microGrit, saturate(mesa + regMask + apronPatchMask * 0.55 + 0.06));
        bareCol = lerp(bareCol, duneCol * 0.88 + mesaCol * 0.22, dustApron * 0.24);

        // Subtle silky wind-carved dune ripple normals + gravel perturbation on rocky corridors & close flat outpost aprons.
        float3 nReg = nCracked;
        [branch] if (regMask > 0.04 && Dist < 18000.0)
        {
            float3 nRegMid = N;
            TRI_NORMAL_M(TBareN, 8.5, nRegMid)
            nReg = normalize(lerp(nCracked, nRegMid, 0.42));
        }
        float3 duneNorm = normalize(lerp(nSand, nReg, regMask * 0.70) + (apronGritN - N) * (apronPatchMask * 0.52) + dWindFwd * ((sandMacroSwell - 0.5) * 0.06 * (1.0 - mesa) * (1.0 - regMask) * (1.0 - smoothstep(0.08, 0.22, slopeVal))));
        bareNorm = normalize(lerp(duneNorm, nRock, mesa));

        // Silky matte-satin desert sand roughness (~0.68..0.78 with subtle fine sunlit quartz grain sheen + apron crust ARM).
        float desertGrain = Tone.At(P, 28.0, 154.0);
        float sandSparkle = saturate(smoothstep(0.76, 0.97, Tone.At(P, 35.0, 87.0)) * 0.55 + sandGlint * 0.45)
                          * (1.0 - smoothstep(900.0, 5800.0, Dist)) * (1.0 - mesa) * (1.0 - regMask);
        float duneRough = clamp(lerp(0.78, 0.68, sandRippleCrest * 0.45 + duneCrest * 0.35 + desertGrain * 0.20) - sandSparkle * 0.05, 0.66, 0.79);
        duneRough = lerp(duneRough, apronGritRough, apronPatchMask * 0.58);
        float regRough = lerp(0.86, 0.92, 1.0 - desertGrain);
        float mesaRough = clamp(rockRough, 0.68, 0.90);
        bareRough = lerp(lerp(duneRough, regRough, regMask * 0.78), mesaRough, mesa) * invRoughScale;

        float desertWeight = 1.0;
        color = lerp(color, bareCol + float3(0.005, 0.004, 0.003), desertWeight);
        Rough = lerp(Rough, bareRough, desertWeight);
        Normal = normalize(lerp(Normal, bareNorm, desertWeight));
        AO = lerp(AO, lerp(1.0, rockAO, saturate(mesa + regMask * 0.25)) * lerp(1.0, apronGritAO, apronPatchMask * 0.65), desertWeight);
    }
    // BiomeMode 4: Volcanic (Cinder) — sharp fractured charcoal-obsidian basalt cleavage,
    // warm sulfur/ash dust pockets & blazing molten orange-gold magma veins & caldera lava pools!
    else if (BiomeMode > 3.5 && BiomeMode < 4.5)
    {
        float basFade32 = 1.0 - smoothstep(420000.0, 1400000.0, Dist);
        float basFade65 = 1.0 - smoothstep(45000.0, 180000.0, Dist);
        float basFade15 = 1.0 - smoothstep(7500.0, 26000.0, Dist);
        float basFade038 = 1.0 - smoothstep(1400.0, 5800.0, Dist);
        float3 basWarp = (float3(Tone.At(P, 12000.0, 165.0), Tone.At(P, 12000.0, 166.0), Tone.At(P, 12000.0, 167.0)) - 0.5) * 1600.0;
        float3 pBas = P + basWarp;

        float4 fB32 = Tone.AtGrad(pBas, 3200.0, 168.0);
        float sB32 = fB32.w * 2.0 - 1.0;
        float aB32 = sqrt(sB32 * sB32 + 0.009);
        float3 gB32 = (sB32 / aB32) * fB32.xyz;
        float basCrev = smoothstep(0.42, 0.12, saturate(fB32.w)) * 0.46 * basFade32;
        float basEdge = saturate(smoothstep(0.58, 0.88, saturate(fB32.w)) * 0.65 + smoothstep(0.55, 1.40, length(gB32)) * 0.45) * 0.48 * basFade32;

        float3 gB65 = float3(0.0, 0.0, 0.0);
        [branch] if (basFade65 > 0.005)
        {
            float4 fB65 = Tone.AtGrad(P + basWarp * 0.45, 650.0, 169.0);
            float sB65 = fB65.w * 2.0 - 1.0;
            float aB65 = sqrt(sB65 * sB65 + 0.009);
            gB65 = (sB65 / aB65) * fB65.xyz;
            basCrev += smoothstep(0.40, 0.12, saturate(fB65.w)) * 0.44 * basFade65;
            basEdge += saturate(smoothstep(0.60, 0.88, saturate(fB65.w)) * 0.60 + smoothstep(0.55, 1.40, length(gB65)) * 0.45) * 0.44 * basFade65;
        }
        float3 gB15 = float3(0.0, 0.0, 0.0);
        [branch] if (basFade15 > 0.005)
        {
            float4 fB15 = Tone.AtGrad(P + basWarp * 0.20, 150.0, 170.0);
            float sB15 = fB15.w * 2.0 - 1.0;
            float aB15 = sqrt(sB15 * sB15 + 0.010);
            gB15 = (sB15 / aB15) * fB15.xyz;
            basCrev += smoothstep(0.38, 0.12, saturate(fB15.w)) * 0.34 * basFade15;
            basEdge += smoothstep(0.55, 1.35, length(gB15)) * 0.32 * basFade15;
        }
        float3 gB038 = float3(0.0, 0.0, 0.0);
        [branch] if (basFade038 > 0.005)
        {
            float4 fB038 = Tone.AtGrad(P, 38.0, 171.0);
            float sB038 = fB038.w * 2.0 - 1.0;
            float aB038 = sqrt(sB038 * sB038 + 0.012);
            gB038 = (sB038 / aB038) * fB038.xyz;
            basCrev += smoothstep(0.36, 0.10, saturate(fB038.w)) * 0.24 * basFade038;
        }
        basCrev = saturate(basCrev);
        basEdge = saturate(basEdge);

        float3 rawBasG = gB32 * (0.58 * basFade32) + gB65 * (0.52 * basFade65) + gB15 * (0.38 * basFade15) + gB038 * (0.24 * basFade038);
        float3 tangBasG = rawBasG - N * dot(rawBasG, N);
        float basGLen = length(tangBasG);
        float3 basDeltaN = basGLen > 1e-4 ? tangBasG * (min(basGLen, 0.88) / basGLen) : float3(0.0, 0.0, 0.0);

        // Charcoal-obsidian fractured basalt base + crisp edge sheen.
        float3 basaltTex = lerp(lerp(cracked * BARE_GAIN, cRock * 1.45, saturate(flatStone * 0.72 + 0.28)), cRock * 1.65, basEdge * 0.45);
        float basaltLuma = dot(basaltTex, float3(0.30, 0.59, 0.11));
        float3 obsidianCol = lerp(float3(basaltLuma, basaltLuma, basaltLuma) * float3(0.24, 0.21, 0.23), basaltTex * float3(0.36, 0.24, 0.20), 0.36) * macroVar * microGrit;
        obsidianCol *= lerp(float3(1.0, 1.0, 1.0), float3(1.48, 1.32, 1.24), basEdge * 0.72);
        obsidianCol *= lerp(float3(1.0, 1.0, 1.0), float3(0.26, 0.24, 0.28), basCrev * 0.82);

        // UV2.y is height above datum in metres. The dryness field also
        // describes cold basalt on the upper slopes. It cannot set lava level.
        float poolDepth = LavaLevelM - UV2.y;
        float moltenLevel = smoothstep(-1.0, 4.0, poolDepth);
        float lavaPower = saturate(LavaGlow * 0.65);
        float3 lavaWarp = (float3(Tone.At(P, 3800.0, 172.0), Tone.At(P, 3800.0, 173.0), Tone.At(P, 3800.0, 174.0)) - 0.5) * 920.0;
        float crackA = abs(Tone.At(P + lavaWarp, 2100.0, 82.0) * 2.0 - 1.0);
        float crackB = abs(Tone.At(P + lavaWarp * 0.35, 420.0, 83.0) * 2.0 - 1.0);
        float crackNoise = crackA * 0.64 + crackB * 0.36;
        float calderaPool = moltenLevel * smoothstep(0.49, 0.82,
            finer.a + (Tone.At(P, 3600.0, 175.0) - 0.5) * 0.22)
            * (1.0 - smoothstep(0.008, 0.056, slopeVal));
        // A tube can vent higher up the slope. Keep these breaks narrow
        // and intermittent so the black sand remains visible between them.
        float ventBand = smoothstep(.024, .082, slopeVal);
        float vents = smoothstep(.52,.77,Tone.At(P, 16000.0, 176.0));
        float fissureMask = saturate(sheets * lerp(.15*vents, .34+.66*vents, ventBand)
                                 + .72*calderaPool);
        float veinWidth = .056 + .033 * ventBand + .092 * calderaPool;
        float coreWidth = .023 + .014 * ventBand + .043 * calderaPool;
        float crustMask = (1.0 - smoothstep(0.06, 0.26 + 0.08 * calderaPool, crackNoise)) * fissureMask;
        float vein = saturate((1.0 - smoothstep(0.014, veinWidth, crackNoise)) * fissureMask + calderaPool * smoothstep(0.45, 0.12, crackB) * 0.72) * lavaPower;
        float core = saturate((1.0 - smoothstep(0.004, coreWidth, crackNoise)) * fissureMask + calderaPool * smoothstep(0.24, 0.05, crackB) * 0.65) * lavaPower;
        float glowRim = smoothstep(veinWidth * 2.2, veinWidth * 0.7, crackNoise) * fissureMask * (1.0 - vein);

        // Warm sulfur & volcanic ash dust pockets settled inside gentle depressions & sheltered hollows.
        float ashNoise = 0.58 * Tone.At(P, 2800.0, 177.0) + 0.42 * Tone.At(P, 520.0, 178.0);
        float sulfurSpot = smoothstep(0.58, 0.88, Tone.At(P, 1400.0, 179.0));
        float ashPocket = saturate((1.0 - face * .92) * smoothstep(.32, .81, ashNoise + basCrev * .24)
            * (1.0 - saturate(sheets * .39 + vein * 2.0)));
        float3 ashCol = lerp(float3(0.11, 0.095, 0.080), float3(0.24, 0.18, 0.052), sulfurSpot * 0.68) * microGrit;

        bareCol = lerp(obsidianCol, ashCol, ashPocket * 0.72);
        bareCol *= 1. - saturate(sheets*.24 + crustMask*.61);
        bareCol += float3(.004,.0038,.0045)*sheets;
        bareCol += float3(0.18, 0.035, 0.006) * glowRim * lavaPower;

        float pulse = 0.68 + 0.64 * Tone.At(P, 520.0, 84.0);
        Emissive = (float3(30000.0, 4400.0, 260.0) * vein + float3(48000.0, 22000.0, 4000.0) * core) * pulse * max(LavaGlow * 0.55, 0.35);

        float obsidianRough = lerp(0.56, 0.34, saturate(basEdge * 0.55 + sheets * 0.45 + crustMask * 0.40));
        bareRough = lerp(lerp(obsidianRough, 0.91, ashPocket * 0.82), 0.24, saturate(vein * 1.2)) * invRoughScale;
        bareNorm = normalize(lerp(nCracked, nRock, saturate(flatStone * 0.65 + 0.35)) + basDeltaN * (1.0 - calderaPool * 0.72));
        float basaltAO = clamp(rockArm.r * 1.08, 0.32, 1.0) * lerp(1.0, 0.26, basCrev * 0.82);

        color = lerp(color, bareCol + float3(0.003, 0.003, 0.004), Bare);
        Rough = lerp(Rough, bareRough, Bare);
        Normal = normalize(lerp(Normal, bareNorm, Bare));
        AO = lerp(AO, basaltAO, Bare);
    }
    // BiomeMode 5: Ice Moon (Hale) when LavaGlow < 0.05, or Toxic / Sulfur when LavaGlow >= 0.05!
    else if (BiomeMode > 4.5)
    {
        float modeWeight = Bare;
        if (LavaGlow > 0.05)
        {
            float pool = sheets;
            bareCol = lerp(bareCol * float3(1.12, 1.05, 0.55), float3(0.06, 0.15, 0.05) * macroVar, pool * 0.75);
            bareRough = lerp(0.86, 0.26, pool);
            Emissive = float3(1500.0, 4400.0, 650.0) * pool * saturate(LavaGlow) * smoothstep(0.60, 0.92, Tone.At(P, 900.0, 89.0));
            modeWeight = max(Bare, 0.85);
        }
        else
        {
            // Hale (IceMoon): clean crystalline fractured glacial ice cleavage (48 m, 9.5 m, 1.8 m, 0.42 m),
            // luminous deep translucent glacier cyan-blue crevasses vs bright frost-white & icy powder-blue slopes,
            // and glassy glacial ice specular sheen (0.18..0.46) vs powdery wind-drifted snow hollows (0.78..0.90)!
            float iceFade48 = 1.0 - smoothstep(260000.0, 950000.0, Dist);
            float iceFade95 = 1.0 - smoothstep(28000.0, 110000.0, Dist);
            float iceFade18 = 1.0 - smoothstep(8500.0, 30000.0, Dist);
            float iceFade042 = 1.0 - smoothstep(1400.0, 6200.0, Dist);
            float iceDistCalm = lerp(1.0, 0.42, smoothstep(45000.0, 220000.0, Dist));

            // Tectonic angular shear warp (zero circular bubbles — pure sharp angular crystalline ice fractures).
            float3 iceWarp = (float3(Tone.At(P, 18000.0, 180.0), Tone.At(P, 18000.0, 181.0), Tone.At(P, 18000.0, 182.0)) - 0.5) * 2400.0;
            float3 pIce = P + iceWarp - windRight * (dot(P, windRight) * 0.24);

            float4 fI48 = Tone.AtGrad(pIce, 4800.0, 183.0);
            float sI48 = fI48.w * 2.0 - 1.0;
            float aI48 = sqrt(sI48 * sI48 + 0.008);
            float3 gI48 = (sI48 / aI48) * fI48.xyz;
            float iceCrev = smoothstep(0.42, 0.12, saturate(fI48.w)) * 0.34 * iceFade48;
            float iceRidge = saturate(smoothstep(0.56, 0.86, saturate(fI48.w)) * 0.68 + smoothstep(0.52, 1.38, length(gI48)) * 0.42) * 0.48 * iceFade48;

            float3 gI95 = float3(0.0, 0.0, 0.0);
            [branch] if (iceFade95 > 0.005)
            {
                float4 fI95 = Tone.AtGrad(P + iceWarp * 0.45, 950.0, 184.0);
                float sI95 = fI95.w * 2.0 - 1.0;
                float aI95 = sqrt(sI95 * sI95 + 0.008);
                gI95 = (sI95 / aI95) * fI95.xyz;
                iceCrev += smoothstep(0.40, 0.12, saturate(fI95.w)) * 0.28 * iceFade95;
                iceRidge += saturate(smoothstep(0.58, 0.88, saturate(fI95.w)) * 0.62 + smoothstep(0.52, 1.38, length(gI95)) * 0.45) * 0.44 * iceFade95;
            }
            float3 gI18 = float3(0.0, 0.0, 0.0);
            [branch] if (iceFade18 > 0.005)
            {
                float4 fI18 = Tone.AtGrad(P + iceWarp * 0.18, 180.0, 185.0);
                float sI18 = fI18.w * 2.0 - 1.0;
                float aI18 = sqrt(sI18 * sI18 + 0.010);
                gI18 = (sI18 / aI18) * fI18.xyz;
                iceCrev += smoothstep(0.38, 0.10, saturate(fI18.w)) * 0.26 * iceFade18;
                iceRidge += smoothstep(0.52, 1.35, length(gI18)) * 0.30 * iceFade18;
            }
            float3 gI042 = float3(0.0, 0.0, 0.0);
            [branch] if (iceFade042 > 0.005)
            {
                float4 fI042 = Tone.AtGrad(P, 42.0, 186.0);
                float sI042 = fI042.w * 2.0 - 1.0;
                float aI042 = sqrt(sI042 * sI042 + 0.012);
                gI042 = (sI042 / aI042) * fI042.xyz;
                iceCrev += smoothstep(0.36, 0.10, saturate(fI042.w)) * 0.20 * iceFade042;
            }
            iceCrev = saturate(iceCrev);
            iceRidge = saturate(iceRidge);

            float3 rawIceG = gI48 * (0.44 * iceFade48) + gI95 * (0.36 * iceFade95) + gI18 * (0.32 * iceFade18) + gI042 * (0.22 * iceFade042);
            float3 tangIceG = rawIceG - N * dot(rawIceG, N);
            float iceGLen = length(tangIceG);
            float3 iceDeltaN = iceGLen > 1e-4 ? tangIceG * (min(iceGLen, 0.64) / iceGLen) : float3(0.0, 0.0, 0.0);

            // Exposed glacial blue-ice facets vs powdery wind-drifted snow hollows.
            float iceSheet = sheets;
            float snowDriftNoise = 0.58 * Tone.At(P, 6200.0, 187.0) + 0.42 * Tone.At(P, 1100.0, 188.0);
            float snowHollow = saturate((1.0 - face * 1.10) * (1.0 - iceSheet * 0.68) * smoothstep(0.28, 0.74, snowDriftNoise) * (1.0 - iceCrev * 0.45));
            float iceFacetExposed = saturate(1.0 - snowHollow);

            float3 iceGrainTex = lerp(lerp(cRock * 1.55, cracked * BARE_GAIN * 1.35, 0.35), float3(0.68, 0.76, 0.84), 0.55);
            float iceLuma = clamp(dot(iceGrainTex, float3(0.30, 0.59, 0.11)) * 1.35, 0.52, 0.96);
            float iceMacroGentle = lerp(0.90, 1.10, saturate((macroVar - 0.74) / 0.52));
            float3 glacierIceBase = float3(iceLuma, iceLuma, iceLuma) * lerp(float3(0.84, 0.93, 1.04), float3(0.50, 0.76, 1.00), iceSheet * 0.62) * iceMacroGentle;
            // Luminous deep translucent glacier cyan-blue crevasses vs clean bright frost-white & icy powder-blue sunlit slopes!
            float3 deepCyanCrevasse = float3(0.12, 0.42, 0.74) * (0.84 + 0.32 * iceLuma);
            float3 sunlitIceRidge = float3(0.88, 0.95, 1.02) * (0.90 + 0.20 * iceLuma);
            float3 powderySnowCol = float3(0.86, 0.92, 0.99) * (0.92 + 0.16 * snowDriftNoise);

            bareCol = lerp(glacierIceBase, sunlitIceRidge, iceRidge * 0.72);
            bareCol = lerp(bareCol, deepCyanCrevasse, saturate(iceCrev * 0.54 * iceDistCalm + face * (1.0 - iceRidge) * 0.28));
            bareCol = lerp(bareCol, powderySnowCol, snowHollow * 0.88);

            float sparkle = smoothstep(0.76, 0.98, Tone.At(P, 45.0, 88.0)) * (1.0 - smoothstep(1500.0, 8000.0, Dist));
            float exposedIceRough = clamp(lerp(0.46, 0.18, saturate(iceSheet * 0.55 + iceRidge * 0.42 + sparkle * 0.35)), 0.18, 0.46);
            float snowHollowRough = clamp(lerp(0.90, 0.78, sparkle * 0.55 + snowDriftNoise * 0.25), 0.78, 0.90);
            bareRough = lerp(exposedIceRough, snowHollowRough, snowHollow) * invRoughScale;

            bareNorm = normalize(lerp(lerp(nRock, nSnow, 0.45 + snowHollow * 0.40), nSnow, 0.22) + iceDeltaN * lerp(0.32, 0.85, iceFacetExposed));
            float iceAO = lerp(1.0, 0.62, saturate(iceCrev * 0.56 * iceDistCalm + rockMicroCrack * face * 0.24));
            AO = lerp(AO, iceAO, modeWeight);
        }
        color = lerp(color, bareCol + float3(0.005, 0.005, 0.006), modeWeight);
        Rough = lerp(Rough, bareRough, modeWeight);
        Normal = normalize(lerp(Normal, bareNorm, modeWeight));
    }
    // BiomeMode 0 with Bare > 0: Moon (Pale) — multi-scale lunar regolith micro-crater pitting &
    // fractured lunar bedrock cleavage (38 m, 7.5 m, 1.4 m, 0.35 m), bright anorthosite ejecta streaks
    // vs dark basaltic mare mottling, crisp crater-rim facets & authentic matte mineral lunar dust (0.85..0.96)!
    else if (Bare > 0.01)
    {
        float lunFade38 = 1.0 - smoothstep(280000.0, 1100000.0, Dist);
        float lunFade75 = 1.0 - smoothstep(26000.0, 110000.0, Dist);
        float lunFade14 = 1.0 - smoothstep(7500.0, 26000.0, Dist);
        float lunFade035 = 1.0 - smoothstep(1200.0, 5200.0, Dist);
        float lunDistCalm = lerp(1.0, 0.52, smoothstep(45000.0, 220000.0, Dist));
        float3 lunWarp = (float3(Tone.At(P, 15000.0, 190.0), Tone.At(P, 15000.0, 191.0), Tone.At(P, 15000.0, 192.0)) - 0.5) * 1800.0;

        // 38 m & 7.5 m fractured lunar bedrock cleavage + crater-rim rock facets.
        float4 fL38 = Tone.AtGrad(P + lunWarp, 3800.0, 193.0);
        float sL38 = fL38.w * 2.0 - 1.0;
        float aL38 = sqrt(sL38 * sL38 + 0.010);
        float3 gL38 = (sL38 / aL38) * fL38.xyz;
        float lunCrev = smoothstep(0.42, 0.12, saturate(fL38.w)) * 0.28 * lunFade38;
        float lunFacet = saturate(smoothstep(0.56, 0.86, saturate(fL38.w)) * 0.65 + smoothstep(0.52, 1.38, length(gL38)) * 0.42) * 0.44 * lunFade38;

        float3 gL75 = float3(0.0, 0.0, 0.0);
        [branch] if (lunFade75 > 0.005)
        {
            float4 fL75 = Tone.AtGrad(P + lunWarp * 0.40, 750.0, 194.0);
            float sL75 = fL75.w * 2.0 - 1.0;
            float aL75 = sqrt(sL75 * sL75 + 0.010);
            gL75 = (sL75 / aL75) * fL75.xyz;
            lunCrev += smoothstep(0.40, 0.12, saturate(fL75.w)) * 0.26 * lunFade75;
            lunFacet += saturate(smoothstep(0.58, 0.88, saturate(fL75.w)) * 0.60 + smoothstep(0.52, 1.38, length(gL75)) * 0.44) * 0.40 * lunFade75;
        }
        // 1.4 m & 0.35 m lunar regolith micro-crater bowl pitting + stony dust grit.
        float3 gL14 = float3(0.0, 0.0, 0.0);
        float pitShadow = 0.0;
        [branch] if (lunFade14 > 0.005)
        {
            float4 fL14 = Tone.AtGrad(P, 140.0, 195.0);
            float pit14 = smoothstep(0.32, 0.05, fL14.w);
            gL14 = fL14.xyz * (0.45 + 1.15 * pit14);
            pitShadow += pit14 * 0.42 * lunFade14;
            lunCrev += smoothstep(0.36, 0.10, saturate(fL14.w)) * 0.24 * lunFade14;
        }
        float3 gL035 = float3(0.0, 0.0, 0.0);
        [branch] if (lunFade035 > 0.005)
        {
            float4 fL035 = Tone.AtGrad(P, 35.0, 196.0);
            float pit035 = smoothstep(0.30, 0.04, fL035.w);
            gL035 = fL035.xyz * (0.40 + 1.20 * pit035);
            pitShadow += pit035 * 0.32 * lunFade035;
        }
        lunCrev = saturate(lunCrev);
        lunFacet = saturate(lunFacet);
        pitShadow = saturate(pitShadow);

        float rockRimWeight = saturate(flatStone * 0.90 + face * 0.65);
        float3 rawLunG = gL38 * (lerp(0.24, 0.50, rockRimWeight) * lunFade38)
                       + gL75 * (lerp(0.24, 0.44, rockRimWeight) * lunFade75)
                       + gL14 * (0.30 * lunFade14)
                       + gL035 * (0.24 * lunFade035);
        float3 tangLunG = rawLunG - N * dot(rawLunG, N);
        float lunGLen = length(tangLunG);
        float3 lunDeltaN = lunGLen > 1e-4 ? tangLunG * (min(lunGLen, 0.58) / lunGLen) : float3(0.0, 0.0, 0.0);

        // Subtle bright powdered-anorthosite ejecta streaks vs dark basaltic mare regolith mottling.
        float3 rayCoord = P - windRight * (dot(P, windRight) * 0.72);
        float ejectaRay = smoothstep(0.56, 0.88, 0.60 * Tone.At(rayCoord, 22000.0, 197.0) + 0.40 * Tone.At(P, 4200.0, 198.0)) * (1.0 - sheets * 0.60);
        float mareMottle = 0.58 * Tone.At(P, 36000.0, 199.0) + 0.42 * Tone.At(P, 8500.0, 200.0);
        float mareDark = saturate(sheets * (0.68 + 0.48 * mareMottle));

        float3 lunarBase = bareCol * lerp(float3(1.12, 1.11, 1.10), float3(0.54, 0.56, 0.62), mareDark * 0.75);
        // Powdered bright highland anorthosite ejecta streaks & crisp sunlit crater-rim rock facets.
        lunarBase = lerp(lunarBase, lunarBase * float3(1.36, 1.35, 1.33) + float3(0.032, 0.032, 0.030), ejectaRay * 0.55);
        lunarBase *= lerp(1.0, 1.34, lunFacet * (0.45 + 0.55 * rockRimWeight));
        lunarBase *= lerp(1.0, 0.52, saturate(lunCrev * 0.62 * lunDistCalm + pitShadow * 0.52));

        bareNorm = normalize(lerp(lerp(nSand, nCracked, 0.58), nRock, rockRimWeight) + lunDeltaN);
        // Authentic matte mineral lunar dust (0.85..0.96: slightly crisper mineral facets on crater rock, ultra-matte regolith dust).
        float lunarRoughTarget = clamp(lerp(0.96, 0.85, saturate(rockRimWeight * 0.65 + lunFacet * 0.45 - ejectaRay * 0.25)), 0.85, 0.96);
        bareRough = lunarRoughTarget * invRoughScale;
        float lunarAO = clamp(rockArm.r * 1.10, 0.46, 1.0) * lerp(1.0, 0.50, saturate(lunCrev * 0.60 * lunDistCalm + pitShadow * 0.48));

        color = lerp(color, lunarBase + float3(0.004, 0.004, 0.005), Bare);
        Rough = lerp(Rough, bareRough, Bare);
        Normal = normalize(lerp(Normal, bareNorm, Bare));
        AO = lerp(AO, lunarAO, Bare);
    }
}
// Tier 2 Real-Lidar multi-layer PBR shading driven by TErosion (R=Flow, G=Talus, B=Wear, A=Strata).
// Samples real multi-scale scanned PBR textures (TBareD/N + TRockD/N) so erosion channels drive genuine
// scree/rubble fans, stratified ledges, wind-scoured caprock, wet pebble gullies, glacial blue ice & lava!
// Skipped cleanly at zero cost when TErosion is flat/zero or no erosion channel exceeds threshold.
[branch] if (hasActiveErosion)
{
    float eNoiseFine = 0.60 * Tone.At(P, 260.0, 201.0) + 0.40 * Tone.At(P, 68.0, 202.0);
    float eNoiseBroad = Tone.At(P, 1800.0, 203.0);

    // Multi-scale anti-tiled scanned gravel/rubble PBR albedo + normal (only sampled on worlds that consume it:
    // Desert/Volcanic/Alpine talus/wear/flow — skipped on Arden which uses real 2K TRockD/N/A directly!).
    float3 eScreeTex = cRock;
    float eScreeLuma = dot(eScreeTex, float3(0.30, 0.59, 0.11));
    float3 eScreeNorm = nRock;
    bool needScreeTex = (isDesertWorld > 0.5 || isVolcanicWorld > 0.5 || isAlpineWorld > 0.5)
                        && (eTalusW > 0.015 || eWearW > 0.015 || eFlowW > 0.015);
    [branch] if (needScreeTex)
    {
        float eDistMid = smoothstep(2200.0, 14000.0, Dist);
        float eDistFar = smoothstep(24000.0, 120000.0, Dist);
        float3 eBareNear = float3(0.0, 0.0, 0.0);
        float3 eBareMid = float3(0.0, 0.0, 0.0);
        [branch] if (eDistMid < 0.99 && eDistFar < 0.99) { eBareNear = TRI_COLOR(TBareD, 2.2); }
        [branch] if (eDistFar < 0.99) { eBareMid = TRI_COLOR_M(TBareD, 11.5); }
        float3 eBareFar = eBareMid;
        [branch] if (eDistFar > 0.01) { eBareFar = TRI_COLOR_F(TBareD, 64.0); }
        eScreeTex = lerp(lerp(eBareNear, eBareMid, eDistMid), eBareFar, eDistFar) * BARE_GAIN;
        eScreeLuma = dot(eScreeTex, float3(0.30, 0.59, 0.11));
        [branch] if (Dist < 32000.0 && (isDesertWorld > 0.5 || isVolcanicWorld > 0.5))
        {
            float3 eBNMid = N;
            TRI_NORMAL_M(TBareN, 11.5, eBNMid)
            float3 eBN = eBNMid;
            [branch] if (eDistMid < 0.98)
            {
                float3 eBNNear = N;
                TRI_NORMAL(TBareN, 2.2, eBNNear)
                eBN = lerp(eBNNear, eBNMid, eDistMid);
            }
            eScreeNorm = normalize(lerp(eBN, nRock, 0.35));
        }
    }

    // A (Strata): world-space dipped geological rock-bedding ledges, dark recessed shale seams, overhang normals & AO
    // (zero sin(eStrata*22) concentric ring blobs; energy-preserving so sunlit cliff walls NEVER clip white!).
    float strataBand = eStrataW * cliffGateE * (1.0 - wSnow * 0.78);
    if (strataBand > 0.004)
    {
        float sFoldWarp = 26.0 * Tone.At(P, 6200.0, 52.0) + 5.2 * Tone.At(P, 3800.0, 204.0) + 1.15 * Tone.At(P, 420.0, 205.0);
        float sCoord = UV2.y + dot(P, float3(0.0017, -0.0012, 0.0011)) + sFoldWarp;
        float sb1 = frac(sCoord / 13.5);
        float sb2 = frac(sCoord / 4.2);
        float sb3 = frac(sCoord / 1.15);
        float sMidFade = 1.0 - smoothstep(90000.0, 320000.0, Dist);
        float sFineFade = 1.0 - smoothstep(12000.0, 48000.0, Dist);
        // Hard resistant granite/quartz shelf vs narrow recessed dark shale/fracture seam at 3 geological scales.
        float seam1 = 1.0 - smoothstep(0.0, 0.14, sb1) + smoothstep(0.86, 1.0, sb1);
        float seam2 = (1.0 - smoothstep(0.0, 0.16, sb2) + smoothstep(0.84, 1.0, sb2)) * sMidFade;
        float seam3 = (1.0 - smoothstep(0.0, 0.18, sb3) + smoothstep(0.82, 1.0, sb3)) * sFineFade;
        float sSeam = saturate(seam1 * 0.78 + seam2 * 0.56 + seam3 * 0.36);
        float sShelf = saturate(smoothstep(0.22, 0.44, sb1) * (1.0 - smoothstep(0.68, 0.86, sb1)) * 0.55
                              + smoothstep(0.24, 0.48, sb2) * (1.0 - smoothstep(0.70, 0.86, sb2)) * 0.30 * sMidFade
                              + smoothstep(0.25, 0.50, sb3) * (1.0 - smoothstep(0.72, 0.88, sb3)) * 0.22 * sFineFade);
        float sMineral = saturate(0.55 * smoothstep(0.18, 0.78, sb1) + 0.30 * smoothstep(0.20, 0.80, sb2) + 0.15 * eNoiseFine);
        float3 sDarkCol = isDesertWorld > 0.5
            ? float3(0.38, 0.095, 0.038)
            : (isVolcanicWorld > 0.5 ? float3(0.08, 0.075, 0.085) : float3(0.48, 0.51, 0.58));
        float3 sLightCol = isDesertWorld > 0.5
            ? float3(1.14, 0.42, 0.17)
            : (isVolcanicWorld > 0.5
                ? float3(0.24, 0.22, 0.23)
                : (isAlpineWorld > 0.5 ? float3(1.12, 1.16, 1.24) : float3(1.12, 1.09, 1.03)));
        float3 strataTint = lerp(sDarkCol, sLightCol, saturate(sMineral * 0.55 + sShelf * 0.45));
        strataTint *= lerp(1.0, 0.60, sSeam * 0.85);
        float3 strataBase = (isVolcanicWorld > 0.5)
            ? max(color, float3(0.055, 0.050, 0.052))
            : (isDesertWorld > 0.5 ? max(color, float3(0.34, 0.095, 0.038)) : max(color, cRock * 0.85));
        color = lerp(color, strataBase * strataTint, strataBand * (isVolcanicWorld > 0.5 ? 0.55 : 0.80));
        // Sharp asymmetric overhang bedding ledge normals (catch-light on shelf top, undercut below seam).
        float ledgeN = (cos(sb1 * 6.2831853) * 0.44 + cos(sb2 * 6.2831853) * 0.38 * sMidFade + cos(sb3 * 6.2831853) * 0.34 * sFineFade);
        Normal = normalize(lerp(Normal, nRock, strataBand * 0.45) + up * (ledgeN * 0.54 * strataBand));
        Rough = lerp(Rough, lerp(0.62, 0.90, sSeam), strataBand * 0.72);
        AO *= lerp(1.0, 0.50, strataBand * saturate(sSeam * 0.88 + (1.0 - sShelf) * 0.20));
    }

    // G (Talus): loose angular fractured granite scree / rubble aprons spilling down cliff bases over alpine turf.
    float desertTalusGate = isDesertWorld > 0.5 ? smoothstep(0.03, 0.18, rockCover + eTalus * 0.40) : 1.0;
    float talusMask = eTalusW * (1.0 - wSnow * 0.78) * desertTalusGate;
    if (talusMask > 0.004)
    {
        float screeSlope = smoothstep(0.010, 0.068, slopeVal);
        float rubbleSpark = 0.78 + 0.44 * eNoiseFine;
        // Close-range real 2K scanned fractured stone rubble (1.35 m rotated triplanar TRockD/N/A — zero smooth blobs or cracked mud!).
        float screeNearFade = 1.0 - smoothstep(3200.0, 14000.0, Dist);
        float3 screeFineD = cRock;
        float3 screeFineA = rockArm;
        float3 screeFineN = nRock;
        [branch] if (screeNearFade > 0.005)
        {
            screeFineD = TRI_COLOR_M(TRockD, 1.35) * ROCK_GAIN;
            screeFineA = TRI_COLOR_M(TRockA, 1.35);
            TRI_NORMAL_M(TRockN, 1.35, screeFineN)
        }
        float screeLuma = dot(lerp(cRock, screeFineD, screeNearFade * 0.78), float3(0.30, 0.59, 0.11));
        float clastHueN = Tone.At(P, 110.0, 208.0);
        float3 clastMineral = lerp(float3(0.76, 0.82, 0.90), float3(1.14, 1.10, 1.02), clastHueN);
        float3 ardenGranScree = lerp(lerp(cRock, screeFineD, screeNearFade * 0.82) * float3(0.84, 0.88, 0.94),
                                     float3(screeLuma, screeLuma, screeLuma) * float3(0.92, 0.96, 1.02), 0.30)
            * clastMineral * lerp(0.68, 1.24, saturate(screeFineA.r * 1.15)) * (0.86 + 0.28 * eNoiseFine);
        float3 rockRef = max(cRock * 1.28, eScreeTex * 0.80);
        float3 screePbr = isDesertWorld > 0.5
            ? lerp(eScreeTex * float3(1.14, 0.56, 0.28), rockRef * float3(1.45, 0.68, 0.38), 0.35) * rubbleSpark
            : (isVolcanicWorld > 0.5
                ? lerp(eScreeTex * float3(0.22, 0.19, 0.18), float3(0.048, 0.042, 0.040), 0.32) * rubbleSpark
                : (isAlpineWorld > 0.5
                    ? lerp(float3(eScreeLuma, eScreeLuma, eScreeLuma) * float3(0.86, 0.94, 1.06), rockRef * float3(0.95, 1.02, 1.12), 0.42) * rubbleSpark
                    : ardenGranScree));
        // Crisp rocky edge breakup where loose angular talus fans spill directly over alpine meadow turf.
        float screeEdgeBreak = smoothstep(0.06, 0.54, eTalus + (eNoiseFine - 0.5) * 0.26);
        float talusStrength = talusMask * (isDesertWorld > 0.5 || isVolcanicWorld > 0.5 || isAlpineWorld > 0.5
            ? lerp(0.44, 0.88, screeSlope)
            : saturate(lerp(0.42, 0.94, screeSlope) * (0.68 + 0.32 * screeEdgeBreak)));
        color = lerp(color, screePbr, talusStrength);
        float3 talusTargetN = (isDesertWorld > 0.5 || isVolcanicWorld > 0.5) ? eScreeNorm : normalize(lerp(nRock, screeFineN, screeNearFade * 0.72));
        Normal = normalize(lerp(Normal, talusTargetN, talusStrength * 0.90 * (1.0 - wSnow * 0.75)));
        Rough = lerp(Rough, 0.95, talusStrength * 0.90);
        AO *= lerp(1.0, clamp(screeFineA.r * 0.95, 0.50, 0.92), talusStrength * 0.88);
    }

    // B (Wear): strips turf off convex wind-scoured Lidar ridge crests to expose crisp sun-bleached granite bedrock!
    if (eWearW > 0.004)
    {
        float ridgeSlope = smoothstep(0.018, 0.14, slopeVal);
        // Yield gently on sheer strata-dominated walls so dipped geological bedding stays razor-sharp!
        float strataYield = 1.0 - smoothstep(0.38, 0.78, eStrata - eWear * 0.15) * cliffGateE * 0.65;
        float ridgeExposed = eWearW * saturate(0.36 + 0.64 * ridgeSlope) * strataYield;
        float3 rockSpine = max(cRock * 1.38, eScreeTex * float3(1.06, 1.02, 0.98)) * (0.86 + 0.28 * eNoiseFine);
        float3 wearCol;
        float wearBlend;
        float wearRough;
        float wearCrackAO = 1.0;
        float3 wearNormTarget = nRock;
        if (isAlpineWorld > 0.5)
        {
            wearCol = lerp(rockSpine * float3(1.02, 1.10, 1.22), float3(0.82, 0.90, 0.98) * (0.90 + 0.20 * eNoiseFine), saturate(wSnow * 0.65 + 0.22));
            wearBlend = ridgeExposed * 0.74;
            wearRough = 0.32;
        }
        else if (isDesertWorld > 0.5)
        {
            float onMesa = saturate(max(smoothstep(0.05, 0.24, rockCover), smoothstep(0.045, 0.16, slopeVal)));
            float3 caprock = lerp(color * float3(1.14, 0.66, 0.42), float3(0.52, 0.145, 0.052) * (0.86 + 0.28 * eNoiseFine), 0.52);
            float3 duneEdge = color * float3(1.10, 1.02, 0.90);
            wearCol = lerp(duneEdge, caprock, onMesa);
            wearBlend = ridgeExposed * lerp(0.32, 0.62, onMesa);
            wearRough = lerp(0.68, 0.78, onMesa);
        }
        else if (isVolcanicWorld > 0.5)
        {
            wearCol = color * float3(1.16, 1.10, 1.08) + eScreeTex * float3(0.025, 0.022, 0.022) * (0.80 + 0.40 * eNoiseFine);
            wearBlend = ridgeExposed * 0.52;
            wearRough = 0.58;
        }
        else
        {
            // Real 2K scanned close-up granite (2.4 m TRockD/N/A): zero procedural squiggles, zero dots, zero chalky clamping!
            float wearNearFade = 1.0 - smoothstep(3800.0, 16000.0, Dist);
            float3 wearFineD = cRock;
            float3 wearFineA = rockArm;
            float3 wearFineN = nRock;
            [branch] if (wearNearFade > 0.005)
            {
                wearFineD = TRI_COLOR(TRockD, 2.4) * ROCK_GAIN;
                wearFineA = TRI_COLOR(TRockA, 2.4);
                TRI_NORMAL(TRockN, 2.4, wearFineN)
            }
            float3 granBase = lerp(cRock, wearFineD, wearNearFade * 0.76);
            float granLuma = dot(granBase, float3(0.30, 0.59, 0.11));
            // Bright sun-bleached silver-granite on wind-scoured ridges while scanned rock pores/fissures stay naturally crisp!
            float3 bleachedGranite = lerp(granBase * float3(1.42, 1.44, 1.48),
                                          float3(granLuma, granLuma, granLuma) * float3(1.52, 1.54, 1.58), 0.38)
                * lerp(0.76, 1.18, saturate(wearFineA.r * 1.12)) * (0.88 + 0.24 * eNoiseFine);
            float lichenMask = smoothstep(0.64, 0.90, 0.55 * Tone.At(P, 190.0, 212.0) + 0.45 * Tone.At(P, 48.0, 213.0))
                             * smoothstep(0.42, 0.82, upDot) * wearNearFade;
            float3 lichenCol = float3(0.27, 0.30, 0.19) * (0.84 + 0.32 * eNoiseFine);
            wearCol = lerp(bleachedGranite, lichenCol, lichenMask * 0.26);
            wearBlend = ridgeExposed * lerp(0.66, 0.94, saturate(wRock * 0.55 + cliffGateE * 0.65 + eWearW * 0.55));
            wearRough = lerp(clamp(lerp(0.54, 0.78, wearFineA.g), 0.50, 0.82), 0.88, lichenMask * 0.50);
            wearNormTarget = normalize(lerp(nRock, wearFineN, wearNearFade * 0.74));
            wearCrackAO = lerp(1.0, clamp(wearFineA.r * 1.05, 0.58, 1.0), wearBlend * 0.75);
        }
        color = lerp(color, wearCol, wearBlend);
        Normal = normalize(lerp(Normal, wearNormTarget, wearBlend * 0.84 * (1.0 - wSnow * 0.85)));
        Rough = lerp(Rough, wearRough, wearBlend * 0.76);
        AO *= wearCrackAO;
    }

    // R (Flow): crisp incised Lidar watershed channels — dark wet slate-cobble & mossy runoff gullies on Arden,
    // reddish-tan braided arroyo washes on Kharis, cerulean glacial ice chutes on Vesper, obsidian & lava on Cinder!
    if (eFlowW > 0.004)
    {
        float flowCore = smoothstep(0.30, 0.82, eFlow);
        if (isVolcanicWorld > 0.5)
        {
            float crustBreak = smoothstep(0.24, 0.76, 0.55 * Tone.At(P, 420.0, 206.0) + 0.45 * eNoiseFine);
            // The erosion map stores a drainage corridor. Expose heat
            // along a fractured centre seam, never across the whole wash.
            float joint = abs(Tone.At(P, 185.0, 207.0) + .18*(eNoiseFine-.5) - .5);
            float exposed = smoothstep(.58,.87,eFlow) * smoothstep(.38,.78,crustBreak)
                          * (.1+.9*smoothstep(.009,.05,slopeVal));
            float lavaCrack = exposed * (1.-smoothstep(.008,.069,joint));
            float lavaCore = exposed * (1.-smoothstep(.003,.021,joint)) * saturate(LavaGlow);
            float3 cooledObsidian = lerp(float3(0.012, 0.011, 0.015), eScreeTex * float3(0.055, 0.048, 0.052), 0.32);
            color = lerp(color, cooledObsidian, eFlowW * 0.84);
            color += float3(0.32, 0.055, 0.008) * lavaCrack * 0.80;
            float pulseF = 0.72 + 0.56 * eNoiseFine;
            Emissive += (float3(15000.0, 2100.0, 100.0) * lavaCrack + float3(34000.0, 10500.0, 950.0) * lavaCore)
                        * pulseF * max(LavaGlow * 0.55, 0.35);
            Normal = normalize(lerp(Normal, nRock, eFlowW * 0.45));
            Rough = lerp(Rough, 0.22, saturate(eFlowW * 0.65 + lavaCrack * 0.55));
            AO *= lerp(1.0, 0.52, eFlowW * (1.0 - lavaCrack));
        }
        else if (isAlpineWorld > 0.5)
        {
            float iceChan = smoothstep(0.14, 0.64, eFlow) * (0.65 + 0.35 * eNoiseBroad);
            float3 glacialBlue = lerp(float3(0.12, 0.38, 0.70), float3(0.46, 0.78, 0.98), saturate(0.45 * eNoiseFine + 0.55 * flowCore));
            color = lerp(color, glacialBlue, iceChan * 0.82);
            Normal = normalize(lerp(Normal, normalize(lerp(nSnow, nRock, 0.30)), iceChan * 0.55));
            Rough = lerp(Rough, lerp(0.28, 0.14, flowCore), iceChan * 0.88);
            AO *= lerp(1.0, 0.72, iceChan * (1.0 - flowCore * 0.5));
        }
        else if (isDesertWorld > 0.5)
        {
            float arroyo = smoothstep(0.14, 0.62, eFlow) * (1.0 - smoothstep(0.20, 0.46, slopeVal) * 0.38);
            float3 arroyoBed = lerp(eScreeTex * float3(0.76, 0.38, 0.19), float3(0.22, 0.11, 0.055) * (0.80 + 0.40 * eNoiseFine), 0.40 + 0.30 * flowCore);
            color = lerp(color, arroyoBed, arroyo * 0.78);
            Normal = normalize(lerp(Normal, eScreeNorm, arroyo * 0.58));
            Rough = lerp(Rough, lerp(0.74, 0.54, flowCore), arroyo * 0.65);
            AO *= lerp(1.0, 0.56, arroyo * (0.60 + 0.40 * flowCore));
        }
        else
        {
            // Exposed stone and moss follow the same drainage shape whether dry or flooded.
            float ardenFlow = smoothstep(0.14, 0.62, eFlow);
            float moistBed = ardenFlow * (1.0 - wSnow * 0.80);
            float steepGully = smoothstep(0.022, 0.11, slopeVal);
            float dryTalusBlock = smoothstep(0.24, 0.62, eTalus - eFlow * 0.45);
            float mossShoulder = moistBed * (1.0 - flowCore * 0.72) * (1.0 - dryTalusBlock * 0.88) * (0.55 + 0.45 * eNoiseBroad);
            float flowNearFade = 1.0 - smoothstep(3200.0, 14000.0, Dist);
            float3 wetFineD = cRock;
            float3 wetFineA = rockArm;
            float3 wetFineN = nRock;
            [branch] if (flowNearFade > 0.005)
            {
                wetFineD = TRI_COLOR_M(TRockD, 1.55) * ROCK_GAIN;
                wetFineA = TRI_COLOR_M(TRockA, 1.55);
                TRI_NORMAL_M(TRockN, 1.55, wetFineN)
            }
            float3 gullyMoss = Tone.Grass(P, 0.0) * float3(0.36, 0.90, 0.32) * BiomeTint.rgb * (0.82 + 0.36 * eNoiseFine);
            float3 bedTint = lerp(float3(.54,.60,.68),float3(.84,.88,.94),dryRunoff);
            float3 wetRockBase = lerp(cRock, wetFineD, flowNearFade * 0.78) * bedTint * lerp(0.76, 1.18, saturate(wetFineA.r * 1.1));
            float3 gullyCol = lerp(wetRockBase, gullyMoss, saturate(mossShoulder * 1.18) * (1.0 - steepGully * 0.38));
            float gullyOpacity = moistBed * lerp(0.58, 0.90, saturate(steepGully * 0.82 + flowCore * 0.80));
            color = lerp(color, gullyCol, gullyOpacity);
            // The film darkens and flattens the stone only where water persists.
            float wetCore = flowCore*(1.-dryRunoff);
            color *= lerp(1.0, 0.66, wetCore * moistBed * lerp(0.45, 0.85, steepGully));
            float3 wetNorm = normalize(lerp(normalize(lerp(nRock, wetFineN, flowNearFade * 0.72)), N, wetCore * 0.24));
            Normal = normalize(lerp(Normal, wetNorm, moistBed * lerp(0.46, 0.84, steepGully)));
            // Use the roughness of the same scanned rock in a dry channel.
            float bedRough = lerp(lerp(.22,.08,flowCore),wetFineA.g,dryRunoff);
            Rough = lerp(Rough, bedRough, moistBed * lerp(0.64, 0.96, saturate(steepGully + flowCore * 0.70)) * (1.0 - mossShoulder * 0.40));
            AO *= lerp(1.0, 0.56, moistBed * lerp(0.32, 0.84, saturate(steepGully * 0.65 + flowCore * 0.75)));
        }
    }
}
// At walking distances a thin layer of mobile sediment lies over the
// scanned bed. Project both through the same local frame as triplanar N.
// The 96 m patch origin stays separate even under UV rotation.
[branch] if (ScanProfile.x>.01 && Dist<16800.)
{
    float realDetail = (1.-smoothstep(5800.,16800.,Dist)) * (1.-.68*wetBand);
    float driftPatch = Tone.At(P,682.,264.);
    float rill = Tone.At(P,146.,265.);
    float bedrock = Tone.At(P,3148.,266.);
    float rut=saturate(tracks + .7*wayWeight);
    float driftField=.47*driftPatch+.34*rill+.19*bedrock;
    float lee=saturate(.48-.95*dot(N,windFwd));
    float onFlat=1.-smoothstep(.04,.205,slopeVal);
    float loose=smoothstep(.29,.69,driftField)*onFlat;
    if (isDesertWorld>.5)
    {
        // Sand arcs collect in the lee, cut through by a hard-packed track.
        loose=smoothstep(.185,.705,driftField+.185*(lee-.5)+.066)*onFlat*(1.-.79*rut);
    }
    else if (isAlpineWorld>.5 || (Bare>.01 && BiomeMode>4.5))
    {
        loose=saturate(wSnow*1.24)*(1.-.74*steepCliff);
    }
    else if (isOceanWorld>.5)
    {
        loose=saturate(wSand*1.34);
    }
    else if (isLivingWorld>.5)
    {
        loose*=saturate(wGrass*1.3)*(1.-.76*meadowEarthMask);
    }
    else if (isVolcanicWorld>.5)
    {
        realDetail*=1.-smoothstep(2.,22.,dot(Emissive,float3(.3,.59,.11)));
    }
    loose*=step(.01,LooseProfile.x);
    // Tangent-frame slope, not a second interpolated unit normal. This
    // keeps coarse undulation at the same time as fine sunlight response.
    float3 eye=Parameters.CameraVector;
    float3 sunward=ResolvedView.AtmosphereLightDirection[0].xyz;
    float proj=ParallaxAmount*smoothstep(.48,.86,w0d);
    float3 materialSlope=0.;
    float3 scanTint=0.;
    float4 response=0.;
    float3 optics=0.;
    float microShade=0.;
    float centreValue=0.;
    float grit=0.;
    // A wider reference mip in the actual scan cancels the photograph's
    // overall exposure without clamping pale sand and dark basalt to constants.
    #define SURVEY_LAYER(DIF, NOR, ARH, PROFILE, AUX, HAS_AUX, UD, DX, DY, AX, AY, WGT, UVADD) { \
        FFootprint look; \
        look.Trace(ARH,TGrassDSampler,UD,DX,DY,PROFILE,AX,AY,eye,sunward,N,proj,Dist,UVADD); \
        float3 grainCol=Texture2DSampleGrad(DIF,TGrassDSampler,look.uv,look.dxUV*.78,look.dyUV*.78).rgb; \
        float3 refCol=Texture2DSampleLevel(DIF,TGrassDSampler,look.uv,look.referenceMip).rgb; \
        float2 grainXY=Texture2DSampleGrad(NOR,TGrassDSampler,look.uv,look.dxUV*.78,look.dyUV*.78).rg; \
        float4 grainProps=Texture2DSampleGrad(ARH,TGrassDSampler,look.uv,look.dxUV,look.dyUV); \
        float3 luma=float3(.272,.598,.13); \
        float l=dot(grainCol,luma); \
        float ref=max(.012,dot(refCol,luma)); \
        scanTint+=WGT*clamp((grainCol+.012)/(refCol+.012),.24,2.1); \
        materialSlope+=WGT*look.Vector(grainXY,N); \
        response+=WGT*grainProps; \
        [branch] if (HAS_AUX>.5) { \
            float3 auxiliary=Texture2DSampleGrad(AUX,TGrassDSampler,look.uv,look.dxUV,look.dyUV).rgb; \
            optics+=WGT*(auxiliary-float3(.30,0.,.502)); \
        } \
        microShade+=WGT*look.horizon; \
        centreValue+=WGT*look.centre; \
        grit+=WGT*clamp((l-ref)/ref,-.74,1.05); \
    }
    [branch] if (loose < .999)
    {
        SURVEY_LAYER(TBiomeSurfD,TBiomeSurfN,TBiomeSurfORM,ScanProfile,TScanOptics,OpticalMaps.x,UV0d,g0xd,g0yd,scanU,scanV,(1.-loose),float2(0.,0.))
    }
    [branch] if (loose > .001)
    {
        SURVEY_LAYER(TLooseD,TLooseN,TLooseORM,LooseProfile,TLooseOptics,OpticalMaps.y,UVdm,gdxm,gdym,turnU,turnV,loose,float2(.32,.57))
    }
    #undef SURVEY_LAYER
    float trough = saturate((centreValue-response.a)*2.9);
    float peak = saturate((response.a-centreValue)*2.7);
    float compact = saturate((1.-response.r)*1.22);
    float cover = saturate(realDetail * lerp(.42,1.,smoothstep(.4,.84,w0d)));
    float snowCap = max(wSnow,saturate(isAlpineWorld*loose));
    float vitality = lerp(.84,1.26,max(isVolcanicWorld,max(isDesertWorld,snowCap)));
    float lightness = clamp(1.+grit*vitality+.19*peak-.15*trough-.44*compact,.22,2.07);
    // Independent specular scans are linear F0 / .08. The additional
    // bump channel only contains detail above the displaced wavelengths.
    SpecularLevel=clamp(SpecularLevel+cover*optics.x,.028,.88);
    float3 spectrum = lerp(lightness.xxx,scanTint,.21)*clamp(1.+.42*optics.z,.84,1.16);
    // Opaque snow and ice. Approximate light transport below the surface
    // as a cool tint in deep grains and softer cavity shading in sun.
    float through = saturate(optics.y * cover);
    float scatter = through*(.28+.72*saturate(dot(sunward,N)));
    spectrum *= lerp(1.,float3(.876,.979,1.066),through*(.31+.69*trough));
    microShade=lerp(microShade,1.,.46*scatter);
    pathGrain = lerp(float3(1.,1.,1.), spectrum*microShade, cover);
    color *= pathGrain;
    float3 secondary = Normal - N*dot(Normal,N);
    float3 grainNormal=normalize(N + materialSlope*lerp(1.21,1.53,snowCap) + .68*secondary);
    Normal=normalize(lerp(Normal,grainNormal,cover));
    float dryRough=clamp(response.g+.036*trough-.064*peak-.105*optics.z,.315,.954);
    Rough=lerp(Rough,dryRough,.63*cover*(1.-.82*coastalWetBand));
    AO*=lerp(1.,clamp(response.r*(1.-.36*trough),.18,1.),cover*.86*(1.-.29*scatter));
}
// A closed stand has a mat of decomposing needles under the brighter
// grass and fallen limbs. Recover the texture's original microcontrast
// here. The forest weight also contains river mud, so require real canopy.
float underTrees = smoothstep(.19,.86,Extra.y) * smoothstep(.045,.62,wForest);
underTrees *= 1. - saturate(wSnow + wSand + wRock + wetBand + .83*eFlowW);
underTrees *= 1. - smoothstep(6100.,15500.,Dist);
[branch] if (underTrees > .006 && isLivingWorld > .5 && BiomeMode < .5)
{
    float standGap = Tone.At(P,623.,91.);
    float pockets = Tone.At(P,89.,286.);
    float needleLuma = dot(cForest,float3(.27,.62,.11));
    float fibres = clamp(needleLuma / max(.024,.067*drift),.40,1.75);
    float mat = .46*standGap + .36*pockets + .18*saturate(.68*fibres);
    float moss = smoothstep(.51,.665,mat+.057*(1.-AO));
    float litter = smoothstep(.28,.624, .65*pockets + .35*(1.-standGap));
    float3 loam = lerp(float3(.029,.019,.012),float3(.078,.047,.022),litter);
    float3 mossPad = lerp(float3(.026,.037,.012),float3(.076,.094,.027),pockets);
    float3 bedCol = lerp(loam,mossPad,moss);
    float3 crumb = clamp(cForest / max(.023,needleLuma),.43,1.55);
    float trough = .67 + .33 * smoothstep(.28,.94,AO);
    float3 bed = bedCol * lerp(1.,fibres,.76) * lerp(1.,crumb,.27) * trough;
    float3 barkLight = color * lerp(float3(.61,.49,.37),float3(.53,.63,.39),moss);
    // Preserve the scan relief below needle litter. Use the broader
    // forest texture for tint only at the closest camera distances.
    float canopyFar=smoothstep(780.,2880.,Dist);
    color = lerp(color,lerp(barkLight,bed,lerp(.19,.57,canopyFar)),underTrees);
    Normal = normalize(lerp(Normal, nForest, underTrees * .26*canopyFar));
    Rough = lerp(Rough,.81+.13*moss,underTrees*.61);
    AO *= 1.-underTrees*.14*(1.-saturate(fibres*.83));
    // Needle mats give way to cushions in damp hollows. The two scans
    // share a world-space mask and consistent relief across patch seams.
    float closeCover = WoodlandStrength*underTrees*(1.-smoothstep(1320.,5420.,Dist));
    [branch] if (closeCover > .008)
    {
        float4 pad = Tone.AtGrad(P,43.,307.);
        float damp = saturate((1.-Extra.x)*.37 + .27*SurfaceWater.x + .26*(1.-AO));
        FFootprint mossHit;
        mossHit.Trace(TMossA,TGrassDSampler,UV0d,g0xd,g0yd,float3(2.,.0085495,.498039),
            scanU,scanV,Parameters.CameraVector,ResolvedView.AtmosphereLightDirection[0].xyz,
            N,ParallaxAmount,Dist,float2(0.,0.));
        float3 felt=Texture2DSampleGrad(TMossD,TGrassDSampler,mossHit.uv,mossHit.dxUV,mossHit.dyUV).rgb*mossHit.horizon;
        float4 grainMap=Texture2DSampleGrad(TMossA,TGrassDSampler,mossHit.uv,mossHit.dxUV,mossHit.dyUV);
        float2 bladeN=Texture2DSampleGrad(TMossN,TGrassDSampler,mossHit.uv,mossHit.dxUV,mossHit.dyUV).rg;
        float3 mossN=N+mossHit.Vector(bladeN,N);
        float mossRelief=clamp(.98+.53*(grainMap.a-.498039),.71,1.23);
        float mineral = smoothstep(.34,.69, .49*standGap+.29*pockets+.22*pad.w);
        float spread = .38*pad.w + .37*pockets + .25*standGap;
        float rootShade = smoothstep(.1,.84,grainMap.r);
        float feltLuma = dot(felt,float3(.24,.68,.08));
        float tuft = saturate(6.4*feltLuma);
        float bedMask = smoothstep(.493,.626, spread+.14*damp+.155*(tuft-.38)+.108*(rootShade-.53));
        float3 tuftColor = felt * float3(.845,1.32,2.06) + feltLuma*float3(.064,.124,.235);
        tuftColor = lerp(tuftColor, feltLuma*float3(.68,1.02,.35), .25);
        tuftColor *= (.73+.43*mineral)*(.52+.48*rootShade)*mossRelief;
        tuftColor=lerp(tuftColor,tuftColor*float3(.94,.74,.58),.38+.48*mineral);
        float3 needles = color*(.72+.49*mineral) * (.77+.36*fibres);
        float3 top = lerp(needles,tuftColor,bedMask);
        float relief = bedMask*(1.-.39*bedMask);
        float3 slope = pad.xyz - dot(pad.xyz,N)*N;
        float3 feltNormal = normalize(N + (mossN-N)*.91 - slope*.19*relief);
        color = lerp(color,top,closeCover*.91);
        Normal = normalize(lerp(Normal,feltNormal,closeCover*bedMask*.92));
        Rough = lerp(Rough,clamp(grainMap.g,.69,.93),bedMask*closeCover);
        AO *= 1.-closeCover*bedMask*(.46*(1.-rootShade)+.07*(1.-tuft));
    }
}
Rough = saturate(Rough * RoughnessScale);

} // Exposed rock, soil, vegetation and weathering
// Bars of scanned rounded stones, graded from shingle to pebbles.
// Signed height keeps the wet meniscus in the water's frame. Material,
// bent normal and occlusion all switch scales at the very same cells.
[branch] if (freshBed>.001 && Dist<13600.)
{
    float gravelNoise = Tone.At(P,179.,423.);
    float washNoise = Tone.At(P,37.,441.);
    float sorted = smoothstep(.45,.59,.58*bankNoise45+.42*gravelNoise-.052*bankHeightM);
    float grain = smoothstep(.25,.65,.64*washNoise+.36*bankNoise12);
    float stones = freshBed*(1.-smoothstep(5600.,13600.,Dist))*(1.-smoothstep(.07,.31,slopeVal));
    float wetStone = 1.-smoothstep(.03,.47,bankHeightM+.079*(1.-grain));
    float bar = smoothstep(.13,.51,.39*bankNoise12+.36*gravelNoise+.25*grain);
    float silt = smoothstep(.2,.45,bankHeightM) * smoothstep(.47,.73,bankNoise45);
    stones *= (.48+.52*bar) * (1.-.63*silt) * (1.-.29*riverMossMask);
    stones = lerp(stones,1.,wetMineral);
    float3 pebble=0., rockSlope=0.;
    float4 orm=0.;
    float stoneShade=0.;
    // Both grades use the registered colour, normal, occlusion, roughness
    // and height from the same scan. Keep the height-to-width ratio as
    // the river sorts the smaller cobbles into separate bars.
    #define RIVER_STONE(PLANE,GX,GY,UX,VX,SPAN,WEIGHT) { \
        FFootprint hit; \
        hit.Trace(TPebbleA,TGrassDSampler,PLANE,GX,GY,float3(SPAN,.033*(SPAN),.46160), \
                  UX,VX,Parameters.CameraVector,ResolvedView.AtmosphereLightDirection[0].xyz, \
                  N,ParallaxAmount,Dist,float2(0.,0.)); \
        float2 slopeXY=Texture2DSampleGrad(TPebbleN,TGrassDSampler,hit.uv,hit.dxUV,hit.dyUV).rg; \
        rockSlope+=(WEIGHT)*hit.Vector(slopeXY,N); \
        orm+=(WEIGHT)*Texture2DSampleGrad(TPebbleA,TGrassDSampler,hit.uv,hit.dxUV,hit.dyUV); \
        pebble+=(WEIGHT)*Texture2DSampleGrad(TPebbleD,TGrassDSampler,hit.uv,hit.dxUV,hit.dyUV).rgb; \
        stoneShade+=(WEIGHT)*hit.horizon; \
    }
    [branch] if (sorted<1.)
    {
        RIVER_STONE(UV0d,g0xd,g0yd,scanU,scanV,PEBBLE_M,(1.-sorted)*(1.-secBlend))
        [branch] if (secBlend>0.)
        {
            RIVER_STONE(UV0s,g0xs,g0ys,minorU,minorV,PEBBLE_M,(1.-sorted)*secBlend)
        }
    }
    [branch] if (sorted>0.)
    {
        RIVER_STONE(UVdm,gdxm,gdym,turnU,turnV,.75,sorted*(1.-secBlend))
        [branch] if (secBlend>0.)
        {
            float3 u2=rot37[0][0]*minorU+rot37[0][1]*minorV;
            float3 v2=rot37[1][0]*minorU+rot37[1][1]*minorV;
            RIVER_STONE(UVsm,gsxm,gsym,u2,v2,.75,sorted*secBlend)
        }
    }
    #undef RIVER_STONE
    pebble*=PEBBLE_GAIN*stoneShade;
    // Eliminate the uniform grey film where crowns stand above the water.
    float rise=(orm.a-.46160)*lerp(.0495,.02475,sorted);
    wetStone=1.-smoothstep(.015,.227,bankHeightM+rise+.067*(1.-grain));
    float groove=1.-smoothstep(.23,.43,orm.a);
    float occlusion = clamp(orm.r*1.04-.18*groove,.17,1.);
    float lightness = dot(pebble,float3(.26,.64,.10));
    float3 slate = lerp(pebble,lightness*float3(.88,.96,1.056),.29+.16*wetStone);
    // The water pass supplies extinction. Only darken the mineral film.
    slate *= (.72+.39*occlusion)*(.82+.29*bankNoise12)*(1.-.36*wetStone);
    // Silt accumulates in the hollows of the smaller gravel, keeping
    // the wet stones and their normals registered to a single texture.
    float fines = wetMineral * smoothstep(.35,.78,.67*bankNoise45+.33*(1.-grain))
                * (1.-smoothstep(.45,.92,occlusion));
    slate = lerp(slate,float3(.093,.073,.047)*(.6+.75*occlusion),.72*fines);
    color = lerp(color,slate,stones);
    float3 pebbleN = normalize(N+rockSlope*(1.02-.42*fines));
    Normal = normalize(lerp(Normal,pebbleN,stones));
    Rough = lerp(Rough,lerp(clamp(orm.g,.49,.92),.17+.23*orm.g,wetStone),stones);
    AO *= lerp(1.,occlusion*stoneShade,stones*.87);
}
// Rain sinks into leaf litter and sand. Neither puddles nor
// windblown snow can collect beneath a running stream.
[branch] if (max(SurfaceWater.x, SurfaceWater.y) > .003 && Dist < 370000. && isLivingWorld > .5 && wetMineral < .99999)
{
    float nearWeather = (1.-wetMineral)*(1. - smoothstep(125000., 370000., Dist));
    float patch = Tone.At(P, 390., 13.)*.71 + Tone.At(P, 68., 52.)*.29;
    float hollow = saturate(.92*patch + .22*eFlowW + .49*(1.-AO) - .15*eWear);
    float exposed = smoothstep(.28, .97, upDot);
    float level = smoothstep(.973, .999, upDot);
    float film = SurfaceWater.x * nearWeather * (.58 + .42*exposed) * (.7 + .30*hollow);
    float puddle = level * smoothstep(.63, .81, hollow + .12*film) * film;
    float porous = saturate(.67*wGrass + .78*wForest + .51*wSand + .87*wSnow);
    puddle *= 1.-porous;
    color *= lerp(float3(1.,1.,1.), float3(.59,.635,.666), film * (1.-.65*wSnow));
    Rough = lerp(Rough, min(Rough, .238+.31*porous), film);
    Rough = lerp(Rough, .104, puddle);
    Normal = normalize(lerp(Normal, N, .20*film + .74*puddle));
    float dusting = SurfaceWater.y * nearWeather * exposed * (1.-.64*wSnow)
                  * smoothstep(.32,.76,hollow + .27*SurfaceWater.y);
    color = lerp(color, float3(.562,.647,.731) * (.67+.34*patch), dusting*.69);
    Rough = lerp(Rough, .74, dusting);
}

// Match the distant land response across the last band of visible foliage.
float fromSpace = smoothstep(5.5e6, 3.8e7, Dist);
color *= lerp(float3(1.,1.,1.), float3(1.22,1.16,1.12), fromSpace);
color = lerp(lerp(color, terrainFar, survey),canopyColour,canopyBlend);
Normal = normalize(lerp(Normal - grassyNormal*wGrass, surveyNormal, survey));
AO = lerp(lerp(AO, reliefAO, survey),canopyShade,canopyBlend);
Rough = lerp(lerp(Rough, surveyRoughness, survey),leafOptics.x,litLeaves);
SpecularLevel = lerp(SpecularLevel,leafOptics.y,litLeaves);
// Preserve the local material grain right up to a boot.
color = lerp(color, wayTone * lerp(.89+.16*saturate(color.g*3.),1.,survey) * pathGrain, wayWeight);
Rough = lerp(Rough,.76,tracks);
Normal = normalize(lerp(Normal,N,.13*tracks+.17*polish) + rutSlope);
Rough = saturate(Rough-.107*polish+.054*raisedLip);
AO *= 1.-.15*polish;

// Optional Tier 2 TErosion diagnostic heatmap overlay (Tier2DebugMask = 0.0 by default -> skipped cleanly).
// Color legend: Red = Strata (A), Green = Talus (G), Blue = Flow/Wet Gully (R), Yellow = Ridge Wear (B).
// ACES-calibrated saturated albedo (<= 0.42) + gentle shadow lift so sunlit slopes NEVER wash to white!
[branch] if (Tier2DebugMask > 0.004)
{
    float dm = saturate(Tier2DebugMask);
    float mStrata = pow(smoothstep(0.06, 0.76, erosionRaw.a), 1.15);
    float mTalus  = pow(smoothstep(0.06, 0.76, erosionRaw.g), 1.15);
    float mFlow   = pow(smoothstep(0.06, 0.76, erosionRaw.r), 1.15);
    float mWear   = pow(smoothstep(0.06, 0.76, erosionRaw.b), 1.15);
    float baseLuma = dot(color, float3(0.30, 0.59, 0.11));
    float3 reliefBase = float3(baseLuma, baseLuma, baseLuma) * 0.24 + float3(0.025, 0.028, 0.032);
    // Winner-sharpened channel blending so dominant geology reads vividly without desaturating to pastel white!
    float wStr = mStrata * mStrata;
    float wTal = mTalus * mTalus;
    float wFlw = mFlow * mFlow;
    float wWr  = mWear * mWear;
    float wSum = wStr + wTal + wFlw + wWr;
    float3 cStr = float3(0.56, 0.02, 0.02);
    float3 cTal = float3(0.02, 0.44, 0.05);
    float3 cFlw = float3(0.02, 0.16, 0.62);
    float3 cWr  = float3(0.58, 0.42, 0.02);
    float3 mixHue = wSum > 0.0005
        ? (cStr * wStr + cTal * wTal + cFlw * wFlw + cWr * wWr) / wSum
        : float3(0.0, 0.0, 0.0);
    float heatAlpha = saturate(max(max(mStrata, mTalus), max(mFlow, mWear)) * 1.18);
    float3 debugCol = lerp(reliefBase, mixHue * (0.68 + 0.32 * saturate(baseLuma * 2.0 + 0.30)), heatAlpha * 0.92);
    color = lerp(color, debugCol, dm);
    Emissive = lerp(Emissive, mixHue * heatAlpha * 460.0, dm);
    Rough = lerp(Rough, 0.92, dm);
    AO = lerp(AO, 0.94, dm);
}
return color;
"""

# Dryness comes from the instance's climate sample. Small variations in colour
# and leaf age are continuous across adjoining patches, independent of the view.
GRASS_VERT_TONE_CODE = TONE_STRUCT_HLSL + r"""
float3 P = Tone.TileF3(WP);
float patch = Tone.At(P, 4200., 17.) - .5;
float clump = Rand - .5;
float age = saturate(Dry + .24 * patch + .16 * clump);
float value = 1. + .12 * clump + .15 * patch;
return float4(value * (1. + .07 * patch), value, value * (1. - .08 * patch), age);
"""

GRASS_PIXEL_CODE = r"""
float tip = saturate(VC.r);
float age = saturate(ToneAge.a + .06 * (tip - .5));
float3 base = lerp(Live, Straw, age) * ToneAge.rgb;
// Keep the photographed variation. Only attenuate light passing through
// the buried root, where overlapping blades prevent transmission.
Subsurface = base * lerp(.14, .52, smoothstep(.04, .72, tip));
return base;
"""

# Wind: travelling rolling gust waves sweep visibly across open valleys, paired with faster
# local blade-tip flutter and a natural downward bending arc. "Up" is from the planet's centre.
GRASS_WIND_CODE = r"""
float3 up = normalize(WP + float3(0.0, 0.0, 1e-5));
float3 along = normalize(cross(up, float3(0.31, 0.52, 0.80)));
float3 across = normalize(cross(up, along));
float gustCoord = dot(WP, along) * 0.0028 + dot(WP, across) * 0.0009;
float gustWave = sin(Time * 1.45 - gustCoord);
float gustEnvelope = 0.55 + 0.45 * sin(Time * 0.55 - dot(WP, along) * 0.0011 + dot(WP, across) * 0.0016);
float bend = (0.35 + 0.65 * gustWave) * gustEnvelope;
float flutterPhase = dot(WP, float3(0.011, 0.009, 0.007));
float flutter = sin(Time * 3.8 + flutterPhase) * 0.32 + sin(Time * 6.2 - flutterPhase * 1.4) * 0.15;
float tip = VC.r * VC.r;
float3 offset = along * ((bend * 5.2 + flutter * 1.8) * tip)
              + across * ((sin(Time * 2.1 + gustCoord * 1.3) * 1.1 + flutter * 0.7) * tip);
offset -= up * (saturate(abs(bend)) * tip * 1.1);
return offset;
"""

# Screen-door fade: each pixel is kept or dropped by comparing the fade amount with a pattern
# over the screen. The pattern changes every frame, so the anti-aliasing, which averages frames,
# turns it into a smooth dissolve instead of visible dots.
FADE_CODE = r"""
float pattern = InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8);
return Fade > pattern ? 1.0 : 0.0;
"""


def vec(values):
    return ", ".join(f"{v:.5f}" for v in values)


def fill(code):
    """Substitutes the shared constants into a block of shader code."""
    code = code.replace("GRASS_TARGET", vec(GRASS_TARGET)).replace("CANOPY_COLOR", vec(CANOPY_COLOR))
    code = code.replace("TILE_CM", f"{TILE_CM:.1f}")
    code = code.replace("TREE_FADE_START", f"{TREE_FADE_START_M * 100.0:.1f}")
    code = code.replace("CANOPY_START", f"{CANOPY_START_M * 100.0:.1f}")
    return code.replace("TREE_FADE_END", f"{TREE_FADE_END_M * 100.0:.1f}")


# --- small helpers ------------------------------------------------------------------------

def connect(source, pin, target, input_name):
    # Unreal returns False instead of raising when a pin name is wrong.
    if not EDIT.connect_material_expressions(source, pin, target, input_name):
        raise RuntimeError(f"could not connect '{pin}' to '{input_name}'")


def connect_property(node, pin, prop):
    if not EDIT.connect_material_property(node, pin, prop):
        raise RuntimeError(f"could not connect '{pin}' to {prop}")


def material_asset(folder, name, fresh=False):
    """A material to build into: the existing one emptied (so meshes keep pointing at it), or a new one.

    fresh deletes the existing one first. Emptying leaves special output nodes (water, cloud
    lighting) behind, and a material may hold only one of each; use it for materials that have
    those and that no mesh refers to.
    """
    path = f"{folder}/{name}"
    if fresh and ASSETS.does_asset_exist(path):
        ASSETS.delete_asset(path)
        # Until the deleted one is swept from memory its name is still taken.
        unreal.SystemLibrary.collect_garbage()
    if ASSETS.does_asset_exist(path):
        material = ASSETS.load_asset(path)
        EDIT.delete_all_material_expressions(material)
    else:
        material = TOOLS.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    if material is None:
        raise RuntimeError(f"could not create {path}")
    return material, path


def finish(material, path):
    EDIT.recompile_material(material)
    if not ASSETS.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError(f"could not save {path}")
    return material


def expr(material, kind, x, y):
    return EDIT.create_material_expression(material, kind, x, y)


def constant(material, value, y):
    node = expr(material, unreal.MaterialExpressionConstant, -400, y)
    node.set_editor_property("r", value)
    return node


def color_node(material, rgb, y):
    node = expr(material, unreal.MaterialExpressionConstant3Vector, -400, y)
    node.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return node


def custom_node(material, code, output_type, sources, x, y, extra_outputs=()):
    node = expr(material, unreal.MaterialExpressionCustom, x, y)
    inputs = []
    for name, _, _ in sources:
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    node.set_editor_property("inputs", inputs)
    outputs = []
    for name, kind in extra_outputs:
        entry = unreal.CustomOutput()
        entry.set_editor_property("output_name", name)
        entry.set_editor_property("output_type", kind)
        outputs.append(entry)
    if outputs:
        node.set_editor_property("additional_outputs", outputs)
    node.set_editor_property("output_type", output_type)
    node.set_editor_property("code", fill(code))
    for name, source, pin in sources:
        connect(source, pin, node, name)
    return node


def texture_sample(material, texture, kind, y):
    node = expr(material, unreal.MaterialExpressionTextureSample, -700, y)
    node.set_editor_property("texture", texture)
    node.set_editor_property("sampler_type", {
        "color": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
        "normal": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL,
        "gray": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS,  # must match how import_texture compresses masks
        "data": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS,
    }[kind])
    return node


def distance_fade(material, y):
    """1 near the camera, dissolving to 0 across the instanced component's cull range."""
    fade = expr(material, unreal.MaterialExpressionPerInstanceFadeAmount, -900, y)
    return custom_node(material, FADE_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT1, [("Fade", fade, "")], -600, y)


def import_texture(file_path, folder, name, kind):
    """kind: 'color', 'normal' (DirectX convention), 'normal_gl' (OpenGL, flipped on import), 'gray'
    (a cut-out mask) or 'data' (roughness, metalness and the like: numbers, not colours)."""
    if not os.path.exists(file_path):
        existing = ASSETS.load_asset(f"{folder}/{name}") if ASSETS.does_asset_exist(f"{folder}/{name}") else None
        if existing is not None:
            unreal.log(f"[content] reusing existing texture {folder}/{name} (source absent: {file_path})")
            return existing
        raise RuntimeError(f"missing source texture {file_path}; run Tools/assets/fetch_polyhaven.py")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", file_path)
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    TOOLS.import_asset_tasks([task])
    texture = ASSETS.load_asset(f"{folder}/{name}")
    if texture is None:
        raise RuntimeError(f"import of {file_path} produced no texture")
    if kind in ("normal", "normal_gl"):
        texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        texture.set_editor_property("srgb", False)
        texture.set_editor_property("flip_green_channel", kind == "normal_gl")
    elif kind == "gray":
        texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        texture.set_editor_property("srgb", False)
        # Cut-out masks: keep thin blades and leaves from vanishing in the smaller copies of the
        # texture that are used at a distance.
        texture.set_editor_property("do_scale_mips_for_alpha_coverage", True)
        texture.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(CLIP, 0.0, 0.0, 0.0))
    elif kind == "vector":
        # Preserve signed coordinates exactly. Block compression creates
        # stair steps in the apparent direction of a shallow wheel mark.
        compression = unreal.TextureCompressionSettings
        vector = next(getattr(compression, key) for key in dir(compression)
                      if key.lower().replace("_", "") == "tcvectordisplacementmap")
        texture.set_editor_property("compression_settings", vector)
        texture.set_editor_property("srgb", False)
    elif kind == "data":
        texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        texture.set_editor_property("srgb", False)
    else:
        texture.set_editor_property("srgb", True)
        if folder.startswith("/Game/Planet/Ground") or folder.startswith("/Game/Space"):
            texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SHARPEN2)
    # Some of these are sampled from Custom nodes, which cannot read virtual textures or report
    # UV densities to UE5's texture streamer (causing blurry low-mip ground/sky captures).
    texture.set_editor_property("virtual_texture_streaming", False)
    if folder.startswith("/Game/Planet/Ground") or folder.startswith("/Game/Space"):
        texture.set_editor_property("never_stream", True)
        texture.set_editor_property("lod_bias", 0)
        texture.set_editor_property("max_texture_size", 0)
        texture.set_editor_property("filter", unreal.TextureFilter.TF_DEFAULT)
    ASSETS.save_asset(f"{folder}/{name}", only_if_is_dirty=False)
    return texture


def write_png(path, width, height, rgba):
    """A plain 8-bit RGBA PNG, written only if it is not there already."""
    if os.path.exists(path):
        return
    import struct
    import zlib

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    rows = b"".join(b"\x00" + rgba[y * width * 4:(y + 1) * width * 4] for y in range(height))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def import_mesh(file_path, folder):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", file_path)
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    TOOLS.import_asset_tasks([task])
    for path in task.get_editor_property("imported_object_paths"):
        asset = ASSETS.load_asset(path)
        if isinstance(asset, unreal.StaticMesh):
            return asset
    raise RuntimeError(f"import of {file_path} produced no static mesh")


def exact_fallback(mesh):
    """Unreal turns Nanite on for imported meshes. Where Nanite cannot run (this project's Mac,
    low-end machines) it draws a "fallback" copy instead, which by default is a simplified one:
    round things come out faceted and foliage loses leaves. This makes the fallback the mesh
    itself, so those machines draw what was authored and Nanite machines still use Nanite.
    Returns whether anything had to change."""
    settings = mesh.get_editor_property("nanite_settings")
    if (settings.get_editor_property("fallback_target") == unreal.NaniteFallbackTarget.PERCENT_TRIANGLES
            and settings.get_editor_property("fallback_percent_triangles") >= 1.0):
        return False
    settings.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
    settings.set_editor_property("fallback_percent_triangles", 1.0)
    settings.set_editor_property("fallback_relative_error", 0.0)
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(mesh, settings, True)
    return True


def without_nanite(mesh):
    """Trees and plants are thin cards with their own hand-made levels of detail, which is the
    draw path for machines without Nanite. Building Nanite data for those reduced meshes gains
    nothing and takes minutes per tree, so it is switched off for them. (A real Nanite forest
    would be built from the full-resolution scans instead, as its own step.)"""
    settings = mesh.get_editor_property("nanite_settings")
    if settings.get_editor_property("enabled"):
        settings.set_editor_property("enabled", False)
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(mesh, settings, False)


SEE_THROUGH_LODS = ((1., 1.), (.45, .30), (.15, .10), (.04, .03))      # share of the triangles, size on the screen


def see_through(mesh):
    """Nanite draws glass in the engine's grey default. A small model with a pane one looks through does without
    Nanite, with levels of detail in its place."""
    without_nanite(mesh)
    if not with_levels_of_detail(mesh, SEE_THROUGH_LODS):
        raise RuntimeError(f"{mesh.get_name()} is too small for levels of detail")


def exact_fallbacks_everywhere():
    """Applies exact_fallback to every imported mesh already in the project."""
    changed = 0
    # Every ship and every place there is (not a fixed list: a new one left out is drawn as a
    # crumpled copy of itself on machines without Nanite, which is how the Halcyon and Meridian
    # first appeared).
    folders = [f"{ROOT}/Trees", f"{ROOT}/Cover", "/Game/Weapons/Space", "/Game/Vehicles/Bike"]
    for parent in ("/Game/Ships", "/Game/Places"):
        folders += sorted({"/".join(path.split(".")[0].split("/")[:4]) for path in ASSETS.list_assets(parent, recursive=True)
                           if len(path.split("/")) > 4})
    for folder in folders:
        for path in ASSETS.list_assets(folder, recursive=False):
            asset_path = path.split(".")[0]
            if not asset_path.split("/")[-1].startswith("SM_"):
                continue
            mesh = ASSETS.load_asset(asset_path)
            if not mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
                continue
            if exact_fallback(mesh):
                ASSETS.save_asset(asset_path, only_if_is_dirty=False)
                changed += 1
    if changed:
        unreal.log(f"[content] {changed} meshes now draw at full quality without Nanite")


def solid_shapes_everywhere():
    """Rocks, crags, stumps and logs can be stood on and bumped into: each gets a simple convex shape
    wrapped round it (the game switches collision on for these kinds; see bSolid in PlanetActor.cpp)."""
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    changed = 0
    for folder in (f"{ROOT}/Cover", "/Game/Megascans/Cover"):
        if not ASSETS.does_directory_exist(folder):
            continue
        for path in ASSETS.list_assets(folder, recursive=False):
            asset_path = path.split(".")[0]
            name = asset_path.split("/")[-1]
            if not name.startswith(("SM_rock_", "SM_deadwood_", "SM_crag_", "SM_shorerock_", "SM_aridrock_")):
                continue
            mesh = ASSETS.load_asset(asset_path)
            if subsystem.get_simple_collision_count(mesh) > 0:
                continue
            subsystem.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.NDOP26)
            ASSETS.save_asset(asset_path, only_if_is_dirty=False)
            changed += 1
    if changed:
        unreal.log(f"[content] {changed} rocks and pieces of dead wood given solid shapes")


def without_distance_field(mesh):
    """Building a distance field for a mesh of thousands of loose cards takes minutes and describes it badly."""
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    build = subsystem.get_lod_build_settings(mesh, 0)
    build.set_editor_property("distance_field_resolution_scale", 0.0)
    subsystem.set_lod_build_settings(mesh, 0, build)


def move_asset(mesh, final):
    current = mesh.get_path_name().split(".")[0]
    if current != final:
        if ASSETS.does_asset_exist(final):
            ASSETS.delete_asset(final)
        if not ASSETS.rename_asset(current, final):
            raise RuntimeError(f"could not rename {current} to {final}")


def up_to_date(paths, stamp):
    return all(ASSETS.does_asset_exist(path) and ASSETS.get_metadata_tag(ASSETS.load_asset(path), "SourceStamp") == stamp
               for path in paths)


# --- ground and sea -----------------------------------------------------------------------

def load_megascans_manifest():
    manifest_path = os.path.join(PROJECT, "SourceAssets", "megascans", "manifest.json")
    if os.path.exists(manifest_path):
        with open(manifest_path) as handle:
            return json.load(handle)
    return {"surfaces": {}, "assets": []}


def foundation_layers():
    """Read physical spans and linear reflectance from the prepared 4K maps."""
    from pathlib import Path
    import json
    manifest = Path(PROJECT) / "SourceAssets/generated/ground_foundation/manifest.json"
    if not manifest.is_file():
        raise RuntimeError("Run Tools/assets/prepare_ground_foundation.py --fetch "
                           "--out SourceAssets/generated/ground_foundation")
    layers = json.loads(manifest.read_text())["layers"]
    if set(layers) != set(GROUND) - {"Pebble"}:
        raise RuntimeError("Incomplete ground foundation pack")
    for name, row in layers.items():
        if (row["asset"] != GROUND[name][0] or row["size_px"] != [4096, 4096]
                or not 0 < row["scale_per_m"] < 1 or min(row["normal_agreement"]) <= .18):
            raise ValueError(f"Invalid physical profile for {name}")
    return layers


def calibrated_ground_code():
    profiles = foundation_layers()
    layer_means = {name: profiles[name]["mean_linear"] if name in profiles else values[2]
                   for name, values in GROUND.items()}
    code = GROUND_CODE
    for layer, (_, metres, _, target) in GROUND.items():
        mean = layer_means[layer]
        if layer in profiles:
            data = profiles[layer]
            metres = data["width_m"]
            span = data["scale_per_m"] * metres
            profile = f"float3({metres:.6f},{span:.8f},{data['datum']:.7f})"
            code = code.replace(f"{layer.upper()}_PROFILE", profile)
        code = code.replace(f"{layer.upper()}_M", f"{metres:.4f}")
        code = code.replace(f"{layer.upper()}_GAIN", "float3(" + vec(t / m for t, m in zip(target, mean)) + ")")
        code = code.replace(f"{layer.upper()}_TARGET", vec(target))
    code = code.replace("GRASS_UNIT", "float3(" + vec(1.0 / m for m in layer_means["Grass"]) + ")")
    code = code.replace("DRY_UNIT", "float3(" + vec(1.0 / m for m in layer_means["Dry"]) + ")")
    return code


def woodland_textures(fallback):
    # Use the installed surface library. A clean minimal project can use
    # its three Forest maps as placeholders until the scans are imported.
    stem = "/Game/Materials/Megascans/Surfaces/Arden/Textures/T_NordicMossSe4rwei"
    paths = {tag: stem+"_"+kind for tag,kind in (("D","BC"),("N","N"),("A","ORM"))}
    if not all(ASSETS.does_asset_exist(path) for path in paths.values()):
        return {"Moss"+tag:fallback["Forest"+tag] for tag in paths}, 0.
    values = {}
    for tag, path in paths.items():
        tex = ASSETS.load_asset(path)
        if not tex or tex.get_editor_property("virtual_texture_streaming"):
            raise RuntimeError(f"Expected a regular forest texture at {path}")
        values["Moss"+tag] = tex
    return values,1.


def wayfield():
    source = os.path.join(PROJECT,"SourceAssets","generated","kharis","Wayfield.png")
    return import_texture(source, f"{ROOT}/Ground", "T_KarrisRoutes", "data")


def track_bed():
    source = os.path.join(PROJECT, "SourceAssets", "generated", "kharis", "Wayfield_bed.png")
    return import_texture(source, f"{ROOT}/Ground", "T_KarrisTrackBed", "vector")


def scan_parameters(material, owned=None):
    """Use the same pins when rebuilding the master or refreshing a saved graph."""
    sampler = unreal.MaterialSamplerType
    def param(kind, key, y):
        existing = owned(kind) if owned else ()
        item = next((v for v in existing if str(v.get_editor_property("parameter_name")) == key), None)
        if not item:
            item = expr(material, kind, -1490, y)
            item.set_editor_property("parameter_name", key)
        return item

    values = []
    for i, key in enumerate(("ScanProfile", "LooseProfile")):
        v = param(unreal.MaterialExpressionVectorParameter, key, 5140+i*120)
        v.set_editor_property("default_value", unreal.LinearColor(0., 0., .5, 1.))
        values.append((key, v, ""))
    amount = param(unreal.MaterialExpressionScalarParameter, "ParallaxAmount", 5400)
    amount.set_editor_property("default_value", 1.)
    values.append(("ParallaxAmount", amount, ""))
    extra = param(unreal.MaterialExpressionVectorParameter, "OpticalMaps", 6160)
    extra.set_editor_property("default_value", unreal.LinearColor(0.,0.,0.,1.))
    values.append(("OpticalMaps", extra, ""))
    for i, key in enumerate(("ScanOptics","LooseOptics")):
        node = param(unreal.MaterialExpressionTextureObjectParameter,key,6360+i*160)
        node.set_editor_property("texture", ASSETS.load_asset(f"{ROOT}/Ground/T_Grass_A"))
        node.set_editor_property("sampler_type", sampler.SAMPLERTYPE_MASKS)
        values.append(("T"+key, node, ""))
    for i, (key, tag, kind) in enumerate((("LooseD", "D", sampler.SAMPLERTYPE_COLOR),
                                        ("LooseN", "N", sampler.SAMPLERTYPE_NORMAL),
                                        ("LooseORM", "A", sampler.SAMPLERTYPE_MASKS))):
        v = param(unreal.MaterialExpressionTextureObjectParameter, key, 5530+i*164)
        v.set_editor_property("texture", ASSETS.load_asset(f"{ROOT}/Ground/T_Grass_{tag}"))
        v.set_editor_property("sampler_type", kind)
        values.append(("T"+key, v, ""))
    canopy_names = {"Meadow":"T_ArdenGrassCanopy_Meadow", "Pasture":"T_ArdenGrassCanopy_Pasture"}
    canopy_data = {}
    projected = os.path.join(PROJECT,"SourceAssets","generated","grass_canopy")
    for suffix,name in canopy_names.items():
        path = f"{ROOT}/Ground/{name}"
        source = os.path.join(projected,name+".png")
        if ASSETS.does_asset_exist(path):
            canopy_data[suffix]=ASSETS.load_asset(path)
        elif os.path.isfile(source):
            import import_downloaded_megascans as scans
            canopy_data[suffix]=scans.import_scan_texture(Path(source),f"{ROOT}/Ground",name,"ormh",1024)
    for i, suffix in enumerate(canopy_names):
        key="Canopy"+suffix
        node = param(unreal.MaterialExpressionTextureObjectParameter,key,6800+i*160)
        node.set_editor_property("texture", canopy_data.get(suffix) or ASSETS.load_asset(f"{ROOT}/Ground/T_Grass_A"))
        node.set_editor_property("sampler_type", sampler.SAMPLERTYPE_MASKS)
        values.append(("T"+key,node,""))
    level=param(unreal.MaterialExpressionScalarParameter,"CanopyStrength",7180)
    level.set_editor_property("default_value", 1. if len(canopy_data)==2 else 0.)
    values.append(("CanopyStrength",level,""))
    meadow = param(unreal.MaterialExpressionVectorParameter, "MeadowView", 7310)
    meadow.set_editor_property("default_value", unreal.LinearColor(0.,1.,0.,1.))
    values.append(("MeadowView",meadow,""))
    # A shared runtime atlas of cells with actual grass components. The grid
    # is zero on the default terrain, so a missing atlas is never sampled.
    live = param(unreal.MaterialExpressionTextureObjectParameter, "MeadowLive", 7460)
    live.set_editor_property("texture", ASSETS.load_asset(f"{ROOT}/Ground/T_Grass_A"))
    live.set_editor_property("sampler_type", sampler.SAMPLERTYPE_MASKS)
    values.append(("TMeadowLive", live, ""))
    grid = param(unreal.MaterialExpressionVectorParameter, "MeadowGrid", 7620)
    grid.set_editor_property("default_value", unreal.LinearColor(0.,0.,0.,1.))
    values.append(("MeadowGrid",grid,""))
    return values


def ground_scan(source, folder, tag):
    """Import the registered D/N/ARMH maps without rewriting a current source."""
    from pathlib import Path
    import import_downloaded_megascans as scans
    from repair_shared_materials import backup
    source = source.resolve(strict=True)
    path = f"{folder}/{source.stem}"
    kind = {"D":"color", "N":"normal", "A":"ormh"}[tag]
    tex = ASSETS.load_asset(path) if ASSETS.does_asset_exist(path) else None

    def current():
        if not isinstance(tex, unreal.Texture2D):
            return False
        get = tex.get_editor_property
        filename = get("asset_import_data").get_first_filename()
        return (filename and Path(filename).resolve() == source
                and tex.get_path_name().split(".")[0] == path
                and (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (4096, 4096)
                and get("max_texture_size") == 0 and get("lod_bias") == 0
                and get("srgb") == (tag == "D") and not get("virtual_texture_streaming")
                and get("never_stream")
                and (tag != "N" or not get("flip_green_channel"))
                and (tag != "A" or not get("compression_no_alpha")))

    if tex:
        asset = Path(unreal.Paths.project_content_dir()) / (path.removeprefix("/Game/") + ".uasset")
        if (current() and asset.is_file() and source.stat().st_mtime_ns <= asset.stat().st_mtime_ns
                and os.environ.get("SPACEGAME_REIMPORT_GROUND") != "1"):
            return tex
        backup(path)
    tex = scans.import_scan_texture(source, folder, source.stem, kind, 0)
    tex.set_editor_property("never_stream", True)
    if not current() or not ASSETS.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("Incorrect ground texture import " + path)
    unreal.log(f"[Surface] {source.stem} 4096x4096 {kind}")
    return tex


def ground_textures(folder):
    from pathlib import Path
    generated = Path(PROJECT) / "SourceAssets/generated"
    textures = {}
    for layer, row in foundation_layers().items():
        for tag in ("D", "N", "A"):
            source = generated / "ground_foundation" / row["files"][tag]
            if source.stem != f"T_{layer}_{tag}":
                raise ValueError(f"Ground layer asset name mismatch {source}")
            textures[layer+tag] = ground_scan(source, folder, tag)
        unreal.SystemLibrary.collect_garbage()
    for tag, suffix in (("D","D"), ("N","N"), ("A","ARMH")):
        source = generated / "river_pebbles" / ("T_Ganges_" + suffix + ".png")
        textures["Pebble"+tag] = ground_scan(source, folder, tag)
    return textures


def build_ground():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_precipitation import water_node
    textures = ground_textures(f"{ROOT}/Ground")
    woodland, strength = woodland_textures(textures)
    textures.update(woodland)
    material, path = material_asset(ROOT, "M_PlanetGround", fresh=True)
    # The shader returns a planet-space normal, not one relative to the surface.
    material.set_editor_property("tangent_space_normal", False)

    def uv(index, y):
        node = expr(material, unreal.MaterialExpressionTextureCoordinate, -900, y)
        node.set_editor_property("coordinate_index", index)
        return node

    def frame(name, default, y):
        node = expr(material, unreal.MaterialExpressionVectorParameter, -1200, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(default[0], default[1], default[2], 0.0))
        return node

    def scalar_param(name, default, y):
        node = expr(material, unreal.MaterialExpressionScalarParameter, -1200, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", default)
        return node

    def vector_param(name, default, y):
        node = expr(material, unreal.MaterialExpressionVectorParameter, -1200, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(default[0], default[1], default[2], 1.0))
        return node

    flat = os.path.join(PROJECT, "SourceAssets", "generated", "flat_detail.png")
    write_png(flat, 4, 4, bytes([128, 128, 0, 0]) * 16)
    detail = expr(material, unreal.MaterialExpressionTextureObjectParameter, -900, 620)
    detail.set_editor_property("parameter_name", "Detail")
    detail.set_editor_property("texture", import_texture(flat, f"{ROOT}/Ground", "T_FlatDetail", "data"))
    detail.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

    flat_erosion = os.path.join(PROJECT, "SourceAssets", "generated", "flat_erosion.png")
    write_png(flat_erosion, 4, 4, bytes([0, 0, 0, 0]) * 16)
    erosion = expr(material, unreal.MaterialExpressionTextureObjectParameter, -900, 760)
    erosion.set_editor_property("parameter_name", "Erosion")
    erosion.set_editor_property("texture", import_texture(flat_erosion, f"{ROOT}/Ground", "T_FlatErosion", "data"))
    erosion.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)

    texels = scalar_param("Texels", 4.0, 1900)
    bare = scalar_param("Bare", 0.0, 2000)
    bare_tint = vector_param("BareTint", (0.44, 0.44, 0.455), 2100)
    bare_dark = scalar_param("BareDark", 0.8, 2200)
    biome_mode = scalar_param("BiomeMode", 0.0, 2300)
    biome_tint = vector_param("BiomeTint", (1.0, 1.0, 1.0), 2400)
    lava_level = scalar_param("LavaLevelM", -10000.0, 2450)
    lava_glow = scalar_param("LavaGlow", 0.0, 2500)
    wet_shore = scalar_param("WetShoreStrength", 1.0, 2600)
    rough_scale = scalar_param("RoughnessScale", 1.0, 2700)
    tier2_weight = scalar_param("Tier2ErosionWeight", 1.0, 2800)
    tier2_debug = scalar_param("Tier2DebugMask", 0.0, 2900)

    biome_surf_d = expr(material, unreal.MaterialExpressionTextureObjectParameter, -900, 3000)
    biome_surf_d.set_editor_property("parameter_name", "BiomeSurfD")
    biome_surf_d.set_editor_property("texture", textures["GrassD"])
    biome_surf_d.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)

    biome_surf_n = expr(material, unreal.MaterialExpressionTextureObjectParameter, -900, 3120)
    biome_surf_n.set_editor_property("parameter_name", "BiomeSurfN")
    biome_surf_n.set_editor_property("texture", textures["GrassN"])
    biome_surf_n.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)

    biome_surf_orm = expr(material, unreal.MaterialExpressionTextureObjectParameter, -900, 3240)
    biome_surf_orm.set_editor_property("parameter_name", "BiomeSurfORM")
    biome_surf_orm.set_editor_property("texture", textures["GrassA"])
    biome_surf_orm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    routes = expr(material, unreal.MaterialExpressionTextureObject, -940, 4480)
    routes.set_editor_property("texture", wayfield())
    routes.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    bed = expr(material, unreal.MaterialExpressionTextureObject, -940, 4620)
    bed.set_editor_property("texture", track_bed())
    bed.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

    vertex_color = expr(material, unreal.MaterialExpressionVertexColor, -900, 500)
    world = expr(material, unreal.MaterialExpressionWorldPosition, -1200, 650)
    camera = expr(material, unreal.MaterialExpressionCameraPositionWS, -1200, 750)
    distance = expr(material, unreal.MaterialExpressionDistance, -1000, 750)
    connect(world, "", distance, "A")
    connect(camera, "", distance, "B")
    sources = [
        ("UV0", uv(0, 0), ""),
        ("UV1", uv(1, 100), ""),
        ("UV2", uv(2, 200), ""),
        ("UV3", uv(3, 300), ""),
        ("TDetail", detail, ""),
        ("TErosion", erosion, ""),
        ("TWayfield", routes, ""),
        ("TTrackBed", bed, ""),
        ("WayLocal", vector_param("WayLocal", (0.,0.,0.), 4500), ""),
        ("WayForward", vector_param("WayForward", (0.,0.,0.), 4640), ""),
        ("WayAcross", vector_param("WayAcross", (0.,0.,0.), 4780), ""),
        ("Texels", texels, ""),
        ("Bare", bare, ""),
        ("BareTint", bare_tint, ""),
        ("BareDark", bare_dark, ""),
        ("BiomeMode", biome_mode, ""),
        ("BiomeTint", biome_tint, ""),
        ("LavaLevelM", lava_level, ""),
        ("LavaGlow", lava_glow, ""),
        ("WetShoreStrength", wet_shore, ""),
        ("RoughnessScale", rough_scale, ""),
        ("Tier2ErosionWeight", tier2_weight, ""),
        ("Tier2DebugMask", tier2_debug, ""),
        ("WoodlandStrength", scalar_param("WoodlandStrength",strength,3600), ""),
        ("BedStrength", scalar_param("BedStrength",1.,3740), ""),
        ("ErgStrength", scalar_param("ErgStrength",1.,3890), ""),
        ("TBiomeSurfD", biome_surf_d, ""),
        ("TBiomeSurfN", biome_surf_n, ""),
        ("TBiomeSurfORM", biome_surf_orm, ""),
        ("East", frame("East", (1.0, 0.0, 0.0), 1300), ""),
        ("North", frame("North", (0.0, 1.0, 0.0), 1500), ""),
        ("Up", frame("Up", (0.0, 0.0, 1.0), 1700), ""),
        ("W", vertex_color, ""),
        ("WA", vertex_color, "A"),
        ("WP", vector_param("TextureOriginM", (0.,0.,0.), 3260), ""),
        ("PatchOffsetM", vector_param("PatchOffsetM", (0.,0.,0.), 4920), ""),
        ("SurfaceWater", water_node(material, 3420), ""),
        ("Dist", distance, ""),
    ]
    y = 900
    for key, texture in textures.items():
        node = expr(material, unreal.MaterialExpressionTextureObject, -900, y)
        node.set_editor_property("texture", texture)
        sampler = (unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if key.endswith("N")
                   else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS if key.endswith("A")
                   else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
        node.set_editor_property("sampler_type", sampler)
        sources.append(("T" + key, node, ""))
        y += 100

    sources.extend(scan_parameters(material))
    code = calibrated_ground_code()
    custom = custom_node(material, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, sources, -300, 300,
                         extra_outputs=(("Normal", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                                        ("Rough", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                                        ("Emissive", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                                        ("AO", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                                        ("SpecularLevel", unreal.CustomMaterialOutputType.CMOT_FLOAT1)))
    connect_property(custom, "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(custom, "Normal", unreal.MaterialProperty.MP_NORMAL)
    connect_property(custom, "Rough", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(custom, "Emissive", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_property(custom, "AO", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    connect_property(custom, "SpecularLevel", unreal.MaterialProperty.MP_SPECULAR)
    finish(material, path)
    unreal.log(f"[content] built {path} from {len(textures)} textures")


# The sea, coastal lagoons, and inland freshwater lakes/rivers: multi-octave Nyquist-safe
# ripples, crisp Fresnel sky reflections, sunlit crest sparkle, ocean whitecap foam, and
# DeepColor/ShallowColor-driven physical water absorption & turquoise scattering.
# Mesh-derived depths, identical on both sides of the water LOD change.
# sRGB conversion must be disabled on the sea mesh (PlanetActor.cpp).
SHELF_CODE = r"""
struct FSeaShelf
{
    float3 Radial(float3 fallback, float2 x, float2 y, float2 z)
    {
        // The tangent basis in a procedural section has about 5 km
        // between successive codes on Arden. A divided unit vector gives
        // sub-metre resolution even in half-precision interpolators.
        float3 n = (float3(x.x,y.x,z.x) + float3(x.y,y.y,z.y)) / 1024.;
        return normalize(dot(n,fallback) > .95 ? n : fallback + float3(0.,0.,1.e-6));
    }
    float3 Albedo(float3 n, float inshore, float basin, float lake, float radius,
                  float3 abyss, float3 shoal, out float rough)
    {
        FPlanetTone Flow;
        // Spherical coordinates avoid both meridian seams and dependence
        // on the absolute location of a far-away planet in the system.
        float3 p = n * radius;
        float3 r = float3(dot(p, float3(.36,.48,-.80)), dot(p,float3(-.8,.60,0.)),
                          dot(p,float3(.48,.64,.60)));
        float weather = Flow.Noise(p * .0106 + 13.);
        // Bend filaments of suspended silt around large current cells.
        // Sample the same flow in the orbital and refracting materials.
        float shear = Flow.Noise(r * .018 + 13.57);
        float3 drift = r * .034 + float3(shear,weather,.5*weather-.5*shear) * 2.93;
        float tide = Flow.Noise(drift + 8.);
        float eddy = Flow.Noise(drift*2.08 + tide*1.86 + 21.);
        float suspended = Flow.Noise(drift*4.59 + 2.75*tide + 1.25*eddy + 44.);
        float wind = saturate(.69 * weather + .31 * tide);
        // Fine signed depth is unclipped at the beach. The second, coarse
        // sounding only takes over after ~175 m. Its 15 m steps are invisible
        // there and cannot staircase the margin.
        float shelfM = max(0., inshore * 306. - 51.);
        float depth = lerp(shelfM, max(170., basin*3825.), smoothstep(174.,245.,shelfM));
        float light = exp2(-depth * (.016 + .019*wind));
        float scatter = exp2(-depth * (.0024 + .0028*tide));
        float plankton = smoothstep(.32,.75, tide * .52 + eddy*.26 + suspended * .22);
        float3 deep = abyss * float3(.31,.362,.476) * (.83 + .27*wind);
        float3 central = deep * float3(.78,1.39,1.23);
        float3 bank = shoal * float3(.67,.765,.685);
        float3 col = lerp(deep,central,scatter);
        float plume = (1.-smoothstep(.019,.111,abs(.46-eddy*.61-suspended*.39))) * plankton;
        col += shoal * scatter * (.036+.17*plankton+.051*plume) * float3(.36,.89,.46);
        col = lerp(col, bank, light*(.78+.20*plankton));
        float spit = (1.-smoothstep(0.,12.,depth)) * smoothstep(.24,.81,suspended);
        col += spit * float3(.048,.045,.029);
        float fresh = smoothstep(.04,.18,lake);
        col = lerp(col, lerp(deep,bank,.16+.15*plankton), fresh);
        rough = lerp(.215+.141*wind, .31, fresh);
        return col;
    }
};
FSeaShelf Coast;
"""

ORBIT_SEA_CODE = TONE_STRUCT_HLSL + SHELF_CODE + r"""
float3 n = Coast.Radial(VN, AxisEast, AxisNorth, AxisPole);
SurfaceNormal = n;
return Coast.Albedo(n, Sounding, BasinDepth, Fresh, SeaRadiusKm, BasinColor.rgb, ShelfColor.rgb, Rough);
"""


def shelf_inputs(material, fresh):
    def tint(name, default, y):
        node = expr(material, unreal.MaterialExpressionVectorParameter, -1250, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(*default, 1.0))
        return node

    radius = expr(material, unreal.MaterialExpressionScalarParameter, -1220, 1930)
    radius.set_editor_property("parameter_name", "SeaRadiusKm")
    radius.set_editor_property("default_value", 640.)
    axes = []
    for index, name in enumerate(("AxisEast", "AxisNorth", "AxisPole")):
        node = expr(material, unreal.MaterialExpressionTextureCoordinate, -1240, 2110+index*148)
        node.set_editor_property("coordinate_index", index)
        axes.append((name, node, ""))
    return axes + [("Sounding", fresh, "G"), ("BasinDepth", fresh, "B"),
            ("BasinColor", tint("BasinColor", (.020,.078,.20), 1460), ""),
            ("ShelfColor", tint("ShelfColor", (.06,.26,.32), 1690), ""),
            ("SeaRadiusKm", radius, "")]


def build_orbital_ocean():
    material, path = material_asset(ROOT, "M_OrbitalOcean")
    material.set_editor_property("tangent_space_normal", False)
    vn = expr(material, unreal.MaterialExpressionVertexNormalWS, -1250, 930)
    fresh = expr(material, unreal.MaterialExpressionVertexColor, -1250, 1130)
    sea = custom_node(material, ORBIT_SEA_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                      [("VN", vn, ""), ("Fresh", fresh, "R")] + shelf_inputs(material, fresh), -520, 620,
                      extra_outputs=(("Rough", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                                     ("SurfaceNormal", unreal.CustomMaterialOutputType.CMOT_FLOAT3)))
    connect_property(sea, "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(sea, "SurfaceNormal", unreal.MaterialProperty.MP_NORMAL)
    connect_property(sea, "Rough", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(constant(material, .36, 410), "", unreal.MaterialProperty.MP_SPECULAR)
    finish(material, path)
    unreal.log(f"[content] built {path}")


# A few dispersion-matched travelling waves shared between the surface
# vertices and their shading. Integer direction codes on the 3072 m chart
# keep crests continuous across the wrap and the six planet faces.
SWELL_CODE = r"""
struct FSeaSwell
{
    float4 Train(float3 cycles, float3 packet, float3 p, float3 up, float3 wind, float t, float amplitude, float phase)
    {
        float axial = dot(cycles,up);
        float3 tangent = cycles - up * axial;
        float align = dot(cycles,wind) / length(cycles);
        // Phase fronts keep their position when a gust changes direction.
        // Fronts perpendicular to the wind lose energy before reversing.
        float k = length(cycles) * (6.2831853/3072.);
        float omega = sqrt(9.81*k);
        float signK = align >= 0. ? 1. : -1.;
        // A carrier with slightly oblique side bands forms a group. Its
        // envelope travels with the difference frequency, so individual
        // crests run through the group. Both frequencies are integer
        // vectors on the spherical chart. Differentiating the envelope
        // and the phase avoids normal seams between tessellation levels.
        float turn = sqrt(9.81 * length(cycles + packet) * (6.2831853/3072.)) - omega;
        float b, d;
        sincos(6.2831853*dot(packet,p) - signK*turn*t + 2.71*phase, b, d);
        float phi = 6.2831853*dot(cycles,p) - signK*omega*t + phase + .78*b;
        float s,c;
        sincos(phi,s,c);
        float energy = amplitude*align*align;
        float a = energy * (.856 + .397*d);
        float height = s + .096*(2.*s*s-1.);
        float slope = a*c*(1.+.384*s);
        float3 variation = packet - up*dot(packet,up);
        float3 grad = tangent*slope + variation*(.78*d*slope-.397*energy*b*height);
        return float4(-grad * (6.2831853/3072.),a*height);
    }

    float4 Lapping(float2 x, float2 y, float2 z, float3 up, float radiusKm,
                   float distCm, float bedStep, float lake, float lava, float clockS)
    {
        // A low wakelet in the last metre. Vertices and pixel normals
        // use the same phase. The angular wavenumbers stay low enough
        // to sample on the one- to two-metre water grid. Do not lift
        // distant water or the dry join of an inland reach.
        float depth = (bedStep*255.-128.)*.01;
        float fade = (1.-smoothstep(2450.,9850.,distCm))*(1.-saturate(lava));
        fade *= smoothstep(-.21,-.02,depth)*(1.-smoothstep(.49,1.24,depth));
        if (fade < .0001) return 0.;
        float3 p = frac(float3(x.x,y.x,z.x)*(radiusKm/3145.728));
        p = frac(p + float3(x.y,y.y,z.y)*(radiusKm/3145.728));
        float3 i = float3(179.,-143.,83.), j = float3(-107.,-118.,233.);
        float sa,ca,sb,cb;
        sincos(6.2831853*dot(i,p) - 1.42*clockS+.17,sa,ca);
        sincos(6.2831853*dot(j,p) - 1.94*clockS+3.43,sb,cb);
        float3 gradient = -(6.2831853/3072.)*(i*ca+j*(cb*.53));
        return float4(gradient-up*dot(gradient,up),sa+.53*sb)*
               (fade*(.036-.022*smoothstep(.04,.16,lake)));
    }

    float4 Evaluate(float2 x, float2 y, float2 z, float3 up, float radiusKm,
                    float distCm, float3 windMps, float shelf, float lake, float lava, float clockS)
    {
        float3 air = windMps - up * dot(up,windMps);
        float speed = length(air);
        float gate = (1.-smoothstep(.04,.16,lake)) * (1.-saturate(lava));
        gate *= smoothstep(3.,22.,shelf*306.-51.) * (1.-smoothstep(86000.,275000.,distCm));
        gate *= .15*smoothstep(4.,15.,speed) + .85*smoothstep(10.,42.,speed);
        [branch] if (gate < .001) return 0.;
        float3 wind = air / max(.01,speed);
        // Fractional tiles stay small when we approach a high-coordinate
        // pole. Retain the fine part until after removing the whole cycles.
        float3 p = frac(float3(x.x,y.x,z.x)*(radiusKm/3145.728));
        p = frac(p + float3(x.y,y.y,z.y)*(radiusKm/3145.728));
        // Refract the incoming fronts through long, slowly drifting patches
        // of cross-current. These integer wave vectors close across the same
        // spherical seams as Train. A shared phase field makes adjacent
        // scales turn together without advecting the whole sea with a gust.
        float3 i = float3(11.,-14.,7.), j = float3(17.,9.,-21.), h = float3(13.,28.,23.);
        float3 u = float3(6.1,3.9,-1.7), v = float3(1.8,3.1,3.8), w = float3(-2.3,1.8,-.93);
        float si,ci,sj,cj,sh,ch;
        sincos(6.2831853*dot(p,i)+.107*clockS+.1,si,ci);
        sincos(6.2831853*dot(p,j)-.164*clockS+1.7,sj,cj);
        sincos(6.2831853*dot(p,h)+.187*clockS+3.7,sh,ch);
        float3 bend = (si*u+sj*v+sh*w)*(1./3072.);
        p += bend-up*dot(bend,up);
        float4 a = Train(float3( 32.,  8.,-20.),float3( 8.,-12.,  2.),p,up,wind,clockS,1.18, .44);
        a += Train(float3( 21., 38., 23.),float3( -7., 11.,  7.),p,up,wind,clockS,1.04, .17);
        a += Train(float3(-34., 14., 37.),float3(-14., -8.,  3.),p,up,wind,clockS, .94,1.23);
        a += Train(float3( 17.,-41., 29.),float3(  1.,  5., 15.),p,up,wind,clockS,1.09,4.27);
        a += Train(float3(  3., 22., 65.),float3(-11., 17.,  8.),p,up,wind,clockS, .76,2.11);
        a += Train(float3(-23., 70.,  7.),float3(-18.,  4., -8.),p,up,wind,clockS, .55,5.31);
        a += Train(float3( 79.,  3., 40.),float3( 12.,-21.,-11.),p,up,wind,clockS, .43,1.74);
        a += Train(float3( 46.,-76.,-53.),float3( 22.,-17., 14.),p,up,wind,clockS, .37,3.80);
        a += Train(float3(-51., 20.,-18.),float3( -2., 13.,-11.),p,up,wind,clockS, .71,2.37);
        a += Train(float3( 12., 51.,-41.),float3( 14.,  6., 11.),p,up,wind,clockS, .78,3.92);
        a += Train(float3( 57.,-19., -7.),float3( 11., 17.,  1.),p,up,wind,clockS, .64,5.07);
        a += Train(float3( 56., 49.,-83.),float3( 18., -9.,-17.),p,up,wind,clockS, .29,1.13);
        a += Train(float3(-81., 68., 59.),float3( -9., 16.,-31.),p,up,wind,clockS, .31,2.68);
        a += Train(float3(-16.,-45.,118.),float3( 22., 19., 27.),p,up,wind,clockS, .27,4.30);
        // Short crossing seas and a long group of slower-changing rise
        // and fall. Less energy at a single period under strong winds.
        a += Train(float3(-10.,  9., 22.),float3( 5.,  1.,-7.),p,up,wind,clockS,.97,4.32);
        a += Train(float3( 15., 23.,-11.),float3( 7., -4., 2.),p,up,wind,clockS,.82,2.21);
        a += Train(float3(-24., 18.,  3.),float3( 1.,-11., 3.),p,up,wind,clockS,.74,1.45);
        a += Train(float3(-92.,-64.,-17.),float3(19.,-15.,36.),p,up,wind,clockS,.22,3.23);
        a += Train(float3(-20., 96.,-62.),float3(21., 29., 8.),p,up,wind,clockS,.19,2.97);
        // Apply the transposed differential of the field to the slope.
        // Displacement and per-pixel specular must describe the same sea.
        float3 d = (i*(ci*dot(a.xyz,u)) + j*(cj*dot(a.xyz,v)) +
                    h*(ch*dot(a.xyz,w))) * (6.2831853/3072.);
        a.xyz += d - up*dot(d,up);
        return a*(gate*.843);
    }
};
FSeaSwell SeaSwell;
"""

SEA_DISPLACEMENT = SWELL_CODE + r"""
float3 globe = float3(AxisEast.x,AxisNorth.x,AxisPole.x)+float3(AxisEast.y,AxisNorth.y,AxisPole.y);
float3 up = normalize(globe + float3(0.,0.,1.e-5));
float4 swell = SeaSwell.Evaluate(AxisEast,AxisNorth,AxisPole,up,SeaRadiusKm,Dist,WindSea,
                                 Sounding,Fresh,LavaOcean,Time);
float4 wash = SeaSwell.Lapping(AxisEast,AxisNorth,AxisPole,up,SeaRadiusKm,Dist,
                               BedStep,Fresh,LavaOcean,Time);
return up * 100. * (swell.w * (1. - smoothstep(18400.,73000.,Dist)) + wash.w);
"""


SEA_CODE = TONE_HLSL + SHELF_CODE + SWELL_CODE + r"""
float3 up = Coast.Radial(VN, AxisEast, AxisNorth, AxisPole);
float3 refAxis = abs(up.z) < 0.98 ? float3(0.0, 0.0, 1.0) : float3(1.0, 0.0, 0.0);
float3 east = normalize(cross(refAxis, up));
float3 north = cross(up, east);
float3 V = normalize(CamVec + float3(0.0, 0.0, 1e-5));

// Fresh == VertexColor.r: 0 on ocean, >0.05 on inland rivers and mountain/valley lakes.
float isFresh = smoothstep(0.04, 0.16, Fresh);
float oceanWeight = 1.0 - isFresh;

// Analytical 3D gradient wave normals (Tone.AtGrad): 2 base octaves (16 hashes) + 1 close-range
// micro-ripple octave gated to Dist < 180 m (+8 hashes = 24 max), replacing 4-octave finite
// differences + separate foam noise (112 hashes -> 16-24 hashes, 5x-7x less water pixel ALU)
// with crisper, smoother rippling specular waves and zero finite-difference step artifacts.
float3 tilt = float3(0.0, 0.0, 0.0);
float crest = 0.0;
float sparkleField = 0.0;
// A pair of rotation matrices with *integer* entries maps opposite
// seams of the world tile to the same noise value. Transform normals
// back by the transpose. Avoid aligning all three octaves to one grid.
const float3x3 chopBasis = float3x3(2.,1.,2., -2.,2.,1., -1.,-2.,2.);
const float3x3 waveBasis = float3x3(1.,2.,-2., 2.,1.,2., 2.,-2.,-1.);
float3 scatterOffset = 0.;

// Octave 1: Broad ocean swell (calm gentle undulation on inland lakes & rivers).
float g1 = lerp(0.58, 0.11, isFresh) / (1.0 + Dist / 120000.0);
[branch] if (g1 > 0.002)
{
    float3 q1 = P + (east * 135.0 + north * 62.0) * Time;
    float4 w1 = Tone.AtGrad(mul(waveBasis, q1), 2580., 1.);
    w1.xyz = mul(w1.xyz,waveBasis) * (1./3.);
    scatterOffset = (w1.w-.5)*float3(115.,184.,137.) + w1.xyz*43.;
    float3 g1Tan = w1.xyz - up * dot(w1.xyz, up);
    tilt -= g1Tan * (0.34 * g1);
    crest += w1.w * g1;
    sparkleField += abs(w1.w - 0.5) * g1;
}

// Octave 2: Mid sea chop & river/lake breeze ripples.
float g2 = lerp(0.42, 0.22, isFresh) / (1.0 + Dist / 28000.0);
float w2Val = 0.5;
float g2Len = 0.0;
[branch] if (g2 > 0.002)
{
    float3 q2 = P + (east * -64.0 + north * 86.0) * Time;
    float4 w2 = Tone.AtGrad(mul(chopBasis, q2+scatterOffset),555.,3.);
    w2.xyz = mul(w2.xyz,chopBasis) * (1./3.);
    float3 g2Tan = w2.xyz - up * dot(w2.xyz, up);
    tilt -= g2Tan * (0.34 * g2);
    crest += w2.w * g2;
    sparkleField += abs(w2.w - 0.5) * g2;
    w2Val = w2.w;
    g2Len = length(g2Tan);
}

// Octave 3: Close-range fine breeze micro-ripples (gated strictly to Dist < 180 m, smooth fade-out).
float microVal = 0.5;
[branch] if (Dist < 18000.0)
{
    float microFade = (1.0 - smoothstep(9000.0, 18000.0, Dist)) / (1.0 + Dist / 5200.0);
    float g3 = lerp(0.24, 0.18, isFresh) * microFade;
    if (g3 > 0.002)
    {
        float3 q3 = P + (east * 34.0 - north * 44.0) * Time;
        float4 w3 = Tone.AtGrad(q3 + .54*scatterOffset + (w2Val-.5)*37., 52.0, 5.0);
        float3 g3Tan = w3.xyz - up * dot(w3.xyz, up);
        tilt -= g3Tan * (0.34 * g3);
        crest += w3.w * g3;
        sparkleField += abs(w3.w - 0.5) * g3;
        microVal = w3.w;
    }
}

// The fourth UV comes from the actual bent reach of the drainage
// network. Crossfade two short advection windows. This lets a riffle
// turn with a meander without unbounded stretching at the banks.
float velocity = length(Drift);
float stream = isFresh*smoothstep(.02,.44,velocity)*(1.-smoothstep(11500.,33500.,Dist));
float riffle = 0., riffleCrest = 0.;
[branch] if (stream > .001)
{
    float3 travel = east*Drift.x + north*Drift.y;
    float phaseA = frac(Time / 3.6);
    float phaseB = frac(phaseA + .5);
    float3 a = P - (phaseA-.5)*360.*travel;
    float3 b = P - (phaseB-.5)*360.*travel;
    float mixB = smoothstep(.0, .5, abs(.5-phaseA));
    float4 churn = lerp(Tone.AtGrad(a, 87., 228.),Tone.AtGrad(b, 87., 228.),mixB);
    float small = 1.-smoothstep(2300.,12500.,Dist);
    // Keep the 87 cm current through its entire distance fade.
    // The finer flecks contribute neither slope nor foam after 125 m.
    float4 fleck = 0.;
    [branch] if (small > 0.)
    {
        fleck = lerp(Tone.AtGrad(a, 21., 221.),Tone.AtGrad(b, 21., 221.),mixB);
    }
    float3 roll = churn.xyz + .72*small*fleck.xyz;
    float3 run = travel/max(.01,velocity);
    // Most small waves stand across the stream, in trains of unequal length.
    roll += .84*run*dot(roll,run);
    tilt -= (roll-up*dot(up,roll))*.146*stream*saturate(.56+.27*velocity);
    riffle = saturate(stream*(.29+.34*velocity)*smoothstep(.23,.81,churn.w));
    riffleCrest = riffle*smoothstep(.53,.88,fleck.w)*small;
}
// Smooth grazing-angle wave attenuation so distant horizons and orbital views never alias.
float grazingCalm = 0.42 + 0.58 * smoothstep(0.02, 0.35, saturate(dot(up, V)));
float orbitCalm = 1.0 / (1.0 + Dist / 95000.0);
float4 seaShape = SeaSwell.Evaluate(AxisEast,AxisNorth,AxisPole,up,SeaRadiusKm,Dist,WindSea,
                                    Sounding,Fresh,LavaOcean,Time);
float4 wash = SeaSwell.Lapping(AxisEast,AxisNorth,AxisPole,up,SeaRadiusKm,Dist,
                                BedStep,Fresh,LavaOcean,Time);
seaShape += wash;
float offshoreWind = oceanWeight*(1.-saturate(LavaOcean))*smoothstep(9.,39.,length(WindSea));
float gale = offshoreWind * (1.-smoothstep(54000.,201000.,Dist));
float3 airDir = WindSea - up*dot(up, WindSea);
airDir /= max(.1,length(airDir));
float shelter = 1. - .36*gale + .37*gale*smoothstep(-.71,.77,seaShape.w);
float3 chop = tilt*shelter + (.83*gale*dot(tilt,airDir))*airDir;
// A low sun or a view just above a bank can put tens of metres
// of water in a single sample. Integrate those unresolved slopes in
// the specular lobe. Simply damping the normals creates a perfect
// mirror that shows the lowest strip of the sky capture edge on.
float projectedM = Dist * .000010 / max(.012, abs(dot(up,V)));
float waveFilter = saturate(SlopeFilter) * (1.-saturate(LavaOcean));
float softRipples = waveFilter * smoothstep(.35,5.2,projectedM);
float softSwell = waveFilter * smoothstep(6.,34.,projectedM);
float3 resolvedSlope = (1.-.79*softRipples)*chop*lerp(grazingCalm,.76+.24*grazingCalm,stream);
float3 surface = lerp(up,VN,stream);
float3 outN = normalize(surface + seaShape.xyz*(1.-.78*softSwell) + resolvedSlope);

// Natural whitecap foam on open-ocean wave crests (synthesized from chop & micro-ripples, zero extra hashes).
float foamNoise = saturate(0.55 * w2Val + 0.45 * microVal + 0.15 * saturate(g2Len - 0.55));
float foamMask = saturate((crest - 0.85) * 4.8) * smoothstep(0.46, 0.78, foamNoise) * oceanWeight * orbitCalm * 0.58;
// Delicate frothy shore/current ripple sheen on rivers & lake margins.
float riverSheen = isFresh * smoothstep(0.66, 0.90, foamNoise) * (1.0 / (1.0 + Dist / 16000.0)) * 0.08;
// White water breaks in exposed groups of crests. Sheltered faces
// carry the remains as strips with a lower optical depth. Crossfade
// two material coordinates to keep their advected length bounded.
float windward = saturate(-dot(seaShape.xyz,airDir)*8.3);
float breakers = 0.;
float exposure = 0.;
float cells = 0.;
[branch] if (gale > .006)
{
    float span = frac(Time / 5.4);
    float tail = frac(span+.5);
    float3 driftCm = 49.*WindSea;
    float3 swirl = scatterOffset*1.94 + (w2Val-.5)*float3(186.,-94.,125.);
    float3 wake = P + swirl + (microVal-.5)*57.;
    float capA = Tone.At(wake-(span-.5)*driftCm,392.,204.);
    float capB = Tone.At(wake-(tail-.5)*driftCm,392.,204.);
    float curl = lerp(capA,capB,smoothstep(0.,.50,abs(.5-span)));
    // The large pressure field moves at a fraction of the phase
    // speed. An irregular oblique secondary wave train stops every
    // crest of a long swell from simultaneously breaking end to end.
    float3 blown = P - airDir*(Time*246.);
    float3 wakeP = mul(chopBasis,blown+2.7*swirl);
    float fetch = Tone.At(blown+swirl*3.5,8653.,169.);
    float shortSea = Tone.At(wakeP + (fetch-.5)*2960.,4758.,112.);
    float speed = smoothstep(.035,.172,length(seaShape.xyz));
    float front = .57*speed+.43*windward;
    float edgeShape = .59*curl+.24*w2Val+.17*microVal;
    float tear = smoothstep(.26,.72,edgeShape);
    exposure = smoothstep(.285,.772,.52*fetch+.48*shortSea);
    float collapse = .54*seaShape.w+.94*front + 1.38*(exposure-.5)
                   + .64*(shortSea-.5) + .78*(foamNoise-.49) + 1.12*(curl-.5);
    float active = smoothstep(.61,1.59,collapse);
    float spray = speed*exposure*smoothstep(.57,.82,edgeShape);
    float roil = smoothstep(.53,.72,.22*w2Val+.35*shortSea+.43*curl);
    float floaters = (.15+.33*exposure)*roil*(.4+.6*speed);
    breakers = (active*(.13+.87*tear) + spray*.54 + floaters*.52)*gale;
    // Separate thin filaments from the thick leading edge. Two
    // advected fields trade places at the wrap so that scum travels
    // with the shear, without dragging the whole crest sideways.
    float textureGate = (1.-smoothstep(.11,.76,projectedM))*(1.-smoothstep(5200.,15200.,Dist));
    [branch] if (textureGate>.005 && breakers>.012)
    {
        float3 flow = airDir*(176.+34.*windward);
        float3 deformed = P + (w2Val-.5)*float3(-27.,61.,57.) + (microVal-.5)*11.;
        float3 qA = deformed-(span-.5)*flow;
        float3 qB = deformed-(tail-.5)*flow;
        float blend = smoothstep(0.,.50,abs(.5-span));
        float filmA = Tone.At(mul(chopBasis,qA),124.,233.);
        float filmB = Tone.At(mul(chopBasis,qB),124.,233.);
        float veins = lerp(filmA,filmB,blend);
        float rim = 1.-smoothstep(.018,.128,abs(veins-.48));
        float pores = .5;
        float fine = 1.-smoothstep(.011,.092,projectedM);
        [branch] if (fine > .005)
        {
            float patA = Tone.At(mul(waveBasis,qA),25.,297.);
            float patB = Tone.At(mul(waveBasis,qB),25.,297.);
            pores += fine*(lerp(patA,patB,blend)-.5);
        }
        float cover = smoothstep(.28,.74,.62*veins + .33*pores + .22*active);
        float strands = smoothstep(.22,.80,.56*rim + .21*pores + .35*active);
        float film = saturate(.08 + .75*cover + .42*strands);
        cells = textureGate*(.44*rim + .56*pores);
        breakers *= lerp(1.,clamp(1.46*film,.054,1.43),textureGate*smoothstep(.012,.08,breakers));
    }
    // Also tilt the reflection under the patch of wind. Avoid a
    // line where the long waves fade into subpixel wind roughness.
    float3 streak = airDir*dot(chop,airDir);
    outN = normalize(outN + (.67*exposure-.23)*gale*(1.-.79*softRipples)*(.4*chop+.45*streak));
}
float foam = saturate(foamMask + riverSheen + breakers);

// Sunlit wave crest micro-sparkle (subtle roughness tightening on crisp sunlit wavelets).
float sparkle = smoothstep(0.22, 0.42, sparkleField) * (1.0 / (1.0 + Dist / 42000.0));
float ndotv = saturate(dot(outN, V));
float fresnel = pow(max(1.0 - ndotv, 0.0001), 4.2);

// Physical scattering & absorption driven directly by planet DeepColor & ShallowColor.
float3 deepNorm = clamp(DeepColor.rgb, float3(0.004, 0.004, 0.004), float3(0.85, 0.85, 0.85));
float3 shallowNorm = max(ShallowColor.rgb, float3(0.005, 0.005, 0.005));
float3 oceanScatter = shallowNorm * 0.00148 + SeaScattering.rgb * 0.22;
float3 oceanAbsorb = lerp(clamp(0.00024 / (deepNorm + 0.014), float3(0.0009, 0.0009, 0.0009), float3(0.022, 0.022, 0.022)),
                          SeaAbsorption.rgb, 0.14);

// True vertical water depth in metres from SingleLayerWater depth-without-water buffer.
float waterDepthM = max(WaterDepth, 0.0) * max(saturate(dot(up, V)), 0.16) * 0.01;
// Water traced along a grazing ray can reach the far bank. Refine its
// near-shore estimate with the signed depth encoded on the actual triangles.
float measuredBed = (BedStep*255.-128.)*.01;
float waterline = max(0., measuredBed+wash.w);
float shallowSample = (1.-smoothstep(.62,1.24,abs(measuredBed))) *
                      (1.-smoothstep(16500.,36000.,Dist));
waterDepthM = lerp(waterDepthM,min(waterDepthM,waterline),shallowSample);
float bedFade = 1.0 - smoothstep(14000.0, 48000.0, Dist);
float shallowFresh = isFresh * (1.0 - smoothstep(0.08, 2.20, waterDepthM)) * bedFade;
float ultraShallowFresh = isFresh * (1.0 - smoothstep(0.05, 1.15, waterDepthM)) * bedFade;
float shallowCoast = oceanWeight * (1.0 - smoothstep(0.15, 2.20, waterDepthM)) * bedFade;

// Pelagos tropical turquoise lagoon detection: strictly 0.0 on Arden/Vesper (ShallowColor.g <= 0.30),
// Toxic (0.48), and Cinder (LavaOcean = 1.0); 1.0 on Pelagos (ShallowColor.g = 0.72).
float isTropicalOcean = saturate((ShallowColor.g - 0.50) * 5.0) * (1.0 - saturate(LavaOcean));
float tropicalReef = oceanWeight * isTropicalOcean;
float reefFade = 1.0 - smoothstep(450000.0, 1400000.0, Dist);
float tropHorizon = tropicalReef * smoothstep(600000.0, 2200000.0, Dist) * (1.0 - smoothstep(0.03, 0.30, ndotv));
float innerLagoon = tropicalReef * (1.0 - smoothstep(0.08, 4.50, waterDepthM)) * reefFade;
float shallowReef = tropicalReef * (1.0 - smoothstep(0.20, 10.50, waterDepthM)) * reefFade;
float reefShelf = tropicalReef * (1.0 - smoothstep(2.50, 18.00, waterDepthM)) * reefFade;

// Gently calm heavy ocean swell inside shallow tropical lagoons while preserving crisp sparkling ripples.
outN = normalize(lerp(outN, up, shallowReef * 0.34));

// Shallow riverbed, coastal & tropical coral-reef clarity: crystal-clear shallows reveal submerged
// boulders, cobbles, sunlit coral sandbanks & dancing caustics while deeper water stays mirror-crisp.
float causticNet = 0.0;
float bedMoss = 0.0;
float3 dappledBedCol = float3(0.0, 0.0, 0.0);
[branch] if (shallowFresh > 0.005 || shallowCoast > 0.005 || shallowReef > 0.005)
{
    float causticFade = max(bedFade, (1.0 - smoothstep(24000.0, 75000.0, Dist)) * tropicalReef);
    [branch] if (causticFade > 0.005 && ndotv > .08)
    {
        float3 bedP = P + (east * 18.0 - north * 14.0) * Time;
        float causticA = abs(Tone.At(bedP, 115.0, 41.0) * 2.0 - 1.0);
        float causticB = abs(Tone.At(P - (east * 14.0 + north * 19.0) * Time, 46.0, 42.0) * 2.0 - 1.0);
        causticNet = smoothstep(0.30, 0.03, min(causticA, causticB)) * smoothstep(0.08, 0.55, ndotv) * causticFade;
    }
    if (shallowFresh > 0.005)
    {
        float bedStone = Tone.At(P, 52.0, 43.0);
        bedMoss = smoothstep(0.30, 0.74, 0.60 * Tone.At(P, 180.0, 44.0) + 0.40 * bedStone);
        float3 mossyBedTint = lerp(float3(0.11, 0.16, 0.13), float3(0.08, 0.30, 0.10), bedMoss) * (0.76 + 0.52 * bedStone);
        dappledBedCol = mossyBedTint * (1.0 + causticNet * 1.65) + shallowNorm * (0.18 + causticNet * 0.48);
    }
}

// Inland lakes & rivers: crystal-clear shallow margins (< 2.2 m) with sunlit emerald-moss scatter
// and smoothly reduced bank absorption so submerged cobbles & boulders glow cleanly underneath,
// deepening smoothly into cool reflective emerald-slate depth.
float3 deepFreshScatter = lerp(float3(0.00024, 0.00046, 0.00044), shallowNorm * 0.00115, 0.38);
float3 shallowClearScatter = lerp(float3(0.00016, 0.00062, 0.00034), shallowNorm * 0.00135, 0.32) * (1.0 + causticNet * 0.95);
float3 freshScatter = lerp(deepFreshScatter, shallowClearScatter, shallowFresh);

float3 deepFreshAbsorb = lerp(float3(0.0092, 0.0046, 0.0054), oceanAbsorb, 0.25);
float freshClarity = saturate(shallowFresh * 0.82 + ultraShallowFresh * 0.18);
float3 freshAbsorb = deepFreshAbsorb * lerp(1.0, 0.18, smoothstep(0.0, 1.0, freshClarity));

// Pelagos tropical reef lagoons (0-12 m) glow radiant bright Caribbean light-blue / aqua (0.14, 0.82, 0.86)
// over white coral sandbars, transitioning smoothly into vivid sunlit clear azure (0.03, 0.24, 0.48) in deep channels!
float3 coastAbsorb = oceanAbsorb * lerp(1.0, 0.62, shallowCoast);
float3 oceanCoastScatter = oceanScatter * (1.0 + shallowCoast * causticNet * 0.45);
if (isTropicalOcean > 0.01)
{
    float lagoonMix = saturate(shallowReef * 0.86 + reefShelf * 0.34);
    float3 deepTropAbsorb = float3(0.0052, 0.00095, 0.00048);
    float3 shallowTropAbsorb = float3(0.0022, 0.00024, 0.00022);
    float3 tropAbsorb = lerp(deepTropAbsorb, shallowTropAbsorb, lagoonMix) * lerp(1.0, 0.65, innerLagoon) * lerp(1.0, 0.68, tropHorizon);

    float3 deepTropScatter = float3(0.00042, 0.00095, 0.00125);
    float3 shallowTropScatter = float3(0.00046, 0.00125, 0.00145) * (1.0 + causticNet * 0.65 + innerLagoon * 0.25);
    float3 tropScatter = lerp(deepTropScatter, shallowTropScatter, lagoonMix);
    tropScatter = lerp(tropScatter, float3(0.00065, 0.00125, 0.00185), tropHorizon * 0.65);

    coastAbsorb = lerp(coastAbsorb, tropAbsorb, tropicalReef);
    oceanCoastScatter = lerp(oceanCoastScatter, tropScatter, tropicalReef);
}

Scatter = lerp(oceanCoastScatter, freshScatter, isFresh);
Absorb = lerp(coastAbsorb, freshAbsorb, isFresh);

// Delicate water-edge current ripple sheen (< 0.45 m streams) + crisp white tropical shoreline surf (< 0.85 m).
float shoreLap = isFresh * (1.0 - smoothstep(0.04, 0.45, waterDepthM)) * smoothstep(0.56, 0.86, foamNoise) * bedFade * 0.18;
float reefSurf = tropicalReef * (1.0 - smoothstep(0.04, 0.85, waterDepthM))
               * smoothstep(0.38, 0.78, foamNoise + (1.0 - smoothstep(0.0, 0.28, waterDepthM)) * 0.28)
               * max(bedFade, reefFade * 0.55) * 0.48;
// A thin wash still shows the bottom. In a lagoon leave only broken
// foam at the moving front and let the broader surf build in deeper water.
float nearReef = tropicalReef * bedFade;
float washFront = nearReef * (1. - smoothstep(.08, .68, waterDepthM));
reefSurf *= 1. - washFront * (.94 - .21*smoothstep(.52, .83, microVal));
float lip = (1.-smoothstep(.026,.27,waterDepthM))*bedFade;
float edge = lip*isFresh*smoothstep(.21,.77,.42*microVal+.58*w2Val);
float lace = (.051+.18*shallowFresh)*riffleCrest + .125*edge;
// The drying edge has a wet fringe. Break the incoming line into
// fingers of wash and leave a few disconnected islands of foam.
float swash = 0.;
[branch] if (shallowCoast > .005 && isTropicalOcean < .99)
{
    float strand = .45*microVal + .55*w2Val;
    float pulse = .5+.5*sin(2.48*Time + 4.*strand + 2.4*crest);
    float runup = .075 + .179*pulse + .055*microVal;
    float lipFoam = 1.-smoothstep(.02,runup,abs(waterDepthM-runup));
    swash = (.63*lipFoam + .13*smoothstep(.57,.79,strand))*smoothstep(.22,.66,strand);
    swash *= shallowCoast*(1.-isTropicalOcean);
}
// A thin, broken tongue of aerated water follows the oscillating edge.
// Use the local flow to carry flotsam and the second octave to scallop the
// foam profile. The thinnest film transmits the bank with minimal distortion.
float fringe = bedFade * (1.-smoothstep(.024,.37,waterDepthM)) * (1.-saturate(LavaOcean));
float wet = smoothstep(.003,.127,waterDepthM);
float foamEdge = 0.;
[branch] if (fringe > .001)
{
    float3 flowCm = 23.*(east*Drift.x + north*Drift.y);
    float flowA = frac(Time*.38);
    float flowB = frac(flowA+.5);
    float3 localP = P + (w2Val-.5)*42.;
    // An ocean vertex has no river current. Both advection
    // windows then address exactly the same foam sample.
    float cells = Tone.At(localP-flowCm*(flowA-.5)*2.632,27.,84.);
    [branch] if (Drift.x!=0. || Drift.y!=0.)
    {
        cells = lerp(cells,Tone.At(localP-flowCm*(flowB-.5)*2.632,27.,84.),
                     smoothstep(.0,.50,abs(.5-flowA)));
    }
    float seam = saturate(.62*cells + .38*microVal);
    float front = .028 + .047*seam + .038*riffle + .42*wash.w;
    float frosty = 1.-smoothstep(.007,.042+.046*seam,abs(waterDepthM-front));
    float bubble = smoothstep(.295,.85,seam);
    foamEdge = fringe * (frosty*(.06+.91*bubble)+.24*bubble*riffle);
    foamEdge *= lerp(.86,.19+.32*riffle,isFresh);
    outN = normalize(lerp(outN,up,(1.-wet)*.75*fringe));
    Scatter *= 1. - .59*fringe*(1.-wet);
    Absorb *= 1. - .61*fringe*(1.-wet);
}
float totalFoam = saturate(foam + shoreLap + reefSurf + lace + swash + foamEdge);
totalFoam *= 1.-fringe*(1.-smoothstep(.0,.026,waterDepthM));

// Clear water stays transparent to SingleLayerWater refraction; subtle fresnel-masked shallow
// emerald-mossy shingle (rivers/lakes < 2.2 m) or radiant Caribbean aqua glow (Pelagos < 10.5 m)
// appears when looking down into the water while grazing views stay mirror-crisp for sky reflections.
float bedFilm = shallowFresh * (1.0 - fresnel) * saturate(0.06 + 0.14 * causticNet + 0.08 * bedMoss);
float reefFilm = shallowReef * (1.0 - fresnel) * saturate(0.14 + 0.20 * innerLagoon + 0.16 * causticNet);
// Use the final depth after lapping and triangle correction. A radial
// height alone would leave a fixed blue contour as the wave retreats.
reefFilm *= lerp(1., smoothstep(.004, .146+.104*microVal, waterDepthM), nearReef);
float3 coralLagoonCol = lerp(float3(0.06, 0.56, 0.72), float3(0.14, 0.82, 0.86), saturate(shallowReef * 0.65 + innerLagoon * 0.45)) * (0.94 + 0.55 * causticNet);
float horizonFilm = tropHorizon * 0.22;
float3 horizonAzureCol = float3(0.18, 0.48, 0.76);
float tropFilmMask = saturate(reefFilm + horizonFilm * (1.0 - reefFilm));
float3 tropFilmCol = tropFilmMask > 1e-4 ? (coralLagoonCol * reefFilm + horizonAzureCol * horizonFilm * (1.0 - reefFilm)) / tropFilmMask : coralLagoonCol;
float3 filmCol = bedFilm > tropFilmMask ? dappledBedCol : tropFilmCol;
float filmMask = max(bedFilm, tropFilmMask);
float3 foamTint = lerp(shallowNorm * 0.45 + float3(0.32, 0.36, 0.38), float3(0.84, 0.90, 0.94), 0.74) * lerp(0.55, 1.0, totalFoam);
// Aerated water catches the cold diffuse sky inside the storm.
float3 blownFoam = float3(.568,.803,.913) * (.57 + .39*totalFoam + .13*cells);
foamTint = lerp(foamTint,blownFoam,.88*offshoreWind);
foamTint = lerp(foamTint, float3(0.94, 0.97, 0.99) * lerp(0.72, 1.0, totalFoam), tropicalReef);
float totalOpac = saturate(totalFoam + filmMask * (1.0 - totalFoam));
BaseCol = totalOpac > 1e-4 ? (foamTint * totalFoam + filmCol * filmMask * (1.0 - totalFoam)) / totalOpac : float3(0.0, 0.0, 0.0);
Opacity = totalOpac;
float waterRough = lerp(.064, .097, isFresh) - sparkle * lerp(.014,.018,tropicalReef) - fresnel * .009;
waterRough += .043*shallowFresh + .077*riffle + .046*stream + .049*edge + .059*gale;
waterRough += .044*gale*exposure + .112*offshoreWind*smoothstep(51000.,157000.,Dist)
             * (1. - smoothstep(840000.,2400000.,Dist));
waterRough += .155*fringe*(1.-wet);
float meanRoughness = lerp(.264,.293,isFresh) + .091*offshoreWind;
waterRough = max(waterRough, meanRoughness*softRipples+.059*softSwell);
Rough = lerp(clamp(waterRough,.024,.42), .54 + .093*offshoreWind + .11*cells, totalFoam);
Reflectivity = lerp(.36, .028, fringe*(1.-wet)) * (1.-.36*offshoreWind*totalFoam);
Emissive = float3(0.0, 0.0, 0.0);

// Optional molten lava ocean mode when LavaOcean > 0.5.
if (LavaOcean > 0.5)
{
    float crust = abs(Tone.At(P + east * Time * 12.0, 620.0, 31.0) * 2.0 - 1.0) * 0.65
                + abs(Tone.At(P - north * Time * 8.0, 190.0, 32.0) * 2.0 - 1.0) * 0.35;
    float molten = 1.0 - smoothstep(0.04, 0.28, crust);
    float hotCore = 1.0 - smoothstep(0.01, 0.10, crust);
    BaseCol = lerp(float3(0.018, 0.014, 0.016), float3(0.12, 0.04, 0.01), molten);
    Opacity = 1.0;
    Rough = lerp(0.62, 0.25, molten);
    Emissive = float3(24000.0, 3600.0, 240.0) * molten + float3(38000.0, 19000.0, 3400.0) * hotCore;
}
else if (ShelfBlend > .0001)
{
    float roughOffshore = 0.;
    float3 farResponse = Coast.Albedo(up, Sounding, BasinDepth, Fresh, SeaRadiusKm,
                                     BasinColor.rgb, ShelfColor.rgb, roughOffshore);
    BaseCol = lerp(BaseCol, farResponse, ShelfBlend);
    Rough = lerp(Rough, roughOffshore, ShelfBlend);
    Opacity = lerp(Opacity, 1., ShelfBlend);
    outN = normalize(lerp(outN, up, ShelfBlend));
}
return outN;
"""


def build_sea():
    """The sea: Unreal's SingleLayerWater shading with animated multi-octave waves, sunlit crest
    foam, crystal inland lakes/rivers with shallow mossy-stone clarity, and DeepColor/ShallowColor-driven lagoons."""
    material, path = material_asset(ROOT, "M_Sea", fresh=True)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
    material.set_editor_property("tangent_space_normal", False)

    def vparam(name, default, y):
        node = expr(material, unreal.MaterialExpressionVectorParameter, -900, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(default[0], default[1], default[2], 1.0))
        return node

    def sparam(name, default, y):
        node = expr(material, unreal.MaterialExpressionScalarParameter, -900, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", default)
        return node

    vn = expr(material, unreal.MaterialExpressionVertexNormalWS, -1200, 260)
    cam_vec = expr(material, unreal.MaterialExpressionCameraVectorWS, -1200, 340)
    world = expr(material, unreal.MaterialExpressionWorldPosition, -1200, 420)
    camera = expr(material, unreal.MaterialExpressionCameraPositionWS, -1200, 520)
    distance = expr(material, unreal.MaterialExpressionDistance, -1000, 520)
    connect(world, "", distance, "A")
    connect(camera, "", distance, "B")
    time = expr(material, unreal.MaterialExpressionTime, -1200, 620)
    fresh = expr(material, unreal.MaterialExpressionVertexColor, -1200, 720)
    if hasattr(unreal, "MaterialExpressionSceneDepthWithoutWater"):
        scene_depth = expr(material, unreal.MaterialExpressionSceneDepthWithoutWater, -1200, 780)
        pixel_depth = expr(material, unreal.MaterialExpressionPixelDepth, -1200, 840)
        water_depth = expr(material, unreal.MaterialExpressionSubtract, -1000, 810)
        connect(scene_depth, "", water_depth, "A")
        connect(pixel_depth, "", water_depth, "B")
    else:
        water_depth = constant(material, 300.0, 810)

    drift = expr(material, unreal.MaterialExpressionTextureCoordinate, -1240, 2570)
    drift.set_editor_property("coordinate_index", 3)
    water_axes = shelf_inputs(material, fresh) + [("BedStep",fresh,"A")]
    air = vparam("WindSea", (0., 0., 0.), 2840)
    lava = sparam("LavaOcean", 0.0, 1080)
    waves = custom_node(
        material, SEA_DISPLACEMENT, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
        [("Fresh", fresh, "R"), ("Time", time, ""), ("Dist", distance, ""),
         ("WindSea", air, ""), ("LavaOcean", lava, "")]
        + [item for item in water_axes if item[0] in ("AxisEast", "AxisNorth", "AxisPole", "Sounding", "SeaRadiusKm", "BedStep")],
        -340, 2860)
    connect_property(waves, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    sea = custom_node(
        material, SEA_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
        [("VN", vn, ""), ("CamVec", cam_vec, ""), ("Time", time, ""), ("Dist", distance, ""),
         ("Fresh", fresh, "R"), ("WaterDepth", water_depth, ""), ("Drift", drift, ""),
         ("DeepColor", vparam("DeepColor", (0.015, 0.055, 0.14), 880), ""),
         ("ShallowColor", vparam("ShallowColor", (0.06, 0.26, 0.32), 980), ""),
         ("LavaOcean", lava, ""), ("WindSea", air, ""),
         ("SeaScattering", vparam("SeaScattering", (0.00010, 0.00032, 0.00048), 1180), ""),
         ("SeaAbsorption", vparam("SeaAbsorption", (0.01100, 0.00260, 0.00130), 1280), ""),
         ("SlopeFilter", sparam("SlopeFilter", 1., 1520), ""),
         ("ShelfBlend", sparam("ShelfBlend", 0., 1400), "")] + water_axes,
        -350, 450,
        extra_outputs=(("BaseCol", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                       ("Rough", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                       ("Opacity", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                       ("Emissive", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                       ("Scatter", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                       ("Absorb", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                       ("Reflectivity", unreal.CustomMaterialOutputType.CMOT_FLOAT1)))
    connect_property(sea, "", unreal.MaterialProperty.MP_NORMAL)
    connect_property(sea, "BaseCol", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(sea, "Rough", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(sea, "Reflectivity", unreal.MaterialProperty.MP_SPECULAR)
    connect_property(sea, "Opacity", unreal.MaterialProperty.MP_OPACITY)
    connect_property(sea, "Emissive", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    water = expr(material, unreal.MaterialExpressionSingleLayerWaterMaterialOutput, 60, 820)
    connect(sea, "Scatter", water, "ScatteringCoefficients")
    connect(sea, "Absorb", water, "AbsorptionCoefficients")
    connect(constant(material, 0.24, 1020), "", water, "PhaseG")
    finish(material, path)
    unreal.log(f"[content] built {path}")


# Clouds. The engine marches rays through the cloud layer and asks this for the density at each
# step. Everything is worked out from noise in the planet's own space, so clouds look the same
# anywhere on the sphere (the engine's stock cloud material projects flat maps straight down,
# which only works on a flat world).
#   WP  position of the step, centimetres from the planet's centre
#   H   0 at the cloud base, 1 at the top of the layer
CLOUD_CODE = TONE_HLSL + r"""
struct FCloudWind
{
    float3 Hash3(float3 p)
    {
        p = frac(p * float3(0.1031, 0.1030, 0.0973));
        p += dot(p, p.yxz + 33.33);
        return frac((p.xxy + p.yxx) * p.zyx);
    }
    float3 At(float3 x)
    {
        float3 i = floor(x);
        float3 f = frac(x);
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(lerp(Hash3(i), Hash3(i + float3(1, 0, 0)), f.x),
                         lerp(Hash3(i + float3(0, 1, 0)), Hash3(i + float3(1, 1, 0)), f.x), f.y),
                    lerp(lerp(Hash3(i + float3(0, 0, 1)), Hash3(i + float3(1, 0, 1)), f.x),
                         lerp(Hash3(i + float3(0, 1, 1)), Hash3(i + float3(1, 1, 1)), f.x), f.y), f.z);
    }
};
FCloudWind Wind;
// Guard out-of-layer height values so grazing shell intersections never produce negative/NaN extinction.
if (H <= 0.0 || H >= 1.0)
{
    return 0.0;
}
float h = saturate(H);
// LWC-safe distance from camera in metres (computed in double precision via MaterialExpressionDistance).
float camDistM = max(CamDistCm, 0.0) * 0.01;
// Distinguish surface/aerial views from orbital views using camera altitude relative to the cloud shell
// (planet radius cancels out automatically across Arden 640 km, Pelagos 510 km, Kharis 380 km, Vesper 210 km).
float3 relWP = WP - PlanetCenter.rgb;
float3 relCam = Cam - PlanetCenter.rgb;
float camAboveCloudM = (length(relCam) - length(relWP)) * 0.01;
float inOrbit = smoothstep(18000.0, 65000.0, camAboveCloudM);
// Smoothly fade cloud extinction to 0 before the extreme grazing horizon limb (29..52.5 km) on
// surface/aerial views so grazing rays never draw a dark/black horizon strip, while keeping
// overhead/mid-distance clouds lush and orbital cloud decks intact.
float horizonFade = lerp(1.0 - smoothstep(29000.0, 52500.0, camDistM), 1.0, inOrbit);
if (horizonFade <= 0.001)
{
    return 0.0;
}

float3 p = relWP * 0.01;
p += float3(1.0, 0.25, 0.0) * Time * 14.0;
// Gentle upper-level wind shear leans cumulus turrets organically across the sky.
p += float3(1.0, 0.25, 0.0) * (h * h * 680.0);
float away = camDistM;
float far = away * 0.0035;
#define SEEN(size) smoothstep(0.6, 2.4, (size) / max(far, 1.0))
float3 q = p;
q.z *= 1.65;
float orbit = smoothstep(40000.0, 500000.0, away) * inOrbit;
// Slightly raise surface-view threshold so Arden gets dramatic broken puffy sunlit cumulus with
// crisp blue sky rather than heavy overcast ceilings, while orbital views stay lush and banded.
float effThreshold = CloudThreshold + 0.045 * (1.0 - orbit) - 0.11 * orbit;
float seen7 = SEEN(7000.0);
float seen26 = SEEN(2600.0);
float seen720 = SEEN(720.0);
float seen240 = SEEN(240.0);
float sculpt = lerp(0.10, 0.26, smoothstep(0.10, 0.65, h));
float heightTaper = lerp(1.0, 0.84, smoothstep(0.20, 1.0, h));
float puffMost = seen720 > 0.0 ? 0.62 * lerp(0.55, 1.0, seen720) + 0.38 * lerp(0.55, 1.0, seen240) : 0.55;
float maxDetail = 0.36 * (0.5 + 0.5 * seen7) + 0.24 * (0.5 + 0.5 * seen26) + (puffMost - 0.45) * sculpt;

// Fast Stage-1 early-out: check macro weather systems BEFORE the expensive second Wind.At & 30 km noise.
float3 qMacro = q + (Wind.At(p / 210000.0 + 61.0) - 0.5) * 230000.0;
float systems = 0.55 * Tone.Noise(qMacro / 300000.0 + 41.0) + 0.45 * Tone.Noise(qMacro / 110000.0 + 23.0);
float overcast = clamp((systems - 0.56) * 2.2, -0.48, 0.06);
if ((0.40 + overcast + maxDetail) * heightTaper <= effThreshold + 0.002)
{
    return 0.0;
}

// Fast Stage-2 early-out: second wind warp + 30 km broad deck before 7.2 km / 2.65 km weather & puffs.
q = qMacro + (Wind.At(p / 52000.0 + 31.0) - 0.5) * 36000.0;
float broad = 0.40 * Tone.Noise(q / 30000.0 + 5.0);
if ((broad + overcast + maxDetail) * heightTaper <= effThreshold + 0.002)
{
    return 0.0;
}

float weather = 0.36 * (seen7 > 0.0 ? lerp(0.5, Tone.Noise(p / 7200.0), seen7) : 0.5)
              + 0.24 * (seen26 > 0.0 ? lerp(0.5, Tone.Noise(p / 2650.0 + 17.0), seen26) : 0.5)
              + broad + overcast;

// Fast Stage-3 early-out: skip expensive 720 m / 240 m high-frequency puff noise on clear sky steps!
if ((weather + (puffMost - 0.45) * sculpt) * heightTaper <= effThreshold + 0.002)
{
    return 0.0;
}

// Smooth C-infinity rounded cumulus puffs (4*n*(1-n) avoids sharp blocky V-creases of abs()).
float puffs = 0.55;
if (seen720 > 0.0)
{
    float n1 = Tone.Noise(p / 720.0 + 3.0);
    float b1 = 4.0 * n1 * (1.0 - n1);
    float b2 = 0.55;
    if (seen240 > 0.0)
    {
        float n2 = Tone.Noise(p / 240.0 + 9.0);
        b2 = 4.0 * n2 * (1.0 - n2);
    }
    puffs = 0.62 * lerp(0.55, b1, seen720) + 0.38 * lerp(0.55, b2, seen240);
}

// Convective cumulus silhouette: crisp flat condensation base, full rounded billowing tops,
// and wispy upper-layer anvil taper for strong weather cells.
float tower = smoothstep(effThreshold - 0.04, effThreshold + 0.26, weather);
float baseProfile = smoothstep(0.0, 0.09 + 0.07 * (1.0 - tower), h);
float topProfile = 1.0 - smoothstep(lerp(0.46, 0.84, tower), 1.0, h);
float body = (weather + (puffs - 0.45) * sculpt) * heightTaper;
float edge = max(0.065 + 0.095 * (1.0 - seen7) + 0.16 * orbit, 1e-4);
float d = saturate((body - effThreshold) / edge) * baseProfile * topProfile;
if (d <= 0.001)
{
    return 0.0;
}
// Soft wispy thinning on outer fringes & near layer ceiling (strictly ascending smoothsteps, NaN-safe).
d = pow(max(d, 0.0), lerp(1.18, 0.92, tower)) * smoothstep(0.0, 0.04, h) * (1.0 - smoothstep(0.92, 1.0, h));
d *= lerp(1.0, 0.07 * (0.35 + 0.65 * d), orbit);
return max(d * horizonFade * CloudDensity, 0.0);
"""
CLOUD_THRESHOLD = 0.63
CLOUD_DENSITY = 0.045


def build_clouds():
    material, path = material_asset(ROOT, "M_Clouds", fresh=True)
    material.set_editor_property("material_domain", unreal.MaterialDomain.MD_VOLUME)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)

    def sparam(name, default, y):
        node = expr(material, unreal.MaterialExpressionScalarParameter, -900, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", default)
        return node

    def vparam(name, default, y):
        node = expr(material, unreal.MaterialExpressionVectorParameter, -900, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(default[0], default[1], default[2], 1.0))
        return node

    world = expr(material, unreal.MaterialExpressionWorldPosition, -900, 0)
    layer = expr(material, unreal.MaterialExpressionCloudSampleAttribute, -900, 150)
    cam = expr(material, unreal.MaterialExpressionCameraPositionWS, -900, 300)
    cam_dist = expr(material, unreal.MaterialExpressionDistance, -700, 300)
    connect(world, "", cam_dist, "A")
    connect(cam, "", cam_dist, "B")
    time = expr(material, unreal.MaterialExpressionTime, -900, 420)
    density = custom_node(material, CLOUD_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                          [("WP", world, ""), ("H", layer, "NormAltitudeInLayer"), ("Cam", cam, ""),
                           ("CamDistCm", cam_dist, ""), ("Time", time, ""),
                           ("CloudThreshold", sparam("CloudThreshold", CLOUD_THRESHOLD, 520), ""),
                           ("CloudDensity", sparam("CloudDensity", CLOUD_DENSITY, 620), ""),
                           ("PlanetCenter", vparam("PlanetCenter", (0.0, 0.0, 0.0), 720), "")], -400, 150)
    connect_property(vparam("CloudTint", (0.99, 0.99, 0.98), -120), "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(density, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)

    advanced = expr(material, unreal.MaterialExpressionVolumetricAdvancedMaterialOutput, 0, 400)
    advanced.set_editor_property("const_phase_g", 0.72)
    advanced.set_editor_property("const_phase_g2", -0.30)
    advanced.set_editor_property("const_phase_blend", 0.42)
    advanced.set_editor_property("multi_scattering_approximation_octave_count", 2)
    advanced.set_editor_property("const_multi_scattering_contribution", 0.90)
    advanced.set_editor_property("const_multi_scattering_occlusion", 0.24)
    advanced.set_editor_property("const_multi_scattering_eccentricity", 0.55)
    advanced.set_editor_property("ground_contribution", True)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_VOLUMETRIC_CLOUD, True)
    finish(material, path)
    unreal.log(f"[content] built {path}")


# --- space ---------------------------------------------------------------------------------

# The sky of stars. NASA's Deep Star Maps 2020 is a picture of the whole sky laid out by right
# ascension and declination; this draws it on the inside of a dome far beyond everything else,
# looked up by the direction of view (so the dome's own shape and seams never show). During a
# hyperspace jump the stars are drawn out into streaks away from the point the ship is heading for.
STARS_CODE = r"""
struct FStarSky
{
    float Hash(float3 p)
    {
        p = frac(p * float3(0.1031, 0.1030, 0.0973));
        p += dot(p, p.yzx + 33.33);
        return frac((p.x + p.y) * p.z);
    }
    float Noise(float3 p)
    {
        float3 cell = floor(p);
        float3 f = frac(p);
        f = f * f * (3.0 - 2.0 * f);
        float a = lerp(lerp(Hash(cell), Hash(cell + float3(1, 0, 0)), f.x), lerp(Hash(cell + float3(0, 1, 0)), Hash(cell + float3(1, 1, 0)), f.x), f.y);
        float b = lerp(lerp(Hash(cell + float3(0, 0, 1)), Hash(cell + float3(1, 0, 1)), f.x), lerp(Hash(cell + float3(0, 1, 1)), Hash(cell + float3(1, 1, 1)), f.x), f.y);
        return lerp(a, b, f.z);
    }
    float Cloud(float3 p)
    {
        return Noise(p) * 0.5 + Noise(p * 2.03 + 11.3) * 0.27 + Noise(p * 4.11 + 5.7) * 0.15 + Noise(p * 8.3 + 2.1) * 0.08;
    }
    // One layer of stars. The sky is cut into squares on each face of a cube about the eye, and a square may
    // hold one star, somewhere inside it: so each is a sharp point of its own whatever the picture's size, where
    // a photograph of the sky is a smear of them. Fewer squares hold one toward a face's corners, where the
    // squares are smaller on the sky, so there are as many stars to the degree everywhere.
    float3 Layer(float3 d, float cells, float share, float seed, float sigma, float crowd)
    {
        float3 a = abs(d);
        float2 uv;
        float face;
        if (a.x >= a.y && a.x >= a.z) { uv = d.yz / a.x; face = d.x > 0.0 ? 0.0 : 1.0; }
        else if (a.y >= a.z) { uv = d.zx / a.y; face = d.y > 0.0 ? 2.0 : 3.0; }
        else { uv = d.xy / a.z; face = d.z > 0.0 ? 4.0 : 5.0; }
        float2 cell = floor(uv * cells);
        float3 key = float3(cell, face * 17.0 + seed);
        float2 at = (cell + 0.12 + 0.76 * float2(Hash(key + 0.31), Hash(key + 7.77))) / cells;
        if (Hash(key + 3.1) > share * crowd * pow(1.0 + dot(at, at), -1.5))
        {
            return float3(0.0, 0.0, 0.0);
        }
        float3 s;
        if (face < 1.5) { s = float3(face < 0.5 ? 1.0 : -1.0, at.x, at.y); }
        else if (face < 3.5) { s = float3(at.y, face < 2.5 ? 1.0 : -1.0, at.x); }
        else { s = float3(at.x, at.y, face < 4.5 ? 1.0 : -1.0); }
        float3 off = d - normalize(s);
        float r2 = dot(off, off) / (sigma * sigma);
        // Sample a steep magnitude distribution. Only the brightest few
        // have enough scattered light to form a discernible halo.
        float flux = min(pow(max(Hash(key + 5.5), 1e-4), -.68), 31.);
        float lens = smoothstep(4., 27., flux);
        float w = exp(-r2 * (.50 - .14 * lens))
                + lens * (.041 * exp(-r2 * .113) + .0045 * exp(-r2 * .024));
        // Their colours, by how hot they burn: ember orange, through white, to blue-white.
        float heat = Hash(key + 9.2);
        float3 tint = heat < 0.5 ? lerp(float3(1.0, 0.62, 0.36), float3(1.0, 0.95, 0.88), heat * 2.0) : lerp(float3(1.0, 0.95, 0.88), float3(0.66, 0.78, 1.0), heat * 2.0 - 1.0);
        return tint * flux * w;
    }
};
FStarSky Sky;
float3 d = normalize(-V);
float3 ahead = normalize(Ahead.rgb + float3(0.0, 0.0, 1e-6));
// The Gaia background plate (NASA SVS, Deep Star Maps 2020) omits bright
// foreground stars. Keep its dust lanes sharp without turning individual
// point sources into white discs. Choose the mip from the solid angle of a
// pixel, independent of longitude wrap and robust at high latitudes.
float pix = max(length(ddx(d)), length(ddy(d)));
float footprint = pix * (8192.0 / 6.2831853);
float lod = clamp(log2(max(footprint, 1.)) - .52, 0., 6.);
float3 sum = 0.;
int steps = Warp > .002 ? 14 : 1;
for (int i = 0; i < steps; ++i)
{
    float3 di = normalize(lerp(d, ahead, Warp * .42 * i / 14.));
    float2 uv = float2(.5 - atan2(di.y, di.x) / 6.2831853, acos(clamp(di.z, -1., 1.)) / 3.14159265);
    sum += Texture2DSampleLevel(TStars, TStarsSampler, uv, lod + Warp * 1.25).rgb;
}
float3 photo = max(sum / steps, 0.);
float lum = dot(photo, float3(.2126, .7152, .0722));
float lane = smoothstep(.002, .053, lum);
float3 tone = lerp(float3(.52,.72,1.11), float3(1.01,.96,.91), lane);
float3 c = photo * tone * ((.22 + .43 * lane) / (1. + 9. * lum));
// A faint veil of glowing gas across one quarter of the sky, where a cloud of it lies near this system:
// teal where it is thin, rose in its knots.
float3 veilWay = normalize(float3(-0.55, 0.62, 0.42));
float within = smoothstep(0.5, 1.0, dot(d, veilWay) * 0.72 + 0.34 * Sky.Noise(d * 1.7 + 4.0));
if (within > 0.001)
{
    float gas = Sky.Cloud(d * 3.1 + float3(1.7, 9.2, 4.4));
    float knots = Sky.Cloud(d * 6.7 + float3(8.1, 2.3, 6.6));
    float wisps = smoothstep(.48, .76, gas);
    float cavern = smoothstep(.38, .72, gas + .48*(knots-.5));
    c += within * wisps * float3(.0016,.0068,.011) * (.45+.55*cavern);
    c += within * smoothstep(.55,.84,knots) * wisps * float3(.012,.002,.004);
    c *= 1. - .61 * within * (1.-cavern) * smoothstep(.36,.68,knots);
}
// Reconstruct at the display scale. Small cubemap captures used for ambient
// lighting see area-averaged energy instead of oversized stars.
float sigma = max(pix * .46, .000144);
float keep = min(1., (.00086 * .00086) / (sigma * sigma));
float crowd = .44 + 1.22 * smoothstep(.0028,.041,lum);
float3 stars = Sky.Layer(d, 36., .295, 1., sigma, min(crowd,1.18)) * .205
             + Sky.Layer(d, 101., .31, 2., sigma, crowd) * .037;
c += stars * keep * (1. - saturate(Warp * 2.3));
c = lerp(c, c * float3(.68,.93,1.6) * 5.2 + dot(c, float3(.4,.4,.4)), saturate(Warp));
// A dome like this stands in for the engine's own sky, so the air's glow is added here: the
// blue of day from the ground, the thin bright rim of the planet from space.
return c * Brightness + Air;
"""

# The sun's surface: Solar System Scope's map of the photosphere, twice over, drifting across
# itself so the granulation seems to boil; dimmer and redder toward the limb, as the real sun is.
SUN_CODE = r"""
float3 a = Texture2DSample(TSun, TSunSampler, UV + float2(Time * 0.0006, 0.0)).rgb;
float3 b = Texture2DSample(TSun, TSunSampler, UV + float2(0.37 - Time * 0.0004, Time * 0.00015)).rgb;
float3 c = a * 0.62 + b * 0.62;
c = c * c * 1.35 + c * 0.25;   // more contrast between bright cells and dark lanes
float facing = saturate(dot(normalize(N), normalize(V)));
float limb = pow(facing, 0.5);
return c * lerp(float3(0.30, 0.16, 0.06), float3(1.0, 1.0, 1.0), limb) * Brightness;
"""

# The glow round the sun: a card facing the camera, six sun-widths across, brightest at the
# sun's edge and falling away, with faint streamers.
CORONA_CODE = r"""
float2 p = (UV - 0.5) * 2.0;
float r = length(p) * 60.0;            // in sun radii from the centre
float angle = atan2(p.y, p.x);
float rays = 0.72 + 0.28 * sin(angle * 9.0 + sin(angle * 4.0) * 2.0) * sin(angle * 17.0 + 1.3);
float past = max(r - 1.0, 0.0);
float glow = exp(-past * 1.9) * 0.9 + exp(-past * 0.62) * 0.16 * rays;
// The glare of it in the eye (or the lens): a wide soft veil, and six fine spikes.
glow += 0.06 / (1.0 + past * past * 0.035);
float spikes = 0.0;
for (int i = 0; i < 3; ++i)
{
    float across = abs(sin(angle - 0.26 - i * 1.0471976)) * r;
    spikes += exp(-across * across * 14.0);
}
glow += spikes * 0.03 / (1.0 + past * 0.45);
glow *= smoothstep(60.0, 36.0, r);     // gone before the card's edge
return float3(1.0, 0.86, 0.66) * glow * Brightness;
"""

# The giant: Solar System Scope's map of Jupiter with its colours turned about, so it is a cold
# blue-green world of its own and not that one.
GIANT_CODE = r"""
float3 c = Texture2DSample(TGiant, TGiantSampler, UV).rgb;
c = c.bgr;
float g = dot(c, float3(0.3, 0.5, 0.2));
c = lerp(float3(g, g, g), c, 0.85) * float3(0.36, 0.45, 0.50);
// The shadow of its rings across it: from each point, toward the sun, through the plane the rings lie in.
float3 p = Rel / Radius;                 // in the giant's radii
float3 s = normalize(Sun.rgb);
float3 n = normalize(Axis.rgb);
float down = dot(s, n);
float t = -dot(p, n) / (abs(down) < 1e-4 ? 1e-4 : down);
float u = (length(p + s * t) - 1.25) / (2.3 - 1.25);
float ring = (t > 0.0 && u > 0.0 && u < 1.0) ? Texture2DSampleLevel(TRing, TRingSampler, float2(u, 0.5), 0).a : 0.0;
c *= 1.0 - 0.8 * ring;
// Its air, seen edge on round the limb: a thin blue-white haze on the sunlit side.
float edge = pow(1.0 - saturate(dot(normalize(N), normalize(V))), 3.5);
Haze = float3(0.45, 0.68, 1.0) * edge * saturate(dot(normalize(N), s) + 0.25) * 9000.0 * Brightness;
// (And the day side dims toward the edge, as a deep air does.)
return c * (1.0 - 0.35 * edge);
"""

# Its rings: a card through its middle. How dense and what colour the ring is at each distance
# comes from a strip of picture; the giant's own shadow falls across the far side.
RING_CODE = r"""
float3 p = Rel / Radius;                 // in the giant's radii
float r = length(p);
float u = (r - 1.25) / (2.3 - 1.25);
float4 t = Texture2DSampleLevel(TRing, TRingSampler, float2(saturate(u), 0.5), 0);
Alpha = (u > 0.0 && u < 1.0) ? t.a : 0.0;
float3 s = normalize(Sun.rgb);
float along = dot(p, s);
float off = length(p - s * along);
float lit = along < 0.0 ? smoothstep(0.97, 1.04, off) : 1.0;
return t.rgb * lerp(0.015, 1.0, lit) * Brightness;
"""

BODY_CODE = r"""
float3 col = Texture2DSample(Surface, SurfaceSampler, UV).rgb * Tint.rgb;
float3 n = normalize(N);
float3 v = normalize(V);
float ndotv = saturate(dot(n, v));
float ndots = dot(n, normalize(Sun.rgb));
float day = smoothstep(-0.18, 0.28, ndots);

// Multi-layered swirled orbital cloud belts & wisps when CloudAmount > 0.
float warp = sin(UV.y * 17.0 + sin(UV.x * 9.0) * 1.6) * 0.14;
float uSwirl = UV.x + warp;
float band1 = sin(uSwirl * 31.0 + sin(UV.y * 21.0) * 1.5) * cos(UV.y * 19.0 - uSwirl * 13.0);
float band2 = sin(uSwirl * 73.0 - UV.y * 43.0 + band1 * 1.4) * 0.5 + 0.5;
float wisps = sin(UV.x * 137.0 + UV.y * 83.0) * 0.5 + 0.5;
float cloudField = (band1 * 0.5 + 0.5) * 0.52 + band2 * 0.34 + wisps * 0.14;
float clouds = smoothstep(0.32, 0.78, cloudField) * saturate(CloudAmount);
// Subtle cloud shadow offset slightly on sunlit side + bright sunlit cloud tops.
col = lerp(col, float3(0.86, 0.88, 0.92), clouds * 0.76);

// Sunlit Fresnel atmospheric limb halo + warm Rayleigh sunset twilight along terminator.
float rim = pow(max(1.0 - ndotv, 0.0001), 3.1);
float twilight = smoothstep(-0.24, 0.04, ndots) * (1.0 - smoothstep(0.04, 0.36, ndots));
float3 limbColor = lerp(AtmoTint.rgb, AtmoTint.rgb * float3(1.55, 0.72, 0.42), twilight * 0.58);
float limb = rim * day * saturate(AtmoStrength);
Haze = limbColor * limb * 4600.0 + AtmoTint.rgb * float3(1.4, 0.62, 0.30) * twilight * rim * saturate(AtmoStrength) * 1400.0;

// Ocean specular glint on dark/low albedo areas when OceanSpec > 0.
float dark = 1.0 - smoothstep(0.18, 0.42, dot(col, float3(0.3, 0.59, 0.11)));
Rough = lerp(0.94, 0.24, dark * saturate(OceanSpec) * (1.0 - clouds * 0.88));
return col;
"""

SPACE_VERSION = "11"
MILKYWAY_SOURCE = "milkyway_2020_8k.exr"


def import_galaxy():
    """Keep the diffuse sky in scene-linear HDR. Foreground stars are sampled separately."""
    name = "T_GalacticDust"
    folder = "/Game/Space"
    path = f"{folder}/{name}"
    file_path = os.path.join(PROJECT, "SourceAssets", "space", MILKYWAY_SOURCE)
    if not ASSETS.does_asset_exist(path):
        if not os.path.exists(file_path):
            raise RuntimeError(f"Run Tools/assets/fetch_space.py for {file_path}")
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", file_path)
        task.set_editor_property("destination_path", folder)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", False)
        TOOLS.import_asset_tasks([task])
    texture = ASSETS.load_asset(path)
    if not isinstance(texture, unreal.Texture2D):
        raise RuntimeError(f"Expected an equirectangular HDR map at {path}, got {texture}")
    settings = {
        "srgb": False,
        "compression_settings": unreal.TextureCompressionSettings.TC_HDR_COMPRESSED,
        "virtual_texture_streaming": False,
        "address_x": unreal.TextureAddress.TA_WRAP,
        "address_y": unreal.TextureAddress.TA_CLAMP,
        "never_stream": True,
    }
    for prop, value in settings.items():
        if texture.get_editor_property(prop) != value:
            texture.set_editor_property(prop, value)
    if not ASSETS.save_loaded_asset(texture, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {path}")
    return texture


def build_space():
    """The dome of stars, the sun and its glow."""
    folder = "/Game/Space"
    source = os.path.join(PROJECT, "SourceAssets", "space")
    sphere_path = os.path.join(PROJECT, "SourceAssets", "generated", "space", "sphere.glb")
    for needed in (os.path.join(source, MILKYWAY_SOURCE), os.path.join(source, "8k_sun.jpg"), sphere_path):
        if not os.path.exists(needed):
            raise RuntimeError(f"{needed} is missing; run Tools/assets/fetch_space.py and Tools/blender/make_sphere.py")
    stamp = hashlib.md5((STARS_CODE + SUN_CODE + CORONA_CODE + BODY_CODE + GIANT_CODE + RING_CODE + SPACE_VERSION).encode()).hexdigest()
    final = f"{folder}/SM_sphere"
    if up_to_date([final], stamp) and all(ASSETS.does_asset_exist(f"{folder}/{name}")
                                          for name in ("M_Stars", "M_Sun", "M_Corona", "M_Body", "M_Giant", "M_Ring", "M_Rock")):
        unreal.log("[content] space is up to date")
        return

    def parameter(material, kind, name, default, y):
        node = expr(material, kind, -900, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", default)
        return node

    def texture_object(material, texture, y):
        node = expr(material, unreal.MaterialExpressionTextureObject, -900, y)
        node.set_editor_property("texture", texture)
        sampler = unreal.MaterialSamplerType
        node.set_editor_property("sampler_type", sampler.SAMPLERTYPE_COLOR if texture.get_editor_property("srgb")
                                 else sampler.SAMPLERTYPE_LINEAR_COLOR)
        return node

    stars_texture = import_galaxy()
    sun_texture = import_texture(os.path.join(source, "8k_sun.jpg"), folder, "T_Sun", "color")

    stars, path = material_asset(folder, "M_Stars", fresh=True)
    stars.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    stars.set_editor_property("two_sided", True)
    stars.set_editor_property("is_sky", True)   # drawn behind everything, and the air is drawn over it
    glow = custom_node(stars, STARS_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("V", expr(stars, unreal.MaterialExpressionCameraVectorWS, -900, 0), ""),
                        ("TStars", texture_object(stars, stars_texture, 150), ""),
                        ("Brightness", parameter(stars, unreal.MaterialExpressionScalarParameter, "Brightness", 2500.0, 300), ""),
                        ("Warp", parameter(stars, unreal.MaterialExpressionScalarParameter, "Warp", 0.0, 400), ""),
                        ("Ahead", parameter(stars, unreal.MaterialExpressionVectorParameter, "Ahead", unreal.LinearColor(1.0, 0.0, 0.0, 0.0), 500), ""),
                        ("Air", expr(stars, unreal.MaterialExpressionSkyAtmosphereViewLuminance, -900, 650), "")],
                       -300, 100)
    connect_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish(stars, path)

    sun, path = material_asset(folder, "M_Sun", fresh=True)
    sun.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    glow = custom_node(sun, SUN_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("UV", expr(sun, unreal.MaterialExpressionTextureCoordinate, -900, 0), ""),
                        ("TSun", texture_object(sun, sun_texture, 150), ""),
                        ("Time", expr(sun, unreal.MaterialExpressionTime, -900, 300), ""),
                        ("N", expr(sun, unreal.MaterialExpressionVertexNormalWS, -900, 400), ""),
                        ("V", expr(sun, unreal.MaterialExpressionCameraVectorWS, -900, 500), ""),
                        ("Brightness", parameter(sun, unreal.MaterialExpressionScalarParameter, "Brightness", 2000000.0, 600), "")],
                       -300, 100)
    connect_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish(sun, path)

    corona, path = material_asset(folder, "M_Corona", fresh=True)
    corona.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    corona.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    corona.set_editor_property("two_sided", True)
    glow = custom_node(corona, CORONA_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("UV", expr(corona, unreal.MaterialExpressionTextureCoordinate, -900, 0), ""),
                        ("Brightness", parameter(corona, unreal.MaterialExpressionScalarParameter, "Brightness", 60000.0, 300), "")],
                       -300, 100)
    connect_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    finish(corona, path)

    # The other bodies: rock (a moon, a scorched world), the giant, and its rings.
    moon_texture = import_texture(os.path.join(source, "4k_ceres_fictional.jpg"), folder, "T_Moon", "color")
    import_texture(os.path.join(source, "4k_makemake_fictional.jpg"), folder, "T_Cinder", "color")
    giant_texture = import_texture(os.path.join(source, "8k_jupiter.jpg"), folder, "T_Giant", "color")
    ring_texture = import_texture(os.path.join(source, "8k_saturn_ring_alpha.png"), folder, "T_Ring", "color")

    body, path = material_asset(folder, "M_Body", fresh=True)
    surface = expr(body, unreal.MaterialExpressionTextureObjectParameter, -900, 0)
    surface.set_editor_property("parameter_name", "Surface")
    surface.set_editor_property("texture", moon_texture)
    surface.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    planet_node = custom_node(
        body, BODY_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
        [("UV", expr(body, unreal.MaterialExpressionTextureCoordinate, -900, -100), ""),
         ("Surface", surface, ""),
         ("Tint", parameter(body, unreal.MaterialExpressionVectorParameter, "Tint", unreal.LinearColor(0.6, 0.6, 0.6, 1.0), 150), ""),
         ("AtmoTint", parameter(body, unreal.MaterialExpressionVectorParameter, "AtmoTint", unreal.LinearColor(0.32, 0.58, 1.0, 1.0), 270), ""),
         ("AtmoStrength", parameter(body, unreal.MaterialExpressionScalarParameter, "AtmoStrength", 0.0, 390), ""),
         ("OceanSpec", parameter(body, unreal.MaterialExpressionScalarParameter, "OceanSpec", 0.0, 480), ""),
         ("CloudAmount", parameter(body, unreal.MaterialExpressionScalarParameter, "CloudAmount", 0.0, 570), ""),
         ("Sun", parameter(body, unreal.MaterialExpressionVectorParameter, "Sun", unreal.LinearColor(1.0, 0.0, 0.0, 0.0), 660), ""),
         ("N", expr(body, unreal.MaterialExpressionVertexNormalWS, -900, 780), ""),
         ("V", expr(body, unreal.MaterialExpressionCameraVectorWS, -900, 880), "")],
        -300, 100,
        extra_outputs=[("Haze", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                       ("Rough", unreal.CustomMaterialOutputType.CMOT_FLOAT1)])
    connect_property(planet_node, "return", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(planet_node, "Haze", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_property(planet_node, "Rough", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(constant(body, 0.25, 600), "", unreal.MaterialProperty.MP_SPECULAR)
    finish(body, path)

    giant, path = material_asset(folder, "M_Giant", fresh=True)
    from_middle = expr(giant, unreal.MaterialExpressionSubtract, -900, 700)
    connect(expr(giant, unreal.MaterialExpressionWorldPosition, -1200, 650), "", from_middle, "A")
    connect(expr(giant, unreal.MaterialExpressionObjectPositionWS, -1200, 780), "", from_middle, "B")
    bands = custom_node(giant, GIANT_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                        [("UV", expr(giant, unreal.MaterialExpressionTextureCoordinate, -900, 0), ""),
                         ("TGiant", texture_object(giant, giant_texture, 150), ""),
                         ("TRing", texture_object(giant, ring_texture, 250), ""),
                         ("Rel", from_middle, ""),
                         ("Radius", parameter(giant, unreal.MaterialExpressionScalarParameter, "Radius", 6.4e8, 350), ""),
                         ("Sun", parameter(giant, unreal.MaterialExpressionVectorParameter, "Sun", unreal.LinearColor(1.0, 0.0, 0.0, 0.0), 450), ""),
                         ("Axis", parameter(giant, unreal.MaterialExpressionVectorParameter, "Axis", unreal.LinearColor(0.0, 0.0, 1.0, 0.0), 550), ""),
                         ("N", expr(giant, unreal.MaterialExpressionVertexNormalWS, -900, 850), ""),
                         ("V", expr(giant, unreal.MaterialExpressionCameraVectorWS, -900, 950), ""),
                         ("Brightness", parameter(giant, unreal.MaterialExpressionScalarParameter, "Brightness", 1.0, 1050), "")],
                        -300, 100, extra_outputs=[("Haze", unreal.CustomMaterialOutputType.CMOT_FLOAT3)])
    connect_property(bands, "return", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(bands, "Haze", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_property(constant(giant, 1.0, 500), "", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(constant(giant, 0.0, 600), "", unreal.MaterialProperty.MP_SPECULAR)
    finish(giant, path)

    ring, path = material_asset(folder, "M_Ring", fresh=True)
    ring.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    ring.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    ring.set_editor_property("two_sided", True)
    # Where the point drawn is from the giant's middle. (Taken as a difference of two places
    # in the world, which keeps its precision however far from the middle of the world it is.)
    relative = expr(ring, unreal.MaterialExpressionSubtract, -900, 0)
    connect(expr(ring, unreal.MaterialExpressionWorldPosition, -1200, -50), "", relative, "A")
    connect(expr(ring, unreal.MaterialExpressionObjectPositionWS, -1200, 80), "", relative, "B")
    lit = custom_node(ring, RING_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                      [("Rel", relative, ""),
                       ("TRing", texture_object(ring, ring_texture, 150), ""),
                       ("Radius", parameter(ring, unreal.MaterialExpressionScalarParameter, "Radius", 6.4e8, 300), ""),
                       ("Sun", parameter(ring, unreal.MaterialExpressionVectorParameter, "Sun", unreal.LinearColor(1.0, 0.0, 0.0, 0.0), 400), ""),
                       ("Brightness", parameter(ring, unreal.MaterialExpressionScalarParameter, "Brightness", 9000.0, 550), "")],
                      -300, 100, extra_outputs=[("Alpha", unreal.CustomMaterialOutputType.CMOT_FLOAT1)])
    connect_property(lit, "return", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_property(lit, "Alpha", unreal.MaterialProperty.MP_OPACITY)
    finish(ring, path)

    # Rocks adrift in space and geological scatter on bare/alien worlds (Hale ice boulders,
    # Cinder basalt, Pale regolith, Kharis sandstone). Desaturate neutralizes the warm source
    # scan before world-native Tint and Roughness are applied.
    rock, path = material_asset(folder, "M_Rock", fresh=True)
    diffuse = expr(rock, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
    diffuse.set_editor_property("parameter_name", "Diffuse")
    diffuse.set_editor_property("texture", ASSETS.load_asset("/Game/Planet/Cover/T_namaqualand_boulder_02_diff"))
    bumps = expr(rock, unreal.MaterialExpressionTextureSampleParameter2D, -700, 300)
    bumps.set_editor_property("parameter_name", "Normal")
    bumps.set_editor_property("texture", ASSETS.load_asset("/Game/Planet/Cover/T_namaqualand_boulder_02_nor_gl"))
    bumps.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    tint = parameter(rock, unreal.MaterialExpressionVectorParameter, "Tint", unreal.LinearColor(0.42, 0.40, 0.38, 1.0), 550)
    desat = parameter(rock, unreal.MaterialExpressionScalarParameter, "Desaturate", 0.0, 680)
    rough = parameter(rock, unreal.MaterialExpressionScalarParameter, "Roughness", 0.92, 780)
    rand_inst = expr(rock, unreal.MaterialExpressionPerInstanceRandom, -700, 880)
    stone = custom_node(rock,
                        "float luma = dot(Diff, float3(0.30, 0.59, 0.11)) * 1.48;\n"
                        "float3 base = lerp(Diff, float3(luma, luma, luma), saturate(Desat));\n"
                        "float3 mineral = lerp(float3(0.92, 0.96, 1.04), float3(1.08, 1.00, 0.92), Rand);\n"
                        "return base * Tint.rgb * mineral * (0.84 + 0.32 * Rand);",
                        unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                        [("Diff", diffuse, "RGB"), ("Tint", tint, ""), ("Desat", desat, ""), ("Rand", rand_inst, "")],
                        -300, 100)
    connect_property(stone, "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(bumps, "RGB", unreal.MaterialProperty.MP_NORMAL)
    connect_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    EDIT.set_base_material_usage(rock, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    finish(rock, path)

    if ASSETS.does_asset_exist(final):
        ASSETS.delete_asset(final)
        unreal.SystemLibrary.collect_garbage()
    mesh = import_mesh(sphere_path, f"{folder}/Parts")
    without_distance_field(mesh)
    exact_fallback(mesh)
    move_asset(mesh, final)
    ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
    ASSETS.save_asset(final, only_if_is_dirty=False)
    unreal.log(f"[content] built {folder}: stars, sun, corona, moon, inner world, giant and rings")


def build_prop():
    """A plain painted or metal surface for things built from code (the gun, crates, lamps):
    colour, metalness, roughness and glow are set per object by the game."""
    material, path = material_asset(ROOT, "M_Prop")

    def parameter(kind, name, default, y):
        node = expr(material, kind, -400, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", default)
        return node

    color = parameter(unreal.MaterialExpressionVectorParameter, "Color", unreal.LinearColor(0.2, 0.2, 0.2, 1.0), 0)
    glow = parameter(unreal.MaterialExpressionVectorParameter, "Glow", unreal.LinearColor(0.0, 0.0, 0.0, 1.0), 200)
    connect_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_property(parameter(unreal.MaterialExpressionScalarParameter, "Metallic", 0.0, 400), "", unreal.MaterialProperty.MP_METALLIC)
    connect_property(parameter(unreal.MaterialExpressionScalarParameter, "Roughness", 0.5, 500), "", unreal.MaterialProperty.MP_ROUGHNESS)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    finish(material, path)
    unreal.log(f"[content] built {path}")


# --- effects: gunfire, fire, shields, engines ----------------------------------------------------------
#
# Everything that glows and is gone: shots, the flash at a gun's mouth, a shot landing, a ship blowing up, the
# flare of a shield struck, the flame of an engine. Each is a plain shape (the engine's own ball, cone and flat
# card) drawn many times over by the game (ASpaceEffects), which hands every one of them its own few numbers:
# what colour, how old, how hot. All but the wreckage add their light to the picture and hide nothing.
# (Glows are in nits and far above real ones: the camera is exposed for daylight.)

# A soft ball of light: brightest where it is seen face on, fading to nothing at its edge. Drawn long and thin
# it is a shot or a spark; round, a flash or a lamp's glow.
FX_GLOW_CODE = r"""
float facing = saturate(dot(normalize(N), normalize(V)));
return Colour * pow(facing, max(Power, 0.25)) * Soft;
"""

FX_NOISE = r"""
struct FFxNoise
{
    float Hash(float3 p)
    {
        p = frac(p * float3(0.1031, 0.1030, 0.0973));
        p += dot(p, p.yzx + 33.33);
        return frac((p.x + p.y) * p.z);
    }
    float Noise(float3 p)
    {
        float3 cell = floor(p);
        float3 f = frac(p);
        f = f * f * (3.0 - 2.0 * f);
        float a = lerp(lerp(Hash(cell), Hash(cell + float3(1, 0, 0)), f.x), lerp(Hash(cell + float3(0, 1, 0)), Hash(cell + float3(1, 1, 0)), f.x), f.y);
        float b = lerp(lerp(Hash(cell + float3(0, 0, 1)), Hash(cell + float3(1, 0, 1)), f.x), lerp(Hash(cell + float3(0, 1, 1)), Hash(cell + float3(1, 1, 1)), f.x), f.y);
        return lerp(a, b, f.z);
    }
    float Cloud(float3 p)
    {
        return Noise(p) * 0.55 + Noise(p * 2.07 + 7.3) * 0.3 + Noise(p * 4.3 + 3.1) * 0.15;
    }
};
FFxNoise Fx;
"""

# A ball of fire. It billows (noise fixed to the ball, churning as it ages), is eaten away from its thin places
# first, and cools: white-hot at its heart to yellow, orange, a dull red, and out.
FX_FIRE_CODE = FX_NOISE + r"""
float facing = saturate(dot(normalize(N), normalize(V)));
float3 q = P * 1.9 + Seed * 19.0;
float billow = Fx.Cloud(q + float3(0.0, 0.0, Age * 1.3));
float fine = Fx.Noise(q * 5.3 - Age * 2.4);
float body = billow * 0.82 + fine * 0.18;
float eaten = lerp(-0.3, 0.9, Age * Age * 0.5 + Age * 0.5);
float dense = smoothstep(eaten, eaten + 0.34, body) * pow(facing, 1.25);
float heat = dense * lerp(1.2, 0.3, Age);
float3 glow = heat < 0.3 ? lerp(float3(0.0, 0.0, 0.0), float3(0.55, 0.045, 0.004), heat / 0.3)
    : heat < 0.6 ? lerp(float3(0.55, 0.045, 0.004), float3(1.0, 0.36, 0.05), (heat - 0.3) / 0.3)
    : heat < 0.9 ? lerp(float3(1.0, 0.36, 0.05), float3(1.0, 0.8, 0.36), (heat - 0.6) / 0.3)
    : lerp(float3(1.0, 0.8, 0.36), float3(1.0, 0.97, 0.9), saturate((heat - 0.9) / 0.3));
return glow * (0.12 + heat * heat * 1.1) * Bright * Soft;
"""

# The ring of a great blast, spreading: on a flat card, a thin bright band at a share of the card's half-width.
FX_RING_CODE = r"""
float r = length(UV - 0.5) * 2.0;
float width = 0.012 + 0.05 * At;
float band = exp(-pow((r - At * 0.94) / width, 2.0));
float fill = smoothstep(At * 0.94, 0.0, r) * 0.05;
return Colour * (band + fill) * pow(1.0 - At, 1.6) * step(r, 1.0);
"""

# A shield struck: a shell round the ship that shows only where it is hit and for a moment after. A hot spot at
# the place, a ripple running out from it over the shell, and the shell's own weave of cells lit by both.
FX_SHIELD_CODE = r"""
struct FFxShield
{
    // How near the edge of its six-sided cell a point is: 0 on the edge, toward 1 in the middle.
    float Cells(float2 p)
    {
        float2 r = float2(1.0, 1.7320508);
        float2 h = r * 0.5;
        float2 a = fmod(abs(p), r) - h;
        float2 b = fmod(abs(p - h), r) - h;
        float2 g = dot(a, a) < dot(b, b) ? a : b;
        g = abs(g);
        return saturate(1.0 - max(g.x, dot(g, float2(0.5, 0.8660254))) * 2.0);
    }
};
FFxShield Shield;
float3 p = normalize(P);
float3 h = normalize(Hit + float3(0.0, 0.0, 1e-5));
float angle = acos(clamp(dot(p, h), -1.0, 1.0));
float facing = saturate(dot(normalize(N), normalize(V)));
float spot = exp(-angle * angle * 55.0) * pow(1.0 - Age, 2.0);
float ripple = exp(-pow((angle - Age * 1.1) / 0.07, 2.0)) * pow(1.0 - Age, 2.0) * exp(-angle * 1.6);
// The weave, laid on the shell by whichever way it faces most.
float3 w = abs(p);
float2 flat = w.x > w.y && w.x > w.z ? p.yz : w.y > w.z ? p.zx : p.xy;
float edge = 1.0 - smoothstep(0.0, 0.12, Shield.Cells(flat * 7.0));
// (The weave shows a little way round the place, fading: the shell is otherwise unseen.)
float near = exp(-angle * angle * 9.0) * pow(1.0 - Age, 1.5);
float lit = spot * (0.8 + 0.6 * edge) + ripple * (0.15 + 0.9 * edge) + near * edge * 0.22 * (0.4 + 0.6 * facing);
return Colour * lit * Strength * Soft;
"""

# An engine's flame: a cone, its mouth at the nozzle. Hot and nearly white at the mouth and down its middle,
# thinning to its colour and to nothing at the tip, with the flicker of the burning running down it.
FX_PLUME_CODE = FX_NOISE + r"""
float along = saturate(P.z + 0.5);           // 0 at the nozzle, 1 at the tip
float facing = saturate(dot(normalize(N), normalize(V)));
float flicker = Fx.Noise(float3(P.xy * 5.0, along * 5.0 - Time * 9.0 + Colour.r * 0.00001));
float beads = 0.5 + 0.5 * sin(along * 26.0 - Time * 31.0);
float body = pow(facing, 2.4) * pow(1.0 - along, 2.2) * (0.66 + 0.4 * flicker + 0.12 * beads * (1.0 - along));
float3 hot = lerp(Colour, float3(1.0, 1.0, 1.0) * max(Colour.r, max(Colour.g, Colour.b)), pow(facing, 8.0) * pow(1.0 - along, 3.0) * 0.6);
return hot * body * Level * Soft;
"""

FX_VERSION = "2"


def build_fx():
    """What gunfire, fire, shields and engines are drawn with (see ASpaceEffects)."""
    folder = "/Game/Space/Fx"
    names = ("M_FxGlow", "M_FxFire", "M_FxRing", "M_FxShield", "M_FxPlume", "M_FxChunk")
    stamp = hashlib.md5((FX_GLOW_CODE + FX_FIRE_CODE + FX_RING_CODE + FX_SHIELD_CODE + FX_PLUME_CODE + FX_VERSION).encode()).hexdigest()
    if up_to_date([f"{folder}/{name}" for name in names], stamp):
        unreal.log("[content] effects are up to date")
        return

    def number(material, index, default, y):
        """One of the numbers the game hands each copy of the shape."""
        node = expr(material, unreal.MaterialExpressionPerInstanceCustomData, -1200, y)
        node.set_editor_property("data_index", index)
        node.set_editor_property("const_default_value", default)
        return node

    def triple(material, index, y):
        """Three of them together: a colour, or a direction."""
        node = expr(material, unreal.MaterialExpressionPerInstanceCustomData3Vector, -1200, y)
        node.set_editor_property("data_index", index)
        node.set_editor_property("const_default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        return node

    def own_place(material, y, size):
        """Where on the shape a point is, in the shape's own measure (the engine's shapes are a metre
        across: size 50 makes a ball's surface 1 from its middle, 100 a cone -0.5 to 0.5 along itself).
        Worked out at the corners and carried across each face."""
        place = expr(material, unreal.MaterialExpressionPreSkinnedPosition, -1500, y)
        scaled = expr(material, unreal.MaterialExpressionDivide, -1350, y)
        connect(place, "", scaled, "A")
        scaled.set_editor_property("const_b", size)
        carried = expr(material, unreal.MaterialExpressionVertexInterpolator, -1200, y)
        connect(scaled, "", carried, "VS")
        return carried

    def soft_edge(material, y, reach_cm):
        """1 in the open, falling to 0 where the shape meets something solid: no hard line where a ball
        of light is cut by a hull."""
        fade = expr(material, unreal.MaterialExpressionDepthFade, -1200, y)
        fade.set_editor_property("fade_distance_default", reach_cm)
        return fade

    def glowing(name, two_sided=False):
        material, path = material_asset(folder, name, fresh=True)
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
        material.set_editor_property("two_sided", two_sided)
        EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
        return material, path

    def done(material, path, glow):
        connect_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        finish(material, path)
        ASSETS.set_metadata_tag(ASSETS.load_asset(path), "SourceStamp", stamp)
        ASSETS.save_asset(path, only_if_is_dirty=False)

    normal = unreal.MaterialExpressionVertexNormalWS
    camera = unreal.MaterialExpressionCameraVectorWS

    material, path = glowing("M_FxGlow")
    done(material, path, custom_node(material, FX_GLOW_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                                     [("N", expr(material, normal, -1200, 0), ""), ("V", expr(material, camera, -1200, 100), ""),
                                      ("Colour", triple(material, 0, 200), ""), ("Power", number(material, 3, 2.0, 350), ""),
                                      ("Soft", soft_edge(material, 450, 60.0), "")], -500, 100))

    material, path = glowing("M_FxFire")
    done(material, path, custom_node(material, FX_FIRE_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                                     [("N", expr(material, normal, -1200, 0), ""), ("V", expr(material, camera, -1200, 100), ""),
                                      ("P", own_place(material, 200, 50.0), ""), ("Age", number(material, 0, 0.0, 350), ""),
                                      ("Seed", number(material, 1, 0.0, 450), ""), ("Bright", number(material, 2, 60000.0, 550), ""),
                                      ("Soft", soft_edge(material, 650, 150.0), "")], -500, 100))

    material, path = glowing("M_FxRing", two_sided=True)
    done(material, path, custom_node(material, FX_RING_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                                     [("UV", expr(material, unreal.MaterialExpressionTextureCoordinate, -1200, 0), ""),
                                      ("Colour", triple(material, 0, 200), ""), ("At", number(material, 3, 0.5, 350), "")], -500, 100))

    material, path = glowing("M_FxShield")
    done(material, path, custom_node(material, FX_SHIELD_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                                     [("N", expr(material, normal, -1200, 0), ""), ("V", expr(material, camera, -1200, 100), ""),
                                      ("P", own_place(material, 200, 50.0), ""), ("Hit", triple(material, 0, 350), ""),
                                      ("Age", number(material, 3, 0.0, 500), ""), ("Strength", number(material, 4, 1.0, 600), ""),
                                      ("Colour", triple(material, 5, 700), ""), ("Soft", soft_edge(material, 850, 40.0), "")], -500, 100))

    material, path = glowing("M_FxPlume")
    done(material, path, custom_node(material, FX_PLUME_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                                     [("N", expr(material, normal, -1200, 0), ""), ("V", expr(material, camera, -1200, 100), ""),
                                      ("P", own_place(material, 200, 100.0), ""), ("Colour", triple(material, 0, 350), ""),
                                      ("Level", number(material, 3, 1.0, 500), ""), ("Time", expr(material, unreal.MaterialExpressionTime, -1200, 600), ""),
                                      ("Soft", soft_edge(material, 700, 30.0), "")], -500, 100))

    # Wreckage: torn dark metal, its edges still glowing from the fire that made it (by the number the game hands it).
    material, path = material_asset(folder, "M_FxChunk", fresh=True)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    connect_property(color_node(material, (0.045, 0.047, 0.05), 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(constant(material, 0.85, 150), "", unreal.MaterialProperty.MP_METALLIC)
    connect_property(constant(material, 0.55, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
    heat = expr(material, unreal.MaterialExpressionMultiply, -500, 400)
    connect(color_node(material, (90000.0, 21000.0, 2500.0), 350), "", heat, "A")
    connect(number(material, 0, 0.0, 500), "", heat, "B")
    done(material, path, heat)
    unreal.log(f"[content] built {folder}: glow, fire, ring, shield, plume, wreckage")


# Architectural & ship PBR texture archetypes generated by Tools/assets/generate_arch_textures.py.
ARCH_TEXTURES = (
    "armor_plate",
    "brushed_metal",
    "corrugated_clad",
    "concrete_slab",
    "tarmac_deck",
    "interior_panel",
    "deck_grate",
    "fabric_weave",
)

# Maps ship / place surface slot names to their PBR texture archetype and UV tiling (repeats per metre).
SLOT_ARCH = {
    "hull_primary": ("armor_plate", 0.5),
    "hull_secondary": ("armor_plate", 0.5),
    "hull_accent": ("armor_plate", 0.5),
    "armor_dark": ("armor_plate", 0.5),
    "metal_bare": ("brushed_metal", 0.75),
    "metal_dark": ("brushed_metal", 0.75),
    "interior_panel": ("interior_panel", 0.65),
    "interior_dark": ("interior_panel", 0.65),
    "floor_grate": ("deck_grate", 0.85),
    "deck_plate": ("deck_grate", 0.55),
    "pad_paint": ("tarmac_deck", 0.45),
    "seat_fabric": ("fabric_weave", 1.5),
    "hazard": ("armor_plate", 0.65),
    "decal_dark": ("armor_plate", 0.5),
    "rubber": ("fabric_weave", 1.2),
}

ARCH_TEX_CACHE = None


def _arch_texture_plan(folder, tex_root):
    """Check the entire set before replacing any material dependencies."""
    import struct

    channels = (("diff", "D", "color", [185, 185, 185, 255]),
                ("nor", "N", "normal", [128, 128, 255, 255]),
                ("arm", "A", "data", [255, 128, 0, 255]))
    preview = os.environ.get("SPACEGAME_ARCH_PREVIEW") == "1"
    planned, missing = {}, []
    for name in ARCH_TEXTURES:
        group = []
        for suffix, letter, kind, flat in channels:
            key = f"T_{name}_{letter}"
            package = f"{folder}/{key}"
            source = os.path.join(tex_root, name, f"{name}_{suffix}.png")
            if os.path.isfile(source):
                with open(source, "rb") as stream:
                    header = stream.read(24)
                if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n"
                        or min(struct.unpack(">II", header[16:])) < 1024):
                    raise RuntimeError(f"Missing full-resolution D/N/ARM source at {source}")
            else:
                installed = ASSETS.load_asset(package) if ASSETS.does_asset_exist(package) else None
                if installed and min(installed.blueprint_get_size_x(), installed.blueprint_get_size_y()) >= 1024:
                    source = installed
                elif preview and installed:
                    source = installed
                elif preview:
                    source = os.path.join(tex_root, "_fallback", f"neutral_{suffix}.png")
                    write_png(source, 4, 4, bytes(flat) * 16)
                else:
                    missing.append(key)
            group.append((source, key, kind))
        planned[name] = group
    if missing:
        raise RuntimeError("Missing architecture textures: " + ", ".join(missing)
                           + ". Run Tools/assets/generate_arch_textures.py and stage its eight directories."
                           + " SPACEGAME_ARCH_PREVIEW=1 explicitly permits neutral preview stand-ins.")
    return planned


def arch_texture_set(archetype):
    """Imports and caches (diff, nor, arm) textures for one architectural/ship PBR archetype."""
    global ARCH_TEX_CACHE
    if ARCH_TEX_CACHE is None:
        folder = "/Game/Textures/Arch"
        tex_root = os.path.join(PROJECT, "SourceAssets", "generated", "textures")
        planned = _arch_texture_plan(folder, tex_root)
        ARCH_TEX_CACHE = {
            name: tuple(import_texture(src, folder, key, kind) if isinstance(src, str) else src
                        for src, key, kind in channels)
            for name, channels in planned.items()
        }
    return ARCH_TEX_CACHE.get(archetype, ARCH_TEX_CACHE["armor_plate"])


def arch_for_slot(slot_name, metallic=0.0, roughness=0.5):
    if slot_name in SLOT_ARCH:
        return SLOT_ARCH[slot_name]
    low = slot_name.lower()
    if any(k in low for k in ("grate", "deck", "floor", "catwalk", "ramp")):
        return ("deck_grate", 0.7)
    if any(k in low for k in ("tarmac", "asphalt", "pad", "road", "pave")):
        return ("tarmac_deck", 0.45)
    if any(k in low for k in ("concrete", "stone", "plinth", "base", "slab", "wall_base")):
        return ("concrete_slab", 0.5)
    if any(k in low for k in ("fabric", "cloth", "seat", "bunk", "cushion", "leather", "rubber")):
        return ("fabric_weave", 1.4)
    if any(k in low for k in ("inner", "interior", "cabin", "room", "ceiling", "plaza")):
        return ("interior_panel", 0.6)
    if any(k in low for k in ("clad", "rib", "corrug", "hab", "tank", "vent")):
        return ("corrugated_clad", 0.55)
    if metallic >= 0.75:
        return ("brushed_metal", 0.75)
    return ("armor_plate", 0.5)


# The ship's surfaces, by the slot names Tools/blender/make_ship_v3.py gives them: colour,
# metalness, roughness, glow, and how much of it is paint (which chips to bare metal on worn
# edges; 0 for bare metal, cloth and rubber).
SHIP_SURFACES = {
    "hull_primary": ((0.25, 0.265, 0.28), 0.35, 0.46, None, 1.0),
    "hull_secondary": ((0.085, 0.095, 0.112), 0.40, 0.48, None, 1.0),
    "hull_accent": ((0.72, 0.22, 0.015), 0.10, 0.42, None, 1.0),
    "armor_dark": ((0.045, 0.050, 0.058), 0.55, 0.48, None, 1.0),
    "metal_bare": ((0.56, 0.57, 0.59), 1.00, 0.30, None, 0.0),
    "metal_dark": ((0.09, 0.096, 0.105), 1.00, 0.38, None, 0.0),
    "interior_panel": ((0.28, 0.29, 0.305), 0.00, 0.56, None, 0.5),
    "interior_dark": ((0.085, 0.090, 0.102), 0.22, 0.52, None, 0.5),
    "floor_grate": ((0.092, 0.098, 0.110), 0.72, 0.46, None, 0.8),
    "seat_fabric": ((0.032, 0.038, 0.052), 0.00, 0.88, None, 0.0),
    "hazard": ((0.80, 0.56, 0.02), 0.00, 0.50, None, 1.0),
    "decal_dark": ((0.025, 0.026, 0.030), 0.00, 0.50, None, 1.0),
    "rubber": ((0.018, 0.018, 0.020), 0.00, 0.85, None, 0.0),
    "screen": ((0.0, 0.0, 0.0), 0.0, 0.2, (150.0, 2200.0, 2600.0), 0.0),
    "light_white": ((0.9, 0.9, 0.9), 0.0, 0.5, (30000.0, 27000.0, 22000.0), 0.0),
    "light_red": ((0.4, 0.0, 0.0), 0.0, 0.5, (60000.0, 900.0, 300.0), 0.0),
    "light_green": ((0.0, 0.4, 0.0), 0.0, 0.5, (500.0, 60000.0, 2500.0), 0.0),
    "engine_glow": ((0.0, 0.0, 0.0), 0.0, 0.5, (20000.0, 70000.0, 200000.0), 0.0),
}

# Full PBR shader for ships, hand-built places, and modular building blocks:
# combines real 1K tileable Albedo/Normal/ARM textures with baked vertex wear/crevice AO,
# world-space macro weathering breakup, and PerInstanceRandom subtle variation (zero HISM tiling!).
SHIP_CODE = r"""
struct FShipSurface
{
    float Hash(float2 p)
    {
        p = frac(p * float2(0.1031, 0.1030));
        p += dot(p, p.yx + 33.33);
        return frac((p.x + p.y) * p.x);
    }
    float Noise(float2 p)
    {
        float2 cell = floor(p);
        float2 f = frac(p);
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(Hash(cell), Hash(cell + float2(1.0, 0.0)), f.x),
                    lerp(Hash(cell + float2(0.0, 1.0)), Hash(cell + float2(1.0, 1.0)), f.x), f.y);
    }
    float Cloud(float2 p)
    {
        return Noise(p) * 0.5 + Noise(p * 2.13 + 7.1) * 0.3 + Noise(p * 4.7 + 3.3) * 0.2;
    }
};
FShipSurface Surface;
// Per-instance offset + world-space macro breakup so repeated HISM panels never tile identically.
float2 instOff = float2(frac(InstRand * 17.31), frac(InstRand * 31.73));
float2 tuv = UV * TexScale + instOff * 0.25;
float3 texD = Texture2DSample(TDiff, TDiffSampler, tuv).rgb;
float3 texA = Texture2DSample(TArm, TArmSampler, tuv).rgb;
float2 nxy = (Texture2DSample(TNor, TNorSampler, tuv).rg * 2.0 - 1.0) * NormalStrength;

// World-space macro variation (8-24 m scale, precision-safe via frac wrap).
float2 wcoord = frac(WP.xy * 0.00035 + float2(WP.z * 0.00021, -WP.z * 0.00017)) * 18.0;
float macro = Surface.Cloud(wcoord);
float broad = Surface.Cloud(UV * 0.85 + instOff * 3.7);
float fine = Surface.Cloud(UV * 8.5 + instOff * 5.3);
float streak = Surface.Cloud(float2(UV.x * 13.0 + instOff.x * 7.0, UV.y * 0.85));

float worn = pow(saturate(Wear.r), 2.2);
float dirty = pow(saturate(Wear.g), 2.2);
float grime = saturate(smoothstep(0.18, 1.0, dirty) * (0.35 + 0.85 * broad) + (streak - 0.58) * 0.45 * dirty + (1.0 - texA.r) * 0.35);
float chipped = saturate((worn * (0.45 + 0.85 * fine) + texA.b * 0.22 - 0.56) * 5.0) * Paint;

// Normalize albedo detail map around ~0.72 neutral so Base color stays true to daylight exposure.
float3 texMod = lerp(float3(1.0, 1.0, 1.0), texD * 1.42, 0.78);
float instTint = 0.93 + 0.14 * InstRand;
float3 colour = Base * texMod * instTint * (0.86 + 0.24 * lerp(broad, macro, 0.45)) * (0.95 + 0.10 * fine);
colour = lerp(colour, colour * 0.42 + float3(0.012, 0.010, 0.009), grime * 0.46);
colour = lerp(colour, float3(0.52, 0.53, 0.56), chipped);

// Add subtle procedural micro-bump to the sampled normal map so even close-up views feel tactile.
float microDx = Surface.Noise(UV * 42.0) - Surface.Noise(UV * 42.0 + float2(0.15, 0.0));
float microDy = Surface.Noise(UV * 42.0) - Surface.Noise(UV * 42.0 + float2(0.0, 0.15));
float2 finalNxy = nxy + float2(microDx, microDy) * 0.12;
Normal = normalize(float3(finalNxy.x, finalNxy.y, sqrt(saturate(1.0 - dot(finalNxy, finalNxy)))));

Metallic = saturate(lerp(MetalRough.x + texA.b * 0.12, 1.0, chipped));
Roughness = saturate(MetalRough.y + (texA.g - 0.5) * 0.36 + (fine - 0.5) * 0.16 + grime * 0.24 - chipped * 0.14);
AO = clamp(texA.r * lerp(1.0, 0.65, dirty), 0.35, 1.0);
return colour;
"""

SHIP_PBR_VERSION = "2"

CLIP_NEAR_CODE = r"""
float3 up = normalize(Cam);
float below = dot(Cam - WP, up);
float aside = length((WP - Cam) + up * below);
return ((Depth < 21.0 && below < 17.5) || (aside < 15.0 && below > 0.0 && below < 50.0 && Depth < 60.0)) ? 0.0 : 1.0;
"""


def surface_material(folder, name, color, metallic, roughness, glow, paint, uv_scale=1.0, worn_by_player=False, skeletal=False, archetype=None, code=None):
    """One painted, metal, cloth or glowing surface with real 1K PBR Albedo/Normal/ARM maps."""
    material, path = material_asset(folder, name, fresh=True)
    if glow is not None:
        connect_property(color_node(material, color, 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
        connect_property(constant(material, metallic, 150), "", unreal.MaterialProperty.MP_METALLIC)
        connect_property(constant(material, roughness, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
        lit = expr(material, unreal.MaterialExpressionScalarParameter, -400, 450)
        lit.set_editor_property("parameter_name", "Lit")
        lit.set_editor_property("default_value", 1.0)
        times = expr(material, unreal.MaterialExpressionMultiply, -200, 380)
        unreal.MaterialEditingLibrary.connect_material_expressions(color_node(material, glow, 350), "", times, "A")
        unreal.MaterialEditingLibrary.connect_material_expressions(lit, "", times, "B")
        connect_property(times, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        slot_key = name[2:] if name.startswith("M_") else name
        auto_arch, auto_scale = arch_for_slot(slot_key, metallic, roughness)
        chosen_arch = archetype or auto_arch
        tex_d, tex_n, tex_a = arch_texture_set(chosen_arch)

        def tex_obj(tex, sampler, y):
            node = expr(material, unreal.MaterialExpressionTextureObject, -900, y)
            node.set_editor_property("texture", tex)
            node.set_editor_property("sampler_type", sampler)
            return node

        uv = expr(material, unreal.MaterialExpressionTextureCoordinate, -700, 0)
        uv.set_editor_property("u_tiling", uv_scale)
        uv.set_editor_property("v_tiling", uv_scale)
        wear = expr(material, unreal.MaterialExpressionVertexColor, -700, 200)
        wp = expr(material, unreal.MaterialExpressionWorldPosition, -700, 300)
        inst_rand = expr(material, unreal.MaterialExpressionPerInstanceRandom, -700, 380)
        surface = custom_node(
            material, code or SHIP_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
            [("UV", uv, ""), ("Wear", wear, ""), ("Base", color_node(material, color, 460), ""),
             ("MetalRough", color_node(material, (metallic, roughness, 0.0), 580), ""),
             ("Paint", constant(material, paint, 700), ""),
             ("WP", wp, ""), ("InstRand", inst_rand, ""),
             ("TexScale", constant(material, auto_scale, 780), ""),
             ("NormalStrength", constant(material, 0.95, 840), ""),
             ("TDiff", tex_obj(tex_d, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, 920), ""),
             ("TNor", tex_obj(tex_n, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, 1020), ""),
             ("TArm", tex_obj(tex_a, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, 1120), "")],
            -300, 100,
            extra_outputs=[("Metallic", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                           ("Roughness", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                           ("Normal", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                           ("AO", unreal.CustomMaterialOutputType.CMOT_FLOAT1)])
        connect_property(surface, "return", unreal.MaterialProperty.MP_BASE_COLOR)
        connect_property(surface, "Metallic", unreal.MaterialProperty.MP_METALLIC)
        connect_property(surface, "Roughness", unreal.MaterialProperty.MP_ROUGHNESS)
        connect_property(surface, "Normal", unreal.MaterialProperty.MP_NORMAL)
        connect_property(surface, "AO", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    if worn_by_player:
        clip = custom_node(material, CLIP_NEAR_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                           [("Depth", expr(material, unreal.MaterialExpressionPixelDepth, -700, 1250), ""),
                            ("WP", expr(material, unreal.MaterialExpressionWorldPosition, -700, 1350), ""),
                            ("Cam", expr(material, unreal.MaterialExpressionCameraPositionWS, -700, 1450), "")], -300, 1250)
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        connect_property(clip, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    if skeletal:
        EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    return finish(material, path)


# --- the building blocks ------------------------------------------------------------------------------

BLOCKS_VERSION = "5"
BLOCK_LODS = [(1.0, 1.0), (0.4, 0.28), (0.14, 0.09)]

BLOCK_ARCH_SCALES = {
    "armor_plate": 0.30,
    "brushed_metal": 0.70,
    "corrugated_clad": 0.55,
    "concrete_slab": 0.42,
    "tarmac_deck": 0.35,
    "interior_panel": 0.60,
    "deck_grate": 0.75,
    "fabric_weave": 1.35,
}


def block_material(folder, mat_name="M_Block", archetype="armor_plate"):
    """Parameterized PBR block material with 1K Albedo/Normal/ARM maps, world-space breakup,
    and PerInstanceRandom variation. ASpaceSite selects the matching M_Block_<arch> per role."""
    material, path = material_asset(folder, mat_name, fresh=True)
    tex_d, tex_n, tex_a = arch_texture_set(archetype)
    scale = BLOCK_ARCH_SCALES.get(archetype, 0.5)

    def parameter(kind, name, default, y):
        node = expr(material, kind, -700, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", default)
        return node

    def tex_obj(tex, sampler, y):
        node = expr(material, unreal.MaterialExpressionTextureObject, -950, y)
        node.set_editor_property("texture", tex)
        node.set_editor_property("sampler_type", sampler)
        return node

    uv = expr(material, unreal.MaterialExpressionTextureCoordinate, -700, 0)
    wear = expr(material, unreal.MaterialExpressionVertexColor, -700, 160)
    wp = expr(material, unreal.MaterialExpressionWorldPosition, -700, 260)
    inst_rand = expr(material, unreal.MaterialExpressionPerInstanceRandom, -700, 340)
    base = parameter(unreal.MaterialExpressionVectorParameter, "Base", unreal.LinearColor(0.3, 0.3, 0.3, 1.0), 420)
    metal_rough = parameter(unreal.MaterialExpressionVectorParameter, "MetalRough", unreal.LinearColor(0.3, 0.5, 0.0, 1.0), 560)
    paint = parameter(unreal.MaterialExpressionScalarParameter, "Paint", 1.0, 700)
    tex_scale = parameter(unreal.MaterialExpressionScalarParameter, "TexScale", scale, 780)
    nor_str = parameter(unreal.MaterialExpressionScalarParameter, "NormalStrength", 1.05, 860)
    surface = custom_node(
        material, SHIP_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
        [("UV", uv, ""), ("Wear", wear, ""), ("Base", base, ""), ("MetalRough", metal_rough, ""),
         ("Paint", paint, ""), ("WP", wp, ""), ("InstRand", inst_rand, ""),
         ("TexScale", tex_scale, ""), ("NormalStrength", nor_str, ""),
         ("TDiff", tex_obj(tex_d, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, 940), ""),
         ("TNor", tex_obj(tex_n, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, 1040), ""),
         ("TArm", tex_obj(tex_a, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, 1140), "")],
        -300, 100,
        extra_outputs=[("Metallic", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                       ("Roughness", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                       ("Normal", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                       ("AO", unreal.CustomMaterialOutputType.CMOT_FLOAT1)])
    connect_property(surface, "return", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(surface, "Metallic", unreal.MaterialProperty.MP_METALLIC)
    connect_property(surface, "Roughness", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(surface, "Normal", unreal.MaterialProperty.MP_NORMAL)
    connect_property(surface, "AO", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    glow = parameter(unreal.MaterialExpressionVectorParameter, "Glow", unreal.LinearColor(0.0, 0.0, 0.0, 1.0), 1000)
    lit = parameter(unreal.MaterialExpressionScalarParameter, "Lit", 1.0, 1150)
    times = expr(material, unreal.MaterialExpressionMultiply, -300, 1050)
    connect(glow, "", times, "A")
    connect(lit, "", times, "B")
    connect_property(times, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    material.set_editor_property("used_with_nanite", True)
    return finish(material, path)


def build_blocks(selected=None):
    """The building blocks places are put together from (Tools/blender/make_blocks.py, Tools/sites/sitegen.py):
    each block's model, with the plain solids that are stood on and bumped into set as its own collision; their
    catalogue; and the places laid out from them, which are only lists of blocks (see ASpaceSite)."""
    folder = "/Game/Blocks"
    source_dir = os.path.join(PROJECT, "SourceAssets", "generated", "blocks")
    catalogue_path = os.path.join(source_dir, "blocks.json")
    if not os.path.exists(catalogue_path):
        unreal.log("[content] the building blocks have not been made yet (run blender with Tools/blender/make_blocks.py)")
        return
    with open(catalogue_path) as handle:
        catalogue_text = handle.read()
    catalogue = json.loads(catalogue_text)
    if selected is not None:
        missing = set(selected) - catalogue["blocks"].keys()
        if missing or not selected:
            raise ValueError(f"Invalid block selection {selected}")
        # A mesh-only operation reuses the installed master materials.
        # Do not republish unrelated generators, sites or base textures.
        for key in ("M_Block", "M_BlockGlass"):
            if not ASSETS.does_asset_exist(f"{folder}/{key}"):
                raise RuntimeError(f"Missing block master {key}")
    tex_mtime = ""
    tex_root = os.path.join(PROJECT, "SourceAssets", "generated", "textures")
    if os.path.isdir(tex_root):
        for arch in ARCH_TEXTURES:
            p = os.path.join(tex_root, arch, f"{arch}_nor.png")
            if os.path.exists(p):
                tex_mtime += f"{arch}:{os.path.getsize(p)};"
    look_stamp = hashlib.md5((SHIP_CODE + SHIP_PBR_VERSION + BLOCKS_VERSION + tex_mtime).encode()).hexdigest()
    block_mat_paths = [f"{folder}/M_Block"] + [f"{folder}/M_Block_{a}" for a in ARCH_TEXTURES]
    if selected is None and not up_to_date(block_mat_paths, look_stamp):
        block_material(folder, "M_Block", "armor_plate")
        ASSETS.set_metadata_tag(ASSETS.load_asset(f"{folder}/M_Block"), "SourceStamp", look_stamp)
        ASSETS.save_asset(f"{folder}/M_Block", only_if_is_dirty=False)
        for arch in ARCH_TEXTURES:
            mpath = f"{folder}/M_Block_{arch}"
            block_material(folder, f"M_Block_{arch}", arch)
            ASSETS.set_metadata_tag(ASSETS.load_asset(mpath), "SourceStamp", look_stamp)
            ASSETS.save_asset(mpath, only_if_is_dirty=False)
        unreal.log(f"[content] built M_Block + {len(ARCH_TEXTURES)} textured PBR block materials")
    look = ASSETS.load_asset(f"{folder}/M_Block")
    if selected is None and not up_to_date([f"{folder}/M_BlockGlass"], look_stamp):
        glass, path = material_asset(folder, "M_BlockGlass", fresh=True)
        glass.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        glass.set_editor_property("two_sided", True)
        glass.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
        connect_property(color_node(glass, (0.02, 0.055, 0.075), 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
        connect_property(constant(glass, 0.18, 150), "", unreal.MaterialProperty.MP_OPACITY)
        connect_property(constant(glass, 0.04, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
        connect_property(constant(glass, 0.72, 350), "", unreal.MaterialProperty.MP_SPECULAR)
        EDIT.set_base_material_usage(glass, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
        finish(glass, path)
        ASSETS.set_metadata_tag(ASSETS.load_asset(path), "SourceStamp", look_stamp)
        ASSETS.save_asset(path, only_if_is_dirty=False)
    glass = ASSETS.load_asset(f"{folder}/M_BlockGlass")
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    made = 0
    for name, entry in catalogue["blocks"].items():
        if selected is not None and name not in selected:
            continue
        source = os.path.join(source_dir, f"{name}.glb")
        solid_source = os.path.join(source_dir, f"{name}_c.glb")
        solid_wanted = entry["collision_triangles"] > 0
        final = f"{folder}/SM_{name}"
        solid_final = f"{folder}/SM_{name}_c"
        digest = hashlib.md5()
        for path in (source, solid_source) if solid_wanted else (source,):
            with open(path, "rb") as handle:
                digest.update(handle.read())
        # Decouple mesh import stamp from shader/material edits so shader tweaks don't re-import 150 GLBs!
        digest.update((BLOCKS_VERSION + repr(BLOCK_LODS)).encode())
        stamp = digest.hexdigest()
        if up_to_date([final, solid_final] if solid_wanted else [final], stamp):
            continue
        for old in (final, solid_final):
            if ASSETS.does_asset_exist(old):
                ASSETS.delete_asset(old)
        unreal.SystemLibrary.collect_garbage()
        solid = None
        if solid_wanted:
            solid = import_mesh(solid_source, f"{folder}/SolidParts")
            solid.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            without_nanite(solid)
            without_distance_field(solid)
            move_asset(solid, solid_final)
            ASSETS.set_metadata_tag(ASSETS.load_asset(solid_final), "SourceStamp", stamp)
            ASSETS.save_asset(solid_final, only_if_is_dirty=False)
            solid = ASSETS.load_asset(solid_final)
        mesh = import_mesh(source, f"{folder}/Parts")
        for index, slot in enumerate(mesh.get_editor_property("static_materials")):
            mesh.set_material(index, glass if str(slot.get_editor_property("material_slot_name")) == "glass" else look)
        # (Drawn as itself at each of a few levels of detail: a block is small and there are hundreds of each.)
        without_nanite(mesh)
        without_distance_field(mesh)
        if subsystem.get_number_verts(mesh, 0) >= 300:
            options = unreal.StaticMeshReductionOptions()
            options.set_editor_property("auto_compute_lod_screen_size", False)
            levels = []
            for share, screen in BLOCK_LODS:
                level = unreal.StaticMeshReductionSettings()
                level.set_editor_property("percent_triangles", share)
                level.set_editor_property("screen_size", screen)
                levels.append(level)
            options.set_editor_property("reduction_settings", levels)
            if subsystem.set_lods(mesh, options) < 0:
                raise RuntimeError(f"could not make levels of detail for {name}")
        # What is stood on and bumped into: the plain solids' own triangles, exactly.
        body = mesh.get_editor_property("body_setup")
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        if solid is not None:
            mesh.set_editor_property("complex_collision_mesh", solid)
        move_asset(mesh, final)
        ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
        ASSETS.save_asset(final, only_if_is_dirty=False)
        made += 1
    copied = os.path.join(PROJECT, "Content", "Blocks", "blocks.json")
    os.makedirs(os.path.dirname(copied), exist_ok=True)
    with open(copied, "w") as handle:
        handle.write(catalogue_text)
    if selected is not None:
        unreal.log(f"[content] refreshed {made} of {len(selected)} selected blocks")
        return
    # The places laid out from them.
    sites_dir = os.path.join(PROJECT, "SourceAssets", "generated", "sites")
    places = 0
    if os.path.isdir(sites_dir):
        os.makedirs(os.path.join(PROJECT, "Content", "Places"), exist_ok=True)
        for file_name in sorted(os.listdir(sites_dir)):
            if file_name.endswith(".json"):
                shutil.copyfile(os.path.join(sites_dir, file_name), os.path.join(PROJECT, "Content", "Places", file_name))
                places += 1
    unreal.log(f"[content] building blocks: {made} of {len(catalogue['blocks'])} imported afresh; {places} places laid out from them")


SHIP_VERSION = "5"  # bump to force the ship to be imported again
DISPLAY_NITS = 3400.0  # how bright the dash displays' pictures are drawn (the camera is exposed for daylight)


def display_material(folder):
    """What the dash displays are made of: a dark glass that shows a picture the game draws
    afresh as it flies (the ship hands each display its own, as the parameter "Picture")."""
    material, path = material_asset(folder, "M_display", fresh=True)
    picture = expr(material, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
    picture.set_editor_property("parameter_name", "Picture")
    picture.set_editor_property("texture", ASSETS.load_asset("/Engine/EngineResources/Black"))
    bright = expr(material, unreal.MaterialExpressionScalarParameter, -700, 300)
    bright.set_editor_property("parameter_name", "Brightness")
    bright.set_editor_property("default_value", DISPLAY_NITS)
    glow = expr(material, unreal.MaterialExpressionMultiply, -300, 100)
    connect(picture, "RGB", glow, "A")
    connect(bright, "", glow, "B")
    connect_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    connect_property(color_node(material, (0.004, 0.005, 0.006), 500), "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(constant(material, 0.5, 650), "", unreal.MaterialProperty.MP_ROUGHNESS)
    # (No sheen: the sky mirrored in a display washes its picture out in daylight.)
    connect_property(constant(material, 0.0, 750), "", unreal.MaterialProperty.MP_SPECULAR)
    return finish(material, path)
SHIP_NAME = "ship_wyvern"


def build_ship():
    """The ship: one mesh, walkable inside (its own triangles are its collision), with a
    material per kind of surface and real glass in the canopy."""
    folder = "/Game/Ships/Wyvern"
    source = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v3", "ship.glb")
    if not os.path.exists(source):
        raise RuntimeError(f"{source} is missing; run blender with Tools/blender/make_ship_v3.py")

    final = f"{folder}/SM_{SHIP_NAME}"
    source_dir = os.path.dirname(source)
    # Her moving parts (ramp leaves, gear legs, bay doors), each a mesh of its own, and her maker's report,
    # which the game reads for how they move (Content/Ships/wyvern.json).
    part_files = sorted(name for name in os.listdir(source_dir) if name.startswith("part_") and name.endswith(".glb"))
    report_path = os.path.join(source_dir, "report.json")
    copied = os.path.join(PROJECT, "Content", "Ships", "wyvern.json")
    # Always refresh shared Wyvern ship materials in-place when SHIP_CODE or PBR textures change,
    # without re-importing the heavy GLB meshes unless geometry itself changed.
    tex_root = os.path.join(PROJECT, "SourceAssets", "generated", "textures")
    tex_sig = ";".join(
        f"{a}:{os.path.getsize(os.path.join(tex_root, a, a + '_nor.png'))}"
        for a in ARCH_TEXTURES
        if os.path.exists(os.path.join(tex_root, a, a + "_nor.png"))
    )
    mat_stamp = hashlib.md5((repr(SHIP_SURFACES) + SHIP_CODE + SHIP_PBR_VERSION + tex_sig + f"{DISPLAY_NITS}").encode()).hexdigest()
    mat_paths = [f"{folder}/M_{slot}" for slot in SHIP_SURFACES] + [f"{folder}/M_glass"]
    if not up_to_date(mat_paths, mat_stamp):
        for slot, (color, metallic, roughness, glow, paint) in SHIP_SURFACES.items():
            surface_material(folder, f"M_{slot}", color, metallic, roughness, glow, paint)
            ASSETS.set_metadata_tag(ASSETS.load_asset(f"{folder}/M_{slot}"), "SourceStamp", mat_stamp)
            ASSETS.save_asset(f"{folder}/M_{slot}", only_if_is_dirty=False)
        glass, path = material_asset(folder, "M_glass", fresh=True)
        glass.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        glass.set_editor_property("two_sided", True)
        glass.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
        connect_property(color_node(glass, (0.02, 0.055, 0.075), 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
        connect_property(constant(glass, 0.14, 150), "", unreal.MaterialProperty.MP_OPACITY)
        connect_property(constant(glass, 0.04, 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
        connect_property(constant(glass, 0.70, 350), "", unreal.MaterialProperty.MP_SPECULAR)
        finish(glass, path)
        ASSETS.set_metadata_tag(ASSETS.load_asset(path), "SourceStamp", mat_stamp)
        ASSETS.save_asset(path, only_if_is_dirty=False)
        unreal.log(f"[content] refreshed {len(SHIP_SURFACES)} PBR ship materials in {folder}")

    digest = hashlib.md5()
    for name in ["ship.glb"] + part_files + ["report.json"]:
        with open(os.path.join(source_dir, name), "rb") as handle:
            digest.update(handle.read())
    digest.update(f"{SHIP_VERSION} {DISPLAY_NITS}".encode())
    stamp = digest.hexdigest()
    if up_to_date([final] + [f"{folder}/SM_{os.path.splitext(name)[0]}" for name in part_files], stamp) and os.path.exists(copied):
        unreal.log(f"[content] {final} is up to date")
        return
    os.makedirs(os.path.dirname(copied), exist_ok=True)
    shutil.copyfile(report_path, copied)
    # Rebuilt whole: the old meshes go first, then their materials, so nothing is replaced while in use.
    for old in [final] + [f"{folder}/SM_{os.path.splitext(name)[0]}" for name in part_files]:
        if ASSETS.does_asset_exist(old):
            ASSETS.delete_asset(old)
    unreal.SystemLibrary.collect_garbage()

    looks = {slot: ASSETS.load_asset(f"{folder}/M_{slot}") for slot in SHIP_SURFACES}
    looks["glass"] = ASSETS.load_asset(f"{folder}/M_glass")

    mesh = import_mesh(source, f"{folder}/Parts")
    slots = mesh.get_editor_property("static_materials")
    for index, slot in enumerate(slots):
        name = str(slot.get_editor_property("material_slot_name"))
        if name.startswith("display_"):
            looks.setdefault(name, display_material(folder) if "display" not in looks else looks["display"])
            looks["display"] = looks[name]
        if name not in looks:
            raise RuntimeError(f"the ship has a surface '{name}' with no look in SHIP_SURFACES")
        mesh.set_material(index, looks[name])
    # People walk inside it, so its collision is its own triangles, not a box round the outside.
    body = mesh.get_editor_property("body_setup")
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    without_distance_field(mesh)
    move_asset(mesh, final)
    ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
    ASSETS.save_asset(final, only_if_is_dirty=False)
    box = ASSETS.load_asset(final).get_bounding_box()
    unreal.log(f"[content] built {final}, {len(slots)} surfaces, "
               f"from ({box.min.x:.0f}, {box.min.y:.0f}, {box.min.z:.0f}) to ({box.max.x:.0f}, {box.max.y:.0f}, {box.max.z:.0f}) cm")
    for name in part_files:
        part = import_mesh(os.path.join(source_dir, name), f"{folder}/Parts")
        for index, slot in enumerate(part.get_editor_property("static_materials")):
            slot_name = str(slot.get_editor_property("material_slot_name"))
            if slot_name not in looks:
                raise RuntimeError(f"the ship's part {name} has a surface '{slot_name}' with no look in SHIP_SURFACES")
            part.set_material(index, looks[slot_name])
        # The ramp's leaves are walked on: their own triangles are their collision.
        part.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        without_distance_field(part)
        path = f"{folder}/SM_{os.path.splitext(name)[0]}"
        move_asset(part, path)
        ASSETS.set_metadata_tag(ASSETS.load_asset(path), "SourceStamp", stamp)
        ASSETS.save_asset(path, only_if_is_dirty=False)
        unreal.log(f"[content] built {path}")
    # The first ship, which this one replaces.
    for old in ASSETS.list_assets("/Game/Ships", recursive=False):
        ASSETS.delete_asset(old.split(".")[0])


MORE_SHIPS_VERSION = "1"  # bump to force the other ships to be imported again
# The ships besides the Wyvern: the folder their maker writes to under SourceAssets/generated,
# and what the game calls them (its id for the class is the name in lower case).
MORE_SHIPS = {"fighter": "Shrike", "halcyon": "Halcyon", "carrier": "Bastion", "citadel": "Citadel"}


def build_more_ship(directory, title):
    """Another ship: its model (ship.glb), a plain model to stand on and bump into if its maker
    gave one (ship_collision.glb; otherwise its own triangles are its collision), any loose parts
    that turn in the game (turret_*.glb), and its maker's report, which the game reads for where
    everything aboard is (see SpaceShips::LoadBuilt). Its surfaces are the Wyvern's own
    materials; any it has besides are made from the report's "new_slots". Skipped, with a note,
    until the ship has been modelled."""
    ident = title.lower()
    folder = f"/Game/Ships/{title}"
    source_dir = os.path.join(PROJECT, "SourceAssets", "generated", directory)
    source = os.path.join(source_dir, "ship.glb")
    report_path = os.path.join(source_dir, "report.json")
    if not os.path.exists(source) or not os.path.exists(report_path):
        unreal.log(f"[content] ship '{title}' has not been modelled yet")
        return
    # (A moving part's own plain collision model, where its maker wrote one, is left: the part is solid by its own triangles.)
    extras = sorted(name for name in os.listdir(source_dir) if name.endswith(".glb") and name != "ship.glb"
                    and not (name.startswith("part_") and name.endswith("_collision.glb")))
    with open(report_path) as handle:
        report_text = handle.read()
    report = json.loads(report_text)
    final = f"{folder}/SM_ship_{ident}"
    new_slots = report.get("new_slots", {})
    if isinstance(new_slots, list):
        new_slots = {entry["name"]: entry for entry in new_slots if "name" in entry}

    def build_new_slot_mat(slot, entry):
        colour = list(entry.get("base_color", entry.get("colour", [0.2, 0.2, 0.22])))[:3]
        roughness = entry.get("roughness", 0.5)
        # Brighten hangar deck plates so Citadel/Bastion hangars show crisp deck grating instead of black voids.
        if slot == "deck_plate":
            colour = [max(colour[0], 0.090), max(colour[1], 0.096), max(colour[2], 0.110)]
            roughness = min(roughness, 0.46)
        glow = entry.get("glow_nits", entry.get("glow"))
        if isinstance(glow, (int, float)):
            glow = [glow * channel for channel in colour] if glow else None
        return surface_material(folder, f"M_{slot}", colour, entry.get("metallic", 0.2), roughness, tuple(glow) if glow else None, entry.get("paint", 0.6))

    # Refresh ship-specific custom slot materials (e.g. Citadel deck_plate) in-place without re-importing the 1M-tri GLB!
    tex_root = os.path.join(PROJECT, "SourceAssets", "generated", "textures")
    tex_sig = ";".join(
        f"{a}:{os.path.getsize(os.path.join(tex_root, a, a + '_nor.png'))}"
        for a in ARCH_TEXTURES
        if os.path.exists(os.path.join(tex_root, a, a + "_nor.png"))
    )
    mat_stamp = hashlib.md5((SHIP_CODE + SHIP_PBR_VERSION + tex_sig + json.dumps(new_slots, sort_keys=True)).encode()).hexdigest()
    custom_mat_paths = [f"{folder}/M_{slot}" for slot in new_slots if slot != "glass" and slot not in SHIP_SURFACES and not slot.startswith("display_")]
    if custom_mat_paths and not up_to_date(custom_mat_paths, mat_stamp):
        for slot, entry in new_slots.items():
            if slot == "glass" or slot in SHIP_SURFACES or slot.startswith("display_"):
                continue
            build_new_slot_mat(slot, entry)
            mpath = f"{folder}/M_{slot}"
            ASSETS.set_metadata_tag(ASSETS.load_asset(mpath), "SourceStamp", mat_stamp)
            ASSETS.save_asset(mpath, only_if_is_dirty=False)
        unreal.log(f"[content] refreshed {len(custom_mat_paths)} custom PBR materials for {title}")

    digest = hashlib.md5()
    for name in ["ship.glb"] + extras:
        with open(os.path.join(source_dir, name), "rb") as handle:
            digest.update(handle.read())
    digest.update((report_text + MORE_SHIPS_VERSION).encode())
    stamp = digest.hexdigest()
    copied = os.path.join(PROJECT, "Content", "Ships", f"{ident}.json")
    if up_to_date([final], stamp) and os.path.exists(copied):
        unreal.log(f"[content] {final} is up to date")
        return
    for old in [final] + [f"{folder}/SM_{os.path.splitext(name)[0]}" for name in extras]:
        if ASSETS.does_asset_exist(old):
            ASSETS.delete_asset(old)
    unreal.SystemLibrary.collect_garbage()

    def look_for(slot):
        if slot.startswith("display_"):
            return ASSETS.load_asset("/Game/Ships/Wyvern/M_display")
        if slot == "glass" or slot in SHIP_SURFACES:
            return ASSETS.load_asset(f"/Game/Ships/Wyvern/M_{slot}")
        return build_new_slot_mat(slot, new_slots.get(slot, {}))

    def dress(mesh):
        for index, slot in enumerate(mesh.get_editor_property("static_materials")):
            mesh.set_material(index, look_for(str(slot.get_editor_property("material_slot_name"))))

    def own_triangles(mesh):
        body = mesh.get_editor_property("body_setup")
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)

    mesh = import_mesh(source, f"{folder}/Parts")
    dress(mesh)
    if "ship_collision.glb" not in extras:
        own_triangles(mesh)
    exact_fallback(mesh)
    without_distance_field(mesh)
    move_asset(mesh, final)
    ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
    ASSETS.save_asset(final, only_if_is_dirty=False)
    for name in extras:
        part = import_mesh(os.path.join(source_dir, name), f"{folder}/Parts_{os.path.splitext(name)[0]}")
        if name == "ship_collision.glb":
            own_triangles(part)
        else:
            dress(part)
            exact_fallback(part)
            if name.startswith("part_"):
                own_triangles(part)
        without_distance_field(part)
        part_final = f"{folder}/SM_{os.path.splitext(name)[0]}"
        move_asset(part, part_final)
        ASSETS.save_asset(part_final, only_if_is_dirty=False)
    os.makedirs(os.path.dirname(copied), exist_ok=True)
    with open(copied, "w") as handle:
        handle.write(report_text)
    box = ASSETS.load_asset(final).get_bounding_box()
    unreal.log(f"[content] built {final} and {len(extras)} loose parts, "
               f"from ({box.min.x:.0f}, {box.min.y:.0f}, {box.min.z:.0f}) to ({box.max.x:.0f}, {box.max.y:.0f}, {box.max.z:.0f}) cm")


def build_more_ships():
    for directory, title in MORE_SHIPS.items():
        build_more_ship(directory, title)


BIKE_VERSION = "1"  # bump to force the bike to be imported again


def build_bike():
    """The speeder bike, built by Tools/blender/make_bike.py in the ship's own surfaces: it is
    drawn with the ship's materials."""
    folder = "/Game/Vehicles/Bike"
    source = os.path.join(PROJECT, "SourceAssets", "generated", "bike", "bike.glb")
    if not os.path.exists(source):
        raise RuntimeError(f"{source} is missing; run blender with Tools/blender/make_bike.py")
    final = f"{folder}/SM_bike"
    with open(source, "rb") as handle:
        stamp = hashlib.md5(handle.read() + BIKE_VERSION.encode()).hexdigest()
    if up_to_date([final], stamp):
        unreal.log(f"[content] {final} is up to date")
        return
    if ASSETS.does_asset_exist(final):
        ASSETS.delete_asset(final)
        unreal.SystemLibrary.collect_garbage()
    mesh = import_mesh(source, f"{folder}/Parts")
    for index, slot in enumerate(mesh.get_editor_property("static_materials")):
        name = str(slot.get_editor_property("material_slot_name"))
        look = ASSETS.load_asset(f"/Game/Ships/Wyvern/M_{name}")
        if look is None:
            raise RuntimeError(f"the bike has a surface '{name}' that the ship has no material for")
        mesh.set_material(index, look)
    # Things are stood on it and bumped into: its collision is its own triangles.
    body = mesh.get_editor_property("body_setup")
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    without_distance_field(mesh)
    see_through(mesh)
    move_asset(mesh, final)
    ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
    ASSETS.save_asset(final, only_if_is_dirty=False)
    box = ASSETS.load_asset(final).get_bounding_box()
    unreal.log(f"[content] built {final}, from ({box.min.x:.0f}, {box.min.y:.0f}, {box.min.z:.0f}) to ({box.max.x:.0f}, {box.max.y:.0f}, {box.max.z:.0f}) cm")


PLACE_VERSION = "2"  # bump to force every place to be imported again
# The camera is exposed for full daylight, in which a surface that reflects a quarter of the
# light already looks white (the planet's own rock is drawn far darker than a rock's true
# colour for the same reason). The modellers' colours for bare sunlit surfaces are true ones,
# so they are darkened here: by this factor, for surfaces whose brightest part is over the
# threshold. Painted metal the ship also has, and anything that glows, is left alone.
PLACE_DAYLIGHT = {"outpost": (0.45, 0.0), "station": (0.45, 0.5), "meridian": (0.45, 0.0), "anchorage": (0.45, 0.5), "tycho": (0.45, 0.0), "kiln": (0.45, 0.0)}


def build_place(name):
    """A built place (the station, the outpost): the model made by Tools/blender/make_<name>.py,
    a plain model of it to stand on and bump into, and its maker's report, which the game reads
    for the pads, lamps and people (see ASpaceSite). Surfaces the ship also has are drawn with
    the ship's own materials; the rest are made from the report's table. Skipped, with a note,
    while the place has not been modelled."""
    folder = f"/Game/Places/{name}"
    source_dir = os.path.join(PROJECT, "SourceAssets", "generated", name)
    source = os.path.join(source_dir, f"{name}.glb")
    solid_source = os.path.join(source_dir, f"{name}_collision.glb")
    report_path = os.path.join(source_dir, "report.json")
    if not all(os.path.exists(path) for path in (source, solid_source, report_path)):
        unreal.log(f"[content] place '{name}' has not been modelled yet (run blender with Tools/blender/make_{name}.py)")
        return
    with open(report_path) as handle:
        report_text = handle.read()
    surfaces = json.loads(report_text)["materials"]
    final = f"{folder}/SM_{name}"
    solid_final = f"{folder}/SM_{name}_collision"
    # Refresh place-specific PBR materials in-place without re-importing 500k-tri place GLBs!
    tex_root = os.path.join(PROJECT, "SourceAssets", "generated", "textures")
    tex_sig = ";".join(
        f"{a}:{os.path.getsize(os.path.join(tex_root, a, a + '_nor.png'))}"
        for a in ARCH_TEXTURES
        if os.path.exists(os.path.join(tex_root, a, a + "_nor.png"))
    )
    mat_stamp = hashlib.md5((SHIP_CODE + SHIP_PBR_VERSION + tex_sig + repr(PLACE_DAYLIGHT.get(name))).encode()).hexdigest()
    own_slots = []
    for slot, entry in surfaces.items():
        if slot == "glass":
            continue
        glow = entry.get("glow_nits")
        ships = SHIP_SURFACES.get(slot)
        mine = (tuple(entry["base_color"]), entry["metallic"], entry["roughness"], tuple(glow) if glow else None, entry.get("paint", 0.0))
        if ships is not None and all(abs(a - b) < 0.02 for a, b in zip(ships[0], mine[0])) and (ships[3] is None) == (mine[3] is None):
            continue
        own_slots.append((slot, entry))
    own_mat_paths = [f"{folder}/M_{slot}" for slot, _ in own_slots]
    if own_mat_paths and ASSETS.does_asset_exist(final) and not up_to_date(own_mat_paths, mat_stamp):
        factor, over = PLACE_DAYLIGHT.get(name, (1.0, 1.0))
        for slot, entry in own_slots:
            glow = entry.get("glow_nits")
            colour = list(entry["base_color"])
            if not glow and entry["metallic"] < 0.5 and max(colour) > over:
                colour = [channel * factor for channel in colour]
            surface_material(folder, f"M_{slot}", colour, entry["metallic"], entry["roughness"], glow, entry.get("paint", 0.0))
            mpath = f"{folder}/M_{slot}"
            ASSETS.set_metadata_tag(ASSETS.load_asset(mpath), "SourceStamp", mat_stamp)
            ASSETS.save_asset(mpath, only_if_is_dirty=False)
        unreal.log(f"[content] refreshed {len(own_slots)} PBR materials for place '{name}'")

    digest = hashlib.md5()
    for path in (source, solid_source):
        with open(path, "rb") as handle:
            digest.update(handle.read())
    digest.update((report_text + PLACE_VERSION + repr(PLACE_DAYLIGHT.get(name))).encode())
    stamp = digest.hexdigest()
    copied = os.path.join(PROJECT, "Content", "Places", f"{name}.json")
    if up_to_date([final, solid_final], stamp) and os.path.exists(copied):
        unreal.log(f"[content] {final} is up to date")
        return
    for old in (final, solid_final):
        if ASSETS.does_asset_exist(old):
            ASSETS.delete_asset(old)
    unreal.SystemLibrary.collect_garbage()

    def look_for(slot):
        entry = surfaces.get(slot)
        if slot == "glass":
            return ASSETS.load_asset("/Game/Ships/Wyvern/M_glass")
        if entry is None:
            raise RuntimeError(f"{name} has a surface '{slot}' that its report does not list")
        glow = entry.get("glow_nits")
        ships = SHIP_SURFACES.get(slot)
        mine = (tuple(entry["base_color"]), entry["metallic"], entry["roughness"], tuple(glow) if glow else None, entry.get("paint", 0.0))
        if ships is not None and all(abs(a - b) < 0.02 for a, b in zip(ships[0], mine[0])) and (ships[3] is None) == (mine[3] is None):
            return ASSETS.load_asset(f"/Game/Ships/Wyvern/M_{slot}")
        colour = list(entry["base_color"])
        factor, over = PLACE_DAYLIGHT.get(name, (1.0, 1.0))
        if not glow and entry["metallic"] < 0.5 and max(colour) > over:
            colour = [channel * factor for channel in colour]
        return surface_material(folder, f"M_{slot}", colour, entry["metallic"], entry["roughness"], glow, entry.get("paint", 0.0))

    mesh = import_mesh(source, f"{folder}/Parts")
    slots = mesh.get_editor_property("static_materials")
    for index, slot in enumerate(slots):
        mesh.set_material(index, look_for(str(slot.get_editor_property("material_slot_name"))))
    without_distance_field(mesh)
    if name == "tycho":
        see_through(mesh)
    move_asset(mesh, final)
    ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
    ASSETS.save_asset(final, only_if_is_dirty=False)

    # What is stood on and bumped into: its own triangles, exactly.
    solid = import_mesh(solid_source, f"{folder}/SolidParts")
    body = solid.get_editor_property("body_setup")
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    without_distance_field(solid)
    move_asset(solid, solid_final)
    ASSETS.set_metadata_tag(ASSETS.load_asset(solid_final), "SourceStamp", stamp)
    ASSETS.save_asset(solid_final, only_if_is_dirty=False)

    os.makedirs(os.path.dirname(copied), exist_ok=True)
    with open(copied, "w") as handle:
        handle.write(report_text)
    box = ASSETS.load_asset(final).get_bounding_box()
    unreal.log(f"[content] built {final}, {len(slots)} surfaces, "
               f"from ({box.min.x:.0f}, {box.min.y:.0f}, {box.min.z:.0f}) to ({box.max.x:.0f}, {box.max.y:.0f}, {box.max.z:.0f}) cm")


def build_places():
    for name in ("station", "outpost", "meridian", "anchorage", "tycho", "kiln"):
        build_place(name)


# The firearms: built by Tools/blender/make_weapons.py, with +X toward the muzzle and the origin at
# the grip. Their surfaces and colours are listed in the report that script writes.
WEAPON_VERSION = "4"  # bump to force the weapons to be imported again
WEAPON_WEAR_SCALE = 2.0  # their UVs are already ten to the metre; this makes the wear finer still


# A gun is held a hand's breadth from the eye. The ship's paint chips to bright steel along the whole of
# every edge, which at this size drew a white outline round each part, and its plate scan drew a grid on the
# sides. Here the coating is a fine even grain; edges are rubbed smooth, and only bare in short broken runs.
WEAPON_LOOK = (
    ("float chipped = saturate((worn * (0.45 + 0.85 * fine) + texA.b * 0.22 - 0.56) * 5.0) * Paint;",
     "float patchy = Surface.Cloud(UV * 1.7 + 11.3);\n"
     "float chipped = smoothstep(0.60, 0.74, worn * (0.26 + 0.42 * fine + 0.44 * patchy)) * Paint;\n"
     "float rubbed = saturate(worn * (0.35 + 0.65 * patchy)) * (1.0 - chipped);"),
    ("float3 texMod = lerp(float3(1.0, 1.0, 1.0), texD * 1.42, 0.78);", "float3 texMod = lerp(float3(1.0, 1.0, 1.0), texD * 1.42, 0.16);"),
    ("colour = lerp(colour, float3(0.52, 0.53, 0.56), chipped);", "colour *= 1.0 + 0.30 * rubbed;\ncolour = lerp(colour, float3(0.235, 0.238, 0.245), chipped);"),
    ("float2 finalNxy = nxy + float2(microDx, microDy) * 0.12;", "float2 finalNxy = nxy * 0.14 + float2(microDx, microDy) * 0.10 * (1.0 - rubbed);"),
    ("Metallic = saturate(lerp(MetalRough.x + texA.b * 0.12, 1.0, chipped));", "Metallic = saturate(lerp(MetalRough.x, 0.9, chipped));"),
    ("Roughness = saturate(MetalRough.y + (texA.g - 0.5) * 0.36 + (fine - 0.5) * 0.16 + grime * 0.24 - chipped * 0.14);",
     "Roughness = saturate(MetalRough.y + (texA.g - 0.5) * 0.12 + (fine - 0.5) * 0.14 + grime * 0.20 - rubbed * 0.09 - chipped * 0.10);"),
)


def weapon_code():
    code = SHIP_CODE
    for old, new in WEAPON_LOOK:
        if code.count(old) != 1:
            raise RuntimeError(f"The ship's paint shader changed; the weapons' version of it needs a look: {old[:60]}")
        code = code.replace(old, new)
    return code


def build_weapons():
    folder = "/Game/Weapons/Space"
    source_dir = os.path.join(PROJECT, "SourceAssets", "generated", "weapons")
    report_path = os.path.join(source_dir, "report.json")
    if not os.path.exists(report_path):
        raise RuntimeError(f"{report_path} is missing; run blender with Tools/blender/make_weapons.py (see its header)")
    with open(report_path) as handle:
        report = json.load(handle)
    surfaces = report["materials"]
    # In the game's daylight the pale grey shell the models were drawn with comes out near white;
    # it is taken down to the grey of the armour's plates.
    surfaces["gun_body"]["color"] = [0.105, 0.115, 0.128]
    surfaces["gun_body"].update(metallic=0.12, roughness=0.54)
    surfaces["gun_dark"].update(metallic=0.30, roughness=0.56)
    finals = [f"{folder}/SM_{name}" for name in report["weapons"]]
    digest = hashlib.md5((repr(surfaces) + weapon_code() + f"{WEAPON_VERSION} {WEAPON_WEAR_SCALE}").encode())
    for name in report["weapons"]:
        with open(os.path.join(source_dir, f"{name}.glb"), "rb") as handle:
            digest.update(handle.read())
    stamp = digest.hexdigest()
    if up_to_date(finals, stamp):
        unreal.log(f"[content] weapons are up to date")
        return
    for final in finals:
        if ASSETS.does_asset_exist(final):
            ASSETS.delete_asset(final)
    unreal.SystemLibrary.collect_garbage()

    looks = {}
    for slot, look in surfaces.items():
        if slot == "gun_glass":
            # Sight windows and lenses: tinted glass, seen from both sides.
            glass, path = material_asset(folder, f"M_{slot}", fresh=True)
            glass.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
            glass.set_editor_property("two_sided", True)
            glass.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
            connect_property(color_node(glass, look["color"], 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
            connect_property(constant(glass, 0.22, 150), "", unreal.MaterialProperty.MP_OPACITY)
            connect_property(constant(glass, look["roughness"], 250), "", unreal.MaterialProperty.MP_ROUGHNESS)
            connect_property(constant(glass, 0.6, 350), "", unreal.MaterialProperty.MP_SPECULAR)
            looks[slot] = finish(glass, path)
        else:
            looks[slot] = surface_material(folder, f"M_{slot}", look["color"], look["metallic"], look["roughness"], look["glow"],
                                           look["paint"], uv_scale=WEAPON_WEAR_SCALE, code=weapon_code())

    for name, final in zip(report["weapons"], finals):
        mesh = import_mesh(os.path.join(source_dir, f"{name}.glb"), f"{folder}/Parts")
        has_glass_slot = False
        for index, slot in enumerate(mesh.get_editor_property("static_materials")):
            slot_name = str(slot.get_editor_property("material_slot_name"))
            if slot_name not in looks:
                raise RuntimeError(f"the {name} has a surface '{slot_name}' that the weapons report does not list")
            mesh.set_material(index, looks[slot_name])
            if slot_name == "gun_glass":
                has_glass_slot = True
        if has_glass_slot:
            without_nanite(mesh)
        else:
            exact_fallback(mesh)
        move_asset(mesh, final)
        ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
        ASSETS.save_asset(final, only_if_is_dirty=False)
        box = ASSETS.load_asset(final).get_bounding_box()
        unreal.log(f"[content] built {final}, from ({box.min.x:.1f}, {box.min.y:.1f}, {box.min.z:.1f}) to ({box.max.x:.1f}, {box.max.y:.1f}, {box.max.z:.1f}) cm")
    # The scanned real firearms these replace.
    for old in ASSETS.list_assets(folder, recursive=False):
        path = old.split(".")[0]
        if path not in finals and "/M_gun_" not in path:
            ASSETS.delete_asset(path)


ARMOR_VERSION = "1"  # bump to force the armour to be imported again
ARMOR_WEAR_SCALE = 6.0  # the wear patterns are sized for a ship's hull; a person is smaller


def build_armor():
    """The player's body: armour built by Tools/blender/make_armor.py on the mannequin's own
    skeleton, so that every mannequin animation plays on it. Its surfaces and their colours
    are listed in the report that script writes."""
    folder = "/Game/Characters/Armor"
    source_dir = os.path.join(PROJECT, "SourceAssets", "generated", "armor")
    source = os.path.join(source_dir, "armor.fbx")
    if not os.path.exists(source):
        raise RuntimeError(f"{source} is missing; run blender with Tools/blender/make_armor.py (see its header)")
    with open(os.path.join(source_dir, "report.json")) as handle:
        surfaces = json.load(handle)["materials"]
    final = f"{folder}/SK_armor"
    with open(source, "rb") as handle:
        stamp = hashlib.md5(handle.read() + repr(surfaces).encode() + SHIP_CODE.encode() + CLIP_NEAR_CODE.encode()
                            + f"{ARMOR_VERSION} {ARMOR_WEAR_SCALE}".encode()).hexdigest()
    if up_to_date([final], stamp):
        unreal.log(f"[content] {final} is up to date")
        return
    if ASSETS.does_asset_exist(final):
        ASSETS.delete_asset(final)
        unreal.SystemLibrary.collect_garbage()

    looks = {}
    for slot, look in surfaces.items():
        looks[slot] = surface_material(folder, f"M_{slot}", look["base_color"], look["metallic"], look["roughness"],
                                       look["glow_nits"], look["paint"], uv_scale=ARMOR_WEAR_SCALE, worn_by_player=True, skeletal=True)

    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_as_skeletal", True)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    options.set_editor_property("skeleton", ASSETS.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin"))
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("import_animations", False)
    options.set_editor_property("create_physics_asset", False)
    data = options.get_editor_property("skeletal_mesh_import_data")
    data.set_editor_property("import_morph_targets", False)
    data.set_editor_property("use_t0_as_ref_pose", False)
    data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", source)
    task.set_editor_property("destination_path", f"{folder}/Parts")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    task.set_editor_property("factory", unreal.FbxFactory())
    task.set_editor_property("options", options)
    TOOLS.import_asset_tasks([task])
    mesh = None
    for imported in task.get_editor_property("imported_object_paths"):
        asset = ASSETS.load_asset(imported)
        if isinstance(asset, unreal.SkeletalMesh):
            mesh = asset
    if mesh is None:
        raise RuntimeError(f"import of {source} produced no skeletal mesh")
    materials = []
    for entry in mesh.get_editor_property("materials"):
        name = str(entry.get_editor_property("material_slot_name"))
        if name not in looks:
            raise RuntimeError(f"the armour has a surface '{name}' that its report does not list")
        entry.set_editor_property("material_interface", looks[name])
        materials.append(entry)
    mesh.set_editor_property("materials", materials)
    move_asset(mesh, final)
    ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
    ASSETS.save_asset(final, only_if_is_dirty=False)
    unreal.log(f"[content] built {final}: {len(materials)} surfaces ({', '.join(str(m.get_editor_property('material_slot_name')) for m in materials)})")
    # The spacesuit this replaces.
    if ASSETS.does_directory_exist("/Game/Characters/Suit"):
        ASSETS.delete_directory("/Game/Characters/Suit")


# People: flat colours, with everything a texture would carry painted on the mesh's vertices
# (lips, brows, seams, grime, soft shading). Vertex colours arrive as display colours, as the
# ship's wear masks do.
PERSON_CODE = r"""
float3 paint = pow(saturate(Paint.rgb), 2.2);
return Base.rgb * Tint.rgb * paint;
"""
PEOPLE_VERSION = "3"  # bump to force the people to be imported again
PEOPLE_DAYLIGHT = 0.5  # their true colours are darkened for the daylight exposure, as the places' are (see PLACE_DAYLIGHT)
PERSON_SHEEN = {"skin": 0.35, "cloth": 0.2, "leather": 0.4, "hair": 0.35, "eye": 0.6, "metal": 0.5, "rubber": 0.3}


def person_material(folder, name, look, worn_by_player):
    """One surface of a person: its colour times what is painted on the vertices, times a tint
    the game may set (so two people in the same coat need not wear the same colour). Skin lets
    a little light through, which is most of what stops it looking like painted plastic."""
    material, path = material_asset(folder, name, fresh=True)
    kind = look.get("kind", "cloth")
    tint = expr(material, unreal.MaterialExpressionVectorParameter, -700, 500)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    colour = custom_node(material, PERSON_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                         [("Paint", expr(material, unreal.MaterialExpressionVertexColor, -700, 100), ""),
                          ("Base", color_node(material, [channel * PEOPLE_DAYLIGHT for channel in look["base_color"]], 300), ""),
                          ("Tint", tint, "")], -300, 100)
    connect_property(colour, "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(constant(material, look.get("roughness", 0.7), 700), "", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(constant(material, look.get("metallic", 0.0), 800), "", unreal.MaterialProperty.MP_METALLIC)
    connect_property(constant(material, PERSON_SHEEN.get(kind, 0.3), 900), "", unreal.MaterialProperty.MP_SPECULAR)
    if kind == "skin":
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SUBSURFACE)
        r, g, b = look["base_color"]
        connect_property(color_node(material, (min(1.0, r * 1.6 + 0.1), g * 0.45, b * 0.35), 1000), "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
        connect_property(constant(material, 0.75, 1150), "", unreal.MaterialProperty.MP_OPACITY)
    if worn_by_player:
        # (What is within a hand of the wearer's own eye is not drawn: see CLIP_NEAR_CODE.)
        clip = custom_node(material, CLIP_NEAR_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                           [("Depth", expr(material, unreal.MaterialExpressionPixelDepth, -700, 1300), ""),
                            ("WP", expr(material, unreal.MaterialExpressionWorldPosition, -700, 1400), ""),
                            ("Cam", expr(material, unreal.MaterialExpressionCameraPositionWS, -700, 1500), "")], -300, 1300)
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        connect_property(clip, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    return finish(material, path)


def build_people():
    """The people: the player and everyone met at the station and the outpost, built by
    Tools/blender/make_people.py on the mannequin's skeleton. Skipped, with a note, until they
    have been modelled."""
    root = "/Game/Characters/People"
    source_dir = os.path.join(PROJECT, "SourceAssets", "generated", "people")
    report_path = os.path.join(source_dir, "report.json")
    if not os.path.exists(report_path):
        unreal.log("[content] the people have not been modelled yet (run blender with Tools/blender/make_people.py)")
        return
    with open(report_path) as handle:
        report_text = handle.read()
    report = json.loads(report_text)
    copied = os.path.join(PROJECT, "Content", "Characters", "people.json")
    for name, person in report.items():
        if not isinstance(person, dict) or "fbx" not in person:
            continue
        source = os.path.join(source_dir, name, os.path.basename(person["fbx"]))
        if not os.path.exists(source):
            unreal.log_warning(f"[content] {source} is missing; '{name}' is left out")
            continue
        final = f"{root}/SK_{name}"
        with open(source, "rb") as handle:
            stamp = hashlib.md5(handle.read() + json.dumps(person["materials"], sort_keys=True).encode()
                                + (PERSON_CODE + CLIP_NEAR_CODE + PEOPLE_VERSION + str(PEOPLE_DAYLIGHT)).encode()).hexdigest()
        if up_to_date([final], stamp) and os.path.exists(copied):
            unreal.log(f"[content] {final} is up to date")
            continue
        if ASSETS.does_asset_exist(final):
            ASSETS.delete_asset(final)
            unreal.SystemLibrary.collect_garbage()
        folder = f"{root}/{name}"
        looks = {slot: person_material(folder, f"M_{slot}", look, worn_by_player=(name == "pilot"))
                 for slot, look in person["materials"].items()}

        options = unreal.FbxImportUI()
        options.set_editor_property("import_mesh", True)
        options.set_editor_property("import_as_skeletal", True)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        options.set_editor_property("skeleton", ASSETS.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin"))
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        options.set_editor_property("import_animations", False)
        options.set_editor_property("create_physics_asset", False)
        data = options.get_editor_property("skeletal_mesh_import_data")
        data.set_editor_property("import_morph_targets", False)
        data.set_editor_property("use_t0_as_ref_pose", False)
        data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", source)
        task.set_editor_property("destination_path", f"{folder}/Parts")
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        task.set_editor_property("factory", unreal.FbxFactory())
        task.set_editor_property("options", options)
        TOOLS.import_asset_tasks([task])
        mesh = None
        for imported in task.get_editor_property("imported_object_paths"):
            asset = ASSETS.load_asset(imported)
            if isinstance(asset, unreal.SkeletalMesh):
                mesh = asset
        if mesh is None:
            raise RuntimeError(f"import of {source} produced no skeletal mesh")
        materials = []
        for entry in mesh.get_editor_property("materials"):
            slot = str(entry.get_editor_property("material_slot_name"))
            if slot not in looks:
                raise RuntimeError(f"{name} has a surface '{slot}' that the people's report does not list")
            entry.set_editor_property("material_interface", looks[slot])
            materials.append(entry)
        mesh.set_editor_property("materials", materials)
        # Coarser versions for when the person is small on screen: a crowd at full detail is
        # millions of triangles to bend into shape every frame.
        levels = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(mesh, 4, True, True)
        move_asset(mesh, final)
        ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
        ASSETS.save_asset(final, only_if_is_dirty=False)
        unreal.log(f"[content] built {final}: {len(materials)} surfaces, levels of detail made: {levels}")
    os.makedirs(os.path.dirname(copied), exist_ok=True)
    with open(copied, "w") as handle:
        handle.write(report_text)


def build_tree_preview():
    """Fallback trees when no scanned ones are present: one dark green, drawn on instanced cones."""
    material, path = material_asset(ROOT, "M_TreePreview")
    connect_property(color_node(material, (0.012, 0.045, 0.010), 0), "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(constant(material, 0.9, 200), "", unreal.MaterialProperty.MP_ROUGHNESS)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    finish(material, path)


# --- scanned surfaces: trees, plants, rocks --------------------------------------------------

def filled(colour_path):
    """The copy of a foliage colour texture whose black background has been filled in."""
    path = os.path.join(PREPARED, "filled", os.path.splitext(os.path.basename(colour_path))[0] + ".png")
    if not os.path.exists(path):
        raise RuntimeError(f"{path} is missing; run python3 Tools/assets/fill_cutouts.py")
    return path


def luma(rgb):
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def leaf_balance(colour_path, brightness, pull=LEAF_PULL):
    """The red, green, blue multiplier that brings a leafy scan to LEAF_TARGET (times brightness).
    pull is how far its hue is drawn toward that green: low keeps autumn colours."""
    with open(os.path.join(PREPARED, "filled", "means.json")) as handle:
        mean = json.load(handle)[os.path.splitext(os.path.basename(colour_path))[0]]
    gain = [(target / max(m, 1e-4)) ** pull for target, m in zip(LEAF_TARGET, mean)]
    level = brightness * luma(LEAF_TARGET) / luma([m * g for m, g in zip(mean, gain)])
    return [g * level for g in gain]


def scan_material(folder, name, diffuse, normal=None, alpha=None, alpha_from_diffuse=False, tint=1.0, billboard=False):
    """One scanned surface on an instanced mesh. It dissolves with distance; with a cut-out it is
    two-sided and lets light through, like leaves. Distant tree billboards skip the expensive
    two-sided foliage subsurface pass while keeping full masked lighting and canopy colour match."""
    material, path = material_asset(folder, name)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("opacity_mask_clip_value", CLIP)
    color = texture_sample(material, diffuse, "color", 0)
    hue = tint if isinstance(tint, (list, tuple)) else (tint, tint, tint)
    if billboard:
        hue = [c * 1.12 for c in hue]
    shade = expr(material, unreal.MaterialExpressionMultiply, -400, 0)
    connect(color, "RGB", shade, "A")
    connect(color_node(material, hue, 120), "", shade, "B")
    leafy = alpha is not None or alpha_from_diffuse
    massed = None
    if leafy:
        # A tree close by is bright leaves with dark gaps between them. Far off the gaps are
        # smaller than a picture element and the whole crown should average darker, the colour of
        # the forest canopy the ground turns into beyond the last trees; drawn at full leaf
        # brightness, distant trees stand out pale against it.
        world = expr(material, unreal.MaterialExpressionWorldPosition, -1100, 1300)
        camera = expr(material, unreal.MaterialExpressionCameraPositionWS, -1100, 1400)
        distance = expr(material, unreal.MaterialExpressionDistance, -900, 1350)
        connect(world, "", distance, "A")
        connect(camera, "", distance, "B")
        massed = custom_node(material, "return lerp(1.0, MASSED_LEAF, smoothstep(15000.0, 90000.0, Dist));".replace("MASSED_LEAF", f"{MASSED_LEAF:.3f}"),
                             unreal.CustomMaterialOutputType.CMOT_FLOAT1, [("Dist", distance, "")], -700, 1350)
        far_shade = expr(material, unreal.MaterialExpressionMultiply, -250, 0)
        connect(shade, "", far_shade, "A")
        connect(massed, "", far_shade, "B")
        shade = far_shade
    connect_property(shade, "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(constant(material, 0.88 if billboard else 0.85, 500), "", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(constant(material, 0.12 if billboard else 0.2, 600), "", unreal.MaterialProperty.MP_SPECULAR)
    if normal is not None and not billboard:
        connect_property(texture_sample(material, normal, "normal", 250), "RGB", unreal.MaterialProperty.MP_NORMAL)

    mask = distance_fade(material, 1000)
    material.set_editor_property("two_sided", leafy)
    use_subsurface = leafy
    material.set_editor_property(
        "shading_model",
        unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE if use_subsurface else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    if leafy:
        cut = expr(material, unreal.MaterialExpressionMultiply, -300, 1000)
        if alpha_from_diffuse:
            connect(color, "A", cut, "A")
        else:
            connect(texture_sample(material, alpha, "gray", 380), "R", cut, "A")
        connect(mask, "", cut, "B")
        mask = cut
        if use_subsurface:
            through = expr(material, unreal.MaterialExpressionMultiply, -400, 700)
            connect(color, "RGB", through, "A")
            connect(color_node(material, [0.55 * c for c in hue], 820), "", through, "B")
            far_through = expr(material, unreal.MaterialExpressionMultiply, -250, 700)
            connect(through, "", far_through, "A")
            connect(massed, "", far_through, "B")
            connect_property(far_through, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    connect_property(mask, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    return finish(material, path)


def grass_material(folder, textures):
    """Shade the original scanned blade surfaces, including on the wider clumps."""
    material, path = material_asset(folder, "M_Grass")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("opacity_mask_clip_value", CLIP)
    material.set_editor_property("two_sided", True)
    material.set_editor_property("used_with_nanite", True)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    material.set_editor_property("tangent_space_normal", True)

    vertex_color = expr(material, unreal.MaterialExpressionVertexColor, -900, 0)
    random = expr(material, unreal.MaterialExpressionPerInstanceRandom, -1200, 120)
    dryness = expr(material, unreal.MaterialExpressionPerInstanceCustomData, -1200, 220)
    dryness.set_editor_property("data_index", 0)
    world = expr(material, unreal.MaterialExpressionWorldPosition, -1200, 360)
    time = expr(material, unreal.MaterialExpressionTime, -900, 500)
    vert_tone = custom_node(material, GRASS_VERT_TONE_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT4,
                            [("WP", world, ""), ("Rand", random, ""), ("Dry", dryness, "")], -900, 160)
    interp_tone = expr(material, unreal.MaterialExpressionVertexInterpolator, -650, 160)
    connect(vert_tone, "", interp_tone, "VS")
    live = texture_sample(material, textures["D"], "color", 630)
    straw = texture_sample(material, textures["Dry"], "color", 880)
    arm = texture_sample(material, textures["ARM"], "data", 1130)
    normal = texture_sample(material, textures["N"], "normal", 1380)
    color = custom_node(material, GRASS_PIXEL_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                        [("VC", vertex_color, ""), ("ToneAge", interp_tone, ""),
                         ("Live", live, "RGB"), ("Straw", straw, "RGB")], -400, 0,
                        extra_outputs=(("Subsurface", unreal.CustomMaterialOutputType.CMOT_FLOAT3),))
    wind = custom_node(material, GRASS_WIND_CODE, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                       [("VC", vertex_color, ""), ("WP", world, ""), ("Time", time, "")], -400, 400)
    mp = unreal.MaterialProperty
    connect_property(color, "", mp.MP_BASE_COLOR)
    connect_property(wind, "", mp.MP_WORLD_POSITION_OFFSET)
    connect_property(color, "Subsurface", mp.MP_SUBSURFACE_COLOR)
    connect_property(live, "A", mp.MP_OPACITY_MASK)
    connect_property(normal, "RGB", mp.MP_NORMAL)
    connect_property(arm, "R", mp.MP_AMBIENT_OCCLUSION)
    connect_property(arm, "G", mp.MP_ROUGHNESS)
    connect_property(arm, "B", mp.MP_METALLIC)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)
    return finish(material, path)


# Screen share at which each tree level takes over (1 is the full height of the view). With the
# 60 degree camera a 16 m tree transitions: LOD0 (<33 m) -> LOD1 (33-73 m) -> LOD2 (73-165 m) ->
# LOD3 4-triangle billboard (165 m .. 2,400 m), keeping crisp full-3D LOD0/LOD1/LOD2 trees through
# the entire foreground and midground (~165 m) while distant forest walls transition cleanly to
# lightweight LOD3 billboards for high dense-forest FPS.
TREE_LOD_SCREEN_SIZES = [1.0, 0.48, 0.22, 0.11]
TREE_IMPORT_VERSION = "3"  # bump to force every tree mesh to be imported again


def build_trees(tree):
    """Imports the levels of detail made by Tools/blender/prepare_tree.py and joins them into one mesh per variant.

    Materials are rebuilt on every run, in place. Meshes are only re-imported when their prepared
    files or settings have changed, because that takes minutes per tree.
    """
    tree_id = tree["id"]
    folder = f"{ROOT}/Trees"
    prepared = os.path.join(PREPARED, tree_id + "_lods")
    report_path = os.path.join(prepared, "report.json")
    if not os.path.exists(report_path):
        raise RuntimeError(f"{report_path} is missing; run Tools/assets/build_trees.py")
    with open(report_path) as handle:
        report_text = handle.read()
    report = json.loads(report_text)
    # A scan from Poly Haven, or a tree grown by Tools/assets/build_generated_trees.py.
    source = os.path.join(PROJECT, "SourceAssets", "generated", "trees") if tree.get("source") == "generated" else SOURCE
    textures_dir = os.path.join(source, tree_id, "textures")

    # The source file says which pictures each of its materials uses.
    with open(os.path.join(source, tree_id, f"{tree_id}_1k.gltf")) as handle:
        gltf = json.load(handle)

    def image_of(texture_info):
        if texture_info is None:
            return None
        return os.path.join(source, tree_id, gltf["images"][gltf["textures"][texture_info["index"]]["source"]]["uri"])

    cache = {}

    def texture(file_path, kind):
        if file_path is None:
            return None
        if file_path not in cache:
            name = "T_" + os.path.splitext(os.path.basename(file_path))[0]
            cache[file_path] = import_texture(file_path, folder, name, kind)
        return cache[file_path]

    # Every tree's leaves are balanced to the same brightness, as the smaller plants are; tint is
    # then relative to that, and pull (optional) says how much of the species' own hue to give up.
    foliage_tint = leaf_balance(os.path.join(textures_dir, tree["alpha"].replace("_alpha_", "_diff_")), tree["tint"],
                                tree.get("pull", LEAF_PULL))
    materials = {}
    for source_material in gltf["materials"]:
        name = source_material["name"]
        diffuse_path = image_of(source_material.get("pbrMetallicRoughness", {}).get("baseColorTexture"))
        if diffuse_path is None:
            continue
        is_foliage = re.search(tree["foliage"], name) is not None
        diffuse = texture(filled(diffuse_path) if is_foliage else diffuse_path, "color")
        normal = texture(image_of(source_material.get("normalTexture")), "normal_gl")
        alpha = texture(os.path.join(textures_dir, tree["alpha"]), "gray") if is_foliage else None
        materials[name] = scan_material(folder, "M_" + name, diffuse, normal, alpha, tint=foliage_tint if is_foliage else 1.0)
    for variant in report["variants"]:
        billboard = next(level for level in variant["levels"] if level.get("billboard"))
        picture = import_texture(os.path.join(prepared, billboard["picture"]), folder, f"T_{variant['name']}_billboard", "color")
        materials[variant["name"] + "_LOD3_billboard"] = scan_material(
            folder, f"M_{variant['name']}_billboard", picture, alpha_from_diffuse=True, tint=foliage_tint, billboard=True)

    # The tint and pull only change the materials, which are rebuilt every run, so they are not
    # part of what decides whether the meshes are imported again.
    settings = {key: value for key, value in tree.items() if key not in ("tint", "pull")}
    stamp = hashlib.md5((TREE_IMPORT_VERSION + report_text + json.dumps(settings, sort_keys=True)).encode()).hexdigest()
    finals = [f"{folder}/SM_{variant['name']}" for variant in report["variants"]]
    if up_to_date(finals, stamp):
        unreal.log(f"[content] {tree_id}: {len(materials)} materials rebuilt, meshes up to date")
        return

    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for variant, final in zip(report["variants"], finals):
        name = variant["name"]
        levels = [import_mesh(os.path.join(prepared, level["file"]), f"{folder}/Parts") for level in variant["levels"]]
        mesh = levels[0]
        without_nanite(mesh)
        for index, source in enumerate(levels[1:], start=1):
            if subsystem.set_lod_from_static_mesh(mesh, index, source, 0, True) < 0:
                raise RuntimeError(f"could not add level {index} to {name}")
        without_distance_field(mesh)

        # Swap the importer's placeholder materials for ours, matched by slot name.
        slots = mesh.get_editor_property("static_materials")
        for index, slot in enumerate(slots):
            slot_name = str(slot.get_editor_property("material_slot_name"))
            ours = materials.get(slot_name) or next(
                (m for key, m in materials.items() if key in slot_name or slot_name in key), None)
            if ours is None:
                raise RuntimeError(f"{name}: no material for slot '{slot_name}' (have {sorted(materials)})")
            mesh.set_material(index, ours)
        if hasattr(subsystem, "set_lod_screen_sizes"):
            subsystem.set_lod_screen_sizes(mesh, TREE_LOD_SCREEN_SIZES[: len(levels)])
        move_asset(mesh, final)
        ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
        ASSETS.save_asset(final, only_if_is_dirty=False)
        unreal.log(f"[content] built {final} with {len(levels)} levels and {len(slots)} material slots")


COVER_IMPORT_VERSION = "3"  # bump to force the ground-cover meshes to be imported again

# Automated 4-level LOD reduction chains built by Unreal's StaticMeshEditorSubsystem for every
# grass, plant, flower, fern, bush, thicket, rock, and crag mesh (including future Megascans).
COVER_LODS = [(1.0, 1.0), (0.42, 0.28), (0.16, 0.10), (0.06, 0.035)]
GRASS_NEAR_LODS = [(1.0, 1.0), (0.35, 0.18), (0.12, 0.075), (0.04, 0.035)]
COVER_LOD_MIN_VERTICES = 60  # tiny 6-tri crossed cards are already optimal; everything else gets 4 LODs
FOLIAGE_LOD_OPT_VERSION = "v6_fast_water_and_forest"


def with_levels_of_detail(mesh, table=None):
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if subsystem.get_number_verts(mesh, 0) < COVER_LOD_MIN_VERTICES:
        return False
    spec = table or COVER_LODS
    options = unreal.StaticMeshReductionOptions()
    options.set_editor_property("auto_compute_lod_screen_size", False)
    levels = []
    for share, screen in spec:
        level = unreal.StaticMeshReductionSettings()
        level.set_editor_property("percent_triangles", share)
        level.set_editor_property("screen_size", screen)
        levels.append(level)
    options.set_editor_property("reduction_settings", levels)
    if subsystem.set_lods(mesh, options) < 0:
        raise RuntimeError(f"could not make levels of detail for {mesh.get_name()}")
    return True


def optimize_foliage_lods_everywhere():
    """Automated LOD & distant-shadow optimizer across all planet trees, grass, cover, and Megascans.
    Runs in-place without re-importing GLBs:
      - Trees: applies TREE_LOD_SCREEN_SIZES (forcing manual screen sizes) and disables dynamic
        shadow casting on LOD1/LOD2/LOD3 (so LOD0 foreground trees cast full crisp shadows while
        distant trees skip sub-pixel alpha-masked CSM shadow draws for high dense-forest FPS).
      - Grass & cover: generates automated 4-level LODs down to 60 verts (cutting 1,400-tri grass
        tufts by ~70% beyond 3 m) and disables distant LOD2/LOD3 shadows on small foliage & rocks.
    """
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    stamp = hashlib.md5((FOLIAGE_LOD_OPT_VERSION + repr(TREE_LOD_SCREEN_SIZES) + repr(COVER_LODS) + repr(GRASS_NEAR_LODS)).encode()).hexdigest()
    trees_updated = 0
    cover_updated = 0

    def disable_lod_shadows(mesh, min_lod):
        lod_count = subsystem.get_lod_count(mesh)
        for lod_idx in range(min_lod, lod_count):
            sec_count = mesh.get_num_sections(lod_idx) if hasattr(mesh, "get_num_sections") else subsystem.get_number_materials(mesh)
            for sec_idx in range(sec_count):
                try:
                    subsystem.enable_section_cast_shadow(mesh, False, lod_idx, sec_idx)
                    subsystem.enable_section_affect_distance_field_lighting(mesh, False, lod_idx, sec_idx)
                except Exception:
                    pass

    for folder in (f"{ROOT}/Trees", "/Game/Megascans/Trees"):
        if not ASSETS.does_directory_exist(folder):
            continue
        for path in ASSETS.list_assets(folder, recursive=True):
            asset_path = path.split(".")[0]
            if not asset_path.split("/")[-1].startswith("SM_"):
                continue
            mesh = ASSETS.load_asset(asset_path)
            if not isinstance(mesh, unreal.StaticMesh):
                continue
            if ASSETS.get_metadata_tag(mesh, "LodOptStamp") == stamp:
                continue
            lod_count = subsystem.get_lod_count(mesh)
            if lod_count >= 2:
                sizes = TREE_LOD_SCREEN_SIZES[:lod_count]
                subsystem.set_lod_screen_sizes(mesh, sizes)
                disable_lod_shadows(mesh, 1)
            elif subsystem.get_number_verts(mesh, 0) >= 200:
                with_levels_of_detail(mesh, COVER_LODS)
                disable_lod_shadows(mesh, 1)
            ASSETS.set_metadata_tag(mesh, "LodOptStamp", stamp)
            ASSETS.save_asset(asset_path, only_if_is_dirty=False)
            trees_updated += 1

    # Note: /Game/Planet/Cliffs is intentionally excluded here so sculpted cliff formations keep their
    # dedicated CLIFF_LODS chain and LOD0-LOD2 shadow casting configured by build_cliffs().
    for folder in (f"{ROOT}/Cover", "/Game/Megascans/Cover"):
        if not ASSETS.does_directory_exist(folder):
            continue
        for path in ASSETS.list_assets(folder, recursive=True):
            asset_path = path.split(".")[0]
            name = asset_path.split("/")[-1]
            if not name.startswith("SM_"):
                continue
            mesh = ASSETS.load_asset(asset_path)
            if not isinstance(mesh, unreal.StaticMesh):
                continue
            if ASSETS.get_metadata_tag(mesh, "LodOptStamp") == stamp:
                continue
            # Nanite scans have their own cluster hierarchy. The triangle
            # reducer breaks split normals and thin stems at blade junctions.
            if mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
                continue
            table = GRASS_NEAR_LODS if name.startswith("SM_grass_near_") else COVER_LODS
            with_levels_of_detail(mesh, table)
            # Keep crisp shadows on big mountain crags through LOD2; disable distant LOD2+ shadows on small foliage/rocks.
            if not name.startswith("SM_crag_"):
                disable_lod_shadows(mesh, 2)
            else:
                disable_lod_shadows(mesh, 3)
            ASSETS.set_metadata_tag(mesh, "LodOptStamp", stamp)
            ASSETS.save_asset(asset_path, only_if_is_dirty=False)
            cover_updated += 1

    if trees_updated or cover_updated:
        unreal.log(f"[content] automated LOD & shadow optimization applied to {trees_updated} trees and {cover_updated} cover/grass meshes")


def build_cover():
    """Everything small on the ground: scanned grass in three rings, and the plants, rocks and
    dead wood listed in Tools/assets/cover.json. Meshes are named SM_<kind>_<variant>; the game
    places each kind by its own rules."""
    folder = f"{ROOT}/Cover"

    def source_texture(asset_id, suffix, kind, cutout=False):
        file_path = os.path.join(SOURCE, asset_id, "textures", f"{asset_id}_{suffix}_1k.jpg")
        return import_texture(filled(file_path) if cutout else file_path, folder, f"T_{asset_id}_{suffix}", kind)

    def variants(directory):
        report_path = os.path.join(directory, "report.json")
        if not os.path.exists(report_path):
            raise RuntimeError(f"{report_path} is missing; run python3 Tools/assets/build_cover.py")
        with open(report_path) as handle:
            return json.load(handle)

    # These low crowns have two materials and a measured root plane.
    # Don't pass them through the old one-material cover reducer.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import import_desert_succulents as rosettes
    wanted = rosettes.install()
    groups = []  # (source folder, [(file name, mesh name)], material)
    import import_grass_blades
    wanted.update(import_grass_blades.install())

    with open(os.path.join(PROJECT, "Tools", "assets", "cover.json")) as handle:
        entries = json.load(handle)["cover"]
    for entry in entries:
        asset_id = entry["id"]
        if asset_id == rosettes.SPECIES:
            continue
        directory = os.path.join(PREPARED, asset_id)
        alpha = source_texture(asset_id, entry["alpha"], "gray") if entry["alpha"] else None
        tint = entry["tint"]
        is_flower = entry["kind"] == "flower" or asset_id.startswith("flower_")
        if alpha is not None:
            # Wildflowers preserve 100% of their natural petal hues (no green LEAF_TARGET pull)
            # so blue/violet heliophila, golden gazania/ursinia, buttercup celandine, and star-gold empodium pop vividly.
            tint = leaf_balance(os.path.join(SOURCE, asset_id, "textures", f"{asset_id}_diff_1k.jpg"), tint,
                                pull=0.0 if is_flower else LEAF_PULL)
        if is_flower:
            base_tint = tint if isinstance(tint, (list, tuple)) else (tint, tint, tint)
            tint = [c * s for c, s in zip(base_tint, (1.35, 1.30, 1.36))]
        look = scan_material(folder, f"M_{asset_id}", source_texture(asset_id, "diff", "color", cutout=alpha is not None),
                             source_texture(asset_id, "nor_gl", "normal_gl"), alpha, tint=tint)
        names = [(v["name"], f"{entry['kind']}_{v['name']}") for v in variants(directory)["variants"]]
        groups.append((directory, names, look))

    for directory, names, material in groups:
        files = [os.path.join(directory, file_name + ".glb") for file_name, _ in names]
        digest = hashlib.md5((COVER_IMPORT_VERSION + repr(COVER_LODS)).encode())
        for file_path in files:
            with open(file_path, "rb") as handle:
                digest.update(handle.read())
        stamp = digest.hexdigest()
        finals = [f"{folder}/SM_{mesh_name}" for _, mesh_name in names]
        wanted.update(finals)
        if up_to_date(finals, stamp):
            unreal.log(f"[content] cover {names[0][1]}..: material rebuilt, meshes up to date")
            continue
        for file_path, final in zip(files, finals):
            mesh = import_mesh(file_path, f"{folder}/Parts")
            for index in range(len(mesh.get_editor_property("static_materials"))):
                mesh.set_material(index, material)
            without_nanite(mesh)
            without_distance_field(mesh)
            with_levels_of_detail(mesh)
            move_asset(mesh, final)
            ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
            ASSETS.save_asset(final, only_if_is_dirty=False)
        unreal.log(f"[content] built {len(finals)} cover meshes: {names[0][1]}..")

    # The game treats every SM_* mesh in this folder as ground cover, so drop any left from before.
    for path in ASSETS.list_assets(folder, recursive=False):
        asset_path = path.split(".")[0]
        if asset_path.split("/")[-1].startswith("SM_") and asset_path not in wanted:
            ASSETS.delete_asset(asset_path)
            unreal.log(f"[content] removed old cover mesh {asset_path}")


def build_megascans():
    """Imports staged Megascans/Fab 3D assets from SourceAssets/megascans/manifest.json into
    /Game/Megascans/{Cover,Trees} (outside /Game/Planet/Cover so build_cover never removes them)
    and ensures any direct Fab UE plugin imports under /Game/Megascans/ have HISM usage enabled."""
    manifest = load_megascans_manifest()
    assets = manifest.get("assets", [])
    imported = 0
    for entry in assets:
        asset_id = entry["id"]
        kind = entry["kind"]
        folder = "/Game/Megascans/Trees" if kind == "tree" else "/Game/Megascans/Cover"
        albedo_path = os.path.join(PROJECT, entry["albedo"])
        if not os.path.exists(albedo_path):
            continue
        mesh_path = os.path.join(PROJECT, entry["mesh"])
        if not os.path.exists(mesh_path):
            continue
        nor_path = os.path.join(PROJECT, entry["normal"]) if entry.get("normal") else None
        op_path = os.path.join(PROJECT, entry["opacity"]) if entry.get("opacity") else None
        diffuse = import_texture(albedo_path, folder, f"T_{asset_id}_D", "color")
        normal = import_texture(nor_path, folder, f"T_{asset_id}_N", "normal_gl" if entry.get("normal_gl") else "normal") if nor_path and os.path.exists(nor_path) else None
        alpha = import_texture(op_path, folder, f"T_{asset_id}_A", "gray") if op_path and os.path.exists(op_path) else None
        is_flower = kind == "flower" or asset_id.startswith("flower_")
        look = scan_material(folder, f"M_{asset_id}", diffuse, normal, alpha,
                             tint=(1.35, 1.30, 1.36) if is_flower else 1.0)
        final = f"{folder}/SM_{kind}_{asset_id}" if kind != "tree" else f"{folder}/SM_{asset_id}"
        stamp = hashlib.md5(f"{asset_id}:{os.path.getsize(mesh_path)}".encode()).hexdigest()
        if not up_to_date([final], stamp):
            mesh = import_mesh(mesh_path, f"{folder}/Parts")
            for idx in range(len(mesh.get_editor_property("static_materials"))):
                mesh.set_material(idx, look)
            without_nanite(mesh)
            without_distance_field(mesh)
            with_levels_of_detail(mesh)
            move_asset(mesh, final)
            ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
            ASSETS.save_asset(final, only_if_is_dirty=False)
            imported += 1

    # Also ensure any assets imported directly through Unreal's Fab plugin under /Game/Megascans/
    # have HISM material usage enabled so PlanetActor can scatter them cleanly.
    patched_mats = 0
    if ASSETS.does_directory_exist("/Game/Megascans"):
        for path in ASSETS.list_assets("/Game/Megascans", recursive=True):
            asset = ASSETS.load_asset(path.split(".")[0])
            if isinstance(asset, unreal.Material):
                if EDIT.set_base_material_usage(asset, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True):
                    ASSETS.save_asset(path.split(".")[0], only_if_is_dirty=True)
                    patched_mats += 1
    if imported or patched_mats:
        unreal.log(f"[content] megascans: {imported} meshes imported, {patched_mats} Fab materials enabled for instancing")


CLIFFS_VERSION = "1"
CLIFF_LODS = [(1.0, 1.0), (0.50, 0.36), (0.22, 0.14), (0.09, 0.045)]

# World-space triplanar PBR material for sculpted 3D alpine cliff walls, spires, ridge spines, and
# coastal rock ledges (/Game/Planet/Cliffs/M_CliffRock). Shares TRockDSampler across all 4 textures
# (T_Rock_D, T_Rock_N, T_Rock_A, T_Grass_D) to stay well under Metal's 16-sampler limit, blends
# seamlessly with M_PlanetGround on Arden, and adapts automatically to every planet archetype.
CLIFF_ROCK_CODE = TONE_HLSL + PROJECTED_SURFACE_HLSL + r"""
float3 N = normalize(WN + float3(0.0, 0.0, 1e-5));
float3 up = normalize((WP - PlanetCenter.rgb) + float3(0.0, 0.0, 1e-5));
float3 viewDir = normalize(V + float3(0.0, 0.0, 1e-5));

// Use metres relative to the formation origin. Reapply scale and rotation
// alone, keeping the sample stable across world rebases and noise wrap.
float3 Pm = .01*mul(GetPositionInstanceSpace(Parameters), (float3x3)GetInstanceToWorldDF(Parameters).M);
float3 gradM = CamRel * 0.01;
float2 instOff = float2(frac(InstRand * 17.31), frac(InstRand * 31.73)) * 17.3;

float2 UVX = float2(Pm.z, Pm.y) + instOff;
float2 UVY = float2(Pm.x, Pm.z) + instOff.yx;
float2 UVZ = float2(Pm.x, Pm.y) + instOff;

float2 gXx = ddx(float2(gradM.z, gradM.y)); float2 gXy = ddy(float2(gradM.z, gradM.y));
float2 gYx = ddx(float2(gradM.x, gradM.z)); float2 gYy = ddy(float2(gradM.x, gradM.z));
float2 gZx = ddx(float2(gradM.x, gradM.y)); float2 gZy = ddy(float2(gradM.x, gradM.y));

// 37-degree mid + 29-degree / 73-degree dual non-aligned far coordinates break grid repetition
// cleanly across every distance (matched to M_PlanetGround).
float2x2 rot37 = float2x2(0.7986355, -0.6018150, 0.6018150, 0.7986355);
float2x2 rot29 = float2x2(0.8746197, -0.4848096, 0.4848096, 0.8746197);
float2x2 rot73 = float2x2(0.2923717, -0.9563048, 0.9563048, 0.2923717);
float2 UVXm = mul(rot37, UVX);
float2 UVYm = mul(rot37, UVY);
float2 UVZm = mul(rot37, UVZ);
float2 gXxm = mul(rot37, gXx); float2 gXym = mul(rot37, gXy);
float2 gYxm = mul(rot37, gYx); float2 gYym = mul(rot37, gYy);
float2 gZxm = mul(rot37, gZx); float2 gZym = mul(rot37, gZy);
float2 UVXf1 = mul(rot29, UVX);
float2 UVYf1 = mul(rot29, UVY);
float2 UVZf1 = mul(rot29, UVZ);
float2 gXxf1 = mul(rot29, gXx); float2 gXyf1 = mul(rot29, gXy);
float2 gYxf1 = mul(rot29, gYx); float2 gYyf1 = mul(rot29, gYy);
float2 gZxf1 = mul(rot29, gZx); float2 gZyf1 = mul(rot29, gZy);
float2 UVXf = mul(rot73, UVX);
float2 UVYf = mul(rot73, UVY);
float2 UVZf = mul(rot73, UVZ);
float2 gXxf = mul(rot73, gXx); float2 gXyf = mul(rot73, gXy);
float2 gYxf = mul(rot73, gYx); float2 gYyf = mul(rot73, gYy);
float2 gZxf = mul(rot73, gZx); float2 gZyf = mul(rot73, gZy);

float3 bw = pow(abs(N), 5.0);
bw /= max(bw.x + bw.y + bw.z, 1e-5);

#define CTAP(T, UV, GX, GY, S) Texture2DSampleGrad(T, TRockDSampler, (UV) / (S), (GX) / (S), (GY) / (S))
#define CTRI(T, S) (CTAP(T, UVX, gXx, gXy, S).rgb * bw.x + CTAP(T, UVY, gYx, gYy, S).rgb * bw.y + CTAP(T, UVZ, gZx, gZy, S).rgb * bw.z)
#define CTRI_M(T, S) (CTAP(T, UVXm, gXxm, gXym, S).rgb * bw.x + CTAP(T, UVYm, gYxm, gYym, S).rgb * bw.y + CTAP(T, UVZm, gZxm, gZym, S).rgb * bw.z)
#define CTRI_F1(T, S) (CTAP(T, UVXf1, gXxf1, gXyf1, S).rgb * bw.x + CTAP(T, UVYf1, gYxf1, gYyf1, S).rgb * bw.y + CTAP(T, UVZf1, gZxf1, gZyf1, S).rgb * bw.z)
#define CTRI_F(T, S) (CTAP(T, UVXf, gXxf, gXyf, S).rgb * bw.x + CTAP(T, UVYf, gYxf, gYyf, S).rgb * bw.y + CTAP(T, UVZf, gZxf, gZyf, S).rgb * bw.z)
#define CTRI_N(T, S, OUT) { \
    float2 nx = CTAP(T, UVX, gXx, gXy, S).rg * 2.0 - 1.0; \
    float2 ny = CTAP(T, UVY, gYx, gYy, S).rg * 2.0 - 1.0; \
    float2 nz = CTAP(T, UVZ, gZx, gZy, S).rg * 2.0 - 1.0; \
    OUT = float3(N.x, N.y + nx.y, N.z + nx.x) * bw.x \
        + float3(N.x + ny.x, N.y, N.z + ny.y) * bw.y \
        + float3(N.x + nz.x, N.y + nz.y, N.z) * bw.z; }
#define CTRI_NM(T, S, OUT) { \
    float2 nx = mul(CTAP(T, UVXm, gXxm, gXym, S).rg * 2.0 - 1.0,rot37); \
    float2 ny = mul(CTAP(T, UVYm, gYxm, gYym, S).rg * 2.0 - 1.0,rot37); \
    float2 nz = mul(CTAP(T, UVZm, gZxm, gZym, S).rg * 2.0 - 1.0,rot37); \
    OUT = float3(N.x, N.y + nx.y, N.z + nx.x) * bw.x \
        + float3(N.x + ny.x, N.y, N.z + ny.y) * bw.y \
        + float3(N.x + nz.x, N.y + nz.y, N.z) * bw.z; }
#define CTRI_NF1(T, S, OUT) { \
    float2 nx = mul(CTAP(T, UVXf1, gXxf1, gXyf1, S).rg * 2.0 - 1.0,rot29); \
    float2 ny = mul(CTAP(T, UVYf1, gYxf1, gYyf1, S).rg * 2.0 - 1.0,rot29); \
    float2 nz = mul(CTAP(T, UVZf1, gZxf1, gZyf1, S).rg * 2.0 - 1.0,rot29); \
    OUT = float3(N.x, N.y + nx.y, N.z + nx.x) * bw.x \
        + float3(N.x + ny.x, N.y, N.z + ny.y) * bw.y \
        + float3(N.x + nz.x, N.y + nz.y, N.z) * bw.z; }
#define CTRI_NF(T, S, OUT) { \
    float2 nx = mul(CTAP(T, UVXf, gXxf, gXyf, S).rg * 2.0 - 1.0,rot73); \
    float2 ny = mul(CTAP(T, UVYf, gYxf, gYyf, S).rg * 2.0 - 1.0,rot73); \
    float2 nz = mul(CTAP(T, UVZf, gZxf, gZyf, S).rg * 2.0 - 1.0,rot73); \
    OUT = float3(N.x, N.y + nx.y, N.z + nx.x) * bw.x \
        + float3(N.x + ny.x, N.y, N.z + ny.y) * bw.y \
        + float3(N.x + nz.x, N.y + nz.y, N.z) * bw.z; }

// Physical grain and overlapping exposures at 19, 130 and 290 metres.
float midMix = smoothstep(3200.0, 14000.0, Dist);
float farMix = smoothstep(26000.0, 110000.0, Dist);
float rockFarBlend = 0.5;
float3 rockMacro = CTRI_M(TRockD, 19.0);
float3 rockFine = rockMacro;
float3 rockFar = rockMacro;
float3 rockArm = float3(0.85, 0.80, 0.0);
FBaseScan outcrop = (FBaseScan)0;
[branch] if (midMix < .999)
{
    // The axes of a free-standing formation are independent of the land
    // grid. Follow the same surface profile on each illuminated face.
    const float2x2 identity = float2x2(1.,0.,0.,1.);
    const float3 xAxis=float3(1.,0.,0.), yAxis=float3(0.,1.,0.), zAxis=float3(0.,0.,1.);
    float3 keyLight=ResolvedView.AtmosphereLightDirection[0].xyz;
    #define PROJECT_CLIFF(UV, DX, DY, U, W, SUM) if (SUM>.0001) { \
        FGroundProjection mapping; \
        mapping.Set(UV,float2(0.,0.),identity); \
        outcrop.Tap(TRockD,TRockN,TRockA,TRockDSampler,mapping,DX,DY,U,W, \
                    ROCK_PROFILE,viewDir,keyLight,N,smoothstep(.16,.76,SUM),Dist,SUM); \
    }
    PROJECT_CLIFF(UVX,gXx,gXy,zAxis,yAxis,bw.x)
    PROJECT_CLIFF(UVY,gYx,gYy,xAxis,zAxis,bw.y)
    PROJECT_CLIFF(UVZ,gZx,gZy,xAxis,yAxis,bw.z)
    #undef PROJECT_CLIFF
    rockFine = outcrop.albedo;
    rockArm = float3(outcrop.masks.rg,0.);
}
else
{
    rockArm = CTRI_M(TRockA, 19.0);
}
[branch] if (farMix > 0.0)
{
    rockFarBlend = smoothstep(0.22, 0.78, 0.58 * Tone.At(P, 19000.0, 127.0) + 0.42 * Tone.At(P, 6800.0, 128.0));
    rockFar = lerp(CTRI_F1(TRockD, 130.0), CTRI_F(TRockD, 290.0), rockFarBlend);
}

// Match M_PlanetGround's linear rock calibration so 3D cliff buttresses fuse seamlessly into mountain terrain.
float blocks = dot(rockMacro * ROCK_GAIN, float3(0.33, 0.33, 0.33)) / max(dot(float3(ROCK_TARGET), float3(0.33, 0.33, 0.33)), 1e-4);
float3 cRock = lerp(lerp(lerp(rockFine * lerp(1.0, blocks, 0.72), rockMacro, 0.34), rockMacro, midMix), rockFar, farMix) * ROCK_GAIN;

// Broad geological weathering, vertical runoff streaks, 3D cleavage crevices & warm granite / cool slate contrast
// calibrated identically to M_PlanetGround so 3D cliff outcrops fuse seamlessly into terrain mountain walls.
float upDot = dot(N, up);
float slopeVal = 1.0 - upDot;
float steepCliff = saturate(smoothstep(0.073, 0.26, slopeVal) * (0.42 + 0.58 * smoothstep(0.152, 0.34, slopeVal)));
float macroNoise = Tone.At(P, 26000.0, 50.0);
float midNoise = Tone.At(P, 6200.0, 52.0);
float fineMottle = Tone.At(P, 1600.0, 60.0);
float3 chuteP = P - up * (dot(P, up) * 0.80);
float gullyField = 0.58 * Tone.At(chuteP, 11000.0, 56.0) + 0.42 * Tone.At(chuteP, 2600.0, 57.0);

float ultraFacetIn = lerp(0.30, 1.0, smoothstep(8000.0, 25000.0, Dist));
float ultraFacetFade = ultraFacetIn * (1.0 - smoothstep(2000000.0, 5200000.0, Dist));
float macroFacetFade = 1.0 - smoothstep(450000.0, 1200000.0, Dist);
float midFacetFade = 1.0 - smoothstep(42000.0, 180000.0, Dist);

float4 fUltra = float4(0.0, 0.0, 0.0, 0.5);
float3 gUltra = float3(0.0, 0.0, 0.0);
float ultraCrevice = 0.0;
float ultraEdge = 0.0;
[branch] if (ultraFacetFade > 0.005)
{
    float3 warp260 = (float3(Tone.At(P, 26000.0, 124.0), Tone.At(P, 26000.0, 125.0), Tone.At(P, 26000.0, 126.0)) - 0.5) * 4800.0;
    fUltra = Tone.AtGrad(P + warp260, 8500.0, 129.0);
    float sUltra = fUltra.w * 2.0 - 1.0;
    float aUltra = sqrt(sUltra * sUltra + 0.012);
    gUltra = (sUltra / aUltra) * fUltra.xyz;
    // Monotonic valley recession + gradient-magnitude facet edge sharpening (no closed abs(n-0.5) rings).
    ultraCrevice = smoothstep(0.44, 0.14, saturate(fUltra.w)) * ultraFacetFade;
    ultraEdge = saturate(smoothstep(0.56, 0.86, saturate(fUltra.w)) * 0.72 + smoothstep(0.55, 1.45, length(gUltra)) * 0.38) * ultraFacetFade;
}

float3 warp110 = (float3(Tone.At(P, 11000.0, 121.0), Tone.At(P, 11000.0, 122.0), Tone.At(P, 11000.0, 123.0)) - 0.5) * 1800.0;
float3 pFacetMacro = P + warp110;
float3 pFacetMid = P + warp110 * 0.40;
float4 fMacro = Tone.AtGrad(pFacetMacro, 2800.0, 71.0);
float sMacro = fMacro.w * 2.0 - 1.0;
float aMacro = sqrt(sMacro * sMacro + 0.014);
float3 gMacro = (sMacro / aMacro) * fMacro.xyz;
float macroCrevice = smoothstep(0.44, 0.14, saturate(fMacro.w)) * macroFacetFade;
float macroEdge = saturate(smoothstep(0.56, 0.86, saturate(fMacro.w)) * 0.72 + smoothstep(0.55, 1.45, length(gMacro)) * 0.38) * macroFacetFade;

float3 gMid = float3(0.0, 0.0, 0.0);
float midCrevice = 0.0;
float midEdge = 0.0;
[branch] if (midFacetFade > 0.005)
{
    float4 fMid = Tone.AtGrad(pFacetMid, 550.0, 72.0);
    float sMid = fMid.w * 2.0 - 1.0;
    float aMid = sqrt(sMid * sMid + 0.012);
    gMid = (sMid / aMid) * fMid.xyz;
    midCrevice = smoothstep(0.42, 0.14, saturate(fMid.w)) * midFacetFade;
    midEdge = saturate(smoothstep(0.58, 0.88, saturate(fMid.w)) * 0.65 + smoothstep(0.55, 1.45, length(gMid)) * 0.45) * midFacetFade;
}

float facetMask = saturate(steepCliff * 0.85 + 0.25);
float rockMicroCrack = saturate(ultraCrevice * 0.52 + macroCrevice * 0.46 + midCrevice * 0.40) * facetMask;
float facetEdge = saturate(ultraEdge * 0.56 + macroEdge * 0.50 + midEdge * 0.42) * facetMask;
float ridgeField = 0.52 * gullyField + 0.28 * macroNoise + 0.20 * fUltra.w;
float rockRidgeMask = saturate(smoothstep(0.52, 0.84, ridgeField) * saturate(0.32 + 0.68 * steepCliff) + facetEdge * 0.60);
float rockCreviceMask = saturate(smoothstep(0.46, 0.16, ridgeField) * saturate(0.30 + 0.70 * steepCliff) + ultraCrevice * 0.28 * facetMask);
float totalCrevice = saturate(rockCreviceMask * 0.70 + rockMicroCrack * 0.70);

cRock *= lerp(float3(1.0, 1.0, 1.0), float3(1.34, 1.25, 1.14), rockRidgeMask * 0.78);
cRock *= lerp(float3(1.0, 1.0, 1.0), float3(0.38, 0.44, 0.56), totalCrevice * 0.82);
float mineralMix = saturate(0.50 * macroNoise + 0.30 * fMacro.w + 0.20 * fUltra.w);
cRock *= lerp(float3(1.18, 1.08, 0.94), float3(0.74, 0.83, 0.98), mineralMix) * (0.76 + 0.32 * midNoise + 0.18 * fineMottle);

// Subtle per-instance mineral shift so neighboring cliff formations always read as distinct geology.
float3 instMineral = lerp(float3(0.92, 0.96, 1.04), float3(1.08, 1.01, 0.92), InstRand);
cRock *= instMineral * (0.90 + 0.20 * frac(InstRand * 7.13));

// Detect non-Earthlike archetype cliff styles from PlanetActor.cpp's unique RockTint/Desaturate/RoughnessScale parameters.
float isDesertCliff = (RockTint.r > 1.35 && RockTint.r > RockTint.b * 2.0 && MossAmount < 0.05 && SnowAmount < 0.05) ? 1.0 : 0.0;
float isIceCliff = (RockTint.b > RockTint.r * 1.15 && RoughnessScale < 0.70 && MossAmount < 0.05) ? 1.0 : 0.0;
float isLunarCliff = (Desaturate > 0.80 && RoughnessScale > 0.85 && MossAmount < 0.05 && SnowAmount < 0.05) ? 1.0 : 0.0;
float isVolcanicCliff = (max(RockTint.r, max(RockTint.g, RockTint.b)) < 0.42 && MossAmount < 0.05 && SnowAmount < 0.05) ? 1.0 : 0.0;

// Kharis Desert cliffs: horizontal & gently warped terracotta/red-sandstone canyon strata matching M_PlanetGround!
float cliffStrataLedge = 0.0;
[branch] if (isDesertCliff > 0.5)
{
    float dip = dot(P, float3(0.0018, -0.0014, 0.0011)) + 165.0 * macroNoise + 52.0 * midNoise;
    float level = length(WP - PlanetCenter.rgb) * 0.01 + dip;
    float bed = frac(level / 46.0);
    float midBed = frac(level / 16.0);
    float fineBed = frac(level / 4.8);
    float macroFade = 1.0 - smoothstep(1400000.0, 5500000.0, Dist);
    float midFade = 1.0 - smoothstep(180000.0, 950000.0, Dist);
    float fineFade = 1.0 - smoothstep(14000.0, 75000.0, Dist);
    float macroLayer = smoothstep(0.08, 0.24, bed) - smoothstep(0.46, 0.66, bed);
    float midLayer = smoothstep(0.18, 0.36, midBed) - smoothstep(0.58, 0.76, midBed);
    float fineLayer = smoothstep(0.14, 0.32, fineBed) - smoothstep(0.56, 0.74, fineBed);
    float strataBandVal = saturate(0.5 + (macroLayer - 0.5) * 0.58 + (midLayer - 0.5) * 0.28 + (fineLayer - 0.5) * 0.14 * fineFade);
    cliffStrataLedge = (cos(bed * 6.2831853) * 0.48 * macroFade + cos(midBed * 6.2831853) * 0.34 * midFade + cos(fineBed * 6.2831853) * 0.28 * fineFade) * steepCliff;
    float beds = lerp(1.0, lerp(0.66, 1.28, macroLayer), macroFade)
               * lerp(1.0, lerp(0.84, 1.16, midLayer), midFade)
               * lerp(1.0, lerp(0.90, 1.10, fineLayer), fineFade);
    float3 mesaStrataHue = lerp(float3(0.68, 0.38, 0.28), float3(1.36, 0.96, 0.64), strataBandVal);
    cRock *= lerp(1.0, beds, saturate(steepCliff * 0.92 + 0.18)) * mesaStrataHue;
}

// Per-planet archetype tint & desaturation (granite, basalt, terracotta sandstone, lunar highlands, glacial ice).
float luma = dot(cRock, float3(0.30, 0.59, 0.11));
cRock = lerp(cRock, float3(luma, luma, luma), saturate(Desaturate));
cRock *= RockTint.rgb;

// World-space triplanar normal detail at 3.5 m, 19 m, and dual far scales + angular cleavage buttress facets.
float3 nFine = N;
float3 nMacro;
float3 nFar = N;
nFine = normalize(N + outcrop.slope);
CTRI_NM(TRockN, 19.0, nMacro)
[branch] if (farMix > 0.0)
{
    float3 nFarA = N;
    float3 nFarB = N;
    CTRI_NF1(TRockN, 130.0, nFarA)
    CTRI_NF(TRockN, 290.0, nFarB)
    nFar = normalize(lerp(nFarA, nFarB, rockFarBlend));
}
float3 rawFacetG = gUltra * (0.34 * ultraFacetFade) + gMacro * (0.26 * macroFacetFade) + gMid * (0.24 * midFacetFade);
float3 tangFacetG = rawFacetG - N * dot(rawFacetG, N);
float tangLen = length(tangFacetG);
float3 cliffFacetDeltaN = (tangLen > 1e-4 ? tangFacetG * (min(tangLen, 0.52) / tangLen) : float3(0.0, 0.0, 0.0)) * facetMask;
float3 outN = normalize(lerp(lerp(nFine + (nMacro - N) * 0.95, N + (nMacro - N) * 1.45, midMix),
                             N + (nFar - N) * 1.75, farMix) + cliffFacetDeltaN
                        + up * (cliffStrataLedge * 0.22 * (1.0 - smoothstep(350000.0, 2200000.0, Dist))));

// Airless & volcanic cliff specializations (Hale crystalline glacial ice, Pale fractured lunar bedrock, Cinder obsidian basalt).
float archetypeRoughOverride = -1.0;
float archetypeSpecBoost = 0.0;
float archetypeAO = 1.0;
[branch] if (isIceCliff > 0.5)
{
    // Hale (IceMoon): sharp crystalline fractured glacial ice cleavage (48 m, 9.5 m, 1.8 m),
    // deep translucent cyan/glacier-blue crevasse shadows vs sunlit frost-white ridges & glassy sheen!
    float iFade48 = 1.0 - smoothstep(520000.0, 1800000.0, Dist);
    float iFade95 = 1.0 - smoothstep(55000.0, 220000.0, Dist);
    float iFade18 = 1.0 - smoothstep(8500.0, 30000.0, Dist);
    float4 fi48 = Tone.AtGrad(P, 4800.0, 183.0);
    float si48 = fi48.w * 2.0 - 1.0;
    float3 gi48 = (si48 / sqrt(si48 * si48 + 0.008)) * fi48.xyz;
    float iCrev = smoothstep(0.42, 0.12, saturate(fi48.w)) * 0.50 * iFade48;
    float iRidge = saturate(smoothstep(0.56, 0.86, saturate(fi48.w)) * 0.65 + smoothstep(0.52, 1.38, length(gi48)) * 0.42) * 0.50 * iFade48;
    float3 gi95 = float3(0.0, 0.0, 0.0);
    [branch] if (iFade95 > 0.005)
    {
        float4 fi95 = Tone.AtGrad(P, 950.0, 184.0);
        float si95 = fi95.w * 2.0 - 1.0;
        gi95 = (si95 / sqrt(si95 * si95 + 0.008)) * fi95.xyz;
        iCrev += smoothstep(0.40, 0.12, saturate(fi95.w)) * 0.44 * iFade95;
        iRidge += smoothstep(0.52, 1.38, length(gi95)) * 0.40 * iFade95;
    }
    float3 gi18 = float3(0.0, 0.0, 0.0);
    [branch] if (iFade18 > 0.005)
    {
        float4 fi18 = Tone.AtGrad(P, 180.0, 185.0);
        float si18 = fi18.w * 2.0 - 1.0;
        gi18 = (si18 / sqrt(si18 * si18 + 0.010)) * fi18.xyz;
        iCrev += smoothstep(0.38, 0.10, saturate(fi18.w)) * 0.34 * iFade18;
    }
    iCrev = saturate(iCrev + totalCrevice * 0.55);
    iRidge = saturate(iRidge + rockRidgeMask * 0.45);
    float3 rawIG = gi48 * (0.45 * iFade48) + gi95 * (0.40 * iFade95) + gi18 * (0.30 * iFade18);
    float3 tanIG = rawIG - N * dot(rawIG, N);
    float igLen = length(tanIG);
    outN = normalize(outN + (igLen > 1e-4 ? tanIG * (min(igLen, 0.65) / igLen) : float3(0.0, 0.0, 0.0)));

    float iceSnowLedge = smoothstep(0.54, 0.84, upDot + (midNoise - 0.5) * 0.25) * (1.0 - iCrev * 0.65);
    float iceLum = clamp(dot(cRock, float3(0.30, 0.59, 0.11)), 0.22, 0.90);
    float3 deepCyan = float3(0.06, 0.34, 0.64) * (0.70 + 0.55 * iceLum);
    float3 frostRidge = float3(0.84, 0.93, 1.02) * (0.84 + 0.28 * iceLum);
    cRock = lerp(cRock * float3(0.72, 0.88, 1.06), frostRidge, iRidge * 0.68);
    cRock = lerp(cRock, deepCyan, saturate(iCrev * 0.82));
    cRock = lerp(cRock, float3(0.84, 0.90, 0.98) * (0.90 + 0.18 * midNoise), iceSnowLedge * 0.84);
    float iceSparkle = smoothstep(0.76, 0.98, Tone.At(P, 45.0, 88.0)) * (1.0 - smoothstep(1500.0, 8000.0, Dist));
    float targetIceRough = lerp(clamp(lerp(0.46, 0.18, saturate(iRidge * 0.60 + iceSparkle * 0.35)), 0.18, 0.46),
                                lerp(0.88, 0.78, iceSparkle * 0.5), iceSnowLedge);
    archetypeRoughOverride = targetIceRough / max(RoughnessScale, 0.25);
    archetypeSpecBoost = lerp(0.24, 0.02, iceSnowLedge);
    archetypeAO = lerp(1.0, 0.28, iCrev * 0.80);
}
else if (isLunarCliff > 0.5)
{
    // Pale (Moon): high-contrast fractured lunar anorthosite/basalt crater-rim facets & matte mineral dust (0.85..0.96).
    float lFade38 = 1.0 - smoothstep(480000.0, 1600000.0, Dist);
    float lFade75 = 1.0 - smoothstep(48000.0, 190000.0, Dist);
    float lFade14 = 1.0 - smoothstep(7500.0, 26000.0, Dist);
    float4 fl38 = Tone.AtGrad(P, 3800.0, 193.0);
    float sl38 = fl38.w * 2.0 - 1.0;
    float3 gl38 = (sl38 / sqrt(sl38 * sl38 + 0.010)) * fl38.xyz;
    float3 gl75 = float3(0.0, 0.0, 0.0);
    [branch] if (lFade75 > 0.005)
    {
        float4 fl75 = Tone.AtGrad(P, 750.0, 194.0);
        float sl75 = fl75.w * 2.0 - 1.0;
        gl75 = (sl75 / sqrt(sl75 * sl75 + 0.010)) * fl75.xyz;
    }
    float3 gl14 = float3(0.0, 0.0, 0.0);
    [branch] if (lFade14 > 0.005)
    {
        float4 fl14 = Tone.AtGrad(P, 140.0, 195.0);
        gl14 = fl14.xyz * 0.85;
    }
    float3 rawLG = gl38 * (0.44 * lFade38) + gl75 * (0.38 * lFade75) + gl14 * (0.28 * lFade14);
    float3 tanLG = rawLG - N * dot(rawLG, N);
    float lgLen = length(tanLG);
    outN = normalize(outN + (lgLen > 1e-4 ? tanLG * (min(lgLen, 0.64) / lgLen) : float3(0.0, 0.0, 0.0)));
    float dustShelf = smoothstep(0.58, 0.86, upDot + (midNoise - 0.5) * 0.22);
    cRock *= lerp(1.0, 1.32, rockRidgeMask * 0.65);
    cRock *= lerp(1.0, 0.34, totalCrevice * 0.72);
    cRock = lerp(cRock, cRock * 1.24 + float3(0.025, 0.025, 0.026), dustShelf * 0.45);
    archetypeRoughOverride = clamp(lerp(0.85, 0.96, saturate(dustShelf * 0.72 + (1.0 - rockRidgeMask) * 0.38)), 0.85, 0.96) / max(RoughnessScale, 0.25);
    archetypeAO = lerp(1.0, 0.30, totalCrevice * 0.82);
}
else if (isVolcanicCliff > 0.5)
{
    // Cinder (Volcanic): razor-sharp fractured charcoal-obsidian basalt cleavage + sulfur/ash dust pockets on ledges.
    float bFade32 = 1.0 - smoothstep(420000.0, 1400000.0, Dist);
    float bFade65 = 1.0 - smoothstep(45000.0, 180000.0, Dist);
    float4 fb32 = Tone.AtGrad(P, 3200.0, 168.0);
    float sb32 = fb32.w * 2.0 - 1.0;
    float3 gb32 = (sb32 / sqrt(sb32 * sb32 + 0.009)) * fb32.xyz;
    float3 gb65 = float3(0.0, 0.0, 0.0);
    [branch] if (bFade65 > 0.005)
    {
        float4 fb65 = Tone.AtGrad(P, 650.0, 169.0);
        float sb65 = fb65.w * 2.0 - 1.0;
        gb65 = (sb65 / sqrt(sb65 * sb65 + 0.009)) * fb65.xyz;
    }
    float3 rawBG = gb32 * (0.46 * bFade32) + gb65 * (0.40 * bFade65);
    float3 tanBG = rawBG - N * dot(rawBG, N);
    float bgLen = length(tanBG);
    outN = normalize(outN + (bgLen > 1e-4 ? tanBG * (min(bgLen, 0.66) / bgLen) : float3(0.0, 0.0, 0.0)));
    float ashShelf = smoothstep(0.55, 0.85, upDot + (midNoise - 0.5) * 0.24) * (1.0 - totalCrevice * 0.60);
    float sulfurFleck = smoothstep(0.58, 0.88, Tone.At(P, 1400.0, 179.0));
    float3 ashCol = lerp(float3(0.11, 0.095, 0.080), float3(0.24, 0.18, 0.052), sulfurFleck * 0.65);
    cRock = lerp(cRock * lerp(0.85, 1.38, rockRidgeMask * 0.65), ashCol, ashShelf * 0.68);
    archetypeRoughOverride = lerp(lerp(0.60, 0.34, rockRidgeMask * 0.70), 0.91, ashShelf * 0.85) / max(RoughnessScale, 0.25);
    archetypeSpecBoost = lerp(0.14, 0.0, ashShelf);
    archetypeAO = lerp(1.0, 0.26, totalCrevice * 0.85);
}

// Living alpine moss, lichen & mountain turf clinging to upward-facing cliff ledges (upDot > 0.62).
float mossMask = 0.0;
[branch] if (MossAmount > 0.01 && upDot > 0.45)
{
    float mossNoise = 0.55 * Tone.At(P, 2400.0, 91.0) + 0.30 * Tone.At(P, 620.0, 92.0) + 0.15 * Tone.At(P, 160.0, 93.0);
    mossMask = smoothstep(0.62, 0.86, upDot + (mossNoise - 0.5) * 0.24) * saturate(MossAmount) * (1.0 - rockMicroCrack * 0.65);
    if (mossMask > 0.005)
    {
        float3 grassDetail = lerp(float3(1.0, 1.0, 1.0), CTRI(TGrassD, 2.8) * GRASS_UNIT, 0.78);
        float3 mossCol = MossTint.rgb * grassDetail * Tone.Drift(P) * (0.86 + 0.28 * mossNoise);
        cRock = lerp(cRock, mossCol, mossMask * 0.88);
        outN = normalize(lerp(outN, N, mossMask * 0.45));
    }
}

// High-altitude snow dusting on upward cliff ledges when SnowAmount > 0 (Alpine / cold peaks).
float snowMask = 0.0;
float snowSpark = 0.0;
[branch] if (SnowAmount > 0.01 && upDot > 0.42)
{
    float snowNoise = 0.60 * Tone.At(P, 3200.0, 95.0) + 0.40 * Tone.At(P, 480.0, 96.0);
    snowMask = smoothstep(0.56, 0.84, upDot + (snowNoise - 0.5) * 0.26) * saturate(SnowAmount);
    if (snowMask > 0.005)
    {
        float3 snowCol = lerp(float3(0.68, 0.78, 0.92), float3(0.86, 0.90, 0.95), snowNoise);
        cRock = lerp(cRock, snowCol, snowMask * 0.92);
        outN = normalize(lerp(outN, N, snowMask * 0.55));
        snowSpark = smoothstep(0.72, 0.98, Tone.At(P, 28.0, 157.0)) * (1.0 - smoothstep(1000.0, 6500.0, Dist));
    }
}

// Crevice AO & grazing-angle granite sheen roughness (matched to M_PlanetGround).
float ndotv = saturate(dot(outN, viewDir));
float fresnel = pow(max(1.0 - ndotv, 0.0001), 4.0);
float rockRough = clamp(rockArm.g * 0.92 + 0.08 + rockRidgeMask * 0.05 - rockCreviceMask * 0.08 - rockMicroCrack * 0.06 - fresnel * 0.12, 0.42, 0.95);
if (archetypeRoughOverride >= 0.0) { rockRough = archetypeRoughOverride; }
rockRough = lerp(rockRough, 0.90, mossMask * 0.85);
rockRough = lerp(rockRough, lerp(0.50, 0.34, snowSpark), snowMask * 0.88);

Normal = outN;
Rough = saturate(rockRough * RoughnessScale);
float baseAO = clamp(rockArm.r * 1.12, 0.36, 1.0) * lerp(1.0, 0.30, saturate(rockCreviceMask * 0.68 + rockMicroCrack * 0.78));
AO = min(baseAO, archetypeAO);
Spec = lerp(lerp(0.32 + fresnel * 0.18 + archetypeSpecBoost, 0.22, mossMask), 0.40, snowMask);
return cRock;
"""


def calibrated_cliff_code():
    profiles = foundation_layers()
    rock = profiles["Rock"]
    metres = rock["width_m"]
    span = metres * rock["scale_per_m"]
    shape = f"float3({metres:.6f},{span:.8f},{rock['datum']:.7f})"
    code = CLIFF_ROCK_CODE.replace("ROCK_PROFILE",shape)
    gain = (t / m for t, m in zip(GROUND["Rock"][3], rock["mean_linear"]))
    code = code.replace("ROCK_GAIN", "float3(" + vec(gain) + ")")
    code = code.replace("ROCK_TARGET", vec(GROUND["Rock"][3]))
    grass = vec(1.0 / m for m in profiles["Grass"]["mean_linear"])
    return code.replace("GRASS_UNIT", "float3(" + grass + ")")


def build_cliffs():
    """Builds /Game/Planet/Cliffs/M_CliffRock and imports all procedural 3D alpine cliff formations
    from SourceAssets/generated/cliffs/*.glb into /Game/Planet/Cliffs/SM_<stem> with 4-level LODs,
    LOD0-LOD2 shadow casting (LOD3 shadows off), and NDOP26 simple convex collision."""
    folder = f"{ROOT}/Cliffs"
    source_dir = os.path.join(PROJECT, "SourceAssets", "generated", "cliffs")

    tex_rock_d = ASSETS.load_asset(f"{ROOT}/Ground/T_Rock_D")
    tex_rock_n = ASSETS.load_asset(f"{ROOT}/Ground/T_Rock_N")
    tex_rock_a = ASSETS.load_asset(f"{ROOT}/Ground/T_Rock_A")
    tex_grass_d = ASSETS.load_asset(f"{ROOT}/Ground/T_Grass_D")
    if not all((tex_rock_d, tex_rock_n, tex_rock_a, tex_grass_d)):
        raise RuntimeError("ground rock/grass textures are missing; build_ground() must run before build_cliffs()")

    material, mat_path = material_asset(folder, "M_CliffRock")
    material.set_editor_property("tangent_space_normal", False)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("opacity_mask_clip_value", CLIP)
    EDIT.set_base_material_usage(material, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES, True)

    def sparam(name, default, y):
        node = expr(material, unreal.MaterialExpressionScalarParameter, -1200, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", default)
        return node

    def vparam(name, default, y):
        node = expr(material, unreal.MaterialExpressionVectorParameter, -1200, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(default[0], default[1], default[2], 1.0))
        return node

    def tex_obj(tex, sampler, y):
        node = expr(material, unreal.MaterialExpressionTextureObject, -900, y)
        node.set_editor_property("texture", tex)
        node.set_editor_property("sampler_type", sampler)
        return node

    world = expr(material, unreal.MaterialExpressionWorldPosition, -1200, 0)
    camera = expr(material, unreal.MaterialExpressionCameraPositionWS, -1200, 100)
    cam_rel = expr(material, unreal.MaterialExpressionSubtract, -950, 40)
    connect(world, "", cam_rel, "A")
    connect(camera, "", cam_rel, "B")
    distance = expr(material, unreal.MaterialExpressionDistance, -950, 140)
    connect(world, "", distance, "A")
    connect(camera, "", distance, "B")

    sources = [
        ("WP", world, ""),
        ("CamRel", cam_rel, ""),
        ("Dist", distance, ""),
        ("WN", expr(material, unreal.MaterialExpressionVertexNormalWS, -950, 240), ""),
        ("V", expr(material, unreal.MaterialExpressionCameraVectorWS, -950, 320), ""),
        ("InstRand", expr(material, unreal.MaterialExpressionPerInstanceRandom, -950, 400), ""),
        ("PlanetCenter", vparam("PlanetCenter", (0.0, 0.0, 0.0), 480), ""),
        ("RockTint", vparam("RockTint", (1.0, 0.98, 0.94), 600), ""),
        ("MossAmount", sparam("MossAmount", 0.85, 720), ""),
        ("MossTint", vparam("MossTint", (0.065, 0.105, 0.030), 800), ""),
        ("SnowAmount", sparam("SnowAmount", 0.0, 920), ""),
        ("Desaturate", sparam("Desaturate", 0.0, 1000), ""),
        ("RoughnessScale", sparam("RoughnessScale", 1.0, 1080), ""),
        ("TRockD", tex_obj(tex_rock_d, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, 1180), ""),
        ("TRockN", tex_obj(tex_rock_n, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, 1280), ""),
        ("TRockA", tex_obj(tex_rock_a, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, 1380), ""),
        ("TGrassD", tex_obj(tex_grass_d, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, 1480), ""),
    ]

    code = calibrated_cliff_code()
    custom = custom_node(
        material, code, unreal.CustomMaterialOutputType.CMOT_FLOAT3, sources, -300, 200,
        extra_outputs=(("Normal", unreal.CustomMaterialOutputType.CMOT_FLOAT3),
                       ("Rough", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                       ("AO", unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                       ("Spec", unreal.CustomMaterialOutputType.CMOT_FLOAT1)))
    connect_property(custom, "", unreal.MaterialProperty.MP_BASE_COLOR)
    connect_property(custom, "Normal", unreal.MaterialProperty.MP_NORMAL)
    connect_property(custom, "Rough", unreal.MaterialProperty.MP_ROUGHNESS)
    connect_property(custom, "AO", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    connect_property(custom, "Spec", unreal.MaterialProperty.MP_SPECULAR)
    connect_property(distance_fade(material, 1600), "", unreal.MaterialProperty.MP_OPACITY_MASK)
    cliff_mat = finish(material, mat_path)
    unreal.log(f"[content] built {mat_path}")

    if not os.path.isdir(source_dir):
        unreal.log("[content] cliffs have not been generated yet (SourceAssets/generated/cliffs missing)")
        return
    glb_files = sorted(name for name in os.listdir(source_dir) if name.endswith(".glb"))
    if not glb_files:
        unreal.log("[content] cliffs: no .glb files in SourceAssets/generated/cliffs")
        return

    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    wanted = set()
    imported = 0
    for file_name in glb_files:
        stem = os.path.splitext(file_name)[0]
        file_path = os.path.join(source_dir, file_name)
        final = f"{folder}/SM_{stem}"
        wanted.add(final)
        with open(file_path, "rb") as handle:
            stamp = hashlib.md5(handle.read() + (CLIFFS_VERSION + repr(CLIFF_LODS)).encode()).hexdigest()
        if up_to_date([final], stamp):
            continue
        if ASSETS.does_asset_exist(final):
            ASSETS.delete_asset(final)
            unreal.SystemLibrary.collect_garbage()
        mesh = import_mesh(file_path, f"{folder}/Parts")
        for idx in range(len(mesh.get_editor_property("static_materials"))):
            mesh.set_material(idx, cliff_mat)
        without_nanite(mesh)
        without_distance_field(mesh)
        with_levels_of_detail(mesh, CLIFF_LODS)
        # Keep dramatic 3D mountain shadows on LOD0, LOD1, LOD2; disable shadows only on distant LOD3.
        lod_count = subsystem.get_lod_count(mesh)
        for lod_idx in range(3, lod_count):
            sec_count = mesh.get_num_sections(lod_idx) if hasattr(mesh, "get_num_sections") else subsystem.get_number_materials(mesh)
            for sec_idx in range(sec_count):
                try:
                    subsystem.enable_section_cast_shadow(mesh, False, lod_idx, sec_idx)
                    subsystem.enable_section_affect_distance_field_lighting(mesh, False, lod_idx, sec_idx)
                except Exception:
                    pass
        if subsystem.get_simple_collision_count(mesh) == 0:
            subsystem.add_simple_collisions(mesh, unreal.ScriptingCollisionShapeType.NDOP26)
        move_asset(mesh, final)
        ASSETS.set_metadata_tag(ASSETS.load_asset(final), "SourceStamp", stamp)
        ASSETS.save_asset(final, only_if_is_dirty=False)
        imported += 1

    if ASSETS.does_directory_exist(folder):
        for path in ASSETS.list_assets(folder, recursive=False):
            asset_path = path.split(".")[0]
            if asset_path.split("/")[-1].startswith("SM_") and asset_path not in wanted:
                ASSETS.delete_asset(asset_path)
                unreal.log(f"[content] removed old cliff mesh {asset_path}")

    unreal.log(f"[content] cliffs: {imported} of {len(glb_files)} formations imported into {folder}")


def main():
    only = os.environ.get("SPACEGAME_CONTENT_ONLY", "").strip().lower()
    only_ground_env = os.environ.get("SPACEGAME_ONLY_GROUND", "").strip().lower() in ("1", "true", "yes", "on")
    only_ground_cli = "--only-ground" in sys.argv[1:]
    if only == "ground" or only_ground_env or only_ground_cli:
        build_ground()
        unreal.log("[content] done")
        unreal.log("[script] done")
        return
    build_ground()
    build_orbital_ocean()
    build_sea()
    build_clouds()
    build_prop()
    build_space()
    build_fx()
    build_ship()
    build_more_ships()
    build_bike()
    build_places()
    build_blocks()
    build_weapons()
    build_armor()
    build_people()
    build_tree_preview()
    with open(os.path.join(PROJECT, "Tools", "assets", "trees.json")) as handle:
        for tree in json.load(handle)["trees"]:
            build_trees(tree)
    build_cover()
    build_megascans()
    exact_fallbacks_everywhere()
    solid_shapes_everywhere()
    build_cliffs()
    optimize_foliage_lods_everywhere()
    unreal.log("[content] done")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # the caller reads the log, so say so there
        unreal.log_error(f"[content] failed: {error}")
        raise
