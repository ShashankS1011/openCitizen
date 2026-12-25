// What the planting sees along a line of sight, and the colour the ground is given there: along arden lat lon heading [offset degrees]
#include "PlanetBiomes.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 5) { return 1; } const std::string w = argv[1], root = "Content/Terrain/Stamps/" + w + "/"; const bool dry = w == "kharis"; const double lat = std::atof(argv[2]) * kPi / 180, lon = std::atof(argv[3]) * kPi / 180;
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + w + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(w.c_str()))) { return 1; } NatureParams q; natureOf(w.c_str(), q); if (std::getenv("NOPLAINS")) { q.plains = 0; } if (std::getenv("NOBUMPS")) { q.bumps = 0; } t.setNature(map, q);
    const Vec3d up(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), e = normalized(cross(Vec3d(0, 0, 1), up)), no = cross(up, e); const double eye = t.heightAt(up) + 1.72;
    for (const double off : {-25., 0., 25.}) { const double a = (std::atof(argv[4]) + off) * kPi / 180; std::printf("bearing %+.0f\n", off);
        for (const double m : {5., 12., 25., 40., 60., 90., 130., 180., 260., 400., 700., 1500.}) { double turf = 0, straw = 0, heath = 0, br = 0, sedge = 0, scrub = 0, n = 0, grows = 0, sees = 0;
            for (int i = -4; i <= 4; ++i) { for (int j = -1; j <= 1; ++j) { const double side = i * m * .03, x = m * (1 + .06 * j); const Vec3d d = normalized(up + (no * std::cos(a) + e * std::sin(a)) * (x / p.radiusM) + (e * std::cos(a) - no * std::sin(a)) * (side / p.radiusM));
                const TerrainSample s = t.sampleAt(d); const double slope = t.slopeDegAt(d, 2.); const Flora f = wildFlora(t, d, s, slope, t.climateAt(d, s.heightM), t.natureAt(d, 0.).flow, 0.); const GroundGrowth g = groundGrowthAt(d * p.radiusM, p.seed, forestCoverAt(t, d, s, slope), s.flowMask);
                turf += f.turf; straw += f.straw; heath += f.heath; br += f.bracken; sedge += f.sedge; scrub += f.scrub; grows += g.grassChance * f.grass(); sees += (s.heightM - eye) / x; ++n; } }
            std::printf("%6.0f m  turf %.2f straw %.2f heath %.2f bracken %.2f sedge %.2f scrub %.2f | grass that grows %.2f | seen %+.2f deg\n", m, turf / n, straw / n, heath / n, br / n, sedge / n, scrub / n, grows / n, sees / n * 57.3); } }
}
