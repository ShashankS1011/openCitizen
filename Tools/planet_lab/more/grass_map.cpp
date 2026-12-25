// Where the grass stands before one's feet and what forbids it elsewhere: grass_map <lat> <lon> <heading> [ahead m] [cell m]. Looking up the page is looking ahead; the eye is at the foot, in the middle.
// Digits: share of full grass (9 = all). NOPLAINS=1, NOBUMPS=1: without those rules.
#include "PlanetForest.h"
#include "PlanetWoodland.h"
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 4) { return 2; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); if (std::getenv("NOPLAINS")) { q.plains = 0; } if (std::getenv("NOBUMPS")) { q.bumps = 0; } if (const char* tall = std::getenv("TALL")) { q.tallMeadow = std::atof(tall); } t.setNature(map, q);
    const double r = p.radiusM, deg = kPi / 180, la = std::atof(argv[1]) * deg, lo = std::atof(argv[2]) * deg, way = std::atof(argv[3]) * deg, far = argc > 4 ? std::atof(argv[4]) : 160., step = argc > 5 ? std::atof(argv[5]) : 4.;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), c)), n = cross(c, e), f = n * std::cos(way) + e * std::sin(way), s = e * std::cos(way) - n * std::sin(way);
    const char* names[] = {"grass as planted (density)", "share of tall grass in it", "turf + straw + sedge", "bare earth", "slope / 5 deg", "rock", "wood over it"}; const int rows = int(far / step), half = 34; std::vector<std::string> out[7];
    for (int j = rows; j >= 0; --j) { std::string line[7]; for (int i = -half; i <= half; ++i) { const Vec3d d = normalized(c * r + f * (j * step) + s * (i * step)); const TerrainSample g = t.sampleAt(d); const double lean = t.slopeDegAt(d, 2.);
            if (g.underWater()) { for (auto& l : line) { l += '~'; } continue; } const Climate k = t.climateAt(d, g.heightM); const Flora w = wildFlora(t, d, g, lean, k, t.natureAt(d).flow, 0.); const GroundMix m = groundMixAt(t, d, g, lean);
            const MeadowSite site = meadowSiteAt(t, nullptr, d, g, lean); const double v[7] = {site.density, site.pasture, w.turf + w.straw + w.sedge, w.scuff, lean / 50., m.rock, m.forest}; for (int u = 0; u < 7; ++u) { const int x = int(clampd(v[u], 0, 1) * 9.99); line[u] += x ? char('0' + x) : '.'; } }
        for (int u = 0; u < 7; ++u) { out[u].push_back(line[u]); } }
    for (int u = 0; u < 7; ++u) { std::printf("%s\n", names[u]); for (size_t j = 0; j < out[u].size(); ++j) { std::printf("%4.0f %s\n", (rows - int(j)) * step, out[u][j].c_str()); } }
}
