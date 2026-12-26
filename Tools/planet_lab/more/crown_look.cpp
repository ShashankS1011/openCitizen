// The woods of a place from straight above, side by side: the trees that are planted there | the paint as it is | the paint with an age for each stand.
// crown_look <lat> <lon> <metres> <points> <out.ppm>. Below: how much each covers, how big its crowns are, and how uneven it is over squares of 60 and 240 m.
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetQuadtree.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
namespace hl {
using uint = uint32_t;
float lerp(float a, float b, float t) { return a + (b - a) * t; }
float saturate(float a) { return std::clamp(a, 0.0f, 1.0f); }
float clamp(float a, float lo, float hi) { return std::clamp(a, lo, hi); }
float smoothstep(float a, float b, float x) { const float t = saturate((x - a) / (b - a)); return t * t * (3.0f - 2.0f * t); }
using std::max; using std::sqrt;
struct Field { int n = 0; double half = 0, cell = 0; std::vector<float> v; // metres from the middle
    float at(double x, double y) const { const double a = std::clamp((x + half) / cell, 0., n - 1.001), b = std::clamp((y + half) / cell, 0., n - 1.001); const int i = int(a), j = int(b); const float s = float(a - i), t = float(b - j);
        const auto g = [&](int p, int q) { return v[size_t((j + q) * n + i + p)]; }; return lerp(lerp(g(0, 0), g(1, 0), s), lerp(g(0, 1), g(1, 1), s), t); } };
struct Asked { const Field& wood; double x, y, cellM; float often; float at(float u, float v) const { const float w = wood.at(x - double(u) * cellM, y - double(v) * cellM); return often > 0.f ? saturate(1.30f * (1.f - std::exp(-often * w))) : saturate(-often * w); } };
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wconversion"
#ifdef __clang__
#pragma clang diagnostic ignored "-Wfloat-conversion"
#pragma clang diagnostic ignored "-Wimplicit-float-conversion"
#pragma clang diagnostic ignored "-Wshadow"
#endif
#define CROWN_WOOD const Asked &wood,
#define CROWN_STANDS(u, v) wood.at(u, v)
#include "../../planet/far_crowns.hlsl"
#pragma GCC diagnostic pop
}
int main(int argc, char** argv) {
    if (argc < 6) { return 2; }
    const double la = std::atof(argv[1]) / 57.29578, lo = std::atof(argv[2]) / 57.29578, span = std::atof(argv[3]); const int px = std::atoi(argv[4]); const std::string root = "Content/Terrain/Stamps/arden/";
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature()); const double r = p.radiusM;
    const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), east = normalized(cross(Vec3d(0, 0, 1), up)), north = cross(up, east);
    const auto dir = [&](double x, double y) { return normalized(up * r + east * x + north * y); };
    std::vector<NodeId> nodes; nodesWithinRange(up, r, levelForEdgeLength(r, kStandNodeM), span * .75, nodes); std::vector<std::vector<StandTree>> found(nodes.size()); std::vector<std::thread> hands;
    for (int c = 0; c < 8; ++c) { hands.emplace_back([&, c] { for (size_t k = size_t(c); k < nodes.size(); k += 8) { scatterStands(t, nodes[k], found[k]); } }); } for (auto& h : hands) { h.join(); } hands.clear();
    struct One { double x, y, r, tone; }; std::vector<One> trees; for (const auto& f : found) { for (const StandTree& q : f) { const double x = dot(q.at.position, east), y = dot(q.at.position, north); if (std::fabs(x) < span * .55 && std::fabs(y) < span * .55 && !q.fallen && !q.dead) { trees.push_back({x, y, double(q.crownM), hashToUnit(mix64(q.at.variant))}); } } }
    hl::Field wood, age, gapped; for (hl::Field* f : {&wood, &age, &gapped}) { f->n = int(span * 1.1 / 9.) + 2; f->half = span * .55; f->cell = 9.; f->v.assign(size_t(f->n * f->n), 0.f); }
    const uint32_t seed = t.params().seed + 9100u; const auto standAt = [&](const Vec3d& d) { const double storm = gradientNoise3(d * (r / 430.0), seed + 1u) + 0.55 * gradientNoise3(d * (r / 130.0), seed + 2u); return planet::smoothstep(-0.42, 0.40, storm); };
    for (int c = 0; c < 8; ++c) { hands.emplace_back([&, c] { for (int j = c; j < wood.n; j += 8) { for (int i = 0; i < wood.n; ++i) { const Vec3d d = dir(i * 9. - wood.half, j * 9. - wood.half); const TerrainSample s = t.sampleAt(d); const SurfaceColour o = surfaceColourAt(t, d, s, t.slopeDegAt(d, 6.), 9.);
        wood.v[size_t(j * wood.n + i)] = float(o.canopy); const double old = standAt(d), gap = planet::smoothstep(0.16, 0.34, gradientNoise3(d * (r / 46.0), seed + 3u) + 0.35 * gradientNoise3(d * (r / 17.0), seed + 4u)) * planet::smoothstep(.45, .8, old); age.v[size_t(j * age.n + i)] = float(old); gapped.v[size_t(j * age.n + i)] = float(o.canopy * (1. - .72 * gap)); } } }); } for (auto& h : hands) { h.join(); } hands.clear();
    const int panels = 3; std::vector<float> high[panels], tone[panels], dark[panels]; for (int k = 0; k < panels; ++k) { high[k].assign(size_t(px * px), 0.f); tone[k] = high[k]; dark[k] = high[k]; }
    const double m = span / px;
    for (const One& q : trees) { const int reach = int(q.r * 1.4 / m) + 2, ci = int((q.x + span / 2) / m), cj = int((q.y + span / 2) / m); for (int j = std::max(0, cj - reach); j <= std::min(px - 1, cj + reach); ++j) { for (int i = std::max(0, ci - reach); i <= std::min(px - 1, ci + reach); ++i) {
        const double u = (i * m - span / 2 - q.x) / q.r, v = (j * m - span / 2 - q.y) / q.r, r2 = u * u + v * v; const float top = float((1 - r2) * q.r / 4.6); const size_t at = size_t(j * px + i); if (top > high[0][at]) { high[0][at] = top; tone[0][at] = float(q.tone); } dark[0][at] = std::max(dark[0][at], hl::saturate(float((1.33 - std::sqrt(r2)) / .33))); } } }
    const auto paint = [&](int k, double x, double y, double cell, float often, float least, size_t at) { const double qx = x / cell, qy = y / cell, bx = std::floor(qx), by = std::floor(qy); hl::FFarCrowns f; f.Grow(hl::Asked{k == 2 ? gapped : wood, x, y, cell, often}, int(bx) + 4000, int(by) + 4000, float(qx - bx), float(qy - by), float(cell), 1.f, 0.f, 1.f, 1.f, least, 1);
        const float top = f.high * float(cell / 7.6); if (top > high[k][at]) { high[k][at] = top; tone[k][at] = f.lotA; } dark[k][at] = std::max(dark[k][at], f.shade); };
    for (int c = 0; c < 8; ++c) { hands.emplace_back([&, c] { for (int j = c; j < px; j += 8) { for (int i = 0; i < px; ++i) { const double x = i * m - span / 2, y = j * m - span / 2; const size_t at = size_t(j * px + i); paint(1, x, y, 7.6, .45f, .26f, at);
        // Three sizes of tree at a time, by the age of the stand: its own, what grows up between them, and those that come next.
        const float a = age.at(x, y), step = 3.f * a, low = std::floor(std::min(step, 2.999f)), part = step - low, full = -CROWN_AGES * hl::lerp(.55f, 1.f, hl::saturate(step)); const double sizes[] = {S0, S1, S2, S3}; const int q = int(low);
        if (q > 0) { paint(2, x, y, sizes[q - 1], full * (1.f - part), .30f, at); } paint(2, x, y, sizes[q], full, .33f, at); paint(2, x, y, sizes[q + 1], full * part, .36f, at);
        } } }); } for (auto& h : hands) { h.join(); }
    FILE* o = std::fopen(argv[5], "wb"); std::fprintf(o, "P6\n%d %d\n255\n", px * panels, px); for (int j = px - 1; j >= 0; --j) { for (int k = 0; k < panels; ++k) { for (int i = 0; i < px; ++i) { const size_t at = size_t(j * px + i); const float h = high[k][at], g = i + 2 < px && j + 2 < px ? (high[k][at] - high[k][size_t((j + 2) * px + i + 2)]) : 0.f;
        const float open = 118.f * (1.f - .45f * dark[k][at] * (h > 0 ? 0.f : 1.f)), leaf = (34.f + 60.f * hl::saturate(h)) * hl::lerp(.7f, 1.3f, tone[k][at]) * hl::clamp(1.f + 1.6f * g, .5f, 1.6f), e = hl::saturate(h / .05f), lum = hl::lerp(open, leaf, e); const float rgb[3] = {lum * hl::lerp(1.f, .86f, e), lum * 1.02f, lum * hl::lerp(.62f, .6f, e)}; for (const float q : rgb) { std::fputc(int(hl::clamp(q, 0.f, 255.f)), o); } } } } std::fclose(o);
    std::vector<double> rs; for (const One& q : trees) { rs.push_back(q.r); } std::sort(rs.begin(), rs.end()); if (!rs.empty()) { std::printf("%zu trees, %.0f to the hectare, crowns (radius) a tenth %.1f, half %.1f, nine tenths %.1f m\n", rs.size(), rs.size() / std::pow(span * 1.1 / 100, 2), rs[rs.size() / 10], rs[rs.size() / 2], rs[rs.size() * 9 / 10]); }
    double mean = 0; for (const float q : wood.v) { mean += double(q); } std::printf("cover on the map %.2f\n", mean / double(wood.v.size()));
    for (int k = 0; k < panels; ++k) { double all = 0; for (const float h : high[k]) { all += h > 0; } std::printf("%s: covers %.2f", k == 0 ? "trees" : k == 1 ? "paint now" : "paint with ages", all / double(px * px));
        for (const double sq : {60., 240.}) { const int w = int(sq / m); double n = 0, a = 0, b = 0; for (int j = 0; j + w <= px; j += w) { for (int i = 0; i + w <= px; i += w) { double s = 0; for (int q = 0; q < w; ++q) { for (int e = 0; e < w; ++e) { s += high[k][size_t((j + q) * px + i + e)] > 0; } } s /= double(w * w); ++n; a += s; b += s * s; } } std::printf(", uneven over %.0f m %.3f", sq, std::sqrt(std::max(0., b / n - a * a / n / n))); }
        std::printf("\n"); }
}
