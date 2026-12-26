// The land around one suspected step: a square of points, metres apart as asked, and what differs between neighbours.
#include "PlanetCubeSphere.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <memory>
using namespace planet;
int main() {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank; TerrainModel t(p);
    const Vec3d c = faceUvToDirection(1, -1., (511 + .5) / 256. - 1.), e = normalized(cross(Vec3d(0, 0, 1), c)), n = cross(c, e);
    std::printf("place %.17g %.17g %.17g\n", c.x, c.y, c.z);
    for (const double m : {1e-4, 1e-3, 1e-2, .1, 1.}) { double most = 0; double x0 = 0, y0 = 0;
        for (int j = -60; j < 60; ++j) { for (int i = -60; i < 60; ++i) { const auto h = [&](int a, int b) { return t.heightAt(normalized(c + (e * (a * m) + n * (b * m)) * (1 / p.radiusM))); }; const double v = h(i, j), d = std::fmax(std::fabs(h(i + 1, j) - v), std::fabs(h(i, j + 1) - v)); if (d > most) { most = d; x0 = i * m; y0 = j * m; } } }
        std::printf("points %g m apart: largest step %.5f m, at %.4f east %.4f north\n", m, most, x0, y0); }
    const auto show = [&](const char* w, const Vec3d& d) { const auto s = t.sampleAt(d, 0.); std::printf("%s height %.5f mountain %.6f stamp %.6f flow %.5f talus %.5f wear %.5f strata %.5f\n", w, s.heightM, s.mountain, double(s.stampWeight), double(s.flowMask), double(s.talusMask), double(s.wearMask), double(s.strataMask)); };
    show("this side ", faceUvToDirection(1, -(1. - 1e-10), 511.5 / 256. - 1.)); show("that side ", faceUvToDirection(1, -(1. + 1e-10), 511.5 / 256. - 1.));
    for (const double off : {1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5}) { const double v = 511.5 / 256. - 1.; std::printf("off %g (%.5f m): inside %.5f  outside %.5f\n", off, off * p.radiusM * .8, t.heightAt(faceUvToDirection(1, -(1. - off), v)), t.heightAt(faceUvToDirection(1, -(1. + off), v))); }
    const auto without = [&](const char* w, auto change) { TerrainParams q = p; change(q); TerrainModel u(q); const double v = 511.5 / 256. - 1.; std::printf("without %-10s step %.5f\n", w, u.heightAt(faceUvToDirection(1, -(1. - 1e-10), v)) - u.heightAt(faceUvToDirection(1, -(1. + 1e-10), v))); };
    without("stamps", [](TerrainParams& q) { q.stampBank = nullptr; }); without("detail", [](TerrainParams& q) { q.detailAmplitudeM = 0; }); without("micro", [](TerrainParams& q) { q.microAmplitudeM = 0; });
    without("nothing", [](TerrainParams&) {});
}
