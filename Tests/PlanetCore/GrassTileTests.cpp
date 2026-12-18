#include "PlanetGrassTiles.h"
#include "PlanetGrassOffsets.h"
#include "PlanetWoodland.h"
#include "TestHarness.h"

using namespace planet;

TEST(grass_tile_counts_keep_the_forest_thinning_and_cube_face_gain) {
    const auto weights = grass::layerWeights(640000.);
    CHECK_NEAR(weights[0]+weights[1]+weights[2],1.,1.e-12);
    CHECK(weights[0]>.64 && weights[2]>.07);
    const double area = grass::pitch*grass::pitch;
    const double all = area*grass::nominalSitesM2*meadowSiteCorrection(kArdenValley,640000.,180.);
    CHECK(all>97.);
    for (double expected : {0.,.9,6.,12.,36.,59.5,97.,all,all*weights[1],194.,211.5}) {
        double result = 0.;
        constexpr int count = 65536;
        for (int k=0; k<count; ++k) {
            int total = 0;
            grass::groups(expected,grass::key(k-32768,-127,42),[&](int level,int) {
                total += grass::roots[level];
            });
            result += total;
            if (std::abs(total-expected)>13.) CHECK(false);
        }
        CHECK_NEAR(result/count,expected,.10);
    }
}

TEST(grass_frustum_includes_leaning_plants) {
    const grass::Lens view({1.,2.,3.},{1.,0.,0.},{0.,1.,0.},{0.,0.,1.},90.,2.);
    CHECK(view.intersects({11.,12.,8.},.01));
    CHECK(view.intersects({11.,13.,8.},1.));
    CHECK(!view.intersects({11.,14.,8.},1.));
    CHECK(!view.intersects({11.,12.,10.},1.));
    CHECK(!view.intersects({-4.,2.,3.},1.));
    CHECK(view.intersects({0.,2.,3.},2.));
}

TEST(grass_surface_projection_has_no_holes_at_mixed_resolution_boundaries) {
    using Point = grass::Point2;
    int hits[8][8]{};
    auto add = [&](Point a, Point b, Point c) {
        grass::raster(a,b,c,12,[&](int x,int y,double u,double v,double w) {
            CHECK_NEAR(u+v+w,1.,1.e-10);
            CHECK_NEAR(x+.5,u*a.x+v*b.x+w*c.x,1.e-10);
            CHECK_NEAR(y+.5,u*a.y+v*b.y+w*c.y,1.e-10);
            if (x>=-4 && x<4 && y>=-4 && y<4) ++hits[x+4][y+4];
            else CHECK(false);
        });
    };
    add({-4.,-4.},{.5,-4.},{.5,4.});
    add({-4.,4.},{.5,4.},{-4.,-4.});
    for (int i=-4; i<4; ++i) {
        add({.5,double(i)},{4.,double(i)},{4.,i+1.});
        add({.5,double(i)},{.5,i+1.},{4.,i+1.});
    }
    for (const auto& row : hits) for (int n : row) CHECK(n>=1 && n<=2);
}


TEST(grass_offsets_remain_in_their_cell_and_have_no_fixed_phase) {
    using namespace grass::offsets;
    for(int species=0;species<3;++species){
        double xsum=0.,ysum=0.,xpower=0.,ypower=0.;
        int samples=0;
        for(int x=-110;x<110;++x)for(int y=-110;y<110;++y){
            const auto choice=grass::key(x,y,42);
            const auto p=plan(x,y,species,0,choice);
            const auto again=plan(x,y,species,0,choice);
            if(std::abs(p.offset.x)>.5 || std::abs(p.offset.y)>.5 ||
                !std::isfinite(p.spin) || p.offset.x!=again.offset.x ||
                p.offset.y!=again.offset.y || p.spin!=again.spin) CHECK(false);
            xsum+=p.offset.x;ysum+=p.offset.y;
            xpower+=std::cos(kPi*2*p.offset.x);
            ypower+=std::cos(kPi*2*p.offset.y);
            ++samples;
        }
        CHECK_NEAR(xsum/samples,0.,.03);
        CHECK_NEAR(ysum/samples,0.,.03);
        CHECK_NEAR(xpower/samples,0.,.07);
        CHECK_NEAR(ypower/samples,0.,.07);
    }
}

TEST(grass_offsets_follow_the_drawn_surface_at_quad_and_patch_edges) {
    using namespace grass::offsets;
    using P=grass::Point2;
    constexpr int side=5;
    auto get=[](int i){return P{.25+.5*(i%side),.25+.5*(i/side)};};
    const Hit origin{12,13,18,.5,0.,.5,false};
    auto test=[&](P delta,double x,double y){
        int fetches=0;
        const auto hit=contact(side,[&](int i){
            CHECK(i>=0&&i<side*side);++fetches;return get(i);
        },origin,1,1,delta);
        CHECK(hit.moved);
        CHECK(fetches>0);
        CHECK_NEAR(hit.wa+hit.wb+hit.wc,1.,1.e-12);
        CHECK_NEAR(get(hit.a).x*hit.wa+get(hit.b).x*hit.wb+get(hit.c).x*hit.wc,x,1.e-8);
        CHECK_NEAR(get(hit.a).y*hit.wa+get(hit.b).y*hit.wb+get(hit.c).y*hit.wc,y,1.e-8);
    };
    test({.4,-.4},1.9,1.1);
    test({-.4,.45},1.1,1.95);
    test({-.025,.08},1.475,1.58);
    const Hit edge{0,1,6,.5,0.,.5,false};
    const auto backed=contact(side,get,edge,0,0,{-.48,-.48});
    CHECK(backed.moved);
    CHECK_NEAR(get(backed.a).x*backed.wa+get(backed.b).x*backed.wb+get(backed.c).x*backed.wc,.26,1.e-8);
    const auto unchanged=contact(side,[](int){return P{0.,0.};},edge,0,0,{.44,.2});
    CHECK(!unchanged.moved);
    CHECK(unchanged.a==edge.a && unchanged.wa==edge.wa);
}
