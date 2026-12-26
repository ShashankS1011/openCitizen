// Does the rock in the walls (PlanetCliff.h) end or fold into saw teeth? rock_teeth arden|kharis [places] [lat lon]...
// On steep places of the real world, on the patches a walker stands beside. Two measures, each the way a row of teeth comes about:
//   rim   where the rock runs out into the land, how far its corners stand higher or lower over the ground than those beside them, in cells (each bed by an amount of its own: teeth)
//   saw   seen from above, how many teeth in rows there are along a hundred cells of the line between rock and land (the black teeth of December 23)
//   snow  on slopes of snow up to 45 degrees, how many of a hundred corners stand more than a foot off the snow
//   shade corners, of a hundred, that look more than 30 degrees away from where all around them look (the light and dark teeth at a wall's foot)
//   knife length of edges where the mesh turns back on itself by more than 130 degrees, metres for each 100 m2 of rock
// The two places the lead named, in the state that tore the land (December 24): Arden's ravine failed by shade (0.7; limit 0.5), its snow face by snow (18.9; limit 10) and shade (1.4).
// Ends with 1 where either passes its limit. (SAWN=1: with teeth made on purpose. DUMP=<name>: each patch from above. WORST=1: the worst corners.)
#include "PlanetChunkMesh.h"
#include "PlanetCliff.h"
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetPreview.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <vector>
using namespace planet;
constexpr double kEighths = 8.0;
int main(int argc, char** argv) {
    const std::string world = argc > 1 ? argv[1] : "arden"; const bool arden = world == "arden"; const int wanted = argc > 2 ? std::atoi(argv[2]) : 20;
    TerrainParams p = arden ? makeEarthlikeParams(kArdenRadiusM, 42) : makeDesertParams(kKharisGroundM, 73); const std::string from = "Content/Terrain/Stamps/" + world + "/";
    auto bank = std::make_shared<StampBank>(); bank->loadManifest(from + world + "_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load(from + std::string(natureFile(world.c_str())))) { std::printf("no land file\n"); return 0; }
    NatureParams np = arden ? ardenNature() : kharisNature(); np.rockWalls = 1.0; if (std::getenv("PRIOR")) { np.bumps = 0.0; } t.setNature(map, np); const double r = p.radiusM;
    struct Place { Vec3d d; const char* kind; }; std::vector<Place> places;
    const auto at = [](double lat, double lon) { const double a = lat * kPi / 180, b = lon * kPi / 180; return Vec3d(std::cos(a) * std::cos(b), std::cos(a) * std::sin(b), std::sin(a)); };
    for (int k = 3; k + 1 < argc; k += 2) { places.push_back({at(std::atof(argv[k]), std::atof(argv[k + 1])), "asked"}); }
    if (places.empty() && arden) { places = {{at(-45.2211, -130.32), "snow face"}, {at(-9.54537, -80.33434), "ravine"}, {at(22.06425, -60.885), "river wall"}}; }
    if (places.empty()) { places = {{at(1.3450, -118.8887), "canyon wall"}, {at(37.84, 17.3002), "butte"}}; }
    int snowy = 0;
    for (int k = 0; k < 1200000 && argc < 5 && static_cast<int>(places.size()) < wanted + 3; ++k) {
        const double z = 1.0 - 2.0 * (k + 0.5) / 1200000.0, a = k * 2.399963; const Vec3d d(std::cos(a) * std::sqrt(1 - z * z), std::sin(a) * std::sqrt(1 - z * z), z);
        const double h = t.heightAt(d, 8.0); if (h < 5.0 || t.wildAt(d) < 1.0) { continue; }
        const Vec3d e = normalized(cross(Vec3d(0.1, 0.0, 1.0), d)); if (std::fabs(t.heightAt(normalized(d + e * (12.0 / r)), 8.0) - h) < 11.0) { continue; }
        const bool snow = arden && groundDetailAt(t, d, t.sampleAt(d, 8.0), 14.0, 0.0, 8.0).snow > 0.6; if (snow ? snowy >= wanted / 3 : arden && static_cast<int>(places.size()) - snowy > wanted * 2 / 3 + 3) { continue; }
        snowy += snow; places.push_back({d, snow ? "snow" : "rock"});
    }
    double worstRim = 0.0, worstKnife = 0.0, worstSaw = 0.0; int bad = 0, looked = 0; std::printf("%-12s %9s %9s %8s %8s %8s %8s %8s %8s\n", "place", "lat", "lon", "rock m2", "rim", "saw", "snow", "shade", "knife");
    for (const Place& place : places) {
        double odd = 0.0, corners = 0.0, line = 0.0, rows = 0.0, area = 0.0, knife = 0.0, buried = 0.0, looks = 0.0; std::vector<double> off;
        std::set<uint64_t> had;
        for (int around = 0; around < 10; ++around) { // (the walker's own patch, the eight about it, and the greater one)
            const double edge = around < 9 ? 19.0 : 75.0; const Vec3d e0 = normalized(cross(Vec3d(0.1, 0.0, 1.0), place.d)), n0 = cross(place.d, e0); const int gx = around < 9 ? around % 3 - 1 : 0, gy = around < 9 ? around / 3 - 1 : 0;
            const NodeId n = nodeContaining(normalized(place.d + (e0 * (19.0 * gx) + n0 * (19.0 * gy)) * (1.0 / r)), levelForEdgeLength(r, edge)); if (!had.insert((static_cast<uint64_t>(n.face) << 60) ^ (static_cast<uint64_t>(n.level) << 52) ^ (static_cast<uint64_t>(n.x) << 26) ^ static_cast<uint64_t>(n.y)).second) { continue; }
            ChunkMesh m; buildChunkMesh(t, n, strataLandscape(t, n), m); CliffSkin s; std::vector<float> uv; buildCliffSkin(t, n, m, s, &uv); if (s.indices.empty()) { continue; }
            if (std::getenv("SAWN")) { const Vec3d high = normalized(m.origin); for (size_t v = 0; v < s.positions.size(); v += 2) { s.positions[v] = toFloat(toDouble(s.positions[v]) + high * 0.5); } } // (teeth made on purpose: the check has to see them)
            const double width = nodeEdgeLengthM(n, r), cell = width / (width > 140.0 ? 128.0 : width > 25.0 ? 96.0 : 128.0), wave = chunkMinWavelengthM(n, r, width > 140.0 ? 64 : 32);
            const int per = static_cast<int>(std::lround(std::sqrt(static_cast<double>(m.surfaceVertexCount)))); const double landCell = width / (per - 1);
            // From above, on ground one can walk on: where is rock on top, where the land beneath it? The line between is laid beside a soft one
            // (each place as most of its surroundings within half a cell of the land), and what lies between the two are the teeth.
            constexpr int kFine = 8; const int side = (per - 1) * kFine; std::vector<float> top(static_cast<size_t>(side * side), -1e9f);
            for (size_t q = 0; q + 2 < s.indices.size(); q += 3) {
                bool strip = false; for (size_t c = 0; c < 3; ++c) { const uint32_t v = s.indices[q + c]; strip = strip || std::min(uv[2 * v], uv[2 * v + 1]) < 0.0f || std::max(uv[2 * v], uv[2 * v + 1]) > 1.0f; } if (strip) { continue; } // (what hangs behind the border is not seen)
                double x[3], y[3], z[3]; for (size_t c = 0; c < 3; ++c) { const uint32_t v = s.indices[q + c]; x[c] = s.uvs[2 * v] * side; y[c] = s.uvs[2 * v + 1] * side; z[c] = length(m.origin + toDouble(s.positions[v])) - r; }
                const double whole = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (std::fabs(whole) < 1e-9 || std::fabs(whole) > 1e5) { continue; }
                for (int Y = std::max(0, static_cast<int>(std::floor(std::min({y[0], y[1], y[2]})))); Y < std::min<double>(side, std::max({y[0], y[1], y[2]}) + 1); ++Y) { for (int X = std::max(0, static_cast<int>(std::floor(std::min({x[0], x[1], x[2]})))); X < std::min<double>(side, std::max({x[0], x[1], x[2]}) + 1); ++X) {
                    const double px = X + 0.5, py = Y + 0.5, a = ((x[1] - px) * (y[2] - py) - (x[2] - px) * (y[1] - py)) / whole, c = ((x[2] - px) * (y[0] - py) - (x[0] - px) * (y[2] - py)) / whole, d = 1.0 - a - c;
                    if (a < 0 || c < 0 || d < 0) { continue; } float& at0 = top[static_cast<size_t>(Y * side + X)]; at0 = std::max(at0, static_cast<float>(a * z[0] + c * z[1] + d * z[2])); } }
            }
            std::vector<uint8_t> rock(top.size(), 2); std::vector<float> seen(top.size(), 0.0f); const double pixel = landCell / kFine;
            for (int Y = 0; Y < side; ++Y) { for (int X = 0; X < side; ++X) {
                const int i = X / kFine, j = Y / kFine; const double a = (X % kFine + 0.5) / kFine, e = (Y % kFine + 0.5) / kFine; const size_t k = static_cast<size_t>(j * per + i), row = static_cast<size_t>(per);
                const auto mix = [&](const std::vector<float>& of) { return (of[k] * (1 - a) + of[k + 1] * a) * (1 - e) + (of[k + row] * (1 - a) + of[k + row + 1] * a) * e; };
                const float under = static_cast<float>(mix(m.heights) - mix(s.sinkM)); seen[static_cast<size_t>(Y * side + X)] = std::max(top[static_cast<size_t>(Y * side + X)], under);
                const double rise = std::max({std::fabs(m.heights[k + 1] - m.heights[k]), std::fabs(m.heights[k + row] - m.heights[k]), std::fabs(m.heights[k + row + 1] - m.heights[k + row]), std::fabs(m.heights[k + row + 1] - m.heights[k + 1])}) / landCell;
                if (rise < 1.3) { rock[static_cast<size_t>(Y * side + X)] = top[static_cast<size_t>(Y * side + X)] > mix(m.heights) - mix(s.sinkM); }
            } }
            std::vector<size_t> teeth;
            // (A tooth stands on a body of its own kind: pixels most of whose surroundings are the same. A hairline of land behind a lip has none within reach and is no row of teeth.)
            std::vector<uint8_t> body(rock.size(), 0);
            for (int Y = 4; Y + 4 < side; ++Y) { for (int X = 4; X + 4 < side; ++X) {
                const size_t k = static_cast<size_t>(Y * side + X); if (rock[k] > 1) { continue; } int same = 0, all = 0;
                for (int b = -4; b <= 4; ++b) { for (int c = -4; c <= 4; ++c) { if (c * c + b * b > 16) { continue; } const uint8_t q = rock[static_cast<size_t>((Y + b) * side + X + c)]; same += q == rock[k]; all += q < 2; } }
                body[k] = 2 * same > all;
            } }
            const auto open = [&](int X, int Y) { int yes = 0, all = 0; for (int b = -9; b <= 9; b += 3) { for (int c = -9; c <= 9; c += 3) { if (Y + b < 0 || X + c < 0 || Y + b >= side || X + c >= side) { continue; } const uint8_t q = rock[static_cast<size_t>((Y + b) * side + X + c)]; yes += q == 0; all += q < 2; } } return 2 * yes > all; };
            const auto stands = [&](int X, int Y) {
                // (Both must stand there: a crack in the rock a hand or two wide with soil in it is a crack, not an edge of the land. So the land is asked for in a wider round.)
                bool land = false, stone = false;
                for (int b = -6; b <= 6 && !(land && stone); ++b) { for (int c = -6; c <= 6; ++c) { const size_t q = static_cast<size_t>((Y + b) * side + X + c); if (body[q]) { stone = stone || rock[q] == 1; land = land || (rock[q] == 0 && open(X + c, Y + b)); } } } return land && stone; };
            for (int Y = 16; Y + 16 < side; ++Y) { for (int X = 16; X + 16 < side; ++X) {
                const size_t k = static_cast<size_t>(Y * side + X); if (rock[k] > 1) { continue; } int yes = 0, no = 0;
                for (int b = -4; b <= 4; ++b) { for (int a = -4; a <= 4; ++a) { if (a * a + b * b > 16) { continue; } const uint8_t q = rock[static_cast<size_t>((Y + b) * side + X + a)]; yes += q == 1; no += q == 0; } }
                if (yes + no < 45) { continue; } line += (rock[k + 1] == 1 - rock[k]) || (rock[k + static_cast<size_t>(side)] == 1 - rock[k]); if (!(yes > no ? rock[k] == 0 : no > yes && rock[k] == 1) || !stands(X, Y)) { continue; }
                // (Only where one sees it: a step of more than a hand within two eighths of a cell, more than the slope itself brings.)
                float lo = 1e9f, hi = -1e9f; for (int b = -1; b <= 1; ++b) { for (int a = -1; a <= 1; ++a) { const float q = seen[static_cast<size_t>((Y + b) * side + X + a)]; lo = std::min(lo, q); hi = std::max(hi, q); } } if (hi - lo > 0.12 + 3.7 * pixel && hi - lo < 1.5) { // (a ledge that hangs high over the ground has an outline, not teeth)
                    teeth.push_back(k); }
            } }
            // A ledge has a notch here and there; a row of teeth is several of some size (from 15 cm across on the walker's patch) within three cells of the land.
            {   std::set<size_t> left(teeth.begin(), teeth.end()); std::vector<std::array<double, 3>> each; std::vector<std::vector<size_t>> of;
                while (!left.empty()) { std::vector<size_t> all{*left.begin()}; left.erase(left.begin()); double x = 0.0, y = 0.0;
                    for (size_t q = 0; q < all.size(); ++q) { x += static_cast<double>(all[q] % static_cast<size_t>(side)); y += static_cast<double>(all[q] / static_cast<size_t>(side)); for (int b = -1; b <= 1; ++b) { for (int a = -1; a <= 1; ++a) { const auto f = left.find(all[q] + static_cast<size_t>(static_cast<long long>(b) * side + a)); if (f != left.end()) { all.push_back(*f); left.erase(f); } } } }
                    if (all.size() >= 4) { each.push_back({x / static_cast<double>(all.size()), y / static_cast<double>(all.size()), static_cast<double>(all.size())}); of.push_back(all); } }
                teeth.clear();
                for (size_t q = 0; q < each.size(); ++q) { int beside = 0; for (const auto& o : each) { beside += std::hypot(o[0] - each[q][0], o[1] - each[q][1]) < 3.0 * kFine; } if (beside >= 4) { rows += 1.0; teeth.insert(teeth.end(), of[q].begin(), of[q].end()); } }
                std::sort(teeth.begin(), teeth.end()); }
            if (const char* to = std::getenv("DUMP")) { // (the patches from above: land green, rock grey by its light, too steep to judge blue, teeth red)
                std::FILE* f = std::fopen((std::string(to) + std::to_string(around) + ".ppm").c_str(), "wb"); std::fprintf(f, "P6 %d %d 255\n", side, side);
                for (int Y = 0; Y < side; ++Y) { for (int X = 0; X < side; ++X) { const size_t k = static_cast<size_t>(Y * side + X); const float d = X + 1 < side ? seen[k + 1] - seen[k] : 0.0f, e1 = Y + 1 < side ? seen[k + static_cast<size_t>(side)] - seen[k] : 0.0f; const double lit = clampd(0.6 - 0.35 * (d + 0.6 * e1) / pixel, 0.1, 1.0);
                    const uint8_t c[3] = {static_cast<uint8_t>(255 * lit * (rock[k] == 1 ? 0.85 : 0.35)), static_cast<uint8_t>(255 * lit * (rock[k] == 1 ? 0.8 : rock[k] == 0 ? 0.8 : 0.4)), static_cast<uint8_t>(255 * lit * (rock[k] == 1 ? 0.75 : rock[k] == 0 ? 0.2 : 0.8))}; const uint8_t red[3] = {255, 0, 0}; std::fwrite(std::binary_search(teeth.begin(), teeth.end(), k) ? red : c, 1, 3, f); } } std::fclose(f);
            }
            // (What a slope of snow should look like: smooth. How far do the rock's corners stand off it?)
            for (size_t v = 0; v < s.positions.size(); v += 7) {
                if (std::min(uv[2 * v], uv[2 * v + 1]) < 0.02f || std::max(uv[2 * v], uv[2 * v + 1]) > 0.98f) { continue; }
                const NodeBounds nb = nodeBounds(n); const Vec3d q = m.origin + toDouble(s.positions[v]), u = faceUvToDirection(n.face, nb.u0 + nb.size * static_cast<double>(uv[2 * v]), nb.v0 + nb.size * static_cast<double>(uv[2 * v + 1])), e = /* (where the rock came from: a ledge may hang over snow) */ normalized(cross(Vec3d(0.1, 0.0, 1.0), u)), f = cross(u, e); const auto high = [&](double x, double y) { return t.heightAt(normalized(u + (e * x + f * y) * (1.0 / r)), wave); };
                const double du = (high(1.5, 0) - high(-1.5, 0)) / 3.0, dv = (high(0, 1.5) - high(0, -1.5)) / 3.0, slope = std::sqrt(du * du + dv * dv); if (!arden || slope > 1.0) { continue; }
                if (groundDetailAt(t, u, t.sampleAt(u, 8.0), 14.0, 0.0, 8.0).snow < 0.6) { continue; }
                looks += 1.0; buried += std::fabs(length(q) - r - high(0, 0)) / std::sqrt(1.0 + slope * slope) > 0.35;
            }
            {   std::vector<Vec3d> round(s.positions.size(), Vec3d(0, 0, 0)), wide(round);
                for (size_t q = 0; q + 2 < s.indices.size(); q += 3) {
                    const Vec3d A = toDouble(s.positions[s.indices[q]]), face = cross(toDouble(s.positions[s.indices[q + 1]]) - A, toDouble(s.positions[s.indices[q + 2]]) - A); for (size_t c = 0; c < 3; ++c) { round[s.indices[q + c]] = round[s.indices[q + c]] + face; } }
                // (Corners that lie on each other are one corner of the rock, whichever strip they belong to: together they say how it leans.)
                {   const double touch = 0.25 * cell; const auto at = [&](size_t v) { const Vec3f& q = s.positions[v]; return std::array<int, 3>{static_cast<int>(std::floor(q.x / touch)), static_cast<int>(std::floor(q.y / touch)), static_cast<int>(std::floor(q.z / touch))}; };
                    std::map<std::array<int, 3>, std::vector<size_t>> bins; for (size_t v = 0; v < round.size(); ++v) { bins[at(v)].push_back(v); } const std::vector<Vec3d> own = round;
                    for (size_t v = 0; v < round.size(); ++v) { const auto b = at(v); Vec3d sum(0, 0, 0); for (int x = -1; x <= 1; ++x) { for (int y = -1; y <= 1; ++y) { for (int z = -1; z <= 1; ++z) { const auto f = bins.find({b[0] + x, b[1] + y, b[2] + z}); if (f == bins.end()) { continue; }
                        for (size_t o : f->second) { if (length(toDouble(s.positions[o]) - toDouble(s.positions[v])) < touch) { sum = sum + own[o]; } } } } } round[v] = sum; } }
                for (Vec3d& n1 : round) { const double l = length(n1); if (l > 0.0) { n1 = n1 * (1.0 / l); } }
                for (size_t q = 0; q + 2 < s.indices.size(); q += 3) { const Vec3d sum = round[s.indices[q]] + round[s.indices[q + 1]] + round[s.indices[q + 2]]; for (size_t c = 0; c < 3; ++c) { wide[s.indices[q + c]] = wide[s.indices[q + c]] + sum; } }
                for (size_t v = 0; v < round.size(); ++v) { if (s.shares[v] < 0.2f || length(wide[v]) < 6.0 || std::min(uv[2 * v], uv[2 * v + 1]) < 0.02f || std::max(uv[2 * v], uv[2 * v + 1]) > 0.98f) { continue; }
                    corners += 1.0; odd += dot(normalized(wide[v]), normalized(toDouble(s.normals[v]))) < 0.866; } }
            const auto corner = [&](uint32_t v) { return m.origin + toDouble(s.positions[v]); };
            std::map<std::pair<uint32_t, uint32_t>, std::vector<Vec3d>> edges; std::set<std::array<uint32_t, 3>> sheets;
            for (size_t q = 0; q + 2 < s.indices.size(); q += 3) {
                const std::array<uint32_t, 3> v{s.indices[q], s.indices[q + 1], s.indices[q + 2]}; auto key = v; std::sort(key.begin(), key.end()); if (!sheets.insert(key).second) { continue; }
                const Vec3d A = corner(v[0]), B = corner(v[1]), D = corner(v[2]), face = cross(B - A, D - A); const double twice = length(face); if (twice < 0.10 * cell * cell) { continue; }
                area += 0.5 * twice; for (size_t c = 0; c < 3; ++c) { const uint32_t x = v[c], y = v[(c + 1) % 3]; edges[{std::min(x, y), std::max(x, y)}].push_back(face * ((x < y ? 1.0 : -1.0) / twice)); }
            }
            // (Two faces at an edge pass it in opposite directions; laid flat they look the same way.)
            for (const auto& [e2, faces] : edges) { if (faces.size() == 2 && dot(faces[0], faces[1]) > 0.64) { knife += length(corner(e2.first) - corner(e2.second)); } }
            std::vector<std::array<double, 4>> ends;
            for (size_t v = 0; v < s.positions.size(); ++v) { if (s.shares[v] <= 0.0f || s.shares[v] > 0.12f || std::min(uv[2 * v], uv[2 * v + 1]) < 0.02f || std::max(uv[2 * v], uv[2 * v + 1]) > 0.98f) { continue; } // (not the strips behind the border)
                const Vec3d c = corner(static_cast<uint32_t>(v)), u = normalized(c), e = normalized(cross(Vec3d(0.1, 0.0, 1.0), u)), f = cross(u, e); const auto high = [&](double x, double y) { return t.heightAt(normalized(u + (e * x + f * y) * (1.0 / r)), wave); };
                double near = 1e9; for (double y = -0.45; y < 0.5; y += 0.15) { for (double x = -0.45; x < 0.5; x += 0.15) { const double fall = length(c) - r - high(x, y); near = std::min(near, std::sqrt(x * x + y * y + fall * fall)); } }
                ends.push_back({static_cast<double>(uv[2 * v]) * width / cell, static_cast<double>(uv[2 * v + 1]) * width / cell, length(c) - r < high(0, 0) ? -near : near, static_cast<double>(s.shares[v])}); }
            // (An edge that dips under the ground evenly is no row of teeth: each corner is held against those beside it.)
            std::map<std::pair<int, int>, std::vector<std::array<double, 4>>> near4; for (const auto& a : ends) { near4[{static_cast<int>(a[0] / 4.0), static_cast<int>(a[1] / 4.0)}].push_back(a); }
            for (const auto& a : ends) { double sum = 0.0; int many = 0;
                for (int y = -1; y <= 1; ++y) { for (int x = -1; x <= 1; ++x) { const auto f = near4.find({static_cast<int>(a[0] / 4.0) + x, static_cast<int>(a[1] / 4.0) + y}); if (f == near4.end()) { continue; } for (const auto& o : f->second) { if (std::fabs(o[0] - a[0]) < 4.0 && std::fabs(o[1] - a[1]) < 4.0) { sum += o[2]; ++many; } } } }
                if (many < 4) { continue; } off.push_back(std::max(0.0, std::fabs(a[2] - sum / many) - 0.05) / cell);
                if (std::getenv("WORST") && off.back() > 0.9) { std::printf("  patch %d of %.0f m at %.1f %.1f: %+.2f m from the ground, those beside it %+.2f, share %.3f\n", around, width, a[0], a[1], a[2], sum / many, a[3]); } }
        }
        if (area < 20.0) { continue; }
        std::sort(off.begin(), off.end()); const double saw = line < 60.0 ? 0.0 : 100.0 * rows * kEighths / line; const double rim = off.size() < 20 ? 0.0 : off[off.size() * 95 / 100], sharp = 100.0 * knife / area, ledges = looks < 30.0 ? 0.0 : 100.0 * buried / looks; ++looked;
        const double shade = 100.0 * odd / std::max(1.0, corners); const bool fails = shade > 0.5 || rim > 1.0 || sharp > 25.0 || saw > 0.05 || ledges > 10.0; bad += fails; worstRim = std::max(worstRim, rim); worstKnife = std::max(worstKnife, sharp); worstSaw = std::max(worstSaw, saw);
        std::printf("%-12s %9.4f %9.4f %8.0f %8.2f %8.2f %8.1f %8.1f %8.1f%s\n", place.kind, std::asin(place.d.z) * 180 / kPi, std::atan2(place.d.y, place.d.x) * 180 / kPi, area, rim, saw, ledges, shade, sharp, fails ? "  TEETH" : "");
    }
    std::printf("%s: %d places, %d with teeth; worst rim %.2f cells, worst saw %.2f, worst knife %.1f\n", world.c_str(), looked, bad, worstRim, worstSaw, worstKnife); return bad ? 1 : 0;
}
