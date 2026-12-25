// The pieces of river that the map lays about a place, and the river that is made of them: river_near lat lon [reach m] (Arden)
#include "PlanetHydrology.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 3) { return 1; }
    const double k = std::acos(-1.0) / 180.0, la = std::atof(argv[1]) * k, lo = std::atof(argv[2]) * k, reach = argc > 3 ? std::atof(argv[3]) : 900.0; const Vec3d d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    NatureMap map; if (!map.load("Content/Terrain/Stamps/arden/arden.pnat")) { return 1; }
    HydrologyParams p; p.radiusM = kArdenRadiusM; p.seed = 42; p.cellsPerFace = 1005; p.naturalCellM = map.cellM(); const Vec3d b = natureBend(d, p.radiusM, p.naturalCellM, 42); const double r = p.radiusM;
    const Vec3d e = normalized(cross(Vec3d(0, 0, 1), b)), n = cross(b, e);
    for (const RiverReach& q : map.reaches()) { const Vec3d x(static_cast<double>(q.a[0]), static_cast<double>(q.a[1]), static_cast<double>(q.a[2])), y(static_cast<double>(q.b[0]), static_cast<double>(q.b[1]), static_cast<double>(q.b[2]));
        if (length(x - b) * r > reach && length(y - b) * r > reach) { continue; }
        std::printf("(%6.0f %6.0f) -> (%6.0f %6.0f)  water %.2f -> %.2f  half %.2f -> %.2f\n", dot(x - b, e) * r, dot(x - b, n) * r, dot(y - b, e) * r, dot(y - b, n) * r, static_cast<double>(q.waterA), static_cast<double>(q.waterB), static_cast<double>(q.halfWidthA), static_cast<double>(q.halfWidthB)); }
    Hydrology h; for (int s = 0; s < 2; ++s) { p.squareCourse = s == 1; h.configure(p); h.restore(map.reaches()); std::printf("%s\n", s ? "cornered" : "rounded");
        for (int i = -4; i <= 4; ++i) { const RiverSample w = h.riverAtBent(normalized(b + e * (i * 2.0 / r)), normalized(b + e * (i * 2.0 / r))); std::printf("%4d m: middle %.1f half %.2f water %.1f floor %.1f\n", i * 2, w.distanceM, w.halfWidthM, w.waterHeightM, w.floorM); } }
}
