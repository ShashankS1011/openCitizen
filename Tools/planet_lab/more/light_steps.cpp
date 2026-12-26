// Where Lumen's sharing-out of light samples fails for want of digits: light_steps <out.pgm> lat lon heading eye pitch fov cx cy cz [1: camera-relative] (Kharis)
// cx cy cz: the planet's place in the world, metres (game axes: y turned round). The same sums as LumenScreenProbeGather.usf, in 32 bits, for a
// surface that faces straight up (as in the probe's plain pictures). White: a sample is found; grey: only by the fallback; black: none, so no light at all.
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>
using namespace planet;
struct F3 { float x, y, z; };
// (The card may begin the second sum with its last term: then the rounding of the first does not cancel. With the other order only the borders fail.)
static float dot3(const F3& a, const F3& b) { return std::fma(a.z, b.z, std::fma(a.y, b.y, a.x * b.x)); }
int main(int argc, char** argv) {
    if (argc < 11) { return 1; }
    TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/" + std::string(natureFile("kharis")))) { return 1; } t.setNature(map, kharisNature());
    const auto num = [&](int i) { return std::atof(argv[i]); }; const double rad = kPi / 180, la = num(2) * rad, lo = num(3) * rad, H = num(4) * rad, P = num(6) * rad; const bool near = argc > 11 && std::atoi(argv[11]) == 1;
    const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)), east = normalized(cross(Vec3d(0, 0, 1), up)), north = cross(up, east);
    const Vec3d ahead = north * std::cos(H) + east * std::sin(H), aim = ahead * std::cos(P) + up * std::sin(P), top = up * std::cos(P) - ahead * std::sin(P), right = cross(aim, top);
    const Vec3d eye = up * (p.radiusM + std::max(t.heightAt(up, 4.0), 0.0) + num(5)); constexpr int W = 480, Q = 270; const double focal = .5 * W / std::tan(.5 * num(7) * rad);
    std::vector<Vec3d> hit(W * Q); std::vector<double> depth(W * Q, 0.);
    std::vector<std::thread> crew; for (int c = 0; c < 8; ++c) { crew.emplace_back([&, c]() { for (int y = c; y < Q; y += 8) { for (int x = 0; x < W; ++x) {
        const Vec3d ray = normalized(aim * focal + right * (x + .5 - .5 * W) - top * (y + .5 - .5 * Q)); double s = 100, back = 0; const auto over = [&](double d) { const Vec3d q = eye + ray * d; return length(q) - p.radiusM - t.heightAt(normalized(q), 6.0); };
        while (s < 30000 && over(s) > 0) { back = s; s += std::max(4.0, s * .008); } if (s >= 30000) { continue; } for (int n = 0; n < 16; ++n) { const double m = .5 * (s + back); (over(m) > 0 ? back : s) = m; } hit[y * W + x] = ray * s; depth[y * W + x] = s * dot(ray, aim) * 100; } } }); } for (auto& one : crew) { one.join(); }
    // (centimetres, game axes)
    const auto game = [](const Vec3d& v) { return Vec3d(v.x * 100, -v.y * 100, v.z * 100); }; const Vec3d camera = game(eye) + Vec3d(num(8), num(9), num(10)) * 100.; const F3 big{near ? 0.f : float(camera.x), near ? 0.f : float(camera.y), near ? 0.f : float(camera.z)};
    const auto place = [&](int k) { const Vec3d v = game(hit[k]); return F3{float(v.x) + big.x, float(v.y) + big.y, float(v.z) + big.z}; }; const Vec3d n = game(up) * .01; const F3 N{float(n.x), float(n.y), float(n.z)};
    std::printf("camera at %.4g %.4g %.4g cm: a 32-bit number steps by %g %g %g cm there\n", camera.x, camera.y, camera.z, std::nextafter(std::fabs(float(camera.x)), 1e30f) - std::fabs(float(camera.x)), std::nextafter(std::fabs(float(camera.y)), 1e30f) - std::fabs(float(camera.y)), std::nextafter(std::fabs(float(camera.z)), 1e30f) - std::fabs(float(camera.z)));
    std::FILE* f = std::fopen(argv[1], "wb"); std::fprintf(f, "P5\n%d %d\n255\n", W, Q); size_t none = 0, rough = 0, all = 0;
    for (int y = 0; y < Q; ++y) { for (int x = 0; x < W; ++x) { const int k = y * W + x; if (depth[k] <= 0) { std::fputc(90, f); continue; } const F3 at = place(k); const float w = dot3(at, N); float sum = 0, spare = 0;
        const int x0 = x / 4 * 4, y0 = y / 4 * 4; for (int c = 0; c < 4; ++c) { const int sx = std::min(x0 + (c & 1) * 4, W - 1), sy = std::min(y0 + (c >> 1) * 4, Q - 1), q = sy * W + sx; if (depth[q] <= 0) { continue; }
            const F3 s = place(q); const float off = std::fabs(std::fma(s.z, N.z, std::fma(s.y, N.y, std::fma(s.x, N.x, -w)))), rel = off / float(depth[k]) * (off / float(depth[k])); const float share = std::max(0.f, 1 - std::abs(x - sx) / 4.f) * std::max(0.f, 1 - std::abs(y - sy) / 4.f); sum += share * std::exp2(-10000.f * rel); spare += share * std::exp2(-1000.f * rel); }
        ++all; const int tone = sum >= .01f ? 255 : spare >= .01f ? 150 : 0; none += tone == 0; rough += tone == 150; std::fputc(tone, f); } } std::fclose(f);
    std::printf("no light: %.1f %% of the ground, only the fallback: %.1f %%\n", 100. * none / all, 100. * rough / all);
}
