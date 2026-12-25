// Prints the water's half width along a line on the ground, to look at one end of one stream. Arguments: lat lon heading metres-apart points.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
using namespace planet;
int main(int, char** v) { TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank; TerrainModel t(p); auto wild = std::make_shared<NatureMap>(); if (!wild->load(std::string("Content/Terrain/Stamps/arden/") + natureFile("arden"))) { return 1; } t.setNature(wild, ardenNature()); const double g = std::acos(-1.) / 180., la = std::atof(v[1]) * g, lo = std::atof(v[2]) * g, he = std::atof(v[3]) * g; const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), up)), way = cross(up, e) * std::cos(he) + e * std::sin(he);
    for (int i = 0; i < std::atoi(v[5]); ++i) { const auto s = t.sampleAt(normalized(up + way * (i * std::atof(v[4]) / t.radiusM())), 0.); std::printf("%6.0f m: river %.1f m away, half width %.2f m, ground %.1f, %s\n", i * std::atof(v[4]), double(s.riverDistanceM), double(s.riverHalfM), s.heightM, s.underWater() ? "wet" : "dry"); } }
