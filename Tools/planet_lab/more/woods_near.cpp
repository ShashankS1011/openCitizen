// woods_near <lat> <lon> <km>: which trees stand within so many km of a place: kinds, heights, dead ones, share of the ground under crowns.
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <set>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); if (std::getenv("LIFE")) { q.lifeToTowns = 1.0; } t.setNature(map, q);
    const double la = std::atof(argv[1]) * kPi / 180, lo = std::atof(argv[2]) * kPi / 180, km = argc > 3 ? std::atof(argv[3]) : 5;
    const Vec3d mid(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), mid)), n = cross(mid, e);
    std::set<uint64_t> seen; const char* name[] = {"spruce", "oak", "hornbeam", "hazel", "juniper", "beech"};
    std::vector<double> tall[6]; int dead[6] = {}, fallen = 0; double crown[6] = {}, area = 0; const int level = levelForEdgeLength(p.radiusM, kStandNodeM);
    for (double y = -km * 1000; y <= km * 1000; y += 100) { for (double x = -km * 1000; x <= km * 1000; x += 100) {
        if (x * x + y * y > km * km * 1e6) { continue; }
        const NodeId node = nodeContaining(normalized(mid * p.radiusM + e * x + n * y), level); if (!seen.insert(packNodeId(node)).second) { continue; }
        std::vector<StandTree> trees; scatterStands(t, node, trees); area += std::pow(nodeEdgeLengthM(node, p.radiusM), 2);
        for (const auto& s : trees) { if (s.fallen) { ++fallen; continue; } const int k = int(s.wood); dead[k] += s.dead; tall[k].push_back(double(s.heightM)); crown[k] += kPi * double(s.crownM) * double(s.crownM); }
    } }
    std::printf("%.1f km2, %d fallen\n", area / 1e6, fallen);
    for (int k = 0; k < 6; ++k) { auto& v = tall[k]; if (v.empty()) { continue; } std::sort(v.begin(), v.end());
        std::printf("%-9s %7zu, dead %4d, height 10%% %.1f, half %.1f, 90%% %.1f m, crowns %.2f %% of the land\n", name[k], v.size(), dead[k], v[v.size() / 10], v[v.size() / 2], v[v.size() * 9 / 10], 100 * crown[k] / area); }
}
