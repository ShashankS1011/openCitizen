// Can every page of the field grass be laid on the ground that is really drawn? grass_pages arden <lat> <lon> [reach m] [-v]
// Lays them on patches of four sizes, first as the game does and then plant by plant, and says why a page is refused. One refused page used to end the field grass for good.
#define buildPage buildPageHere
#define rootRecipe rootRecipeHere
#include "PlanetGrassPages.cpp"
#undef buildPage
#undef rootRecipe
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetPreview.h"
#include "PlanetNature.h"
#include "PlanetStamps.h"
#include "PlanetSurface.h"
#include "PlanetTerrain.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <memory>
#include <string>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 4) { return 2; }
    const std::string w = argv[1], root = "Content/Terrain/Stamps/" + w + "/"; TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + w + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(root + natureFile(w))) { return 1; } NatureParams q; natureOf(w, q); if (std::getenv("WALLS")) { q.rockWalls = 1.; } if (!std::getenv("LAB")) { q.greenLedges = q.gorgeLedges = q.snowfields = 0.; q.outcrops = std::min(q.outcrops, .55); q.greatDunes = 1.; } // (as the game has it)
     if (const char* thick = std::getenv("THICK")) { q.thickTurf = std::atof(thick); } if (const char* hay = std::getenv("HAY")) { q.tallMeadow = std::atof(hay); } t.setNature(map, q);
    const double la = std::atof(argv[2]) * kPi / 180, lo = std::atof(argv[3]) * kPi / 180, reach = argc > 4 ? std::atof(argv[4]) : 290.; const bool say = argc > 5; const Vec3d eye(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la));
    std::vector<NodeId> pages; nodesWithinRange(eye, p.radiusM, grass::pageLevel, reach, pages); std::map<uint64_t, grass::PagePatch> made;
    int odd = 0;
    const auto patch = [&](NodeId node) -> const grass::PagePatch* { auto& g = made[packNodeId(node)]; if (g.resolution) { return &g; }
        ChunkMesh m; ChunkMeshParams mp = strataLandscape(t, node); mp.sharedEdge = true; mp.skirts = true; if (!std::getenv("FINE") && mp.strataEdge == 32 && mp.resolution > 32) { mp.resolution = 32; } buildChunkMesh(t, node, mp, m);
        g.node = node; g.origin = m.origin; g.resolution = mp.resolution; g.vertices.resize(m.surfaceVertexCount); const double fine = askedFineM(m);
        for (size_t v = 0; v < m.surfaceVertexCount; ++v) { const Vec3d dir = normalized(m.origin + toDouble(m.positions[v])); TerrainSample s; s.heightM = m.heights[v]; s.waterHeightM = m.waters[v]; m.masks[v].applyToGround(s);
            const double slope = std::acos(clampd(dot(toDouble(m.normals[v]), dir), -1., 1.)) * 57.29578; const auto mix = groundMixAt(t, dir, s, slope, fine); const auto site = meadowSiteAt(t, nullptr, dir, s, slope, fine);
            g.vertices[v] = {m.positions[v], float(site.density), float(site.pasture), float(mix.forest), float(s.flowMask)}; }
        for (size_t v = 0; v < g.vertices.size(); ++v) { const auto& x = g.vertices[v]; if (std::isfinite(x.offset.x + x.offset.y + x.offset.z) && std::isfinite(x.density) && std::isfinite(x.pasture) && std::isfinite(x.forest) && std::isfinite(x.flow)) { continue; }
            if (++odd <= 5) { std::printf("  NOT A NUMBER: level %d %u %u, vertex %zu of %d a side: density %g pasture %g forest %g flow %g, height %g water %g\n", node.level, node.x, node.y, v, mp.resolution + 1, x.density, x.pasture, x.forest, x.flow, m.heights[v], m.waters[v]); } }
        return &g; };
    std::printf("here: height %.1f m, water %.1f m, wild %.3f\n", t.sampleAt(eye).heightM, t.sampleAt(eye).waterHeightM, t.wildAt(eye));
    int bad = 0;
    for (int level = std::getenv("FROM") ? std::atoi(std::getenv("FROM")) : grass::pageLevel - 2; level <= grass::pageLevel + 1; ++level) {
        int all = 0, refused = 0, plants = 0; double worst = 0, over = 0; Vec3d where;
        for (const NodeId id : pages) { grass::PageSource s; if (level <= grass::pageLevel) { const int k = grass::pageLevel - level; s = grass::PageSource::whole(*patch({id.face, uint8_t(level), id.x >> k, id.y >> k})); } else { for (unsigned i = 0; i < 4; ++i) { s.quadrants[i] = patch({id.face, uint8_t(level), id.x * 2 + (i & 1u), id.y * 2 + (i >> 1)}); } }
            ++all; grass::Page out; const bool ok = grass::buildPageHere(t, id, s, out, true); plants += int(out.rootCount); worst = std::max(worst, out.miss); if (ok) { continue; } if (refused < 3) { std::printf("  page %u %u: %s (off by %.5f of a triangle)\n", id.x, id.y, out.why, out.miss); } ++refused; if (refused == 1) { where = nodeCenterDirection(id); }
            grass::PageGrid grid; if (!grid.init(id, s)) { std::printf("  page %u %u: its patches do not fit\n", id.x, id.y); continue; } int shown = 0;
            for (int y = 0; y < 4 * grass::pageSide; ++y) { for (int x = 0; x < 4 * grass::pageSide; ++x) { const double px = (x + .5) * .25, py = (y + .5) * .25; const Vec3d dir = grid.direction(px, py); grass::Contact hit; if (grid.contact(px, py, dir, hit)) { continue; }
                const auto& g = grid.quadrants[int(px >= grass::pageSide * .5) + 2 * int(py >= grass::pageSide * .5)]; const int n = g.patch->resolution; const auto cell = [&](double c) { return std::clamp(int(c), 0, n - 1); }; const int i = cell(g.x0 + px * g.step), j = cell(g.y0 + py * g.step); const auto* a = g.patch->vertices.data() + size_t(n + 1) * j + i;
                const Vec3d anchor = g.patch->origin + toDouble(a->offset), qv = cross(dir, anchor), dg = toDouble(a[n + 2].offset) - toDouble(a->offset); const bool lower = dot(qv, dg) <= 0; const auto* b = a + (lower ? 1 : n + 2); const auto* c = a + (lower ? n + 2 : n + 1); const Vec3d al = toDouble(b->offset) - toDouble(a->offset), ac = toDouble(c->offset) - toDouble(a->offset), nn = cross(al, ac); const double det = dot(dir, nn);
                const double wb = -dot(qv, ac) / det, wc = dot(qv, al) / det, out1 = std::max({-wb, -wc, wb + wc - 1.}); if (!(det > 0)) { ++over; } else if (out1 > worst) { worst = out1; }
                if (say && shown++ < 3) { std::printf("  page %u %u patch %d of %d cells, cell %d %d: upright share %.2f, outside its triangle by %.4f of it, density %.2f\n", id.x, id.y, level, n, i, j, det / length(nn), out1, a->density); } } }
        }
        bad += refused; const double r = length(where); std::printf("patches of %6.1f m: %3d pages, %d refused, %d plants; farthest outside its triangle %.4f, overhanging spots %.0f%s\n", nodeEdgeLengthM({0, uint8_t(level), 0, 0}, p.radiusM), all, refused, plants, worst, over, refused && r > 0 ? (" (first at " + std::to_string(std::asin(where.z) * 57.29578) + " " + std::to_string(std::atan2(where.y, where.x) * 57.29578) + ")").c_str() : "");
    }
    std::printf("%d points of the drawn ground are not a number\n", odd); bad += odd;
    std::printf("%s\n", bad ? "FAIL some pages are refused" : "every page can be laid"); return bad ? 1 : 0;
}
