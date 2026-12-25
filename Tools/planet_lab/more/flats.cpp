// How deep the sea is round a place, how open, and how its bed slopes: flats lat lon edge_m. Whether surf and wash have any business there.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 4) { return 1; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; } t.setNature(map, ardenNature());
    const double lat = std::atof(argv[1]) * kPi / 180, lon = std::atof(argv[2]) * kPi / 180, edge = std::atof(argv[3]);
    const Vec3d up(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e);
    std::vector<double> deeps, opens, slopes; const int N = 60;
    for (int j = N; j >= -N; --j) { for (int i = -N; i <= N; ++i) {
        const auto at = [&](double x, double y) { return normalized(up + (e * (i * edge / (2 * N) + x) + n * (j * edge / (2 * N) + y)) * (1.0 / p.radiusM)); };
        const Vec3d d = at(0, 0); const TerrainSample s = t.sampleAt(d, 2.0); const bool sea = s.heightM < 0.0 && s.waterHeightM < 0.1; const double open = sea ? t.openWaterAt(d) : 0.0;
        if (sea) { deeps.push_back(-s.heightM); opens.push_back(open); slopes.push_back(std::hypot(t.sampleAt(at(20, 0), 2.0).heightM - t.sampleAt(at(-20, 0), 2.0).heightM, t.sampleAt(at(0, 20), 2.0).heightM - t.sampleAt(at(0, -20), 2.0).heightM) / 40.0); }
        if (j % 5 == 0 && i % 2 == 0) { std::printf("%c", !sea ? '.' : s.heightM > -0.55 ? 'o' : s.heightM > -2 ? '1' : s.heightM > -6 ? '2' : '3'); }
    } if (j % 5 == 0) { std::printf("\n"); } }
    const auto tenths = [](const char* what, std::vector<double> v) { std::sort(v.begin(), v.end()); std::printf("%-8s", what); for (int k = 0; k <= 10 && !v.empty(); ++k) { std::printf(" %7.3f", v[std::min(v.size() - 1, v.size() * static_cast<size_t>(k) / 10)]); } std::printf("\n"); };
    tenths("depth m", deeps); tenths("open", opens); tenths("slope", slopes);
}
