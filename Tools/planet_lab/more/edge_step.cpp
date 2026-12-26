// The largest step of the land across the edges of the cube, as the regional terrain test walks them, and what makes it: which part, and how wide it is.
#include "PlanetCubeSphere.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include <cmath>
#include <cstdio>
#include <memory>
using namespace planet;
int main() {
    TerrainParams p = makeEarthlikeParams(kArdenRadiusM, 42); auto bank = std::make_shared<StampBank>(); bank->loadManifest("Content/Terrain/Stamps/arden/arden_stamps_manifest.json"); p.stampBank = bank; const TerrainModel t(p);
    double most = 0; int bf = 0, bi = 0; double bs = 1; const auto dir = [](int f, double s, double off, double v) { return faceUvToDirection(f, s * (1. + off), v); };
    for (int f = 0; f < kFaceCount; ++f) { for (int i = 0; i < 512; ++i) { const double v = (i + .5) / 256. - 1.; for (const double s : {-1., 1.}) { const double d = std::fabs(t.heightAt(dir(f, s, -1e-10, v)) - t.heightAt(dir(f, s, 1e-10, v))); if (d > most) { most = d; bf = f; bi = i; bs = s; } } } }
    const double v = (bi + .5) / 256. - 1.; std::printf("largest %.5f m at face %d side %g row %d\n", most, bf, bs, bi);
    for (const double off : {1e-10, 1e-8, 1e-7, 1e-6, 1e-5}) { std::printf("  %.5f m off the edge: %.5f inside, %.5f outside\n", off * p.radiusM * .8, t.heightAt(dir(bf, bs, -off, v)), t.heightAt(dir(bf, bs, off, v))); }
    const auto a = t.sampleAt(dir(bf, bs, -1e-10, v), 0.), b = t.sampleAt(dir(bf, bs, 1e-10, v), 0.); std::printf("  inside: river %.4f m away, water %.4f, stamp %.5f, flow %.4f\n  outside: river %.4f m away, water %.4f, stamp %.5f, flow %.4f\n", double(a.riverDistanceM), double(a.waterHeightM), double(a.stampWeight), double(a.flowMask), double(b.riverDistanceM), double(b.waterHeightM), double(b.stampWeight), double(b.flowMask));
    // The same place through the rivers alone.
    for (const double off : {-1e-10, 1e-10}) { const Vec3d d = dir(bf, bs, off, v); const RiverSample r = t.hydrology().riverAt(d); std::printf("  rivers %s: found %d distance %.5f half width %.4f water %.5f corridor %.2f, lake fill %.5f\n", off < 0 ? "inside " : "outside", r.found, r.distanceM, r.halfWidthM, r.waterHeightM, r.corridorM, 0.); }
    TerrainParams q = p; q.stampBank = nullptr; const TerrainModel u(q); std::printf("  without stamps %.5f\n", u.heightAt(dir(bf, bs, -1e-10, v)) - u.heightAt(dir(bf, bs, 1e-10, v)));
}
