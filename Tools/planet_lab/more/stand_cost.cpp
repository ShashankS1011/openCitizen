// What planting a cell of wood costs: stand_cost [cells, 60]: milliseconds for a 200 m node, the old wood (which gives way where the stands grow) and the stands.
#include "PlanetCubeSphere.h"
#include "PlanetForest.h"
#include "PlanetNature.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetQuadtree.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <random>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const int wanted = argc > 1 ? std::atoi(argv[1]) : 60;
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); t.setNature(map, q);
    ScatterLayer forest = forestLayer(); if (const char* s = std::getenv("SPACING")) { forest.spacingM = std::atof(s); } std::mt19937 rng(7); std::normal_distribution<double> g; const auto now = [] { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
    double old = 0, stands = 0, short_ = 0, blocks = 0, alone = 0; int unlike = 0; size_t trunks = 0; size_t was = 0, kept = 0, trees = 0; int n = 0;
    for (int k = 0; k < 200000 && n < wanted; ++k) {
        const Vec3d d = normalized(Vec3d(g(rng), g(rng), g(rng))); if (t.sampleAt(d, 200.0).heightM < 5.0) { continue; }
        const NodeId node = nodeContaining(d, levelForEdgeLength(t.radiusM(), kStandNodeM));
        std::vector<StandTree> s; double a = now(); scatterStands(t, node, s); const double took = now() - a; if (s.size() < 200) { continue; }
        std::vector<ScatterInstance> i; std::vector<ScatterGround> gr; a = now(); scatterForestNode(t, node, forest, i, &gr); old += now() - a; stands += took; was += i.size(); trees += s.size(); ++n;
        std::vector<ScatterInstance> less; ScatterLayer yielding = forest; yielding.yields = true; a = now(); scatterForestNode(t, node, yielding, less); short_ += now() - a;
        // The whole block of sixteen on one grid: the very same trees?
        NodeId block = node; block.level = static_cast<uint8_t>(node.level - 2); block.x >>= 2; block.y >>= 2; a = now(); const auto sites = standSites(t, block, 2); double one = now() - a; size_t some = 0;
        for (uint32_t b = 0; b < 16; ++b) { NodeId m = node; m.x = (block.x << 2) + b % 4; m.y = (block.y << 2) + b / 4; std::vector<StandTree> x, y; a = now(); scatterStands(t, m, x, sites.get()); one += now() - a; a = now(); scatterStands(t, m, y); alone += now() - a; some += x.size();
            bool same = x.size() == y.size(); for (size_t k2 = 0; same && k2 < x.size(); ++k2) { same = x[k2].at.position.x == y[k2].at.position.x && x[k2].at.position.z == y[k2].at.position.z && x[k2].heightM == y[k2].heightM && x[k2].wood == y[k2].wood && x[k2].dead == y[k2].dead; } unlike += !same; }
        blocks += one; trunks += some;
        for (const auto& x : i) { kept += !standsRule(t, normalized(x.position)); }
    }
    std::printf("the old wood that yields at once: %.1f ms; blocks of 16: %.0f ms on one grid, %.0f ms one by one, %zu trees, %d of %d nodes unlike\n", short_ / n, blocks / n, alone / n, trunks / static_cast<size_t>(n), unlike, 16 * n);
    std::printf("%d cells: old wood %.1f ms (%zu trees, %zu stay), stands %.1f ms (%zu trees), each cell\n", n, old / n, was / static_cast<size_t>(n), kept, stands / n, trees / static_cast<size_t>(n));
}
