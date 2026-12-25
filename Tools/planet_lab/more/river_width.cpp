// How wide a river shows on tiles of every fineness: the water on the mesh and what the ground's picture draws, against its true width.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
using namespace planet;
int main() {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(std::string("Content/Terrain/Stamps/arden/") + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature());
    const double R = p.radiusM; struct Place { Vec3d at, across; double half; }; std::vector<Place> places;
    const int N = 60000;
    for (int i = 0; i < N && places.size() < 60; ++i) {
        const int k = static_cast<int>((i * 7919ll) % N); const double z = 1 - (2. * k + 1) / N, q = std::sqrt(1 - z * z), w = k * 2.399963229728653; Vec3d d(q * std::cos(w), q * std::sin(w), z);
        TerrainSample s = t.sampleAt(d, 0.); if (s.riverHalfM < 3 || s.riverMiddleM > 900 || s.heightM < 20 || t.wildAt(d) < 1) { continue; }
        Vec3d way; for (int turn = 0; turn < 6 && s.riverMiddleM > .3; ++turn) {
            const Vec3d e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e); double best = s.riverMiddleM; Vec3d to = d;
            for (int a = 0; a < 48; ++a) { const Vec3d g = normalized(d + (e * std::cos(a * kPi / 24) + n * std::sin(a * kPi / 24)) * (s.riverMiddleM / R)); const double m = t.sampleAt(g, 0.).riverMiddleM; if (m < best) { best = m; to = g; } }
            if (best >= s.riverMiddleM) { break; } way = to - d; d = to; s = t.sampleAt(d, 0.); }
        if (s.riverMiddleM > 1 || length(way) <= 0 || s.waterHeightM < s.heightM || t.temperatureAt(d, s.heightM) < -5) { continue; }
        const Vec3d e = normalized(cross(Vec3d(0, 0, 1), d)), n = cross(d, e); double most = -1; Vec3d across; // (across: where the distance grows fastest)
        for (int a = 0; a < 24; ++a) { const Vec3d u = e * std::cos(a * kPi / 24) + n * std::sin(a * kPi / 24); const double g = t.sampleAt(normalized(d + u * (30 / R)), 0.).riverMiddleM + t.sampleAt(normalized(d - u * (30 / R)), 0.).riverMiddleM; if (g > most) { most = g; across = u; } }
        places.push_back({d, across, s.riverHalfM}); }
    std::printf("%zu rivers\ncell m   mesh  picture  together (of the true width: middle, lowest tenth, highest tenth)\n", places.size());
    for (double cell = .5; cell < 300; cell *= 2) { std::vector<double> all; double mesh = 0, drawn = 0;
        for (const Place& at : places) { const double reach = std::max(6 * at.half, 4 * cell), step = std::max(.1, reach / 1500); double m = 0, d = 0;
            for (double x = -reach; x < reach; x += step) { const Vec3d g = normalized(at.at + at.across * (x / R)); const TerrainSample s = t.sampleAt(g, 2 * cell);
                if (s.waterHeightM > kNoWaterM * .5 && s.waterHeightM > s.heightM) { m += step; } else { d += step * riverPainted(s.riverPlainHalfM, 2 * cell) * riverShare(t, g, s, .5 * cell); } }
            mesh += m / (2 * at.half); drawn += d / (2 * at.half); all.push_back((m + d) / (2 * at.half)); }
        std::sort(all.begin(), all.end()); std::printf("%6.1f   %.2f   %.2f    %.2f  %.2f  %.2f\n", cell, mesh / places.size(), drawn / places.size(), all[all.size() / 2], all[all.size() / 10], all[all.size() * 9 / 10]); }
}
