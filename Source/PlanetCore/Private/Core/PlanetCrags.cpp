#include "PlanetCrags.h"

#include "PlanetCliff.h"

#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetPreview.h"
#include "PlanetSurface.h"

#include <algorithm>
#include <cmath>

namespace planet {
namespace {

constexpr double kSmallSquareM = 9.0, kGreatSquareM = 18.0; // each wall is looked for in squares of this size
constexpr double kGreatWallM = 18.0;
constexpr double kSmallStepM = 1.5, kGreatStepM = 3.0; // along the line up the wall
constexpr int kReach = 22;          // steps to either side
constexpr double kLeastWallM = 4.0; // lower ones are banks
constexpr double kDeg = kPi / 180.0;

double lot(uint64_t& state) {
    state = mix64(state);
    return hashToUnit(state);
}

} // namespace

const std::vector<CragForm>& cragForms(bool desert) {
    static const std::vector<CragForm> kNordic = {
        {18.8, 5.47, 3.99, true, 3.45, 27.0}, {15.6, 5.33, 5.88, true, 5.20, 36.0}, {13.3, 5.44, 3.74, true, 3.45, 19.0},
        {2.98, 1.62, 1.0, false}, {5.00, 1.82, 1.2, false}, {2.92, 2.44, 1.0, false}};
    static const std::vector<CragForm> kDesert = {
        {27.9, 5.94, 3.55, true}, {22.1, 3.77, 5.46, true}, {14.8, 4.75, 3.90, true}, {23.7, 5.06, 4.62, true}, {24.2, 8.34, 8.89, true}, {20.5, 4.24, 4.97, true},
        {1.45, 0.64, 0.4, false}, {1.28, 0.54, 0.4, false}};
    return desert ? kDesert : kNordic;
}

namespace {

// How far the open upper rim of each desert slab lies behind its origin.
constexpr double kDesertRimM[6] = {2.0, 1.5, 1.5, 1.3, 0.15, 0.75};

// The layered rock of a desert: hard beds that stand out in long courses at one height, round every corner of the wall, and soft
// ones between them, worn back and bare. bottomM and topM: the hard part of bed j here; false where that bed is soft all through.
constexpr double kDesertBedM = 14.0;
bool hardBed(const Vec3d& p, int j, uint32_t seed, double& bottomM, double& topM) {
    uint64_t lots = mix64(static_cast<uint64_t>(static_cast<int64_t>(j)) * 0x9E3779B97F4A7C15ull ^ seed);
    const double first = lot(lots), share = lot(lots), often = lot(lots);
    if (gradientNoise3(p * (1.0 / 1500.0) + Vec3d(j * 3.7, j * 1.9, 0.0), seed + 11u) > 0.02 + 0.55 * often) { return false; }
    const double sway = 5.0 * gradientNoise3(p * (1.0 / 2600.0), seed + 12u) + 1.2 * gradientNoise3(p * (1.0 / 420.0), seed + 13u);
    // From four metres to seventeen, most of them thin; and each swells and thins along the wall, so that two run together here and
    // there and part again.
    const double swell = 1.0 + 0.9 * gradientNoise3(p * (1.0 / 260.0) + Vec3d(j * 5.3, 0.0, j * 2.3), seed + 14u);
    bottomM = kDesertBedM * (j + 1.1 * first) + sway;
    topM = bottomM + (4.2 + 13.0 * share * share) * clampd(swell, 0.55, 1.5);
    return true;
}
// Whole lengths of a bed have come down: nothing of it is left there but what lies below.
bool goneBed(const Vec3d& p, int j, uint32_t seed) {
    return gradientNoise3(p * (1.0 / 95.0) + Vec3d(j * 7.1, j * 2.9, 0.0), seed + 16u) + 0.4 * gradientNoise3(p * (1.0 / 27.0), seed + 17u) > 0.30;
}

} // namespace

void scatterCrags(const TerrainModel& terrain, const NodeId& node, std::vector<CragPiece>& pieces, bool great) {
    if (!terrain.nature()) { return; }
    const bool desert = terrain.params().terrainKind == EPlanetTerrainKind::Desert;
    const double kSquareM = great && !desert ? kGreatSquareM : kSmallSquareM, kStepM = great ? kGreatStepM : kSmallStepM;
    const double r = terrain.radiusM();
    const std::vector<CragForm>& forms = cragForms(desert);
    int slabs = 0;
    while (slabs < static_cast<int>(forms.size()) && forms[static_cast<size_t>(slabs)].slab) { ++slabs; }
    const int blocks = static_cast<int>(forms.size()) - slabs;

    const NodeBounds box = nodeBounds(node);
    const int n = std::max(1, static_cast<int>(std::lround(nodeEdgeLengthM(node, r) / kSquareM)));
    const double cell = box.size / n;
    const auto at = [&](double u, double v) { return faceUvToDirection(node.face, box.u0 + cell * u, box.v0 + cell * v); };
    std::vector<double> corner(static_cast<size_t>((n + 1) * (n + 1)));
    for (int j = 0; j <= n; ++j) { for (int i = 0; i <= n; ++i) { corner[static_cast<size_t>(j * (n + 1) + i)] = terrain.heightAt(at(i, j), 4.0); } }

    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < n; ++i) {
            const double* a = &corner[static_cast<size_t>(j * (n + 1) + i)];
            const double* b = a + n + 1;
            const double du = 0.5 * (a[1] + b[1] - a[0] - b[0]), dv = 0.5 * (b[0] + b[1] - a[0] - a[1]);
            const double lean2 = (du * du + dv * dv) / (kSquareM * kSquareM);
            // Scree: single stones on the gravel that lies against the wall and in its gullies, many small ones and few great, the greatest
            // at the foot, all of them sunk in a little.
            if (terrain.nature()->rockWalls > 0.0 && !great && lean2 > 0.25 && blocks > 0) {
                uint64_t lots = mix64(packNodeId(node) ^ (static_cast<uint64_t>(j * 4096 + i) * 0x9E3779B97F4A7C15ull) ^ (terrain.params().seed + 0x5C4EEull));
                for (int k = 0; k < 9; ++k) {
                    const double u = i + lot(lots), v = j + lot(lots), size = lot(lots), yaw = lot(lots) * 2.0 * kPi, kind = lot(lots), keep = lot(lots), tip = (lot(lots) - 0.5) * 0.5;
                    CliffSpot spot; if (!cliffSpotAt(terrain, at(u, v), spot) || spot.touch.rubble < 0.30 + 0.65 * keep) { continue; }
                    CragPiece p; p.form = slabs + std::min(static_cast<int>(kind * blocks), blocks - 1); const CragForm& f = forms[static_cast<size_t>(p.form)];
                    const double wide = std::min(0.34 / std::pow(std::max(size, 0.004), 0.52), 3.4) * lerpd(1.35, 0.75, smoothstep(2.0, 22.0, spot.footM));
                    p.scale = wide / f.widthM; const Vec3d up = normalized(spot.position), side = cross(up, spot.outward); const double rest = std::atan(std::min(spot.slope, 0.9)) * 0.7 + tip; // (it lies along the slope)
                    p.up = normalized(up * std::cos(rest) + spot.outward * std::sin(rest)); p.out = spot.outward * std::cos(yaw) + side * std::sin(yaw); p.out = normalized(p.out - p.up * dot(p.out, p.up));
                    p.position = spot.position - p.up * (std::min(lerpd(0.18, 0.42, lot(lots)) * f.heightM + 0.12 * f.widthM * spot.slope, 0.55 * f.heightM) * p.scale); pieces.push_back(p);
                }
            }
            if (lean2 < 1.0 / 9.0) { continue; }
            const Vec3d middle = at(i + 0.5, j + 0.5);
            Vec3d uphill = (at(i + 1.0, j + 0.5) - at(i, j + 0.5)) * du + (at(i + 0.5, j + 1.0) - at(i + 0.5, j)) * dv;
            uphill = normalized(uphill - middle * dot(uphill, middle));
            const auto along = [&](double t) { return normalized(middle + uphill * (t / r)); };
            // (Asked for only as far as the wall goes: most steep squares hold none.)
            double heights[2 * kReach + 1];
            bool known[2 * kReach + 1] = {};
            const auto h = [&](int k) {
                const int s = k + kReach;
                if (!known[s]) { heights[s] = terrain.heightAt(along(k * kStepM), 2.0 * kStepM); known[s] = true; }
                return heights[s];
            };
            // The steepest place in this square, and from there down to the foot and up to the lip.
            int steepest = 0;
            double most = 0.0;
            for (int k = -4; k < 4; ++k) {
                const double rise = h(k + 1) - h(k);
                if (rise > most) { most = rise; steepest = k; }
            }
            if (most < 1.15 * kStepM) { continue; }
            int foot = steepest, lip = steepest + 1;
            const auto wall = [&](int k) { return h(k + 1) - h(k) > 0.90 * kStepM; };
            while (foot > -kReach && (wall(foot - 1) || (foot > 1 - kReach && wall(foot - 2)))) { --foot; }
            while (lip < kReach && (wall(lip) || (lip < kReach - 1 && wall(lip + 1)))) { ++lip; }
            const double low = h(foot), tall = h(lip) - low;
            if (tall < (great ? kGreatWallM : kLeastWallM) || tall < 1.28 * (lip - foot) * kStepM) { continue; } // (52 degrees from foot to lip: a mountainside is no wall)
            // It belongs to the square that holds its middle; the others that saw it leave it alone.
            const double half = 0.5 * (foot + lip) * kStepM;
            const Vec3d here = along(half);
            const FaceUv place = directionToFaceUv(here);
            if (place.face != node.face || std::floor((place.u - box.u0) / cell) != i || std::floor((place.v - box.v0) / cell) != j) { continue; }
            if (terrain.wildAt(here) < 1.0) { continue; }

            uint64_t lots = mix64(packNodeId(node) ^ (static_cast<uint64_t>(j * 4096 + i) * 0x9E3779B97F4A7C15ull) ^ terrain.params().seed);
            int fell = 0; // beds that have broken away here: their rubble lies below
            const bool bare = terrain.nature()->rockWalls > 0.0; // (the wall has a form of its own: only what fell from it is placed)
            if (desert && !bare && (tall >= kGreatWallM) == great) {
                // Five lines up the wall, side by side: a slab lies in the wall over its whole width, or it does not lie there.
                const Vec3d beside = cross(here, uphill);
                constexpr double kAside[5] = {-12.0, -6.0, 0.0, 6.0, 12.0};
                double heights5[5][2 * kReach + 1];
                bool known5[5][2 * kReach + 1] = {};
                const auto up = [&](int s, int k) {
                    if (s == 2) { return h(k); }
                    if (!known5[s][k + kReach]) { heights5[s][k + kReach] = terrain.heightAt(normalized(along(k * kStepM) + beside * (kAside[s] / r)), 2.0 * kStepM); known5[s][k + kReach] = true; }
                    return heights5[s][k + kReach];
                };
                const auto reaches = [&](int s, double level) { // how far up the slope line s comes to this height
                    for (int k = std::max(-kReach, foot - 6); k < std::min(kReach, lip + 6); ++k) {
                        if (up(s, k + 1) >= level) { return (k + clampd((level - up(s, k)) / std::max(0.01, up(s, k + 1) - up(s, k)), 0.0, 1.0)) * kStepM; }
                    }
                    return 1.0e6;
                };
                const Vec3d p = here * r;
                const uint32_t bedSeed = static_cast<uint32_t>(terrain.params().seed) ^ 0xBED5u;
                // The cap: the hardest bed of all, that the whole table stands under. It follows the rim.
                const double capM = tall > 14.0 ? lerpd(5.5, 9.0, 0.5 + gradientNoise3(p * (1.0 / 900.0), bedSeed + 15u)) : 0.0;
                const double capped = low + tall - 0.35 - capM;
                constexpr int kCap = 100000;
                for (int bed = static_cast<int>(std::floor((low - 16.0) / kDesertBedM)); bed <= kCap; bed = bed < static_cast<int>(std::ceil((low + tall + 6.0) / kDesertBedM)) ? bed + 1 : bed < kCap ? kCap : bed + 1) {
                    double bottom = 0.0, top = 0.0;
                    if (bed == kCap) { if (capM <= 0.0) { continue; } bottom = capped; top = capped + capM; }
                    else if (!hardBed(p, bed, bedSeed, bottom, top) || top > capped - 1.5) { continue; }
                    if (top - std::max(bottom, low) < 2.2) { continue; }
                    if (goneBed(p, bed, bedSeed)) { ++fell; continue; }
                    // One bed is of one kind of slab and one thickness, everywhere; its rows are laid like bricks.
                    uint64_t kinds = mix64(static_cast<uint64_t>(static_cast<int64_t>(bed)) ^ bedSeed);
                    const int rows = std::max(1, static_cast<int>(std::lround((top - bottom) / lerpd(4.8, 7.6, lot(kinds)))));
                    const double each = (top - bottom) / rows;
                    for (int row = 0; row < rows; ++row) {
                        const double high = top - row * each, base = high - 1.14 * each;
                        if (high < low + 1.0) { break; }
                        // The widest that fits this thickness without being drawn out of shape.
                        const int form = (static_cast<int>(lot(kinds) * 6.0) + static_cast<int>(lot(lots) * 2.0)) % slabs;
                        const CragForm& f = forms[static_cast<size_t>(form)];
                        const double scale = 1.14 * each / f.heightM * lerpd(0.98, 1.10, lot(lots)), W = f.widthM * scale;
                        const double slip = (row % 2 ? 0.25 : -0.25) * kSquareM + (lot(lots) - 0.5) * 2.0, turn = (lot(lots) - 0.5) * 0.10, forward = lot(lots);
                        const double depth = (f.frontM + kDesertRimM[form]) * scale;
                        double t = -1.0e6;
                        for (int s = 0; s < 5; ++s) {
                            if (std::fabs(kAside[s] - slip) > 0.52 * W && s != 2) { continue; }
                            const double lean = std::tan(turn) * (kAside[s] - slip);
                            const double atTop = reaches(s, high - 0.04 * f.heightM * scale), atBase = reaches(s, std::max(base, up(s, std::max(-kReach, foot - 6)) + 0.05));
                            t = std::max(t, std::max(atTop - kDesertRimM[form] * scale + 0.3, atBase + (f.frontM * scale - lerpd(0.38, 0.52, forward) * depth)) + std::fabs(lean));
                        }
                        if (t > 0.5e6 || terrain.heightAt(along(t + kDesertRimM[form] * scale + 3.0), 2.0) < high - 0.1) { continue; } // (no wall behind it, or a crest one can look over)
                        CragPiece q;
                        q.up = normalized(along(t) + beside * (slip / r));
                        q.out = uphill * -std::cos(turn) + beside * std::sin(turn);
                        q.out = normalized(q.out - q.up * dot(q.out, q.up));
                        q.position = q.up * (r + high - f.heightM * scale);
                        q.scale = scale;
                        q.form = form;
                        pieces.push_back(q);
                    }
                }
            }
            const Vec3d side = cross(here, uphill);
            // Great walls part into great beds; a low one is a few thin ones. Where the wall bends the slabs are short.
            double size = great ? clampd(tall / 20.0, 1.0, 3.2) : clampd(tall / 17.0, 0.55, 2.1);
            const double w = 7.0 * size;
            const double left = terrain.heightAt(normalized(here + side * (w / r)), 3.0), right = terrain.heightAt(normalized(here - side * (w / r)), 3.0);
            const double mid = h(static_cast<int>(std::lround(half / kStepM)));
            size *= lerpd(1.0, 0.55, smoothstep(0.25, 0.8, std::max(std::fabs(left - mid), std::fabs(right - mid)) / tall));
            if (lot(lots) > 1.25 * kSquareM / (0.52 * 16.0 * size)) { continue; }
            const double water = terrain.sampleAt(along(foot * kStepM - 2.0), 4.0).waterHeightM;
            const double folds = great ? std::max(std::fabs(left - mid), std::fabs(right - mid)) / tall : 0.0; // (in a folded wall one line of slabs leaves gaps)
            const int lines = folds > 0.22 ? 2 : 1;
            for (int line = desert || bare ? lines : 0; line < lines; ++line) {

                const auto placeAt = [&](double level) { // along the line, where the wall reaches this height
                    for (int k = foot; k < lip; ++k) {
                        const double x = h(k), y = h(k + 1);
                        if (level <= y || k == lip - 1) { return (k + clampd((level - x) / std::max(0.01, y - x), 0.0, 1.0)) * kStepM; }
                    }
                    return half;
                };
                const double shift = (lot(lots) - 0.5) * 0.5 * kSquareM + (line == 0 ? 0.0 : 0.5 * kSquareM);
                double top = low + tall - (0.15 + 0.55 * lot(lots)) * size; // (under the lip: from above one would look into their open backs)
                int before = -1;
                for (int course = tall >= kGreatWallM && !great ? 14 : 0; course < 14 && top > std::max(low, water) + 0.8; ++course) {
                    int form = std::min(static_cast<int>(lot(lots) * slabs), slabs - 1);
                    if (form == before) { form = (form + 1) % slabs; } // (the same rock twice, one above the other, is seen at once)
                    before = form;
                    const CragForm& f = forms[static_cast<size_t>(form)];
                    double scale = size * (0.88 + 0.24 * lot(lots));
                    const double turn = (lot(lots) - 0.5) * 0.24, aside = (lot(lots) - 0.5) * 0.34 * f.widthM, forward = 0.6 + 0.8 * lot(lots);
                    const bool gone = lot(lots) < 0.13 && course > 0; // (here the smooth face behind shows, as after a fall)
                    const double lap = 0.16 + 0.16 * lot(lots), rock = lot(lots), pitch = (lot(lots) - 0.5) * 0.12;
                    // Its back is open: there has to be rock behind both its ends and its top, or one looks into it at a corner. Where
                    // the wall bends too sharply for this one, a smaller one goes in.
                    double base = top - f.heightM * scale;
                    for (int fit = 0; fit < (great ? 6 : 4) && !gone; ++fit, scale *= 0.68) {
                        const double high = f.heightM * scale, slip = shift + aside * scale;
                        base = top - high;
                        double t = placeAt(base + 0.55 * high) + f.frontM * scale - clampd(0.36 * f.frontM * scale, 0.8, 3.2) * forward, tip = 0.0;
                        if (f.rimM > 0.0) {
                            const double foothold = placeAt(base + 0.05 * high);
                            tip = f.leanDeg * kDeg + pitch - std::atan2(placeAt(base + 0.9 * high) - foothold, 0.85 * high);
                            t = std::max(foothold, placeAt(base - f.rimM * scale * std::sin(std::max(0.0, tip)))) + f.rimM * scale * std::cos(tip) + 0.1 + 0.3 * rock;
                        }
                        const auto backed = [&](double across, double share) {
                            return terrain.heightAt(normalized(along(t + 0.3) + side * ((slip + across * f.widthM * scale) / r)), 2.0) > base + share * high;
                        };
                        const double sure = course == 0 ? 0.16 : 0.0; // (over the lip one sees in from above)
                        if (!backed(-0.42, 0.72 + sure) || !backed(0.42, 0.72 + sure) || !backed(0.0, 0.85 + 0.7 * sure)) { continue; }
                        if (terrain.heightAt(normalized(along(t + 2.5 + 0.4 * high) + side * (slip / r)), 2.0) < base + 0.92 * high) { continue; } // (a crest: from beyond one would see it from behind)
                        CragPiece p;
                        p.up = normalized(along(t) + side * (slip / r));
                        p.out = uphill * -std::cos(turn) + side * std::sin(turn);
                        p.out = normalized(p.out - p.up * dot(p.out, p.up));
                        p.position = p.up * (r + base);
                        const Vec3d upright = p.up, facing = p.out;
                        p.up = normalized(upright * std::cos(tip) + facing * std::sin(tip));
                        p.out = normalized(facing * std::cos(tip) - upright * std::sin(tip));
                        p.scale = scale;
                        p.form = form;
                        pieces.push_back(p);
                        break;
                    }
                    top = base + lap * (top - base); // (one overlaps the next, or the bare face shows between them like shelves)
                }
            }
            if (great) { continue; }
            // Beside a river the foot of the wall is strewn with it, from the last ledge down into the shallows.
            const double shore = foot * kStepM - 14.0;
            if (blocks > 0 && water > kNoWaterM * 0.5 && low - water < 9.0) {
                for (int k = 0; k < 9; ++k) {
                    const double t = lerpd(foot * kStepM + 1.0, shore, lot(lots)), across = (lot(lots) - 0.5) * 1.1 * kSquareM, yaw = lot(lots) * 2.0 * kPi, form = lot(lots), big = lot(lots);
                    const Vec3d up = normalized(along(t) + side * (across / r));
                    const TerrainSample ground = terrain.sampleAt(up, 2.0);
                    const double depth = ground.waterHeightM - ground.heightM;
                    CragPiece p;
                    p.form = slabs + std::min(static_cast<int>(form * blocks), blocks - 1);
                    const CragForm& f = forms[static_cast<size_t>(p.form)];
                    p.scale = (0.45 + 1.5 * big * big) * 2.8 / std::max(1.4, f.widthM);
                    if (depth > 0.45 * f.heightM * p.scale || depth < -5.0 || terrain.wildAt(up) < 1.0) { continue; } // (under water, or up on the shelf)
                    p.up = up;
                    p.out = uphill * std::cos(yaw) + side * std::sin(yaw);
                    p.out = normalized(p.out - up * dot(p.out, up));
                    p.position = up * (r + ground.heightM - 0.24 * f.heightM * p.scale);
                    pieces.push_back(p);
                }
            }
            // What fell: most of it close below, the great blocks farthest out.
            const int fallen = blocks > 0 ? static_cast<int>(1.5 + (desert ? 0.8 : 0.10) * std::min(tall, 45.0) + 9.0 * std::min(fell, 3) + 3.0 * lot(lots)) : 0;
            for (int k = 0; k < fallen; ++k) {
                const double far = lot(lots), form = lot(lots), across = (lot(lots) - 0.5) * 16.0 * size, yaw = lot(lots) * 2.0 * kPi, big = lot(lots);
                const double t = foot * kStepM - 1.0 - (0.5 + 0.55 * std::min(tall, 40.0)) * far * far;
                const Vec3d up = normalized(along(t) + side * (across / r));
                const TerrainSample ground = terrain.sampleAt(up, 2.0);
                if (ground.waterHeightM > ground.heightM + 1.2 || terrain.wildAt(up) < 1.0) { continue; }
                const double tilt = std::fabs(terrain.heightAt(normalized(up + uphill * (2.0 / r)), 2.0) - ground.heightM);
                if (tilt > 1.7) { continue; } // (nothing comes to rest on a face)
                CragPiece p;
                p.form = slabs + std::min(static_cast<int>(form * blocks), blocks - 1);
                const CragForm& f = forms[static_cast<size_t>(p.form)];
                // (the desert's block scans are small ones: drawn larger than two metres or three they turn into lumps)
                p.scale = desert ? (0.35 + 0.45 * far + 1.3 * big * big * big * big) * clampd(tall / 14.0, 0.7, 1.2) * 1.45 / f.widthM
                                 : (0.5 + 0.9 * far + 1.6 * big * big * big) * clampd(tall / 14.0, 0.6, 1.5) * 2.6 / std::max(1.4, f.widthM);
                p.up = up;
                p.out = uphill * std::cos(yaw) + side * std::sin(yaw);
                p.out = normalized(p.out - up * dot(p.out, up));
                CliffSpot spot; const bool onRock = bare && cliffSpotAt(terrain, up, spot); // (the wall's own rock stands before the height function here)
                p.position = (onRock ? spot.position : up * (r + ground.heightM)) - up * ((0.22 * f.heightM + (bare ? std::min(0.2 * f.widthM * tilt, 0.4 * f.heightM) : 0.0)) * p.scale); // (sunk until its lower edge does not hang)
                pieces.push_back(p);
            }
        }
    }
}

namespace {

constexpr double kPlotM = 12.0; // open ground is looked over in squares of this size

// The land at one place, as the rocks see it.
struct Plot {
    double h = 0.0, tilt = 0.0;  // metres; rise over run
    double hollow = 0.0;         // above 0 in a gully, below 0 on a rib: metres over 18 m to either side
    Vec3d up, uphill, side;
};

// Beds of unequal height, warped a little, some of them too soft to stand out. How much of a ledge is here, 0..1, and its bed.
struct Bed { double strength = 0.0, levelM = 0.0; int64_t number = 0; };

Bed bedAt(const TerrainModel& terrain, const Vec3d& up, double h, double reachM) {
    const Vec3d p = up * terrain.radiusM();
    const uint32_t seed = static_cast<uint32_t>(terrain.params().seed) ^ 0x5EDB3Du;
    const double thick = lerpd(14.0, 34.0, 0.5 + 0.5 * clampd(1.6 * gradientNoise3(p * (1.0 / 2600.0), seed), -1.0, 1.0)); // from place to place
    const double sway = 7.0 * gradientNoise3(p * (1.0 / 420.0), seed + 1u) + 2.0 * gradientNoise3(p * (1.0 / 90.0), seed + 2u);
    Bed bed;
    const double q = (h + sway) / thick;
    bed.number = static_cast<int64_t>(std::floor(q + 0.5));
    bed.levelM = static_cast<double>(bed.number) * thick - sway;
    if (std::fabs(h - bed.levelM) > reachM) { return bed; }
    const double hard = hashToUnit(mix64(static_cast<uint64_t>(bed.number) * 0x9E3779B97F4A7C15ull ^ terrain.params().seed));
    const double broken = 0.5 + 0.7 * gradientNoise3(p * (1.0 / 130.0), seed + 3u) + 0.9 * gradientNoise3(p * (1.0 / 480.0), seed + 4u);
    bed.strength = smoothstep(0.22, 0.52, broken + 0.70 * (hard - 0.42));
    return bed;
}

} // namespace

const std::vector<FieldForm>& fieldForms(bool desert) {
    static const std::vector<FieldForm> kNordic = {
        {18.8, 5.47, 3.99, -0.15, FieldRock::Ledge, 15.0, {3.95, 4.55, 5.25, 5.25, 5.10}, {0.10, 0.10, 0.10, 0.15, 0.10}}, {15.6, 5.33, 5.88, -2.20, FieldRock::Ledge, 18.0, {5.15, 5.10, 5.10, 5.05, 5.10}, {-1.90, -0.90, -0.30, -0.45, -1.95}}, {13.3, 5.44, 3.74, -0.12, FieldRock::Ledge, 11.0, {3.10, 3.60, 3.95, 4.65, 4.90}, {0.10, 0.10, 0.10, 0.10, 0.10}},
        {2.47, 1.23, 1.23, -1.23, FieldRock::Outcrop},
        {2.98, 1.62, 1.0, -1.0, FieldRock::Block}, {5.00, 1.82, 1.2, -1.2, FieldRock::Block}, {2.92, 2.44, 1.0, -1.0, FieldRock::Block},
        {1.63, 0.93, 0.8, -0.8, FieldRock::Block}, {1.25, 0.69, 0.6, -0.6, FieldRock::Block}, {1.52, 1.17, 0.5, -0.5, FieldRock::Block}};
    static const std::vector<FieldForm> kDesert = {
        {20.5, 4.24, 4.97, -0.72, FieldRock::Ledge, 0.0, {3.15, 3.35, 3.60, 3.65, 3.55}, {-0.55, -0.50, -0.70, -0.50, -0.50}}, {22.6, 5.42, 2.85, -2.85, FieldRock::Ledge, 0.0, {4.55, 4.70, 4.55, 4.50, 4.50}, {-2.70, -2.30, -2.70, -2.60, -2.60}}, {22.1, 3.77, 5.46, -1.46, FieldRock::Ledge, 0.0, {3.20, 3.30, 3.40, 3.30, 3.20}, {-1.20, -1.20, -1.30, -1.40, -1.40}}, {14.8, 4.75, 3.90, -1.54, FieldRock::Ledge, 0.0, {3.75, 3.80, 4.05, 4.10, 4.00}, {-1.10, -1.10, -1.20, -1.30, -1.10}},
        {3.88, 1.71, 1.56, -1.56, FieldRock::Outcrop}, {3.11, 0.62, 1.07, -1.07, FieldRock::Outcrop},
        {1.45, 0.64, 0.4, -0.4, FieldRock::Block}, {1.28, 0.54, 0.4, -0.4, FieldRock::Block}};
    return desert ? kDesert : kNordic;
}

double fieldNodeEdgeM(FieldSize size) { return size == FieldSize::Great ? 512.0 : size == FieldSize::Middle ? 256.0 : 128.0; }

void scatterFieldRocks(const TerrainModel& terrain, const NodeId& node, FieldSize size, std::vector<CragPiece>& pieces) {
    if (!terrain.nature()) { return; }
    const double r = terrain.radiusM();
    const bool desert = terrain.params().terrainKind == EPlanetTerrainKind::Desert;
    const bool herds = desert && terrain.nature()->stoneHerds > 0.0;
    const std::vector<FieldForm>& forms = fieldForms(desert);
    int first[4] = {0, 0, 0, static_cast<int>(forms.size())}; // where each kind begins
    for (const FieldForm& f : forms) { first[1] += f.kind == FieldRock::Ledge; first[2] += f.kind != FieldRock::Block; }

    const NodeBounds box = nodeBounds(node);
    const int n = std::max(1, static_cast<int>(std::lround(nodeEdgeLengthM(node, r) / kPlotM)));
    const double cell = box.size / n, cellM = nodeEdgeLengthM(node, r) / n;
    const auto at = [&](double u, double v) { return faceUvToDirection(node.face, box.u0 + cell * u, box.v0 + cell * v); };
    // One ring more than the node, for the hollows.
    const int wide = n + 3;
    std::vector<double> corner(static_cast<size_t>(wide * wide));
    for (int j = 0; j < wide; ++j) { for (int i = 0; i < wide; ++i) { corner[static_cast<size_t>(j * wide + i)] = terrain.heightAt(at(i - 1, j - 1), 6.0); } }
    const auto high = [&](int i, int j) { return corner[static_cast<size_t>((j + 1) * wide + i + 1)]; };
    const double sizes[3][2] = {{4.0, 15.0}, {1.5, 4.0}, {0.55, 1.5}};
    const int kind = static_cast<int>(size);
    const double least = sizes[kind][0], greatest = sizes[kind][1];

    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < n; ++i) {
            const double a = high(i, j), b = high(i + 1, j), c = high(i, j + 1), d = high(i + 1, j + 1);
            const double du = 0.5 * (b + d - a - c), dv = 0.5 * (c + d - a - b);
            Plot plot;
            plot.h = 0.25 * (a + b + c + d);
            plot.tilt = std::sqrt(du * du + dv * dv) / cellM;
            if (plot.tilt > 1.35) { continue; } // (walls have rock of their own)
            const double around = 0.125 * (high(i - 1, j) + high(i - 1, j + 1) + high(i + 2, j) + high(i + 2, j + 1) + high(i, j - 1) + high(i + 1, j - 1) + high(i, j + 2) + high(i + 1, j + 2));
            plot.hollow = around - plot.h;
            uint64_t lots = mix64(packNodeId(node) ^ (static_cast<uint64_t>(j * 4096 + i) * 0x9E3779B97F4A7C15ull) ^ (terrain.params().seed + 0xF1E1Dull + static_cast<uint64_t>(kind)));
            const double luck = lot(lots);
            plot.up = at(i + lot(lots), j + lot(lots));
            const Vec3d p = plot.up * r;
            const uint32_t seed = static_cast<uint32_t>(terrain.params().seed) ^ 0xB0D1E5u;

            // What the ground asks for here, as rocks of this size a square.
            const double steep = smoothstep(0.30, 0.50, plot.tilt);
            const Bed bed = plot.tilt > 0.26 ? bedAt(terrain, plot.up, plot.h, 0.5 * cellM * plot.tilt + 1.0) : Bed{};
            const Bed above = plot.tilt > 0.20 ? bedAt(terrain, plot.up, plot.h + 11.0 * plot.tilt, 0.7 * cellM * plot.tilt + 3.0) : Bed{};
            const double herd = 0.5 + 0.9 * gradientNoise3(p * (1.0 / 95.0), seed) + 0.8 * gradientNoise3(p * (1.0 / 520.0), seed + 1u);
            const double gully = steep * smoothstep(0.35, 1.6, plot.hollow) * (1.0 - smoothstep(0.85, 1.1, plot.tilt));
            const double field = (1.0 - steep) * smoothstep(0.74, 1.02, herd);
            // Below a ledge they lie where it broke, a group here and there, and on no spur: what falls there rolls on.
            const double broke = smoothstep(0.52, 0.80, 0.5 + 1.1 * gradientNoise3(p * (1.0 / 34.0), seed + 21u) + 0.5 * gradientNoise3(p * (1.0 / 130.0), seed + 22u)) * smoothstep(-0.55, 0.05, plot.hollow) * above.strength;
            // A stony desert plain: what is left of a hard bed looks out of it in low broken rows, and stones lie about in groups,
            // each group from another outcrop, with clean pavement between them.
            double reef = 0.0, group = 0.0;
            if (desert && plot.tilt < 0.24) {
                const double open = 1.0 - smoothstep(0.14, 0.24, plot.tilt);
                const double line = std::fabs(gradientNoise3(p * (1.0 / 230.0), seed + 31u) + 0.22 * gradientNoise3(p * (1.0 / 52.0), seed + 32u));
                reef = open * (1.0 - smoothstep(0.022, 0.060, line)) * smoothstep(-0.06, 0.16, gradientNoise3(p * (1.0 / 760.0), seed + 33u) + 0.30 * gradientNoise3(p * (1.0 / 105.0), seed + 34u));
                group = open * smoothstep(0.62, 0.95, 0.5 + 0.95 * gradientNoise3(p * (1.0 / 33.0), seed + 35u) + 0.60 * gradientNoise3(p * (1.0 / 190.0), seed + 36u));
            }
            double heart = 0.0, plain = field;
            if (herds && plot.tilt < 0.24) {
                const double near = stoneHerdAt(p, static_cast<uint32_t>(terrain.params().seed)), open = 1.0 - smoothstep(0.14, 0.24, plot.tilt);
                group = open * smoothstep(0.62, 0.90, near);
                heart = open * smoothstep(0.80, 1.05, near);
                plain = 0.0;
            }
            const double many[3] = {0.12 * heart + 0.30 * broke + 0.05 * gully + 0.10 * plain + 0.10 * reef, 1.6 * heart + 2.0 * broke + 1.1 * gully + 0.6 * plain + 0.7 * group + 3.2 * reef,
                                    6.0 * broke + 4.5 * gully + 1.8 * plain + 6.5 * group + 4.5 * reef};
            const bool ledge = size == FieldSize::Great && bed.strength > 0.0;
            if (!ledge && luck >= many[kind] && many[kind] < 1.0) { continue; }

            // Only now the dear questions: the ground's own share of rock, water, and the older places.
            if (terrain.wildAt(plot.up) < 1.0) { continue; }
            const TerrainSample here = terrain.sampleAt(plot.up, 3.0);
            if (here.waterHeightM > here.heightM + 0.6) { continue; }
            const SurfaceColour ground = surfaceColourAt(terrain, plot.up, here, std::atan(plot.tilt) / kDeg, 6.0);
            const double stony = saturate(ground.rock + 0.8 * ground.stones), dune = ground.sand;
            Vec3d uphill = (at(i + 1.0, j + 0.5) - at(i, j + 0.5)) * du + (at(i + 0.5, j + 1.0) - at(i + 0.5, j)) * dv;
            uphill = uphill - plot.up * dot(uphill, plot.up);
            plot.uphill = length(uphill) > 1e-12 ? normalized(uphill) : normalized(cross(plot.up, std::fabs(plot.up.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0)));
            plot.side = cross(plot.up, plot.uphill);
            const auto off = [&](double up, double across) { return normalized(plot.up + (plot.uphill * up + plot.side * across) * (1.0 / r)); };

            if (ledge && (0.40 + 1.2 * stony) * (1.0 - dune) * smoothstep(0.0, 0.45, bed.strength) * smoothstep(0.24, 0.38, plot.tilt) > lot(lots)) {
                const FieldForm& f = forms[static_cast<size_t>(std::min(static_cast<int>(lot(lots) * first[1]), first[1] - 1))];
                // Neighbours in one bed are of one size, and high slopes carry the mightiest beds: that is what makes a band of them.
                const double mighty = saturate(0.5 + 1.3 * gradientNoise3(p * (1.0 / 330.0) + plot.up * (bed.levelM / 9.0), seed + 7u)) * smoothstep(0.34, 0.75, plot.tilt);
                double scale = (desert ? 0.42 + 0.25 * bed.strength + 0.45 * mighty : 0.85 + 0.45 * bed.strength + 1.25 * mighty) * lerpd(0.85, 1.2, lot(lots));
                const double turn = (lot(lots) - 0.5) * 0.30, tip = f.tipDeg * kDeg, share = lot(lots);
                // (Slabs side by side overlap by a third and no more.)
                if (share < cellM / (0.44 * f.widthM * scale)) {
                    const double back = (bed.levelM - here.heightM) / std::max(0.2, plot.tilt);
                    for (int fit = 0; fit < 4; ++fit, scale *= 0.72) {
                        const double cs = std::cos(tip), sn = std::sin(tip), W = f.widthM * scale;
                        // Its upper back edge lies in the slope, a hand under the ground; its foot has to end below it.
                        const double topBack = (f.backM * cs + f.heightM * sn) * scale, topM = (f.heightM * cs - f.backM * sn) * scale, foot = (f.frontM * cs) * scale, footM = -(f.frontM * sn) * scale;
                        const double t0 = clampd(back, -cellM, cellM);
                        double rooted = 1e9, before = 1e9, frontMost = 0.0;
                        for (int s = 0; s < 5; ++s) { // the whole rim under the ground behind it (out looks downhill: behind is up)
                            const double rimAt = (f.rimAtM[s] * cs + f.rimM[s] * sn) * scale, rim = (f.rimM[s] * cs - f.rimAtM[s] * sn) * scale;
                            rooted = std::min(rooted, terrain.heightAt(off(t0 - rimAt + 0.3, (0.21 * s - 0.42) * W), 2.0) - rim);
                        }
                        for (const double across : {-0.44, 0.0, 0.44}) {
                            const double low = terrain.heightAt(off(t0 - foot, across * W), 2.0);
                            before = std::min(before, low); frontMost += low / 3.0;
                        }
                        double base = rooted - 0.12 - 0.02 * topM;
                        const double stands = base + topM - frontMost;
                        base = std::min(base, before - 0.15 - std::max(0.0, footM));
                        if (stands < 1.0 || stands < 0.18 * topM || base + topM < frontMost + 0.8) { continue; }
                        if (terrain.heightAt(off(t0 - topBack + 3.0 + 0.5 * topM, 0.0), 2.0) < base + topM + 0.2) { break; } // (a crest: from beyond one would see it from behind)
                        CragPiece q;
                        const Vec3d upright = off(t0, 0.0);
                        Vec3d facing = plot.uphill * -std::cos(turn) + plot.side * std::sin(turn);
                        facing = normalized(facing - upright * dot(facing, upright));
                        q.position = upright * (r + base);
                        q.up = normalized(upright * cs + facing * sn);
                        q.out = normalized(facing * cs - upright * sn);
                        q.scale = scale;
                        q.form = static_cast<int>(&f - forms.data());
                        pieces.push_back(q);
                        break;
                    }
                }
            }

            const double wanted = many[kind] * lerpd(0.25, 1.25, stony) * (1.0 - 0.95 * dune) * (1.0 - 0.5 * ground.canopy);
            const int count = static_cast<int>(wanted) + (luck < wanted - std::floor(wanted) ? 1 : 0);
            for (int k = 0; k < count; ++k) {
                const bool row = reef > 0.35;
                const double strewn = row ? 0.45 * cellM : 1.15 * cellM;
                const double x = (lot(lots) - 0.5) * strewn, y = (lot(lots) - 0.5) * strewn, turned = lot(lots), yaw = row ? kPi + 0.8 * (turned - 0.5) : 2.0 * kPi * turned, pick = lot(lots), much = lot(lots), sink = lot(lots), lie = lot(lots);
                const Vec3d up = off(x, y);
                const double h = terrain.heightAt(up, 2.0);
                // Far more little ones than great ones, as a hillside breaks.
                const double wideM = least * std::pow((desert ? std::min(greatest, 7.0) : greatest) / least, much * much); // (the desert's scans are flat: larger ones look like discs)
                const bool knoll = row ? pick < 0.75 : plot.hollow < -0.15 && pick < 0.45;
                const int from = knoll ? first[1] : first[2], to = knoll ? first[2] : first[3];
                CragPiece q;
                q.form = std::min(from + static_cast<int>(lot(lots) * (to - from)), to - 1);
                const FieldForm& f = forms[static_cast<size_t>(q.form)];
                q.scale = wideM / f.widthM;
                const double half = 0.42 * wideM;
                double low = h, top = h;
                for (int s = 0; s < 4; ++s) {
                    const double g = terrain.heightAt(normalized(up + (plot.uphill * std::cos(0.5 * kPi * s) + plot.side * std::sin(0.5 * kPi * s)) * (half / r)), 1.5);
                    low = std::min(low, g); top = std::max(top, g);
                }
                const double tall = f.heightM * q.scale;
                if (top - low > 1.1 * tall) { continue; } // (nothing comes to rest here)
                // It lies on the slope as it fell, leaning with it; what is open below goes in up to its rim.
                const Vec3d slope = normalized(up + plot.uphill * -plot.tilt);
                q.up = normalized(up * (1.0 - 0.7 * (knoll ? 1.0 : lie)) + slope * (0.7 * (knoll ? 1.0 : lie)));
                q.out = plot.uphill * std::cos(yaw) + plot.side * std::sin(yaw);
                q.out = normalized(q.out - q.up * dot(q.out, q.up));
                q.position = up * (r + (knoll ? lerpd(h, low, 0.8) - 0.10 * tall : lerpd(h, low, 0.45) - (herds ? 0.20 + 0.34 * sink : 0.10 + 0.28 * sink) * tall)); // (the desert has had time to bury them)
                pieces.push_back(q);
            }
        }
    }
}

RockCover rockCoverAt(const TerrainModel& terrain, const Vec3d& unitDir) {
    constexpr double fine = 5.0; // (the ground around its foot, not the crumb under it)
    const TerrainSample s = terrain.sampleAt(unitDir, fine); const double slope = terrain.slopeDegAt(unitDir, 8.0);
    const SurfaceColour k = surfaceColourAt(terrain, unitDir, s, slope, fine); RockCover c;
    c.sand = saturate(k.sand);
    if (!terrain.params().living) { return c; }
    const Climate air = terrain.climateAt(unitDir, s.heightM);
    // Moss asks for damp, shade and a mild air, and it is not found where the ground beside it is bare: there it is too dry, too high or too steep.
    const double damp = smoothstep(0.46, 0.76, air.moisture) * smoothstep(-3.0, 4.0, air.temperatureC) * (1.0 - smoothstep(20.0, 27.0, air.temperatureC));
    const double green = std::max(smoothstep(0.25, 0.80, k.plants), 0.9 * k.canopy), bare = saturate(k.rock + k.stones + k.sand);
    c.moss = saturate(damp * green * (1.0 - 0.9 * smoothstep(0.35, 0.80, bare)) * lerpd(0.8, 1.25, k.canopy));
    c.snow = saturate(groundDetailAt(terrain, unitDir, s, std::min(slope, 14.0), 0.0, fine).snow); // (its own upper sides decide what stays on them)
    return c;
}

bool driftBehind(const TerrainModel& terrain, const CragPiece& rock, DriftPiece& out) {
    const double r = terrain.radiusM();
    const bool desert = terrain.params().terrainKind == EPlanetTerrainKind::Desert;
    const FieldForm& f = fieldForms(desert)[static_cast<size_t>(rock.form)];
    if (f.kind == FieldRock::Ledge) { return false; }
    const Vec3d up = normalized(rock.position);
    const double ground = terrain.heightAt(up, 1.5), stands = length(rock.position) - r - ground + 0.92 * f.heightM * rock.scale;
    if (stands < 0.35) { return false; }
    const Vec3d wind = prevailingWind(up, r, static_cast<uint32_t>(terrain.params().seed));
    const double across = std::fabs(dot(cross(up, wind), rock.out)), wide = rock.scale * lerpd(f.widthM, f.frontM - f.backM, across); // (as the wind sees it)
    uint64_t lots = mix64(static_cast<uint64_t>(std::llround(rock.position.x * 8.0)) * 0x9E3779B97F4A7C15ull ^ static_cast<uint64_t>(std::llround(rock.position.y * 8.0)));
    const double tail = std::min((2.6 + 1.8 * lot(lots)) * stands + 0.7 * wide, 16.0);
    // It bends over the ground it lies on as one straight piece: where that would leave it hanging, none is drawn.
    const Vec3d end = normalized(up + wind * (tail / r)), half = normalized(up + wind * (0.45 * tail / r));
    const double last = terrain.heightAt(end, 1.5), middle = terrain.heightAt(half, 1.5), fall = (last - ground) / tail;
    double tall = (desert ? 0.42 : 0.58) * stands * (0.85 + 0.3 * lot(lots));
    const double proud = middle - (ground + 0.45 * (last - ground));
    if (std::fabs(fall) > 0.45 || std::fabs(proud) > 0.55 * tall) { return false; }
    const TerrainSample lee = terrain.sampleAt(half, 3.0);
    if (lee.waterHeightM > lee.heightM - 0.2) { return false; }
    if (desert) {
        const double sand = surfaceColourAt(terrain, half, lee, std::atan(std::fabs(fall)) / kDeg, 2.0).sand;
        tall *= 0.40 + 0.60 * smoothstep(0.02, 0.35, sand);
    } else if (terrain.climateAt(half, lee.heightM).temperatureC > 9.0) { return false; } // (no snow stays here, whatever falls)
    const Vec3d left = cross(up, wind) * (0.4 * wide / r);
    const double lean = (terrain.heightAt(normalized(half + left), 1.5) - terrain.heightAt(normalized(half - left), 1.5)) / (0.8 * wide);
    if (std::fabs(lean) > 0.55) { return false; }
    out.up = normalized(up - wind * fall - cross(up, wind) * lean);
    out.along = normalized(wind - out.up * dot(wind, out.up));
    out.position = up * (r + ground + std::max(0.0, 0.8 * proud));
    out.lengthM = tail;
    out.widthM = 1.15 * wide;
    out.heightM = tall;
    return true;
}

} // namespace planet
