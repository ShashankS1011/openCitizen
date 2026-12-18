#include "PlanetCubeSphere.h"
#include "PlanetPreview.h"
#include "PlanetRiverBank.h"
#include "PlanetRushes.h"
#include "PlanetStamps.h"
#include "TestHarness.h"

#include <algorithm>
#include <memory>

using namespace planet;

TEST(arden_regional_terrain_survey) {
    constexpr const char* manifest = "Content/Terrain/Stamps/arden/arden_stamps_manifest.json";
    std::FILE* file = std::fopen("Content/Terrain/Stamps/arden/arden_hills_appalachian.pstamp", "rb");
    if (!file) {
        std::printf("    Regional survey needs the optional Arden lidar bank.\n");
        return;
    }
    std::fclose(file);
    auto bank = std::make_shared<StampBank>();
    CHECK(bank->loadManifest(manifest));
    if (!bank->isLoaded()) return;

    TerrainParams params = makeEarthlikeParams(640000., 42);
    params.stampBank = bank;
    const TerrainModel terrain(params);
    CHECK(terrain.hasActiveStamps());
    const Vec3d start = findScenicSite(terrain);
    CHECK(length(start - kArdenValley) * params.radiusM < .02);
    const auto at = terrain.sampleAt(start);
    CHECK(!at.underWater());
    CHECK_NEAR(at.heightM, 72.27, .15);
    CHECK_NEAR(at.riverDistanceM, 170.8, 2.);
    CHECK_NEAR(at.waterHeightM, 60.07, .2);
    CHECK_NEAR(terrain.slopeDegAt(start, 20.), 1.2, .2);
    const Vec3d east = normalized(cross(Vec3d(0., 0., 1.), start));
    const Vec3d north = cross(start, east);
    const auto lake = terrain.sampleAt(normalized(start + (east * 2800. - north * 5100.) * (1. / params.radiusM)));
    CHECK(lake.underWater());
    CHECK(lake.waterHeightM > 10.);

    // The small inlet south of Valehaven used to run downhill, then
    // form a near-vertical wall where the lake changed drainage cells.
    // Check across the two cells and the landing terrace at several LODs.
    const auto nearPad = [&](double x,double y) {
        return normalized(start + (east * (1500.+x) + north * y) * (1./params.radiusM));
    };
    CHECK_NEAR(terrain.heightAt(nearPad(0.,0.)),75.46,.05);
    int crossings = 0;
    int samples = 0;
    for (double wavelength : {0., 4., 12., 45.}) {
        for (int column=-6; column<=6; ++column) {
            const double x=static_cast<double>(column)*114.;
            TerrainSample previous = terrain.sampleAt(nearPad(x,0.),wavelength);
            for (int y=-2;y>=-1200;y-=2) {
                const auto q = nearPad(x,static_cast<double>(y));
                const auto spot = terrain.sampleAt(q,wavelength);
                if (spot.underWater()) {
                    CHECK_NEAR(spot.waterHeightM, lake.waterHeightM,1.e-5);
                    ++samples;
                }
                if (spot.underWater()!=previous.underWater()) {
                    // The water sheet continues under the dry side.
                    CHECK_NEAR(spot.waterHeightM,previous.waterHeightM,1.e-5);
                    CHECK(std::abs(spot.heightM-previous.heightM)<1.);
                    ++crossings;
                }
                previous=spot;
            }
        }
    }
    std::printf("    Arden lake %.2fm, %d shoreline crossings, %d soundings\n",
                lake.waterHeightM,crossings,samples);
    CHECK(crossings >= 32);
    CHECK(samples > 4000);

    RiverBank bankSpot;
    CHECK(!findFlowingBank(terrain,start,bankSpot,70.));
    CHECK(findFlowingBank(terrain,start,bankSpot));
    CHECK_NEAR(length(bankSpot.dry),1.,1.e-9);
    CHECK_NEAR(dot(bankSpot.dry,bankSpot.towardWater),0.,1.e-9);
    CHECK(!terrain.sampleAt(bankSpot.dry).underWater());
    double ahead=0.;
    const auto next=[&](double m){return normalized(bankSpot.dry + bankSpot.towardWater*(m/params.radiusM));};
    while (ahead<5. && !terrain.sampleAt(next(ahead)).underWater()) ahead+=.05;
    CHECK(ahead>1.26 && ahead<5.);
    Vec3d flow, waterNormal;
    const auto reach = terrain.hydrology().riverAt(next(ahead+1.7),&flow,&waterNormal);
    CHECK(reach.found && length(flow)>.10);
    CHECK_NEAR(terrain.sampleAt(next(ahead+1.7)).waterHeightM,reach.waterHeightM,.05);
    CHECK_NEAR(length(waterNormal),1.,1.e-10);
    std::printf("    Moving reach %.1fkm away, %.2f m/s current at %.2f m, grade %.2f deg\n",
                length(start-bankSpot.dry)*params.radiusM*.001,length(flow),reach.waterHeightM,bankSpot.slopeDeg);

    const auto checkRushes = [&](const Vec3d& centre, const char* habitat) {
        std::vector<NodeId> nodes;
        nodesWithinRange(centre,params.radiusM,15,82.,nodes);
        std::vector<BankPlant> first, second;
        for (const auto& cell : nodes) scatterRushes(terrain,cell,first);
        for (const auto& cell : nodes) scatterRushes(terrain,cell,second);
        CHECK(first.size()==second.size());
        int tall=0, low=0, flooded=0;
        for (size_t n=0; n<first.size(); ++n) {
            const auto& item = first[n].form;
            const auto& reloaded = second[n].form;
            CHECK(length(item.position-reloaded.position)==0.);
            CHECK(item.variant==reloaded.variant && item.yawRad==reloaded.yawRad);
            CHECK(item.scale>.52 && item.scale<1.3);
            const auto direction = normalized(item.position);
            const auto spot = terrain.sampleAt(direction);
            CHECK_NEAR(length(item.position)-params.radiusM,spot.heightM,.0001);
            CHECK(spot.waterHeightM>.5);
            CHECK(spot.heightM-spot.waterHeightM>=-.381 && spot.heightM-spot.waterHeightM<.701);
            CHECK(item.variant<5);
            if (item.variant<2) ++tall;
            else { ++low; CHECK(spot.heightM-spot.waterHeightM>=-.026); }
            if (spot.underWater()) ++flooded;
            CHECK(first[n].age>0. && first[n].age<1.);
            CHECK_NEAR(first[n].phase,groundGrowthAt(item.position,params.seed,0.,1.).phase,1.e-6);
            CHECK(spot.riverDistanceM<9.01);
        }
        std::printf("    %s colonies include %d rushes and %d sedges, %d in water\n",habitat,tall,low,flooded);
        CHECK(tall>=4);
        CHECK(flooded>=2);
        CHECK(low>=2);
    };
    double shoreY=0.;
    while (shoreY>-1200. && !terrain.sampleAt(nearPad(0.,shoreY)).underWater()) shoreY-=.5;
    CHECK(shoreY>-1200.);
    checkRushes(nearPad(0.,shoreY),"Sheltered cove");
    checkRushes(bankSpot.dry,"Moving reach");
    std::vector<BankPlant> dry;
    scatterRushes(terrain,nodeContaining(start,15),dry);
    CHECK(dry.empty());

    // The pre-grading shore datum and landward / seaward axes of Port Meridian.
    constexpr Vec3d quay(.8482304617722559, .04160165603889261, -.5279908956946581);
    constexpr Vec3d coastAxis(-.2470683214487326, .9128724711493988, -.3249939937200313);
    const Vec3d bay = normalized(cross(coastAxis, quay)) * (1500. / params.radiusM);
    CHECK_NEAR(terrain.heightAt(quay), .36, .1);
    CHECK_NEAR(terrain.heightAt(normalized(quay + bay)), -17.8, .4);
    CHECK_NEAR(terrain.heightAt(normalized(quay - bay)), 5.2, .4);

    // Cross each cube edge at sub-millimetre separation. A warp in face
    // space, a missing bin or an inconsistent stamp neighbour can open cracks.
    double maxEdgeStep = 0.;
    for (int face = 0; face < kFaceCount; ++face) {
        for (int i = 0; i < 512; ++i) {
            const double t = (static_cast<double>(i) + .5) / 256. - 1.;
            for (const double sign : {-1., 1.}) {
                const Vec3d a = faceUvToDirection(face, sign * (1. - 1.e-10), t);
                const Vec3d b = faceUvToDirection(face, sign * (1. + 1.e-10), t);
                maxEdgeStep = std::max(maxEdgeStep, std::abs(terrain.heightAt(a) - terrain.heightAt(b)));
            }
        }
    }
    std::printf("    surveyed edge step %.5fm\n", maxEdgeStep);
    CHECK(maxEdgeStep < .1);

    const auto& rivers = terrain.hydrology();
    CHECK(rivers.riverSegmentCount() > 65000);
    int badReach = 0;
    for (int i = 0; i < rivers.riverSegmentCount(); ++i) {
        double up, down, run;
        rivers.riverSegment(i, up, down, run);
        if (!(up > down && run > 1. && run < 5. * rivers.cellSizeM())) ++badReach;
    }
    CHECK(badReach == 0);

    // Compare broad and local elevation differences in a fixed mountain
    // transect. Thousands of equally prominent tiles produce excessive
    // short-range variation and flatten the relief at regional scale.
    params.rivers = false;
    const TerrainModel ranges(params);
    params.regionalRelief = false;
    const TerrainModel previous(params);
    TestRandom random(34321);
    double nearDiff[2] = {}, farDiff[2] = {}, maxStep[2] = {};
    for (int i = 0; i < 6000; ++i) {
        const Vec3d a = normalized(Vec3d(1., random.range(.015, .23), random.range(.012, .164)));
        const Vec3d tangent = normalized(cross(random.direction(), a));
        const auto offset = [&](double metres) { return normalized(a + tangent * (metres / params.radiusM)); };
        for (int j = 0; j < 2; ++j) {
            const auto& model = j == 0 ? previous : ranges;
            const double h = model.heightAt(a);
            CHECK(h >= model.minHeightM() && h <= model.maxHeightM());
            nearDiff[j] += std::abs(h - model.heightAt(offset(650.)));
            farDiff[j] += std::abs(h - model.heightAt(offset(11000.)));
            maxStep[j] = std::max(maxStep[j], std::abs(h - model.heightAt(offset(.1))));
        }
    }
    std::printf("    relief ratio %.1f -> %.1f, 650m %.1f -> %.1fm, 11km %.1f -> %.1fm, step %.3f -> %.3f\n",
                farDiff[0]/nearDiff[0], farDiff[1]/nearDiff[1], nearDiff[0]/6000., nearDiff[1]/6000.,
                farDiff[0]/6000., farDiff[1]/6000., maxStep[0], maxStep[1]);
    CHECK(farDiff[1] / nearDiff[1] > 1.5 * farDiff[0] / nearDiff[0]);
    CHECK(farDiff[1] > 6000. * 220.);
    CHECK(nearDiff[1] > 6000. * 25.);
    CHECK(maxStep[1] < 2.);
}

