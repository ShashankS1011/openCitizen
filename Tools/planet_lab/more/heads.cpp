// Where rivers begin at some width: out of a lake, or cut off in the open? Lists the broadest of the second kind.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <set>
#include <string>
using namespace planet;
int main() {
    NatureMap map; if (!map.load(std::string("Content/Terrain/Stamps/arden/") + natureFile("arden"))) { return 1; }
    const auto key = [](const float* a) { return std::array<long, 3>{std::lround(double(a[0]) * 4e6), std::lround(double(a[1]) * 4e6), std::lround(double(a[2]) * 4e6)}; };
    std::set<std::array<long, 3>> fed; for (const auto& r : map.reaches()) { fed.insert(key(r.b)); }
    struct Head { double wide, lat, lon, lake, water; }; std::vector<Head> open; int lakes = 0, near = 0; double run = 0;
    for (const auto& r : map.reaches()) { const Vec3d a = normalized(Vec3d(double(r.a[0]), double(r.a[1]), double(r.a[2]))), b = normalized(Vec3d(double(r.b[0]), double(r.b[1]), double(r.b[2]))); run += length(a - b) * kArdenRadiusM; if (fed.count(key(r.a)) || r.halfWidthA < 1.2f) { continue; }
        double lake = -1e9; const Vec3d e = normalized(cross(Vec3d(0, 0, 1), a)), n = cross(a, e); for (int k = 0; k < 48; ++k) { const double w = k * 2.4, d = 25. * k; lake = std::max(lake, map.lakeAt(normalized(a + (e * std::sin(w) + n * std::cos(w)) * (d / kArdenRadiusM)))); }
        if (lake > -1e5) { ++lakes; if (std::fabs(lake - double(r.waterA)) < 3) { ++near; } } else { open.push_back({double(r.halfWidthA), std::asin(a.z) * 57.29578, std::atan2(a.y, a.x) * 57.29578, lake, double(r.waterA)}); } }
    std::sort(open.begin(), open.end(), [](const Head& p, const Head& q) { return p.wide > q.wide; });
    std::printf("reach %.0f m on average; heads wider than 1.2 m to a side: %d at a lake (%d at its level), %zu in the open\n", run / double(map.reaches().size()), lakes, near, open.size());
    for (size_t i = 0; i < open.size() && i < 12; ++i) { std::printf("  half width %.1f m at lat %.4f lon %.4f water %.1f\n", open[i].wide, open[i].lat, open[i].lon, open[i].water); }
    double best = 1e9; for (const auto& r : map.reaches()) { const double la = std::asin(double(r.a[2])) * 57.29578, lo = std::atan2(double(r.a[1]), double(r.a[0])) * 57.29578; if (fed.count(key(r.a)) || std::hypot(la - 28.75, lo - 100.72) > .25) { continue; } best = std::min(best, 1.); std::printf("  near the view: head half width %.2f -> %.2f at %.4f %.4f\n", double(r.halfWidthA), double(r.halfWidthB), la, lo); }
}
