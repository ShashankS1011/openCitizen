// What a camera sees behind the last drawn blade (480 m): meadow, wood, water or a hill, along five lines of its picture. ring_seen <eye m> [lat lon heading]...
// A letter per 60 m from 300 m to 2,700 m: m meadow, w wood, ~ water, . open ground without grass; capital: in sight from the eye.
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    TerrainModel t(p); NatureParams q; natureOf("arden", q); q.tallMeadow = .6; q.thickTurf = 2.; t.setNature(map, q); const double eyeM = argc > 1 ? std::atof(argv[1]) : 30., r = t.radiusM(), deg = kPi / 180;
    for (int i = 2; i + 2 < argc; i += 3) {
        const double la = std::atof(argv[i]) * deg, lo = std::atof(argv[i + 1]) * deg, h0 = std::atof(argv[i + 2]) * deg; const Vec3d d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e);
        const double eye = t.sampleAt(d, 2.).heightM + eyeM; int open = 0; std::printf("%s %s %s\n", argv[i], argv[i + 1], argv[i + 2]);
        for (int w = -2; w <= 2; ++w) { const double h = h0 + w * .27; const Vec3d way = n * std::cos(h) + e * std::sin(h); double top = -9; std::string line;
            for (double s = 20; s < 2700; s += 20) { const Vec3d g = normalized(d + way * std::tan(s / r)); const TerrainSample at = t.sampleAt(g, 4.); const double wood = at.underWater() ? 0. : forestCoverAt(t, g, at, t.slopeDegAt(g, 8.));
                const double ground = at.underWater() ? at.waterHeightM : at.heightM, bend = s * s / (2 * r), a = std::atan2(ground - bend - eye, s), crown = std::atan2(ground + (wood > .4 ? 14. : 0.) - bend - eye, s); const bool seen = a > top; top = std::max(top, crown);
                if (s >= 300 && std::fmod(s, 60.) < 1) { const double m = meadowSiteAt(t, nullptr, g, at, t.slopeDegAt(g, 4.), 8.).density; const char c = at.underWater() ? '~' : wood > .4 ? 'w' : m > .3 ? 'm' : '.'; line += seen ? char(std::toupper(c)) : c; open += s > 480 && s < 1500 && c == 'm' && seen; } }
            std::printf("  %+3.0f deg %s\n", w * .27 / deg, line.c_str()); }
        std::printf("  meadow in sight behind the ring (480 to 1,500 m): %d of 85\n", open);
    }
}
