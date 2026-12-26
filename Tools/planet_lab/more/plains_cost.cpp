// What a picture of the ground, its plants' question and the low bushes cost with the marks of the plains and without: plains_cost
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include "PlanetUndergrowth.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <memory>
#include <string>
using namespace planet;
int main() {
    const std::string root = "Content/Terrain/Stamps/arden/"; TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest((root + "arden_stamps_manifest.json").c_str()); p.stampBank = bank;
    auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; }
    const auto now = [] { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
    for (int k = 0; k < 2; ++k) { TerrainModel t(p); NatureParams q; natureOf("arden", q); q.plains = k; t.setNature(map, q);
        for (const auto& [la, lo] : {std::pair{32.0, -141.42}, std::pair{34.8324, -161.4856}}) { const double a = la / 57.29578, b = lo / 57.29578; const Vec3d d(std::cos(a) * std::cos(b), std::cos(a) * std::sin(b), std::sin(a));
            std::printf("plains %d at %.1f %.1f:", k, la, lo); ChunkCountry c;
            for (int level : {6, 9, 12, 15}) { const double s = now(); buildChunkCountry(t, nodeContaining(d, level), 65, c); std::printf("  level %d %.1f ms", level, now() - s); }
            std::vector<ScatterInstance> o; size_t n = 0; const double s = now(); for (int i = 0; i < 16; ++i) { o.clear(); const double e = i * 64.0 / kArdenRadiusM; scatterLowPlants(t, nodeContaining(normalized(d + Vec3d(e, -e, e)), 14), LowPlant::Greasewood, o); n += o.size(); }
            std::printf("  bushes %zu in 16 cells, %.1f ms\n", n, now() - s); } }
}
