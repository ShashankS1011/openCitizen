// Two bakes of Arden compared on a grid round one place: bake_near <old.pnat> <new.pnat> <x> <y> <z> <reach m> <step m>. How much land and water moved, by distance.
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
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
    if (argc < 8) { return 2; }
    const std::string root = "Content/Terrain/Stamps/arden/";
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); if (!bank->loadManifest(root + "arden_stamps_manifest.json")) { return 1; } p.stampBank = bank;
    TerrainModel a(p), b(p); const Vec3d was = normalized(Vec3d(std::atof(argv[3]), std::atof(argv[4]), std::atof(argv[5]))), up = a.carried(was);
    // (As the game does it: the place first, then the new country, which keeps clear of it.)
    for (TerrainModel* t : {&a, &b}) { t->addSite(up, 1800.0, 600.0); auto map = std::make_shared<NatureMap>(); if (!map->load(argv[t == &a ? 1 : 2])) { std::puts("no map"); return 1; } t->setNature(map, ardenNature()); }
    const double r = p.radiusM, reach = std::atof(argv[6]), step = std::atof(argv[7]); const Vec3d e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e);
    struct Ring { int asked = 0, moved = 0, wet = 0; double most = 0; }; std::vector<Ring> rings(static_cast<size_t>(reach / 1000.) + 2);
    for (double x = -reach; x <= reach; x += step) { for (double y = -reach; y <= reach; y += step) { const double q = std::hypot(x, y); if (q > reach) { continue; }
        const Vec3d d = normalized(up + e * (x / r) + n * (y / r)); const TerrainSample s = a.sampleAt(d), z = b.sampleAt(d); Ring& o = rings[static_cast<size_t>(q / 1000.)]; const double off = std::fabs(s.heightM - z.heightM);
        ++o.asked; o.moved += off > .001; o.most = std::max(o.most, off); o.wet += s.underWater() != z.underWater(); } }
    std::printf("radius %.0f km\n", r / 1000.); for (size_t k = 0; k < rings.size(); ++k) { if (rings[k].asked) { std::printf("%2d-%2d km: %6d points, %6d moved, at most %.3f m, %d between wet and dry\n", static_cast<int>(k), static_cast<int>(k) + 1, rings[k].asked, rings[k].moved, rings[k].most, rings[k].wet); } }
}
