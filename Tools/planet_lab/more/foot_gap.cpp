// foot_gap [places a kind]: how far the ground that a foot, a crate or a tuft asks for (sampleAt) lies from the triangle that is drawn and stood on, and how
// far the finest patch lies from the next coarser one that stands there before it. In centimetres, on meadow, pasture, steppe and on places taken by lot.
#include "PlanetChunkMesh.h"
#include "PlanetScatter.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const int many = argc > 1 ? std::atoi(argv[1]) : 24;
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    const std::string home = "Content/Terrain/Stamps/arden/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + "arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile("arden")))) { return 1; }
    const double deg = 3.14159265358979 / 180, r = p.radiusM;
    struct Kind { const char* name; double lat, lon; } kinds[] = {{"meadow", 45.9995, 76.6305}, {"pasture", 31.8255, 77.7485}, {"steppe", 31.89, -141.42}, {"anywhere", 0, 0}};
    const int finest = levelForEdgeLength(r, 19.0);
    uint64_t state = 77; const auto lot = [&] { state = state * 6364136223846793005ull + 1442695040888963407ull; return static_cast<double>(state >> 11) / 9007199254740992.0; };
    for (const Kind& kind : kinds) for (const bool now : {false, true}) {
        TerrainModel t(p); NatureParams n = ardenNature(); if (!now) { n.draws = 0.0; } t.setNature(map, n); state = 77;
        std::vector<double> foot, next, rough; int tried = 0;
        for (int k = 0; k < many && tried < 4000; ++tried) {
            Vec3d d;
            if (kind.lat == 0.0) { const double z = 1 - 2 * lot(), a = 6.2831853 * lot(), f = std::sqrt(1 - z * z); d = Vec3d(f * std::cos(a), f * std::sin(a), z); if (t.heightAt(d) < 5.0) { continue; } }
            else { const double la = kind.lat * deg + (lot() - 0.5) * 600.0 / r, lo = kind.lon * deg + (lot() - 0.5) * 600.0 / r / std::cos(kind.lat * deg); d = Vec3d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)); }
            ++k;
            NodeId fine = nodeContaining(d, finest), wide = nodeContaining(d, finest - 1); ChunkMeshParams a, b; a.resolution = landscapeResolution(t, fine); b.resolution = landscapeResolution(t, wide);
            ChunkMesh m, w; buildChunkMesh(t, fine, a, m); buildChunkMesh(t, wide, b, w);
            const auto drawn = [&](const ChunkMesh& c, uint32_t tri, double x, double y) { const auto at = [&](uint32_t q) { return c.origin + toDouble(c.positions[c.indices[tri * 3 + q]]); };
                return at(0) * (1 - x - y) + at(1) * x + at(2) * y; };
            for (int q = 0; q < 400; ++q) {
                const uint32_t tri = static_cast<uint32_t>(lot() * (m.surfaceIndexCount / 3)); double x = lot(), y = lot(); if (x + y > 1) { x = 1 - x; y = 1 - y; }
                const Vec3d on = drawn(m, tri, x, y), way = normalized(on); foot.push_back(std::fabs(length(on) - r - t.sampleAt(way).heightM) * 100);
            }
            for (int q = 0; q < 200; ++q) {
                const uint32_t tri = static_cast<uint32_t>(lot() * (w.surfaceIndexCount / 3)); double x = lot(), y = lot(); if (x + y > 1) { x = 1 - x; y = 1 - y; }
                const Vec3d on = drawn(w, tri, x, y), way = normalized(on); next.push_back(std::fabs(length(on) - r - t.sampleAt(way).heightM) * 100);
            }
        }
        const auto say = [](const char* what, std::vector<double>& v) { std::sort(v.begin(), v.end()); const auto at = [&](double q) { return v[static_cast<size_t>(q * static_cast<double>(v.size() - 1))]; };
            std::printf(" %s half %.1f  95%% %.1f  99%% %.1f  most %.1f cm |", what, at(.5), at(.95), at(.99), at(1)); };
        std::printf("%-9s %s:", kind.name, now ? "new" : "old"); say("finest patch", foot); say("the next", next); std::printf("\n");
    }
}
