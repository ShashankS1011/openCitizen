// wild_here lat lon [..]: is this Arden's open country (wildAt), and what grows on 100 m2 of its floor
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include "PlanetUndergrowth.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; } NatureParams q; natureOf("arden", q); t.setNature(map, q);
    for (int a = 1; a + 1 < argc; a += 2) { const double k = kPi / 180, la = std::atof(argv[a]) * k, lo = std::atof(argv[a + 1]) * k; const Vec3d d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
        const NodeId tile = nodeContaining(d, levelForEdgeLength(p.radiusM, 32.0)); const double te = nodeEdgeLengthM(tile, p.radiusM), of = te * te / 100; std::printf("%9.4f %9.4f wild %.2f | fern tuft herb shrub young litter moss twigs:", la / k, lo / k, t.wildAt(d));
        for (int w = 0; w < 8; ++w) { std::vector<ScatterInstance> got; scatterWoodFloor(t, tile, WoodPlant(w), got); std::printf(" %.1f", double(got.size()) / of); } std::printf(" | low 0..5:"); for (int w = 0; w < 6; ++w) { std::vector<ScatterInstance> got; scatterLowPlants(t, tile, LowPlant(w), got); std::printf(" %.1f", double(got.size()) / of); } std::printf("\n"); }
}
