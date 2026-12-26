// What stands under a foot: the height function, against the mesh of the finest patch and of the next coarser one (both solid in the game), at random
// open places. Whoever takes a height from the mesh that happens to be loaded is wrong by the difference. Arguments: arden | kharis [lat lon, for places
// within 3 km of there].
#include "PlanetNature.h"
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <random>
#include <string>
using namespace planet;
// Where the ray along d from the planet's centre meets the mesh, in metres over the planet's radius.
static bool under(const ChunkMesh& m, const Vec3d& d, double radius, double& high) {
    for (uint32_t i = 0; i + 2 < m.surfaceIndexCount; i += 3) {
        const Vec3d a = m.origin + toDouble(m.positions[m.indices[i]]), b = m.origin + toDouble(m.positions[m.indices[i + 1]]), c = m.origin + toDouble(m.positions[m.indices[i + 2]]), n = cross(b - a, c - a);
        const double s0 = dot(cross(a, b), d), s1 = dot(cross(b, c), d), s2 = dot(cross(c, a), d);
        if ((s0 >= -1e-3 && s1 >= -1e-3 && s2 >= -1e-3) || (s0 <= 1e-3 && s1 <= 1e-3 && s2 <= 1e-3)) { const double q = dot(n, d); if (std::fabs(q) < 1e-12) { continue; } high = dot(a, n) / q - radius; return true; }
    }
    return false;
}
int main(int argc, char** argv) {
    const bool dry = argc > 1 && !std::strcmp(argv[1], "kharis");
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(dry ? "Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json" : "Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank; TerrainModel t(p);
    const char* world = dry ? "kharis" : "arden"; auto wild = std::make_shared<NatureMap>(); if (!wild->load(std::string("Content/Terrain/Stamps/") + world + "/" + natureFile(world))) { std::printf("NO NATURAL COUNTRY\n"); return 1; } t.setNature(wild, dry ? kharisNature() : ardenNature());
    const int top = levelForEdgeLength(t.radiusM(), 19.0); std::mt19937_64 r(5); std::normal_distribution<double> g;
    struct Row { double fine, coarse, slope; }; std::vector<Row> rows; double worst[6] = {};
    const bool here = argc > 3; const double k0 = std::acos(-1.0) / 180.0, la = here ? std::atof(argv[2]) * k0 : 0, lo = here ? std::atof(argv[3]) * k0 : 0; const Vec3d mid(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    while (rows.size() < 1500) { const Vec3d d = normalized(here ? mid + Vec3d(g(r), g(r), g(r)) * (1500. / t.radiusM()) : Vec3d(g(r), g(r), g(r))); const auto s = t.sampleAt(d, 0.); if (s.underWater()) { continue; } const double sl = t.slopeDegAt(d); double h[6]; bool ok = true;
        for (int k = 0; k < 6; ++k) { const NodeId n = nodeContaining(d, top - k); ChunkMesh m; buildChunkMesh(t, n, strataLandscape(t, n), m); ok = under(m, d, t.radiusM(), h[k]) && ok; } if (ok) { rows.push_back({h[0] - s.heightM, h[1] - h[0], sl}); for (int k = 0; k < 6; ++k) { worst[k] = std::max(worst[k], std::fabs(h[k] - h[0])); }  } }
    std::printf("natural country %s; finest level %d, edge %.1f m\n", t.nature() ? "loaded" : "MISSING", top, nodeEdgeLengthM(nodeContaining(Vec3d(1, 0, 0), top), t.radiusM()));
    const double edge[] = {0, 8, 20, 35, 90};
    for (int b = 0; b < 4; ++b) { std::vector<double> f, c; for (const auto& q : rows) { if (q.slope >= edge[b] && q.slope < edge[b + 1]) { f.push_back(std::fabs(q.fine)); c.push_back(std::fabs(q.coarse)); } } if (f.empty()) { continue; } std::sort(f.begin(), f.end()); std::sort(c.begin(), c.end());
        const auto at = [](const std::vector<double>& v, double s) { return v[size_t(s * (v.size() - 1))]; };
        std::printf("slope %2.0f-%2.0f, %4zu places: finest mesh from function: middle %.3f, 99 in 100 %.3f, most %.2f m; next coarser from finest: %.3f, %.3f, %.2f m\n", edge[b], edge[b + 1], f.size(), at(f, .5), at(f, .99), f.back(), at(c, .5), at(c, .99), c.back()); }
    std::printf("most from the finest mesh, 1 to 5 levels coarser: %.2f %.2f %.2f %.2f %.2f m\n", worst[1], worst[2], worst[3], worst[4], worst[5]);
}
