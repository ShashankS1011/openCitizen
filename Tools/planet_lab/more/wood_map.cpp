// A wood from straight above, every tree a lit round with its shadow, by kind: wood_map lat lon metres out.ppm [prior]. For the pattern of kinds, gaps and sizes only.
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include "PlanetQuadtree.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank; TerrainModel t(p);
    auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams q; natureOf("arden", q); if (argc > 5) { q.oldWoods = 0.0; } t.setNature(map, q);
    const double k = kPi / 180, la = std::atof(argv[1]) * k, lo = std::atof(argv[2]) * k, wide = std::atof(argv[3]);
    const Vec3d at(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), at)), n = cross(at, e);
    constexpr int W = 1100; std::vector<float> c(W * W * 3), tall(W * W, 0.0f); const double px = W / wide;
    for (int i = 0; i < W * W; ++i) { c[i * 3] = .075f; c[i * 3 + 1] = .080f; c[i * 3 + 2] = .030f; }
    std::vector<NodeId> nodes; nodesWithinRange(at, p.radiusM, levelForEdgeLength(p.radiusM, kStandNodeM), wide * 0.8, nodes);
    std::vector<StandTree> all; for (const NodeId& x : nodes) { scatterStands(t, x, all); }
    static constexpr float Col[6][3] = {{.012f, .019f, .012f}, {.030f, .036f, .013f}, {.040f, .052f, .013f}, {.044f, .058f, .018f}, {.026f, .032f, .020f}, {.022f, .036f, .011f}};
    const auto each = [&](auto&& f) { for (const StandTree& x : all) { const Vec3d d = x.at.position - at * length(x.at.position); f(x, W / 2 + dot(d, e) * px, W / 2 - dot(d, n) * px); } };
    each([&](const StandTree& x, double X, double Y) { if (x.dead) { return; } const double r = x.crownM * px, s = 0.55 * x.heightM * px; // shadow
        for (int j = int(Y - r); j <= Y + r + 1; ++j) { for (int i = int(X - r); i <= X + s + r + 1; ++i) { if (i < 0 || j < 0 || i >= W || j >= W) { continue; }
            if (std::hypot(std::max(0.0, std::fabs(i - X - s / 2) - s / 2), j - Y) < r && c[(j * W + i) * 3] > .02f) { for (int b = 0; b < 3; ++b) { c[(j * W + i) * 3 + b] *= .3f; } } } } });
    each([&](const StandTree& x, double X, double Y) { if (x.dead) { return; } const double r = std::max(0.6, x.crownM * px); const float own = .75f + .5f * float(x.at.variant % 97) / 97.0f;
        for (int j = int(Y - r); j <= Y + r + 1; ++j) { for (int i = int(X - r); i <= X + r + 1; ++i) { if (i < 0 || j < 0 || i >= W || j >= W) { continue; }
            const double a = (i - X) / r, b2 = (j - Y) / r, z = 1 - a * a - b2 * b2; if (z <= 0) { continue; } const float top = float(x.heightM * (0.6 + 0.4 * z)); if (top < tall[j * W + i]) { continue; } tall[j * W + i] = top;
            const float lit = float(std::max(0.12, 0.62 * std::sqrt(z) - 0.62 * a)) * own; for (int b = 0; b < 3; ++b) { c[(j * W + i) * 3 + b] = Col[int(x.wood)][b] * 1.5f * lit; } } } });
    FILE* f = std::fopen(argv[4], "wb"); std::fprintf(f, "P6 %d %d 255\n", W, W); for (float v : c) { std::fputc(int(255 * std::pow(std::min(1.0f, v * 3.6f), 1 / 2.2f)), f); } std::fclose(f);
    std::printf("%zu trees\n", all.size());
}
