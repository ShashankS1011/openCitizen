#include "PlanetGrove.h"
#include "PlanetScatter.h"
#include "TestHarness.h"
#include <vector>

namespace {
using namespace planet;
using GridBytes = std::vector<uint8_t>;
using P = planet::NodeId;
constexpr int n=grove::side, l=grove::level;
double smooth(double x) {
    x=std::clamp(x,0.,1.);
    return x*x*(3.-2.*x);
}

// Independent bilinear sample of a row with duplicated end gutters, using
// the same cube address and edge ramp as the proposed Sward parent.
double sample(const GridBytes& img,P node,double a,double b) {
    const auto t=meadow::address(node,l);
    auto centre=[](double coord) {
        const double f=(coord-std::floor(coord))-.5;
        return std::floor(coord)+std::copysign(smooth((std::abs(f)-.42)/.16),f);
    };
    const double u=centre(t.x+a*t.span);
    const double y=t.y+b*t.span;
    const double row=std::floor(y)-128.*std::floor(y/128.);
    const double v=130.*std::floor(t.y/128.)+1.+row+(centre(y)-std::floor(y));
    const int ix=int(std::floor(u)), iy=int(std::floor(v));
    const auto texel=[&](int x,int z){
        return img[size_t(z*128+((x+128)%128))]/255.;
    };
    const auto rowSample=[&](int j){return (1.-u+ix)*texel(ix,j)+(u-ix)*texel(ix+1,j);};
    return (1.-v+iy)*rowSample(iy)+(v-iy)*rowSample(iy+1);
}

void paint(GridBytes& m, P p, uint8_t value) { grove::detail::stamp(m.data(),p,value); }
}

TEST(grove_no_change_to_native_forest_grid_or_sward) {
    const auto level=levelForEdgeLength(grove::radiusM,200.);
    CHECK(level-2==grove::level);
    const double edge=nodeEdgeLengthM({0,uint8_t(level),0,0},grove::radiusM);
    const int grid=int(std::lround(edge/13.8));
    CHECK(grid==(grove::level==11 ? 14 : 18)); // cells of 192 m, or of 245: trees equally far apart
    CHECK_NEAR(edge*edge/(grid*grid),grove::level==11 ? 187.58746 : 185.92372,.00001);
    CHECK_NEAR(forestLayer().scaleMin,.8,1e-6);
    CHECK_NEAR(forestLayer().scaleMax,1.35,1e-6);
    CHECK(meadow::width==128 && meadow::height==780 && meadow::count==99840);
    grove::Area alder;
    CHECK(!alder.valid());
    alder.add(8.,9.,14.,2.);
    alder.add(6.,4.,7.,2.);
    CHECK(alder.valid());
    CHECK_NEAR(alder.sideM2/alder.total,.88149*(8.5*14.+5.*7.)*.5,.01);
    CHECK_NEAR(alder.topM2/alder.total,1.0932*(8.*9.+6.*4.)*.5,.01);
}

TEST(grove_crossover_at_cell_edges_lod_and_ring_wrap) {
    GridBytes m(meadow::count);
    for (uint8_t face=0;face<6;++face) {
        std::fill(m.begin(),m.end(),0);
        paint(m,{face,l,127,127},255);
        paint(m,{face,l,128,128},255);
        const P coarse{face,l-2,31,31}, fine{face,l+1,255,255};
        for(int k=0;k<=400;++k){
            const double t=double(k)/400.;
            const double onLeft=sample(m,{face,l,127,127},1.-.2*t,.5);
            const double onRight=sample(m,{face,l,128,127},.2*t,.5);
            CHECK_NEAR(onLeft+onRight,1.,1.e-8);
            CHECK_NEAR(onLeft,sample(m,coarse,1.-.05*t,.875),1.e-8);
            CHECK_NEAR(onLeft,sample(m,fine,1.-.4*t,0.),1.e-8);
            CHECK_NEAR(onLeft,sample(m,{face,l,127,127},.5,1.-.2*t),1.e-8);
            CHECK_NEAR(sample(m,{face,l,128,127},.5,1.-.2*t),onRight,1.e-8);
        }
        CHECK_NEAR(sample(m,{face,l,127,127},1.,1.),.5,1.e-9);
        CHECK_NEAR(sample(m,{uint8_t((face+1)%6),l,127,127},.99,.99),0.,1.e-9);
    }
}

TEST(grove_cross_face_guard_texels_preserve_tree_ownership) {
    GridBytes m(meadow::count);
    for(uint8_t f=0;f<6;f++) for(int edge=0;edge<4;++edge) {
        for(uint32_t along:{0u,1u,126u,127u,128u,511u,771u,1022u,1023u}) {
            std::fill(m.begin(),m.end(),0);
            const bool horizontal=edge<2,low=edge%2==0;
            const uint32_t border=low?0u:n-1u;
            const P tile{f,l,horizontal?along:border,horizontal?border:along};
            const auto b=nodeBounds(tile);
            const double t=low?0.:1.;
            const double x=b.u0+b.size*(horizontal?.5:t),y=b.v0+b.size*(horizontal?t:.5);
            auto pos=faceUvToDirection(f,x,y);
            auto mid=faceUvToDirection(f,b.u0+b.size*.5,b.v0+b.size*.5);
            const auto other=nodeContaining(normalized(pos+(pos-mid)*.05),l);
            CHECK(other.face!=tile.face);
            paint(m,tile,253);
            paint(m,other,37);
            Vec3d normal,u,v;
            faceAxes(other.face,normal,u,v);
            const double xx=std::atan(dot(pos,u)/dot(pos,normal))*4./kPi;
            const double yy=std::atan(dot(pos,v)/dot(pos,normal))*4./kPi;
            const auto o=nodeBounds(other);
            const double a=sample(m,tile,horizontal?.5:t,horizontal?t:.5);
            const double c=sample(m,other,(xx-o.u0)/o.size,(yy-o.v0)/o.size);
            CHECK_NEAR(a,145./255.,1.e-8);
            CHECK_NEAR(a,c,1.e-8);
        }
    }
}

TEST(grove_reverses_during_load_and_retires_without_a_jump) {
    grove::Ring ring;
    GridBytes pixels(meadow::count);
    const P cell{2,l,511,613};
    auto eye=nodeCenterDirection(cell);
    auto advance=[&](bool active,double dt) {
        ring.begin();
        if(active) { ring.mark(cell); ring.mark(cell); }
        return ring.write(pixels.data(),eye,dt);
    };
    double prior=0.;
    for(int i=0;i<180;++i){
        const bool active=i<6 || (i>=9 && i<83);
        const bool moving=advance(active,i==4||i==88?10.:1./60.);
        const double next=sample(pixels,cell,.5,.5);
        CHECK(active ? next>=prior : next<=prior);
        CHECK(std::abs(next-prior)<.151);
        if (i>=40 && i<83) CHECK(!moving && next==1.);
        if (i>=120) CHECK(!moving && next==0.);
        prior=next;
    }
    for(int i=0;i<40;++i) advance(true,1./60.);
    auto far=cell;
    far.x+=meadow::width;
    eye=nodeCenterDirection(far);
    CHECK(!advance(true,1./60.));
    CHECK(sample(pixels,far,.5,.5)==0.);
}
