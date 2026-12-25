// A meadow like a given one for a camera at eye level: as moist, as warm and as flat, no water near, short flowery turf at the feet and tall stands from a few metres on,
// with open meadow in sight from 30 m up between 480 and 1,500 m, where the last drawn blade ends (a clearing in a wood shows nothing of that), and a wood behind it. like_meadow <moisture> <temperature C> [how many]   (built at 1000 km; prints latitude, longitude, heading, best first)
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
    if (argc < 3) { return 1; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    TerrainModel t(p); NatureParams q; natureOf("arden", q); q.tallMeadow = .6; q.thickTurf = 2.; t.setNature(map, q);
    const double wet = std::atof(argv[1]), warm = std::atof(argv[2]), r = t.radiusM(); unsigned long long seed = 77;
    const auto draw = [&] { seed = seed * 6364136223846793005ull + 1442695040888963407ull; return double(seed >> 11) / 9007199254740992.; };
    // How much of the country between 480 and 1,500 m is meadow and in sight from 30 m up, 0..1; and how much of the way there.
    const auto open = [&](const Vec3d& d, double heading) {
        const Vec3d e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e); const double eye = t.sampleAt(d, 2.).heightM + 30.; double sum = 0;
        for (int w = -2; w <= 2; ++w) { const double h = heading + w * .27; const Vec3d way = n * std::cos(h) + e * std::sin(h); double top = -9;
            for (double s = 60; s < 1500; s += 60) { const Vec3d g = normalized(d + way * std::tan(s / r)); const TerrainSample at = t.sampleAt(g, 8.); const double wood = at.underWater() ? 0. : forestCoverAt(t, g, at, t.slopeDegAt(g, 12.));
                const double ground = (at.underWater() ? at.waterHeightM : at.heightM) - s * s / (2 * r) - eye, a = std::atan2(ground, s); const bool seen = a > top; top = std::max(top, std::atan2(ground + (wood > .4 ? 14. : 0.), s));
                if (s < 480 && wood > .4) { return 0.; } if (s > 480 && seen && !at.underWater() && wood < .3) { sum += meadowSiteAt(t, nullptr, g, at, t.slopeDegAt(g, 8.), 8.).density > .4; } } }
        return sum / 85.; };
    struct Hit { double score, lat, lon, heading, moisture, warmth, height, seen; }; std::vector<Hit> hits;
    for (int k = 0; k < 600000 && hits.size() < 40; ++k) {
        const double z = 2 * draw() - 1, a = 2 * kPi * draw(), c = std::sqrt(1 - z * z); const Vec3d first(c * std::cos(a), c * std::sin(a), z);
        if (t.wildAt(first) < 1) { continue; } const TerrainSample s = t.sampleAt(first); if (s.heightM < 15 || s.heightM > 900 || s.underWater() || s.bankM() < 200) { continue; }
        const Climate air = t.climateAt(first, s.heightM); if (std::fabs(air.moisture - wet) > .04 || std::fabs(air.temperatureC - warm) > 3 || t.slopeDegAt(first, 40.) > 5) { continue; }
        double way = 0, sight = 0; for (int w = 0; w < 6; ++w) { const double h = w * kPi / 3, o = open(first, h); if (o > sight) { sight = o; way = h; } }
        if (sight < .55) { continue; }
        Hit best{9, 0, 0, 0, air.moisture, air.temperatureC, s.heightM, sight};
        for (int m = 0; m < 40; ++m) { // (a few steps about: where short meets tall)
            const Vec3d e0 = normalized(cross(Vec3d(0, 0, 1), first)), n0 = cross(first, e0); const double w0 = 2 * kPi * draw(), o = 80 * draw(); const Vec3d d = normalized(first + (n0 * std::cos(w0) + e0 * std::sin(w0)) * (o / r)), e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e);
            const double heading = way + .4 * (draw() - .5); double low = 0, high = 0, thin = 0, wood = 0, tall = 0;
            for (int w = -2; w <= 2; ++w) { const double h = heading + w * .27; const Vec3d way = n * std::cos(h) + e * std::sin(h);
                const auto at = [&](double m2) { const Vec3d g = normalized(d + way * (m2 / r)); return meadowSiteAt(t, nullptr, g, t.sampleAt(g, 1.), t.slopeDegAt(g, 2.), 1.); };
                for (const double x : {1.5, 3., 4.5, 6.}) { const MeadowSite g = at(x); low += g.pasture / 20; thin += g.density < .8; } for (const double x : {9., 12., 16.}) { const MeadowSite g = at(x); high += g.pasture / 15; thin += g.density < .8; } for (const double x : {24., 36., 54.}) { tall += at(x).pasture / 15; }
                for (const double x : {1500., 1900., 2400.}) { const Vec3d g = normalized(d + way * (x / r)); const TerrainSample f = t.sampleAt(g, 10.); wood += f.underWater() ? 0 : forestCoverAt(t, g, f, t.slopeDegAt(g, 10.)) / 15; } }
            const double score = low + (1 - high) + .1 * thin + std::fabs(tall - .55) + .3 * std::max(0., .35 - wood) + 4 * std::fabs(air.moisture - wet);
            if (score < best.score) { best.score = score; best.lat = std::asin(d.z) * 180 / kPi; best.lon = std::atan2(d.y, d.x) * 180 / kPi; best.heading = std::fmod(heading * 180 / kPi + 360, 360); }
        }
        hits.push_back(best);
    }
    std::sort(hits.begin(), hits.end(), [](const Hit& a, const Hit& b) { return a.score < b.score; });
    for (size_t i = 0; i < hits.size() && i < size_t(argc > 3 ? std::atoi(argv[3]) : 6); ++i) { const Hit& h = hits[i]; std::printf("%.5f, %.5f, %.1f  score %.2f, moisture %.2f, %.0f C, %.0f m high, open %.2f\n", h.lat, h.lon, h.heading, h.score, h.moisture, h.warmth, h.height, h.seen); }
}
