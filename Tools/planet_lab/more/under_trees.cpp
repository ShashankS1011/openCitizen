// What a walker on Arden stands on: under_trees lat lon [lat lon ...]: colour of the ground, its shares, wood over it, wetness, river and lake near
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; } NatureParams q; natureOf("arden", q); t.setNature(map, q); const double k = kPi / 180;
    for (int a = 1; a + 1 < argc; a += 2) {
        const double la = std::atof(argv[a]) * k, lo = std::atof(argv[a + 1]) * k; const Vec3d at(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), at)), n = cross(at, e); std::printf("%s %s\n", argv[a], argv[a + 1]);
        for (int i = 0; i < 6; ++i) { const Vec3d d = normalized(at + (e * (i % 3 * 9.0) + n * (i / 3 * 9.0)) * (1 / p.radiusM)); const TerrainSample s = t.sampleAt(d, 0.3); const double slope = t.slopeDegAt(d, 4.0); const SurfaceColour u = surfaceColourAt(t, d, s, slope, 0.3); const Climate c = t.climateAt(d, s.heightM);
            const auto b = [](double x) { return int(255 * std::pow(std::max(0.0, x), 1 / 2.2)); };
            std::printf("  h %.1f water %.1f slope %.0f | ground %d %d %d above %d %d %d | rock %.2f stones %.2f sand %.2f plants %.2f canopy %.2f tone %.2f | moist %.2f warm %.0f river %.0f m (half %.0f) alluvium %.2f\n", s.heightM, s.waterHeightM, slope, b(u.ground.x), b(u.ground.y), b(u.ground.z), b(u.albedo.x), b(u.albedo.y), b(u.albedo.z), u.rock, u.stones, u.sand, u.plants, u.canopy, u.tone, c.moisture, c.temperatureC, s.riverMiddleM, s.riverHalfM, t.natureAt(d, 0.0).alluvium); }
    }
}
