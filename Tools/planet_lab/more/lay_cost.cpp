// What laying the rivers at the start costs, and whether the outcome is the same: lay_cost [arden|kharis]
#include "PlanetHydrology.h"
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetSizes.h"
#include "PlanetTerrain.h"
#include <chrono>
#include <cstdio>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    const std::string world = argc > 1 ? argv[1] : "arden"; NatureParams q; if (!natureOf(world.c_str(), q)) { return 1; }
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + world + "/" + std::string(natureFile(world.c_str())))) { return 1; }
    for (int k = 0; k < 2; ++k) {
        const auto t0 = std::chrono::steady_clock::now(); const auto rivers = TerrainModel::layRivers(*map, q.radiusM, q.seed, false, q.riverLoops);
        const double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        double sum = 0.0; uint64_t h = 0; int found = 0;
        for (uint64_t i = 0; i < 400000; ++i) {
            const double z = hashToUnit(mix64(i * 2)) * 2.0 - 1.0, lon = hashToUnit(mix64(i * 2 + 1)) * 2.0 * kPi, ring = std::sqrt(1.0 - z * z);
            const RiverSample r = rivers->riverAtBent(Vec3d(ring * std::cos(lon), ring * std::sin(lon), z), Vec3d(ring * std::cos(lon), ring * std::sin(lon), z));
            if (r.found) { ++found; sum += r.distanceM; h = mix64(h ^ static_cast<uint64_t>(r.distanceM * 1000.0) ^ static_cast<uint64_t>(r.waterHeightM * 1000.0 + 1.0e7)); }
        }
        std::printf("%s: laid in %.2f s; %d of 400000 places beside a river, %.6f, %016llx\n", world.c_str(), s, found, sum, static_cast<unsigned long long>(h));
    }
}
