#include <algorithm>
#include "../../Tools/qa/ground_reference/GroundClose.h"
#include "TestHarness.h"
#include <random>

namespace ground_close_test {

using Close=ground_close::Use;
using ground_flight::Point;
using ground_close::choose;
using ground_close::chooseBand;
using ground_plateau::dot;
using ground_plateau::length;
using ground_plateau::sub;
static Point plus(Point a,Point b){return {a.X+b.X,a.Y+b.Y,a.Z+b.Z};}
static Point scaled(Point a,double s){return {a.X*s,a.Y*s,a.Z*s};}
TEST(ground_close_transitions_keep_the_complete_mesh_in_range) {
    constexpr Close P=Close::Parent, S=Close::Step, F=Close::Foot, R=Close::Rise;
    CHECK(chooseBand(0,18.,1,P)==S);
    CHECK(chooseBand(0,19.,1,S)==S);
    CHECK(chooseBand(0,19.,1,P)==F);
    CHECK(chooseBand(0,19.9,1,S)==F);
    CHECK(chooseBand(0,33.9,1,F)==P);
    CHECK(chooseBand(18.,62.,1,P)==P);
    CHECK(chooseBand(18.,62.,1,R)==R);
    CHECK(chooseBand(17.6,62.,1,R)==P);
    CHECK(chooseBand(40.,102.,1,P)==R);
    CHECK(chooseBand(40.,104.,1,R)==P);
    CHECK(chooseBand(40.,70.,80,R)==P);
    CHECK(chooseBand(-1,10,1,P)==P && chooseBand(0,NAN,1,P)==P && chooseBand(0,20,NAN,P)==P);
    // Exercise the footprint, with the eye displaced by the full
    // reserve. A patch must stay within the derivative's domain.
    std::mt19937_64 rng(3101);
    auto s=[&](){return 2.*std::generate_canonical<double,52>(rng)-1.;};
    auto vec=[&](){Point p{s(),s(),s()};return scaled(p,1./length(p));};
    unsigned counts[4]={};
    for(int n=0;n<100000;n++){
        auto up=vec();
        auto centre=scaled(up,640000.);
        Point eye=plus(centre,scaled(vec(),55.*(s()+1.)));
        double r=2.+12.*(s()+1.), lo=-2.*(s()+1.),hi=1.+s();
        ground_flight::Patch p{centre,r,true,up,lo,hi};
        ground_flight::View view({eye,1920,1080,994,1486},s()+1.,true);
        const auto current=Close(n&3);
        const auto use=choose(p,view,current);
        ++counts[int(use)];
        CHECK(choose(p,ground_flight::View{},current)==P);
        auto bad=p;bad.bPlain=false;CHECK(choose(bad,view,current)==P);
        bad=p;bad.Up={};CHECK(choose(bad,view,current)==P);
        if(use==P)continue;
        for(int j=0;j<16;j++){
            Point raw=scaled(vec(),r*(.5+.5*s()));
            const double h=dot(raw,up);
            Point offset=plus(raw,scaled(up,std::clamp(h,lo,hi)-h));
            Point eye2=plus(eye,scaled(vec(),view.Reserve));
            double dist=length(sub(eye2,plus(centre,offset)));
            if(use==S)CHECK(dist<=21.);
            if(use==F)CHECK(dist<=35.);
            if(use==R)CHECK(dist>=16.5 && dist<=105.);
        }
    }
    for (auto count : counts) { CHECK(count>500); }
}
}
