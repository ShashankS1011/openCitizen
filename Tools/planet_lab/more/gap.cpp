// Slits between neighbouring tiles, as the game chooses and builds them: how far their drawn edges lie apart in height, all along the common edge.
// gap arden|kharis lat lon heading eye pitch [great dunes 0|1] [reach m] [x y of a point in the 1920x1080 picture, fov 78: only edges within 400 m of it]
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetGrassTiles.h"
#include "PlanetNature.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
struct Edge { double at, from, to; int tile, level, face, way; std::vector<double> high; std::vector<double> sink; };
int main(int argc, char** argv) {
    if (argc < 7) { return 1; } const std::string name = argv[1]; const bool arden = name == "arden"; const auto num = [&](int k) { return std::atof(argv[k]); };
    TerrainParams p = arden ? makeEarthlikeParams(kArdenRadiusM, 42) : makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/" + name + "/" + std::string(natureFile(name.c_str())))) { return 1; } NatureParams np = arden ? ardenNature() : kharisNature(); np.greatDunes = argc > 7 ? num(7) : 0.0; t.setNature(map, np);
    const double r = p.radiusM, la = num(2) * kPi / 180, lo = num(3) * kPi / 180, az = num(4) * kPi / 180, pt = num(6) * kPi / 180, reach = argc > 8 ? num(8) : 3000.0; const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), e = normalized(cross(Vec3d(0, 0, 1), up)), n = cross(up, e);
    const Vec3d eye = up * (r + t.heightAt(up) + num(5)), flat = n * std::cos(az) + e * std::sin(az), right = e * std::cos(az) - n * std::sin(az), fwd = flat * std::cos(pt) + up * std::sin(pt), top = up * std::cos(pt) - flat * std::sin(pt);
    Vec3d spot = up; const bool one = argc > 10; if (one) { const double f = 960. / std::tan(39. * kPi / 180); const Vec3d ray = normalized(fwd * f + right * (num(9) - 960) - top * (num(10) - 540)); for (double m = 20; m < 20000; m += 2) { const Vec3d q = eye + ray * m; if (length(q) < r + t.heightAt(normalized(q))) { spot = normalized(q); std::printf("the point lies %.0f m away\n", m); break; } } }
    LodParams lod; lod.radiusM = r; lod.minHeightM = std::min(0., t.minHeightM()); lod.maxHeightM = t.maxHeightM(); lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.); lod.splitDistanceFactor = 1.3; std::vector<NodeId> leaves; selectLeaves(eye, t.heightAt(up), lod, leaves);
    const Vec3d about = one ? spot : up; const double wide = one ? 400. : reach; leaves.erase(std::remove_if(leaves.begin(), leaves.end(), [&](const NodeId& k) { return length(nodeCenterDirection(k) - about) * r > wide + nodeEdgeLengthM(k, r); }), leaves.end());
    std::vector<Edge> edges(leaves.size() * 4); std::atomic<int> next{0}; std::vector<std::thread> hands;
    for (int w = 0; w < 12; ++w) { hands.emplace_back([&] { for (int k; (k = next++) < int(leaves.size());) { ChunkMesh m; auto plan = strataLandscape(t, leaves[k]); plan.sharedEdge = !std::getenv("PRIOR"); if (const char* s = std::getenv("SHARE")) { plan.sharedEdgeShare = std::atof(s); } if (const char* s = std::getenv("EDGE"); s && nodeEdgeLengthM(leaves[k], r) >= std::atof(s)) { if (plan.resolution == 32) { plan.resolution = 64; plan.strataEdge = 0; } else if (plan.strataEdge == 32) { plan.strataEdge = 64; } } buildChunkMesh(t, leaves[k], plan, m); const int side = int(std::lround(std::sqrt(double(m.surfaceVertexCount)))); const auto b = nodeBounds(leaves[k]);
        for (int s = 0; s < 4; ++s) { Edge& o = edges[k * 4 + s]; o.tile = k; o.level = leaves[k].level; o.face = int(leaves[k].face); o.way = s < 2 ? 0 : 1; o.at = s == 0 ? b.v0 : s == 1 ? b.v0 + b.size : s == 2 ? b.u0 : b.u0 + b.size; o.from = s < 2 ? b.u0 : b.v0; o.to = o.from + b.size; for (int i = 0; i < side; ++i) { const int v = s == 0 ? i : s == 1 ? (side - 1) * side + i : s == 2 ? i * side : i * side + side - 1; o.high.push_back(length(m.origin + toDouble(m.positions[v])) - r); } } } }); } for (auto& h : hands) { h.join(); }
    const auto high = [](const Edge& q, double c) { const double f = std::clamp((c - q.from) / (q.to - q.from), 0., 1.) * double(q.high.size() - 1); const size_t i = std::min(size_t(f), q.high.size() - 2); return q.high[i] + (q.high[i + 1] - q.high[i]) * (f - double(i)); };
    struct Slit { double m, at, len; int a, b, way; double along, line; size_t x, y; double lo, hi; }; std::vector<Slit> slits; double same = 0;
    for (size_t a = 0; a < edges.size(); ++a) { for (size_t b = a + 1; b < edges.size(); ++b) { const Edge &x = edges[a], &y = edges[b]; if (x.tile == y.tile || x.face != y.face || x.way != y.way || std::fabs(x.at - y.at) > 1e-12) { continue; } const double lo1 = std::max(x.from, y.from), hi1 = std::min(x.to, y.to); if (hi1 - lo1 < 1e-12) { continue; }
        double worst = 0, where = 0, open = 0; for (int i = 0; i <= 512; ++i) { const double c = lo1 + (hi1 - lo1) * i / 512.; const double d = std::fabs(high(x, c) - high(y, c)); open += (d > .15) / 513.; if (d > worst) { worst = d; where = c; } }
        if (x.level == y.level) { same = std::max(same, worst); } slits.push_back({worst, where, open * (hi1 - lo1) / (x.to - x.from) * nodeEdgeLengthM(leaves[x.tile], r), x.tile, y.tile, x.way, where, x.at, a, b, lo1, hi1}); } }
    double area = 0, big = 0; for (const Slit& s : slits) { if (leaves[s.a].level != leaves[s.b].level) { const double far = length(nodeCenterDirection(leaves[s.a]) * r - eye); area += s.len; big += s.m / std::max(far, 50.); } } std::printf("between sizes: open over %.0f m together, sum of the greatest as seen %.1f pixels\n", area, big * 1185.);
    // The same for every pair, as wide as the slit stands in the picture where it is worst; only what lies before the eye.
    { int over[4] = {0, 0, 0, 0}; double sum = 0; for (const Slit& s : slits) { const Vec3d d = s.way == 0 ? faceUvToDirection(leaves[s.a].face, s.along, s.line) : faceUvToDirection(leaves[s.a].face, s.line, s.along); const Vec3d v = d * (r + t.heightAt(d)) - eye; const double z = dot(v, fwd); if (z < 50. || std::fabs(dot(v, right)) > z || std::fabs(dot(v, top)) > .7 * z) { continue; } const double px = s.m / z * 1185.; sum += px; ++over[px > 16 ? 3 : px > 8 ? 2 : px > 3 ? 1 : 0]; }
      std::printf("in the picture: %d edges with a slit of 3 to 8 points, %d of 8 to 16, %d of more; all together %.0f points\n", over[1], over[2], over[3], sum); }
    std::sort(slits.begin(), slits.end(), [](const Slit& a, const Slit& b) { return a.m > b.m; }); std::printf("%zu tiles, %zu common edges; tiles of one size at most %.3f m apart\n", leaves.size(), slits.size(), same);
    for (size_t k = 0; k < slits.size() && k < 10; ++k) { const Slit& s = slits[k]; const Vec3d d = s.way == 0 ? faceUvToDirection(leaves[s.a].face, s.along, s.line) : faceUvToDirection(leaves[s.a].face, s.line, s.along); const Vec3d v = d * (r + t.heightAt(d)) - eye; const double z = dot(v, fwd), f = 960. / std::tan(39. * kPi / 180);
        std::printf("%.2f m, open over %.0f m; tiles of %.0f and %.0f m, %.0f m away, picture %.0f,%.0f; sand %.1f m, slope %.0f\n", s.m, s.len, nodeEdgeLengthM(leaves[s.a], r), nodeEdgeLengthM(leaves[s.b], r), length(v), z > 0 ? 960 + f * dot(v, right) / z : -1, z > 0 ? 540 - f * dot(v, top) / z : -1, t.natureAt(d, 0.).sandM, t.slopeDegAt(d, 20.)); }
    // Where the land itself differs with the fineness asked: along the first one near the asked point.
    for (const Slit& s : slits) { if (one ? s.m > 3.0 : s.m > 50.0 && !(&s == &slits.front())) { continue; } std::printf("along that edge: drawn a, drawn b | the land asked at"); for (double w : {1., 5., 9., 18., 36., 72.}) { std::printf(" %.0f", w); } std::printf(" m\n");
        for (int i = 0; i <= 12; ++i) { const double c = s.lo + (s.hi - s.lo) * i / 12.; const Vec3d d = s.way == 0 ? faceUvToDirection(leaves[s.a].face, c, s.line) : faceUvToDirection(leaves[s.a].face, s.line, c); const double base = t.heightAt(d, 1.); std::printf("%7.2f %7.2f |", high(edges[s.x], c) - base, high(edges[s.y], c) - base); for (double w : {1., 5., 9., 18., 36., 72.}) { std::printf(" %6.2f", t.heightAt(d, w) - base); } std::printf("\n"); } if (one || &s > &slits.front() + 5) { break; } }
}
