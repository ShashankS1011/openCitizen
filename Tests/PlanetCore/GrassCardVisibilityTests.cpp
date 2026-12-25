// Compile the same engine-independent guard used by the field worker.
#include "../../Source/SpaceGame/Private/PlanetFieldCardVisibility.h"
#include "PlanetCubeSphere.h"
#include "PlanetTerrain.h"
#include "TestHarness.h"

#include <limits>

using namespace planet;
namespace {
namespace grass = planet::grass;
constexpr double radius = 640000.;

grass::PagePatch plane(int n, uint8_t level) {
    grass::PagePatch patch{{0,level,0,0}, {294312.,-120701.,420707.}, n, {}};
    for (int y=0; y<=n; ++y) for (int x=0; x<=n; ++x) {
        patch.vertices.push_back({{float(x),float(y),0.f}, 1.f,.5f,.3f,.1f});
    }
    return patch;
}
}

TEST(grass_card_hysteresis_and_publish_reserve) {
    auto p=plane(4,grass::pageLevel-1);
    const grass::PageRequest page{{0,uint8_t(grass::pageLevel),0,0}, grass::PageSource::whole(p), 31.};
    const auto above=[&](double m) { return p.origin+Vec3d(0.,0.,m); };
    FieldStream::FCardGuard guard;
    // The same page has different entry and exit distances. The nearest
    // omitted page sets the allowance even when a farther page comes last.
    CHECK(!guard.Omit(page,above(15.),radius,false));
    CHECK(!guard.Omit(page,above(31.),radius,true));
    CHECK(guard.Omit(page,above(31.),radius,false));
    const double clear=FieldStream::HiddenCardRadiusM(page,above(31.),radius,24.);
    CHECK(clear>24. && clear<32.);
    CHECK_NEAR(guard.SafeTravelM,clear-15.,1.e-12);
    CHECK(guard.Omit(page,above(345.),radius,true));
    CHECK_NEAR(guard.SafeTravelM,clear-15.,1.e-12);
    guard.bBypass=true;
    CHECK(!guard.Omit(page,above(400.),radius,false));
}

TEST(grass_card_uncertain_or_steep_facets_stay_resident) {
    auto p=plane(4,grass::pageLevel-1);
    auto fine=plane(64,grass::pageLevel-1);
    auto direct=plane(32,grass::pageLevel);
    auto child=plane(32,grass::pageLevel+1);
    const auto eye=p.origin+Vec3d(0.,0.,400.);
    FieldStream::FCardGuard guard;
    for (const auto* source : {&fine,&direct,&child}) {
        const grass::PageRequest page{{0,uint8_t(grass::pageLevel),0,0}, grass::PageSource::whole(*source),400.};
        CHECK(!guard.Omit(page,eye,radius,false));
    }
    grass::PageRequest page{{0,uint8_t(grass::pageLevel),0,0},grass::PageSource::whole(p),400.};
    CHECK(guard.Omit(page,eye,radius,false));
    // A root precisely on the last grid line may see this next cell.
    p.vertices[18].offset={3.f,3.f,200.f};
    CHECK(!guard.Omit(page,eye,radius,false));
    p.vertices[18].offset=p.vertices[17].offset;
    CHECK(!guard.Omit(page,eye,radius,false));
    p.vertices[18].offset={3.f,3.f,0.f};
    page.source.quadrants[2]=&fine;
    CHECK(!guard.Omit(page,eye,radius,false));
    page.source.quadrants[2]=&p;
    p.vertices[0].offset.x=std::numeric_limits<float>::quiet_NaN();
    CHECK(!guard.Omit(page,eye,radius,false));
    p.vertices.pop_back();
    CHECK(!guard.Omit(page,eye,radius,false));
}

TEST(grass_card_omissions_protect_every_generated_anchor) {
    auto params=makeEarthlikeParams(radius,42u);
    params.rivers=false;
    const TerrainModel world(params);
    TestRandom rng(42);
    constexpr double cutoff=.16;
    int probes=0, retained=0;
    for (uint8_t face=0; face<6; ++face) for (uint8_t level : {9,11,13,14}) {
        const unsigned scale=1u<<(grass::pageLevel-level);
        const NodeId page{face,grass::pageLevel,15217u+face*97u,16923u-face*53u};
        const NodeId owner{face,level,page.x/scale,page.y/scale};
        grass::PagePatch p{owner,nodeCenterDirection(owner)*radius,32,{}};
        const auto b=nodeBounds(owner);
        const double pitch=nodeEdgeLengthM(owner,radius)/32.;
        for (int y=0; y<=32; ++y) for (int x=0; x<=32; ++x) {
            const auto up=faceUvToDirection(face,b.u0+b.size*x/32.,b.v0+b.size*y/32.);
            const double h=pitch*rng.range(-.16,.16);
            p.vertices.push_back({toFloat(up*(radius+h)-p.origin),.95f,.35f,.2f,.3f});
        }
        const grass::PageRequest request{page,grass::PageSource::whole(p),400.};
        grass::Page result;
        CHECK(grass::buildPage(world,page,request.source,result));
        CHECK(!result.groups.empty());
        for (double height : {0.,60.,140.,345.,400.}) {
            const auto eye=result.origin+nodeCenterDirection(page)*height+result.east*125.;
            const double clear=FieldStream::HiddenCardRadiusM(request,eye,radius,24.);
            if (clear<=0.) { ++retained; continue; }
            for (const auto& group : result.groups) {
                const auto delta=eye-result.origin-toDouble(group.offset);
                auto up=normalized(toDouble(group.normal));
                if (dot(up,delta)<0.) { up=up*(-1.); }
                // Move the full certified distance toward the closest
                // direction where the material could become visible.
                const auto tangent=normalized(delta-up*dot(up,delta));
                const auto toward=up*std::sqrt(1.-cutoff*cutoff)-tangent*cutoff;
                CHECK(std::abs(dot(normalized(delta-toward*clear),up))>=cutoff);
                ++probes;
            }
        }
    }
    CHECK(probes>1000);
    CHECK(retained>0);
}
