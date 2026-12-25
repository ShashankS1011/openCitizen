// A cut through the land, down its steepest line: cut lat lon half_m [greatDunes] (Kharis): height and slope every 1/40th, and what covers it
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
    if (argc < 4) { return 1; }
    TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/" + std::string(natureFile("kharis")))) { return 1; }
    const double k = kPi / 180, lat = std::atof(argv[1]) * k, lon = std::atof(argv[2]) * k, half = std::atof(argv[3]); const Vec3d at(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), e = normalized(cross(Vec3d(0, 0, 1), at)), n = cross(at, e);
    NatureParams q; natureOf("kharis", q); q.stoneHerds = 1.0; NatureParams plain = q; plain.greatDunes = 0; q.greatDunes = argc > 4 ? std::atof(argv[4]) : 1.0; TerrainModel o(t); t.setNature(map, q); o.setNature(map, plain);
    const auto to = [&](double x, double y) { return normalized(at + (e * x + n * y) * (1 / p.radiusM)); }; const double gx = t.heightAt(to(20, 0), 4) - t.heightAt(to(-20, 0), 4), gy = t.heightAt(to(0, 20), 4) - t.heightAt(to(0, -20), 4), g = std::hypot(gx, gy) + 1e-9;
    double was = 0; for (int i = -20; i <= 20; ++i) { const double s = half * i / 20; const Vec3d d = to(-gx / g * s, -gy / g * s); const TerrainSample a = t.sampleAt(d, 2.0); const double slope = t.slopeDegAt(d, 4.0); const SurfaceColour u = surfaceColourAt(t, d, a, slope, 2.0); const NatureSample m = t.natureAt(d, 0.0); const Landform f = t.landformAt(d, 0.0);
        std::printf("%6.0f m: %7.1f (without dunes %7.1f) slope %4.0f  rock %.2f stones %.2f sand %.2f  sandM %.0f map %.1f aside %.2f canyon %.2f\n", s, a.heightM, o.heightAt(d, 2.0), slope, u.rock, u.stones, u.sand, m.sandM, m.heightM, f.aside, f.canyon); was = a.heightM; } (void)was;
}
