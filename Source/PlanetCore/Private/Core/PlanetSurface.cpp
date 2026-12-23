#include "PlanetSurface.h"

#include <algorithm>
#include <cmath>

#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"
#include "PlanetPreview.h"
#include "PlanetScatter.h"

namespace planet {

namespace {

Vec3d mix(const Vec3d& a, const Vec3d& b, double t) { return a + (b - a) * saturate(t); }
Vec3d times(const Vec3d& a, const Vec3d& b) { return Vec3d(a.x * b.x, a.y * b.y, a.z * b.z); }

// A scale of colours, evenly spaced over 0..1.
template <int N>
Vec3d along(const Vec3d (&scale)[N], double t) {
    const double x = saturate(t) * (N - 1);
    const int i = std::min(static_cast<int>(x), N - 2);
    return mix(scale[i], scale[i + 1], smoothstep(0.0, 1.0, x - i));
}

// Beds of layered rock: each a little lighter, redder or paler than the next, the same all round a hill.
Vec3d beds(const NatureParams& p, const Vec3d& dir, double heightM, double fineM) {
    const double z = heightM + 160.0 * gradientNoise3(dir * (p.radiusM / 90000.0), p.seed + 21500u);
    Vec3d tint(1.0, 1.0, 1.0);
    const struct { double thickM, much; } sizes[] = {{p.strataStepM, 0.34}, {p.strataStepM * 0.31, 0.24}, {p.strataStepM * 0.083, 0.16}};
    uint32_t salt = p.seed + 26000u;
    for (const auto& size : sizes) {
        // (A bed on a slope covers more ground than its own thickness.)
        const double seen = 1.0 - smoothstep(size.thickM * 0.9, size.thickM * 2.6, fineM);
        if (seen > 0.0) {
            const double q = z / size.thickM, band = std::floor(q), edge = smoothstep(0.0, 0.16, q - band);
            const auto lot = [salt](double b, uint32_t k) { return hashToUnit(mix64(static_cast<uint64_t>(static_cast<int64_t>(b)) * 64u + salt + k)) - 0.5; };
            const double light = lerpd(lot(band - 1.0, 0), lot(band, 0), edge), warm = lerpd(lot(band - 1.0, 1), lot(band, 1), edge);
            tint = times(tint, Vec3d(1.0 + size.much * seen * (1.5 * light + 0.35 * warm), 1.0 + size.much * seen * 1.5 * light,
                                     1.0 + size.much * seen * (1.5 * light - 0.75 * warm)));
        }
        salt += 64u;
    }
    return tint;
}

} // namespace

double stoneHerdAt(const Vec3d& p, uint32_t seed) {
    seed += 9410u;
    const double herd = 0.5 + 0.62 * gradientNoise3(p * (1.0 / 128.0), seed) + 0.50 * gradientNoise3(p * (1.0 / 43.0), seed + 1u) + 0.32 * gradientNoise3(p * (1.0 / 14.0), seed + 2u);
    // Storm water and the wind keep some ways clean between them.
    const double way = std::fabs(gradientNoise3(p * (1.0 / 71.0), seed + 3u) + 0.25 * gradientNoise3(p * (1.0 / 19.0), seed + 4u));
    return herd - 0.40 * (1.0 - smoothstep(0.02, 0.10, way));
}

Vec3d prevailingWind(const Vec3d& dir, double r, uint32_t seed) {
    const Vec3d wind = normalized(Vec3d(-dir.y, dir.x, 0.0) + Vec3d(1.0e-6, 0.0, 0.0));
    return normalized(wind + cross(dir, wind) * (1.1 * gradientNoise3(dir * (r / 60000.0), seed + 26560u)));
}

namespace {

// Drifts and tails of sand, drawn out along the wind: noise smeared to both sides of each point, at four sizes, with what is too fine to
// be seen given back in `lost`.
double driftAt(const Vec3d& dir, double r, uint32_t seed, double fineM, double& lost) {
    const Vec3d wind = prevailingWind(dir, r, seed);
    seed += 26560u;
    const struct { double wideM, much; } sizes[] = {{360.0, 0.62}, {120.0, 0.50}, {41.0, 0.40}, {13.0, 0.30}};
    // (Uneven steps: even ones of about a cell's length beat with the lattice and string the streaks with beads.)
    static const double steps[] = {-4.05, -3.32, -2.41, -1.77, -0.86, 0.0, 0.59, 1.43, 2.20, 2.79, 3.71};
    double sum = 0.0;
    lost = 0.0;
    for (const auto& size : sizes) {
        ++seed;
        const double seen = smoothstep(1.0, 2.5, size.wideM / std::max(fineM, 0.01));
        lost += size.much * (1.0 - seen);
        if (seen <= 0.0) { continue; }
        double here = 0.0;
        for (const double at : steps) { here += gradientNoise3((dir + wind * (at * size.wideM / r)) * (r / size.wideM), seed); }
        sum += seen * size.much * 0.31 * here;
    }
    return sum;
}

struct Look { // what the ground at one place is made of
    double slopeDeg;
    Climate climate;
    Landform form;
    double slope, rain, warmC, cover, rubble, fold;
    double share;               // 0: the older, built country, whose rock and sand are given by its own rules .. 1
    double builtRock, builtSand;
    double sandNear;            // metres of sand lying about within some kilometres
    double shore;               // 1 with the sea close by: low ground far inland has no beach
};

// One material laid over what is there already; the shares always add up to one with the bare soil.
struct Pile {
    Vec3d c;
    double part[4] = {0.0, 0.0, 0.0, 0.0}; // rock, stones, sand, plants
    enum Kind { Rock, Stones, Sand, Plants, Soil };
    void lay(const Vec3d& colour, double much, Kind kind) {
        much = saturate(much);
        c = mix(c, colour, much);
        for (double& one : part) { one *= 1.0 - much; }
        if (kind != Soil) { part[kind] += much; }
    }
};

// Lava is black when it is young and browner with age, cinders black or rust-red; where it rains moss takes it first of all.
void volcanic(Pile& c, const Landform& f, const Look& w, double wet) {
    if (f.lava <= 0.0 && f.cone <= 0.0) { return; }
    const Vec3d flow = mix(Vec3d(0.092, 0.066, 0.050), Vec3d(0.027, 0.025, 0.025), f.fresh) * (1.0 + 0.55 * w.fold);
    c.lay(flow, f.lava * lerpd(0.42, 0.97, f.fresh) * w.share, Pile::Rock);
    c.lay(mix(Vec3d(0.105, 0.042, 0.026), Vec3d(0.040, 0.034, 0.033), saturate(0.5 + 2.2 * (f.fresh - 0.5))) * (1.0 + 0.4 * w.fold), 0.92 * lerpd(0.45 * f.cone, f.cone, f.cone > 0.0 ? f.cinders / f.cone : 0.0) * w.share, Pile::Stones);
    const double moss = wet * std::max(f.lava, 0.7 * f.cone) * (1.0 - 0.55 * f.fresh) * smoothstep(-0.25, 0.10, w.fold) * (1.0 - smoothstep(0.45, 0.8, w.slope));
    c.lay(mix(Vec3d(0.084, 0.088, 0.034), Vec3d(0.112, 0.110, 0.060), saturate(0.5 + w.fold)), 0.88 * moss * w.share, Pile::Plants);
}

Pile desertColour(const TerrainModel& t, const NatureParams& p, const Vec3d& dir, const TerrainSample& s, const NatureSample& n, const Look& w,
                   double fineM) {
    const double r = p.radiusM;
    // The lee side of a dune is as steep as sand can lie and yet no cliff: under a dune the slope of the land itself decides what is bare.
    const double dune = smoothstep(0.3, 1.6, n.sandM) * w.share, bareSlope = lerpd(w.slope, std::min(w.slope, length(n.uphill) + 0.06), dune);
    static const Vec3d rocks[] = {{0.085, 0.062, 0.052}, {0.205, 0.088, 0.048}, {0.340, 0.142, 0.066}, {0.410, 0.235, 0.120}, {0.470, 0.350, 0.225}};
    static const Vec3d sands[] = {{0.300, 0.150, 0.070}, {0.430, 0.215, 0.090}, {0.520, 0.300, 0.135}, {0.560, 0.390, 0.215}};
    const double kind = saturate(n.rock + 0.22 * w.fold);
    Vec3d rock = along(rocks, kind);
    rock = mix(rock, times(rock, beds(p, dir, s.heightM, fineM)), 0.35 + 0.65 * n.hard);
    // Old flat stony ground is dark with varnish; fresh cuts and rubble are not.
    const double varnish = (1.0 - smoothstep(0.05, 0.40, bareSlope)) * (1.0 - n.alluvium) * smoothstep(0.25, 0.75, 0.5 + w.fold + 0.3 * n.hard);
    rock = mix(rock, times(rock, Vec3d(0.46, 0.40, 0.42)), 0.75 * varnish);
    // Gravel fans take the colour of the hills they came from, paler and mixed; washes are paler still.
    Vec3d gravel = mix(along(rocks, 0.35 + 0.5 * kind), Vec3d(0.37, 0.235, 0.135), 0.62);
    gravel = gravel * (0.92 + 0.35 * w.fold);
    const double wash = smoothstep(0.30, 0.62, n.flow) * (1.0 - smoothstep(0.08, 0.30, bareSlope));
    gravel = mix(gravel, Vec3d(0.50, 0.375, 0.235), 0.62 * wash);
    Pile c;
    const double steep = smoothstep(0.22, 0.60, bareSlope + 0.12 * w.fold);
    c.lay(rock, 1.0, Pile::Rock);
    c.lay(rock, 0.8 * (1.0 - steep), Pile::Stones); // (level bedrock lies under its own broken stone)
    c.lay(gravel, std::max(0.9 * n.alluvium * w.share * (1.0 - smoothstep(0.30, 0.55, bareSlope)), 0.55 * w.rubble), Pile::Stones);
    c.lay(rock, w.builtRock * (1.0 - w.share), Pile::Rock);
    // The floors where water ends: pale clay, and salt in the middle of the lowest.
    const double still = smoothstep(0.80, 0.98, n.alluvium) * (1.0 - smoothstep(0.004, 0.022, w.slope)) * smoothstep(0.42, 0.66, n.flow);
    volcanic(c, w.form, w, 0.0);
    if (w.form.crater > 0.0) { c.lay(mix(c.c, Vec3d(0.42, 0.33, 0.24), 0.55), 0.7 * w.form.crater * w.share * smoothstep(-0.3, 0.2, w.fold), Pile::Stones); }
    const double brine = still * smoothstep(0.02, 0.30, gradientNoise3(dir * (r / 21000.0), p.seed + 26500u) + 0.25 * gradientNoise3(dir * (r / 4300.0), p.seed + 26501u));
    c.lay(Vec3d(0.52, 0.40, 0.27), 0.7 * still * w.share, Pile::Soil);
    c.lay(Vec3d(0.70, 0.64, 0.55), 0.85 * brine * w.share, Pile::Soil);
    // Sand: redder the longer it has lain, so by region.
    const double age = 0.5 + 1.1 * gradientNoise3(dir * (r / 170000.0), p.seed + 26510u) + 0.25 * gradientNoise3(dir * (r / 23000.0), p.seed + 26511u);
    double thinSand = 0.0, sand = smoothstep(0.0, 1.0, (n.sandM - 7.0 - 16.0 * w.fold) / 9.0) * (1.0 - smoothstep(0.75, 0.95, w.slope));
    if (n.sandM > 0.3 && fineM < 300.0) { // Single dunes lie as they stand, with bare gravel between them.
        const DuneLie lie = t.dunesLieAt(dir, n.sandM, fineM);
        // Its edge is no line: tongues and streaks along the wind, and stones showing through where it is a hand deep.
        double lost = 0.0;
        const double streak = lie.sandM > 0.02 && lie.sandM < 4.0 ? driftAt(dir, r, p.seed, fineM, lost) : 0.0;
        const double lies = smoothstep(0.15, 1.35, lie.sandM + std::min(1.0, 2.0 * lie.sandM) * 1.5 * streak);
        thinSand = lie.thin * (1.0 - smoothstep(0.4, 4.5, lie.sandM));
        sand = lerpd(sand, lies, lie.thin * (1.0 - smoothstep(60.0, 300.0, fineM)));
        sand = std::max(sand, (1.0 - lie.thin) * smoothstep(20.0, 30.0, n.sandM) * (lie.levelM > 0.0 ? 1.0 : 0.0) * (1.0 - smoothstep(0.75, 0.95, w.slope)));
    }
    const double shown = lerpd(w.builtSand, sand, w.share) * (1.0 - smoothstep(0.02, 0.4, static_cast<double>(s.stampWeight) * smoothstep(0.25, 0.6, bareSlope)));
    // Round every sand sea the wind has blown a thin sheet of it over the stones, thinning with distance.
    const double sheet = (1.0 - 0.9 * std::max(w.form.lava, w.form.cone)) * smoothstep(0.5, 26.0, w.sandNear) * (1.0 - smoothstep(0.10, 0.42, w.slope)) * w.share;
    double drifted = 0.0;
    if (sheet > 0.0) {
        double lost = 0.0;
        const double drift = driftAt(dir, r, p.seed, fineM, lost), soft = 0.045 + 0.5 * lost;
        // (Crisp on the side the wind comes from, thinning out over the stones: a full streak and a veil round it.)
        const double lies = drift + 0.9 * sheet - 0.42;
        drifted = 0.72 * smoothstep(-soft, soft, lies) + 0.28 * smoothstep(-0.22 - soft, 0.16, lies);
    }
    // Where water ran after the last storm: pale tracks straight down the slope, side by side, that begin and end by themselves.
    const double fall = length(n.uphill), plain = smoothstep(0.004, 0.012, fall) * (1.0 - smoothstep(0.10, 0.22, bareSlope)) * w.share * (1.0 - smoothstep(0.5, 6.0, n.sandM)) * (1.0 - std::max(w.form.lava, w.form.cone));
    if (plain > 0.0 && fineM < 24.0) {
        const Vec3d down = n.uphill * (-1.0 / fall);
        const Vec3d q = dir + Vec3d(gradientNoise3(dir * (r / 170.0), p.seed + 26571u), gradientNoise3(dir * (r / 170.0), p.seed + 26572u), gradientNoise3(dir * (r / 170.0), p.seed + 26573u)) * (24.0 / r);
        const double ran = smoothstep(-0.25, 0.15, gradientNoise3(dir * (r / 2600.0), p.seed + 26570u));
        const struct { double wideM; } tracks[] = {{46.0}, {17.0}};
        uint32_t salt = p.seed + 26574u;
        for (const auto& track : tracks) {
            const double seen = smoothstep(1.5, 4.0, track.wideM / std::max(fineM, 0.01));
            ++salt;
            if (seen <= 0.0 || ran <= 0.0) { continue; }
            double here = 0.0;
            for (int k = -4; k <= 4; ++k) { here += gradientNoise3((q + down * (0.9 * k * track.wideM / r)) * (r / track.wideM), salt); }
            c.lay(Vec3d(0.46, 0.325, 0.19), 0.17 * seen * ran * plain * smoothstep(0.70, 1.45, here), Pile::Stones);
        }
    }
    // The beds of the storm tracks: washed sand and fine gravel, paler than the stones beside them.
    if (w.form.mound > 0.0) { c.lay(mix(along(sands, age), c.c, 0.45), 0.62 * smoothstep(0.02, 0.62, w.form.mound + 0.25 * w.fold) * w.share, Pile::Sand); }
    if (w.form.wash > 0.0) { c.lay(mix(mix(gravel, along(sands, age), 0.45), c.c, 0.40), 0.75 * w.form.wash * w.share * (0.75 + 0.5 * w.fold), Pile::Sand); }
    c.lay(mix(along(sands, age), c.c, 0.18 * (1.0 - smoothstep(0.5, 1.0, sheet))), (0.80 + 0.20 * smoothstep(0.55, 1.0, sheet)) * drifted * smoothstep(0.0, 0.25, sheet), Pile::Sand);
    c.lay(mix(along(sands, age), c.c, 0.42 * thinSand) * (1.0 + 0.10 * w.fold), shown, Pile::Sand);
    (void)t;
    return c;
}

// Plant communities as they lie on real hills: each where its own damp, cold and shelter suit it, in patches with an edge.
Pile growth(const Flora& f, const Vec3d& open, const Vec3d& soil, double cold, double hot, double fold, bool mosaic) {
    Pile c;
    c.lay(soil, 1.0, Pile::Soil);
    const double all = f.turf + f.straw + f.heath + f.bracken + f.sedge;
    if (all <= 0.0) { return c; }
    // Dry grass ripens unevenly: bleached on the dry backs, olive in the dips, rust where an older kind stands.
    Vec3d straw = mix(Vec3d(0.140, 0.121, 0.057), Vec3d(0.205, 0.164, 0.082), hot) * (1.0 + (mosaic ? 0.5 * fold + 0.10 * f.rise : 0.3 * fold));
    if (mosaic) {
        straw = mix(straw, mix(Vec3d(0.092, 0.092, 0.040), Vec3d(0.128, 0.118, 0.052), hot), saturate(0.30 - 1.3 * fold - 0.75 * f.rise) * 0.85);
        straw = mix(straw, times(straw, Vec3d(1.02, 0.74, 0.56)), smoothstep(0.10, 0.28, fold) * 0.6);
    }
    const Vec3d heath = mix(Vec3d(0.062, 0.057, 0.030), Vec3d(0.073, 0.061, 0.034), cold); // (peat and stems; the plants bring their own flowers)
    const Vec3d bracken = mix(Vec3d(0.070, 0.090, 0.022), Vec3d(0.120, 0.080, 0.028), saturate(0.5 + 1.6 * fold));
    // Reeds, dark at the foot, stand in the wet beds; tawny tussocks between them; the meadow on the dry backs is grazed and yellower.
    const Vec3d sedge = !mosaic ? Vec3d(0.098, 0.100, 0.034) : mix(mix(Vec3d(0.098, 0.096, 0.036), Vec3d(0.158, 0.128, 0.058), smoothstep(-0.05, 0.40, f.rise + 0.6 * fold)), Vec3d(0.044, 0.056, 0.024), smoothstep(0.10, 0.50, -f.rise - 0.5 * fold));
    const Vec3d turf = mix(open, straw, mosaic ? clampd(0.22 + 0.40 * f.rise + 0.35 * fold, 0.05, 0.62) : 0.22); // (last year's blades among this year's)
    const Vec3d mean = (turf * f.turf + straw * f.straw + heath * f.heath + bracken * f.bracken + sedge * f.sedge) * (1.0 / all);
    c.lay(mean, all, Pile::Plants);
    return c;
}

Pile livingColour(const TerrainModel& t, const NatureParams& p, const Vec3d& dir, const TerrainSample& s, const NatureSample& n, const Look& w,
                   double fineM) {
    const double r = p.radiusM;
    static const Vec3d rocks[] = {{0.062, 0.062, 0.064}, {0.115, 0.108, 0.100}, {0.170, 0.158, 0.142}, {0.225, 0.190, 0.150}, {0.280, 0.262, 0.232}};
    const double cold = 1.0 - smoothstep(-3.0, 8.0, w.warmC), hot = smoothstep(16.0, 27.0, w.warmC);
    // What grows where nothing shades it, from bare desert to water meadow.
    static const Vec3d warm[] = {{0.400, 0.300, 0.178}, {0.305, 0.235, 0.125}, {0.205, 0.172, 0.072}, {0.125, 0.126, 0.046}, {0.088, 0.104, 0.038}, {0.067, 0.086, 0.032}};
    static const Vec3d mild[] = {{0.290, 0.232, 0.146}, {0.225, 0.186, 0.098}, {0.160, 0.145, 0.060}, {0.098, 0.107, 0.043}, {0.077, 0.094, 0.039}, {0.060, 0.077, 0.034}};
    static const Vec3d chill[] = {{0.200, 0.170, 0.130}, {0.165, 0.140, 0.090}, {0.125, 0.112, 0.062}, {0.096, 0.094, 0.048}, {0.080, 0.084, 0.043}, {0.066, 0.076, 0.042}};
    const double damp = saturate(w.rain + 0.10 * w.fold + 0.16 * smoothstep(0.35, 0.62, n.flow) - 0.10 * smoothstep(0.10, 0.40, w.slope));
    Vec3d open = mix(mix(along(mild, damp), along(warm, damp), hot), along(chill, damp), cold);
    // Soil shows through where it is dry, the colour of the rock beneath it.
    Vec3d rock = along(rocks, saturate(n.rock + 0.25 * w.fold));
    rock = mix(rock, times(rock, beds(p, dir, s.heightM, fineM)), 0.30 + 0.70 * n.hard);
    const double rust = smoothstep(0.52, 0.70, gradientNoise3(dir * (r / 140000.0), p.seed + 26520u) + 0.5);
    rock = mix(rock, times(rock, Vec3d(1.28, 0.99, 0.80)), 0.6 * rust * (1.0 - 0.6 * cold));
    open = mix(open, mix(rock, open, 0.5), (1.0 - smoothstep(0.12, 0.45, damp)) * 0.45);
    const Vec3d soil = mix(mix(Vec3d(0.150, 0.108, 0.066), rock, 0.35), Vec3d(0.075, 0.056, 0.038), smoothstep(0.35, 0.75, damp));
    Pile c;
    c.lay(open, 1.0, Pile::Soil);
    c.lay(open, smoothstep(0.10, 0.42, damp), Pile::Plants);
    if (w.share > 0.0) {
        const Pile g = growth(wildFlora(t, dir, s, w.slopeDeg, w.climate, n.flow, fineM), open, soil, cold, hot, w.fold, p.mosaic > 0.0);
        c.c = mix(c.c, g.c, w.share);
        for (int i = 0; i < 4; ++i) { c.part[i] = lerpd(c.part[i], g.part[i], w.share); }
        // Under trees lies what fell from them, with moss where it stays damp.
        const double moss = smoothstep(0.45, 0.75, damp) * smoothstep(-0.05, 0.22, w.fold) * (1.0 - hot);
        c.lay(mix(mix(Vec3d(0.066, 0.046, 0.030), Vec3d(0.098, 0.066, 0.036), 1.0 - cold), Vec3d(0.046, 0.060, 0.019), 0.8 * moss), 0.86 * w.cover * w.share, Pile::Soil);
    }
    // Rock where it is too steep for soil, sooner where it is dry, cold or scraped bare.
    const double holds = 0.42 + 0.22 * w.rain - 0.14 * cold;
    const double bare = smoothstep(holds - 0.13, holds + 0.10, w.slope + 0.07 * w.fold + 0.10 * static_cast<double>(s.wearMask)) * (1.0 - 0.6 * w.cover);
    const Vec3d scree = mix(rock, Vec3d(0.19, 0.175, 0.155), 0.45) * 1.08;
    c.lay(scree, 0.55 * w.rubble * (1.0 - w.cover), Pile::Stones);
    c.lay(rock, lerpd(w.builtRock, bare, w.share), Pile::Rock);
    volcanic(c, w.form, w, smoothstep(0.35, 0.6, w.rain) * smoothstep(-3.0, 2.0, w.warmC));
    // High fells: moss, lichen and stones before the snow begins.
    const double fell = (1.0 - smoothstep(-2.0, 4.5, w.warmC)) * (1.0 - bare);
    c.lay(mix(rock, Vec3d(0.105, 0.098, 0.055), 0.45 + 0.8 * w.fold), 0.6 * fell, Pile::Stones);
    // Sand by the sea, gravel by the rivers.
    if (s.heightM < 9.0) {
        const double edge = s.heightM + 2.2 * w.fold;
        const double beach = (1.0 - smoothstep(2.3, 3.5, edge)) * (1.0 - smoothstep(0.12, 0.30, w.slope)) * w.shore;
        // Dry sand above the reach of the waves, dark and wet within it, and shingle in some bays.
        Vec3d sand = mix(Vec3d(0.36, 0.285, 0.185), Vec3d(0.45, 0.39, 0.29), hot);
        sand = mix(sand, times(sand, Vec3d(0.46, 0.45, 0.46)), 1.0 - smoothstep(0.25, 0.75, s.heightM));
        const double shingle = smoothstep(0.02, 0.20, gradientNoise3(dir * (r / 1900.0), p.seed + 26530u) + 0.5 * w.fold);
        c.lay(sand, lerpd(w.builtSand, beach, w.share), Pile::Sand);
        c.lay(mix(rock, Vec3d(0.17, 0.155, 0.135), 0.4), beach * w.share * shingle * smoothstep(0.5, 1.6, edge), Pile::Stones);
        c.lay(rock, w.shore * w.share * smoothstep(0.24, 0.36, w.fold + 0.8 * w.slope) * (1.0 - smoothstep(1.0, 3.0, s.heightM)), Pile::Rock); // skerries
        if (n.heightM < 12.0 && s.heightM < 3.6 && s.heightM > -1.5 && p.strand > 0.0) {
            const double sheltered = t.shelterAt(dir) * w.share * p.strand * (1.0 - smoothstep(0.03, 0.07, w.slope)) * (1.0 - smoothstep(6.0, 12.0, n.heightM));
            // Mud on the flats, darker where water still stands, with a green film on the higher parts;
            const double lies = (1.0 - smoothstep(0.75, 1.15, s.heightM)) * sheltered;
            const double film = smoothstep(0.05, 0.30, gradientNoise3(dir * (r / 130.0), p.seed + 26540u) + 0.5 * w.fold) * smoothstep(0.25, 0.7, s.heightM);
            c.lay(mix(mix(Vec3d(0.105, 0.088, 0.066), Vec3d(0.195, 0.165, 0.125), smoothstep(0.05, 0.75, s.heightM)), Vec3d(0.095, 0.105, 0.040), 0.65 * film), 0.92 * lies, Pile::Soil);
            // salt marsh on the step above it, in stands of one plant each: grey-green, straw and rust.
            const Vec3d swept = dir + Vec3d(gradientNoise3(dir * (r / 90.0), p.seed + 26543u), gradientNoise3(dir * (r / 90.0), p.seed + 26546u + 7u), gradientNoise3(dir * (r / 90.0), p.seed + 26546u + 8u)) * (30.0 / r);
            const double stand = 0.55 * gradientNoise3(swept * (r / 165.0), p.seed + 26541u) + 0.40 * gradientNoise3(swept * (r / 47.0), p.seed + 26542u)
                               + 0.30 * gradientNoise3(dir * (r / 14.0), p.seed + 26544u) * smoothstep(1.0, 2.5, 14.0 / std::max(fineM, 0.01)) + 0.10 * (s.heightM - 1.9);
            const Vec3d marsh = mix(mix(Vec3d(0.086, 0.094, 0.046), Vec3d(0.138, 0.122, 0.060), smoothstep(-0.10, 0.14, stand)), Vec3d(0.116, 0.080, 0.047), 0.75 * smoothstep(0.20, 0.36, stand));
            c.lay(marsh, 0.9 * sheltered * smoothstep(0.88, 1.06, s.heightM + 0.20 * w.fold) * (1.0 - smoothstep(2.2, 3.5, s.heightM + 0.8 * w.fold)), Pile::Plants);
            // What the highest tides left behind, thin dark lines one above the other, broken here and there.
            const double tilt = std::max(w.slope, 0.004);
            for (int i = 0; i < 3; ++i) {
                const double level = 0.92 + 0.34 * i + 0.10 * gradientNoise3(dir * (r / 60.0), p.seed + 26545u + static_cast<uint32_t>(i));
                const double off = std::fabs(s.heightM - level) / tilt, wide = 1.3 + 0.5 * fineM;
                c.lay(Vec3d(0.062, 0.046, 0.030), (0.80 - 0.18 * i) * std::min(1.0, 2.6 / wide) * (1.0 - smoothstep(0.5 * wide, wide, off)) * beach * w.share * (1.0 - 0.7 * sheltered)
                      * smoothstep(-0.20, 0.05, gradientNoise3(dir * (r / 34.0), p.seed + 26550u + static_cast<uint32_t>(i))), Pile::Stones);
            }
        }
    }
    if (s.riverDistanceM < 60.0 && s.waterHeightM > kNoWaterM * 0.5 && s.heightM > 14.0) {
        const double up = s.heightM - s.waterHeightM;
        // (Some metres of gravel: a coarse picture would catch it at every third point only and draw a string of beads.)
        c.lay(Vec3d(0.21, 0.19, 0.16), 0.85 * (1.0 - smoothstep(2.0, 8.0, fineM)) * (1.0 - smoothstep(0.35, 1.7, up + 0.9 * w.fold)), Pile::Stones);
    }
    c.lay(Vec3d(0.46, 0.30, 0.15), smoothstep(0.4, 5.0, n.sandM) * w.share, Pile::Sand);
    // A river narrower than a texel darkens it by its share, inside the green belt it waters.
    if (s.riverHalfM > 0.0 && fineM > 0.8 * s.riverHalfM && s.heightM > -0.3) { // (not on along the bed of the sea)
        const double half = s.riverHalfM, wide = std::max(fineM, half);
        const double belt = (1.0 - smoothstep(4.0 * half + 0.4 * wide, 9.0 * half + 60.0 + wide, s.riverMiddleM)) * (1.0 - smoothstep(0.35, 0.65, w.rain));
        c.lay(mix(Vec3d(0.075, 0.088, 0.034), open, 0.25), 0.6 * belt, Pile::Plants);
        const double water = saturate((half + 0.5 * wide - s.riverMiddleM) / wide) * std::min(1.0, 2.0 * half / wide) * smoothstep(0.8 * half, 2.0 * half, fineM);
        c.lay(Vec3d(0.030, 0.045, 0.045), 0.9 * water * w.share, Pile::Soil);
    }
    (void)t;
    return c;
}

// The trees from above: near black-green conifers in the cold, lighter broadleaf where it is warm and
// wet, darkest in the rain forest. The tone is a place on that scale, so a patch can carry one number.
double canopyTone(double warmC, double rain) {
    return 0.5 * smoothstep(5.0, 14.0, warmC) + 0.5 * smoothstep(16.0, 27.0, warmC) * smoothstep(0.55, 0.8, rain);
}

} // namespace

double valleyBeds(const TerrainModel& terrain, const Vec3d& dir, const TerrainSample& s, double slope, double fineM) {
    if (s.riverHalfM <= 0.0 || s.riverMiddleM > 700.0 || slope > 0.12 || !terrain.nature() || terrain.nature()->mosaic <= 0.0) { return 0.0; }
    const double r = terrain.radiusM(), off = s.riverMiddleM - s.riverHalfM, band = clampd(3.2 * s.riverHalfM, 26.0, 70.0);
    const uint32_t seed = terrain.params().seed + 26711u;
    const double seen = smoothstep(2.0, 5.0, band / std::max(fineM, 0.01));
    if (off <= 0.0 || seen <= 0.0) { return 0.0; }
    const double bent = off / band + 1.7 * gradientNoise3(dir * (r / 420.0), seed) + 0.35 * gradientNoise3(dir * (r / 90.0), seed + 1u);
    const double kept = smoothstep(-0.20, 0.15, gradientNoise3(dir * (r / 900.0), seed + 2u) + 0.4 * gradientNoise3(dir * (r / 230.0), seed + 3u));
    return 0.75 * seen * kept * std::sin(2.0 * kPi * bent) * smoothstep(0.1 * band, band, off) * (1.0 - smoothstep(3.0 * band, 9.0 * band, off)) * (1.0 - smoothstep(0.05, 0.12, slope));
}

Flora wildFlora(const TerrainModel& terrain, const Vec3d& dir, const TerrainSample& s, double slopeDeg, const Climate& climate,
                double flow, double fineM) {
    Flora f;
    const double r = terrain.radiusM(), cold = climate.temperatureC;
    const uint32_t seed = terrain.params().seed + 26700u;
    const double slope = std::tan(std::min(slopeDeg, 60.0) * kPi / 180.0);
    const double hollow = static_cast<double>(s.flowMask), rib = static_cast<double>(s.wearMask);
    const Landform form = terrain.landformAt(dir, std::max(fineM, 2.0));
    const bool mosaic = terrain.nature() && terrain.nature()->mosaic > 0.0;
    const double rise = clampd(form.rise + valleyBeds(terrain, dir, s, slope, fineM), -1.0, 1.0); // (water stands in the hollows of a plain and leaves its rises dry)
    const double damp = saturate(climate.moisture - 0.14 * rise + 0.20 * smoothstep(0.35, 0.62, flow) + 0.22 * hollow - 0.18 * rib - 0.12 * smoothstep(0.12, 0.45, slope)
                                 + 0.14 * (1.0 - smoothstep(4.0, 120.0, s.bankM())));
    // Chance at four sizes; what is too fine to be seen blunts the edges instead.
    double lost = 0.0;
    const auto chance = [&](double wide, uint32_t salt) {
        const double seen = smoothstep(1.0, 2.5, wide / std::max(fineM, 1.0e-6));
        lost += 0.25 * (1.0 - seen);
        return seen > 0.0 ? seen * gradientNoise3(dir * (r / wide), seed + salt) : 0.0;
    };
    const double a = chance(640.0, 0), b = chance(170.0, 1), c = chance(46.0, 2), d = chance(13.0, 3);
    const auto stand = [&](double suits) { return smoothstep(-0.15 - 0.35 * lost, 0.15 + 0.35 * lost, suits); };
    const double grows = smoothstep(0.08, 0.36, damp) * smoothstep(-3.0, 3.0, cold) * (1.0 - std::max(form.lava * lerpd(0.5, 0.95, form.fresh), mosaic ? 0.9 * form.cinders : 0.8 * form.cone));
    f.rise = rise;
    if (grows <= 0.0) { return f; }
    double left = 1.0;
    const auto take = [&](double& to, double share) { to = left * saturate(share); left -= to; };
    take(f.scuff, stand(0.42 * d + 0.30 * c - 0.40 + 0.35 * rib + 0.30 * smoothstep(0.25, 0.60, slope) + 0.45 * (0.34 - damp)));
    take(f.sedge, stand(1.6 * (damp - 0.66) + 0.5 * a + 0.35 * b + 0.2 * c - (mosaic ? 1.5 : 0.9) * slope - 1.1 * rise) * smoothstep(1.0, 5.0, cold));
    take(f.heath, stand(0.55 * a - 0.45 * b + 0.30 * c - 0.05 - 0.055 * std::fabs(cold - 6.0) + 0.5 * smoothstep(0.05, 0.25, slope) * smoothstep(0.35, 0.55, damp)));
    take(f.bracken, stand(-0.60 * a + 0.50 * b + 0.25 * d - 0.24 + 0.7 * smoothstep(0.06, 0.24, slope) - 0.07 * std::fabs(cold - 12.0)) * smoothstep(0.36, 0.52, damp));
    take(f.straw, stand(0.45 * a + 0.55 * b + 0.22 * c + 1.5 * (0.50 - damp) - 0.05 + 0.45 * rise));
    f.turf = left;
    for (double* one : {&f.turf, &f.straw, &f.heath, &f.bracken, &f.sedge}) { *one *= grows; }
    f.scuff = 1.0 - (f.turf + f.straw + f.heath + f.bracken + f.sedge);
    return f;
}

double canopyToneAt(const TerrainModel& terrain, const Vec3d& unitDir, double heightM) {
    const Climate climate = terrain.climateAt(unitDir, heightM);
    return canopyTone(climate.temperatureC, climate.moisture);
}

Vec3d canopyColour(double tone, double stand) {
    static const Vec3d dark[] = {{0.016, 0.030, 0.014}, {0.026, 0.052, 0.013}, {0.017, 0.044, 0.009}};
    static const Vec3d pale[] = {{0.030, 0.045, 0.018}, {0.056, 0.084, 0.022}, {0.034, 0.066, 0.014}};
    return mix(along(dark, tone), along(pale, tone), stand);
}

SurfaceColour surfaceColourAt(const TerrainModel& terrain, const Vec3d& unitDir, const TerrainSample& sample, double slopeDeg, double fineM) {
    SurfaceColour out;
    const NatureParams* p = terrain.nature();
    if (!p) { return out; }
    const bool desert = terrain.params().terrainKind == EPlanetTerrainKind::Desert;
    out.share = terrain.wildAt(unitDir);
    NatureSample n = terrain.natureAt(unitDir, fineM);
    const Climate climate = terrain.climateAt(unitDir, sample.heightM);
    const double r = p->radiusM;
    Look w;
    w.share = out.share;
    w.builtRock = w.builtSand = 0.0;
    w.sandNear = desert ? terrain.natureAt(unitDir, std::max(fineM, 14000.0)).sandM : 0.0;
    if (out.share < 1.0) {
        const GroundMix built = groundMixAt(terrain, unitDir, sample, slopeDeg);
        const double clear = std::max(1.0 - built.snow, 0.05);
        w.builtRock = saturate(built.rock / clear);
        w.builtSand = desert ? saturate(built.sand / clear) * smoothstep(0.25, 0.55, terrain.duneProvinceAt(unitDir)) : saturate(built.sand / clear);
        n.flow = lerpd(static_cast<double>(sample.flowMask), n.flow, out.share);
        n.rugged *= out.share;
    }
    w.shore = 0.0;
    if (!desert && sample.heightM < 9.0) {
        if (fineM > 400.0) { w.shore = 1.0 - smoothstep(0.0, 5.0, sample.heightM); }
        else {
            const Vec3d side = normalized(cross(std::fabs(unitDir.z) < 0.9 ? Vec3d(0.0, 0.0, 1.0) : Vec3d(1.0, 0.0, 0.0), unitDir)), ahead = cross(unitDir, side);
            const double reach = 170.0 / r;
            for (int i = 0; i < 6 && w.shore < 1.0; ++i) { // (six looks around, until one finds the sea)
                const double turn = i * kPi / 3.0;
                const TerrainSample low = terrain.sampleAt(normalized(unitDir + (side * std::cos(turn) + ahead * std::sin(turn)) * reach), 60.0);
                const bool river = low.waterHeightM > 0.05; // (its bed may lie under the sea's level too)
                if (!river) { w.shore = std::max(w.shore, 1.0 - smoothstep(-0.5, 1.5, low.heightM)); }
            }
        }
    }
    w.slope = std::tan(std::min(slopeDeg, 80.0) * kPi / 180.0);
    // Seen from far off a range is flat, but what lies on it is still what lies on steep ground.
    w.slope = std::max(w.slope, 1.15 * n.rugged * smoothstep(250.0, 1500.0, fineM));
    w.slopeDeg = slopeDeg;
    w.climate = climate;
    if (w.share > 0.0) { w.form = terrain.landformAt(unitDir, fineM); n.sandM *= 1.0 - w.form.aside; n.hard = std::max(n.hard, w.form.canyon); n.alluvium = std::max(n.alluvium, w.form.floor); }
    w.rain = climate.moisture;
    w.warmC = climate.temperatureC;
    w.rubble = static_cast<double>(sample.talusMask);
    // Patchiness at every size that can be seen; no size of it repeats and none of it is drawn too fine.
    double fold = 0.0, much = 0.30, wide = 9000.0;
    for (int i = 0; i < 7; ++i) {
        const double seen = smoothstep(1.0, 2.5, wide / std::max(fineM, 1.0e-6));
        if (seen <= 0.0) { break; }
        fold += much * seen * gradientNoise3(unitDir * (r / wide), p->seed + 26600u + static_cast<uint32_t>(i));
        much *= 0.92;
        wide *= 0.37;
    }
    w.fold = clampd(fold, -0.5, 0.5);
    w.cover = desert ? 0.0 : out.share >= 1.0 ? wildWoods(terrain, unitDir, sample, slopeDeg, climate, fineM) : forestCoverAt(terrain, unitDir, sample, slopeDeg);
    const Pile pile = desert ? desertColour(terrain, *p, unitDir, sample, n, w, fineM) : livingColour(terrain, *p, unitDir, sample, n, w, fineM);
    const auto real = [](const Vec3d& c) { return Vec3d(clampd(c.x, 0.004, 0.85), clampd(c.y, 0.004, 0.85), clampd(c.z, 0.004, 0.85)); };
    out.ground = real(pile.c);
    out.rock = pile.part[Pile::Rock];
    out.stones = pile.part[Pile::Stones];
    out.sand = pile.part[Pile::Sand];
    out.plants = pile.part[Pile::Plants];
    out.canopy = w.cover * (1.0 - out.rock) * (1.0 - out.sand);
    out.tone = canopyTone(w.warmC, w.rain);
    out.albedo = mix(out.ground, canopyColour(out.tone, 0.5 + 1.1 * w.fold), out.canopy);
    return out;
}

void buildChunkCountry(const TerrainModel& terrain, const NodeId& node, int size, ChunkCountry& out, const ChunkMesh* drawn, const ChunkDetail* known) {
    out.size = 0;
    if (!terrain.nature()) { return; }
    out.size = size;
    out.colour.resize(static_cast<size_t>(size) * static_cast<size_t>(size) * 4);
    out.layers.resize(out.colour.size());
    const NodeBounds box = nodeBounds(node);
    const double stepUv = box.size / (size - 1), stepM = nodeEdgeLengthM(node, terrain.radiusM()) / (size - 1);
    const int side = size + 2;
    std::vector<Vec3d> dirs(static_cast<size_t>(side) * side), points(dirs.size());
    std::vector<TerrainSample> samples(dirs.size());
    if (known && (known->ground.empty() || known->size < size)) { known = nullptr; }
    // The nearest texel of the finer picture. (First and last lie on the edges in both, so neighbours still agree there.)
    const auto finer = [&](int k) { return static_cast<int>(std::lround(static_cast<double>(k) * (known->size - 1) / (size - 1))); };
    for (int y = 0; y < side; ++y) {
        for (int x = 0; x < side; ++x) {
            const size_t i = static_cast<size_t>(y) * side + x;
            if (known && (x == 0 || y == 0 || x > size || y > size)) { continue; }
            dirs[i] = faceUvToDirection(node.face, box.u0 + stepUv * (x - 1), box.v0 + stepUv * (y - 1));
            if (known) { samples[i] = known->ground[static_cast<size_t>(finer(y - 1)) * known->size + finer(x - 1)]; continue; }
            samples[i] = terrain.sampleAt(dirs[i], 1.2 * stepM);
            points[i] = dirs[i] * (terrain.radiusM() + samples[i].heightM);
        }
    }
    // (Square roots, so that eight bits are enough for the dark greens.)
    const auto root = [](double v) { return static_cast<uint8_t>(255.0 * std::sqrt(saturate(v)) + 0.5); };
    const auto flat = [](double v) { return static_cast<uint8_t>(255.0 * saturate(v) + 0.5); };
    for (int y = 0; y < size; ++y) {
        for (int x = 0; x < size; ++x) {
            const size_t i = static_cast<size_t>(y + 1) * side + x + 1;
            Vec3d normal;
            if (known) {
                // The mean of the texels around, narrowing toward the edge, where both neighbours must find the same.
                const int a = finer(x), b = finer(y);
                const auto facing = [&](int p, int q) { return toDouble(known->facings[static_cast<size_t>(q) * known->size + p]); };
                normal = facing(a, b) * 2.0;
                if (x > 0 && y > 0 && x < size - 1 && y < size - 1) { normal = normal + facing(a - 1, b) + facing(a + 1, b) + facing(a, b - 1) + facing(a, b + 1); }
                normal = normalized(normal);
            } else { normal = normalized(cross(points[i + 1] - points[i - 1], points[i + side] - points[i - side])); }
            if (drawn) {
                const DrawnFace face = drawnFaceAt(*drawn, x / (size - 1.0), y / (size - 1.0));
                if (face.steep > 0.0) { normal = normalized(normal * (1.0 - face.steep) + face.normal * face.steep); }
                normal = groundLies(normal, face);
            }
            const double slope = std::acos(clampd(dot(normal, dirs[i]), -1.0, 1.0)) * (180.0 / kPi);
            const SurfaceColour s = surfaceColourAt(terrain, dirs[i], samples[i], slope, stepM);
            uint8_t* c = &out.colour[(static_cast<size_t>(y) * size + x) * 4];
            uint8_t* l = &out.layers[(static_cast<size_t>(y) * size + x) * 4];
            c[0] = root(s.ground.x); c[1] = root(s.ground.y); c[2] = root(s.ground.z); c[3] = flat(s.canopy);
            l[0] = flat(s.rock); l[1] = flat(s.stones); l[2] = flat(s.sand); l[3] = flat(s.plants);
        }
    }
}

} // namespace planet
