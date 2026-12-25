// Are the crests of the dunes clean lines? Follows crests of each kind of dune metre by metre and measures how far the edge jumps to and fro about its own smooth course.
// crest_teeth <file.pdune> ...   exit 1 if a file has teeth. A grid that a sharp edge crosses aslant leaves one step per cell: a row of teeth in low sun.
#include "PlanetDunes.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
using namespace planet;
namespace {
constexpr int kLong = 72, kHalf = 9; // steps followed; half the stretch over which the course is taken as smooth
double unit(unsigned& s) { s = s * 1664525u + 1013904223u; return static_cast<double>(s >> 8) / 16777216.0; }
struct Tooth { double aside = 0.0, high = 0.0; };
// How far each point lies from the parabola through its neighbours, as root of the mean square.
double rough(const std::vector<double>& v) {
    double sum = 0.0; int n = 0;
    for (int k = kHalf; k + kHalf < static_cast<int>(v.size()); ++k) {
        double s0 = 0, s2 = 0, s4 = 0, a = 0, b = 0;
        for (int d = -kHalf; d <= kHalf; ++d) { const double x = d, y = v[static_cast<size_t>(k + d)]; s0 += 1; s2 += x * x; s4 += x * x * x * x; a += y; b += y * x * x; }
        const double fit = (a * s4 - b * s2) / (s0 * s4 - s2 * s2), off = v[static_cast<size_t>(k)] - fit; sum += off * off; ++n;
    }
    return n ? std::sqrt(sum / n) : 0.0;
}
bool follow(const DuneTiles& t, DuneKind kind, double x, double y, double fine, double reach, Tooth& out) {
    const auto h = [&](double a, double b) { return t.heightAt(kind, a, b, fine); };
    // The direction in which the ground bends down hardest.
    const auto across = [&](double a, double b, double& nx, double& ny) {
        const double c = h(a, b), xx = h(a + reach, b) + h(a - reach, b) - 2 * c, yy = h(a, b + reach) + h(a, b - reach) - 2 * c;
        const double xy = 0.25 * (h(a + reach, b + reach) + h(a - reach, b - reach) - h(a + reach, b - reach) - h(a - reach, b + reach)) * 2.0;
        const double turn = 0.5 * std::atan2(xy, xx - yy) + 1.5707963267948966; nx = std::cos(turn); ny = std::sin(turn);
        return 0.5 * (xx + yy) - 0.5 * std::hypot(xx - yy, xy);
    };
    // Where on the line across is the edge? Where the ground stands highest over the mean of both sides.
    const auto edge = [&](double a, double b, double nx, double ny, double& s) {
        double best = -1e9, was = 0.0, before = 0.0, after = 0.0; const double step = reach / 24.0;
        for (int k = -20; k <= 20; ++k) {
            const double q = k * step, px = a + nx * q, py = b + ny * q, v = h(px, py) - 0.5 * (h(px + nx * reach, py + ny * reach) + h(px - nx * reach, py - ny * reach));
            if (v > best) { best = v; s = q; before = was; after = -1e9; } else if (after < -1e8) { after = v; }
            was = v;
        }
        // (Between the points tried: the top of the parabola through the best and its neighbours.)
        const double bend = before - 2.0 * best + after;
        if (bend < -1e-9 && after > -1e8) { s += step * std::clamp(0.5 * (before - after) / bend, -1.0, 1.0); }
        return best;
    };
    double nx = 1.0, ny = 0.0, s = 0.0;
    if (across(x, y, nx, ny) > -0.22 * reach) { return false; }
    for (int k = 0; k < 2; ++k) { if (edge(x, y, nx, ny, s) < 0.10 * reach) { return false; } x += nx * s; y += ny * s; across(x, y, nx, ny); }
    std::vector<double> aside, high;
    const double tx = -ny, ty = nx, x0 = x, y0 = y, pace = reach / 4.0;
    for (int k = 0; k < kLong; ++k) {
        if (edge(x, y, nx, ny, s) < 0.10 * reach || std::abs(s) > 0.8 * reach) { return false; }
        x += nx * s; y += ny * s; aside.push_back((x - x0) * nx + (y - y0) * ny); high.push_back(h(x, y));
        const size_t back = std::min<size_t>(12, aside.size() - 1);
        const double lean = back > 3 ? (aside.back() - aside[aside.size() - 1 - back]) / (static_cast<double>(back) * pace) : 0.0;
        if (std::abs(lean) > 1.2) { return false; } // (it turns away: another stretch)
        x += tx * pace + nx * lean * pace; y += ty * pace + ny * lean * pace;
    }
    out.aside = rough(aside); out.high = rough(high); return true;
}
} // namespace
int main(int argc, char** argv) {
    bool bad = false;
    for (int f = 1; f < argc; ++f) {
        const auto t = DuneTiles::load(argv[f]);
        if (!t) { std::printf("cannot read %s\n", argv[f]); return 2; }
        const char* names[] = {"barchan", "linear", "transverse", "star"};
        for (int k = 0; k < 4; ++k) {
            for (const double fine : {0.0, 16.0}) { // on foot, and as a far mesh of 8 m draws it
                const double reach = std::max(4.0, fine * 0.75), wide = 4096.0; unsigned seed = 7u; std::vector<double> a, b;
                for (int n = 0; n < 400000 && a.size() < 600; ++n) { const double x = unit(seed) * wide, y = unit(seed) * wide; Tooth o; if (follow(*t, static_cast<DuneKind>(k), x, y, fine, reach, o)) { a.push_back(o.aside); b.push_back(o.high); } }
                if (a.size() < 30) { std::printf("%-11s fine %2.0f m: only %zu crests\n", names[k], fine, a.size()); continue; }
                std::sort(a.begin(), a.end()); std::sort(b.begin(), b.end());
                const auto at = [](const std::vector<double>& v, double q) { return v[static_cast<size_t>(q * static_cast<double>(v.size() - 1))]; };
                const double cell = std::max(2.0, fine * 0.5); const bool teeth = at(a, 0.9) > (fine > 0.0 ? 0.05 : 0.04) * cell || at(b, 0.9) > 0.035 * cell; bad |= teeth;
                std::printf("%-11s fine %2.0f m: %3zu crests, to and fro half %.2f m, one in ten over %.2f m; up and down %.2f, %.2f m%s\n", names[k], fine, a.size(), at(a, .5), at(a, .9), at(b, .5), at(b, .9), teeth ? "   TEETH" : "");
            }
        }
    }
    return bad ? 1 : 0;
}
