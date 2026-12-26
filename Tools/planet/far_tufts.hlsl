// Far grass inside the ground's own material: past the last drawn blade a point of ground looks back along the view ray, over the ground towards the
// eye, whether a tuft stands in the way, and takes that tuft's colour. Tufts lie on the patch grid (whole cells to a tile), so they neither swim nor
// break at a patch's edge, whatever its size. A look costs two hashes and goes on by a tuft, or by an eighth of the height where that is more; none is made where a tuft is less than about a point high: there stands its mean.
//
// corner, at: the place on the patch grid in tiles (FCountry). toEye: the way to the eye along AxisU, AxisV and the ground's normal, unit length.
// grass: how closely it stands (1: as planted on good ground). tallM: a plant of ordinary height (.44). pointM: the size of a picture point there.
// begins, ends: where the drawn blades start to thin out and where the last one stands. Tuft for tuft these take their place.
//
// To use it so that the paint keeps its own colour and brightness, and only the tufts are added:
//   FFarTufts t; t.Look(c.corner,c.at,float3(dot(toEye,AxisU.rgb),dot(toEye,AxisV.rgb),dot(toEye,N)),TileM,field,TuftTallM,point1,t.Lush(c.corner,c.at),far,Begins,Ends);
//   color *= lerp(1.,t.tone*lerp(BladeLow,BladeHigh,t.high)/lerp(BladeLow,BladeHigh,t.mean),t.share*field); N = normalize(N+(AxisU.rgb*t.lean.x+AxisV.rgb*t.lean.y)*t.share*field);
struct FFarTufts
{
    float high;   // 0 at the foot, 1 at the top of the grass: the mix of the two blade colours
    float mean;   // what `high` is in the mean there; the same as `high` where no tuft is looked for
    float tone;   // this tuft's own lightness, 1 in the mean
    float2 lean;  // how its side turns the normal, along AxisU and AxisV
    float share;  // how far the drawn blades have gone: what of this counts at all
    float looks;

    uint Mix(uint x, uint y, uint salt)
    {
        uint h = x*0x9E3779B1u+y*0x85EBCA77u+salt*0xC2B2AE3Du;
        h ^= h>>15; h *= 0x2C1B3C6Du; h ^= h>>12; h *= 0x297A2D39u; h ^= h>>15;
        return h;
    }
    float Bits(uint h, uint from) { return float((h>>from)&255u)*(1./255.); }
    // Smooth noise over the grid, `size` tiles across, 0..1.
    float Drift(float2 corner, float2 at, float size, uint salt)
    {
        float2 whole = floor(corner/size), p = (corner-whole*size+at)/size, i = floor(p), f = p-i;
        f = f*f*(3.-2.*f); whole += i;
        uint x = uint(int(whole.x)), y = uint(int(whole.y));
        return lerp(lerp(Bits(Mix(x,y,salt),8u),Bits(Mix(x+1u,y,salt),8u),f.x),lerp(Bits(Mix(x,y+1u,salt),8u),Bits(Mix(x+1u,y+1u,salt),8u),f.x),f.y);
    }
    // The planting rule's light and dense patches of 17 and 3.4 m (groundGrowthAt), drawn from the grid.
    float Lush(float2 corner, float2 at) { return smoothstep(-.26,.29,.96*(Drift(corner,at,9.,11u)-.5)+.67*(Drift(corner,at,1.8,12u)-.5)); }
    // The mean of `high` over many tufts, by the slant of the look and by how closely they stand (fitted, Tools: far_tufts mean).
    float Mean(float slant, float stands) { return .626*pow(stands,.80)*(.50+.50/(1.+9.2*slant*slant)); }

    void Look(float2 corner, float2 at, float3 toEye, float tileM, float grass, float tallM, float pointM, float lush, float far, float begins, float ends)
    {
        const float cells = 6.;
        float flat = max(length(toEye.xy),.001), slant = max(toEye.z,.004)/flat;
        float stands = 1.-exp(-1.72*grass*(.54+.46*lush)), top = 1.2*tallM*(.57+.56*lush);
        high = mean = Mean(slant,stands); tone = 1.; lean = float2(0.,0.); looks = 0.; share = smoothstep(begins,ends,far);
        float shown = smoothstep(.8,1.6,top/pointM);
        [branch] if (shown*share>.004 && grass>.02)
        {
            float climb = clamp(.32*slant,top*.125,top*.4), got = 0., own = 1.; float2 back = toEye.xy*(1./(flat*slant*tileM)), side = float2(0.,0.);
            [loop] for (float k=ceil(top/climb)-1.;k>=0.;k-=1.)
            {
                float z = k*climb; float2 p = (at+back*z)*cells, i = floor(p); looks += 1.;
                uint y = uint(int(corner.y*cells+i.y)); float x = p.x+Bits(Mix(y,7u,3u),4u), ix = floor(x); // (each row set off, or the grid shows)
                uint h = Mix(uint(int(corner.x*cells+ix)),y,5u);
                if (Bits(h,0u)>stands) { continue; }
                float r = .38+.12*Bits(h,8u); float2 q = float2(x-ix-r-(1.-2.*r)*Bits(h,16u),p.y-i.y-r-(1.-2.*r)*Bits(h>>4u,16u))/r;
                float round2 = dot(q,q);
                if (round2>=1.) { continue; }
                float tall = top*(.62+.38*Bits(h*0x9E3779B1u,20u))*(1.-.55*round2);
                if (tall>=z) { got = min(tall,z+.5*climb)/top; own = .72+.56*Bits(h*0x85EBCA77u,20u); side = q*.6; break; }
            }
            high = lerp(high,got,shown); tone = lerp(1.,own,shown); lean = side*shown;
        }
    }
};
