// The same piece of land must have the same mean colour however finely its picture is drawn, or neighbouring tiles show as squares.
// tile_agree arden|kharis [lat lon]: tiles of three sizes at that place (or 60 places over the world), each drawn at 16 .. 256 points a side, against the finest.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetCubeSphere.h"
#include "PlanetGrassTiles.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 2) { return 1; }
    const std::string name = argv[1]; const bool arden = name == "arden"; TerrainParams p = arden ? makeEarthlikeParams(kArdenRadiusM, 42) : makeDesertParams(kKharisGroundM, 73);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + name + "/" + natureFile(name))) { return 1; } t.setNature(map, arden ? ardenNature() : kharisNature());
    std::vector<Vec3d> places; if (argc > 3) { const double la = std::atof(argv[2]) * kPi / 180, lo = std::atof(argv[3]) * kPi / 180; places.push_back(Vec3d(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la))); }
    else { for (int k = 0; k < 160 && places.size() < 60; ++k) { const double z = 1 - (2. * k + 1) / 160, q = std::sqrt(1 - z * z), a = k * 2.399963; const Vec3d d(q * std::cos(a), q * std::sin(a), z); if (t.wildAt(d) >= 1 && t.sampleAt(d, 0.).heightM > 5) { places.push_back(d); } } }
    for (const double edge : {600., 1200., 2400.}) { std::array<std::vector<double>, 4> off; std::array<double, 12> sum{}; std::vector<std::thread> hands; std::mutex mine; size_t next = 0; std::vector<std::pair<double, Vec3d>> worst;
        for (int w = 0; w < 12; ++w) { hands.emplace_back([&] { for (;;) { size_t k; { std::lock_guard<std::mutex> hold(mine); if (next >= places.size()) { return; } k = next++; }
            const NodeId node = nodeContaining(places[k], levelForEdgeLength(p.radiusM, edge)); std::array<std::array<double, 8>, 5> mean{}; int at = 0;
            for (const int size : {16, 32, 64, 128, 256}) { ChunkCountry c; buildChunkCountry(t, node, size, c, nullptr, nullptr); for (size_t i = 0; i < c.colour.size(); i += 4) { for (int j = 0; j < 3; ++j) { const double v = c.colour[i + j] / 255.; mean[at][j] += v * v; } mean[at][3] += c.colour[i + 3] / 255.; for (int j = 0; j < 4; ++j) { mean[at][4 + j] += c.layers[i + j] / 255.; } } for (double& v : mean[at]) { v /= c.colour.size() / 4; } ++at; }
            std::lock_guard<std::mutex> hold(mine); for (int a = 0; a < 4; ++a) { double most = 0; for (int j = 0; j < 3; ++j) { most = std::max(most, std::fabs(mean[a][j] / mean[4][j] - 1)); } off[a].push_back(most); if (a == 1) { worst.push_back({most, places[k]}); } }
            if (places.size() == 1) { for (int a = 0; a < 5; ++a) { std::printf("  tile %.0f m, %3d points (%.0f m each): colour %.3f %.3f %.3f canopy %.2f rock %.2f stones %.2f sand %.2f plants %.2f\n", edge, 16 << a, edge / (16 << a), mean[a][0], mean[a][1], mean[a][2], mean[a][3], mean[a][4], mean[a][5], mean[a][6], mean[a][7]); } } } }); }
        for (auto& h : hands) { h.join(); }
        std::printf("%s tiles of %.0f m: mean colour apart from the finest picture, per cent, middle / worst tenth / worst:", name.c_str(), edge);
        for (int a = 0; a < 4; ++a) { auto& v = off[a]; std::sort(v.begin(), v.end()); std::printf("   %d pts %.1f / %.1f / %.1f", 16 << a, 100 * v[v.size() / 2], 100 * v[v.size() * 9 / 10], 100 * v.back()); }
        std::sort(worst.begin(), worst.end(), [](const auto& a, const auto& b) { return a.first > b.first; }); std::printf("\n   worst at 32 points:"); for (size_t k = 0; k < worst.size() && k < 5; ++k) { const Vec3d& d = worst[k].second; std::printf("  %.1f %% at %.4f %.4f", 100 * worst[k].first, std::asin(d.z) * 180 / kPi, std::atan2(d.y, d.x) * 180 / kPi); } std::printf("\n"); }
}
