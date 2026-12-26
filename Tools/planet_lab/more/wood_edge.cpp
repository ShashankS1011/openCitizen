// Where one walks out of the grass into a wood: open for 40 m, closed from 80 m on, level all the way.
//   FULL=1 more/run.sh wood_edge <lat> <lon> [reach km] [snow 0|1]     the best eight about that place: latitude, longitude, heading, cover near and far, slope, warmth
//   more/run.sh wood_edge at <lat> <lon> <heading>                     the same figures of one place
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetScatter.h"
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
namespace {
constexpr double kDeg = 3.14159265358979 / 180.0;
Vec3d dirOf(double lat, double lon) { return {std::cos(lat * kDeg) * std::cos(lon * kDeg), std::cos(lat * kDeg) * std::sin(lon * kDeg), std::sin(lat * kDeg)}; }
struct Edge { double open = 0.0, wood = 0.0, steep = 0.0, warm = 0.0, wet = 0.0; double score() const { return wood - 1.5 * open - 0.06 * std::max(0.0, steep - 3.0) - 0.03 * std::fabs(warm) - 5.0 * wet; } };
Edge edgeAt(const TerrainModel& t, const Vec3d& up, double heading, double warmM) {
    const double r = t.radiusM(), a = heading * kDeg; const Vec3d e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e); Edge out; int o = 0, w = 0;
    for (const double s : {-30.0, 0.0, 20.0, 40.0, 80.0, 110.0, 150.0, 220.0}) {
        const Vec3d d = normalized(up * std::cos(s / r) + (n * std::cos(a) + e * std::sin(a)) * std::sin(s / r)); const TerrainSample q = t.sampleAt(d, 2.0); const double slope = t.slopeDegAt(d, 6.0), cover = forestCoverAt(t, d, q, slope);
        if (q.underWater()) { out.wet += 1.0; }
        out.steep = std::max(out.steep, slope); if (s < 50.0) { out.open += cover; ++o; } else { out.wood += cover; ++w; }
        if (s == 0.0) { out.warm = t.climateAt(d, q.heightM).temperatureC - warmM; }
    }
    out.open /= o; out.wood /= w; return out;
}
} // namespace
int main(int argc, char** argv) {
    const std::string root = "Content/Terrain/Stamps/arden/"; TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); NatureParams q; if (!map->load(root + std::string(natureFile("arden"))) || !natureOf("arden", q)) { return 1; } t.setNature(map, q);
    if (argc >= 5 && std::string(argv[1]) == "at") { const Edge e = edgeAt(t, dirOf(std::atof(argv[2]), std::atof(argv[3])), std::atof(argv[4]), 0.0); std::printf("open %.2f wood %.2f slope %.1f warmth %.1f wet %.0f\n", e.open, e.wood, e.steep, e.warm, e.wet); return 0; }
    if (argc < 3) { return 1; }
    const double reach = 1000.0 * (argc > 3 ? std::atof(argv[3]) : 60.0), warm = argc > 4 ? std::atof(argv[4]) : 10.0; const Vec3d was = dirOf(std::atof(argv[1]), std::atof(argv[2])), e0 = normalized(cross(Vec3d(0, 0, 1), was)), n0 = cross(was, e0);
    struct Hit { double score; Vec3d d; double heading; Edge e; }; std::vector<Hit> best;
    for (int k = 0; k < 60000; ++k) { const double s = reach * std::sqrt((k + 0.5) / 60000.0), a = k * 2.399963, h = 30.0 * static_cast<double>(mix64(static_cast<uint64_t>(k)) % 12);
        const Vec3d d = normalized(was + (n0 * std::cos(a) + e0 * std::sin(a)) * (s / t.radiusM())); if (t.siteAt(d) > 0.0) { continue; }
        const Edge e = edgeAt(t, d, h, warm); best.push_back({e.score(), d, h, e}); if (best.size() > 4000) { std::nth_element(best.begin(), best.begin() + 8, best.end(), [](const Hit& x, const Hit& y) { return x.score > y.score; }); best.resize(8); } }
    std::sort(best.begin(), best.end(), [](const Hit& x, const Hit& y) { return x.score > y.score; });
    for (size_t i = 0; i < 8 && i < best.size(); ++i) { const Hit& b = best[i]; std::printf("%.5f %.5f %.0f  score %.2f open %.2f wood %.2f slope %.1f warmer by %.1f\n", std::asin(b.d.z) / kDeg, std::atan2(b.d.y, b.d.x) / kDeg, b.heading, b.score, b.e.open, b.e.wood, b.e.steep, b.e.warm); }
}
