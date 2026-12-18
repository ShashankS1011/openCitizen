#include "PlanetIslandCanopy.h"
#include "TestHarness.h"

using namespace planet;
namespace {
// The independent Ocean accept/reject equation before the optical extension.
double referenceIsland(const TerrainModel& t, Vec3d dir,const TerrainSample& s,double slope) {
    if(s.underWater() || slope>=30.)return 0.;
    const double above=heightAboveWaterM(s),low=slope<10.?1.15:.95;
    if(above<low)return 0.;
    const double temp=smoothstep(2.,9.,t.climateAt(dir,s.heightM).temperatureC);
    if(temp<=.01)return 0.;
    const double broad=gradientNoise3(dir*(t.radiusM()/135.),t.params().seed+8353u);
    const double fine=gradientNoise3(dir*(t.radiusM()/26.),t.params().seed+8394u);
    const double a=.38+.52*smoothstep(-.28,.34,fine);
    const double b=.62+.34*smoothstep(-.30,.28,broad*.60+fine*.40);
    return std::clamp((a+smoothstep(4.5,16.,above)*(b-a))*(.30+.70*smoothstep(low,low+1.45,above))
                      *(1.-smoothstep(22.,30.,slope))*temp,0.,.94);
}

bool covered(const island::CutMap& map, NodeId node, double u, double v) {
    if(!map.side)return false;
    auto b=nodeBounds(node);
    int x=int(std::floor(((u-b.u0)/b.size-map.x)*map.scale*map.side));
    int y=int(std::floor(((v-b.v0)/b.size-map.y)*map.scale*map.side));
    return x>=0 && x<map.side && y>=0 && y<map.side && map.pixels[size_t(y*map.side+x)]!=0;
}
}

TEST(island_canopy_preserves_ocean_root_grid_and_acceptance) {
    const TerrainModel t(makeOceanParams(510000.,89u));
    const auto site=normalized(Vec3d(.521108338893,.601357612698,.605652640369));
    const auto anchor=nodeContaining(site,levelForEdgeLength(t.radiusM(),200.));
    const double edge=nodeEdgeLengthM(anchor,t.radiusM());
    const int count=int(std::round(edge/island::spacingM));
    CHECK(count==23);
    CHECK_NEAR(edge*edge/(count*count),72.31103,.00001);
    int accepted=0, rejected=0;
    for(int j=-2;j<=2;++j) for(int i=-2;i<=2;++i) {
        auto node=anchor;
        node.x=uint32_t(int(node.x)+i);node.y=uint32_t(int(node.y)+j);
        auto bounds=nodeBounds(node);
        const uint64_t seed=mix64(packNodeId(node)^mix64((uint64_t(t.params().seed)<<32)|109ull));
        auto next=[](uint64_t& state){return hashToUnit(state=mix64(state));};
        for(int y=0;y<count;++y)for(int x=0;x<count;++x) {
            uint64_t state=seed+uint64_t(y*count+x)*0x9E3779B97F4A7C15ull;
            double u=bounds.u0+bounds.size/count*(x+(.12+.76*next(state)));
            double v=bounds.v0+bounds.size/count*(y+(.12+.76*next(state)));
            double keep=next(state);
            auto d=faceUvToDirection(node.face,u,v);
            auto s=t.sampleAt(d);
            double slope=s.underWater()?0.:t.slopeDegAt(d);
            auto q=island::grove(t,d,s,slope);
            double old=referenceIsland(t,d,s,slope);
            CHECK(q.chance==old);
            CHECK((keep<old)==(keep<q.chance));
            CHECK(q.suitability>=0. && q.suitability<=1.);
            if(keep<q.chance)++accepted;else ++rejected;
        }
    }
    CHECK(accepted>10);
    CHECK(rejected>10);
}

TEST(island_canopy_keeps_swash_steep_and_cold_surfaces_clear) {
    const TerrainModel t(makeOceanParams(510000.,89u));
    TerrainSample s;
    auto d=normalized(Vec3d(.521108338893,.601357612698,.605652640369));
    s.waterHeightM=0.;
    s.heightM=1.10;
    CHECK(island::grove(t,d,s,4.).chance==0.);
    CHECK(island::grove(t,d,s,11.).chance>0.);
    s.heightM=12.;
    CHECK(island::grove(t,d,s,5.).chance>.35);
    CHECK(island::grove(t,d,s,30.).chance==0.);
    s.waterHeightM=11.6;
    CHECK(island::grove(t,d,s,3.).chance==0.);
    s.waterHeightM=13.;
    CHECK(island::grove(t,d,s,3.).chance==0.);
    s.heightM=27000.;
    CHECK(island::grove(t,d,s,1.).chance==0.);
}

TEST(island_clearing_stays_on_rotated_footprint_across_lods) {
    const double r=510000.;
    island::Clearings cuts;
    for(int face=0;face<6;++face) {
        cuts.reset();
        auto corner=[&](double x,double y) {
            return faceUvToDirection(face,(.78*x-.62*y)/r,(.62*x+.78*y)/r)*r;
        };
        cuts.add({corner(-18.,-6.),corner(18.,-6.),corner(18.,6.),corner(-18.,6.)});
        for(int level:{6,8,10,12,15}) {
            for(double x:{-12.,-2.,2.,12.})for(double y:{-4.,0.,4.}) {
                auto p=corner(x,y);
                auto uv=directionToFaceUv(normalized(p));
                auto node=nodeContaining(normalized(p),level);
                auto crop=cuts.raster(node,r);
                CHECK(crop.side<=512);
                CHECK(covered(crop,node,uv.u,uv.v));
            }
            auto p=normalized(corner(0.,14.));
            auto uv=directionToFaceUv(p);
            auto node=nodeContaining(p,level);
            CHECK(!covered(cuts.raster(node,r),node,uv.u,uv.v));
        }
        CHECK(cuts.raster(nodeContaining(normalized(corner(4000.,0.)),10),r).side==0);
        cuts.reset();
        CHECK(cuts.raster(nodeContaining(normalized(corner(0.,0.)),10),r).side==0);
    }
}

TEST(island_clearance_survives_cube_face_boundaries_and_small_ramps) {
    const double r=510000.;
    island::Clearings cuts;
    auto p=[&](double x,double y){return normalized(Vec3d(r-x,r+x,y));};
    cuts.add({p(-5.,-1.)*r,p(5.,-1.)*r,p(5.,1.)*r,p(-5.,1.)*r});
    for(double x:{-.2,.2})for(double y:{-.2,.2}) {
        const auto d=p(x,y);
        auto node=nodeContaining(d,8);
        auto uv=directionToFaceUv(d);
        CHECK(covered(cuts.raster(node,r),node,uv.u,uv.v));
    }
}
