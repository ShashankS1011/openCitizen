// steps_at <world> <wave> <lat> <lon> [<lat> <lon> ...]: at each place the steepest metre round about, what stands there, and which of the big forms makes it.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 5) { return 2; }
    const bool dry = !std::strcmp(argv[1], "kharis");
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
    const std::string home = std::string("Content/Terrain/Stamps/") + argv[1] + "/"; auto bank = std::make_shared<StampBank>(); bank->loadManifest(home + argv[1] + "_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(home + std::string(natureFile(argv[1])))) { return 1; }
    const double r = p.radiusM, deg = 3.14159265358979 / 180, wave = std::atof(argv[2]);
    const char* names[] = {"all", "gorges", "hills", "outcrops", "strata", "terraces", "crest", "shores", "loops", "ledges", "erosion"};
    std::vector<std::unique_ptr<TerrainModel>> lands;
    for (int k = 0; k < 10; ++k) {
        NatureParams n = dry ? kharisNature() : ardenNature();
        double* off[] = {nullptr, &n.gorges, &n.hills, &n.outcrops, &n.strata, &n.terraces, &n.crestM, &n.shores, &n.riverLoops, &n.gorgeLedges}; if (off[k]) { *off[k] = 0; }
        lands.push_back(std::make_unique<TerrainModel>(p)); lands.back()->setNature(map, n);
    }
    const TerrainModel& t = *lands[0];
    for (int a = 3; a + 1 < argc; a += 2) {
        const double la = std::atof(argv[a]) * deg, lo = std::atof(argv[a + 1]) * deg;
        const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e0 = normalized(cross(Vec3d(0, 0, 1), c)), n0 = cross(c, e0);
        Vec3d best = c, way = n0; double most = 0;
        for (int h = 0; h < 8; ++h) {
            const double g = h * 22.5 * deg; const Vec3d w = n0 * std::cos(g) + e0 * std::sin(g);
            for (int i = -12; i < 12; ++i) { const Vec3d d0 = normalized(c * r + w * i), d1 = normalized(c * r + w * (i + 1)); const double q = std::fabs(t.heightAt(d1, wave) - t.heightAt(d0, wave)); if (q > most) { most = q; best = normalized(c * r + w * (i + 0.5)); way = w; } }
        }
        std::printf("== %s %s: %.1f m in one metre\n", argv[a], argv[a + 1], most);
        for (int i = -3; i < 3; ++i) {
            const Vec3d d = normalized(best * r + way * (i + 0.5)); const TerrainSample s = t.sampleAt(d, wave); const RiverSample q = t.riverAt(d);
            std::printf("  %5.1f m: %8.2f | floor %8.1f bank %8.1f off %7.1f half %5.1f level %8.1f found %d | lake %8.1f clear %.2f middle %8.1f wild %.3f\n", i + 0.5, s.heightM, std::max(q.floorM, -9999.0), std::max(q.bankM, -9999.0), std::min(q.distanceM, 9999.0), q.halfWidthM, q.waterHeightM, q.found, std::max(map->lakeAt(d), -9999.0), map->clearOfLakes(d), std::min(s.riverMiddleM, 9999.0), t.wildAt(d));
        }
        std::printf("  without:");
        for (size_t k = 0; k < lands.size(); ++k) { std::printf(" %s %.1f", names[k], std::fabs(lands[k]->heightAt(normalized(best * r + way * 0.5), wave) - lands[k]->heightAt(normalized(best * r - way * 0.5), wave))); }
        std::puts("");
    }
}
