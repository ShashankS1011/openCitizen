#include "PlanetCloudMap.h"

#include <algorithm>

namespace planet {
namespace {

struct F3 {
    float x, y, z;
};
inline F3 operator+(F3 a, F3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline F3 operator-(F3 a, F3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline F3 operator*(F3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
inline float dot3(F3 a, F3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline F3 cross3(F3 a, F3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline F3 unit3(F3 a) { return a * (1.f / std::sqrt(std::max(1.e-20f, dot3(a, a)))); }
inline F3 f3(const Vec3d& a) { return {static_cast<float>(a.x), static_cast<float>(a.y), static_cast<float>(a.z)}; }

inline float sat(float v) { return v < 0.f ? 0.f : (v > 1.f ? 1.f : v); }
inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
inline float ramp(float a, float b, float v) {
    const float t = sat((v - a) / (b - a));
    return t * t * (3.f - 2.f * t);
}
inline float bell(float v) { return std::exp(-v * v); }

inline uint32_t mixBits(uint32_t v) {
    v ^= v >> 16;
    v *= 0x7feb352du;
    v ^= v >> 15;
    v *= 0x846ca68bu;
    return v ^ (v >> 16);
}
inline uint32_t cellKey(int x, int y, int z, uint32_t seed) {
    return mixBits(static_cast<uint32_t>(x) * 0x9e3779b1u ^ mixBits(static_cast<uint32_t>(y) * 0x85ebca77u ^ mixBits(static_cast<uint32_t>(z) * 0xc2b2ae3du ^ seed)));
}
inline float unitOf(uint32_t bits) { return static_cast<float>(bits >> 8) * (1.f / 16777216.f); }

inline float slopeDot(uint32_t h, float x, float y, float z) {
    // Twelve edge directions: cheap, and free of the axis-aligned streaks of value noise.
    switch (h & 15u) {
    case 0: case 12: return x + y;
    case 1: case 13: return y - x;
    case 2: return x - y;
    case 3: return -x - y;
    case 4: return x + z;
    case 5: return z - x;
    case 6: return x - z;
    case 7: return -x - z;
    case 8: return y + z;
    case 9: case 14: return z - y;
    case 10: return y - z;
    default: return -y - z;
    }
}

// Gradient noise, about -1..1.
float grad(F3 p, uint32_t seed) {
    const float fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z);
    const int ix = static_cast<int>(fx), iy = static_cast<int>(fy), iz = static_cast<int>(fz);
    const float x = p.x - fx, y = p.y - fy, z = p.z - fz;
    const float u = x * x * x * (x * (x * 6.f - 15.f) + 10.f);
    const float v = y * y * y * (y * (y * 6.f - 15.f) + 10.f);
    const float w = z * z * z * (z * (z * 6.f - 15.f) + 10.f);
    auto corner = [&](int i, int j, int k) {
        return slopeDot(cellKey(ix + i, iy + j, iz + k, seed), x - static_cast<float>(i), y - static_cast<float>(j), z - static_cast<float>(k));
    };
    const float a = mixf(mixf(corner(0, 0, 0), corner(1, 0, 0), u), mixf(corner(0, 1, 0), corner(1, 1, 0), u), v);
    const float b = mixf(mixf(corner(0, 0, 1), corner(1, 0, 1), u), mixf(corner(0, 1, 1), corner(1, 1, 1), u), v);
    return mixf(a, b, w);
}

float fbm(F3 p, int octaves, uint32_t seed, float gain = .5f) {
    float sum = 0.f, amp = 1.f, norm = 0.f;
    for (int i = 0; i < octaves; ++i) {
        sum += amp * grad(p, seed + static_cast<uint32_t>(i) * 101u);
        norm += amp;
        amp *= gain;
        p = {p.y * 2.03f + 7.1f, p.z * 2.03f + 3.7f, p.x * 2.03f + 9.2f};
    }
    return sum / norm;
}

// Distance to the nearest and the second nearest of scattered points, cell size one.
void cells(F3 p, uint32_t seed, float& first, float& second) {
    const float fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z);
    const int ix = static_cast<int>(fx), iy = static_cast<int>(fy), iz = static_cast<int>(fz);
    const F3 r = {p.x - fx, p.y - fy, p.z - fz};
    float a = 9.f, b = 9.f;
    for (int k = -1; k <= 1; ++k) {
        for (int j = -1; j <= 1; ++j) {
            for (int i = -1; i <= 1; ++i) {
                const uint32_t h = cellKey(ix + i, iy + j, iz + k, seed);
                const F3 d = {static_cast<float>(i) + unitOf(h) - r.x, static_cast<float>(j) + unitOf(mixBits(h ^ 0x51u)) - r.y,
                              static_cast<float>(k) + unitOf(mixBits(h ^ 0xa3u)) - r.z};
                const float d2 = dot3(d, d);
                if (d2 < a) { b = a; a = d2; }
                else if (d2 < b) { b = d2; }
            }
        }
    }
    first = std::sqrt(a);
    second = std::sqrt(b);
}

// Weather has a size of its own: a low is a few hundred kilometres across on any world, a bigger world only has more of them.
constexpr double kDrawnAtM = 640000.; // the radius the recipe's numbers below are written for

constexpr int kFlow = 256;          // cells across a face of the wind table
constexpr int kFlowRow = kFlow + 1; // values stand on the corners, so that two faces share those on their edge and no seam shows
constexpr int kTrace = 256;         // cells across a face of the grid the air is followed on, corners included in the next
constexpr int kTraceRow = kTrace + 1;

} // namespace

bool CloudClimate::operator==(const CloudClimate& o) const {
    return seed == o.seed && radiusM == o.radiusM && humidity == o.humidity && fronts == o.fronts && storms == o.storms &&
           decks == o.decks && fair == o.fair && cirrus == o.cirrus && swirl == o.swirl && lows == o.lows && lowSize == o.lowSize &&
           belts == o.belts && dust == o.dust && dustTails == o.dustTails && hurricaneM == o.hurricaneM && hurricane.x == o.hurricane.x &&
           hurricane.y == o.hurricane.y && hurricane.z == o.hurricane.z;
}

Vec3d CloudMap::cubeDirection(int face, double s, double t) {
    switch (face) {
    case 0: return normalized(Vec3d(1., -t, -s));
    case 1: return normalized(Vec3d(-1., -t, s));
    case 2: return normalized(Vec3d(s, 1., t));
    case 3: return normalized(Vec3d(s, -1., -t));
    case 4: return normalized(Vec3d(s, -t, 1.));
    default: return normalized(Vec3d(-s, -t, -1.));
    }
}

int CloudMap::cubeFace(const Vec3d& d, double& s, double& t) {
    const double ax = std::abs(d.x), ay = std::abs(d.y), az = std::abs(d.z);
    if (ax >= ay && ax >= az) {
        const double m = 1. / std::max(ax, 1.e-12);
        s = (d.x > 0. ? -d.z : d.z) * m;
        t = -d.y * m;
        return d.x > 0. ? 0 : 1;
    }
    if (ay >= az) {
        const double m = 1. / std::max(ay, 1.e-12);
        s = d.x * m;
        t = (d.y > 0. ? d.z : -d.z) * m;
        return d.y > 0. ? 2 : 3;
    }
    const double m = 1. / std::max(az, 1.e-12);
    s = (d.z > 0. ? d.x : -d.x) * m;
    t = -d.y * m;
    return d.z > 0. ? 4 : 5;
}

CloudMap::CloudMap(const CloudClimate& climate) : set(climate), grown(static_cast<float>(std::max(.4, climate.radiusM / kDrawnAtM))) {
    // Lows sit along the wandering jet of each hemisphere, spaced unevenly; between them, weaker highs nearer the tropics.
    const int count = std::max(0, static_cast<int>(std::lround(set.lows * grown)));
    for (int half = 0; half < 2; ++half) {
        const double side = half == 0 ? 1. : -1.;
        for (int i = 0; i < count; ++i) {
            const uint32_t h = mixBits(set.seed * 977u + static_cast<uint32_t>(half * 64 + i) * 0x9e37u);
            const double a = unitOf(h), b = unitOf(mixBits(h ^ 0x77u)), c = unitOf(mixBits(h ^ 0x1c3u)), d = unitOf(mixBits(h ^ 0x9d1u));
            const double lon = 2. * kPi * (i + .75 * (a - .5)) / count + .7 * half;
            const double lat = side * (.70 + .42 * (b - .5));
            const double radius = set.lowSize / grown * (.42 + .95 * c * c + .28 * d);
            lows.push_back({Vec3d(std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)), radius,
                            side * set.swirl * (.62 + .75 * d) * radius});
            if (i % 2 == 0) {
                const double lon2 = lon + kPi / count;
                const double lat2 = side * (.42 + .20 * (c - .5));
                lows.push_back({Vec3d(std::cos(lat2) * std::cos(lon2), std::cos(lat2) * std::sin(lon2), std::sin(lat2)), radius * 1.7,
                                -side * set.swirl * .20 * radius});
            }
        }
    }
    flow.resize(static_cast<size_t>(6 * kFlowRow * kFlowRow));
    origins.resize(static_cast<size_t>(6 * kTraceRow * kTraceRow));
    if (set.dust > 0.) { dusty.resize(origins.size()); }
    for (int face = 0; face < 6; ++face) {
        for (int y = 0; y < kFlowRow; ++y) {
            for (int x = 0; x < kFlowRow; ++x) {
                const Vec3d d = cubeDirection(face, x * 2. / kFlow - 1., y * 2. / kFlow - 1.);
                flow[static_cast<size_t>((face * kFlowRow + y) * kFlowRow + x)] = toFloat(windAt(d));
            }
        }
    }
}

Vec3d CloudMap::windAt(const Vec3d& at) const {
    const F3 p = f3(at);
    // Belts: easterlies round the middle, a westerly jet in each hemisphere that wanders north and south.
    const float wander = .16f * grad(p * 1.7f, set.seed + 11u) + .09f * grad(p * 3.6f, set.seed + 12u);
    const float lat = std::asin(std::max(-1.f, std::min(1.f, p.z))) + wander;
    const float belts = static_cast<float>(set.belts);
    const float u = belts * (-.20f * bell(lat / .27f) + .46f * bell((std::fabs(lat) - .80f) / .25f) - .10f * bell((std::fabs(lat) - 1.35f) / .2f));
    const F3 axis = {0.f, 0.f, 1.f};
    F3 v = cross3(axis, p) * u;
    // Lows and highs.
    for (const Low& low : lows) {
        const F3 c = f3(low.at);
        const F3 off = p - c;
        const float d2 = dot3(off, off);
        const float r = static_cast<float>(low.radius);
        if (d2 > 14.f * r * r) { continue; }
        const float x = std::sqrt(d2) / r;
        const float speed = static_cast<float>(low.speed) * 2.f * 6.0f * x / (1.f + 2.2f * x * x) * std::exp(-x * x * .17f);
        const F3 round = cross3(c, p);
        const float m = std::sqrt(std::max(1.e-12f, dot3(round, round)));
        v = v + round * (speed / m);
        // Air spirals inwards a little.
        v = v - unit3(off) * (std::fabs(speed) * .16f * (low.speed * low.at.z > 0. ? 1.f : -1.f));
    }
    // Eddies: the curl of a potential, so they stir without gathering.
    auto stir = [&](float frequency, float strength, uint32_t seed) {
        const float e = .35f / frequency;
        const F3 q = p * frequency;
        const float f = e * frequency;
        const float n = grad(q, seed);
        const F3 g = {(grad({q.x + f, q.y, q.z}, seed) - n) / e, (grad({q.x, q.y + f, q.z}, seed) - n) / e, (grad({q.x, q.y, q.z + f}, seed) - n) / e};
        v = v + cross3(p, g) * strength;
    };
    const float s = static_cast<float>(.35 + .65 * set.swirl);
    stir(3.1f * grown, .085f / grown * s, set.seed + 21u);
    stir(7.3f * grown, .033f / grown * s, set.seed + 22u);
    stir(17.f * grown, .0070f / grown * s, set.seed + 23u);
    stir(38.f * grown, .0020f / grown * s, set.seed + 24u);
    v = v - p * dot3(v, p);
    return {v.x, v.y, v.z};
}

Vec3f CloudMap::flowAt(const Vec3f& p) const {
    double s, t;
    const int face = cubeFace(toDouble(p), s, t);
    const float fx = static_cast<float>((s + 1.) * .5 * kFlow), fy = static_cast<float>((t + 1.) * .5 * kFlow);
    const int x = std::max(0, std::min(kFlow - 1, static_cast<int>(fx))), y = std::max(0, std::min(kFlow - 1, static_cast<int>(fy)));
    const float u = fx - static_cast<float>(x), v = fy - static_cast<float>(y);
    const Vec3f* row = &flow[static_cast<size_t>((face * kFlowRow + y) * kFlowRow + x)];
    const Vec3f &a = row[0], &b = row[1], &c = row[kFlowRow], &d = row[kFlowRow + 1];
    const float wa = (1.f - u) * (1.f - v), wb = u * (1.f - v), wc = (1.f - u) * v, wd = u * v;
    Vec3f out;
    out.x = a.x * wa + b.x * wb + c.x * wc + d.x * wd;
    out.y = a.y * wa + b.y * wb + c.y * wc + d.y * wd;
    out.z = a.z * wa + b.z * wb + c.z * wc + d.z * wd;
    return out;
}

Vec3d CloudMap::wind(const Vec3d& p) const {
    return toDouble(flowAt(toFloat(p)));
}

CloudTexel CloudMap::at(const Vec3d& direction) const {
    const Vec3f here = toFloat(direction);
    return paint(here, trace(here));
}

CloudMap::Origin CloudMap::trace(const Vec3f& start) const {
    const F3 here = {start.x, start.y, start.z};
    // Where did this air come from? Fine structure is young, broad structure old, so nothing is drawn out thinner than it lives.
    F3 path = here, young = here, middle = here;
    constexpr int kSteps = 20;
    constexpr float kStep = 1.f / kSteps;
    for (int i = 0; i < kSteps; ++i) {
        const Vec3f v0 = flowAt({path.x, path.y, path.z});
        const F3 half = unit3(path - F3{v0.x, v0.y, v0.z} * (.5f * kStep));
        const Vec3f v1 = flowAt({half.x, half.y, half.z});
        path = unit3(path - F3{v1.x, v1.y, v1.z} * kStep);
        if (i == 2) { young = path; }
        if (i == 8) { middle = path; }
    }
    return {{young.x, young.y, young.z}, {middle.x, middle.y, middle.z}, {path.x, path.y, path.z}};
}

CloudTexel CloudMap::paint(const Vec3f& start, const Origin& from) const {
    const F3 here = {start.x, start.y, start.z};
    const F3 young = {from.young.x, from.young.y, from.young.z}, middle = {from.middle.x, from.middle.y, from.middle.z},
             old = {from.old.x, from.old.y, from.old.z};
    const uint32_t seed = set.seed;
    const float lat = std::asin(std::max(-1.f, std::min(1.f, old.z)));
    const float side = std::fabs(lat);

    // Texture at three ages. The map stops at a few kilometres: finer breaks are the renderer's own.
    const float broad = fbm(old * 2.3f, 3, seed + 31u);
    const float sheets = fbm(old * (6.5f * grown), 3, seed + 32u);
    const float bands = fbm(middle * (17.f * grown), 3, seed + 33u);
    const float grain = fbm(young * (48.f * grown), 2, seed + 34u);
    const float wisp = fbm(old * (26.f * grown), 3, seed + 36u, .6f);
    const float rough = .68f * bands + .32f * grain;

    CloudTexel out;
    const float humid = static_cast<float>(set.humidity);

    // The polar front: a wandering line where cold air meets warm. The lows wind it up. Read from air of middling age: the oldest
    // has been folded over so often that a band hundreds of kilometres wide would come out as a thread.
    const F3 aged = unit3(old * .45f + middle * .55f);
    const float sideAged = std::fabs(std::asin(std::max(-1.f, std::min(1.f, aged.z))));
    const float frontLat = .74f + .20f * grad(aged * 1.9f, seed + 41u) + .05f * grad(aged * (5.3f * grown), seed + 42u);
    const float across = sideAged - frontLat; // positive on the cold side
    const float alive = ramp(-.30f, .16f, grad(old * 2.7f, seed + 43u) + .25f * broad);
    const float width = (.088f + .040f * sheets) / grown;
    const float warmEdge = across < 0.f ? 1.9f : .80f; // sharp behind, long and thin ahead
    const float front = static_cast<float>(set.fronts) * alive * bell(across / (width * warmEdge));

    // Round each low a comma of cloud: a thick head on the side of the pole, one long tail, and a dry slot wound in between.
    float comma = 0.f, slot = 0.f;
    for (const Low& low : lows) {
        if (low.speed * low.at.z <= 0.) { continue; } // highs have none
        const F3 c = f3(low.at);
        const F3 off = here - c;
        const float r = std::sqrt(dot3(off, off)) / static_cast<float>(low.radius);
        if (r > 2.4f) { continue; }
        const F3 east = unit3(cross3({0.f, 0.f, 1.f}, c)), north = cross3(c, east);
        const float hand = low.at.z > 0. ? 1.f : -1.f;
        const float turn = std::atan2(dot3(off, north) * hand, dot3(off, east)); // the pole is up in both hemispheres
        const float wound = turn + 1.55f * std::log(r + .12f) + .55f * sheets + .30f * bands - .5f;
        const float arm = .5f + .5f * std::cos(wound);
        const float reach = ramp(.03f, .16f, r) * (1.f - ramp(1.15f, 2.3f, r + .35f * sheets));
        comma = std::max(comma, reach * ramp(.46f, .86f, arm + .16f * rough) * (1.05f - .28f * r));
        slot = std::max(slot, reach * ramp(.50f, .95f, 1.f - arm) * (1.f - ramp(.7f, 1.5f, r)));
    }
    comma *= static_cast<float>(std::min(1., set.fronts));

    // Tropical storms gather where the winds of both hemispheres meet.
    const float meet = lat - (.045f + .10f * grad(old * 1.6f, seed + 44u));
    const float gather = bell(meet / .15f);
    const float clusters = ramp(-.02f, .52f, .60f * grad(middle * (9.5f * grown), seed + 45u) + .30f * grad(middle * (21.f * grown), seed + 46u) + .30f * broad + .12f);
    float storm = static_cast<float>(set.storms) * gather * clusters;
    // Squall lines on the warm side of a front.
    const float squall = bell((across + .085f / grown) / (.022f / grown)) * ramp(.02f, .42f, grad(old * (6.1f * grown), seed + 47u));
    storm = std::max(storm, static_cast<float>(set.storms * set.fronts) * .9f * squall);

    // Dry belts under the sinking air; decks of stratocumulus over their cool side, scattered cumulus elsewhere.
    const float dry = bell((side - .42f) / .17f);
    const float deckPlace = ramp(.02f, .40f, grad(old * 1.5f, seed + 48u) + .30f * dry) * bell((side - .40f) / .26f);
    const float coldAir = ramp(.05f, .16f, across * grown) * (1.f - ramp(.34f, .62f, across * grown));
    float first, second;
    cells(young * (34.f * grown) + F3{bands, grain, sheets} * .30f, seed + 51u, first, second);
    const float seam = ramp(.0f, .34f, second - first); // 1 in the middle of a cell, 0 where cells meet
    const float deck = static_cast<float>(set.decks) * ramp(.10f, .62f, deckPlace + .38f * sheets + .16f * bands) * (.66f + .34f * seam);
    const float polar = static_cast<float>(set.decks) * ramp(1.00f, 1.30f, side + .10f * sheets) * ramp(-.35f, .25f, sheets) * .8f;

    // Cumulus fields: over moist ground, gathered in patches and streets; behind a front, rings of showers round clear middles.
    const float field = ramp(-.40f, .40f, broad + .55f * sheets - .40f * dry + (humid - .5f) * .9f);
    const float fair = static_cast<float>(set.fair) * field * (.30f + .70f * ramp(-.38f, .40f, bands + .5f * grain));
    const float cellsBehind = static_cast<float>(set.fair * set.fronts) * coldAir * alive * (.18f + .82f * (1.f - seam));

    // Broad moist air that belongs to none of these.
    const float moist = ramp(.04f, .66f, .78f * broad + .52f * sheets + .22f * rough + (humid - .5f) * 1.5f - .30f * dry);

    const float system = std::max(front * (1.f - .75f * slot), comma);
    const float banded = sat(system * (1.02f + .75f * rough));
    float layered = std::max(banded, .78f * moist * (1.f - .8f * slot) * ramp(-.60f, .25f, rough));
    const float flat = std::max(deck, polar);
    const float cellular = std::max(.50f * fair, .62f * cellsBehind);
    const float towers = sat(storm * (1.08f + .35f * rough));
    // Summed like chances, so one kind of cloud passes into the next without a seam.
    const float clear = (1.f - layered) * (1.f - .88f * sat(flat)) * (1.f - cellular) * (1.f - .95f * towers);
    out.cover = sat((1.f - clear) * (.80f + .42f * humid));

    // How high it is built: each kind counts by its share.
    const float wl = layered * layered, wf = flat * flat, wc = cellular * cellular, wt = 2.6f * towers * towers;
    const float sum = wl + wf + wc + wt + 1.e-4f;
    const float frontHigh = .40f + .34f * system + .10f * sheets;
    const float fairHigh = .33f + .07f * sheets;
    out.height = sat((wl * frontHigh + wf * .08f + wc * fairHigh + wt * (.62f + .38f * storm) + 1.e-4f * .3f) / sum);
    out.rain = sat(std::max(1.1f * ramp(.50f, .95f, storm + .10f * bands), .80f * ramp(.62f, 1.05f, system * (1.f + .35f * bands))));

    // Ice: blown off storm tops and ahead of the fronts, combed out along the jet.
    const float comb = ramp(-.26f, .46f, wisp + .35f * bands);
    const float ahead = bell((across + .11f / grown) / (.10f / grown)) * alive;
    const float veil = ramp(.02f, .60f, .8f * grad(old * (3.3f * grown), seed + 53u) + .5f * sheets + .12f);
    const float shield = ramp(.42f, 1.02f, system + .22f * sheets + .12f * bands);
    out.cirrus = sat(static_cast<float>(set.cirrus) * (1.45f * shield + .85f * ahead * comb + .72f * veil * comb + .62f * ramp(.05f, .7f, gather * (clusters + .2f)) * (.4f + .6f * comb)));

    if (set.hurricane.x * set.hurricane.x + set.hurricane.y * set.hurricane.y + set.hurricane.z * set.hurricane.z > .5) {
        const F3 eye = f3(set.hurricane);
        const F3 off = here - eye;
        const float r = std::sqrt(dot3(off, off)) * static_cast<float>(set.radiusM / set.hurricaneM);
        if (r < 1.35f) {
            const F3 pole = std::fabs(eye.z) > .99f ? F3{1.f, 0.f, 0.f} : F3{0.f, 0.f, 1.f};
            const F3 east = unit3(cross3(pole, eye)), north = cross3(eye, east);
            const float spin = eye.z >= 0.f ? 1.f : -1.f;
            const float a = std::atan2(dot3(off, north), dot3(off, east)) * spin;
            // Two rain bands on a logarithmic spiral, broken up by the same eddies as the rest.
            const float lean = .10f * std::sin(a - .8f) * ramp(.12f, .5f, r); // the shield is heavier on one side
            const float wind = a + 3.1f * std::log(r + .06f) + .55f * bands + .35f * sheets;
            const float arms = .5f + .5f * std::sin(2.f * wind + 1.4f * sheets);
            const float thin = .5f + .5f * std::sin(5.f * wind + 2.6f * bands);
            // The wall of the eye is no circle: small whirls run round it and dent it (the same line in cloud_density.hlsl).
            const float dent = 1.f + .080f * std::sin(2.f * a + .6f) + .060f * std::sin(3.f * a + 2.1f) + .040f * std::sin(5.f * a + .9f) + .025f * std::sin(8.f * a + 4.f);
            const float eyeEdge = ramp(.052f, .082f, r / dent + .006f * bands);
            const float core = 1.f - ramp(.16f, .46f, r + lean + .12f * bands + .05f * rough);
            const float edge = 1.f - ramp(.46f, 1.12f, r + lean + .22f * sheets + .16f * bands);
            // The bands show in the thick of it too: the gaps between them are lower and thinner.
            const float body = sat(core * (.62f + .42f * arms + .12f * thin) + edge * (-.02f + .74f * arms * arms + .34f * thin + .85f * rough));
            const float amount = eyeEdge * body;
            const float keep = ramp(.80f, 1.30f, r + .10f * sheets);
            out.cover = mixf(sat(amount), out.cover, keep);
            out.height = mixf(sat(.42f + core * eyeEdge * (.32f + .24f * arms) + .26f * arms * edge), out.height, keep);
            out.rain = mixf(sat(eyeEdge * (core * (.35f + .8f * arms) + .8f * edge * ramp(.55f, .95f, arms))), out.rain, keep);
            out.cirrus = mixf(sat(eyeEdge * edge * (.35f + .5f * comb)), out.cirrus, keep);
        }
    }

    if (set.dust > 0.) {
        // (Where the coarse grid has none round about there is none to work out.)
        out.rain = followed && set.dustTails && dustNear(start) <= 0.f ? 0.f : dustAt(from);
        out.height = 1.f; // all of it boils, unless trail() tells the front from what lies behind it
    }
    return out;
}

// Raised dust: long plumes torn off along the wind, thick behind a dust front, clear elsewhere.
float CloudMap::dustAt(const Origin& from) const {
    const F3 middle = {from.middle.x, from.middle.y, from.middle.z}, old = {from.old.x, from.old.y, from.old.z};
    const uint32_t seed = set.seed;
    const float broad = fbm(old * 2.3f, 3, seed + 31u), sheets = fbm(old * (6.5f * grown), 3, seed + 32u);
    const float bands = fbm(middle * (17.f * grown), 3, seed + 33u), wisp = fbm(old * (26.f * grown), 3, seed + 36u, .6f);
    const F3 aged = unit3(old * .45f + middle * .55f);
    const float sideAged = std::fabs(std::asin(std::max(-1.f, std::min(1.f, aged.z))));
    const float across = sideAged - (.74f + .20f * grad(aged * 1.9f, seed + 41u) + .05f * grad(aged * (5.3f * grown), seed + 42u));
    const float alive = ramp(-.30f, .16f, grad(old * 2.7f, seed + 43u) + .25f * broad);
    const float plumes = ramp(.0f, .62f, .55f * wisp + .55f * sheets + .5f * broad);
    const float wall = bell((across + .06f / grown) / (.045f / grown)) * alive;
    const float raised = sat(static_cast<float>(set.dust) * std::max(plumes * ramp(-.1f, .4f, broad), 1.1f * wall * (.7f + .5f * bands)));
    // A little dust is haze, which the air has already. Drawn as a cloud every weak spot stood on the plain as a puff of its own.
    return raised * ramp(.26f, .50f, raised);
}

float CloudMap::dustNear(const Vec3f& p) const {
    double s, t;
    const int face = cubeFace(toDouble(p), s, t);
    const float fx = static_cast<float>((s + 1.) * .5 * kTrace), fy = static_cast<float>((t + 1.) * .5 * kTrace);
    const int x = std::max(0, std::min(kTrace - 1, static_cast<int>(fx))), y = std::max(0, std::min(kTrace - 1, static_cast<int>(fy)));
    const float u = fx - static_cast<float>(x), v = fy - static_cast<float>(y);
    const float* row = &dusty[static_cast<size_t>((face * kTraceRow + y) * kTraceRow + x)];
    return (row[0] * (1.f - u) + row[1] * u) * (1.f - v) + (row[kTraceRow] * (1.f - u) + row[kTraceRow + 1] * u) * v;
}

// The storms travel east. Their front is steep and boils; behind it the dust sinks and is drawn out in long streaks over tens of kilometres.
// The height of the texel, of no use on a world without heaps, tells how much of a front there is here.
void CloudMap::trail(const Vec3f& start, CloudTexel& out) const {
    const F3 here = {start.x, start.y, start.z}, east = unit3(cross3(F3{0.f, 0.f, 1.f}, here) + F3{0.f, 1.e-5f, 0.f}), north = cross3(here, east);
    const float km = static_cast<float>(1000. / set.radiusM);
    const float sway = .55f * grad(here * (5.f * grown), set.seed + 61u) + .25f * grad(here * (14.f * grown), set.seed + 62u);
    const F3 down = unit3(east + north * sway);
    const auto at = [&](float alongKm, float asideKm) {
        const F3 p = unit3(here + down * (alongKm * km) + north * (asideKm * km));
        Vec3f q; q.x = p.x; q.y = p.y; q.z = p.z;
        return dustNear(q);
    };
    // A thread of dust a kilometre wide is no storm: what has nothing beside it is left out.
    const float beside = .25f * (at(5.f, 5.f) + at(-5.f, 5.f) + at(5.f, -5.f) + at(-5.f, -5.f));
    const float body = out.rain * ramp(.08f, .34f, beside);
    // (Summed, not the greatest of them: single threads would come out as rows of dots.)
    float sum = 0.f, weight = 0.f;
    for (float d = 3.f; d < 90.f; d *= 1.27f) {
        const float share = std::exp(-d / 40.f) * d;
        sum += share * at(d, .22f * d * ((static_cast<int>(d * 7.f) & 1) != 0 ? .4f : -.4f));
        weight += share;
    }
    if (sum <= 0.f && body <= 0.f) { out.rain = 0.f; return; }
    float tail = ramp(.04f, .48f, sum / weight);
    // Steep where it runs out ahead or to either side, but not towards its tail.
    const float ahead = std::min(std::max(at(6.f, 0.f), at(12.f, 0.f)), std::min(std::max(at(1.f, 3.5f), at(1.f, 6.f)), std::max(at(1.f, -3.5f), at(1.f, -6.f))));
    // Long streaks along the wind, a few kilometres from one to the next.
    const float aside = std::asin(std::max(-1.f, std::min(1.f, here.z))) / km - sway * 9.f;
    const float streak = .62f * grad({here.x / (90.f * km), here.y / (90.f * km), aside / 11.f}, set.seed + 63u)
                       + .38f * grad({here.x / (45.f * km), here.y / (45.f * km), aside / 4.2f}, set.seed + 64u);
    tail *= .70f * ramp(-.60f, .40f, streak);
    out.height = ramp(.30f, .75f, 1.f - ahead / std::max(.30f, body)) * ramp(.05f, .30f, body);
    out.rain = std::max(body, tail);
}

void CloudMap::prepare(int slice, int slices) {
    for (int i = slice; i < 6 * kTraceRow; i += slices) {
        const int face = i / kTraceRow, y = i % kTraceRow;
        for (int x = 0; x < kTraceRow; ++x) {
            const Vec3f at = toFloat(cubeDirection(face, 2. * x / kTrace - 1., 2. * y / kTrace - 1.));
            Origin& came = origins[static_cast<size_t>(i * kTraceRow + x)];
            came = trace(at);
            if (!dusty.empty()) { dusty[static_cast<size_t>(i * kTraceRow + x)] = dustAt(came); }
        }
    }
    followed = true;
}

void CloudMap::row(int face, int y, int size, uint8_t* rgba) const {
    const double t = (y + .5) * 2. / size - 1.;
    const float gy = static_cast<float>((y + .5) * kTrace / size);
    const int iy = std::min(kTrace - 1, static_cast<int>(gy));
    const float v = gy - static_cast<float>(iy);
    for (int x = 0; x < size; ++x) {
        const Vec3d d = cubeDirection(face, (x + .5) * 2. / size - 1., t);
        CloudTexel c;
        if (!followed) { c = at(d); }
        else {
            const float gx = static_cast<float>((x + .5) * kTrace / size);
            const int ix = std::min(kTrace - 1, static_cast<int>(gx));
            const float u = gx - static_cast<float>(ix);
            const Origin* o = &origins[static_cast<size_t>((face * kTraceRow + iy) * kTraceRow + ix)];
            const float a = (1.f - u) * (1.f - v), b = u * (1.f - v), e = (1.f - u) * v, f = u * v;
            const auto mean = [&](Vec3f Origin::*m) {
                const Vec3f &p = o[0].*m, &q = o[1].*m, &r = o[kTraceRow].*m, &w = o[kTraceRow + 1].*m;
                const F3 sum = unit3({p.x * a + q.x * b + r.x * e + w.x * f, p.y * a + q.y * b + r.y * e + w.y * f, p.z * a + q.z * b + r.z * e + w.z * f});
                Vec3f out;
                out.x = sum.x; out.y = sum.y; out.z = sum.z;
                return out;
            };
            c = paint(toFloat(d), {mean(&Origin::young), mean(&Origin::middle), mean(&Origin::old)});
            if (set.dustTails && !dusty.empty()) { trail(toFloat(d), c); }
        }
        rgba[4 * x] = static_cast<uint8_t>(sat(c.cover) * 255.f + .5f);
        rgba[4 * x + 1] = static_cast<uint8_t>(sat(c.height) * 255.f + .5f);
        rgba[4 * x + 2] = static_cast<uint8_t>(sat(c.cirrus) * 255.f + .5f);
        rgba[4 * x + 3] = static_cast<uint8_t>(sat(c.rain) * 255.f + .5f);
    }
}

CloudField::CloudField(int size, std::vector<uint8_t>&& rgba) : n(size), texels(std::move(rgba)) {}

CloudTexel CloudField::sample(const Vec3d& direction) const {
    CloudTexel out;
    if (n < 2 || texels.size() < static_cast<size_t>(24 * n * n)) { return out; }
    double s, t;
    const int face = CloudMap::cubeFace(direction, s, t);
    const double fx = clampd((s + 1.) * .5 * n - .5, 0., n - 1.001), fy = clampd((t + 1.) * .5 * n - .5, 0., n - 1.001);
    const int x = static_cast<int>(fx), y = static_cast<int>(fy);
    const float u = static_cast<float>(fx - x), v = static_cast<float>(fy - y);
    const uint8_t* at = &texels[static_cast<size_t>(4 * ((face * n + y) * n + x))];
    auto channel = [&](int c) {
        const float a = mixf(at[c], at[c + 4], u), b = mixf(at[c + 4 * n], at[c + 4 * n + 4], u);
        return mixf(a, b, v) * (1.f / 255.f);
    };
    out.cover = channel(0);
    out.height = channel(1);
    out.cirrus = channel(2);
    out.rain = channel(3);
    return out;
}

// The wind draws the map out into hairlines and razor edges. That is right for cover and for ice, but a storm needs room: a hairline of
// tall cloud stood as a row of posts, and a deck with a razor edge ended in a wall ten kilometres high. Height and rain are spread here.
void easeStorms(std::vector<uint8_t>& rgba, int size, double radiusM, const Vec3d& hurricane, double hurricaneM, double heightM, double rainM) {
    const int step = std::max(1, size / 512), n = size / step;
    if (n < 2 || rgba.size() < static_cast<size_t>(24) * size * size) { return; }
    std::vector<uint8_t> small(static_cast<size_t>(24) * n * n), eased(small.size());
    for (int y = 0; y < 6 * n; ++y) {
        for (int x = 0; x < n; ++x) {
            int sum[4] = {};
            for (int k = 0; k < step * step; ++k) {
                const uint8_t* from = &rgba[4 * (static_cast<size_t>(y * step + k / step) * size + x * step + k % step)];
                for (int c = 0; c < 4; ++c) { sum[c] += from[c]; }
            }
            for (int c = 0; c < 4; ++c) { small[4 * (static_cast<size_t>(y) * n + x) + c] = static_cast<uint8_t>((sum[c] + step * step / 2) / (step * step)); }
        }
    }
    const CloudField coarse(n, std::move(small));
    constexpr int rings = 24;
    double reach[rings], turnX[rings], turnY[rings];
    for (int i = 0; i < rings; ++i) {
        reach[i] = std::sqrt(-2. * std::log(1. - .95 * (i + .5) / rings));
        turnX[i] = std::cos(i * 2.399963229728653); turnY[i] = std::sin(i * 2.399963229728653);
    }
    auto place = [](int face, double x, double y, int of) { return CloudMap::cubeDirection(face, (x + .5) * 2. / of - 1., (y + .5) * 2. / of - 1.); };
    for (int y = 0; y < 6 * n; ++y) {
        for (int x = 0; x < n; ++x) {
            const Vec3d at = place(y / n, x, y % n, n), side = normalized(cross(std::abs(at.z) < .9 ? Vec3d(0., 0., 1.) : Vec3d(1., 0., 0.), at)), ahead = cross(at, side);
            float high = 0.f, wet = 0.f;
            for (int i = 0; i < rings; ++i) {
                const Vec3d off = (side * turnX[i] + ahead * turnY[i]) * (reach[i] / radiusM);
                high += coarse.sample(normalized(at + off * heightM)).height;
                wet += coarse.sample(normalized(at + off * rainM)).rain;
            }
            uint8_t* to = &eased[4 * (static_cast<size_t>(y) * n + x)];
            to[1] = static_cast<uint8_t>(high / rings * 255.f + .5f);
            to[3] = static_cast<uint8_t>(wet / rings * 255.f + .5f);
        }
    }
    const CloudField wide(n, std::move(eased));
    const bool round = dot(hurricane, hurricane) > .5; // (whose eye and wall are drawn on purpose)
    for (int y = 0; y < 6 * size; ++y) {
        for (int x = 0; x < size; ++x) {
            const Vec3d at = place(y / size, x, y % size, size);
            const float share = round ? static_cast<float>(clampd(length(at - hurricane) * radiusM / hurricaneM * 2. - 2., 0., 1.)) : 1.f;
            if (share <= 0.f) { continue; }
            const CloudTexel soft = wide.sample(at);
            uint8_t* to = &rgba[4 * (static_cast<size_t>(y) * size + x)];
            to[1] = static_cast<uint8_t>(mixf(to[1], soft.height * 255.f, share) + .5f);
            to[3] = static_cast<uint8_t>(mixf(to[3], soft.rain * 255.f, share) + .5f);
        }
    }
}

std::vector<Vec3d> greatStorms(const CloudField& field, double radiusM, const Vec3d& hurricane) {
    struct Place { Vec3d at; double worth; };
    std::vector<Place> found;
    constexpr int count = 40000;
    for (int i = 0; i < count; ++i) {
        const double z = 1. - 2. * (i + .5) / count, turn = i * 2.399963229728653, r = std::sqrt(1. - z * z);
        const Vec3d at(r * std::cos(turn), r * std::sin(turn), z);
        const CloudTexel here = field.sample(at);
        if (std::abs(z) > .93 || here.rain < .55 || here.height < .5) { continue; }
        if (dot(hurricane, hurricane) > .5 && length(at - hurricane) * radiusM < 420000.) { continue; }
        const Vec3d east = normalized(cross(Vec3d(0., 0., 1.), at)), north = cross(at, east);
        double crowd = 0.;
        for (int k = 0; k < 12; ++k) {
            const double a = k * kPi / 6., away = (k % 2 ? 38000. : 65000.) / radiusM;
            const CloudTexel there = field.sample(normalized(at + (east * std::cos(a) + north * std::sin(a)) * away));
            crowd += (there.cover + there.rain) / 12.;
        }
        found.push_back({at, here.rain + here.height - 1.3 * crowd});
    }
    std::sort(found.begin(), found.end(), [](const Place& a, const Place& b) { return a.worth > b.worth; });
    std::vector<Vec3d> out;
    for (const Place& p : found) {
        bool clear = true;
        for (const Vec3d& other : out) { clear = clear && length(p.at - other) * radiusM > 230000.; }
        if (clear) { out.push_back(p.at); }
        if (out.size() >= 80) { break; }
    }
    return out;
}

} // namespace planet
