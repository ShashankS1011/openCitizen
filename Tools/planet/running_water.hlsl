// Water running off a slope in a downpour: threads that follow the fall of the land, meet and part, faster where it is steep.
// They are waves laid across the fall from many small places and blended (after the "erosion" noises of C. Johansen and F. Mourier),
// so they bend with the ground and join from patch to patch. Nothing here keeps a memory: more rain, more of the network shows.
struct FRill
{
    float2 Hash(float2 c, float s) { return frac(sin(float2(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3))) + s) * 43758.5453); }
    float Grain(float2 q, float s)
    {
        float2 i = floor(q), u = q - i;
        u = u * u * (3. - 2. * u);
        return lerp(lerp(Hash(i, s).x, Hash(i + float2(1., 0.), s).x, u.x), lerp(Hash(i + float2(0., 1.), s).x, Hash(i + float2(1., 1.), s).x, u.x), u.y);
    }
    // -1 on the ridges between two threads, 1 in the middle of one; weaker where threads meet.
    float Threads(float2 q, float2 fall, float waves, float s)
    {
        float2 cell = floor(q), sum = 0.;
        float all = 0.;
        for (int j = -1; j <= 1; ++j)
        for (int i = -1; i <= 1; ++i)
        {
            float2 at = cell + float2(i, j), to = q - at - Hash(at, s);
            float w = max(exp(-2.2 * dot(to, to)) - .02, 0.), phase = dot(to, float2(-fall.y, fall.x)) * waves;
            sum += w * float2(cos(phase), sin(phase));
            all += w;
        }
        return sum.x / max(all, 1.e-3);
    }
    // q: m on the ground. fall: which way is down there, unit. steep: rise over run. high: the grain, 0 low 1 high. far: m from the eye.
    // Gives x how much running water lies here, 0..1 (up to .3 the stone is only damp), yz the lean of its surface along q, w how broken it is (foam).
    float4 Run(float2 q, float2 fall, float steep, float high, float rain, float now, float far)
    {
        float seen = 1. - smoothstep(35., 110., far);
        [branch] if (rain * seen < .02 || steep < .03) { return float4(0., 0., 0., 0.); }
        // Threads as wide as a hand that wander with the stone, some of them dry; each lies in a wider damp margin that ends in the grain.
        float2 p = q + .30 * (float2(Grain(q / .62, 11.), Grain(q / .62, 12.)) - .5) + .07 * (float2(Grain(q / .13, 13.), Grain(q / .13, 14.)) - .5);
        float close = 1. - smoothstep(10., 30., far), fed = Grain(q / 2.9, 15.);
        float2 lines = saturate(.5 + .5 * float2(Threads(p / 1.7, fall, 9., 0.), Threads(p / .6, fall, 8., 7.))); // (their middle drawn to a line)
        lines *= lines * lines;
        float gather = .92 * lines.x + .52 * lines.y * close + .42 * (fed - .5) + .34 * (.5 - high);
        float cut = .92 - .36 * rain, on = smoothstep(.03, .14, steep) * seen;
        float core = smoothstep(cut, cut + .16, gather), damp = smoothstep(cut - .46, cut + .06, gather), run = (.3 * damp + .7 * core) * on; // (below .3: damp only)
        [branch] if (run < .01) { return float4(0., 0., 0., 0.); }
        // Its skin: small waves drawn out along the fall and carried down it.
        // (Measured from the corners of a small grid and blended: from one far origin a turn of the slope would wind them up into rings.)
        float speed = .45 + 1.1 * sqrt(steep), fine = 1. - smoothstep(9., 28., far), broken = 0.;
        float2 lean = 0., side = float2(-fall.y, fall.x), g = q / .8, c0 = floor(g), u = g - c0;
        const float e = .25;
        u = u * u * (3. - 2. * u);
        [branch] if (fine > .01)
        for (int k = 0; k < 4; ++k)
        {
            float2 corner = float2(k & 1, k >> 1), from = q - (c0 + corner) * .8, seat = Hash(c0 + corner, 3.) * 61.;
            float w = (k & 1 ? u.x : 1. - u.x) * (k >> 1 ? u.y : 1. - u.y), along = dot(from, fall), across = dot(from, side);
            float bend = 1.6 * Grain(from / .21 + seat, 9.);
            float2 a = float2(across / .052 + bend, (along - now * speed) / .17) + seat, b = float2(across / .021 + bend, (along - now * speed * 1.35) / .075) + seat;
            lean += w * (.55 * float2(Grain(a + float2(e, 0.), 5.) - Grain(a - float2(e, 0.), 5.), .4 * (Grain(a + float2(0., e), 5.) - Grain(a - float2(0., e), 5.)))
                + .40 * float2(Grain(b + float2(e, 0.), 6.) - Grain(b - float2(e, 0.), 6.), .4 * (Grain(b + float2(0., e), 6.) - Grain(b - float2(0., e), 6.))));
            broken += w * (.6 * Grain(a, 5.) + .4 * Grain(b, 6.));
        }
        lean *= fine * core * (.8 + steep);
        float foam = smoothstep(.56, .82, broken) * smoothstep(.22, .7, steep) * fine;
        return float4(run, side * lean.x + fall * lean.y, foam * core * on);
    }
};
