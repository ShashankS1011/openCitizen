// Standalone C++20 regression. No engine headers or test fixture runtime.
#include "PlanetGrassDepth.h"
#include <cstdio>
#include "TestHarness.h"
#include <limits>
#include <random>

using namespace planet;
using namespace planet::grass;
namespace {
#define EXPECT_GRASS_DEPTH(x) CHECK(x)
using V=Vec3d;
struct Lens {
    int w=201,h=125;
    double hfov=88.;
    double focal()const{return .5*w/std::tan(hfov*(kPi/360.));}
    V at(double x,double y,double d) const{return {d,d*(x-w*.5)/focal(),d*(.5*h-y)/focal()};}
    void reset(DepthBuffer& d,Faces side=Faces::Both)const{
        EXPECT_GRASS_DEPTH(d.reset(w,h,hfov,.05,side));
    }
    void block(DepthBuffer& d,double x0,double y0,double x1,double y1,double dist) const {
        auto a=at(x0,y0,dist),b=at(x1,y0,dist),c=at(x1,y1,dist),e=at(x0,y1,dist);
        d.addTriangle(a,b,c);d.addTriangle(c,e,a);
    }
};
void basics(){
    DepthBuffer d;
    Lens lens;
    EXPECT_GRASS_DEPTH(d.visible({8,0,0},1));
    EXPECT_GRASS_DEPTH(!d.reset(-1,100));
    EXPECT_GRASS_DEPTH(!d.reset(1920,1080,0));
    EXPECT_GRASS_DEPTH(!d.reset(100,100,45.,-1.));
    lens.reset(d);
    EXPECT_GRASS_DEPTH(!d.ready());
    d.build();
    EXPECT_GRASS_DEPTH(d.ready());
    EXPECT_GRASS_DEPTH(d.visible({10,0,0},1));
    EXPECT_GRASS_DEPTH(d.visible({.1,0,0},.2));
    EXPECT_GRASS_DEPTH(d.visible({std::numeric_limits<double>::quiet_NaN(),0,0},.2));
    EXPECT_GRASS_DEPTH(!d.visible({-10,0,0},.25));
    EXPECT_GRASS_DEPTH(!d.visible({3,10,0},1));
    EXPECT_GRASS_DEPTH(d.visiblePixels({10,0,0},1)==d.projected({10,0,0},1).pixels());
    EXPECT_GRASS_DEPTH(d.exposedSamples({10,0,0},1)==d.projected({10,0,0},1).pixels());
    EXPECT_GRASS_DEPTH(d.projected({1,0,0},2).pixels()==uint64_t(lens.w*lens.h));
    EXPECT_GRASS_DEPTH(std::isinf(d.farthestM(12,67)));
}
void wall(){
    Lens l;DepthBuffer d;
    for(auto side:{Faces::Both,Faces::Positive,Faces::Negative}){
        l.reset(d,side);
        l.block(d,-500,-500,750,750,10.);
        d.addTriangle({0,1,2},{0,1,2},{0,1,2});
        d.addTriangle({1,0,0},{NAN,0,0},{NAN,1,0});
        EXPECT_GRASS_DEPTH(d.visible({14.,0.,0.},1.));
        d.build();d.build();
        EXPECT_GRASS_DEPTH(d.visible({14.,0.,0.},1.)==(side==Faces::Negative));
        if(side==Faces::Negative)continue;
        EXPECT_GRASS_DEPTH(d.visible({11.,0.,0.},1.));
        EXPECT_GRASS_DEPTH(d.visible({11.01,0.,0.},1.));
        EXPECT_GRASS_DEPTH(d.visible({11.8,0.,0.},1.,1.,1.));
        EXPECT_GRASS_DEPTH(!d.visible({11.8,0.,0.},1.));
        EXPECT_GRASS_DEPTH(!d.visible({1.e6,0.,0.},.01));
        EXPECT_GRASS_DEPTH(d.visiblePixels({22.,0.,0.},1.)==0);
        EXPECT_GRASS_DEPTH(d.exposedSamples({22.,0.,0.},1.)==0);
        EXPECT_GRASS_DEPTH(d.exposedSamples({8.,0.,0.},1.)>0);
        for(int y=0;y<l.h;++y)for(int x=0;x<l.w;++x){
            auto q=d.farthestM(x,y);
            EXPECT_GRASS_DEPTH(q>=10.&&q<10.001);
        }
    }
}
void silhouettes(){
    // Leave a 0.04 px gap between opaque walls. The pixel centre is hidden.
    // A tiny object can still be seen through this opening.
    Lens l;DepthBuffer d;l.reset(d);
    l.block(d,-99,-99,70.08,300,4.);
    l.block(d,70.12,-99,124.65,300,4.);
    d.build();
    EXPECT_GRASS_DEPTH(std::isinf(d.farthestM(70,29)));
    EXPECT_GRASS_DEPTH(d.visible(l.at(70.10,29.1,500.),.001,0.));
    EXPECT_GRASS_DEPTH(!d.visible(l.at(69.10,29.1,500.),.001,0.));
    EXPECT_GRASS_DEPTH(d.visible(l.at(124.,63.,20.),.25));
    EXPECT_GRASS_DEPTH(!d.visible(l.at(118.,63.,20.),.25));
    EXPECT_GRASS_DEPTH(d.visible(l.at(172.,64.,20.),.25));
    // Same endpoints and same projected side cannot close an open silhouette.
    l.reset(d);
    l.block(d,-99,-99,126.3,230,4.);
    l.block(d,-99,-99,126.3,230,4.);
    d.build();
    EXPECT_GRASS_DEPTH(d.visible(l.at(126.35,41.,9.),.001,0.));
}
void slopes(){
    Lens l;DepthBuffer d;l.reset(d);
    // A continuous piecewise-affine inverse depth surface with tiny triangles.
    auto point=[&](int x,int y) {
        const double X=.75*x+15.25,Y=.63*y+9.67;
        const double q=.07+.00023*X+.00011*Y;
        return l.at(X,Y,1./q);
    };
    for(int j=0;j<140;++j)for(int i=0;i<190;++i){
        auto a=point(i,j),b=point(i+1,j),c=point(i+1,j+1),e=point(i,j+1);
        d.addTriangle(a,b,c);d.addTriangle(a,c,e);
    }
    d.build();
    for(int j=12;j<95;++j)for(int i=17;i<155;++i) {
        double actual=1./(.07+.00023*i+.00011*j);
        double upper=d.farthestM(i,j);
        EXPECT_GRASS_DEPTH(upper>=actual-1.e-6&&upper<actual+.002);
        EXPECT_GRASS_DEPTH(d.visible(l.at(i,j,actual),0.,0.,0.));
        EXPECT_GRASS_DEPTH(!d.visible(l.at(i+.5,j+.5,actual+.1),0.,0.,0.));
    }
}
void crossing(){
    Lens l;DepthBuffer d;l.reset(d);
    V a=l.at(20,-45,.03),b=l.at(51,148,9.),c=l.at(181,109,9.);
    d.addTriangle(a,b,c);
    d.build();
    double covered=0.;
    for(int y=0;y<l.h;++y)for(int x=0;x<l.w;++x)if(std::isfinite(d.farthestM(x,y)))++covered;
    EXPECT_GRASS_DEPTH(covered>10.);
    EXPECT_GRASS_DEPTH(d.visible(l.at(0,0,.05),.005));
    EXPECT_GRASS_DEPTH(d.visible(l.at(48,5,100.),.05));
}
void randomized(){
    std::mt19937_64 r(44271);
    auto uniform=[&](double a,double b){return std::uniform_real_distribution<double>(a,b)(r);};
    for(int i=0;i<5;++i){
        Lens l{157+i*57,97+i*31,42.+22.*i};DepthBuffer d;
        l.reset(d);
        for(int k=0;k<42;++k)
            d.addTriangle(l.at(uniform(-4,l.w+4),uniform(-4,l.h+4),uniform(1,600)),
                          l.at(uniform(-4,l.w+4),uniform(-4,l.h+4),uniform(1,600)),
                          l.at(uniform(-4,l.w+4),uniform(-4,l.h+4),uniform(1,600)));
        d.build();
        for(int k=0;k<3200;++k){
            auto c=l.at(uniform(-20,l.w+20),uniform(-20,l.h+20),uniform(1,7000));
            double radius=uniform(.005,3.9);
            auto rect=d.projected(c,radius);
            auto n=d.visiblePixels(c,radius);
            EXPECT_GRASS_DEPTH(n<=rect.pixels());
            EXPECT_GRASS_DEPTH(d.visible(c,radius)==(n>0));
            for(int j=0;j<12;++j){
                auto v=c+normalized(V(uniform(-1,1),uniform(-1,1),uniform(-1,1)))*radius;
                if(v.x<.05)continue;
                double x=l.w*.5+l.focal()*v.y/v.x,y=l.h*.5-l.focal()*v.z/v.x;
                if(x<0||x>=l.w||y<0||y>=l.h)continue;
                EXPECT_GRASS_DEPTH(x>=rect.x0&&x<rect.x1&&y>=rect.y0&&y<rect.y1);
                if(d.farthestM(int(x),int(y))>=v.x)EXPECT_GRASS_DEPTH(n>0);
            }
        }
    }
}
}
TEST(grass_depth_bounds_are_conservative){
    basics();wall();silhouettes();slopes();crossing();randomized();
}
