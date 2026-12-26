// On what do the pieces of a desert wall stand? rows_on_sand lat lon reach_m [greatDunes]: for each piece the ground's rock and sand, its slope, and the depth of sand (Kharis)
#include "PlanetCrags.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 4) { return 1; }
    TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/" + std::string(natureFile("kharis")))) { return 1; }
    NatureParams q; natureOf("kharis", q); if (argc > 4) { q.greatDunes = std::atof(argv[4]); q.stoneHerds = 1.0; } t.setNature(map, q);
    const double k = kPi / 180, lat = std::atof(argv[1]) * k, lon = std::atof(argv[2]) * k, reach = std::atof(argv[3]); const Vec3d at(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat));
    for (const bool great : {false, true}) {
        std::vector<NodeId> nodes; nodesWithinRange(at, p.radiusM, levelForEdgeLength(p.radiusM, great ? kGreatCragNodeM : 128.0), reach, nodes); std::vector<CragPiece> all; for (const NodeId& n : nodes) { scatterCrags(t, n, all, great); }
        int sandy[5] = {}, rocky[5] = {}; double lean = 0; int shown = 0;
        for (const CragPiece& c : all) {
            const Vec3d d = normalized(c.position); const TerrainSample s = t.sampleAt(d, 2.0); const double slope = t.slopeDegAt(d, 8.0); const SurfaceColour u = surfaceColourAt(t, d, s, slope, 2.0);
            ++sandy[static_cast<int>(clampd(u.sand * 5, 0, 4))]; ++rocky[static_cast<int>(clampd(u.rock * 5, 0, 4))]; lean += slope; if (shown++ % (great ? 230 : 700) == 0) { std::printf("  slope %.0f rock %.2f sand %.2f sandM %.1f left %.1f lat %.4f lon %.4f\n", slope, u.rock, u.sand, t.natureAt(d, 0.0).sandM, t.natureAt(d, 0.0).sandM * (1 - t.landformAt(d, 4.0).aside), std::asin(d.z) / k, std::atan2(d.y, d.x) / k); }
        }
        std::printf("%s: %zu pieces, mean slope %.0f; by share of sand %d %d %d %d %d, of rock %d %d %d %d %d\n", great ? "great" : "small", all.size(), lean / std::max<size_t>(1, all.size()), sandy[0], sandy[1], sandy[2], sandy[3], sandy[4], rocky[0], rocky[1], rocky[2], rocky[3], rocky[4]);
    }
}
