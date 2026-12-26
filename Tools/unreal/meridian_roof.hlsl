// Flat roofs of Port Meridian: laid sheets, joints, repairs, standing water, dust and streaks of rust.
// P: place on the building in cm, Up: 1 on flat faces, R: a number per building, from the table of finishes, Scan: the photographed steel, Wall: its paint on upright faces.
struct Roof
{
	float H(float2 p, float s) { float x = sin(dot(p, float2(127.1, 311.7)) + s * 74.7) * 43758.5453; return frac(x); }
	float N(float2 p, float s)
	{
		float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
		return lerp(lerp(H(i, s), H(i + float2(1, 0), s), f.x), lerp(H(i + float2(0, 1), s), H(i + float2(1, 1), s), f.x), f.y);
	}
	float Fade(float px, float w) { return saturate(1.5 - px / w); }
} T;
float2 p = P.xy * .01;
float seed = R + 1.;
float px = max(length(fwidth(p)), .004);
float kind = T.H(seed.xx, 1.7), odd = T.H(seed.xx, 5.1) < .1, copper = T.H(seed.xx, 8.3) >= .5;
float3 c = kind < .38 ? float3(.225, .142, .108) : (kind < .72 ? float3(.222, .207, .180) : float3(.158, .178, .196));
c = lerp(c, copper ? float3(.150, .215, .190) : float3(.430, .415, .380), odd);
bool metal = odd > .5 ? copper > .5 : (kind < .38 || kind >= .72);
float2 size = metal ? float2(.62, 5.6) : float2(2.1, 6.4);
float col = floor(p.x / size.x), shift = metal ? 0. : T.H(float2(col, 3.), seed), row = floor(p.y / size.y + shift);
float own = T.H(float2(col, row), seed), near = T.Fade(px, size.x);
float t = 1. + (own - .5) * .26 * near;
t *= 1. + (T.H(float2(floor(p.x / (size.x * 7.)), row), seed + 3.) - .5) * .34 * T.Fade(px, size.x * 4.);
if (T.H(float2(col, row), seed + 9.) > .955) { t *= lerp(1., own > .5 ? 1.30 : .74, near); }
float2 q = float2(frac(p.x / size.x), frac(p.y / size.y + shift));
// The laps between the sheets carry the pattern: a dark joint and a light raised edge beside it.
float2 lap = float2(.12, .13) / size, far = abs(q - .5) * 2.;
float2 edge = saturate((far - (1. - lap)) / lap) * T.Fade(px, .30), rim = saturate(1. - abs(far - (1. - 1.8 * lap)) / lap) * T.Fade(px, .30);
t *= (1. - .70 * edge.x) * (1. - .64 * edge.y) * (1. + .13 * max(rim.x, rim.y));
float wet = T.N(p / 7.5, seed) * .65 + T.N(p / 2.6, seed + 2.) * .35, pool = saturate((wet - .60) / .07);
float ring = (wet - .60) / .022; ring = exp(-ring * ring);
t *= (1. - .11 * pool * T.Fade(px, 2.)) * (1. + .04 * ring * T.Fade(px, 1.));
float grain = clamp(dot(Scan, float3(.3, .6, .1)) / .10, .6, 1.5);
c *= t * lerp(1., grain, .30);
float dust = clamp((T.N(p / 19., seed + 5.) * .7 + T.N(p / 4., seed + 6.) * .3 - .54) * .8, 0., .15);
c = lerp(c, float3(.335, .300, .245), dust);
float way = saturate(1.4 - abs(frac((p.y + T.H(seed.xx, 3.) * 9.) / 23.) * 23. - 11.5)) * .55;
c = lerp(c, float3(.300, .285, .255) * (.80 + .30 * T.H(floor(p / 1.2), seed)), way);
float rust = saturate((T.N(p / float2(.6, 3.), seed + 7.) - .72) * 4.) * (.25 + .75 * max(rim.x, edge.x)) * (kind < .38 && odd < .5) * T.Fade(px, 1.);
c *= 1. - rust * float3(.05, .30, .42);
Gloss = lerp(lerp(.66, .30, pool * .8), .82, max(dust * 1.6, way));
Shine = metal ? .12 * (1. - dust * 2.) * (1. - rust) : 0.;
float flat_ = smoothstep(.90, .97, Up);
Gloss = lerp(.62, Gloss, flat_); Shine = lerp(.1, Shine, flat_);
return lerp(Wall * lerp(1., grain, .6), c, flat_);
