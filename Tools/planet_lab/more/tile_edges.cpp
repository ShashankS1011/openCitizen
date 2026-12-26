// Tiles made exactly as the game makes them (mesh, then detail, then colours), over a square of land: how far the colours of two neighbours lie apart along
// their common edge, for two of one size, and for a tile beside one of twice its size.  tile_edges arden|kharis lat lon [edge of the square in m]
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetGrassTiles.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <map>
#include <set>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 4) { return 1; }
    const std::string name = argv[1]; const bool arden = name == "arden"; TerrainParams p = arden ? makeEarthlikeParams(kArdenRadiusM, 42) : makeDesertParams(kKharisGroundM, 73); const double span = argc > 4 ? std::atof(argv[4]) : 6000.;
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + name + "/" + natureFile(name))) { return 1; } t.setNature(map, arden ? ardenNature() : kharisNature());
    const double la = std::atof(argv[2]) * kPi / 180, lo = std::atof(argv[3]) * kPi / 180; const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), up)), no = cross(up, e);
    struct Made { ChunkCountry c; int picture = 0; }; std::map<uint64_t, Made> made; std::mutex mine;
    const std::vector<double> edges = {150., 300., 600., 1200., 2400., 4800.};
    std::vector<uint64_t> all; for (const double edge : edges) { const int level = levelForEdgeLength(p.radiusM, edge); std::set<uint64_t> keys; const double half = std::min(span / 2, 8 * edge); for (double x = -half; x <= half; x += edge / 2) { for (double y = -half; y <= half; y += edge / 2) { keys.insert(packNodeId(nodeContaining(normalized(up + e * (x / p.radiusM) + no * (y / p.radiusM)), level))); } } all.insert(all.end(), keys.begin(), keys.end()); }
    std::vector<std::thread> hands; size_t next = 0;
    for (int w = 0; w < 14; ++w) { hands.emplace_back([&] { for (;;) { size_t k; { std::lock_guard<std::mutex> hold(mine); if (next >= all.size()) { return; } k = next++; } const NodeId node = unpackNodeId(all[k]); ChunkMesh m; m.keepSamples = true; const ChunkMeshParams mp = strataLandscape(t, node); buildChunkMesh(t, node, mp, m); ChunkDetail d; d.keepGround = true;
        const int size = chunkDetailResolution(node, p.radiusM, mp); buildChunkDetail(t, node, size, d, &m, true); Made q; q.picture = size; buildChunkCountry(t, node, std::max(d.size / 2, 16), q.c, &m, &d); std::lock_guard<std::mutex> hold(mine); made[all[k]] = std::move(q); } }); }
    for (auto& h : hands) { h.join(); }
    // (The place v along the right edge of one, and the same place on the left edge of its neighbour.)
    const auto read = [](const ChunkCountry& c, double u, double v, int k) { const double x = u * (c.size - 1), y = v * (c.size - 1); const int i = std::min(int(x), c.size - 2), j = std::min(int(y), c.size - 2); const auto at = [&](int a, int b) { const double q = c.colour[4u * ((j + b) * c.size + i + a) + k] / 255.; return q * q; }; return (at(0, 0) * (1 - x + i) + at(1, 0) * (x - i)) * (1 - y + j) + (at(0, 1) * (1 - x + i) + at(1, 1) * (x - i)) * (y - j); };
    for (const double edge : edges) { const int level = levelForEdgeLength(p.radiusM, edge); for (const bool larger : {false, true}) { double sum = 0, worst = 0; int n = 0, bad = 0; NodeId worstAt{}; int pics[2] = {};
        for (const auto& [key, one] : made) { const NodeId a = unpackNodeId(key); if (a.level != level) { continue; } NodeId b = a; ++b.x; if (larger) { if (!(b.x & 1u) ) { b.x >>= 1; b.y >>= 1; --b.level; } else { continue; } } const auto it = made.find(packNodeId(b)); if (it == made.end()) { continue; }
            double apart = 0; for (int s = 0; s < 40; ++s) { const double v = (s + .5) / 40, v2 = larger ? .5 * (v + (a.y & 1u)) : v; for (int k = 0; k < 3; ++k) { const double x = read(one.c, 1, v, k), y = read(it->second.c, 0, v2, k); apart += std::fabs(x - y) / (.5 * (x + y) + 1e-6) / 120; } } sum += apart; ++n; bad += apart > .06; if (apart > worst) { worst = apart; worstAt = a; pics[0] = one.picture; pics[1] = it->second.picture; } }
        if (n) { std::printf("%s tiles of %.0f m beside %s: %d edges, colours apart by %.1f %% on average, %d of them more than 6 %%, worst %.0f %% (x %u y %u, pictures %d and %d)\n", name.c_str(), edge, larger ? "one twice as large" : "their like", n, 100 * sum / n, bad, 100 * worst, worstAt.x, worstAt.y, pics[0], pics[1]); } } }
}
