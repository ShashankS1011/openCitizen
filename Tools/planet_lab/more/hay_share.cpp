// How much of the grass is tall, near and far, in the meadows of Arden: hay_share [share=.6]. The far mean must be the near one, or the paint and the blades part company.
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    TerrainModel was(p), now(p); NatureParams q; natureOf("arden", q); was.setNature(map, q); q.tallMeadow = argc > 1 ? std::atof(argv[1]) : .6; now.setNature(map, q);
    double sum[3][5] = {}; const char* names[] = {"dry steppe", "meadow", "meadow by water"}; double all[3] = {}, mid[3] = {}; unsigned long long seed = 9;
    const auto draw = [&] { seed = seed * 6364136223846793005ull + 1442695040888963407ull; return double(seed >> 11) / 9007199254740992.; };
    for (int k = 0; k < 40000; ++k) {
        const double z = 2 * draw() - 1, a = 2 * kPi * draw(), c = std::sqrt(1 - z * z); const Vec3d d(c * std::cos(a), c * std::sin(a), z);
        if (now.wildAt(d) < 1) { continue; } const TerrainSample s = now.sampleAt(d); if (s.heightM < 5 || s.underWater()) { continue; }
        const double lean = now.slopeDegAt(d, 2.); const MeadowSite m0 = meadowSiteAt(was, nullptr, d, s, lean); if (m0.density < .5) { continue; }
        const double wet = now.climateAt(d, s.heightM).moisture; const int u = wet < .27 ? 0 : s.bankM() < 60 ? 2 : 1;
        const MeadowSite m1 = meadowSiteAt(now, nullptr, d, s, lean), far = meadowSiteAt(now, nullptr, d, s, lean, 40.);
        const double v[5] = {m0.pasture, m1.pasture, far.pasture, m1.density / m0.density, wet}; for (int i = 0; i < 5; ++i) { sum[u][i] += v[i]; } ++all[u]; mid[u] += m1.pasture > .25 && m1.pasture < .75;
    }
    for (int u = 0; u < 3; ++u) { const double n = std::max(1., all[u]); std::printf("%-16s %6.0f places: tall %.2f before, %.2f now, %.2f from afar; density x%.3f; %.2f of them on a border; moisture %.2f\n", names[u], all[u], sum[u][0] / n, sum[u][1] / n, sum[u][2] / n, sum[u][3] / n, mid[u] / n, sum[u][4] / n); }
}
