// (WHAT=1: the dunes alone, 2: how much sand there is; FINE=m) The land from above round one place, as heights (float32, first row = south edge): relief_at arden|kharis lat lon edge_m points out.f32
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 7) { std::printf("relief_at arden|kharis lat lon edge_m points out.f32\n"); return 1; }
    const std::string name = argv[1]; const bool arden = name == "arden"; const double lat = std::atof(argv[2]) * kPi / 180, lon = std::atof(argv[3]) * kPi / 180, edge = std::atof(argv[4]); const int n = std::atoi(argv[5]);
    TerrainParams p = arden ? makeEarthlikeParams(kArdenRadiusM, 42) : makeDesertParams(kKharisGroundM, 73);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + name + "/" + natureFile(name))) { return 1; } t.setNature(map, arden ? ardenNature() : kharisNature());
    const Vec3d up(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), e = normalized(cross(Vec3d(0, 0, 1), up)), no = cross(up, e);
    std::vector<float> h(static_cast<size_t>(n) * n); std::vector<std::thread> hands; const int many = 12;
    for (int w = 0; w < many; ++w) { hands.emplace_back([&, w] { for (int j = w; j < n; j += many) { for (int i = 0; i < n; ++i) {
        const double x = (double(i) / (n - 1) - .5) * edge, y = (double(j) / (n - 1) - .5) * edge; const Vec3d d = normalized(up + e * (x / p.radiusM) + no * (y / p.radiusM)); static const int what = std::getenv("WHAT") ? std::atoi(std::getenv("WHAT")) : 0; const double fine = std::getenv("FINE") ? std::atof(std::getenv("FINE")) : 0.0; const NatureSample m = t.natureAt(d, 0.0); h[static_cast<size_t>(j) * n + i] = static_cast<float>(what == 1 ? t.dunesLieAt(d, m.sandM, fine).sandM : what == 2 ? m.sandM : t.heightAt(d, fine)); } } }); }
    for (auto& hand : hands) { hand.join(); }
    FILE* f = std::fopen(argv[6], "wb"); if (!f) { return 1; } std::fwrite(h.data(), 4, h.size(), f); std::fclose(f); return 0;
}
