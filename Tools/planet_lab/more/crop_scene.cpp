// The ground round the largest outcrop near a place, and every rock of it, for a picture in Blender: crop_scene <lat> <lon> <reach m> <out.bin>
// (Written: outcrop length, n, half; n*n heights over the outcrop's foot, x along it, y towards its back; stands: count, then x y z height kind; pieces: count, then form, 12 numbers.)
#include "PlanetCrags.h"
#include "PlanetCubeSphere.h"
#include "PlanetMeadow.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetStands.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <thread>
#include <tuple>
#include <utility>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 5) { return 2; }
    const std::string root = "Content/Terrain/Stamps/arden/"; const double la = std::atof(argv[1]) / 57.29578, lo = std::atof(argv[2]) / 57.29578, reach = std::atof(argv[3]);
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile("arden"))) { return 1; } t.setNature(map, ardenNature());
    const double r = p.radiusM; const Vec3d from(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    const auto gather = [&](FieldSize size, const Vec3d& at, double far) { std::vector<NodeId> nodes; nodesWithinRange(at, r, levelForEdgeLength(r, fieldNodeEdgeM(size)), far, nodes); std::vector<CragPiece> found; for (const NodeId& n : nodes) { scatterFieldRocks(t, n, size, found); } return found; };
    const CragPiece* best = nullptr; double least = -1e18; const std::vector<CragPiece> bodies = gather(FieldSize::Body, from, 2500.);
    for (const CragPiece& q : bodies) { const double score = q.scale * fieldForms(false)[static_cast<size_t>(q.form)].widthM - .02 * length(normalized(q.position) - from) * r; if (score > least) { least = score; best = &q; } }
    if (!best) { std::puts("no outcrop near"); return 1; }
    const Vec3d up = normalized(best->position), back = normalized((best->out - up * dot(best->out, up)) * -1.0), side = cross(back, up); const double base = length(best->position);
    std::printf("outcrop form %d scale %.2f at %.5f %.5f\n", best->form, best->scale, std::asin(up.z) * 57.29578, std::atan2(up.y, up.x) * 57.29578);
    // (Cameras for SpacePlanetViews.h: m from its middle, degrees round from before the steep side: lat, lon, heading towards it.)
    for (const auto& [d, deg] : {std::pair(24., -20.), std::pair(55., -25.), std::pair(110., -35.), std::pair(300., -25.), std::pair(2000., -25.)}) {
        const double f = deg * kPi / 180; const Vec3d c = normalized(up * r + side * (d * std::sin(f)) - back * (d * std::cos(f))), e = normalized(cross(Vec3d(0, 0, 1), c)), n = cross(c, e), look = up - c;
        std::printf("  %4.0f m: %.5f, %.5f, %.0f.\n", d, std::asin(c.z) * 57.29578, std::atan2(c.y, c.x) * 57.29578, std::fmod(std::atan2(dot(look, e), dot(look, n)) * 57.29578 + 360, 360)); }
    FILE* o = std::fopen(argv[4], "wb"); if (!o) { return 1; } const int n = 1001; const float head[3] = {static_cast<float>(best->scale * fieldForms(false)[static_cast<size_t>(best->form)].widthM), static_cast<float>(n), static_cast<float>(reach)}; std::fwrite(head, 4, 3, o);
    // Finer towards the middle: x = reach * s |s|^.9
    std::vector<float> h(static_cast<size_t>(n * n)); const auto put = [&](int i) { const double s = 2. * i / (n - 1) - 1.; return reach * s * std::pow(std::fabs(s), .9); };
    std::vector<std::thread> hands; const int crew = 8; for (int c = 0; c < crew; ++c) { hands.emplace_back([&, c] { for (int i = c; i < n; i += crew) { for (int j = 0; j < n; ++j) { const double x = put(i), y = put(j); const Vec3d d = normalized(up * r + side * x + back * y); h[static_cast<size_t>(i * n + j)] = static_cast<float>(dot(d * (r + t.heightAt(d, std::max(.3, .004 * std::hypot(x, y)))), up) - base); } } }); }
    for (auto& w : hands) { w.join(); }
    std::fwrite(h.data(), 4, h.size(), o);
    std::vector<NodeId> nodes; nodesWithinRange(up, r, levelForEdgeLength(r, kStandNodeM), std::min(reach, 1500.), nodes); std::vector<StandTree> trees; for (const NodeId& q : nodes) { scatterStands(t, q, trees); }
    // (Of the meadow only what stands taller than the grass: kinds 50 bush, 51 herb, 52 stalk.)
    for (const auto& [plant, kind, far] : {std::tuple(MeadowPlant::Shrub, 50, 150.), std::tuple(MeadowPlant::Young, 50, 150.), std::tuple(MeadowPlant::Forb, 51, 70.), std::tuple(MeadowPlant::Stalk, 52, 70.)}) {
        std::vector<NodeId> tiles; nodesWithinRange(up, r, levelForEdgeLength(r, habitOf(plant).nodeEdgeM), far, tiles); std::vector<ScatterInstance> all; for (const NodeId& q : tiles) { scatterMeadow(t, q, plant, all); }
        for (const ScatterInstance& q : all) { StandTree one; one.at = q; one.heightM = static_cast<float>(q.scale); one.wood = static_cast<Wood>(kind); trees.push_back(one); } }
    const float many = static_cast<float>(trees.size()); std::fwrite(&many, 4, 1, o);
    for (const StandTree& q : trees) { const Vec3d v = q.at.position; const float row[5] = {static_cast<float>(dot(v, side)), static_cast<float>(dot(v, back)), static_cast<float>(dot(v, up) - base), static_cast<float>(q.heightM), static_cast<float>(q.dead ? 99 : static_cast<int>(q.wood))}; std::fwrite(row, 4, 5, o); }
    std::vector<CragPiece> all; for (const FieldSize size : {FieldSize::Body, FieldSize::Great, FieldSize::Middle, FieldSize::Small}) { const auto some = gather(size, up, std::min(reach, size == FieldSize::Small ? 250. : 1500.)); all.insert(all.end(), some.begin(), some.end()); }
    const float count = static_cast<float>(all.size()); std::fwrite(&count, 4, 1, o);
    for (const CragPiece& q : all) { const Vec3d x = cross(q.up, q.out) * -1.0; float row[13] = {static_cast<float>(q.form)}; const Vec3d axes[4] = {x * q.scale, q.out * q.scale, q.up * q.scale, q.position - up * base}; for (int k = 0; k < 4; ++k) { row[1 + 3 * k] = static_cast<float>(dot(axes[k], side)); row[2 + 3 * k] = static_cast<float>(dot(axes[k], back)); row[3 + 3 * k] = static_cast<float>(dot(axes[k], up)); } std::fwrite(row, 4, 13, o); }
    std::fclose(o); std::printf("%d trees, %d rocks\n", static_cast<int>(trees.size()), static_cast<int>(all.size()));
}
