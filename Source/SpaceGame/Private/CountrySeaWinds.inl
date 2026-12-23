// Written by Tools/planet/bake_sea.py: wind in m/s; how high the long, middle and short waves stand over those of 12 m/s; height of the sea in m.
constexpr float kSeaWinds[12][5] = {
	{0.f, 0.1729f, 0.4717f, 0.5434f, 0.783f},
	{2.f, 0.2450f, 0.5974f, 0.6716f, 1.107f},
	{4.f, 0.3967f, 0.7527f, 0.7843f, 1.753f},
	{6.f, 0.5548f, 0.8420f, 0.8581f, 2.412f},
	{8.f, 0.7109f, 0.9063f, 0.9144f, 3.063f},
	{10.f, 0.8641f, 0.9573f, 0.9606f, 3.703f},
	{12.f, 1.0143f, 1.0000f, 1.0000f, 4.331f},
	{16.f, 1.3044f, 1.0697f, 1.0655f, 5.545f},
	{20.f, 1.5776f, 1.1261f, 1.1192f, 6.690f},
	{25.f, 1.8915f, 1.1848f, 1.1755f, 8.008f},
	{30.f, 2.1680f, 1.2345f, 1.2237f, 9.168f},
	{40.f, 2.5009f, 1.3168f, 1.3037f, 10.569f},
};
