#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>

using float3 = double __attribute__((ext_vector_type(3)));
using float4 = double __attribute__((ext_vector_type(4)));
using std::max, std::abs, std::sqrt;
float4 vec4(float3 a, double w) { return {a.x, a.y, a.z, w}; }
double dot(float3 a, float3 b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
double length(float3 a) { return sqrt(dot(a, a)); }
double saturate(double t) { return std::clamp(t, 0., 1.); }
double rsqrt(double t) { return 1. / sqrt(t); }
double smoothstep(double a, double b, double t)
{
    t = saturate((t-a)/(b-a));
    return t*t*(3.-2.*t);
}

#include "pressure.inc"

int main()
{
    int n = 0;
    constexpr float3 up{0.,0.,1.}, zero{0.,0.,0.}, along{1.,0.,0.};
    for (double radius : {42., 700., 1100.}) {
        const double vertical = std::max(121., .62*radius);
        const double leg = radius < 50. ? 1. : 0.;
        for (double gain : {0., .17, .92, 1.}) {
            const auto site = vec4(zero,gain);
            for (int i = 0; i <= 128; ++i) {
                const double x = radius * (i-64)/50.;
                const auto p = StemPressure.Sample(x*along, up, site, 1./radius, vertical);
                const auto mirror = StemPressure.Sample(-x*along,up,site,1./radius,vertical);
                const auto rotated = StemPressure.Sample(x*along,up.xzy,site,1./radius,vertical);
                assert(p.w >= 0. && p.w <= gain);
                if (abs(x) >= radius) { assert(p.w == 0.); }
                assert(p.x*x >= 0. && p.y == 0. && p.z == 0.);
                assert(length(p.xyz + mirror.xyz) < 1.e-12);
                assert(StemPressure.Sample(x*along+up*vertical,up,site,1./radius,vertical).w == 0.);
                for (int j=0;j<=20;++j) {
                    const double h = .05*j, cm = 65.*h;
                    const auto d = StemPressure.Displace(p,up,zero,cm,h,leg);
                    const auto side = StemPressure.Displace(rotated,up.xzy,zero,cm,h,leg);
                    assert(length(side-d.xzy) < 1.e-12);
                    assert(length(d+up*cm) <= cm+1.e-8);
                    assert(d.z <= 0. && d.z >= -cm && d.x*x >= 0.);
                    if (p.w == 0. || j == 0) { assert(length(d) == 0.); }
                    const auto pin = StemPressure.Displace(p+mirror,up,zero,cm,h,leg);
                    assert(abs(pin.x)+abs(pin.y) < 1.e-9 && pin.z <= 0.);
                    ++n;
                }
            }
        }
    }
    std::printf("Checked %d blade samples at boots and thrust footprints\n",n);
    n=0;
    for (double gain : {0.,.25,1.}) {
        const float4 site = vec4(float3{-220.,315.,-145.},gain);
        const float4 toe = vec4(float3{-1114.54,0.,-143.41},gain);
        for (int x=-192;x<=192;x+=3) {
            for (int y=-168;y<=168;y+=3) {
                const auto delta = float3{double(x),double(y),0.};
                const double pad = StemPressure.Contact(site.xyz+delta,site,46.,37.);
                const double ramp = StemPressure.Ramp(toe.xyz+delta,toe);
                assert(pad>=0. && pad<=gain && ramp>=0. && ramp<=gain);
                if (abs(x)<=40 && abs(y)<=33) { assert(pad==gain); }
                if (abs(x)>=70 || abs(y)>=61) { assert(pad==0.); }
                if (x>=0 && x<=3 && abs(y)<=97) { assert(ramp==gain); }
                if (x<=-24 || x>=131 || abs(y)>=120) { assert(ramp==0.); }
                assert(StemPressure.Contact(site.xyz-delta,site,46.,37.)==pad);
                assert(StemPressure.Ramp(toe.xyz+delta-52.*up,toe)==0.);
                assert(StemPressure.Contact(site.xyz+delta+52.*up,site,46.,37.)==0.);
                ++n;
            }
        }
    }
    std::printf("Checked %d positions under the landing feet and the inclined ramp\n",n);
}
