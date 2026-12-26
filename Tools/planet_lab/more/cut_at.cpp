// What lies at a point of the picture, across the river there: cut_at arden|kharis lat lon heading eye pitch x y [half width m]
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 9) { return 1; } const std::string name = argv[1]; const bool arden = name == "arden"; const auto num = [&](int k) { return std::atof(argv[k]); };
    TerrainParams p = arden ? makeEarthlikeParams(kArdenRadiusM, 42) : makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + name + "/" + std::string(natureFile(name.c_str())))) { return 1; } t.setNature(map, arden ? ardenNature() : kharisNature());
    const double r = p.radiusM, la = num(2) * kPi / 180, lo = num(3) * kPi / 180, az = num(4) * kPi / 180, pt = num(6) * kPi / 180; const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e);
    const Vec3d eye = up * (r + t.heightAt(up) + num(5)), flat = n * std::cos(az) + e * std::sin(az), right = e * std::cos(az) - n * std::sin(az), fwd = flat * std::cos(pt) + up * std::sin(pt), top = up * std::cos(pt) - flat * std::sin(pt);
    const double f = 960. / std::tan(39. * kPi / 180); const Vec3d ray = normalized(fwd * f + right * (num(7) - 960) - top * (num(8) - 540)); Vec3d spot = up; for (double m = 20; m < 60000; m += 4) { const Vec3d q = eye + ray * m; if (length(q) < r + t.heightAt(normalized(q), 30.)) { spot = normalized(q); break; } }
    std::printf("lat %.5f lon %.5f, %.0f m away\n", std::asin(spot.z) * 180 / kPi, std::atan2(spot.y, spot.x) * 180 / kPi, length(spot * (r + t.heightAt(spot)) - eye));
    // The line of the river: across it where it is nearest.
    const Vec3d E = normalized(cross(Vec3d(0, 0, 1), spot)), Nn = cross(spot, E); double best = 1e18; Vec3d at = spot; for (int j = -40; j <= 40; ++j) { for (int i = -40; i <= 40; ++i) { const Vec3d d = normalized(spot + (E * (i * 25.) + Nn * (j * 25.)) * (1 / r)); const TerrainSample s = t.sampleAt(d, 5.); if (s.riverHalfM > 0 && s.riverMiddleM < best) { best = s.riverMiddleM; at = d; } } }
    const TerrainSample m = t.sampleAt(at, 2.); std::printf("nearest river %.0f m from its middle, half width %.1f m, plain half %.0f m; lat %.5f lon %.5f, water %.1f, ground %.1f\n", best, m.riverHalfM, m.riverPlainHalfM, std::asin(at.z) * 180 / kPi, std::atan2(at.y, at.x) * 180 / kPi, m.waterHeightM, m.heightM);
    const Vec3d dirs[4] = {E, Nn, normalized(E + Nn), normalized(E - Nn)}; const char* what[4] = {"east", "north", "northeast", "southeast"}; const double wide = argc > 9 ? num(9) : 400;
    for (int k = 0; k < 4; ++k) { std::printf("%s\n", what[k]); for (double w : {2., 30., 61., 122.}) { std::printf(" asked at %3.0f m:", w); for (int i = -8; i <= 8; ++i) { std::printf(" %6.0f", t.heightAt(normalized(at + dirs[k] * (i * wide / 8 / r)), w)); } std::printf("\n"); } }
}
