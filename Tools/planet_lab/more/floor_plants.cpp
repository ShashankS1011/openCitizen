// floor_plants <out.ppm> <lat> <lon> [<reach m>]: the low plants of a square seen from above, each in its colour (heather violet, bilberry green, fern pale), trees' shade behind;
// prints the share of the floor each covers. LAB_OLD=1: without the beds of the grown woods.
#include "PlanetUndergrowth.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetForest.h"
#include "PlanetScatter.h"
#include "PlanetWoodland.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 4) { return 2; }
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/arden/" + std::string(natureFile("arden")))) { return 1; }
    NatureParams rules; natureOf("arden", rules); if (std::getenv("LAB_OLD")) { rules.oldWoods = 0.0; } t.setNature(map, rules); const double r = p.radiusM, deg = 3.14159265358979 / 180;

    const double la = std::atof(argv[2]) * deg, lo = std::atof(argv[3]) * deg, reach = argc > 4 ? std::atof(argv[4]) : 40.0; const int w = 700;
    const Vec3d c(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), c)), n = cross(c, e);
    std::vector<int> what(static_cast<size_t>(w * w), -1); std::vector<double> shade(what.size());
    static const ScatterLayer forest = forestLayer();
    for (int j = 0; j < w; ++j) { for (int i = 0; i < w; ++i) { if (i % 4 || j % 4) { continue; }
        const Vec3d d = normalized(c * r + e * ((i + .5 - w / 2.0) * 2 * reach / w) + n * ((w / 2.0 - j - .5) * 2 * reach / w)); const TerrainSample s = t.sampleAt(d); const double q = scatterDensityAt(t, forest, d, s, t.slopeDegAt(d, 2.0));
        for (int y = j; y < j + 4 && y < w; ++y) { for (int x = i; x < i + 4 && x < w; ++x) { shade[static_cast<size_t>(y * w + x)] = q; } } } }
    const double wide[] = {0.55, 0.62, 1.1};
    int count[3] = {};
    for (int k = 0; k < 3; ++k) {
        const LowPlantHabit& h = habitOf(static_cast<LowPlant>(k)); const int level = levelForEdgeLength(r, h.nodeEdgeM); std::vector<NodeId> done;
        for (double y = -reach; y <= reach; y += h.nodeEdgeM * 0.4) { for (double x = -reach; x <= reach; x += h.nodeEdgeM * 0.4) {
            const NodeId node = nodeContaining(normalized(c * r + e * x + n * y), level); bool known = false; for (const NodeId& o : done) { known |= o == node; } if (known) { continue; } done.push_back(node);
            std::vector<ScatterInstance> out; scatterLowPlants(t, node, static_cast<LowPlant>(k), out);
            for (const ScatterInstance& o : out) { const double px = (dot(o.position, e) / reach + 1) * w / 2, py = (1 - dot(o.position, n) / reach) * w / 2, q = 0.5 * wide[k] * static_cast<double>(o.scale) * w / (2 * reach); if (px < 0 || py < 0 || px >= w || py >= w) { continue; } ++count[k];
                for (int v = std::max(0, static_cast<int>(py - q)); v <= std::min(w - 1, static_cast<int>(py + q)); ++v) { for (int u = std::max(0, static_cast<int>(px - q)); u <= std::min(w - 1, static_cast<int>(px + q)); ++u) { if ((u - px) * (u - px) + (v - py) * (v - py) <= q * q) { what[static_cast<size_t>(v * w + u)] = k; } } } } } } }
    double share[4] = {}; for (int k : what) { share[k + 1] += 100.0 / (w * w); }
    std::printf("bilberry %d plants %.0f %% | heather %d, %.0f %% | fern %d, %.0f %% | left for grass, moss, litter %.0f %%\n", count[1], share[2], count[0], share[1], count[2], share[3], share[0]);
    std::FILE* f = std::fopen(argv[1], "wb"); std::fprintf(f, "P6\n%d %d\n255\n", w, w); static const int rgb[4][3] = {{104, 82, 62}, {140, 90, 130}, {70, 125, 60}, {165, 190, 95}};
    for (size_t i = 0; i < what.size(); ++i) { for (int q = 0; q < 3; ++q) { std::fputc(static_cast<int>(rgb[what[i] + 1][q] * (1 - .45 * shade[i])), f); } } std::fclose(f);
}
