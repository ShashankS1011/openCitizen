#include "PlanetStands.h"

#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"

#include <algorithm>
#include <cmath>

namespace planet {
namespace {

constexpr int kWoods = static_cast<int>(Wood::Count);
constexpr double kStemM = 5.2;    // one chance for a tree in each square of this size
constexpr double kLatticeM = 11.0; // the site is judged on this grid and read in between
constexpr double kReachM = 11.0;  // no crown reaches farther into its neighbours

struct Site {
    float cover = 0.0f, wild = 0.0f, stand = 0.5f, gap = 0.0f, vigour = 1.0f;
    float fit[kWoods] = {};
};

Site between(const Site& a, const Site& b, float t) {
    Site s;
    const auto mix = [t](float x, float y) { return x + (y - x) * t; };
    s.cover = mix(a.cover, b.cover);
    s.wild = mix(a.wild, b.wild);
    s.stand = mix(a.stand, b.stand);
    s.gap = mix(a.gap, b.gap);
    s.vigour = mix(a.vigour, b.vigour);
    for (int k = 0; k < kWoods; ++k) { s.fit[k] = mix(a.fit[k], b.fit[k]); }
    return s;
}

double lot(uint64_t& state) {
    state = mix64(state);
    return hashToUnit(state);
}

struct Seedling {
    double x = 0.0, y = 0.0, r = 0.0, rank = 0.0, heightM = 0.0, age = 0.0, yaw = 0.0;
    uint32_t variant = 0;
    Wood wood = Wood::Spruce;
    bool here = false, dead = false, bears = false, stands = false;
};

} // namespace

const WoodHabit& habitOf(Wood wood) {
    static constexpr WoodHabit kHabits[kWoods] = {
        {31.0, 0.130, 0.75}, // Norway spruce
        {20.0, 0.165, 0.20}, // English oak, forest grown
        {17.5, 0.270, 0.70}, // hornbeam
        {5.6, 0.500, 0.85},  // hazel
        {5.4, 0.580, 0.10},  // Utah juniper
    };
    return kHabits[std::min(static_cast<int>(wood), kWoods - 1)];
}

Habitat habitatAt(double warmC, double moisture, double slopeDeg, double bankM) {
    Habitat h;
    const double damp = saturate(moisture + 0.12 * (1.0 - smoothstep(6.0, 90.0, bankM)) - 0.10 * smoothstep(18.0, 34.0, slopeDeg));
    const double wet = smoothstep(0.30, 0.52, damp), rocky = smoothstep(16.0, 33.0, slopeDeg);
    h.fit[static_cast<int>(Wood::Spruce)] = wet * (1.0 - smoothstep(8.5, 14.0, warmC));
    h.fit[static_cast<int>(Wood::Oak)] = smoothstep(0.26, 0.42, damp) * smoothstep(6.5, 11.0, warmC) * (1.0 - 0.6 * rocky) * (1.0 - 0.45 * smoothstep(0.62, 0.82, damp));
    h.fit[static_cast<int>(Wood::Hornbeam)] = smoothstep(0.40, 0.62, damp) * smoothstep(8.0, 13.0, warmC) * (1.0 - 0.4 * rocky);
    h.fit[static_cast<int>(Wood::Hazel)] = 0.34 * smoothstep(0.34, 0.55, damp) * smoothstep(5.5, 9.5, warmC);
    h.fit[static_cast<int>(Wood::Juniper)] = 0.9 * (1.0 - smoothstep(0.26, 0.46, damp)) + 0.16 * rocky + 0.30 * (1.0 - smoothstep(0.5, 3.5, warmC));
    h.vigour = (0.30 + 0.70 * smoothstep(-0.5, 7.0, warmC)) * (0.62 + 0.38 * smoothstep(0.28, 0.60, damp)) * (1.0 - 0.38 * rocky);
    return h;
}

bool standsRule(const TerrainModel& terrain, const Vec3d& dir) {
    const double wild = terrain.wildAt(dir);
    if (wild <= 0.0 || wild >= 1.0) { return wild > 0.0; }
    // (A lot that belongs to the place, so that whoever asks draws the same.)
    const double metres = terrain.radiusM() / 6.0;
    const Vec3d p = dir * metres;
    const uint64_t key = mix64(static_cast<uint64_t>(static_cast<int64_t>(std::floor(p.x))) * 0x9E3779B97F4A7C15ull
        ^ mix64(static_cast<uint64_t>(static_cast<int64_t>(std::floor(p.y))) ^ mix64(static_cast<uint64_t>(static_cast<int64_t>(std::floor(p.z))))));
    return hashToUnit(key) < wild;
}

void scatterStands(const TerrainModel& terrain, const NodeId& node, std::vector<StandTree>& out) {
    if (!terrain.nature()) { return; }
    const double radius = terrain.radiusM(), edge = nodeEdgeLengthM(node, radius);
    const NodeBounds bounds = nodeBounds(node);
    if (terrain.wildAt(nodeCenterDirection(node)) <= 0.0 && terrain.wildAt(faceUvToDirection(node.face, bounds.u0, bounds.v0)) <= 0.0
        && terrain.wildAt(faceUvToDirection(node.face, bounds.u0 + bounds.size, bounds.v0 + bounds.size)) <= 0.0) { return; }
    const uint32_t seed = terrain.params().seed + 9100u;

    // The site, on a grid whose points belong to the whole face: the next node reads the same ones.
    const int across = std::max(2, static_cast<int>(std::lround(edge / kLatticeM))), rim = 2, wide = across + 1 + 2 * rim;
    std::vector<double> ground(static_cast<size_t>((wide + 2) * (wide + 2)));
    const double step = bounds.size / across, stepM = edge / across;
    const auto dirOf = [&](double x, double y) { return faceUvToDirection(node.face, bounds.u0 + step * x, bounds.v0 + step * y); };
    std::vector<TerrainSample> samples(static_cast<size_t>(wide * wide));
    for (int j = -1; j <= wide; ++j) {
        for (int i = -1; i <= wide; ++i) {
            const Vec3d d = dirOf(i - rim, j - rim);
            double h = 0.0;
            if (i >= 0 && j >= 0 && i < wide && j < wide) {
                samples[static_cast<size_t>(j * wide + i)] = terrain.sampleAt(d, 6.0);
                h = samples[static_cast<size_t>(j * wide + i)].heightM;
            } else { h = terrain.heightAt(d, 6.0); }
            ground[static_cast<size_t>((j + 1) * (wide + 2) + i + 1)] = h;
        }
    }
    std::vector<Site> sites(static_cast<size_t>(wide * wide));
    bool any = false;
    for (int j = 0; j < wide; ++j) {
        for (int i = 0; i < wide; ++i) {
            const Vec3d d = dirOf(i - rim, j - rim);
            Site& s = sites[static_cast<size_t>(j * wide + i)];
            s.wild = static_cast<float>(terrain.wildAt(d));
            if (s.wild <= 0.0f) { continue; }
            const TerrainSample& at = samples[static_cast<size_t>(j * wide + i)];
            const auto g = [&](int a, int b) { return ground[static_cast<size_t>((j + b + 1) * (wide + 2) + i + a + 1)]; };
            const double slope = std::atan(std::hypot(g(1, 0) - g(-1, 0), g(0, 1) - g(0, -1)) / (2.0 * stepM)) * 180.0 / kPi;
            const Climate climate = terrain.climateAt(d, at.heightM);
            s.cover = static_cast<float>(wildWoods(terrain, d, at, slope, climate, 0.0));
            if (s.cover <= 0.0f) { continue; }
            any = true;
            const Habitat home = habitatAt(climate.temperatureC, climate.moisture, slope, at.bankM());
            s.vigour = static_cast<float>(home.vigour);
            // Kinds keep together over some hundred metres, then give way to one another.
            for (int k = 0; k < kWoods; ++k) {
                const double luck = gradientNoise3(d * (radius / 520.0), seed + 11u + static_cast<uint32_t>(k)) + 0.6 * gradientNoise3(d * (radius / 150.0), seed + 21u + static_cast<uint32_t>(k));
                s.fit[k] = static_cast<float>(home.fit[k] * std::exp(3.4 * luck));
            }
            const double storm = gradientNoise3(d * (radius / 430.0), seed + 1u) + 0.55 * gradientNoise3(d * (radius / 130.0), seed + 2u);
            s.stand = static_cast<float>(smoothstep(-0.42, 0.40, storm));
            s.gap = static_cast<float>(smoothstep(0.16, 0.34, gradientNoise3(d * (radius / 46.0), seed + 3u) + 0.35 * gradientNoise3(d * (radius / 17.0), seed + 4u)));
        }
    }
    if (!any) { return; }

    // A chance in every square, also in those just outside, whose trees shade ours.
    const int stems = std::max(1, static_cast<int>(std::lround(edge / kStemM)));
    const double stemM = edge / stems;
    const int skirt = static_cast<int>(std::ceil(kReachM / stemM)), row = stems + 2 * skirt;
    std::vector<Seedling> young(static_cast<size_t>(row * row));
    const int64_t x0 = static_cast<int64_t>(node.x) * stems, y0 = static_cast<int64_t>(node.y) * stems;
    for (int j = 0; j < row; ++j) {
        for (int i = 0; i < row; ++i) {
            uint64_t state = mix64((static_cast<uint64_t>(x0 + i - skirt) << 32) ^ static_cast<uint64_t>(static_cast<uint32_t>(y0 + j - skirt)))
                ^ mix64((static_cast<uint64_t>(seed) << 16) + static_cast<uint64_t>(node.face) * 131u + node.level);
            Seedling& t = young[static_cast<size_t>(j * row + i)];
            t.x = (i - skirt + 0.04 + 0.92 * lot(state)) * stemM;
            t.y = (j - skirt + 0.04 + 0.92 * lot(state)) * stemM;
            const double chance = lot(state), kind = lot(state), own = lot(state), cohort = lot(state), death = lot(state), light = lot(state);
            t.yaw = lot(state);
            t.variant = static_cast<uint32_t>(lot(state) * 4096.0);
            const double fx = std::clamp(t.x / stepM + rim, 0.0, wide - 1.001), fy = std::clamp(t.y / stepM + rim, 0.0, wide - 1.001);
            const int ix = static_cast<int>(fx), iy = static_cast<int>(fy);
            const auto at = [&](int a, int b) -> const Site& { return sites[static_cast<size_t>((iy + b) * wide + ix + a)]; };
            const Site s = between(between(at(0, 0), at(1, 0), static_cast<float>(fx - ix)), between(at(0, 1), at(1, 1), static_cast<float>(fx - ix)), static_cast<float>(fy - iy));
            const double old = static_cast<double>(s.stand), gap = static_cast<double>(s.gap) * smoothstep(0.45, 0.8, old);
            if (s.wild <= 0.0f || chance >= static_cast<double>(s.cover) * (1.0 - 0.72 * gap)) { continue; }
            double all = 0.0;
            for (const float f : s.fit) { all += static_cast<double>(f); }
            if (all <= 0.0) { continue; }
            double pick = kind * all;
            int k = 0;
            while (k + 1 < kWoods && pick >= static_cast<double>(s.fit[k])) { pick -= static_cast<double>(s.fit[k++]); }
            t.wood = static_cast<Wood>(k);
            const WoodHabit& habit = habitOf(t.wood);
            // Most are of the stand's own age. Some came later, a few were spared.
            double age = 0.14 + 0.72 * old + 0.26 * (own - 0.5);
            if (cohort < 0.20) { age *= 0.15 + 0.6 * own; }
            else if (cohort > 0.965) { age = 0.86 + 0.14 * own; }
            if (gap > 0.4) { age *= 0.25 + 0.45 * own; }
            t.age = std::clamp(age, 0.05, 1.0);
            const double edgeOfWood = 0.72 + 0.28 * smoothstep(0.25, 0.75, static_cast<double>(s.cover));
            t.heightM = habit.tallestM * static_cast<double>(s.vigour) * edgeOfWood * (1.0 - std::pow(1.0 - t.age, 1.7)) * (0.90 + 0.20 * light);
            if (t.heightM < 0.7) { continue; }
            t.r = std::min(habit.crownShare * t.heightM * (1.25 - 0.35 * smoothstep(0.35, 0.9, static_cast<double>(s.cover))), 0.5 * kReachM);
            t.rank = t.heightM * (0.86 + 0.28 * own);
            t.dead = death < 0.012 + 0.045 * smoothstep(0.72, 1.0, t.age) && t.heightM > 7.0;
            t.bears = light < 0.55 * habit.shade * (1.0 - 0.5 * static_cast<double>(s.cover));
            t.here = true;
        }
    }
    std::vector<uint32_t> tallest;
    for (uint32_t k = 0; k < young.size(); ++k) { if (young[k].here) { tallest.push_back(k); } }
    std::sort(tallest.begin(), tallest.end(), [&](uint32_t a, uint32_t b) { return young[a].rank != young[b].rank ? young[a].rank > young[b].rank : a < b; });
    for (const uint32_t k : tallest) {
        Seedling& t = young[k];
        const int i = static_cast<int>(k) % row, j = static_cast<int>(k) / row;
        t.stands = true;
        for (int b = std::max(0, j - skirt); t.stands && b <= std::min(row - 1, j + skirt); ++b) {
            for (int a = std::max(0, i - skirt); a <= std::min(row - 1, i + skirt); ++a) {
                const Seedling& o = young[static_cast<size_t>(b * row + a)];
                if (!o.stands || &o == &t) { continue; }
                const double apart = t.bears ? 0.42 * o.r + 0.20 * t.r : 0.78 * (o.r + t.r);
                if ((o.x - t.x) * (o.x - t.x) + (o.y - t.y) * (o.y - t.y) < apart * apart) { t.stands = false; break; }
            }
        }
        if (!t.stands || i < skirt || j < skirt || i >= skirt + stems || j >= skirt + stems) { continue; }
        const Vec3d d = dirOf(t.x / stepM, t.y / stepM);
        if (!standsRule(terrain, d)) { continue; }
        const TerrainSample s = terrain.sampleAt(d);
        if (s.underWater() || heightAboveWaterM(s) < 0.35) { continue; }
        StandTree tree;
        tree.at.position = d * (radius + s.heightM);
        tree.at.up = toFloat(d);
        tree.at.yawRad = static_cast<float>(t.yaw * 2.0 * kPi);
        tree.at.variant = std::min(t.variant, 4095u);
        tree.wood = t.wood;
        tree.heightM = static_cast<float>(t.heightM);
        tree.age = static_cast<float>(t.age);
        tree.dead = t.dead;
        out.push_back(tree);
    }
}

} // namespace planet
