// Open heath (and bracken) to look at: find_heath [places]: gentle land of Arden where nearly all is heather over sixty metres ahead, no wood near; best first.
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const int many = argc > 1 ? std::atoi(argv[1]) : 60000; const std::string root = "Content/Terrain/Stamps/arden/"; TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; } NatureParams q; natureOf("arden", q); t.setNature(map, q); static const ScatterLayer wood = forestLayer();
    struct Hit { double heath, fern, grass, trees, slope, lat, lon, head; }; std::vector<Hit> hits; double land = 0, open[4] = {};
    for (int k = 0; k < many; ++k) {
        const double z = 1 - 2 * (k + .5) / many, s = std::sqrt(1 - z * z), a = k * 2.399963; const Vec3d d(s * std::cos(a), s * std::sin(a), z); if (std::fabs(z) > .8 || t.wildAt(d) < 1) { continue; }
        const TerrainSample at = t.sampleAt(d); if (at.underWater()) { continue; } const double steep = t.slopeDegAt(d, 6.); const Flora f = wildFlora(t, d, at, steep, t.climateAt(d, at.heightM), t.natureAt(d, 0.).flow, 0.); if (scatterDensityAt(t, wood, d, at, steep) > .1) { continue; }
        land += 1; open[0] += f.heath; open[1] += f.bracken; open[2] += f.turf + f.straw + f.sedge; open[3] += f.scuff; if (f.heath < .8 || steep > 14) { continue; }
        const Vec3d east = normalized(cross({0., 0., 1.}, d)), north = cross(d, east);
        for (int h = 0; h < 8; ++h) { const Vec3d fw = north * std::cos(h * kPi / 4) + east * std::sin(h * kPi / 4), r = cross(fw, d); Hit x{0, 0, 0, 0, steep, std::asin(d.z) * 180 / kPi, std::atan2(d.y, d.x) * 180 / kPi, h * 45.}; int n = 0;
            for (int i = 1; i <= 8; ++i) { for (int j = -2; j <= 2; ++j) { const Vec3d e = normalized(d * p.radiusM + fw * (i * 9.) + r * (j * i * 2.2)); const TerrainSample b = t.sampleAt(e); const double sl = t.slopeDegAt(e, 6.); const Flora g = wildFlora(t, e, b, sl, t.climateAt(e, b.heightM), t.natureAt(e, 0.).flow, 0.); ++n; x.heath += g.heath; x.fern += g.bracken; x.grass += g.turf + g.straw + g.sedge; x.trees += scatterDensityAt(t, wood, e, b, sl); } }
            x.heath /= n; x.fern /= n; x.grass /= n; x.trees /= n; if (x.trees < .05) { hits.push_back(x); } } }
    std::sort(hits.begin(), hits.end(), [](const Hit& a, const Hit& b) { return a.heath > b.heath; });
    std::printf("open wild land: heath %.3f bracken %.3f grass %.3f bare %.3f of %.0f places\n", open[0] / land, open[1] / land, open[2] / land, open[3] / land, land);
    for (size_t i = 0; i < std::min<size_t>(12, hits.size()); ++i) { const Hit& x = hits[i]; std::printf("%.5f,%.5f,%.0f heath %.2f fern %.2f grass %.2f trees %.2f slope %.0f\n", x.lat, x.lon, x.head, x.heath, x.fern, x.grass, x.trees, x.slope); }
    return 0;
}
