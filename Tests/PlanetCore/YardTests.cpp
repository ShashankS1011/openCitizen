#include "PlanetYards.h"
#include "PlanetChunkMesh.h"
#include "PlanetScatter.h"
#include "PlanetCubeSphere.h"
#include "TestHarness.h"

using namespace planet;

TEST(yard_tilt_and_distance) {
    YardGrading yards;
    CHECK(!yards.add({1260.,0.,1.,4.,1.,0.,1.,.15,-.04,1.,4.}));
    CHECK(!yards.add({0.,0.,1.,4.,1.,0.,0.,.15,-.04,1.,4.}));
    CHECK(!yards.add({0.,0.,1.,4.,1.,0.,1.,.15,-.04,1.,0.}));
    CHECK(yards.add({-24.,48.,1.,4.,1.,0.,1.,.15,-.04,1.,4.}));
    CHECK(yards.count()==1);
    CHECK(yards.sample(-24.,48.).floor==1.);
    CHECK(yards.sample(-24.,52.).share==1.);
    CHECK(yards.sample(-24.,54.).share<1.);
    CHECK(yards.sample(-28.,48.).share==.5);
    CHECK(yards.sample(-20.,48.).share==.5);
    CHECK(std::abs(yards.sample(-23.,50.).floor-1.07)<1.e-10);
    CHECK(yards.sample(-30.,48.).share==0.);
    CHECK(yards.sample(12000.,48.).share==0.);
    CHECK(yards.sample(-24.,-1248.).share==0.);
}

TEST(yard_skirts_leave_neighbours_anchored) {
    YardGrading a,b;
    const YardFooting lo={3.,-1.,-.36,1.,3.,1.,0.,.01,0.,1.,5.};
    const YardFooting hi={9.,-1.,.41,1.,3.,1.,0.,.01,0.,1.,5.};
    a.add(lo); a.add(hi); b.add(hi); b.add(lo);
    CHECK(std::abs(a.sample(5.,0.).floor+.34)<1.e-10);
    CHECK(std::abs(a.sample(7.,0.).floor-.39)<1.e-10);
    double previous=0.;
    for(int i=-200;i<1500;++i) {
        auto one=a.sample(i*.01,1.);
        auto two=b.sample(i*.01,1.);
        CHECK(std::abs(one.floor-two.floor)<1.e-10);
        CHECK(one.share==two.share);
        if (i> -200) CHECK(std::abs(previous-one.floor*one.share)<.016);
        previous=one.floor*one.share;
    }
}

TEST(yard_plane_overrides_filtered_dunes) {
    auto params=makeDesertParams(647000.,7519u);
    TerrainModel terrain(params);
    const auto axis=normalized(Vec3d{.1,-.9,-.15});
    TerrainModel::SiteTerraceField field;
    field.gridW=field.gridH=2;
    field.heightsM.assign(4,0.);
    field.weights.assign(4,0);
    field.innerRadiusM=1.;
    field.blendM=15.;
    const Vec3d north=normalized(Vec3d{.2,-.1,1.});
    const auto ref=terrain.addTerracedCitySite(axis,north,field);
    const double r=params.radiusM+ref.heightM;
    auto at=[&](double e,double n) {
        return normalized(axis*r+ref.east*e+ref.north*n);
    };
    const auto base=terrain.heightAt(at(738.,-483.));
    auto yards=std::make_shared<YardGrading>();
    yards->add({738.,-483.,-2.6,4.,3.,.8,.6,.071,-.017,1.4,6.});
    field.yards=yards;
    terrain.addTerracedCitySite(axis,north,field);
    CHECK(terrain.sites().size()==1);
    CHECK(terrain.siteAt(at(738.,-483.))==1.);
    CHECK(terrain.siteBlendAt(at(738.,-483.))==1.);
    CHECK(terrain.siteAt(at(717.,-483.))==0.);
    CHECK(terrain.siteBlendAt(at(717.,-483.))==0.);
    CHECK(std::abs(base-terrain.heightAt(at(738.,-483.)))>.1);
    for (double minWave:{0.,2.,24.,160.}) {
        for(int i=-3;i<=3;++i) {
            const auto p=terrain.surfacePoint(at(738.+i,-483.-1.),minWave);
            CHECK(std::abs(dot(p,axis)-r+2.6-.071*i-.017)<.002);
        }
    }
    ChunkMesh patch;
    ChunkMeshParams opt;
    opt.skirts=false;
    buildChunkMesh(terrain,nodeContaining(at(738.,-483.),levelForEdgeLength(params.radiusM,28.)),opt,patch);
    int near=0;
    for(const Vec3f& v:patch.positions) {
        const Vec3d p=patch.origin+Vec3d{v.x,v.y,v.z};
        const double e=dot(p,ref.east)-738.,n=dot(p,ref.north)+483.;
        if (std::abs(e)<2. && std::abs(n)<2.) {
            CHECK(std::abs(dot(p,axis)-r+2.6-.071*e+.017*n)<.002);
            ++near;
        }
    }
    CHECK(near>=4);
}
