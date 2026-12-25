// On what the ledges of Kharis' open slopes stand: ledges lat lon [lat lon ...]: how many within 500 m, by the share of rock in the ground around them
#include "PlanetCrags.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <set>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/" + std::string(natureFile("kharis")))) { return 1; } const double k = kPi / 180, r = p.radiusM;
    const auto& forms = fieldForms(true);
    for (const bool herds : {false, true}) {
        NatureParams q = kharisNature(); q.greatDunes = 1.0; q.stoneHerds = herds ? 1.0 : 0.0; t.setNature(map, q);
        for (int a = 1; a + 1 < argc; a += 2) {
            const double la = std::atof(argv[a]) * k, lo = std::atof(argv[a + 1]) * k; const Vec3d at(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), at)), n = cross(at, e);
            std::set<uint64_t> done; std::vector<CragPiece> all; const double edge = fieldNodeEdgeM(FieldSize::Great); const int level = levelForEdgeLength(r, edge), m = int(1000 / (edge * .4)) + 2;
            for (int y = 0; y <= m; ++y) { for (int x = 0; x <= m; ++x) { const NodeId c = nodeContaining(normalized(at + (e * (double(x) / m - .5) + n * (double(y) / m - .5)) * (1000 / r)), level); if (done.insert(packNodeId(c)).second) { scatterFieldRocks(t, c, FieldSize::Great, all); } } }
            int ledges = 0, on[4] = {0, 0, 0, 0}, other = 0;
            for (const CragPiece& c : all) { if (forms[size_t(c.form)].kind != FieldRock::Ledge) { ++other; continue; } ++ledges; const Vec3d d = normalized(c.position); const TerrainSample s = t.sampleAt(d, 3.0); const double rock = surfaceColourAt(t, d, s, t.slopeDegAt(d, 6.0), 6.0).rock; ++on[rock < .15 ? 0 : rock < .3 ? 1 : rock < .45 ? 2 : 3]; }
            std::printf("%s %s, stone herds %s: %d ledges; share of rock under them below .15: %d, .15 to .3: %d, .3 to .45: %d, more: %d; other great rocks %d\n", argv[a], argv[a + 1], herds ? "on " : "off", ledges, on[0], on[1], on[2], on[3], other);
        }
    }
}
