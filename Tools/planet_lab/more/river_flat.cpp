// How much river there is by width and fall: river_flat arden|kharis.
#include "PlanetHydrology.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include <cmath>
#include <cstdio>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    const std::string w = argc > 1 ? argv[1] : "arden"; const double r = w == "arden" ? kArdenRadiusM : kKharisGroundM;
    NatureMap map; if (!map.load("Content/Terrain/Stamps/" + w + "/" + natureFile(w.c_str()))) { return 1; }
    const double wide[] = {1, 2, 4, 8, 16, 32, 1e9}, fall[] = {.0008, .002, .005, .015, 1e9}; double km[7][5] = {}; size_t n = 0;
    for (const RiverReach& q : map.reaches()) { ++n;
        const Vec3d a(q.a[0], q.a[1], q.a[2]), b(q.b[0], q.b[1], q.b[2]); const double l = length(a - b) * r, h = 0.5 * (q.halfWidthA + q.halfWidthB), g = (q.waterA - q.waterB) / std::max(l, 1.0);
        int i = 0, j = 0; while (h > wide[i]) { ++i; } while (g > fall[j]) { ++j; } km[i][j] += l / 1000; }
    std::printf("%zu reaches\nhalf width under | km by fall under .0008 .002 .005 .015 more\n", n);
    for (int i = 0; i < 7; ++i) { std::printf("%8.0f |", std::min(wide[i], 999.0)); for (double k : km[i]) { std::printf(" %8.0f", k); } std::printf("\n"); }
}
