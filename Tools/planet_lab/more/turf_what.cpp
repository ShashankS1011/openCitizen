// turf_what: what the turf of the three cameras is made of: rain, liveliness, and the range within 3 m when one part of it is left out.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <memory>
#include <string>
using namespace planet;
int main() {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); const std::string home = "Content/Terrain/Stamps/arden/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + "arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile("arden")))) { return 1; }
    TerrainModel t(p); t.setNature(map, ardenNature()); const double r = p.radiusM, deg = kPi / 180;
    struct K { const char* name; double lat, lon; } kinds[] = {{"meadow", 45.9995, 76.6305}, {"pasture", 31.8255, 77.7485}, {"steppe", 31.89, -141.42}};
    for (const K& k : kinds) { double rain = 0, rug = 0, hump = 0, mound = 0, lean = 0; const int n = 400;
        for (int q = 0; q < n; ++q) { const double la = k.lat * deg + (q % 20 - 10) * 15 / r, lo = k.lon * deg + (q / 20 - 10) * 15 / r / std::cos(k.lat * deg); const Vec3d d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
            const NatureSample m = t.natureAt(d, 0.); const Landform f = t.landformAt(d, 0.); rain += m.rain; rug += m.rugged; hump += std::fabs(f.hump); mound += f.mound; lean += t.slopeDegAt(d, 30.); }
        std::printf("%-8s rain %.3f  rugged %.3f  hump %.3f  mound %.3f  slope over 30 m %.1f deg\n", k.name, rain / n, rug / n, hump / n, mound / n, lean / n); }
}
