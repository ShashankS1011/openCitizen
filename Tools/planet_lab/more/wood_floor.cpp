// What grows on the floor of a wood on Arden: wood_floor <out.ppm> lat lon span_m. Map from above: roof dark, light bright; fern green, tuft yellow, herb blue, shrub
// red, young tree white. Prints counts for every kind by the light they stand in, and the stones round about.
#include "PlanetCrags.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <set>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 5) { return 1; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); if (std::getenv("PRIOR")) { q.soilHidesStones = 0.0; } t.setNature(map, q);
    const double k = kPi / 180, la = std::atof(argv[2]) * k, lo = std::atof(argv[3]) * k, span = std::atof(argv[4]), r = p.radiusM;
    const Vec3d at(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), at)), n = cross(at, e);
    const int w = 700; std::vector<unsigned char> img(size_t(w * w * 3));
    double lit[4] = {0, 0, 0, 0};
    for (int y = 0; y < 70; ++y) { for (int x = 0; x < 70; ++x) {
        const FloorLight f = floorLightAt(t, normalized(at + (e * ((x + .5) / 70 - .5) + n * (.5 - (y + .5) / 70)) * (span / r)));
        lit[f.wood <= 0 ? 3 : f.light < .3 ? 0 : f.light < .6 ? 1 : 2] += 1.0 / 49.0;
        for (int b = 0; b < 100; ++b) { const size_t o = size_t(((y * 10 + b / 10) * w + x * 10 + b % 10) * 3); img[o] = img[o + 1] = img[o + 2] = (unsigned char)(30 + 90 * f.light); if (f.wood <= 0) { img[o] = 110; img[o + 1] = 100; img[o + 2] = 80; } }
    } }
    std::printf("floor: dark %.0f%%, half light %.0f%%, light %.0f%%, no tree near %.0f%%\n", lit[0], lit[1], lit[2], lit[3]);
    const auto each = [&](double edge, auto&& run) { std::set<uint64_t> done; const int level = levelForEdgeLength(r, edge); const int m = int(span / (edge * .4)) + 2;
        for (int y = 0; y <= m; ++y) { for (int x = 0; x <= m; ++x) { const NodeId c = nodeContaining(normalized(at + (e * (double(x) / m - .5) + n * (double(y) / m - .5)) * (span / r)), level); if (done.insert(packNodeId(c)).second) { run(c); } } } return done.size(); };
    const unsigned char ink[5][3] = {{60, 220, 60}, {230, 210, 60}, {90, 130, 255}, {240, 70, 50}, {255, 255, 255}};
    for (int kind = 0; kind < int(WoodPlant::Count); ++kind) {
        const WoodPlantHabit& h = habitOf(static_cast<WoodPlant>(kind)); int count = 0, by[3] = {0, 0, 0}; double tall = 0; std::vector<ScatterInstance> all;
        const auto from = std::chrono::steady_clock::now(); const size_t nodes = each(h.nodeEdgeM, [&](const NodeId& c) { scatterWoodFloor(t, c, static_cast<WoodPlant>(kind), all); }); const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - from).count();
        for (const ScatterInstance& i : all) { const Vec3d d = normalized(i.position) - at; const double x = dot(d, e) * r / span + .5, y = .5 - dot(d, n) * r / span; if (x < 0 || y < 0 || x >= 1 || y >= 1) { continue; }
            ++count; tall += i.scale; const double l = floorLightAt(t, normalized(i.position)).light; ++by[l < .3 ? 0 : l < .6 ? 1 : 2];
            const int s = kind == 3 ? 3 : kind == 4 ? 2 : kind == 0 ? 2 : 1; for (int b = -s; b <= s; ++b) { for (int a = -s; a <= s; ++a) { const int X = int(x * w) + a, Y = int(y * w) + b; if (X < 0 || Y < 0 || X >= w || Y >= w) { continue; } const size_t o = size_t((Y * w + X) * 3); for (int c = 0; c < 3; ++c) { img[o + size_t(c)] = ink[kind][c]; } } } }
        std::printf("%-11s %6d (%.1f on 100 m²), %.2f m on average; dark %d, half %d, light %d; %.1f ms a node\n", h.layer, count, count * 1.0e2 / (span * span), tall / std::max(count, 1), by[0], by[1], by[2], ms / double(nodes));
    }
    for (const FieldSize size : {FieldSize::Great, FieldSize::Middle, FieldSize::Small}) { std::vector<CragPiece> rocks; each(fieldNodeEdgeM(size), [&](const NodeId& c) { scatterFieldRocks(t, c, size, rocks); }); int inside = 0; for (const CragPiece& c : rocks) { const Vec3d d = normalized(c.position) - at; inside += std::fabs(dot(d, e)) * r < span / 2 && std::fabs(dot(d, n)) * r < span / 2; } std::printf("stones of size %d: %d\n", int(size), inside); }
    // The leaves of the litter that are sorrel, as an eye there sees them: <out.ppm>.eye.ppm, heading in argv[5], 1.72 m up, 78 degrees across.
    if (argc > 5) { const int W = 1500, H = 844; std::vector<unsigned char> eye(size_t(W * H * 3), 20); const double turn = std::atof(argv[5]) * k, f = W / 2 / std::tan(39 * k); const Vec3d ahead = n * std::cos(turn) + e * std::sin(turn), right = e * std::cos(turn) - n * std::sin(turn), from = at * (r + t.heightAt(at) + 1.72);
        std::vector<ForestFloorItem> lies; each(19.0, [&](const NodeId& c) { std::vector<ForestFloorItem> some; scatterForestFloor(t, c, true, some, true); lies.insert(lies.end(), some.begin(), some.end()); }); int sorrel = 0;
        for (const ForestFloorItem& i : lies) { const bool s = i.form.variant + 1 == FloorSpeciesCount; const Vec3d d = i.form.position - from; const double z = dot(d, ahead); if (z < .5) { continue; } const int X = int(W / 2 + f * dot(d, right) / z), Y = int(H / 2 - f * dot(d, at) / z), big = int(std::max(1.0, .10 * f / z)); sorrel += s; for (int b = -big / 2; b <= big / 2; ++b) { for (int a = -big; a <= big; ++a) { if (X + a < 0 || Y + b < 0 || X + a >= W || Y + b >= H) { continue; } unsigned char* o = &eye[size_t(((Y + b) * W + X + a) * 3)]; if (s) { o[0] = 90; o[1] = 230; o[2] = 140; } else if (o[1] < 100) { o[0] = 90; o[1] = 70; o[2] = 40; } } } }
        std::printf("litter ahead %zu, of it sorrel %d\n", lies.size(), sorrel); FILE* g = std::fopen((std::string(argv[1]) + ".eye.ppm").c_str(), "wb"); if (g) { std::fprintf(g, "P6 %d %d 255\n", W, H); std::fwrite(eye.data(), 1, eye.size(), g); std::fclose(g); } }
    FILE* f = std::fopen(argv[1], "wb"); if (!f) { return 1; } std::fprintf(f, "P6 %d %d 255\n", w, w); std::fwrite(img.data(), 1, img.size(), f); std::fclose(f);
}
