// The ground's height at the wall's five cameras, with the settings that game and lab could differ in (Kharis)
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
using namespace planet;
int main() {
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/kharis.pnat")) { return 1; }
    const double at[5][2] = {{1.3450, -118.8887}, {1.3437, -118.8879}, {1.3300, -118.8800}, {1.3091, -118.8679}, {1.0868, -118.7396}};
    for (int k = 0; k < 6; ++k) {
        TerrainParams p = makeDesertParams(kKharisGroundM, 73); if (k != 1) { p.stampBank = bank; } p.riversOnlyWhereBuilt = k == 2; NatureParams q = kharisNature(); q.rockWalls = k == 3; q.canyonM *= k == 4 ? 0.0 : 1.0; TerrainModel t(p); if (k != 5) { t.setNature(map, q); }
        std::printf("%d (%s):", k, k == 0 ? "lab" : k == 1 ? "no stamps" : k == 2 ? "old rivers only where built" : k == 3 ? "walls" : k == 4 ? "no canyons" : "no nature");
        for (const auto& a : at) { const double la = a[0] * kPi / 180, lo = a[1] * kPi / 180; std::printf(" %.1f", t.heightAt(Vec3d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), 0.0)); } std::printf("\n");
    }
}
