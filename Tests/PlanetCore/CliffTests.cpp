// The rock skin of steep ground (PlanetCliff.h): closed, turned outward, the same for two neighbours at their common edge, never on
// built ground, and no help to anyone who asks for a height.
#include <algorithm>
#include <array>
#include <cmath>
#include <map>
#include <set>
#include <vector>

#include "PlanetCliff.h"
#include "PlanetGrassTiles.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"

using namespace planet;

namespace {

std::shared_ptr<const NatureMap> steepMap(NatureParams p) {
    const int n = 128; p.cells = n; std::vector<float> height(static_cast<size_t>(6 * n * n)); std::vector<uint8_t> marks(height.size() * 7, 0); std::vector<RiverReach> none;
    for (size_t k = 0; k < height.size(); ++k) { const int f = static_cast<int>(k / static_cast<size_t>(n * n)), j = static_cast<int>(k / static_cast<size_t>(n)) % n, i = static_cast<int>(k) % n;
        height[k] = static_cast<float>(1500.0 + 2600.0 * gradientNoise3(NatureMap::cellDirection(n, f, i + 0.5, j + 0.5) * 14.0, 5u)); }
    const char* path = "Intermediate/Standalone/cliff_test.pnat"; CHECK(NatureMap::save(path, p, height, marks, n, none)); auto map = std::make_shared<NatureMap>(); CHECK(map->load(path)); std::remove(path); return map;
}
CliffSkin skinOf(const TerrainModel& t, const NodeId& n, ChunkMesh& m) { buildChunkMesh(t, n, strataLandscape(t, n), m); CliffSkin s; buildCliffSkin(t, n, m, s); return s; }

} // namespace

TEST(rock_skin_is_whole_and_joins) {
    NatureParams p = kharisNature(); p.rockWalls = 1.0; TerrainModel t(makeDesertParams(p.radiusM, p.seed)); const Vec3d home = normalized(Vec3d(0.3, 0.7, 0.2)); t.addSite(home, 440.0, 600.0); t.setNature(steepMap(p), p);
    int found = 0, joined = 0;
    for (int k = 0; k < 24000 && found < 6; ++k) {
        const double z = 1.0 - 2.0 * (k + 0.5) / 24000.0, a = k * 2.399963; const Vec3d d(std::cos(a) * std::sqrt(1 - z * z), std::sin(a) * std::sqrt(1 - z * z), z);
        if (std::fabs(t.heightAt(d, 8.0) - t.heightAt(normalized(d + Vec3d(0.6, -0.5, 0.4) * (30.0 / p.radiusM)), 8.0)) < 22.0 || t.wildAt(d) < 1.0) { continue; }
        const NodeId n = nodeContaining(d, levelForEdgeLength(p.radiusM, 300.0)); ChunkMesh m; const CliffSkin s = skinOf(t, n, m); if (s.indices.size() < 900) { continue; }
        ++found; CHECK(s.positions.size() == s.normals.size() && s.marks.size() == 4 * s.positions.size() && s.uvs.size() == 2 * s.positions.size() && s.sinkM.size() == m.surfaceVertexCount);
        std::map<std::pair<uint32_t, uint32_t>, int> edges; std::map<std::array<uint32_t, 3>, int> sheets; // (folds and the strips behind an edge are drawn from both sides: they are left out here)
        const auto sheet = [&](size_t q) { std::array<uint32_t, 3> v{s.indices[q - q % 3], s.indices[q - q % 3 + 1], s.indices[q - q % 3 + 2]}; std::sort(v.begin(), v.end()); return v; };
        for (size_t q = 0; q < s.indices.size(); q += 3) { ++sheets[sheet(q)]; } double folded = 0.0, all = 0.0; for (const auto& one : sheets) { const Vec3d A = toDouble(s.positions[one.first[0]]); const double size = length(cross(toDouble(s.positions[one.first[1]]) - A, toDouble(s.positions[one.first[2]]) - A)); all += size; folded += one.second > 1 ? size : 0.0; } CHECK(folded < 0.10 * all);
        int twice = 0; bool sound = true; double outward = 0.0;
        for (size_t q = 0; q < s.indices.size(); ++q) { const uint32_t v = s.indices[q], w = s.indices[q % 3 == 2 ? q - 2 : q + 1]; CHECK(v < s.positions.size()); if (sheets[sheet(q)] > 1) { continue; } twice += ++edges[{v, w}] > 1; }
        for (size_t v = 0; v < s.positions.size(); ++v) { const Vec3d at = m.origin + toDouble(s.positions[v]); sound = sound && std::isfinite(at.x) && std::fabs(length(at) - p.radiusM - s.heights[v]) < 8.0; outward += dot(toDouble(s.normals[v]), normalized(at)) > -0.2; }
        CHECK(twice * 500 < static_cast<int>(s.indices.size())); // (no edge is passed twice the same way: every face looks to the side its neighbours do; a few meet in a point)
        CHECK(sound); CHECK(outward > 0.75 * static_cast<double>(s.positions.size()));
        // The neighbour of the same size draws the same rock where they meet.
        const NodeBounds b = nodeBounds(n); if (b.u0 + 1.5 * b.size > 1.0) { continue; }
        const NodeId beside = nodeContaining(faceUvToDirection(n.face, b.u0 + 1.5 * b.size, b.v0 + 0.5 * b.size), n.level); ChunkMesh m2; const CliffSkin s2 = skinOf(t, beside, m2); if (s2.indices.empty()) { continue; }
        size_t common = 0, same = 0, near = 0; const float cell = 1.0f / 128.0f; std::set<std::array<float, 3>> seen; // (a strip behind the edge repeats its corner's place and height; each patch hangs its own)
        for (size_t v = 0; v < s.positions.size(); ++v) { if (!seen.insert({s.uvs[2 * v], s.uvs[2 * v + 1], s.heights[v]}).second || s.uvs[2 * v] < 1.0f - 0.9f * cell || s.uvs[2 * v] > 1.0f + 0.9f * cell || s.uvs[2 * v + 1] < 0.02f || s.uvs[2 * v + 1] > 0.98f || s.shares[v] < 0.5f) { continue; }
            ++common; const Vec3d at = m.origin + toDouble(s.positions[v]); double apart = 1e9; for (const Vec3f& w : s2.positions) { apart = std::min(apart, length(m2.origin + toDouble(w) - at)); } same += apart < 0.02; near += apart < 0.30 * nodeEdgeLengthM(n, p.radiusM) / 128.0; }
        if (common > 20) { ++joined; CHECK(near > 0.995 * static_cast<double>(common)); CHECK(same > 0.6 * static_cast<double>(common)); } // (the last cells lie a little back, under the neighbour)
    }
    CHECK(found >= 3); CHECK(joined >= 1);
}

TEST(rock_skin_keeps_off_built_ground) {
    NatureParams p = kharisNature(); const auto map = steepMap(p); TerrainModel plain(makeDesertParams(p.radiusM, p.seed)); const Vec3d home = normalized(Vec3d(0.3, 0.7, 0.2)); plain.addSite(home, 440.0, 600.0); TerrainModel walls(plain);
    plain.setNature(map, p); p.rockWalls = 1.0; walls.setNature(map, p);
    const Vec3d east = normalized(cross(Vec3d(0.0, 0.0, 1.0), home)), north = cross(home, east);
    for (int k = 0; k < 160; ++k) {
        const double a = k * 2.399963, q = 5000.0 * std::sqrt(k / 160.0); const Vec3d d = normalized(home + (east * std::cos(a) + north * std::sin(a)) * (q / p.radiusM));
        CHECK(plain.heightAt(d, 0.0) == walls.heightAt(d, 0.0)); if (k % 8) { continue; }
        ChunkMesh m; const CliffSkin s = skinOf(walls, nodeContaining(d, levelForEdgeLength(p.radiusM, 75.0)), m); bool any = false; for (const float share : s.shares) { any = any || share > 0.0f; } CHECK(!any);
    }
    for (int k = 0; k < 300; ++k) { const double z = 1.0 - 2.0 * (k + 0.5) / 300.0, a = k * 2.399963; const Vec3d d(std::cos(a) * std::sqrt(1 - z * z), std::sin(a) * std::sqrt(1 - z * z), z); CHECK(plain.heightAt(d, 0.0) == walls.heightAt(d, 0.0)); }
    ChunkMesh m; CHECK(skinOf(plain, nodeContaining(normalized(home * -1.0), levelForEdgeLength(p.radiusM, 300.0)), m).indices.empty());
}
