// The shore as the drawn tiles have it, from straight above: coast_look <out.ppm> <lat> <lon> <km up> [<lat of the eye's place> <lon>]
// Three maps beside each other: the land itself, the tiles without and with finer coasts; and how many tiles each takes, how much of the picture is wrong.
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <thread>
#include <unordered_map>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 5) { return 1; }
    const double r = kArdenRadiusM, deg = 3.14159265358979 / 180.0, up = std::atof(argv[4]) * 1000.0;
    TerrainParams p = makeEarthlikeParams(r, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); t.setNature(map, q);
    const auto at = [&](double lat, double lon) { return Vec3d(std::cos(lat * deg) * std::cos(lon * deg), std::cos(lat * deg) * std::sin(lon * deg), std::sin(lat * deg)); };
    const Vec3d c = at(std::atof(argv[2]), std::atof(argv[3])), eye = argc > 6 ? at(std::atof(argv[5]), std::atof(argv[6])) : c;
    const Vec3d east = normalized(cross(Vec3d(0, 0, 1), c)), north = cross(c, east);
    LodParams lod; lod.radiusM = r; lod.maxHeightM = t.maxHeightM(); lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.0); lod.splitDistanceFactor = 1.3;
    const int w = 700; const double span = 1.5 * up, ground = std::max(0.0, t.heightAt(eye));
    std::vector<uint8_t> image(static_cast<size_t>(w * w * 9)); std::vector<double> truth(static_cast<size_t>(w * w)); size_t wrong[2] = {}, tiles[2] = {};
    const auto rows = [&](const auto& f) { std::vector<std::thread> hands; const int m = 14; for (int k = 0; k < m; ++k) { hands.emplace_back([&, k] { for (int y = k; y < w; y += m) { f(y); } }); } for (auto& h : hands) { h.join(); } };
    const auto dirOf = [&](int x, int y) { return normalized(c * r + east * ((x + .5) / w - .5) * span - north * ((y + .5) / w - .5) * span); };
    const auto put = [&](int part, int x, int y, double h) { uint8_t* o = &image[static_cast<size_t>((y * w * 3 + part * w + x) * 3)]; const double v = h < 0 ? 0 : std::min(1.0, h / 300.0); o[0] = static_cast<uint8_t>(h < 0 ? 40 : 110 + 100 * v); o[1] = static_cast<uint8_t>(h < 0 ? 80 : 130 + 70 * v); o[2] = static_cast<uint8_t>(h < 0 ? 130 : 80 + 90 * v); };
    rows([&](int y) { for (int x = 0; x < w; ++x) { const double h = t.heightAt(dirOf(x, y), span / w * 2); truth[static_cast<size_t>(y * w + x)] = h; put(0, x, y, h); } });
    for (int turn = 0; turn < 2; ++turn) {
        lod.coast = turn ? &map->coast() : nullptr; if (const char* s = std::getenv("COAST")) { lod.coastDistanceFactor = std::atof(s); } if (const char* s = std::getenv("FINEST")) { lod.coastFinestM = std::atof(s); }
        std::vector<NodeId> leaves; selectLeaves(eye * (r + ground + up), ground, lod, leaves); tiles[turn] = leaves.size();
        std::unordered_map<uint64_t, int> held; for (size_t i = 0; i < leaves.size(); ++i) { held.emplace(packNodeId(leaves[i]), static_cast<int>(i)); }
        std::vector<ChunkMesh> mesh(leaves.size()); std::vector<uint8_t> want(leaves.size()); std::vector<int> of(static_cast<size_t>(w * w), -1);
        for (int y = 0; y < w; ++y) { for (int x = 0; x < w; ++x) { for (int l = 4; l <= lod.maxLevel; ++l) { const auto f = held.find(packNodeId(nodeContaining(dirOf(x, y), l))); if (f != held.end()) { of[static_cast<size_t>(y * w + x)] = f->second; want[static_cast<size_t>(f->second)] = 1; break; } } } }
        { std::vector<std::thread> hands; for (int k = 0; k < 14; ++k) { hands.emplace_back([&, k] { for (size_t i = static_cast<size_t>(k); i < leaves.size(); i += 14) { if (want[i]) { buildChunkMesh(t, leaves[i], strataLandscape(t, leaves[i]), mesh[i]); } } }); } for (auto& h : hands) { h.join(); } }
        for (int y = 0; y < w; ++y) { for (int x = 0; x < w; ++x) {
            const int k = of[static_cast<size_t>(y * w + x)]; if (k < 0) { continue; }
            const NodeId& n = leaves[static_cast<size_t>(k)]; const ChunkMesh& m = mesh[static_cast<size_t>(k)]; const Vec3d d = dirOf(x, y); const FaceUv f = directionToFaceUv(d); const NodeBounds b = nodeBounds(n);
            const int res = strataLandscape(t, n).resolution, side = res + 1; const double u = clampd((f.u - b.u0) / b.size, 0, .99999) * res, v = clampd((f.v - b.v0) / b.size, 0, .99999) * res; const int i = static_cast<int>(u), j = static_cast<int>(v); const double a = u - i, e = v - j;
            const auto high = [&](int g, int h) { return length(toDouble(m.positions[static_cast<size_t>((j + h) * side + i + g)]) + m.origin) - r; };
            const double h = a + e < 1 ? high(0, 0) + a * (high(1, 0) - high(0, 0)) + e * (high(0, 1) - high(0, 0)) : high(1, 1) + (1 - a) * (high(0, 1) - high(1, 1)) + (1 - e) * (high(1, 0) - high(1, 1));
            put(turn + 1, x, y, h); wrong[turn] += (h < 0) != (truth[static_cast<size_t>(y * w + x)] < 0); } }
    }
    std::FILE* f = std::fopen(argv[1], "wb"); std::fprintf(f, "P6 %d %d 255\n", w * 3, w); std::fwrite(image.data(), 1, image.size(), f); std::fclose(f);
    std::printf("%.0f km up: tiles %zu -> %zu, wrong side of the shore %.2f -> %.2f %% of the picture\n", up / 1000, tiles[0], tiles[1], 100.0 * static_cast<double>(wrong[0]) / (w * w), 100.0 * static_cast<double>(wrong[1]) / (w * w));
}
