#define SKY_VOLUME(T, uv, lod) T.SampleLevel(T##Sampler, uv, lod)
struct FV{ float3 ViewForward; uint StateFrameIndexMod8; }; cbuffer V { FV ResolvedView; }; struct FP{ float4 SvPosition; }; Texture3D ShapeMap; SamplerState ShapeMapSampler;
float InterleavedGradientNoise(float2 p, float f){ return frac(52.98*frac(dot(p+f*5.588,float2(.0671,.00583)))); }
float3 Night(FP Parameters,float3 Toward,float Depth,float4 Eye,float3 SunDir,float3 Pole,float4 Lights,float4 Layer,float3 GlowTint,float3 FireTint,float3 CrownTint){
float3 Ray = -normalize(Toward), EyeKm = Eye.xyz;
float SeaKm = Eye.w, DepthKm = FAR;
float Jitter = InterleavedGradientNoise(Parameters.SvPosition.xy, ResolvedView.StateFrameIndexMod8);
// The night's own light, high over everything: a thin line of airglow all round the world, and the aurora in folded curtains round the poles.
// In: Ray (unit, planet axes), EyeKm, SeaKm, DepthKm (to the first solid thing), SunDir, Pole (magnetic), Lights (airglow, aurora, seconds,
// how restless the aurora is 0..1), Layer (km: airglow, its half width, foot of the aurora, its height), Jitter 0..1; the tints of the airglow, the
// aurora and its upper fringe. Out: Glow, cd/m2.
float3 Glow = 0.;
float Along = -dot(EyeKm, Ray), Near2 = max(dot(EyeKm, EyeKm) - Along * Along, 1.), Close = sqrt(Near2);
float Low = SeaKm + min(Layer.x - 3. * Layer.y, Layer.z - 3.), High = SeaKm + Layer.z + Layer.w * 5.;
float3 East = normalize(cross(float3(1., 0., 0.), Pole)), North = cross(Pole, East);
if (Close < High)
{
    // Out from the point nearest the world's middle (or from the shell's floor), by the root of the height: even light for few steps.
    float Floor = max(Close, Low), Span = sqrt(High - Floor);
    const int Steps = 44;
    for (int Way = 0; Way < 2; ++Way)
    for (int I = 0; I < Steps; ++I)
    {
        float V = (float(I) + Jitter) / float(Steps) * Span, R = Floor + V * V;
        float Off = sqrt(max(R * R - Near2, 0.)), S = Along + (Way == 0 ? -Off : Off);
        if (S < 0. || S > DepthKm) { continue; }
        float Run = 2. * R / sqrt(R + Close) * (Floor > Close + .001 ? V / sqrt(max(R - Close, 1.e-4)) : 1.) * Span / float(Steps); // km of the ray
        float3 At = (EyeKm + Ray * S) / R;
        float Alt = R - SeaKm, Dark = 1. - smoothstep(-.12, .10, dot(At, SunDir));
        if (Dark <= 0.) { continue; }
        float Line = (Alt - Layer.x) / Layer.y;
        float4 Slow = SKY_VOLUME(ShapeMap, At * 1.3 + .21, 3.);
        float Band = exp(-Line * Line) * (.45 + 1.1 * Slow.x + .30 * (SKY_VOLUME(ShapeMap, At * float3(9., 9., 3.), 1.).z - .45));
        float Veil = .085 * smoothstep(0., 1., Line * .2) * exp(-max(Alt - Layer.x * 1.5, 0.) / (Layer.x * .35));
        Glow += (GlowTint * Band + float3(1., .22, .16) * Veil * (.5 + Slow.y)) * (Lights.x * Dark * Run);
        float Up = Alt - Layer.z;
        if (Lights.y <= 0. || Up < -2.) { continue; }
        float Lat = 57.29578 * asin(clamp(abs(dot(At, Pole)), 0., 1.));
        if (Lat < 52. || Lat > 84.) { continue; }
        float2 Ring = normalize(float2(dot(At, East), dot(At, North)));
        float Drift = Lights.z * .0011, Hem = dot(At, Pole) > 0. ? 0. : .5;
        float Stride = Run / SeaKm * 57.3 * .8 * sqrt(saturate(1. - pow(dot(Ray, At), 2.))); // degrees between two looks
        float Fire = 0.;
        for (int K = 0; K < 3; ++K)
        {
            // A curtain is one line round the pole, folded over and over; it is thin, so a look counts what lies about it.
            float3 Seat = float3(Ring * .35, Hem + .31 * K + Drift);
            float Fold = (SKY_VOLUME(ShapeMap, Seat, 3.).x - .5) * 15. + (SKY_VOLUME(ShapeMap, Seat * float3(4.1, 4.1, 3.) + .4, 2.).x - .5) * 4.6
                + (SKY_VOLUME(ShapeMap, Seat * float3(17., 17., 7.) + .7, 1.).x - .5) * 1.5;
            float Thin = .10 + .05 * K, Wide = max(Thin, Stride), D = (Lat - (66.5 + 2.7 * K + Fold)) / Wide;
            float Sheet = exp(-D * D) * Thin / Wide + .05 * exp(-abs(Lat - (66.5 + 2.7 * K + Fold)) * .55);
            float Rays = SKY_VOLUME(ShapeMap, float3(Ring * 23., .1 * K + Drift * 5.), 1.5).x;
            Fire += Sheet * (.25 + 1.9 * Rays * Rays) * smoothstep(.34, .66, SKY_VOLUME(ShapeMap, Seat * 1.7 + .13, 3.).x + .3 * (Lights.w - .5));
        }
        float Body = smoothstep(-1.5, 2.5, Up) * exp(-max(Up - 2., 0.) / (Layer.w * .55)), Crown = smoothstep(3., Layer.w, Up) * exp(-max(Up - Layer.w, 0.) / (Layer.w * .9));
        Glow += (FireTint * Body + CrownTint * (.30 * Crown) + lerp(CrownTint, FireTint, .1) * (.5 * exp(-Up * Up / 6.))) * (Fire * Lights.y * Dark * Run);
    }
}

return Glow;
}
float4 main(float4 p:SV_Position,float4 a:TEXCOORD0,float4 b:TEXCOORD1,float4 c:TEXCOORD2,float4 d:TEXCOORD3):SV_Target0{ FP P; P.SvPosition=p; return float4(Night(P,a.xyz,a.w,b,c.xyz,d.xyz,c,d,a.xyz,b.xyz,c.xyz),1); }
