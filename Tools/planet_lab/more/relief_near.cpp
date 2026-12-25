// relief_near lat lon [lat lon ...]: greatest height less least within 50, 200 and 1000 m, and the steepness between, at places of Arden: the land without hills,
// spurs and bumps, the land of crags17's "before" (no hills), and as it is. Last: how far the nearest outcrop band is.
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
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel now(p), before(p);
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); now.setNature(map, q); const NatureParams full = q; q.draws = 0.0; before.setNature(map, q);
    const double k = kPi / 180;
    for (int a = 1; a + 1 < argc; a += 2) {
        const double la = std::atof(argv[a]) * k, lo = std::atof(argv[a + 1]) * k; const Vec3d at(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
        const Vec3d e = normalized(cross(Vec3d(0, 0, 1), at)), n = cross(at, e);
        std::printf("%8.4f %9.4f %.0fslope %.1f |", la / k, lo / k, 0.0, now.slopeDegAt(at, 6.0));
        for (const TerrainModel* t : {&before, &now}) {
            for (double r : {50.0, 200.0, 1000.0}) {
                double low = 1e9, high = -1e9; std::vector<double> steep; const int N = 60; const double step = r / N;
                std::vector<double> h(size_t(2 * N + 1) * (2 * N + 1), 1e9);
                for (int j = -N; j <= N; ++j) { for (int i = -N; i <= N; ++i) { if (i * i + j * j > N * N) { continue; } const double v = t->heightAt(normalized(at + (e * (i * step) + n * (j * step)) * (1 / p.radiusM)), 0.5); h[size_t(j + N) * (2 * N + 1) + size_t(i + N)] = v; low = std::min(low, v); high = std::max(high, v);
                    if (i > -N) { const double b = h[size_t(j + N) * (2 * N + 1) + size_t(i + N) - 1]; if (b < 1e8) { steep.push_back(std::fabs(v - b) / step); } } } }
                std::sort(steep.begin(), steep.end()); std::printf(" %5.1f m (%.0f%%/%.0f%%)", high - low, 100 * steep[steep.size() / 2], 100 * steep[steep.size() * 9 / 10]);
            }
            std::printf(" |");
        }
        double nearest = 1e9; for (int j = -100; j <= 100; ++j) { for (int i = -100; i <= 100; ++i) { double line = 0; const Vec3d d = normalized(at + (e * (i * 20.0) + n * (j * 20.0)) * (1 / p.radiusM)); if (outcropBandAt(full, d, line) > 0.6 && std::fabs(line) < 0.05) { nearest = std::min(nearest, 20.0 * std::hypot(i, j)); } } }
        std::printf(" outcrop band %.0f m\n", nearest);
    }
}
