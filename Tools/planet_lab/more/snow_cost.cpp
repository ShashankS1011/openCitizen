// snow_cost [<lat> <lon>]: milliseconds for the picture of a patch in snowy mountains, by the size of the patch, with the snow that follows the land and without.
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include <chrono>
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetForest.h"
#include "PlanetScatter.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
using namespace planet;
int main(int argc, char** argv) {
    const double deg = 3.14159265358979 / 180, la = (argc > 2 ? std::atof(argv[1]) : -43.30987) * deg, lo = (argc > 2 ? std::atof(argv[2]) : -122.09904) * deg;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    for (const double edge : {80.0, 300.0, 1200.0, 5000.0, 20000.0}) {
        double ms[2] = {}, white[2] = {};
        for (int way = 0; way < 2; ++way) {
            TerrainModel t(p); NatureParams q; natureOf("arden", q); q.snowfields = way; t.setNature(map, q);
            const NodeId node = nodeContaining(c, levelForEdgeLength(p.radiusM, edge)); ChunkMesh m; m.keepSamples = true; const ChunkMeshParams mp = strataLandscape(t, node); buildChunkMesh(t, node, mp, m);
            const int size = chunkDetailResolution(node, p.radiusM, mp); ChunkDetail d; d.keepGround = true;
            const auto from = std::chrono::steady_clock::now(); for (int k = 0; k < 3; ++k) { buildChunkDetail(t, node, size, d, &m, true); }
            ms[way] = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - from).count() / 3;
            for (size_t i = 3; i < d.texels.size(); i += 4) { white[way] += d.texels[i] / 255.0; } white[way] *= 4.0 / static_cast<double>(d.texels.size());
        }
        std::printf("patch of %6.0f m: %6.0f ms before, %6.0f now | white %.2f, now %.2f\n", edge, ms[0], ms[1], white[0], white[1]);
    }
}
