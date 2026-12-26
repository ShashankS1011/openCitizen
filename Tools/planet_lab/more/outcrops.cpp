// Where outcrops stand and how large they are: outcrops arden|kharis [places]: how many great blocks within 1 km of random open places, and the places with the most.
#include "PlanetCrags.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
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
    const std::string w = argc > 1 ? argv[1] : "arden", root = "Content/Terrain/Stamps/" + w + "/"; const bool dry = w == "kharis"; const int many = argc > 2 ? std::atoi(argv[2]) : 400;
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + w + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(w.c_str()))) { return 1; } NatureParams q; natureOf(w.c_str(), q); t.setNature(map, q);
    const double r = p.radiusM; const int pillar = 10; struct Seen { int count = -1, far = 0; double wide = 0, lat = 0, lon = 0; Vec3d at; }; std::vector<Seen> all(static_cast<size_t>(many)); std::vector<std::thread> hands; const int crew = 8;
    for (int h = 0; h < crew; ++h) { hands.emplace_back([&, h] { for (int k = h; k < many; k += crew) {
        const double z = 1 - 2 * (k + .5) / many, a = k * 2.399963, fl = std::sqrt(1 - z * z); const Vec3d d(fl * std::cos(a), fl * std::sin(a), z); const NatureSample m = t.natureAt(d, 0.);
        if (t.wildAt(d) < 1 || m.heightM < 8 || m.rugged > .10) { continue; } Seen& o = all[static_cast<size_t>(k)]; o.count = 0;
        std::vector<NodeId> nodes; nodesWithinRange(d, r, levelForEdgeLength(r, fieldNodeEdgeM(FieldSize::Great)), 1000., nodes); std::vector<CragPiece> found; for (const NodeId& c : nodes) { scatterFieldRocks(t, c, FieldSize::Great, found); scatterFieldRocks(t, c, FieldSize::Body, found); }
        for (const CragPiece& c : found) { if (c.form < pillar) { continue; } ++o.count; const double wide = c.scale * fieldForms(false)[static_cast<size_t>(c.form)].widthM; if (wide > o.wide) { o.wide = wide; o.at = normalized(c.position); } }
        nodes.clear(); found.clear(); nodesWithinRange(d, r, levelForEdgeLength(r, fieldNodeEdgeM(FieldSize::Body)), 10000., nodes); for (const NodeId& c : nodes) { scatterFieldRocks(t, c, FieldSize::Body, found); }
        o.far = static_cast<int>(std::count_if(found.begin(), found.end(), [](const CragPiece& c) { return c.form >= 14; }));
        o.lat = std::asin(o.at.z) * 57.29578; o.lon = std::atan2(o.at.y, o.at.x) * 57.29578;
    } }); } for (auto& h : hands) { h.join(); }
    int land = 0, some = 0; std::vector<int> wide; std::vector<Seen> best; for (const Seen& o : all) { if (o.count >= 0) { ++land; wide.push_back(o.far); some += o.count > 0; if (o.count > 0) { best.push_back(o); } } } std::sort(best.begin(), best.end(), [](const Seen& a, const Seen& b) { return a.count > b.count; });
    std::printf("%s: %d open places, an outcrop within 1 km of %.0f %%, great blocks there: median %d\n", w.c_str(), land, 100. * some / std::max(1, land), best.empty() ? 0 : best[best.size() / 2].count);
    std::sort(wide.begin(), wide.end()); std::printf("  within 10 km (314 km2): none at %.0f %% of the places; at a quarter, half, three quarters, nine tenths of them up to %d, %d, %d, %d outcrops\n", 100. * static_cast<double>(std::count(wide.begin(), wide.end(), 0)) / std::max(1, land), wide[wide.size() / 4], wide[wide.size() / 2], wide[wide.size() * 3 / 4], wide[wide.size() * 9 / 10]);
    for (size_t k = 0; k < best.size(); k += std::max<size_t>(1, best.size() / 10)) { std::printf("  %.5f %.5f  %d blocks, the widest %.1f m\n", best[k].lat, best[k].lon, best[k].count, best[k].wide); }
}
