// What one patch costs beyond its mesh: patch_cost arden|kharis [edge m] [places]. Vertex by vertex as the game asks (BuildPatch): grass, tone, and the carved wall.
#include "PlanetChunkMesh.h"
#include "PlanetCliff.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    const std::string w = argc > 1 ? argv[1] : "arden", root = "Content/Terrain/Stamps/" + w + "/"; const bool dry = w == "kharis"; const double edge = argc > 2 ? std::atof(argv[2]) : 600.; const int many = argc > 3 ? std::atoi(argv[3]) : 12;
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + w + "_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(w))) { return 1; } NatureParams q; natureOf(w, q); if (dry) { q.rockWalls = 1.0; }
    const auto now = [] { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
    for (const bool plain : {true, false}) {
        TerrainModel t(p); NatureParams use = q; if (!plain) { use.plains = use.flats = 0.; } t.setNature(map, use);
        double mesh = 0, form = 0, grass = 0, mix = 0, tone = 0, wall = 0; int done = 0, walls = 0; volatile double sink = 0;
        for (int k = 0; done < many && k < 4000; ++k) {
            const double z = 1 - 2 * (k + .5) / 400., a = k * 2.399963, fl = std::sqrt(std::max(0., 1 - z * z)); if (k >= 400) { break; } const Vec3d d(fl * std::cos(a), fl * std::sin(a), z);
            if (t.heightAt(d) < 5.) { continue; } ++done;
            const NodeId node = nodeContaining(d, levelForEdgeLength(p.radiusM, edge)); ChunkMeshParams mp; mp.resolution = 128; ChunkMesh m;
            double from = now(); buildChunkMesh(t, node, mp, m); mesh += now() - from; const double fine = m.cellSizeM > 4. ? m.cellSizeM : 0.;
            const auto each = [&](auto&& ask) { const double at = now(); for (size_t v = 0; v < m.positions.size(); ++v) { const Vec3d dir = normalized(m.origin + toDouble(m.positions[v])); TerrainSample s; s.heightM = m.heights[v]; s.waterHeightM = m.waters[v]; m.masks[v].applyToGround(s);
                const double slope = std::acos(clampd(dot(toDouble(m.normals[v]), dir), -1., 1.)) * 57.29578; sink = sink + ask(dir, s, slope); } return now() - at; };
            form += each([&](const Vec3d& dir, const TerrainSample&, double) { return t.landformAt(dir, std::max(2.0, fine)).swale; });
            grass += each([&](const Vec3d& dir, const TerrainSample& s, double slope) { return meadowSiteAt(t, nullptr, dir, s, slope, fine).density; });
            mix += each([&](const Vec3d& dir, const TerrainSample& s, double slope) { return groundMixAt(t, dir, s, slope, fine).forest; });
            tone += each([&](const Vec3d& dir, const TerrainSample& s, double) { return canopyToneAt(t, dir, s.heightM); });
            CliffSkin skin; from = now(); buildCliffSkin(t, node, m, skin); wall += now() - from; walls += !skin.indices.empty();
        }
        std::printf("%s, patches of %.0f m, %s: mesh %.0f ms | landform %.0f | grass %.0f | mix %.0f | tone %.0f | wall %.0f (%d of %d have one)\n", w.c_str(), edge, plain ? "plains as they are" : "without plains", mesh / done, form / done, grass / done, mix / done, tone / done, wall / done, walls, done);
    }
}
