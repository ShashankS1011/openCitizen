// Does anything stand on the skyline? From random places of the open lowland, eye 1.7 m up: the highest thing seen round about, 60 m to 15 km off, in degrees over the level.
// skyline arden|kharis [places]. NOHILLS=1: without the hills of the lowland. LIST=1: each place.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    const std::string w = argc > 1 ? argv[1] : "arden", root = "Content/Terrain/Stamps/" + w + "/"; const bool dry = w == "kharis"; const int many = argc > 2 ? std::atoi(argv[2]) : 1500;
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + w + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(w.c_str()))) { return 1; } NatureParams q; natureOf(w.c_str(), q); if (std::getenv("NOHILLS")) { q.hills = 0; } t.setNature(map, q);
    const double r = p.radiusM; constexpr int kRound = 48; struct Seen { double top = 0, share = 0, rough = 0, way = 0; bool land = false; }; std::vector<Seen> all(static_cast<size_t>(many)); std::vector<std::thread> hands; const int crew = 8;
    for (int h = 0; h < crew; ++h) { hands.emplace_back([&, h] { for (int k = h; k < many; k += crew) {
        const double z = 1 - 2 * (k + .5) / many, a = k * 2.399963, fl = std::sqrt(1 - z * z); const Vec3d d(fl * std::cos(a), fl * std::sin(a), z); const NatureSample m = t.natureAt(d, 0.);
        if (t.wildAt(d) < 1 || m.heightM < 8 || m.rugged > .10 || (dry && m.sandM > 3)) { continue; }
        const TerrainSample s = t.sampleAt(d); if (s.underWater()) { continue; } const double eye = s.heightM + 1.7; const Vec3d e = normalized(cross(Vec3d(.1, .2, .97), d)), n = cross(d, e); double line[kRound], mean = 0; Seen& o = all[static_cast<size_t>(k)];
        for (int i = 0; i < kRound; ++i) { const double b = 2 * kPi * i / kRound; double top = -9; for (double x = 60; x < 15000; x *= 1.09) { const double high = std::max(0., t.heightAt(normalized(d + (e * std::cos(b) + n * std::sin(b)) * (x / r)), x * .02)); top = std::max(top, (high - eye - x * x / (2 * r)) / x); }
            line[i] = std::atan(top) * 57.2958; if (line[i] > o.top) { o.top = line[i]; o.way = 360. * i / kRound; } o.share += (line[i] > 1.5) / double(kRound); mean += line[i] / kRound; }
        for (const double v : line) { o.rough += (v - mean) * (v - mean) / kRound; } o.rough = std::sqrt(o.rough); o.land = true;
        if (std::getenv("LIST")) { std::printf("%.4f %.4f top %.2f share %.2f way %.0f\n", std::asin(d.z) * 57.29578, std::atan2(d.y, d.x) * 57.29578, o.top, o.share, o.way); }
    } }); } for (auto& h : hands) { h.join(); }
    std::vector<double> top, rough; double over = 0, sixth = 0; for (const Seen& o : all) { if (o.land) { top.push_back(o.top); rough.push_back(o.rough); over += o.top > 1.5; sixth += o.share > 1. / 6; } } std::sort(top.begin(), top.end()); std::sort(rough.begin(), rough.end()); const size_t n = top.size(); if (n < 10) { return 1; }
    std::printf("%-8s %4zu places: skyline over 1.5 deg somewhere %3.0f %%, over a sixth of the round %3.0f %%; highest thing %.1f (%.1f..%.1f) deg; spread along the line %.2f deg\n", w.c_str(), n, 100 * over / n, 100 * sixth / n, top[n / 2], top[n / 10], top[n * 9 / 10], rough[n / 2]);
}
