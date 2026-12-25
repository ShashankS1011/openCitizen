// Which term makes a world's land steep: steep_terms <arden|kharis> [points]. Shares of the land by slope over 2 m, 200 m and 2 km, as it is and with one term at a time left out.
// Build it for both sizes (-DSPACE_FULL_SIZE_WORLDS=0/1) to see what grew with the radius.
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const std::string world = argc > 1 ? argv[1] : "arden"; const int most = argc > 2 ? std::atoi(argv[2]) : 6000; const bool dry = world == "kharis";
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + world + "/" + natureFile(world))) { std::printf("no land for %s\n", world.c_str()); return 1; }
    const std::pair<const char*, std::function<void(NatureParams&)>> cases[] = {{"as it is", [](NatureParams&) {}}, {"no gullies", [](NatureParams& q) { q.gullyDepth = 0; }}, {"no crests", [](NatureParams& q) { q.crestM = 0; }},
        {"no gorges", [](NatureParams& q) { q.gorges = 0; }}, {"no strata", [](NatureParams& q) { q.strata = 0; }}, {"no hills", [](NatureParams& q) { q.hills = 0; }}, {"no draws", [](NatureParams& q) { q.draws = 0; }}};
    std::vector<Vec3d> at;
    for (const auto& [name, change] : cases) {
        TerrainModel land(p); NatureParams q; natureOf(world, q); change(q); land.setNature(map, q); const double r = land.radiusM();
        if (at.empty()) {
            unsigned long long seed = 5; const auto draw = [&] { seed = seed * 6364136223846793005ull + 1442695040888963407ull; return double(seed >> 11) / 9007199254740992.; };
            while (int(at.size()) < most) { const double z = 2 * draw() - 1, a = 2 * kPi * draw(), c = std::sqrt(1 - z * z); const Vec3d d(c * std::cos(a), c * std::sin(a), z); if (dry || land.heightAt(d) > 5) { at.push_back(d); } }
        }
        std::printf("%-11s", name); double high = 0; std::vector<double> hs;
        for (const double span : {2., 200., 2000.}) {
            double by[4] = {};
            for (const Vec3d& d : at) {
                const Vec3d side = normalized(cross(std::fabs(d.z) < .9 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), d)), on = cross(d, side); const double e = .5 * span / r;
                const double x = land.heightAt(normalized(d + side * e)) - land.heightAt(normalized(d - side * e)), y = land.heightAt(normalized(d + on * e)) - land.heightAt(normalized(d - on * e));
                const double g = std::atan(std::hypot(x, y) / span) * 180. / kPi; ++by[g < 5 ? 0 : g < 20 ? 1 : g < 40 ? 2 : 3]; if (span == 2.) { hs.push_back(land.heightAt(d)); high += hs.back(); }
            }
            std::printf(" | %4.0f m: <5 %.3f  5-20 %.3f  20-40 %.3f  >40 %.3f", span, by[0] / most, by[1] / most, by[2] / most, by[3] / most);
        }
        std::sort(hs.begin(), hs.end()); std::printf(" | height mean %.0f half %.0f tenth %.0f\n", high / most, hs[hs.size() / 2], hs[hs.size() * 9 / 10]); std::fflush(stdout);
    }
}
