// counts [nodes [steps [only]]]: how many of everything the land places stand on a square kilometre, over the whole of Arden and of Kharis. Built once for either size
// of world (-DSPACE_FULL_SIZE_WORLDS=0 and =1) it says whether a change of size thinned something out: what is drawn by lot once to a tile does.
// steps: tiles so many levels coarser than the game's, on the same land. Whatever hangs on the tile and not on the ground then gives another number.
#include "PlanetCrags.h"
#include "PlanetMeadow.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetRushes.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include "PlanetUndergrowth.h"
#include "PlanetWoodland.h"
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <memory>
#include <random>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
namespace {
int coarser = 0;
const char* only = nullptr;
struct Kind { std::string name; double edgeM; bool wood; std::function<int(const TerrainModel&, const NodeId&)> count; };
void table(const char* world, const TerrainModel& t, const std::vector<Kind>& kinds, int most) {
    const double r = t.radiusM();
    std::mt19937_64 dice(20261225); std::normal_distribution<double> bell;
    std::vector<Vec3d> open, woods;
    for (int tried = 0; tried < 4000000 && (static_cast<int>(open.size()) < most || static_cast<int>(woods.size()) < most); ++tried) {
        const Vec3d d = normalized(Vec3d(bell(dice), bell(dice), bell(dice)));
        const TerrainSample s = t.sampleAt(d, 30.0);
        if (t.wildAt(d) < 1.0 || heightAboveWaterM(s) < 3.0) { continue; }
        if (static_cast<int>(open.size()) < most) { open.push_back(d); }
        if (t.params().living && static_cast<int>(woods.size()) < most && forestCoverAt(t, d, s, 8.0) > 0.6) { woods.push_back(d); }
        if (!t.params().living && static_cast<int>(open.size()) >= most) { break; }
    }
    for (const Kind& k : kinds) {
        if (only && k.name.find(only) == std::string::npos) { continue; }
        const std::vector<Vec3d>& at = k.wood ? woods : open; if (at.empty()) { continue; }
        const int level = levelForEdgeLength(r, k.edgeM) - coarser;
        std::vector<double> per(at.size()); std::atomic<size_t> next{0}; std::vector<std::thread> all;
        for (int w = 0; w < 12; ++w) {
            all.emplace_back([&] { for (size_t i; (i = next++) < at.size();) {
                const NodeId n = nodeContaining(at[i], static_cast<uint8_t>(level)); const double e = nodeEdgeLengthM(n, r); per[i] = k.count(t, n) * 1e6 / (e * e); } });
        }
        for (std::thread& w : all) { w.join(); }
        double sum = 0.0, square = 0.0; for (double p : per) { sum += p; square += p * p; }
        const double mean = sum / at.size(), off = std::sqrt(std::max(0.0, square / at.size() - mean * mean) / at.size());
        std::printf("%s|%s|%.1f|%.2f|%.2f\n", world, k.name.c_str(), nodeEdgeLengthM(NodeId{0, static_cast<uint8_t>(level), 0, 0}, r), mean, off); std::fflush(stdout);
    }
}
}
int main(int argc, char** argv) {
    const int most = argc > 1 ? std::atoi(argv[1]) : 3000; coarser = argc > 2 ? std::atoi(argv[2]) : 0; only = argc > 3 ? argv[3] : nullptr;
    for (const bool desert : {false, true}) {
        const std::string name = desert ? "kharis" : "arden", folder = "Content/Terrain/Stamps/" + name + "/";
        TerrainParams p = desert ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
        auto bank = std::make_shared<StampBank>(); bank->loadManifest(folder + name + "_stamps_manifest.json"); p.stampBank = bank;
        auto map = std::make_shared<NatureMap>(); if (!map->load(folder + std::string(natureFile(name.c_str())))) { std::printf("no map for %s\n", name.c_str()); return 1; }
        TerrainModel t(p); t.setNature(map, desert ? kharisNature() : ardenNature());
        std::vector<Kind> kinds;
        const char* sizes[] = {"rocks from 4 m", "rocks 1.5-4 m", "rocks 0.5-1.5 m", "whole outcrops"};
        for (int s = 0; s < 4; ++s) {
            const FieldSize size = static_cast<FieldSize>(s);
            kinds.push_back({sizes[s], fieldNodeEdgeM(size), false, [size](const TerrainModel& m, const NodeId& n) { std::vector<CragPiece> v; scatterFieldRocks(m, n, size, v); return static_cast<int>(v.size()); }});
        }
        for (const bool great : {false, true}) {
            kinds.push_back({great ? "cliff slabs, high walls" : "cliff pieces, low walls", great ? kGreatCragNodeM : kCragNodeM, false,
                [great](const TerrainModel& m, const NodeId& n) { std::vector<CragPiece> v; scatterCrags(m, n, v, great); return static_cast<int>(v.size()); }});
        }
        for (int k = 0; k < static_cast<int>(MeadowPlant::Count); ++k) {
            const MeadowPlant plant = static_cast<MeadowPlant>(k); const MeadowPlantHabit& habit = habitOf(plant);
            if (desert ? !habit.desert : !habit.living) { continue; }
            kinds.push_back({std::string("open land: ") + habit.layer, habit.nodeEdgeM, false,
                [plant](const TerrainModel& m, const NodeId& n) { std::vector<ScatterInstance> v; scatterMeadow(m, n, plant, v); return static_cast<int>(v.size()); }});
        }
        for (int k = 0; k < static_cast<int>(LowPlant::Count); ++k) {
            const LowPlant plant = static_cast<LowPlant>(k); const LowPlantHabit& habit = habitOf(plant);
            if (habit.desert != desert) { continue; }
            kinds.push_back({std::string("open land: ") + habit.layer, habit.nodeEdgeM, false,
                [plant](const TerrainModel& m, const NodeId& n) { std::vector<ScatterInstance> v; scatterLowPlants(m, n, plant, v); return static_cast<int>(v.size()); }});
        }
        if (!desert) {
            kinds.push_back({"open land: rushes on banks", 32.0, false, [](const TerrainModel& m, const NodeId& n) { std::vector<BankPlant> v; scatterRushes(m, n, v); return static_cast<int>(v.size()); }});
            kinds.push_back({"trees, all land", kStandNodeM, false, [](const TerrainModel& m, const NodeId& n) { std::vector<StandTree> v; scatterStands(m, n, v); return static_cast<int>(v.size()); }});
            kinds.push_back({"trees, in woods", kStandNodeM, true, [](const TerrainModel& m, const NodeId& n) { std::vector<StandTree> v; scatterStands(m, n, v); return static_cast<int>(v.size()); }});
            for (int k = 0; k < static_cast<int>(WoodPlant::Count); ++k) {
                const WoodPlant plant = static_cast<WoodPlant>(k);
                kinds.push_back({std::string("wood floor: ") + habitOf(plant).layer, habitOf(plant).nodeEdgeM, true,
                    [plant](const TerrainModel& m, const NodeId& n) { std::vector<ScatterInstance> v; scatterWoodFloor(m, n, plant, v); return static_cast<int>(v.size()); }});
            }
            for (uint32_t id : {10u, 11u, 12u}) {
                const ScatterLayer layer = meadowLayer(id);
                kinds.push_back({"older grass " + std::to_string(id), id == 10 ? 8.0 : id == 11 ? 16.0 : 32.0, false,
                    [layer](const TerrainModel& m, const NodeId& n) { std::vector<ScatterInstance> v; scatterNode(m, n, layer, v); return static_cast<int>(v.size()); }});
            }
        }
        table(name.c_str(), t, kinds, most);
    }
    return 0;
}
