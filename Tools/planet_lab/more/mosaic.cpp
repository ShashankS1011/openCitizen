// The patches of tall and short grass in the meadows: how long they are in metres and how much of the ground they take, over the whole of Arden, and in a sheet
// around given places. mosaic [meadows [lat lon]...]   (Compile at both sizes and compare: a pattern given in tiles or in degrees would show here.)
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    TerrainModel t(p); NatureParams q; natureOf("arden", q); q.tallMeadow = .6; q.thickTurf = 2.; t.setNature(map, q); // (what the game sets)
    const int want = argc > 1 ? std::atoi(argv[1]) : 400; unsigned long long seed = 9; const double r = t.radiusM();
    const auto draw = [&] { seed = seed * 6364136223846793005ull + 1442695040888963407ull; return double(seed >> 11) / 9007199254740992.; };
    const auto site = [&](const Vec3d& d) { return meadowSiteAt(t, nullptr, d, t.sampleAt(d, 1.), t.slopeDegAt(d, 2.), 1.); };
    std::vector<double> runs[2]; double tall = 0, moist = 0, kinds[4] = {}; int found = 0;
    for (int k = 0; k < 400000 && found < want; ++k) {
        const double z = 2 * draw() - 1, a = 2 * kPi * draw(), c = std::sqrt(1 - z * z); const Vec3d d(c * std::cos(a), c * std::sin(a), z);
        if (t.wildAt(d) < 1) { continue; } const TerrainSample s = t.sampleAt(d); if (s.heightM < 5 || s.underWater() || t.climateAt(d, s.heightM).moisture < .30 || site(d).density < .5) { continue; }
        const Vec3d e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e); const double way = 2 * kPi * draw(); const Vec3d w = n * std::cos(way) + e * std::sin(way);
        int side = -1, length = 0; double high = 0; const int steps = 240; bool whole = true; std::vector<double> mine[2];
        for (int i = 0; i < steps; ++i) { const MeadowSite m = site(normalized(d + w * (i / r))); if (m.density < .25) { whole = false; break; } const int now = m.pasture > .5; high += m.pasture;
            if (now != side) { if (side >= 0) { mine[side].push_back(length); } side = now; length = 0; } ++length; }
        if (!whole) { continue; } mine[side].push_back(length); for (int b = 0; b < 2; ++b) { runs[b].insert(runs[b].end(), mine[b].begin(), mine[b].end()); }
        ++found; high /= steps; tall += high; moist += t.climateAt(d, s.heightM).moisture; ++kinds[high < .1 ? 0 : high < .5 ? 1 : high < .9 ? 2 : 3];
    }
    std::printf("radius %.0f km, %d meadows, lines of 240 m: tall on %.2f of the ground (moisture %.2f); lines nearly all short %.0f %%, mixed %.0f + %.0f %%, nearly all tall %.0f %%\n", r / 1000, found, tall / found, moist / found, 100 * kinds[0] / found, 100 * kinds[1] / found, 100 * kinds[2] / found, 100 * kinds[3] / found);
    for (int b = 0; b < 2; ++b) { std::sort(runs[b].begin(), runs[b].end()); if (runs[b].empty()) { continue; } double sum = 0; for (const double x : runs[b]) { sum += x; }
        std::printf("  %s stretches: middle %.0f m, mean %.0f m, one in ten over %.0f m\n", b ? "tall " : "short", runs[b][runs[b].size() / 2], sum / runs[b].size(), runs[b][runs[b].size() * 9 / 10]); }
    for (int i = 2; i + 1 < argc; i += 2) {
        const double la = std::atof(argv[i]) * kPi / 180, lo = std::atof(argv[i + 1]) * kPi / 180; const Vec3d d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e);
        double sum = 0, thick = 0, rise = 0; std::string sheet; const int half = 20; for (int y = half; y >= -half; --y) { for (int x = -half; x <= half; ++x) { const Vec3d g = normalized(d + (n * (4. * y) + e * (4. * x)) * (1 / r)); const MeadowSite m = site(g); sum += m.pasture; thick += m.density;
            if (std::abs(x) % 5 == 0 && std::abs(y) % 5 == 0) { const TerrainSample s = t.sampleAt(g, 1.); rise += wildFlora(t, g, s, 0., t.climateAt(g, s.heightM), t.natureAt(g, 0.).flow, 1.).rise / 81.; }
            sheet += m.density < .1 ? ' ' : m.pasture > .8 ? '#' : m.pasture > .5 ? '+' : m.pasture > .2 ? '-' : '.'; } sheet += '\n'; }
        const TerrainSample s = t.sampleAt(d, 1.); const Climate c = t.climateAt(d, s.heightM);
        std::printf("\n%s %s: height %.0f m, bank %.0f m, flow %.2f, moisture %.2f, %.0f C; 160 m around: tall %.2f, density %.2f, mean rise %.2f\n%s", argv[i], argv[i + 1], s.heightM, s.bankM(), double(s.flowMask), c.moisture, c.temperatureC, sum / (41 * 41), thick / (41 * 41), rise, sheet.c_str());
    }
}
