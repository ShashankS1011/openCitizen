// Written by Tools/planet/bake_sea.py. Square and loop of each size of waves; what a byte of its pictures means: sideways m, height m, slope.
static const float2 SeaSquare[3] = {float2(512,48), float2(96,18), float2(16,6)};
static const float3 SeaRange[3] = {float3(4.5290,4.3979,0.2644), float3(0.6130,0.8590,0.2544), float3(0.0988,0.1858,0.3435)};
// The variance of slope that is missing from each smaller picture of the texture.
static const float SeaLost[27] = {0.00000, 0.00109, 0.00377, 0.00616, 0.00648, 0.00655, 0.00656, 0.00656, 0.00656, 0.00000, 0.00107, 0.00395, 0.00724, 0.00769, 0.00777, 0.00777, 0.00777, 0.00777, 0.00000, 0.00309, 0.00789, 0.01179, 0.01309, 0.01314, 0.01314, 0.01314, 0.01314};
