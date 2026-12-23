// dunes <out> <n> <cell m> <sand m> <years> <spread deg> <regimes> <seed>
// Sand dunes from moving sand (Werner 1995; Paris et al. 2019 "Desertscape Simulation"): grains are lifted where the wind reaches, hop downwind,
// come to rest in the lee, and slopes steeper than 33 degrees slide. The tile wraps round. Writes n*n floats (metres).
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>
#include <chrono>
struct Rng { uint64_t s; uint32_t next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return uint32_t(s >> 32); } float u() { return next() * 2.3283064e-10f; } };
int n; float cell; std::vector<float> h;
inline int wrap(int v) { return v & (n - 1); }
inline float& at(int x, int y) { return h[size_t(wrap(y)) * n + wrap(x)]; }
float bilinear(float x, float y) { int ix = int(std::floor(x)), iy = int(std::floor(y)); float u = x - ix, v = y - iy;
    return (at(ix, iy) * (1 - u) + at(ix + 1, iy) * u) * (1 - v) + (at(ix, iy + 1) * (1 - u) + at(ix + 1, iy + 1) * u) * v; }
float kSlab, repose;
void slide(int x, int y, Rng& r) { // move sand down the steepest too steep side
    for (int go = 0; go < 24; ++go) {
        float here = at(x, y), worst = 0; int bx = 0, by = 0; int start = r.next() & 7;
        for (int k = 0; k < 8; ++k) { int d = (k + start) & 7; static const int X[8] = {1, 1, 0, -1, -1, -1, 0, 1}, Y[8] = {0, 1, 1, 1, 0, -1, -1, -1};
            float run = (d & 1) ? 1.41421f : 1.f, over = here - at(x + X[d], y + Y[d]) - repose * run; if (over > worst) { worst = over; bx = X[d]; by = Y[d]; } }
        if (worst <= 0) return; float move = worst * .4f; if (move > here) move = here; at(x, y) -= move; at(x + bx, y + by) += move; x += bx; y += by; }
}
void climb(int x, int y, Rng& r) { // sand taken away below: what stands too steep above comes down
    static const int X[8] = {1, 1, 0, -1, -1, -1, 0, 1}, Y[8] = {0, 1, 1, 1, 0, -1, -1, -1};
    for (int d = 0; d < 8; ++d) { float run = (d & 1) ? 1.41421f : 1.f; if (at(x + X[d], y + Y[d]) - at(x, y) > repose * run) { slide(x + X[d], y + Y[d], r); } } }
int main(int c, char** v) {
    n = atoi(v[2]); cell = atof(v[3]); float sand = atof(v[4]); int steps = atoi(v[5]); float spread = atof(v[6]) * .0174533f; int regimes = atoi(v[7]); uint64_t seed = atoll(v[8]);
    repose = std::tan(33.f * .0174533f) * cell; h.resize(size_t(n) * n); Rng r{seed * 0x9e3779b97f4a7c15ull + 77};
    kSlab = (n >= 1024 ? .02f : n >= 512 ? .04f : n >= 256 ? .07f : .1f) * cell; if (c > 9) { std::vector<float> g(size_t(n) * n / 4); FILE* f = fopen(v[9], "rb"); if (fread(g.data(), 4, g.size(), f) != g.size()) return 1; fclose(f); int m = n / 2; auto G = [&](int x, int y) { return g[size_t(y & (m - 1)) * m + (x & (m - 1))]; };
        for (int y = 0; y < n; ++y) for (int x = 0; x < n; ++x) { float u = x * .5f - .25f, w = y * .5f - .25f; int ix = int(std::floor(u)), iy = int(std::floor(w)); u -= ix; w -= iy; at(x, y) = (G(ix, iy) * (1 - u) + G(ix + 1, iy) * u) * (1 - w) + (G(ix, iy + 1) * (1 - u) + G(ix + 1, iy + 1) * u) * w; } }
    else for (auto& a : h) a = sand * (.9f + .2f * r.u());
    const float shadow = std::tan(14.f * .0174533f) * cell; auto t0 = std::chrono::steady_clock::now(); int T = std::max(1u, std::thread::hardware_concurrency() - 2);
    for (int s = 0; s < steps; ++s) {
        // Winds take turns, each for a season; within one they waver.
        float a = regimes < 2 ? 0.f : spread * ((s / 6) % regimes - (regimes - 1) * .5f); a += .12f * std::sin(s * .7f); float wx = std::cos(a), wy = std::sin(a);
        auto lit = [&](float x, float y, float here) { for (int k = 1; k < 90; k += k < 12 ? 1 : 3) { if (bilinear(x - wx * k, y - wy * k) - here > shadow * k) return false; } return true; };
        std::vector<std::thread> W; for (int t = 0; t < T; ++t) W.emplace_back([&, t] { Rng q{(seed + 1) * 0x2545F4914F6CDD1Dull ^ (uint64_t(s) * 977 + t * 131071 + 1)}; for (int i = 0; i < 9; ++i) q.next();
            for (size_t i = 0, m = size_t(n) * n / T; i < m; ++i) { int x = q.next() & (n - 1), y = q.next() & (n - 1); float here = at(x, y); if (here <= .001f) continue; if (!lit(x, y, here)) continue;
                float take = std::fmin(here, kSlab * (.5f + q.u())); at(x, y) -= take; climb(x, y, q); float px = x, py = y;
                // Up on a dune the wind blows harder and carries further.
                for (int hop = 0; hop < 40; ++hop) { float reach = std::fmax(1.6f, 18.f / cell) * (1.f + .03f * std::fmin(60.f, bilinear(px, py))) * (.7f + .6f * q.u()); px += wx * reach; py += wy * reach; int ix = int(std::lround(px)), iy = int(std::lround(py)); float there = at(ix, iy);
                    float stay = there > .02f ? .6f : .35f; if (hop == 39 || q.u() < stay || !lit(px, py, there)) { at(ix, iy) += take; slide(wrap(ix), wrap(iy), q); break; } } } });
        for (auto& t : W) t.join(); }
    // The wind shaves single grains flat; crests and slip faces stay sharp. What one cell gives its neighbour gets.
    std::vector<float> e; if (n >= 1024) for (int go = 0; go < 8; ++go) {
        // Crests are looked for on a blurred copy: there a grain is no longer mistaken for one.
        std::vector<float> g(h); if (e.empty()) { e.resize(h.size()); std::vector<float> q(h); for (int k = 0; k < 4; ++k) { std::vector<float> p(q); for (int y = 0; y < n; ++y) for (int x = 0; x < n; ++x) q[size_t(y) * n + x] = .25f * p[size_t(y) * n + x] + .125f * (p[size_t(y) * n + wrap(x + 1)] + p[size_t(y) * n + wrap(x - 1)] + p[size_t(wrap(y + 1)) * n + x] + p[size_t(wrap(y - 1)) * n + x]) + .0625f * (p[size_t(wrap(y + 1)) * n + wrap(x + 1)] + p[size_t(wrap(y + 1)) * n + wrap(x - 1)] + p[size_t(wrap(y - 1)) * n + wrap(x + 1)] + p[size_t(wrap(y - 1)) * n + wrap(x - 1)]); }
        for (int y = 0; y < n; ++y) for (int x = 0; x < n; ++x) { float lap = q[size_t(y) * n + wrap(x + 2)] + q[size_t(y) * n + wrap(x - 2)] + q[size_t(wrap(y + 2)) * n + x] + q[size_t(wrap(y - 2)) * n + x] - 4.f * q[size_t(y) * n + x]; e[size_t(y) * n + x] = 1.f / (1.f + std::pow(std::fmax(0.f, -lap) / (repose * .30f), 2.f)); }
            // (Along a crest the weight is even, so that no point of it is left standing alone.)
            for (int k = 0; k < 2; ++k) { std::vector<float> p(e); for (int y = 0; y < n; ++y) for (int x = 0; x < n; ++x) { float m = p[size_t(y) * n + x]; for (int d = -1; d < 2; ++d) for (int f = -1; f < 2; ++f) m = std::fmin(m, .15f + p[size_t(wrap(y + d)) * n + wrap(x + f)]); e[size_t(y) * n + x] = m; } } }
        for (int y = 0; y < n; ++y) for (int x = 0; x < n; ++x) for (int d = 0; d < 2; ++d) { int X = wrap(x + (d == 0)), Y = wrap(y + (d == 1)); size_t A = size_t(y) * n + x, B = size_t(Y) * n + X; h[A] -= .22f * std::fmin(e[A], e[B]) * (g[A] - g[B]); h[B] += .22f * std::fmin(e[A], e[B]) * (g[A] - g[B]); } }
    float lo = 1e9, hi = -1e9; double sum = 0; for (float a : h) { lo = std::fmin(lo, a); hi = std::fmax(hi, a); sum += a; }
    FILE* f = fopen(v[1], "wb"); fwrite(h.data(), 4, h.size(), f); fclose(f);
    printf("%s: %.1f..%.1f m, mean %.2f, %.0f s\n", v[1], lo, hi, sum / h.size(), std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count()); }
