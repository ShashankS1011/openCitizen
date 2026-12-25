// drawn_cost: what one finest patch costs whole, as heights alone, and how much of the turf needs it (share of plants whose plain height lies more than 3 cm off the drawn ground).
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <memory>
#include <string>
using namespace planet;
int main() {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); const std::string home = "Content/Terrain/Stamps/arden/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + "arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile("arden")))) { return 1; }
    TerrainModel t(p); t.setNature(map, ardenNature()); const double r = p.radiusM, deg = kPi / 180; const int finest = levelForEdgeLength(r, 19.0);
    const auto now = [] { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
    struct K { const char* name; double lat, lon; } kinds[] = {{"meadow", 45.9995, 76.6305}, {"pasture", 31.8255, 77.7485}, {"steppe", 31.89, -141.42}};
    for (const K& k : kinds) {
        double whole = 0, bare = 0, sum = 0; int off = 0, all = 0, wave1 = 0; int marks[5]{}, hits[5]{};
        for (int q = 0; q < 24; ++q) {
            const double la = k.lat * deg + (q % 5 - 2) * 41.0 / r, lo = k.lon * deg + (q / 5 - 2) * 41.0 / r / std::cos(k.lat * deg);
            const Vec3d d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)); const NodeId node = nodeContaining(d, finest); const NodeBounds b = nodeBounds(node);
            ChunkMeshParams a; a.resolution = 32; a.skirts = false; ChunkMesh m; double at = now(); buildChunkMesh(t, node, a, m); whole += now() - at; at = now();
            for (int j = 0; j <= 32; ++j) { for (int i = 0; i <= 32; ++i) { sum += t.sampleAt(faceUvToDirection(node.face, b.u0 + b.size * i / 32., b.v0 + b.size * j / 32.), 2.0 * nodeEdgeLengthM(node, r) / 32.).heightM; } } bare += now() - at;
            for (int j = 0; j < 20; ++j) { for (int i = 0; i < 20; ++i) { const Vec3d x = faceUvToDirection(node.face, b.u0 + b.size * (i + .5) / 20., b.v0 + b.size * (j + .5) / 20.); const bool far = std::fabs(t.sampleAt(x).heightM - drawnGroundAt(t, x).heightM) > .04; off += far; ++all;
                const Landform f = t.landformAt(x, 2.0); const double broken = std::max({f.scar, f.cut, 0.9 * f.brook}); for (int c = 0; c < 5; ++c) { const bool mark = broken > .05 * (1 << c); marks[c] += mark; hits[c] += mark && far; } } }
        }
        std::printf("%-8s patch whole %.2f ms, bare heights %.2f ms; %.1f %% of the ground more than 4 cm off;", k.name, whole / 24, bare / 24, 100. * off / all);
        for (int c = 0; c < 5; ++c) { std::printf("  broken > %.2f: %.0f %% of ground, %.0f %% of those off", .05 * (1 << c), 100. * marks[c] / all, 100. * hits[c] / std::max(1, off)); } std::printf("%s\n", sum + wave1 == 0.5 ? " " : "");
    }
}
