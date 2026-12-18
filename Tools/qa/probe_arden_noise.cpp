// Stand-alone wall-to-wall checks for the 22-field page.
// See Tools/tests/test_arden_noise.py for a portable build command.
#include "GroundNoisePage.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <random>

namespace {
using namespace ground_page;
constexpr auto mode = Coverage::Broad;
int checked = 0;

void verify(bool ok) {
    if (!ok) {
        std::fprintf(stderr, "Invalid lattice or discontinuity at comparison %d\n", checked);
        std::exit(1);
    }
}

float frac(float f) { return f - std::floor(f); }
float hashOriginal(int i, int j, int k) {
    // Independent transcription of the old scalar Hash, compiled with
    // floating point contraction disabled just like HLSL 'precise'.
    float x = frac(.1031f * i), y = frac(.1031f * j), z = frac(.1031f * k);
    const float t = x * (y + 33.33f) + y * (z + 33.33f) + z * (x + 33.33f);
    x += t; y += t; z += t;
    return frac((x + y) * z);
}

float axis(double centre, double world) {
    const double origin = std::floor(centre / 96.) * 96.;
    const float local = float(centre - origin) + .01f * float((world - centre) * 100.);
    const float p = std::fmod(float(origin), 3072.f) * 100.f + local * 100.f;
    return p - 307200.f * std::floor(p / 307200.f);
}

using P = std::array<double, 3>;
V v(const P& p) { return {p[0], p[1], p[2]}; }
float sample(const Page& page, const P& centre, const P& world, int slot, double sign) {
    const Field& field = fields[slot];
    const int n = int(std::floor(307200.f / float(field.centimetres) + .5f));
    verify(n == field.cells());
    int cell[3]{}, local[3]{};
    float t[3]{};
    const auto& h = page.pixels.at(slot);
    const P warp{field.warpM.x, field.warpM.y, field.warpM.z};
    for (int a = 0; a < 3; ++a) {
        const float x = (axis(centre[a], world[a]) + float(100. * sign * warp[a])) * (n / 307200.f);
        const int i = int(std::floor(x));
        const int origin = int(h[a]) & 4095;
        cell[a] = (i % n + n) % n;
        const float d = float(i - origin);
        local[a] = int(d - float(n) * std::floor((d + .5f) / n));
        verify(local[a] == (cell[a] - origin + n) % n);
        t[a] = frac(x) * frac(x) * (3.f - 2.f * frac(x));
    }
    const int sy = int(h[0]) >> 12, sz = int(h[1]) >> 12;
    const int last = int(h[2]) >> 12;
    const int at = int(h[3]) + local[0] + sy * local[1] + sz * local[2];
    const int end = slot + 1 < int(page.coverage) ? int(page.pixels.at(slot + 1)[3]) : int(page.pixels.size());
    verify(local[0] < sy && sy > 0 && sz % sy == 0 && local[1] < sz / sy);
    verify(at <= last && last + sz < end);
    float corners[8]{};
    for (int k = 0; k < 8; ++k) {
        const int x = (cell[0] + (k & 1)) % n, y = (cell[1] + ((k >> 1) & 1)) % n;
        const int z = (cell[2] + (k >> 2)) % n;
        corners[k] = page.pixels.at(at + sz * (k >> 2))[k & 3];
        verify(corners[k] == hashOriginal(x + field.salt, y + field.salt, z + field.salt));
    }
    ++checked;
    for (int a = 0; a < 3; ++a) {
        for (int j = 0; j < (4 >> a); ++j) {
            corners[j] = corners[2*j] + t[a] * (corners[2*j+1] - corners[2*j]);
        }
    }
    return corners[0];
}

void rejection() {
    Page p;
    const Bounds b{{0., 0., 0.}, {19., 19., 19.}};
    const uint32_t bytes = estimate(b, mode);
    verify(bytes && bytes <= pageLimit && bytes % 1024 == 0);
    verify(build(b, mode, p, bytes));
    verify(p.sizeBytes() == bytes);
    verify(!build(b, mode, p, bytes-1) && p.pixels.empty() && p.coverage == Coverage::Direct);
    verify(!build(b, Coverage::Direct, p) && !build(b, Coverage(21), p));
    verify(!build({b.hi, b.lo}, mode, p));
    verify(!build({{}, {10000., 10000., 10000.}}, mode, p));
    verify(!build({{}, {std::numeric_limits<double>::quiet_NaN(), 1., 1.}}, mode, p));
    verify(!build({{}, {std::numeric_limits<double>::infinity(), 1., 1.}}, mode, p));
    verify(!build({{}, {1.e12, 1., 1.}}, mode, p));
}

void check() {
    rejection();
    std::mt19937 seed(42);
    auto unit = [&]() { return double(seed()) / 4294967296.; };
    float maxDelta = 0.f;
    for (int row=0; row < 720; ++row) {
        const int a = row % 3;
        const int b = (a+1)%3, c = (a+2)%3;
        P boundary{(unit()-.5)*1.6e7, (unit()-.5)*1.6e7, (unit()-.5)*1.6e7};
        boundary[a] = (row % 7 == 0 ? 96. : 3072.) * (row-360);
        if (row % 4) boundary[a] += (unit()-.5)*.024;
        P lo = boundary, hi = boundary;
        lo[b] -= 9.75; lo[c] -= 7.5;
        hi[b] += 9.75; hi[c] += 7.5;
        P low = lo, high = hi;
        low[a] -= 15.36;
        high[a] += 30.72;
        const Bounds fine{v(low), v(hi)}, coarse{v(lo), v(high)};
        Page left, right, duplicate;
        verify(build(fine, mode, left) && build(coarse, mode, right) && build(fine, mode, duplicate));
        verify(left.pixels == duplicate.pixels && left.sizeBytes() == estimate(fine, mode));
        verify(right.height() >= 2 && right.sizeBytes() == estimate(coarse, mode));
        P u = boundary, w = boundary;
        u[a] -= 7.68; w[a] += 15.36;
        for (int point=0; point<16; ++point) {
            P x = boundary;
            x[b] = point<4 ? (point&1 ? lo[b] : hi[b]) : lo[b]+unit()*(hi[b]-lo[b]);
            x[c] = point<4 ? (point&2 ? lo[c] : hi[c]) : lo[c]+unit()*(hi[c]-lo[c]);
            const double sign = point < 4 ? (point&1 ? -1. : 1.) : unit()*2.-1.;
            for (int slot=0; slot<int(mode); ++slot) {
                const float fineValue = sample(left, u, x, slot, sign);
                const float coarseValue = sample(right, w, x, slot, sign);
                maxDelta = std::max(maxDelta, std::abs(fineValue - coarseValue));
                if (point < 4) {
                    auto outside = x;
                    outside[a] = low[a];
                    sample(left, u, outside, slot, sign);
                    outside[a] = high[a];
                    sample(right, w, outside, slot, sign);
                }
            }
        }
    }
    verify(maxDelta < .0003f);
    std::printf("pairs=720 comparisons=%d corner_errors=0 max_cross_origin=%.8g\n", checked, maxDelta);
}
} // namespace

int main() { check(); }
