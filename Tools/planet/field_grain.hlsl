// The grain of a meadow past its last drawn blade, inside the ground's own material. From there on a tuft is smaller than a picture point: what the drawn grass shows is one light
// or dark point beside the next, and the paint behind it was smooth, in streaks five to seven points long. That was the edge one saw. Measured on the drawn grass from 400 to
// 480 m (meadow 899_05, pasture 899_08): lightness spreads by .46 to .50 (as a logarithm), neighbouring points hardly alike, dark ones lose their blue, light ones gain some.
//
// Cells about a point wide and, along the look, as long as a point covers ground. Both lengths go by doublings and the direction by a 64th of a turn; two of each are laid over
// each other as one gives way to the next, so nothing swims or jumps: every cell lies fixed on the patch grid.
struct FFieldGrain
{
    uint Mix(uint x, uint y, uint salt)
    {
        uint h = x*0x9E3779B1u+y*0x85EBCA77u+salt*0xC2B2AE3Du;
        h ^= h>>15; h *= 0x2C1B3C6Du; h ^= h>>12; h *= 0x297A2D39u; h ^= h>>15;
        return h;
    }
    float Bits(uint h) { return float(h&65535u)*(1./65535.)-.5; }
    // corner, at: the place on the patch grid in tiles. view: the way to the eye along the grid's axes; slant: the same against the ground. pointT: a picture point there, in tiles.
    // Mean 0, spread 1, at any distance.
    float At(float2 corner, float2 at, float2 view, float slant, float pointT, float wide)
    {
        const float turns = 32./3.14159265;
        float2 p = corner-2048.*floor(corner/2048.)+at;
        float turn = atan2(view.y,view.x)*turns, first = floor(turn), into = smoothstep(.15,.85,turn-first);
        float across = log2(pointT*wide), a0 = floor(across), aMore = across-a0;
        float along = log2(pointT*.9/max(slant,.012)), l0 = floor(along), lMore = along-l0;
        float sum = 0., weight = 0.;
        [unroll] for (int d=0;d<2;++d)
        {
            float s, c; sincos((first+d)/turns,s,c);
            float ahead = dot(p,float2(c,s)), aside = dot(p,float2(-s,c)); uint way = uint(int(first)+d+128)&63u;
            [unroll] for (int k=0;k<2;++k)
            {
                float row = floor(ahead*exp2(-l0-k)); uint r = uint(int(row)), deep = uint(int(l0)+k+64)&15u;
                float off = Bits(Mix(r,way*16u+deep,3u)); // (each row set off, or the cells stand in columns)
                [unroll] for (int i=0;i<2;++i)
                {
                    float w = (d==0 ? 1.-into : into)*(k==0 ? 1.-lMore : lMore)*(i==0 ? 1.-aMore : aMore);
                    float cell = floor(aside*exp2(-a0-i)+off);
                    sum += w*Bits(Mix(uint(int(cell)),r,((way*16u+deep)*16u+(uint(int(a0)+i+64)&15u))*2u+5u)); weight += w*w;
                }
            }
        }
        return sum*3.4641016/sqrt(max(weight,1e-4));
    }
    // What the paint is multiplied by. spread: of the logarithm of the lightness; its mean stays 1.
    float3 Light(float n, float spread)
    {
        float l = exp(spread*n-.5*spread*spread);
        return l*float3(1.,1.,pow(max(l,.05),l<1. ? .65 : .35));
    }
};
