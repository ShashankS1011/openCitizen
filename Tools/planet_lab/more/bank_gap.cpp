// bank_gap: tufts and low plants that hang or are buried beside small streams: the height they are planted at against the triangle drawn there, in centimetres.
// Along streams of meadow, pasture and steppe (a kilometre round each camera), those within 2.5 m of a bed.
#include "PlanetChunkMesh.h"
#include "PlanetMeadow.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <map>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main() {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); const std::string home = "Content/Terrain/Stamps/arden/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + "arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile("arden")))) { return 1; }
    TerrainModel t(p); t.setNature(map, ardenNature()); const double r = p.radiusM, deg = kPi / 180; const int finest = levelForEdgeLength(r, 19.0);
    struct K { const char* name; double lat, lon; } kinds[] = {{"meadow", 45.9995, 76.6305}, {"pasture", 31.8255, 77.7485}, {"steppe", 31.89, -141.42}};
    for (const K& k : kinds) {
        const Vec3d c(std::cos(k.lat * deg) * std::cos(k.lon * deg), std::cos(k.lat * deg) * std::sin(k.lon * deg), std::sin(k.lat * deg)), e = normalized(cross(Vec3d(0, 0, 1), c)), n = cross(c, e);
        std::vector<NodeId> nodes; for (int j = -40; j <= 40; ++j) { for (int i = -40; i <= 40; ++i) { const Vec3d d = normalized(c * r + e * (i * 12.5) + n * (j * 12.5)); if (t.landformAt(d, 2.0).cut > 0.5) { const NodeId q = nodeContaining(d, finest); if (std::find(nodes.begin(), nodes.end(), q) == nodes.end()) { nodes.push_back(q); } } } }
        if (nodes.size() > 24) { nodes.resize(24); }
        std::vector<double> off;
        for (const NodeId& node : nodes) {
            ChunkMeshParams a; a.resolution = landscapeResolution(t, node); ChunkMesh m; buildChunkMesh(t, node, a, m);
            for (int kind = 0; kind < static_cast<int>(MeadowPlant::Count); ++kind) {
                const MeadowPlant plant = static_cast<MeadowPlant>(kind); const int level = levelForEdgeLength(r, habitOf(plant).nodeEdgeM); NodeId up = level <= finest ? nodeContaining(nodeCenterDirection(node), level) : node;
                std::vector<ScatterInstance> all; scatterMeadow(t, up, plant, all);
                for (const ScatterInstance& s : all) { const Vec3d d = normalized(s.position); if (!(nodeContaining(d, finest) == node)) { continue; } const Landform f = t.landformAt(d, 2.0); if (f.cut <= 0.0 && f.brook < 0.6) { continue; }
                    for (size_t q = 0; q + 2 < m.surfaceIndexCount; q += 3) { const auto at = [&](size_t w) { return m.origin + toDouble(m.positions[m.indices[q + w]]); }; const Vec3d A = at(0), B = at(1), C = at(2), N = cross(B - A, C - A); const double under = dot(N, d); if (std::fabs(under) < 1e-12) { continue; }
                        const double far = dot(N, A) / under; const Vec3d x = d * far; const double u = dot(cross(B - A, x - A), N), v = dot(cross(C - B, x - B), N), w = dot(cross(A - C, x - C), N); if (u < 0 || v < 0 || w < 0) { continue; } off.push_back((length(s.position) - far) * 100); break; } }
            }
        }
        std::sort(off.begin(), off.end()); if (off.empty()) { std::printf("%-8s no plants beside %zu patches with a stream\n", k.name, nodes.size()); continue; }
        const auto at = [&](double q) { return off[static_cast<size_t>(q * double(off.size() - 1))]; };
        std::printf("%-8s %5zu plants on %zu patches: lowest %.1f  hundredth %.1f  half %.1f  99 of 100 %.1f  highest %.1f cm over the drawn ground\n", k.name, off.size(), nodes.size(), at(0), at(.01), at(.5), at(.99), at(1));
    }
}
