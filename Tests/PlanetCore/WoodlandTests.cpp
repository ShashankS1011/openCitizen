#include "PlanetWoodland.h"
#include "PlanetMeadowGrid.h"
#include "PlanetChunkMesh.h"
#include "PlanetBiomes.h"
#include "PlanetCubeSphere.h"
#include "TestHarness.h"

#include <algorithm>
#include <array>

using namespace planet;

TEST(woodland_floor_matches_rendered_facets) {
    TerrainParams params = makeEarthlikeParams(640000.,42u);
    params.rivers = false;
    TerrainModel land(params);
    const int leaf = levelForEdgeLength(params.radiusM,19.);
    TestRandom rng(8721);
    int stands = 0, glades = 0, seedlings = 0, coastal = 0;
    std::array<int,FloorSpeciesCount> count{};
    int firDebris = 0, groveDebris = 0;
    double worst = 0.;
    for (int probe=0; probe<10000 && stands<15; ++probe) {
        const Vec3d up = rng.direction();
        const auto at = land.sampleAt(up);
        const double canopy = forestCoverAt(land,up,at,land.slopeDegAt(up));
        const auto node = nodeContaining(up,leaf);
        std::vector<ForestFloorItem> first,second;
        if (at.heightM < -35. && coastal < 8) {
            scatterForestFloor(land,node,true,first);
            CHECK(first.empty());
            ++coastal;
        }
        if (canopy==0. && at.heightM>0. && glades < 6) {
            scatterForestFloor(land,node,true,first);
            CHECK(first.size()<64);
            ++glades;
        }
        if (canopy<.86 || land.climateAt(up,at.heightM).moisture<.5) continue;
        ++stands;
        scatterForestFloor(land,node,true,first);
        scatterForestFloor(land,node,true,second);
        CHECK(first.size()==second.size());
        ChunkMesh patch;
        ChunkMeshParams opt;
        opt.skirts=false;
        buildChunkMesh(land,node,opt,patch);
        std::array<bool,2048> occupied{};
        for (size_t i=0;i<first.size();++i) {
            const auto& item = first[i];
            const auto& form = item.form;
            CHECK(length(form.position-second[i].form.position)==0.);
            CHECK(form.variant==second[i].form.variant);
            CHECK(item.facet*3u+2u < patch.surfaceIndexCount);
            CHECK(!occupied[item.facet]);
            occupied[item.facet] = true;
            const auto vertex = [&](unsigned corner) {
                return toDouble(patch.positions[patch.indices[item.facet*3u+corner]]);
            };
            const auto a=vertex(0), b=vertex(1), c=vertex(2);
            const auto normal = normalized(cross(b-a,c-a));
            const auto p = form.position-patch.origin;
            worst = std::max(worst,std::abs(dot(p-a,normal)));
            CHECK(dot(normal,toDouble(form.up))>.99999);
            CHECK(dot(cross(b-a,p-a),normal)>-1.e-5);
            CHECK(dot(cross(c-b,p-b),normal)>-1.e-5);
            CHECK(dot(cross(a-c,p-c),normal)>-1.e-5);
            CHECK(form.variant<FloorSpeciesCount);
            CHECK(item.age>=0.f && item.age<=1.f);
            CHECK(item.shade>=0.f && item.shade<=1.f);
            ++count[form.variant];
            if (form.variant<=FallenCone) ++firDebris;
        }
        second.clear();
        scatterForestFloor(land,node,false,second);
        for (const auto& item : second) if (item.form.variant<=FallenCone) ++groveDebris;
        std::vector<ScatterInstance> young;
        scatterSaplings(land,nodeContaining(up,levelForEdgeLength(params.radiusM,48.)),true,young);
        for (const auto& tree : young) {
            CHECK(tree.scale>.1f && tree.scale<2.8f);
            CHECK(tree.variant<3);
            CHECK_NEAR(length(tree.position)-land.radiusM(),land.heightAt(normalized(tree.position)),.001);
            ++seedlings;
        }
    }
    std::printf("    woodland %d stands, %d young firs, facets max error %.4fmm. Needles %d, cones %d, oak %d, maple %d, sorrel %d\n",
                stands,seedlings,worst*1000.,count[0],count[1],count[2],count[3],count[4]);
    CHECK(stands==15 && glades==6 && coastal==8);
    CHECK(seedlings>=40);
    CHECK(firDebris>groveDebris*3);
    CHECK(worst<.00003);
    for (int total:count) CHECK(total>0);
}


TEST(woodland_grass_yields_to_leaf_mats_not_clearings) {
    double wet=0.,open=0.,base=0.,smallest=1.,largest=0.;
    for (int n=0; n<1024; ++n) {
        const Vec3d p(.97*n,2634.-.2*n,660401.);
        const auto initial=groundGrowthAt(p,45u,1.,.07);
        auto a=initial,b=initial,c=initial;
        shelterForestFloor(a,p,45u,1.);
        shelterForestFloor(b,p,45u,.18);
        shelterForestFloor(c,p+Vec3d(0.,.0001,0.),45u,1.);
        CHECK(b.grassChance==initial.grassChance && b.grassHeight==initial.grassHeight && b.grassSpread==initial.grassSpread);
        CHECK(a.grassChance>0. && a.grassChance<initial.grassChance);
        CHECK(a.grassHeight>0. && a.grassHeight<initial.grassHeight);
        CHECK(a.grassSpread>0. && a.grassSpread<initial.grassSpread);
        CHECK(a.litter==initial.litter && a.fronds==initial.fronds);
        CHECK(std::abs(a.grassChance-c.grassChance)<.001);
        const auto fraction=a.grassChance/initial.grassChance;
        smallest=std::min(smallest,fraction);
        largest=std::max(largest,fraction);
        wet+=a.grassChance*a.grassSpread*a.grassHeight;
        open+=b.grassChance;
        base+=initial.grassChance*initial.grassSpread*initial.grassHeight;
    }
    CHECK(open>base);
    CHECK(wet<.29*base && wet>.02*base);
    CHECK(largest-smallest>.15);
}


TEST(meadow_masks_use_the_actual_cube_face_footprint) {
    constexpr double radius=640000., eps=1.e-5;
    const double nominal=meadowSiteCorrection({1.,0.,0.},radius,0.);
    CHECK(nominal>1.02 && nominal<1.03);
    for (int face=0; face!=6; ++face) for (int i=-10; i<=10; ++i) for (int j=-10; j<=10; ++j) {
        const double u=.1*i,v=.1*j;
        const Vec3d up=faceUvToDirection(face,u,v);
        const Vec3d dx=(faceUvToDirection(face,u+eps,v)-faceUvToDirection(face,u-eps,v))*(.5/eps);
        const Vec3d dy=(faceUvToDirection(face,u,v+eps)-faceUvToDirection(face,u,v-eps))*(.5/eps);
        const double actual=length(cross(dx,dy))*16./(kPi*kPi);
        CHECK_NEAR(meadowSiteCorrection(up,radius,0.)*actual,nominal,1.e-8);
    }
}

TEST(meadow_masks_recover_independent_scatter_and_growth) {
    const TerrainModel land(makeEarthlikeParams(640000.,42u));
    BiomeRegistry biomes;
    CHECK(biomes.loadFromJsonFile("Content/Data/Planets/planet_biomes.json"));
    TestRandom rng(12984);
    int sites=0,woods=0,transitions=0;
    for (int probe=0;probe!=3000;++probe) {
        const Vec3d dir=rng.direction();
        auto at=land.sampleAt(dir);
        const double slope=land.slopeDegAt(dir);
        const double trees=forestCoverAt(land,dir,at,slope);
        const auto near=meadowFootprintAt(land,nullptr,dir,at,slope,trees,.5);
        const auto far=meadowFootprintAt(land,&biomes,dir,at,slope,trees,40.);
        auto growth=groundGrowthAt(dir*land.radiusM(),42u,trees,at.flowMask);
        shelterForestFloor(growth,dir*land.radiusM(),42u,trees);
        double weight=0.,candidates=0.;
        for (uint32_t id=10;id<=12;++id) {
            const auto layer=meadowLayer(id);
            const double count=1./(layer.spacingM*layer.spacingM);
            weight+=count*scatterDensityAt(land,layer,dir,at,slope);
            candidates+=count;
        }
        const double expected=(weight/candidates)*growth.grassChance*growth.grassSpread*growth.grassSpread;
        CHECK_NEAR(near.projectedDensity,expected*meadowSiteCorrection(dir,land.radiusM(),at.heightM),1.e-10);
        CHECK(far.projectedDensity>=0. && far.projectedDensity<1.7);
        CHECK(far.pasture>=0. && far.pasture<=1.);
        if (expected<=0.) { CHECK_NEAR(far.projectedDensity,0.,1.e-10); continue; }
        ++sites;
        CHECK_NEAR(near.aspect,growth.grassHeight/growth.grassSpread,1.e-10);
        if (far.pasture>0. && far.pasture<1.) ++transitions;
        if (trees>.3) ++woods;
        at.waterHeightM=at.heightM+1.;
        CHECK_NEAR(meadowFootprintAt(land,&biomes,dir,at,slope,trees,1.).projectedDensity,0.,1.e-10);
    }
    CHECK(sites>10);
    CHECK(transitions>1);
    CHECK(woods>0);
}

TEST(meadow_grid_preserves_faces_and_partial_residency) {
    namespace m = planet::meadow;
    static_assert(m::width == 128 && m::height == 780 && m::count == 99840);
    std::array<uint8_t,m::count> out{};
    const auto at=[&](int face,int x,int y){return out[(face*m::faceRows+1+y)*m::width+x];};
    constexpr int weights[3]={143,74,38};
    for (int face=0;face<6;++face) {
        NodeId tile{uint8_t(face),16,1023,1023};
        const auto g=m::address(tile,16);
        CHECK(g.x==127 && g.y==face*m::width+127 && g.span==1.f);
        const auto fine=m::address({uint8_t(face),20,16383,16383},16);
        CHECK(fine.x==127.9375f && fine.y==face*m::width+127.9375f && fine.span==.0625f);
        const auto finer=m::address({uint8_t(face),28,268435455u,268435455u},16);
        CHECK(finer.x==128.f-1.f/4096.f && finer.y==(face+1)*m::width-1.f/4096.f && finer.span==1.f/4096.f);
        const auto coarse=m::address({uint8_t(face),14,63,77},16);
        CHECK(coarse.x==124 && coarse.y==face*m::width+52 && coarse.span==4.f);
        for(int flag=0;flag<8;++flag) {
            for(int ordering=0;ordering<3;++ordering) {
                int expected=0;
                for(int k=0;k<3;++k) {
                    const int l=(k+ordering)%3;
                    if((flag&(1<<l))!=0) {
                        expected+=weights[l];
                        m::stamp(out.data(),tile,16,l);
                        m::stamp(out.data(),tile,16,l);
                    }
                }
                CHECK(at(face,127,127)==expected && at(face,127,-1)==expected);
                for(int k=0;k<3;++k) {
                    if((flag&(1<<k))!=0)expected-=weights[k];
                    m::set(out.data(),tile,16,k,false);
                    m::set(out.data(),tile,16,k,false);
                    CHECK(at(face,127,127)==expected && at(face,127,-1)==expected);
                }
            }
        }
        NodeId lower{uint8_t(face),15,128,64};
        m::stamp(out.data(),lower,16,2);
        for(int y:{0,1,128})for(int x:{0,1})CHECK(at(face,x,y)==38);
        CHECK(at(face,2,0)==0 && at(face,1,2)==0 && at(face,1,-1)==0);
        CHECK(std::count(out.begin(),out.end(),38)==6);
        m::set(out.data(),lower,16,2,false);
    }
    m::stamp(out.data(),{},-1,0);
    m::stamp(out.data(),{6,0,0,0},16,0);
    m::stamp(out.data(),{5,8,0,0},7,0);
    m::stamp(out.data(),{0,1,0,0},16,3);
    m::stamp(nullptr,{},16,0);
    CHECK(std::all_of(out.begin(),out.end(),[](auto v){return v==0;}));
    m::stamp(out.data(),{5,0,0,0},16,0);
    CHECK(std::count(out.begin(),out.end(),143)==m::width*m::faceRows);
}
