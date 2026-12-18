// Execute the material's actual analytic function. Dimensional conventions
// mirror the ocean vertex streams in PlanetActor.cpp.
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>

using float2 = double __attribute__((ext_vector_type(2)));
using float3 = double __attribute__((ext_vector_type(3)));
using float4 = double __attribute__((ext_vector_type(4)));
using std::max;
float3 vec(double x, double y, double z) { return {x,y,z}; }
float4 vec4(float3 v, double w) { return {v.x,v.y,v.z,w}; }
double dot(float3 a, float3 b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
double length(float3 v) { return std::sqrt(dot(v,v)); }
double saturate(double v) { return std::clamp(v,0.,1.); }
double smoothstep(double a, double b, double v)
{
    double t=saturate((v-a)/(b-a));
    return t*t*(3.-2.*t);
}
float3 frac(float3 p) { return p-vec(std::floor(p.x),std::floor(p.y),std::floor(p.z)); }
void sincos(double p, double& s, double& c) { s=std::sin(p); c=std::cos(p); }

#include "swell.inc"

float4 Sea(float3 p, float3 up, float3 wind, double t, double depth=50.,
           double lake=0., double lava=0., double away=15.)
{
    auto split=[](double v) -> float2
    {
        double s=v*1024./640000.;
        return {std::round(s),s-std::round(s)};
    };
    return SeaSwell.Evaluate(split(p.x),split(p.y),split(p.z),up,640.,100.*away,
                             wind,(depth+51.)/306.,lake,lava,t);
}

float4 Tongue(float3 p, float3 up, double t, double depth=0., double river=0.,
              double lava=0., double away=6.)
{
    auto split=[](double v) -> float2
    {
        double s=v*1024./640000.;
        return {std::round(s),s-std::round(s)};
    };
    const double alpha=std::clamp(std::round(128.+100.*depth),0.,255.)/255.;
    return SeaSwell.Lapping(split(p.x),split(p.y),split(p.z),up,640.,away*100.,alpha,river,lava,t);
}

int main()
{
    double maxLevel=0., maxSlope=0., sum=0., change=0.;
    int count=0;
    for (int pole=0; pole<3; ++pole)
    {
        float3 up={}, x={}, y={};
        up[pole]=1.; x[(pole+1)%3]=1.; y[(pole+2)%3]=1.;
        float3 p=640000.*up+133.*x-313.*y;
        assert(Sea(p,up,x*3.,1.).w==0.);
        assert(Sea(p,up,up*46.,1.).w==0.);
        assert(Sea(p,up,x*46.,1.,2.).w==0.);
        assert(Sea(p,up,x*46.,1.,60.,1.).w==0.);
        assert(Sea(p,up,x*46.,1.,60.,0.,1.).w==0.);
        assert(Sea(p,up,x*46.,1.,60.,0.,0.,2850.).w==0.);
        for (int heading=0; heading<18; ++heading)
        {
            float3 axis=x*std::cos(heading*.35)+y*std::sin(heading*.35);
            float3 wind=axis*45.;
            for (int i=0; i<100; ++i)
            {
                double t=i*.17;
                float3 q=p+x*(i*3.79)+y*(i*7.113);
                auto a=Sea(q,up,wind,t);
                auto seam=Sea(q+3072.*(x-y),up,wind,t);
                assert(std::abs(a.w-seam.w)<2.e-8);
                assert(length(a.xyz-seam.xyz)<1.e-8);
                assert(std::abs(dot(a.xyz,up))<1.e-8);
                constexpr double e=.002;
                double dx=(Sea(q+e*x,up,wind,t).w-Sea(q-e*x,up,wind,t).w)/(2.*e);
                double dy=(Sea(q+e*y,up,wind,t).w-Sea(q-e*y,up,wind,t).w)/(2.*e);
                assert(length(a.xyz+dx*x+dy*y)<5.e-6);
                const auto wave=Tongue(q,up,t);
                const auto opposite=Tongue(q+3072.*(x-y),up,t);
                assert(std::abs(wave.w-opposite.w)<2.e-8 && length(wave.xyz-opposite.xyz)<1.e-8);
                assert(std::abs(wave.w)<.056 && std::abs(dot(wave.xyz,up))<1.e-8);
                assert(std::abs(Tongue(q,up,t,.2,1.).w)<.022);
                assert(Tongue(q,up,t,-.35).w==0. && Tongue(q,up,t,1.3).w==0.);
                assert(Tongue(q,up,t,.2,0.,1.).w==0. && Tongue(q,up,t,0.,0.,0.,110.).w==0.);
                double ux=(Tongue(q+e*x,up,t).w-Tongue(q-e*x,up,t).w)/(2.*e);
                double uy=(Tongue(q+e*y,up,t).w-Tongue(q-e*y,up,t).w)/(2.*e);
                assert(length(wave.xyz+ux*x+uy*y)<5.e-6);
                assert(std::abs(Sea(q,up,axis*15.,t).w) <= std::abs(a.w)*.28+1.e-7);
                maxLevel=max(maxLevel,std::abs(a.w));
                maxSlope=max(maxSlope,length(a.xyz));
                sum+=a.w*a.w;
                change+=std::abs(Sea(q,up,wind,t+.5).w-a.w);
                ++count;
            }
        }
    }
    assert(std::sqrt(sum/count)>.55 && change/count>.14);
    assert(maxLevel<4.2 && maxSlope<.5);
    std::printf("%d wind/position checks, rms %.3f m, max %.3f m, max gradient %.3f\n",
                count, std::sqrt(sum/count),maxLevel,maxSlope);
}
