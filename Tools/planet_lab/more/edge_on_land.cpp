// Whose edge is it? Lines of a picture (1920 x 1080) traced back onto the land: edge_on_land lat lon heading eye pitch fov x0,y0,x1,y1 ... (Kharis)
// For each line the plane through its points that stands on the land's tiles (face u or v) and, for comparison, on the axes of the world.
#include "PlanetCubeSphere.h"
#include "PlanetNature.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace planet;
int main(int argc, char** argv) {
    if (argc < 8) { return 1; }
    TerrainParams p = makeDesertParams(kKharisGroundM, 73); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/kharis/kharis_stamps_manifest.json"); p.stampBank = bank;
    TerrainModel t(p); auto map = std::make_shared<NatureMap>(); if (!map->load("Content/Terrain/Stamps/kharis/" + std::string(natureFile("kharis")))) { return 1; } t.setNature(map, kharisNature());
    const auto num = [&](int i) { return std::atof(argv[i]); }; const double rad = kPi / 180, la = num(1) * rad, lo = num(2) * rad, H = num(3) * rad, P = num(5) * rad;
    const Vec3d up(std::cos(la) * std::cos(lo), std::cos(la) * std::sin(lo), std::sin(la)); const Vec3d east = normalized(cross(Vec3d(0, 0, 1), up)), north = cross(up, east);
    const Vec3d ahead = north * std::cos(H) + east * std::sin(H), aim = ahead * std::cos(P) + up * std::sin(P), top = up * std::cos(P) - ahead * std::sin(P), right = cross(aim, top);
    const Vec3d eye = up * (p.radiusM + std::max(t.heightAt(up, 4.0), 0.0) + num(4)); const double focal = 960.0 / std::tan(.5 * num(6) * rad);
    for (int i = 7; i < argc; ++i) {
        double x0, y0, x1, y1; if (std::sscanf(argv[i], "%lf,%lf,%lf,%lf", &x0, &y0, &x1, &y1) != 4) { continue; }
        std::vector<Vec3d> at; double near = 1e9, far = 0;
        for (int k = 0; k <= 12; ++k) {
            const double x = x0 + (x1 - x0) * k / 12, y = y0 + (y1 - y0) * k / 12; const Vec3d ray = normalized(aim * focal + right * (x - 959.5) - top * (y - 539.5));
            double s = 50, back = 0; const auto over = [&](double d) { const Vec3d q = eye + ray * d; return length(q) - p.radiusM - t.heightAt(normalized(q), 4.0); };
            while (s < 20000 && over(s) > 0) { back = s; s += std::max(2.0, s * .004); } if (s >= 20000) { continue; }
            for (int n = 0; n < 24; ++n) { const double m = .5 * (s + back); (over(m) > 0 ? back : s) = m; } at.push_back(eye + ray * s); near = std::min(near, s); far = std::max(far, s);
        }
        if (at.size() < 4) { std::printf("%s: sky\n", argv[i]); continue; }
        std::printf("%-24s %5.0f to %5.0f m away;", argv[i], near, far);
        const double edge = p.radiusM * kPi / 4; double lo5[5], hi5[5]; std::fill(lo5, lo5 + 5, 1e30); std::fill(hi5, hi5 + 5, -1e30); int face = -1;
        for (const Vec3d& q : at) { const FaceUv f = directionToFaceUv(normalized(q)); face = f.face; const double v[5] = {f.u * edge, f.v * edge, q.x, q.y, q.z}; for (int k = 0; k < 5; ++k) { lo5[k] = std::min(lo5[k], v[k]); hi5[k] = std::max(hi5[k], v[k]); } }
        const char* names[5] = {"tile u", "tile v", "world x", "world y", "world z"}; for (int k = 0; k < 5; ++k) { std::printf(" %s spans %.0f m;", names[k], hi5[k] - lo5[k]); }
        std::printf("\n    from the eye:"); for (int k = 2; k < 5; ++k) { const double e = k == 2 ? eye.x : k == 3 ? eye.y : eye.z; std::printf(" %s %.0f (at %.0f)", names[k], .5 * (lo5[k] + hi5[k]) - e, .5 * (lo5[k] + hi5[k])); } std::printf(";");
        const int k = hi5[0] - lo5[0] < hi5[1] - lo5[1] ? 0 : 1; const double mid = .5 * (lo5[k] + hi5[k]) / edge; std::printf(" face %d, on %s:", face, names[k]);
        for (int level = 9; level <= 15; ++level) { const double n = (mid + 1) * .5 * (1 << level), off = (n - std::round(n)) * 2 * edge / (1 << level); std::printf(" L%d(%.0fm) %.0f off", level, 2 * edge / (1 << level), off); } std::printf("\n");
    }
}
