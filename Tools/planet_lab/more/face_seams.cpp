// The largest step of the height function across the edges of the cube's faces, and where it is.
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
    int many = 0; double most = 0;
    for (int f = 0; f < kFaceCount; ++f) { for (int i = 0; i < 512; ++i) { const double q = (i + .5) / 256. - 1.; for (const double sign : {-1., 1.}) {
        const Vec3d a = faceUvToDirection(f, sign * (1. - 1.e-10), q), b = faceUvToDirection(f, sign * (1. + 1.e-10), q); const auto x = t.sampleAt(a, 0.), y = t.sampleAt(b, 0.); const double s = std::fabs(x.heightM - y.heightM); most = std::max(most, s);
        if (s > .02) { ++many; std::printf("face %d side %+.0f at %+.4f: %.3f m apart, height %.2f, river %.2f / %.2f m off, water %.2f / %.2f\n", f, sign, q, s, x.heightM, x.riverDistanceM, y.riverDistanceM, x.waterHeightM, y.waterHeightM); } } } }
    std::printf("largest %.5f m, %d places over 2 cm\n", most, many);
}
