// The open sea of the natural worlds: waves out of loops worked out beforehand (bake_sea.py), surf that rises, breaks and runs up
// the beach by the depth of the ground, foam that tears into webs, and a colour that comes only from what the water swallows and
// scatters. Read by Tools/unreal/build_country_sea.py into the material, and by the sea's lab picture; both draw the same text.
//
// The loops are laid on the globe by pairs of whole wave vectors (cycles per 3072 m of the world's position), along and across the
// wind: any such pair closes over the seams of that position. Two pairs of unlike length and direction for each size, so that no
// square is seen twice. Set by the game, and by the lab in the same way.
struct FCountrySea
{
    float3 P1;                 // the world's position in 3072 m, 0..1
    float3 Up;
    float T;                   // s
    float3 Tall;               // height of the long, middle and short waves over those of 12 m/s
    float Sea;                 // height of the sea, m
    float WindMps;
    float Open;                // how much of the open sea's waves gets here, 0 in an inlet closed in by land .. 1
    float DepthM;              // of the ground around, smoothed (negative on the beach)
    float3 Share;              // of the first pair of each size in the waves' energy; the other has the rest (.5, but while one is turned)
    float Along, Torn, Uneven; // three slow noises along the shore, 0..1: 210, 95 and 70 m

    float2 At(float3 I, float3 J) { return float2(dot(I,P1), dot(J,P1)); }
    float3 Flat(float3 v) { return v-Up*dot(v,Up); }

    // Waves feel the ground when it is nearer than half their length: they lose their height to the surf, which is drawn apart.
    float2 Deep()
    {
        float d = max(DepthM, 0.);
        return float2(smoothstep(.9, 7.5, d/max(.35,.55*Sea)), smoothstep(.15, 2.2, d));
    }

    // Sideways movement and height, m.
    float4 Move(Texture3D Loop, SamplerState Smp, float3 I, float3 J, int k, float level)
    {
        float3 it = Flat(I), jt = Flat(J);
        float li = length(it), lj = length(jt);
        float s = 3072./li/SeaSquare[k].x;
        float3 m = Loop.SampleLevel(Smp, float3(At(I,J), T/SeaSquare[k].y), level).xyz*2.-1.;
        return float4((it*(m.x/li)+jt*(m.y/lj))*SeaRange[k].x, m.z*SeaRange[k].y)*s;
    }

    // Slope (up the wave) and foam.
    float4 Lean(Texture3D Loop, SamplerState Smp, float3 I, float3 J, int k, float level)
    {
        float3 it = Flat(I), jt = Flat(J);
        float3 m = Loop.SampleLevel(Smp, float3(At(I,J), T/SeaSquare[k].y), level).xyz;
        return float4((it*((m.x*2.-1.)/length(it))+jt*((m.y*2.-1.)/length(jt)))*SeaRange[k].z, m.z);
    }

    float Lost(int k, float level)
    {
        float l = clamp(level, 0., 7.99);
        int i = int(l);
        return lerp(SeaLost[k*9+i], SeaLost[k*9+i+1], l-float(i));
    }

    // Where the ground comes up under the swell: x height over still water, y slope by depth, z share of the water under foam,
    // w how far the wave is broken. Its pace follows sqrt(g d); it stands up, breaks where it is higher than .78 of the depth, and
    // runs on as a bore with a steep white front that leaves its foam behind. age: s since the front went by.
    float4 Surf(out float age)
    {
        const float turn = 7.6, pace = 1.62;
        age = 99.;
        [branch] if (Open < .02) { return 0.; }
        float d = max(DepthM, 0.), root = sqrt(d+.03);
        float phase = pace*root+T/turn+1.7*Along+.34*Torn;
        float number = floor(phase), now = phase-number;
        // Every crest has high and low lengths of its own, 30 to 150 m: it breaks first where it is high, and peels along from there.
        float set = .66+1.25*(cos(2.4*number)*(Torn-.5)+sin(2.4*number)*(Uneven-.5))+.16*sin(1.7*number);
        float tall = clamp(.34+.36*Sea, .35, 2.4)*clamp(set,.16,1.15)*Open;
        float far = 1.-smoothstep(3.6, 8.5, d/tall);
        if (far < .001) { return 0.; }
        float broken = (1.-smoothstep(.80,1.12,d/(tall*1.28)))*smoothstep(.02,.25,d);
        float high = min(tall*(1.+.28*(1.-smoothstep(1.3,2.6,d/tall))), .60*d+.03);
        float front = lerp(.34, .085, saturate(1.35-.42*d/tall));
        float rise = saturate(now/front), fall = saturate((now-front)/(1.-front));
        float power = lerp(2.6, 1.7, broken);
        float body = rise*rise*(3.-2.*rise)*pow(max(1.-fall,1.e-4), power);
        float steep = now < front ? 6.*rise*(1.-rise)/front : -power*pow(max(1.-fall,1.e-4), power-1.)/(1.-front);
        age = (now-front)*turn;
        // The face and the roll at its foot are solid white; behind, the web opens and dies.
        float roll = smoothstep(.0,.03,now)*(1.-smoothstep(front+.015,front+.085,now));
        float left = now > front ? .82*exp(-max(age,0.)/2.3) : 0.;
        float before = .20*(1.-smoothstep(.5,2.2,d/tall));
        return float4(high*far*(body-.27), high*far*steep*pace*.5/root, broken*max(max(roll,left),before), broken*roll);
    }

    // The sheet that runs up the sand, m over still water, and whether it is coming (1) or draining (0).
    float2 Sheet()
    {
        float now = frac(T/7.6+1.7*Along+.34*Torn+.30);
        float up = now < .30 ? sin(1.5708*now/.30) : 1.-smoothstep(.30,1.02,now);
        float reach = (.10+.085*Sea)*(.55+.9*Torn)*Open; // (no swell, no wash: over the flats of an inlet it came and went in sheets a hundred metres wide)
        return float2(reach*up-.02*Open, 1.-smoothstep(.24,.36,now));
    }

    // For the mesh: how far each of its points is moved, m. spacingM: how far they lie apart here.
    float3 Shape(Texture3D MoveA, Texture3D MoveB, SamplerState Smp, float3 A1, float3 A2, float3 A3, float3 A4,
                 float3 B1, float3 B2, float3 B3, float3 B4, float spacingM)
    {
        float2 deep = Deep();
        float4 whole = 0.;
        float seenA = (1.-smoothstep(24.,60.,spacingM))*deep.x*Tall.x, seenB = (1.-smoothstep(1.6,4.5,spacingM))*deep.y*Tall.y;
        [branch] if (seenA > .002)
        {
            float l = max(0., log2(spacingM*.5));
            whole += (Move(MoveA,Smp,A1,A2,0,l)*sqrt(Share.x)+Move(MoveA,Smp,A3,A4,0,l)*sqrt(1.-Share.x))*seenA;
        }
        [branch] if (seenB > .002)
        {
            float l = max(0., log2(spacingM*1.4));
            whole += (Move(MoveB,Smp,B1,B2,1,l)*sqrt(Share.y)+Move(MoveB,Smp,B3,B4,1,l)*sqrt(1.-Share.y))*seenB;
        }
        [branch] if (DepthM < 24.)
        {
            float age;
            float dry = 1.-smoothstep(.02,lerp(.10,.55,Open),DepthM);
            whole.w += lerp(Surf(age).x, Sheet().x, dry)*(1.-smoothstep(14.,40.,spacingM));
        }
        return whole.xyz+Up*whole.w;
    }
};
FCountrySea Sea;
