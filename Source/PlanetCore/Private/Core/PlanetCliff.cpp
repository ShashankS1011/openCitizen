#include "PlanetCliff.h"

#include "PlanetCubeSphere.h"
#include "PlanetNoise.h"

#include <algorithm>
#include <cmath>

namespace planet {
namespace {

double lotOf(uint64_t id, int from) { return static_cast<double>((id >> from) & 1023u) / 1023.0; }
uint64_t number(double k) { return static_cast<uint64_t>(static_cast<int64_t>(k)); }
double square(double x) { return x * x; }
double carries(double sizeM, double finestM) { return finestM <= 0.0 ? 1.0 : smoothstep(1.6, 3.2, sizeM / finestM); }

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
        const double soft = std::max(0.15, 0.8 * q.acrossM); // (the step from slab to slab is drawn over a cell and a half, or its edge shows the grid)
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
            if (lotOf(joint, 41) > 0.55) { const double w = lerpd(0.25, 1.7, square(lotOf(joint, 21))) * (0.35 + 1.1 * bedUp) + 0.6 * q.acrossM; notch = std::max(notch, (1.0 - smoothstep(0.35 * w, w, edge)) * lerpd(0.8, 2.6, lotOf(joint, 1)) * carries(2.4 * w, q.acrossM)); }
            if (lotOf(slab.id, 45) > 0.88) { gone = std::max(gone, smoothstep(0.0, soft + 0.3, edge) * smoothstep(0.30, 0.42, bedUp + 0.10 * (here + 0.5))); }
        }
        out += jointed * cut * (std::min(4.0, 0.30 * wide) * push - 0.5 * std::min(2.2, 0.16 * wide) * bevel - notch - std::min(4.0, 0.30 * wide) * gone);
        t.hollow = std::max(t.hollow, saturate(0.5 * notch) * cut * jointed);
    }
    // Thin layers: some a hand deep, some none. In thick sandstone they lie aslant, as the dunes left them, set upon set.
    for (int i = 0; i < 2 && style.lamina > 0.0; ++i) {
        const double mean = i ? 0.55 : 2.1, shown = carries(mean * 0.7, std::max(q.alongM, massive * 0.35 * q.acrossM)) * smoothstep(-0.25, 0.2, gradientNoise3(upright * (1.0 / 55.0) + up * (lie / 9.0), seed + 43u));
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
    const double cones = 0.55 * gradientNoise3(upright * (1.0 / 34.0), seed + 81u) + 0.45 * gradientNoise3(upright * (1.0 / 90.0), seed + 82u);
    const double pile = style.screeM * std::max(0.10 + 0.10 * bold, 2.1 * cones + 0.12) + 0.5 * gradientNoise3(q.place * (1.0 / 5.0), seed + 83u), over = pile - q.footM;
    const double lean = smoothstep(-1.2, 0.8, over), ramp = std::max(0.0, over) * std::max(0.0, 1.45 - 1.0 / std::max(q.slope, 0.69));
    const double flat = 1.0 - smoothstep(0.72, 1.05, q.slope), tongue = flat * smoothstep(-0.10, 0.12, gradientNoise3(upright * (1.0 / 26.0) + up * (lie / 60.0), seed + 84u) + 0.25 * gradientNoise3(q.place * (1.0 / 6.0), seed + 85u) + 0.25 * (0.5 - hard));
    const double lumps = 0.35 * carries(1.6, q.acrossM) * gradientNoise3(q.place * (1.0 / 1.6), seed + 86u) + 0.5 * carries(4.0, q.acrossM) * gradientNoise3(q.place * (1.0 / 4.0), seed + 87u);
    out = lerpd(out, 0.35 + lumps, tongue);
    out = std::max(out, lerpd(out, ramp + lumps, lean)); // (blocks still stick out of it)
    t.rubble = std::max(tongue, lean * smoothstep(-0.6, 0.5, ramp + lumps - out + 0.5)); t.hollow *= 1.0 - t.rubble;
    t.outM = clampd(out, -10.0, 18.0);
    return t;
}

} // namespace

CliffStyle cliffStyleOf(const TerrainParams& world) {
    CliffStyle s;
    if (world.terrainKind != EPlanetTerrainKind::Desert) { // (tilted, close-jointed and wet: broken faces, few hollows)
        s.wind = 0.12; s.reachM = 1.0; s.bedM = 7.0; s.blocks = 1.5; s.lamina = 0.18; s.dip = 0.25; s.stand = 0.6; s.from = 0.70; s.full = 1.15; s.screeM = 9.0;
    }
    return s;
}

double cliffLie(const Vec3d& place, double heightM, const CliffStyle& style, uint32_t seed) {
    // (Beds thicken and thin out over kilometres: the stack is stretched.)
    return heightM * (1.0 + 0.10 * gradientNoise3(place * (1.0 / 9000.0), seed + 4u)) + style.dip * 900.0 * gradientNoise3(place * (1.0 / 4200.0), seed + 1u) + 3.0 * gradientNoise3(place * (1.0 / 420.0), seed + 3u)
           + 1.6 * gradientNoise3(place * (1.0 / 150.0), seed + 2u);
}

CliffTouch cliffTouch(const CliffAsk& ask, const CliffStyle& style, uint32_t seed) { return touch(ask, strataAt(ask.lie, style, seed), style, seed); }

void buildCliffSkin(const TerrainModel& terrain, const NodeId& node, const ChunkMesh& drawn, CliffSkin& out) {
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
    const int land = width > 140.0 ? 64 : 32, finer = width > 140.0 ? 2 : 3, cells = land * finer;
    const double landM = width / land, cellM = width / cells, facingM = std::max(1.6, landM);
    const int reach = static_cast<int>(std::ceil(facingM / cellM)), pad = reach + 3, padLand = pad / finer + 3, wideLand = land + 2 * padLand + 1, wide = cells + 2 * pad + 1;
    const double wave = chunkMinWavelengthM(node, r, land);
    std::vector<double> h(static_cast<size_t>(wideLand * wideLand));
    for (int j = 0; j < wideLand; ++j) { for (int i = 0; i < wideLand; ++i) {
        h[static_cast<size_t>(j * wideLand + i)] = terrain.heightAt(faceUvToDirection(node.face, b.u0 + b.size * (i - padLand) / land, b.v0 + b.size * (j - padLand) / land), wave);
    } }
    struct Corner { Vec3d up; double h, lie, share, slope, foot; Vec3d outward; };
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
    for (int j = -2; j <= cells + 2; ++j) { for (int i = -2; i <= cells + 2; ++i) {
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
    std::vector<double> foots(static_cast<size_t>((slow + 3) * (slow + 3))), bares(foots.size());
    for (int j = -1; j <= slow + 1; ++j) { for (int i = -1; i <= slow + 1; ++i) {
        const Vec3d d = faceUvToDirection(node.face, b.u0 + b.size * i / slow, b.v0 + b.size * j / slow); const Vec3d east = normalized(cross(std::fabs(d.z) < 0.99 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), d)), north = cross(d, east);
        const double grain = std::max(8.0, wave), here = terrain.heightAt(d, grain); double low = here;
        for (int k = 0; k < 6; ++k) { const double a = k * kPi / 3.0; low = std::min(low, terrain.heightAt(normalized(d + (east * std::cos(a) + north * std::sin(a)) * (32.0 / r)), grain)); }
        const size_t k = static_cast<size_t>((j + 1) * (slow + 3) + i + 1); const double wild = terrain.wildAt(d);
        foots[k] = here - low; bares[k] = wild <= 0.0 ? 0.0 : wild * (1.0 - smoothstep(4.0, 14.0, terrain.natureAt(d, 0.0).sandM));
    } }
    any = false;
    for (int j = -2; j <= cells + 2; ++j) { for (int i = -2; i <= cells + 2; ++i) {
        const double x = clampd(static_cast<double>(i) * slow / cells + 1.0, 0.0, slow + 2.0 - 1e-6), y = clampd(static_cast<double>(j) * slow / cells + 1.0, 0.0, slow + 2.0 - 1e-6); const int p = static_cast<int>(x), q = static_cast<int>(y);
        const auto read = [&](const std::vector<double>& of) { const double* v = &of[static_cast<size_t>(q * (slow + 3) + p)]; return lerpd(lerpd(v[0], v[1], x - p), lerpd(v[slow + 3], v[slow + 4], x - p), y - q); };
        Corner& c = cornerAt(i, j); c.share *= read(bares); c.foot = read(foots); any = any || c.share > 0.0;
    } }
    if (!any) { return; }
    // Which cells: all that touch steep ground, and those beside it as far as a triangle of the sunken land can reach.
    const int ratio = (cells + cellsDrawn - 1) / cellsDrawn, ring = 1 + 2 * ratio;
    std::vector<uint8_t> takes(static_cast<size_t>(wide * wide), 0);
    double lowest = 1e18, highest = -1e18;
    for (int j = -2; j < cells + 2; ++j) { for (int i = -2; i < cells + 2; ++i) {
        bool near = false;
        for (int y = std::max(-2, j - ring); y <= std::min(cells + 2, j + 1 + ring) && !near; ++y) { for (int x = std::max(-2, i - ring); x <= std::min(cells + 2, i + 1 + ring) && !near; ++x) { near = cornerAt(x, y).share > 0.0; } }
        takes[static_cast<size_t>((j + pad) * wide + i + pad)] = near;
    } }
    const auto taken = [&](int i, int j) { return i >= -2 && j >= -2 && i < cells + 2 && j < cells + 2 && takes[static_cast<size_t>((j + pad) * wide + i + pad)]; };
    const auto used = [&](int i, int j) { return taken(i, j) || taken(i - 1, j) || taken(i, j - 1) || taken(i - 1, j - 1); };
    for (int j = -2; j <= cells + 2; ++j) { for (int i = -2; i <= cells + 2; ++i) {
        if (!used(i, j)) { continue; }
        Corner& c = cornerAt(i, j); c.lie = cliffLie(c.up * (r + c.h), c.h, style, seed); lowest = std::min(lowest, c.lie); highest = std::max(highest, c.lie);
    } }
    // The layers: each bed cut into whole ones, so that a ledge lies along a row of the mesh and never across it.
    const double alongM = clampd(0.8 * cellM, 0.18, 4.0);
    struct Layer { double lo, hi; Strata s; };
    std::vector<Layer> layers;
    for (double z = lowest; z <= highest + 1e-6; ) {
        const Strata s = strataAt(z + 1e-6, style, seed); const int many = std::max(s.hard > 0.5 ? 2 : 1, static_cast<int>(std::lround(s.great.thick() / alongM)));
        for (int k = 0; k < many; ++k) { layers.push_back({lerpd(s.great.lo, s.great.hi, static_cast<double>(k) / many), lerpd(s.great.lo, s.great.hi, static_cast<double>(k + 1) / many), s}); }
        z = std::max(z + 1e-3, s.great.hi);
    }
    const auto layerOf = [&](double lie) { size_t a = 0, e = layers.size(); while (e - a > 1) { const size_t m = (a + e) / 2; (layers[m].lo <= lie ? a : e) = m; } return static_cast<int>(a); };
    struct Column { int first = 0, many = 0; uint32_t base = 0; };
    std::vector<Column> columns(static_cast<size_t>(wide * wide));
    const auto columnAt = [&](int i, int j) -> Column& { return columns[static_cast<size_t>((j + pad) * wide + i + pad)]; };
    std::vector<Vec3d> moved, open; // where each corner went, and which way is out
    for (int j = -2; j < cells + 2; ++j) { for (int i = -2; i < cells + 2; ++i) {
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
                X = clampd(X, -2.0, cells + 1.999); Y = clampd(Y, -2.0, cells + 1.999); const int I = static_cast<int>(std::floor(X)), J = static_cast<int>(std::floor(Y)); const double a = X - I, e = Y - J;
                return (get(cornerAt(I, J)) * (1 - a) + get(cornerAt(I + 1, J)) * a) * (1 - e) + (get(cornerAt(I, J + 1)) * (1 - a) + get(cornerAt(I + 1, J + 1)) * a) * e; };
            const auto shareOf = [](const Corner& c) { return c.share; }; const auto slopeOf = [](const Corner& c) { return c.slope; };
            const double warp = mixed(i + x, j + y, [](const Corner& c) { return c.lie - c.h; }), middle = 0.5 * (layer.lo + layer.hi);
            const double du = (q[1]->lie - q[0]->lie) * (1 - y) + (q[2]->lie - q[3]->lie) * y, dv = (q[3]->lie - q[0]->lie) * (1 - x) + (q[2]->lie - q[1]->lie) * x, fall2 = std::max(du * du + dv * dv, 0.2 * cellM * cellM);
            const double level = smoothstep(0.02, 0.15, mixed(i + x, j + y, shareOf)) * smoothstep(0.45, 0.65, mixed(i + x, j + y, slopeOf)), up1 = (middle - z) * level, X = i + x + du * up1 / fall2, Y = j + y + dv * up1 / fall2;
            const auto wayUp = [](const Corner& c) { return c.up; }; const Vec3d up = normalized(mixed(X, Y, wayUp)); const double height = z - warp + up1, share = mixed(X, Y, shareOf);
            CliffAsk ask; ask.outward = mixed(X, Y, [](const Corner& c) { return c.outward; }); const double sure = length(ask.outward); if (sure > 1e-6) { ask.outward = ask.outward * (1.0 / sure); }
            ask.slope = mixed(X, Y, slopeOf); ask.footM = mixed(X, Y, [](const Corner& c) { return c.foot; }); ask.acrossM = cellM; ask.alongM = layer.hi - layer.lo;
            ask.place = up * (r + height); ask.heightM = height; ask.lie = lerpd(clampd(z, layer.lo, layer.hi), middle, level);
            CliffTouch t; t.bed = layer.s.colour; t.hard = layer.s.hard;
            if (share > 0.0) { t = touch(ask, layer.s, style, seed); }
            // (At the rim it dips under the land, so that rock comes out of the ground and no seam shows. On a sharp nose, where the wall
            // faces two ways at once, it goes neither way.)
            const double tuck = (0.06 + 0.10 * cellM) * (1.0 - smoothstep(0.0, 0.12, share));
            // (The last cells lie past the border, under the neighbour's own: where the two are of another fineness their ledges differ.)
            const double under = i < -1 || j < -1 || i > cells || j > cells ? 0.22 * cellM : 0.0;
            open.push_back(ask.outward); moved.push_back(ask.place + ask.outward * (share * t.outM * smoothstep(0.2, 0.7, sure) - under) - up * (tuck + 0.5 * under) - drawn.origin);
            for (const double m : {t.hard, t.hollow * share, t.bed, t.rubble}) { out.marks.push_back(static_cast<float>(m)); }
            out.heights.push_back(static_cast<float>(height)); out.shares.push_back(static_cast<float>(share));
            out.uvs.push_back(static_cast<float>(X / cells)); out.uvs.push_back(static_cast<float>(Y / cells));
        }
    } }
    const auto vertex = [&](int i, int j, int k, uint32_t& v) { if (!taken(i, j)) { return false; } const Column& c = columnAt(i, j); if (k < c.first || k >= c.first + c.many) { return false; } v = c.base + static_cast<uint32_t>(k - c.first); return true; };
    std::vector<Vec3d> normals(moved.size(), Vec3d(0, 0, 0));
    // (Which way a face looks follows from where the rock is, never from its shape: a face drawn together to a line has none.)
    const bool mirrored = dot(cross(cornerAt(cells, 0).up - cornerAt(0, 0).up, cornerAt(0, cells).up - cornerAt(0, 0).up), cornerAt(0, 0).up) < 0.0;
    const auto quad = [&](const int (&c)[4][3], bool turn, bool draw) {
        uint32_t v[4]; for (int k = 0; k < 4; ++k) { if (!vertex(c[k][0], c[k][1], c[k][2], v[k])) { return; } }
        if (turn != mirrored) { std::swap(v[1], v[3]); }
        const bool other = length(moved[v[0]] - moved[v[2]]) > length(moved[v[1]] - moved[v[3]]); // (the shorter of the two folds)
        const uint32_t t[2][3] = {{v[0], v[1], other ? v[3] : v[2]}, {other ? v[1] : v[0], v[2], v[3]}};
        for (const auto& one : t) {
            const Vec3d n = cross(moved[one[1]] - moved[one[0]], moved[one[2]] - moved[one[0]]); for (const uint32_t k : one) { normals[k] = normals[k] + n; }
            if (draw) { out.indices.insert(out.indices.end(), {one[0], one[1], one[2]}); }
        }
    };
    for (int j = -1; j <= cells + 1; ++j) { for (int i = -1; i <= cells + 1; ++i) {
        if (!used(i, j)) { continue; }
        const Corner& c = cornerAt(i, j); constexpr bool inside = true; // (one cell past the border too: see above)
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
    out.positions.reserve(moved.size()); out.normals.reserve(moved.size());
    for (size_t k = 0; k < moved.size(); ++k) { out.positions.push_back(toFloat(moved[k])); out.normals.push_back(toFloat(length(normals[k]) > 0.0 ? normalized(normals[k]) : normalized(drawn.origin))); }
    // The land under it goes down out of its way, by more than the deepest hollow.
    out.sinkM.assign(drawn.surfaceVertexCount, 0.0f);
    for (int j = 0; j < per; ++j) { for (int i = 0; i < per; ++i) {
        const int x = static_cast<int>(std::lround(static_cast<double>(i) * cells / cellsDrawn)), y = static_cast<int>(std::lround(static_cast<double>(j) * cells / cellsDrawn)); double most = 0.0;
        for (int b2 = std::max(-2, y - ratio); b2 <= std::min(cells + 2, y + ratio); ++b2) { for (int a2 = std::max(-2, x - ratio); a2 <= std::min(cells + 2, x + ratio); ++a2) { const Corner& c = cornerAt(a2, b2); most = std::max(most, c.share * (11.0 + cellM) * std::min(c.slope, 4.0)); } }
        out.sinkM[static_cast<size_t>(j * per + i)] = static_cast<float>(most);
    } }
}

bool cliffSpotAt(const TerrainModel& terrain, const Vec3d& unitDir, CliffSpot& out) {
    if (!terrain.nature() || terrain.nature()->rockWalls <= 0.0) { return false; }
    // (As the finest patches have it.)
    const double r = terrain.radiusM(), apart = 1.6, wave = 1.2; const CliffStyle style = cliffStyleOf(terrain.params()); const uint32_t seed = static_cast<uint32_t>(terrain.params().seed) + 31000u;
    const Vec3d east = normalized(cross(std::fabs(unitDir.z) < 0.99 ? Vec3d(0, 0, 1) : Vec3d(1, 0, 0), unitDir)), north = cross(unitDir, east);
    const auto high = [&](double e, double n, double fine) { return terrain.heightAt(normalized(unitDir + (east * e + north * n) * (1.0 / r)), fine); };
    const double du = (high(apart, 0, wave) - high(-apart, 0, wave)) / (2.0 * apart), dv = (high(0, apart, wave) - high(0, -apart, wave)) / (2.0 * apart), h = terrain.heightAt(unitDir, wave);
    out = CliffSpot(); out.slope = std::sqrt(du * du + dv * dv); out.share = smoothstep(style.from, style.full, out.slope); if (out.share <= 0.0) { return false; }
    const double wild = terrain.wildAt(unitDir); if (wild <= 0.0) { return false; }
    out.share *= wild * (1.0 - smoothstep(4.0, 14.0, terrain.natureAt(unitDir, 0.0).sandM)); if (out.share <= 0.0) { return false; }
    const double here = terrain.heightAt(unitDir, 8.0); double low = here; for (int k = 0; k < 6; ++k) { const double a = k * kPi / 3.0; low = std::min(low, high(32.0 * std::cos(a), 32.0 * std::sin(a), 8.0)); }
    out.footM = here - low; out.outward = (east * du + north * dv) * (-1.0 / out.slope);
    CliffAsk ask; ask.place = unitDir * (r + h); ask.outward = out.outward; ask.heightM = h; ask.slope = out.slope; ask.footM = out.footM; ask.acrossM = 0.2; ask.alongM = 0.2; ask.lie = cliffLie(ask.place, h, style, seed);
    out.touch = cliffTouch(ask, style, seed); out.position = ask.place + out.outward * (out.share * out.touch.outM);
    return true;
}

} // namespace planet
