#include "PlanetCreeks.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <vector>

#include "PlanetNoise.h"

namespace planet {
namespace {

struct Spot { double x = 0.0, y = 0.0; };
struct Reach { Spot a, b; double wideA = 1.0, wideB = 1.0; int step = 0, next = -1; }; // from a down to b; next: the piece it runs on into

constexpr double kFiner[CreekTree::kSteps] = {1.0, 2.6, 6.6, 16.0}; // how many times closer the points of each step lie
constexpr int kBins = 14;

double chance(uint32_t seed, int face, int step, int x, int y, int what) {
    uint64_t h = (uint64_t(uint32_t(x)) * 0x9E3779B97F4A7C15ull) ^ (uint64_t(uint32_t(y)) * 0xC2B2AE3D27D4EB4Full) ^ (uint64_t(seed) << 17)
                 ^ (uint64_t(face * 64 + step * 8 + what) * 0x165667B19E3779F9ull);
    h ^= h >> 29; h *= 0xBF58476D1CE4E5B9ull; h ^= h >> 32; h *= 0x94D049BB133111EBull; h ^= h >> 31;
    return double(h >> 11) * (1.0 / 9007199254740992.0);
}

// Nearest place on a piece: distance, and how far along it lies.
double offPiece(const Reach& p, double x, double y, double& along) {
    const double dx = p.b.x - p.a.x, dy = p.b.y - p.a.y, l = dx * dx + dy * dy;
    along = l > 0.0 ? clampd(((x - p.a.x) * dx + (y - p.a.y) * dy) / l, 0.0, 1.0) : 0.0;
    const double ex = p.a.x + dx * along - x, ey = p.a.y + dy * along - y;
    return std::sqrt(ex * ex + ey * ey);
}

} // namespace

struct CreekTree::Block {
    uint64_t serial = 0;
    int face = -1, x = 0, y = 0, steps = 0;
    std::vector<Reach> pieces;
    std::vector<uint16_t> bins[kBins * kBins];
};

CreekTree::CreekTree(double radiusM, uint32_t seed, double spacingM, std::function<double(const Vec3d&)> level)
    : SpacingM(spacingM), ScaleM(radiusM * kPi / 4.0), Seed(seed), Level(std::move(level)) {
    static std::atomic<uint64_t> count{0};
    Serial = ++count;
}

double CreekTree::halfWidthM(int step) const {
    constexpr double share[kSteps] = {0.024, 0.0095, 0.0042, 0.0020};
    return share[step] * SpacingM;
}

void CreekTree::build(Block& block) const {
    block.pieces.clear();
    for (auto& bin : block.bins) { bin.clear(); }
    std::vector<Reach> all;
    const auto point = [&](int step, int x, int y) {
        const double cell = SpacingM / kFiner[step];
        return Spot{(x + 0.14 + 0.72 * chance(Seed, block.face, step, x, y, 0)) * cell, (y + 0.14 + 0.72 * chance(Seed, block.face, step, x, y, 1)) * cell};
    };
    // A bent line from a down to b in a few pieces.
    const auto run = [&](Spot a, Spot b, int step, int pieces, double sway, double wideA, double wideB, int next) {
        const double dx = b.x - a.x, dy = b.y - a.y;
        const Spot c{0.5 * (a.x + b.x) - dy * sway, 0.5 * (a.y + b.y) + dx * sway};
        Spot from = a;
        for (int i = 1; i <= pieces; ++i) {
            const double t = double(i) / pieces, s = 1.0 - t;
            const Spot to{s * s * a.x + 2.0 * s * t * c.x + t * t * b.x, s * s * a.y + 2.0 * s * t * c.y + t * t * b.y};
            all.push_back({from, to, lerpd(wideA, wideB, t - 1.0 / pieces), lerpd(wideA, wideB, t), step, i < pieces ? int(all.size()) + 1 : next});
            from = to;
        }
    };
    // The great ones: every point to the lowest of its eight neighbours, if that lies lower. A pit in a flat would draw them in from all sides, a star: it runs
    // over to the lowest within two rows of it, and where nothing there is lower either and it does not lie under the sea, none run to it at all.
    constexpr int kReach = 4, kMore = 6, kSide = 2 * (kReach + kMore) + 1;
    Spot at[kSide * kSide];
    double high[kSide * kSide];
    int first[kSide * kSide], runs[kSide * kSide];
    for (int j = 0; j < kSide; ++j) {
        for (int i = 0; i < kSide; ++i) {
            const int k = j * kSide + i;
            at[k] = point(0, block.x + i - kReach - kMore, block.y + j - kReach - kMore);
            high[k] = Level(faceUvToDirection(block.face, at[k].x / ScaleM, at[k].y / ScaleM));
            first[k] = runs[k] = -1;
        }
    }
    for (int j = 2; j + 2 < kSide; ++j) {
        for (int i = 2; i + 2 < kSide; ++i) {
            const int k = j * kSide + i;
            for (int far = 1; far <= 2 && runs[k] < 0; ++far) {
                int low = k;
                for (int b = -far; b <= far; ++b) { for (int a = -far; a <= far; ++a) { if (const int q = k + b * kSide + a; high[q] < high[low]) { low = q; } } }
                if (low != k) { runs[k] = low; }
            }
        }
    }
    std::vector<std::pair<int, int>> joins; // (last piece of a line, the point it ends at)
    for (int j = kMore; j + kMore < kSide; ++j) {
        for (int i = kMore; i + kMore < kSide; ++i) {
            const int k = j * kSide + i, low = runs[k];
            if (low < 0) { continue; }
            const int on = runs[low];
            if (on < 0 && high[low] > -1.6) { continue; }
            // (No more than three meet in one place, or it is a star again: the nearest.)
            const auto off = [&](int q) { return std::hypot(at[q].x - at[low].x, at[q].y - at[low].y); };
            int nearer = 0; const double own = off(k);
            for (int b = -2; b <= 2; ++b) { for (int a = -2; a <= 2; ++a) { const int q = low + b * kSide + a; nearer += q != k && runs[q] == low && off(q) < own; } }
            if (nearer >= 3) { continue; }
            double sway = 0.44 * (chance(Seed, block.face, 0, block.x + i - kReach - kMore, block.y + j - kReach - kMore, 2) - 0.5);
            if (on >= 0) {
                // It comes in along the way the other goes on, as water does, not square to it.
                const double dx = at[low].x - at[k].x, dy = at[low].y - at[k].y, ox = at[on].x - at[low].x, oy = at[on].y - at[low].y;
                sway = clampd(0.55 * (dx * oy - dy * ox) / std::max(1.0, std::hypot(dx, dy) * std::hypot(ox, oy)), -0.42, 0.42) * -1.0 + 0.4 * sway;
            }
            first[k] = int(all.size());
            run(at[k], at[low], 0, 6, sway, 0.55, 1.0, -1);
            joins.push_back({int(all.size()) - 1, low});
        }
    }
    for (const auto& [piece, to] : joins) { all[size_t(piece)].next = first[to]; }
    // Each finer step joins what is there already. (How far out points are still needed shrinks with every step, as their way to it does.)
    constexpr double kOut[kSteps] = {0.0, 1.5, 0.75, 0.30};
    constexpr int kPieces[kSteps] = {6, 4, 3, 2};
    for (int step = 1; step < block.steps; ++step) {
        const double cell = SpacingM / kFiner[step];
        const int x0 = int(std::floor((block.x - kOut[step]) * kFiner[step])), x1 = int(std::floor((block.x + 1.0 + kOut[step]) * kFiner[step]));
        const int y0 = int(std::floor((block.y - kOut[step]) * kFiner[step])), y1 = int(std::floor((block.y + 1.0 + kOut[step]) * kFiner[step]));
        const size_t known = all.size();
        for (int y = y0; y <= y1; ++y) {
            for (int x = x0; x <= x1; ++x) {
                const Spot p = point(step, x, y);
                double best = 1.0e30, along = 0.0;
                size_t hit = known;
                for (size_t k = 0; k < known; ++k) {
                    const Reach& q = all[k];
                    if (std::min(q.a.x, q.b.x) > p.x + best || std::max(q.a.x, q.b.x) < p.x - best || std::min(q.a.y, q.b.y) > p.y + best || std::max(q.a.y, q.b.y) < p.y - best) { continue; }
                    double t;
                    if (const double d = offPiece(q, p.x, p.y, t); d < best) { best = d; along = t; hit = k; }
                }
                if (hit == known || best < 0.22 * cell || best > 1.7 * SpacingM / kFiner[step - 1]) { continue; }
                // Slanting downstream: some way on along the channel it joins.
                double left = 0.55 * best;
                for (int n = 0; n < 12; ++n) {
                    const Reach& q = all[hit];
                    const double l = std::hypot(q.b.x - q.a.x, q.b.y - q.a.y), rest = (1.0 - along) * l;
                    if (left <= rest || q.next < 0) { along = l > 0.0 ? std::min(1.0, along + left / l) : 1.0; break; }
                    left -= rest; hit = size_t(q.next); along = 0.0;
                }
                const Reach q = all[hit];
                const Spot mouth{lerpd(q.a.x, q.b.x, along), lerpd(q.a.y, q.b.y, along)};
                run(p, mouth, step, kPieces[step], 0.5 * (chance(Seed, block.face, step, x, y, 2) - 0.5), 0.30, 1.0, int(hit));
            }
        }
    }
    // What touches this block, sorted into squares.
    const double x0 = block.x * SpacingM, y0 = block.y * SpacingM, bin = SpacingM / kBins;
    for (const Reach& p : all) {
        const double w = 1.6 * halfWidthM(p.step);
        const int i0 = std::max(0, int(std::floor((std::min(p.a.x, p.b.x) - w - x0) / bin))), i1 = std::min(kBins - 1, int(std::floor((std::max(p.a.x, p.b.x) + w - x0) / bin)));
        const int j0 = std::max(0, int(std::floor((std::min(p.a.y, p.b.y) - w - y0) / bin))), j1 = std::min(kBins - 1, int(std::floor((std::max(p.a.y, p.b.y) + w - y0) / bin)));
        if (i0 > i1 || j0 > j1 || block.pieces.size() > 65000) { continue; }
        for (int j = j0; j <= j1; ++j) { for (int i = i0; i <= i1; ++i) { block.bins[j * kBins + i].push_back(uint16_t(block.pieces.size())); } }
        block.pieces.push_back(p);
    }
}

const CreekTree::Block& CreekTree::blockAt(int face, int x, int y, int steps) const {
    // Each worker keeps its last blocks; what is in them depends on nothing but their place.
    thread_local std::vector<std::unique_ptr<Block>> kept;
    thread_local unsigned next = 0;
    for (const auto& b : kept) { if (b->serial == Serial && b->face == face && b->x == x && b->y == y && b->steps == steps) { return *b; } }
    if (kept.size() < 20) { kept.push_back(std::make_unique<Block>()); next = unsigned(kept.size()) - 1; } else { next = (next + 1) % unsigned(kept.size()); }
    Block& b = *kept[next];
    b.serial = Serial; b.face = face; b.x = x; b.y = y; b.steps = steps;
    build(b);
    return b;
}

double CreekTree::cutAt(const Vec3d& unitDir, double heightM, double narrow, double minWavelengthM) const {
    if (heightM > 2.0 || heightM < -2.6 || narrow <= 0.0) { return 0.0; }
    int steps = 0;
    double seen[kSteps];
    for (int i = 0; i < kSteps; ++i) { seen[i] = minWavelengthM <= 0.0 ? 1.0 : saturate(3.0 * halfWidthM(i) * narrow / minWavelengthM - 1.0); if (seen[i] > 0.0) { steps = i + 1; } }
    if (steps == 0) { return 0.0; }
    const double radiusM = ScaleM * 4.0 / kPi;
    // Looked up through a wander of its own, so that no channel runs straight, none is torn and none doubled.
    Vec3d at = unitDir;
    double wide = 0.42 * SpacingM, much = 0.085 * SpacingM;
    for (uint32_t i = 0; i < 4; ++i, wide *= 0.40, much *= 0.36) {
        const Vec3d q = at * (radiusM / wide);
        at = at + Vec3d(gradientNoise3(q, Seed + 11u + 3u * i), gradientNoise3(q, Seed + 12u + 3u * i), gradientNoise3(q, Seed + 13u + 3u * i)) * (much / radiusM);
    }
    const FaceUv uv = directionToFaceUv(normalized(at));
    // (The pattern of one face does not run on into the next: along the edges there are no creeks.)
    const double rim = smoothstep(0.0, 900.0, (1.0 - std::max(std::fabs(uv.u), std::fabs(uv.v))) * ScaleM);
    if (rim <= 0.0) { return 0.0; }
    const double x = uv.u * ScaleM, y = uv.v * ScaleM;
    const int bx = int(std::floor(x / SpacingM)), by = int(std::floor(y / SpacingM));
    const Block& block = blockAt(uv.face, bx, by, steps);
    const int i = std::min(kBins - 1, int((x / SpacingM - bx) * kBins)), j = std::min(kBins - 1, int((y / SpacingM - by) * kBins));
    double cut = 0.0;
    for (const uint16_t k : block.bins[j * kBins + i]) {
        const Reach& p = block.pieces[k];
        double t;
        const double off = offPiece(p, x, y, t), w = halfWidthM(p.step) * narrow * lerpd(p.wideA, p.wideB, t), top = 2.0 - 0.28 * p.step;
        const double here = (1.0 - smoothstep(top - 0.9, top, heightM)) * smoothstep(-2.6, -0.7, heightM);
        cut = std::max(cut, seen[p.step] * here * (0.95 - 0.17 * p.step) * (1.0 - smoothstep(0.25 * w, 1.25 * w, off)));
    }
    return cut * rim;
}

} // namespace planet
