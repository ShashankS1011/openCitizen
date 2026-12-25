// Why the ground is bare at a place: bare_here <lat> <lon> [<reach m>]: mean, over a square, of what grows and of what the rule for bare earth is made of;
// without numbers: bare earth by rain over Arden's gentle land.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetForest.h"
#include "PlanetScatter.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); t.setNature(map, q); const double r = p.radiusM, deg = 3.14159265358979 / 180;
    struct Sum { double n = 0, turf = 0, straw = 0, sedge = 0, other = 0, bare = 0, moist = 0, slope = 0, wear = 0, rise = 0, warm = 0, very = 0, blades = 0, wood = 0; };
    const auto add = [&](Sum& s, const Vec3d& d) {
        const TerrainSample g = t.sampleAt(d); if (g.underWater() || g.heightM < 4) { return; } const Climate c = t.climateAt(d, g.heightM); const double lean = t.slopeDegAt(d, 2.0);
        const Flora f = wildFlora(t, d, g, lean, c, t.natureAt(d).flow, 0.0); s.n += 1; s.turf += f.turf; s.straw += f.straw; s.sedge += f.sedge; s.other += f.heath + f.bracken + f.scrub; s.bare += f.scuff; s.very += f.scuff > .5; s.blades += meadowSiteAt(t, nullptr, d, g, lean).density; s.wood += forestCoverAt(t, d, g, lean);
        s.moist += c.moisture; s.slope += lean; s.wear += static_cast<double>(g.wearMask); s.rise += f.rise; s.warm += c.temperatureC; };
    const auto say = [](const char* name, const Sum& s) { if (s.n > 20) { const double k = 1 / s.n; std::printf("%-14s %6.0f | turf %.2f straw %.2f sedge %.2f other %.2f bare %.2f (more than half bare %.2f) | blades drawn %.2f, wood over it %.2f | rain %.2f warm %.1f slope %.1f wear %.2f rise %+.2f\n", name, s.n, s.turf * k, s.straw * k, s.sedge * k, s.other * k, s.bare * k, s.very * k, s.blades * k, s.wood * k, s.moist * k, s.warm * k, s.slope * k, s.wear * k, s.rise * k); } };
    if (argc > 2) {
        const double la = std::atof(argv[1]) * deg, lo = std::atof(argv[2]) * deg, reach = argc > 3 ? std::atof(argv[3]) : 40; const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), c)), n = cross(c, e); Sum s;
        for (int j = 0; j < 60; ++j) { for (int i = 0; i < 60; ++i) { add(s, normalized(c * r + e * ((i - 29.5) / 30 * reach) + n * ((j - 29.5) / 30 * reach))); } } say("here", s); return 0; }
    Sum by[6]; for (int k = 0; k < 40000; ++k) { const double z = 1 - 2 * (k + .5) / 40000, a = k * 2.399963, fl = std::sqrt(1 - z * z); const Vec3d d(fl * std::cos(a), fl * std::sin(a), z); if (t.wildAt(d) < 1) { continue; }
        const NatureSample m = t.natureAt(d); if (m.heightM < 6 || length(m.uphill) > .16) { continue; } const Climate c = t.climateAt(d, m.heightM); if (c.temperatureC < 2) { continue; } add(by[std::min(5, static_cast<int>(c.moisture * 6))], d); }
    for (int k = 0; k < 6; ++k) { char name[40]; std::snprintf(name, sizeof name, "rain %.2f", k / 6.0); say(name, by[k]); }
}
