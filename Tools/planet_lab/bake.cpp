// Works out a planet's natural country and stores it as a map for PlanetCore (PlanetNature.h).
//
//   planet_bake <world> out.pnat [cells]     world: arden kharis (numbers in PlanetNature.cpp)
//
// Plates give the uplift; then rain cuts the land down along its own drainage, coarse grid first,
// each finer grid starting from the last. The river solver is the implicit stream-power scheme of
// Braun and Willett (2013), with what rivers drop on the way from Yuan and others (2019), and the
// pits are filled by priority flood (Barnes and others 2014). Offline, so every machine that runs
// the game reads the same ground. Sites already built are pinned: Tools/planet_lab/sites_<world>.txt.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <memory>
#include <queue>
#include <string>
#include <thread>
#include <vector>

#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetNoise.h"
#include "PlanetTerrain.h"

using namespace planet;

namespace {

void parallel(int count, const std::function<void(int)>& row) {
    std::atomic<int> next{0};
    std::vector<std::thread> pool;
    for (unsigned i = 0; i < std::max(2u, std::thread::hardware_concurrency()); ++i) {
        pool.emplace_back([&] { for (int y; (y = next++) < count;) { row(y); } });
    }
    for (auto& t : pool) { t.join(); }
}

double noise(const Vec3d& dir, double r, double wavelength, uint32_t seed) { return gradientNoise3(dir * (r / wavelength), seed); }
double fbm(const Vec3d& dir, double r, double wavelength, int octaves, uint32_t seed) {
    double sum = 0.0, total = 0.0, a = 1.0;
    for (int i = 0; i < octaves; ++i) { sum += a * noise(dir, r, wavelength, seed + static_cast<uint32_t>(i) * 131u); total += a; a *= 0.5; wavelength *= 0.5; }
    return sum / total;
}
Vec3d bent(const Vec3d& dir, double r, double wavelength, double amount, uint32_t seed) {
    return normalized(dir + Vec3d(noise(dir, r, wavelength, seed), noise(dir, r, wavelength, seed + 1u), noise(dir, r, wavelength, seed + 2u)) * (amount / r));
}

struct Pin { Vec3d dir; double innerM, outerM; };

struct World {
    NatureParams p;
    std::unique_ptr<TerrainModel> old, bare; // what stands there now, and only its continents
    std::vector<Pin> pins;
    struct Plate { Vec3d at, drift; };
    std::vector<Plate> plates;
    std::vector<Vec3d> sinks;

    double pinned(const Vec3d& d) const {
        double most = 0.0;
        for (const Pin& pin : pins) { most = std::max(most, 1.0 - smoothstep(pin.innerM, pin.outerM, length(d - pin.dir) * p.radiusM)); }
        return most;
    }
};

struct Tectonics { double belt = 0.0, rift = 0.0, swell = 0.0; };
Tectonics tectonics(const World& w, const Vec3d& dir) {
    const double r = w.p.radiusM;
    Vec3d d = bent(dir, r, r * 0.55, r * 0.10, w.p.seed + 21000u);
    d = bent(d, r, r * 0.16, r * 0.030, w.p.seed + 21010u);
    d = bent(d, r, r * 0.05, r * 0.008, w.p.seed + 21020u);
    size_t first = 0, second = 1;
    double f1 = 9.0, f2 = 9.0, f3 = 9.0;
    for (size_t i = 0; i < w.plates.size(); ++i) {
        const double a = std::acos(clampd(dot(d, w.plates[i].at), -1.0, 1.0));
        if (a < f1) { f3 = f2; f2 = f1; second = first; f1 = a; first = i; }
        else if (a < f2) { f3 = f2; f2 = a; second = i; }
        else if (a < f3) { f3 = a; }
    }
    const Vec3d across = normalized(w.plates[second].at - w.plates[first].at);
    const double close = dot(w.plates[first].drift - w.plates[second].drift, across); // > 0: they meet
    const double away = (f2 - f1) * 0.5 * r;
    // The overriding side is steep and high, the other a long slope of folds.
    const bool high = w.plates[first].at.x + w.plates[first].at.y * 0.7 > w.plates[second].at.x + w.plates[second].at.y * 0.7;
    const double width = w.p.beltWidthM * (high ? 0.72 : 1.35);
    Tectonics t;
    const double along = 0.62 + 0.75 * fbm(dir, r, r * 0.22, 3, w.p.seed + 21100u);
    const double x = away / width;
    // Two or three parallel chains with troughs between them, not one hump.
    const double chains = 0.70 + 0.30 * std::cos(x * 7.5 + 2.2 * noise(dir, r, r * 0.12, w.p.seed + 21120u));
    t.belt = smoothstep(0.10, 0.75, close) * std::exp(-x * x * 1.1) * chains * clampd(along, 0.12, 1.35);
    t.rift = smoothstep(0.15, 0.8, -close) * std::exp(-std::pow(away / (w.p.beltWidthM * 0.42), 2.0)) * clampd(along + 0.2, 0.2, 1.2);
    const double sure = smoothstep(0.0, 1.0, (f3 - f2) * r / (w.p.beltWidthM * 0.9)); // chains die out where three plates meet
    t.belt *= sure;
    t.rift *= sure;
    t.swell = smoothstep(-0.25, 0.55, fbm(dir, r, w.p.swellWavelengthM, 4, w.p.seed + 21200u));
    return t;
}

// Fully worked grid of one fineness.
struct Grid {
    int n = 0;
    double r = 0.0;
    std::vector<float> h, lift, silt, area, wet;
    std::vector<uint8_t> fixed;
    std::vector<float> run[4]; // metres to the neighbour east, north, north-east, north-west (one face; all are alike)

    size_t count() const { return static_cast<size_t>(6) * static_cast<size_t>(n) * static_cast<size_t>(n); }
    Vec3d dir(size_t c) const {
        const size_t nn = static_cast<size_t>(n);
        return NatureMap::cellDirection(n, static_cast<int>(c / (nn * nn)), static_cast<double>(c % nn) + 0.5, static_cast<double>((c / nn) % nn) + 0.5);
    }
    size_t find(const Vec3d& d) const {
        int f = 0;
        double a = 0.0, b = 0.0;
        NatureMap::locate(d, f, a, b);
        const int i = std::clamp(static_cast<int>((a + 1.0) * 0.5 * n), 0, n - 1), j = std::clamp(static_cast<int>((b + 1.0) * 0.5 * n), 0, n - 1);
        return (static_cast<size_t>(f) * static_cast<size_t>(n) + static_cast<size_t>(j)) * static_cast<size_t>(n) + static_cast<size_t>(i);
    }
    static constexpr int di[8] = {1, -1, 0, 0, 1, -1, -1, 1}, dj[8] = {0, 0, 1, -1, 1, -1, 1, -1};
    size_t next(size_t c, int k) const {
        const size_t nn = static_cast<size_t>(n);
        const int i = static_cast<int>(c % nn) + di[k], j = static_cast<int>((c / nn) % nn) + dj[k];
        if (i >= 0 && j >= 0 && i < n && j < n) { return c + static_cast<size_t>(static_cast<int64_t>(di[k]) + static_cast<int64_t>(dj[k]) * n); }
        return find(NatureMap::cellDirection(n, static_cast<int>(c / (nn * nn)), i + 0.5, j + 0.5));
    }
    float step(size_t c, int k) const { return run[k < 2 ? 0 : k < 4 ? 1 : k < 6 ? 2 : 3][c % (static_cast<size_t>(n) * static_cast<size_t>(n))]; }

    void lay(int cells, double radius) {
        n = cells; r = radius;
        const size_t nn = static_cast<size_t>(n);
        for (auto& a : run) { a.assign(nn * nn, 0.0f); }
        parallel(n, [&](int j) {
            for (int i = 0; i < n; ++i) {
                const Vec3d o = NatureMap::cellDirection(n, 0, i + 0.5, j + 0.5);
                const int ii[4] = {1, 0, 1, -1}, jj[4] = {0, 1, 1, 1};
                for (int k = 0; k < 4; ++k) {
                    run[k][static_cast<size_t>(j) * nn + static_cast<size_t>(i)] =
                        static_cast<float>(length(NatureMap::cellDirection(n, 0, i + 0.5 + ii[k], j + 0.5 + jj[k]) - o) * r);
                }
            }
        });
        h.assign(count(), 0.0f); lift.assign(count(), 0.0f); silt.assign(count(), 0.0f);
        area.assign(count(), 0.0f); wet.assign(count(), 1.0f); fixed.assign(count(), 0);
    }
    float cellKm2(size_t c) const {
        const size_t q = c % (static_cast<size_t>(n) * static_cast<size_t>(n));
        return run[0][q] * run[1][q] * 1.0e-6f;
    }
    double read(const std::vector<float>& of, const Vec3d& d) const { // bilinear, good enough across edges
        int f = 0; double a = 0.0, b = 0.0;
        NatureMap::locate(d, f, a, b);
        const double x = (a + 1.0) * 0.5 * n - 0.5, y = (b + 1.0) * 0.5 * n - 0.5;
        const double fx = std::floor(x), fy = std::floor(y);
        double sum = 0.0;
        for (int q = 0; q < 4; ++q) {
            const double i = fx + (q & 1), j = fy + (q >> 1);
            const double wgt = ((q & 1) ? x - fx : 1.0 - x + fx) * ((q >> 1) ? y - fy : 1.0 - y + fy);
            const bool in = i >= 0 && j >= 0 && i < n && j < n;
            const size_t c = in ? (static_cast<size_t>(f) * static_cast<size_t>(n) + static_cast<size_t>(j)) * static_cast<size_t>(n) + static_cast<size_t>(i)
                                : find(NatureMap::cellDirection(n, f, i + 0.5, j + 0.5));
            sum += wgt * static_cast<double>(of[c]);
        }
        return sum;
    }
};

// Low ground the sea does not reach is dry land: bodies of water under leastKm2 are filled, and rivers pass them by.
void dryOut(Grid& g, float below, float leastKm2, float to) {
    std::vector<uint8_t> seen(g.count(), 0);
    std::vector<uint32_t> body;
    for (size_t c0 = 0; c0 < g.count(); ++c0) {
        if (seen[c0] || g.h[c0] >= below) { continue; }
        body.clear(); body.push_back(static_cast<uint32_t>(c0)); seen[c0] = 1;
        float size = 0.0f;
        for (size_t q = 0; q < body.size(); ++q) {
            const size_t c = body[q];
            size += g.cellKm2(c);
            for (int k = 0; k < 8; ++k) {
                const size_t o = g.next(c, k);
                if (!seen[o] && g.h[o] < below) { seen[o] = 1; body.push_back(static_cast<uint32_t>(o)); }
            }
        }
        if (size >= leastKm2) { continue; }
        for (const uint32_t c : body) { g.h[c] = to; g.fixed[c] = 0; }
    }
}

// One step of raising, draining, cutting and dropping.
struct River {
    std::vector<uint32_t> order;   // from the outlets upwards
    std::vector<uint32_t> to;      // where each cell drains
    std::vector<uint8_t> way;      // through which neighbour
    std::vector<float> level;      // of the ground with every pit filled

    void drain(const Grid& g) {
        const size_t count = g.count();
        order.clear(); order.reserve(count);
        to.assign(count, 0xffffffffu); way.assign(count, 0); level = g.h;
        std::vector<uint8_t> seen(count, 0);
        using Entry = std::pair<float, uint32_t>;
        std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> open;
        std::queue<uint32_t> pit;
        for (size_t c = 0; c < count; ++c) {
            if (!g.fixed[c]) { continue; }
            seen[c] = 1;
            bool shore = false;
            for (int k = 0; k < 8 && !shore; ++k) { shore = !g.fixed[g.next(c, k)]; }
            if (shore) { open.push(Entry(g.h[c], static_cast<uint32_t>(c))); } else { order.push_back(static_cast<uint32_t>(c)); }
        }
        constexpr float kTilt = 0.02f;
        while (!open.empty() || !pit.empty()) {
            uint32_t c;
            if (!pit.empty()) { c = pit.front(); pit.pop(); } else { c = open.top().second; open.pop(); }
            order.push_back(c);
            for (int k = 0; k < 8; ++k) {
                const size_t q = g.next(c, k);
                if (seen[q]) { continue; }
                seen[q] = 1;
                to[q] = c;
                way[q] = static_cast<uint8_t>(k ^ 1); // opposite directions sit next to each other
                if (level[q] <= level[c] + kTilt) { level[q] = level[c] + kTilt; pit.push(static_cast<uint32_t>(q)); }
                else { open.push(Entry(level[q], static_cast<uint32_t>(q))); }
            }
        }
        // Down the steepest way rather than the way the flood came.
        const size_t nn = static_cast<size_t>(g.n);
        parallel(static_cast<int>(6 * nn), [&](int row) {
            for (size_t c = static_cast<size_t>(row) * nn; c < (static_cast<size_t>(row) + 1) * nn; ++c) {
                if (g.fixed[c] || level[c] > g.h[c]) { continue; }
                float best = 0.0f;
                for (int k = 0; k < 8; ++k) {
                    const size_t q = g.next(c, k);
                    // (A little chance in it, or every stream would run along the grid.)
                    const float s = (level[c] - level[q]) / g.step(c, k) * static_cast<float>(0.70 + 0.60 * hashToUnit(mix64(c * 8u + static_cast<size_t>(k) + static_cast<size_t>(g.n))));
                    if (s > best) { best = s; to[c] = static_cast<uint32_t>(q); way[c] = static_cast<uint8_t>(k); }
                }
            }
        });
    }
};

struct Sim {
    const World& w;
    Grid g;
    River rivers;
    double K = 1.0;
    double lastMeanCut = 0.0;
    std::vector<float> grain; // how easily the rock of each cell wears
    std::vector<float> cut; // what each cell lost in the last step
    std::vector<float> base; // how low the sea stood off each coast while its rivers cut: those valleys are drowned now
    explicit Sim(const World& in) : w(in) {}

    double hardness(const Vec3d& d, double h, double share) const { // 1 soft .. 0 cap rock
        if (share <= 0.0) { return 1.0; }
        const double z = (h + 160.0 * noise(d, w.p.radiusM, 90000.0, w.p.seed + 21500u)) / w.p.strataStepM;
        const double q = z - std::floor(z);
        const double band = smoothstep(0.0, 0.08, q) * (1.0 - smoothstep(0.30, 0.38, q));
        const double lot = hashToUnit(mix64(static_cast<uint64_t>(static_cast<int64_t>(std::floor(z))) + w.p.seed));
        return lerpd(1.0, 0.10 + 0.5 * (1.0 - lot), share * band);
    }

    void step(double dt, double liftShare, const std::vector<float>& layered) {
        const size_t count = g.count(), nn = static_cast<size_t>(g.n);
        if (cut.size() != count) { cut.assign(count, 0.0f); }
        // What rivers dropped, from what was cut above in the step before.
        std::vector<float> load(cut);
        if (!rivers.order.empty() && rivers.to.size() == count) {
            for (size_t k = rivers.order.size(); k-- > 0;) {
                const uint32_t c = rivers.order[k];
                if (rivers.to[c] != 0xffffffffu) { load[rivers.to[c]] += load[c]; }
            }
        } else { std::fill(load.begin(), load.end(), 0.0f); }
        for (size_t c = 0; c < count; ++c) {
            if (g.fixed[c]) { continue; }
            const float drop = static_cast<float>(w.p.deposit) * load[c] / std::max(1.0f, g.area[c] / (g.cellKm2(c) * std::max(0.05f, g.wet[c])));
            g.h[c] += static_cast<float>(dt * liftShare) * g.lift[c] + std::min(drop, 40.0f);
            g.silt[c] = std::min(400.0f, g.silt[c] + std::min(drop, 40.0f));
        }
        rivers.drain(g);
        for (size_t c = 0; c < count; ++c) {
            const float fill = rivers.level[c] - g.h[c];
            if (fill > 0.0f && !g.fixed[c]) { g.h[c] += fill; g.silt[c] = std::min(400.0f, g.silt[c] + fill); }
            g.area[c] = g.cellKm2(c) * g.wet[c];
        }
        for (size_t k = rivers.order.size(); k-- > 0;) {
            const uint32_t c = rivers.order[k];
            if (rivers.to[c] != 0xffffffffu) { g.area[rivers.to[c]] += g.area[c]; }
        }
        std::vector<float> soft(grain);
        if (!layered.empty()) {
            parallel(static_cast<int>(6 * nn), [&](int row) {
                for (size_t c = static_cast<size_t>(row) * nn; c < (static_cast<size_t>(row) + 1) * nn; ++c) {
                    if (layered[c] > 0.0f) { soft[c] *= static_cast<float>(hardness(g.dir(c), static_cast<double>(g.h[c]), static_cast<double>(layered[c]))); }
                }
            });
        }
        for (const uint32_t c : rivers.order) {
            cut[c] = 0.0f;
            const uint32_t d = rivers.to[c];
            if (d == 0xffffffffu || g.fixed[c]) { continue; }
            const float run = g.step(c, rivers.way[c]);
            const float F = static_cast<float>(K * dt) * soft[c] * std::sqrt(g.area[c]) / run * 1000.0f;
            const float was = g.h[c];
            const float down = g.fixed[d] && !base.empty() ? std::max(g.h[d], base[d]) : g.h[d];
            if (was <= down) { continue; }
            float now = (was + F * down) / (1.0f + F);
            const float most = down + static_cast<float>(w.p.steepest) * run;
            if (now > most) { now = most; }
            if (now < down) { now = down; }
            g.h[c] = now;
            cut[c] = std::max(0.0f, was - now);
            g.silt[c] = std::max(0.0f, g.silt[c] - cut[c]);
        }
    }
};

// What an ice age leaves: valleys worn from a V to a U, heads scooped into bowls, side valleys left hanging, and
// at a cold coast fjords. After Cordonnier et al. 2023 (glacial erosion as an operator on the drained land), but
// without solving for the ice's thickness: at cells of 400 m its flux says enough. Snow gathers above the line
// where it outlasts the summer and is routed down the same net as the rivers; the wider a stream of ice has to be
// to carry its flux, the wider and deeper the trough.
void glaciate(Sim& sim, const std::vector<float>& hold) {
    const World& w = sim.w;
    Grid& g = sim.g;
    River& net = sim.rivers;
    const size_t count = g.count();
    const double r = w.p.radiusM, cell = r * kPi * 0.5 / g.n;
    const TerrainParams& air = w.old->params();
    net.drain(g);
    std::vector<float> flux(count, 0.0f);
    std::vector<uint32_t> streams;
    for (size_t k = net.order.size(); k-- > 0;) {
        const uint32_t c = net.order[k];
        if (g.fixed[c]) { continue; }
        const Vec3d d = g.dir(c);
        const double warm = lerpd(air.equatorTempC, air.poleTempC, std::pow(std::fabs(d.z), 2.2)) - air.lapseRateCPerKm * std::max(0.0f, g.h[c]) / 1000.0 - w.p.iceAgeC
            + 3.0 * fbm(d, r, 160000.0, 2, w.p.seed + 25000u);
        const double gain = warm < 0.0 ? std::min(1.0, -warm * 0.16) * static_cast<double>(g.wet[c]) : -warm * 0.55;
        flux[c] = std::max(0.0f, flux[c] + static_cast<float>(gain) * g.cellKm2(c));
        if (net.to[c] != 0xffffffffu) { flux[net.to[c]] += flux[c]; }
        if (flux[c] > 2.5f) { streams.push_back(c); }
    }
    std::vector<float> to(g.h), inland(count, 0.0f);
    size_t fjords = 0;
    for (size_t k = streams.size(); k-- > 0;) { // from the mouths upwards
        const uint32_t c = streams[k];
        const uint32_t next = net.to[c];
        const double wide = std::min(3400.0, 300.0 * std::pow(static_cast<double>(flux[c]), 0.34));
        float bed = g.h[c] - static_cast<float>(12.0 + 0.045 * wide);
        // Ice reaches the sea thick enough to cut below it.
        const Vec3d at = g.dir(c), east = normalized(cross(std::fabs(at.z) < 0.9 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), at)), north = cross(at, east);
        float walls = 0.0f;
        for (int k2 = 0; k2 < 8; ++k2) { walls += std::max(0.0f, g.h[g.find(normalized(at + (east * std::cos(k2 * kPi / 4.0) + north * std::sin(k2 * kPi / 4.0)) * (2600.0 / r)))] - g.h[c]) / 8.0f; }
        const bool sea = w.p.sea && next != 0xffffffffu && g.fixed[next] && flux[c] > 70.0f && g.h[c] < 130.0f && hold[c] <= 0.0f && walls > 170.0f &&
                         (inland[c] = inland[next] + g.step(c, net.way[c])) < 60000.0f;
        // Between mountains only: on a plain the ice spread out and dug nothing.
        const double digs = smoothstep(30.0, 220.0, static_cast<double>(walls));
        if (digs <= 0.0) { continue; }
        bed = std::max(g.h[c] + (bed - g.h[c]) * static_cast<float>(digs), std::min(g.h[c], 5.0f));
        if (sea) { bed = static_cast<float>(-25.0 - 0.05 * wide); g.fixed[c] = 1; ++fjords; }
        const Vec3d mid = g.dir(c);
        const Vec3d e = normalized(cross(std::fabs(mid.z) < 0.9 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), mid)), o = cross(mid, e);
        const int reach = static_cast<int>(1.5 * wide / cell) + 1;
        for (int y = -reach; y <= reach; ++y) {
            for (int x = -reach; x <= reach; ++x) {
                const size_t q = x || y ? g.find(normalized(mid + (e * x + o * y) * (cell / r))) : c;
                if (g.fixed[q] && q != c) { continue; }
                const double away = length(g.dir(q) - mid) * r / wide;
                const double wall = std::max(0.0, away - 0.42);
                const float lie = bed + static_cast<float>(1.35 * wide * wall * wall);
                if (away < 1.5 && lie < to[q]) { to[q] = lie; }
                if (sea && away < 0.5) { g.fixed[q] = 1; }
            }
        }
    }
    for (size_t c = 0; c < count; ++c) { if (to[c] < g.h[c]) { g.h[c] += (to[c] - g.h[c]) * (1.0f - hold[c]); } }
    std::printf("ice: %zu cells of glacier bed, %zu of fjord\n", streams.size(), fjords);
}

// Rain carried by the winds: taken up over water, dropped on the first high ground it meets.
std::vector<float> rainMap(const World& w, const Grid& of, int n) {
    Grid g;
    g.lay(n, w.p.radiusM);
    const size_t count = g.count(), nn = static_cast<size_t>(n);
    std::vector<uint32_t> upwind(count);
    std::vector<float> height(count), air(count, 0.4f), rain(count, 0.0f);
    std::vector<uint8_t> water(count);
    const double stepM = w.p.radiusM * kPi * 0.5 / n * 1.35;
    parallel(static_cast<int>(6 * nn), [&](int row) {
        for (size_t c = static_cast<size_t>(row) * nn; c < (static_cast<size_t>(row) + 1) * nn; ++c) {
            const Vec3d d = g.dir(c);
            const double h = of.read(of.h, d);
            water[c] = w.p.sea && h <= 0.0;
            height[c] = static_cast<float>(std::max(0.0, h));
            const double lat = std::asin(d.z);
            const Vec3d east = normalized(cross(Vec3d(0, 0, 1), d)), north = cross(d, east);
            const double band = std::cos(lat * 6.0); // easterlies, westerlies, easterlies
            double e = -band, m = -std::sin(lat * 6.0) * 0.45;
            const double turn = w.p.windTurns * 1.1 * fbm(d, w.p.radiusM, w.p.radiusM * 0.7, 3, w.p.seed + 21700u);
            const double cs = std::cos(turn), sn = std::sin(turn), e2 = e * cs - m * sn;
            m = e * sn + m * cs; e = e2;
            const Vec3d wind = (east * e + north * m) * (1.0 / std::max(0.25, std::hypot(e, m)));
            upwind[c] = static_cast<uint32_t>(g.find(normalized(d - wind * (stepM / w.p.radiusM))));
        }
    });
    std::vector<float> next(count);
    for (int t = 0; t < n * 2; ++t) {
        for (size_t c = 0; c < count; ++c) {
            const uint32_t u = upwind[c];
            float q = air[u];
            if (water[c]) { q += (1.0f - q) * 0.045f; rain[c] = q * 0.012f; next[c] = q - rain[c]; continue; }
            const float up = std::max(0.0f, height[c] - height[u]);
            const float fall = q * std::min(0.6f, 0.010f + up * 0.00055f);
            rain[c] = fall;
            next[c] = q - fall + (w.p.sea ? 0.0035f : 0.012f) * (1.0f - q); // plants and damp ground give a little back
        }
        air.swap(next);
    }
    // Smooth, then to 0..1 against what a well-watered plain gets.
    for (int pass = 0; pass < 6; ++pass) {
        for (size_t c = 0; c < count; ++c) {
            float sum = rain[c] * 2.0f;
            for (int k = 0; k < 8; ++k) { sum += rain[g.next(c, k)]; }
            next[c] = sum * 0.1f;
        }
        rain.swap(next);
    }
    std::vector<float> land;
    for (size_t c = 0; c < count; ++c) { if (!water[c]) { land.push_back(rain[c]); } }
    std::sort(land.begin(), land.end());
    const float mid = land.empty() ? 1.0f : land[land.size() / 2], high = land.empty() ? 1.0f : land[land.size() * 95 / 100];
    std::vector<float> out(count);
    parallel(static_cast<int>(6 * nn), [&](int row) {
        for (size_t c = static_cast<size_t>(row) * nn; c < (static_cast<size_t>(row) + 1) * nn; ++c) {
            const float x = rain[c] <= mid ? 0.54f * rain[c] / mid : 0.54f + 0.40f * (rain[c] - mid) / std::max(1.0e-6f, high - mid);
            const Vec3d d = g.dir(c);
            const double lat = std::fabs(std::asin(d.z)) / kPi * 180.0;
            const double belts = 0.16 * std::exp(-std::pow(lat / 11.0, 2.0)) - 0.15 * std::exp(-std::pow((lat - 27.0) / 9.0, 2.0)) + 0.06 * std::exp(-std::pow((lat - 52.0) / 12.0, 2.0));
            out[c] = static_cast<float>(saturate(static_cast<double>(std::min(1.0f, x)) + belts + 0.10 * fbm(d, w.p.radiusM, 90000.0, 3, w.p.seed + 21800u)));
        }
    });
    return out;
}

} // namespace

int main(int argc, char** argv) {
    if (argc < 3) { std::fprintf(stderr, "planet_bake <world> out.pnat [cells]\n"); return 2; }
    World w;
    const std::string name = argv[1];
    TerrainParams t;
    if (name == "arden") { w.p = ardenNature(); t = makeEarthlikeParams(w.p.radiusM, w.p.seed); }
    else if (name == "kharis") { w.p = kharisNature(); t = makeDesertParams(w.p.radiusM, w.p.seed); }
    else { std::fprintf(stderr, "unknown world %s\n", name.c_str()); return 2; }
    if (argc > 3) { w.p.cells = std::atoi(argv[3]); }
    const double r = w.p.radiusM;

    t.rivers = false;
    TerrainParams plain = t;
    plain.mountainAmplitudeM = plain.mesoRidgeAmplitudeM = plain.hillAmplitudeMinM = plain.hillAmplitudeMaxM = 0.0;
    plain.moundAmplitudeM = plain.detailAmplitudeM = plain.microAmplitudeM = plain.coastalCliffStrength = 0.0;
    plain.escarpmentStrength = plain.mesaStrength = plain.canyonDepthM = plain.duneAmplitudeM = 0.0;
    w.bare = std::make_unique<TerrainModel>(plain);
    auto bank = std::make_shared<StampBank>();
    if (bank->loadManifest("Content/Terrain/Stamps/" + name + "/" + name + "_stamps_manifest.json")) { t.stampBank = bank; }
    w.old = std::make_unique<TerrainModel>(t);
    if (std::FILE* f = std::fopen(("Tools/planet_lab/sites_" + name + ".txt").c_str(), "r")) {
        double x, y, z, reach;
        while (std::fscanf(f, "%lf %lf %lf %lf", &x, &y, &z, &reach) == 4) { w.pins.push_back({normalized(Vec3d(x, y, z)), reach + 4000.0, reach + 22000.0}); }
        std::fclose(f);
    }
    // On a world that has grown its charts say which ground is spoken for.
    if (const auto charts = w.old->chartAreas(); !charts.empty()) {
        w.pins.clear();
        for (const auto& c : charts) { w.pins.push_back({c.dir, c.nearM, c.farM}); }
    }
    std::printf("%s: %zu places pinned\n", name.c_str(), w.pins.size());

    uint64_t dice = mix64(w.p.seed * 7919ull + 5u);
    const auto roll = [&dice] { dice = mix64(dice); return hashToUnit(dice); };
    while (static_cast<int>(w.plates.size()) < w.p.plates) {
        const double z = roll() * 2.0 - 1.0, a = roll() * 2.0 * kPi, q = std::sqrt(1.0 - z * z);
        const Vec3d at(q * std::cos(a), q * std::sin(a), z);
        double nearest = 9.0;
        for (const auto& o : w.plates) { nearest = std::min(nearest, length(o.at - at)); }
        if (nearest < 1.7 / std::sqrt(static_cast<double>(w.p.plates))) { continue; }
        const double b = roll() * 2.0 * kPi;
        const Vec3d east = normalized(cross(std::fabs(z) < 0.99 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), at));
        w.plates.push_back({at, (east * std::cos(b) + cross(at, east) * std::sin(b)) * (0.45 + 0.55 * roll())});
    }

    // The land as it was before the rain: continents (kept from the terrain that is there), basins, swells.
    const auto shape = [&](const Vec3d& dir, bool& sea) {
        const double pin = w.pinned(dir);
        const double loose = 1.0 - pin;
        Vec3d d = dir;
        if (w.p.coastM > 0.0) { d = bent(bent(d, r, w.p.coastM * 2.6, w.p.coastM * loose, w.p.seed + 21990u), r, w.p.coastM * 0.95, w.p.coastM * 0.36 * loose, w.p.seed + 21995u); }
        d = bent(d, r, 46000.0, 11000.0 * loose, w.p.seed + 22000u);
        d = bent(d, r, 15000.0, 4400.0 * loose, w.p.seed + 22010u);
        d = bent(d, r, 5200.0, 1700.0 * loose, w.p.seed + 22020u);
        const Tectonics q = tectonics(w, dir);
        double h = w.p.baseM + (w.p.sea ? w.bare->heightAt(d, 900.0) : 0.0);
        sea = w.p.sea && h <= 0.0;
        if (sea) { return h; }
        h += w.p.swellM * q.swell * (w.p.sea ? smoothstep(0.0, 60.0, h) : 1.0) * 0.5 - w.p.riftM * q.rift;
        h += (w.p.sea ? std::min(60.0, 3.0 + h * 0.4) : 60.0) * fbm(dir, r, 30000.0, 6, w.p.seed + 22100u);
        if (w.p.sea && h < 1.0) { h = 1.0; }
        return h;
    };
    const auto liftOf = [&](const Vec3d& dir) {
        const Tectonics q = tectonics(w, dir);
        const double rough = 0.75 + 0.5 * fbm(dir, r, 60000.0, 4, w.p.seed + 22200u);
        const double block = smoothstep(0.02, 0.16, fbm(bent(dir, r, 90000.0, 16000.0, w.p.seed + 22210u), r, w.p.swellWavelengthM * 0.75, 3, w.p.seed + 22220u));
        return std::max(0.0, (q.belt + (0.07 * q.swell + 0.13 * block) * w.p.swellM / 420.0 + 0.010) * rough) * (1.0 - w.pinned(dir) * 0.8);
    };

    Sim sim(w);
    std::vector<float> rain;
    int rainCells = 0;
    Grid previous;
    int stage = 0;
    int first = w.p.cells;
    while (first >= 512) { first /= 2; }
    for (int n = first; n <= w.p.cells; n *= 2, ++stage) {
        Grid& g = sim.g;
        previous = std::move(g);
        g = Grid();
        g.lay(n, r);
        const size_t nn = static_cast<size_t>(n);
        sim.grain.assign(g.count(), 1.0f);
        if (w.p.sea) { sim.base.assign(g.count(), 0.0f); }
        std::vector<float> hold(g.count(), 0.0f), was(g.count(), 0.0f), layered(w.p.strata > 0.0 ? g.count() : 0, 0.0f);
        parallel(static_cast<int>(6 * nn), [&](int row) {
            for (size_t c = static_cast<size_t>(row) * nn; c < (static_cast<size_t>(row) + 1) * nn; ++c) {
                const Vec3d d = g.dir(c);
                bool sea = false;
                double h = shape(d, sea);
                g.fixed[c] = sea;
                g.lift[c] = static_cast<float>(liftOf(d));
                if (sea) { sim.base[c] = static_cast<float>(-2.0 - 46.0 * smoothstep(-0.16, 0.22, fbm(d, r, 230000.0, 3, w.p.seed + 22700u)) * (1.0 - w.pinned(d))); }
                const double cellM = r * kPi * 0.5 / n;
                sim.grain[c] = static_cast<float>(std::exp(1.5 * fbm(d, r, cellM * 14.0, 3, w.p.seed + 22600u) + 0.9 * fbm(d, r, 60000.0, 2, w.p.seed + 22610u)));
                if (previous.n && !sea) {
                    // What the coarser grid found, roughened a little so finer streams can start.
                    const double before = previous.read(previous.h, d);
                    const double slope = previous.n * 0.0 + 1.0;
                    h = std::max(w.p.sea ? std::min(1.0, before) : -1.0e9, before + slope * 14.0 * fbm(d, r, r * kPi * 0.5 / n * 5.0, 2, w.p.seed + 22300u) * smoothstep(2.0, 60.0, before));
                    g.silt[c] = static_cast<float>(previous.read(previous.silt, d));
                }
                g.h[c] = static_cast<float>(h);
                hold[c] = static_cast<float>(w.pinned(d));
                if (hold[c] > 0.0f) { was[c] = static_cast<float>(w.old->heightAt(d, 2.2 * r * kPi * 0.5 / n)); }
                if (!layered.empty()) { layered[c] = static_cast<float>(w.p.strata * smoothstep(-0.12, 0.10, fbm(d, r, 210000.0, 3, w.p.seed + 21600u))); }
            }
        });
        if (w.p.sea) { dryOut(g, 0.5f, 900.0f, 3.0f); }
        else {
            if (stage == 0) {
                // Dry basins: the lowest places, well apart. All water of the world ends in them.
                std::vector<std::pair<float, uint32_t>> low;
                for (size_t c = 0; c < g.count(); c += 7) {
                    const Vec3d d = g.dir(c);
                    low.emplace_back(g.h[c] + static_cast<float>(500.0 * fbm(d, r, 260000.0, 2, w.p.seed + 22400u) + 2500.0 * static_cast<double>(g.lift[c])), static_cast<uint32_t>(c));
                }
                std::sort(low.begin(), low.end());
                for (const auto& e : low) {
                    const Vec3d d = g.dir(e.second);
                    bool near = false;
                    for (const Vec3d& o : w.sinks) { near |= length(o - d) * r < 210000.0; }
                    if (!near) { w.sinks.push_back(d); }
                    if (w.sinks.size() >= 26) { break; }
                }
                std::printf("%zu dry basins\n", w.sinks.size());
            }
            for (size_t c = 0; c < g.count(); ++c) { g.fixed[c] = 0; }
            for (const Vec3d& d : w.sinks) {
                // Basins lie at much the same level, except where the crust has parted.
                const size_t c = g.find(d);
                g.fixed[c] = 1;
                g.h[c] = static_cast<float>(w.p.baseM - 260.0 + 420.0 * noise(d, r, 300000.0, w.p.seed + 22500u) - 0.5 * w.p.riftM * tectonics(w, d).rift);
            }
        }
        const auto wetten = [&] {
            const Grid coarse = [&] { Grid q; q.lay(rainCells, r); return q; }();
            parallel(static_cast<int>(6 * nn), [&](int row) {
                for (size_t c = static_cast<size_t>(row) * nn; c < (static_cast<size_t>(row) + 1) * nn; ++c) {
                    g.wet[c] = static_cast<float>(0.25 + 1.5 * coarse.read(rain, g.dir(c)));
                }
            });
        };
        if (!rain.empty()) { wetten(); }
        const int steps = stage == 0 ? 60 : stage == 1 ? 30 : stage == 2 ? 14 : 8;
        const double dt = w.p.beltM / 26.0;
        if (stage == 0) { sim.K = 0.004; } else { sim.K *= 0.45; }
        for (int s = 0; s < steps; ++s) {
            const bool quiet = stage > 0 && s >= steps - static_cast<int>(steps * 0.22 * w.p.wear);
            sim.step(dt, quiet ? 0.35 : 1.0, layered);
            for (size_t c = 0; c < g.count(); ++c) { if (hold[c] > 0.0f) { g.h[c] += (was[c] - g.h[c]) * hold[c]; } }
            {
                // Wear the ranges at the rate that leaves their summits as high as asked.
                std::vector<float> tops;
                for (size_t c = 0; c < g.count(); ++c) { if (g.lift[c] > 0.55f && !g.fixed[c]) { tops.push_back(g.h[c]); } }
                if (tops.size() > 50) {
                    std::nth_element(tops.begin(), tops.begin() + static_cast<long>(tops.size() * 95 / 100), tops.end());
                    const double top = static_cast<double>(tops[tops.size() * 95 / 100]) - w.p.baseM;
                    sim.K *= clampd(top / (w.p.beltM * 0.80), stage ? 0.9 : 0.8, stage ? 1.1 : 1.25);
                }
                if (stage == 0 && (s == steps / 2 || s == steps - 1)) { rainCells = 256; rain = rainMap(w, g, rainCells); wetten(); }
            }
        }
        if (w.p.iceAgeC > 0.0 && n * 2 >= w.p.cells) {
            glaciate(sim, hold);
            for (int s = 0; s < 2; ++s) { // the rivers since
                sim.step(dt * 0.12, 0.0, layered);
                for (size_t c = 0; c < g.count(); ++c) { if (hold[c] > 0.0f) { g.h[c] += (was[c] - g.h[c]) * hold[c]; } }
            }
        }
        if (w.p.sea) { dryOut(g, 0.8f, 900.0f, 1.8f); }
        float high = -1.0e9f, low = 1.0e9f;
        for (const float h : g.h) { high = std::max(high, h); low = std::min(low, h); }
        std::printf("cells %d: %.0f .. %.0f m, wear %.4g\n", n, static_cast<double>(low), static_cast<double>(high), sim.K);
        std::fflush(stdout);
    }

    // Lakes: where ice lay long it dug the main valleys deeper than their mouths, and they are full now.
    std::vector<float> lakeLevel(sim.g.count(), -1.0e9f);
    if (w.p.sea && w.p.lakes > 0.0) {
        Grid& g = sim.g;
        const River& net = sim.rivers;
        std::vector<uint32_t> main(g.count(), 0xffffffffu);
        for (size_t c = 0; c < g.count(); ++c) {
            const uint32_t d = net.to[c];
            if (d != 0xffffffffu && (main[d] == 0xffffffffu || g.area[main[d]] < g.area[c])) { main[d] = static_cast<uint32_t>(c); }
        }
        std::vector<Vec3d> made;
        const double cell = r * kPi * 0.5 / g.n;
        for (size_t c0 = 0; c0 < g.count(); ++c0) {
            if (g.fixed[c0] || static_cast<double>(g.area[c0]) < 1.2 * w.p.riverKm2 || g.h[c0] < 22.0f) { continue; }
            const Vec3d mouth = g.dir(c0);
            // Many where it was cold or high, few in the warm lowlands.
            const double ice = smoothstep(0.52, 0.78, std::fabs(mouth.z)) + smoothstep(500.0, 1500.0, static_cast<double>(g.h[c0]));
            const double lot = hashToUnit(mix64(static_cast<uint64_t>(c0) * 977u + w.p.seed));
            if (lot > w.p.lakes * (0.006 + 0.075 * saturate(ice)) || w.pinned(mouth) > 0.0) { continue; }
            const double size = 0.35 + 1.4 * hashToUnit(mix64(static_cast<uint64_t>(c0) * 1409u + w.p.seed));
            const double longest = 15000.0 * size;
            bool close = false;
            for (const Vec3d& o : made) { close |= length(o - mouth) * r < 26000.0 + longest; }
            if (close) { continue; }
            const float level = g.h[c0] - 2.2f;
            // Up the valley from its mouth, as long as the floor stays low.
            std::vector<uint32_t> way;
            double run = 0.0;
            for (uint32_t c = main[c0]; c != 0xffffffffu && run < longest; c = main[c]) {
                if (g.h[c] > level + 16.0f + 0.0035f * static_cast<float>(longest) || g.fixed[c] || w.pinned(g.dir(c)) > 0.0) { break; }
                way.push_back(c);
                run += static_cast<double>(g.step(net.to[c], net.way[c]));
            }
            if (run < 2600.0) { continue; }
            made.push_back(mouth);
            const double half = clampd(run * 0.13, 1.25 * cell, 2300.0), deep = 14.0 + 0.045 * half + 30.0 * saturate(ice);
            std::vector<uint32_t> wet;
            for (size_t k = 0; k < way.size(); ++k) {
                const double t = (static_cast<double>(k) + 0.6) / static_cast<double>(way.size());
                const double wide = half * std::pow(std::sin(kPi * std::pow(clampd(t, 0.02, 0.98), 0.8)), 0.55);
                const Vec3d mid = g.dir(way[k]);
                const Vec3d e = normalized(cross(std::fabs(mid.z) < 0.9 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), mid)), o = cross(mid, e);
                const int reach = static_cast<int>(2.6 * wide / cell) + 2;
                for (int y = -2 * reach; y <= 2 * reach; ++y) {
                    for (int x = -2 * reach; x <= 2 * reach; ++x) {
                        const Vec3d at = normalized(mid + (e * x + o * y) * (0.5 * cell / r));
                        const size_t c = g.find(at);
                        const Vec3d d = g.dir(c);
                        const double q = length(d - mid) * r / (wide * (1.0 + 0.75 * fbm(d, r, 3400.0, 3, w.p.seed + 24900u)));
                        if (q >= 1.45 || g.fixed[c]) { continue; }
                        const double floor = q < 1.0 ? -deep * (1.0 - q * q) : 0.36 * wide * (q - 1.0);
                        const float to = level + static_cast<float>(floor);
                        if (c == c0 || c == net.to[c0]) { continue; }
                        if (g.h[c] > to) { g.h[c] = to; }
                        if (g.h[c] < level) { lakeLevel[c] = level; wet.push_back(static_cast<uint32_t>(c)); }
                    }
                }
            }
            // The level is known for two cells round the water as well, so that its sheet reaches under the shore.
            for (int ring = 0; ring < 2; ++ring) {
                const size_t count = wet.size();
                for (size_t q = 0; q < count; ++q) {
                    for (int k = 0; k < 8; ++k) {
                        const size_t c = g.next(wet[q], k);
                        if (lakeLevel[c] > -1.0e8f || g.h[c] < level) { continue; }
                        lakeLevel[c] = level;
                        wet.push_back(static_cast<uint32_t>(c));
                    }
                }
            }
        }
        std::printf("%zu lakes\n", made.size());
    }

    // Loose sand: the winds bring it into the low country and leave it there, level with the lowest rims.
    Grid& g = sim.g;
    const size_t nn = static_cast<size_t>(g.n);
    std::vector<float> sand(g.count(), 0.0f);
    if (w.p.sand > 0.0) {
        Grid wide; // the lie of the land over some twenty kilometres
        wide.lay(64, r);
        parallel(static_cast<int>(wide.count()), [&](int c) {
            const Vec3d d = wide.dir(static_cast<size_t>(c));
            const Vec3d e = normalized(cross(std::fabs(d.z) < 0.9 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), d)), o = cross(d, e);
            double sum = 0.0;
            for (int k = 0; k < 64; ++k) {
                const double a = k * 2.399963, q = std::sqrt((k + 0.5) / 64.0) * 24000.0 / r;
                sum += g.read(g.h, normalized(d + (e * std::cos(a) + o * std::sin(a)) * q));
            }
            wide.h[static_cast<size_t>(c)] = static_cast<float>(sum / 64.0);
        });
        parallel(static_cast<int>(6 * nn), [&](int row) {
            for (size_t c = static_cast<size_t>(row) * nn; c < (static_cast<size_t>(row) + 1) * nn; ++c) {
                const Vec3d d = g.dir(c);
                // Where winds let it settle: broad seas with frayed margins, trails and outliers.
                const Vec3d swept = bent(bent(d, r, 60000.0, 17000.0, w.p.seed + 23010u), r, 14000.0, 5200.0, w.p.seed + 23020u);
                const double lay = fbm(swept, r, 260000.0, 3, w.p.seed + 23000u) + 0.26 * fbm(swept, r, 27000.0, 4, w.p.seed + 23030u);
                const double region = smoothstep(0.06 - 0.42 * w.p.sand, 0.40 - 0.42 * w.p.sand, lay);
                const double lift = static_cast<double>(g.lift[c]);
                const double level = wide.read(wide.h, d) + 30.0 - 260.0 * lift;
                const double deep = level - static_cast<double>(g.h[c]) + 55.0;
                sand[c] = static_cast<float>(region * smoothstep(-40.0, 60.0, deep) * clampd(deep, 0.0, 170.0) * (1.0 - w.pinned(d)));
            }
        });
    }
    int m = g.n; // (the reader halves the cells until it meets this)
    while (m > 1536) { m /= 2; }
    const int every = g.n / m;
    std::vector<uint8_t> marks(static_cast<size_t>(6) * static_cast<size_t>(m) * static_cast<size_t>(m) * 7);
    Grid coarse;
    coarse.lay(rainCells, r);
    parallel(6 * m, [&](int row) {
        const int face = row / m, j = row % m;
        for (int i = 0; i < m; ++i) {
            float area = 0.0f, silt = 0.0f, dune = 0.0f, steep = 0.0f;
            for (int q = 0; q < every * every; ++q) {
                const size_t c = (static_cast<size_t>(face) * nn + static_cast<size_t>(j * every + q / every)) * nn + static_cast<size_t>(i * every + q % every);
                area = std::max(area, g.area[c]);
                silt += g.silt[c] / static_cast<float>(every * every);
                dune += sand[c] / static_cast<float>(every * every);
                const float gx = (g.h[g.next(c, 0)] - g.h[g.next(c, 1)]) / (2.0f * g.step(c, 0)), gy = (g.h[g.next(c, 2)] - g.h[g.next(c, 3)]) / (2.0f * g.step(c, 2));
                steep += std::hypot(gx, gy) / static_cast<float>(every * every);
            }
            const Vec3d d = NatureMap::cellDirection(m, face, i + 0.5, j + 0.5);
            uint8_t* to = &marks[(static_cast<size_t>(row) * static_cast<size_t>(m) + static_cast<size_t>(i)) * 7];
            const auto byte = [](double v) { return static_cast<uint8_t>(saturate(v) * 255.0 + 0.5); };
            to[0] = byte(std::log2(1.0 + static_cast<double>(area) / 0.5) / 17.0);
            to[1] = byte(std::sqrt(static_cast<double>(dune) / 200.0));
            to[2] = byte(static_cast<double>(silt) / 60.0);
            // Rain agrees with what already grows round the settlements, far beyond their own ground: no patch of another climate shows.
            double damp = coarse.read(rain, d), told = 1.0, sum2 = damp;
            for (const Pin& pin : w.pins) {
                const double away = length(d - pin.dir) * r;
                if (away > 330000.0) { continue; }
                const double much = 6.0 * std::exp(-std::pow(away / 85000.0, 2.0));
                sum2 += much * (w.old->climateAt(d, 100.0).moisture - w.old->params().moistureBias);
                told += much;
            }
            damp = sum2 / told;
            to[3] = byte(damp);
            to[4] = byte(0.5 + 0.9 * fbm(bent(d, r, 40000.0, 9000.0, w.p.seed + 23110u), r, 180000.0, 4, w.p.seed + 23100u));
            to[6] = byte(static_cast<double>(steep));
            to[5] = byte(w.p.strata * smoothstep(-0.12, 0.10, fbm(d, r, 210000.0, 3, w.p.seed + 21600u)));
        }
    });
    // Rivers: every channel that drains enough rain, its zigzag along the grid eased into bends.
    std::vector<RiverReach> reaches;
    if (w.p.sea && w.p.riverKm2 > 0.0) {
        const River& net = sim.rivers;
        const float least = static_cast<float>(std::min(w.p.brookKm2, w.p.riverKm2));
        std::vector<Vec3d> at(g.count());
        std::vector<uint32_t> main(g.count(), 0xffffffffu), wetCells;
        for (size_t c = 0; c < g.count(); ++c) {
            if (g.area[c] < least || (g.fixed[c] && g.h[c] < -6.0f)) { continue; }
            wetCells.push_back(static_cast<uint32_t>(c));
            at[c] = g.dir(c);
            const uint32_t d = net.to[c];
            if (d != 0xffffffffu && (main[d] == 0xffffffffu || g.area[main[d]] < g.area[c])) { main[d] = static_cast<uint32_t>(c); }
        }
        for (int pass = 0; pass < 6; ++pass) {
            const std::vector<Vec3d> was(at);
            for (const uint32_t c : wetCells) {
                const uint32_t d = net.to[c], u = main[c];
                if (d == 0xffffffffu || u == 0xffffffffu || length(was[d]) < 0.5) { continue; }
                at[c] = normalized(was[c] * 2.0 + was[d] + was[u]);
            }
        }
        const auto width = [&](uint32_t c) { return static_cast<float>(std::min(140.0, 0.95 * std::pow(static_cast<double>(g.area[c]), 0.44))); };
        const auto drowned = [&](uint32_t c) { return lakeLevel[c] > -1.0e8f && g.h[c] < lakeLevel[c]; };
        const auto water = [&](uint32_t c) { return g.fixed[c] ? 0.0f : drowned(c) ? lakeLevel[c] : std::max(0.0f, g.h[c] - 1.6f - 0.02f * width(c)); };
        const auto fallAlong = [&](uint32_t e) {
            const uint32_t f = net.to[e];
            return f == 0xffffffffu || g.fixed[e] ? 0.0 : static_cast<double>(water(e) - water(f)) / static_cast<double>(g.step(e, net.way[e]));
        };
        // Meanders: loops some eleven times the channel's width, wide on deep gravel and silt, hardly any on a slope. Counted along
        // each river from its spring, so that both sides of every cell's edge agree where in a loop they are.
        struct Bend { double phase = 0.0, loop = 1000.0, swing = 0.0; };
        std::vector<Bend> bends(g.count());
        std::vector<uint32_t> down(wetCells);
        std::sort(down.begin(), down.end(), [&](uint32_t x, uint32_t y) { return g.area[x] != g.area[y] ? g.area[x] < g.area[y] : x < y; });
        for (const uint32_t c : down) {
            Bend& b = bends[c];
            const double wide = 2.0 * static_cast<double>(width(c)), fall = fallAlong(c);
            const double broad = smoothstep(6.0, 28.0, static_cast<double>(g.silt[c])) * (1.0 - smoothstep(0.0012, 0.006, fall));
            // (No two loops alike: some reaches swing wide, some run nearly straight, and the length of a loop changes along the way.)
            const double mood = std::clamp(0.75 + 1.5 * noise(g.dir(c), r, 9000.0, w.p.seed + 24500u) + 1.3 * noise(g.dir(c), r, 2600.0, w.p.seed + 24600u), 0.08, 1.35);
            const double pace = std::clamp(1.15 + 1.3 * noise(g.dir(c), r, 3400.0, w.p.seed + 24700u), 0.72, 1.9);
            b.loop = std::max(850.0, 11.0 * wide) * pace;
            b.swing = std::min(1.2 * r * kPi * 0.5 / g.n, b.loop * lerpd(0.05, 0.27 * mood, broad));
            if (g.fixed[c] || drowned(c)) { b.swing = 0.0; }
            const uint32_t d = net.to[c];
            if (d != 0xffffffffu && main[d] == c) { bends[d].phase = b.phase + static_cast<double>(g.step(c, net.way[c])) / b.loop; }
        }
        const auto nodeWay = [&](uint32_t c) {
            const uint32_t u = main[c], d = net.to[c];
            const Vec3d mid = at[c], back = u == 0xffffffffu ? mid : at[u], on = d == 0xffffffffu || length(at[d]) < 0.5 ? mid * 2.0 - back : at[d];
            return on - back;
        };
        for (const uint32_t c : wetCells) {
            const uint32_t d = net.to[c];
            if (d == 0xffffffffu || g.fixed[c] || (drowned(c) && drowned(d))) { continue; }
            Vec3d end = at[d];
            if (length(end) < 0.5) { end = g.dir(d); }
            const float waterA = water(c), waterB = std::min(waterA, water(d));
            const float source = main[c] == 0xffffffffu ? 0.25f : 1.0f; // a spring, not a full stream from nowhere
            const float wideA = width(c) * source, wideB = std::max(width(c), g.fixed[d] ? width(c) : width(d));
            const bool main1 = main[d] == c;
            // A curve through the middles of the cells (Catmull-Rom), so no bend has a corner.
            const uint32_t before = main[c], after = net.to[d];
            const Vec3d p0 = before == 0xffffffffu ? at[c] * 2.0 - end : at[before];
            const Vec3d p3 = after == 0xffffffffu || length(at[after]) < 0.5 ? end * 2.0 - at[c] : at[after];
            const auto curve = [&](double t) {
                return at[c] + ((end - p0) * 0.5 + ((p0 * 2.0 - at[c] * 5.0 + end * 4.0 - p3) * 0.5 + (at[c] * 3.0 - p0 - end * 3.0 + p3) * (0.5 * t)) * t) * t;
            };
            const Vec3d startWay = end - p0, endWay = p3 - at[c];
            const Bend& from = bends[c]; const Bend& to = bends[d];
            const double turns = static_cast<double>(g.step(c, net.way[c])) / from.loop;
const int parts = from.swing > 0.10 * from.loop ? std::clamp(static_cast<int>(std::ceil(turns * (width(c) > 14.0f ? 14.0 : 9.0))), 2, 14) : g.area[c] < 40.0f ? 1 : 2;
            const auto offset = [&](const Bend& b, double phase, double swing, const Vec3d& here, const Vec3d& way) {
                (void)b;
                const Vec3d ahead = normalized(way - here * dot(way, here)), side = cross(here, ahead);
                // (Loops lean over their own necks, as real ones do.)
                return (side * std::sin(2.0 * kPi * phase) - ahead * (0.42 * std::sin(4.0 * kPi * phase))) * (swing / r);
            };
            Vec3d last;
            for (int k = 0; k <= parts; ++k) {
                const double x = static_cast<double>(k) / parts;
                const float half = lerpd(static_cast<double>(wideA), static_cast<double>(wideB), x) > 0.0 ? static_cast<float>(lerpd(static_cast<double>(wideA), static_cast<double>(wideB), x)) : 0.0f;
                const float full = static_cast<float>(lerpd(static_cast<double>(width(c)), static_cast<double>(g.fixed[d] ? width(c) : width(d)), x));
                Vec3d here = normalized(curve(x));
                const Vec3d way = startWay * (1.0 - x) + endWay * x;
                if (main1) { here = normalized(here + offset(from, from.phase + turns * x, lerpd(from.swing, to.swing, x), here, way)); }
                else { // it ends in another river, at that one's own bend
                    const double into = smoothstep(0.0, 1.0, x);
                    const Vec3d theirs = main[d] == 0xffffffffu || length(at[d]) < 0.5 ? Vec3d() : offset(to, to.phase, to.swing, at[d], nodeWay(d));
                    here = normalized(here + offset(from, from.phase + turns * x, from.swing, here, way) * (1.0 - into) + theirs * into);
                }
                (void)full;
                if (k > 0) {
                    RiverReach q;
                    q.a[0] = static_cast<float>(last.x); q.a[1] = static_cast<float>(last.y); q.a[2] = static_cast<float>(last.z);
                    q.b[0] = static_cast<float>(here.x); q.b[1] = static_cast<float>(here.y); q.b[2] = static_cast<float>(here.z);
                    const float x0 = static_cast<float>(k - 1) / parts;
                    q.waterA = waterA + (waterB - waterA) * x0; q.waterB = waterA + (waterB - waterA) * static_cast<float>(x);
                    q.halfWidthA = wideA + (wideB - wideA) * x0; q.halfWidthB = half;
                    reaches.push_back(q);
                }
                last = here;
            }
        }
        std::printf("%zu river reaches\n", reaches.size());
    }
    std::vector<LakeCell> lakes;
    for (size_t c = 0; c < lakeLevel.size(); ++c) { if (lakeLevel[c] > -1.0e8f) { lakes.push_back({static_cast<uint32_t>(c), lakeLevel[c]}); } }
    std::printf("%zu lake cells\n", lakes.size());
    if (!NatureMap::save(argv[2], w.p, g.h, marks, m, reaches, lakes)) { std::fprintf(stderr, "could not write %s\n", argv[2]); return 1; }
    std::printf("%s written\n", argv[2]);
    return 0;
}
