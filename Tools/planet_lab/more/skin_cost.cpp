// What the carved rock of a wall costs, patch by patch, on one core: skin_cost [lat lon] (Kharis; the canyon wall). Mean and worst of the patches within reach that have rock.
#include "PlanetChunkMesh.h"
#include "PlanetCliff.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const std::string from = "Content/Terrain/Stamps/kharis/"; TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest(from + "kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(from + std::string(natureFile("kharis")))) { return 1; } NatureParams np = kharisNature(); np.rockWalls = 1.0; t.setNature(map, np);
    const double la = (argc > 2 ? std::atof(argv[1]) : 1.3450) * kPi / 180, lo = (argc > 2 ? std::atof(argv[2]) : -118.8887) * kPi / 180, r = p.radiusM; const Vec3d d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    for (const double edge : {19.0, 75.0, 300.0, 1200.0}) {
        std::vector<NodeId> nodes; nodesWithinRange(d, r, levelForEdgeLength(r, edge), 2.2 * edge, nodes); double all = 0, worst = 0, land = 0; int many = 0;
        for (const NodeId& n : nodes) { using clock = std::chrono::steady_clock; const auto a = clock::now(); ChunkMesh m; buildChunkMesh(t, n, strataLandscape(t, n), m); const auto b = clock::now(); CliffSkin s; buildCliffSkin(t, n, m, s); const double ms = std::chrono::duration<double, std::milli>(clock::now() - b).count();
            if (s.indices.empty()) { continue; } ++many; all += ms; worst = std::max(worst, ms); land += std::chrono::duration<double, std::milli>(b - a).count(); }
        std::printf("patches of %.0f m: %d with rock, skin %.0f ms (worst %.0f), land %.0f ms\n", edge, many, all / std::max(1, many), worst, land / std::max(1, many));
    }
}
