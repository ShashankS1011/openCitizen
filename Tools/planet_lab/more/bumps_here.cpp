// The ground's own small relief at given places of Arden: bumps_here lat lon [lat lon ...]: slope, and height from hollow to hump about the plane through
// squares of 6, 12 and 25 m (the middle of 16 squares within 60 m), with everything and without the bumps.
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
    TerrainModel with(p), without(p);
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); with.setNature(map, q); q.bumps = 0.0; without.setNature(map, q);
    const double k = kPi / 180;
    for (int a = 1; a + 1 < argc; a += 2) {
        const double la = std::atof(argv[a]) * k, lo = std::atof(argv[a + 1]) * k; const Vec3d at(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
        const Vec3d e = normalized(cross(Vec3d(0, 0, 1), at)), n = cross(at, e); const NatureSample m = with.natureAt(at, 0.0); const Landform f = with.landformAt(at, 0.0);
        std::printf("%8.4f %9.4f slope %4.1f deg, map slope %.2f rugged %.2f rain %.2f high %.0f sand %.1f flow %.2f lava %.1f cone %.1f crater %.1f tor %.1f wild %.1f |", la / k, lo / k, with.slopeDegAt(at, 12.0), length(m.uphill), m.rugged, m.rain, m.heightM, m.sandM, m.flow, f.lava, f.cone, f.crater, f.tor, with.wildAt(at));
        for (const TerrainModel* t : {&with, &without}) {
            for (double wide : {6.0, 12.0, 25.0}) {
                std::vector<double> tall;
                for (int s = 0; s < 16; ++s) {
                    constexpr int N = 13; double h[N][N], mean = 0, gx = 0, gy = 0, xx = 0;
                    for (int j = 0; j < N; ++j) { for (int i = 0; i < N; ++i) { const double x = i - 6, y = j - 6, X = (s % 4 - 1.5) * 30 + x * wide / 12, Y = (s / 4 - 1.5) * 30 + y * wide / 12;
                        h[j][i] = t->heightAt(normalized(at + (e * X + n * Y) * (1 / p.radiusM)), 0.3); mean += h[j][i]; gx += x * h[j][i]; gy += y * h[j][i]; xx += x * x; } }
                    mean /= N * N; double lo2 = 1e9, hi = -1e9;
                    for (int j = 0; j < N; ++j) { for (int i = 0; i < N; ++i) { const double r = h[j][i] - mean - (gx * (i - 6) + gy * (j - 6)) / xx; lo2 = std::min(lo2, r); hi = std::max(hi, r); } }
                    tall.push_back(hi - lo2);
                }
                std::sort(tall.begin(), tall.end()); std::printf(" %3.0f", 100 * tall[8]);
            }
            std::printf(" cm |");
        }
        std::printf("\n");
    }
}
