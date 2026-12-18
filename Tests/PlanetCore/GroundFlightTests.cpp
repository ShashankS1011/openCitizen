// Exercise the exact CPU selector from the packaged terrain streamer.
#include "../../Tools/qa/ground_reference/GroundFlight.h"
#include "TestHarness.h"
#include <array>
#include <limits>

namespace flight_test {
using namespace ground_flight;
struct Vector {
    double X=0.,Y=0.,Z=0.;
    double SizeSquared() const { return X*X+Y*Y+Z*Z; }
};
struct Weight {float A=1.f;};
template<class T> struct Four : std::array<T,4> {int Num() const {return 4;}};
struct Mesh {
    Vector OriginCm{0.,0.,64000000.};
    Four<Vector> Vertices{};
    Four<Vector> UV1{};
    Four<Weight> Weights{};
    ground_inland::Kind InlandKind=ground_inland::Kind::Lowland;
    bool bMapsOnly=false,DeferredTexels=false;
};

View eye(double Height,double F=994.13,double Step=0.,int W=1920,int H=1080) {
    return View(ground_plateau::make(Vector{0.,0.,(640000.+Height)*100.},.5*W/F,.5*H/F,W,H),Step);
}

TEST(flight_ground_excludes_wet_unknown_or_incomplete_mesh) {
    Mesh m;
    Patch p;
    m.Vertices[0]={0.,0.,-1200.};
    CHECK(p.describe(m));
    CHECK(p.bPlain);
    CHECK_NEAR(p.Radius,12.,.0001);
    CHECK(p.choose(eye(345.))==Use::Bench);
    CHECK(p.choose(eye(120.))==Use::Parent);
    m.Weights[3].A=.975f;
    CHECK(p.describe(m));
    CHECK(!p.bPlain);
    CHECK(p.choose(eye(345.))==Use::Parent);
    CHECK(p.choose(eye(900.))==Use::Wide);
    m.Weights[3].A=1.f;
    m.UV1[0].Y=.503;
    CHECK(p.describe(m) && !p.bPlain);
    m.UV1[0].Y=.49;
    m.Vertices[0].Z=32100.;
    CHECK(p.describe(m) && !p.bPlain);
    m.InlandKind=ground_inland::Kind::General;
    CHECK(!p.describe(m));
    m.InlandKind=ground_inland::Kind::Inland;
    m.DeferredTexels=true;
    CHECK(!p.describe(m));
    m.DeferredTexels=false;m.bMapsOnly=true;
    CHECK(!p.describe(m));
    m.bMapsOnly=false;m.Vertices[0].X=std::numeric_limits<double>::quiet_NaN();
    CHECK(!p.describe(m));
}

TEST(flight_ground_responds_to_lens_and_reversal) {
    Patch p;
    CHECK(p.describe(Mesh{}));
    CHECK(p.choose(eye(345.))==Use::Bench);
    CHECK(p.choose(eye(280.),Use::Bench)==Use::Bench);
    CHECK(p.choose(eye(280.))==Use::Parent);
    CHECK(p.choose(eye(280.,994.13,10.),Use::Bench)==Use::Parent);
    CHECK(p.choose(eye(345.,1680.),Use::Bench)==Use::Parent);
    CHECK(p.choose(eye(345.,994.,0.,3840,2160),Use::Bench)==Use::Parent);
    CHECK(p.choose(eye(3000.),Use::Bench)==Use::Wide);
    CHECK(p.choose(eye(4600.),Use::Wide)==Use::Parent);
    CHECK(p.choose(eye(18.),Use::Wide)==Use::Parent);
    CHECK(p.choose(View{},Use::Wide)==Use::Parent);
    CHECK(p.choose(eye(345.,0.),Use::Wide)==Use::Parent);
}

TEST(flight_ground_preserves_physical_pixel_bounds) {
    // Test all reachable corners of the camera and patch spheres including
    // the alternate path for when the aircraft was travelling the other way.
    int wide=0,low=0,near=0;
    for (int w:{1280,1920,2560,3840}) for(double horizontal:{.51,.62,.96,1.2}) {
        for(double lengthM=1.;lengthM<5100.;lengthM+=17.7) {
            const auto view=eye(lengthM,.5*w/horizontal,2.,w,w*9/16);
            for(bool plain:{false,true}) for(double radius:{13.,80.,260.}) {
                const Patch p{{0.,0.,640000.},radius,plain};
                for (auto prev:{Use::Parent,Use::Wide,Use::Bench}) {
                    const auto use=p.choose(view,prev);
                    if(use==Use::Parent) { ++near; continue; }
                    CHECK(view.Camera.valid());
                    const bool bench=use==Use::Bench;
                    if (bench) { ++low; } else { ++wide; }
                    CHECK(!bench || plain);
                    const double F=view.Camera.Focal,outer=view.Camera.Longest;
                    const double d=lengthM-radius-.09-view.Reserve;
                    CHECK(d>=275.);
                    CHECK(d>=275.*F/994.);
                    CHECK(lengthM+radius+.09+view.Reserve<=(bench?1100.:4500.));
                    const double minimum=bench?.047:.284;
                    CHECK((d/outer)*std::sqrt(F/outer)>=minimum);
                    CHECK((d/outer)*2.5*F/outer>=minimum);
                }
            }
        }
    }
    CHECK(wide>5000 && low>500 && near>4000);
}
TEST(flight_meadow_vertical_span_and_silhouette) {
    Mesh m;
    m.Vertices[0]={-2000.,-1200.,-160.};
    m.Vertices[1]={2000.,-1200.,90.};
    m.Vertices[2]={2000.,1200.,-110.};
    m.Vertices[3]={-2000.,1200.,180.};
    const auto lens=[](double h,double f=994.13,double step=0.) {
        return View(eye(h,f).Camera,step,true);
    };
    Patch p;
    CHECK(p.describe(m,true));
    CHECK(p.Radius>23.);
    CHECK_NEAR(p.Low,-1.6,.0001);
    CHECK_NEAR(p.High,1.8,.0001);
    CHECK(p.choose(lens(101.))==Use::Meadow);
    CHECK(p.choose(eye(101.))==Use::Parent);
    CHECK(p.choose(lens(101.,1750.))==Use::Parent);
    CHECK(p.choose(lens(101.,994.13,48.))==Use::Parent);
    CHECK(p.choose(lens(65.),Use::Meadow)==Use::Parent);
    CHECK(p.choose(lens(18.),Use::Meadow)==Use::Parent);
    CHECK(p.choose(lens(345.),Use::Meadow)==Use::Bench);
    auto walker=lens(1.72);
    walker.Camera.Eye.X=118.;
    CHECK(p.choose(walker,Use::Meadow)==Use::Parent);
    CHECK(p.choose(View{},Use::Meadow)==Use::Parent);
    // A protrusion toward the observer reduces the nearest distance.
    // Flipping the camera vector would certify this patch incorrectly.
    m.Vertices[3]={0.,0.,2470.};
    CHECK(p.describe(m,true));
    CHECK(p.choose(lens(101.),Use::Meadow)==Use::Parent);
    m.Vertices[3]={-2000.,1200.,180.};
    m.Weights[1].A=.91f;
    CHECK(p.describe(m,true));
    CHECK(p.choose(lens(101.),Use::Meadow)==Use::Parent);
    m.Weights[1].A=1.f;
    CHECK(p.describe(m));
    CHECK(p.choose(lens(101.),Use::Meadow)==Use::Parent);
}

TEST(flight_meadow_actual_vertices_preserve_pixel_contract) {
    // Oblique camera, tilted patch at an arbitrary location, both sides
    // of hysteresis and a large travel allowance. Check each of the live
    // triangle corner samples independently of the selector's arithmetic.
    const Point up{.48,.64,.60}, east{-.8,.6,0.},north{-.36,-.48,.8};
    const auto mix=[&](double h,double x,double y) {
        return Vector{h*up.X+x*east.X+y*north.X,h*up.Y+x*east.Y+y*north.Y,h*up.Z+x*east.Z+y*north.Z};
    };
    int seen=0,excluded=0;
    for (double side : {13.,58.,145.}) {
        Mesh m;
        m.OriginCm=mix(64000000.,0.,0.);
        m.Vertices[0]=mix(-90.,-100.*side,-74.*side);
        m.Vertices[1]=mix(18.,100.*side,-74.*side);
        m.Vertices[2]=mix(240.,-100.*side,74.*side);
        m.Vertices[3]=mix(120.,100.*side,74.*side);
        Patch p;
        CHECK(p.describe(m,true) && p.bPlain);
        for (double f:{612.,994.,1530.}) for (double h:{-10.,2.,12.,74.,99.,149.,266.,331.,488.})
        for (double x=-495.; x<494.; x+=36.) for (double delta:{0.,3.,12.}) {
            auto pos=mix(64000000.+100.*h,x*100.,3100.);
            View v(ground_plateau::make(pos,960./f,540./f,1920,1080),delta,true);
            for (Use previous:{Use::Parent,Use::Meadow,Use::Bench}) {
                if (p.choose(v,previous)!=Use::Meadow) { ++excluded; continue; }
                ++seen;
                for (auto& q:m.Vertices) {
                    const Vector gap{pos.X-m.OriginCm.X-q.X,pos.Y-m.OriginCm.Y-q.Y,pos.Z-m.OriginCm.Z-q.Z};
                    const double d=.01*std::sqrt(gap.SizeSquared());
                    const double lo=d-v.Reserve-.09;
                    const double ratio=f/v.Camera.Longest;
                    CHECK(lo>36. && d+v.Reserve+.09<489.);
                    CHECK(lo/v.Camera.Longest*std::sqrt(ratio)>.047);
                    CHECK(lo/v.Camera.Longest*2.5*ratio>.047);
                }
            }
        }
    }
    CHECK(seen>500 && excluded>500);
}
} // namespace flight_test
