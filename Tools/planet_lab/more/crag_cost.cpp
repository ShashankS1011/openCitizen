// crag_cost <lat> <lon> [reach]: what the rocks of the walls about a place cost to lay, without and with their slabs seated (NatureParams::seatSlabs), and how many there are. NEAR=8: which pieces stand within that
// many metres of the place: kind, size, how far north and east of it and how high over its ground they stand.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>

#include "PlanetCrags.h"
#include "PlanetPreview.h"
#include "PlanetQuadtree.h"
using namespace planet;
static void list(const std::vector<CragPiece>& got, const Vec3d& up, double groundM) {
    const char* near = std::getenv("NEAR"); if (!near) { return; }
    const Vec3d e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e);
    for (const CragPiece& q : got) {
        const Vec3d to = q.position - up * groundM; if (length(to) > std::atof(near) + 6. * q.scale) { continue; }
        std::printf("    form %2d scale %.2f north %6.1f east %6.1f high %5.1f  out %.2f north %.2f east %.2f up\n", q.form, q.scale, dot(to, n), dot(to, e), dot(to, up), dot(q.out, n), dot(q.out, e), dot(q.out, up));
    }
}
int main(int argc, char** argv) {
    if (argc < 3) { return 2; }
    const double la = std::atof(argv[1]) * kPi / 180, lo = std::atof(argv[2]) * kPi / 180, reach = argc > 3 ? std::atof(argv[3]) : 400.; const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    const std::string root = "Content/Terrain/Stamps/arden/"; TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + "arden_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + std::string(natureFile("arden")))) { return 1; }
    for (const double seat : {0., 1.}) {
        NatureParams q = ardenNature(); q.seatSlabs = seat; t.setNature(map, q);
        for (const bool great : {false, true}) {
            std::vector<NodeId> nodes; nodesWithinRange(up, p.radiusM, levelForEdgeLength(p.radiusM, great ? kGreatCragNodeM : kCragNodeM), reach, nodes);
            size_t count = 0; double worst = 0., all = 0.;
            for (const NodeId& n : nodes) { std::vector<CragPiece> got; const auto from = std::chrono::steady_clock::now(); scatterCrags(t, n, got, great); const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - from).count(); list(got, up, t.heightAt(up) + p.radiusM); count += got.size(); all += ms; worst = std::max(worst, ms); }
            std::printf("%s, %s: %zu nodes, %zu pieces, %.0f ms in all, %.0f ms the dearest node\n", seat > 0. ? "seated" : "as now", great ? "great walls" : "low walls and blocks", nodes.size(), count, all, worst);
        }
    }
}
