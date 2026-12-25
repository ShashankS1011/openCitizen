#include "PlanetCliff.h"

#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"
#include "PlanetPreview.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <memory>

namespace planet {
namespace {

double lotOf(uint64_t id, int from) { return static_cast<double>((id >> from) & 1023u) / 1023.0; }
uint64_t number(double k) { return static_cast<uint64_t>(static_cast<int64_t>(k)); }
double square(double x) { return x * x; }
#include "PlanetRockRelief.inl"

// The scan the wall is painted with, as relief: a crack that is painted is one, and a flake stands out. The place on the scan is found
// as country_ground.hlsl finds it (FCountry), at the scan's own size and at four and sixteen times that, as it is drawn close by, from
// some twenty and from some eighty metres. outward: level; slope: of the land. In metres outward, about nought on average.
class ScanRelief {
public:
    ScanRelief(double radiusM, int face) : face_(face), faceM_(radiusM * kPi * 0.5), tiles_(65536.0 * std::max(2.0, 2.0 * std::round(faceM_ / 65536.0 / 3.8))) {}
    double at(double u, double v, const Vec3d& up, const Vec3d& outward, double heightM, double slope, double finestM) const {
        const double step = 2.0e-5; Vec3d alongU = faceUvToDirection(face_, u + step, v) - up, alongV = faceUvToDirection(face_, u, v + step) - up;
        alongU = normalized(alongU - up * dot(alongU, up)); alongV = normalized(alongV - up * dot(alongV, up));
        const double lean = slope / std::sqrt(1.0 + slope * slope), sideU = std::fabs(dot(outward, alongU)) * lean, sideV = std::fabs(dot(outward, alongV)) * lean;
        const double wall = smoothstep(0.62, 0.80, std::max(sideU, sideV)), tileM = faceM_ / tiles_, x = (u + 1.0) * 0.5 * tiles_, y = (v + 1.0) * 0.5 * tiles_, rise = heightM / tileM;
        constexpr double tall[3] = {0.55, 2.00, 3.20}; double sum = 0.0, span = 2.0;
        for (int k = 0; k < 3; ++k, span *= 4.0) {
            const double texelM = span * tileM / kSide, coarser = std::log2(std::max(1.0, 0.7 * finestM / texelM)); if (coarser >= kMips - 1) { continue; }
            if (wall < 0.995) {
                const double a = x - 5.0 * span * std::floor(x / (5.0 * span)), b = y - 5.0 * span * std::floor(y / (5.0 * span));
                const double p = k == 0 ? a : k == 1 ? 0.2 * (3.0 * a + 4.0 * b) : 0.2 * (4.0 * a - 3.0 * b), q = k == 0 ? b : k == 1 ? 0.2 * (3.0 * b - 4.0 * a) : 0.2 * (4.0 * b + 3.0 * a);
                sum += (1.0 - wall) * tall[k] * read(p / span, q / span, coarser);
            }
            if (wall > 0.005) { sum += wall * tall[k] * read((sideV >= sideU ? x : y) / span, -rise / span, coarser); }
        }
        return sum;
    }
private:
    static constexpr int kSide = 64, kMips = 5;
    static const std::vector<float>* mips() {
        static const auto made = [] {
            std::array<std::vector<float>, kMips> all; double mean = 0.0; for (const unsigned char c : kRockRelief) { mean += c; } mean /= kSide * kSide;
            for (const unsigned char c : kRockRelief) { all[0].push_back(static_cast<float>((c - mean) / 255.0)); }
            for (int m = 1; m < kMips; ++m) { const int n = kSide >> m; const std::vector<float>& from = all[static_cast<size_t>(m - 1)];
                for (int j = 0; j < n; ++j) { for (int i = 0; i < n; ++i) { const size_t k = static_cast<size_t>(4 * j * n + 2 * i), below = k + static_cast<size_t>(2 * n); all[static_cast<size_t>(m)].push_back(0.25f * (from[k] + from[k + 1] + from[below] + from[below + 1])); } } }
            return all; }();
        return made.data();
    }
    static double read(double u, double v, double coarser) {
        const int whole = static_cast<int>(coarser); const double a = level(u, v, whole); return whole + 1 < kMips ? lerpd(a, level(u, v, whole + 1), coarser - whole) : a;
    }
    static double level(double u, double v, int m) {
        const std::vector<float>& h = mips()[m]; const int n = kSide >> m, mask = n - 1; const double x = (u - std::floor(u)) * n - 0.5 + n, y = (v - std::floor(v)) * n - 0.5 + n; const int i = static_cast<int>(x), j = static_cast<int>(y);
        const auto one = [&](int a, int b) { return static_cast<double>(h[static_cast<size_t>(((j + b) & mask) * n + ((i + a) & mask))]); };
        return lerpd(lerpd(one(0, 0), one(1, 0), x - i), lerpd(one(0, 1), one(1, 1), x - i), y - j);
    }
    int face_; double faceM_, tiles_;
};

double carries(double sizeM, double finestM) { return finestM <= 0.0 ? 1.0 : smoothstep(1.6, 3.2, sizeM / finestM); }

// Rock that breaks: flat faces about a span across, each leaning its own way, that meet in straight sharp edges. (Pits with flat sides about scattered
// points, the lowest of those round about: so it is whole everywhere. Beyond its own reach a pit rises steeply, or the edge of the search would show as a
// square cut.) About -0.4..0.4 of a span, the higher the rarer.
struct Pits { // the lots of a cell and those round it: its own first, the others are then soon ruled out
    double x = 0.5, y = 0.5, z = 0.5; uint32_t seed = 0; // (no cell's number: empty)
    struct One { double x, y, z, g, h, i, u, v, w, high; } at[27];
};
const Pits& pitsOf(double x0, double y0, double z0, uint32_t seed) {
    // (Corner after corner asks for the same few cells, and drawing the lots is nearly the whole work.)
    // (On the heap: 139 KB of a thread's own would be more than the whole stack the engine gives some of them.)
    static thread_local std::unique_ptr<Pits[]> kept;
    if (!kept) { kept = std::make_unique<Pits[]>(64); }
    Pits& p = kept[(static_cast<size_t>(static_cast<long long>(x0)) * 5u + static_cast<size_t>(static_cast<long long>(y0)) * 3u + static_cast<size_t>(static_cast<long long>(z0)) + seed * 7u) & 63u];
    if (p.x == x0 && p.y == y0 && p.z == z0 && p.seed == seed) { return p; }
    p.x = x0; p.y = y0; p.z = z0; p.seed = seed;
    for (int k = 0; k < 27; ++k) {
        const int m = (k + 13) % 27; const double x = x0 + m % 3 - 1, y = y0 + (m / 3) % 3 - 1, z = z0 + m / 9 - 1;
        const uint64_t id = mix64(number(x) * 0x9E3779B97F4A7C15ull ^ mix64(number(y) * 0xC2B2AE3D27D4EB4Full ^ mix64(number(z) + seed))), more = mix64(id);
        p.at[k] = {x + 0.12 + 0.76 * lotOf(id, 1), y + 0.12 + 0.76 * lotOf(id, 9), z + 0.12 + 0.76 * lotOf(id, 17), 0.9 * (lotOf(id, 25) - 0.5), 0.9 * (lotOf(id, 33) - 0.5), 0.9 * (lotOf(id, 41) - 0.5),
                   lotOf(more, 1) - 0.5, lotOf(more, 9) - 0.5, lotOf(more, 17) - 0.5, 0.45 * (lotOf(more, 25) - 0.5)};
    }
    return p;
}
double breaks(const Vec3d& p, double span, uint32_t seed) {
    const Vec3d q = p * (1.0 / span); double least = 1e9;
    for (const Pits::One& o : pitsOf(std::floor(q.x), std::floor(q.y), std::floor(q.z), seed).at) {
        const double a = q.x - o.x, b = q.y - o.y, c = q.z - o.z;
        double d = std::max(std::max(std::fabs(a + o.g * b - o.h * c), std::fabs(b - o.g * a + o.i * c)), std::max(std::fabs(c + o.h * a - o.i * b), 0.25)); d += 3.5 * std::max(d - 0.72, 0.0);
        least = std::min(least, 0.70 * d + o.u * a + o.v * b + o.w * c + o.high);
    }
    return clampd(least - 0.28, -0.5, 0.5);
}

// How far a broken face stands out at a place. Asked for where the rock really is, after its rows are drawn even: evened itself it would melt.
double brokenM(const Vec3d& place, double cellM, uint32_t seed) {
    double out = 0.0; // (Smaller ones a mesh of hand-wide cells cannot carry. Here a stretch is freshly broken, there one is worn.)
    for (const auto [span, much] : {std::array<double, 2>{26.0, 0.25}, {6.5, 0.60}, {2.4, 0.55}, {1.1, 0.30}}) {
        const double seen = carries(0.5 * span, cellM); if (seen <= 0.0) { continue; }
        const double fresh = smoothstep(-0.30, 0.12, gradientNoise3(place * (1.0 / (5.0 * span)), seed + 99u)); if (fresh <= 0.0) { continue; }
        out += seen * much * span * breaks(place, span, seed + 101u + static_cast<uint32_t>(span * 10.0)) * fresh;
    }
    return out;
}

void bend(const ScanRelief& scan, double u, double v, const Vec3d& up, const CliffAsk& ask, double share, double hard, double cellM, uint32_t seed, double& rise, double& swing) {
    rise = swing = 0.0;
    for (const auto [span, lifts, sways] : {std::array<double, 3>{7.5, 0.55, 0.45}, {2.6, 0.28, 0.28}, {1.0, 0.15, 0.15}, {0.45, 0.06, 0.07}}) {
        const double seen = carries(0.5 * span, cellM); if (seen <= 0.0) { continue; }
        const double soft = span > 5.0 ? 0.45 : 0.45 - 0.35 * hard; // (hard rock does not flow: it breaks)
        rise += seen * soft * lifts * gradientNoise3(ask.place * (1.0 / span), seed + 95u); swing += seen * soft * sways * gradientNoise3(ask.place * (1.0 / span), seed + 96u);
    }
    swing += (1.0 - 0.55 * hard) * scan.at(u, v, up, ask.outward, ask.heightM, ask.slope, cellM);
    rise *= share; swing *= share;
}

// One of a stack of unequal beds.
struct Bed {
    uint64_t id; double lo, hi; uint64_t below, above; // (lots of its two borders)
    double thick() const { return hi - lo; }
    double up(double z) const { return clampd((z - lo) / (hi - lo), 0.0, 1.0); }
};
Bed bedAt(double z, double mean, uint64_t seed) {
    const double x = z / mean;
    const auto lot = [&](double n) { return mix64(seed ^ (number(n) * 0x9E3779B97F4A7C15ull)); };
    const auto floorOf = [&](double n) { return n + 0.76 * (lotOf(lot(n), 9) - 0.5); };
    double n = std::floor(x), a = floorOf(n), b = floorOf(n + 1.0);
    if (x < a) { b = a; n -= 1.0; a = floorOf(n); }
    else if (x >= b) { a = b; n += 1.0; b = floorOf(n + 1.0); }
    return {mix64(seed ^ (number(n) * 0xC2B2AE3D27D4EB4Full)), a * mean, b * mean, lot(n), lot(n + 1.0)};
}

// Formations some beds thick: massive rock that stands as one upright wall, or a pack of thin beds, hard and soft in turn. Some break
// along their joints into blocks; more of them are worn round by the wind.
struct Strata { Bed formation, great; double massive, hard, next, colour, blocky, roof = 0.0, sill = 0.0; }; // (roof, sill: how hard the beds above and below are)
Strata bareStrataAt(double lie, const CliffStyle& style, uint32_t seed) {
    Strata s;
    s.formation = bedAt(lie, 3.4 * style.bedM, seed + 12u);
    s.massive = lotOf(s.formation.id, 6) > 0.50 ? 1.0 : 0.0;
    s.great = bedAt(lie, style.bedM * lerpd(0.48, 1.7, s.massive), s.formation.id ^ (seed + 11u));
    s.great.lo = std::max(s.great.lo, s.formation.lo); s.great.hi = std::min(s.great.hi, s.formation.hi);
    s.next = lotOf(s.great.id, 17);
    s.hard = std::max(s.massive, smoothstep(0.40, 0.58, lotOf(s.great.id, 3)));
    s.colour = lerpd(s.next, lotOf(s.formation.id, 30), 0.72);
    s.blocky = std::max(1.0 - style.wind, smoothstep(0.36, 0.52, lotOf(s.formation.id, 22)));
    return s;
}

Strata strataAt(double lie, const CliffStyle& style, uint32_t seed) {
    Strata s = bareStrataAt(lie, style, seed);
    s.roof = bareStrataAt(s.great.hi + 1e-3, style, seed).hard; s.sill = bareStrataAt(s.great.lo - 1e-3, style, seed).hard;
    return s;
}

CliffTouch touch(const CliffAsk& q, const Strata& s, const CliffStyle& style, uint32_t seed) {
    CliffTouch t;
    const double hard = s.hard, next = s.next, massive = s.massive, bedUp = s.great.up(q.lie), thick = s.great.thick(), lie = q.lie;
    const Vec3d up = normalized(q.place), upright = up * (length(q.place) - q.heightM); // (the same all the way up: whatever is made of it stands upright)
    // No two stretches of a canyon alike: here the beds stand out boldly and there hardly, here wind had its way and there frost.
    const double bold = 1.0 + 0.9 * gradientNoise3(upright * (1.0 / 640.0), seed + 71u), worn = clampd(0.75 + 1.1 * gradientNoise3(upright * (1.0 / 410.0), seed + 72u), 0.1, 1.3) * style.wind;
    const double blocky = clampd(s.blocky * (0.8 + 1.4 * gradientNoise3(upright * (1.0 / 530.0), seed + 73u + static_cast<uint32_t>(s.formation.id & 7u))), 0.0, 1.0), smooth = 1.0 - blocky;
    const Vec3d wind = normalized(Vec3d(0.61, -0.42, 0.67)); // (the side it blows on is worn rounder)
    const double windward = saturate(0.5 + 0.7 * dot(q.outward, wind)), rounded = saturate(smooth * worn * lerpd(0.55, 1.25, windward));
    t.hard = hard; t.bed = saturate(s.colour + 0.35 * gradientNoise3(upright * (1.0 / 5200.0), seed + 74u));
    // Hard beds stand out, soft ones are cut back beneath them.
    const double brow = 1.0 - std::pow(std::fabs(2.0 * bedUp - 1.0), lerpd(9.0, 3.6, rounded)), reach = style.reachM * bold;
    // A roof of rock breaks off when it reaches out farther than it is thick, and it breaks in one place before the next: so no overhang is
    // deeper than its beds allow, and none runs on unbroken.
    const double kept = lerpd(0.25, 1.0, smoothstep(-0.22, 0.24, gradientNoise3(upright * (1.0 / 13.0), seed + 25u + static_cast<uint32_t>(s.great.id & 15u)) + 0.5 * gradientNoise3(upright * (1.0 / 5.0), seed + 26u)));
    // In places the slot under a roof is shut altogether, in others sand has filled its floor, and pieces of the roof have come down.
    const uint32_t mine = static_cast<uint32_t>(s.great.id & 1023u); const double shut = smoothstep(0.02, 0.20, gradientNoise3(upright * (1.0 / 37.0), seed + 27u + mine) + 0.4 * gradientNoise3(upright * (1.0 / 11.0), seed + 28u));
    const double fell = smoothstep(0.10, 0.17, gradientNoise3(upright * (1.0 / 8.5), seed + 29u + mine) - 0.12 * smoothstep(0.0, 0.3, bedUp)), filled = smoothstep(-0.02, 0.22, gradientNoise3(upright * (1.0 / 21.0), seed + 30u + mine));
    double out = std::min(reach, 1.8) * lerpd(-0.55, 0.55, massive) * (1.0 - std::pow(std::fabs(2.0 * s.formation.up(lie) - 1.0), 5.0));
    // A soft bed is deepest under a hard one and comes out to meet what it rests on; where soft lies on soft no edge shows.
    const double even = 0.3, roofed = lerpd(even, std::max(even, std::min(reach * (0.75 + lerpd(0.4, 1.0, worn) * next), 0.55 * thick) * kept) * (1.0 - shut) * lerpd(1.0, 0.45, filled * smoothstep(0.9, 0.6, bedUp)), s.roof);
    out += lerpd(-lerpd(even * (1.0 - s.sill), roofed, smoothstep(0.0, 1.0, bedUp)), std::min(reach * (0.15 + 0.55 * next), 0.35 * thick) * brow * kept * (1.0 - 0.8 * shut) * lerpd(1.0, 0.45, massive), hard);
    out -= hard * (1.0 - s.sill) * fell * std::min(0.30 * thick, 2.6) * smoothstep(0.62, 0.50, bedUp);
    // The land leans; a hard bed stands upright on it and keeps a ledge on its back, a soft one lies as a slope of its own rubble.
    out += style.stand * lerpd(0.10, 1.0, hard) * std::min(lerpd(3.0, 8.0, smoothstep(0.7, 1.4, q.slope)), 0.5 * thick / std::max(q.slope, 0.7)) * (2.0 * bedUp - 1.0);
    // Its upper edge is worn off, its foot undercut.
    if (hard > 0.0) {
        const double off = std::min(3.6, 0.27 * thick) * lerpd(0.10, 1.0, rounded), over = saturate((bedUp - 0.62) / 0.38), under = saturate((0.22 - bedUp) / 0.22);
        out -= hard * (off * over * over + std::min(0.35 * reach + 0.3 * off, 0.30 * thick) * kept * (1.0 - shut) * under * under);
    }
    // How deep a bed is undercut and a soft one worn back comes and goes along the wall.
    out = lerpd(out, std::max(out, out * 0.35), smoothstep(0.05, 0.35, gradientNoise3(upright * (1.0 / 75.0), seed + 24u + static_cast<uint32_t>(s.great.id & 15u))));
    // On a flank that is hardly a wall no ledge runs far: it stands out for some metres, sinks into the slope, and another begins above it.
    if (const double gentle = 1.0 - smoothstep(0.95, 1.50, q.slope); gentle > 0.0) {
        const double there = smoothstep(-0.10, 0.22, gradientNoise3(upright * (1.0 / 9.0), seed + 97u + mine) + 0.4 * gradientNoise3(upright * (1.0 / 3.1), seed + 98u + mine));
        out *= lerpd(1.0, lerpd(0.12, 1.0, there), gentle);
    }
    // Along the bed the wall swings out into prows and back into bays; massive rock is fluted in places from top to bottom.
    if (const double seen = carries(14.0, q.acrossM); seen > 0.0) {
        const double fluted = massive * worn * smoothstep(0.02, 0.26, gradientNoise3(upright * (1.0 / 230.0), seed + 23u)), flute = gradientNoise3(upright * (1.0 / 11.0), seed + 22u);
        out += seen * (2.4 * gradientNoise3(upright * (1.0 / 47.0), seed + 21u) + 0.5 * flute - 2.6 * fluted * std::fabs(flute) + 0.7 * fluted);
    }
    // Joints stop at the borders of their bed and stand the wider apart the thicker it is. Most are closed. Some have opened into
    // notches, wider toward the top where corners broke off, and here and there a whole block is gone.
    const double wide = clampd(1.1 * thick, 2.0, 22.0) * lerpd(0.7, 1.5, lotOf(s.great.id, 27)), cut = style.blocks * hard * lerpd(0.50, 1.10, blocky), jointed = cut > 0.02 ? carries(wide * 0.4, q.acrossM) : 0.0;
    if (jointed > 0.0) {
        const FaceUv on = directionToFaceUv(up); const double metres = (length(q.place) - q.heightM) * 0.25 * kPi; // (planes of one u or one v stand upright everywhere)
        const double wander = 0.11 * wide * gradientNoise3(upright * (0.7 / wide) + up * (lie / (2.0 * wide)), seed + 31u), turn = 0.35 + 0.5 * lotOf(s.formation.id, 13);
        const double x = on.u * metres, y = on.v * metres, ways[2] = {x * std::cos(turn) + y * std::sin(turn), y * std::cos(turn + 0.2) - x * std::sin(turn + 0.2)};
        const double soft = std::max(0.32, 2.2 * q.acrossM); // (the step from slab to slab is drawn over more than two cells, or its edge stands up as a row of teeth where it runs across the grid)
        double push = 0.0, bevel = 0.0, notch = 0.0, gone = 0.0;
        for (int k = 0; k < 2; ++k) {
            const uint64_t row = s.great.id + static_cast<uint64_t>(k) * 7919u + static_cast<uint64_t>(on.face);
            const double at = ways[k] + wander; const Bed slab = bedAt(at, wide, row);
            const bool last = at - slab.lo > slab.hi - at; const double edge = last ? slab.hi - at : at - slab.lo; const uint64_t joint = last ? slab.above : slab.below;
            if (lotOf(joint, 31) < lerpd(0.45, 0.25, blocky)) { continue; } // (closed: the two slabs are one)
            const auto stands = [&](uint64_t id) { return lotOf(id, 5) - 0.5; }; const double here = stands(slab.id);
            const double there = edge < soft ? stands(bedAt(last ? slab.hi + 1e-3 : slab.lo - 1e-3, wide, row).id) : here;
            push += lerpd(0.5 * (here + there), here, smoothstep(0.0, 1.0, edge / soft));
            const double corner = std::min(0.30 * wide, 3.0) * lerpd(0.25, 1.0, lotOf(joint, 11)); bevel = std::max(bevel, square(saturate(1.0 - edge / corner)));
            if (lotOf(joint, 41) > 0.55) {
                // (Drawn wider than it is, or a coarse mesh would lose it; so it is that much less deep. At its full depth every hairline was a dark stroke
                // from two kilometres, a comb over the whole wall.)
                const double own = lerpd(0.25, 1.7, square(lotOf(joint, 21))) * (0.35 + 1.1 * bedUp), w = own + 1.5 * q.acrossM;
                notch = std::max(notch, (1.0 - smoothstep(0.35 * w, w, edge)) * lerpd(0.8, 2.6, lotOf(joint, 1)) * std::min(1.0, (own + 0.45) / w) * carries(2.4 * w, q.acrossM));
            }
            if (lotOf(slab.id, 45) > 0.88) { gone = std::max(gone, smoothstep(0.0, 1.6 * soft + 0.2, edge) * smoothstep(0.30, 0.42, bedUp + 0.10 * (here + 0.5))); }
        }
        out += jointed * cut * (std::min(4.0, 0.30 * wide) * push - 0.5 * std::min(2.2, 0.16 * wide) * bevel - notch - std::min(4.0, 0.30 * wide) * gone);
        t.hollow = std::max(t.hollow, saturate(0.5 * notch) * cut * jointed);
    }
    // Thin layers: some a hand deep, some none. In thick sandstone they lie aslant, as the dunes left them, set upon set.
    for (int i = 0; i < 2 && style.lamina > 0.0; ++i) {
        const double mean = (i ? 0.55 : 2.1) * std::pow(5.0, 0.8 * (lotOf(s.formation.id, 33 + 6 * i) - 0.5)), shown = carries(mean * 0.7, std::max(q.alongM, massive * 0.35 * q.acrossM)) * smoothstep(-0.25, 0.2, gradientNoise3(upright * (1.0 / 55.0) + up * (lie / 9.0), seed + 43u));
        if (shown <= 0.0) { continue; }
        double at = lie + 0.10 * mean * gradientNoise3(q.place * (1.0 / (6.0 * mean)), seed + 41u), much = lerpd(1.0, 0.65, hard); uint64_t row = s.great.id + 77u + static_cast<uint64_t>(i);
        if (massive > 0.0) {
            const Bed set = bedAt(lie + 1.1 * gradientNoise3(upright * (1.0 / 60.0), seed + 42u), 4.6, s.great.id + 5u); const double a = 6.283 * lotOf(set.id, 9), rise = set.up(lie);
            at += (0.16 + 0.34 * lotOf(set.id, 19)) * (0.25 + 0.75 * rise) * (dot(upright, Vec3d(std::cos(a), std::sin(a), 0.3)) - 640.0 * std::floor(dot(upright, Vec3d(std::cos(a), std::sin(a), 0.3)) / 640.0)); row = set.id; much *= 0.42;
        }
        const Bed thin = bedAt(at, mean, row); const double lot = lotOf(thin.id, 4) - 0.5, belly = 1.0 - std::pow(std::fabs(2.0 * thin.up(at) - 1.0), 4.0);
        out += style.lamina * (i ? 0.45 : 1.0) * shown * (lot * 1.5 * belly - 0.35 * (1.0 - belly)) * much;
    }
    // Wind works along the bedding: long shallow scoops everywhere, and in softer rock hollows with a sharp upper lip.
    if (const double fine = worn > 0.0 ? worn * carries(5.0, std::max(q.alongM, 0.5 * q.acrossM)) : 0.0; fine > 0.0) {
        const Vec3d drawn = upright * (1.0 / 15.0) + up * (lie / 2.6); // six times longer than high
        const double scoop = gradientNoise3(drawn, seed + 51u) + 0.45 * gradientNoise3(drawn * 2.3, seed + 52u);
        out -= fine * lerpd(0.45, 1.0, rounded) * smoothstep(0.02, 0.50, scoop);
        const double cave = smoothstep(0.15, 0.40, gradientNoise3(upright * (1.0 / 17.0) + up * (lie / 7.5), seed + 53u)) * lerpd(1.0, 0.75 * smooth, hard) * fine;
        out -= 3.4 * cave; t.hollow = std::max(t.hollow, saturate(cave));
    }
    // Between the beds and the grain: shells that have come off a smooth face, each with a thin bowed edge; runnels where water comes
    // down after rain; and here and there an alcove, wide and low, with a sharp brow.
    const double bareFace = lerpd(1.0, smooth, hard);
    if (const double seen = bareFace * carries(4.5, q.acrossM); seen > 0.0) {
        const double n = gradientNoise3(upright * (1.0 / 12.0) + up * (lie / 7.0), seed + 54u) + 0.35 * gradientNoise3(upright * (1.0 / 4.0) + up * (lie / 2.8), seed + 55u), sharp = 0.045 + 0.12 * q.acrossM; // (an edge finer than the mesh comes out as teeth)
        out -= seen * (0.26 * smoothstep(0.04 - sharp, 0.04 + sharp, n) + 0.42 * smoothstep(0.21 - sharp, 0.21 + sharp, n) + 0.20 * smoothstep(-0.20 - sharp, -0.20 + sharp, n));
    }
    if (const double seen = carries(2.2, q.acrossM); seen > 0.0) {
        const double where = smoothstep(0.06, 0.28, gradientNoise3(upright * (1.0 / 33.0), seed + 56u)), line = std::fabs(gradientNoise3(upright * (1.0 / 4.4), seed + 57u) + 0.25 * gradientNoise3(upright * (1.0 / 1.7) + up * (lie / 9.0), seed + 58u));
        out -= seen * where * 0.34 * (1.0 - smoothstep(0.0, 0.16, line)) * bareFace;
    }
    if (const double seen = bareFace * carries(9.0, q.acrossM); seen > 0.0) {
        const double n = gradientNoise3(upright * (1.0 / 34.0) + up * (lie / 13.0), seed + 59u) + 0.30 * gradientNoise3(upright * (1.0 / 11.0) + up * (lie / 5.0), seed + 63u), rare = 0.22 + 0.34 * smoothstep(0.24, -0.06, gradientNoise3(upright * (1.0 / 170.0) + up * (lie / 60.0), seed + 64u));
        const double a = seen * smoothstep(rare, rare + 0.12, n); out -= 3.0 * a * (0.4 + 0.6 * smoothstep(rare, rare + 0.22, n)); t.hollow = std::max(t.hollow, 0.8 * a);
    }
    if (const double a = carries(4.1, q.acrossM); a > 0.0) { out += 0.30 * a * gradientNoise3(q.place * (1.0 / 4.1), seed + 62u); }
    if (const double a = carries(0.9, q.acrossM); a > 0.0) { out += 0.09 * a * gradientNoise3(q.place * (1.0 / 0.9), seed + 61u); }
    // What fell lies against the foot, in cones below the chutes and as a low bank between them, at the slope loose stones keep. On
    // flanks too flat to shed it, it covers the beds in tongues, and slabs stand out between.
    // (Loose stones lie no steeper to the side than to the front: as wide as they are high, or they stand out of the wall as fins.)
    const double wideM = 6.4 * style.screeM, cones = 0.55 * gradientNoise3(upright * (1.0 / wideM), seed + 81u) + 0.45 * gradientNoise3(upright * (0.38 / wideM), seed + 82u);
    const double pile = style.screeM * std::max(0.10 + 0.10 * bold, 2.1 * cones + 0.12) + 0.5 * gradientNoise3(q.place * (1.0 / 5.0), seed + 83u), over = pile - q.footM;
    const double lean = smoothstep(-1.2, 0.8, over), ramp = std::max(0.0, over) * std::max(0.0, 1.45 - 1.0 / std::max(q.slope, 0.69)) * smoothstep(1.15, 2.1, q.slope); // (only against a wall: on a mere bank it slid out over the ground below as a plate)
    // A flank too gentle for a wall is a stair: each thin bed stands up a hand to a man's hip and leaves a tread on the one below. Joints
    // have cut it into slabs; some have slid out a little, some are gone, and their edges are knocked off.
    const double stair = (1.0 - smoothstep(0.95, 1.35, q.slope)) * smoothstep(-0.42, -0.12, gradientNoise3(upright * (1.0 / 19.0), seed + 88u)) * carries(0.42, q.alongM);
    if (stair > 0.0) {
        // (No lip is cut with a knife: it breaks along the grain, hand by hand, and in places a whole corner has crumbled.)
        const double nibble = 0.17 * carries(0.55, q.acrossM) * gradientNoise3(q.place * (1.0 / 1.15), seed + 93u) + 0.10 * carries(0.24, q.acrossM) * gradientNoise3(q.place * (1.0 / 0.47), seed + 94u);
        const double crumbled = smoothstep(0.02, 0.34, gradientNoise3(q.place * (1.0 / 2.3), seed + 99u) + 0.35 * gradientNoise3(q.place * (1.0 / 0.8), seed + 100u));
        const Bed step = bedAt(lie + 0.22 * gradientNoise3(q.place * (1.0 / 3.4), seed + 89u) + nibble, 0.92 * std::pow(5.0, lotOf(s.great.id, 37) - 0.5), s.great.id + 991u); // (from a hand to a man's height, bed by bed: equal steps look like brickwork)
        const double thin = step.thick(), rise = step.up(lie), wideSlab = clampd(2.1 * thin, 0.9, 4.0) * lerpd(0.7, 1.5, lotOf(step.id, 7)), seen = carries(0.45 * wideSlab, q.acrossM);
        double slid = 0.0, chipped = 0.0;
        if (seen > 0.0) {
            const FaceUv on = directionToFaceUv(up); const double metres = (length(q.place) - q.heightM) * 0.25 * kPi, turn = 0.35 + 0.5 * lotOf(s.formation.id, 13), x = on.u * metres, y = on.v * metres;
            const double ways[2] = {x * std::cos(turn) + y * std::sin(turn), y * std::cos(turn + 0.2) - x * std::sin(turn + 0.2)};
            for (int k = 0; k < 2; ++k) {
                const double at = ways[k] + 0.16 * wideSlab * gradientNoise3(q.place * (0.8 / wideSlab), seed + 90u + static_cast<uint32_t>(k));
                const Bed slab = bedAt(at, wideSlab, step.id + static_cast<uint64_t>(k) * 7919u); const double edge = std::min(at - slab.lo, slab.hi - at), whole = smoothstep(0.0, std::max(0.26, 2.2 * q.acrossM), edge);
                slid += whole * (0.55 * (lotOf(slab.id, 5) - 0.5) - (lotOf(slab.id, 45) > 0.80 ? 0.75 : 0.0)) * std::min(1.2, 1.3 * thin); chipped = std::max(chipped, 1.0 - smoothstep(0.02, 0.24, edge));
            }
        }
        const double tread = 0.98 * (rise - 0.5) * thin / std::max(q.slope, 0.55) + 0.11 * carries(0.6, q.acrossM) * gradientNoise3(upright * (1.0 / 0.62) + up * (lie / 1.4), seed + 92u);
        out = lerpd(out, 0.88 * out + tread + seen * (slid - 0.16 * chipped) - lerpd(0.12, 0.55, crumbled) * std::min(1.0, thin) * square(saturate((rise - lerpd(0.76, 0.35, crumbled)) / lerpd(0.24, 0.65, crumbled))) - 0.16 * square(saturate((0.20 - rise) / 0.20)), stair * (1.0 - 0.75 * lean));
        t.hollow = std::max(t.hollow, 0.55 * stair * std::max(seen * chipped * 0.6, smoothstep(0.24, 0.04, rise)));
    }
    const double flat = 1.0 - smoothstep(0.72, 1.05, q.slope), tongue = flat * smoothstep(0.16, 0.30, gradientNoise3(upright * (1.0 / 26.0) + up * (lie / 60.0), seed + 84u) + 0.25 * gradientNoise3(q.place * (1.0 / 6.0), seed + 85u) + 0.25 * (0.5 - hard));
    const double lumps = 0.35 * carries(1.6, q.acrossM) * gradientNoise3(q.place * (1.0 / 1.6), seed + 86u) + 0.5 * carries(4.0, q.acrossM) * gradientNoise3(q.place * (1.0 / 4.0), seed + 87u);
    out = lerpd(out, 0.35 + lumps, tongue);
    // (Blocks still stick out of it; but small stones fill the corner between bed and heap, so that the beds do not cut its edge into teeth.)
    const double heap = lerpd(out, ramp + lumps, lean), corner = std::max(0.0, 1.0 - std::fabs(heap - out) / 1.6);
    out = std::max(out, heap) + 0.4 * corner * corner * lean;
    t.rubble = std::max(tongue, lean * smoothstep(-0.6, 0.5, ramp + lumps - out + 0.5)); t.hollow *= 1.0 - t.rubble;
    t.outM = clampd(out, -10.0, 18.0);
    return t;
}

// Snow buries what is not too steep for it: there rock comes out only where the land stands up out of it.
double snowOnRock(const TerrainModel& terrain, const Vec3d& d, double grainM) { return saturate(groundDetailAt(terrain, d, terrain.sampleAt(d, grainM), 14.0, 0.0, grainM).snow); }
// How far rock may stand out or go back, by its distance from the rim (as a share of rimM).
double reachAt(double inside, double rimM) { return 0.5 * rimM * inside / std::max(1e-3, 1.0 - inside); }
double rockShows(const CliffStyle& style, double slope, double snow) { return smoothstep(style.from + 0.40 * snow, style.full + 0.60 * snow, slope); }

} // namespace

CliffStyle cliffStyleOf(const TerrainParams& world) {
    CliffStyle s;
    if (world.terrainKind != EPlanetTerrainKind::Desert) { // (tilted, close-jointed and wet: broken faces, few hollows)
        s.wind = 0.12; s.reachM = 1.0; s.bedM = 7.0; s.blocks = 1.5; s.lamina = 0.18; s.dip = 0.10; s.foldM = 400.0; s.stand = 0.6; s.from = 0.70; s.full = 1.15; s.screeM = 9.0;
    }
    return s;
}

double cliffLie(const Vec3d& place, double heightM, const CliffStyle& style, uint32_t seed) {
    // (Beds thicken and thin out over kilometres: the stack is stretched.)
    double fold = 0.0;
    if (style.foldM > 0.0) {
        // Folded like cloth pushed from one side: straight limbs that lean this way and then that, bent round at crest and trough. Some country was pushed hard, some lies nearly level.
        const Vec3d upright = normalized(place) * (length(place) - heightM), across = Vec3d(0.48, 0.62, 0.62);
        const double x = dot(upright, across) + 520.0 * gradientNoise3(upright * (1.0 / 2900.0), seed + 5u) + 1500.0 * gradientNoise3(upright * (1.0 / 13000.0), seed + 6u);
        const double pushed = 0.50 + 0.50 * smoothstep(-0.25, 0.20, gradientNoise3(upright * (1.0 / 21000.0), seed + 7u));
        fold = style.foldM * pushed * 0.5 * std::asin(0.94 * std::sin(x * (2.0 * kPi / 2300.0)));
    }
    return heightM * (1.0 + 0.10 * gradientNoise3(place * (1.0 / 9000.0), seed + 4u)) + fold + style.dip * 900.0 * gradientNoise3(place * (1.0 / 4200.0), seed + 1u) + 3.0 * gradientNoise3(place * (1.0 / 420.0), seed + 3u)
           + 1.6 * gradientNoise3(place * (1.0 / 150.0), seed + 2u);
}

CliffBed cliffBedAt(double lie, const CliffStyle& style, uint32_t seed) {
    const Strata s = bareStrataAt(lie, style, seed);
    return {s.great.lo, s.great.hi, s.hard, s.massive, s.great.id};
}
double cliffBedToneAt(const Vec3d& place, double heightM, const CliffStyle& style, uint32_t seed) {
    const Vec3d upright = normalized(place) * (length(place) - heightM);
    return saturate(bareStrataAt(cliffLie(place, heightM, style, seed), style, seed).colour + 0.35 * gradientNoise3(upright * (1.0 / 5200.0), seed + 74u));
}

uint32_t cliffSeed(const TerrainParams& world) { return static_cast<uint32_t>(world.seed) + 31000u; }

CliffTouch cliffTouch(const CliffAsk& ask, const CliffStyle& style, uint32_t seed) { return touch(ask, strataAt(ask.lie, style, seed), style, seed); }

void buildCliffSkin(const TerrainModel& terrain, const NodeId& node, const ChunkMesh& drawn, CliffSkin& out, std::vector<float>* pushedFrom) {
    out = CliffSkin();
    const double r = terrain.radiusM(), width = nodeEdgeLengthM(node, r);
    if (!terrain.nature() || terrain.nature()->rockWalls <= 0.0 || width > 4200.0 || drawn.surfaceVertexCount < 4) { return; }
    const CliffStyle style = cliffStyleOf(terrain.params());
    const int per = static_cast<int>(std::lround(std::sqrt(static_cast<double>(drawn.surfaceVertexCount)))), cellsDrawn = per - 1;
    {   // (Most patches have nothing steep: told from the heights that are there already.)
        double most = 0.0;
        for (int j = 0; j < per; ++j) { for (int i = 0; i < per; ++i) {
            const size_t k = static_cast<size_t>(j * per + i);
            if (i) { most = std::max(most, std::fabs(static_cast<double>(drawn.heights[k] - drawn.heights[k - 1]))); }
            if (j) { most = std::max(most, std::fabs(static_cast<double>(drawn.heights[k] - drawn.heights[k - static_cast<size_t>(per)]))); }
        } }
        if (most < 0.66 * style.from * width / cellsDrawn) { return; }
    }
    const uint32_t seed = static_cast<uint32_t>(terrain.params().seed) + 31000u;
    const NodeBounds b = nodeBounds(node);
    // The land once more, evenly and past the border, then finer by a smooth curve through it.
    const int land = width > 140.0 ? 64 : 32, finer = width > 140.0 ? 2 : width > 25.0 ? 3 : 4, cells = land * finer;
    const double landM = width / land, cellM = width / cells, facingM = std::max(1.6, landM);
    // (The rock keeps its forms for some metres inside its rim: how far, in cells, and how far past the border that has to be known.)
    // Its first strip, as wide as a cell of the drawn land, is the land itself: there the land beneath is still whole, and what is seen
    // where the two meet is the fine mesh's edge and not the land's.
    const double drawnM = width / cellsDrawn, rimM = std::max(3.0, 2.5 * cellM), knownM = rimM + drawnM; const int seen = 2 + static_cast<int>(std::ceil(knownM / cellM));
    const int reach = static_cast<int>(std::ceil(facingM / cellM)), pad = reach + seen + 1, padLand = pad / finer + 3, wideLand = land + 2 * padLand + 1, wide = cells + 2 * pad + 1;
    const double wave = chunkMinWavelengthM(node, r, land);
    std::vector<double> h(static_cast<size_t>(wideLand * wideLand));
    for (int j = 0; j < wideLand; ++j) { for (int i = 0; i < wideLand; ++i) {
        h[static_cast<size_t>(j * wideLand + i)] = terrain.heightAt(faceUvToDirection(node.face, b.u0 + b.size * (i - padLand) / land, b.v0 + b.size * (j - padLand) / land), wave);
    } }
    // A gorge's wall is sharper than these samples lie apart. Where it runs aslant over them, single points made a flight of steps and the smooth
    // curve through them an organ pipe out of each. So where it is that steep a sample is the mean over its cell, then of its neighbours.
    std::vector<double> steepest(h.size(), 0.0);
    for (int j = 1; j + 1 < wideLand; ++j) { for (int i = 1; i + 1 < wideLand; ++i) {
        const size_t k = static_cast<size_t>(j * wideLand + i), row = static_cast<size_t>(wideLand); double most = 0.0;
        for (const size_t q : {k - 1, k + 1, k - row, k + row}) { most = std::max(most, std::fabs(h[q] - h[k])); }
        steepest[k] = smoothstep(1.2, 2.2, most / landM);
    } }
    std::vector<double> mean = h;
    for (size_t k = 0; k < h.size(); ++k) {
        if (steepest[k] <= 0.0) { continue; }
        const double i = static_cast<double>(k % static_cast<size_t>(wideLand)) - padLand, j = static_cast<double>(k / static_cast<size_t>(wideLand)) - padLand; double sum = 0.0;
        for (const double y : {-0.375, -0.125, 0.125, 0.375}) { for (const double x : {-0.375, -0.125, 0.125, 0.375}) {
            sum += terrain.heightAt(faceUvToDirection(node.face, b.u0 + b.size * (i + x) / land, b.v0 + b.size * (j + y) / land), wave); } }
        mean[k] = sum / 16.0;
    }
    for (int j = 1; j + 1 < wideLand; ++j) { for (int i = 1; i + 1 < wideLand; ++i) {
        const size_t k = static_cast<size_t>(j * wideLand + i), row = static_cast<size_t>(wideLand); double near = steepest[k]; for (const size_t q : {k - 1, k + 1, k - row, k + row}) { near = std::max(near, steepest[q]); }
        if (near <= 0.0) { continue; }
        const double soft = (4.0 * mean[k] + 2.0 * (mean[k - 1] + mean[k + 1] + mean[k - row] + mean[k + row]) + mean[k - row - 1] + mean[k - row + 1] + mean[k + row - 1] + mean[k + row + 1]) / 16.0;
        h[k] = lerpd(mean[k], soft, near);
    } }
    struct Corner { Vec3d up; double h, lie, share, slope, foot, form, inside; Vec3d outward; };
    std::vector<Corner> at(static_cast<size_t>(wide * wide));
    const auto cornerAt = [&](int i, int j) -> Corner& { return at[static_cast<size_t>((j + pad) * wide + i + pad)]; };
    const auto weights = [](double a, double* w) { w[0] = 0.5 * a * (-1 + a * (2 - a)); w[1] = 0.5 * (2 + a * a * (3 * a - 5)); w[2] = 0.5 * a * (1 + a * (4 - 3 * a)); w[3] = 0.5 * a * a * (a - 1); };
    std::vector<double> rows(static_cast<size_t>(wide * wideLand)); // (first along u, then along v)
    for (int j = 0; j < wideLand; ++j) { for (int i = -pad; i <= cells + pad; ++i) {
        const double x = static_cast<double>(i) / finer + padLand; const int k = static_cast<int>(std::floor(x)); double w[4]; weights(x - k, w);
        const double* line = &h[static_cast<size_t>(j * wideLand + k - 1)];
        rows[static_cast<size_t>(j * wide + i + pad)] = line[0] * w[0] + line[1] * w[1] + line[2] * w[2] + line[3] * w[3];
    } }
    for (int j = -pad; j <= cells + pad; ++j) {
        const double y = static_cast<double>(j) / finer + padLand; const int k = static_cast<int>(std::floor(y)); double w[4]; weights(y - k, w);
        for (int i = -pad; i <= cells + pad; ++i) {
            Corner& c = cornerAt(i, j); c.up = faceUvToDirection(node.face, b.u0 + b.size * i / cells, b.v0 + b.size * j / cells); c.h = 0.0;
            for (int q = 0; q < 4; ++q) { c.h += w[q] * rows[static_cast<size_t>((k - 1 + q) * wide + i + pad)]; }
        }
    }
    bool any = false;
    for (int j = -seen; j <= cells + seen; ++j) { for (int i = -seen; i <= cells + seen; ++i) {
        Corner& c = cornerAt(i, j);
        const auto point = [&](int x, int y) { const Corner& q = cornerAt(x, y); return q.up * (r + q.h) - c.up * r; };
        Vec3d n = cross(point(i + reach, j) - point(i - reach, j), point(i, j + reach) - point(i, j - reach)); if (dot(n, c.up) < 0.0) { n = n * -1.0; }
        const double rise = dot(n, c.up); const Vec3d side = n - c.up * rise; const double flat = length(side);
        c.slope = flat / std::max(rise, 1e-9); c.outward = flat > 1e-9 ? side * (1.0 / flat) : Vec3d(0, 0, 0);
        c.share = smoothstep(style.from, style.full, c.slope); any = any || c.share > 0.0;
    } }
    if (!any) { return; }
    // What changes slowly: how high over the foot of the wall, where deep sand lies (its slopes are its own), and how near a settlement.
    const int slow = width > 140.0 ? 16 : 6;
    std::vector<double> foots(static_cast<size_t>((slow + 3) * (slow + 3))), bares(foots.size()), snows(foots.size(), 0.0);
    const bool cold = terrain.params().living && terrain.params().terrainKind != EPlanetTerrainKind::Desert;
    for (int j = -1; j <= slow + 1; ++j) { for (int i = -1; i <= slow + 1; ++i) {
        const Vec3d d = faceUvToDirection(node.face, b.u0 + b.size * i / slow, b.v0 + b.size * j / slow); const Vec3d east = normalized(cross(std::fabs(d.z) < 0.99 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), d)), north = cross(d, east);
        const double grain = std::max(8.0, wave), here = terrain.heightAt(d, grain); double low = here;
        for (int k = 0; k < 6; ++k) { const double a = k * kPi / 3.0; low = std::min(low, terrain.heightAt(normalized(d + (east * std::cos(a) + north * std::sin(a)) * (32.0 / r)), grain)); }
        const size_t k = static_cast<size_t>((j + 1) * (slow + 3) + i + 1); const double wild = terrain.wildAt(d);
        foots[k] = here - low; bares[k] = wild <= 0.0 ? 0.0 : wild * (1.0 - smoothstep(4.0, 14.0, terrain.natureAt(d, 0.0).sandM));
        if (cold && bares[k] > 0.0) { snows[k] = snowOnRock(terrain, d, grain); }
    } }
    any = false;
    for (int j = -seen; j <= cells + seen; ++j) { for (int i = -seen; i <= cells + seen; ++i) {
        const double x = clampd(static_cast<double>(i) * slow / cells + 1.0, 0.0, slow + 2.0 - 1e-6), y = clampd(static_cast<double>(j) * slow / cells + 1.0, 0.0, slow + 2.0 - 1e-6); const int p = static_cast<int>(x), q = static_cast<int>(y);
        const auto read = [&](const std::vector<double>& of) { const double* v = &of[static_cast<size_t>(q * (slow + 3) + p)]; return lerpd(lerpd(v[0], v[1], x - p), lerpd(v[slow + 3], v[slow + 4], x - p), y - q); };
        Corner& c = cornerAt(i, j); if (cold) { c.share = rockShows(style, c.slope, read(snows)); }
        c.share *= read(bares); c.foot = read(foots); any = any || c.share > 0.0;
    } }
    if (!any) { return; }
    // Every bed stands out by a measure of its own. Where they still did so at the very rim, one lay over the land and the next under it, and
    // the rock ended in a row of teeth. So the forms begin inside: nothing at the rim, all of it some metres of wall farther on.
    for (Corner& c : at) { c.form = 0.0; }
    for (int j = -seen; j <= cells + seen; ++j) { for (int i = -seen; i <= cells + seen; ++i) { Corner& c = cornerAt(i, j); c.form = c.share <= 0.02 ? 0.0 : knownM; } }
    for (int turn = 0; turn < 4; ++turn) {
        const int way = turn & 1 ? -1 : 1, first = way > 0 ? -seen : cells + seen;
        for (int b2 = 0; b2 <= cells + 2 * seen; ++b2) { for (int a2 = 0; a2 <= cells + 2 * seen; ++a2) {
            const int i = first + way * a2, j = first + way * b2; Corner& c = cornerAt(i, j); if (c.form <= 0.0) { continue; }
            const double step = cellM * std::sqrt(1.0 + square(std::min(c.slope, 3.0)));
            for (const auto& [x, y, far] : {std::array<double, 3>{-1.0, 0.0, 1.0}, {0.0, -1.0, 1.0}, {-1.0, -1.0, 1.4142}, {1.0, -1.0, 1.4142}}) {
                const int I = i + way * static_cast<int>(x), J = j + way * static_cast<int>(y); if (I < -seen || J < -seen || I > cells + seen || J > cells + seen) { continue; }
                c.form = std::min(c.form, cornerAt(I, J).form + step * far);
            }
        } }
    }
    for (Corner& c : at) { c.inside = clampd((c.form - drawnM) / rimM, 0.0, 1.0); c.form = smoothstep(0.12, 1.0, c.inside) * c.share; }
    // Which cells: all that touch steep ground, and those beside it as far as a triangle of the sunken land can reach.
    // (Known four cells past the border: the rows are drawn straight through their neighbours, twice, and both patches must come to the same.)
    constexpr int over = 4;
    const int ratio = (cells + cellsDrawn - 1) / cellsDrawn, ring = 1 + 2 * ratio;
    std::vector<uint8_t> takes(static_cast<size_t>(wide * wide), 0);
    double lowest = 1e18, highest = -1e18;
    for (int j = -over; j < cells + over; ++j) { for (int i = -over; i < cells + over; ++i) {
        bool near = false;
        for (int y = std::max(-over, j - ring); y <= std::min(cells + over, j + 1 + ring) && !near; ++y) { for (int x = std::max(-over, i - ring); x <= std::min(cells + over, i + 1 + ring) && !near; ++x) { near = cornerAt(x, y).share > 0.0; } }
        takes[static_cast<size_t>((j + pad) * wide + i + pad)] = near;
    } }
    const auto taken = [&](int i, int j) { return i >= -over && j >= -over && i < cells + over && j < cells + over && takes[static_cast<size_t>((j + pad) * wide + i + pad)]; };
    const auto used = [&](int i, int j) { return taken(i, j) || taken(i - 1, j) || taken(i, j - 1) || taken(i - 1, j - 1); };
    for (int j = -over; j <= cells + over; ++j) { for (int i = -over; i <= cells + over; ++i) {
        if (!used(i, j)) { continue; }
        Corner& c = cornerAt(i, j); c.lie = cliffLie(c.up * (r + c.h), c.h, style, seed); lowest = std::min(lowest, c.lie); highest = std::max(highest, c.lie);
    } }
    // The layers: each bed cut into whole ones, so that a ledge lies along a row of the mesh and never across it.
    const double alongM = clampd(0.8 * cellM, 0.10, 4.0);
    struct Layer { double lo, hi; Strata s; };
    std::vector<Layer> layers;
    for (double z = lowest; z <= highest + 1e-6; ) {
        const Strata s = strataAt(z + 1e-6, style, seed); const int many = std::max(s.hard > 0.5 ? 2 : 1, static_cast<int>(std::lround(s.great.thick() / alongM)));
        for (int k = 0; k < many; ++k) { layers.push_back({lerpd(s.great.lo, s.great.hi, static_cast<double>(k) / many), lerpd(s.great.lo, s.great.hi, static_cast<double>(k + 1) / many), s}); }
        z = std::max(z + 1e-3, s.great.hi);
    }
    const auto layerOf = [&](double lie) { size_t a = 0, e = layers.size(); while (e - a > 1) { const size_t m = (a + e) / 2; (layers[m].lo <= lie ? a : e) = m; } return static_cast<int>(a); };
    const ScanRelief scan(r, node.face);
    struct Column { int first = 0, many = 0; uint32_t base = 0; };
    std::vector<Column> columns(static_cast<size_t>(wide * wide));
    const auto columnAt = [&](int i, int j) -> Column& { return columns[static_cast<size_t>((j + pad) * wide + i + pad)]; };
    std::vector<Vec3d> moved, open; // where each corner went, and which way is out
    std::vector<double> stood, steep, breaking; // how far out it stands, how steep the land is there, and how much the rock breaks
    std::vector<Vec3d> tucked; // what it goes back under the neighbour's border
    for (int j = -over; j < cells + over; ++j) { for (int i = -over; i < cells + over; ++i) {
        if (!taken(i, j)) { continue; }
        const Corner* q[4] = {&cornerAt(i, j), &cornerAt(i + 1, j), &cornerAt(i + 1, j + 1), &cornerAt(i, j + 1)}; constexpr double qx[4] = {0, 1, 1, 0}, qy[4] = {0, 0, 1, 1};
        double lo = 1e18, hi = -1e18; for (const Corner* c : q) { lo = std::min(lo, c->lie); hi = std::max(hi, c->lie); }
        Column& column = columnAt(i, j); column.first = layerOf(lo); column.many = layerOf(hi) - column.first + 1; column.base = static_cast<uint32_t>(moved.size());
        for (int k = column.first; k < column.first + column.many; ++k) {
            const Layer& layer = layers[static_cast<size_t>(k)];
            double x = 0, y = 0, z = 0; int many = 0;
            for (int e = 0; e < 4; ++e) {
                const int f = (e + 1) & 3; const Corner &c = *q[e], &d = *q[f];
                if (c.lie >= layer.lo && c.lie < layer.hi) { x += qx[e]; y += qy[e]; z += c.lie; ++many; }
                for (const double plane : {layer.lo, layer.hi}) {
                    if ((c.lie < plane) == (d.lie < plane)) { continue; }
                    const double t = (plane - c.lie) / (d.lie - c.lie); x += lerpd(qx[e], qx[f], t); y += lerpd(qy[e], qy[f], t); z += plane; ++many;
                }
            }
            if (many) { x /= many; y /= many; z /= many; } else { x = y = 0.5; z = 0.5 * (layer.lo + layer.hi); }
            // A row of corners runs along its bed at one height. (Each at a height of its own, the lip of a ledge came out as teeth.) So a
            // point goes to the middle of its layer along the fall of its cell, and is asked for as what it is there.
            const auto mixed = [&](double X, double Y, auto get) {
                X = clampd(X, -over, cells + over - 0.001); Y = clampd(Y, -over, cells + over - 0.001); const int I = static_cast<int>(std::floor(X)), J = static_cast<int>(std::floor(Y)); const double a = X - I, e = Y - J;
                return (get(cornerAt(I, J)) * (1 - a) + get(cornerAt(I + 1, J)) * a) * (1 - e) + (get(cornerAt(I, J + 1)) * (1 - a) + get(cornerAt(I + 1, J + 1)) * a) * e; };
            const auto shareOf = [](const Corner& c) { return c.share; }; const auto formOf = [](const Corner& c) { return c.form; }; const auto slopeOf = [](const Corner& c) { return c.slope; };
            const double warp = mixed(i + x, j + y, [](const Corner& c) { return c.lie - c.h; }), middle = 0.5 * (layer.lo + layer.hi);
            const double du = (q[1]->lie - q[0]->lie) * (1 - y) + (q[2]->lie - q[3]->lie) * y, dv = (q[3]->lie - q[0]->lie) * (1 - x) + (q[2]->lie - q[1]->lie) * x, fall2 = std::max(du * du + dv * dv, 0.2 * cellM * cellM);
            const double level = smoothstep(0.04, 0.30, mixed(i + x, j + y, formOf)) * smoothstep(0.45, 0.65, mixed(i + x, j + y, slopeOf)), up1 = (middle - z) * level, X = i + x + du * up1 / fall2, Y = j + y + dv * up1 / fall2;
            const auto wayUp = [](const Corner& c) { return c.up; }; const Vec3d up = normalized(mixed(X, Y, wayUp)); const double height = z - warp + up1, share = mixed(X, Y, shareOf), form = mixed(X, Y, formOf);
            CliffAsk ask; ask.outward = mixed(X, Y, [](const Corner& c) { return c.outward; }); const double sure = length(ask.outward); if (sure > 1e-6) { ask.outward = ask.outward * (1.0 / sure); }
            ask.slope = mixed(X, Y, slopeOf); ask.footM = mixed(X, Y, [](const Corner& c) { return c.foot; }); ask.acrossM = cellM; ask.alongM = layer.hi - layer.lo;
            ask.place = up * (r + height); ask.heightM = height; ask.lie = lerpd(clampd(z, layer.lo, layer.hi), middle, level);
            CliffTouch t; t.bed = layer.s.colour; t.hard = layer.s.hard;
            if (form > 0.0) { t = touch(ask, layer.s, style, seed); }
            // (At the rim it dips under the land, so that rock comes out of the ground and no seam shows. On a sharp nose, where the wall
            // faces two ways at once, it goes neither way.)
            // So the line where rock and land meet is one the fine mesh draws, softly: the land beneath gives way only behind it.
            // (Measured across the slope: straight up, nothing of it was left on a steep one, and land and rock showed through each other by turns.)
            const double tuck = std::sqrt(1.0 + square(std::min(ask.slope, 4.0))) * (0.06 + 0.10 * cellM) * (1.0 - (1.0 + 0.9 * (1.0 - form)) * smoothstep(0.0, 0.22, share));
            // (The last cells lie past the border, under the neighbour's own: where the two are of another fineness their ledges differ.)
            const double under = i < -1 || j < -1 || i > cells || j > cells ? 0.22 * cellM : 0.0;
            double rise = 0.0, swing = 0.0;
            if (form > 0.0) { bend(scan, b.u0 + b.size * X / cells, b.v0 + b.size * Y / cells, up, ask, form * (1.0 - 0.7 * t.rubble), t.hard, cellM, seed, rise, swing); }
            // (Nor does it stand out by more than about half as far as it is from its rim: a row pushed out by metres ended in a spike.)
            // On a gentle flank no row reaches out far at all, or it hangs over the ground below as a plate.
            const double inside = mixed(X, Y, [](const Corner& c) { return c.inside; }), most = reachAt(inside, rimM), gentle = lerpd(1.1, 18.0, smoothstep(0.95, 1.6, ask.slope)), wants = form * clampd(t.outM, -gentle, gentle);
            const double push = wants * most / std::max(1e-9, most + std::fabs(wants));
            // (What fell comes to rest: the toe of a cone goes down to the ground it has reached, or it hangs over it.)
            double down = 0.0;
            if (t.rubble > 0.0 && push > 0.05) {
                const Vec3d there = normalized(up * (r + height) + ask.outward * push); const double left = height + rise - terrain.heightAt(there, wave);
                down = t.rubble * std::max(0.0, left + 0.10) * (1.0 - smoothstep(0.25, 1.1, left));
            }
            breaking.push_back(form * (1.0 - 0.8 * t.rubble) * (0.6 + 0.4 * t.hard) * smoothstep(0.35, 0.9, ask.slope) * smoothstep(0.2, 0.7, sure) * smoothstep(0.2, 1.8, most)); // (a softer bed is still stone; at the rim, where land and rock lie a hand apart, a break would let one through the other)
            steep.push_back(smoothstep(0.9, 1.8, ask.slope)); stood.push_back(push); open.push_back(ask.outward); moved.push_back(ask.place + ask.outward * ((push + swing) * smoothstep(0.2, 0.7, sure)) + up * (rise - down - tuck) - drawn.origin); tucked.push_back(ask.outward * under + up * (0.5 * under));
            for (const double m : {t.hard, t.hollow * form, t.bed, t.rubble}) { out.marks.push_back(static_cast<float>(m)); }
            out.heights.push_back(static_cast<float>(height)); out.shares.push_back(static_cast<float>(share));
            out.uvs.push_back(static_cast<float>(X / cells)); out.uvs.push_back(static_cast<float>(Y / cells));
        }
    } }
    // No single thin row juts out beyond both its neighbours: seen from the side that is a knife's blade, at a corner of the wall a thorn.
    for (const Column& column : columns) { for (int k = 1; k + 1 < column.many; ++k) {
        const size_t v = column.base + static_cast<size_t>(k); const Layer& layer = layers[static_cast<size_t>(column.first + k)]; const double most = std::max(stood[v - 1], stood[v + 1]) + 1.4 * (layer.hi - layer.lo);
        if (stood[v] > most) { moved[v] = moved[v] - open[v] * (stood[v] - most); }
    } }
    const auto vertex = [&](int i, int j, int k, uint32_t& v) { if (!taken(i, j)) { return false; } const Column& c = columnAt(i, j); if (k < c.first || k >= c.first + c.many) { return false; } v = c.base + static_cast<uint32_t>(k - c.first); return true; };
    // Where a wall runs aslant over the grid the points of one row lie now in this cell, now in the next, and each ledge had an edge like a
    // breadknife's. Every row is drawn once more through the middle of its neighbours. (On open rock, where a row is as wide as it is long, less.)
    for (int turn = 0; turn < 2; ++turn) {
        const std::vector<Vec3d> was = moved;
        for (int j = -over; j < cells + over; ++j) { for (int i = -over; i < cells + over; ++i) {
            if (!taken(i, j)) { continue; }
            const Column& c = columnAt(i, j);
            for (int k = c.first; k < c.first + c.many; ++k) {
                const size_t v = c.base + static_cast<size_t>(k - c.first); if (out.shares[v] <= 0.0f) { continue; }
                Vec3d sum(0, 0, 0); int many = 0; uint32_t w = 0;
                for (const auto& [x, y] : {std::array<int, 2>{-1, 0}, {1, 0}, {0, -1}, {0, 1}}) { if (vertex(i + x, j + y, k, w)) { sum = sum + was[w]; ++many; } }
                if (many < 2) { continue; }
                moved[v] = was[v] + (sum * (1.0 / many) - was[v]) * (many == 2 ? 0.5 : lerpd(0.25, 0.6, steep[v]));
            }
        } }
    }
    for (size_t k = 0; k < moved.size(); ++k) { moved[k] = moved[k] - tucked[k] + (breaking[k] > 0.01 ? open[k] * (breaking[k] * brokenM(drawn.origin + moved[k], cellM, seed)) : Vec3d(0, 0, 0)); }
    std::vector<Vec3d> normals(moved.size(), Vec3d(0, 0, 0));
    // (Which way a face looks follows from where the rock is, never from its shape: a face drawn together to a line has none.)
    const bool mirrored = dot(cross(cornerAt(cells, 0).up - cornerAt(0, 0).up, cornerAt(0, cells).up - cornerAt(0, 0).up), cornerAt(0, 0).up) < 0.0;
    const auto quad = [&](const int (&c)[4][3], bool turn, bool draw) {
        uint32_t v[4]; for (int k = 0; k < 4; ++k) { if (!vertex(c[k][0], c[k][1], c[k][2], v[k])) { return; } }
        if (turn != mirrored) { std::swap(v[1], v[3]); }
        const bool other = length(moved[v[0]] - moved[v[2]]) > length(moved[v[1]] - moved[v[3]]); // (the shorter of the two folds)
        const uint32_t t[2][3] = {{v[0], v[1], other ? v[3] : v[2]}, {other ? v[1] : v[0], v[2], v[3]}};
        for (const auto& one : t) {
            // (By their size: by their angle the slivers where rock is folded had as much say as the wall, and speckled it.)
            const Vec3d n = cross(moved[one[1]] - moved[one[0]], moved[one[2]] - moved[one[0]]); for (const uint32_t k : one) { normals[k] = normals[k] + n; }
            if (draw) { out.indices.insert(out.indices.end(), {one[0], one[1], one[2]}); }
        }
    };
    for (int j = 1 - over; j < cells + over; ++j) { for (int i = 1 - over; i < cells + over; ++i) {
        if (!used(i, j)) { continue; }
        const Corner& c = cornerAt(i, j); const bool inside = std::min(i, j) >= -1 && std::max(i, j) <= cells + 1; // (one cell past the border too: see above; those beyond count for the light only)
        const int k = layerOf(c.lie);
        quad({{i - 1, j - 1, k}, {i, j - 1, k}, {i, j, k}, {i - 1, j, k}}, false, inside);
        const auto along = [&](const Corner& d, bool alongU) {
            const int a = layerOf(std::min(c.lie, d.lie)), e = layerOf(std::max(c.lie, d.lie));
            const bool higher = d.lie > c.lie;
            for (int p = a + 1; p <= e; ++p) {
                if (alongU) { quad({{i, j - 1, p - 1}, {i, j, p - 1}, {i, j, p}, {i, j - 1, p}}, higher, inside); }
                else { quad({{i - 1, j, p - 1}, {i, j, p - 1}, {i, j, p}, {i - 1, j, p}}, !higher, inside); }
            }
        };
        if (used(i + 1, j)) { along(cornerAt(i + 1, j), true); }
        if (used(i, j + 1)) { along(cornerAt(i, j + 1), false); }
    } }
    if (out.indices.empty()) { out = CliffSkin(); return; }
    // At the foot of a wall wide floor and narrow wall meet, and corner by corner now the one, now the other had the say in the light: a row of
    // light and dark teeth on rock that is quite even. So along its row a corner looks where its neighbours look, if these two agree with each
    // other and not with it. (Where they do not agree there is an edge, and an edge stays sharp: but not on a mesh so coarse that a ledge is one
    // cell wide, there every edge is a row of ticks.)
    // On an even slope the corners of one row that belong to the cells above and below it come to lie on each other, one carrying the strip above, the other
    // the strip below. Each looked its own way, and every row was a facet: bands of light over smooth rock. Corners that touch look the same way. (Where a
    // ledge has a tread they lie apart, and its edge stays.)
    {
        const std::vector<Vec3d> was = normals;
        for (int j = 1 - over; j < cells + over - 1; ++j) { for (int i = 1 - over; i < cells + over - 1; ++i) {
            if (!taken(i, j)) { continue; }
            const Column& c = columnAt(i, j);
            for (int k = c.first; k < c.first + c.many; ++k) {
                const size_t v = c.base + static_cast<size_t>(k - c.first); uint32_t w = 0;
                for (int y = -1; y <= 1; ++y) { for (int x = -1; x <= 1; ++x) {
                    if ((x || y) && vertex(i + x, j + y, k, w)) { normals[v] = normals[v] + was[w] * (1.0 - smoothstep(0.12, 0.40, length(moved[v] - moved[w]) / cellM)); }
                } }
            }
        } }
    }
    const double evened = smoothstep(0.80, 1.50, cellM);
    for (Vec3d& n : normals) { const double size = length(n); if (size > 0.0) { n = n * (1.0 / size); } }
    for (int turn = 0; turn < (evened > 0.0 ? 3 : 2); ++turn) {
        const std::vector<Vec3d> was = normals;
        for (int j = 1 - over; j < cells + over - 1; ++j) { for (int i = 1 - over; i < cells + over - 1; ++i) {
            if (!taken(i, j)) { continue; }
            const Column& c = columnAt(i, j);
            for (int k = c.first; k < c.first + c.many; ++k) {
                const size_t v = c.base + static_cast<size_t>(k - c.first); uint32_t near[8]; int many = 0;
                for (const auto& [x, y] : {std::array<int, 2>{-1, 0}, {1, 0}, {0, -1}, {0, 1}}) { if (vertex(i + x, j + y, k, near[many])) { ++many; } }
                Vec3d row(0, 0, 0); for (int q = 0; q < many; ++q) { row = row + was[near[q]]; } const Vec3d along = many > 1 ? was[v] + (row * (1.0 / many) - was[v]) * (0.55 * evened) : was[v];
                for (const int up1 : {-1, 1}) { if (vertex(i, j, k + up1, near[many])) { ++many; } }
                if (many < 3) { normals[v] = along; continue; }
                Vec3d sum(0, 0, 0); for (int q = 0; q < many; ++q) { sum = sum + was[near[q]]; } sum = sum * (1.0 / many);
                double spread = 0.0; for (int q = 0; q < many; ++q) { spread += length(was[near[q]] - sum) / many; }
                normals[v] = along + (sum - along) * ((1.0 - evened) * smoothstep(0.7, 1.5, length(was[v] - sum) / (spread + 0.05)));
            }
        } }
    }
    // Where the neighbour is of another fineness its rock stands a little before or behind: behind the open edge hangs a strip that shows
    // rock, not the sunken land, in the gap.
    // (Where the rock is folded over itself a face looks against its neighbours and would show its back: it is drawn from both sides.)
    const size_t whole = out.indices.size();
    for (size_t k = 0; k < whole; k += 3) {
        const uint32_t a = out.indices[k], b2 = out.indices[k + 1], c = out.indices[k + 2];
        const Vec3d n = cross(moved[b2] - moved[a], moved[c] - moved[a]);
        if (dot(n, normals[a] + normals[b2] + normals[c]) < 0.0 && length(n) > 0.02 * cellM * cellM) { out.indices.insert(out.indices.end(), {a, c, b2}); }
    }
    std::vector<std::pair<uint64_t, uint32_t>> edges; // (each edge, lower corner first, and where it starts)
    const auto rim = [&](uint32_t v) { const float a = out.uvs[2 * v], e = out.uvs[2 * v + 1], in = 0.2f / static_cast<float>(cells); return a < in || e < in || a > 1.0f - in || e > 1.0f - in; };
    for (size_t k = 0; k < whole; ++k) {
        const uint32_t a = out.indices[k], e = out.indices[k % 3 == 2 ? k - 2 : k + 1];
        if (rim(a) && rim(e)) { edges.push_back({(static_cast<uint64_t>(std::min(a, e)) << 32) | std::max(a, e), static_cast<uint32_t>(k)}); }
    }
    std::sort(edges.begin(), edges.end());
    std::vector<uint32_t> behind(moved.size(), 0u); const double deep = 0.8 + 1.6 * cellM;
    for (size_t k = 0; k < edges.size(); ) {
        size_t e = k; while (e < edges.size() && edges[e].first == edges[k].first) { ++e; }
        if (e == k + 1) {
            const uint32_t at0 = edges[k].second, v[2] = {out.indices[at0], out.indices[at0 % 3 == 2 ? at0 - 2 : at0 + 1]}; uint32_t b2[2];
            for (int q = 0; q < 2; ++q) {
                if (!behind[v[q]]) {
                    behind[v[q]] = static_cast<uint32_t>(moved.size()); moved.push_back(moved[v[q]] - (open[v[q]] + normalized(drawn.origin) * 0.4) * deep); normals.push_back(Vec3d(normals[v[q]]));
                    for (int m = 0; m < 4; ++m) { out.marks.push_back(out.marks[4 * v[q] + m]); } for (int m = 0; m < 2; ++m) { out.uvs.push_back(out.uvs[2 * v[q] + m]); } out.heights.push_back(out.heights[v[q]]); out.shares.push_back(out.shares[v[q]]);
                }
                b2[q] = behind[v[q]];
            }
            out.indices.insert(out.indices.end(), {v[1], v[0], b2[0], v[1], b2[0], b2[1], v[0], v[1], b2[0], b2[0], v[1], b2[1]}); // (seen from either side)
        }
        k = e;
    }
    if (pushedFrom) { *pushedFrom = out.uvs; }
    // The place on the patch is where the rock is now, not where it was pushed out from: or a ledge would show one point of the
    // ground's picture along its whole depth, drawn out into stripes.
    for (size_t k = 0; k < moved.size(); ++k) {
        const FaceUv onFace = directionToFaceUv(normalized(drawn.origin + moved[k]));
        if (onFace.face != static_cast<int>(node.face)) { continue; }
        out.uvs[2 * k] = static_cast<float>((onFace.u - b.u0) / b.size); out.uvs[2 * k + 1] = static_cast<float>((onFace.v - b.v0) / b.size);
    }
    out.positions.reserve(moved.size()); out.normals.reserve(moved.size());
    for (size_t k = 0; k < moved.size(); ++k) { out.positions.push_back(toFloat(moved[k])); out.normals.push_back(toFloat(length(normals[k]) > 0.0 ? normalized(normals[k]) : normalized(drawn.origin))); }
    // The land under it goes down out of its way, by more than the deepest hollow.
    out.sinkM.assign(drawn.surfaceVertexCount, 0.0f);
    for (int j = 0; j < per; ++j) { for (int i = 0; i < per; ++i) {
        const int x = static_cast<int>(std::lround(static_cast<double>(i) * cells / cellsDrawn)), y = static_cast<int>(std::lround(static_cast<double>(j) * cells / cellsDrawn)); double most = 0.0;
        // (No deeper than the rock can go back there, and by what is so at this very corner: asked for its neighbours' sake the land fell
        // away beside the rim cell by cell, a black saw.)
        const Corner& c = cornerAt(x, y); most = c.share * std::min(11.0 + cellM, 2.2 * reachAt(c.inside, rimM) + 1.6 * c.form) * std::sqrt(1.0 + square(std::min(c.slope, 12.0)));
        out.sinkM[static_cast<size_t>(j * per + i)] = static_cast<float>(most);
    } }
    out.hangs.assign(drawn.surfaceIndexCount / 3, 0);
    for (size_t k = 0; k < out.hangs.size(); ++k) {
        const uint32_t v[3] = {drawn.indices[3 * k], drawn.indices[3 * k + 1], drawn.indices[3 * k + 2]}; const float a = out.sinkM[v[0]], b2 = out.sinkM[v[1]], c = out.sinkM[v[2]];
        const float least = std::min({a, b2, c}), most = std::max({a, b2, c}); if (most < 1.0f || least > 0.88f * most) { continue; }
        // (On gentler ground nothing is hollowed out so far, and there the coarse land may stand over the skin: a slit would open between them.)
        double slope = 0.0;
        for (const uint32_t one : v) { // (and a little round each corner: one board left standing among those taken away is a spike)
            const int i = static_cast<int>(std::lround(static_cast<double>(static_cast<int>(one) % per) * cells / cellsDrawn)), j = static_cast<int>(std::lround(static_cast<double>(static_cast<int>(one) / per) * cells / cellsDrawn));
            for (const auto& [x, y] : {std::array<int, 2>{0, 0}, {ratio, 0}, {-ratio, 0}, {0, ratio}, {0, -ratio}}) { slope = std::max(slope, cornerAt(std::clamp(i + x, -seen, cells + seen), std::clamp(j + y, -seen, cells + seen)).slope); }
        }
        out.hangs[k] = slope > 1.35;
    }
}

bool cliffSpotAt(const TerrainModel& terrain, const Vec3d& unitDir, CliffSpot& out) {
    if (!terrain.nature() || terrain.nature()->rockWalls <= 0.0) { return false; }
    // (As the finest patches have it.)
    const double r = terrain.radiusM(), apart = 1.6, wave = 1.2; const CliffStyle style = cliffStyleOf(terrain.params()); const uint32_t seed = static_cast<uint32_t>(terrain.params().seed) + 31000u;
    const Vec3d east = normalized(cross(std::fabs(unitDir.z) < 0.99 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), unitDir)), north = cross(unitDir, east);
    const auto high = [&](double e, double n, double fine) { return terrain.heightAt(normalized(unitDir + (east * e + north * n) * (1.0 / r)), fine); };
    const double du = (high(apart, 0, wave) - high(-apart, 0, wave)) / (2.0 * apart), dv = (high(0, apart, wave) - high(0, -apart, wave)) / (2.0 * apart), h = terrain.heightAt(unitDir, wave);
    out = CliffSpot(); out.slope = std::sqrt(du * du + dv * dv); out.share = smoothstep(style.from, style.full, out.slope); if (out.share <= 0.0) { return false; }
    if (terrain.params().living && terrain.params().terrainKind != EPlanetTerrainKind::Desert) { out.share = rockShows(style, out.slope, snowOnRock(terrain, unitDir, 8.0)); if (out.share <= 0.0) { return false; } }
    const double wild = terrain.wildAt(unitDir); if (wild <= 0.0) { return false; }
    out.share *= wild * (1.0 - smoothstep(4.0, 14.0, terrain.natureAt(unitDir, 0.0).sandM)); if (out.share <= 0.0) { return false; }
    const double here = terrain.heightAt(unitDir, 8.0); double low = here; for (int k = 0; k < 6; ++k) { const double a = k * kPi / 3.0; low = std::min(low, high(32.0 * std::cos(a), 32.0 * std::sin(a), 8.0)); }
    out.footM = here - low; out.outward = (east * du + north * dv) * (-1.0 / out.slope);
    CliffAsk ask; ask.place = unitDir * (r + h); ask.outward = out.outward; ask.heightM = h; ask.slope = out.slope; ask.footM = out.footM; ask.acrossM = 0.2; ask.alongM = 0.2; ask.lie = cliffLie(ask.place, h, style, seed);
    out.touch = cliffTouch(ask, style, seed); const FaceUv on = directionToFaceUv(unitDir); double rise = 0.0, swing = 0.0;
    bend(ScanRelief(r, on.face), on.u, on.v, unitDir, ask, out.share * (1.0 - 0.7 * out.touch.rubble), out.touch.hard, 0.2, seed, rise, swing);
    swing += out.share * (1.0 - 0.8 * out.touch.rubble) * (0.6 + 0.4 * out.touch.hard) * smoothstep(0.35, 0.9, out.slope) * brokenM(ask.place, 0.2, seed);
    out.position = ask.place + out.outward * (out.share * out.touch.outM + swing) + unitDir * rise;
    return true;
}

} // namespace planet
