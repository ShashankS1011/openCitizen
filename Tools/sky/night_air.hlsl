// The night's own light, high over everything: a thin line of airglow all round the world, and the aurora in folded curtains round the poles.
// In: Ray (unit, planet axes), EyeKm, SeaKm, DepthKm (to the first solid thing), SunDir, Pole (magnetic), Lights (airglow, aurora, seconds,
// how far the aurora is awake 0..1: asleep it is one low green band, awake there are three tall ones), Layer (km: airglow, its half width, foot of the aurora, its height), Jitter 0..1; the tints of the airglow, the
// aurora and its upper fringe. Out: Glow, cd/m2.
float3 Glow = 0.;
float Along = -dot(EyeKm, Ray), Near2 = max(dot(EyeKm, EyeKm) - Along * Along, 1.), Close = sqrt(Near2);
float Low = SeaKm + min(Layer.x - 3. * Layer.y, Layer.z - 3.), High = SeaKm + Layer.z + Layer.w * 5.;
float3 East = normalize(cross(float3(1., 0., 0.), Pole)), North = cross(Pole, East);
if (Close < High)
{
    // Out from the point nearest the world's middle (or from the shell's floor), by the root of the height: even light for few steps.
    float Floor = max(Close, Low), Span = sqrt(High - Floor);
    const int Steps = 60;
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
        float Veil = .035 * smoothstep(0., 1., Line * .2) * exp(-max(Alt - Layer.x * 1.5, 0.) / (Layer.x * .35));
        Glow += (GlowTint * Band + float3(1., .22, .16) * Veil * (.5 + Slow.y)) * (Lights.x * Dark * Run);
        float Up = Alt - Layer.z;
        if (Lights.y <= 0. || Up < -2.) { continue; }
        float Lat = 57.29578 * asin(clamp(abs(dot(At, Pole)), 0., 1.));
        if (Lat < 52. || Lat > 84.) { continue; }
        float2 Flat = float2(dot(At, East), dot(At, North)) * 57.29578; // degrees from the pole
        float Drift = Lights.z * .0011, Hem = dot(At, Pole) > 0. ? 0. : .5;
        float Stride = Run / SeaKm * 57.3 * .8 * sqrt(saturate(1. - pow(dot(Ray, At), 2.))); // degrees between two looks
        float Fire = 0.;
        for (int K = 0; K < 3; ++K)
        {
            // A curtain is one line round the pole, but the air it hangs in is stirred: great bends, then curls that fold back over themselves,
            // then ripples. It is thin, so a look counts what lies about it.
            float2 P = Flat;
            float T = Lights.z * .07 + K * 2.1 + Hem * 9., Size = 21., Far = 2.6 * lerp(.30, 1., Lights.w), Pace = .3; // (asleep it is a calm arc)
            for (int Curl = 0; Curl < 3; ++Curl)
            {
                float2 Side; sincos(.7 * Size, Side.y, Side.x);
                float2 Q = float2(P.x * Side.x + P.y * Side.y, P.y * Side.x - P.x * Side.y) * (6.2831853 / Size);
                float2 Push = float2(sin(Q.y + T * Pace + K * 1.7) + .5 * sin(Q.x * 1.37 - T * Pace * .7), sin(Q.x - T * Pace * .8 + K * 2.9) + .5 * sin(Q.y * 1.51 + T * Pace));
                P += Far * float2(Push.x * Side.x - Push.y * Side.y, Push.x * Side.y + Push.y * Side.x);
                Size *= Curl == 0 ? .3476 : .3973; Far *= Curl == 0 ? .4423 : .3652; Pace *= Curl == 0 ? 3.333 : 1.9;
            }
            float Out = length(P);
            float2 Ring = P / max(Out, 1.e-3);
            Lat = 90. - 57.29578 * asin(saturate(Out / 57.29578));
            float3 Seat = float3(Ring * .35, Hem + .31 * K + Drift);
            float Thin = .10 + .05 * K, Wide = max(Thin, Stride * 1.4), D = (Lat - (66.5 + 2.7 * K)) / Wide;
            float Sheet = exp(-D * D) * Thin / Wide + .05 * exp(-abs(Lat - (66.5 + 2.7 * K)) * .55);
            float Rays = .62 * SKY_VOLUME(ShapeMap, float3(Ring * 23., .1 * K + Drift * 5.), 1.5).x + .38 * SKY_VOLUME(ShapeMap, float3(Ring * 71., .3 + .1 * K + Drift * 9.), 1.).x;
            Fire += Sheet * (K == 0 ? 1. : lerp(K == 1 ? .30 : .05, 1., Lights.w)) * lerp(.55 + .5 * Rays * Rays, .25 + 1.9 * Rays * Rays, Lights.w) * smoothstep(.34, .66, SKY_VOLUME(ShapeMap, Seat * 1.7 + .13, 3.).x + .1);
        }
        float Tall = Layer.w * lerp(.45, .8, Lights.w);
        float Body = smoothstep(-1.5, 2.5, Up) * exp(-max(Up - 2., 0.) / (Tall * .55)), Crown = smoothstep(3., Layer.w * .6, Up) * exp(-max(Up - Layer.w * .6, 0.) / (Layer.w * .4));
        Glow += (FireTint * Body + CrownTint * (.13 * Lights.w * Crown) + lerp(CrownTint, FireTint, .1) * (.5 * Lights.w * exp(-Up * Up / 6.))) * (Fire * Lights.y * Dark * Run);
    }
}
