// clump_check [places]: do the far clumps cover what the trees cover? For real woods and their edges on Arden: crowns' share of the ground out of single trees
// against closed pieces * .93 + open ones * .30, kinds, slopes, and what a cell costs.
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
using namespace planet;
int main(int argc, char** argv) {
    const int wanted = argc > 1 ? std::atoi(argv[1]) : 12;
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); t.setNature(map, q);
    std::mt19937 rng(21); std::normal_distribution<double> gauss; std::uniform_real_distribution<double> flat; int got = 0; double sums[2][3] = {};
    const auto now = [] { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
    for (int tries = 0; tries < 100000 && got < wanted; ++tries) {
        const Vec3d d = normalized(Vec3d(gauss(rng), gauss(rng), gauss(rng))); if (t.wildAt(d) < 1.0) { continue; }
        const TerrainSample s = t.sampleAt(d, 6.0); if (s.underWater() || s.heightM < 5 || wildWoods(t, d, s, t.slopeDegAt(d, 6.0), t.climateAt(d, s.heightM), 0.0) < 0.2) { continue; }
        const NodeId small = nodeContaining(d, levelForEdgeLength(p.radiusM, kStandNodeM)); NodeId cell = small; cell.level = static_cast<uint8_t>(cell.level - 2); cell.x >>= 2; cell.y >>= 2;
        const double edge = nodeEdgeLengthM(cell, p.radiusM); const int nine = int(std::lround(edge / 4 / 27.35)); ++got;
        std::vector<StandTree> trees; const auto sites = standSites(t, cell, 2); for (unsigned j = 0; j < 4; ++j) { for (unsigned i = 0; i < 4; ++i) { NodeId n = cell; n.level = static_cast<uint8_t>(n.level + 2); n.x = n.x * 4 + i; n.y = n.y * 4 + j; scatterStands(t, n, trees, sites.get()); } }
        int in = 0, all = 0; const int grid = 1100; std::vector<char> roof(size_t(grid) * grid); const Vec3d mid = nodeCenterDirection(cell), e = normalized(cross(Vec3d(0, 0, 1), mid)), n = cross(mid, e);
        const double wide = 1.6 * edge; double wet = 0; // (seen from above on a level plane)
        for (const StandTree& x : trees) { if (x.dead || x.fallen) { continue; } const Vec3d f = normalized(x.at.position) * p.radiusM - mid * p.radiusM; const double X = dot(f, e) / wide + .5, Y = dot(f, n) / wide + .5, r = double(x.crownM) / wide;
            for (int b = std::max(0, int((Y - r) * grid)); b <= std::min(grid - 1, int((Y + r) * grid)); ++b) { for (int a = std::max(0, int((X - r) * grid)); a <= std::min(grid - 1, int((X + r) * grid)); ++a) { const double dx = (a + .5) / grid - X, dy = (b + .5) / grid - Y; if (dx * dx + dy * dy < r * r) { roof[size_t(b) * grid + a] = 1; } } } }
        if (std::getenv("PAIRS")) { std::vector<WoodClump> out; scatterWoodClumps(t, cell, 2 * nine, 2, out); const double half = edge / (4 * nine) / wide;
            for (const auto& c : out) { const Vec3d f = normalized(c.position) * p.radiusM - mid * p.radiusM; const double X = dot(f, e) / wide + .5, Y = dot(f, n) / wide + .5; int hit = 0, of = 0, stems = 0; double high = 0;
                for (int b = int((Y - half) * grid); b <= int((Y + half) * grid); ++b) { for (int a = int((X - half) * grid); a <= int((X + half) * grid); ++a) { if (a < 0 || b < 0 || a >= grid || b >= grid) { continue; } ++of; hit += roof[size_t(b) * grid + a]; } }
                for (const StandTree& x : trees) { if (x.dead || x.fallen) { continue; } const Vec3d g = normalized(x.at.position) * p.radiusM - normalized(c.position) * p.radiusM; if (dot(g, g) < 27.0 * 27.0) { ++stems; high = std::max(high, double(x.heightM)); } }
                std::fprintf(stderr, "P %d %d %.3f %.3f %d %.1f\n", int(c.wood), int(c.closed), double(c.cover), double(hit) / std::max(of, 1), stems, high); } }
        for (char c : roof) { in += c; } all = grid * grid; const double trees_cover = double(in) / all * wide * wide / (edge * edge); (void)wet;
        std::printf("%8.4f %9.4f trees %.3f |", std::asin(d.z) * 180 / kPi, std::atan2(d.y, d.x) * 180 / kPi, trees_cover); sums[0][0] += trees_cover;
        for (int k = 0; k < 2; ++k) { std::vector<WoodClump> out; const double t0 = now(); scatterWoodClumps(t, cell, k ? nine : 2 * nine, k ? 1 : 2, out); const double ms = 1000 * (now() - t0); int closed = 0, wood[3] = {}, slope[4] = {}; for (const auto& c : out) { closed += c.closed; ++wood[c.wood]; ++slope[c.slope]; }
            const double pieces = double(k ? nine : 2 * nine), cover = (.93 * closed + .30 * (double(out.size()) - closed)) / (pieces * pieces); sums[1][k] += cover;
            std::printf(" %s cover %.3f, %zu pieces, leaves|mixed|needles %d %d %d, slopes %d %d %d %d, %.0f ms |", k ? "109 m" : "55 m", cover, out.size(), wood[0], wood[1], wood[2], slope[0], slope[1], slope[2], slope[3], ms); }
        std::printf("\n");
    }
    std::printf("mean cover: trees %.3f, 55 m %.3f, 109 m %.3f\n", sums[0][0] / got, sums[1][0] / got, sums[1][1] / got);
}
