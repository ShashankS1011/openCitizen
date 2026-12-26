// river_along lat lon heading: the rivers in front of a viewpoint, by distance: their true width, and on which tiles their water stands on the mesh or is painted.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace planet;
int main(int, char** v) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(std::string("Content/Terrain/Stamps/arden/") + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature());
    const double R = p.radiusM, la = atof(v[1]) * kPi / 180, lo = atof(v[2]) * kPi / 180, h = atof(v[3]) * kPi / 180; const Vec3d o(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    const Vec3d e = normalized(cross(Vec3d(0, 0, 1), o)), n = cross(o, e), f = n * std::cos(h) + e * std::sin(h), s = e * std::cos(h) - n * std::sin(h);
    std::printf("ahead m   aside m  width m  height  water  mild C wild | on the mesh with cells of 4 8 16 32 64 m | painted, texel 16 m, same cells\n");
    for (double a = 200; a < 20000; a *= 1.13) { double best = 1e9, at = 0; TerrainSample b{}; Vec3d bd;
        for (double x = -a; x <= a; x += std::max(3., a / 400)) { const Vec3d d = normalized(o + f * (a / R) + s * (x / R)); const TerrainSample q = t.sampleAt(d, 0.);
            if (q.riverHalfM > 1 && q.riverMiddleM < best) { best = q.riverMiddleM; at = x; b = q; bd = d; } }
        if (best > 60) { std::printf("%6.0f  no river\n", a); continue; }
        std::printf("%6.0f  %7.0f  %6.1f  %6.1f %6.1f  %5.1f %.1f |", a, at, 2 * b.riverHalfM, b.heightM, b.waterHeightM > -1e8 ? b.waterHeightM : -99., t.temperatureAt(bd, b.heightM), t.wildAt(bd));
        for (double c : {4., 8., 16., 32., 64.}) { std::printf(" %.2f", riverCarried(b.riverPlainHalfM, 2 * c)); } std::printf(" |");
        for (double c : {4., 8., 16., 32., 64.}) { const TerrainSample q = t.sampleAt(bd, 2 * c); std::printf(" %.2f", riverPainted(q.riverPlainHalfM, 2 * c) * riverShare(t, bd, q, 16)); } std::printf("\n"); }
}
