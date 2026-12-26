// Two bakes of Arden's country side by side: how far their heights, rivers and lakes are apart. Arguments: one file, the other.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <memory>
#include <vector>
using namespace planet;
int main(int, char** a) {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t[2] = {TerrainModel(p), TerrainModel(p)};
    for (int k = 0; k < 2; ++k) { auto m = std::make_shared<NatureMap>(); if (!m->load(a[k + 1])) { std::printf("cannot read %s\n", a[k + 1]); return 1; } t[k].setNature(m, ardenNature()); }
    std::vector<double> d; int wet = 0, shore = 0; const int N = 60000;
    for (int i = 0; i < N; ++i) { const double z = 1 - (2. * i + 1) / N, q = std::sqrt(1 - z * z), w = i * 2.399963229728653; const Vec3d u(q * std::cos(w), q * std::sin(w), z); const auto x = t[0].sampleAt(u, 0.), y = t[1].sampleAt(u, 0.); if (std::max(x.heightM, y.heightM) < 0) { continue; }
        d.push_back(std::fabs(x.heightM - y.heightM)); wet += x.underWater() != y.underWater(); shore += std::fabs(x.riverMiddleM - y.riverMiddleM) > 20 && std::min(x.riverMiddleM, y.riverMiddleM) < 300; }
    std::sort(d.begin(), d.end()); std::printf("%zu land points: height apart, middle %.3f m, 9 in 10 %.3f, 99 in 100 %.3f, most %.1f; wet in only one %d; another river nearby %d\n", d.size(), d[d.size() / 2], d[d.size() * 9 / 10], d[d.size() * 99 / 100], d.back(), wet, shore);
}
