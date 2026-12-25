#include <mutex>
// planet_lab: pictures of a planet's natural ground straight from PlanetCore, so shape and
// colour can be judged in seconds without Unreal. Build and run with Tools/planet_lab/lab.sh.
//
//   lab <world> map  out.ppm size                      whole world, longitude across, latitude up
//   lab <world> area out.ppm size lat lon spanM        north up, lit from the west
//   lab <world> view out.ppm width lat lon heading eyeM pitch sun [fov] [sunside]   what a person standing there sees
//   lab <world> probe lat lon                          numbers at one point
//
// world: arden kharis vesper cinder pelagos. LAB_COLOUR=old|new|relief|biome picks the paint.
#include <array>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <ctime>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <string>
#include <thread>
#include <map>
#include <set>
#include <vector>
#include "PlanetPatchExchange.h"
#include "PlanetCubeSphere.h"
#include <unordered_set>
#include <unordered_map>

#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetPreview.h"
#include "PlanetMeadow.h"
#include "PlanetScatter.h"
#include "PlanetStamps.h"
#include "PlanetChunkMesh.h"
#include "PlanetCrags.h"
#include "PlanetStands.h"
#include "PlanetSurface.h"
#include "PlanetUndergrowth.h"
#include "PlanetWoodland.h"
#include "PlanetTerrain.h"

using namespace planet;

// Time this thread has worked, in nanoseconds.
static double threadNs() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return 1e9 * double(t.tv_sec) + double(t.tv_nsec); }

namespace {
constexpr double kDeg = kPi / 180.0;

Vec3d mix(const Vec3d& a, const Vec3d& b, double t) { return a + (b - a) * saturate(t); }

Vec3d times(const Vec3d& a, const Vec3d& b) { return Vec3d(a.x * b.x, a.y * b.y, a.z * b.z); }

void parallel(int count, const std::function<void(int)>& row) {
    std::atomic<int> next{0};
    std::vector<std::thread> pool;
    const unsigned most = std::max(2u, std::thread::hardware_concurrency());
    for (unsigned i = 0; i < most; ++i) {
        pool.emplace_back([&] { for (int y; (y = next++) < count;) { row(y); } });
    }
    for (auto& t : pool) { t.join(); }
}

TerrainParams world(const std::string& name) {
    TerrainParams p;
    if (name == "arden") { p = makeEarthlikeParams(kArdenRadiusM, 42); }
    else if (name == "kharis") { p = makeDesertParams(kKharisGroundM, 42 + 31); }
    else if (name == "vesper") { p = makeAlpineParams(kVesperRadiusM, 42 + 37); }
    else if (name == "cinder") { p = makeCinderParams(kCinderGroundM, 42 + 11); }
    else if (name == "pelagos") { p = makeOceanParams(kPelagosRadiusM, 42 + 47); }
    else { std::fprintf(stderr, "unknown world %s\n", name.c_str()); std::exit(2); }
    if (name != "pelagos") {
        auto bank = std::make_shared<StampBank>();
        const std::string manifest = "Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json";
        if (!bank->loadManifest(manifest)) { std::fprintf(stderr, "no stamps %s\n", manifest.c_str()); std::exit(1); }
        p.stampBank = bank;
    }
    return p;
}

Vec3d direction(double latDeg, double lonDeg) {
    const double a = latDeg * kDeg, o = lonDeg * kDeg;
    return Vec3d(std::cos(a) * std::cos(o), std::cos(a) * std::sin(o), std::sin(a));
}

struct Frame { Vec3d up, east, north; };
Frame frameAt(const Vec3d& up) {
    const Vec3d pole = std::fabs(up.z) < 0.999 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0);
    Frame f{up, normalized(cross(pole, up)), {}};
    f.north = cross(up, f.east);
    return f;
}

std::string gPaint = "new";
// LAB_WOOD: 1 the wood as the ground shader painted it until 23 December, 2 as it does now, 3 the trees really planted (LAB_TREES metres far) and painted beyond.
int woodWay() { static const int way = std::getenv("LAB_WOOD") ? std::atoi(std::getenv("LAB_WOOD")) : 0; return way; }
const double gTreesM = std::getenv("LAB_TREES") ? std::atof(std::getenv("LAB_TREES")) : 4500.0;
thread_local double gAslant = 1.0, gFarM = 0.0; // of the point being painted: metres across for each metre down, and how far

// Linear-light colour of the ground at one point, before lighting.
Vec3d paint(const TerrainModel& t, const Vec3d& dir, const TerrainSample& s, double stepM) {
    if (s.underWater()) {
        const double depth = s.waterHeightM - s.heightM;
        return mix(Vec3d(0.05, 0.16, 0.19), Vec3d(0.006, 0.022, 0.05), depth / 300.0);
    }
    if (gPaint == "relief") { return Vec3d(0.35, 0.35, 0.35); }
    const double slope = t.slopeDegAt(dir, stepM > 4.0 ? stepM : 4.0);
    GroundMix g = groundMixAt(t, dir, s, slope);
    if (t.params().living) {
        const double q = 2.0 * stepM / t.radiusM();
        const Vec3d pole = normalized(Vec3d(0.0, 0.0, dir.z < 0.0 ? -1.0 : 1.0) - dir * std::fabs(dir.z));
        const double fall = (t.heightAt(normalized(dir - pole * q), stepM) - t.heightAt(normalized(dir + pole * q), stepM)) / (4.0 * stepM);
        g.snow = groundDetailAt(t, dir, s, slope, fall / std::sqrt(1.0 + fall * fall), stepM * 2.0).snow;
    }
    if (gPaint != "old") {
        const SurfaceColour k = surfaceColourAt(t, dir, s, slope, stepM * 2.0);
        Vec3d c = k.albedo;
        if (const int wood = woodWay(); wood > 0) {
            // As the ground shader paints it: what the trees hide of the floor, crowns apart while they are wide enough to be seen.
            const Vec3d m = dir * t.radiusM(); const auto noise = [&](double wide, uint32_t salt) { return wide > 1.6 * stepM ? gradientNoise3(m * (1.0 / wide), salt) : 0.0; };
            const double sum = 0.30 * (noise(17.0, 91u) + noise(41.0, 92u) + noise(100.0, 93u) + noise(240.0, 94u));
            const Vec3d litter = woodFloor(k.ground, std::min(1.6 * k.canopy, 1.0) * saturate(1.0 - k.rock - k.sand - k.stones), sum);
            c = wood == 1 ? k.ground : litter;
            if (wood == 1) { // (until 23 December)
                static const Vec3d dark[] = {{0.016, 0.030, 0.014}, {0.026, 0.052, 0.013}, {0.017, 0.044, 0.009}}, pale[] = {{0.030, 0.045, 0.018}, {0.056, 0.084, 0.022}, {0.034, 0.066, 0.014}};
                const double q = saturate(k.tone) * 2.0; const int i = q < 1.0 ? 0 : 1; const double tops = 0.5 + 0.8 * noise(52.0, 42u) + noise(11.5, 41u), closed = smoothstep(0.30, 0.62, k.canopy * 0.8 + 0.45 * (tops - 0.5) + 0.12);
                c = mix(c, mix(mix(dark[i], dark[i + 1], q - i), mix(pale[i], pale[i + 1], q - i), saturate(tops)), closed * smoothstep(0.0, 0.02, k.canopy));
            } else if (wood == 2 || gFarM > gTreesM) {
                const double roof = woodRoof(k.canopy * clampd(1.0 + 2.2 * sum, 0.15, 2.0), gAslant), seenOne = 1.0 - smoothstep(3.0, 8.0, stepM);
                const double cut = roof > 0.002 && roof < 0.998 ? -0.24 * std::log(roof / (1.0 - roof)) / 1.7 : roof < 0.5 ? 2.0 : -2.0, w = noise(11.5, 41u), single = smoothstep(cut - 0.08, cut + 0.08, w);
                c = mix(c, canopyColour(k.tone, 0.5 + 0.9 * w + 0.8 * sum), lerpd(roof, single, seenOne));
            }
        }
        if (static const bool rocky = std::getenv("LAB_ROCK") != nullptr; rocky && k.rock > 0.02 && gFarM > 130.0) {
            // The far rock of country_ground.hlsl, its leaning shown as light and dark.
            const Vec3d m = dir * t.radiusM(); const auto noise = [&](const Vec3d& at, double wide, uint32_t salt) { return 0.8 * gradientNoise3(at * (1.0 / wide), salt); };
            const double much = k.rock * smoothstep(130.0, 420.0, gFarM), level = std::cos(slope * kDeg), steep = smoothstep(0.93, 0.72, level);
            const double bedM = s.heightM + 240.0 * noise(m, 2100.0, 121u) + 34.0 * noise(m, 310.0, 122u), thick[3] = {8.0, 24.0, 75.0}, apart[3] = {14.0, 38.0, 110.0};
            const Vec3d column = m + dir * (0.16 * s.heightM);
            double bed = 0.0, cut = 0.0;
            for (uint32_t q = 0; q < 3; ++q) {
                const double point = gFarM * 0.0011, seenBed = 1.0 - smoothstep(0.16, 0.45, point / thick[q]), seenCut = 1.0 - smoothstep(0.16, 0.45, point / apart[q]);
                bed += seenBed * (smoothstep(-0.20, 0.20, noise(Vec3d(bedM, 0.37 * thick[q], 0.61 * thick[q]), thick[q], 123u + q)) - 0.5) * (q == 1 ? 0.42 : 0.34);
                cut += seenCut * (1.0 - smoothstep(0.0, 0.20, std::fabs(noise(column, apart[q], 127u + q)))) * (q == 0 ? 0.30 : 0.42);
            }
            c = c * lerpd(1.0, (1.0 + 0.90 * bed * lerpd(0.55, 1.0, steep)) * (1.0 - 0.40 * saturate(cut) * steep), much);
            const double holds = smoothstep(0.60, 0.78, level + 0.30 * bed + 0.12 * saturate(cut)) * smoothstep(0.20, 0.42, 0.9 * k.plants + 0.9 * (k.ground.y / k.ground.x - 0.72)) * (1.0 - smoothstep(1100.0, 1900.0, s.heightM));
            c = mix(c, Vec3d(0.046, 0.056, 0.021), 0.80 * much * holds);
        }
        return mix(c, Vec3d(0.82, 0.85, 0.89), g.snow);
    }
    const bool sandy = t.params().terrainKind == EPlanetTerrainKind::Desert;
    const Vec3d grass = sandy ? Vec3d(0.42, 0.24, 0.11) : mix(Vec3d(0.10, 0.17, 0.04), Vec3d(0.30, 0.26, 0.11), g.dryness);
    Vec3d c = mix(grass, Vec3d(0.02, 0.05, 0.015), g.forest);
    c = mix(c, sandy ? Vec3d(0.50, 0.30, 0.14) : Vec3d(0.55, 0.47, 0.30), g.sand);
    c = mix(c, sandy ? Vec3d(0.26, 0.12, 0.07) : Vec3d(0.18, 0.16, 0.14), g.rock);
    return mix(c, Vec3d(0.85, 0.88, 0.92), g.snow);
}

void write(const char* path, int w, int h, const std::vector<Vec3d>& linear) {
    std::FILE* f = std::fopen(path, "wb");
    if (!f) { std::exit(1); }
    std::fprintf(f, "P6\n%d %d\n255\n", w, h);
    for (const Vec3d& c : linear) {
        const auto tone = [](double v) { return static_cast<unsigned char>(std::pow(saturate(v), 1.0 / 2.2) * 255.0 + 0.5); };
        const unsigned char rgb[3] = {tone(c.x), tone(c.y), tone(c.z)};
        std::fwrite(rgb, 1, 3, f);
    }
    std::fclose(f);
}

void flat(const TerrainModel& t, const char* out, int w, int h, double pixelM, const std::function<Vec3d(double, double)>& at,
          const std::function<double(int)>& stretch) {
    std::vector<double> height(static_cast<size_t>(w * h));
    std::vector<Vec3d> colour(height.size());
    std::vector<uint8_t> wet(height.size());
    parallel(h, [&](int y) {
        for (int x = 0; x < w; ++x) {
            const size_t i = static_cast<size_t>(y * w + x);
            const Vec3d dir = at(x + 0.5, y + 0.5);
            const TerrainSample s = t.sampleAt(dir, pixelM * 2.0);
            wet[i] = s.underWater();
            height[i] = wet[i] ? s.waterHeightM : s.heightM;
            colour[i] = paint(t, dir, s, pixelM);
        }
    });
    const Vec3d light = normalized(Vec3d(-0.75, 0.30, 0.62));
    std::vector<Vec3d> lit(colour);
    for (int y = 1; y + 1 < h; ++y) {
        for (int x = 1; x + 1 < w; ++x) {
            const size_t i = static_cast<size_t>(y * w + x);
            const double de = (height[i + 1] - height[i - 1]) / (2.0 * pixelM * stretch(y));
            const double dn = (height[i - static_cast<size_t>(w)] - height[i + static_cast<size_t>(w)]) / (2.0 * pixelM);
            const double shade = saturate(dot(normalized(Vec3d(-de, -dn, 1.0)), light));
            lit[i] = colour[i] * (wet[i] ? 1.6 : 0.25 + 2.2 * shade);
        }
    }
    write(out, w, h, lit);
}

// A picture through a lens: columns of ground are marched outwards from the eye into a panorama
// (bearing across, angle above the horizon down), which is then looked at through the camera.
void view(const TerrainModel& t, const char* out, int w, double lat, double lon, double headingDeg, double eyeM, double pitchDeg,
          double sunDeg, double fovDeg, double sunSideDeg) {
    const double r = t.radiusM();
    const int h = w * 9 / 16;
    const Frame f = frameAt(direction(lat, lon));
    const TerrainSample foot = t.sampleAt(f.up);
    const double eyeR = r + std::max(foot.heightM, foot.underWater() ? foot.waterHeightM : -1e9) + eyeM;
    const double focal = 0.5 * w / std::tan(0.5 * fovDeg * kDeg);
    const double perPx = 0.8 / focal; // panorama pixel, radians
    const double halfAz = std::min(kPi, std::atan2(0.5 * w, focal * std::cos(pitchDeg * kDeg) - 0.5 * h * std::fabs(std::sin(pitchDeg * kDeg))) + 0.02);
    const double topEl = std::min(1.5, pitchDeg * kDeg + std::atan(0.5 * h / focal) + 0.02);
    const double botEl = std::max(-1.55, pitchDeg * kDeg - std::atan2(std::hypot(0.5 * h, 0.0), focal) - 0.12);
    const int pw = static_cast<int>(2.0 * halfAz / perPx) + 1, ph = static_cast<int>((topEl - botEl) / perPx) + 1;
    std::vector<Vec3d> pano(static_cast<size_t>(pw) * static_cast<size_t>(ph));
    std::vector<float> deep(pano.size(), 1.0e9f);
    const char* const dist = std::getenv("LAB_DIST"); // how far each point of the picture is, and how much wood stands there (for Tools/qa/far_edge.py)
    std::vector<float> woods(dist ? pano.size() : 0, 0.0f);
    // LAB_PLACES=<file>: what the ground's shader is told at every point of the picture, 16 numbers (Tools/planet_lab/field_paint.py draws with them), and four of the
    // grass planted there: share of tall kinds, how much of the ground it covers, how tall it is for its width, moisture. (LAB_TALL=, LAB_THICK=: tallMeadow and thickTurf.)
    const char* const places = std::getenv("LAB_PLACES"); constexpr size_t kTold = 20;
    std::vector<float> told(places ? pano.size() * kTold : 0, 0.0f);
    const double sunAz = (headingDeg + sunSideDeg) * kDeg, sunEl = sunDeg * kDeg;
    const Vec3d sun = normalized((f.north * std::cos(sunAz) + f.east * std::sin(sunAz)) * std::cos(sunEl) + f.up * std::sin(sunEl));
    const double warm = smoothstep(0.0, 25.0, sunDeg);
    const Vec3d sunLight = mix(Vec3d(2.6, 1.35, 0.6), Vec3d(3.1, 2.9, 2.65), warm), skyLight = mix(Vec3d(0.20, 0.26, 0.38), Vec3d(0.34, 0.45, 0.62), warm);
    const Vec3d haze = mix(Vec3d(0.62, 0.50, 0.42), Vec3d(0.50, 0.62, 0.80), warm);
    const double horizon = std::acos(std::min(1.0, r / eyeR)) * r + 260000.0 * std::min(1.0, r / 640000.0);
    const auto skyAt = [&](double el) { return mix(haze, Vec3d(0.12, 0.26, 0.58), std::pow(saturate(el / 0.9), 0.5)) * (eyeM > 60000.0 ? 0.02 : 1.0); };
    parallel(pw, [&](int x) {
        const double az = headingDeg * kDeg - halfAz + (x + 0.5) * perPx;
        const Vec3d ahead = f.north * std::cos(az) + f.east * std::sin(az);
        int filled = ph; // rows from here down are done
        double s = std::max(0.3, eyeM * std::tan(std::max(0.0, kPi * 0.5 + botEl)) * 0.9);
        while (s < horizon && filled > 0) {
            const double range = std::hypot(s, eyeM);
            const double step = std::max(0.02, range * perPx * (eyeM > s ? 1.0 : std::min(3.0, 1.0 + s / std::max(60.0, eyeM * 6.0))));
            s += step;
            const double a = s / r;
            const Vec3d dir = f.up * std::cos(a) + ahead * std::sin(a);
            // (LAB_GAME: only what the patch of that distance really carries in its pictures.)
            static const int game = std::getenv("LAB_GAME") ? std::atoi(std::getenv("LAB_GAME")) : 0;
            double texel = 0.0;
            if (game) { const double face = r * 0.5 * kPi, edge = face / std::exp2(std::ceil(std::log2(face / std::max(19.0, range / 1.3)))); texel = edge / (edge < 800.0 ? 64.0 : 128.0); }
            const double fine = std::max(std::max(0.05, 2.0 * range * perPx), 1.2 * texel);
            const TerrainSample g = t.sampleAt(dir, fine);
            const double top = r + (g.underWater() ? g.waterHeightM : g.heightM);
            const double el = std::atan2(top * std::cos(a) - eyeR, top * std::sin(a));
            const int row = std::max(0, static_cast<int>((topEl - el) / perPx));
            if (row >= filled) { continue; }
            const double far = std::hypot(top * std::cos(a) - eyeR, top * std::sin(a));
            Vec3d lit;
            const Frame here = frameAt(dir);
            Vec3d n = dir;
            if (!g.underWater()) {
                const double d = std::max(0.25, fine);
                const double he = t.heightAt(normalized(dir + here.east * (d / r)), fine), hn = t.heightAt(normalized(dir + here.north * (d / r)), fine);
                n = normalized(dir - here.east * ((he - g.heightM) / d) - here.north * ((hn - g.heightM) / d));
            }
            double light = saturate(dot(n, sun));
            static const bool unshadowed = std::getenv("LAB_NO_SHADOWS") != nullptr;
            if (light > 0.0 && !unshadowed) {
                const double up = dot(sun, dir);
                const Vec3d flat = normalized(sun - dir * up);
                const double rise = up / std::sqrt(std::max(1e-6, 1.0 - up * up));
                for (double q = std::max(3.0, fine * 2.0); q < 14000.0; q *= 1.45) {
                    const double shade = t.heightAt(normalized(dir + flat * (q / r)), std::max(fine, q * 0.12)) + q * q / (2.0 * r) * 0.0;
                    const double over = shade - (top - r) - q * rise;
                    if (over > 0.0) { light *= 1.0 - saturate(over / (q * 0.02 + 0.2)); if (light <= 0.0) { break; } }
                }
            }
            { const double down = saturate(std::fabs(eyeR * std::cos(a) - top) / std::max(far, 0.1)); gAslant = std::sqrt(1.0 - down * down) / std::max(down, 0.02); gFarM = far; }
            Vec3d base = paint(t, dir, g, fine);
            const float wood = dist ? static_cast<float>(g.underWater() ? -1.0 : wildWoods(t, dir, g, std::acos(std::min(1.0, dot(n, dir))) / kDeg, t.climateAt(dir, g.heightM), 0.0)) : 0.0f;
            lit = times(base, sunLight * light + skyLight * (0.5 + 0.5 * dot(n, dir)));
            if (g.underWater()) { lit = lit + skyAt(0.2) * 0.12; }
            const double thick = 1.0 - std::exp(-far / 60000.0 * std::min(1.0, 9000.0 / std::max(9000.0, eyeM)));
            lit = mix(lit, haze, thick * 0.85);
            if (places && !g.underWater()) {
                const SurfaceColour k = surfaceColourAt(t, dir, g, t.slopeDegAt(dir, std::max(4.0, fine)), 2.0 * fine); const Vec3d m = dir * top; const auto wrap = [](double v) { return static_cast<float>(v - 24576.0 * std::floor(v / 24576.0)); };
                const MeadowSite grown = meadowSiteAt(t, nullptr, dir, g, t.slopeDegAt(dir, std::max(4.0, fine)), fine); const MeadowFootprint patch = meadowFootprintAt(t, nullptr, dir, g, t.slopeDegAt(dir, std::max(4.0, fine)), k.canopy, fine);
                const float all[kTold] = {wrap(m.x), wrap(-m.y), wrap(m.z), static_cast<float>(std::fabs(eyeR * std::cos(a) - top) / std::max(far, 0.1)), static_cast<float>(k.ground.x), static_cast<float>(k.ground.y), static_cast<float>(k.ground.z), static_cast<float>(k.plants), static_cast<float>(k.rock), static_cast<float>(k.sand), static_cast<float>(k.canopy), static_cast<float>(light), static_cast<float>(far),
                    static_cast<float>(dot(n, normalized(f.up * eyeR - m))), static_cast<float>(-dot(ahead, f.east)), static_cast<float>(-dot(ahead, f.north)),
                    static_cast<float>(grown.pasture), static_cast<float>(patch.projectedDensity), static_cast<float>(patch.aspect), static_cast<float>(t.climateAt(dir, g.heightM).moisture)}; // (last: how squarely the ground faces the eye, and the way to the eye)
                for (int y = row; y < filled; ++y) { std::copy(all, all + kTold, told.begin() + static_cast<std::ptrdiff_t>((static_cast<size_t>(y) * static_cast<size_t>(pw) + static_cast<size_t>(x)) * kTold)); }
            }
            for (int y = row; y < filled; ++y) { const size_t at = static_cast<size_t>(y) * static_cast<size_t>(pw) + static_cast<size_t>(x); pano[at] = lit; deep[at] = static_cast<float>(far); if (dist) { woods[at] = wood; } }
            filled = row;
        }
        for (int y = 0; y < filled; ++y) {
            pano[static_cast<size_t>(y) * static_cast<size_t>(pw) + static_cast<size_t>(x)] = skyAt(topEl - (y + 0.5) * perPx);
        }
    });
    if (woodWay() == 3) {
        // The planted trees, each an egg of its true size with a light and a dark side, and the shade it throws.
        const int level = levelForEdgeLength(r, kStandNodeM); std::vector<NodeId> nodes; std::vector<uint64_t> known;
        for (double q = 0.0; q < gTreesM; q += 150.0) { for (double az = -halfAz; az <= halfAz; az += std::max(0.02, 120.0 / std::max(q, 200.0))) {
            const Vec3d ahead = f.north * std::cos(headingDeg * kDeg + az) + f.east * std::sin(headingDeg * kDeg + az); const NodeId n = nodeContaining(normalized(f.up * r + ahead * q), level);
            if (std::find(known.begin(), known.end(), packNodeId(n)) == known.end()) { known.push_back(packNodeId(n)); nodes.push_back(n); }
        } }
        std::vector<std::vector<StandTree>> stands(nodes.size()); parallel(static_cast<int>(nodes.size()), [&](int i) { scatterStands(t, nodes[static_cast<size_t>(i)], stands[static_cast<size_t>(i)]); });
        const auto place = [&](const Vec3d& p, double& x, double& y, double& far) { const Vec3d q = p - f.up * eyeR; const double e = dot(q, f.east), n = dot(q, f.north), u = dot(q, f.up); const double az = std::remainder(std::atan2(e, n) - headingDeg * kDeg, 2.0 * kPi); far = length(q); x = (az + halfAz) / perPx; y = (topEl - std::atan2(u, std::hypot(e, n))) / perPx; };
        size_t drawn = 0; std::vector<Vec3d> shaded(pano);
        for (int pass = 0; pass < 2; ++pass) { for (const auto& stand : stands) { for (const StandTree& one : stand) { const ScatterInstance& tree = one.at;
            const double lot = hashToUnit(mix64(tree.variant * 7919ull + static_cast<uint64_t>(std::fabs(static_cast<double>(tree.yawRad)) * 1.0e6))), tall = static_cast<double>(one.heightM), wide = habitOf(one.wood).crownShare * tall * 1.1, deepM = 0.31 * tall;
            const Vec3d up = normalized(tree.position), foot = tree.position; double x = 0, y = 0, far = 0;
            const double lie = dot(sun, up); const Vec3d away = normalized(up * lie - sun); const double reach = 0.64 * tall * std::sqrt(1.0 - lie * lie) / std::max(lie, 0.12);
            place(pass == 0 ? foot + away * reach : foot + up * (tall - deepM), x, y, far); if (far > gTreesM || far < 4.0) { continue; }
            const double down = saturate(dot(f.up * eyeR - foot, up) / far), rx = wide / far / perPx, ry = (pass == 0 ? wide * down : std::hypot(wide * down, deepM * std::sqrt(1.0 - down * down))) / far / perPx; if (pass == 1) { ++drawn; }
            static const Vec3d kKinds[] = {{0.62, 0.80, 0.95}, {1.25, 1.16, 0.80}, {1.05, 1.16, 0.80}, {1.25, 1.28, 0.85}, {0.95, 1.00, 1.10}}; const Vec3d crown = times(canopyColour(0.5, 0.5), kKinds[static_cast<int>(one.wood)]) * (2.05 * (0.72 + 0.56 * lot));
            const double area = std::min(1.0, rx * ry * kPi); const int x0 = static_cast<int>(std::floor(x - rx)), x1 = static_cast<int>(std::floor(x + rx)), y0 = static_cast<int>(std::floor(y - ry)), y1 = static_cast<int>(std::floor(y + ry));
            for (int j = y0; j <= y1; ++j) { for (int i = x0; i <= x1; ++i) {
                if (i < 0 || j < 0 || i >= pw || j >= ph) { continue; } const size_t at = static_cast<size_t>(j) * static_cast<size_t>(pw) + static_cast<size_t>(i); const double u = (i + 0.5 - x) / std::max(rx, 0.71), v = (j + 0.5 - y) / std::max(ry, 0.71), q = u * u + v * v;
                if (q > 1.0 || (pass == 1 && static_cast<double>(deep[at]) < far - 1.5 * wide)) { continue; }
                const double much = rx < 0.71 || ry < 0.71 ? area : 1.0;
                if (pass == 0) { shaded[at] = mix(shaded[at], shaded[at] * 0.34, 0.75 * much); }
                else { const double side = std::sin(sunSideDeg * kDeg), glow = clampd(0.62 - 0.55 * v + 0.40 * u * side, 0.12, 1.5); shaded[at] = mix(shaded[at], times(crown, sunLight * (0.75 * glow) + skyLight * 0.5), 0.92 * much); if (much > 0.6) { deep[at] = static_cast<float>(far); } }
            } }
        } } }
        pano = shaded; std::printf("%zu trees drawn out to %.0f m\n", drawn, gTreesM);
    }
    if (std::getenv("LAB_PLANTS")) {
        // For scale: grey figures of 1.8 m at 6 and 20 m, and simple tufts where the game's own rules put its plants, with a carpet of grass between them.
        struct Blade { double x0, y0, x1, y1, far, wide; Vec3d c; };
        std::vector<Blade> blades;
        const auto place = [&](const Vec3d& p, double& x, double& y, double& far) { const Vec3d q = p - f.up * eyeR; const double e = dot(q, f.east), n = dot(q, f.north), u = dot(q, f.up); const double az = std::remainder(std::atan2(e, n) - headingDeg * kDeg, 2.0 * kPi);
            x = (az + halfAz) / perPx; y = (topEl - std::atan2(u, std::hypot(e, n))) / perPx; far = length(q); };
        const auto tuft = [&](const Vec3d& foot, double tall, double broad, int many, const Vec3d& colour, uint64_t id) {
            const Frame here = frameAt(normalized(foot));
            for (int k = 0; k < many; ++k) {
                const uint64_t lot = mix64(id + 977ull * static_cast<uint64_t>(k)); const double a = 2.0 * kPi * hashToUnit(lot), o = broad * std::sqrt(hashToUnit(mix64(lot + 1u))), grown = tall * (0.45 + 0.55 * hashToUnit(mix64(lot + 2u)));
                const Vec3d side = here.east * std::cos(a) + here.north * std::sin(a), root = foot + side * (0.45 * o), tip = foot + side * (1.1 * o) + here.up * grown; Blade b; double ft = 0;
                place(root, b.x0, b.y0, b.far); place(tip, b.x1, b.y1, ft); b.wide = std::max(1.0, 0.007 / b.far / perPx);
                const double lit = 0.55 + 0.75 * hashToUnit(mix64(lot + 3u)); b.c = times(colour * lit, sunLight * 0.62 + skyLight * 0.7); blades.push_back(b);
            }
        };
        const double rain = t.natureAt(f.up, 0.0).rain, dry = 1.0 - smoothstep(0.28, 0.46, rain);
        for (double s = 1.2; s < 60.0; s += 0.10 + 0.020 * s) { for (double az = -halfAz; az < halfAz; az += (0.10 + 0.020 * s) / s) {
            const uint64_t id = mix64(static_cast<uint64_t>(s * 1000.0) * 7919ull + static_cast<uint64_t>((az + 7.0) * 100000.0)); if (hashToUnit(id) < 0.72 * dry) { continue; }
            const double at = s * (1.0 + 0.06 * (hashToUnit(mix64(id + 5u)) - 0.5)), way = headingDeg * kDeg + az + 0.05 * (hashToUnit(mix64(id + 6u)) - 0.5);
            const Vec3d dir = normalized(f.up * r + (f.north * std::cos(way) + f.east * std::sin(way)) * at); const TerrainSample g = t.sampleAt(dir); if (g.underWater()) { continue; }
            const double kind = 0.5 + 0.5 * gradientNoise3(dir * (r / 7.0), 4711u);
            tuft(dir * (r + g.heightM), lerpd(0.13, 0.17, dry) * (0.6 + 0.8 * kind) * (rain < 0.55 ? 0.8 : 1.0), 0.10 + 0.012 * s, 6, mix(mix(Vec3d(0.075, 0.115, 0.030), Vec3d(0.150, 0.150, 0.050), kind), Vec3d(0.26, 0.21, 0.11), dry), id);
        } }
        for (int kind = 0; kind < static_cast<int>(MeadowPlant::Count); ++kind) {
            const MeadowPlant plant = static_cast<MeadowPlant>(kind); const MeadowPlantHabit& habit = habitOf(plant); std::vector<NodeId> nodes; nodesWithinRange(f.up, r, levelForEdgeLength(r, habit.nodeEdgeM), 70.0, nodes);
            static const Vec3d kTone[] = {{0.10, 0.12, 0.035}, {0.06, 0.10, 0.03}, {0.07, 0.11, 0.035}, {0.22, 0.17, 0.10}, {0.17, 0.14, 0.06}, {0.05, 0.075, 0.025}, {0.05, 0.085, 0.025}, {0.25, 0.20, 0.10}, {0.13, 0.12, 0.06}, {0.16, 0.15, 0.07}, {0.12, 0.09, 0.06}};
            for (const NodeId& n : nodes) { std::vector<ScatterInstance> all; scatterMeadow(t, n, plant, all); for (const ScatterInstance& one : all) { const double tall = static_cast<double>(one.scale); if (length(one.position - f.up * eyeR) < 1.5) { continue; }
                tuft(one.position, tall, 0.34 * tall, plant == MeadowPlant::Shrub || plant == MeadowPlant::DryShrub || plant == MeadowPlant::Young ? 90 : 26, kTone[kind], one.variant * 131ull + static_cast<uint64_t>(std::fabs(one.position.x) * 100.0)); } }
        }
        std::sort(blades.begin(), blades.end(), [](const Blade& a, const Blade& b) { return a.far > b.far; });
        const auto spot = [&](int x, int y, double far, const Vec3d& c, double much) { if (x < 0 || y < 0 || x >= pw || y >= ph) { return; } const size_t at = static_cast<size_t>(y) * static_cast<size_t>(pw) + static_cast<size_t>(x); if (static_cast<double>(deep[at]) < far - 0.35 - 0.02 * far) { return; } pano[at] = mix(pano[at], c, much); };
        const auto person = [&](double away, double aside) {
            const Vec3d ahead = f.north * std::cos(headingDeg * kDeg + aside) + f.east * std::sin(headingDeg * kDeg + aside), dir = normalized(f.up * r + ahead * away); double x = 0, y = 0, far = 0;
            place(dir * (r + t.sampleAt(dir).heightM), x, y, far); const double m = 1.0 / far / perPx;
            for (int j = static_cast<int>(y - 1.85 * m); j <= static_cast<int>(y); ++j) { for (int i = static_cast<int>(x - 0.4 * m); i <= static_cast<int>(x + 0.4 * m); ++i) {
                const double u = (i + 0.5 - x) / m, v = (y - j - 0.5) / m; double half = 0.0, mid = 0.0;
                if (v > 1.55) { half = 0.10 * std::sqrt(std::max(0.0, 1.0 - std::pow((v - 1.675) / 0.125, 2.0))); } else if (v > 1.48) { half = 0.06; } else if (v > 0.85) { half = lerpd(0.17, 0.235, smoothstep(0.95, 1.40, v)); } else { mid = u < 0.0 ? -0.10 : 0.10; half = 0.075; }
                if (std::fabs(u - mid) < half) { const double round = 0.55 + 0.45 * (u - mid) / half * (std::sin(sunSideDeg * kDeg) >= 0.0 ? 1.0 : -1.0); spot(i, j, far, Vec3d(0.36, 0.36, 0.37) * (0.45 + 1.0 * round), 1.0); }
            } }
        };
        bool near = false, wide = false;
        for (size_t k = 0; k <= blades.size(); ++k) {
            const double far = k < blades.size() ? blades[k].far : 0.0; if (!wide && far < 20.0) { wide = true; person(20.0, -0.16); } if (!near && far < 6.0) { near = true; person(6.0, 0.24); } if (k == blades.size()) { break; }
            const Blade& b = blades[k]; const int steps = std::max(1, static_cast<int>(std::max(std::fabs(b.x1 - b.x0), std::fabs(b.y1 - b.y0)))); if (steps > 4000) { continue; }
            for (int q = 0; q <= steps; ++q) { const double w1 = static_cast<double>(q) / steps, wide1 = std::max(1.0, b.wide * (1.0 - 0.8 * w1)); const double x = lerpd(b.x0, b.x1, w1); for (int i = 0; i < static_cast<int>(wide1 + 0.5); ++i) { spot(static_cast<int>(x + i - 0.5 * wide1), static_cast<int>(lerpd(b.y0, b.y1, w1)), b.far, b.c * (0.45 + 0.65 * w1), 0.85); } }
        }
    }
    std::vector<Vec3d> image(static_cast<size_t>(w * h));
    std::vector<float> farther(dist ? static_cast<size_t>(w * h) * 2 : 0);
    std::vector<float> seen(places ? static_cast<size_t>(w * h) * kTold : 0);
    const double cp = std::cos(pitchDeg * kDeg), sp = std::sin(pitchDeg * kDeg);
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            const double dx = x + 0.5 - w * 0.5, dy = h * 0.5 - y - 0.5;
            const double fwd = focal * cp - dy * sp, up = focal * sp + dy * cp;
            const double az = std::atan2(dx, fwd), el = std::atan2(up, std::hypot(dx, fwd));
            const int px = static_cast<int>((az + halfAz) / perPx), py = static_cast<int>((topEl - el) / perPx);
            const Vec3d c = px >= 0 && px < pw && py >= 0 && py < ph ? pano[static_cast<size_t>(py) * static_cast<size_t>(pw) + static_cast<size_t>(px)] : Vec3d(0, 0, 0);
            const auto film = [](double v) { v *= 0.62; return v * (2.51 * v + 0.03) / (v * (2.43 * v + 0.59) + 0.14); };
            image[static_cast<size_t>(y * w + x)] = Vec3d(film(c.x), film(c.y), film(c.z));
            if (places && px >= 0 && px < pw && py >= 0 && py < ph) { const auto from = told.begin() + static_cast<std::ptrdiff_t>((static_cast<size_t>(py) * static_cast<size_t>(pw) + static_cast<size_t>(px)) * kTold); std::copy(from, from + kTold, seen.begin() + static_cast<std::ptrdiff_t>(static_cast<size_t>(y * w + x) * kTold)); }
            if (dist && px >= 0 && px < pw && py >= 0 && py < ph) { const size_t at = static_cast<size_t>(py) * static_cast<size_t>(pw) + static_cast<size_t>(px); farther[static_cast<size_t>(y * w + x) * 2] = deep[at]; farther[static_cast<size_t>(y * w + x) * 2 + 1] = woods[at]; }
        }
    }
    write(out, w, h, image);
    if (places) { if (std::FILE* file = std::fopen(places, "wb")) { const int size[2] = {w, h}; std::fwrite(size, sizeof(int), 2, file); std::fwrite(seen.data(), sizeof(float), seen.size(), file); std::fclose(file); } }
    if (dist) { if (std::FILE* file = std::fopen(dist, "wb")) { const int size[2] = {w, h}; std::fwrite(size, sizeof(int), 2, file); std::fwrite(farther.data(), sizeof(float), farther.size(), file); std::fclose(file); } }
}
} // namespace

// The baked map by itself: height as light and shade, coloured by one of its marks.
// What the game really draws: its patches for this eye, their triangles, and on them their own pictures of facing, rock and
// snow. The other views follow the height function and so cannot show what a grid makes of it.
void meshView(const TerrainModel& t, const char* out, int w, double lat, double lon, double headingDeg, double eyeM, double pitchDeg, double fovDeg, int maxLevel, double reachM) {
    const double r = t.radiusM();
    const int h = w * 9 / 16;
    const Frame f = frameAt(direction(lat, lon));
    const double ground = t.heightAt(f.up);
    const Vec3d eye = f.up * (r + ground + eyeM);
    LodParams lod;
    lod.radiusM = r; lod.minHeightM = t.params().living ? 0.0 : std::min(0.0, t.minHeightM()); lod.maxHeightM = t.maxHeightM();
    lod.minLevel = 4; lod.maxLevel = maxLevel; lod.splitDistanceFactor = 1.18;
    if (const char* e = std::getenv("LAB_SPLIT")) { lod.splitDistanceFactor = std::atof(e); }
    std::vector<NodeId> leaves;
    selectLeaves(eye, ground, lod, leaves);
    leaves.erase(std::remove_if(leaves.begin(), leaves.end(), [&](const NodeId& n) {
        return length(nodeCenterDirection(n) * (r + ground) - eye) > reachM + nodeEdgeLengthM(n, r); }), leaves.end());
    const double az = headingDeg * kDeg, pt = pitchDeg * kDeg;
    const Vec3d flat = f.north * std::cos(az) + f.east * std::sin(az), right = f.east * std::cos(az) - f.north * std::sin(az);
    const Vec3d fwd = flat * std::cos(pt) + f.up * std::sin(pt), top = f.up * std::cos(pt) - flat * std::sin(pt);
    const double focal = 0.5 * w / std::tan(0.5 * fovDeg * kDeg);
    const Vec3d sun = normalized(right * -0.7 + f.up * 0.75 - flat * 0.25);
    std::vector<ChunkMesh> meshes(leaves.size());
    std::vector<ChunkDetail> details(leaves.size());
    parallel(static_cast<int>(leaves.size()), [&](int i) {
        const size_t k = static_cast<size_t>(i);
        ChunkMeshParams plan = strataLandscape(t, leaves[k]);
        plan.calmEdge = !std::getenv("LAB_STAIRS"); plan.sharedEdge = !std::getenv("LAB_PRIOR_EDGES");
        buildChunkMesh(t, leaves[k], plan, meshes[k]);
        if (!plan.calmEdge) { meshes[k].broad.clear(); }
        buildChunkDetail(t, leaves[k], chunkDetailResolution(leaves[k], r, plan), details[k], &meshes[k]);
    });
    double finest = 1e9; size_t triangles = 0;
    for (const ChunkMesh& m : meshes) { finest = std::min(finest, m.cellSizeM); triangles += m.surfaceIndexCount / 3; }
    std::fprintf(stderr, "%zu patches, finest cell %.2f m, %zu triangles\n", leaves.size(), finest, triangles);
    std::vector<Vec3d> image(static_cast<size_t>(w * h), Vec3d(0.36, 0.50, 0.72));
    std::vector<double> depth(image.size(), 0.0); // one over the distance
    struct Corner { double x, y, z, u, v; Vec3d n; };
    for (size_t k = 0; k < meshes.size(); ++k) {
        const ChunkMesh& m = meshes[k];
        const ChunkDetail& d = details[k];
        const uint32_t side = static_cast<uint32_t>(std::lround(std::sqrt(double(m.surfaceVertexCount))));
        for (size_t q = 0; q + 2 < m.surfaceIndexCount; q += 3) {
            std::vector<Corner> poly;
            for (size_t c = 0; c < 3; ++c) {
                const uint32_t at = m.indices[q + c];
                const Vec3d p = m.origin + toDouble(m.positions[at]) - eye;
                poly.push_back({dot(p, right), dot(p, top), dot(p, fwd), double(at % side) / (side - 1), double(at / side) / (side - 1), toDouble(m.normals[at])});
            }
            std::vector<Corner> cut; // to what lies before the lens
            for (size_t c = 0; c < 3; ++c) {
                const Corner &a = poly[c], &b = poly[(c + 1) % 3];
                if (a.z > 0.1) { cut.push_back(a); }
                if ((a.z > 0.1) != (b.z > 0.1)) { const double s = (0.1 - a.z) / (b.z - a.z); cut.push_back({a.x + s * (b.x - a.x), a.y + s * (b.y - a.y), 0.1, a.u + s * (b.u - a.u), a.v + s * (b.v - a.v), a.n + (b.n - a.n) * s}); }
            }
            for (size_t c = 2; c < cut.size(); ++c) {
                const Corner* v[3] = {&cut[0], &cut[c - 1], &cut[c]};
                double sx[3], sy[3];
                for (int e = 0; e < 3; ++e) { sx[e] = w * 0.5 + focal * v[e]->x / v[e]->z; sy[e] = h * 0.5 - focal * v[e]->y / v[e]->z; }
                const double area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0]);
                if (std::fabs(area) < 1e-9) { continue; }
                const int x0 = std::max(0, int(std::floor(std::min({sx[0], sx[1], sx[2]})))), x1 = std::min(w - 1, int(std::ceil(std::max({sx[0], sx[1], sx[2]}))));
                const int y0 = std::max(0, int(std::floor(std::min({sy[0], sy[1], sy[2]})))), y1 = std::min(h - 1, int(std::ceil(std::max({sy[0], sy[1], sy[2]}))));
                for (int y = y0; y <= y1; ++y) { for (int x = x0; x <= x1; ++x) {
                    const double px = x + 0.5, py = y + 0.5;
                    double b1 = ((px - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (py - sy[0])) / area, b2 = ((sx[1] - sx[0]) * (py - sy[0]) - (px - sx[0]) * (sy[1] - sy[0])) / area;
                    double b0 = 1.0 - b1 - b2;
                    if (b0 < -1e-6 || b1 < -1e-6 || b2 < -1e-6) { continue; }
                    b0 /= v[0]->z; b1 /= v[1]->z; b2 /= v[2]->z;
                    const double near = b0 + b1 + b2;
                    double& before = depth[static_cast<size_t>(y * w + x)];
                    if (near <= before) { continue; }
                    before = near;
                    const double u = (b0 * v[0]->u + b1 * v[1]->u + b2 * v[2]->u) / near * (d.size - 1), vv = (b0 * v[0]->v + b1 * v[1]->v + b2 * v[2]->v) / near * (d.size - 1);
                    const int iu = std::clamp(int(u), 0, d.size - 2), iv = std::clamp(int(vv), 0, d.size - 2);
                    double texel[4];
                    for (int c4 = 0; c4 < 4; ++c4) {
                        const auto of = [&](int a, int b) { return double(d.texels[static_cast<size_t>(((iv + b) * d.size + iu + a) * 4 + c4)]); };
                        texel[c4] = lerpd(lerpd(of(0, 0), of(1, 0), u - iu), lerpd(of(0, 1), of(1, 1), u - iu), vv - iv);
                    }
                    const double e = (texel[0] - 128.0) / 127.0, nn = (texel[1] - 128.0) / 127.0;
                    const Vec3d normal = normalized(d.east * e + d.north * nn + d.up * std::sqrt(std::max(0.0, 1.0 - e * e - nn * nn)));
                    const double snow = t.params().living ? texel[3] / 255.0 : 0.0;
                    const Vec3d base = mix(mix(Vec3d(0.16, 0.18, 0.07), Vec3d(0.30, 0.27, 0.24), texel[2] / 255.0), Vec3d(0.85, 0.88, 0.92), snow);
                    image[static_cast<size_t>(y * w + x)] = mix(base * (0.22 + 0.95 * saturate(dot(normal, sun))), Vec3d(0.45, 0.56, 0.72), 1.0 - std::exp(-1.0 / near / 30000.0));
                } }
            }
        }
    }
    // The rocks set into the walls, if LAB_SCANS names their shapes (scans_arden.bin).
    if (const char* file = std::getenv("LAB_SCANS")) {
        struct Scan { std::vector<float> at; std::vector<int> tri; };
        std::vector<Scan> scans(cragForms(t.params().terrainKind == EPlanetTerrainKind::Desert).size());
        std::FILE* in = std::fopen(file, "rb");
        if (!in) { std::fprintf(stderr, "no scans %s\n", file); std::exit(1); }
        for (Scan& s : scans) {
            int n[2];
            if (std::fread(n, 4, 2, in) != 2) { std::exit(1); }
            s.at.resize(static_cast<size_t>(n[0]) * 3); s.tri.resize(static_cast<size_t>(n[1]) * 3);
            if (std::fread(s.at.data(), 4, s.at.size(), in) != s.at.size() || std::fread(s.tri.data(), 4, s.tri.size(), in) != s.tri.size()) { std::exit(1); }
        }
        std::fclose(in);
        std::vector<NodeId> nodes;
        nodesWithinRange(f.up, r, levelForEdgeLength(r, 128.0), std::min(reachM, 700.0), nodes);
        std::vector<std::vector<CragPiece>> found(nodes.size());
        parallel(static_cast<int>(nodes.size()), [&](int i) { scatterCrags(t, nodes[static_cast<size_t>(i)], found[static_cast<size_t>(i)]); });
        size_t count = 0;
        for (const auto& some : found) { for (const CragPiece& p : some) {
            ++count;
            const Vec3d side = cross(p.up, p.out);
            const Scan& s = scans[static_cast<size_t>(p.form)];
            for (size_t q = 0; q + 2 < s.tri.size(); q += 3) {
                double x[3], y[3], z[3]; Vec3d c[3]; bool behind = false;
                for (size_t e = 0; e < 3; ++e) {
                    const float* a = &s.at[static_cast<size_t>(s.tri[q + e]) * 3];
                    c[e] = p.position + (side * double(a[0]) + p.up * double(a[1]) + p.out * double(a[2])) * p.scale - eye;
                    z[e] = dot(c[e], fwd); behind = behind || z[e] < 0.1;
                    x[e] = w * 0.5 + focal * dot(c[e], right) / z[e]; y[e] = h * 0.5 - focal * dot(c[e], top) / z[e];
                }
                if (behind) { continue; }
                const Vec3d normal = normalized(cross(c[1] - c[0], c[2] - c[0]));
                const double area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]);
                if (std::fabs(area) < 1e-9) { continue; }
                const bool back = dot(normal, c[0]) > 0.0; // (red: one looks into an open back)
                const Vec3d colour = back ? Vec3d(0.6, 0.05, 0.05) : Vec3d(0.33, 0.29, 0.25) * (0.22 + 0.95 * saturate(dot(normal, sun)));
                for (int py = std::max(0, int(std::min({y[0], y[1], y[2]}))); py <= std::min(h - 1, int(std::max({y[0], y[1], y[2]}))); ++py) {
                    for (int px = std::max(0, int(std::min({x[0], x[1], x[2]}))); px <= std::min(w - 1, int(std::max({x[0], x[1], x[2]}))); ++px) {
                        const double b1 = ((px + 0.5 - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py + 0.5 - y[0])) / area, b2 = ((x[1] - x[0]) * (py + 0.5 - y[0]) - (px + 0.5 - x[0]) * (y[1] - y[0])) / area;
                        if (b1 < 0.0 || b2 < 0.0 || b1 + b2 > 1.0) { continue; }
                        const double near = (1.0 - b1 - b2) / z[0] + b1 / z[1] + b2 / z[2];
                        double& before = depth[static_cast<size_t>(py * w + px)];
                        if (near > before) { before = near; image[static_cast<size_t>(py * w + px)] = colour; }
                    }
                }
            }
        } }
        std::fprintf(stderr, "%zu rocks in %zu nodes\n", count, nodes.size());
    }
    write(out, w, h, image);
}

int bakedMap(int argc, char** argv) {
    NatureMap map;
    if (!map.load(std::string("Content/Terrain/Stamps/") + argv[1] + "/" + natureFile(argv[1]))) { return 1; }
    const int w = std::atoi(argv[4]);
    const bool all = argc < 8;
    const int h = all ? w / 2 : w;
    const double r = map.radiusM(), span = all ? 0.0 : std::atof(argv[7]), pixelM = all ? kPi * r / h : span / w;
    const Frame f = all ? Frame{} : frameAt(direction(std::atof(argv[5]), std::atof(argv[6])));
    const char* mark = std::getenv("LAB_MARK");
    const char kind = mark ? mark[0] : 'h';
    std::vector<Vec3d> out(static_cast<size_t>(w * h));
    parallel(h, [&](int y) {
        for (int x = 0; x < w; ++x) {
            const Vec3d d = all ? direction(90.0 - 180.0 * (y + 0.5) / h, 360.0 * (x + 0.5) / w - 180.0)
                                : normalized(f.up + (f.east * ((x + 0.5 - w * 0.5) * pixelM) + f.north * ((h * 0.5 - y - 0.5) * pixelM)) * (1.0 / r));
            const NatureSample s = map.at(d, 2.0 * pixelM);
            const Frame at = frameAt(d);
            const Vec3d n = normalized(at.up - s.uphill * (pixelM > 2000.0 ? 4.0 : pixelM > 400.0 ? 2.0 : 1.0));
            const double shade = saturate(dot(n, normalized(at.east * -0.75 + at.north * 0.3 + at.up * 0.62)));
            const double low = map.lowestM() < 0.0 ? 0.0 : map.lowestM();
            const double t = saturate((s.heightM - low) / 3600.0);
            Vec3d c = mix(mix(Vec3d(0.10, 0.17, 0.09), Vec3d(0.42, 0.36, 0.20), t * 3.0), Vec3d(0.75, 0.73, 0.70), t * 1.7 - 0.5);
            const double v = kind == 'f' ? s.flow : kind == 's' ? s.sandM / 120.0 : kind == 'a' ? s.alluvium : kind == 'r' ? s.rain : kind == 'k' ? s.rock : s.hard;
            if (kind != 'h') { c = mix(Vec3d(0.5, 0.25, 0.1), Vec3d(0.05, 0.3, 0.6), v); }
            if (std::strcmp(argv[1], "kharis") != 0 && s.heightM <= 0.0) { c = Vec3d(0.02, 0.06, 0.12); }
            out[static_cast<size_t>(y * w + x)] = c * (0.2 + 1.9 * shade);
        }
    });
    write(argv[3], w, h, out);
    return 0;
}

// (LAB_CANYONS=.2: a landform that is still being shaped and sleeps in the game's own numbers.)
static bool natureFor(const std::string& name, NatureParams& p) {
    if (!natureOf(name, p)) { return false; }
    if (std::getenv("LAB_PRIOR_BUMPS")) { p.bumps = 0.0; }
    if (std::getenv("LAB_SHORES")) { p.shores = 1.0; } // (as -TrueShores)
    if (const char* v = std::getenv("LAB_NO")) { const std::string no = v; const auto off = [&](const char* w, double& x) { if (no.find(w) != std::string::npos) { x = 0.0; } }; off("loops", p.riverLoops); off("spurs", p.gorgeLedges); off("snowfields", p.snowfields); off("ledges", p.greenLedges); off("dunes", p.greatDunes); off("hills", p.hills); off("draws", p.draws); off("edges", p.woodEdges); off("crops", p.outcrops); off("gorges", p.gorges); off("strata", p.strata); off("craters", p.craters); off("lava", p.lava); off("cones", p.cones); off("yardangs", p.yardangs); off("terraces", p.terraces); off("flats", p.flats); off("crest", p.crestM); off("sand", p.sand); }
    if (const char* v = std::getenv("LAB_CANYONS")) { p.canyons = std::atof(v); }
    if (const char* v = std::getenv("LAB_CREST")) { p.crestM = std::atof(v); }
    if (const char* v = std::getenv("LAB_GULLY")) { p.gullyDepth = std::atof(v); }
    return true;
}

int main(int argc, char** argv) {
    if (argc >= 5 && std::string(argv[2]) == "baked") { return bakedMap(argc, argv); }
    if (argc < 3) { std::fprintf(stderr, "see the top of Tools/planet_lab/lab.cpp\n"); return 2; }
    if (const char* p = std::getenv("LAB_COLOUR")) { gPaint = p; }
    TerrainModel t(world(argv[1]));
    const char* nature = std::getenv("LAB_NATURE"); // 0: the ground as it was before the baked country
    if (!nature || nature[0] != '0') {
        auto map = std::make_shared<NatureMap>();
        const std::string name = argv[1];
        if (map->load("Content/Terrain/Stamps/" + name + "/" + natureFile(name))) { 
            NatureParams p = name == "kharis" ? kharisNature() : ardenNature();
            natureFor(name, p);
            if (const char* much = std::getenv("LAB_TALL")) { p.tallMeadow = std::atof(much); }
            if (const char* much = std::getenv("LAB_THICK")) { p.thickTurf = std::atof(much); }
            if (std::getenv("LAB_STAIRS")) { p.strataBroken = p.strataLowOnly = p.strataFinest = 0.0; } // the ledges as they were in the fifth round
            t.setNature(map, p);
        }
    }
    const std::string mode = argv[2];
    const double r = t.radiusM();
    const auto num = [&](int i, double other) { return i < argc ? std::atof(argv[i]) : other; };
    if (mode == "map" && argc >= 5) {
        const int w = std::atoi(argv[4]), h = w / 2;
        const double pixelM = kPi * r / h;
        flat(t, argv[3], w, h, pixelM, [&](double x, double y) { return direction(90.0 - 180.0 * y / h, 360.0 * x / w - 180.0); },
             [&](int y) { return std::max(0.05, std::cos((90.0 - 180.0 * (y + 0.5) / h) * kDeg)); });
        return 0;
    }
    if (mode == "area" && argc >= 8) {
        const int n = std::atoi(argv[4]);
        const Frame f = frameAt(direction(num(5, 0), num(6, 0)));
        const double span = num(7, 1e4), pixelM = span / n;
        flat(t, argv[3], n, n, pixelM, [&](double x, double y) {
            return normalized(f.up + (f.east * ((x - n * 0.5) * pixelM) + f.north * ((n * 0.5 - y) * pixelM)) * (1.0 / r)); },
             [](int) { return 1.0; });
        return 0;
    }
    if (mode == "view" && argc >= 11) {
        view(t, argv[3], std::atoi(argv[4]), num(5, 0), num(6, 0), num(7, 0), num(8, 2), num(9, 0), num(10, 40), num(11, 75), num(12, 70));
        return 0;
    }
    if (mode == "mesh" && argc >= 11) {
        meshView(t, argv[3], std::atoi(argv[4]), std::atof(argv[5]), std::atof(argv[6]), std::atof(argv[7]), std::atof(argv[8]), std::atof(argv[9]), std::atof(argv[10]),
                 levelForEdgeLength(t.radiusM(), 19.0), num(11, 4000));
        return 0;
    }
    if (mode == "jagged") {
        // Jagged lines on steep ground: on the patches that are really drawn, at every size of patch, how often does the ground
        // (or the rock and snow on it) bend up, down, up and down again from one corner to the next along a row? Ground does that seldom, a grid that is
        // asked for more than it can carry does it all the time. What counts is the worst square of 8 by 8 cells of a patch: one combed
        // slope is seen, and the mean of the patch hides it. The last number chooses other places. Ends with 1 above the limits.
        struct Place { std::string name; Vec3d at; };
        std::vector<Place> places;
        const bool dry = std::string(argv[1]) == "kharis";
        if (dry) { places = {{"canyon", direction(1.45, -118.99)}, {"great wall", direction(-44.632, -30.4056)}}; }
        else { places = {{"snow range", direction(-46.0, -128.0)}, {"snow face", direction(-45.2211, -130.32)}, {"forest wall", direction(17.2301, -57.8315)}, {"river wall", direction(22.06285, -60.88765)}}; }
        const uint64_t seed = static_cast<uint64_t>(num(5, 0)) * 1000000;
        if (seed) { places.clear(); }
        for (uint64_t i = 0; places.size() < 10 && i < 400000; ++i) {
            const double z = hashToUnit(mix64(i * 2 + 9001 + seed)) * 1.8 - 0.9, lon = hashToUnit(mix64(i * 2 + 9002 + seed)) * 2.0 * kPi, ring = std::sqrt(1.0 - z * z);
            const Frame f = frameAt(Vec3d(ring * std::cos(lon), ring * std::sin(lon), z));
            if (t.wildAt(f.up) < 1.0) { continue; }
            const auto high = [&](const Vec3d& side, double q) { return t.heightAt(normalized(f.up + side * (q / r))); };
            const double rise = std::hypot(high(f.east, 60.0) - high(f.east, -60.0), high(f.north, 60.0) - high(f.north, -60.0)) / 120.0;
            if (rise > 0.8 && t.heightAt(f.up) > 5.0) { char name[60]; std::snprintf(name, sizeof name, "%.3f %.3f", 90.0 - std::acos(z) / kDeg, std::remainder(lon, 2.0 * kPi) / kDeg); places.push_back({name, f.up}); }
        }
        // (Far mountains are drawn with cells of a hundred metres and more: true ridges come close to what these can carry.)
        // (The limits are what the clean land of December 2026 reaches, on places the measure was not made on. One or two odd spots in
        // ten places are let pass; the stairs and seams of the land before gave ten to twenty-six on Arden.)
        const double most = num(3, 0.022), mostStuff = num(4, 0.03), mostFar = 0.10;
        const int spared = 2;
        if (!t.nature()) { std::printf("jagged: %s has no baked country here, nothing checked\n", argv[1]); return 0; }
        const int first = 6, last = levelForEdgeLength(r, 19.0), levels = last - first + 1;
        struct Tally { double steep = 0, slope = 0, stuff = 0; };
        std::vector<Tally> all(places.size() * static_cast<size_t>(levels));
        parallel(static_cast<int>(all.size()), [&](int job) {
            const NodeId node = nodeContaining(places[static_cast<size_t>(job / levels)].at, first + job % levels);
            ChunkMeshParams plan = strataLandscape(t, node);
            plan.calmEdge = !std::getenv("LAB_STAIRS");
            ChunkMesh mesh; ChunkDetail detail; ChunkCountry country; detail.keepGround = true; mesh.keepSamples = !std::getenv("LAB_ASK");
            buildChunkMesh(t, node, plan, mesh);
            if (std::getenv("LAB_STAIRS")) { mesh.broad.clear(); }
            const int size = chunkDetailResolution(node, r, plan), n = static_cast<int>(std::lround(std::sqrt(double(mesh.surfaceVertexCount)))) - 1;
            buildChunkDetail(t, node, size, detail, &mesh);
            buildChunkCountry(t, node, size / 2, country, &mesh, &detail);
            std::vector<double> slope(static_cast<size_t>(n * n)), rock(slope.size()), snow(slope.size());
            for (int j = 0; j < n; ++j) {
                for (int i = 0; i < n; ++i) {
                    const size_t k = static_cast<size_t>(j * n + i);
                    const auto p = [&](int a, int b) { return toDouble(mesh.positions[static_cast<size_t>((j + b) * (n + 1) + i + a)]); };
                    slope[k] = std::acos(clampd(dot(normalized(cross(p(1, 1) - p(0, 0), p(0, 1) - p(1, 0))), normalized(mesh.origin + p(0, 0))), -1.0, 1.0)) / kDeg;
                    const auto texel = [&](const std::vector<uint8_t>& of, int wide, int channel) {
                        // (The mean over the cell: what lies finer in the picture is detail and no row of teeth.)
                        const int x0 = i * (wide - 1) / n, x1 = std::max(x0, (i + 1) * (wide - 1) / n - 1), y0 = j * (wide - 1) / n, y1 = std::max(y0, (j + 1) * (wide - 1) / n - 1);
                        double sum = 0.0;
                        for (int y = y0; y <= y1; ++y) { for (int x = x0; x <= x1; ++x) { sum += of[static_cast<size_t>((y * wide + x) * 4 + channel)]; } }
                        return sum / 255.0 / ((x1 - x0 + 1) * (y1 - y0 + 1)); };
                    snow[k] = texel(detail.texels, size, 3); rock[k] = country.size ? texel(country.layers, country.size, 0) : 0.0;
                }
            }
            const int blocks = (n + 7) / 8;
            std::vector<Tally> block(static_cast<size_t>(blocks * blocks));
            for (int turn = 0; turn < 2; ++turn) {
                for (int j = 1; j < n - 1; ++j) {
                    for (int i = 2; i < n - 2; ++i) {
                        const size_t k = static_cast<size_t>(turn ? i * n + j : j * n + i), by = static_cast<size_t>(turn ? n : 1);
                        if (slope[k] + slope[k - by] + slope[k + by] < 75.0) { continue; }
                        Tally& to = block[k / static_cast<size_t>(n) / 8 * static_cast<size_t>(blocks) + k % static_cast<size_t>(n) / 8];
                        to.steep += 1.0;
                        const auto flips = [&](const std::vector<double>& v, double size) {
                            const double a = v[k] - v[k - by], b = v[k + by] - v[k], c = v[k + 2 * by] - v[k + by];
                            return std::fabs(a) > size && std::fabs(b) > size && std::fabs(c) > size && a * b < 0.0 && b * c < 0.0; };
                        // (By how far each corner stands off the line between its neighbours, in cells: a valley or a rib bends one way.)
                        const auto off = [&](int q) {
                            const auto at = [&](int a) { return double(mesh.heights[static_cast<size_t>(turn ? (i + a) * (n + 1) + j : j * (n + 1) + i + a)]); };
                            return (at(q) - 0.5 * (at(q - 1) + at(q + 1))) / mesh.cellSizeM; };
                        const double a = off(-1), b = off(0), c = off(1), d = off(2), least = std::min(std::min(std::fabs(a), std::fabs(b)), std::min(std::fabs(c), std::fabs(d)));
                        to.slope += least > 0.06 && a * b < 0.0 && b * c < 0.0 && c * d < 0.0;
                        // (On wider cells the picture and not the mesh says where they lie, and one cell holds several ribs and gullies.)
                        if (mesh.cellSizeM < 14.0) { to.stuff += flips(snow, 0.2) || flips(rock, 0.2); }
                    }
                }
            }
            Tally& to = all[static_cast<size_t>(job)];
            for (const Tally& b : block) {
                if (b.steep < 40.0) { continue; }
                to.steep = 1.0; to.slope = std::max(to.slope, b.slope / b.steep); to.stuff = std::max(to.stuff, b.stuff / b.steep);
            }
        });
        int bad = 0;
        std::printf("%-20s in the worst square of each patch, the share of cells where ground / rock and snow go to and fro, in thousandths, by width of patch\n%-20s", argv[1], "");
        for (int l = 0; l < levels; ++l) { std::printf("%9.0f", nodeEdgeLengthM(nodeContaining(places[0].at, first + l), r)); }
        for (size_t p = 0; p < places.size(); ++p) {
            std::printf("\n%-20s", places[p].name.c_str());
            for (int l = 0; l < levels; ++l) {
                const Tally& a = all[p * static_cast<size_t>(levels) + static_cast<size_t>(l)];
                if (a.steep == 0.0) { std::printf("        -"); continue; }
                const double cell = nodeEdgeLengthM(nodeContaining(places[p].at, first + l), r) / 32.0;
                const bool over = a.slope / a.steep > (cell > 60.0 ? mostFar : most) || a.stuff / a.steep > mostStuff;
                bad += over;
                std::printf(" %3.0f/%3.0f%s", 1000.0 * a.slope / a.steep, 1000.0 * a.stuff / a.steep, over ? "!" : " ");
            }
        }
        std::printf("\n%d patches over the limit\n", bad);
        return bad > spared ? 1 : 0;
    }
    if (mode == "patch" && argc >= 6) {
        // One patch as numbers: its size, its grid, and the heights round the place where the slope goes to and fro most.
        const NodeId node = nodeContaining(direction(num(3, 0), num(4, 0)), std::atoi(argv[5]));
        const ChunkMeshParams plan = strataLandscape(t, node);
        ChunkMesh mesh; buildChunkMesh(t, node, plan, mesh);
        const int n = static_cast<int>(std::lround(std::sqrt(double(mesh.surfaceVertexCount)))) - 1;
        const auto slope = [&](int i, int j) {
            const auto p = [&](int a, int b) { return toDouble(mesh.positions[static_cast<size_t>((j + b) * (n + 1) + i + a)]); };
            return std::acos(clampd(dot(normalized(cross(p(1, 1) - p(0, 0), p(0, 1) - p(1, 0))), normalized(mesh.origin + p(0, 0))), -1.0, 1.0)) / kDeg; };
        std::printf("grid %d, edge %d, cell %.2f m\n", n, plan.strataEdge, mesh.cellSizeM);
        {
            // Do the colours made from the finer picture's ground agree with those worked out by themselves?
            ChunkDetail detail; ChunkCountry one, two;
            const int size = chunkDetailResolution(node, r, plan);
            detail.keepGround = true; mesh.keepSamples = !std::getenv("LAB_ASK");
            buildChunkDetail(t, node, size, detail, &mesh, true);
            buildChunkCountry(t, node, size / 2, one, &mesh); buildChunkCountry(t, node, size / 2, two, &mesh, &detail);
            double off = 0.0, layers = 0.0, bias = 0.0;
            for (size_t k = 0; k < one.colour.size(); ++k) { off += std::abs(int(one.colour[k]) - int(two.colour[k])); bias += int(two.colour[k]) - int(one.colour[k]); layers += std::abs(int(one.layers[k]) - int(two.layers[k])); }
            const double many = std::max<double>(1.0, double(one.colour.size()));
            std::printf("colours from the finer picture: differ by %.2f of 255 (one way %.2f), layers by %.2f\n", off / many, bias / many, layers / many);
        }
        int bi = 2, bj = 2; double worst = 0.0;
        for (int j = 0; j < n; ++j) { for (int i = 1; i < n - 2; ++i) {
            const double a = slope(i, j) - slope(i - 1, j), b = slope(i + 1, j) - slope(i, j), c = slope(i + 2, j) - slope(i + 1, j);
            const double q = a * b < 0.0 && b * c < 0.0 ? std::min(std::fabs(a), std::min(std::fabs(b), std::fabs(c))) : 0.0;
            if (q > 8.0) { std::printf("  row %d column %d by %.0f\n", j, i, q); }
            if (q > worst) { worst = q; bi = i; bj = j; } } }
        for (int j = std::max(bj - 5, 0); j <= std::min(bj + 6, n); ++j) {
            for (int i = std::max(bi - 6, 0); i <= std::min(bi + 7, n); ++i) { std::printf("%8.1f", double(mesh.heights[static_cast<size_t>(j * (n + 1) + i)])); }
            std::printf("   |");
            for (int i = std::max(bi - 6, 0); i < std::min(bi + 7, n) && j < n; ++i) { std::printf("%4.0f", slope(i, j)); }
            std::printf("\n");
        }
        return 0;
    }
    if (mode == "load" && argc >= 5) {
        // What it costs to come to a place: every part of the land and of the rock in its walls, one after another on one core.
        const Frame f = frameAt(direction(std::atof(argv[3]), std::atof(argv[4])));
        const double ground = t.heightAt(f.up);
        LodParams lod;
        lod.radiusM = r; lod.minHeightM = t.params().living ? 0.0 : std::min(0.0, t.minHeightM()); lod.maxHeightM = t.maxHeightM();
        lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.0); lod.splitDistanceFactor = num(5, 1.6);
        std::vector<NodeId> leaves;
        selectLeaves(f.up * (r + ground + 2.0), ground, lod, leaves);
        const auto now = [] { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
        double ms[7] = {}, near[7] = {};
        int count[3] = {}, close = 0;
        double by[3][3] = {};
        for (const NodeId& n : leaves) {
            const bool here = length(nodeCenterDirection(n) - f.up) * r < 200.0 + 0.7 * nodeEdgeLengthM(n, r);
            double q[7];
            q[0] = now(); const ChunkMeshParams plan = strataLandscape(t, n);
            ChunkMesh mesh; ChunkDetail detail; ChunkCountry country; detail.keepGround = true; mesh.keepSamples = !std::getenv("LAB_ASK");
            q[1] = now(); buildChunkMesh(t, n, plan, mesh);
            const int size = std::getenv("LAB_DRAFT") && mesh.samples.empty() ? 64 : chunkDetailResolution(n, r, plan);
            q[2] = now(); buildChunkDetail(t, n, size, detail, &mesh, true);
            q[3] = now(); buildChunkCountry(t, n, size / 2, country, &mesh, &detail);
            q[4] = now();
            double sum = 0.0;
            static const bool oldMix = std::getenv("LAB_OLDMIX") != nullptr; // (the open country does not ask for it any more)
            for (size_t v = 0; oldMix && v < mesh.positions.size(); ++v) {
                TerrainSample at; at.heightM = double(mesh.heights[v]); at.waterHeightM = double(mesh.waters[v]); mesh.masks[v].applyToGround(at);
                sum += groundMixAt(t, normalized(mesh.origin + toDouble(mesh.positions[v])), at, 10.0).rock;
            }
            q[5] = now();
            for (size_t v = 0; v < mesh.positions.size(); ++v) { sum += canopyToneAt(t, normalized(mesh.origin + toDouble(mesh.positions[v])), double(mesh.heights[v])); }
            q[6] = now() + 1e-12 * sum;
            for (int k = 0; k < 6; ++k) { ms[k] += q[k + 1] - q[k]; if (here) { near[k] += q[k + 1] - q[k]; } }
            close += here; ++count[plan.resolution > 64 ? 2 : plan.resolution > 32 ? 1 : 0];
            { const int kind = plan.resolution > 64 ? 2 : plan.resolution > 32 ? 1 : 0; for (int k = 0; k < 3; ++k) { by[kind][k] += q[k + 2] - q[k + 1]; } }
        }
        std::printf("%zu patches (%d / %d / %d by grid), %d of them within 200 m\n", leaves.size(), count[0], count[1], count[2], close);
        const char* what[] = {"plan", "mesh", "slopes", "colours", "old mix", "crowns"};
        double all = 0.0, allNear = 0.0;
        for (int k = 0; k < 6; ++k) { std::printf("  %-8s %7.0f ms, near %6.0f\n", what[k], ms[k], near[k]); all += ms[k]; allNear += near[k]; }
        std::printf("  together %7.0f ms, near %6.0f\n", all, allNear);
        for (int k = 0; k < 3; ++k) { std::printf("  grid %3d: mesh %6.0f slopes %6.0f colours %6.0f ms\n", 32 << k, by[k][0], by[k][1], by[k][2]); }
        std::vector<NodeId> nodes;
        nodesWithinRange(f.up, r, levelForEdgeLength(r, 128.0), 900.0, nodes);
        std::vector<CragPiece> rocks;
        double t0 = now();
        for (const NodeId& n : nodes) { scatterCrags(t, n, rocks); }
        std::printf("  rock in the walls %.0f ms (%zu cells, %zu pieces)\n", now() - t0, nodes.size(), rocks.size());
        nodes.clear(); nodesWithinRange(f.up, r, levelForEdgeLength(r, 200.0), 2000.0, nodes);
        std::vector<StandTree> trees;
        t0 = now();
        for (const NodeId& n : nodes) { scatterStands(t, n, trees); }
        std::printf("  trees %.0f ms (%zu cells, %zu trees)\n", now() - t0, nodes.size(), trees.size());
        return 0;
    }
    if (mode == "queue" && argc >= 5) {
        // How long the ground takes to come after a jump: the game's own order of work and of showing, with every patch's real
        // cost measured here, on so many workers that are so many times slower. queue <lat> <lon> [eyeM] [workers] [slower]
        const Frame f = frameAt(direction(std::atof(argv[3]), std::atof(argv[4])));
        const double ground = t.heightAt(f.up), eyeM = num(5, 1.72), slower = num(7, 2.6);
        const int workers = static_cast<int>(num(6, 4.0));
        LodParams lod;
        lod.radiusM = r; lod.minHeightM = t.params().living ? 0.0 : std::min(0.0, t.minHeightM()); lod.maxHeightM = t.maxHeightM();
        lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.0); lod.splitDistanceFactor = 1.3;
        std::vector<NodeId> leaves;
        selectLeaves(f.up * (r + ground + eyeM), ground, lod, leaves);
        orderTerrainLeaves(leaves, f.up, lod.maxLevel);
        const auto far = [&](const NodeId& n) { return length(nodeCenterDirection(n) - f.up) * r; };
        const double heading = num(8, 0.0) * kDeg;
        const Vec3d ahead = f.north * std::cos(heading) + f.east * std::sin(heading);
        const auto inView = [&](const NodeId& n) {
            const Vec3d to = nodeCenterDirection(n) * r - f.up * r;
            const double off = length(to), wide = nodeEdgeLengthM(n, r);
            return off < 200.0 + wide || dot(to, ahead) > off * 0.62 - wide;
        };
        std::stable_partition(leaves.begin(), leaves.end(), inView);
        size_t close = 0;
        while (close < leaves.size() && far(leaves[close]) < 200.0 + 0.7 * nodeEdgeLengthM(leaves[close], r)) { ++close; }
        const auto now = [] { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
        std::unordered_map<uint64_t, double> cost;
        const auto priceAll = [&](const TerrainPlan& plan) {
            std::vector<uint64_t> todo;
            for (const auto& e : plan.exchanges) { for (uint64_t k : e.reveal) { if (cost.emplace(k, 0.0).second) { todo.push_back(k); } } }
            std::vector<double> took(todo.size());
            std::atomic<size_t> next{0};
            std::vector<std::thread> hands;
            for (int h = 0; h < 5; ++h) {
                hands.emplace_back([&] {
                    for (size_t i; (i = next++) < todo.size();) {
                        const NodeId n = unpackNodeId(todo[i]);
                        const double t0 = now();
                        const ChunkMeshParams plan2 = strataLandscape(t, n);
                        ChunkMesh mesh; ChunkDetail detail; ChunkCountry country; detail.keepGround = true; mesh.keepSamples = !std::getenv("LAB_ASK");
                        buildChunkMesh(t, n, plan2, mesh);
                        const int size = chunkDetailResolution(n, r, plan2);
                        buildChunkDetail(t, n, size, detail, &mesh, true);
                        buildChunkCountry(t, n, size / 2, country, &mesh, &detail);
                        took[i] = now() - t0;
                    }
                });
            }
            for (auto& h : hands) { h.join(); }
            for (size_t i = 0; i < todo.size(); ++i) { cost[todo[i]] = took[i]; }
        };
        const auto run = [&](const char* what, const TerrainPlan& plan) {
            priceAll(plan);
            std::vector<uint64_t> order;
            std::unordered_set<uint64_t> asked;
            size_t largest = 0;
            for (const auto& e : plan.exchanges) { largest = std::max(largest, e.reveal.size()); for (uint64_t k : e.reveal) { if (asked.insert(k).second) { order.push_back(k); } } }
            std::vector<double> free(static_cast<size_t>(workers), 0.0);
            std::unordered_map<uint64_t, double> done;
            double work = 0.0;
            for (uint64_t k : order) {
                auto w = std::min_element(free.begin(), free.end());
                *w += cost[k] * slower * 1e-3; work += cost[k] * slower * 1e-3; done[k] = *w;
            }
            // An exchange shows when all it brings is made and what it replaces is there.
            std::unordered_map<uint64_t, double> shown;
            double whole = 0.0, cover = 0.0;
            for (size_t i = 0; i < plan.exchanges.size(); ++i) {
                const auto& e = plan.exchanges[i];
                double at = 0.0;
                for (uint64_t k : e.reveal) { at = std::max(at, done[k]); }
                for (uint64_t k : e.retire) { const auto s = shown.find(k); if (s != shown.end()) { at = std::max(at, s->second); } }
                for (uint64_t k : e.reveal) { shown[k] = at; }
                whole = std::max(whole, at);
                if (i < plan.coverEnd) { cover = std::max(cover, at); }
            }
            double nearAt = 0.0, seen = 0.0;
            std::vector<double> when;
            for (size_t i = 0; i < leaves.size(); ++i) { const double s = shown[packNodeId(leaves[i])]; when.push_back(s); if (i < close) { nearAt = std::max(nearAt, s); } if (inView(leaves[i])) { seen = std::max(seen, s); } }
                        std::printf("%-22s %4zu patches made for %4zu wanted (%zu near), largest exchange %3zu | work %6.1f s | underfoot %4.1f  within 200 m %5.1f  no holes %5.1f  in view %5.1f  all round %5.1f s\n",
                        what, order.size(), leaves.size(), close, largest, work, shown[packNodeId(leaves[0])], nearAt, cover, seen, whole);
        };
        const int horizon = eyeM > .10 * r ? 2 : eyeM > .02 * r ? 3 : 5;
        run("as it was", planTerrainStream({}, leaves, horizon));
        run("nearest first", planTerrainStream({}, leaves, horizon, std::max<size_t>(9, close), 4));
        // The same place reached from the air: what was on screen there stands until it is replaced.
        for (const double from : {400.0, 3000.0}) {
            std::vector<NodeId> above;
            selectLeaves(f.up * (r + ground + from), ground, lod, above);
            std::vector<uint64_t> there;
            for (const NodeId& n : above) { there.push_back(packNodeId(n)); }
            std::printf("coming down from %.0f m:\n", from);
            run("as it was", planTerrainStream(there, leaves, horizon));
            run("nearest first", planTerrainStream(there, leaves, horizon, std::max<size_t>(9, close), 4));
        }
        return 0;
    }
    if (mode == "jumps") {
        // Is the land in one piece? Straight walks over the mountains in steps of a metre, asked for coarsely, so that no real cliff
        // is that steep: whatever rises more in one step is a tear. jumps [wave=60] [the greatest break allowed] [how many breaks] [1: hillsides only]
        // (A real cliff, 30 m in a metre on Kharis' scarps, is no fault and only reported; what fails is ground that ends and goes on higher.)
        const double wave = num(3, 60);
        size_t steps = 0, tears = 0, breaks = 0; double worst = 0.0, broken = 0.0;
        std::map<int, int> sizes;
        for (uint64_t k = 0; k < 400000 && steps < 1500000; ++k) {
            const double z = hashToUnit(mix64(k * 2 + 71)) * 1.8 - 0.9, lon = hashToUnit(mix64(k * 2 + 72)) * 2.0 * kPi, ring = std::sqrt(1.0 - z * z);
            const Frame f = frameAt(Vec3d(ring * std::cos(lon), ring * std::sin(lon), z));
            // [steep only: 1] short walks on hillsides alone, where a river laid up beside the slope once ended as a wall of 160 m
            const bool hillside = num(6, 0) > 0.0;
            const NatureSample land = t.natureAt(f.up, 0.0);
            if (t.wildAt(f.up) < 1.0 || land.rugged < 0.14 || (hillside && length(land.uphill) < 0.30)) { continue; }
            double last = t.heightAt(f.up, wave);
            for (int i = 1; i <= (hillside ? 700 : 3000); ++i, ++steps) {
                const Vec3d dir = normalized(f.up * r + f.east * i);
                const double h = t.heightAt(dir, wave), rise = std::fabs(h - last), was = last;
                last = h;
                if (rise > 3.0) {
                    // A cliff grows gentler the closer one looks; a break in the ground stays as high within a centimetre.
                    double lo = i - 1.0, hi = i, atLo = was, atHi = h;
                    for (int q = 0; q < 7; ++q) { const double mid = 0.5 * (lo + hi), at = t.heightAt(normalized(f.up * r + f.east * mid), wave); if (std::fabs(at - atLo) > std::fabs(atHi - at)) { hi = mid; atHi = at; } else { lo = mid; atLo = at; } }
                    if (const double left = std::fabs(atHi - atLo); left > 1.5) { ++breaks; broken = std::max(broken, left); std::printf("BREAK of %.1f m at %.5f %.5f\n", left, 90.0 - std::acos(dir.z) / kDeg, std::atan2(dir.y, dir.x) / kDeg); }
                    ++tears; ++sizes[int(std::log2(rise))]; if (rise > 16.0 || rise > worst) { worst = std::max(worst, rise); std::printf("%.1f m at %.5f %.5f\n", rise, 90.0 - std::acos(dir.z) / kDeg, std::atan2(dir.y, dir.x) / kDeg); } }
            }
        }
        std::printf("%zu steep metres in %zu km, the worst %.1f m; %zu breaks\n", tears, steps / 1000, worst, breaks);
        for (const auto& s : sizes) { std::printf("  over %d m: %d\n", 1 << s.first, s.second); }
        return broken > num(4, 1.0e9) || static_cast<double>(breaks) > num(5, 1.0e9) ? 1 : 0;
    }
    if (mode == "tear" && argc >= 5) {
        const Frame f = frameAt(direction(std::atof(argv[3]), std::atof(argv[4])));
        for (int i = -6; i <= 6; ++i) {
            const Vec3d dir = normalized(f.up * r + f.east * (i * num(6, 0.5)));
            const NatureSample m = t.natureAt(dir, 60.0);
            const NatureMap::Crest c = t.crestAt(dir);
            std::printf("%5.1f m: %8.2f | map %8.2f slope %.4f rugged %.3f | lift %7.2f off %7.1f sure %.3f up %.3f %.3f\n", i * num(6, 0.5), t.heightAt(dir, num(5, 60)), m.heightM, length(m.uphill), m.rugged, c.liftM, c.offM, c.sure, dot(c.uphill, f.east), dot(c.uphill, f.north));
        }
        return 0;
    }
    if (mode == "facing" && argc >= 9) {
        // What the picture of the slopes says against the drawn face, across a place seen from a camera: facing <lat> <lon> <eyeM> <heading> <ahead m> <right m>
        const Frame f = frameAt(direction(std::atof(argv[3]), std::atof(argv[4])));
        const double ground = t.heightAt(f.up), eyeM = num(5, 220), h = num(6, 60) * kDeg;
        const Vec3d ahead = f.north * std::cos(h) + f.east * std::sin(h), right = f.east * std::cos(h) - f.north * std::sin(h);
        LodParams lod;
        lod.radiusM = r; lod.minHeightM = std::min(0.0, t.minHeightM()); lod.maxHeightM = t.maxHeightM();
        lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.0); lod.splitDistanceFactor = 1.3;
        std::vector<NodeId> leaves;
        selectLeaves(f.up * (r + ground + eyeM), ground, lod, leaves);
        for (int k = -20; k <= 20; ++k) {
            const Vec3d dir = normalized(f.up * r + ahead * (num(7, 455) + 6.0 * k) + right * num(8, 294));
            for (const NodeId& n : leaves) {
                if (!(nodeContaining(dir, n.level) == n)) { continue; }
                const ChunkMeshParams plan = strataLandscape(t, n);
                ChunkMesh mesh; ChunkDetail detail; mesh.keepSamples = true; detail.keepGround = true;
                buildChunkMesh(t, n, plan, mesh);
                const int size = std::getenv("LAB_DRAFT") && mesh.samples.empty() ? 64 : chunkDetailResolution(n, r, plan);
                buildChunkDetail(t, n, size, detail, &mesh, true);
                ChunkCountry country; buildChunkCountry(t, n, size / 2, country, &mesh, &detail);
                const FaceUv fuv = directionToFaceUv(dir);
                const double u = fuv.u, v = fuv.v;
                const NodeBounds b = nodeBounds(n);
                const double a = clampd((u - b.u0) / b.size, 0, 1), c = clampd((v - b.v0) / b.size, 0, 1);
                const int side = plan.resolution + 1;
                const int i = std::min(int(a * plan.resolution), plan.resolution - 1), j = std::min(int(c * plan.resolution), plan.resolution - 1);
                const auto p = [&](int x, int y) { return toDouble(mesh.positions[size_t((j + y) * side + i + x)]); };
                const Vec3d drawn = normalized(cross(p(1, 1) - p(0, 0), p(0, 1) - p(1, 0)));
                const uint8_t* e = &detail.texels[size_t(std::lround(c * (size - 1)) * size + std::lround(a * (size - 1))) * 4];
                const double x = (e[0] - 128.0) / 127.0, y = (e[1] - 128.0) / 127.0;
                const Vec3d told = normalized(detail.east * x + detail.north * y + detail.up * std::sqrt(std::max(0.0, 1.0 - x * x - y * y)));
                const size_t texel = size_t(std::lround(c * (country.size - 1)) * country.size + std::lround(a * (country.size - 1))) * 4;
                const uint8_t *l = &country.layers[texel], *q = &country.colour[texel];
                std::printf("%+4d m level %d cell %.1f texel %.1f | height %.1f drawn slope %4.1f picture %4.1f apart %4.1f deg | sand %.2f | rock %3d stones %3d sand %3d plants %3d, colour %3d %3d %3d\n", 6 * k, n.level, mesh.cellSizeM, nodeEdgeLengthM(n, r) / size,
                            t.heightAt(dir), std::acos(dot(drawn, dir)) / kDeg, std::acos(clampd(dot(told, dir), -1, 1)) / kDeg, std::acos(clampd(dot(told, drawn), -1, 1)) / kDeg, t.natureAt(dir, 0.0).sandM,
                            l[0], l[1], l[2], l[3], q[0], q[1], q[2]);
            }
        }
        return 0;
    }
    if (mode == "lakes") {
        // The largest lakes and where they are.
        NatureMap map;
        if (!map.load("Content/Terrain/Stamps/" + std::string(argv[1]) + "/" + natureFile(argv[1]))) { return 1; }
        const uint32_t n = static_cast<uint32_t>(std::lround(r * kPi * 0.5 / map.cellM()));
        std::vector<LakeCell> cells(map.lakes());
        std::sort(cells.begin(), cells.end(), [](const LakeCell& x, const LakeCell& y) { return x.levelM < y.levelM; });
        struct Found { size_t size; double lat, lon; float level; };
        std::vector<Found> all;
        for (size_t i = 0; i < cells.size();) {
            size_t e = i;
            Vec3d sum;
            while (e < cells.size() && cells[e].levelM == cells[i].levelM) {
                const uint32_t c = cells[e++].cell;
                sum = sum + NatureMap::cellDirection(static_cast<int>(n), static_cast<int>(c / (n * n)), c % n + 0.5, c / n % n + 0.5);
            }
            const Vec3d d = normalized(sum);
            all.push_back({e - i, std::asin(d.z) / kDeg, std::atan2(d.y, d.x) / kDeg, cells[i].levelM});
            i = e;
        }
        std::sort(all.begin(), all.end(), [](const Found& x, const Found& y) { return x.size > y.size; });
        for (size_t i = 0; i < all.size() && i < 16; ++i) { std::printf("%.3f %.3f level %.0f m, %.1f km2 with its shore\n", all[i].lat, all[i].lon, static_cast<double>(all[i].level), all[i].size * map.cellM() * map.cellM() * 1e-6); }
        return 0;
    }
    if (mode == "same") {
        // Every place the game has built (its own log, sites_logged.txt), put on the land as it was and as it is now.
        // Round each, out to the end of its own ground, heights and water have to agree to the metre and closer.
        const TerrainParams now = world(argv[1]);
        TerrainModel before(asBuilt(now)), after(now);
        std::FILE* f = std::fopen("Tools/planet_lab/sites_logged.txt", "r");
        if (!f) { return 1; }
        const std::string name = argv[1];
        const int mine = name == "kharis" ? 16 : name == "vesper" ? 17 : name == "pelagos" ? 18 : name == "cinder" ? 1 : 2;
        int id = 0, grade = 0;
        double x, y, z, radius, blend, height;
        struct Place { Vec3d was, is; double reach, level, builtM; };
        std::vector<Place> places;
        char rest[512];
        while (std::fscanf(f, "%d %lf %lf %lf %lf %lf %lf %d%511[^\n]", &id, &x, &y, &z, &radius, &blend, &height, &grade, rest) >= 8) {
            if (id != mine) { continue; }
            const Vec3d was = normalized(Vec3d(x, y, z)), is = after.carried(was);
            const double level = before.addSite(was, radius, blend).heightM, here = after.addSite(is, radius, blend).heightM;
            if (std::fabs(level - here) > 1e-6) { std::printf("  level %.3f became %.3f\n", level, here); }
            places.push_back({was, is, radius + 1.25 * blend + 3900.0, level, radius});
        }
        std::fclose(f);
        auto map = std::make_shared<NatureMap>();
        NatureParams np;
        if (natureFor(name, np) && map->load("Content/Terrain/Stamps/" + name + "/" + natureFile(name))) { after.setNature(map, np); }
        const double r0 = before.radiusM();
        size_t asked = 0, differ = 0, open = 0;
        double most = 0.0, worstJoin = 0.0;
        const auto off = [](const Frame& g, double a, double q, double radiusM) {
            const Vec3d way = g.east * std::cos(a) + g.north * std::sin(a);
            return normalized(g.up * std::cos(q / radiusM) + way * std::sin(q / radiusM));
        };
        for (const auto& p : places) {
            const Frame g0 = frameAt(p.was), g = frameAt(p.is);
            double worst = 0.0, sea = 1e9;
            for (int k = 0; k < 1500; ++k) {
                const double a = k * 2.399963, q = p.reach * std::sqrt((k + 0.5) / 1500.0);
                const TerrainSample u = before.sampleAt(off(g0, a, q, r0));
                Vec3d there = off(g, a, q, r);
                if (r != r0) { // the same metres by way of the chart, whose middle may be another place of the group
                    there = after.carried(off(g0, a, q, r0));
                }
                const TerrainSample v = after.sampleAt(there);
                const double bend = q * q * 0.5 * (1.0 / (r0 + p.level) - 1.0 / (r + p.level)); // the plate's own curve
                ++asked;
                const double apart = std::fabs(u.heightM - v.heightM);
                differ += apart > (r == r0 ? 0.0 : bend + 0.02) || std::fabs(u.waterHeightM - v.waterHeightM) > (r == r0 ? 0.0 : 0.02);
                worst = std::max(worst, apart - (r == r0 ? 0.0 : bend));
                if (std::getenv("LAB_TELL") && apart > bend + 0.02) { std::printf("    %.0f m out of %.0f (built %.0f, level %.1f): %.2f was, %.2f is; water %.2f, %.2f\n", q, p.reach, p.builtM, p.level, u.heightM, v.heightM, u.waterHeightM, v.waterHeightM); }
                open += after.wildAt(there) > 0.0;
                if (u.underWater()) { sea = std::min(sea, q); }
            }
            most = std::max(most, worst);
            if (sea < p.builtM * 1.6 + 400.0) {
                std::printf("  by the water: %.6f %.6f %.6f level %.1f m, water %.0f m from its middle (built to %.0f m): the water comes up %.2f m there, %.2f m at %.0f m\n",
                            p.was.x, p.was.y, p.was.z, p.level, sea, p.builtM, sea * sea * 0.5 * (1.0 / r0 - 1.0 / r), p.builtM * p.builtM * 0.5 * (1.0 / r0 - 1.0 / r), p.builtM);
            }
            for (int k = 0; k < 24; ++k) { // steepest ground on the way out into the new country
                const double a = k * kPi / 12.0;
                double last = 0.0;
                for (int m = 0; m < 900; ++m) {
                    const Vec3d d = off(g, a, p.reach + m * 24.0, r);
                    const double h = after.heightAt(d, 24.0), rise = std::fabs(h - last) / 24.0;
                    if (m && rise > 2.5 && rise > worstJoin + 0.4) { std::printf("  %.5f %.5f: %.0f to %.0f m, share %.2f\n", std::asin(d.z) / kDeg, std::atan2(d.y, d.x) / kDeg, last, h, after.wildAt(d)); }
                    if (m) { worstJoin = std::max(worstJoin, rise); }
                    last = h;
                }
            }
        }
        std::printf("%zu places, %zu points: %zu differ (most %.3f m), %zu in the new country; steepest join %.2f\n", places.size(), asked, differ, most, open, worstJoin);
        return differ ? 1 : 0;
    }
    if (mode == "places") {
        // lab.sh <world> places <list> [reach m]: name x y z a line (found_places.json); is the land about each still the old land?
        const TerrainParams now = world(argv[1]);
        TerrainModel before(asBuilt(now)), after(now);
        const std::string name0 = argv[1];
        const int mine = name0 == "kharis" ? 16 : name0 == "vesper" ? 17 : name0 == "pelagos" ? 18 : name0 == "cinder" ? 1 : 2;
        // As the game does it: first every site, then the new country, which keeps clear of them.
        if (std::FILE* logged = std::fopen("Tools/planet_lab/sites_logged.txt", "r")) {
            int id = 0, grade = 0;
            double a, b, c, radius, blend, height;
            char rest[512];
            while (std::fscanf(logged, "%d %lf %lf %lf %lf %lf %lf %d%511[^\n]", &id, &a, &b, &c, &radius, &blend, &height, &grade, rest) >= 8) {
                if (id != mine) { continue; }
                before.addSite(normalized(Vec3d(a, b, c)), radius, blend);
                after.addSite(after.carried(normalized(Vec3d(a, b, c))), radius, blend);
            }
            std::fclose(logged);
        }
        auto map = std::make_shared<NatureMap>();
        NatureParams np;
        if (natureFor(name0, np) && map->load("Content/Terrain/Stamps/" + name0 + "/" + natureFile(name0))) { after.setNature(map, np); }
        std::FILE* f = std::fopen(argv[3], "r");
        if (!f) { return 1; }
        const double reach = num(4, 400), r0 = before.radiusM();
        char name[256];
        double x, y, z;
        int moved = 0;
        while (std::fscanf(f, "%255s %lf %lf %lf", name, &x, &y, &z) == 4) {
            const Vec3d was = normalized(Vec3d(x, y, z));
            const Frame g = frameAt(was);
            double most = 0.0, wild = 0.0;
            for (int k = 0; k < 600; ++k) {
                const double a = k * 2.399963, q = reach * std::sqrt(k / 600.0);
                const Vec3d d = normalized(g.up * std::cos(q / r0) + (g.east * std::cos(a) + g.north * std::sin(a)) * std::sin(q / r0)), e = after.carried(d);
                most = std::max(most, std::fabs(before.heightAt(d) - after.heightAt(e)));
                wild = std::max(wild, after.wildAt(e));
            }
            if (most > (r == r0 ? 0.0 : reach * reach * 0.5 * (1.0 / r0 - 1.0 / r) + 0.02)) { ++moved; std::printf("  %-34s off by up to %.2f m, new country share up to %.2f\n", name, most, wild); }
        }
        std::fclose(f);
        std::printf("%d places stand on changed land within %.0f m\n", moved, reach);
        return moved ? 1 : 0;
    }
    if (mode == "stands" && argc >= 7) {
        // lab.sh <world> stands out.jpg n lat lon spanM: the trees of the open country from above, each crown at its true size.
        const int n = static_cast<int>(num(4, 900));
        const Frame g = frameAt(direction(num(5, 0), num(6, 0)));
        const double span = num(7, 400);
        std::vector<Vec3d> px(static_cast<size_t>(n * n));
        const auto off = [&](double x, double y) { return normalized(g.up * r + g.east * x + g.north * y); };
        for (int j = 0; j < n; ++j) { for (int i = 0; i < n; ++i) {
            const Vec3d d = off((i + 0.5) / n * span - span / 2, span / 2 - (j + 0.5) / n * span);
            const double a = t.heightAt(d, 1.0), b = t.heightAt(off((i + 1.5) / n * span - span / 2, span / 2 - (j - 0.5) / n * span), 1.0);
            const double lit = std::clamp(0.62 + 0.35 * (a - b) / (span / n), 0.25, 1.0);
            px[static_cast<size_t>(j * n + i)] = t.sampleAt(d).underWater() ? Vec3d(0.25, 0.42, 0.50) : Vec3d(0.62, 0.60, 0.44) * lit;
        } }
        int level = 0;
        while (nodeEdgeLengthM(NodeId{0, static_cast<uint8_t>(level), 0, 0}, r) > 260.0) { ++level; }
        std::vector<StandTree> trees;
        std::vector<uint64_t> done;
        const auto t0 = std::chrono::steady_clock::now();
        for (double y = -span / 2 - 260; y <= span / 2 + 260; y += 60) { for (double x = -span / 2 - 260; x <= span / 2 + 260; x += 60) {
            const NodeId node = nodeContaining(off(x, y), level);
            if (std::find(done.begin(), done.end(), packNodeId(node)) != done.end()) { continue; }
            done.push_back(packNodeId(node));
            scatterStands(t, node, trees);
        } }
        const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
        std::sort(trees.begin(), trees.end(), [](const StandTree& a, const StandTree& b) { return a.heightM < b.heightM; });
        const Vec3d tint[] = {{0.10, 0.22, 0.17}, {0.36, 0.44, 0.13}, {0.25, 0.42, 0.18}, {0.55, 0.60, 0.25}, {0.40, 0.46, 0.38}};
        int count[5] = {}, dead = 0, inside = 0;
        double tall[5] = {};
        for (const auto& tree : trees) {
            const Vec3d d = normalized(tree.at.position);
            const double x = dot(d, g.east) * r + span / 2, y = span / 2 - dot(d, g.north) * r, rad = habitOf(tree.wood).crownShare * static_cast<double>(tree.heightM), s = n / span;
            const int k = static_cast<int>(tree.wood);
            if (x > 0 && y > 0 && x < span && y < span) { ++inside; ++count[k]; tall[k] += static_cast<double>(tree.heightM); dead += tree.dead; }
            for (int j = static_cast<int>((y - rad) * s); j <= static_cast<int>((y + rad) * s); ++j) { for (int i = static_cast<int>((x - rad) * s); i <= static_cast<int>((x + rad) * s); ++i) {
                if (i < 0 || j < 0 || i >= n || j >= n) { continue; }
                const double u = ((i + 0.5) / s - x) / rad, v = ((j + 0.5) / s - y) / rad, q = u * u + v * v;
                if (q < 1.0) { px[static_cast<size_t>(j * n + i)] = (tree.dead ? Vec3d(0.55, 0.50, 0.46) : tint[k]) * ((0.75 + 0.5 * std::sqrt(1.0 - q) - 0.25 * (u + v)) * (0.8 + 0.016 * static_cast<double>(tree.heightM))); }
            } }
        }
        std::printf("%d trees in %.1f ha (%.0f a hectare), %d dead; node edge %.0f m, %.1f ms a node;", inside, span * span / 1e4, inside / (span * span / 1e4), dead, nodeEdgeLengthM(NodeId{0, static_cast<uint8_t>(level), 0, 0}, r), ms / static_cast<double>(done.size()));
        const char* names[] = {"spruce", "oak", "hornbeam", "hazel", "juniper"};
        for (int k = 0; k < 5; ++k) { if (count[k]) { std::printf(" %s %d (%.1f m)", names[k], count[k], tall[k] / count[k]); } }
        std::printf("\n");
        std::FILE* f = std::fopen(argv[3], "wb");
        std::fprintf(f, "P6\n%d %d\n255\n", n, n);
        for (const Vec3d& p : px) { for (const double c : {p.x, p.y, p.z}) { std::fputc(static_cast<int>(std::clamp(c, 0.0, 1.0) * 255.0), f); } }
        std::fclose(f);
        return 0;
    }
    if (mode == "speed") {
        // Microseconds a height costs, at a few finenesses, over dry places picked by chance.
        for (const double fine : {0.0, 8.0, 60.0, 500.0, 4000.0}) {
            uint64_t dice = 7;
            double sum = 0.0;
            int count = 0;
            double spent = 0.0;
            while (count < 150) {
                dice = mix64(dice);
                const double z = hashToUnit(dice) * 2.0 - 1.0;
                dice = mix64(dice);
                const Vec3d d = direction(std::asin(z) / kDeg, hashToUnit(dice) * 360.0);
                if (t.heightAt(d, 3000.0) < 5.0) { continue; }
                ++count;
                const auto t0 = std::chrono::steady_clock::now();
                for (int k = 0; k < 40; ++k) { sum += t.sampleAt(normalized(d + Vec3d(k * 3.0e-6, 0.0, k * 1.0e-6)), fine).heightM; }
                spent += std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
            }
            std::printf("fine %6.0f m: %.2f us (mean height %.0f)\n", fine, spent / (count * 40) * 1e6, sum / (count * 40));
        }
        // Milliseconds one patch takes: its mesh, its picture of slopes, its picture of colours.
        for (const int level : {4, 8, 11, 14, 16}) {
            double ms[3] = {0.0, 0.0, 0.0};
            for (int k = 0; k < 6; ++k) {
                NodeId node;
                node.face = static_cast<decltype(node.face)>(k);
                node.level = static_cast<decltype(node.level)>(level);
                node.x = static_cast<decltype(node.x)>(((1 << level) * 37) / 100 + k); node.y = static_cast<decltype(node.y)>(((1 << level) * 61) / 100);
                node.x = node.x % (1u << level);
                ChunkMeshParams mp; mp.resolution = landscapeResolution(t, node);
                const int size = chunkDetailResolution(node, r, mp);
                ChunkMesh mesh; ChunkDetail detail; ChunkCountry country; detail.keepGround = true; mesh.keepSamples = !std::getenv("LAB_ASK");
                const auto clock = [] { return std::chrono::steady_clock::now(); };
                const auto a = clock(); buildChunkMesh(t, node, mp, mesh);
                const auto b = clock(); buildChunkDetail(t, node, size, detail);
                const auto c = clock(); buildChunkCountry(t, node, size / 2, country);
                const auto d = clock();
                const auto took = [](auto from, auto to) { return std::chrono::duration<double, std::milli>(to - from).count() / 6.0; };
                ms[0] += took(a, b); ms[1] += took(b, c); ms[2] += took(c, d);
            }
            std::printf("level %2d: mesh %.1f, slopes %.1f, colours %.1f ms\n", level, ms[0], ms[1], ms[2]);
        }
        return 0;
    }
    if (mode == "aim" && argc >= 5) {
        // The bearing with the most to see: the highest skyline between 400 m and 15 km away.
        const Frame f = frameAt(direction(num(3, 0), num(4, 0)));
        const double h0 = t.heightAt(f.up) + num(5, 2.0);
        double best = -1e9; int at = 0;
        for (int b = 0; b < 360; b += 10) {
            double most = -1e9;
            for (double q = 400.0; q < 15000.0; q *= 1.12) {
                const double h1 = t.heightAt(normalized(f.up + (f.north * std::cos(b * kDeg) + f.east * std::sin(b * kDeg)) * (q / r)), q * 0.02);
                most = std::max(most, (h1 - h0) / q);
            }
            if (most > best) { best = most; at = b; }
        }
        std::printf("%d %.1f\n", at, std::atan(best) / kDeg);
        return 0;
    }
    if (mode == "vista") {
        // Good places to stand in the open country, best first, by kind: an open foreground and a high or watery view.
        const int n = static_cast<int>(num(3, 30000));
        struct Spot { double score = -1.0, lat = 0.0, lon = 0.0, look = 0.0, lift = 0.0, warm = 0.0; int kind = 0; };
        std::vector<Spot> all(static_cast<size_t>(n));
        static const char* kinds[] = {"plain", "lake", "river", "coast", "alpine", "forest", "desert"};
        const bool dry = !t.nature() || !t.nature()->sea;
        parallel(n, [&](int i) {
            const double z = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 177)) * 1.76 - 0.88, lon = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 178)) * 360.0;
            const Vec3d d = direction(std::asin(z) / kDeg, lon);
            if (t.wildAt(d) < 1.0) { return; }
            const TerrainSample here = t.sampleAt(d);
            if (here.underWater() || t.slopeDegAt(d, 6.0) > 16.0) { return; }
            const Frame f = frameAt(d);
            const double eye = here.heightM + 1.72;
            Spot& s = all[static_cast<size_t>(i)];
            for (int b = 0; b < 360; b += 20) {
                double close = -1.0, far = -1.0, spread = 0.0;
                bool lake = false, sea = false, river = false;
                double shown = -1.0;
                for (double q = 6.0; q < 16000.0; q *= 1.25) {
                    const TerrainSample o = t.sampleAt(normalized(d + (f.north * std::cos(b * kDeg) + f.east * std::sin(b * kDeg)) * (q / r)), q * 0.03);
                    const double angle = (std::max(o.heightM, o.waterHeightM > kNoWaterM * 0.5 ? o.waterHeightM : -1e9) - eye) / q - q / (2.0 * r);
                    if (q < 260.0) { close = std::max(close, angle); }
                    else { far = std::max(far, angle); }
                    if (angle > shown - 0.004) {
                        if (o.underWater() && q < 1500.0) { (o.waterHeightM == 0.0 ? sea : o.riverDistanceM > 0.0 || o.riverHalfM <= 0.0 ? lake : river) = true; }
                        spread += 0.01;
                    }
                    shown = std::max(shown, angle);
                }
                if (close > 0.07) { continue; }
                const double score = std::min(far, 0.45) + spread + (lake ? 0.22 : 0.0) + (sea ? 0.10 : 0.0) + (river ? 0.12 : 0.0);
                if (score <= s.score) { continue; }
                const Climate c = t.climateAt(d, here.heightM);
                const GroundMix g = groundMixAt(t, d, here, t.slopeDegAt(d, 8.0));
                s = {score, std::asin(d.z) / kDeg, lon > 180.0 ? lon - 360.0 : lon, static_cast<double>(b), std::atan(far) / kDeg, c.temperatureC,
                     dry && t.natureAt(d, 0.0).sandM > 40.0 ? 0 : lake ? 1 : river ? 2 : sea ? 3 : (!dry && (g.snow > 0.2 || c.temperatureC < 1.0)) ? 4 : g.forest > 0.4 ? 5 : (dry || c.moisture < 0.2) ? 6 : 0};
            }
        });
        std::sort(all.begin(), all.end(), [](const Spot& x, const Spot& y) { return x.score > y.score; });
        for (int k = 0; k < 7; ++k) {
            int shown = 0;
            for (const Spot& s : all) {
                if (s.score < 0.0 || s.kind != k) { continue; }
                std::printf("%s %.4f %.4f %.0f skyline %.1f deg, %.0f C\n", kinds[k], s.lat, s.lon, s.look, s.lift, s.warm);
                if (++shown == 7) { break; }
            }
        }
        return 0;
    }
    if (mode == "shore" && argc >= 6) {
        // Walks along a bearing to where the ground meets the height given (0.5 m: the wet sand).
        const Frame f = frameAt(direction(num(3, 0), num(4, 0)));
        const Vec3d ahead = f.north * std::cos(num(5, 0) * kDeg) + f.east * std::sin(num(5, 0) * kDeg);
        for (double q = 0.0; q < 20000.0; q += 2.0) {
            const Vec3d d = normalized(f.up + ahead * (q / r));
            if (t.heightAt(d) < num(6, 0.5)) {
                std::printf("%.6f %.6f after %.0f m\n", std::asin(d.z) / kDeg, std::atan2(d.y, d.x) / kDeg, q);
                return 0;
            }
        }
        return 1;
    }
    if (mode == "forms") {
        // Where each kind of landform stands, a few of each, and how much of the land has it.
        const int n = static_cast<int>(num(3, 200000)), most = static_cast<int>(num(4, 5));
        static const char* names[] = {"lava", "cone", "crater", "yardang", "tor"};
        if (argc > 5) { // the rivers' own: slots, steps on plains; and stacks in the sea
            std::vector<std::string> lines(static_cast<size_t>(n));
            parallel(n, [&](int i) {
                const double z = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 4077)) * 1.8 - 0.9, lon = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 4078)) * 360.0 - 180.0;
                const Vec3d d = direction(std::asin(z) / kDeg, lon);
                if (t.wildAt(d) < 1.0) { return; }
                const TerrainSample s = t.sampleAt(d);
                const NatureSample m = t.natureAt(d);
                const char* what = nullptr;
                if (s.riverHalfM > 4.0 && s.riverMiddleM < s.riverHalfM + 45.0 && s.heightM - s.waterHeightM > 26.0 && s.waterHeightM > 2.0) { what = "gorge"; }
                else if (s.riverHalfM > 20.0 && s.riverMiddleM < 6.0 * s.riverHalfM && m.alluvium > 0.75 && s.heightM > s.waterHeightM + 1.0) { what = "terrace"; }
                else if (s.heightM > 9.0 && m.heightM < -4.0) { what = "stack"; }
                if (what) { char b[160]; std::snprintf(b, sizeof b, "%s %.4f %.4f 0 half %.0f height %.0f water %.0f\n", what, std::asin(d.z) / kDeg, std::atan2(d.y, d.x) / kDeg, s.riverHalfM, s.heightM, s.waterHeightM); lines[static_cast<size_t>(i)] = b; }
            });
            for (const std::string& line : lines) { std::fputs(line.c_str(), stdout); }
            return 0;
        }
        std::vector<std::array<float, 5>> found(static_cast<size_t>(n));
        const auto where = [](int i) {
            const double z = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 3077)) * 1.8 - 0.9, lon = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 3078)) * 360.0 - 180.0;
            return direction(std::asin(z) / kDeg, lon);
        };
        parallel(n, [&](int i) {
            const Vec3d d = where(i);
            if (t.wildAt(d) < 1.0) { return; }
            const Landform f = t.landformAt(d, 0.0);
            found[static_cast<size_t>(i)] = {static_cast<float>(f.lava), static_cast<float>(f.cone), static_cast<float>(f.crater), static_cast<float>(f.yardang), static_cast<float>(f.tor)};
        });
        for (size_t k = 0; k < 5; ++k) {
            double sum = 0.0; int shown = 0;
            for (int i = 0; i < n; ++i) {
                const float v = found[static_cast<size_t>(i)][k];
                sum += v;
                if (v > 0.8f && shown < most) { const Vec3d d = where(i); ++shown; std::printf("%s %.4f %.4f 0\n", names[k], std::asin(d.z) / kDeg, std::atan2(d.y, d.x) / kDeg); }
            }
            std::printf("# %s covers %.2f %%\n", names[k], 100.0 * sum / n);
        }
        return 0;
    }
    if (mode == "breaks") {
        // Short walks all over the world: where does the ground, on gentle land, step within a millimetre?
        const int n = static_cast<int>(num(3, 4000));
        std::vector<std::string> lines(static_cast<size_t>(n));
        parallel(n, [&](int i) {
            const double z = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 1077)) * 1.8 - 0.9;
            const double lon = (hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 1078)) * 360.0 - 180.0) * kDeg, ring = std::sqrt(1.0 - z * z);
            const Frame f = frameAt(Vec3d(ring * std::cos(lon), ring * std::sin(lon), z));
            const Vec3d ahead = i & 1 ? f.north : f.east;
            const auto at = [&](double q) { return normalized(f.up + ahead * (q / r)); };
            double was = t.heightAt(at(0.0));
            if (was < 0.0 && t.sampleAt(f.up).underWater()) { return; }
            int found = 0;
            for (double q = 1.0; q < 400.0 && found < 2; q += 1.0) {
                const double h = t.heightAt(at(q));
                if (std::fabs(h - was) > 0.12) {
                    double a = q - 1.0, b = q, ha = was, hb = h;
                    for (int k = 0; k < 10; ++k) {
                        const double c = 0.5 * (a + b), hc = t.heightAt(at(c));
                        if (std::fabs(hc - ha) > std::fabs(hb - hc)) { b = c; hb = hc; } else { a = c; ha = hc; }
                    }
                    if (std::fabs(hb - ha) > 0.08) {
                        const Vec3d d = at(a);
                        const NatureSample m = t.natureAt(d, 0.0);
                        const TerrainSample s = t.sampleAt(d);
                        char line[300];
                        std::snprintf(line, sizeof line, "%.5f %.5f step %.2f slope %.2f height %.1f water %.1f middle %.0f half %.1f sand %.2f hard %.2f alluv %.2f flow %.2f wild %.2f lake %d\n", std::asin(d.z) / kDeg, std::atan2(d.y, d.x) / kDeg,
                                      hb - ha, length(m.uphill), ha, s.waterHeightM, s.riverMiddleM, s.riverHalfM, m.sandM, m.hard, m.alluvium, m.flow, t.wildAt(d), s.waterHeightM > 0.5);
                        lines[static_cast<size_t>(i)] += line;
                        ++found;
                    }
                }
                was = h;
            }
        });
        for (const std::string& line : lines) { std::fputs(line.c_str(), stdout); }
        return 0;
    }
    if (mode == "section" && argc >= 7) {
        // Along a bearing: where the ground, its water or the distance to it breaks off instead of running out.
        const Frame f = frameAt(direction(num(3, 0), num(4, 0)));
        const Vec3d ahead = f.north * std::cos(num(5, 0) * kDeg) + f.east * std::sin(num(5, 0) * kDeg);
        const double step = num(7, 0.25), jump = num(8, 0.15);
        TerrainSample was = t.sampleAt(f.up);
        for (double q = step; q < num(6, 500); q += step) {
            const TerrainSample s = t.sampleAt(normalized(f.up + ahead * (q / r)));
            if (std::fabs(s.heightM - was.heightM) > jump || (std::fabs(s.riverDistanceM - was.riverDistanceM) > 3.0 && was.riverDistanceM < 1.0e4)
                || std::fabs(s.riverMiddleM - was.riverMiddleM) > 5.0) {
                std::printf("%.2f: height %.3f -> %.3f, water %.2f -> %.2f, bank %.1f -> %.1f, middle %.1f -> %.1f half %.1f\n", q, was.heightM, s.heightM,
                            was.waterHeightM, s.waterHeightM, was.riverDistanceM, s.riverDistanceM, was.riverMiddleM, s.riverMiddleM, s.riverHalfM);
            }
            if (std::getenv("LAB_ALL")) {
                const Vec3d d = normalized(f.up + ahead * (q / r));
                const NatureSample m = t.natureAt(d, 0.0);
                std::printf("%.2f h %.3f h8 %.3f h40 %.3f wild %.4f map %.3f flow %.3f sand %.3f alluv %.3f hard %.3f\n", q, s.heightM, t.heightAt(d, 8.0), t.heightAt(d, 40.0), t.wildAt(d), m.heightM, m.flow, m.sandM, m.alluvium, m.hard);
            }
            was = s;
        }
        return 0;
    }
    if (mode == "lavasand") { // where young lava ends against deep sand, with the way to look: across the sand to the lava
        for (int i = 0, found = 0; i < 400000 && found < 14; ++i) {
            const double z = 0.95 - 1.9 * (i + 0.5) / 400000.0, a = 2.399963 * i, c = std::sqrt(1.0 - z * z);
            const Vec3d d(c * std::cos(a), c * std::sin(a), z);
            const Landform f = t.landformAt(d, 8.0);
            if (f.lava < 0.9 || f.fresh < 0.6 || t.wildAt(d) < 1.0) { continue; }
            const Frame g = frameAt(d);
            int deep = 0; double way = 0.0;
            for (int k = 0; k < 12; ++k) {
                const double b = k * 30.0;
                const Vec3d o = normalized(d + (g.north * std::cos(b * kDeg) + g.east * std::sin(b * kDeg)) * (700.0 / r));
                if (t.natureAt(o, 0.0).sandM > 18.0 && t.landformAt(o, 8.0).lava < 0.1) { ++deep; way = b; }
            }
            if (deep < 3 || deep > 8) { continue; }
            const Vec3d o = normalized(d + (g.north * std::cos(way * kDeg) + g.east * std::sin(way * kDeg)) * (700.0 / r));
            std::printf("%.4f %.4f %.0f\n", std::asin(o.z) / kDeg, std::atan2(o.y, o.x) / kDeg, std::fmod(way + 180.0, 360.0)); ++found; i += 6000;
        }
        return 0;
    }
    if (mode == "thinsand") { // places on the rim of a sand sea, for looking at single dunes
        for (int i = 0, found = 0; i < 40000 && found < 12; ++i) {
            const double z = 1.0 - 2.0 * (i + 0.5) / 40000.0, a = 2.399963 * i, c = std::sqrt(1.0 - z * z);
            const Vec3d d(c * std::cos(a), c * std::sin(a), z);
            const NatureSample n = t.natureAt(d, 0.0);
            const Landform f = t.landformAt(d, 2.0);
            if (n.sandM > 4.0 && n.sandM < 9.0 && f.lava < 0.1 && length(n.uphill) < 0.03 && t.wildAt(d) >= 1.0 && t.natureAt(d, 8000.0).sandM < 12.0) {
                std::printf("%.4f %.4f sand %.1f\n", std::asin(d.z) * 180.0 / kPi, std::atan2(d.y, d.x) * 180.0 / kPi, n.sandM); ++found; i += 2500;
            }
        }
        return 0;
    }
    if (mode == "probe" && argc >= 5) {
        const Vec3d d = direction(num(3, 0), num(4, 0));
        const TerrainSample s = t.sampleAt(d);
        const Climate c = t.climateAt(d, s.heightM);
        std::printf("dir %.10f %.10f %.10f height %.2f water %.1f mountain %.3f land %.2f temp %.1f moist %.2f slope %.1f\n", d.x, d.y, d.z,
                    s.heightM, s.waterHeightM, s.mountain, s.landness, c.temperatureC, c.moisture, t.slopeDegAt(d, 8.0));
        if (t.nature()) {
            const double slope = t.slopeDegAt(d, 4.0);
            const NatureSample n = t.natureAt(d, 0.0); const Landform lf = t.landformAt(d, 2.0);
            std::printf("wild %.2f flow %.2f sand %.1f m gravel %.2f hard %.2f lava %.2f cone %.2f\n", t.wildAt(d), n.flow, n.sandM, n.alluvium, n.hard, lf.lava, lf.cone);
            const TerrainSample here = t.sampleAt(d, 1.0);
            const SurfaceColour k = surfaceColourAt(t, d, here, slope, 0.5);
            const Flora f = wildFlora(t, d, here, slope, t.climateAt(d, here.heightM), t.natureAt(d, 0.0).flow, 0.0);
            std::printf("colour %.3f %.3f %.3f  rock %.2f stones %.2f sand %.2f plants %.2f trees %.2f\nturf %.2f straw %.2f heath %.2f bracken %.2f sedge %.2f bare %.2f\n",
                        k.ground.x, k.ground.y, k.ground.z, k.rock, k.stones, k.sand, k.plants, k.canopy, f.turf, f.straw, f.heath, f.bracken, f.sedge, f.scuff);
        }
        for (int k = 0; k < static_cast<int>(LowPlant::Count); ++k) { // (how many stand within some hundred metres)
            const LowPlantHabit& habit = habitOf(static_cast<LowPlant>(k));
            const int level = levelForEdgeLength(t.radiusM(), habit.nodeEdgeM);
            size_t many = 0, fields = 0;
            for (int j = -6; j <= 6; ++j) { for (int i = -6; i <= 6; ++i) {
                const Vec3d side = normalized(cross(Vec3d(0.0, 0.0, 1.0), d)), ahead = cross(d, side);
                std::vector<ScatterInstance> all;
                scatterLowPlants(t, nodeContaining(normalized(d + (side * (i * 40.0) + ahead * (j * 40.0)) * (1.0 / t.radiusM())), level), static_cast<LowPlant>(k), all);
                many += all.size(); ++fields;
            } }
            std::printf("%s %.2f per 100 m2\n", habit.layer, 100.0 * many / (fields * habit.nodeEdgeM * habit.nodeEdgeM));
        }
        return 0;
    }
    if (mode == "ravines") {
        // Rivers with a wall on both sides, the deepest first: a place on the bank beside the water and the bearing along the river.
        const int n = static_cast<int>(num(3, 60000));
        std::vector<std::pair<double, std::string>> found(static_cast<size_t>(n));
        parallel(n, [&](int i) {
            const double z = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 77)) * 1.8 - 0.9, lon = (hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 78)) * 360.0 - 180.0) * kDeg, ring = std::sqrt(1.0 - z * z);
            Vec3d d(ring * std::cos(lon), ring * std::sin(lon), z);
            TerrainSample s = t.sampleAt(d, 4.0);
            if (s.riverMiddleM > 900.0 || s.heightM < 10.0 || t.wildAt(d) < 1.0) { return; }
            const auto step = [&](const Vec3d& from, double bearing, double m) { const Frame f = frameAt(from); return normalized(from + (f.north * std::cos(bearing) + f.east * std::sin(bearing)) * (m / r)); };
            double toward = 0.0;
            for (int round = 0; round < 4 && s.riverMiddleM > 1.0; ++round) {
                Vec3d best = d; double least = s.riverMiddleM;
                for (int k = 0; k < 48; ++k) { const Vec3d q = step(d, k * kPi / 24, s.riverMiddleM); const double m = t.sampleAt(q, 4.0).riverMiddleM; if (m < least) { least = m; best = q; toward = k * kPi / 24; } }
                d = best; s = t.sampleAt(d, 4.0);
            }
            if (s.riverMiddleM > 2.0 || s.waterHeightM < s.heightM) { return; }
            double along = 0.0, least = 1e9; // (along the river the distance to its middle stays small)
            for (int k = 0; k < 48; ++k) { const double b = k * kPi / 24, m = t.sampleAt(step(d, b, 40.0), 4.0).riverMiddleM + t.sampleAt(step(d, b, 80.0), 4.0).riverMiddleM; if (m < least) { least = m; along = b; } }
            const double side = s.riverHalfM + 26.0;
            const double left = t.heightAt(step(d, along - kPi / 2, side), 4.0) - s.waterHeightM, right = t.heightAt(step(d, along + kPi / 2, side), 4.0) - s.waterHeightM;
            const Vec3d bank = step(d, along + kPi / 2, s.riverHalfM + 2.5);
            char line[200];
            std::snprintf(line, sizeof line, "%.5f %.5f along %.0f walls %.0f and %.0f m, river %.0f m wide, %.1f C, moist %.2f", std::asin(bank.z) / kDeg, std::atan2(bank.y, bank.x) / kDeg, along / kDeg, left, right,
                          2.0 * s.riverHalfM, t.climateAt(d, s.heightM).temperatureC, t.climateAt(d, s.heightM).moisture);
            found[static_cast<size_t>(i)] = {std::min(left, right) - 0.8 * s.riverHalfM, line};
            (void)toward;
        });
        std::sort(found.begin(), found.end(), [](const auto& a, const auto& b) { return a.first > b.first; });
        for (int i = 0; i < 14 && i < n; ++i) { std::printf("%s\n", found[static_cast<size_t>(i)].second.c_str()); }
        return 0;
    }
    if (mode == "grid" && argc >= 5) {
        // What the slope pictures hold beyond the mesh's own heights: the mean angle between the true slopes and those of a curve through
        // the mesh's grid, and through grids 2 and 4 times finer, each asked for only what its cells can carry; with the time of each part.
        const Frame f = frameAt(direction(std::atof(argv[3]), std::atof(argv[4])));
        const double ground = t.heightAt(f.up), eye = argc > 5 ? std::atof(argv[5]) : 2.0;
        LodParams lod;
        lod.radiusM = r; lod.minHeightM = t.params().living ? 0.0 : std::min(0.0, t.minHeightM()); lod.maxHeightM = t.maxHeightM();
        lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.0); lod.splitDistanceFactor = 1.3;
        std::vector<NodeId> leaves;
        selectLeaves(f.up * (r + ground + eye), ground, lod, leaves);
        struct Sum { double n = 0, deg[3] = {}, over[3] = {}, tTrue = 0, tMesh = 0, tAll = 0, lent = 0; int mesh = 0, size = 0; };
        std::map<int, Sum> byLevel; std::mutex lock;
        parallel(static_cast<int>(leaves.size()), [&](int at) {
            const NodeId n = leaves[static_cast<size_t>(at)];
            const ChunkMeshParams plan = strataLandscape(t, n);
            const int size = chunkDetailResolution(n, r, plan), cells = plan.resolution;
            const NodeBounds b = nodeBounds(n);
            const double texel = nodeEdgeLengthM(n, r) / (size - 1), cell = nodeEdgeLengthM(n, r) / cells;
            const auto clockMs = [] { return 1e-6 * threadNs(); };
            Sum mine; mine.mesh = cells; mine.size = size;
            const double t0 = clockMs();
            const int wide = size + 2; std::vector<double> h(static_cast<size_t>(wide * wide));
            for (int y = 0; y < wide; ++y) { for (int x = 0; x < wide; ++x) {
                h[static_cast<size_t>(y * wide + x)] = t.sampleAt(faceUvToDirection(n.face, b.u0 + b.size * (x - 1) / (size - 1), b.v0 + b.size * (y - 1) / (size - 1)), 1.2 * texel).heightM;
            } }
            mine.tTrue = clockMs() - t0;
            const double t1 = clockMs(); ChunkMesh mesh; mesh.keepSamples = true; buildChunkMesh(t, n, plan, mesh); const double t2 = clockMs(); mine.lent = !mesh.samples.empty();
            ChunkDetail detail; detail.keepGround = true; buildChunkDetail(t, n, size, detail, &mesh, true); mine.tMesh = t2 - t1; mine.tAll = clockMs() - t2;
            for (int s = 0; s < 3; ++s) {
                const int m = cells << s, W = m + 3; const double step = cell / (1 << s);
                std::vector<double> g(static_cast<size_t>(W * W)), c(h.size());
                for (int y = 0; y < W; ++y) { for (int x = 0; x < W; ++x) { g[static_cast<size_t>(y * W + x)] = t.sampleAt(faceUvToDirection(n.face, b.u0 + b.size * (x - 1) / m, b.v0 + b.size * (y - 1) / m), std::max(1.2 * texel, step)).heightM; } }
                const auto w4 = [](double q, double* w) { w[0] = 0.5 * q * (-1 + q * (2 - q)); w[1] = 0.5 * (2 + q * q * (3 * q - 5)); w[2] = 0.5 * q * (1 + q * (4 - 3 * q)); w[3] = 0.5 * q * q * (q - 1); };
                for (int y = 0; y < wide; ++y) { for (int x = 0; x < wide; ++x) {
                    const double X = double(x - 1) * m / (size - 1), Y = double(y - 1) * m / (size - 1);
                    const int i = std::clamp(int(std::floor(X)), 0, m - 1), j = std::clamp(int(std::floor(Y)), 0, m - 1); double wx[4], wy[4], sum = 0; w4(X - i, wx); w4(Y - j, wy);
                    for (int q = 0; q < 4; ++q) { for (int k = 0; k < 4; ++k) { sum += wy[q] * wx[k] * g[static_cast<size_t>(std::clamp(j + q, 0, W - 1) * W + std::clamp(i + k, 0, W - 1))]; } }
                    c[static_cast<size_t>(y * wide + x)] = sum;
                } }
                for (int y = 1; y < wide - 1; ++y) { for (int x = 1; x < wide - 1; ++x) {
                    const size_t k = static_cast<size_t>(y * wide + x), L = static_cast<size_t>(wide);
                    const auto facing = [&](const std::vector<double>& q) { return normalized(Vec3d(-(q[k + 1] - q[k - 1]) / (2 * texel), -(q[k + L] - q[k - L]) / (2 * texel), 1.0)); };
                    const double deg = std::acos(clampd(dot(facing(h), facing(c)), -1.0, 1.0)) / kDeg; mine.deg[s] += deg / (size * size); mine.over[s] += (deg > 8.0) / double(size * size);
                } }
            }
            const std::lock_guard<std::mutex> held(lock); Sum& sum = byLevel[n.level];
            sum.n += 1; sum.mesh = mine.mesh; sum.size = mine.size; sum.tTrue += mine.tTrue; sum.tMesh += mine.tMesh; sum.tAll += mine.tAll; sum.lent += mine.lent;
            for (int s = 0; s < 3; ++s) { sum.deg[s] += mine.deg[s]; sum.over[s] += mine.over[s]; }
        });
        std::printf("level   edge m patches mesh pic | mean deg off (share over 8 deg): mesh grid, 2 x, 4 x finer | ms a patch: mesh, land for the picture, whole picture\n");
        for (const auto& [level, s] : byLevel) {
            std::printf("%3d %9.0f %6.0f %5d %4d |", level, r * 1.5708 / double(1 << level), s.n, s.mesh, s.size);
            for (int k = 0; k < 3; ++k) { std::printf(" %5.1f (%2.0f%%)", s.deg[k] / s.n, 100.0 * s.over[k] / s.n); }
            std::printf(" | %5.1f %5.1f %5.1f | lent %3.0f%%, all pictures %6.0f ms\n", s.tMesh / s.n, s.tTrue / s.n, s.tAll / s.n, 100.0 * s.lent / s.n, s.tAll);
        }
        return 0;
    }
    if (mode == "fly" && argc >= 8) {
        // fly <lat> <lon> <heading> <height m> <m/s> [seconds]: which patches become new on the way, by size, and what each second of flight costs.
        const Frame f = frameAt(direction(std::atof(argv[3]), std::atof(argv[4])));
        const double heading = std::atof(argv[5]) * kDeg, eye = std::atof(argv[6]), speed = std::atof(argv[7]), lasts = argc > 8 ? std::atof(argv[8]) : 20.0;
        const Vec3d ahead = f.north * std::cos(heading) + f.east * std::sin(heading);
        LodParams lod;
        lod.radiusM = r; lod.minHeightM = t.params().living ? 0.0 : std::min(0.0, t.minHeightM()); lod.maxHeightM = t.maxHeightM();
        lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.0); lod.splitDistanceFactor = 1.3;
        std::set<std::array<int64_t, 4>> known; std::vector<NodeId> fresh;
        for (double s = 0.0; s <= lasts; s += 0.25) {
            const double turn = speed * s / r; const Vec3d up = f.up * std::cos(turn) + ahead * std::sin(turn);
            const double ground = t.heightAt(up); std::vector<NodeId> leaves;
            selectLeaves(up * (r + ground + eye), ground, lod, leaves);
            for (const NodeId& n : leaves) { if (known.insert({n.face, n.level, n.x, n.y}).second && s > 0.0) { fresh.push_back(n); } }
        }
        struct Sum { double n = 0, mesh = 0, slopes = 0, colours = 0; }; std::map<int, Sum> byLevel; std::mutex lock;
        parallel(static_cast<int>(fresh.size()), [&](int at) {
            const NodeId n = fresh[static_cast<size_t>(at)]; const ChunkMeshParams plan = strataLandscape(t, n);
            const auto ms = [] { return 1e-6 * threadNs(); };
            ChunkMesh mesh; ChunkDetail detail; ChunkCountry country; detail.keepGround = true; mesh.keepSamples = true;
            const double a = ms(); buildChunkMesh(t, n, plan, mesh);
            const int size = mesh.samples.empty() ? 64 : chunkDetailResolution(n, r, plan);
            const double b = ms(); buildChunkDetail(t, n, size, detail, &mesh, true); const double c = ms(); buildChunkCountry(t, n, size / 2, country, &mesh, &detail); const double d = ms();
            const std::lock_guard<std::mutex> held(lock); Sum& s = byLevel[n.level]; s.n += 1; s.mesh += b - a; s.slopes += c - b; s.colours += d - c;
        });
        std::printf("level   edge m | new a second | ms of one core a second of flight: mesh, slopes (coarse first), colours\n"); Sum all;
        for (const auto& [level, s] : byLevel) {
            std::printf("%3d %9.0f | %6.1f | %7.0f %7.0f %7.0f\n", level, r * 1.5708 / double(1 << level), s.n / lasts, s.mesh / lasts, s.slopes / lasts, s.colours / lasts);
            all.n += s.n; all.mesh += s.mesh; all.slopes += s.slopes; all.colours += s.colours;
        }
        std::printf("all           | %6.1f | %7.0f %7.0f %7.0f   = %.1f cores\n", all.n / lasts, all.mesh / lasts, all.slopes / lasts, all.colours / lasts, (all.mesh + all.slopes + all.colours) / lasts / 1000.0);
        return 0;
    }
    if (mode == "kin" && argc >= 7) {
        // kin <lat> <lon> <heading> <height m>: what a patch could take over from its parent (every second corner of its grid lies on the
        // parent's), and what its heights cost and lose when asked for 1, 2, 3 and 4 times coarser than its cells, against a pixel there.
        const Frame f = frameAt(direction(std::atof(argv[3]), std::atof(argv[4]))); const double eye = std::atof(argv[6]), ground = t.heightAt(f.up);
        LodParams lod; lod.radiusM = r; lod.minHeightM = t.params().living ? 0.0 : std::min(0.0, t.minHeightM()); lod.maxHeightM = t.maxHeightM();
        lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.0); lod.splitDistanceFactor = 1.3;
        std::vector<NodeId> leaves; const Vec3d at = f.up * (r + ground + eye); selectLeaves(at, ground, lod, leaves);
        struct Sum { double n = 0, cell = 0, pixel = 0, kinMean = 0, kinMost = 0, ms[4] = {}, off[4] = {}, deg[4] = {}; int cells = 0; }; std::map<int, Sum> byLevel; std::mutex lock;
        parallel(static_cast<int>(leaves.size()), [&](int k) {
            const NodeId n = leaves[static_cast<size_t>(k)]; if (n.level < 7) { return; }
            const int cells = strataLandscape(t, n).resolution, W = cells + 1; const NodeBounds b = nodeBounds(n); const double cell = nodeEdgeLengthM(n, r) / cells;
            const auto ms = [] { return 1e-6 * threadNs(); };
            Sum mine; mine.cells = cells; mine.cell = cell; const Vec3d mid = nodeCenterDirection(n);
            mine.pixel = 0.00094 * std::max(eye, length(mid * (r + t.heightAt(mid, cell)) - at) - 0.7 * cell * cells); // (84 degrees across 1920)
            std::vector<double> h[4];
            for (int s = 0; s < 4; ++s) {
                h[s].resize(static_cast<size_t>(W * W)); const double a = ms();
                for (int y = 0; y < W; ++y) { for (int x = 0; x < W; ++x) { h[s][static_cast<size_t>(y * W + x)] = t.sampleAt(faceUvToDirection(n.face, b.u0 + b.size * x / cells, b.v0 + b.size * y / cells), cell * (s + 1)).heightM; } }
                mine.ms[s] = ms() - a;
                double off = 0, deg = 0; for (int y = 1; y < cells; ++y) { for (int x = 1; x < cells; ++x) { const size_t q = static_cast<size_t>(y * W + x), L = static_cast<size_t>(W);
                    const auto facing = [&](const std::vector<double>& g) { return normalized(Vec3d(-(g[q + 1] - g[q - 1]) / (2 * cell), -(g[q + L] - g[q - L]) / (2 * cell), 1.0)); };
                    off += std::fabs(h[s][q] - h[0][q]); deg += std::acos(clampd(dot(facing(h[s]), facing(h[0])), -1.0, 1.0)) / kDeg; } }
                mine.off[s] = off / ((cells - 1.0) * (cells - 1.0)); mine.deg[s] = deg / ((cells - 1.0) * (cells - 1.0));
            }
            int many = 0; for (int y = 2; y < cells; y += 2) { for (int x = 2; x < cells; x += 2) { const size_t q = static_cast<size_t>(y * W + x); const double d = std::fabs(h[1][q] - h[0][q]); mine.kinMean += d; mine.kinMost = std::max(mine.kinMost, d); ++many; } }
            mine.kinMean /= std::max(1, many);
            const std::lock_guard<std::mutex> held(lock); Sum& s = byLevel[n.level * 1000 + cells]; s.n += 1; s.cells = cells; s.cell = cell; s.pixel += mine.pixel; s.kinMean += mine.kinMean; s.kinMost = std::max(s.kinMost, mine.kinMost);
            for (int q = 0; q < 4; ++q) { s.ms[q] += mine.ms[q]; s.off[q] += mine.off[q]; s.deg[q] += mine.deg[q]; }
        });
        std::printf("level cells patches cell m, pixels | parent's height there: mean off, most (m) | heights asked for 1 2 3 4 cells fine: ms a patch | mean m off | mean deg off\n");
        for (const auto& [key, s] : byLevel) {
            std::printf("%3d %5d %5.0f %7.2f %5.1f | %6.3f %6.2f |", key / 1000, s.cells, s.n, s.cell, s.cell / (s.pixel / s.n), s.kinMean / s.n, s.kinMost);
            for (int q = 0; q < 4; ++q) { std::printf(" %5.1f", s.ms[q] / s.n); } std::printf(" |"); for (int q = 1; q < 4; ++q) { std::printf(" %5.3f", s.off[q] / s.n); } std::printf(" |"); for (int q = 1; q < 4; ++q) { std::printf(" %4.1f", s.deg[q] / s.n); } std::printf("\n");
        }
        return 0;
    }
    if (mode == "rims") {
        // A steep patch may come with a coarse middle first (PlanetActor's BuildPatch): its border must then be the very same as that of the fine one.
        std::mutex lock; int tried = 0, off = 0; double most = 0.0; const int many = argc > 3 ? std::atoi(argv[3]) : 4000;
        parallel(many, [&](int k) {
            const Vec3d up = direction(std::asin(2.0 * (k + 0.5) / many - 1.0) / kDeg, std::fmod(k * 137.50776405, 360.0) - 180.0);
            const NodeId n = nodeContaining(up, levelForEdgeLength(r, 250.0) - k % 4); const ChunkMeshParams fine = strataLandscape(t, n);
            if (fine.strataEdge != 32 || fine.resolution <= 32 || t.wildAt(nodeCenterDirection(n)) < 1.0) { return; }
            ChunkMeshParams first = fine; first.resolution = 32; ChunkMesh a, b; buildChunkMesh(t, n, first, a); buildChunkMesh(t, n, fine, b);
            const int s = fine.resolution / 32, N = fine.resolution; int bad = length(a.origin - b.origin) > 0.0; double worst = 0.0;
            for (int q = 0; q <= 32; ++q) { for (int side = 0; side < 4; ++side) {
                const int i = side == 0 ? q : side == 1 ? 32 : side == 2 ? q : 0, j = side == 0 ? 0 : side == 1 ? q : side == 2 ? 32 : q;
                const size_t A = static_cast<size_t>(j * 33 + i), B = static_cast<size_t>(j * s * (N + 1) + i * s);
                const double d = length(toDouble(a.positions[A]) - toDouble(b.positions[B])) + length(toDouble(a.normals[A]) - toDouble(b.normals[B])); worst = std::max(worst, d); bad += d > 0.0; } }
            const std::lock_guard<std::mutex> held(lock); ++tried; off += bad > 0; most = std::max(most, worst);
        });
        std::printf("%d steep patches, %d with another border when coarse, most %.6f\n", tried, off, most); return off != 0;
    }
    if (mode == "smooth" && argc >= 5) {
        // How much of the slope pictures could be drawn as a curve through every 2nd, 4th or 8th texel: the share of 8 x 8 blocks
        // whose heights lie so close to the curve that no slope is off by more than the given degrees.
        const Frame f = frameAt(direction(std::atof(argv[3]), std::atof(argv[4])));
        const double ground = t.heightAt(f.up);
        LodParams lod;
        lod.radiusM = r; lod.minHeightM = t.params().living ? 0.0 : std::min(0.0, t.minHeightM()); lod.maxHeightM = t.maxHeightM();
        lod.minLevel = 4; lod.maxLevel = levelForEdgeLength(r, 19.0); lod.splitDistanceFactor = 1.3;
        std::vector<NodeId> leaves;
        selectLeaves(f.up * (r + ground + 2.0), ground, lod, leaves);
        constexpr int bins = 4; const double limits[bins] = {0.5, 1.0, 2.0, 4.0};
        std::map<int, std::array<int64_t, 2 + 3 * bins>> byLevel;
        std::mutex lock;
        parallel(static_cast<int>(leaves.size()), [&](int at) {
            const NodeId n = leaves[static_cast<size_t>(at)];
            const ChunkMeshParams plan = strataLandscape(t, n);
            if (plan.resolution > 64) { return; }
            const int size = chunkDetailResolution(n, r, plan) + 1, ring = 8, wide = size + 2 * ring; // (one more, so that steps fit)
            const NodeBounds b = nodeBounds(n);
            const double texel = nodeEdgeLengthM(n, r) / (size - 1);
            std::vector<double> h(static_cast<size_t>(wide * wide));
            int wet = 0;
            for (int y = 0; y < wide; ++y) { for (int x = 0; x < wide; ++x) {
                const TerrainSample s = t.sampleAt(faceUvToDirection(n.face, b.u0 + b.size * (x - ring) / (size - 1), b.v0 + b.size * (y - ring) / (size - 1)), 1.2 * texel);
                h[static_cast<size_t>(y * wide + x)] = s.heightM; wet += s.waterHeightM > s.heightM + 6.0;
            } }
            std::array<int64_t, 2 + 3 * bins> mine{};
            mine[1] = wet;
            for (int s = 0; s < 3; ++s) {
                const int step = 2 << s;
                std::vector<double> c(h.size());
                const auto w4 = [](double q, double* w) { w[0] = 0.5 * q * (-1 + q * (2 - q)); w[1] = 0.5 * (2 + q * q * (3 * q - 5)); w[2] = 0.5 * q * (1 + q * (4 - 3 * q)); w[3] = 0.5 * q * q * (q - 1); };
                for (int y = ring - 1; y < wide - ring + 1; ++y) { for (int x = ring - 1; x < wide - ring + 1; ++x) {
                    const int i = x / step, j = y / step; double wx[4], wy[4], sum = 0.0; w4(double(x) / step - i, wx); w4(double(y) / step - j, wy);
                    for (int q = 0; q < 4; ++q) { for (int p2 = 0; p2 < 4; ++p2) { const int X = std::clamp((i + p2 - 1) * step, 0, (wide - 1) / step * step), Y = std::clamp((j + q - 1) * step, 0, (wide - 1) / step * step); sum += wy[q] * wx[p2] * h[static_cast<size_t>(Y * wide + X)]; } }
                    c[static_cast<size_t>(y * wide + x)] = sum;
                } }
                for (int by = 0; by < (size - 1) / 8; ++by) { for (int bx = 0; bx < (size - 1) / 8; ++bx) {
                    double worst = 0.0;
                    for (int y = 0; y < 8; ++y) { for (int x = 0; x < 8; ++x) {
                        const size_t k = static_cast<size_t>((by * 8 + y + ring) * wide + bx * 8 + x + ring);
                        const auto slope = [&](const std::vector<double>& g, size_t d) { return (g[k + d] - g[k - d]) / (2.0 * texel); };
                        const size_t W = static_cast<size_t>(wide);
                        const Vec3d a = normalized(Vec3d(-slope(h, 1), -slope(h, W), 1.0)), e = normalized(Vec3d(-slope(c, 1), -slope(c, W), 1.0));
                        worst = std::max(worst, std::acos(clampd(dot(a, e), -1.0, 1.0)) / kDeg);
                    } }
                    for (int q = 0; q < bins; ++q) { mine[static_cast<size_t>(2 + s * bins + q)] += worst < limits[q]; }
                    if (s == 0) { ++mine[0]; }
                } }
            }
            const std::lock_guard<std::mutex> held(lock);
            auto& sum = byLevel[n.level];
            for (size_t k = 0; k < mine.size(); ++k) { sum[k] += mine[k]; }
        });
        std::printf("level edge   blocks deep | every 2nd: .5 1 2 4 deg | every 4th | every 8th (share in %%)\n");
        for (const auto& [level, s] : byLevel) {
            std::printf("%3d %9.0f m %6lld %3.0f |", level, r * 1.5708 / double(1 << level), static_cast<long long>(s[0]), 100.0 * double(s[1]) / (double(s[0]) * 80.0));
            for (size_t k = 2; k < s.size(); ++k) { std::printf("%4.0f%s", 100.0 * double(s[k]) / double(s[0]), (k - 2) % bins == bins - 1 ? " |" : ""); }
            std::printf("\n");
        }
        return 0;
    }
    if (mode == "bits") {
        // One number for the whole land, to see whether a change that should only be faster has left every bit alone: patches of all
        // sizes, corner after corner as they are really asked for, and points strewn about.
        const int n = static_cast<int>(num(3, 600));
        std::vector<uint64_t> part(static_cast<size_t>(n));
        parallel(n, [&](int i) {
            uint64_t sum = 0;
            const auto take = [&](const Vec3d& d, double wave) {
                const TerrainSample s = t.sampleAt(d, wave);
                for (const double v : {s.heightM, s.waterHeightM, s.riverDistanceM, s.mountain, double(s.flowMask), double(s.talusMask), double(s.wearMask), double(s.strataMask)}) { uint64_t u; std::memcpy(&u, &v, 8); sum = mix64(sum ^ u); }
            };
            const auto lot = [&](int k) { return hashToUnit(mix64(static_cast<uint64_t>(i) * 16 + static_cast<uint64_t>(k))); };
            const int face = static_cast<int>(lot(0) * 6.0);
            const double wide = 2.0 / std::pow(2.0, 4.0 + 12.0 * lot(1)), u = lot(2) * (2.0 - wide) - 1.0, v = lot(3) * (2.0 - wide) - 1.0;
            for (int y = 0; y < 33; ++y) { for (int x = 0; x < 33; ++x) { take(faceUvToDirection(face, u + wide * x / 32, v + wide * y / 32), wide * r * 0.785 / 16); } }
            for (int k = 0; k < 200; ++k) { const double z = 2.0 * hashToUnit(mix64(static_cast<uint64_t>(i * 200 + k) + 991)) - 1.0, a = 2.0 * kPi * hashToUnit(mix64(static_cast<uint64_t>(i * 200 + k) + 77771)), q = std::sqrt(1.0 - z * z); take(Vec3d(q * std::cos(a), q * std::sin(a), z), 1.0 + k); }
            part[static_cast<size_t>(i)] = sum;
        });
        uint64_t all = 0; for (const uint64_t v : part) { all = mix64(all ^ v); }
        std::printf("%d patches and %d points: %016llx\n", n, n * 200, static_cast<unsigned long long>(all));
        return 0;
    }
    if (mode == "canyons") {
        // Rims of the great canyons that lie deepest: "lat lon depth in share, height of the wall within 700 m".
        const int n = static_cast<int>(num(3, 60000));
        std::vector<std::pair<double, std::string>> found(static_cast<size_t>(n));
        int within = 0;
        parallel(n, [&](int i) {
            const double z = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 77)) * 1.8 - 0.9, lon = (hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 78)) * 360.0 - 180.0) * kDeg, ring = std::sqrt(1.0 - z * z);
            const Vec3d d(ring * std::cos(lon), ring * std::sin(lon), z);
            if (t.landformAt(d, 60.0).canyon <= 0.0) { return; }
            const Frame at = frameAt(d);
            double low = 1e9, high = -1e9;
            for (int k = 0; k < 16; ++k) { for (double m : {250.0, 500.0, 750.0, 1000.0}) { const double h = t.heightAt(normalized(d + (at.north * std::cos(k * kPi / 8) + at.east * std::sin(k * kPi / 8)) * (m / r)), 40.0); low = std::min(low, h); high = std::max(high, h); } }
            char line[160];
            std::snprintf(line, sizeof line, "%.4f %.4f wall %.0f m", std::asin(z) / kDeg, lon / kDeg, high - low);
            found[static_cast<size_t>(i)] = {high - low, line};
        });
        for (const auto& one : found) { within += one.first > 0.0; }
        std::sort(found.begin(), found.end(), [](const auto& a, const auto& b) { return a.first > b.first; });
        std::printf("%.2f %% of the world lies in a canyon\n", 100.0 * within / n);
        for (int i = 0; i < 12 && i < n; ++i) { std::printf("%s\n", found[static_cast<size_t>(i)].second.c_str()); }
        return 0;
    }
    if (mode == "find") {
        // A list of random land points with what matters for choosing a camera; sort it with awk.
        const int n = static_cast<int>(num(3, 20000));
        std::vector<std::string> lines(static_cast<size_t>(n));
        parallel(n, [&](int i) {
            const double z = hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 77)) * 1.8 - 0.9;
            const double lon = (hashToUnit(mix64(static_cast<uint64_t>(i) * 2 + 78)) * 360.0 - 180.0) * kDeg;
            const double ring = std::sqrt(1.0 - z * z);
            const Vec3d d(ring * std::cos(lon), ring * std::sin(lon), z);
            const TerrainSample s = t.sampleAt(d);
            if (s.underWater()) { return; }
            const Frame f = frameAt(d);
            double low = 1e9, high = -1e9, sea = 0.0; // relief and water within 3 km
            for (int a = 0; a < 16; ++a) {
                const double w = a * kPi / 8.0, m = (a & 1) ? 3000.0 : 1200.0;
                const TerrainSample o = t.sampleAt(normalized(d + (f.east * std::cos(w) + f.north * std::sin(w)) * (m / r)), 40.0);
                low = std::min(low, o.heightM); high = std::max(high, o.heightM); sea += o.underWater() && o.waterHeightM == 0.0;
            }
            const Climate c = t.climateAt(d, s.heightM);
            const double slope = t.slopeDegAt(d, 8.0);
            const GroundMix g = groundMixAt(t, d, s, slope);
            char b[256];
            std::snprintf(b, sizeof b, "%.4f %.4f h %.0f relief %.0f sea %.0f river %.0f slope %.1f temp %.1f moist %.2f forest %.2f snow %.2f rock %.2f dune %.2f",
                          std::asin(z) / kDeg, lon / kDeg, s.heightM, high - low, sea, std::min(s.riverDistanceM, 9999.0), slope,
                          c.temperatureC, c.moisture, g.forest, g.snow, g.rock, t.duneProvinceAt(d));
            lines[static_cast<size_t>(i)] = b;
        });
        for (const auto& l : lines) { if (!l.empty()) { std::puts(l.c_str()); } }
        return 0;
    }
    std::fprintf(stderr, "unknown or incomplete mode %s\n", mode.c_str());
    return 2;
}
