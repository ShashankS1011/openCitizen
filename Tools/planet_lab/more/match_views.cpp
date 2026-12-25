// The fixed cameras on a world of another size. In two steps, because a build knows one size only:
//   match_views sign <rows>            what each camera of the list sees (built at the old size)
//   FULL=1 match_views find <signs>    where on the 1000 km world the same kind of picture is: latitude, longitude, heading and how unlike it is (0 the same, over 1 look for yourself)
// Near a settlement the land was carried over and the camera goes with it; from 20 km up the degrees stay; anything else is looked for around its old degrees.
// (REACH_KM=1500 MANY=40000: farther than the usual 60 to 250 km, for cameras that found nothing like their picture there.)
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetScatter.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include "PlanetWoodland.h"
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <sstream>
#include <string>
#include <thread>
#include <vector>
using namespace planet;
namespace {
constexpr double kDeg = 3.14159265358979 / 180.0;
struct Row { int stage = 0; std::string name, world; double lat = 0, lon = 0, heading = 0, eyeM = 0, pitch = 0; std::vector<double> sees; };
constexpr int kWays = 7, kFar = 9;                         // rays across the picture, places along each
constexpr int kKinds = 10;                                 // angle over the horizon, water, wood, snow, sand, steepness, grass, tall grass, warmth, moisture
Vec3d dirOf(double lat, double lon) { return {std::cos(lat * kDeg) * std::cos(lon * kDeg), std::cos(lat * kDeg) * std::sin(lon * kDeg), std::sin(lat * kDeg)}; }

std::shared_ptr<TerrainModel> landOf(const std::string& world) {
    const bool dry = world == "kharis"; const std::string root = "Content/Terrain/Stamps/" + world + "/";
    TerrainParams p = dry ? makeDesertParams(kKharisGroundM, 73) : makeEarthlikeParams(kArdenRadiusM, 42);
    auto bank = std::make_shared<StampBank>(); bank->loadManifest(root + world + "_stamps_manifest.json"); p.stampBank = bank;
    auto t = std::make_shared<TerrainModel>(p); auto map = std::make_shared<NatureMap>(); NatureParams q;
    if (!map->load(root + std::string(natureFile(world.c_str()))) || !natureOf(world.c_str(), q)) { std::fprintf(stderr, "no map of %s\n", world.c_str()); std::exit(1); }
    t->setNature(map, q); return t;
}

// What stands in the picture, coarse enough that a stone does not count.
std::vector<double> look(const TerrainModel& t, const Vec3d& up, double headingDeg, double eyeM) {
    const double r = t.radiusM(); const Vec3d east = normalized(cross(Vec3d(0, 0, 1), up)), north = cross(up, east);
    const auto floorAt = [](const TerrainSample& s) { return std::max(s.heightM, std::max(s.waterHeightM, -1.0e5)); };
    const double eye = floorAt(t.sampleAt(up, 2.0)) + eyeM, first = std::max(6.0, 0.9 * eyeM), last = std::max(9000.0, 26.0 * eyeM);
    std::vector<double> out; out.reserve(kWays * kFar * kKinds);
    for (int w = 0; w < kWays; ++w) { const double a = (headingDeg + 12.0 * (w - kWays / 2)) * kDeg; double seen = -9.0;
        for (int k = 0; k < kFar; ++k) {
            const double s = first * std::pow(last / first, k / (kFar - 1.0)), step = std::max(2.0, 0.08 * s); const Vec3d d = normalized(up * std::cos(s / r) + (north * std::cos(a) + east * std::sin(a)) * std::sin(s / r));
            const TerrainSample q = t.sampleAt(d, step); const double h = floorAt(q), rise = std::atan2((r + h) * std::cos(s / r) - (r + eye), (r + h) * std::sin(s / r)); seen = std::max(seen, rise);
            const double slope = t.slopeDegAt(d, step); const bool wet = q.underWater(); const Climate c = t.climateAt(d, q.heightM);
            out.push_back(rise); out.push_back(wet ? 1.0 : 0.0); out.push_back(wet ? 0.0 : forestCoverAt(t, d, q, slope)); out.push_back(wet ? 0.0 : snowCoverAt(t, d, q.heightM, slope, c));
            out.push_back(wet ? 0.0 : std::min(1.0, t.natureAt(d, step).sandM / 12.0)); out.push_back(wet ? 0.0 : std::min(1.0, slope / 45.0));
            const MeadowSite m = wet ? MeadowSite{} : meadowSiteAt(t, nullptr, d, q, slope, 5.0); out.push_back(m.density); out.push_back(m.density * m.pasture); out.push_back(c.temperatureC / 25.0); out.push_back(c.moisture);
        }
    }
    return out;
}
double unlike(const std::vector<double>& a, const std::vector<double>& b) {
    static const double weight[kKinds] = {5.0, 1.0, 1.0, 0.8, 0.6, 0.8, 0.8, 0.4, 1.2, 0.8}; double sum = 0.0;
    for (size_t i = 0; i < a.size(); ++i) { const double d = a[i] - b[i]; sum += weight[i % kKinds] * std::min(1.0, std::fabs(d) * (i % kKinds == 0 ? 2.0 : 1.0)); }
    return 3.0 * sum / static_cast<double>(a.size());
}
} // namespace

int main(int argc, char** argv) {
    if (argc < 3) { return 1; }
    const bool find = std::string(argv[1]) == "find"; std::ifstream in(argv[2]); std::vector<Row> rows; std::string line;
    while (std::getline(in, line)) { std::istringstream s(line); Row q; if (!(s >> q.stage >> q.name >> q.world >> q.lat >> q.lon >> q.heading >> q.eyeM >> q.pitch)) { continue; } double x; while (s >> x) { q.sees.push_back(x); } rows.push_back(q); }
    std::shared_ptr<TerrainModel> lands[2] = {landOf("arden"), landOf("kharis")};
    std::vector<std::string> said(rows.size()); std::atomic<size_t> next{0}; std::vector<std::thread> hands;
    for (int h = 0; h < (std::getenv("HANDS") ? std::atoi(std::getenv("HANDS")) : 10); ++h) { hands.emplace_back([&] { for (size_t i; (i = next++) < rows.size();) {
        const Row& q = rows[i]; const TerrainModel& t = *lands[q.world == "kharis"]; const double r = t.radiusM(); const Vec3d was = dirOf(q.lat, q.lon); char text[400];
        if (!find) { std::ostringstream o; o << q.stage << ' ' << q.name << ' ' << q.world << ' '; std::snprintf(text, 400, "%.6f %.6f %.2f %.2f %.2f", q.lat, q.lon, q.heading, q.eyeM, q.pitch); o << text; for (const double x : look(t, was, q.heading, q.eyeM)) { std::snprintf(text, 400, " %.4f", x); o << text; } said[i] = o.str(); continue; }
        const auto say = [&](const Vec3d& d, double heading, double score, const char* how) { std::snprintf(text, 400, "%d %s %s %.5f %.5f %.1f %.2f %s  land %.1f m, %.0f km away", q.stage, q.name.c_str(), q.world.c_str(), std::asin(d.z) / kDeg, std::atan2(d.y, d.x) / kDeg, std::fmod(heading + 720.0, 360.0), score, how, t.heightAt(d), length(d - was) * r * 0.001); said[i] = text; };
        const Vec3d went = t.carried(was); const Vec3d e0 = normalized(cross(Vec3d(0, 0, 1), was)), n0 = cross(was, e0);
        if (length(went - was) > 1.0e-9 && q.eyeM < 20000.0) { // (its heading as well: a point ahead goes along)
            const Vec3d on = t.carried(normalized(was + (n0 * std::cos(q.heading * kDeg) + e0 * std::sin(q.heading * kDeg)) * 2.0e-4)) - went, e1 = normalized(cross(Vec3d(0, 0, 1), went)), n1 = cross(went, e1);
            const double heading = std::atan2(dot(on, e1), dot(on, n1)) / kDeg; say(went, heading, unlike(q.sees, look(t, went, heading, q.eyeM)), "carried"); continue; }
        if (q.eyeM >= 20000.0) { say(was, q.heading, 0.0, "kept"); continue; }
        struct Hit { double score; Vec3d d; double heading; }; std::vector<Hit> best; const double reach = std::getenv("REACH_KM") ? 1000.0 * std::atof(std::getenv("REACH_KM")) : std::max(60000.0, std::min(250000.0, 40.0 * q.eyeM));
        const auto ask = [&](const Vec3d& d, double heading) { const TerrainSample at = t.sampleAt(d, 2.0); if (t.siteAt(d) > 0.0 || (at.underWater() && q.eyeM < 60.0 && q.sees[1] < 0.5)) { return 9.0; } return unlike(q.sees, look(t, d, heading, q.eyeM)) + 0.10 * length(d - was) * r / reach; };
        const int many = std::getenv("MANY") ? std::atoi(std::getenv("MANY")) : 2600; for (int k = 0; k < many; ++k) { const double s = reach * std::pow((k + 0.5) / many, 0.75), a = k * 2.399963, heading = q.heading + (k % 3 == 0 ? 0.0 : 30.0 * (static_cast<int>(mix64(static_cast<uint64_t>(k) * 77u + i) % 12)));
            const Vec3d d = normalized(was + (n0 * std::cos(a) + e0 * std::sin(a)) * (s / r)); best.push_back({ask(d, heading), d, heading}); }
        std::partial_sort(best.begin(), best.begin() + 24, best.end(), [](const Hit& a, const Hit& b) { return a.score < b.score; }); best.resize(24);
        for (Hit& b : best) { double step = std::max(400.0, 2.0 * q.eyeM), turn = 24.0; for (int k = 0; k < 60; ++k) { const uint64_t m = mix64(static_cast<uint64_t>(k) * 131u + 7u * i + static_cast<uint64_t>(b.score * 1.0e6)); const double a = 2.0 * 3.14159265 * hashToUnit(m), s = step * hashToUnit(mix64(m + 1u)); const Vec3d e = normalized(cross(Vec3d(0, 0, 1), b.d)), n = cross(b.d, e);
            const Hit c{0.0, normalized(b.d + (n * std::cos(a) + e * std::sin(a)) * (s / r)), b.heading + turn * (2.0 * hashToUnit(mix64(m + 2u)) - 1.0)}; const double score = ask(c.d, c.heading); if (score < b.score) { b = {score, c.d, c.heading}; } else { step *= 0.965; turn *= 0.97; } } }
        const Hit& b = *std::min_element(best.begin(), best.end(), [](const Hit& a, const Hit& c) { return a.score < c.score; }); say(b.d, b.heading, unlike(q.sees, look(t, b.d, b.heading, q.eyeM)), "found");
    } }); }
    for (std::thread& h : hands) { h.join(); }
    for (const std::string& s : said) { std::puts(s.c_str()); }
}
