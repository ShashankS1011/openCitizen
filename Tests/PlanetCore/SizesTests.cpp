// Which worlds the switch of PlanetSizes.h moves. Holds with the switch on and off (FULL: -DSPACE_FULL_SIZE_WORLDS=1).
#include "PlanetSizes.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"

using namespace planet;

TEST(only_arden_and_kharis_grow) {
    CHECK(kArdenRadiusM == (SPACE_FULL_SIZE_WORLDS ? 1000000. : 640000.));
    CHECK(kKharisRadiusM == (SPACE_FULL_SIZE_WORLDS ? 1000000. : 380000.));
    CHECK(kPelagosRadiusM == 510000. && kVesperRadiusM == 210000. && kCinderRadiusM == 260000.);
    // The others have no older land under their settlements: every place stays where it was found.
    for (const TerrainParams& p : {makeOceanParams(kPelagosRadiusM, 89), makeAlpineParams(kVesperRadiusM, 79), makeCinderParams(kCinderGroundM, 53)}) {
        const TerrainModel t(p);
        CHECK(asBuilt(p).radiusM == p.radiusM);
        TestRandom rng(907);
        for (int k = 0; k < 200; ++k) { const Vec3d d = rng.direction(); CHECK(length(t.carried(d) - d) == 0.); }
    }
    CHECK(asBuilt(makeEarthlikeParams(kArdenRadiusM, 42)).radiusM == 640000.);
    CHECK(asBuilt(makeDesertParams(kKharisGroundM, 73)).radiusM == 380000. - kDesertDropM);
}
