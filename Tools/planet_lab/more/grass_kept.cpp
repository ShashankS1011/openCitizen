// How much of the open country is under grass, by rain, over the whole world: grass_kept arden|kharis [places]. NOPLAINS=1, NOBUMPS=1: without those.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    const std::string w = argc > 1 ? argv[1] : "arden", root = "Content/Terrain/Stamps/" + w + "/"; const bool dry = w == "kharis"; const int many = argc > 2 ? std::atoi(argv[2]) : 6000;
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + w + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(w.c_str()))) { return 1; } NatureParams q; natureOf(w.c_str(), q); if (std::getenv("NOPLAINS")) { q.plains = 0; } if (std::getenv("NOBUMPS")) { q.bumps = 0; } t.setNature(map, q);
    double sum[6][8] = {}; const double r = p.radiusM;
    for (int k = 0; k < many; ++k) { const double z = 1 - 2 * (k + .5) / many, a = k * 2.399963, fl = std::sqrt(1 - z * z); const Vec3d d0(fl * std::cos(a), fl * std::sin(a), z); if (t.wildAt(d0) < 1) { continue; }
        const NatureSample m = t.natureAt(d0, 0.); if (m.heightM < 6 || length(m.uphill) > .16) { continue; }
        const Vec3d e = normalized(cross(Vec3d(.1, .2, .97), d0)), n = cross(d0, e);
        for (int i = 0; i < 6; ++i) { const Vec3d d = normalized(d0 + (e * (i * 23.) + n * (i * i * 11.)) * (1 / r)); const TerrainSample s = t.sampleAt(d); if (s.underWater()) { continue; } const Climate c = t.climateAt(d, s.heightM); if (c.temperatureC < 2) { continue; }
            const Flora f = wildFlora(t, d, s, t.slopeDegAt(d, 2.), c, m.flow, 0.); double* x = sum[std::min(5, static_cast<int>(c.moisture * 6))]; x[0] += 1; x[1] += f.turf; x[2] += f.straw; x[3] += f.sedge; x[4] += f.heath + f.bracken; x[5] += f.scrub; x[6] += f.scuff; } }
    std::printf("rain         places  turf straw sedge heath scrub  bare\n"); for (int k = 0; k < 6; ++k) { const double* x = sum[k]; if (x[0] > 30) { std::printf("%.2f to %.2f %6.0f  %.2f  %.2f  %.2f  %.2f  %.2f  %.2f\n", k / 6., (k + 1) / 6., x[0], x[1] / x[0], x[2] / x[0], x[3] / x[0], x[4] / x[0], x[5] / x[0], x[6] / x[0]); } }
}
