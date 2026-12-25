// town_lie <lat> <lon>: round a settlement on older land: what the baked map says there against what the land is, and what would grow by the open country's rules.
#include "PlanetBiomes.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); if (std::getenv("LIFE")) { q.lifeToTowns = 1.0; } t.setNature(map, q);
    for (const auto& c : t.chartAreas()) { std::printf("chart %.4f %.4f near %.0f far %.0f\n", std::asin(c.dir.z) * 180 / kPi, std::atan2(c.dir.y, c.dir.x) * 180 / kPi, c.nearM, c.farM); }
    const double la = std::atof(argv[1]) * kPi / 180, lo = std::atof(argv[2]) * kPi / 180; const Vec3d m(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), m)), n = cross(m, e);
    for (double R : {3000., 6000., 12000., 24000., 32000., 45000., 60000.}) {
        std::vector<double> v[14]; int land = 0;
        for (int i = 0; i < 500; ++i) { const double a = i * 2.399963, r = R * (.7 + .3 * (i % 11) / 11.); const Vec3d d = normalized(m * p.radiusM + e * (r * std::cos(a)) + n * (r * std::sin(a)));
            const TerrainSample s = t.sampleAt(d, 6.); if (s.underWater() || s.heightM < 2) { continue; } ++land;
            const NatureSample w = t.natureAt(d, 0.); const Climate c = t.climateAt(d, s.heightM); const double sl = t.slopeDegAt(d, 6.); const Flora f = wildFlora(t, d, s, sl, c, t.flowAt(d, s), 0.);
            const double all[] = {t.lifeAt(d), s.heightM, w.heightM, sl, w.sandM, w.flow, double(s.flowMask), w.rugged, w.rain, c.moisture, c.temperatureC, wildWoods(t, d, s, sl, c, 0.), forestCoverAt(t, d, s, sl), f.turf + f.straw};
            for (int k = 0; k < 14; ++k) { v[k].push_back(all[k]); } }
        const char* name[] = {"wild", "height", "mapheight", "slope", "mapsand", "mapflow", "flow", "maprugged", "maprain", "moist", "warm", "newwood", "wood", "grass"};
        std::printf("%5.0f m, land %d:", R, land); for (int k = 0; k < 14; ++k) { auto& x = v[k]; if (x.empty()) { continue; } double sum = 0; for (double y : x) { sum += y; } std::sort(x.begin(), x.end()); std::printf(" %s %.2f(%.2f..%.2f)", name[k], sum / x.size(), x[x.size() / 10], x[x.size() * 9 / 10]); } std::printf("\n");
    }
}
