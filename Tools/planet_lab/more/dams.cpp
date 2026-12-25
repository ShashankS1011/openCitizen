// Does anything lie across a river? dams lat lon heading out_m [cell]: walks every river found in a fan ahead along its middle and names the places whose bed stands over the water.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 5) { return 1; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; } NatureParams q = ardenNature(); if (std::getenv("NOGORGE")) { q.gorges = 0; } t.setNature(map, q);
    const double k = kPi / 180, lat = std::atof(argv[1]) * k, lon = std::atof(argv[2]) * k, head = std::atof(argv[3]) * k, out = std::atof(argv[4]), fine = argc > 5 ? 2 * std::atof(argv[5]) : 0.0;
    const Vec3d up(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e), f = n * std::cos(head) + e * std::sin(head), s = e * std::cos(head) - n * std::sin(head);
    int wet = 0, dams = 0;
    for (double y = 100; y < out; y += 5) {
        double best = 1e9, at = 0; for (double x = -0.6 * y - 100; x < 0.6 * y + 100; x += 4) { const TerrainSample w = t.sampleAt(normalized(up + (f * y + s * x) * (1 / p.radiusM)), fine); if (w.riverHalfM > 4 && w.riverMiddleM < best) { best = w.riverMiddleM; at = x; } }
        if (best > 6) { continue; }
        const Vec3d d = normalized(up + (f * y + s * at) * (1 / p.radiusM)); const TerrainSample w = t.sampleAt(d, fine);
        if (w.waterHeightM > w.heightM) { ++wet; continue; }
        ++dams; std::printf("dam at %5.0f m ahead, %5.0f aside: bed %.1f, water %.1f, half width %.1f, off middle %.1f, rock %.2f  lat %.5f lon %.5f\n", y, at, w.heightM, w.waterHeightM, w.riverHalfM, w.riverMiddleM, static_cast<double>(w.strataMask), std::asin(d.z) / k, std::atan2(d.y, d.x) / k);
    }
    std::printf("wet %d, dams %d\n", wet, dams);
}
