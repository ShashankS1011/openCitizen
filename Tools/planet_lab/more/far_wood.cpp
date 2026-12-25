// Painted wood against planted trees along a camera's line of sight.
#include "PlanetNature.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace planet;
int main(int n, char** a) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(std::string("Content/Terrain/Stamps/arden/") + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature());
    const double R = p.radiusM, la = atof(a[1]) * kPi / 180, lo = atof(a[2]) * kPi / 180, h = atof(a[3]) * kPi / 180;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), c)), north = cross(c, e), way = north * std::cos(h) + e * std::sin(h), side = north * -std::sin(h) + e * std::cos(h);
    ScatterLayer f = forestLayer(); f.spacingM = 13.8; f.variantCount = 4096; const int level = levelForEdgeLength(R, 200.0);
    std::printf("km   wood(fine) wood(20 m) wood(80 m)  trees/ha  height moist temp\n");
    for (double m = 250; m <= 7000; m += m < 3000 ? 250 : 500) {
        double fine = 0, mid = 0, wide = 0, trees = 0, high = 0, wet = 0, warm = 0; int k = 0;
        for (int j = -3; j <= 3; ++j) { const Vec3d d = normalized(c + (way * m + side * (j * m * .18)) * (1 / R));
            const auto s = t.sampleAt(d, 0.); const double slope = t.slopeDegAt(d); const Climate w = t.climateAt(d, s.heightM);
            fine += wildWoods(t, d, s, slope, w, 0.); mid += wildWoods(t, d, s, slope, w, 20.); wide += wildWoods(t, d, s, slope, w, 80.); high += s.heightM; wet += w.moisture; warm += w.temperatureC;
            std::vector<ScatterInstance> out; const NodeId node = nodeContaining(d, level); scatterNode(t, node, f, out); const double edge = nodeEdgeLengthM(node, R); trees += out.size() / (edge * edge * 1e-4); ++k; }
        std::printf("%.2f  %.2f  %.2f  %.2f   %6.1f   %5.1f  %.2f %.1f\n", m / 1000, fine / k, mid / k, wide / k, trees / k, high / k, wet / k, warm / k);
    }
}
